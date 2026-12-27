"""What a listing of some of a graph's nodes says of the nodes outside it that each one feeds (_feeds_outside,
designer_helpers/describe_feeds.py), on a faked graph. In Designer: layout's checks, and the example's."""

import sys
import types

import pytest
from describe_fakes import Frame, Graph, Node
from docs_text import flat
from test_server import _tools


@pytest.fixture
def helpers(faked_helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch) -> types.ModuleType:
    """The helpers, sd's frame and compositing graph classes the fake ones, a package with no function graph."""
    sd = sys.modules['sd']  # every sd module is this one fake (conftest's faked_helpers)
    monkeypatch.setitem(vars(sd), 'SDGraphObjectFrame', Frame)
    vars(faked_helpers).update(SDSBSCompGraph=Graph, _function_graphs_line=lambda package: '')
    return faked_helpers


PLANKS, COLOUR, ROUGH = (
    Frame('Planks', (0, 0), (90, 90)),
    Frame('Colour', (100, 0), (90, 90)),
    Frame('Rough', (200, 0), (90, 90)),
)


def feeds(line: str) -> str:
    """What a node's line says it feeds outside the listing, '' for nothing."""
    return line.partition('  feeds outside: ')[2]


def listed(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], graph: Graph, how: str | dict[str, list[str] | int]
) -> dict[str, str]:
    """What each node listed feeds outside the listing, by its id: of the frame titled `how`, or as describe_graph lists
    the graph with the arguments `how`."""
    vars(helpers)['find_graph'] = lambda identifier: graph
    if isinstance(how, str):
        helpers.describe_frame('G', how)
    else:
        helpers.describe_graph('G', **how)
    ids = {n.getIdentifier() for n in graph.nodes}
    lines = capsys.readouterr().out.splitlines()
    return {line.split()[0]: feeds(line) for line in lines if line.split()[0] in ids}


def planks() -> Graph:
    """Planks holds shape, which feeds edge there, the blend tint in Colour twice, the output height in no frame, and
    edge, which feeds nothing outside."""
    shape = Node('shape', x=10, y=10)
    edge = Node('edge', {'input1': shape}, x=20, y=10)
    tint = Node('tint', {'source': shape, 'opacity': shape}, x=110, y=10)
    height = Node('height', {'inputNodeOutput': shape}, x=900, y=10, kind='output', output=('height', ()))
    return Graph([shape, edge, tint, height], [PLANKS, COLOUR])


@pytest.mark.parametrize(
    ('how', 'said'),
    [
        ('Planks', {'shape': "tint blend (frame 'Colour'), height output 'height'", 'edge': ''}),
        ({'node_ids': ['edge', 'tint']}, {'edge': '', 'tint': ''}),
        (
            {'node_ids': ['shape']},
            {'shape': "edge blend (frame 'Planks'), tint blend (frame 'Colour'), height output 'height'"},
        ),
        ({'limit': 2}, {'shape': "tint blend (frame 'Colour'), height output 'height'", 'edge': ''}),
    ],
    ids=['a frame', 'nodes feeding nothing outside', 'a node alone', 'cut by the limit'],
)
def test_each_listing_of_some_nodes_says_it(
    helpers: types.ModuleType,
    capsys: pytest.CaptureFixture[str],
    how: str | dict[str, list[str] | int],
    said: dict[str, str],
) -> None:
    # two fresh Claudes read the planks' frame alone and said they were only height. A node fed twice is named once
    assert listed(helpers, capsys, planks(), how) == said


def test_a_listing_of_the_whole_graph_says_none_of_it_and_reads_no_output(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    graph = planks()
    assert listed(helpers, capsys, graph, {}) == {'shape': '', 'edge': '', 'tint': '', 'height': ''}
    assert [n.outputs_read for n in graph.nodes] == [0, 0, 0, 0]


def test_a_dot_outside_is_followed_to_what_it_feeds(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # a portal the user follows as one link: a Dot sending, another receiving. A Dot inside is a node of the listing
    shape = Node('shape', x=10, y=10)
    sends = Node('sends', {'input': shape}, x=30, y=10, kind='passthrough')
    receives = Node('receives', {'input': sends}, x=300, y=300, kind='passthrough')
    tint = Node('tint', {'source': receives}, x=110, y=10)
    edge = Node('edge', {'input1': receives}, x=20, y=10)  # back in the frame
    idle = Node('idle', {'input': shape}, x=300, y=400, kind='passthrough')  # a Dot feeding nothing
    graph = Graph([shape, sends, receives, tint, edge, idle], [PLANKS, COLOUR])
    said = "tint blend (frame 'Colour')"
    assert listed(helpers, capsys, graph, 'Planks') == {'shape': '', 'sends': said, 'edge': ''}
    outside = Graph([shape, receives, tint, edge, idle, sends], [Frame('Planks', (0, 0), (25, 90)), COLOUR])
    assert listed(helpers, capsys, outside, 'Planks') == {'shape': said, 'edge': ''}


def test_past_the_cap_each_frame_is_named_before_one_is_named_twice(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # so no part of the material that a node feeds is hidden behind another. Naming the node lists them all
    shape = Node('shape', x=10, y=10)
    colours = [Node('c%d' % n, {'source': shape}, x=110, y=n) for n in range(helpers.FEEDS_SHOWN + 1)]
    rough = Node('r', {'source': shape}, x=210, y=10)
    graph = Graph([shape, *colours, rough], [PLANKS, COLOUR, ROUGH])
    said = listed(helpers, capsys, graph, 'Planks')['shape'].split(', ')
    assert said[:2] == ["c0 blend (frame 'Colour')", "r blend (frame 'Rough')"]
    assert said[2:] == [*("c%d blend (frame 'Colour')" % n for n in range(1, helpers.FEEDS_SHOWN - 1)), '... 2 more']
    every = listed(helpers, capsys, graph, {'node_ids': ['shape']})['shape'].split(', ')
    assert len(every) == helpers.FEEDS_SHOWN + 2
    assert '... ' not in every[-1]


def test_a_node_in_several_frames_is_said_to_be_in_the_smallest_with_a_title(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    shape = Node('shape', x=10, y=10)
    tint = Node('tint', {'source': shape}, x=110, y=10)
    around = [Frame('All', (-50, -50), (900, 900)), COLOUR, Frame('', (105, 5), (10, 10))]
    assert listed(helpers, capsys, Graph([shape, tint], [PLANKS, *around]), 'Planks') == {
        'shape': "tint blend (frame 'Colour')"
    }


def test_the_tools_text_gives_the_cap_a_listing_keeps(helpers: types.ModuleType) -> None:
    said = flat(_tools()[1]['describe_graph'])
    assert '%d at most, but every one with node_ids' % helpers.FEEDS_SHOWN in said
