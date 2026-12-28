"""An FX-Map's graph as a node list (ROADMAP item 115, step 3): fx_map_list.py, which writes the graph read from
Designer as the list; and describe_graph's FX-Map branch (server_tools/discovery.py), the helper's answer faked."""

import json

import pytest
from fx_map_list import (
    BLENDING_MODES,
    CHILDREN,
    KEPT,
    TYPES,
    FunctionRead,
    NodeRead,
    ParameterRead,
    Read,
    Value,
    listed,
    planned,
    written,
)
from test_function_shown import HALF, lost
from test_function_text import function, node

from conftest import fake_bridge, server
from function_compiler import Function, compile_expression
from function_text import NO_FORM
from server_tools.discovery import AS_LIST, _FxMapRead
from server_tools.functions import _Resource

QUADRANT, SWITCH, ITERATE, DOT = ('sbs::fxmap::' + d for d in ('paramset', 'markov2', 'addnode', 'passthrough'))
INPUTS = {'f': 'float'}  # the graph's inputs, as the compiler reads them


def fx_node(
    definition: str,
    children: dict[str, str] | None = None,
    functions: dict[str, FunctionRead] | None = None,
    **parameters: Value,
) -> NodeRead:
    """A node of the FX-Map's graph as the helper reads it: its parameters away from their defaults, as Designer holds
    them, an enum's by its int."""
    return {
        'definition': definition,
        'parameters': parameters,
        'children': children or {},
        'functions': functions or {},
    }


def read_of(f: Function) -> FunctionRead:
    """A function read, its nodes' Designer ids 10, 11..., each listed as `line of <id>`."""
    ids = [str(10 + k) for k in range(len(f['nodes']))]
    return {'function': f, 'ids': ids, 'why': None, 'lines': ['line of %s' % i for i in ids]}


DEPTH = function(
    2, node('get_float1', 'float', '$depth'), node('const_float1', 'float', 0.25), node('mul', 'float', a=0, b=1)
)
NUMBER = function(
    2, node('get_float1', 'float', '$number'), node('const_float1', 'float', 1.0), node('gt', 'bool', a=0, b=1)
)
POS = function(0, node('get_float2', 'float2', '$pos'))
DEPTHPOW2 = function(
    2, node('get_float1', 'float', '$depthpow2'), node('get_float1', 'float', 'f'), node('add', 'float', a=0, b=1)
)
# $depth + $depth, read by two get nodes, beside a const_float1 feeding nothing: built from its expression, it makes one
# get node and drops the const_float1 (function_shown.normalized)
TWICE = function(
    2,
    node('get_float1', 'float', '$depth'),
    node('get_float1', 'float', '$depth'),
    node('add', 'float', a=0, b=1),
    node('const_float1', 'float', 0.5),
)
# set('probe', 0.5), then (1, 1, 1, 1): a sequence, which set_function's expression can't write. Node 13 is the
# sequence, the first node met from the output
SEQUENCE = function(
    3,
    node('const_float1', 'float', 0.5),
    node('set', 'float', 'probe', value=0),
    node('const_float4', 'float4', (1.0, 1.0, 1.0, 1.0)),
    node('sequence', 'float4', seqin=1, seqlast=2),
)
# the read of an Iterate (1) over a Dot (2) and a Switch (3), the Dot over a Quadrant (4), the Switch over it and
# another Quadrant (5); a Quadrant (6) under all four inputs of 5 and under 4's first; and a Quadrant under no node (7),
# first in Designer's order. Its enums as Designer's types give them, blendingmode's those of the compositing blend
READ: Read = {
    'root': '1',
    'nodes': {
        '7': fx_node(QUADRANT),
        '6': fx_node(
            QUADRANT,
            functions={
                'patternsize': read_of(POS),
                'patternrotation': read_of(DEPTH),
                'patternsuppl': read_of(DEPTHPOW2),
            },
            imagefiltering=2,
        ),
        '5': fx_node(
            QUADRANT,
            {'output0': '6', 'output1': '6', 'output2': '6', 'output3': '6'},
            {'patternsuppl': read_of(TWICE)},
            patterntype=3,
            patternsize=[0.5, 0.25],
            patternrotation=0.30000001192092896,  # 0.3 in 32 bits, as Designer holds it
            blendingmode=1,
        ),
        '4': fx_node(
            QUADRANT, {'output0': '6'}, {'opacity': read_of(SEQUENCE)}, patterntype=2, blendingmode=2, imagepremul=True
        ),
        '3': fx_node(SWITCH, {'output0': '4', 'output1': '5'}, {'switch': read_of(NUMBER)}, randomseed=7),
        '2': fx_node(DOT, {'output': '4'}),
        '1': fx_node(ITERATE, {'output0': '2', 'output1': '3'}, numberadded=3),
    },
    'enums': {
        'patterntype': {'null': 0, 'image_entry': 1, 'square': 2, 'disc': 3},
        'imagefiltering': {'bilinearmipmaps': 0, 'bilinear': 1, 'nearest': 2},
        'blendingmode': {'copy': 0, 'add': 1, 'substract': 2},
    },
}
FOUR = {'top_left': '6', 'top_right': '6', 'bottom_left': '6', 'bottom_right': '6'}
LISTED = {
    'root': '1',
    'nodes': {
        '1': {'type': 'iterate', 'numberadded': 3, 'background': '2', 'repeated': '3'},
        '2': {'type': 'dot', 'child': '4'},
        '3': {
            'type': 'switch',
            'randomseed': 7,
            'if_false': '4',
            'if_true': '5',
            'functions': {'switch': '$number > 1'},
        },
        '4': {
            'type': 'quadrant',
            'patterntype': 'square',
            'blendingmode': 'alphablend',
            'imagepremul': True,
            'top_left': '6',
            'functions': {'opacity': KEPT},
        },
        '5': {
            'type': 'quadrant',
            'patterntype': 'disc',
            'patternsize': [0.5, 0.25],
            'patternrotation': 0.3,
            'blendingmode': 'max',
            **FOUR,
            'functions': {'patternsuppl': '$depth + $depth'},
        },
        '6': {
            'type': 'quadrant',
            'imagefiltering': 'nearest',
            'functions': {'patternsize': '$pos', 'patternrotation': '$depth * 0.25', 'patternsuppl': '$depthpow2 + f'},
        },
        '7': {'type': 'quadrant'},
    },
}
KEPT_LINE = (
    "4.opacity: the nodes of its function are kept as Designer holds them, as set_function's expression can't write "
    'node 13 (sequence): %s.' % NO_FORM
)
# SEQUENCE's nodes, as read_of lists them, after the line naming node 4's opacity
KEPT_NODES = (
    "The nodes of 4.opacity's function, as Designer holds them:\nline of 10\nline of 11\nline of 12\nline of 13\n"
)
CHANGED_LINE = (
    '5.patternsuppl: built from its expression, as set_fx_map builds a changed one, it makes one get node of each '
    'name (1 fewer) and drops 1 node that feeds nothing the output reads.'
)


def test_each_node_is_written_with_its_type_parameters_children_and_functions() -> None:
    fx_map, lines, kept_nodes = written(READ, INPUTS, {})[:3]
    assert fx_map == LISTED
    # a line for each function kept, and for each whose nodes would change, built again from its expression (REVIEW.md
    # SRV-303)
    assert lines == [KEPT_LINE, CHANGED_LINE]
    # the kept function's nodes, after a line naming it (SRV-304)
    assert kept_nodes == [KEPT_NODES]


def test_the_nodes_are_listed_from_the_root_down_then_those_under_no_node() -> None:
    # each node after the one above it, children in their inputs' order; a node under several, once
    assert list(written(READ, INPUTS, {}).fx_map['nodes']) == ['1', '2', '3', '4', '5', '6', '7']


def test_a_child_under_several_inputs_of_its_parent_is_written_once() -> None:
    # the quadtree form, one node under all four inputs of a Quadrant: its kept function's line comes once. 167 of
    # Designer's 306 FX-Maps put one node under several inputs of one parent, and of no other parent
    # (designer_helpers/fx_maps.py's docstring)
    no_output: FunctionRead = {'function': None, 'ids': ['10'], 'why': 'it has no output node', 'lines': []}
    read: Read = {
        'root': '1',
        'nodes': {
            '1': fx_node(QUADRANT, {'output0': '2', 'output1': '2', 'output2': '2', 'output3': '2'}),
            '2': fx_node(QUADRANT, functions={'opacity': no_output}),
        },
        'enums': {},
    }
    fx_map, lines, _ = written(read, INPUTS, {})[:3]
    assert list(fx_map['nodes']) == ['1', '2']
    assert lines == ['2.opacity: the nodes of its function are kept as Designer holds them, as it has no output node.']


def test_a_function_sampling_the_fx_maps_input_image_is_written_as_its_expression() -> None:
    # an FX-Map's function samples the FX-Map node's input images (the fx_maps checks, check_what_an_fx_map_draws), so
    # written compiles its text back with them; without them it would be kept (REVIEW.md TST-1188)
    sampled = compile_expression('sample(0, $pos)', {}, {}, images=True, kind='fxmap')
    read: Read = {'root': '1', 'nodes': {'1': fx_node(QUADRANT, functions={'opacity': read_of(sampled)})}, 'enums': {}}
    fx_map, lines, _ = written(read, INPUTS, {})[:3]
    assert fx_map['nodes']['1'].get('functions') == {'opacity': 'sample(0, $pos)'}
    assert lines == []


def test_an_fx_map_with_no_root_lists_its_nodes_in_designers_order() -> None:
    read: Read = {'root': None, 'nodes': {'2': fx_node(QUADRANT), '1': fx_node(ITERATE, {'output1': '2'})}, 'enums': {}}
    fx_map = written(read, INPUTS, {}).fx_map
    assert fx_map == {'root': None, 'nodes': {'2': {'type': 'quadrant'}, '1': {'type': 'iterate', 'repeated': '2'}}}
    assert list(fx_map['nodes']) == ['2', '1']


def test_a_child_is_named_by_what_its_parents_input_does() -> None:
    # the names the user chose, 2026-12-02, and the Dot's one input
    assert TYPES == {QUADRANT: 'quadrant', SWITCH: 'switch', ITERATE: 'iterate', DOT: 'dot'}
    assert CHILDREN == {
        'quadrant': {
            'output0': 'top_left',
            'output1': 'top_right',
            'output2': 'bottom_left',
            'output3': 'bottom_right',
        },
        'switch': {'output0': 'if_false', 'output1': 'if_true'},
        'iterate': {'output0': 'background', 'output1': 'repeated'},
        'dot': {'output': 'child'},
    }


def test_a_blending_mode_is_written_by_the_fx_maps_own_name() -> None:
    # Designer reads blendingmode with the compositing blend's enum, whose ids name other modes (the fx_maps checks)
    assert BLENDING_MODES == ('addsub', 'max', 'alphablend')
    read: Read = {
        'root': None,
        'nodes': {'1': fx_node(QUADRANT, blendingmode=2), '2': fx_node(QUADRANT, blendingmode=5)},
        'enums': {'blendingmode': {'copy': 0, 'add': 1, 'substract': 2, 'max': 5}},
    }
    nodes = written(read, INPUTS, {}).fx_map['nodes']
    # an int no FX-Map name has stays the int, as Designer holds it
    assert (nodes['1']['blendingmode'], nodes['2']['blendingmode']) == ('alphablend', 5)


def test_an_enum_is_written_by_its_id_and_an_int_it_lacks_as_the_int() -> None:
    read: Read = {
        'root': None,
        'nodes': {'1': fx_node(QUADRANT, patterntype=3), '2': fx_node(QUADRANT, patterntype=40)},
        'enums': {'patterntype': {'null': 0, 'disc': 3}},
    }
    nodes = written(read, INPUTS, {}).fx_map['nodes']
    assert (nodes['1']['patterntype'], nodes['2']['patterntype']) == ('disc', 40)


def test_a_float_is_written_with_the_fewest_digits_giving_back_its_32_bits() -> None:
    read: Read = {
        'root': None,
        'nodes': {'1': fx_node(QUADRANT, patternrotation=0.10000000149011612, opacity=[0.20000000298023224, 1.0, 0.5])},
        'enums': {},
    }
    node_1 = written(read, INPUTS, {}).fx_map['nodes']['1']
    assert (node_1['patternrotation'], node_1['opacity']) == (0.1, [0.2, 1.0, 0.5])


def test_a_function_with_no_output_node_is_kept_with_the_line_saying_why() -> None:
    no_output: FunctionRead = {'function': None, 'ids': ['10'], 'why': 'it has no output node', 'lines': []}
    read: Read = {'root': '1', 'nodes': {'1': fx_node(QUADRANT, functions={'opacity': no_output})}, 'enums': {}}
    fx_map, lines, _ = written(read, INPUTS, {})[:3]
    assert fx_map['nodes']['1'] == {'type': 'quadrant', 'functions': {'opacity': KEPT}}
    assert lines == ['1.opacity: the nodes of its function are kept as Designer holds them, as it has no output node.']


def test_a_definition_of_no_type_is_written_by_its_id_and_its_inputs() -> None:
    # Designer 16 lists the four definitions TYPES names (the fx_maps checks): one more would still be shown
    read: Read = {
        'root': '1',
        'nodes': {'1': fx_node('sbs::fxmap::other', {'input': '2'}), '2': fx_node(QUADRANT)},
        'enums': {},
    }
    assert written(read, INPUTS, {}).fx_map['nodes']['1'] == {'type': 'sbs::fxmap::other', 'input': '2'}


SMALL: Read = {
    'root': '1',
    'nodes': {'1': fx_node(ITERATE, {'output1': '2'}), '2': fx_node(QUADRANT, patterntype=3)},
    'enums': {'patterntype': {'disc': 3}},
}
SMALL_TEXT = (
    '{"root": "1",\n'
    ' "nodes": {\n'
    '  "1": {"type": "iterate", "repeated": "2"},\n'
    '  "2": {"type": "quadrant", "patterntype": "disc"}\n'
    ' }}'
)


def test_the_list_is_json_one_node_on_each_line() -> None:
    fx_map = written(SMALL, INPUTS, {}).fx_map
    assert listed(fx_map) == SMALL_TEXT
    assert json.loads(listed(fx_map)) == fx_map
    empty = listed({'root': None, 'nodes': {}})
    assert json.loads(empty) == {'root': None, 'nodes': {}}


# describe_function's answer for an FX-Map node, its first line and its nodes as the helper prints them
HEAD = '8, an FX-Map, in graph G: 2 nodes, root 1\n'
LISTING = '1 sbs::fxmap::addnode @(0,0)  in: output1<-2.unique_filter_output\n2 sbs::fxmap::paramset @(-150,0)\n'
PAINT: _Resource = {
    'inputs': {'k': {'type': 'float', 'getter': 'get_float1'}},
    'output': 'float',
    'calls': [],
    'samples': [],
    'variables': [],
    'loops': False,
    'rand': False,
}


def described(monkeypatch: pytest.MonkeyPatch, read: Read, list_nodes: bool = False) -> str:
    """describe_graph's result of the FX-Map node 8, with `list_nodes`, the helper answering HEAD, the FX_MAP_READ line
    of `read`, reading the graph input f and calling the package's function graph paint, and LISTING."""
    answer: _FxMapRead = {
        **read,
        'inputs': {'f': {'type': 'float', 'getter': 'get_float1'}},
        'functions': {'paint': PAINT},
        'library': '/none',
    }
    fake_bridge(monkeypatch, lambda code: HEAD + 'FX_MAP_READ=%s\n' % json.dumps(answer) + LISTING)
    result: str = server.describe_graph('G', node_id='8', list_nodes=list_nodes)
    return result


def test_describe_graph_shows_an_fx_maps_graph_as_its_node_list(monkeypatch: pytest.MonkeyPatch) -> None:
    assert described(monkeypatch, SMALL) == HEAD + AS_LIST + '\n' + SMALL_TEXT


def test_describe_graph_says_why_each_function_is_kept_before_the_list(monkeypatch: pytest.MonkeyPatch) -> None:
    t = described(monkeypatch, READ)
    assert t.startswith(HEAD + KEPT_LINE + '\n' + CHANGED_LINE + '\n' + AS_LIST + '\n{"root": "1",\n')
    assert json.loads(t.split(AS_LIST + '\n', 1)[1]) == LISTED


# an author's text a list holds as given: one line of JSON (ROADMAP item 154)
AUTHORED = 'fade = 0.0  # none yet\n\nfor i in range(3):\n    fade = fade + $number * f\nfade'


def with_text(function: Function) -> Read:
    """An FX-Map of one quadrant, its patternrotation computed by `function`."""
    return {
        'root': '1',
        'nodes': {'1': fx_node('sbs::fxmap::paramset', functions={'patternrotation': read_of(function)})},
        'enums': {},
    }


# with_text's one parameter, by its node's type, as planned takes it
ROTATION: dict[str, dict[str, ParameterRead]] = {
    QUADRANT: {'patternrotation': {'type': 'float', 'getter': 'get_float1', 'default': 0.0, 'enum': None}}
}


def test_the_text_kept_in_a_function_is_listed_and_given_back_keeps_it() -> None:
    listing = written(with_text(compile_expression(AUTHORED, INPUTS, kind='fxmap')), INPUTS, {})
    fx_map, lines, kept_nodes = listing[:3]
    assert fx_map['nodes']['1']['functions'] == {'patternrotation': AUTHORED} and (lines, kept_nodes) == ([], [])
    assert json.loads(listed(fx_map)) == fx_map
    assert planned(fx_map, listing, ROTATION)['functions'] == []
    # a comment changed alone is a function to build: the text given is the one kept
    renamed = json.loads(listed(fx_map).replace('none yet', 'from nothing'))
    [build] = planned(renamed, listing, ROTATION)['functions']
    assert build['expression'] == AUTHORED.replace('none yet', 'from nothing')


def test_a_kept_text_that_no_longer_gives_a_functions_nodes_isnt_listed() -> None:
    changed: Function = compile_expression('$number * f', INPUTS, kind='fxmap')
    fx_map, lines, _ = written(with_text({**changed, 'text': AUTHORED}), INPUTS, {})[:3]
    assert fx_map['nodes']['1']['functions'] == {'patternrotation': '$number * f'}
    assert lines == [
        "1.patternrotation: the text its function was built from no longer compiles to its nodes, so it isn't shown."
    ]


def test_a_kept_text_the_compiler_refuses_is_listed_to_be_corrected() -> None:
    # an input added since under a name the text binds, no node changed. The line names the function and gives the
    # compiler's reason; its nodes, which no other call lists, come with list_nodes (REVIEW.md SRV-403, SRV-411)
    text = 'spin = $number * f\nspin'
    built = compile_expression(text, INPUTS, kind='fxmap')
    fx_map, lines, kept_nodes = written(with_text(built), {**INPUTS, 'spin': 'float'}, {})[:3]
    assert fx_map['nodes']['1']['functions'] == {'patternrotation': text}
    assert lines == [
        '1.patternrotation: the text its function was built from no longer compiles: line 1, column 1: `spin` is a '
        'graph input: bind another name. Correct the text shown before giving it back. Whether the nodes were changed '
        "by hand since can't be told until it compiles. Given back as listed, the function is left as it is."
    ]
    [nodes] = kept_nodes
    assert nodes.startswith("The nodes of 1.patternrotation's function, as Designer holds them:\n")


def test_a_lost_calls_text_is_given_before_the_list_which_keeps_its_function() -> None:
    # so that a list given back as it is builds nothing, and one given that text calls what it names now, which may be
    # the library's once the package's function graph is deleted (REVIEW.md SRV-447, SRV-507)
    text = 'part = half()\npart * f'
    listing = written(with_text(lost(text, 'fxmap')), INPUTS, HALF)
    fx_map, [line], [nodes] = listing[:3]
    assert fx_map['nodes']['1']['functions'] == {'patternrotation': KEPT}
    before, _, given = line.partition(' instead of {"kept": true}: ')
    assert before == (
        '1.patternrotation: the text its function was built from no longer gives its nodes: a call in them finds no '
        'function graph, as after a save that lost it. Given back, the text calls what it names now, in the package or in '
        "Designer's library. A change made to the nodes by hand since, which can't be told, is then lost. The list below "
        'keeps the function as Designer holds it. Give it this text'
    )
    assert json.loads(given) == text and nodes.startswith("The nodes of 1.patternrotation's function, as Designer")
    assert planned(fx_map, listing, ROTATION)['functions'] == []
    change = {'changes': [{'old': 'part * f', 'new': 'part'}]}
    for given_there, built in ((text, text), (change, 'part = half()\npart')):
        node_given = {'type': 'quadrant', 'functions': {'patternrotation': given_there}}
        [build] = planned({'root': '1', 'nodes': {'1': node_given}}, listing, ROTATION)['functions']
        assert build['expression'] == built


def test_describe_graph_compiles_an_fx_maps_function_with_the_reads_inputs_and_function_graphs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # paint(f + $number): the graph input and the package's function graph, as the read gives them, reach the compiler
    call = function(
        3,
        node('get_float1', 'float', 'f'),
        node('get_float1', 'float', '$number'),
        node('add', 'float', a=0, b=1),
        node('instance', 'float', 'paint', k=2),
    )
    read: Read = {
        'root': '1',
        'nodes': {'1': fx_node(QUADRANT, functions={'patternrotation': read_of(call)})},
        'enums': {},
    }
    assert '"functions": {"patternrotation": "paint(f + $number)"}' in described(monkeypatch, read)


def test_list_nodes_lists_each_kept_functions_nodes_after_the_fx_maps(monkeypatch: pytest.MonkeyPatch) -> None:
    # a kept function's nodes, which no other call reads (REVIEW.md SRV-304), as describe_graph lists a function's
    assert described(monkeypatch, READ, list_nodes=True).endswith(
        '\nIts nodes, as Designer holds them:\n' + LISTING + KEPT_NODES
    )
    assert KEPT_NODES not in described(monkeypatch, READ)


def test_list_nodes_lists_the_fx_maps_nodes_after_the_list(monkeypatch: pytest.MonkeyPatch) -> None:
    assert (
        described(monkeypatch, SMALL, list_nodes=True)
        == HEAD + AS_LIST + '\n' + SMALL_TEXT + '\nIts nodes, as Designer holds them:\n' + LISTING
    )
