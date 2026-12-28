"""Pieces of a function's text replaced, the `changes` of set_function and of set_fx_map's list: the text and its lines
(function_changes.py); then both tools, with the bridge and `_edit` faked; and the helpers' read of the function they
change, which the build compares again, with sd faked. The live self-test changes real functions
(tests/test_all_tools/functions/changed_texts.py)."""

import json
import types
from collections.abc import Mapping
from typing import get_type_hints
from unittest import mock

import pytest
from fx_map_list import FunctionRead
from mcp.server.mcpserver.exceptions import ToolError
from test_function_reads import _function_node, _graph_of, reading
from test_fx_map_list import fx_node, read_of
from test_set_function import (
    INPUTS,
    PIXEL,
    PIXEL_GREY,
    TYPES,
    Faked,
    arguments,
    faked as faked_function,
    faked_resource,
    fields,
    helpers,
    resource_target,
)
from test_set_fx_map import LEAF_ID, QUADRANT, TARGET, faked as faked_fx_map

from conftest import call_tool, server
from function_changes import Change, ChangeError, changed
from function_compiler import Compiled, Function, compile_expression
from function_shown import LOST_CALL, Held, Shown
from project_constants import Json
from server_tools.functions import _Resource, _ResourceTarget, _Target

__all__ = ['helpers', 'reading']  # fixtures, which pytest finds by their names here

TEXT = 'k = 0.4  # the share\ntotal = 0.0\nfor i in range(3):\n    total = total + k * tint.x\ntotal'
WHOLE = 'Read it with describe_graph, and give its whole expression'


def change(old: str, new: str) -> Change:
    return {'old': old, 'new': new}


# --- the text and its lines ------------------------------------------------------------------------------------------


def test_each_change_is_made_in_the_text_the_ones_before_it_left() -> None:
    changes = [change('k = 0.4', 'k = 0.5'), change('k = 0.5 ', 'k = 0.6 '), change('range(3)', 'range(4)')]
    text, lines = changed('7.perpixel', Shown(TEXT, '', None), changes)
    assert text == TEXT.replace('0.4', '0.6').replace('range(3)', 'range(4)')
    assert lines == [
        '7.perpixel: the lines of its text changed:',
        '@@ -1 +1 @@',
        '-k = 0.4  # the share',
        '+k = 0.6  # the share',
        '@@ -3 +3 @@',
        '-for i in range(3):',
        '+for i in range(4):',
    ]


def test_a_change_takes_out_or_adds_whole_lines() -> None:
    text, lines = changed(
        'f', Shown('a = 1.0\nb = 2.0\na', '', None), [change('b = 2.0\n', ''), change('\na', '\n\na')]
    )
    assert text == 'a = 1.0\n\na'
    assert lines == ['f: the lines of its text changed:', '@@ -2 +2 @@', '-b = 2.0', '+']


@pytest.mark.parametrize(
    ('changes', 'why'),
    [
        ([], 'changes is empty: give one {"old": ..., "new": ...} at least'),
        ([change('', 'k')], 'changes[0]: its old is empty'),
        ([change('0.4', '0.4')], 'changes[0]: its old and its new are the same'),
        ([change('0.3', '0.5')], "changes[0]: its old isn't in the text: copy it from what describe_graph shows"),
        (
            [change('0.4', '0.5'), change('0.4', '0.6')],
            "changes[1]: its old isn't in the text, as the changes before it left it: copy it from what describe_graph "
            'shows',
        ),
        (
            [change('total', 'sum')],
            'changes[0]: its old is 4 times in the text: add what stands beside the one to change, so that it is there '
            'once',
        ),
    ],
    ids=[
        'none',
        'an empty old',
        'nothing new',
        'a missing old',
        'an old an earlier one replaced',
        'an old found again',
    ],
)
def test_a_change_that_cant_be_made_is_refused(changes: list[Change], why: str) -> None:
    with pytest.raises(ChangeError) as refused:
        changed('7.perpixel', Shown(TEXT, '', None), changes)
    assert str(refused.value) == '7.perpixel: ' + why


def test_an_old_found_twice_with_a_part_shared_is_counted_twice() -> None:
    # str.count finds one `))` in `)))`, and which two were meant can't be told
    with pytest.raises(ChangeError, match='its old is 2 times in the text'):
        changed('f', Shown('max(0, min(1, (x)))', '', None), [change('))', ') + 1)')])


@pytest.mark.parametrize(
    ('found', 'why'),
    [
        (None, 'there is no function to change: give its whole expression'),
        (Shown(None, 'it has no output node', None), 'it has no text to change, as it has no output node. ' + WHOLE),
        (
            Shown('0.7', '', ''),
            'its nodes are no longer those its text gives. Building it from that text would lose any change made to them '
            'by hand. ' + WHOLE,
        ),
        (
            Shown(None, "set_function's expression can't write node 5 (while): why", ''),
            'its nodes are no longer those its text gives. Building it from that text would lose any change made to them '
            'by hand. ' + WHOLE,
        ),
    ],
    ids=['no function', 'no text', 'changed by hand, written from its nodes', 'changed by hand, its nodes listed'],
)
def test_a_function_with_no_text_to_change_is_refused(found: Shown | None, why: str) -> None:
    with pytest.raises(ChangeError) as refused:
        changed('7.perpixel', found, [change('0.4', '0.5')])
    assert str(refused.value) == '7.perpixel: ' + why


@pytest.mark.parametrize(
    ('outdated', 'calls'),
    [
        ('line 4, column 23: unknown name `tint`', ''),
        # not in the past, as the function calls it from now on (REVIEW.md SRV-508)
        (
            LOST_CALL,
            ' A call in the old nodes found no function graph: the text calls what it names now, in the package or in '
            "Designer's library.",
        ),
    ],
    ids=['refused', 'a lost call'],
)
def test_a_text_that_no_longer_gives_the_nodes_is_changed_and_a_change_by_hand_said_not_to_be_known(
    outdated: str, calls: str
) -> None:
    # refused, it gives no nodes to compare the function's with (REVIEW.md SRV-427), and a lost call differs in any case
    # (SRV-447)
    found = Shown(TEXT, '', outdated)
    text, lines = changed('f', found, [change('tint.x', '0.1')])
    assert text == TEXT.replace('tint.x', '0.1')
    assert lines[1:] == [
        '@@ -4 +4 @@',
        '-    total = total + k * tint.x',
        '+    total = total + k * 0.1',
        "f: its text no longer gave its nodes, so whether they were changed by hand since couldn't be told. The function is "
        'built from its text, which holds no such change.' + calls,
    ]


# --- set_function, the bridge and the edit faked ---------------------------------------------------------------------


def held(compiled: Compiled, text: str | None) -> Held:
    """The function `compiled` as the read gives it, its nodes' ids 10, 11..., and `text` kept in it."""
    function: Function = {
        'type': compiled['type'],
        'nodes': compiled['nodes'],
        'output': compiled['output'],
        'samples': [],
        'variables': [],
        'text': text,
    }
    return {'function': function, 'ids': read_of(function)['ids'], 'why': None}


def built_from(text: str) -> Held:
    """The function set_function built from `text`, a Pixel Processor's, as the read gives it."""
    return held(compiled(text), text)


def compiled(text: str) -> Compiled:
    """`text` as a Pixel Processor's function."""
    return compile_expression(text, TYPES, images=True, kind='perpixel')


NO_TEXT: FunctionRead = {'function': None, 'ids': ['10'], 'why': 'it has no output node', 'lines': ['line of 10']}


def holding(function: Held | None) -> _Target:
    return {**PIXEL_GREY, 'held': function}


CHANGED = TEXT.replace('0.4', '0.5')
LINES = ['@@ -1 +1 @@', '-k = 0.4  # the share', '+k = 0.5  # the share']


def test_the_function_is_read_changed_and_built_whole_in_one_undo_step(monkeypatch: pytest.MonkeyPatch) -> None:
    read = holding(built_from(TEXT))
    fake = faked_function(monkeypatch, read)
    said = server.set_function(node_id='7', changes=[change('0.4', '0.5')], graph='G')
    assert fake.reads == ["function_target('G', '7', None, True)"]
    [(call, label)] = fake.edits
    # the function read is passed back with the target, for the build to check that it is still the one changed
    assert arguments(call) == ['G', json.loads(json.dumps(read)), json.loads(json.dumps(compiled(CHANGED)))]
    assert label == 'Claude: set function of 7.perpixel'
    assert said.splitlines() == [
        '7.perpixel: built 3 function nodes, its output a float4',
        '7.perpixel: the lines of its text changed:',
        *LINES,
        'colorswitch is off: the float is the grayscale value.',
    ]


def test_a_text_written_from_the_nodes_is_changed(monkeypatch: pytest.MonkeyPatch) -> None:
    # with none kept, describe_graph shows the one written from the nodes
    fake = faked_function(monkeypatch, holding(held(compiled('tint.x * 0.5'), None)))
    server.set_function(node_id='7', changes=[change('0.5', '0.25')])
    [(call, _)] = fake.edits
    assert arguments(call)[2] == json.loads(json.dumps(compiled('tint.x * 0.25')))


def nothing_built(fake: Faked, **given: object) -> str:
    """set_function's refusal of `given`, with nothing sent to be built."""
    with pytest.raises(ToolError) as refused:
        server.set_function(**given)
    assert fake.edits == []
    return str(refused.value)


@pytest.mark.parametrize(
    ('function', 'changes', 'why'),
    [
        (built_from(TEXT), [change('0.3', '0.5')], "changes[0]: its old isn't in the text: copy it from what"),
        (held(compiled('0.7'), '0.4'), [change('0.4', '0.5')], 'its nodes are no longer those its text gives'),
        # REVIEW.md TST-1451: read as another kind of function's, the text wouldn't compile, and the change by hand be lost
        (
            held(compiled('0.7'), '$physicalsize.x'),
            [change('.x', '.y')],
            'its nodes are no longer those its text gives',
        ),
        (None, [change('0.4', '0.5')], 'there is no function to change'),
        (NO_TEXT, [change('0.4', '0.5')], 'it has no text to change, as it has no output node'),
    ],
    ids=['a missing old', 'changed by hand', 'changed by hand, its text for a node only', 'no function', 'no text'],
)
def test_changes_that_cant_be_made_build_nothing(
    monkeypatch: pytest.MonkeyPatch, function: Held | None, changes: list[Change], why: str
) -> None:
    said = nothing_built(faked_function(monkeypatch, holding(function)), node_id='7', changes=changes)
    assert said.startswith('7.perpixel: ' + why) and said.endswith('. Nothing was built.')


def test_a_changed_text_the_compiler_refuses_builds_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = faked_function(monkeypatch, holding(built_from(TEXT)))
    said = nothing_built(fake, node_id='7', changes=[change('tint.x', 'tone.x')])
    assert said.startswith('line 4, column 25: unknown name `tone`') and said.endswith(' Nothing was built.')


def test_a_text_the_compiler_refuses_is_corrected(monkeypatch: pytest.MonkeyPatch) -> None:
    # tone was a graph input when the function was built
    text = TEXT.replace('tint', 'tone')
    function = compile_expression(text, {'tone': 'float4'}, images=True, kind='perpixel')
    fake = faked_function(monkeypatch, holding(held(function, text)))
    server.set_function(node_id='7', changes=[change('tone', 'tint')])
    [(call, _)] = fake.edits
    assert arguments(call)[2] == json.loads(json.dumps(compiled(TEXT)))


@pytest.mark.parametrize(
    ('given', 'end'),
    [
        ({}, '. Nothing was built.'),
        ({'expression': '0.5', 'changes': [change('0.4', '0.5')]}, ', not both. Nothing was built.'),
    ],
    ids=['neither', 'both'],
)
@pytest.mark.parametrize('target', [{'node_id': '7'}, {'function': 'paint'}], ids=['a node', 'a function graph'])
def test_an_expression_or_changes_are_given_not_both(
    monkeypatch: pytest.MonkeyPatch, given: dict[str, object], end: str, target: dict[str, str]
) -> None:
    fake = faked_function(monkeypatch, PIXEL)
    said = nothing_built(fake, **target, **given)
    assert said == 'Give expression, for the whole function, or changes, for pieces of the text it has' + end
    assert fake.reads == []


@pytest.mark.parametrize(
    'given',
    [{'old': 'a'}, {'old': 'a', 'new': 1}, {'old': 'a', 'new': 'b', 'all': True}],
    ids=['old', 'a number', 'all'],
)
def test_a_change_of_another_form_is_refused_by_its_name(
    monkeypatch: pytest.MonkeyPatch, given: dict[str, Json]
) -> None:
    fake = faked_function(monkeypatch, holding(built_from(TEXT)))
    with pytest.raises(ToolError, match=r'changes\.0\.(?:new|all)'):
        call_tool('set_function', {'node_id': '7', 'changes': [given]})
    assert fake.reads == []


FLOAT1 = INPUTS['#v']
SHADE_INPUTS = {'x': 'float', 'k': 'float'}
SHADE: _Resource = {
    'inputs': {'x': FLOAT1, 'k': FLOAT1},
    'output': 'float',
    'calls': [],
    'samples': [],
    'variables': [],
    'loops': False,
    'rand': False,
}


def test_a_function_graphs_text_is_changed_and_its_inputs_kept(monkeypatch: pytest.MonkeyPatch) -> None:
    before = compile_expression('x * k * 0.5', SHADE_INPUTS, {}, 'paint', images=True)
    read: _ResourceTarget = {
        **resource_target({'paint': SHADE}, callers=['G/7.perpixel']),
        'held': held(before, before['text']),
    }
    fake = faked_resource(monkeypatch, read)
    said = server.set_function(function='paint', changes=[change('0.5', '0.25')], graph='G')
    assert fake.reads == ["function_resource_target('G', 'paint', True)"]
    [(call, _)] = fake.edits
    after = compile_expression('x * k * 0.25', SHADE_INPUTS, {}, 'paint', images=True)
    assert arguments(call) == ['G', json.loads(json.dumps(read)), None, json.loads(json.dumps(after))]
    assert said.splitlines()[1:] == [
        'paint: the lines of its text changed:',
        '@@ -1 +1 @@',
        '-x * k * 0.5',
        '+x * k * 0.25',
    ]


def test_a_function_graph_changed_with_new_inputs_is_compiled_with_them(monkeypatch: pytest.MonkeyPatch) -> None:
    # the text to change is shown with the inputs it has, and what the changes make of it is compiled with those given
    before = compile_expression('x * k', SHADE_INPUTS, {}, 'paint', images=True)
    fake = faked_resource(monkeypatch, {**resource_target({'paint': SHADE}), 'held': held(before, before['text'])})
    three = {**SHADE_INPUTS, 'lift': 'float'}
    server.set_function(function='paint', changes=[change('x * k', 'x * k + lift')], inputs=three)
    [(call, _)] = fake.edits
    after = compile_expression('x * k + lift', three, {}, 'paint', images=True)
    assert arguments(call)[2:] == [list(three.items()), json.loads(json.dumps(after))]


def test_a_function_graph_changed_by_hand_is_refused_when_its_text_reads_an_input_the_new_ones_lack(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # read with the new inputs, its text would be one the compiler refuses, whose nodes can't be compared (TST-1442)
    now = compile_expression('x * k * 0.7', SHADE_INPUTS, {}, 'paint', images=True)
    fake = faked_resource(monkeypatch, {**resource_target({'paint': SHADE}), 'held': held(now, 'x * k * 0.5')})
    said = nothing_built(fake, function='paint', changes=[change(' * k', '')], inputs={'x': 'float'})
    assert said.startswith('paint: its nodes are no longer those its text gives')


def test_a_function_graph_the_package_lacks_has_nothing_to_change(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = faked_resource(monkeypatch, resource_target({}))
    said = nothing_built(fake, function='paint', changes=[change('0.4', '0.5')])
    assert said == 'paint: there is no function to change: give its whole expression. Nothing was built.'


# --- set_fx_map's list, the bridge and the edit faked ----------------------------------------------------------------

TURN = 'share = 0.25  # of a turn\nshare * $number'
SIZE = 'float2(k, 0.5)'


def inside(text: str) -> FunctionRead:
    """The function `text` gives inside TARGET's FX-Map, as the read gives it."""
    return read_of(compile_expression(text, {'k': 'float', '#v': 'float'}, images=True, kind='fxmap'))


def fx_map(functions: Mapping[str, object]) -> dict[str, object]:
    """TARGET's list, `functions` on its one node."""
    return {'root': LEAF_ID, 'nodes': {LEAF_ID: {'type': 'quadrant', 'functions': functions}}}


def faked_leaf(monkeypatch: pytest.MonkeyPatch, **functions: FunctionRead) -> Faked:
    """TARGET, its one node holding `functions`."""
    return faked_fx_map(monkeypatch, {**TARGET, 'nodes': {LEAF_ID: fx_node(QUADRANT, functions=functions)}})


def test_a_function_of_an_fx_map_is_changed_and_the_others_kept(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = faked_leaf(monkeypatch, patternrotation=inside(TURN), patternsize=inside(SIZE))
    changes = {'changes': [change('0.25', '0.5'), change('0.5  # of', '0.75  # of')]}
    said = server.set_fx_map('9', fx_map({'patternrotation': changes, 'patternsize': SIZE}))
    [(call, _)] = fake.edits
    plan = arguments(call)[2]
    assert isinstance(plan, dict)
    built = json.loads(json.dumps(inside(TURN.replace('0.25', '0.75'))['function']))
    assert plan['functions'] == [{'node': LEAF_ID, 'parameter': 'patternrotation', 'function': built}]
    assert said.splitlines()[1:] == [
        '6.patternrotation: the lines of its text changed:',
        '@@ -1 +1 @@',
        '-share = 0.25  # of a turn',
        '+share = 0.75  # of a turn',
    ]


def by_hand(text: str) -> FunctionRead:
    """A function whose nodes give 0.7, keeping `text`."""
    read = inside('0.7')
    assert read['function'] is not None
    return {**read, 'function': {**read['function'], 'text': text}}


FORM = 'changes is a list of {"old": <text>, "new": <text>}, not '


@pytest.mark.parametrize(
    ('functions', 'changes', 'why'),
    [
        ({'patternrotation': inside(TURN)}, [change('0.3', '0.5')], "changes[0]: its old isn't in the text"),
        ({'patternrotation': by_hand('0.4')}, [change('0.4', '0.5')], 'its nodes are no longer those its text gives'),
        ({'patternrotation': NO_TEXT}, [change('0.4', '0.5')], 'it has no text to change, as it has no output node'),
        ({}, [change('0.4', '0.5')], 'there is no function to change'),
        ({'patternrotation': inside(TURN)}, change('0.25', '0.5'), FORM),
        ({'patternrotation': inside(TURN)}, [{'old': '0.25'}], FORM),
        ({'patternrotation': inside(TURN)}, [{'old': '0.25', 'new': 0.5}], FORM),
        ({'patternrotation': inside(TURN)}, [change('0.25', '-int(1)')], 'line 1, column 9: '),
    ],
    ids=[
        'a missing old',
        'changed by hand',
        'no text',
        'no function',
        'no list',
        'no new',
        'a number',
        'refused by the compiler',
    ],
)
def test_changes_that_cant_be_made_in_an_fx_map_change_nothing(
    monkeypatch: pytest.MonkeyPatch, functions: dict[str, FunctionRead], changes: object, why: str
) -> None:
    fake = faked_leaf(monkeypatch, **functions)
    with pytest.raises(ToolError) as refused:
        server.set_fx_map('9', fx_map({'patternrotation': {'changes': changes}}))
    assert str(refused.value).startswith('6.patternrotation: ' + why), refused.value
    assert str(refused.value).endswith('. Nothing was changed.') and fake.edits == []


def test_a_text_the_compiler_refuses_is_corrected_in_an_fx_map(monkeypatch: pytest.MonkeyPatch) -> None:
    # share, which it binds, is a graph input since
    nodes = {LEAF_ID: fx_node(QUADRANT, functions={'patternrotation': inside(TURN)})}
    fake = faked_fx_map(monkeypatch, {**TARGET, 'nodes': nodes, 'inputs': {**TARGET['inputs'], 'share': INPUTS['#v']}})
    changes = [change('share = 0.25', 'part = 0.25'), change('share *', 'part *')]
    server.set_fx_map('9', fx_map({'patternrotation': {'changes': changes}}))
    [(call, _)] = fake.edits
    plan = arguments(call)[2]
    assert isinstance(plan, dict)
    [built] = plan['functions']
    assert built['function']['text'] == TURN.replace('share', 'part')


# --- the helpers' read and build, sd faked ---------------------------------------------------------------------------


def test_the_helpers_give_the_function_held_as_the_server_reads_it(faked_helpers: types.ModuleType) -> None:
    # but the function, whose nodes' constants the helpers give as Designer holds them: only that it may be None
    h = faked_helpers
    assert fields(h._Held, 'function') == fields(Held, 'function')
    assert get_type_hints(h._Held)['function'] == h._NodesRead | None
    assert get_type_hints(Held)['function'] == Function | None
    for target, function in ((h._Target, h._Held), (h._ResourceTarget, h._Held)):
        assert get_type_hints(target)['held'] == function | None
    for target in (_Target, _ResourceTarget):
        assert get_type_hints(target)['held'] == Held | None


@pytest.fixture
def unreadable(faked_helpers: types.ModuleType) -> tuple[types.ModuleType, mock.MagicMock]:
    """The helpers, and a node whose parameter's function can't be read: getPropertyGraph raises."""
    node, prop = mock.MagicMock(), mock.MagicMock()
    prop.getId.return_value, prop.getLabel.return_value = 'opacity', ''
    prop.isConnectable.return_value = False
    node.getIdentifier.return_value = '5'
    node.getProperties.return_value = [prop]
    node.getPropertyGraph.side_effect = RuntimeError('unreadable')
    vars(faked_helpers).update(
        _function_parameter=lambda g, node_id, parameter: (node, prop, 'parameter'),
        _typed=lambda prop: {'type': 'float', 'getter': 'get_float1'},
        _input_values=lambda node: ([], {}),
        _graph_inputs=lambda g: [],
        _functions_read=lambda pkg: {},
        _images=lambda node, prop: None,
        _package_name=lambda pkg: 'mine',
        _enum_ids=lambda ptype: None,
    )
    return faked_helpers, node


def test_a_function_that_cant_be_read_is_not_taken_for_none(
    unreadable: tuple[types.ModuleType, mock.MagicMock],
) -> None:
    # `changes` said there is no function, and to give its whole expression, which builds over it (REVIEW.md HLP-424)
    h, node = unreadable
    with pytest.raises(RuntimeError, match='unreadable'):
        h._target_of(mock.MagicMock(), '5', 'opacity', True)
    node.getPropertyGraph.reset_mock()
    assert h._target_of(mock.MagicMock(), '5', 'opacity')[2]['held'] is None
    node.getPropertyGraph.assert_not_called()  # a whole expression needs none of it


def test_a_function_inside_an_fx_map_that_cant_be_read_is_not_taken_for_none(
    unreadable: tuple[types.ModuleType, mock.MagicMock],
) -> None:
    # nor listed as a value, which set_fx_map, given the list back, would keep in its place
    h, node = unreadable
    with pytest.raises(RuntimeError, match='unreadable'):
        h._fx_node_read(node, mock.MagicMock(), {}, None)


def test_the_function_held_is_read_with_its_text_and_ids(reading: types.ModuleType) -> None:
    k = _function_node('5', 'get_float1', 'k')
    _, fg = _graph_of([k], k)
    vars(reading)['_kept_text'] = lambda read: 'k  # as is'
    node = {'definition': 'get_float1', 'type': 'float', 'constant': 'k', 'inputs': {}}
    function = {'type': 'float', 'nodes': [node], 'output': 0, 'samples': [], 'variables': [], 'text': 'k  # as is'}
    assert reading._held(fg, 'mine') == {'function': function, 'ids': ['5'], 'why': None}


@pytest.mark.parametrize('now', ['another text', 'another node', 'no function'])
def test_the_build_refuses_a_function_changed_since_the_read(faked_helpers: types.ModuleType, now: str) -> None:
    # by its text or its nodes, which the read of a node's target and of a function graph's both give
    read = built_from(TEXT)
    later = {'another text': held(compiled(TEXT), '0.4'), 'another node': held(compiled('0.7'), TEXT)}
    h, asked = faked_helpers, []

    def target_of(g: object, node_id: str, parameter: str, held: bool) -> tuple[object, object, _Target]:
        asked.append(held)
        return mock.MagicMock(), mock.MagicMock(), holding(later.get(now))

    def resource_target_of(g: object, name: str, held: bool) -> _ResourceTarget:
        asked.append(held)
        return {**resource_target({'paint': SHADE}), 'held': later.get(now)}

    vars(h).update(_graph_to_edit=lambda identifier: None, _target_of=target_of, _resource_target=resource_target_of)
    vars(h)['_built_beside'] = built = mock.MagicMock()
    said = 'changed since set_function read it; nothing was built: call set_function again'
    with pytest.raises(RuntimeError, match=said):
        h.set_function('G', json.loads(json.dumps(holding(read))), compiled(CHANGED))
    with pytest.raises(RuntimeError, match=said):
        paint: _ResourceTarget = {**resource_target({'paint': SHADE}), 'held': read}
        h.set_function_resource('G', json.loads(json.dumps(paint)), None, compiled(CHANGED))
    assert asked == [True, True]
    built.assert_not_called()


def test_a_function_read_the_same_again_is_built(helpers: types.ModuleType) -> None:
    text = 'float4(tint.yx, 0, 1)'
    now = holding(built_from(text))
    assert any(isinstance(n['constant'], tuple) for n in compiled(text)['nodes'])  # which the JSON sent made a list
    vars(helpers)['_target_of'] = lambda g, node_id, parameter, held: (helpers.node, helpers.prop, now)
    helpers.set_function('G', json.loads(json.dumps(now)), compiled(text))
    helpers.fg.setOutputNode.assert_called_once()
