"""apply_edits' copy op, its `constants` (designer_helpers/copied_constants.py), with sd faked: what the pre-check refuses
before any op runs, when it leaves the refusal to the op, and that the compiler reads back each constant as written. What
a copy with constants holds and computes: tests/test_all_tools/node_copies/."""

import struct
import types

import pytest
from test_node_copies import COMPOSITING, FUNCTION, Node, function, graph, refusal

from function_compiler import compile_expression
from project_constants import Json

SHAPE = 'constants must be an object, such as {"k": 0.5, "#x": [1, 0, 0, 1]}, not '
NAMES = "constants takes a graph input's id or an input value's #name, not "
VALUES = 'constants: %s is no value for %s: give a number, true or false, a text, or a list of 2 to 4 numbers'


class Reader(Node):
    """Stands for a function's node that reads or sets `name`."""

    def __init__(self, definition: str, name: str) -> None:
        super().__init__(FUNCTION + definition)
        self.name = name

    def getInputPropertyValueFromId(self, pid: str) -> object:
        return types.SimpleNamespace(get=lambda: self.name)


@pytest.fixture
def helpers(faked_helpers: types.ModuleType) -> types.ModuleType:
    """The shared faked helpers (conftest), a Node being a compositing node."""
    vars(faked_helpers)['SDSBSCompNode'] = Node
    return faked_helpers


def driven(*nodes: Node) -> Node:
    """A blend whose opacitymult has a function of `nodes`."""
    return Node(COMPOSITING + 'blend', {'opacitymult': 1.0}, {'opacitymult': function(*nodes)})


@pytest.mark.parametrize(
    ('constants', 'why'),
    [
        (['k', 0.5], SHAPE + "['k', 0.5]"),
        (0.5, SHAPE + '0.5'),
        ({'$pos': [0, 0]}, NAMES + "'$pos'"),
        ({'a b': 1}, NAMES + "'a b'"),
        ({'': 1}, NAMES + "''"),
        ({'#': 1}, NAMES + "'#'"),
        ({'k': None}, VALUES % ('None', 'k')),
        ({'k': {'x': 1}}, VALUES % ("{'x': 1}", 'k')),
        ({'k': [1]}, VALUES % ('[1]', 'k')),
        ({'k': [1, 2, 3, 4, 5]}, VALUES % ('[1, 2, 3, 4, 5]', 'k')),
        ({'k': 1, '#x': [1, None]}, VALUES % ('[1, None]', '#x')),
    ],
    ids=str,
)
def test_constants_no_node_could_take_refuse_the_batch(helpers: types.ModuleType, constants: Json, why: str) -> None:
    # of a node in the graph, and of one an earlier op of the call makes
    node = driven(Reader('get_float1', 'k'))
    said = refusal(helpers, node, {'op': 'copy', 'node': '1', 'constants': constants})
    assert said == 'op 0 (copy): %s; nothing was applied' % why
    first: dict[str, Json] = {'op': 'copy', 'node': '1', 'ref': 'a'}
    said = refusal(helpers, node, first, {'op': 'copy', 'node': 'a', 'constants': constants})
    assert said == 'op 1 (copy): %s; nothing was applied' % why


def test_constants_on_a_node_known_to_have_no_function_refuse_the_batch(helpers: types.ModuleType) -> None:
    copy: dict[str, Json] = {'op': 'copy', 'node': '1', 'constants': {'k': 0.5}}
    assert refusal(helpers, Node(COMPOSITING + 'blur'), copy) == (
        "op 0 (copy): constants: node '1' has no function to put them in; nothing was applied"
    )
    add: dict[str, Json] = {'op': 'add', 'definition': 'blur', 'ref': 'a'}
    assert refusal(helpers, Node(COMPOSITING + 'blur'), add, {**copy, 'node': 'a'}) == (
        "op 1 (copy): constants: node 'a' has no function to put them in; nothing was applied"
    )


def test_constants_nothing_reads_refuse_the_batch(helpers: types.ModuleType) -> None:
    reads = [Reader('get_float1', name) for name in ('#x', 'k', '$time', 'total.1.0123abcd')]
    copy: dict[str, Json] = {'op': 'copy', 'node': '1', 'constants': {'half': 0.5}}
    assert refusal(helpers, driven(*reads), copy) == (
        "op 0 (copy): constants: no function of node '1' reads half, only #x, k; nothing was applied"
    )
    assert refusal(helpers, driven(Reader('get_float2', '$pos')), copy) == (
        "op 0 (copy): constants: no function of node '1' reads half, nor any other graph input or input value; nothing "
        'was applied'
    )


def test_a_name_set_in_a_function_graph_called_two_deep_refuses_the_batch(helpers: types.ModuleType) -> None:
    # REVIEW.md TST-1475
    def call(name: str, *nodes: Node) -> Node:
        node = Node(FUNCTION + 'instance')
        node.resource = fg = function(*nodes)
        fg.getUrl.return_value, fg.getIdentifier.return_value = 'pkg:///' + name, name
        return node

    copy: dict[str, Json] = {'op': 'copy', 'node': '1', 'constants': {'k': 0.5}}
    node = driven(Reader('get_float1', 'k'), call('mid', call('deep', Reader('set', 'k'))))
    assert refusal(helpers, node, copy) == (
        "op 0 (copy): constants: the function graph deep sets k itself, and the nodes don't tell its reads from those of "
        'the input; nothing was applied'
    )


def test_a_node_an_earlier_op_changes_is_read_as_its_copy_starts(helpers: types.ModuleType) -> None:
    """An expose op gives a node a function reading an input, and what a copy made in the call holds isn't known yet."""
    copy: dict[str, Json] = {'op': 'copy', 'node': '1', 'ref': 'b', 'constants': {'k': 0.5}}
    expose: dict[str, Json] = {'op': 'expose', 'node': '1', 'param': 'intensity', 'input_id': 'k'}
    node = Node(COMPOSITING + 'blur')
    helpers._check_batch(graph(node), [expose, copy])
    add: dict[str, Json] = {'op': 'add', 'definition': 'blur', 'ref': 'a'}
    helpers._check_batch(graph(node), [add, {**expose, 'node': 'a'}, {**copy, 'node': 'a'}])
    helpers._check_batch(graph(node), [{'op': 'copy', 'node': '1', 'ref': 'a'}, {**copy, 'node': 'a'}])


def test_no_constants_is_as_without(helpers: types.ModuleType) -> None:
    given: list[Json] = [None, {}]
    for constants in given:
        node = Node(COMPOSITING + 'blur')
        helpers._check_batch(graph(node), [{'op': 'copy', 'node': '1', 'constants': constants}])


def held(value: float) -> float:
    """`value` as Designer holds it, in 32 bits."""
    return float(struct.unpack('f', struct.pack('f', value))[0])


@pytest.mark.parametrize(
    ('type_', 'value', 'written'),
    [
        ('float', held(0.1), 'float(0.1)'),
        ('float', held(1 / 3), 'float(0.33333334)'),
        ('float', held(-1e-7), 'float(-1e-07)'),
        ('float', 100.0, 'float(100)'),
        ('float', held(123456.789), 'float(123456.79)'),
        ('float4', (1.0, 0.0, held(0.7), 1.0), 'float4(1, 0, 0.7, 1)'),
        ('int', 3, 'int(3)'),
        ('int2', (3, 16777217), 'int2(3, 16777217)'),
        ('bool', True, 'true'),
        ('bool', False, 'false'),
        ('string', 'it\'s "a"\n# b', "'it\\'s \"a\"\\n# b'"),
    ],
    ids=str,
)
def test_a_constant_as_written_compiles_to_the_value_held(
    helpers: types.ModuleType, type_: str, value: bool | int | float | str | tuple[float, ...], written: str
) -> None:
    assert helpers._written(type_, value) == written
    line = helpers._Constant('k', 'const', None, written).line  # as the copy's text declares it
    node = compile_expression(line + '\nk', {})['nodes'][0]
    read = node['constant']
    if isinstance(read, tuple):
        assert [held(v) if type_[0] == 'f' else v for v in read] == list(value if isinstance(value, tuple) else ())
    else:
        assert (held(read) if isinstance(read, float) else read) == value
    assert node['type'] == type_
