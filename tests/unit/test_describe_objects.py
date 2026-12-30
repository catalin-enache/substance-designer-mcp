"""describe_graph's lines of a graph's frames and comments (designer_helpers), on a faked graph: one line per frame, then
one per comment, in the graph's order; positions in the graph's coordinates, rounded to whole units; a comment's text
as JSON writes it; pins left out. A node's comment's offset from its node, measured, and the tool in Designer:
editor_open_and_zoom's and layout's checks."""

import json
import types

import pytest
from describe_fakes import Comment, Frame, Graph, Node, Pin, fake_graph_objects


@pytest.fixture
def helpers(faked_helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch) -> types.ModuleType:
    """The helpers, sd's frame, comment, pin and compositing graph classes the fake ones, and a package whose function
    graphs' line is known."""
    fake_graph_objects(monkeypatch)
    vars(faked_helpers).update(
        SDSBSCompGraph=Graph, _function_graphs_line=lambda package: 'function graphs of the package: none'
    )
    return faked_helpers


def test_frames_then_comments_each_get_a_line_in_the_graphs_order(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # a node's comment is printed at its node's centre plus its offset; the pin has no line
    n = Node('n', x=300, y=200)
    graph = Graph(
        [n],
        [
            Comment('free', (-300.7, -300.2)),
            Frame('Wear', (-700.4, -400.6), (200, 150)),
            Pin(),
            Comment('on n', (-48, 70), n),
            Frame('Base', (-0.4, 0.4), (100, 100), (0.2, 0.4, 0.6, 0.5000076)),
        ],
    )
    vars(helpers)['find_graph'] = lambda identifier, library: graph
    helpers.describe_graph('G')
    assert capsys.readouterr().out == (
        'graph G: 1 nodes\n'
        "frames: 'Wear', 'Base' | comments: 2\n"
        'frame "Wear" at (-700, -401) size 200x150 color (0.1, 0.55, 1, 0.25)\n'
        'frame "Base" at (0, 0) size 100x100 color (0.2, 0.4, 0.6, 0.5)\n'
        'comment at (-301, -300): "free"\n'
        'comment on node n at (252, 270): "on n"\n'
        'function graphs of the package: none\n'
        'n blend @(300,200)\n'
    )


def test_a_comments_text_is_one_line_as_json_writes_it(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # quotes, a backslash, line breaks Python splits on (\n, \u2028) and other characters past ASCII: escaped, so the
    # line stays one, and json.loads gives the text back exactly
    text = 'say "hi"\nC:\\temp\ttab caf\u00e9\u2028end'
    vars(helpers)['find_graph'] = lambda identifier, library: Graph([], [Comment(text, (0, 0))])
    helpers.describe_graph('G')
    lines = capsys.readouterr().out.splitlines()
    assert lines[2] == r'comment at (0, 0): "say \"hi\"\nC:\\temp\ttab caf\u00e9\u2028end"'
    assert json.loads(lines[2].split(': ', 1)[1]) == text


def test_a_frames_title_is_written_as_json_writes_it_and_given_back_by_json(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md HLP-373: both quote kinds and a control character, which Python's repr writes as JSON can't read. The
    # header keeps repr
    title = 'it\'s "x"\x1b'
    vars(helpers)['find_graph'] = lambda identifier, library: Graph([], [Frame(title, (0, 0), (10, 10))])
    helpers.describe_graph('G')
    header, line = capsys.readouterr().out.splitlines()[1:3]
    assert header == 'frames: %r | comments: 0' % title
    assert line == 'frame "it\'s \\"x\\"\\u001b" at (0, 0) size 10x10 color (0.1, 0.55, 1, 0.25)'
    assert json.JSONDecoder().raw_decode(line, len('frame '))[0] == title


def test_a_listing_focused_on_nodes_has_no_frame_or_comment_line(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # as the function graphs' line: node_ids lists only the nodes asked for (frame= and upstream_of=:
    # test_describe_parts.py)
    n = Node('n')
    vars(helpers)['find_graph'] = lambda identifier, library: Graph(
        [n], [Frame('Wear', (0, 0), (10, 10)), Comment('c', (0, 0))]
    )
    helpers.describe_graph('G', ['n'])
    assert capsys.readouterr().out == "graph G: 1 nodes\nframes: 'Wear' | comments: 1\nn blend @(0,0)\n"


def test_pins_alone_give_no_line(helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]) -> None:
    vars(helpers)['find_graph'] = lambda identifier, library: Graph([], [Pin()])
    helpers.describe_graph('G')
    assert capsys.readouterr().out == 'graph G: 0 nodes\nfunction graphs of the package: none\n'


def test_frames_and_comments_that_cant_be_read_are_said_so(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # as the function graphs' line says it wasn't read, rather than leave the graph looking as if it had none
    class Unreadable(Graph):
        def getGraphObjects(self) -> list[Frame | Comment | Pin]:
            raise helpers.APIException('InvalidHandle')

    vars(helpers)['find_graph'] = lambda identifier, library: Unreadable([])
    helpers.describe_graph('G')
    assert capsys.readouterr().out == (
        'graph G: 0 nodes\nframes and comments: not read (InvalidHandle)\nfunction graphs of the package: none\n'
    )
