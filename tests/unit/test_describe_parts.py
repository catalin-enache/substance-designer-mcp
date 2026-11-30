"""describe_frame and describe_upstream (designer_helpers), what describe_graph(frame=) and describe_graph(upstream_of=)
run, on a faked graph: which nodes each lists, in which order, and the header naming the part. Designer's frames and
connections, and the tool in Designer: layout's checks."""

import sys
import types

import pytest
from describe_fakes import Frame, Graph, Node


@pytest.fixture
def helpers(faked_helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch) -> types.ModuleType:
    """The helpers, sd's frame class the fake one, and a package with a function graph, whose line neither part prints
    (REVIEW.md HLP-242)."""
    sd = sys.modules['sd']  # every sd module is this one fake (conftest's faked_helpers)
    monkeypatch.setitem(vars(sd), 'SDGraphObjectFrame', Frame)
    vars(faked_helpers)['_function_graphs_line'] = lambda package: 'function graphs of the package: f() -> float'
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
    vars(helpers)['find_graph'] = lambda identifier: graph


def test_a_walk_lists_the_node_then_what_feeds_it_nearest_first(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # a, reached through b and through c, is listed once; e and f, which don't feed d, aren't
    chain(helpers)
    helpers.describe_upstream('G', 'd', None, False, 400)
    assert capsys.readouterr().out == (
        'graph G: 6 nodes; upstream of d: 4 nodes, 2 steps back\n'
        'd blend @(0,0)  in: input1<-b.unique_filter_output, input2<-c.unique_filter_output\n'
        'b blend @(0,0)  in: input1<-a.unique_filter_output\n'
        'c blend @(0,0)  in: input1<-a.unique_filter_output\n'
        'a blend @(0,0)\n'
    )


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
    assert capsys.readouterr().out == 'graph G: 6 nodes; upstream of a: 1 node, 0 steps back\na blend @(0,0)\n'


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
        helpers.describe_upstream('G', 'z', None, False, 400)
    assert str(raised.value) == "node 'z' not found in graph G"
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
    vars(helpers)['find_graph'] = lambda identifier: graph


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
    vars(helpers)['find_graph'] = lambda identifier: Graph(nodes, frames)
    helpers.describe_frame('G', 'Arches', False, 400)
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "graph G: 2 nodes; frame 'Arches': 1 node"
    assert [line.split()[0] for line in lines[2:]] == ['in_upper']
    with pytest.raises(RuntimeError) as raised:
        helpers.describe_frame('G', 'ARCHES', False, 400)
    assert str(raised.value) == "more than one frame titled 'ARCHES'; frames: 'Arches', 'arches'"
    assert capsys.readouterr().out == ''
