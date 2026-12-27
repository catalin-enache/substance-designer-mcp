"""apply_edits' delete_function, which deletes a function graph of the package unless something calls it
(designer_helpers/functions.py), with sd faked. What Designer does with one deleted, and with one brought back:
tests/test_all_tools/functions/deleted_functions.py."""

import types
from pathlib import Path

import pytest
from describe_fakes import Body, Function, Graph, InFolder, Node, Package, Parameter, calling

from project_constants import Json


class Nodes(list[Node]):
    """Stands for the array sd gives of a graph's nodes."""

    def getSize(self) -> int:
        return len(self)


class Edited(Graph):
    """Stands for the compositing graph an apply_edits call edits."""

    def getNodes(self) -> Nodes:
        return Nodes(self.nodes)

    def deleteNode(self, node: Node) -> None:
        self.nodes.remove(node)


@pytest.fixture
def helpers(faked_helpers: types.ModuleType) -> types.ModuleType:
    """The helpers, sd's compositing graph and function graph classes the fake ones, no package Designer's library's,
    and no function graph shown in the editor."""
    vars(faked_helpers).update(
        SDSBSCompGraph=Graph,
        SDSBSFunctionGraph=Function,
        _is_library_package=lambda pkg: False,
        _graph_view_id=lambda graph: None,
    )
    return faked_helpers


def functions_left(pkg: Package) -> list[str]:
    return [r.getIdentifier() for r in pkg.resources if isinstance(r, Function)]


def pixel_processor(calls: Function) -> Node:
    return Node('7', kind='pixelprocessor', functions={'perpixel': Body(calling(calls))})


def refusal(shade_callers: str) -> str:
    return (
        "the function graph shade isn't deleted, as it is still called by %s. set_function(function='shade') changes "
        'what it does and keeps its callers. To use another function graph, change these callers first, then delete it.'
        % shade_callers
    )


def test_a_function_graph_that_nothing_calls_is_deleted(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    pkg = Package()
    InFolder('shade', pkg)
    g = Graph([pixel_processor(InFolder('other', pkg))], package=pkg)
    helpers.delete_function(g, 'shade')
    assert functions_left(pkg) == ['other']
    assert capsys.readouterr().out == 'deleted the function graph shade\n'


def test_a_function_graph_still_called_is_kept_and_each_caller_named(helpers: types.ModuleType) -> None:
    pkg = Package()
    shade = InFolder('shade', pkg)
    body = Body(calling(shade))
    inside = Node('3', kind='fxmap::paramset', functions={'opacity': body})
    callers = {
        'G/7.perpixel': pixel_processor(shade),
        'G/8.function': Node('8', kind='valueprocessor', functions={'function': body}),
        'G/9.opacitymult': Node('9', kind='blend', functions={'opacitymult': body}),
        'G/10/3.opacity': Node('10', kind='fxmaps', resource=Body([inside])),
    }
    g = Graph([], package=pkg)
    for name, node in callers.items():
        g.nodes = [node]
        with pytest.raises(RuntimeError) as raised:
            helpers.delete_function(g, 'shade')
        assert str(raised.value) == refusal(name)
    # in another graph of the package too, and in a function graph, all named at once
    g.nodes = []
    Graph(list(callers.values()), identifier='G', package=pkg)
    InFolder('helper', pkg, [shade])
    with pytest.raises(RuntimeError) as raised:
        helpers.delete_function(g, 'shade')
    assert str(raised.value) == refusal('helper, %s' % ', '.join(callers))
    # deleting one that calls itself crashed Designer, and so did set_function on it and closing its package
    shade.nodes = calling(shade)
    with pytest.raises(RuntimeError) as raised:
        helpers.delete_function(g, 'shade')
    assert str(raised.value) == (
        'the function graph shade calls itself: deleting it, set_function on it and closing its package each crash '
        'Designer. Leave it, and tell the user.'
    )
    assert functions_left(pkg) == ['shade', 'helper']


@pytest.mark.parametrize(
    'calling_shade', [['pkg:///helper'], ['pkg:///fold/helper'], ['pkg:///helper', 'pkg:///fold/helper']]
)
def test_a_caller_that_shares_its_name_is_seen_and_told_apart(
    helpers: types.ModuleType, calling_shade: list[str]
) -> None:
    # REVIEW.md HLP-426: a read by identifier keeps the last of those that share one, in different folders
    pkg = Package()
    shade = InFolder('shade', pkg)
    for folder in ('', 'fold/'):
        InFolder('helper', pkg, [shade] if 'pkg:///%shelper' % folder in calling_shade else [], folder)
    with pytest.raises(RuntimeError) as raised:
        helpers.delete_function(Graph([], package=pkg), 'shade')
    assert str(raised.value) == refusal(', '.join(calling_shade))
    assert functions_left(pkg) == ['shade', 'helper', 'helper']


def test_a_caller_is_named_by_its_parameters_label_too(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-467: the user finds the function to change by the label. The names of what the callers call don't
    # need it
    pkg = Package()
    shade = InFolder('shade', pkg)
    function = {'opacitymult': Body(calling(shade))}
    g = Graph([Node('7', functions=function, parameters=[Parameter('opacitymult', 'Opacity')])], package=pkg)
    caller = 'G/7.opacitymult (label "Opacity")'
    with pytest.raises(RuntimeError) as raised:
        helpers.delete_function(g, 'shade')
    assert str(raised.value) == refusal(caller)
    read = helpers._resource_target(g, 'shade')
    assert read['callers'] == [caller]
    assert [(r['caller'], r['where'], r['parameter']) for r in read['reaching']] == [(caller, 'G/7', 'opacitymult')]


def test_the_callers_in_two_graphs_of_a_name_are_told_apart(helpers: types.ModuleType, tmp_path: Path) -> None:
    # each named as a tool takes it, the function on a graph's own parameter too, which the file gives
    pkg = Package(saved(tmp_path, 'pkg:///shade?dependency=9'))
    helpers._PM.getUserPackages.return_value = [pkg]
    shade = InFolder('shade', pkg)
    g = Graph([pixel_processor(shade)], identifier='other', package=pkg)
    Graph([pixel_processor(shade)], identifier='other', package=pkg, folder='sub/')
    read = helpers._resource_target(g, 'shade')
    assert read['graph'] == 'pkg:///other'
    assert read['callers'] == ['pkg:///other/7.perpixel', 'pkg:///sub/other/7.perpixel']
    assert read['graph_callers'] == ['pkg:///sub/other.$outputsize']


def test_a_function_graph_shown_in_the_editor_says_its_view_was_closed(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    pkg = Package()
    shade = InFolder('shade', pkg)
    # Designer has no view of it once it is deleted
    vars(helpers)['_graph_view_id'] = lambda graph: 4 if graph is shade and shade in pkg.resources else None
    helpers.delete_function(Graph([], package=pkg), 'shade')
    assert capsys.readouterr().out == (
        "deleted the function graph shade; Designer's editor showed it, so its view was closed: the editor shows no "
        'graph now\n'
    )


CALL = (
    '<baseParameters><parameter><name v="outputsize"/><paramValue><dynamicValue><rootnode v="2"/><paramNodes>'
    '<paramNode><uid v="1"/><function v="instance"/><funcDatas><funcData><name v="instance"/><constantValue>'
    '<constantValueString v="%s"/></constantValue></funcData></funcDatas></paramNode>'
    '<paramNode><uid v="2"/><function v="const_int2"/></paramNode></paramNodes></dynamicValue></paramValue></parameter>'
    '</baseParameters>'
)


def saved(tmp_path: Path, called: str, root: str = '<baseParameters/>') -> str:
    """The file of a package whose graph `other`, in a folder, has a function on its own output size calling the URL
    `called`, by a node its output doesn't read. The package's own number is 9. Its graph G, at the root, has the own
    parameters `root`."""
    file = tmp_path / 'package.sbs'
    file.write_text(
        '<package><dependencies><dependency><filename v="lib.sbs"/><uid v="8"/></dependency><dependency><filename '
        'v="?himself"/><uid v="9"/></dependency></dependencies><content><graph><identifier v="G"/>%s'
        '</graph><group><identifier v="sub"/><content><graph><identifier v="other"/>%s</graph></content></group>'
        '</content></package>' % (root, CALL % called)
    )
    return str(file)


def test_a_function_on_a_graphs_own_parameter_is_a_caller_read_from_the_file(
    helpers: types.ModuleType, tmp_path: Path
) -> None:
    pkg = Package(saved(tmp_path, 'pkg:///shade?dependency=9'))
    shade = InFolder('shade', pkg)
    Graph([], identifier='other', package=pkg, folder='sub/')
    how = (
        " The call by other.$outputsize is read from the package's file, as last saved: save the package once it is gone. "
        'A value other than the one shown replaces such a function: apply_edits\' set op on "graph", in a call naming '
        "that graph. set_graph_size replaces one on the graph's size, which that op refuses while the size follows the "
        "graph's parent."
    )
    g = Graph([], package=pkg)
    for nodes, callers in (([], 'other.$outputsize'), ([pixel_processor(shade)], 'G/7.perpixel, other.$outputsize')):
        g.nodes = nodes
        with pytest.raises(RuntimeError) as raised:
            helpers.delete_function(g, 'shade')
        assert str(raised.value) == refusal(callers) + how
    assert functions_left(pkg) == ['shade']
    # set_function's read gives it apart, as nothing it can give its function again (REVIEW.md SRV-441)
    read = helpers._resource_target(g, 'shade')
    assert (read['callers'], read['graph_callers']) == (['G/7.perpixel'], ['other.$outputsize'])


def test_the_open_packages_are_walked_once_for_all_the_graphs_whose_own_parameters_call_it(
    helpers: types.ModuleType, tmp_path: Path
) -> None:
    # REVIEW.md HLP-447: once per caller, the walks grew with the callers, each with the graphs open
    url = 'pkg:///shade?dependency=9'
    pkg = Package(saved(tmp_path, url, root=CALL % url))
    Graph([], package=pkg)
    Graph([], identifier='other', package=pkg, folder='sub/')
    listed = helpers._PM.getUserPackages
    for address, callers in (('pkg:///tint', []), ('pkg:///shade', ['G.$outputsize', 'other.$outputsize'])):
        listed.reset_mock()
        assert helpers._graph_parameter_callers(pkg, address) == callers
        assert listed.call_count == len(callers[:1])


@pytest.mark.parametrize('called', ['pkg:///fold/shade?dependency=9', 'pkg:///shade?dependency=8'])
def test_a_call_of_a_namesake_on_a_graphs_own_parameter_is_no_caller(
    helpers: types.ModuleType, tmp_path: Path, called: str
) -> None:
    # one in another folder, or in another package
    pkg = Package(saved(tmp_path, called))
    InFolder('shade', pkg)
    helpers.delete_function(Graph([], package=pkg), 'shade')
    assert functions_left(pkg) == []


def test_an_identifier_no_function_graph_has_names_those_there_are(helpers: types.ModuleType) -> None:
    pkg = Package()
    InFolder('shade', pkg)
    with pytest.raises(RuntimeError, match=r"^the package of graph G has no function graph 'G'; its .*: shade$"):
        helpers.delete_function(Graph([], package=pkg), 'G')


def test_an_earlier_op_of_the_call_can_delete_the_last_caller(helpers: types.ModuleType) -> None:
    pkg = Package()
    shade = InFolder('shade', pkg)
    g = Edited([pixel_processor(shade)], package=pkg)
    deletes_shade: dict[str, Json] = {'op': 'delete_function', 'function': 'shade'}
    deletes_its_caller: dict[str, Json] = {'op': 'delete', 'node': '7'}
    with pytest.raises(RuntimeError) as raised:
        helpers.apply_edits(g, [deletes_shade, deletes_its_caller])
    assert str(raised.value) == 'op 0 (delete_function) failed: ' + refusal('G/7.perpixel')
    assert functions_left(pkg) == ['shade']
    helpers.apply_edits(g, [deletes_its_caller, deletes_shade])
    assert functions_left(pkg) == []
