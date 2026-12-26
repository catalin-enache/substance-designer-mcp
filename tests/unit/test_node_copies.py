"""apply_edits' copy op, with sd faked: what its pre-check refuses before any op runs (designer_helpers/batch.py), and
the parts of a copy no check may make in Designer, or that Designer hides (designer_helpers/node_copies.py). What a copy
holds: tests/test_all_tools/node_copies/."""

import types
from collections.abc import Mapping
from unittest import mock

import pytest

from project_constants import Json

COMPOSITING, FUNCTION = 'sbs::compositing::', 'sbs::function::'
OF_ITS_OWN = 'and each needs an identifier of its own: make another with an add op'
FOR_FUNCTIONS = ', or a graph input for functions to read with an add_input op'
REFUSED = {
    'output': 'an output node, %s' % OF_ITS_OWN,
    'input_color': 'an input node, %s%s' % (OF_ITS_OWN, FOR_FUNCTIONS),
    'input_grayscale': 'an input node, %s%s' % (OF_ITS_OWN, FOR_FUNCTIONS),
    'input_value': 'an input node, %s%s' % (OF_ITS_OWN, FOR_FUNCTIONS),
}


class Property:
    """Stands for a parameter of a node."""

    def __init__(self, pid: str) -> None:
        self.pid = pid

    def getId(self) -> str:
        return self.pid

    def isConnectable(self) -> bool:
        return False

    def getType(self) -> object:
        return object()


class Node:
    """Stands for a node: its definition, its inputs, each parameter's value, and the function graph on some. `calls`
    holds what was called on it that changes it, in order."""

    def __init__(
        self,
        definition: str,
        values: Mapping[str, str | float] = {},
        functions: Mapping[str, mock.MagicMock] = {},
    ) -> None:
        self.definition, self.values, self.functions = definition, dict(values), dict(functions)
        self.properties = {pid: Property(pid) for pid in self.values}
        self.resource: object = None
        self.calls: list[tuple[str, ...]] = []

    def getIdentifier(self) -> str:
        return '1'

    def getDefinition(self) -> object:
        return types.SimpleNamespace(getId=lambda: self.definition)

    def getReferencedResource(self) -> object:
        return self.resource

    def getProperties(self, category: object) -> list[Property]:
        return list(self.properties.values())

    def getPropertyFromId(self, pid: str, category: object) -> Property | None:
        return self.properties.get(pid)

    def getPropertyGraph(self, prop: Property) -> object:
        return self.functions.get(prop.pid)

    def getPropertyValue(self, prop: Property) -> object:
        return self.values[prop.pid]

    def getPropertyInheritanceMethod(self, prop: Property) -> str:
        return 'method of %s' % prop.pid

    def newPropertyGraph(self, prop: Property, kind: str) -> object:
        self.calls.append(('function', prop.pid))
        return function()

    def deletePropertyGraph(self, prop: Property) -> None:
        self.calls.append(('no function', prop.pid))

    def setPropertyInheritanceMethod(self, prop: Property, method: str) -> None:
        self.calls.append(('method', prop.pid, method))

    def setPropertyValue(self, prop: Property, value: object) -> None:
        self.calls.append(('value', prop.pid, str(value)))


def function(*nodes: Node) -> mock.MagicMock:
    """Stands for a function graph of `nodes`, with no output node, comment or frame."""
    return mock.MagicMock(
        **{'getNodes.return_value': list(nodes), 'getOutputNodes.return_value': [], 'getGraphObjects.return_value': []}
    )


def graph(node: Node) -> mock.MagicMock:
    """Stands for a compositing graph holding `node`, its id 1."""
    g = mock.MagicMock()
    g.getNodeFromId.side_effect = lambda ident: node if ident == '1' else None
    g.getIdentifier.return_value = 'G'
    return g


@pytest.fixture
def helpers(faked_helpers: types.ModuleType) -> types.ModuleType:
    """The shared faked helpers (conftest), a Node being a compositing node."""
    vars(faked_helpers)['SDSBSCompNode'] = Node
    return faked_helpers


def refusal(helpers: types.ModuleType, node: Node, *ops: dict[str, Json]) -> str:
    """What the pre-check says as it refuses `ops` on a graph holding `node`."""
    with pytest.raises(RuntimeError) as raised:
        helpers._check_batch(graph(node), list(ops))
    return str(raised.value)


@pytest.mark.parametrize(('definition', 'why'), REFUSED.items(), ids=list(REFUSED))
def test_a_node_no_copy_is_made_of_refuses_the_batch(helpers: types.ModuleType, definition: str, why: str) -> None:
    node = Node(COMPOSITING + definition)
    said = refusal(helpers, node, {'op': 'add', 'definition': 'blur'}, {'op': 'copy', 'node': '1'})
    assert said == "op 1 (copy): node '1' is %s; nothing was applied" % why


@pytest.mark.parametrize('definition', ['output', COMPOSITING + 'output'], ids=['short', 'whole'])
def test_so_does_one_an_earlier_op_adds(helpers: types.ModuleType, definition: str) -> None:
    # the node isn't there yet: the pre-check knows it by the add op's definition
    add: dict[str, Json] = {'op': 'add', 'definition': definition, 'ref': 'a'}
    said = refusal(helpers, Node(COMPOSITING + 'blur'), add, {'op': 'copy', 'node': 'a'})
    assert said == "op 1 (copy): node 'a' is %s; nothing was applied" % REFUSED['output']


def test_an_instance_whose_graph_is_gone_refuses_the_batch(helpers: types.ModuleType) -> None:
    node = Node(COMPOSITING + 'sbscompgraph_instance')
    said = refusal(helpers, node, {'op': 'copy', 'node': '1'})
    assert said == (
        "op 0 (copy): node '1' is an instance of a graph that Designer no longer finds, so no other can be made; nothing "
        'was applied'
    )
    node.resource = object()
    helpers._check_batch(graph(node), [{'op': 'copy', 'node': '1'}])


def test_a_function_with_a_lost_call_refuses_the_batch(helpers: types.ModuleType) -> None:
    lost, kept = Node(FUNCTION + 'instance'), Node(FUNCTION + 'instance')
    kept.resource = object()
    node = Node(COMPOSITING + 'blend', {'opacitymult': 1.0}, {'opacitymult': function(kept, lost)})
    said = refusal(helpers, node, {'op': 'copy', 'node': '1'})
    assert said == (
        "op 0 (copy): node '1' has a function on opacitymult calling a function graph that Designer no longer finds, a "
        'call no copy can make: set that function again first; nothing was applied'
    )
    node.functions['opacitymult'] = function(kept)
    helpers._check_batch(graph(node), [{'op': 'copy', 'node': '1'}])


def test_a_lost_call_inside_an_fx_map_refuses_the_batch(helpers: types.ModuleType) -> None:
    inner = Node('sbs::fxmap::paramset', {'opacity': 1.0}, {'opacity': function(Node(FUNCTION + 'instance'))})
    node = Node(COMPOSITING + 'fxmaps')
    node.resource = function(inner)
    said = refusal(helpers, node, {'op': 'copy', 'node': '1'})
    assert said == (
        "op 0 (copy): node '1' has a function on opacity of its node 1 calling a function graph that Designer no longer "
        'finds, a call no copy can make: set that function again first; nothing was applied'
    )
    inner.functions['opacity'] = function()
    helpers._check_batch(graph(node), [{'op': 'copy', 'node': '1'}])


@pytest.mark.parametrize(
    ('fields', 'why'),
    [
        ({'links': 'no'}, "links must be true or false, not 'no'"),
        ({'links': 0}, 'links must be true or false, not 0'),
        ({'position': [1]}, 'position must be [x, y], two numbers, not [1]'),
        ({'ref': 3}, 'ref must be a string, not 3'),
        ({'ref': 'graph'}, "ref 'graph' is reserved"),
    ],
    ids=lambda v: str(v) if isinstance(v, dict) else '',
)
def test_a_copy_ops_bad_field_refuses_the_batch(helpers: types.ModuleType, fields: dict[str, Json], why: str) -> None:
    said = refusal(helpers, Node(COMPOSITING + 'blur'), {'op': 'copy', 'node': '1', **fields})
    assert said == 'op 0 (copy): %s; nothing was applied' % why


def test_a_copy_names_its_node_and_is_named_as_an_add_is(helpers: types.ModuleType) -> None:
    node = Node(COMPOSITING + 'blur')
    again: list[dict[str, Json]] = [
        {'op': 'add', 'definition': 'tile_generator', 'ref': 'a'},
        {'op': 'copy', 'node': 'a', 'ref': 'b', 'links': False},
        {'op': 'copy', 'node': 'b', 'ref': 'c', 'position': [1, 2]},
        {'op': 'connect', 'from': '1', 'to': 'c', 'input': 'i'},
        {'op': 'copy', 'node': 1, 'links': None},  # an id as a JSON number, and a field given as null, as elsewhere
    ]
    helpers._check_batch(graph(node), again)
    gone = refusal(helpers, node, {'op': 'delete', 'node': '1'}, {'op': 'copy', 'node': '1'})
    assert gone == "op 1 (copy): node '1' was deleted by op 0; nothing was applied"
    assert 'not found' in refusal(helpers, node, {'op': 'copy', 'node': 'graph'})


def test_no_function_is_made_where_designer_takes_none(helpers: types.ModuleType) -> None:
    """Making one on a curve's exposecurve crashed Designer, so no live check does. The copy gets the value, and the
    result says so."""
    pid = 'exposecurve'
    node = Node(COMPOSITING + 'curve', {pid: 'held'}, {pid: function()})
    copy = Node(COMPOSITING + 'curve', {pid: 'as new'})
    functions, undone = helpers._copy_parameters(node, copy, {})
    assert copy.calls == [('method', pid, 'method of %s' % pid), ('value', pid, 'held')]
    assert not functions
    assert undone == ['the function on %s, where Designer takes none: the copy has its value' % pid]


def test_a_function_that_cant_be_read_is_no_missing_one(helpers: types.ModuleType) -> None:
    """The copy would lose it with no word."""
    node = Node(COMPOSITING + 'blend', {'opacitymult': 1.0})
    with mock.patch.object(node, 'getPropertyGraph', side_effect=RuntimeError('unread')):
        assert refusal(helpers, node, {'op': 'copy', 'node': '1'}) == 'op 0 (copy): unread; nothing was applied'
        with pytest.raises(RuntimeError, match='unread'):
            helpers._copy_parameters(node, node, {})


def test_a_parameters_function_comes_before_every_value(helpers: types.ModuleType) -> None:
    """Made on a parameter already changed, a call in it is lost as the package is saved (REVIEW.md HLP-416), and a
    parameter's inheritance, set after its value, resets it. A driven parameter's value isn't set: that deletes its
    function."""
    values = {'mode': 'a', '$outputsize': 'b', 'opacitymult': 'c'}
    node = Node(COMPOSITING + 'blend', values, {'$outputsize': function(), 'opacitymult': function()})
    copy = Node(COMPOSITING + 'blend', values)
    functions, undone = helpers._copy_parameters(node, copy, {})
    assert (functions, undone) == ({'$outputsize': 0, 'opacitymult': 0}, [])
    last_function = max(k for k, call in enumerate(copy.calls) if call[0] == 'function')
    assert copy.calls[last_function + 1 :] == [
        ('method', 'mode', 'method of mode'),
        ('value', 'mode', 'a'),
        ('method', '$outputsize', 'method of $outputsize'),
        ('method', 'opacitymult', 'method of opacitymult'),
    ]
