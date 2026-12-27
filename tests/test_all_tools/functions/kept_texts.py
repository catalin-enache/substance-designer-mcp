"""The text a function was built from, kept in its own graph and shown by describe_graph (ROADMAP item 154), and the
comments made by hand there:
- check_the_text_a_function_was_built_from_comes_back, in each kind of function. The functions it gives set_function and
  set_fx_map are TEXT_CASES. Each has a comment, a blank line, a list and a loop, none of which its nodes give back,
  but the one that only calls the function graph;
- check_a_callers_text_is_shown_to_be_corrected, once the function graph it calls got an input;
- check_a_function_graph_renamed_shows_the_text_it_was_built_from;
- check_function_graphs_built_under_one_identifier_compute_apart."""

import json
import os
import re
from collections.abc import Mapping
from textwrap import dedent
from typing import TypedDict, cast

from fx_map_list import FxMap

from project_constants import Json
from test_all_tools.common import (
    Ctx,
    Ops,
    ToolArgs,
    check,
    designer_script,
    near,
    opened_again,
    pixel_values,
    refs,
    refused,
    text,
)
from test_all_tools.functions.cases import (
    COLUMNS,
    GREY,
    TINT,
    Case,
    Cases,
    columns,
    compute_what_python_does,
    maps_are_pythons,
    shown_by_outputs,
    wrong_maps,
)
from test_all_tools.functions.results import PER_PIXEL, QUADRANT_OPACITY, expression_shown

FADE = dedent("""\
    # halves x, then takes a fifth off: each only below k
    steps = [0.5, 0.8]
    left = x

    for i in range(len(steps)):
        left = left * steps[i] if i < k else left
    left
    """)
PIXELS = [
    Case(
        'across',
        "a Pixel Processor's function",
        """
        # the marks' weights: "light" < 'dark' & <b>é</b>
        weights = [0.1, 0.25, 0.4]
        total = 0.0

        for i in range(len(weights)):
            total = total + weights[i] * $pos.x  # each across the tile
        total
        """,
        lambda x, y: 0.75 * x,
    ),
    Case('called', 'a function graph', 'fade($pos.y, 1)', lambda x, y: y / 2),
]
IN_A_VALUE = Case(
    'value',
    "a Value Processor's function",
    """
    # no pixel to read here
    marks = [0.2, 0.3]
    total = 0.0

    for i in range(2):
        total = total + marks[i] * float(i + 1)  # 0.2 + 0.6
    total
    """,
    lambda x, y: 0.8,
)
ON_A_PARAMETER = Case(
    'parameter',
    "a parameter's function",
    """
    # the mean of two channels
    shares = [tint.x, tint.y]
    total = 0.0

    for i in range(len(shares)):
        total = total + shares[i] * 0.5
    float4(total, total, total, 1)
    """,
    lambda x, y: (TINT[0] + TINT[1]) / 2,
)
OPACITY = dedent("""\
    # darker to the right
    steps = [0.1, 0.05]
    total = 0.9

    for i in range(2):
        total = total - steps[i] * $number
    float4(0, 0, 0, total)
    """)
IN_AN_FX_MAP = Case('fx_map', 'a function inside an FX-Map', OPACITY, lambda x, y: 0.9 - 0.15 * int(x * COLUMNS))
TEXT_CASES = Cases(
    graph='mcp_selftest_texts',
    functions={'fade': ({'x': 'float', 'k': 'int'}, FADE)},
    pixels=PIXELS,
    value=IN_A_VALUE,
    parameter=ON_A_PARAMETER,
    in_fx_map=IN_AN_FX_MAP,
)
# the line of a text that no longer compiles to the nodes, a pattern: on a node's function or a function graph, then
# inside an FX-Map
OUTDATED = 'The text it was built from is kept in it, but no longer compiles%s'
OUTDATED_INSIDE = r'%s\.opacity: the text its function was built from no longer compiles%s'
# each line's end: the text gives other nodes, and isn't shown, or the compiler refuses it, and it is shown to be
# corrected: for a graph input `total` added since, or for an input the function graph it calls got since
OTHER_NODES = r" to (?:these|its) nodes, so it isn't shown\."
CORRECT = (
    r': line \d+, column \d+: %s\. Correct the text shown before giving it back\. Whether the nodes were changed by hand '
    r"since can't be told until it compiles\."
)
REFUSED = CORRECT % '`total` is a graph input: bind another name'
# then why no other text is shown, as a loop isn't written back from its nodes, and those nodes
NODES_LISTED = r"\nIts nodes follow, as set_function's expression can't write node \d+ \(\w+\): .*\n(?:.*\n)*\d+ while "
NOTE = 'a note made by hand\non two lines'
ON_NODE = 'a note made by hand on a node'
KEPT_ONE = '; kept 1 comment of nodes it replaced, on no node now'  # what a build's result says of it
AS_LIST = "its graph as set_fx_map's node list:\n"  # the line before an FX-Map's node list


type Comment = tuple[str, float, float, bool]  # its text, its left, its top, and whether it is a node's


class Held(TypedDict):
    """A function's comments, as designer_scripts/kept_comments.py prints them, and its lowest node's centre, down."""

    lowest: float
    comments: list[Comment]


async def check_the_text_a_function_was_built_from_comes_back(ctx: Ctx) -> None:
    """describe_graph shows each function of TEXT_CASES as the text set_function or set_fx_map was given, its comments,
    blank lines, names, list and loop kept, once built, and once its package is saved, closed and loaded again.
    compute_what_python_does has rendered them, in Designer and cooked: each computes what its text says. Two comments
    made by hand in each function, one of them on its output node, show in no diff.
    - A graph input added under a name the texts bind has each text shown to be corrected, but the function graph's,
      which reads its own inputs. A line gives the compiler's reason (REVIEW.md SRV-403, SRV-411).
    - A constant changed by hand hides the text: a line says so. The nodes follow it, or an FX-Map's list keeps them,
      as a loop's nodes have no other text.
    - Each text given back shows again, computes the same, and leaves one comment of the tools', below the nodes, and
      the two made by hand where they were, both free, as the node of one was replaced (HLP-413). The result of the
      call says so of that one (HLP-415).
    - undo_edits takes back another text in one step a call. The first one shows again, alone, and a comment made by
      hand on a node is on it again."""
    c, graph = ctx.c, {'graph': TEXT_CASES.graph}
    nodes = await compute_what_python_does(ctx, TEXT_CASES)
    if nodes is None:
        return
    fx_map: ToolArgs = {'node_id': nodes['fx_map'], **graph}

    async def fx_list() -> tuple[str, FxMap]:
        """describe_graph of the FX-Map, and the node list it shows."""
        t = text(await c('describe_graph', fx_map))
        return t, node_list(t)

    t, copies = await fx_list()
    column = copies['nodes'].get(str(copies['root']), {}).get('repeated')
    if not isinstance(column, str):
        check('describe_graph', 'the FX-Map shows its node list', False, t)
        return
    # where each function but the FX-Map's is, and its text
    givens: dict[str, tuple[ToolArgs, str]] = {
        PIXELS[0].label: ({'node_id': nodes['across'], 'parameter': 'perpixel'}, dedent(PIXELS[0].source)),
        PIXELS[1].label: ({'function': 'fade'}, FADE),
        IN_A_VALUE.label: ({'node_id': nodes['vp'], 'parameter': 'function'}, dedent(IN_A_VALUE.source)),
        ON_A_PARAMETER.label: (
            {'node_id': nodes['parameter'], 'parameter': 'outputcolor'},
            dedent(ON_A_PARAMETER.source),
        ),
    }
    texts = {label: given for label, (_, given) in givens.items()} | {IN_AN_FX_MAP.label: OPACITY}
    places: dict[str, ToolArgs] = {
        **{label: where for label, (where, _) in givens.items()},
        IN_AN_FX_MAP.label: {'node_id': nodes['fx_map'], 'inner': column, 'parameter': 'opacity'},
    }

    async def shows(when: str, lost: str | None = None, but: str = '') -> None:
        """Checks that each function shows its text, whole, with no line before it. With `lost`, an end of the lines
        OUTDATED and OUTDATED_INSIDE, checks that each says so and why, and shows its text for REFUSED alone: all but
        the function `but`."""
        for label, (where, given) in givens.items():
            t = text(await c('describe_graph', {**where, **graph}))
            whole = expression_shown(t) == given and 'Setting the expression' not in t
            if lost is None or label == but:
                ok = whole and 'no longer' not in t
            elif lost == REFUSED:
                ok = whole and re.search('^' + OUTDATED % lost + '$', t, re.M) is not None
            else:
                ok = re.search('^' + OUTDATED % lost + NODES_LISTED, t, re.M) is not None and given not in t
            check('describe_graph', '%s %s' % (label, 'still shows it' if label == but else when), ok, t)
        t, now = await fx_list()
        opacity = functions_of(now, column).get('opacity')
        if lost is None:
            ok = opacity == OPACITY and 'no longer' not in t
        else:
            holds = OPACITY if lost == REFUSED else {'kept': True}
            ok = opacity == holds and re.search(OUTDATED_INSIDE % (column, lost), t) is not None
        check('describe_graph', '%s %s' % (IN_AN_FX_MAP.label, when), ok, t)

    async def comments(note: str = '', on_node: str = '', constant: float | None = None) -> dict[str, Held]:
        """Each function's comments (designer_scripts/kept_comments.py)."""
        args: ToolArgs = {'note': note, 'on_node': on_node, 'constant': constant}
        t = text(await designer_script(c, 'functions/kept_comments', functions=places, **args, **graph))
        found = re.search(r'^COMMENTS=(.*)$', t, re.M)
        printed: dict[str, Held] = json.loads(found.group(1)) if found else {}
        for held in printed.values():
            held['comments'] = sorted((t, x, y, on_a_node) for t, x, y, on_a_node in held['comments'])
        return printed

    async def give(change: str = '') -> bool:
        """Gives each function its text again, `change` put before it, and checks that each result says that it kept the
        comment on the output node replaced; whether every call went through."""
        said: dict[str, str] = {}
        for label, (where, given) in givens.items():
            built = await c('set_function', {'expression': change + given, **where, **graph})
            if refused(built):
                return False
            said[label] = text(built)
        _, now = await fx_list()
        functions_of(now, column)['opacity'] = change + OPACITY
        built = await c('set_fx_map', {**fx_map, 'fx_map': cast(Json, now)})
        if refused(built):
            return False
        said[IN_AN_FX_MAP.label] = text(built)
        for label, t in said.items():
            check('set_function', '%s built again: the comment kept is said' % label, t.count(KEPT_ONE) == 1, t)
        return True

    def one_each(found: Mapping[str, Held], own: Mapping[str, Held]) -> bool:
        """Whether each function holds the two comments made by hand in `own`, where they were, none on a node, and one
        of the tools' own, its text the one given, drawn below the nodes: a node's body ends 48 units under its
        centre."""
        for label, held in found.items():
            by_hand = [(t, x, y, False) for t, x, y, _ in own[label]['comments'] if t in (NOTE, ON_NODE)]
            rest = [comment for comment in held['comments'] if comment not in by_hand]
            if (len(by_hand), len(held['comments']), len(rest)) != (2, 3, 1):
                return False
            [(kept, _, top, _)] = rest
            if kept.partition('\n')[2] != texts[label] or top <= held['lowest'] + 48:
                return False
        return set(found) == set(texts)

    await shows('comes back as given')
    whole = text(await c('describe_graph', graph))
    check('describe_graph', "a graph's own listing leaves the kept texts out", 'comment' not in whole, whole)
    sbs = os.path.join(ctx.scratch, TEXT_CASES.graph + '.sbs')
    if await opened_again(c, sbs):
        return
    await shows('comes back as given, its package saved, closed and loaded again')
    own = await comments(note=NOTE, on_node=ON_NODE)
    three = [len(held['comments']) for held in own.values()] == [3] * len(places)
    check('set_function', "each function holds the tools' one comment, and the two added", three, str(own))
    t = text(await c('diff_graph', {**graph, 'against': 'saved'}))
    check('diff_graph', 'a comment in a function is no difference', 'No differences.' in t, t)
    ops: Ops = [{'op': 'add_input', 'input_id': 'total', 'type': 'float'}]
    if refused(await c('apply_edits', {'ops': ops, **graph})):
        return
    await shows('shown to be corrected once a graph input takes a name it binds', REFUSED, but=PIXELS[1].label)
    if refused(await c('undo_edits', {'count': 1})):
        return
    await comments(constant=0.123)
    await shows('changed by hand: its text is not shown, and a line says so', OTHER_NODES)
    if not await give():
        return
    await shows('given back, shows again')
    held = await comments()
    ok = one_each(held, own)
    check('set_function', "built again: the tools' one comment, and those made by hand where they were", ok, str(held))
    exported = os.path.join(ctx.scratch, TEXT_CASES.graph, 'given_back')
    if refused(await c('export_outputs', {'output_dir': exported, **graph})):
        return
    wrong = wrong_maps(exported, TEXT_CASES.every())
    check('set_function', 'given back, each computes the same', not any(wrong.values()), str(wrong))
    before = await comments(on_node=ON_NODE + ', later')
    if not await give('# another text\n'):
        return
    undone = text(await c('undo_edits', {'count': len(places)}))
    steps = re.findall(r'Claude: set (?:function|FX-Map)', undone)
    check('undo_edits', 'another text given to each: one Undo step a call', len(steps) == len(places), undone)
    await shows('shows its earlier text again once undo_edits took back another')
    after = await comments()
    # the ones on a node are back on it, where they were
    same = 'each holds the comments it held, the earlier text alone, and the one on a node back on it'
    check('undo_edits', same, bool(before) and after == before, '%s | %s' % (before, after))


# `shade` gives x * k, then x * k + lift: a loop in a Pixel Processor and one in an FX-Map call it, as first built, then
# corrected
CALLING = Case(
    'loop',
    "a Pixel Processor's loop",
    """\
    # each pass a step up
    total = 0.0
    for i in range(4):
        total = total + shade($pos.x, float(i))
    total / 10""",
    lambda x, y: (6 * x + 4 * 0.01) / 10,
)
CALLING_INSIDE = Case(
    'fx_map',
    'a function inside an FX-Map',
    """\
    total = 0.1  # the first column's
    for i in range(2):
        total = total + shade($number, 0.1)
    float4(0, 0, 0, total)""",
    lambda x, y: 0.1 + 2 * (int(x * COLUMNS) * 0.1 + 0.01),
)
FEWER = r'shade takes 3 arguments \(x float, k float, lift float\), and `shade\([^`]*\)` gives 2'


async def check_a_callers_text_is_shown_to_be_corrected(ctx: Ctx) -> None:
    """A function graph that a loop calls, in a Pixel Processor and in an FX-Map's function, given a third input: the
    texts of both no longer compile, and their nodes write no other text (REVIEW.md SRV-411; the user, 2026-12-23).
    - set_function's result names both callers.
    - describe_graph shows each text, whole, under the compiler's reason.
    - The FX-Map's list given back as listed builds nothing, and changes nothing.
    - Each text corrected is built, and every pixel is what Python computes."""
    c, graph = ctx.c, {'graph': 'mcp_selftest_callers'}
    if refused(await c('create_graph', {'name': graph['graph'], 'size_log2': 4})):
        return
    ops: Ops = [
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': CALLING.name, 'params': GREY},
        {'op': 'add', 'definition': 'fxmaps', 'ref': CALLING_INSIDE.name, 'params': GREY},
        *shown_by_outputs([CALLING, CALLING_INSIDE]),
    ]
    added = await c('apply_edits', {'ops': ops, **graph})
    if refused(added):
        return
    nodes = refs(text(added))
    shade: ToolArgs = {'function': 'shade', **graph}
    in_pixels: ToolArgs = {'node_id': nodes[CALLING.name], **graph}
    in_fx_map: ToolArgs = {'node_id': nodes[CALLING_INSIDE.name], **graph}
    loop, opacity = dedent(CALLING.source), dedent(CALLING_INSIDE.source)
    if refused(await c('set_function', {'expression': 'x * k', 'inputs': {'x': 'float', 'k': 'float'}, **shade})):
        return
    if refused(await c('set_function', {'expression': loop, **in_pixels})):
        return
    if refused(await c('set_fx_map', {'fx_map': columns(opacity), **in_fx_map})):
        return
    three = {'x': 'float', 'k': 'float', 'lift': 'float'}
    changed = await c('set_function', {'expression': 'x * k + lift', 'inputs': three, **shade})
    if refused(changed):
        return
    t = text(await c('describe_graph', in_fx_map))
    listed = node_list(t)
    column = column_of(t)
    said = text(changed)
    named = [
        '%s/%s.%s calls it' % (graph['graph'], nodes[CALLING.name], PER_PIXEL),
        '%s/%s/%s.%s, in an FX-Map, calls it' % (graph['graph'], nodes[CALLING_INSIDE.name], column, QUADRANT_OPACITY),
    ]
    check('set_function', "a function graph's new input: its callers named", all(n in said for n in named), said)
    functions = functions_of(listed, column)
    ok = functions.get('opacity') == opacity
    ok = ok and re.search('^' + OUTDATED_INSIDE % (column, CORRECT % FEWER), t, re.M) is not None
    check('describe_graph', '%s calling it: the text and what to correct' % CALLING_INSIDE.label, ok, t)
    shown = text(await c('describe_graph', in_pixels))
    ok = expression_shown(shown) == loop and re.search('^' + OUTDATED % (CORRECT % FEWER), shown, re.M) is not None
    check('describe_graph', '%s calling it: the text and what to correct' % CALLING.label, ok, shown)
    back = text(await c('set_fx_map', {'fx_map': cast(Json, listed), **in_fx_map}))
    again = text(await c('describe_graph', in_fx_map))
    ok = 'built 0 functions' in back and again == t
    check('set_fx_map', 'the list given back as listed leaves the function as it is', ok, back + again)
    functions['opacity'] = opacity.replace('0.1)', '0.1, 0.01)')
    if refused(await c('set_fx_map', {'fx_map': cast(Json, listed), **in_fx_map})):
        return
    if refused(await c('set_function', {'expression': loop.replace('(i))', '(i), 0.01)'), **in_pixels})):
        return
    await maps_are_pythons(ctx, graph['graph'], [('set_function', CALLING), ('set_fx_map', CALLING_INSIDE)])


RENAMED = dedent("""
    g = find_graph(%r)
    for name, new in %r.items():
        fg = _function_graph(g, name)[1]
        fg.setIdentifier(new)
        print('RENAMED', fg.getIdentifier())""")


async def check_a_function_graph_renamed_shows_the_text_it_was_built_from(ctx: Ctx) -> None:
    """A function graph holding a loop still shows its text once its identifier changed, one calling another function
    graph too: its variables' names hold no identifier (REVIEW.md SRV-404). No node calls either, as setIdentifier would
    open a dialog (GUIDE.md, Function graphs of the package)."""
    c, graph = ctx.c, {'graph': 'mcp_selftest_renamed'}
    if refused(await c('create_graph', {'name': graph['graph'], 'size_log2': 4})):
        return
    inputs: ToolArgs = {'inputs': {'x': 'float', 'k': 'int'}, **graph}
    calling = FADE.replace('left * steps[i]', 'halved(left, 0)')
    for function, expression in (('halved', 'x * 0.5 + float(k)'), ('alone', FADE), ('calling', calling)):
        if refused(await c('set_function', {'expression': expression, 'function': function, **inputs})):
            return
    new = {'alone': 'alone_2', 'calling': 'calling_2'}
    done = text(await c('execute_designer_code', {'code': ctx.helper_source + RENAMED % (graph['graph'], new)}))
    for function, expression in (('alone_2', FADE), ('calling_2', calling)):
        t = text(await c('describe_graph', {'function': function, **graph}))
        shown = expression_shown(t) == expression and 'no longer' not in t
        name = '%s, a function graph holding a loop, renamed: the text it was built from' % function
        check('describe_graph', name, shown, done + t)


ADDS_TWICE = dedent("""\
    total = x
    for i in range(2):
        total = total + 0.01
    total""")
CALLS = dedent("""\
    total = 0.0
    for i in range(3):
        total = total + %s
    total""")


async def check_function_graphs_built_under_one_identifier_compute_apart(ctx: Ctx) -> None:
    """`shade`, a loop, renamed `original`, then a new `shade` running it in a loop with the same names. Designer shares
    variables between the two, so names holding the identifier gave 0.12 for 0.36 (REVIEW.md SRV-405). The new `shade`
    first calls `original`, then `mid`, which is given its call of `original` only afterwards."""
    c, graph = ctx.c, {'graph': 'mcp_selftest_shared_names'}
    if refused(await c('create_graph', {'name': graph['graph'], 'size_log2': 4})):
        return
    precise: dict[str, Json] = {'colorswitch': False, '$format': 'hdr_high_precision'}
    ops: Ops = [{'op': 'add', 'definition': 'pixelprocessor', 'ref': 'pp', 'params': precise}]
    added = await c('apply_edits', {'ops': ops, **graph})
    if refused(added):
        return
    pp = refs(text(added))['pp']
    x: ToolArgs = {'inputs': {'x': 'float'}, **graph}

    async def computes(name: str, value: float) -> None:
        t = text(await c('node_stats', {'node_id': pp, 'points': [[0, 0]], **graph}))
        check('set_function', name, near(pixel_values(t).get((0, 0)), [value], 1e-3), t)

    for function, expression in (('mid', 'x'), ('shade', ADDS_TWICE)):
        if refused(await c('set_function', {'expression': expression, 'function': function, **x})):
            return
    renamed = RENAMED % (graph['graph'], {'shade': 'original'})  # while nothing calls it, as above
    if refused(await c('execute_designer_code', {'code': ctx.helper_source + renamed})):
        return
    if refused(await c('set_function', {'expression': CALLS % 'original(0.1)', 'function': 'shade', **graph})):
        return
    if refused(await c('set_function', {'expression': 'shade()', 'node_id': pp, **graph})):
        return
    await computes('a loop calling a function graph built under the same identifier', 3 * (0.1 + 0.02))
    if refused(await c('set_function', {'expression': CALLS % 'mid(0.2)', 'function': 'shade', **graph})):
        return
    if refused(await c('set_function', {'expression': 'original(x)', 'function': 'mid', **x})):
        return
    await computes('and one calling a function graph that calls it since', 3 * (0.2 + 0.02))


def node_list(t: str) -> FxMap:
    """The node list describe_graph's text `t` shows of an FX-Map; an empty one when it shows none, such as a
    refusal."""
    _, found, shown = t.partition(AS_LIST)
    listed: FxMap = json.loads(shown) if found else {'root': None, 'nodes': {}}
    return listed


def functions_of(listed: FxMap, node: str) -> dict[str, str | dict[str, bool]]:
    """The functions of `node` in the node list, none when it lists none."""
    functions = listed['nodes'].get(node, {}).get('functions')
    return functions if isinstance(functions, dict) else {}


def column_of(t: str) -> str:
    """The first node with a function in the node list describe_graph's text `t` shows, '' for none."""
    listed = node_list(t)
    return next((node for node in listed['nodes'] if functions_of(listed, node)), '')


def with_opacity(t: str, column: str, opacity: Json) -> Json:
    """The node list describe_graph's text `t` shows, `opacity` in place of the function on the opacity of its node
    `column`."""
    listed = node_list(t)
    given = {**functions_of(listed, column), 'opacity': opacity}
    nodes_given = {**listed['nodes'], column: {**listed['nodes'].get(column, {}), 'functions': given}}
    return cast(Json, {**listed, 'nodes': nodes_given})
