"""The functions category's helpers (tests/test_all_tools/functions/results.py and parsing.py), and what its sampling
checks do with the answers they get (checks.py), without Designer."""

import asyncio
import json
from types import SimpleNamespace

import pytest
from selftest_fakes import FakeCall, fresh, tool_result

from function_compiler import ExpressionError, Node
from project_constants import ToolArgs


def test_a_pixel_compare_with_nothing_wanted_fails() -> None:
    # REVIEW.md TST-722: a baseline node_stats that failed reads as no pixels, and every compare with it passed
    results = fresh('functions.results')
    assert not results.all_near({(0, 0): [0.5]}, {})
    assert not results.all_near({}, {(0, 0): [0.5]})
    assert results.all_near({(0, 0): [0.5, 1.0]}, {(0, 0): [0.502, 1.0]})


# a note as long as set_function's, which a build line before it pushed past the 150 characters check() then printed
NOTE = 'a note the check does not expect, ' + 'as long as a real one, ' * 3 + 'and no longer'
# a set_function result whose build line is longer than the 150 characters check() then printed, its note wrong
WRONG = '7.perpixel: built 9 function nodes, its output a float4' + ' ' * 120 + '\n' + NOTE


def _designer(edits: list[list[ToolArgs]] | None = None, refuse_first: bool = False) -> FakeCall:
    """The answers of the sampling checks: apply_edits adds each node under its ref (the first call refused if
    `refuse_first`); set_function gives the build line and colour line a node's expression gets, else WRONG's, then
    NOTE; the ops of each apply_edits call kept in `edits`."""
    results = fresh('functions.results')
    ids = iter(range(100, 200))
    kept: list[list[ToolArgs]] = [] if edits is None else edits

    async def c(name: str, args: ToolArgs | None = None) -> SimpleNamespace:
        args = args or {}
        if name == 'apply_edits':
            ops = args['ops']
            assert isinstance(ops, list)
            kept.append(ops)
            if refuse_first and len(kept) == 1:
                return tool_result('op 0 (add) failed', True)
            return tool_result(''.join("  ref '%s' = %d\n" % (op['ref'], next(ids)) for op in ops if 'ref' in op))
        if name == 'set_function':
            try:
                head = results.built(str(args['node_id']), str(args['expression']), images=True)
            except (KeyError, ExpressionError):  # a function graph's, or a call of one the fake doesn't know
                return tool_result(WRONG)
            return tool_result('%s\ncolorswitch is on: the float4 is the colour.\n%s' % (head, NOTE))
        return tool_result('ok')

    return c


# each check, and how many of its checks compare the notes after the build line
CHECKS = {'check_set_function_samples_two_inputs': 4, 'check_set_function_samples_an_input_with_nothing_connected': 2}


@pytest.mark.parametrize('name', list(CHECKS))
def test_a_sampling_check_deletes_its_second_sampler_when_the_first_is_refused(name: str) -> None:
    # REVIEW.md TST-746: the first sampler's ids read before the try left the second's nodes in the graph
    checks = fresh('functions.checks')
    edits: list[list[ToolArgs]] = []
    ctx = SimpleNamespace(c=_designer(edits, refuse_first=True), G={'graph': 'g'}, img='1', nm='2')
    with pytest.raises(KeyError):
        asyncio.run(getattr(checks, name)(ctx))
    deleted = [str(op['node']) for ops in edits for op in ops if op.get('op') == 'delete']
    assert sorted(deleted) == ['100', '101'], edits  # the second sampler's Pixel Processor and output


@pytest.mark.parametrize(('name', 'compared'), CHECKS.items())
def test_a_sampling_checks_failure_shows_the_notes_it_compares(
    name: str, compared: int, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md TST-747: check() then printed a detail's first 150 characters, and these checks compare the result's end
    checks = fresh('functions.checks')
    asyncio.run(getattr(checks, name)(SimpleNamespace(c=_designer(), G={'graph': 'g'}, img='1', nm='2')))
    lines = capsys.readouterr().out.splitlines()
    assert sum(line.startswith('FAIL') and line.endswith(NOTE) for line in lines) == compared, lines


def test_the_refusals_check_deletes_its_curve_when_a_set_up_is_refused(capsys: pytest.CaptureFixture[str]) -> None:
    # REVIEW.md TST-1154: the curve node would stay in the self-test graph, which the later checks read
    checks = fresh('functions.checks')
    deleted: list[object] = []

    async def c(name: str, args: ToolArgs | None = None) -> SimpleNamespace:
        if name == 'set_function':
            return tool_result('Error executing tool set_function: unknown name `nope`', True)
        ops = (args or {}).get('ops', [])
        assert isinstance(ops, list)
        deleted.extend(op['node'] for op in ops if isinstance(op, dict) and op.get('op') == 'delete')
        return tool_result('added 5' if name == 'apply_edits' else '')

    ctx = SimpleNamespace(c=c, G={'graph': 'g'}, pp='1', lv='2', vp='3')
    asyncio.run(checks.check_set_function_refusals_leave_the_graph_unchanged(ctx))
    assert deleted == ['5']
    name = ' check_set_function_refusals_leave_the_graph_unchanged: a set-up refused | '
    assert any(line.startswith('FAIL') and name in line for line in capsys.readouterr().out.splitlines())


def _read_node(resource: list[str] | None) -> dict[str, object]:
    """A node as the read-back check's READ_BACK prints it, referencing `resource`."""
    return {
        'definition': 'sbs::function::instance',
        'types': ['float4'],
        'held': None,
        'constant': None,
        'resource': resource,
        'connectors': ['uv'],
        'inputs': {},
    }


@pytest.mark.parametrize(
    ('resource', 'fits'), [(['toned', 'pkg:///toned?dependency=1'], True), (['toned', 'pkg:///toned', 'x'], False)]
)
def test_a_read_back_resource_is_its_identifier_and_url(resource: list[str], fits: bool) -> None:
    # REVIEW.md TST-1141: read_lines unpacks it as (identifier, url), so another length fails the shape, not that line
    parsing = fresh('functions.parsing')
    printed = 'READ_BACK=' + json.dumps({'nodes': [_read_node(resource)], 'outputs': [0], 'functions': {}})
    read, wrong = parsing.read_back_in(printed)
    assert (read is not None) is fits
    assert ('resource' in wrong) is not fits


def test_the_read_back_check_names_the_first_node_differing_and_its_fields_alone() -> None:
    # REVIEW.md TST-1139: two whole nodes in the detail ran past the 150 characters check() then printed, the position
    # left out
    results = fresh('functions.results')
    built: list[Node] = [
        {'definition': 'get_float1', 'type': 'float', 'constant': 'f', 'inputs': {}},
        {'definition': 'mul', 'type': 'float', 'constant': None, 'inputs': {'a': 0, 'b': 0}},
    ]
    read: list[Node] = [built[0], {**built[1], 'inputs': {'a': 0, 'b': 1}}]
    assert results.nodes_differ(read, built) == "node 1: inputs {'a': 0, 'b': 1} read, {'a': 0, 'b': 0} built"
    assert results.nodes_differ([{**built[0], 'constant': 'g', 'type': 'int'}, *built[1:]], built) == (
        "node 0: type 'int' read, 'float' built; constant 'g' read, 'f' built"
    )
    assert results.nodes_differ(built[:1], built) == '1 read, 2 built'
    assert results.nodes_differ(built, built) == ''


# describe_graph of a function set_function built from `f + g`: 3 nodes, as compiled, shown as its expression
SHOWN = "7.perpixel, a Pixel Processor's function, in graph G: %s, output node 12 add -> float\n%sas set_function's expression:\nf + g"


@pytest.mark.parametrize(
    ('t', 'differs'),
    [
        (SHOWN % ('3 nodes', ''), False),
        # a node more than compiled, which the text no longer holds, and the line says (REVIEW.md TST-1147)
        (SHOWN % ('4 nodes', 'Setting the expression below back with set_function drops 1 node ...\n'), True),
    ],
    ids=['as built', 'a node more'],
)
def test_an_expression_shown_differs_when_designer_holds_other_nodes(t: str, differs: bool) -> None:
    results = fresh('functions.results')
    assert bool(results.expression_differs(t, 'f + g', {'f': 'float', 'g': 'float'})) is differs


def test_each_function_checked_gives_values_a_map_holds_and_not_only_black() -> None:
    # a map clips what isn't from 0 to 1. REVIEW.md TST-1427: a list of one item was checked against 0 at every pixel,
    # what a function computing nothing gives
    cases = fresh('functions.cases')
    at = fresh('functions.results').at
    checked = [*fresh('functions.lists').LIST_CASES.every(), *fresh('functions.loops').LOOP_CASES.every()]
    pixels = [at(x, y, cases.SIZE) for x in range(cases.SIZE) for y in range(cases.SIZE)]
    values = {case.name: [case.value(*pixel) for pixel in pixels] for case in checked}
    assert not [name for name, given in values.items() if min(given) < 0 or not 0.01 < max(given) <= 1]
