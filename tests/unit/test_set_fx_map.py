"""set_fx_map (ROADMAP item 115, step 4): the node list read and checked, and the differences from the FX-Map's graph
as read worked out before any change (fx_map_list.planned); then the tool, the read and the build faked: the functions
compiled on the server and checked, then one undo step (server_tools/fx_maps.py). The live self-test builds real
FX-Maps (tests/test_all_tools/fx_maps)."""

import copy
import json
import re
import types
import typing
from collections.abc import Mapping
from unittest import mock

import pytest
from fx_map_list import (
    KEPT,
    TYPES,
    FxMap,
    LinkSet,
    ListError,
    Made,
    ParameterRead,
    Plan,
    Value,
    ValueSet,
    Written,
    planned,
    written,
)
from mcp.server.mcpserver.exceptions import ToolError
from selftest_fakes import fresh
from test_fx_map_list import INPUTS, READ, fx_node, read_of
from test_server import _described
from test_set_function import UNUSED, Faked, arguments, fields, plain

from conftest import server
from function_compiler import Compiled, Resource, compile_expression
from server_tools import fx_maps as tool
from server_tools.functions import LOST_ON, _End, _Resource
from server_tools.fx_maps import _FxMapTarget

QUADRANT, SWITCH, ITERATE, DOT = ('sbs::fxmap::' + d for d in ('paramset', 'markov2', 'addnode', 'passthrough'))


def parameter(type_: str, getter: str | None, default: Value, enum: dict[str, int] | None = None) -> ParameterRead:
    return {'type': type_, 'getter': getter, 'default': default, 'enum': enum}


SEED, INHERITED = parameter('int', 'get_integer1', 0), parameter('bool', 'get_bool', True)
# each type's parameters, as the helpers read them from its definition (Designer 16, the fx_maps checks)
TYPES_READ: dict[str, dict[str, ParameterRead]] = {
    QUADRANT: {
        'opacity': parameter('float4', 'get_float4', [1.0, 1.0, 1.0, 1.0]),
        'branchoffset': parameter('float2', 'get_float2', [0.0, 0.0]),
        'patterntype': parameter(
            'sbs::fxmap::patterntype', 'get_integer1', 0, {'null': 0, 'image_entry': 1, 'square': 2, 'disc': 3}
        ),
        'frameoffset': parameter('float2', 'get_float2', [0.0, 0.0]),
        'patternsize': parameter('float2', 'get_float2', [1.0, 1.0]),
        'patternrotation': parameter('float', 'get_float1', 0.0),
        'patternsuppl': parameter('float', 'get_float1', 0.0),
        'blendingmode': parameter(
            'sbs::fxmap::blendingmode', 'get_integer1', 0, {'addsub': 0, 'max': 1, 'alphablend': 2}
        ),
        'randomseed': SEED,
        'randominherited': INHERITED,
        'imageindex': parameter('int', 'get_integer1', 0),
        'imagepremul': parameter('bool', 'get_bool', False),
        'imagefiltering': parameter(
            'sbs::fxmap::imagefiltering', 'get_integer1', 0, {'bilinearmipmaps': 0, 'bilinear': 1, 'nearest': 2}
        ),
    },
    SWITCH: {'switch': parameter('bool', 'get_bool', False), 'randomseed': SEED, 'randominherited': INHERITED},
    ITERATE: {'numberadded': parameter('int', 'get_integer1', 1), 'randomseed': SEED, 'randominherited': INHERITED},
    DOT: {},
}
# an FX-Map as describe_graph lists it: an Iterate 1 over a Switch 2 (repeated), the Switch over a Quadrant 3 (if_false)
# and a Quadrant 4 (if_true); 4 has a Quadrant 5 under all four inputs; 3 and 5 hold the same opacity, as two nodes
# sharing one parameter set are listed; 6 is under no node, its patternrotation function kept as Designer holds it
FIVE = {'top_left': '5', 'top_right': '5', 'bottom_left': '5', 'bottom_right': '5'}
CURRENT: FxMap = {
    'root': '1',
    'nodes': {
        '1': {'type': 'iterate', 'numberadded': 4, 'repeated': '2'},
        '2': {'type': 'switch', 'if_false': '3', 'if_true': '4', 'functions': {'switch': '$number > 1'}},
        '3': {'type': 'quadrant', 'patterntype': 'square', 'opacity': [0.5, 0.5, 0.5, 1.0]},
        '4': {'type': 'quadrant', 'blendingmode': 'max', **FIVE, 'functions': {'patternsize': '$pos'}},
        '5': {'type': 'quadrant', 'patterntype': 'disc', 'opacity': [0.5, 0.5, 0.5, 1.0], 'patternrotation': 0.3},
        '6': {'type': 'quadrant', 'patternrotation': 0.25, 'functions': {'patternrotation': KEPT}},
    },
}


def plan_of(given: object) -> Plan:
    return planned(given, Written(CURRENT, [], [], {}), TYPES_READ)


def edited(nodes: Mapping[str, Mapping[str, object] | None]) -> dict[str, object]:
    """CURRENT with nodes replaced (a dict) or left out (None)."""
    listed: dict[str, object] = copy.deepcopy(dict(CURRENT['nodes']))
    for name, node in nodes.items():
        if node is None:
            del listed[name]
        else:
            listed[name] = node
    return {'root': CURRENT['root'], 'nodes': listed}


def refusal(given: object) -> str:
    with pytest.raises(ListError) as e:
        plan_of(given)
    return str(e.value)


NOTHING_CHANGED: Plan = {
    'kept': ['1', '2', '3', '4', '5', '6'],
    'made': [],
    'deleted': [],
    'values': [],
    'functions': [],
    'links': [],
    'root': None,
}


def test_the_list_as_listed_changes_nothing() -> None:
    assert plan_of(copy.deepcopy(CURRENT)) == NOTHING_CHANGED


def test_a_value_given_as_listed_in_another_form_changes_nothing() -> None:
    # ints where floats are held, 0.3 at 32 bits, an enum by its int, written as describe_graph would
    given = edited(
        {
            '3': {'type': 'quadrant', 'patterntype': 2, 'opacity': [0.5, 0.5, 0.5, 1]},
            '5': {
                'type': 'quadrant',
                'patterntype': 'disc',
                'opacity': [0.5, 0.5, 0.5, 1.0],
                'patternrotation': 0.30000001,
            },
        }
    )
    assert plan_of(given) == NOTHING_CHANGED


def test_a_value_given_at_its_default_where_none_is_listed_changes_nothing() -> None:
    given = edited({'1': {'type': 'iterate', 'numberadded': 4, 'repeated': '2', 'randomseed': 0}})
    assert plan_of(given) == NOTHING_CHANGED


def test_only_the_value_changed_is_set_not_its_linked_nodes_as_listed() -> None:
    # 3 and 5 hold the same opacity, standing for a pair sharing one parameter set: the agent changes 3's opacity, and 5
    # keeps the old one in its entry, which, set again, would undo 3's
    given = edited({'3': {'type': 'quadrant', 'patterntype': 'square', 'opacity': [0.25, 0.25, 0.25, 1]}})
    assert plan_of(given)['values'] == [{'node': '3', 'parameter': 'opacity', 'value': [0.25, 0.25, 0.25, 1.0]}]


def test_a_parameter_left_out_is_set_to_its_default() -> None:
    given = edited({'5': {'type': 'quadrant', 'opacity': [0.5, 0.5, 0.5, 1.0]}})
    assert plan_of(given)['values'] == [
        {'node': '5', 'parameter': 'patterntype', 'value': None},
        {'node': '5', 'parameter': 'patternrotation', 'value': None},
    ]


def test_an_enum_is_set_by_its_int_and_blendingmode_by_the_fx_maps_names() -> None:
    given = edited(
        {
            '4': {
                'type': 'quadrant',
                'blendingmode': 'alphablend',
                'imagefiltering': 'nearest',
                **FIVE,
                'functions': {'patternsize': '$pos'},
            }
        }
    )
    assert plan_of(given)['values'] == [
        {'node': '4', 'parameter': 'blendingmode', 'value': 2},
        {'node': '4', 'parameter': 'imagefiltering', 'value': 2},
    ]


def test_a_node_left_out_is_deleted_and_its_parents_input_emptied() -> None:
    plan = plan_of(
        edited({'4': {'type': 'quadrant', 'blendingmode': 'max', 'functions': {'patternsize': '$pos'}}, '5': None})
    )
    assert plan['deleted'] == ['5']
    assert plan['links'] == [{'node': '4', 'input': 'output%d' % i, 'child': None} for i in range(4)]
    assert plan['kept'] == ['1', '2', '3', '4', '6']


def test_a_new_name_makes_a_node_with_its_values_functions_and_children() -> None:
    given = edited(
        {
            '2': {'type': 'switch', 'if_false': '3', 'if_true': 'leaf', 'functions': {'switch': '$number > 1'}},
            'leaf': {
                'type': 'quadrant',
                'patterntype': 'disc',
                'randomseed': 0,
                'top_left': '5',
                'functions': {'opacity': 'float4(1, 1, 1, $depth / 4)'},
            },
        }
    )
    plan = plan_of(given)
    assert plan['made'] == [{'name': 'leaf', 'definition': QUADRANT, 'position': (160.0, 320.0)}]
    # a value at its default isn't set on a new node: it has it
    assert plan['values'] == [{'node': 'leaf', 'parameter': 'patterntype', 'value': 3}]
    assert plan['functions'] == [
        {
            'node': 'leaf',
            'definition': QUADRANT,
            'parameter': 'opacity',
            'expression': 'float4(1, 1, 1, $depth / 4)',
            'changed': [],
        }
    ]
    assert plan['links'] == [
        {'node': '2', 'input': 'output1', 'child': 'leaf'},
        {'node': 'leaf', 'input': 'output0', 'child': '5'},
    ]


def test_a_list_of_new_names_rebuilds_the_fx_map_from_its_root() -> None:
    given = {
        'root': 'copies',
        'nodes': {
            'copies': {'type': 'iterate', 'numberadded': 4, 'repeated': 'level'},
            'level': {
                'type': 'quadrant',
                'top_left': 'leaf',
                'top_right': 'leaf',
                'bottom_left': 'leaf',
                'bottom_right': 'leaf',
            },
            'leaf': {'type': 'quadrant', 'patterntype': 'disc'},
        },
    }
    plan = plan_of(given)
    assert (plan['kept'], plan['deleted'], plan['root']) == ([], ['1', '2', '3', '4', '5', '6'], 'copies')
    # a row for each depth below the root
    assert plan['made'] == [
        {'name': 'copies', 'definition': ITERATE, 'position': (0.0, 0.0)},
        {'name': 'level', 'definition': QUADRANT, 'position': (0.0, 160.0)},
        {'name': 'leaf', 'definition': QUADRANT, 'position': (0.0, 320.0)},
    ]


def test_a_function_given_as_listed_is_kept_and_a_changed_one_is_built() -> None:
    given = edited({'2': {'type': 'switch', 'if_false': '3', 'if_true': '4', 'functions': {'switch': '$number > 2'}}})
    assert plan_of(given)['functions'] == [
        {'node': '2', 'definition': SWITCH, 'parameter': 'switch', 'expression': '$number > 2', 'changed': []}
    ]


def test_a_kept_function_is_kept_and_an_expression_may_replace_it() -> None:
    kept = edited({'4': {'type': 'quadrant', 'blendingmode': 'max', **FIVE, 'functions': {'patternsize': KEPT}}})
    assert plan_of(kept) == NOTHING_CHANGED
    replaced = edited({'6': {'type': 'quadrant', 'functions': {'patternrotation': '$depth'}}})
    assert plan_of(replaced)['functions'] == [
        {'node': '6', 'definition': QUADRANT, 'parameter': 'patternrotation', 'expression': '$depth', 'changed': []}
    ]


def test_a_function_left_out_is_deleted_then_its_value_set() -> None:
    given = edited({'4': {'type': 'quadrant', 'blendingmode': 'max', **FIVE, 'patternsize': [0.5, 0.5]}})
    plan = plan_of(given)
    assert plan['functions'] == [
        {'node': '4', 'definition': QUADRANT, 'parameter': 'patternsize', 'expression': None, 'changed': []}
    ]
    assert plan['values'] == [{'node': '4', 'parameter': 'patternsize', 'value': [0.5, 0.5]}]


def test_links_and_the_root_are_set_to_match() -> None:
    given = edited({'1': {'type': 'iterate', 'numberadded': 4, 'background': '6', 'repeated': '3'}})
    plan = plan_of({**given, 'root': '2'})
    assert plan['links'] == [
        {'node': '1', 'input': 'output0', 'child': '6'},
        {'node': '1', 'input': 'output1', 'child': '3'},
    ]
    assert plan['root'] == '2'


@pytest.mark.parametrize(
    ('given', 'said'),
    [
        ([], 'fx_map is {"root": <node name>, "nodes": {<name>: <node>}}'),
        ({'root': '1'}, 'fx_map is {"root": <node name>, "nodes": {<name>: <node>}}'),
        ({**CURRENT, 'extra': 1}, 'fx_map is {"root": <node name>, "nodes": {<name>: <node>}}'),
        ({**CURRENT, 'root': None}, 'fx_map has no root: name the node at the top of the FX-Map in "root"'),
        ({**CURRENT, 'root': 'nowhere'}, 'the root names nowhere, which is no node of the list'),
    ],
)
def test_a_list_of_another_shape_or_with_no_root_is_refused(given: object, said: str) -> None:
    assert refusal(given) == said


@pytest.mark.parametrize(
    ('given', 'said'),
    [
        (
            {'root': '1', 'nodes': {**CURRENT['nodes'], 'leaf': {'type': ['quadrant']}}},
            "leaf: its type, ['quadrant'], is none of quadrant, switch, iterate and dot",
        ),
        (
            {'root': '1', 'nodes': {**CURRENT['nodes'], 'leaf': 'quadrant'}},
            'leaf: a node is an object, such as {"type": "quadrant"}, not \'quadrant\'',
        ),
        ({**CURRENT, 'root': 1}, 'the root is 1, a number: write a node\'s name as a string, "1"'),
        (
            edited({'1': {'type': 'iterate', 'numberadded': 4, 'repeated': 2}}),
            '1.repeated is 2, a number: write a node\'s name as a string, "2"',
        ),
    ],
    ids=['a type of another form', 'a node of another form', 'a root by a number', 'a child by a number'],
)
def test_a_name_type_or_node_of_another_form_is_refused_saying_what_it_takes(given: object, said: str) -> None:
    # ids look like numbers, and a list held raises TypeError on `in` (REVIEW.md SRV-308)
    assert refusal(given) == said


def test_the_list_describe_graph_writes_given_back_changes_nothing() -> None:
    # written's list, every kind of entry in it, read back by planned (REVIEW.md SRV-310)
    current = written(READ, INPUTS, {})
    assert planned(json.loads(json.dumps(current.fx_map)), current, TYPES_READ) == {
        **NOTHING_CHANGED,
        'kept': list(current.fx_map['nodes']),
    }


def test_an_unknown_type_is_refused_naming_the_types() -> None:
    assert refusal(edited({'leaf': {'type': 'square'}})) == (
        "leaf: its type, 'square', is none of quadrant, switch, iterate and dot"
    )


def test_an_existing_nodes_type_cant_change() -> None:
    assert refusal(edited({'6': {'type': 'switch'}})) == (
        '6 is a quadrant, and a node keeps its type: give a node of another type a new name'
    )


def test_a_name_neither_a_nodes_id_nor_starting_with_a_letter_is_refused() -> None:
    assert refusal(edited({'99': {'type': 'quadrant'}})) == (
        '99 is no node of this FX-Map: name an existing node by its id, and a new one by a name starting with a letter'
    )


def test_an_unknown_parameter_or_child_is_refused_naming_the_types() -> None:
    assert refusal(edited({'2': {'type': 'switch', 'output0': '3'}})) == (
        '2: a switch has no parameter or child output0. Its parameters: switch, randomseed, randominherited. Its '
        'children: if_false, if_true'
    )
    assert refusal(edited({'2': {'type': 'switch', 'functions': {'numberadded': '1'}}})) == (
        '2.numberadded: a switch has no such parameter. Its parameters: switch, randomseed, randominherited'
    )


def test_a_child_naming_no_node_is_refused() -> None:
    assert refusal(edited({'1': {'type': 'iterate', 'repeated': 'gone'}})) == (
        '1.repeated names gone, which is no node of the list'
    )
    assert refusal(edited({'1': {'type': 'iterate', 'repeated': ['2']}})) == (
        "1.repeated names ['2'], which is no node of the list"
    )


def test_a_cycle_is_refused() -> None:
    assert refusal(edited({'3': {'type': 'quadrant', 'top_left': '1'}})) == (
        "the list holds a cycle, which an FX-Map can't draw: 1 -> 2 -> 3 -> 1"
    )


@pytest.mark.parametrize(
    ('node', 'said'),
    [
        ({'type': 'quadrant', 'patternrotation': 'big'}, "6.patternrotation takes a number, not 'big'"),
        ({'type': 'quadrant', 'patternsize': [1, 2, 3]}, '6.patternsize takes a list of 2 numbers, not [1, 2, 3]'),
        ({'type': 'quadrant', 'imageindex': True}, '6.imageindex takes a whole number, not True'),
        ({'type': 'quadrant', 'imagepremul': 1}, '6.imagepremul takes true or false, not 1'),
        (
            {'type': 'quadrant', 'patterntype': 'star'},
            "6.patterntype takes one of null, image_entry, square and disc, not 'star'",
        ),
        (
            {'type': 'quadrant', 'blendingmode': 'copy'},
            "6.blendingmode takes one of addsub, max and alphablend, not 'copy'",
        ),
    ],
)
def test_a_value_that_isnt_its_parameters_type_is_refused(node: dict[str, object], said: str) -> None:
    assert refusal(edited({'6': node})) == said


def test_a_function_is_an_expression_or_kept() -> None:
    assert refusal(edited({'6': {'type': 'quadrant', 'functions': {'patternrotation': 3}}})) == (
        '6.patternrotation: a function is set_function\'s expression, a string, {"changes": [...]} or {"kept": true}, '
        'not 3'
    )
    assert refusal(edited({'6': {'type': 'quadrant', 'functions': ['patternrotation']}})) == (
        "6: functions is {parameter: expression}, not ['patternrotation']"
    )


def test_kept_is_refused_where_no_function_is_held() -> None:
    said = '{"kept": true} keeps a function Designer holds, and %s has none: give an expression'
    assert (
        refusal(
            edited(
                {
                    '3': {
                        'type': 'quadrant',
                        'patterntype': 'square',
                        'opacity': [0.5, 0.5, 0.5, 1.0],
                        'functions': {'opacity': KEPT},
                    }
                }
            )
        )
        == said % '3.opacity'
    )
    assert refusal(edited({'leaf': {'type': 'quadrant', 'functions': {'opacity': KEPT}}})) == said % 'leaf.opacity'


def test_a_value_beside_an_expression_is_refused() -> None:
    assert refusal(
        edited({'6': {'type': 'quadrant', 'patternrotation': 0.5, 'functions': {'patternrotation': '$depth'}}})
    ) == ('6.patternrotation: its function computes it, so the list gives it no value')


def test_a_kept_functions_value_is_given_as_listed_or_left_out() -> None:
    # setting a value deletes the parameter's function (GUIDE.md, Functions: Exposing a parameter)
    left_out = edited({'6': {'type': 'quadrant', 'functions': {'patternrotation': KEPT}}})
    assert plan_of(left_out) == NOTHING_CHANGED
    assert refusal(
        edited({'6': {'type': 'quadrant', 'patternrotation': 0.5, 'functions': {'patternrotation': KEPT}}})
    ) == (
        '6.patternrotation keeps its function, and setting its value would delete it: give no value, or the one '
        'describe_graph lists, or leave the function out to delete it'
    )


# --- the tool, the read and the edit faked ---------------------------------------------------------------------------

LEAF_ID = '6'
TARGET: _FxMapTarget = {
    'graph': 'pkg:///G',
    'node': '9',
    'root': '6',
    'nodes': {LEAF_ID: {'definition': QUADRANT, 'parameters': {}, 'children': {}, 'functions': {}}},
    'enums': {},
    'inputs': {n: {'type': 'float', 'getter': 'get_float1'} for n in ('k', '#v')},  # the graph's, then the node's
    'fed': {'#v': {'end': '12.unique_filter_output', 'type': 'float'}},
    'functions': {},
    'library': '/none',
    'types': TYPES_READ,
}


BUILT = 'FX-Map 9 of graph G: kept 1 node, made 0, deleted 0'  # the build's line


def faked(monkeypatch: pytest.MonkeyPatch, target: _FxMapTarget = TARGET) -> Faked:
    """The bridge answering the read with `target`, and `_edit`'s calls kept, answered with BUILT."""
    return Faked(monkeypatch, 'FX_MAP_TARGET=%s\n' % json.dumps(target), BUILT + '\n')


def leaf(**functions: str) -> dict[str, object]:
    """The list of TARGET, its Quadrant given `functions`."""
    return {'root': LEAF_ID, 'nodes': {LEAF_ID: {'type': 'quadrant', 'functions': functions}}}


def test_the_list_is_read_planned_compiled_and_built_in_one_undo_step(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = faked(monkeypatch)
    said = server.set_fx_map('9', leaf(opacity='float4(k, k, k, $depthpow2)'), graph='G')
    assert fake.reads == ["fx_map_target('G', '9')"]
    [(call, label)] = fake.edits
    assert call.startswith('set_fx_map(') and label == 'Claude: set FX-Map 9'
    graph, target, plan = arguments(call)
    # the read passed back for the build to check it again, and each function compiled with the kind fxmap, reading
    # the graph's inputs, the FX-Map node's input images sampled
    assert (graph, target) == ('G', TARGET)
    compiled = compile_expression('float4(k, k, k, $depthpow2)', {'k': 'float'}, {}, images=True, kind='fxmap')
    # the whole plan, as the build reads it (REVIEW.md SRV-310)
    assert plan == {
        'kept': [LEAF_ID],
        'made': [],
        'deleted': [],
        'values': [],
        'functions': [{'node': LEAF_ID, 'parameter': 'opacity', 'function': compiled}],
        'links': [],
        'root': None,
    }
    assert said == BUILT


def test_a_function_reads_a_value_connected_into_the_fx_map_node(monkeypatch: pytest.MonkeyPatch) -> None:
    # as set_function's reads its node's (REVIEW.md SRV-423)
    fake = faked(monkeypatch)
    assert server.set_fx_map('9', leaf(patternrotation='#v * k')) == BUILT
    [(call, _)] = fake.edits
    plan = arguments(call)[2]
    compiled = compile_expression('#v * k', {'k': 'float', '#v': 'float'}, {}, images=True, kind='fxmap')
    built = {'node': LEAF_ID, 'parameter': 'patternrotation', 'function': compiled}
    assert isinstance(plan, dict) and plan['functions'] == [built]


@pytest.mark.parametrize(
    ('fed', 'expression', 'refusal'),
    [
        (
            TARGET['fed'],
            '#w',
            '6.patternrotation: column 1: the FX-Map node has no input value `#w`; its input values are #v.',
        ),
        (
            {'#v': None},
            '#v = 1; #v',
            "6.patternrotation: column 1: `#v` is an input value of the FX-Map node: it can't be bound.",
        ),
        (
            {'#v': None},
            'k\n#half',
            "6.patternrotation: line 2, column 1: `#half` starts its statement and reads as an input value's name, "
            'which the FX-Map node lacks: a comment starts with `# `.',
        ),
        (
            {'#v': None},
            '#v',
            '6.patternrotation: 9.#v has nothing connected: connect a value into it first '
            "(apply_edits' connect to input '#v').",
        ),
        (
            {'#v': {'end': '12.unique_filter_output', 'type': 'float4'}},
            '#v',
            '6.patternrotation: 9.#v is an input value of type float, and 12.unique_filter_output, connected into it, '
            'gives float4, which Designer reads wrongly: connect that output into another #name.',
        ),
    ],
    ids=[
        'a name the node lacks',
        'a value bound',
        'a comment read as a name',
        'nothing connected',
        'fed another type',
    ],
)
def test_an_input_value_set_function_would_refuse_is_refused(
    monkeypatch: pytest.MonkeyPatch, fed: dict[str, _End | None], expression: str, refusal: str
) -> None:
    # each names the function's place, and the FX-Map node as the one with the input values (REVIEW.md SRV-426)
    fake = faked(monkeypatch, {**TARGET, 'fed': fed})
    with pytest.raises(ToolError) as e:
        server.set_fx_map('9', leaf(patternrotation=expression))
    assert str(e.value) == refusal + ' Nothing was changed.'
    assert fake.edits == []


def test_a_function_sampling_the_fx_maps_input_image_is_built(monkeypatch: pytest.MonkeyPatch) -> None:
    # compiled with the FX-Map node's input images, as written compiles it back
    # (test_fx_map_list.py, test_a_function_sampling_the_fx_maps_input_image_is_written_as_its_expression)
    fake = faked(monkeypatch)
    server.set_fx_map('9', leaf(opacity='sample(0, $pos)'))
    assert len(fake.edits) == 1


@pytest.mark.parametrize(
    ('functions', 'said'),
    [
        ({'opacity': 'nope + 1'}, '6.opacity: '),
        ({'patternrotation': 'float2(1, 2)'}, '6.patternrotation takes a float, and the expression gives a float2'),
        (
            {'imageindex': '$number'},
            '6.imageindex takes an int, and the expression gives a float: write int(c) for its',
        ),
        (
            {'randomseed': '$number'},
            '6.randomseed takes an int, and the expression gives a float: in a seed, Designer computes int() of a float',
        ),
    ],
)
def test_a_function_refused_changes_nothing(
    monkeypatch: pytest.MonkeyPatch, functions: dict[str, str], said: str
) -> None:
    fake = faked(monkeypatch)
    with pytest.raises(ToolError) as e:
        server.set_fx_map('9', leaf(**functions))
    assert said in str(e.value) and str(e.value).endswith('Nothing was changed.')
    assert fake.edits == []


def test_a_list_refused_changes_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = faked(monkeypatch)
    with pytest.raises(ToolError) as e:
        server.set_fx_map('9', {'root': LEAF_ID, 'nodes': {}})
    assert str(e.value) == 'the root names 6, which is no node of the list. Nothing was changed.'
    assert fake.edits == []


def test_the_build_reads_the_target_and_the_plan_as_the_server_sends_them(faked_helpers: types.ModuleType) -> None:
    # the helpers can't import the server's types, so they hold their own: the same fields, each of the same type, as
    # test_set_function.py compares _Target (REVIEW.md HLP-367). The read's nodes are compared by test_function_reads.py
    h = faked_helpers
    assert plain(h._Made) == plain(Made)
    assert plain(h._LinkSet) == plain(LinkSet)
    assert fields(h._FunctionBuilt, 'function') == fields(tool._FunctionBuilt, 'function')
    assert fields(h._FxPlan, 'values', 'functions') == fields(tool._FxPlan, 'values', 'functions')
    assert fields(h._ValueSet, 'value') == fields(ValueSet, 'value')
    assert fields(h._FxParameter, 'default') == fields(ParameterRead, 'default')
    assert fields(h._FxMapTarget, 'nodes', 'types') == fields(_FxMapTarget, 'nodes', 'types')
    # the fields that differ on purpose, one by one: a function built always has its text, as test_set_function.py
    # compares _Function; a value set is Json, as _make_value takes it, since a list of
    # Value is no list of Json to mypy; a default is what fmt reads, its vectors tuples, which JSON makes lists
    built = typing.get_type_hints(h._FxPlan)['functions']
    assert typing.get_origin(built) is list and typing.get_args(built) == (h._FunctionBuilt,)
    assert typing.get_type_hints(tool._FxPlan)['functions'] == list[tool._FunctionBuilt]
    assert typing.get_type_hints(h._FunctionBuilt)['function'] == h._Function | None
    assert typing.get_type_hints(tool._FunctionBuilt)['function'] == Compiled | None
    values = typing.get_type_hints(h._FxPlan)['values']
    assert typing.get_origin(values) is list and typing.get_args(values) == (h._ValueSet,)
    assert typing.get_type_hints(tool._FxPlan)['values'] == list[ValueSet]
    assert typing.get_type_hints(h._ValueSet)['value'] == h.Json
    assert typing.get_type_hints(ValueSet)['value'] == Value | None
    assert typing.get_type_hints(h._FxParameter)['default'] == h.Shown
    assert typing.get_type_hints(ParameterRead)['default'] == Value
    by_type = typing.get_type_hints(h._FxMapTarget)['types']
    assert typing.get_origin(by_type) is dict and typing.get_args(by_type)[0] is str
    assert typing.get_args(typing.get_args(by_type)[1]) == (str, h._FxParameter)
    assert typing.get_type_hints(_FxMapTarget)['types'] == dict[str, dict[str, ParameterRead]]


class Linked:
    """A node of an FX-Map's graph, faked for the build's links: the child under each input, a property being its
    input's id. Each change of a node of `graph` records whether the graph then holds a cycle."""

    def __init__(self, name: str, graph: 'Linking') -> None:
        self.name, self.graph = name, graph
        self.inputs: dict[str, Linked] = {}

    def getPropertyFromId(self, pid: str, category: object) -> str:
        return pid

    def deletePropertyConnections(self, prop: str) -> None:
        self.inputs.pop(prop, None)
        self.graph.stepped()

    def newPropertyConnectionFromId(self, output: str, parent: 'Linked', input_id: str) -> None:
        assert output == 'unique_filter_output'
        parent.inputs[input_id] = self
        self.graph.stepped()


class Linking:
    """Faked nodes by name, and each step's state: whether it held a cycle."""

    def __init__(self, *names: str) -> None:
        self.nodes = {name: Linked(name, self) for name in names}
        self.cycles: list[bool] = []

    def stepped(self) -> None:
        def under(n: Linked, seen: tuple[str, ...]) -> bool:
            return n.name in seen or any(under(c, (*seen, n.name)) for c in n.inputs.values())

        self.cycles.append(any(under(n, ()) for n in self.nodes.values()))

    def children(self) -> dict[str, dict[str, str]]:
        return {name: {i: c.name for i, c in n.inputs.items()} for name, n in self.nodes.items()}


def test_the_links_hold_no_cycle_at_any_step(faked_helpers: types.ModuleType) -> None:
    # r > a > b becomes r > b > a, the list naming b before a. Linked under b while b is under it, a made a cycle,
    # and a compute while one stands crashed Designer (REVIEW.md HLP-368)
    faked = Linking('r', 'a', 'b')
    faked.nodes['r'].inputs['output0'] = faked.nodes['a']
    faked.nodes['a'].inputs['output0'] = faked.nodes['b']
    links: list[LinkSet] = [
        {'node': 'r', 'input': 'output0', 'child': 'b'},
        {'node': 'b', 'input': 'output0', 'child': 'a'},
        {'node': 'a', 'input': 'output0', 'child': None},
    ]
    faked_helpers._linked(faked.nodes, links)
    assert faked.children() == {'r': {'output0': 'b'}, 'a': {}, 'b': {'output0': 'a'}}
    assert faked.cycles and not any(faked.cycles), faked.cycles


MEASURED_VARIABLES = ('$number', '$depth', '$depthpow2', '$pos')  # the variables the fx_maps checks measured


def reading(variable: str, getter: str | None) -> str:
    """An expression reading `variable`, or calling rand, of the type a parameter's getter gives: an int, or a bool."""
    read = {'$pos': '$pos.x', 'rand(max)': 'rand(4)'}.get(variable, variable)
    return 'int(%s)' % read if getter == 'get_integer1' else '%s > 0.5' % read


@pytest.mark.parametrize(
    ('definition', 'pid', 'variable'),
    [(d, pid, v) for d, by_pid in tool.WARNED.items() for pid in by_pid for v in (*MEASURED_VARIABLES, 'rand(max)')],
)
def test_a_function_reading_a_variable_where_it_gives_one_value_is_built_with_a_warning(
    monkeypatch: pytest.MonkeyPatch, definition: str, pid: str, variable: str
) -> None:
    # each parameter the fx_maps checks measured giving every copy and node the same value, each warning saying what to
    # give instead (REVIEW.md SRV-311, SRV-313; the user, 2026-12-02: warn, not refuse). rand(max) is 0 there (the live
    # check check_where_rand_gives_0_in_an_fx_map; the user, 2026-12-29)
    fake = faked(monkeypatch)
    node: dict[str, object] = {
        'type': TYPES[definition],
        'functions': {pid: reading(variable, TYPES_READ[definition][pid]['getter'])},
    }
    said = server.set_fx_map('9', {'root': LEAF_ID, 'nodes': {LEAF_ID: {'type': 'quadrant'}, 'new': node}})
    measured = (
        ('it reads 0', 'give it a value, or a function of graph inputs and numbers')
        if pid == 'patterntype'
        else ('every copy and every node gets the same value', 'give it a value')
    )
    assert len(fake.edits) == 1
    assert said == BUILT + '\nWarning: new.%s reads `%s`, but there %s: %s.' % (
        pid,
        variable,
        *measured,
    )


def test_the_variables_warned_of_are_those_the_fx_maps_checks_measured() -> None:
    # a variable dropped from FX_MAP_VARIABLES would lose its warnings (REVIEW.md SRV-314)
    assert sorted(tool.FX_MAP_VARIABLES) == sorted(fresh('fx_maps.readings').FX_VARIABLES) == sorted(MEASURED_VARIABLES)


def test_each_check_a_warning_names_is_a_check_of_the_fx_maps_category() -> None:
    # the warnings name the check that measured what they say (REVIEW.md SRV-314)
    checks = fresh('fx_maps.checks')
    named = typing.get_args(tool.Check.__value__)
    assert {m.check for by_pid in tool.WARNED.values() for m in by_pid.values()} == set(named)
    assert all(callable(getattr(checks, name, None)) for name in named), named


def test_fx_maps_description_names_each_parameter_warned_of() -> None:
    # the agent reads the warned set in fx_map's description, and in the guide's section FX-Map node lists
    # (test_guide.py), which says what is refused there (REVIEW.md SRV-313, SRV-410)
    described = ' '.join(_described('set_fx_map', 'fx_map').split())
    (said,) = re.findall(r"The first three don't vary on .+?\.", described)
    warned = {pid for by_pid in tool.WARNED.values() for pid in by_pid}
    assert {pid for pid in warned if pid not in said} == set()


def test_fx_maps_description_names_each_parameter_of_a_node() -> None:
    # PARAMETERS: those that the node_copies checks set in Designer
    described = _described('set_fx_map', 'fx_map')
    for kind, name in (('quadrant', "A quadrant's: "), ('switch', "A switch's: "), ('iterate', "An iterate's: ")):
        said = re.split(r'\.\s|;', described.split(name, 1)[1], maxsplit=1)[0]
        assert fresh('node_copies.fx_map').PARAMETERS[kind] <= set(re.findall(r'\w+', said)), kind


def test_the_parameters_warned_of_are_those_measured_giving_one_value() -> None:
    # the warnings follow the measurement, parameter by parameter (REVIEW.md SRV-311): every parameter whose function
    # gave every copy and every node the same value
    same: dict[str, tuple[str, ...]] = fresh('fx_maps.readings').SAME_EVERYWHERE
    definitions = {'a Quadrant': QUADRANT, 'a Switch': SWITCH, 'an Iterate': ITERATE}
    measured = {(definitions[reader], pid) for reader, pids in same.items() for pid in pids}
    assert {(d, pid) for d, by_pid in tool.WARNED.items() for pid in by_pid} == measured
    # a loop gives no value on the same ones (check_what_each_parameters_function_returns; REVIEW.md SRV-410)
    assert {(d, pid) for d in tool.WARNED for pid in LOST_ON[d]} == measured


@pytest.mark.parametrize(
    'functions',
    [
        {'imageindex': 'int($number)'},
        {'patternsize': 'float2($number / 4, 1)'},
        {'branchoffset': 'float2($number / 4, 0)'},
        {'patternsuppl': '$number'},
        {'opacity': 'float4(0, 0, 0, rand(1))', 'patternrotation': 'rand(1)'},
    ],
)
def test_a_parameter_whose_function_gives_each_its_own_value_takes_it_with_no_warning(
    monkeypatch: pytest.MonkeyPatch, functions: dict[str, str]
) -> None:
    # each copy's own $number returned there (the fx_maps checks, check_what_each_parameters_function_returns), and a
    # rand(1) of its own (check_rand_in_an_fx_maps_copies)
    fake = faked(monkeypatch)
    assert server.set_fx_map('9', leaf(**functions)) == BUILT
    assert len(fake.edits) == 1


LOOP = 'n = 0\nfor i in range(2):\n    n = n + 1\n'


@pytest.mark.parametrize(('definition', 'pid'), [(d, pid) for d, by_pid in tool.WARNED.items() for pid in by_pid])
@pytest.mark.parametrize('called', [False, True], ids=['its own loop', "a function graph's"])
def test_a_loop_where_it_gives_no_value_is_refused(
    monkeypatch: pytest.MonkeyPatch, definition: str, pid: str, called: bool
) -> None:
    # Designer gives another value there, raising nothing: the parameters a variable is warned of on, which the fx_maps
    # checks measured (check_what_each_parameters_function_returns; REVIEW.md SRV-410)
    result = 'n' if TYPES_READ[definition][pid]['getter'] == 'get_integer1' else 'n > 1'
    looped = compile_expression(LOOP + result, {}, {}, defining='looped')
    resource: _Resource = {
        'inputs': {},
        'output': looped['type'],
        'calls': [],
        'samples': [],
        'variables': [],
        'loops': looped['loops'],
        'rand': False,
    }
    functions: dict[str, _Resource] = {
        'looped': resource,
        'calling': {**resource, 'calls': ['looped'], 'loops': False},
    }
    fake = faked(monkeypatch, {**TARGET, 'functions': functions})
    node: dict[str, object] = {
        'type': TYPES[definition],
        'functions': {pid: 'calling()' if called else LOOP + result},
    }
    with pytest.raises(ToolError) as e:
        server.set_fx_map('9', {'root': LEAF_ID, 'nodes': {LEAF_ID: {'type': 'quadrant'}, 'new': node}})
    assert str(e.value) == (
        "new.%s: its function holds a loop, or calls a function graph holding one, and a loop's value is lost there: "
        'give it a value, or a function without a loop. Nothing was changed.' % pid
    )
    assert fake.edits == []


@pytest.mark.parametrize(('definition', 'pid'), [(d, pid) for d, by_pid in tool.WARNED.items() for pid in by_pid])
def test_an_input_value_where_it_is_lost_is_refused(monkeypatch: pytest.MonkeyPatch, definition: str, pid: str) -> None:
    # on the same parameters as a loop's, in set_function's words (check_what_each_parameters_function_returns;
    # REVIEW.md SRV-423)
    fake = faked(monkeypatch)
    result = 'int(#v)' if TYPES_READ[definition][pid]['getter'] == 'get_integer1' else '#v > 1'
    node: dict[str, object] = {'type': TYPES[definition], 'functions': {pid: result}}
    with pytest.raises(ToolError) as e:
        server.set_fx_map('9', {'root': LEAF_ID, 'nodes': {LEAF_ID: {'type': 'quadrant'}, 'new': node}})
    assert str(e.value) == (
        'new.%s: its function reads #v, and an input value is lost there: give it a value, or a function without an '
        'input value. Nothing was changed.' % pid
    )
    assert fake.edits == []


def test_a_loop_is_built_on_the_other_parameters(monkeypatch: pytest.MonkeyPatch) -> None:
    # and a loop the result doesn't use builds nothing, on patterntype too
    fake = faked(monkeypatch)
    assert server.set_fx_map('9', leaf(imageindex=LOOP + 'n', patternrotation=LOOP + 'float(n)')) == BUILT
    assert server.set_fx_map('9', leaf(patterntype=LOOP + '2 if k > 1 else int(3)')).startswith(BUILT + '\nWarning: ')
    assert len(fake.edits) == 2


def test_a_variable_the_warnings_dont_name_is_built_with_no_warning(monkeypatch: pytest.MonkeyPatch) -> None:
    # set_fx_map warns only of the four variables measured on each parameter (FX_MAP_VARIABLES): $tiling, unmeasured on
    # patterntype, is built with no warning (designer_helpers/fx_maps.py's docstring; REVIEW.md HLP-370)
    fake = faked(monkeypatch)
    assert server.set_fx_map('9', leaf(patterntype='int($tiling)')) == BUILT
    assert len(fake.edits) == 1


def test_the_result_names_what_each_function_doesnt_use(monkeypatch: pytest.MonkeyPatch) -> None:
    # each by its node and its parameter. A variable only an unused name reads isn't warned of
    fake = faked(monkeypatch)
    given = leaf(patternrotation='turn = k / 2\nk', patterntype='d = $depth; int(k)', patternsuppl='k')
    assert server.set_fx_map('9', given).splitlines() == [
        BUILT,
        UNUSED % ('6.patterntype', '`d` (column 1)'),
        UNUSED % ('6.patternrotation', '`turn` (line 1, column 1)'),
    ]
    assert len(fake.edits) == 1


def test_the_build_links_through_linked(faked_helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    # the links emptied first, then made, so that no step holds a cycle (REVIEW.md HLP-368, TST-1180)
    h, target = faked_helpers, {'node': '9'}
    for name, value in {
        '_graph_to_edit': lambda identifier: None,
        '_fx_map_target': lambda g, node_id: target,
        '_node': lambda g, node_id: None,
        '_fx_map_graph': lambda node: mock.MagicMock(),
        '_nodes': lambda fg: [mock.Mock(**{'getIdentifier.return_value': n}) for n in ('1', '2')],
        '_comments_on': lambda fx_graph, nodes: [],
        '_print_done': lambda *args: None,
    }.items():
        monkeypatch.setitem(vars(h), name, value)
    linked: list[tuple[list[str], list[LinkSet]]] = []
    monkeypatch.setitem(vars(h), '_linked', lambda by_id, links: linked.append((sorted(by_id), links)))
    links: list[LinkSet] = [{'node': '1', 'input': 'output0', 'child': '2'}]
    plan: Plan = {**NOTHING_CHANGED, 'kept': ['1', '2'], 'links': links}
    h.set_fx_map('G', target, plan)
    assert linked == [(['1', '2'], links)]


def test_the_build_refuses_an_fx_map_changed_since_the_read(
    faked_helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    # a link made since the read, such as the user's, could close a cycle the plan never saw (REVIEW.md HLP-368,
    # HLP-370): nothing is made or linked, and the advice keeps the change it found
    h = faked_helpers
    changed: _FxMapTarget = {**TARGET, 'nodes': {LEAF_ID: fx_node(QUADRANT, {'output0': '7'}), '7': fx_node(QUADRANT)}}
    made: list[str] = []
    linked: list[list[LinkSet]] = []

    def new_node(fx_graph: object, definition: str) -> mock.Mock:
        made.append(definition)
        return mock.Mock()

    for name, value in {
        '_graph_to_edit': lambda identifier: None,
        '_fx_map_target': lambda g, node_id: changed,
        '_node': lambda g, node_id: None,
        '_fx_map_graph': lambda node: None,
        '_nodes': lambda fg: [],
        '_new_node': new_node,
        '_linked': lambda by_id, links: linked.append(links),
        '_print_done': lambda *args: None,
    }.items():
        monkeypatch.setitem(vars(h), name, value)
    links: list[LinkSet] = [{'node': LEAF_ID, 'input': 'output0', 'child': 'leaf'}]
    plan: Plan = {
        **NOTHING_CHANGED,
        'made': [{'name': 'leaf', 'definition': QUADRANT, 'position': (0.0, 0.0)}],
        'links': links,
    }
    with pytest.raises(RuntimeError) as e:
        h.set_fx_map('G', TARGET, plan)
    assert str(e.value) == (
        'the FX-Map 9 changed since set_fx_map read it; nothing was changed: read it again with describe_graph and give '
        'set_fx_map the list edited from that'
    )
    assert (made, linked) == ([], [])


def test_a_warned_function_given_back_unchanged_gives_no_warning(monkeypatch: pytest.MonkeyPatch) -> None:
    # a list sent back as describe_graph wrote it compiles nothing, so warns of nothing; changed, it is warned of
    # (REVIEW.md TST-1180)
    function = compile_expression('$number > 0.5', {}, {}, images=True, kind='fxmap')
    held = fx_node(QUADRANT, functions={'randominherited': read_of(function)})
    fake = faked(monkeypatch, {**TARGET, 'nodes': {LEAF_ID: held}})
    assert server.set_fx_map('9', leaf(randominherited='$number > 0.5')) == BUILT
    assert server.set_fx_map('9', leaf(randominherited='$number > 1.5')).startswith(
        BUILT + '\nWarning: 6.randominherited'
    )
    assert len(fake.edits) == 2


@pytest.mark.parametrize('definition', [QUADRANT, SWITCH, ITERATE])
def test_a_seeds_function_computing_with_bits_is_built_with_one_warning(
    monkeypatch: pytest.MonkeyPatch, definition: str
) -> None:
    # as set_function's (test_set_function.py, every operation), on each type's randomseed and on no other parameter,
    # and none on a function given back as it is (the user, 2026-12-29: warn, not refuse)
    fake = faked(monkeypatch)
    text = 'int($number + 1)'
    node = {'type': TYPES[definition], 'functions': {'randomseed': text}}
    said = server.set_fx_map('9', {'root': LEAF_ID, 'nodes': {LEAF_ID: {'type': 'quadrant'}, 'new': node}})
    assert re.fullmatch(
        re.escape(BUILT)
        + r'\nWarning: new\.randomseed: in a seed, Designer computes \+ of two floats and int\(\) of a '
        r"float with .+ What works: get_guide\('FX-Map node lists'\)\.",
        said,
    )
    assert server.set_fx_map('9', leaf(imageindex=text)) == BUILT
    assert server.set_fx_map('9', leaf(randomseed='int(13) if $number < 32 else int(7932)')) == BUILT
    function = compile_expression(text, {}, {}, images=True, kind='fxmap')
    held = fx_node(QUADRANT, functions={'randomseed': read_of(function)})
    faked(monkeypatch, {**TARGET, 'nodes': {LEAF_ID: held}})
    assert server.set_fx_map('9', leaf(randomseed=text)) == BUILT
    assert len(fake.edits) == 3


def test_a_text_that_no_longer_compiles_given_back_as_listed_leaves_its_function(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # a function graph got an input since: the list holds the text to correct. Given back uncorrected, the function is
    # left as it is, and changed, it is built or refused, never something else (REVIEW.md SRV-411)
    text = 'turn = 0.0\nfor i in range(2):\n    turn = turn + paint(k)\nturn'
    paint: _Resource = {
        'inputs': {'a': {'type': 'float', 'getter': 'get_float1'}},
        'output': 'float',
        'calls': [],
        'samples': [],
        'variables': [],
        'loops': False,
        'rand': False,
    }
    function = compile_expression(
        text, {'k': 'float'}, {'paint': Resource({'a': 'float'}, 'float', ())}, images=True, kind='fxmap'
    )
    held = fx_node(QUADRANT, functions={'patternrotation': read_of(function)})
    wider: _Resource = {**paint, 'inputs': {**paint['inputs'], 'b': paint['inputs']['a']}}
    fake = faked(monkeypatch, {**TARGET, 'nodes': {LEAF_ID: held}, 'functions': {'paint': wider}})
    assert server.set_fx_map('9', leaf(patternrotation=text)) == BUILT
    [(call, _)] = fake.edits
    assert "'functions': []" in call and "'deleted': []" in call
    with pytest.raises(ToolError, match=r'6\.patternrotation: .*paint takes 2 arguments'):
        server.set_fx_map('9', leaf(patternrotation=text.replace('0.0', '1.0')))
    assert server.set_fx_map('9', leaf(patternrotation=text.replace('(k)', '(k, 1)'))) == BUILT
    assert len(fake.edits) == 2
