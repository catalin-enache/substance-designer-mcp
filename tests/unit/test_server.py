"""The server starts without Designer, and the docs list every tool it serves."""

import asyncio
import functools
import inspect
import json
import os
import re
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import NamedTuple, cast, get_args

import pytest
from docs_text import flat, guide_md, read, section
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client
from mcp.types import CallToolResult, ToolAnnotations
from pydantic.fields import FieldInfo

import designer_helpers
from conftest import (
    ROOT,
    SELFTEST_DIR,
    call_tool,
    fake_bridge,
    patch_server,
    selftest_check_sources,
    selftest_sources,
    server,
    server_source,
    undone,
)
from function_compiler import ARITY
from project_constants import Json

SERVER = os.path.join(ROOT, 'mcp_server', 'server.py')
# Claude Code keeps this many characters of a server's instructions (measured: the guide arrived cut at exactly this
# many), and of a tool's description when the tool loads at the session's start (its MCP docs, "Tool search for MCP
# server authors")
CLAUDE_CODE_LIMIT = 4096


class Budget(NamedTuple):
    """The most characters a large tool may be as served, its description and its parameters' schema, and the section of
    GUIDE.md that holds what only a rarer call needs."""

    characters: int
    section: str


# the tools whose descriptions were made short (test_a_large_tool_stays_within_its_budget)
TOOL_BUDGETS = {
    'apply_edits': Budget(5_500, 'Edit ops'),
    'screenshot_designer': Budget(7_300, 'The 3D view'),
    'set_function': Budget(5_500, 'Expressions'),
    'describe_graph': Budget(4_500, 'Reading graphs'),
    'set_fx_map': Budget(4_700, 'FX-Map node lists'),
}


async def _list_tools() -> tuple[str, dict[str, str]]:
    params = StdioServerParameters(command=sys.executable, args=[SERVER])
    async with stdio_client(params) as (r, w), ClientSession(r, w) as s:
        init = await s.initialize()
        tools = (await s.list_tools()).tools
        global SCHEMAS, PROPERTIES, ANNOTATIONS
        SCHEMAS = {t.name: set((t.input_schema or {}).get('properties', {})) for t in tools}
        PROPERTIES = {t.name: (t.input_schema or {}).get('properties', {}) for t in tools}
        ANNOTATIONS = {t.name: _hints(t.annotations) for t in tools}
        return init.instructions or '', {t.name: t.description or '' for t in tools}


Hints = tuple[bool | None, bool | None, bool | None, bool | None]  # readOnly, destructive, idempotent, openWorld
TOOLS: tuple[str, dict[str, str]] | None = None
SCHEMAS: dict[str, set[str]] = {}
PROPERTIES: dict[str, dict[str, Json]] = {}  # each tool's parameters' JSON schemas
ANNOTATIONS: dict[str, Hints] = {}  # each tool's four hints, as the client reads them


def _hints(annotations: ToolAnnotations | None) -> Hints:
    a = annotations or ToolAnnotations()
    return a.read_only_hint, a.destructive_hint, a.idempotent_hint, a.open_world_hint


def _tools() -> tuple[str, dict[str, str]]:
    global TOOLS
    if TOOLS is None:
        TOOLS = asyncio.run(_list_tools())
    return TOOLS


def _described(tool: str, name: str) -> str:
    """The description a tool's parameter is given in its annotation (`Field(description=...)`)."""
    annotation = inspect.signature(getattr(server, tool)).parameters[name].annotation
    field = next(meta for meta in get_args(annotation)[1:] if isinstance(meta, FieldInfo))
    return field.description or ''


def test_one_description_says_in_which_order_a_definition_is_looked_for() -> None:
    # REVIEW.md SRV-486, SRV-487: describe_node's and apply_edits' each said a part of the order, and more than was so
    said = _described('describe_node', 'definition')
    places = ["'levels'", "'tile_generator'", "'sbs::function::add'", "'arc_pavement'", "'instance:', never"]
    assert said.startswith('Looked for in this order: ') and places == sorted(places, key=said.index)
    # what the description of an add leaves out is in the guide
    assert "'instance:arc_pavement', as `describe_node` takes it)" in flat(section(guide_md(), '## Edit ops'))


def test_two_tools_alone_say_that_they_take_a_graph_of_the_library() -> None:
    # the two whose helpers find one (test_library_refusal.py). Every other tool's `graph` says what it said before
    _tools()
    others = {
        tool: _described(tool, 'graph')
        for tool in PROPERTIES
        if 'graph' in PROPERTIES[tool] and tool not in ('describe_graph', 'list_graph_inputs')
    }
    assert [tool for tool, said in others.items() if "Designer's library" in said] == []
    # describe_graph's gives the usual form alone: the others are in the guide, Reading graphs (left_descriptions.py)
    for tool, given in (
        ('describe_graph', "('bevel')"),
        ('list_graph_inputs', "('bevel', 'invert.sbs/invert_grayscale')"),
    ):
        said = _described(tool, 'graph')
        assert said.startswith(others['apply_edits']) and "a graph of Designer's library" in said and given in said


def test_server_starts_and_points_to_the_guide() -> None:
    instructions, tools = _tools()
    assert 'get_guide()' in instructions and 'get_guide' in tools
    assert len(tools) > 30
    assert all(desc.strip() for desc in tools.values()), 'every tool needs a docstring'


def test_every_tool_parameter_is_described_in_its_schema() -> None:
    # ROADMAP item 38: a client shows the schema's parameters, so each says what it means (its annotation's
    # Field(description=...)); the docstring keeps what the tool does
    _tools()
    missing = sorted(
        '%s(%s)' % (tool, name)
        for tool, params in PROPERTIES.items()
        for name, schema in params.items()
        if not (isinstance(schema, dict) and isinstance(text := schema.get('description'), str) and text.strip())
    )
    assert not missing, 'parameters without a description in their schema: %s' % missing


def test_no_tool_description_is_cut_by_claude_code() -> None:
    # Claude Code cuts the description of a tool loaded at the session's start (CLAUDE_CODE_LIMIT)
    _, tools = _tools()
    long = {name: len(text) for name, text in tools.items() if len(text) > CLAUDE_CODE_LIMIT}
    assert not long, 'tool descriptions over %d characters: %s' % (CLAUDE_CODE_LIMIT, long)


@pytest.mark.parametrize('name', TOOL_BUDGETS)
def test_a_large_tool_stays_within_its_budget(name: str) -> None:
    # a session loads a tool whole, its description and its parameters, and often never calls it. apply_edits was 15,269
    # characters, the largest, when the user approved the shorter one on 2026-12-28. The other four were 7,768 to 12,563
    # when they approved the shorter ones on 2026-12-29
    budget = TOOL_BUDGETS[name]
    (tool,) = (tool for tool in asyncio.run(server.server.list_tools()) if tool.name == name)
    size = len(tool.description or '') + len(json.dumps(tool.input_schema))
    assert size <= budget.characters, (
        '%s: its description and parameters are %d characters as served, over their budget of %d: move what only a rarer '
        'call needs to the section %s of GUIDE.md' % (name, size, *budget)
    )


def test_a_tools_description_is_its_docstring_cleaned(monkeypatch: pytest.MonkeyPatch) -> None:
    # The SDK sends a tool's raw __doc__ unless it is given a description. Python 3.13 strips the docstring's common
    # indentation from __doc__, but keeps an empty first line and the newline before closing quotes on a line of their
    # own: _tool() gives the docstring cleaned, as inspect.getdoc cleans it. A fresh server holds the probe tool
    from server_tools import core

    fresh = core._Server(name='probe', instructions='')
    monkeypatch.setitem(vars(core), 'server', fresh)

    def probe() -> str:
        """
        Does nothing.

            An indented line.
        """
        return ''

    core._tool(read_only=True, destructive=False, idempotent=True, open_world=False, gated=False)(probe)
    (tool,) = asyncio.run(fresh.list_tools())
    assert tool.description == 'Does nothing.\n\n    An indented line.', repr(tool.description)


def test_readme_tool_count_and_table() -> None:
    _, tools = _tools()
    readme = read('README.md')
    assert '## Tools (%d)' % len(tools) in readme
    assert 'Defines the %d tools' % len(tools) in readme
    table = readme.split('## Tools', 1)[1].split('\n## ', 1)[0]
    missing = [t for t in tools if '`%s`' % t not in table]
    assert not missing, 'tools missing from README Tools table: %s' % missing


# Each tool's hints: (readOnlyHint, destructiveHint, idempotentHint, openWorldHint). How each is chosen: _tool()'s
# docstring (mcp_server/server_tools/core.py).
HINTS: dict[str, Hints] = {
    # read-only
    'get_guide': (True, False, True, False),
    'designer_status': (True, False, True, False),
    'read_designer_log': (True, False, True, False),
    'search_nodes': (True, False, True, False),
    'search_api': (True, False, True, False),
    'describe_node': (True, False, True, False),
    'describe_graph': (True, False, True, False),
    'list_graph_inputs': (True, False, True, False),
    'list_snapshots': (True, False, True, False),
    'diff_graph': (True, False, True, False),
    'sbsar_info': (True, False, True, False),
    'preview_maps': (True, False, True, False),
    'analyze_reference': (True, False, True, False),
    # destructive: they can overwrite or remove the user's work or files
    'quit_designer': (False, True, True, False),
    'arrange_graph': (False, True, True, False),
    'set_link_display': (False, True, False, False),
    'apply_edits': (False, True, False, False),
    'undo_edits': (False, True, False, False),  # it removes changes; a second call takes back the calls before
    'create_graph': (False, True, False, False),
    'set_graph_size': (False, True, True, False),
    'remove_graph_input': (False, True, True, False),
    # a change whose new holds its old is made again by the same call
    'set_function': (False, True, False, False),
    # a list sent again sets a shared set's other node back (REVIEW.md SRV-323)
    'set_fx_map': (False, True, False, False),
    'execute_designer_code': (False, True, False, True),
    'run_designer_script': (False, True, False, True),
    'save_package': (False, True, True, False),
    # a name two open builds share closes the one in the editor, and the same call again the other (REVIEW.md SRV-360)
    'close_package': (False, True, False, False),
    'export_outputs': (False, True, True, False),
    'render_sbs': (False, True, True, False),
    # neither read-only nor destructive
    'launch_designer': (False, False, True, False),
    'cancel_designer_job': (False, False, True, False),
    'sweep_param': (False, False, True, False),
    'fit_to_reference': (False, False, True, False),
    'preview_node': (False, False, True, False),
    'node_stats': (False, False, True, False),
    'check_tiling': (False, False, True, False),
    'compare_to_reference': (False, False, True, False),
    'snapshot_graph': (False, False, False, False),
    'screenshot_designer': (False, False, False, False),
    'open_graph': (False, False, True, False),
    'open_package': (False, False, True, False),
}


def test_every_tool_declares_its_four_hints() -> None:
    _tools()
    missing = sorted(name for name, hints in ANNOTATIONS.items() if None in hints)
    assert not missing, 'tools without all four hints: %s' % missing
    assert ANNOTATIONS == HINTS


def test_readme_lists_every_category_the_self_test_runs() -> None:
    # the names --only takes (README, Self-test): one row each, no other
    categories = {p.parent.name for p in Path(SELFTEST_DIR).glob('*/checks.py')}
    section = read('README.md').split('### The categories', 1)[-1].split('\n## ', 1)[0].split('\n### ', 1)[0]
    listed: list[str] = re.findall(r'^\| `(\w+)` \|', section, re.M)
    assert len(listed) == len(set(listed)) and set(listed) == categories, sorted(categories ^ set(listed))


def test_designer_self_test_covers_every_tool() -> None:
    _, tools = _tools()
    selftest = '\n'.join(selftest_check_sources().values())
    called = set(re.findall(r"c\(\s*'(\w+)'", selftest))
    missing = sorted(set(tools) - called)
    assert not missing, 'tools without a check in tests/test_all_tools/: %s' % missing


def test_screenshots_never_grab_the_screen() -> None:
    # QScreen.grabWindow copies the screen area on macOS, capturing other apps (GUIDE.md, Screenshots)
    assert 'grabWindow' not in designer_helpers.source() and 'grabWindow' not in server_source()


@functools.cache  # read by the test of each direction
def _selftest_calls() -> dict[str, set[str]]:
    """{tool: set of argument names} for every c('tool', {...}) and ctx.c('tool', {...}) call in the live self-test,
    from the keys written in its dict; G, ctx.G and any **spread count as 'graph'. A gated tool's guide_code counts too:
    common.calls adds it to each call (test_selftest_calls.py)."""
    import ast

    calls: dict[str, set[str]] = {}
    nodes = [n for source in selftest_check_sources().values() for n in ast.walk(ast.parse(source))]
    for node in nodes:
        if (
            isinstance(node, ast.Call)
            and node.args
            and isinstance(node.args[0], ast.Constant)
            and ast.unparse(node.func) in ('c', 'ctx.c')
        ):
            tool = cast(str, node.args[0].value)
            names = calls.setdefault(tool, {'guide_code'} if tool in server.server.gated else set())
            if len(node.args) > 1 and ast.unparse(node.args[1]) in ('G', 'ctx.G'):
                names.add('graph')
            if len(node.args) > 1 and isinstance(node.args[1], ast.Dict):
                for key in node.args[1].keys:
                    names.add(
                        'graph' if key is None else cast(str, key.value) if isinstance(key, ast.Constant) else '?'
                    )
    return calls


def test_every_tool_parameter_is_exercised_live() -> None:
    # AGENTS.md: a new parameter needs a check, not just a docstring line
    _tools()
    calls = _selftest_calls()
    missing = sorted(
        '%s(%s)' % (tool, p) for tool, params in SCHEMAS.items() for p in params if p not in calls.get(tool, set())
    )
    assert not missing, 'parameters never passed by tests/test_all_tools/: %s' % missing


def test_every_argument_passed_live_is_a_parameter() -> None:
    # the reverse: a tool refuses an argument it doesn't have (ROADMAP item 132). This reads only the keys written in
    # the dict of a c() or ctx.c() call that names its tool as a string (_selftest_calls). Any other argument shows
    # only in the live run's refusal: one in a call naming its tool by a variable, one held in a name or built by a
    # call, and one sent through another function (s.call_tool, prepared_call). A key that isn't written as a string
    # shows as '?', and fails this too
    _tools()
    unknown = sorted(
        '%s(%s)' % (tool, key)
        for tool, keys in _selftest_calls().items()
        for key in keys
        if key not in SCHEMAS.get(tool, set())
    )
    assert not unknown, 'arguments tests/test_all_tools/ passes that no parameter takes: %s' % unknown


def _op_branches() -> dict[str, str]:
    """apply_edits op -> its branch of the helpers' dispatcher, the code that runs."""
    body = designer_helpers.source().split('def apply_edits(', 1)[1].split('\ndef ', 1)[0]
    parts = re.split(r'\n\s+else:[^\n]*\n\s+raise', body, maxsplit=1)
    # the dispatcher ends at its else branch; without it the last op would take in the rest of
    # apply_edits (REVIEW.md TST-83)
    assert len(parts) == 2, "apply_edits' dispatcher has no `else: raise` branch to end at"
    branches = re.split(r"\n\s+(?:el)?if kind == '(\w+)':", parts[0])
    return dict(zip(branches[1::2], branches[2::2], strict=True))


def _dispatched_ops() -> dict[str, set[str]]:
    """apply_edits op -> the op fields it reads: those its branch of the helpers' dispatcher reads, not the docstring's
    (REVIEW.md TST-6), and for an op naming a frame or a comment, the fields _check_batch matches it by before any op
    runs (_NAME_FIELDS)."""
    named = _helpers_table('_NAME_FIELDS')
    return {
        kind: {a or b for a, b in re.findall(r"op(?:\['(\w+)'\]|\.get\('(\w+)')", code)} | set(named.get(kind, ()))
        for kind, code in _op_branches().items()
    }


def test_every_apply_edits_op_is_passed_live() -> None:
    # passed, not necessarily run: a batch the pre-check refuses counts too (REVIEW.md TST-92, as TST-88)
    ops = set(re.findall(r"\{\s*'op': '(\w+)'", '\n'.join(selftest_sources().values())))
    dispatched = set(_dispatched_ops())
    assert dispatched and dispatched <= ops, 'apply_edits ops never run live: %s' % sorted(dispatched - ops)


def _selftest_op_fields() -> dict[str, set[str]]:
    """apply_edits op -> the fields the self-test passes in literal op dicts ({'op': 'set', ...}),
    comprehensions included. Passed, not necessarily run: a batch the pre-check refuses counts too
    (REVIEW.md TST-88), so a field needs a batch that runs as well, which the reviews check by hand."""
    import ast

    fields: dict[str, set[str]] = {}
    for source in selftest_sources().values():
        for node in ast.walk(ast.parse(source)):
            if not isinstance(node, ast.Dict):
                continue
            keys = [k.value if isinstance(k, ast.Constant) else None for k in node.keys]
            if 'op' not in keys:
                continue
            kind = node.values[keys.index('op')]
            if isinstance(kind, ast.Constant) and isinstance(kind.value, str):
                fields.setdefault(kind.value, set()).update(cast(str, k) for k in keys if k not in (None, 'op'))
    return fields


def test_every_apply_edits_op_field_is_passed_live() -> None:
    # what test_every_tool_parameter_is_exercised_live did for the single-edit tools apply_edits replaced
    passed = _selftest_op_fields()
    missing = sorted(
        '%s.%s' % (kind, f) for kind, fields in _dispatched_ops().items() for f in fields - passed.get(kind, set())
    )
    assert not missing, 'apply_edits op fields never passed by tests/test_all_tools/: %s' % missing


def test_apply_edits_checks_the_node_fields_of_every_op() -> None:
    # the pre-check (_check_batch) knows every op the dispatcher runs and checks each field that names
    # a node; an op or a node field added only to the dispatcher would run unchecked
    node_fields = _helpers_table('_NODE_FIELDS')
    dispatched = _dispatched_ops()
    assert dispatched and set(node_fields) == set(dispatched)
    for kind, fields in dispatched.items():
        assert fields & {'node', 'from', 'to', 'on', 'nodes'} == set(node_fields[kind]), (
            kind,
            fields,
            node_fields[kind],
        )


def _forms() -> dict[str, tuple[set[str], set[str]]]:
    """apply_edits op -> the fields its form needs, then those it can leave out ("?"), as the description of `ops` gives
    them. Three forms give fields in words: `set` those of an output node, `add_input` and `edit_frame` those of an op
    listed before them."""
    forms: dict[str, tuple[set[str], set[str]]] = {}
    # an op's line starts with {"op", and its next lines with a space
    for m in re.finditer(r'^\{"op": "(\w+)".*(?:\n .*)*', _described('apply_edits', 'ops'), re.M):
        form = flat(re.sub(r'(?<=: )\{[^{}]*\}', '', m.group(0)))  # without the names that `constants` holds
        fields: list[tuple[str, str]] = re.findall(r'"(\w+)"(\??):', form)
        needed = {name for name, mark in fields if not mark} - {'op'}
        optional = {name for name, mark in fields if mark}
        if instead := re.search(r' or, on an output node, (.+) instead$', form):
            optional |= set(re.findall(r'"(\w+)"', instead.group(1)))
        if others := re.search(r', and the optional fields of (\w+) but (\w+)\}$', form):
            optional |= forms[others.group(1)][1] - {others.group(2)}
        if changed := re.search(r', and the fields of (\w+) to change\}$', form):
            optional |= set.union(*forms[changed.group(1)])
        forms[m.group(1)] = needed, optional
    return forms


def test_apply_edits_ops_description_lists_every_op_and_field() -> None:
    forms, dispatched = _forms(), _dispatched_ops()
    assert set(forms) == set(dispatched)
    for kind, fields in dispatched.items():
        assert set.union(*forms[kind]) == fields, "apply_edits %r: its form in ops' description" % kind


def test_apply_edits_ops_description_marks_what_can_be_left_out() -> None:
    needs, node_fields = _helpers_table('_NEEDS'), _helpers_table('_NODE_FIELDS')
    needed = {
        # those with a refusal of their own: the nodes, but the optional ones, and a move's position
        kind: {*needs.get(kind, ()), *nodes} - {'nodes', 'on'} | ({'position'} if kind == 'move' else set())
        for kind, nodes in node_fields.items()
    }
    assert {kind: form for kind, (form, _) in _forms().items()} == needed


@pytest.mark.parametrize(
    'said',
    [
        # REVIEW.md SRV-522: a caller in another package turns black, and only the guide said that the op misses it
        "delete_function is refused while something in the package calls the function. It doesn't see callers in another "
        'package.',
        # REVIEW.md SRV-523: the result of deleting a node names no comment
        'It moves with the node and is deleted with it.',
        # REVIEW.md SRV-524: a colour from 0 to 255 is taken without a word
        '"color"?: [r, g, b(, a)], each 0 to 1, "description"?',
        # REVIEW.md SRV-525: the cases that the shorter sentences weren't true of
        'expose makes a graph input that drives the parameter, from its current value unless default is given.',
        'add_comment on a node goes below it, unless position places it.',
        '"#name" makes a value for the functions of the to node, from an output that is a value, such as a Value '
        "Processor's.",
        # REVIEW.md SRV-526: a parameter's bad value shows only as its op runs, and a comment is looked for on a node id
        "Each op's field names, and every node, frame, comment and position it gives, are checked before any op runs: a "
        'mistake there refuses the whole call, and nothing changes.',
        'A node is a ref, a node id or, for set, "graph": the graph itself. edit_comment\'s and delete_comment\'s on takes '
        'a node id only.',
        'add_frame needs nodes, and fits around them and their comments, or position and size.',
    ],
)
def test_apply_edits_says_what_its_ops_dont_do(said: str) -> None:
    assert said in flat('%s %s' % (server.apply_edits.__doc__, _described('apply_edits', 'ops')))


@pytest.mark.parametrize(
    'tool, parameter, said',
    [
        # an earlier sentence sent an agent to a randomseed function, which no copy needs, and another left out where rand
        # gives 0 (REVIEW.md SRV-527, SRV-531)
        (
            'set_fx_map',
            'fx_map',
            "randominherited. rand(max) draws anew in each copy, but gives 0 on those five, and follows the graph's random "
            'seed, with randominherited on, as made. It needs no randomseed.',
        ),
        # the warnings that its result gives, each kind
        (
            'set_fx_map',
            None,
            "they name what a function reads where it doesn't give each copy its own value, what a seed's function gets "
            "wrong, and what its result doesn't use.",
        ),
        # an agent working in degrees would turn each square 360 times too far
        ('set_fx_map', 'fx_map', 'patternrotation (float, in turns: 0.125 is 45 degrees), patternsuppl (float)'),
        # REVIEW.md SRV-528: with a broken mesh file, each shot more takes 30 s and the clipboard
        (
            'screenshot_designer',
            None,
            "Shoot again with the same set-up when the result says so or says that the view hadn't settled, or when the "
            "mesh or view you set is missing, but not when it says that a mesh file didn't import: that won't help.",
        ),
        # REVIEW.md SRV-529: only a view that showed a graph's outputs gets the editor's graph back
        (
            'screenshot_designer',
            None,
            "a view that showed a graph's outputs then shows those of the graph in the editor, and the Explorer and the "
            'Properties panel may show another graph than before.',
        ),
        # REVIEW.md SRV-530: the sentences that said more than the tools do
        ('screenshot_designer', None, "Off macOS, '3d' needs Designer's window on screen."),
        (
            'screenshot_designer',
            'as_text',
            "mesh, camera, light, shader model, and the values that tiling, the environment's options, height_scale, "
            'tessellation and aov take.',
        ),
        (
            'set_function',
            'expression',
            'An index out of range, below 0 too, gives the item at the nearest end, but for an int graph input below 0 in a '
            'Pixel Processor.',
        ),
    ],
)
def test_a_shortened_description_says_no_more_than_its_tool_does(tool: str, parameter: str | None, said: str) -> None:
    assert said in flat(_described(tool, parameter) if parameter else getattr(server, tool).__doc__)


# where a text giving set_function's grammar by topic names the functions that aren't in its list of functions
NAMED_APART = {'len': 'Lists', 'float': 'Types', 'int': 'Types', 'sample': 'Sampling', 'sample_lum': 'Sampling'}


def unnamed_functions(topics: Mapping[str, str]) -> list[str]:
    """The grammar's functions that `topics`, each topic's text, doesn't name in their place: the list of functions, or
    NAMED_APART's topic. What stands in brackets is left out, as `rand(max)` names no `max` (REVIEW.md TST-1563)."""
    bare = {topic: re.sub(r'\([^()]*\)', '', said) for topic, said in topics.items()}
    return [name for name in ARITY if not re.search(r'\b%s\b' % name, bare[NAMED_APART.get(name, 'Functions')])]


def test_relative_paths_are_resolved_here_not_in_designer(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # REVIEW.md SRV-27: these went to Designer as given and were resolved against Designer's working
    # directory (`/` when started from the Finder), unlike render_sbs or preview_maps
    sent: list[str] = []

    def bridge(code: str) -> str:
        sent.append(code)
        return 'ok'

    fake_bridge(monkeypatch, bridge)
    monkeypatch.chdir(tmp_path)
    here = str(tmp_path)
    server.export_outputs('renders', graph='Mat')
    server.save_package('Mat', 'out/mat.sbs')
    server.save_package('pkg.sbs')
    server.create_graph('Mat2', save_path='mat2.sbs')
    server.apply_edits([{'op': 'bitmap', 'path': 'img.png', 'ref': 'i'}], graph='Mat')
    for name in ('renders', 'out/mat.sbs', 'pkg.sbs', 'mat2.sbs', 'img.png'):
        # the absolute path, however the call is quoted (an edit wraps it in one more string)
        assert any(os.path.join(here, name) in code for code in sent), (name, [c[-200:] for c in sent])
    server.save_package('Mat')  # a graph identifier stays as it is
    assert "'Mat'" in sent[-1] and os.path.join(here, 'Mat') not in sent[-1]


def test_a_failed_reload_says_the_package_was_closed_and_where_it_is(monkeypatch: pytest.MonkeyPatch) -> None:
    # REVIEW.md SRV-29: after the unload, a failing load left the user's package closed in Designer,
    # and the error gave only Designer's last line
    import pytest

    answers = iter(['unloaded 1 package(s): /p/mat.sbs', '--- ERROR ---\nRuntimeError: cannot read /p/mat.sbs'])
    fake_bridge(monkeypatch, lambda code: next(answers))
    with pytest.raises(server.ToolError) as error:
        server._reload_package_file('/p/mat.sbs', '/snaps/mat_before.sbs')
    message = str(error.value)
    assert (
        'cannot read' in message
        and 'closed' in message
        and '/p/mat.sbs' in message
        and '/snaps/mat_before.sbs' in message
    ), message


def test_a_failed_reloads_message_keeps_its_own_period(monkeypatch: pytest.MonkeyPatch) -> None:
    # REVIEW.md SRV-117: the bridge's own errors end in one, which the sentence after it doubled
    import pytest

    said = 'Designer closed the connection without a reply (it may be starting or quitting).'
    calls: list[str] = []

    def bridge(code: str) -> str:  # the unload, then the load
        calls.append(code)
        if len(calls) == 1:
            return 'unloaded 1 package(s): /p/mat.sbs'
        raise server.ToolError(said)

    fake_bridge(monkeypatch, bridge)
    with pytest.raises(server.ToolError) as error:
        server._reload_package_file('/p/mat.sbs')
    assert str(error.value).startswith(said + ' The package was closed in Designer'), str(error.value)


def test_a_sweep_with_no_values_is_refused_before_designer(monkeypatch: pytest.MonkeyPatch) -> None:
    # REVIEW.md SRV-30: values=[] produced no images and failed with "restored X.p to ..." as the error
    import pytest

    sent: list[str] = []

    def bridge(code: str) -> str:
        sent.append(code)
        return ''

    fake_bridge(monkeypatch, bridge)
    with pytest.raises(server.ToolError) as error:
        server.sweep_param('n1', 'scale', [])
    assert 'values' in str(error.value) and not sent


@pytest.mark.parametrize('content', [None, 'not xml at all'])
def test_diff_graph_explains_a_missing_or_unreadable_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, content: str | None
) -> None:
    # REVIEW.md SRV-30: against='/missing.sbs' raised a raw FileNotFoundError (or ParseError)
    ref = tmp_path / 'other.sbs'
    if content is not None:
        ref.write_text(content)
    patch_server(monkeypatch, '_copy_package', lambda graph, path: {'GRAPH': 'Mat', 'ADDRESS': 'pkg:///Mat'})
    with pytest.raises(server.ToolError) as error:
        server.diff_graph('Mat', against=str(ref))
    assert str(ref) in str(error.value)


@pytest.mark.skipif(not (server.SBSCOOKER and server.SBSRENDER), reason='needs sbscooker/sbsrender')
def test_render_sbs_keeps_every_graphs_maps_when_names_repeat(tmp_path: Path) -> None:
    # REVIEW.md SRV-26: without `graph`, every graph rendered as {outputNodeName}, so two graphs with
    # an output of the same name wrote one file and the count said 1
    out = tmp_path / 'maps'
    text = server.render_sbs(os.path.join(ROOT, 'tests', 'unit', 'fixtures', 'two_graphs_same_output.sbs'), str(out))
    assert sorted(os.listdir(out)) == ['first_output.png', 'second_output.png'], text
    assert 'Rendered 2 file(s)' in text


def test_every_server_module_is_loaded_and_re_exported() -> None:
    # a module missing from server_tools.MODULES would be left out of server.py's re-exports (and of
    # patch_server); one never imported would register none of its tools
    import server_tools

    folder = os.path.dirname(server_tools.__file__)
    files = sorted(f[:-3] for f in os.listdir(folder) if f.endswith('.py') and f != '__init__.py')
    assert sorted(m.__name__.split('.')[-1] for m in server_tools.MODULES) == files
    _, tools = _tools()
    assert all(callable(getattr(server, name, None)) for name in tools), 'tools not re-exported by server.py'


def test_tools_returning_images_have_no_output_schema() -> None:
    """MCP renders a result as content blocks (text + images) only when the return annotation names
    the content types: `-> list[Any]` made it dump sweep_param's image as structured data, which
    failed for every call; `-> list[str | Image]` keeps it content."""
    from mcp.server.mcpserver import Image

    from server_tools.core import server as mcp_server

    tools = asyncio.run(mcp_server.list_tools())
    returning_images = [t for t in tools if 'Image' in repr(getattr(server, t.name).__annotations__.get('return'))]
    assert {'sweep_param', 'compare_to_reference', 'preview_node'} <= {t.name for t in returning_images}
    for t in returning_images:
        assert t.output_schema is None, '%s returns images but gets structured output' % t.name
    # and a result of such a tool converts to text and image blocks
    tool = mcp_server._tool_manager.get_tool('sweep_param')
    assert tool is not None
    image = Image(data=b'\x89PNG\r\n\x1a\n', format='png')
    result = tool.fn_metadata.convert_result(['text', image])
    assert isinstance(result, CallToolResult) and result.structured_content is None
    assert [b.type for b in result.content] == ['text', 'image']


def test_every_tools_graph_can_be_left_out_except_open_graphs(monkeypatch: pytest.MonkeyPatch) -> None:
    # REVIEW.md SRV-53: with no graph given, a tool works on the one in the editor, and export_outputs asked for one.
    # open_graph is the one exception: it opens the graph it is given
    import inspect

    from server_tools.core import server as mcp_server

    tools = asyncio.run(mcp_server.list_tools())
    signatures = {t.name: inspect.signature(getattr(server, t.name)).parameters for t in tools}
    with_graph = {name: p['graph'] for name, p in signatures.items() if 'graph' in p}
    assert len(with_graph) >= 20  # the check still sees them
    assert {n for n, p in with_graph.items() if p.default is inspect.Parameter.empty} == {'open_graph'}
    sent: list[str] = []

    def bridge(code: str) -> str:
        sent.append(code)
        return 'ok'

    fake_bridge(monkeypatch, bridge)
    server.export_outputs('/tmp/renders')
    assert "export_outputs(None, '/tmp/renders'," in sent[-1]


def _helpers_table(name: str) -> dict[str, tuple[str, ...]]:
    """A table of the helpers, op -> fields (batch.py's _OP_FIELDS, _NODE_FIELDS, _NAME_FIELDS), read from their
    source."""
    import ast

    block = re.search(r'^%s[^=]*= (\{.*?\n\})' % name, designer_helpers.source(), re.S | re.M)
    assert block is not None, 'no %s table in batch.py' % name
    return cast(dict[str, tuple[str, ...]], ast.literal_eval(block.group(1)))


def test_the_op_fields_are_the_ones_each_op_reads() -> None:
    # REVIEW.md HLP-62: the table the pre-check refuses by can't drift from what the ops use
    assert {k: set(v) for k, v in _helpers_table('_OP_FIELDS').items()} == _dispatched_ops()


def test_the_fields_an_op_needs_are_those_it_reads_with_no_default() -> None:
    # REVIEW.md HLP-430: one read as op['...'] and not checked first fails as a KeyError, the ops before it run
    needs, node_fields, named = (_helpers_table(t) for t in ('_NEEDS', '_NODE_FIELDS', '_NAME_FIELDS'))
    read = {}
    for kind, code in _op_branches().items():
        guarded = re.findall(r"if op\.get\('(\w+)'\)", code)  # the ref, read only when the op gives one
        always = {*re.findall(r"op\['(\w+)'\]", code), *named.get(kind, ())[:1]} - set(guarded)
        # with a refusal of their own: the nodes, and a move's position
        read[kind] = always - set(node_fields[kind]) - ({'position'} if kind == 'move' else set())
    assert {k: set(v) for k, v in needs.items()} == {k: v for k, v in read.items() if v}


def test_the_self_test_passes_no_field_an_op_doesnt_take() -> None:
    # how from_output went unnoticed (TST-113)
    allowed = _helpers_table('_OP_FIELDS')
    # kinds outside the table are the self-test's own unknown-op checks
    passed = {k: v for k, v in _selftest_op_fields().items() if k in allowed}
    wrong = {k: sorted(v - set(allowed[k])) for k, v in passed.items() if v - set(allowed[k])}
    # the ones on purpose: the self-test's batch/checks.py and layout/checks.py checks that such a field is refused
    assert wrong == {'add': ['postion'], 'add_frame': ['colour']}, (
        'op fields no op takes, in tests/test_all_tools/: %s' % (wrong)
    )


def _sent_by_script(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, source: str, args: dict[str, Json] | None
) -> tuple[str, Json]:
    """What run_designer_script sends for this script, and the ARGS that text defines."""
    sent: list[str] = []

    def bridge(code: str) -> str:
        sent.append(code)
        return 'ok'

    fake_bridge(monkeypatch, bridge)
    script = tmp_path / 'probe.py'
    script.write_text(source, encoding='utf-8')
    server.run_designer_script(str(script), args=args)
    scope: dict[str, object] = {}
    exec(sent[0].split('\n', 1)[0], scope)
    return sent[0], cast(Json, scope['ARGS'])  # the first line sets ARGS with json.loads


def test_run_designer_script_passes_args(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    args: dict[str, Json] = {'name': 'it\'s "quoted" → é', 'ids': [1, 2.5, None, True], 'nested': {'a': 'b\nc'}}
    _, received = _sent_by_script(monkeypatch, tmp_path, 'print(1)\n', args)
    assert received == args


def test_run_designer_script_args_default_to_empty(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _, received = _sent_by_script(monkeypatch, tmp_path, 'print(1)\n', None)
    assert received == {}


def test_run_designer_script_args_leave_the_script_text_alone(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The script is compiled on its own, so the line numbers in its tracebacks stay its own."""
    source = 'first = 1\nraise ValueError("line 2")\n'
    code, _ = _sent_by_script(monkeypatch, tmp_path, source, {'a': 1})
    assert repr(source) in code


def test_the_fallback_client_sends_no_args() -> None:
    """GUIDE.md: a script reading ARGS runs through the MCP tool, not client/sd_run.py (REVIEW.md SRV-62)."""
    assert 'ARGS' not in read('client', 'sd_run.py')
    assert 'no `ARGS`' in guide_md()


# The JSON parameters' schemas, as agents saw them before the parameters were typed as pydantic's JsonValue, which
# would describe each nested value (ROADMAP item 98). The test adds beside them the description each one's annotation
# gives.
_PINNED: dict[tuple[str, str], dict[str, Json]] = {
    ('apply_edits', 'ops'): {
        'items': {'additionalProperties': True, 'type': 'object'},
        'title': 'Ops',
        'type': 'array',
    },
    ('sweep_param', 'values'): {'items': {}, 'title': 'Values', 'type': 'array'},
    ('run_designer_script', 'args'): {
        'anyOf': [{'additionalProperties': True, 'type': 'object'}, {'type': 'null'}],
        'default': None,
        'title': 'Args',
    },
}


@pytest.mark.parametrize(('tool', 'name'), list(_PINNED), ids=['%s.%s' % key for key in _PINNED])
def test_the_json_parameters_keep_the_schemas_agents_saw(tool: str, name: str) -> None:
    # REVIEW.md TST-485: the schemas were said to be pinned, with no test
    _tools()
    assert PROPERTIES[tool][name] == {**_PINNED[(tool, name)], 'description': _described(tool, name)}


# The parameters that take a fixed number of values (their descriptions), and the least and most their schemas allow; for a
# list of such items, those of each item; and the array parameters that take any number (REVIEW.md SRV-177)
_FIXED: dict[tuple[str, str], tuple[int, int, str]] = {  # (least, most, the values' JSON type)
    ('analyze_reference', 'reference_region'): (4, 4, 'integer'),
    ('arrange_graph', 'spacing'): (2, 2, 'number'),
    ('compare_to_reference', 'region'): (4, 4, 'integer'),
    ('compare_to_reference', 'reference_region'): (4, 4, 'integer'),
    ('fit_to_reference', 'region'): (4, 4, 'integer'),
    ('fit_to_reference', 'reference_region'): (4, 4, 'integer'),
    ('node_stats', 'region'): (4, 4, 'integer'),
    ('open_graph', 'rect'): (4, 4, 'number'),
    ('preview_maps', 'crop'): (4, 4, 'integer'),
    ('preview_node', 'crop'): (4, 4, 'number'),
    ('screenshot_designer', 'crop'): (4, 4, 'number'),
    ('screenshot_designer', 'orbit'): (2, 2, 'number'),
    ('screenshot_designer', 'pan'): (2, 2, 'number'),
    ('screenshot_designer', 'reference_region'): (4, 4, 'integer'),
    ('sweep_param', 'region'): (4, 4, 'integer'),
    ('sweep_param', 'reference_region'): (4, 4, 'integer'),
}
_FIXED_ITEMS: dict[tuple[str, str], tuple[int, int, str]] = {  # the same, of each item
    ('node_stats', 'points'): (2, 2, 'integer'),
    ('set_link_display', 'links'): (2, 2, 'string'),
}
_A_VALUE: dict[str, Json] = {'integer': 1, 'number': 1, 'string': 'a'}  # one of each JSON type
_ANY_LENGTH = {
    ('apply_edits', 'ops'),
    ('arrange_graph', 'node_ids'),
    ('describe_graph', 'node_ids'),
    ('export_outputs', 'outputs'),
    ('fit_to_reference', 'parameters'),
    ('node_stats', 'steps'),
    ('open_graph', 'node_ids'),
    ('preview_maps', 'names'),
    ('render_sbs', 'outputs'),
    ('set_function', 'changes'),
    ('set_link_display', 'from_nodes'),
    ('sweep_param', 'values'),
}


def _arrays(schema: Json) -> list[dict[str, Json]]:
    """The array forms a parameter's schema allows, its null left out."""
    assert isinstance(schema, dict)
    forms = schema.get('anyOf', [schema])
    assert isinstance(forms, list)
    return [f for f in forms if isinstance(f, dict) and f.get('type') == 'array']


def _bounds(array: dict[str, Json]) -> tuple[Json, Json, Json]:
    """The least and most items an array schema allows, None where it sets none, and its items' JSON type."""
    items = array.get('items')
    return array.get('minItems'), array.get('maxItems'), items.get('type') if isinstance(items, dict) else None


def test_every_array_parameter_says_how_many_values_it_takes() -> None:
    """A new parameter of a fixed number of values typed `list[...]` would let any number through (REVIEW.md SRV-177):
    each array parameter is one of the three kinds above, and those taking any number say no bound."""
    _tools()
    arrays = {(tool, name) for tool, params in PROPERTIES.items() for name, s in params.items() if _arrays(s)}
    assert arrays == set(_FIXED) | set(_FIXED_ITEMS) | _ANY_LENGTH
    assert all(_bounds(a)[:2] == (None, None) for key in _ANY_LENGTH for a in _arrays(PROPERTIES[key[0]][key[1]]))


@pytest.mark.parametrize(('tool', 'name'), list(_FIXED), ids=['%s.%s' % key for key in _FIXED])
def test_a_parameter_of_a_fixed_length_says_it_in_its_schema(tool: str, name: str) -> None:
    _tools()
    assert [_bounds(a) for a in _arrays(PROPERTIES[tool][name])] == [_FIXED[(tool, name)]]


@pytest.mark.parametrize(('tool', 'name'), list(_FIXED_ITEMS), ids=['%s.%s' % key for key in _FIXED_ITEMS])
def test_a_list_of_items_of_a_fixed_length_says_it_in_its_schema(tool: str, name: str) -> None:
    _tools()
    (array,) = _arrays(PROPERTIES[tool][name])
    items = array.get('items')
    assert (
        _bounds(array)[:2] == (None, None) and isinstance(items, dict) and _bounds(items) == _FIXED_ITEMS[(tool, name)]
    )


# What each of those tools needs besides the parameter tested
_REQUIRED: dict[str, dict[str, Json]] = {
    'analyze_reference': {'reference_path': 'r.png'},
    'arrange_graph': {},
    'compare_to_reference': {'node_id': 'n', 'reference_path': 'r.png'},
    'fit_to_reference': {'parameters': [], 'reference_path': 'r.png', 'view_node': 'n'},
    'node_stats': {'node_id': 'n'},
    'open_graph': {'graph': 'g'},
    'preview_maps': {'map_dir': '.'},
    'preview_node': {'node_id': 'n'},
    'screenshot_designer': {},
    'set_link_display': {},
    'sweep_param': {'node_id': 'n', 'param': 'p', 'values': [1]},
}


def _wrong_counts() -> list[tuple[str, str, Json]]:
    """(tool, parameter, value) for each parameter of a fixed number of values: one value too few and one too many; for a
    list of such items, one item of each. The schema tests read only the published schema, and the tuple type alone
    refuses (REVIEW.md TST-535)."""
    cases: list[tuple[str, str, Json]] = []
    for (tool, name), (least, most, kind) in _FIXED.items():  # values of the right type: refused for their number
        for n in (least - 1, most + 1):
            values: list[Json] = [_A_VALUE[kind]] * n
            cases.append((tool, name, values))
    for (tool, name), (least, most, kind) in _FIXED_ITEMS.items():
        for n in (least - 1, most + 1):
            items: list[Json] = [[_A_VALUE[kind]] * n]
            cases.append((tool, name, items))
    return cases


_WRONG_COUNTS = _wrong_counts()


@pytest.mark.parametrize(
    ('tool', 'name', 'value'), _WRONG_COUNTS, ids=['%s.%s=%s' % (t, n, json.dumps(v)) for t, n, v in _WRONG_COUNTS]
)
def test_a_wrong_number_of_values_is_refused_before_anything_reaches_designer(
    sent: list[str], tool: str, name: str, value: Json
) -> None:
    """The schema refuses it with a message naming the parameter. Read in the tool, `for x, y in points` refused a point
    of 3 with 'too many values to unpack', which didn't say what was wrong (REVIEW.md SRV-177)."""
    with pytest.raises(server.ToolError, match=r'validation error(.|\n)*%s' % name):
        call_tool(tool, {**_REQUIRED[tool], name: value})
    assert sent == []


_BOXES = [key for key, (_, _, kind) in _FIXED.items() if kind == 'integer']  # the [x0, y0, x1, y1] in pixels


@pytest.mark.parametrize('box', [[10, 0, 10, 5], [100, 300, 200, 200], [-9, 0, 0, 5]], ids=str)
@pytest.mark.parametrize(('tool', 'name'), _BOXES, ids=['%s.%s' % key for key in _BOXES])
def test_a_box_that_is_empty_at_any_size_is_refused_before_designer(
    sent: list[str], tool: str, name: str, box: list[Json]
) -> None:
    """The second one is an x, a y, a width and a height. A region so given cost a search ten computes before its refusal
    (REVIEW.md SRV-379). One outside the output needs the output's size."""
    what_to_give = 'two corners, not a width and a height: x1 greater than x0 and than 0, y1 greater than y0 and than 0'
    says = re.escape('%s holds no pixel: give %s' % (box, what_to_give))
    with pytest.raises(server.ToolError, match=r'%s(.|\n)*%s' % (name, says)):
        call_tool(tool, {**_REQUIRED[tool], name: box})
    assert sent == []


@pytest.mark.parametrize(('tool', 'name'), list(_FIXED), ids=['%s.%s' % key for key in _FIXED])
def test_an_empty_array_is_taken_as_not_given(tool: str, name: str) -> None:
    """A client filling optional fields with empty values sends [] for one it doesn't give: main took it so (`if region:`),
    and the tuple types refused it (REVIEW.md SRV-178; SRV-147 for strings)."""
    found = server.server._tool_manager.get_tool(tool)
    assert found is not None
    arguments = found.fn_metadata.arg_model.model_validate({'guide_code': 'x', **_REQUIRED[tool], name: []})
    assert getattr(arguments, name) is None


@pytest.mark.parametrize(
    ('arguments', 'sent_as'),
    [
        ({'frame': ''}, 'None, None, None, None, None'),
        ({'node_ids': ['a', 'b'], 'frame': ''}, "None, ['a', 'b'], None, None, None"),
        ({'node_id': '', 'node_ids': [], 'frame': 'Shape'}, "None, None, 'Shape', None, None"),
        ({'function': '', 'frame': 'Shape'}, "None, None, 'Shape', None, None"),
        ({'function': 'paint', 'node_id': '7'}, "'7', None, None, None, 'paint'"),
    ],
    ids=['an empty frame', 'nodes and an empty frame', 'a frame and empty others', 'an empty function', 'a function'],
)
def test_open_graph_sends_an_empty_choice_as_not_given(
    sent: list[str], arguments: dict[str, Json], sent_as: str
) -> None:
    """'' or [] for node_id, node_ids or frame is not given, as the check of one choice counts it (SRV-147's rule): the
    helper took frame='' as a frame titled '' and refused it (REVIEW.md SRV-180)."""
    call_tool('open_graph', {'graph': 'g', **arguments})
    assert sent and sent[0].rstrip('\n').endswith("open_graph('g', %s)" % sent_as), sent[-1:]


def test_open_graph_refuses_a_nodes_function_before_designer(sent: list[str]) -> None:
    """Designer's editor opens a node's graph for its function (the functions category's facts): the refusal names
    describe_graph, which reads it, with the graph (REVIEW.md SRV-207), and nothing reaches Designer."""
    with pytest.raises(server.ToolError) as raised:
        server.open_graph('g', node_id='7', parameter='perpixel')
    assert "describe_graph(graph='g', node_id='7', parameter='perpixel')" in str(raised.value)
    assert "openResourceInEditor opens the node's graph" in str(raised.value)
    assert sent == []


@pytest.mark.parametrize(
    ('function', 'says'),
    [
        (
            None,
            "Designer's editor can't open a node's function: openResourceInEditor opens the node's graph instead. "
            "describe_graph(graph='g', node_id=<the node's id>, parameter='perpixel') shows it, or the user "
            'opens it in Designer.',
        ),
        ('paint', "parameter is a node's: a function graph has none."),
    ],
    ids=['no node', 'a function graph'],
)
def test_open_graph_refuses_a_parameter_with_no_node_in_one_answer(
    sent: list[str], function: str | None, says: str
) -> None:
    # REVIEW.md SRV-202: its refusal of a node's function named describe_graph(node_id=None, ...), which is refused too.
    # SRV-206: "give node_id too" sent the agent to that refusal of a node's function
    with pytest.raises(server.ToolError) as raised:
        server.open_graph('g', parameter='perpixel', function=function)
    assert str(raised.value) == says and sent == []


@pytest.mark.parametrize(
    ('arguments', 'sent_as'),
    [
        ({}, "describe_graph('g', None, False, 400)"),
        ({'node_id': '7'}, "describe_function('g', '7', None, None, None, 400)"),
        (
            {'node_id': '7', 'parameter': 'leveloutlow'},
            "describe_function('g', '7', 'leveloutlow', None, None, 400)",
        ),
        ({'function': 'paint', 'node_ids': ['3']}, "describe_function('g', None, None, 'paint', ['3'], 400)"),
        ({'node_id': '7', 'list_nodes': True, 'limit': 5}, "describe_function('g', '7', None, None, None, 5)"),
        ({'function': 'paint', 'list_nodes': True}, "describe_function('g', None, None, 'paint', None, 400)"),
        ({'node_id': '', 'function': ''}, "describe_graph('g', None, False, 400)"),
        ({'selected': True}, "describe_selected('g', False, 400)"),
        ({'selected': True, 'include_params': True, 'limit': 5}, "describe_selected('g', True, 5)"),
        ({'selected': True, 'node_ids': [], 'node_id': '', 'function': ''}, "describe_selected('g', False, 400)"),
        ({'frame': 'Arches'}, "describe_frame('g', 'Arches', False, 400)"),
        ({'frame': 'Arches', 'include_params': True, 'limit': 5}, "describe_frame('g', 'Arches', True, 5)"),
        ({'upstream_of': '12'}, "describe_upstream('g', '12', None, False, 400)"),
        (
            {'upstream_of': '12', 'depth': 2, 'include_params': True, 'limit': 5},
            "describe_upstream('g', '12', 2, True, 5)",
        ),
        ({'frame': '', 'upstream_of': '', 'node_ids': ['3']}, "describe_graph('g', ['3'], False, 400)"),
        ({'summary': True}, "describe_summary('g', 400)"),
        ({'summary': True, 'limit': 5}, "describe_summary('g', 5)"),
        ({'summary': True, 'frame': '', 'node_ids': [], 'depth': None}, "describe_summary('g', 400)"),
    ],
    ids=[
        'the graph',
        "a processor's function",
        "a parameter's function",
        'a function graph',
        "a processor's function and its nodes, with a limit",
        'a function graph and its nodes',
        'empty ones',
        "the editor's selection",
        'the selection with its parameters and a limit',
        'the selection with empty ones',
        'a frame',
        'a frame with its parameters and a limit',
        'what feeds a node',
        'what feeds a node, a few steps back, with its parameters and a limit',
        'an empty frame and node to walk from',
        'a summary',
        'a summary with a limit',
        'a summary with empty ones',
    ],
)
def test_describe_graph_sends_the_function_it_shows(sent: list[str], arguments: dict[str, Json], sent_as: str) -> None:
    call_tool('describe_graph', {'graph': 'g', **arguments})
    assert sent and undone(sent[0]).rstrip('\n').endswith(sent_as), sent[-1:]


@pytest.mark.parametrize(
    ('node_id', 'parameter', 'function', 'says'),
    [
        (
            '7',
            None,
            'paint',
            "Give node_id, for a node's function, or function, for a function graph of the package, not both.",
        ),
        (None, 'perpixel', 'paint', "parameter is a node's: a function graph has none."),
        (None, 'perpixel', None, "parameter is a node's: give node_id too."),
    ],
    ids=['both', 'a parameter for a function graph', 'a parameter alone'],
)
def test_describe_graph_refuses_a_function_named_two_ways_before_designer(
    sent: list[str], node_id: str | None, parameter: str | None, function: str | None, says: str
) -> None:
    with pytest.raises(server.ToolError) as raised:
        server.describe_graph('g', node_id=node_id, parameter=parameter, function=function)
    assert str(raised.value) == says and sent == []


def test_selected_says_a_selected_link_is_not_read() -> None:
    # REVIEW.md SRV-243: with only a link selected, the result says nothing is (a link is in neither getter: GUIDE.md,
    # Designer UI, its designer facts check)
    assert "A selected link isn't read." in _described('describe_graph', 'selected')


FRAME_ALONE = (
    'frame lists the nodes in one frame, so it takes no node_ids, node_id, parameter, function, upstream_of, selected '
    'or summary.'
)
UPSTREAM_ALONE = (
    'upstream_of lists one node and the nodes feeding it, so it takes no node_ids, node_id, parameter, function, '
    'frame, selected or summary.'
)
SELECTED_ALONE = (
    "selected lists the nodes selected in Designer's editor, so it takes no node_ids, node_id, parameter, function, "
    'frame, upstream_of or summary.'
)
SUMMARY_ALONE = (
    'summary gives an overview of the graph instead of its nodes, so it takes no node_ids, node_id, parameter, '
    'function, include_params, frame, upstream_of or selected.'
)
DEPTH_ALONE = 'depth counts the steps back from upstream_of: give upstream_of, or leave depth out.'
LIST_NODES_ALONE = (
    "list_nodes lists a function's nodes after its text: give node_id or function, or leave list_nodes out."
)
LIST_NODES_OR_NODE_IDS = (
    "Give list_nodes, for every node after the function's text, or node_ids, for only the nodes asked for, not both."
)
NAMED: dict[str, Json] = {'node_ids': ['3'], 'node_id': '7', 'parameter': 'perpixel', 'function': 'paint'}
OTHER_WAYS: dict[str, Json] = {**NAMED, 'selected': True, 'summary': True}
NOT_WITH_A_FRAME: dict[str, Json] = {**OTHER_WAYS, 'upstream_of': '12'}
NOT_WITH_THE_SELECTION: dict[str, Json] = {**NAMED, 'summary': True}
NOT_WITH_A_SUMMARY: dict[str, Json] = {**NAMED, 'include_params': True}


@pytest.mark.parametrize(
    ('arguments', 'says'),
    [
        *(({'frame': 'Arches', name: value}, FRAME_ALONE) for name, value in NOT_WITH_A_FRAME.items()),
        *(({'upstream_of': '12', name: value}, UPSTREAM_ALONE) for name, value in OTHER_WAYS.items()),
        *(({'selected': True, name: value}, SELECTED_ALONE) for name, value in NOT_WITH_THE_SELECTION.items()),
        *(({'summary': True, name: value}, SUMMARY_ALONE) for name, value in NOT_WITH_A_SUMMARY.items()),
        ({'depth': 2}, DEPTH_ALONE),
        ({'depth': 2, 'upstream_of': ''}, DEPTH_ALONE),
        ({'depth': 2, 'summary': True}, DEPTH_ALONE),
        ({'list_nodes': True}, LIST_NODES_ALONE),
        ({'list_nodes': True, 'node_id': '', 'function': ''}, LIST_NODES_ALONE),
        ({'list_nodes': True, 'node_ids': ['3']}, LIST_NODES_ALONE),
        ({'list_nodes': True, 'node_id': '7', 'node_ids': ['3']}, LIST_NODES_OR_NODE_IDS),
        ({'list_nodes': True, 'function': 'paint', 'node_ids': ['3']}, LIST_NODES_OR_NODE_IDS),
    ],
    ids=[
        *('a frame with %s' % name for name in NOT_WITH_A_FRAME),
        *('a walk with %s' % name for name in OTHER_WAYS),
        *('the selection with %s' % name for name in NOT_WITH_THE_SELECTION),
        *('a summary with %s' % name for name in NOT_WITH_A_SUMMARY),
        'depth alone',
        'depth with an empty upstream_of',
        'depth with a summary',
        'list_nodes alone',
        'list_nodes with an empty node_id and function',
        "list_nodes with a graph's node_ids",
        "list_nodes with a node's function and node_ids",
        'list_nodes with a function graph and node_ids',
    ],
)
def test_describe_graph_refuses_a_way_mixed_with_another_before_designer(
    sent: list[str], arguments: dict[str, Json], says: str
) -> None:
    # each way of choosing what to list stays alone. parameter alone with one is refused so too, not sent to "give
    # node_id too", which is checked next
    with pytest.raises(server.ToolError) as raised:
        call_tool('describe_graph', {'graph': 'g', **arguments})
    assert str(raised.value) == 'Error executing tool describe_graph: ' + says
    assert sent == []


def test_describe_graph_refuses_a_depth_below_1_before_designer(sent: list[str]) -> None:
    # the schema refuses it, naming the parameter and its minimum, which the agent sees in the schema too
    with pytest.raises(server.ToolError, match=r'validation error(.|\n)*depth(.|\n)*greater than or equal to 1'):
        call_tool('describe_graph', {'graph': 'g', 'upstream_of': '12', 'depth': 0})
    assert sent == []


# A key no parameter of any tool is close to
NO_SUCH_KEY = 'xyzzy'


@pytest.mark.parametrize('tool', sorted(HINTS))
def test_an_argument_a_tool_doesnt_have_is_refused_before_designer(ran: list[str], tool: str) -> None:
    """The arguments' validation used to drop a key no parameter has, so a misspelled option was never given and the
    call ran without it (ROADMAP item 132). The refusal names the tool's parameters, as its schema lists them."""
    _tools()
    with pytest.raises(server.ToolError) as raised:
        call_tool(tool, {NO_SUCH_KEY: 1})
    assert str(raised.value) == (
        'Error executing tool %s: no parameter %r: nothing was sent to Designer. Its parameters: %s.'
        % (tool, NO_SUCH_KEY, ', '.join(PROPERTIES[tool]) or 'none')
    )
    assert ran == []


def test_a_misspelled_argument_is_refused_with_its_close_match(sent: list[str]) -> None:
    _tools()
    with pytest.raises(server.ToolError) as raised:
        call_tool('describe_graph', {'graph': 'g', 'sumary': True})
    assert str(raised.value) == (
        "Error executing tool describe_graph: no parameter 'sumary' (did you mean 'summary'?): nothing was sent to "
        'Designer. Its parameters: %s.' % ', '.join(PROPERTIES['describe_graph'])
    )
    assert sent == []


def test_several_arguments_a_tool_doesnt_have_are_named_together(sent: list[str]) -> None:
    # one refusal for them all, in the call's order, rather than one round trip each
    _tools()
    arguments: dict[str, Json] = {'sumary': True, 'graph': 'g', NO_SUCH_KEY: 1, 'nodeid': 'n'}
    with pytest.raises(server.ToolError) as raised:
        call_tool('describe_graph', arguments)
    assert str(raised.value) == (
        "Error executing tool describe_graph: no parameters 'sumary' (did you mean 'summary'?), %r and 'nodeid' (did "
        "you mean 'node_id'?): nothing was sent to Designer. Its parameters: %s."
        % (NO_SUCH_KEY, ', '.join(PROPERTIES['describe_graph']))
    )
    assert sent == []


def test_an_unknown_tool_keeps_the_sdks_error(sent: list[str]) -> None:
    # the check of the arguments knows only the tools _tool() registered, and leaves any other name to the SDK
    with pytest.raises(server.ToolError) as raised:
        call_tool('no_such_tool', {NO_SUCH_KEY: 1})
    assert str(raised.value) == 'Unknown tool: no_such_tool'
    assert sent == []
