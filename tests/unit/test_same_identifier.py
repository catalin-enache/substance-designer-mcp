"""Function graphs of a package that share an identifier, in different folders (REVIEW.md HLP-428): a name that two have
is refused wherever a tool acts on it, shows it or calls it, and each is listed, and named as a caller, by its address,
which each tool that names a function graph takes. sd is faked. In Designer:
tests/test_all_tools/functions/same_identifier.py and function_addresses.py."""

import json
import types
from collections.abc import Callable

import pytest
from describe_fakes import Body, Function, Graph, InFolder, Node, Package, Parameter, calling
from test_function_text import function, node

from conftest import BY_A_SCRIPT
from function_compiler import ExpressionError, Resource, compile_expression
from function_text import FunctionTextError, function_text

SHARED = 'the package has 2 function graphs named shade: pkg:///shade, pkg:///fold/shade. '
REFUSAL = SHARED + 'Pass the address of the one you mean instead of the name'
# an expression can't write an address
CALL_REFUSAL = SHARED + 'Ask the user to delete or rename one in Designer' + BY_A_SCRIPT % 'call any of them'
TAKES_X = Resource({'x': 'float'}, 'float', ())
# as the read gives a package's function graphs: one that shares its identifier by its address
FUNCTIONS = {'pkg:///shade': TAKES_X, 'pkg:///fold/shade': TAKES_X, 'helper': TAKES_X, 'myshade': TAKES_X}


@pytest.fixture
def helpers(faked_helpers: types.ModuleType) -> types.ModuleType:
    """The helpers, sd's compositing graph and function graph classes the fake ones, and no package Designer's
    library's."""
    vars(faked_helpers).update(SDSBSCompGraph=Graph, SDSBSFunctionGraph=Function, _is_library_package=lambda pkg: False)
    return faked_helpers


def pair(pkg: Package, *calls: Function) -> tuple[InFolder, InFolder]:
    """Two function graphs named shade, in `pkg` itself, calling `calls`, and in its folder fold."""
    return InFolder('shade', pkg, list(calls)), InFolder('shade', pkg, folder='fold/')


# each tool that takes the name of a function graph
each_tool = pytest.mark.parametrize(
    'act',
    [
        lambda helpers, g, name: helpers.describe_function(g, None, None, name),
        lambda helpers, g, name: helpers.open_graph(g, function=name),
        lambda helpers, g, name: helpers.delete_function(g, name),
        lambda helpers, g, name: helpers.function_resource_target(g, name, False),
    ],
    ids=['describe_graph', 'open_graph', 'delete_function', 'set_function'],
)
Act = Callable[[types.ModuleType, Graph, str], None]


@each_tool
def test_a_name_that_two_function_graphs_have_is_refused(helpers: types.ModuleType, act: Act) -> None:
    pkg = Package()
    two = pair(pkg)
    with pytest.raises(RuntimeError) as raised:
        act(helpers, Graph([], package=pkg), 'shade')
    assert str(raised.value) == REFUSAL
    assert [r for r in pkg.resources if isinstance(r, Function)] == list(two)


@pytest.mark.parametrize('given', ['pkg:///fold/shade', 'pkg://fold/shade', 'fold/shade'])
@pytest.mark.parametrize('namesake', [True, False], ids=['of the two', 'alone with its name'])
def test_an_address_reaches_its_function_graph_which_goes_by_the_name_the_reads_give_it(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], given: str, namesake: bool
) -> None:
    pkg = Package()
    in_fold = InFolder('shade', pkg, folder='fold/')
    others = [InFolder('shade', pkg)] if namesake else []
    name = 'pkg:///fold/shade' if namesake else 'shade'
    helper = InFolder('helper', pkg, [in_fold])
    g = Graph([], package=pkg)

    helpers.describe_function(g, None, None, given)
    assert capsys.readouterr().out.startswith('function graph %s of /work/wall.sbs: ' % name)
    helpers.function_resource_target(g, given, False)
    target = json.loads(capsys.readouterr().out.removeprefix('FUNCTION_RESOURCE='))
    assert (target['function'], target['callers']) == (name, ['helper'])

    vars(helpers).update(leave_home_screen=lambda: None, _whole_graph_rect=lambda g: None)
    vars(helpers)['_current_graph'] = lambda: in_fold
    helpers.open_graph(g, function=given)
    helpers._ui_mgr().openResourceInEditor.assert_called_once_with(in_fold)
    assert capsys.readouterr().out == 'opened function graph %s\n' % name

    with pytest.raises(RuntimeError, match=r"^the function graph %s isn't deleted, as it is still called by h" % name):
        helpers.delete_function(g, given)
    helper.nodes = []
    vars(helpers)['_graph_view_id'] = lambda graph: None
    helpers.delete_function(g, given)
    assert capsys.readouterr().out == 'deleted the function graph %s\n' % name
    assert [r for r in pkg.resources if isinstance(r, Function)] == [*others, helper]


@each_tool
@pytest.mark.parametrize('given', ['pkg:///tint', 'other/tint', 'fold/', 'pkg:///G'])
def test_an_address_that_no_function_graph_has_is_refused(helpers: types.ModuleType, act: Act, given: str) -> None:
    # set_function makes none there: its build is given what this read gives
    pkg = Package()
    tint = InFolder('tint', pkg, folder='fold/')
    with pytest.raises(RuntimeError) as raised:
        act(helpers, Graph([], package=pkg), given)
    assert str(raised.value) == 'the package of graph G has no function graph %r; its function graphs: tint' % given
    assert [r for r in pkg.resources if isinstance(r, Function)] == [tint]


def test_a_function_graph_is_told_by_its_address_while_another_of_its_package_has_its_name(
    helpers: types.ModuleType,
) -> None:
    # as designer_status and a screenshot tell the one in the editor. One of another package doesn't share its name
    pkg = Package()
    two = pair(pkg)
    assert [helpers._shown_as(f) for f in two] == ['pkg:///shade', 'pkg:///fold/shade']
    other = Package('/work/other.sbs')
    InFolder('helper', other)
    helper = InFolder('helper', pkg, folder='lib/')
    helpers._PM.getUserPackages.return_value = [pkg, other]
    assert helpers._shown_as(helper) == 'helper'
    # nor does a compositing graph, whose own name stays its too (REVIEW.md HLP-448)
    graph = Graph([], identifier='helper', package=pkg)
    assert (helpers._shown_as(helper), helpers._shown_as(graph)) == ('helper', 'helper')
    assert helpers._no_such_node(two[0], '9') == "node '9' not found in graph pkg:///shade"


def test_what_calls_one_of_the_two_keeps_that_one_alone(helpers: types.ModuleType) -> None:
    pkg = Package()
    root, _ = pair(pkg)
    caller = Node('7', kind='pixelprocessor', functions={'perpixel': Body(calling(root))})
    g = Graph([caller], package=pkg)
    with pytest.raises(RuntimeError) as raised:
        helpers.delete_function(g, 'pkg:///shade')
    said = "as it is still called by G/7.perpixel. set_function(function='pkg:///shade') changes what it does"
    assert said in str(raised.value)
    vars(helpers)['_graph_view_id'] = lambda graph: None
    helpers.delete_function(g, 'pkg:///fold/shade')
    assert [r for r in pkg.resources if isinstance(r, Function)] == [root]


def test_a_call_of_one_of_the_two_is_listed_by_its_address(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # as a graph's nodes list its instance of one of two graphs of a name, also where the function calls just one of
    # them. The first line names the output node so too, here the first call (REVIEW.md HLP-444, HLP-445)
    pkg = Package()
    helper = InFolder('helper', pkg)
    root, in_fold = pair(pkg)
    vars(helpers).update(
        _output_types=lambda n: ['float'],
        _output_nodes=lambda fg: fg.nodes[:1],
        _held=lambda fg, pkg: {},
        _function_read=lambda *args: {},
        _function_parameter=lambda g, node_id, parameter, otherwise: (
            g.getNodeFromId(node_id),
            Parameter(parameter),
            'perpixel',
        ),
        _inherited_read=lambda node, prop: [],
        _input_values_read=lambda read, node: [],
        _driving_graph=lambda n, prop, strict: n.getPropertyGraph(prop),
        _has_output=lambda fg: True,
        _input_values=lambda node: ([], {}),
        _graph_inputs=lambda g: [],
        _functions_read=lambda pkg: {},
    )
    calls: list[tuple[list[Function], list[str]]] = [
        ([in_fold, helper], ['pkg:///fold/shade', 'helper']),
        ([root, helper], ['pkg:///shade', 'helper']),
        ([in_fold, root], ['pkg:///fold/shade', 'pkg:///shade']),
        ([helper, helper], ['helper', 'helper']),
    ]
    for called, kinds in calls:
        lines = [
            'call_%s instance:%s @(0,0) -> float' % (f.getIdentifier(), k) for f, k in zip(called, kinds, strict=True)
        ]
        caller = InFolder('caller', pkg, called)
        node_ = Node('7', functions={'perpixel': Body(calling(*called))})
        g = Graph([node_], package=pkg)
        contents = ': 2 nodes, output node call_%s instance:%s -> float' % (called[0].getIdentifier(), kinds[0])
        for asked in ((None, None, 'caller'), ('7', 'perpixel', None)):
            helpers.describe_function(g, *asked)
            said = capsys.readouterr().out.splitlines()
            assert said[0].endswith(contents)
            assert said[-2:] == lines
        inside = helpers._fx_map_read(g, node_, [node_], '7')['nodes']['7']['functions']['perpixel']
        assert inside['lines'] == lines
        caller.delete()


def test_open_graph_names_the_call_it_centres_on_by_the_address_of_what_it_calls(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    pkg = Package()
    root, in_fold = pair(pkg)
    helper = InFolder('helper', pkg)
    vars(helpers).update(leave_home_screen=lambda: None, _graph_view_id=lambda fg: 1, _process_events=lambda: None)
    vars(helpers).update(_graph_node=lambda fg, node_id: fg.nodes[0], _say_fx_maps_not_opened=lambda fg, nodes: None)
    for called, name in ((root, 'pkg:///shade'), (in_fold, 'pkg:///fold/shade'), (helper, 'helper')):
        caller = InFolder('caller', pkg, [called])
        helpers.open_graph(Graph([], package=pkg), node_id='1', function='caller')
        assert capsys.readouterr().out.splitlines()[-1].endswith(' instance:' + name)
        caller.delete()


def test_the_package_is_walked_only_for_a_function_that_calls_and_for_a_graph_that_calls_it(
    helpers: types.ModuleType,
) -> None:
    # REVIEW.md HLP-446: the walks grow with the package, and an FX-Map's list has the lines of each of its functions
    pkg = Package()
    helper = InFolder('helper', pkg)
    pair(pkg)
    vars(helpers)['_output_types'] = lambda n: ['float']
    adds = Body([Node('1', kind='function::add')])
    assert helpers._function_lines(adds.nodes, pkg) == ['1 add @(0,0) -> float']
    assert pkg.listed == 0
    helpers._function_lines(calling(helper), pkg)
    assert pkg.listed == 1

    # what calls helper, no graph and then two: their names alone are looked for among the open graphs, both in one walk
    # (REVIEW.md HLP-447)
    vars(helpers).update(_function_kind=lambda n, p: 'perpixel', _images=lambda n, p: 0)
    helpers._PM.getUserPackages.reset_mock()
    Graph([Node('1', functions={'perpixel': adds})], identifier='quiet', package=pkg)
    Graph([Node('1'), Node('2')], identifier='empty', package=pkg)
    assert helpers._callers(pkg, 'helper', {'helper': {'calls': []}})[0] == []
    assert helpers._PM.getUserPackages.call_count == 0
    called = {'perpixel': Body(calling(helper))}
    for name in ('caller', 'other'):
        Graph([Node('1', functions=called), Node('2', functions=called)], identifier=name, package=pkg)
    found = ['caller/1.perpixel', 'caller/2.perpixel', 'other/1.perpixel', 'other/2.perpixel']
    assert helpers._callers(pkg, 'helper', {'helper': {'calls': []}})[0] == found
    assert helpers._PM.getUserPackages.call_count == 1


def test_a_call_to_a_name_that_two_function_graphs_have_is_refused() -> None:
    with pytest.raises(ExpressionError) as raised:
        compile_expression('0.5 + shade(1.0)', {}, FUNCTIONS)
    assert str(raised.value) == 'column 7: ' + CALL_REFUSAL
    # any other name of the package is called as before, one ending like it too
    built = compile_expression('helper(1.0) + myshade(1.0)', {}, FUNCTIONS)
    assert [n['constant'] for n in built['nodes'] if n['definition'] == 'instance'] == ['helper', 'myshade']


def test_a_function_calling_one_of_the_two_says_why_no_text_is_written() -> None:
    calls = function(1, node('const_float1', 'float', 1.0), node('instance', 'float', 'pkg:///shade', x=0))
    with pytest.raises(FunctionTextError) as raised:
        function_text(calls, {}, FUNCTIONS, None, None)
    assert raised.value.reason == CALL_REFUSAL


def test_what_calls_one_of_the_two_is_told_from_what_calls_the_other(helpers: types.ModuleType) -> None:
    pkg = Package()
    helper = InFolder('helper', pkg)
    root, in_fold = pair(pkg, helper)
    functions = helpers._package_functions(pkg)
    assert [helpers._calls(Body(calling(f)), pkg, functions) for f in (root, in_fold, helper)] == [
        ['pkg:///shade'],
        ['pkg:///fold/shade'],
        ['helper'],
    ]
    # set_function's callers of helper, through the target it reads
    target = helpers._resource_target(Graph([], package=pkg), 'helper')
    assert target['callers'] == ['pkg:///shade']
    assert list(target['functions']) == ['helper', 'pkg:///shade', 'pkg:///fold/shade']


def test_the_lists_of_a_packages_function_graphs_show_both(helpers: types.ModuleType) -> None:
    pkg = Package()
    root, _ = pair(pkg)
    InFolder('helper', pkg)
    assert helpers._function_graphs_line(pkg) == (
        'function graphs of the package: pkg:///shade() -> no output of one type, pkg:///fold/shade() -> no output of '
        'one type, helper() -> no output of one type'
    )
    caller = Node('7', kind='pixelprocessor', functions={'perpixel': Body(calling(root))})
    called = helpers._called_by(caller, pkg, helpers._package_functions(pkg))
    assert helpers._uncalled_line(pkg, called) == (
        "function graphs (3), called by no node's function: helper, pkg:///fold/shade"
    )
