"""Function graphs of a package that share an identifier, in different folders (REVIEW.md HLP-428): a name that two have
is refused wherever a tool acts on it, shows it or calls it, and each is listed, and named as a caller, by its address.
sd is faked. In Designer: tests/test_all_tools/functions/same_identifier.py."""

import types
from collections.abc import Callable

import pytest
from describe_fakes import Body, Function, Graph, InFolder, Node, Package, calling
from test_function_text import function, node

from function_compiler import ExpressionError, Resource, compile_expression
from function_text import FunctionTextError, function_text

REFUSAL = (
    'the package has 2 function graphs named shade: pkg:///shade, pkg:///fold/shade. Ask the user to delete or rename '
    'one in Designer'
)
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


@pytest.mark.parametrize('name', ['shade', 'pkg:///shade'])
@pytest.mark.parametrize(
    'act',
    [
        lambda helpers, g, name: helpers.describe_function(g, None, None, name),
        lambda helpers, g, name: helpers.open_graph(g, function=name),
        lambda helpers, g, name: helpers.delete_function(g, name),
        lambda helpers, g, name: helpers.function_resource_target(g, name, False),
    ],
    ids=['describe_graph', 'open_graph', 'delete_function', 'set_function'],
)
def test_a_name_that_two_function_graphs_have_is_refused(
    helpers: types.ModuleType, act: Callable[[types.ModuleType, Graph, str], None], name: str
) -> None:
    pkg = Package()
    two = pair(pkg)
    with pytest.raises(RuntimeError) as raised:
        act(helpers, Graph([], package=pkg), name)
    assert str(raised.value) == REFUSAL
    assert [r for r in pkg.resources if isinstance(r, Function)] == list(two)


def test_a_call_to_a_name_that_two_function_graphs_have_is_refused() -> None:
    with pytest.raises(ExpressionError) as raised:
        compile_expression('0.5 + shade(1.0)', {}, FUNCTIONS)
    assert str(raised.value) == 'column 7: ' + REFUSAL
    # any other name of the package is called as before, one ending like it too
    built = compile_expression('helper(1.0) + myshade(1.0)', {}, FUNCTIONS)
    assert [n['constant'] for n in built['nodes'] if n['definition'] == 'instance'] == ['helper', 'myshade']


def test_a_function_calling_one_of_the_two_says_why_no_text_is_written() -> None:
    calls = function(1, node('const_float1', 'float', 1.0), node('instance', 'float', 'pkg:///shade', x=0))
    with pytest.raises(FunctionTextError) as raised:
        function_text(calls, {}, FUNCTIONS, None, None)
    assert raised.value.reason == REFUSAL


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
