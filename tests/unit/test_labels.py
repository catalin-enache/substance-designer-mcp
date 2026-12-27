"""How the tools name a parameter and a graph's input to an agent (designer_helpers/labels.py): the identifier a call
takes, then the label and the group the user sees in Designer. In describe_graph's lines, its summary, what a set op says
and refuses, on a faked graph. Designer's own labels, and the tools in Designer: the inputs checks."""

import types
from collections.abc import Sequence
from types import SimpleNamespace

import pytest
from describe_fakes import Body, Graph, GraphInput, Node, Parameter
from test_server import _described


@pytest.fixture
def helpers(faked_helpers: types.ModuleType) -> types.ModuleType:
    """The helpers, a function said to be a plain binding to the input it names (Reading)."""
    vars(faked_helpers).update(
        SDSBSCompGraph=Graph,
        _function_graphs_line=lambda package: '',
        _plain_binding=lambda fg: fg.name,
        _has_output=lambda fg: True,
    )
    return faked_helpers


class Reading(Body):
    """Stands for a parameter's function that only reads the graph's input `name`, or one that computes (None)."""

    def __init__(self, name: str | None) -> None:
        super().__init__([Node('get')])
        self.name = name


@pytest.mark.parametrize(
    ('identifier', 'label', 'said'),
    [
        ('Nb_X', 'Number X', 'Nb_X (label "Number X")'),
        ('opacitymult', 'Opacity', 'opacitymult (label "Opacity")'),
        ('x_amount', 'X Amount', 'x_amount'),
        ('blendingmode', 'Blending Mode', 'blendingmode'),
        ('Position_Random', 'Position / Random', 'Position_Random'),
        ('$format', 'Output format', '$format'),
        ('angle', '', 'angle'),
        ('shape', 'Größe "XL"', 'shape (label "Größe \\"XL\\"")'),
    ],
    ids=[
        'other words',
        'another word',
        'case and spaces',
        'spaces alone',
        'punctuation',
        "one of every node's $ parameters",
        'none',
        'quotes escaped, letters past ASCII kept',
    ],
)
def test_a_parameter_has_its_label_where_its_identifier_does_not_tell_it(
    helpers: types.ModuleType, identifier: str, label: str, said: str
) -> None:
    # a fresh Claude made up a label for `Nb_X`, which the user sees as "Number X"
    assert helpers._parameter_name(Parameter(identifier, label)) == said


INPUTS = [
    GraphInput('rusttint', 'Rust Tint', 'Rust'),
    GraphInput('seed', 'Seed'),
    GraphInput('Amount_2', 'Rust Amount', 'Rust'),
    GraphInput('wear', 'wear'),
    GraphInput('Dirt', 'Dirt', 'Edges'),
]


@pytest.mark.parametrize(
    ('identifier', 'said'),
    [
        ('Amount_2', 'graph input \'Amount_2\' (label "Rust Amount", group "Rust")'),
        ('seed', 'graph input \'seed\' (label "Seed")'),
        ('wear', "graph input 'wear'"),
        ('Dirt', 'graph input \'Dirt\' (group "Edges")'),
        ('gone', "a function reading 'gone', which is not an input of this graph"),
        ('$size', "a function reading '$size'"),
        (None, 'a function'),
    ],
)
def test_a_graph_input_has_its_label_and_its_group(
    helpers: types.ModuleType, identifier: str | None, said: str
) -> None:
    # three fresh Claudes of three told the user an identifier like Amount_2, a name that isn't on their screen
    assert helpers._driver_text(Graph([], inputs=INPUTS), Reading(identifier)) == said


def test_a_listing_with_the_parameters_names_each_by_its_label_too(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    parameters = [Parameter('Nb_X', 'Number X', 3), Parameter('x_amount', 'X Amount', 4), Parameter('Scale', 'Size', 0)]
    node = Node('1', kind='levels', parameters=parameters)
    bound = [Parameter('Nb_Y', 'Number Y')]
    driven = Node('2', kind='levels', functions={'Nb_Y': Reading('Amount_2')}, parameters=bound)
    count = [Parameter('numberadded', 'Number Added')]
    inner = Node('9', kind='fxmap::addnode', functions={'numberadded': Reading('seed')}, parameters=count)
    fx = Node('3', kind='fxmaps', resource=Body([inner]))
    vars(helpers)['find_graph'] = lambda identifier: Graph([node, driven, fx], inputs=INPUTS)
    helpers.describe_graph('G', include_params=True)
    assert capsys.readouterr().out.splitlines()[1:] == [
        '1 levels @(0,0)',
        '    Nb_X (label "Number X") = 3',
        '    x_amount = 4',
        '2 levels @(0,0)',
        '    Nb_Y (label "Number Y") <- graph input \'Amount_2\' (label "Rust Amount", group "Rust")',
        '3 fxmaps @(0,0)',
        '    FX-Map 9 numberadded <- graph input \'seed\' (label "Seed")',
    ]


def test_a_function_shown_gives_the_labels_of_the_graph_inputs_it_reads(helpers: types.ModuleType) -> None:
    # its expression names each by its identifier. The line names every input read, or none with nothing to add
    g = Graph([], inputs=INPUTS)
    assert helpers._graph_inputs_read(g, {'seed', 'Amount_2', 'wear', '$pos', '#x', 'local'}) == [
        'reads graph inputs \'Amount_2\' (label "Rust Amount", group "Rust"), \'seed\' (label "Seed"), \'wear\''
    ]
    assert helpers._graph_inputs_read(g, {'wear', '$pos'}) == []


@pytest.mark.parametrize(
    ('inputs', 'said'),
    [
        (
            INPUTS,
            'graph inputs (5), each as \'identifier\' "label": in group "Rust": \'rusttint\' "Rust Tint", \'Amount_2\' '
            '"Rust Amount"; in no group: \'seed\' "Seed", \'wear\'; in group "Edges": \'Dirt\'',
        ),
        ([], 'graph inputs: none'),
    ],
    ids=['by group, in the order each comes first', 'none'],
)
def test_the_summary_lists_the_graphs_inputs_by_group(
    helpers: types.ModuleType, inputs: Sequence[GraphInput], said: str
) -> None:
    assert helpers._graph_inputs_line(Graph([], inputs=inputs)) == said


def test_the_summary_counts_the_inputs_past_its_cap_and_names_the_tool_for_them(helpers: types.ModuleType) -> None:
    shown = helpers.INPUTS_SHOWN
    inputs = [GraphInput('i%d' % n, 'i%d' % n, 'A' if n < shown else 'B') for n in range(shown + 2)]
    line = helpers._graph_inputs_line(Graph([], inputs=inputs))
    assert line.startswith('graph inputs (%d), ' % (shown + 2))
    assert line.endswith("'i%d'; ... 2 more (list_graph_inputs)" % (shown - 1))
    assert '"B"' not in line
    assert '%d at most' % shown in _described('describe_graph', 'summary')


def holding(prop: Parameter) -> SimpleNamespace:
    """What a set op sets `prop` on: a node or the graph."""
    return SimpleNamespace(
        getPropertyFromId=lambda pid, category: prop,
        getPropertyValue=lambda p: SimpleNamespace(get=lambda: p.value),
        setPropertyValue=lambda p, value: setattr(p, 'value', value),
    )


def test_a_set_op_names_what_it_set_by_its_label_too(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # an agent tells the user what it changed from this line
    targets = {'graph': holding(Parameter('Amount_2')), '7': holding(Parameter('Nb_X', 'Number X'))}
    vars(helpers).update(
        _graph_to_edit=lambda graph_id: Graph([], inputs=INPUTS),
        _target=lambda g, node_id: targets[node_id],
        _driving_graph=lambda target, prop: None,
        _refuse_bad_size_on_input=lambda target, prop, values: None,
        _make_value=lambda prop, value: value,
        _made_absolute=lambda target, prop: None,
        _saved_function_on=lambda g, pid: False,
    )
    helpers.set_params('G', 'graph', {'Amount_2': 5})
    helpers.set_params('G', '7', {'Nb_X': 3})
    assert capsys.readouterr().out.splitlines() == [
        'graph.Amount_2 (label "Rust Amount", group "Rust"): 0 -> 5',
        '7.Nb_X (label "Number X"): 0 -> 3',
    ]


NAMED = '7.Nb_X (label "Number X")'
# what is on a parameter, and how a refusal to set, sweep or expose it starts, after the parameter's name
DRIVERS = {
    'a graph input': (Reading('Amount_2'), 'is '),
    'a function': (Reading(None), 'is '),
    'a function reading no input': (Reading('gone'), "is driven by a function reading 'gone', which is not an input"),
    'a function without an output node': (Reading('none'), 'has a function with no output node'),
    'a function Designer ignores': (Reading('ignored'), 'takes no function: Designer ignores one there; '),
}


@pytest.mark.parametrize('call', ['set', 'sweep', 'expose'])
@pytest.mark.parametrize(('driver', 'says'), DRIVERS.values(), ids=DRIVERS)
def test_a_refusal_of_a_driven_parameter_names_it_by_its_label_too(
    helpers: types.ModuleType, call: str, driver: Reading, says: str
) -> None:
    # REVIEW.md HLP-467, HLP-468: the set op's result named it, and its refusals gave the identifier alone
    prop = Parameter('Nb_X', 'Number X')
    vars(helpers).update(
        _graph_to_edit=lambda graph_id: Graph([], inputs=INPUTS),
        _target=lambda g, node_id: holding(prop),
        _node=lambda g, node_id: holding(prop),
        _parameter=lambda node, node_id, pid: prop,
        _function_type_id=lambda prop: 'float',
        _type=lambda prop: None,
        _driving_graph=lambda target, prop: driver,
        _has_output=lambda fg: fg.name != 'none',
        _takes_no_function=lambda node, prop: 'ignores one there' if driver.name == 'ignored' else None,
    )
    with pytest.raises(RuntimeError) as raised:
        if call == 'set':
            helpers.set_params('G', '7', {'Nb_X': 3})
        elif call == 'sweep':
            helpers._parameter_to_try(Graph([], inputs=INPUTS), '7', 'Nb_X', 'sweep')
        else:
            helpers.expose_param('G', '7', 'Nb_X')
    assert str(raised.value).startswith('%s %s' % (NAMED, says))
