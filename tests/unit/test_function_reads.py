"""The Designer helpers reading function nodes and a package's function graphs (describe.py, describe_functions.py and
editor.py's list_atomic), with sd faked: what the live self-test can't make Designer do, a definition with no label or
description (REVIEW.md HLP-241), a module or a graph giving no definitions (HLP-248), a read of the function graphs
that fails (HLP-242), and a read of a node's function that fails (HLP-245); the descriptions' HTML entities
(HLP-246); the read of a function's nodes that the server writes as set_function's expression (_function_read,
ROADMAP item 117); and the line saying that the $ parameter holding a node's function isn't Absolute (_inherited_read),
also on parameters the live self-test doesn't give it."""

import enum
import os
import sys
import types
import typing
from unittest import mock

import pytest
from test_set_function import fields

from server_tools.functions import _Resource


class _Definition:
    """A definition of the sbs::function module whose label and description come as None, which sd's stub allows."""

    def getId(self) -> str:
        return 'sbs::function::lr'

    def getLabel(self) -> str | None:
        return None

    def getDescription(self) -> str | None:
        return None

    def getProperties(self, category: object) -> list[object]:
        return []


class _Described(_Definition):
    """lr as Designer describes it: its description's tags, and an entity."""

    def getLabel(self) -> str | None:
        return 'Lower'

    def getDescription(self) -> str | None:
        return 'The <b>Lower</b> function returns true if first entry is lower than second entry: A&lt;B'


class _Graph:
    """A compositing graph as list_atomic makes one when none is open: its atomic definitions, none here."""

    @staticmethod
    def sNew(package: object) -> '_Graph':
        return _Graph()

    def getNodeDefinitions(self) -> list[object]:
        return []


class _Undefined:
    """A compositing graph whose getNodeDefinitions() gives None, as sd's stub allows (REVIEW.md HLP-248)."""

    @staticmethod
    def sNew(package: object) -> '_Undefined':
        return _Undefined()

    def getNodeDefinitions(self) -> list[object] | None:
        return None


@pytest.fixture
def function_module() -> mock.MagicMock:
    """Designer's sbs::function module, faked: it holds _Definition."""
    module = mock.MagicMock()
    module.getDefinitions.return_value = [_Definition()]
    return module


@pytest.fixture
def helpers(faked_helpers: types.ModuleType, function_module: mock.MagicMock) -> types.ModuleType:
    """The helpers, Designer's application faked: its sbs::function module is function_module, and no graph is
    open."""
    app = mock.MagicMock()
    app.getPath.return_value = '/resources'
    app.getModuleMgr.return_value.getModuleFromId.return_value = function_module
    vars(faked_helpers).update(_APP=app, SDSBSCompGraph=_Graph, _current_graph=lambda: None)
    return faked_helpers


def test_a_function_node_with_no_label_or_description_is_listed(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # list_atomic's lines are search_nodes' index: one raising there fails every search (REVIEW.md HLP-241)
    helpers.list_atomic()
    assert 'FUNCTION=sbs::function::lr\t\t\n' in capsys.readouterr().out


def test_a_function_node_with_no_label_or_description_is_described(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    helpers.describe_node('sbs::function::lr')
    assert capsys.readouterr().out.startswith('function node sbs::function::lr ""\noutputs:\ninputs:\n')


def test_a_module_giving_no_definitions_lists_no_function_node(
    helpers: types.ModuleType, function_module: mock.MagicMock, capsys: pytest.CaptureFixture[str]
) -> None:
    # sd's stub lets getDefinitions() give None: every describe_node and search_nodes failed (REVIEW.md HLP-248)
    function_module.getDefinitions.return_value = None
    helpers.list_atomic()
    assert 'FUNCTION=' not in capsys.readouterr().out
    with pytest.raises(RuntimeError, match=r"^'sbs::function::lr' is no function node; search_nodes lists them$"):
        helpers.describe_node('sbs::function::lr')


def test_a_graph_giving_no_node_definitions_lists_no_atomic_node(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # getNodeDefinitions(), the same pattern, read by list_atomic and by describe_node and the add op through
    # atomic_definition_ids (REVIEW.md HLP-248)
    vars(helpers)['SDSBSCompGraph'] = _Undefined
    helpers.list_atomic()
    out = capsys.readouterr().out
    assert 'ATOMIC=' not in out and 'FUNCTION=sbs::function::lr' in out
    assert helpers.atomic_definition_ids(_Undefined()) == set()


def test_a_function_nodes_description_shows_the_characters_its_entities_stand_for(
    helpers: types.ModuleType, function_module: mock.MagicMock, capsys: pytest.CaptureFixture[str]
) -> None:
    # "A&lt;B" was shown as it is (REVIEW.md HLP-246)
    function_module.getDefinitions.return_value = [_Described()]
    helpers.describe_node('sbs::function::lr')
    first = capsys.readouterr().out.splitlines()[0]
    assert first == (
        'function node sbs::function::lr "Lower": The Lower function returns true if first entry is lower than second '
        'entry: A<B'
    )


def test_a_parameters_description_shows_the_characters_its_entities_stand_for(helpers: types.ModuleType) -> None:
    # a library graph's, as paths_tools' mask_to_paths has: describe_node showed "values &lt; Mask Threshold Value"
    # (REVIEW.md HLP-246)
    prop = mock.MagicMock()
    prop.getDescription.return_value = '<p>The outside (values &lt; Mask Threshold Value) &amp; the inside</p>'
    assert helpers._short_description(prop) == 'The outside (values < Mask Threshold Value) & the inside'


def _describe(helpers: types.ModuleType, listed: object, node_ids: list[str] | None) -> None:
    """describe_graph of a graph with no node, whose package's function graphs `listed` gives, or raises."""
    graph = mock.MagicMock()
    graph.getIdentifier.return_value = 'G'
    graph.getNodes.return_value = []
    graph.getPackage.return_value.getFilePath.return_value = ''  # never saved
    vars(helpers).update(find_graph=lambda identifier, library: graph, _function_graphs_line=listed)
    helpers.describe_graph('G', node_ids)
    # raises once closed: a package's path left a mock is opened as the file descriptor 1 (REVIEW.md TST-1457)
    os.fstat(1)


def test_a_function_graphs_line_that_fails_says_so(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # a package whose function graphs can't be read isn't one with none (REVIEW.md HLP-242)
    def unread(package: object) -> str:
        raise RuntimeError('an unreadable function graph')

    _describe(helpers, unread, None)
    out = capsys.readouterr().out
    assert 'function graphs of the package: not read (an unreadable function graph)\n' in out


def test_a_description_focused_on_nodes_leaves_the_function_graphs_out(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # every focused describe_graph carried the line, however many function graphs (REVIEW.md HLP-242)
    _describe(helpers, lambda package: 'function graphs of the package: f() -> float', ['7'])
    out = capsys.readouterr().out
    assert 'function graphs' not in out and 'not found: 7' in out


def test_describing_a_node_with_no_function_of_its_own_names_node_ids(helpers: types.ModuleType) -> None:
    # describe_graph(node_id=<a blend>) said only "name the parameter": node_ids describes the node in its graph
    vars(helpers).update(
        find_graph=lambda identifier, library: mock.MagicMock(),
        _node=lambda g, node_id: mock.MagicMock(),
        _definition_id=lambda n: 'sbs::compositing::blend',
    )
    with pytest.raises(RuntimeError) as raised:
        helpers.describe_function('G', '3', None, None)
    # the call to make, as node_id goes to the function (REVIEW.md SRV-218)
    assert str(raised.value) == (
        'node 3 is sbs::compositing::blend, which has no function of its own: name the parameter; see describe_node, '
        "or describe the node in its graph: describe_graph(node_ids=['3']), with no node_id"
    )


@pytest.mark.parametrize(
    ('held', 'said'),
    [([RuntimeError('unreadable')], ": its function couldn't be read (unreadable)"), ([None], ' has no function')],
    ids=['unreadable', 'none'],
)
def test_a_nodes_function_that_cant_be_read_says_so(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], held: list[RuntimeError | None], said: str
) -> None:
    # "has no function" said of a function that couldn't be read, the agent would build over it (REVIEW.md HLP-245). The
    # parameter has the label that the user sees, as in the graph's listing (HLP-465)
    node, prop = mock.MagicMock(), mock.MagicMock()
    prop.getId.return_value, prop.getLabel.return_value = 'opacitymult', 'Opacity'
    node.getPropertyGraph.side_effect = held
    vars(helpers).update(
        find_graph=lambda identifier, library: mock.MagicMock(),
        _function_parameter=lambda g, n, p, other_way: (node, prop, 'parameter'),
    )
    helpers.describe_function('G', '7', 'opacitymult', None)
    assert capsys.readouterr().out == '7.opacitymult (label "Opacity")%s\n' % said


class _Method(enum.Enum):
    """Designer's SDPropertyInheritanceMethod, its values as the API numbers them (GUIDE.md, Inheritance numbers)."""

    RelativeToInput = 0
    RelativeToParent = 1
    Absolute = 2


@pytest.mark.parametrize(
    ('parameter', 'method', 'said'),
    [
        (
            '$outputsize',
            _Method.RelativeToParent,
            [
                '$outputsize is RelativeToParent, not Absolute, so Designer reads this function as a log2 offset from '
                'the size it inherits. set_function makes $outputsize Absolute, and the same function then gives log2 '
                'of the size.'
            ],
        ),
        (
            '$format',
            _Method.RelativeToInput,
            [
                '$format is RelativeToInput, not Absolute, so Designer ignores this function. set_function makes '
                '$format Absolute, and the same function then takes effect.'
            ],
        ),
        (
            '$tiling',
            _Method.RelativeToParent,
            ['$tiling is RelativeToParent, not Absolute. set_function makes $tiling Absolute.'],
        ),
        ('$outputsize', _Method.Absolute, []),
        ('$randomseed', _Method.RelativeToParent, []),  # set_function leaves a seed's inheritance as it is
        ('opacitymult', _Method.RelativeToParent, []),
    ],
    ids=[
        'an inherited $outputsize',
        'an inherited $format',
        'another inherited $ parameter',
        'an Absolute $outputsize',
        'an inherited $randomseed',
        'a parameter not $',
    ],
)
def test_a_function_on_a_parameter_set_function_makes_absolute_says_how_it_inherits(
    faked_helpers: types.ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    parameter: str,
    method: _Method,
    said: list[str],
) -> None:
    # set back with set_function, which makes it Absolute, an inherited $outputsize's function computed another size
    node, prop, g, fg = mock.MagicMock(), mock.MagicMock(), mock.MagicMock(), mock.MagicMock()
    prop.getId.return_value, prop.getLabel.return_value = parameter, 'Opacity'
    node.getPropertyGraph.return_value = fg
    node.getPropertyInheritanceMethod.side_effect = lambda p: method if p is prop else None
    g.getIdentifier.return_value = 'G'
    fg.getNodes.return_value = [mock.MagicMock()]
    monkeypatch.setattr(sys.modules['sd.api.sdproperty'], 'SDPropertyInheritanceMethod', _Method)
    vars(faked_helpers).update(
        SDSBSCompGraph=mock.MagicMock,  # g is one
        _function_parameter=lambda g, n, p, other_way: (node, prop, 'parameter'),
        _contents=lambda fg, pkg: '1 node, output node 5 const_int2 -> int2',
        _input_values_read=lambda read, node: ['reads #v: an input value of type float, with nothing connected'],
    )
    faked_helpers._node_function_read(g, '7', parameter)
    named = parameter if parameter.startswith('$') else parameter + ' (label "Opacity")'  # HLP-465
    assert capsys.readouterr().out.splitlines() == [
        "7.%s, a parameter's function, in graph G: 1 node, output node 5 const_int2 -> int2" % named,
        *said,
        'reads #v: an input value of type float, with nothing connected',
    ]


class _Package(str):
    """A package, by its name, as the helpers' _package_name is faked to give it: its file."""

    def getFilePath(self) -> str:
        return '/%s/maths.sbs' % self


class _FunctionGraph:
    """A function graph, as the helpers' isinstance checks take one: its identifier, URL and package."""

    def __init__(self, identifier: str, package: str) -> None:
        self.identifier, self.package = identifier, package

    def getIdentifier(self) -> str:
        return self.identifier

    def getUrl(self) -> str:
        return 'pkg:///%s?dependency=2' % self.identifier

    def getPackage(self) -> _Package:
        return _Package(self.package)


def _function_node(
    identifier: str,
    definition: str,
    constant: object = None,
    types: tuple[str, ...] = ('float',),
    inputs: dict[str, mock.MagicMock] | None = None,
    calls: _FunctionGraph | None = None,
) -> mock.MagicMock:
    """A function node: its identifier, definition and output's types; its __constant__ holding `constant` unless it is
    None; each input of `inputs` connected from that node; the function graph it calls, for an instance."""
    n = mock.MagicMock(definition='sbs::function::' + definition, types=list(types))
    n.getIdentifier.return_value = identifier
    n.getReferencedResource.return_value = calls
    held = None if constant is None else mock.MagicMock()
    n.getPropertyFromId.return_value = held
    n.getPropertyValue.return_value.get.return_value = constant
    connectors = {i: mock.MagicMock(**{'getId.return_value': i}) for i in inputs or {}}
    n.getProperties.return_value = list(connectors.values())
    n.getPropertyConnections.side_effect = lambda p: [
        (source, None) for i, source in (inputs or {}).items() if connectors[i] is p
    ]
    return n


@pytest.fixture
def reading(faked_helpers: types.ModuleType) -> types.ModuleType:
    """The helpers reading _function_node's nodes, in a package 'mine' with the function graph 'paint', its input k a
    float."""
    paint: _Resource = {
        'inputs': {'k': {'type': 'float', 'getter': 'get_float1'}},
        'output': 'float',
        'calls': [],
        'samples': [],
        'variables': [],
        'loops': False,
        'rand': False,
    }
    vars(faked_helpers).update(
        SDSBSFunctionGraph=_FunctionGraph,
        _definition_id=lambda n: n.definition,
        _output_types=lambda n: n.types,
        _other_end=lambda connection: connection,
        _package_name=lambda pkg: pkg,
        _package_functions=lambda pkg: {'paint': _FunctionGraph('paint', pkg)},
        _functions_read=lambda pkg: {'paint': paint},
        _library_folder=lambda: '/library',
        _is_library_file=lambda file: file.startswith('/library/'),
    )
    return faked_helpers


def _graph_of(nodes: list[mock.MagicMock], output: mock.MagicMock | None) -> tuple[mock.MagicMock, mock.MagicMock]:
    """A compositing graph of the package 'mine', and a function graph holding `nodes`, `output` its output node."""
    g, fg = mock.MagicMock(), mock.MagicMock()
    g.getPackage.return_value = 'mine'
    fg.getNodes.return_value = nodes
    fg.getOutputNodes.return_value = [output] if output is not None else []
    return g, fg


def test_a_function_graph_is_read_as_the_compiler_builds_its_nodes(reading: types.ModuleType) -> None:
    # what the server writes as set_function's expression and compiles back (ROADMAP item 117)
    k = _function_node('5', 'get_float1', 'k')
    third = _function_node('6', 'const_float1', 0.3333333432674408)  # float32's 1/3, not fmt's 4 decimals
    own = _function_node('7', 'instance', calls=_FunctionGraph('paint', 'mine'), inputs={'k': k})
    other = _function_node('8', 'instance', calls=_FunctionGraph('paint', 'another'), inputs={'k': third})
    librarys = _function_node('10', 'instance', calls=_FunctionGraph('paint', 'library'), inputs={'k': other})
    added = _function_node('9', 'add', inputs={'a': own, 'b': librarys})
    g, fg = _graph_of([k, third, own, other, librarys, added], added)
    vars(reading)['_kept_text'] = lambda read: 'k / 3' if read is fg else None
    read = reading._function_read(g, fg, None, None, 'paint')
    assert read['function'] == {
        'type': 'float',
        'nodes': [
            {'definition': 'get_float1', 'type': 'float', 'constant': 'k', 'inputs': {}},
            {'definition': 'const_float1', 'type': 'float', 'constant': 0.3333333432674408, 'inputs': {}},
            {'definition': 'instance', 'type': 'float', 'constant': 'paint', 'inputs': {'k': 0}},
            # another package's function graph, by its URL: none of this package's has that name
            {'definition': 'instance', 'type': 'float', 'constant': 'pkg:///paint?dependency=2', 'inputs': {'k': 1}},
            # one of Designer's library, by its definition, as the compiler names it
            {'definition': 'instance', 'type': 'float', 'constant': 'maths.sbs/paint', 'inputs': {'k': 3}},
            {'definition': 'add', 'type': 'float', 'constant': None, 'inputs': {'a': 2, 'b': 4}},
        ],
        'output': 5,
        'samples': [],
        'variables': [],
        'text': 'k / 3',  # as its comment keeps it, which the server compiles and compares (ROADMAP item 154)
    }
    assert read['ids'] == ['5', '6', '7', '8', '10', '9'] and read['why'] is None
    # a function graph's own inputs, as the package's function graphs give them
    assert (read['inputs'], list(read['functions']), read['kind']) == (
        {'k': {'type': 'float', 'getter': 'get_float1'}},
        ['paint'],
        None,
    )


@pytest.mark.parametrize(
    ('called', 'may_draw', 'calls'),
    [
        (None, False, []),
        ('mine', False, ['paint']),
        ('library', False, ['maths.sbs/paint']),
        ('another', True, []),
    ],
    ids=['none', 'its own', "the library's", 'another'],
)
def test_a_call_of_another_packages_function_graph_may_draw(
    reading: types.ModuleType, called: str | None, may_draw: bool, calls: list[str]
) -> None:
    # what it holds isn't read, and a step beside its `rand` was wrong, with nothing said (REVIEW.md SRV-475). One of the
    # package's own is looked at through `calls`, and one of Designer's library by the server, which reads its file
    k = _function_node('5', 'get_float1', 'k')
    last = _function_node('6', 'instance', calls=_FunctionGraph('paint', called), inputs={'k': k}) if called else k
    _, fg = _graph_of([k, last], last)
    vars(reading).update(_graph_inputs=lambda fn: [], _names_read=lambda fn: {'k'})
    read = reading._resource(fg, 'mine', {'paint'})
    assert (read['rand'], read['calls']) == (may_draw, calls)


def test_an_empty_function_graph_is_described_by_its_first_lines_alone(
    reading: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md HLP-364: describe_graph added "Its nodes follow, as it has no output node.", and no node followed
    from server_tools import discovery

    g, fg = _graph_of([], None)
    first = 'function graph empty of mine: 0 nodes, no output node\ninputs: none\n'

    def first_lines(g: object, function: str) -> tuple[str, mock.MagicMock]:
        print(first, end='')
        return function, fg

    vars(reading).update(find_graph=lambda identifier, library: g, _function_graph_read=first_lines)
    reading.describe_function('G', None, None, 'empty')
    assert discovery._function_described(capsys.readouterr().out, False) == first


def test_a_function_with_no_output_node_says_why_it_isnt_read(reading: types.ModuleType) -> None:
    g, fg = _graph_of([_function_node('5', 'get_float1', 'k')], None)
    read = reading._function_read(g, fg, None, None, 'paint')
    assert read['function'] is None and read['why'] == 'it has no output node'


def test_a_nodes_function_is_read_with_set_functions_target(reading: types.ModuleType) -> None:
    k = _function_node('5', 'get_float1', 'tint')
    g, fg = _graph_of([k], k)
    target = {
        'inputs': {'tint': {'type': 'ColorRGBA', 'getter': 'get_float4'}},
        'functions': {},
        'library': '/none',
        'kind': 'parameter',
    }
    vars(reading)['_target_of'] = lambda g, node_id, parameter: (None, None, target)
    read = reading._function_read(g, fg, '3', 'leveloutlow', None)
    assert (read['inputs'], read['functions'], read['kind']) == (target['inputs'], {}, 'parameter')


def test_a_function_set_function_cant_set_back_says_why(reading: types.ModuleType) -> None:
    # a parameter of a type no function gives, which set_function refuses (REVIEW.md HLP-244)
    k = _function_node('5', 'get_float1', 'k')
    g, fg = _graph_of([k], k)

    def refused(g: object, node_id: str, parameter: str) -> None:
        raise RuntimeError('parameters of type SDTypeCurve cannot take a function from this tool')

    vars(reading)['_target_of'] = refused
    read = reading._function_read(g, fg, '3', 'curveluminance', None)
    assert read['function'] is None
    assert read['why'] == 'parameters of type SDTypeCurve cannot take a function from this tool'


def test_the_function_read_is_printed_as_the_server_reads_it(reading: types.ModuleType) -> None:
    # the helpers can't import the server's types, so they hold their own: the same fields, each of the same type, as
    # test_set_function.py compares _Function (REVIEW.md TST-1144). The nodes' constants are left out: fmt reads them as
    # a recursive type of its own, wider than the compiler's, which plain can't follow
    from function_compiler import Function, Node
    from server_tools import discovery

    assert fields(reading._FunctionRead, 'function') == fields(discovery._FunctionRead, 'function')
    assert typing.get_type_hints(reading._FunctionRead)['function'] == reading._NodesRead | None
    assert typing.get_type_hints(discovery._FunctionRead)['function'] == Function | None
    assert fields(reading._NodesRead, 'nodes') == fields(Function, 'nodes')
    assert typing.get_args(typing.get_type_hints(reading._NodesRead)['nodes']) == (reading._NodeRead,)
    assert typing.get_type_hints(Function)['nodes'] == list[Node]
    assert fields(reading._NodeRead, 'constant') == fields(Node, 'constant')


def test_the_fx_map_read_is_printed_as_the_server_reads_it(reading: types.ModuleType) -> None:
    # as _FunctionRead's, the helpers' FX_MAP_READ and the server's hold the same fields (ROADMAP item 115, step 3).
    # The parameters' values and the functions' nodes are left out: fmt reads them as a recursive type of its own
    from fx_map_list import FunctionRead, NodeRead

    from server_tools import discovery

    assert fields(reading._FxMapRead, 'nodes') == fields(discovery._FxMapRead, 'nodes')
    assert typing.get_args(typing.get_type_hints(reading._FxMapRead)['nodes']) == (str, reading._FxNodeRead)
    assert typing.get_type_hints(discovery._FxMapRead)['nodes'] == dict[str, NodeRead]
    assert fields(reading._FxNodeRead, 'parameters', 'functions') == fields(NodeRead, 'parameters', 'functions')
    assert typing.get_args(typing.get_type_hints(reading._FxNodeRead)['functions']) == (str, reading._FxFunctionRead)
    assert typing.get_type_hints(NodeRead)['functions'] == dict[str, FunctionRead]
    assert fields(reading._FxFunctionRead, 'function') == fields(FunctionRead, 'function')
    assert typing.get_type_hints(reading._FxFunctionRead)['function'] == reading._NodesRead | None


def test_each_kind_of_function_has_its_name(faked_helpers: types.ModuleType) -> None:
    # the helpers can't import the compiler's kinds, so they hold their own, the same (REVIEW.md HLP-365); and
    # describe_function names a node's function by its kind (_FUNCTION_OF), which would raise on a kind it lacks
    from function_compiler import Kind

    kinds = typing.get_args(faked_helpers._Kind)
    assert kinds == typing.get_args(Kind.__value__)
    assert faked_helpers._FUNCTION_OF.keys() == set(kinds)


@pytest.mark.parametrize(
    ('reader', 'node_id', 'function'),
    [('_functions_read', None, 'paint'), ('_target_of', '3', None)],
    ids=['a function graph', "a node's function, through set_function's read"],
)
def test_a_function_whose_package_cant_be_read_says_why(
    reading: types.ModuleType, reader: str, node_id: str | None, function: str | None
) -> None:
    # a package's function graph whose read raises took describe_graph down with it (REVIEW.md HLP-362), where the
    # function graphs' line says so (HLP-242)
    def unread(*args: object) -> None:
        raise reading.APIException('an unreadable function graph')

    k = _function_node('5', 'get_float1', 'k')
    g, fg = _graph_of([k], k)
    vars(reading)[reader] = unread
    read = reading._function_read(g, fg, node_id, None, function)
    assert read['function'] is None
    assert read['why'] == "what set_function compiles it with couldn't be read (an unreadable function graph)"


def test_an_fx_maps_functions_whose_package_cant_be_read_say_why(reading: types.ModuleType) -> None:
    # an FX-Map's read reached the package's function graphs with no test (REVIEW.md HLP-366): one that raises, as
    # _function_read's (HLP-362), leaves each function of the FX-Map with no nodes, and why. Its nodes are listed as
    # describe_graph lists a function's, for list_nodes (SRV-304)
    def unread(*args: object) -> None:
        raise reading.APIException('an unreadable function graph')

    k = _function_node('9', 'get_float1', 'k')
    g, fg = _graph_of([k], k)
    opacity = mock.MagicMock(**{'getId.return_value': 'opacity', 'isConnectable.return_value': False})
    inner = mock.MagicMock(definition='sbs::fxmap::paramset')
    inner.getIdentifier.return_value = '5'
    inner.getProperties.return_value = [opacity]
    # what its functions compile back with: the graph's inputs and the FX-Map node's input values (REVIEW.md SRV-423)
    k_input, m = (mock.MagicMock(**{'getId.return_value': name}) for name in ('k', '#m'))
    fx_map = mock.MagicMock(**{'getProperties.return_value': [m], 'getPropertyConnections.return_value': []})
    vars(reading).update(
        _functions_read=unread,
        _graph_inputs=lambda g: [k_input],
        _typed=lambda prop: 'type of ' + prop.getId(),
        _driving_graph=lambda n, prop, strict: fg,
        _function_node_line=lambda n, shared: 'line of %s' % n.getIdentifier(),
    )
    read = reading._fx_map_read(g, fx_map, [inner], '5')
    assert (read['root'], read['functions'], read['nodes']['5']['parameters']) == ('5', {}, {})
    assert read['inputs'] == {'k': 'type of k', '#m': 'type of #m'}
    assert read['nodes']['5']['functions'] == {
        'opacity': {
            'function': None,
            'ids': ['9'],
            'why': "what set_function compiles it with couldn't be read (an unreadable function graph)",
            'lines': ['line of 9'],
        }
    }
