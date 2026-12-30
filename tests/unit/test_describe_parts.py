"""describe_frame and describe_upstream (designer_helpers), what describe_graph(frame=) and describe_graph(upstream_of=)
run, on a faked graph: which nodes each lists, in which order, and the header naming the part. Designer's frames and
connections, and the tool in Designer: layout's checks."""

import sys
import types
from unittest import mock

import pytest
from describe_fakes import Frame, Graph, Node, Package, Resource


@pytest.fixture
def helpers(faked_helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch) -> types.ModuleType:
    """The helpers, sd's frame and compositing graph classes the fake ones, a package with a function graph, whose line
    neither part prints (REVIEW.md HLP-242), and the packages under /Designer/ taken for Designer's library."""
    sd = sys.modules['sd']  # every sd module is this one fake (conftest's faked_helpers)
    monkeypatch.setitem(vars(sd), 'SDGraphObjectFrame', Frame)
    vars(faked_helpers).update(
        SDSBSCompGraph=Graph,
        _function_graphs_line=lambda package: 'function graphs of the package: f() -> float',
        _is_library_package=lambda package: package.getFilePath().startswith('/Designer/'),
        _library_folder=lambda: '/Designer',
        _library_names=lambda: {'clouds': ['/Designer/tiles.sbs', '/Designer/tiles_2.sbs']},
    )
    return faked_helpers


def chain(helpers: types.ModuleType) -> None:
    """G: a feeds d through b and through c; b also feeds e, a branch fed by f too, which doesn't feed d."""
    a = Node('a')
    b = Node('b', {'input1': a})
    c = Node('c', {'input1': a})
    d = Node('d', {'input1': b, 'input2': c})
    f = Node('f')
    e = Node('e', {'input1': b, 'input2': f})
    graph = Graph([a, f, e, c, b, d])
    vars(helpers)['find_graph'] = lambda identifier, library: graph


def test_a_walk_lists_the_node_then_what_feeds_it_nearest_first(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # a, reached through b and through c, is listed once; e and f, which don't feed d, aren't: b's line names e
    chain(helpers)
    helpers.describe_upstream('G', 'd', None, False, 400)
    assert capsys.readouterr().out == (
        'graph G: 6 nodes; upstream of d: 4 nodes, 2 steps back\n'
        'd blend @(0,0)  in: input1<-b.unique_filter_output, input2<-c.unique_filter_output\n'
        'b blend @(0,0)  in: input1<-a.unique_filter_output  feeds outside: e blend\n'
        'c blend @(0,0)  in: input1<-a.unique_filter_output\n'
        'a blend @(0,0)\n'
    )


def test_the_nodes_of_two_graphs_of_a_name_are_told_apart_by_their_addresses(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # in the part listed too, which may hold one of the two alone. Their package is a dependency, not a user package
    package = Package()
    nodes = [
        Node(uid, kind='sbscompgraph_instance', resource=Graph([], identifier=name, package=package, folder=folder))
        for uid, name, folder in (('1', 'wall', ''), ('2', 'wall', 'v2/'), ('3', 'floor', 'v2/'))
    ]
    vars(helpers)['find_graph'] = lambda identifier, library: Graph(nodes)
    helpers.describe_graph('G')
    listed = ['1 instance:pkg:///wall @(0,0)', '2 instance:pkg:///v2/wall @(0,0)', '3 instance:floor @(0,0)']
    assert capsys.readouterr().out.splitlines()[-3:] == listed
    helpers.describe_upstream('G', '2', None, False, 400)
    assert capsys.readouterr().out.splitlines()[-1] == listed[1]


def instances(*graphs: Graph) -> list[Node]:
    """An instance node of each of `graphs`, its id its place among them, from 1."""
    return [Node(str(n), kind='sbscompgraph_instance', resource=graph) for n, graph in enumerate(graphs, 1)]


def test_an_instance_is_named_by_its_graphs_address_while_another_open_graph_has_its_name(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md HLP-444: `wall`, given to a tool, reached the other one while that was in the editor
    walls, tiles, versions = Package('/p/walls.sbs'), Package('/Designer/tiles.sbs'), Package('/Designer/tiles_2.sbs')
    _, in_v2 = (Graph([], identifier='wall', package=walls, folder=folder) for folder in ('', 'v2/'))
    clouds, clouds_2 = (Graph([], identifier='clouds', package=package) for package in (tiles, versions))
    bitmap = Node('wall', kind='bitmap', resource=Resource('wall'))  # no graph: its name reaches none
    nodes = [*instances(in_v2, clouds, clouds_2), bitmap]
    g = Graph(nodes, package=walls)
    vars(helpers)['find_graph'] = lambda identifier, library: g

    def listed(*packages: Package) -> list[str]:
        """What each node is called, `packages` the user packages: in the whole list, in a part, and on its own."""
        helpers._PM.getUserPackages.return_value = packages
        helpers.describe_graph('G')
        kinds = [line.split()[1] for line in capsys.readouterr().out.splitlines()[-4:]]
        helpers.describe_graph('G', ['1'])
        assert capsys.readouterr().out.splitlines()[-1].split()[1] == kinds[0]
        assert [helpers.node_kind(n) for n in nodes] == kinds
        return kinds

    # Designer's library has 145 names more than once, most of them a node and its versions, each at one address in a
    # package of its own: its graphs go by their files then (test_library_subfolders.py)
    library = ['instance:tiles.sbs/clouds', 'instance:tiles_2.sbs/clouds', 'bitmap:wall']
    assert listed(walls, tiles, versions) == ['instance:pkg:///v2/wall', *library]
    walls.resources = [in_v2, g]
    assert listed(walls) == ['instance:wall', *library]


def test_the_names_that_open_graphs_share_are_read_once_for_all_the_nodes(helpers: types.ModuleType) -> None:
    # a walk of every open package for each instance would hold Designer in a big graph. With none, there is no walk
    # but the first line's
    walls = Package('/p/walls.sbs')
    wall, _ = (Graph([], identifier='wall', package=walls, folder=folder) for folder in ('', 'v2/'))
    reads = []
    for nodes in ([Node('1')], instances(wall), instances(*[wall] * 9)):
        g = Graph(nodes, package=walls)
        vars(helpers)['find_graph'] = lambda identifier, library, g=g: g
        helpers._PM.getUserPackages.reset_mock()
        helpers._PM.getUserPackages.return_value = [walls]
        helpers.describe_graph('G')
        reads.append(helpers._PM.getUserPackages.call_count)
    assert reads[1] == reads[2] == reads[0] + 1


def test_depth_stops_the_walk_that_many_steps_back(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    chain(helpers)
    helpers.describe_upstream('G', 'd', 1, False, 400)
    out = capsys.readouterr().out
    assert out.splitlines()[0] == 'graph G: 6 nodes; upstream of d: 3 nodes, 1 step back'
    assert [line.split()[0] for line in out.splitlines()[1:]] == ['d', 'b', 'c']


def test_a_walk_from_a_node_fed_by_none_lists_it_alone(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    chain(helpers)
    helpers.describe_upstream('G', 'a', None, False, 400)
    assert capsys.readouterr().out == (
        'graph G: 6 nodes; upstream of a: 1 node, 0 steps back\na blend @(0,0)  feeds outside: b blend, c blend\n'
    )


def test_a_limit_keeps_the_nearest(helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]) -> None:
    # the line past the limit says only to raise it: node_ids, which it says to filter elsewhere, is refused here
    chain(helpers)
    helpers.describe_upstream('G', 'd', None, False, 2)
    lines = capsys.readouterr().out.splitlines()
    assert [line.split()[0] for line in lines[1:-1]] == ['d', 'b']
    assert lines[-1] == '... 2 more nodes (raise limit)'


def test_a_walk_from_a_node_the_graph_lacks_is_refused_before_any_line(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    chain(helpers)
    with pytest.raises(RuntimeError) as raised:
        helpers.describe_upstream('G', '9', None, False, 400)
    assert str(raised.value) == "node '9' not found in graph G"
    assert capsys.readouterr().out == ''


def framed(helpers: types.ModuleType) -> None:
    """G: Arches at (0, 0), 400 x 300, and Pillars at (300, 200), 400 x 300, overlapping; nodes inside each, on Arches'
    corners, in both, and outside both."""
    nodes = [
        Node('top_left', x=0, y=0),
        Node('inside', x=10, y=10),
        Node('outside_right', x=400.5, y=10),
        Node('outside_top', x=10, y=-0.5),
        Node('both', x=350, y=250),
        Node('bottom_right', x=400, y=300),
        Node('pillars_only', x=600, y=450),
        Node('far', x=900, y=900),
    ]
    graph = Graph(nodes, [Frame('Arches', (0, 0), (400, 300)), Frame('Pillars', (300, 200), (400, 300))])
    vars(helpers)['find_graph'] = lambda identifier, library: graph


@pytest.mark.parametrize(
    ('title', 'header', 'listed'),
    [
        ('Arches', "frame 'Arches': 4 nodes", ['top_left', 'inside', 'both', 'bottom_right']),
        ('pillars', "frame 'Pillars': 3 nodes", ['both', 'bottom_right', 'pillars_only']),
    ],
    ids=['by its title', 'by its title in another case'],
)
def test_a_frame_lists_the_nodes_whose_centre_its_rectangle_holds(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], title: str, header: str, listed: list[str]
) -> None:
    # Adobe's rule, edges included; a node in two overlapping frames is in each
    framed(helpers)
    helpers.describe_frame('G', title, False, 400)
    lines = capsys.readouterr().out.splitlines()
    assert lines[:2] == ['graph G: 8 nodes; %s' % header, "frames: 'Arches', 'Pillars' | comments: 0"]
    assert [line.split()[0] for line in lines[2:]] == listed


def test_a_frame_the_graph_lacks_is_refused_naming_its_frames(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    framed(helpers)
    with pytest.raises(RuntimeError) as raised:
        helpers.describe_frame('G', 'Walls', False, 400)
    assert str(raised.value) == "no frame titled 'Walls'; frames: 'Arches', 'Pillars'"
    assert capsys.readouterr().out == ''


def test_an_exact_title_wins_over_one_in_another_case_which_alone_is_refused_as_several(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md HLP-358: open_graph(frame=) finds a frame so too (_frame_area)
    nodes = [Node('in_upper', x=10, y=10), Node('in_lower', x=1010, y=10)]
    frames = [Frame('Arches', (0, 0), (400, 300)), Frame('arches', (1000, 0), (400, 300))]
    vars(helpers)['find_graph'] = lambda identifier, library: Graph(nodes, frames)
    helpers.describe_frame('G', 'Arches', False, 400)
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "graph G: 2 nodes; frame 'Arches': 1 node"
    assert [line.split()[0] for line in lines[2:]] == ['in_upper']
    with pytest.raises(RuntimeError) as raised:
        helpers.describe_frame('G', 'ARCHES', False, 400)
    assert str(raised.value) == "more than one frame titled 'ARCHES'; frames: 'Arches', 'arches'"
    assert capsys.readouterr().out == ''


def added_and_deleted(helpers: types.ModuleType, node: Node, capsys: pytest.CaptureFixture[str]) -> tuple[str, str]:
    """The first line of an add op that gives `node`, and that of its delete op."""
    g = mock.MagicMock()
    vars(helpers).update(
        _graph_to_edit=lambda graph_id: g,
        _nodes=lambda graph: [],
        _resolve_definition=lambda graph, definition: node,
        _place=lambda n, position, existing: (0, 0),
        _node=lambda graph, node_id: node,
    )
    helpers.add_node('G', 'walls')
    helpers.delete_nodes('G', ['1'])
    g.deleteNode.assert_called_once_with(node)
    said = capsys.readouterr().out.splitlines()
    return said[0], said[-1]


def test_the_added_and_deleted_lines_walk_no_package(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # a batch has one op per node, each its own call of these: 50 adds with 300 graphs open took 2.1 s, 1.6 s of it walks
    walls = Package('/p/walls.sbs')
    wall, _ = (Graph([], identifier='wall', package=walls, folder=folder) for folder in ('', 'v2/'))
    helpers._PM.getUserPackages.return_value = [walls]
    lines = added_and_deleted(helpers, instances(wall)[0], capsys)
    assert lines == ('added 1 instance:wall @(0,0)', 'deleted 1 instance:wall')
    helpers._PM.getUserPackages.assert_not_called()


def test_the_added_and_deleted_lines_say_which_library_graph_of_a_name_it_is(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md HLP-474. The user's packages are walked once for a batch
    clouds = Graph([], identifier='clouds', package=Package('/Designer/tiles_2.sbs'))
    lines = added_and_deleted(helpers, instances(clouds)[0], capsys)
    assert lines == ('added 1 instance:tiles_2.sbs/clouds @(0,0)', 'deleted 1 instance:tiles_2.sbs/clouds')
    bevel = Graph([], identifier='bevel', package=Package('/Designer/bevel.sbs'))
    for _ in range(3):
        assert added_and_deleted(helpers, instances(bevel)[0], capsys)[0] == 'added 1 instance:bevel @(0,0)'
    helpers._PM.getPackages.assert_called_once_with()
