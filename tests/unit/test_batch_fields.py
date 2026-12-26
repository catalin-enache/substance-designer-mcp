"""apply_edits' pre-check on an op's fields (designer_helpers/batch.py), with sd and PySide6 faked (REVIEW.md HLP-62):
an unknown field was ignored, and the result said the op was applied. And what every tool says of a node the graph
lacks."""

import sys
import types
from typing import cast
from unittest import mock

import pytest

from project_constants import Json


@pytest.fixture
def helpers(faked_helpers: types.ModuleType) -> types.ModuleType:
    """The shared faked helpers (conftest), as they are."""
    return faked_helpers


def graph() -> mock.MagicMock:
    g = mock.MagicMock()
    g.getNodeFromId.side_effect = lambda ident: mock.MagicMock() if ident == '1' else None
    g.getIdentifier.return_value = 'G'
    return g


TYPOS: list[tuple[dict[str, Json], str]] = [
    ({'op': 'add', 'definition': 'levels', 'postion': [1, 2]}, 'postion'),
    ({'op': 'add', 'definition': 'levels', 'parmas': {}}, 'parmas'),
    ({'op': 'bitmap', 'path': '/a.png', 'embedd': 'copy'}, 'embedd'),
    ({'op': 'copy', 'node': '1', 'params': {}}, 'params'),
    ({'op': 'set', 'node': '1', 'params': {}, 'value': 1}, 'value'),
    ({'op': 'connect', 'from': '1', 'to': '1', 'input': 'i', 'from_output': 'o'}, 'from_output'),
    ({'op': 'disconnect', 'node': '1', 'input': 'i', 'output': 'o'}, 'output'),
    ({'op': 'move', 'node': '1', 'position': [1, 2], 'x': 1}, 'x'),
    ({'op': 'delete', 'node': '1', 'nodes': ['1']}, 'nodes'),
    ({'op': 'expose', 'node': '1', 'param': 'p', 'minimum': 0}, 'minimum'),
    ({'op': 'add_input', 'input_id': 'i', 'type': 'float', 'node': '1'}, 'node'),  # it drives none
    ({'op': 'delete_function', 'function': 'f', 'node': '1'}, 'node'),
    ({'op': 'add_frame', 'title': 't', 'nodes': ['1'], 'ref': 'f'}, 'ref'),  # frames and comments take no refs
    ({'op': 'edit_frame', 'frame': 'F', 'node_ids': ['1']}, 'node_ids'),
    ({'op': 'delete_frame', 'frame': 'F', 'title': 'F'}, 'title'),
    ({'op': 'add_comment', 'text': 't', 'node': '1'}, 'node'),
    ({'op': 'edit_comment', 'comment': 'c', 'on_node': '1', 'text': 'd'}, 'on_node'),
    ({'op': 'delete_comment', 'comment': 'c', 'text': 'c'}, 'text'),
]


@pytest.mark.parametrize(('op', 'field'), TYPOS, ids=[cast(str, t[0]['op']) for t in TYPOS])
def test_a_field_the_op_doesnt_take_refuses_the_batch(
    helpers: types.ModuleType, op: dict[str, Json], field: str
) -> None:
    with pytest.raises(RuntimeError) as raised:
        helpers._check_batch(graph(), [{'op': 'add', 'definition': 'blur'}, op])
    message = str(raised.value)
    assert message.startswith('op 1 (%s): unknown field %r' % (op['op'], field)), message
    assert message.endswith('; nothing was applied')
    for right in helpers._OP_FIELDS[op['op']]:  # says what it does take
        assert right in message


@pytest.mark.parametrize(
    ('op', 'needs'),
    [
        ({'op': 'add', 'ref': 'a'}, '"definition"'),
        ({'op': 'bitmap'}, '"path"'),
        ({'op': 'set', 'node': '1'}, '"params"'),
        ({'op': 'connect', 'from': '1', 'to': '1'}, '"input"'),
        ({'op': 'connect', 'from': '1', 'to': '1', 'input': None}, '"input"'),
        ({'op': 'disconnect', 'node': '1'}, '"input"'),
        ({'op': 'expose', 'node': '1', 'input_id': 'i'}, '"param"'),
        ({'op': 'add_input', 'type': 'float'}, '"input_id"'),
        ({'op': 'add_input', 'input_id': 'i'}, '"type"'),
        ({'op': 'add_input'}, '"input_id" and "type"'),
        ({'op': 'delete_function'}, '"function"'),
    ],
)
def test_an_op_without_a_field_it_needs_refuses_the_batch(
    helpers: types.ModuleType, op: dict[str, Json], needs: str
) -> None:
    # REVIEW.md HLP-430: read as the op ran, it failed with the field's bare name, once the ops before it had run
    with pytest.raises(RuntimeError) as raised:
        helpers._check_batch(graph(), [{'op': 'add', 'definition': 'blur'}, op])
    assert str(raised.value) == 'op 1 (%s): needs %s; nothing was applied' % (op['op'], needs)


@pytest.mark.parametrize(
    'op',
    [
        {'op': 'add', 'definition': 'levels', 'ref': 'a', 'position': [1, 2], 'params': {}},
        {'op': 'bitmap', 'path': '/a.png', 'ref': 'b', 'embed': 'link', 'position': [1, 2], 'name': 'n'},
        {'op': 'copy', 'node': '1', 'ref': 'c', 'position': [1, 2], 'links': False, 'constants': {}},
        {'op': 'set', 'node': '1', 'params': {}},
        {'op': 'connect', 'from': '1', 'to': '1', 'input': 'i', 'output': 'o'},
        {'op': 'disconnect', 'node': '1', 'input': 'i'},
        {'op': 'move', 'node': '1', 'position': [1, 2]},
        {'op': 'delete', 'node': '1'},
        {
            'op': 'expose',
            'node': '1',
            'param': 'p',
            'input_id': 'i',
            'label': 'l',
            'default': 1,
            'min': 0,
            'max': 1,
            'step': 0.1,
            'group': 'g',
        },
        {
            'op': 'add_input',
            'input_id': 'i',
            'type': 'float',
            'label': 'l',
            'default': 1,
            'min': 0,
            'max': 1,
            'step': 0.1,
            'group': 'g',
        },
        {'op': 'delete_function', 'function': 'f'},
    ],
    ids=lambda op: op['op'],
)
def test_every_documented_field_passes(helpers: types.ModuleType, op: dict[str, Json]) -> None:
    helpers._check_batch(graph(), [op])


REF = (
    ' (a ref names a node only in the later ops of the apply_edits call that adds it, and a name given to set_fx_map '
    "only in that call: anywhere else, give the node id the call's result prints)"
)


@pytest.mark.parametrize(
    ('named', 'hint'),
    [('lv', REF), ('blur_2', REF), ('1407325236', ''), ('graph', ''), ('', ''), (None, '')],
    ids=['a ref', 'a ref with a number', 'an id', 'the graph', 'an empty id', 'a field left out'],
)
def test_a_node_the_graph_lacks_that_may_be_a_ref_is_said_to_be_one_out_of_its_call(
    helpers: types.ModuleType, named: str | None, hint: str
) -> None:
    """A ref used in a later call was the most frequent error of two trial builds (3 and 4 times, 2026-12-16), and the
    message said only that the node wasn't found. A node's id is digits alone, and its message stays as it was, as do
    those of what is no ref (REVIEW.md HLP-396). The three places that refuse an unknown node: the batch's pre-check,
    every tool taking one node, and arrange_graph's nodes."""
    g = graph()
    vars(helpers)['_graph_to_edit'] = lambda identifier: g
    said = 'node %r not found in graph G%s' % (named, hint)
    with pytest.raises(RuntimeError) as raised:
        helpers._check_batch(g, [{'op': 'delete', 'node': named}])
    assert str(raised.value) == 'op 0 (delete): %s; nothing was applied' % said
    with pytest.raises(RuntimeError) as raised:
        helpers._node(g, named)
    assert str(raised.value) == said
    with pytest.raises(RuntimeError) as raised:
        helpers.arrange_graph('G', [named])
    assert str(raised.value) == said


@pytest.mark.parametrize(
    ('asked', 'said'),
    [
        (['lv'], 'not found: lv' + REF),
        (['7', 'lv', 'blur_2'], 'not found: 7, lv, blur_2' + REF),
        (['7', 'graph'], 'not found: 7, graph'),
    ],
    ids=['a ref', 'refs and an id: said once', 'no ref'],
)
def test_describe_graphs_line_of_the_ids_not_found_says_it_of_a_ref_too(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], asked: list[str], said: str
) -> None:
    assert helpers._focused([], asked) == []  # REVIEW.md HLP-396
    assert capsys.readouterr().out == said + '\n'


# --- naming and tagging an output node (ROADMAP item 47)
OUTPUT = 'sbs::compositing::output'


def _node(definition: str, identifier: str = '') -> mock.MagicMock:
    node = mock.MagicMock()
    node.getDefinition.return_value.getId.return_value = definition
    node.getIdentifier.return_value = identifier or 'node'
    node.getAnnotationPropertyValueFromId.return_value.get.return_value = identifier
    return node


def outputs_graph(*names: str) -> mock.MagicMock:
    """A graph with a levels node '1' and an output node per name, '2' and up."""
    g = graph()
    nodes = {'1': _node('sbs::compositing::levels')}
    outs = {str(i + 2): _node(OUTPUT, name) for i, name in enumerate(names)}
    nodes.update(outs)
    g.getNodeFromId.side_effect = nodes.get
    g.getOutputNodes.return_value = list(outs.values())
    return g


REFUSED: list[tuple[list[dict[str, Json]], str]] = [
    ([{'op': 'add', 'definition': 'levels', 'identifier': 'a'}], 'only an output node'),
    ([{'op': 'add', 'definition': 'levels', 'label': 'a'}], 'only an output node'),
    ([{'op': 'add', 'definition': 'levels', 'usage': 'normal'}], 'only an output node'),
    ([{'op': 'set', 'node': '1', 'identifier': 'a'}], 'only an output node'),
    ([{'op': 'set', 'node': 'graph', 'label': 'a'}], 'only an output node'),
    (
        [{'op': 'add', 'definition': 'levels', 'ref': 'l'}, {'op': 'set', 'node': 'l', 'usage': 'normal'}],
        'only an output node',
    ),
    ([{'op': 'set', 'node': '2', 'params': {}, 'identifier': 'a'}], 'params or'),
    ([{'op': 'add', 'definition': 'output', 'identifier': 'a b'}], 'identifier'),
    ([{'op': 'add', 'definition': 'output', 'identifier': ''}], 'identifier'),
    ([{'op': 'add', 'definition': 'output', 'identifier': '../x'}], 'identifier'),
    ([{'op': 'add', 'definition': 'output', 'identifier': 'x.png'}], 'identifier'),
    ([{'op': 'add', 'definition': 'output', 'identifier': 5}], 'identifier'),
    ([{'op': 'set', 'node': '2', 'identifier': 'é'}], 'identifier'),
    ([{'op': 'add', 'definition': 'output', 'label': 5}], 'label'),
    ([{'op': 'add', 'definition': 'output', 'usage': ''}], 'usage'),
    ([{'op': 'add', 'definition': 'output', 'usage': 'a b'}], 'usage'),
    ([{'op': 'set', 'node': '2', 'usage': ['normal']}], 'usage'),
]


@pytest.mark.parametrize(('ops', 'said'), REFUSED, ids=[str(i) for i in range(len(REFUSED))])
def test_a_wrong_output_field_refuses_the_batch(
    helpers: types.ModuleType, ops: list[dict[str, Json]], said: str
) -> None:
    with pytest.raises(RuntimeError) as raised:
        helpers._check_batch(outputs_graph('height'), ops)
    assert said in str(raised.value) and str(raised.value).endswith('; nothing was applied'), raised.value


@pytest.mark.parametrize(
    'ops',
    [
        [
            {
                'op': 'add',
                'definition': 'output',
                'identifier': 'base-color_1',
                'label': 'Base / é',
                'usage': 'baseColor',
            }
        ],
        [{'op': 'add', 'definition': OUTPUT, 'usage': '$matte'}],
        [{'op': 'set', 'node': '2', 'identifier': 'a'}],
        [{'op': 'set', 'node': '2', 'label': ''}],
        [{'op': 'add', 'definition': 'output', 'ref': 'o'}, {'op': 'set', 'node': 'o', 'usage': 'normal'}],
    ],
)
def test_right_output_fields_pass_the_check(helpers: types.ModuleType, ops: list[dict[str, Json]]) -> None:
    helpers._check_batch(outputs_graph('height'), ops)


def test_a_ref_reused_for_another_node_is_judged_by_the_newer_one(helpers: types.ModuleType) -> None:
    ops: list[dict[str, Json]] = [
        {'op': 'add', 'definition': 'output', 'ref': 'n'},
        {'op': 'add', 'definition': 'levels', 'ref': 'n'},
        {'op': 'set', 'node': 'n', 'label': 'a'},
    ]
    with pytest.raises(RuntimeError, match='only an output node'):
        helpers._check_batch(outputs_graph(), ops)


@pytest.mark.parametrize(
    ('given', 'tag'),
    [
        ('baseColor', ('baseColor', 'RGBA', 'sRGB')),
        ('basecolor', ('baseColor', 'RGBA', 'sRGB')),
        ('EMISSIVE', ('emissive', 'RGBA', 'sRGB')),
        ('normal', ('normal', 'RGBA', 'Linear')),
        ('ambientocclusion', ('ambientOcclusion', 'RGBA', 'Linear')),
        ('myMask', ('myMask', 'RGBA', 'Linear')),
    ],
)
def test_a_usage_gets_its_exact_name_and_colour_space(
    helpers: types.ModuleType, given: str, tag: tuple[str, str, str]
) -> None:
    node = _node(OUTPUT, 'o')
    helpers.set_output_tags(outputs_graph(), node, None, None, given)
    sys.modules['sd.api.sdusage'].SDUsage.sNew.assert_called_with(*tag)
    assert [c.args[0] for c in node.setAnnotationPropertyValueFromId.call_args_list] == ['usages']


def test_only_what_was_given_is_set(helpers: types.ModuleType) -> None:
    node = _node(OUTPUT, 'o')
    helpers.set_output_tags(outputs_graph(), node, 'a', None, None)
    assert [c.args[0] for c in node.setAnnotationPropertyValueFromId.call_args_list] == ['identifier']
    node = _node(OUTPUT, 'o')
    helpers.set_output_tags(outputs_graph(), node, None, 'a', None)
    assert [c.args[0] for c in node.setAnnotationPropertyValueFromId.call_args_list] == ['label']


@pytest.mark.parametrize('taken', ['height', 'Height'])
def test_a_name_another_output_has_is_refused_with_nothing_set(helpers: types.ModuleType, taken: str) -> None:
    # Designer takes it, and export_outputs then refuses the two; by case too, for a Mac's or Windows' file names
    g = outputs_graph('height', 'other')
    node = g.getNodeFromId('3')
    with pytest.raises(RuntimeError, match='already'):
        helpers.set_output_tags(g, node, taken, 'label', 'normal')
    node.setAnnotationPropertyValueFromId.assert_not_called()


def test_an_output_can_keep_its_own_name(helpers: types.ModuleType) -> None:
    g = outputs_graph('height')
    node = g.getNodeFromId('2')
    node.getIdentifier.return_value = '2'
    g.getOutputNodes.return_value = [node]
    helpers.set_output_tags(g, node, 'height', None, None)
    node.setAnnotationPropertyValueFromId.assert_called_once()


def test_renaming_an_existing_output_tells_the_agent_to_tell_the_user(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # a closed graph using it keeps the old connector and computes black, with no error (REVIEW.md HLP-81)
    helpers.set_output_tags(outputs_graph(), _node(OUTPUT, 'old'), 'new', None, None, warn_rename=True)
    said = capsys.readouterr().out
    assert (
        'Tell the user' in said and "'old'" in said and "'new'" in said and 'black' in said and 'new instance' in said
    )


@pytest.mark.parametrize(
    ('identifier', 'label', 'warn'),
    [
        ('old', None, True),  # the name it already has
        (None, 'a label', True),  # no rename at all
        ('new', None, False),  # just added: nothing can be using it yet
    ],
)
def test_no_warning_without_a_rename_of_an_existing_output(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], identifier: str | None, label: str | None, warn: bool
) -> None:
    helpers.set_output_tags(outputs_graph(), _node(OUTPUT, 'old'), identifier, label, None, warn_rename=warn)
    assert 'Tell the user' not in capsys.readouterr().out


def test_only_a_change_of_case_still_warns(helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]) -> None:
    helpers.set_output_tags(outputs_graph(), _node(OUTPUT, 'old'), 'OLD', None, None, warn_rename=True)
    assert 'Tell the user' in capsys.readouterr().out


def test_a_bad_position_is_said_as_the_json_sent(helpers: types.ModuleType) -> None:
    """A position can reach _position as a tuple, as fmt shows a value: the refusal says it as an agent sends it, a list
    (REVIEW.md HLP-188)."""
    with pytest.raises(RuntimeError, match=r'not \[1e\+31, 20\.0\]$'):
        helpers._position((1e31, 20.0))
