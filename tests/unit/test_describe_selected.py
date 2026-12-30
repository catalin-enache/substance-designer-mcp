"""describe_selected (designer_helpers), what describe_graph(selected=True) runs: the graph in Designer's editor, only its
nodes selected there, then its frames and comments selected, each on describe_graph's line, with a faked UI manager.
What the UI manager gives, measured, and the tool in Designer: editor_open_and_zoom's checks."""

import types
from collections.abc import Callable, Sequence
from types import SimpleNamespace
from typing import NoReturn
from unittest import mock

import pytest
from describe_fakes import Body, Comment, Frame, Function, Node, Package, Pin, fake_graph_objects

from conftest import BY_A_SCRIPT, FakeGraph

SHAPE = Frame('Shape', (-100, -50.6), (300, 200))
WOOD = Frame('Wood', (500, 0), (100, 100), (1, 0, 0, 1))
FREE = Comment('a "note"', (-300.7, 20))
ON_NODE = Comment('on 7', (-48, 70), Node('7', x=100, y=100))
PIN = Pin()
# describe_graph's lines of each (test_describe_objects.py)
SHAPE_LINE = 'frame "Shape" at (-100, -51) size 300x200 color (0.1, 0.55, 1, 0.25)'
WOOD_LINE = 'frame "Wood" at (500, 0) size 100x100 color (1, 0, 0, 1)'
FREE_LINE = 'comment at (-301, 20): "a \\"note\\""'
ON_NODE_LINE = 'comment on node 7 at (52, 170): "on 7"'


def never() -> NoReturn:
    raise AssertionError('the selection read before a refusal')


class ListedGraph(FakeGraph):
    """A compositing graph whose nodes describe_graph lists. It has no size, which describe_graph skips, and no
    frame."""

    def __init__(self, identifier: str, nodes: list[mock.MagicMock]) -> None:
        super().__init__(identifier, mock.MagicMock())
        self.nodes = nodes

    def getNodes(self) -> list[mock.MagicMock]:
        return self.nodes

    def getGraphObjects(self) -> list[object]:
        return []


def listed_node(identifier: str) -> mock.MagicMock:
    """A levels node with no connections, as describe_graph reads one."""
    n = mock.MagicMock()
    n.getIdentifier.return_value = identifier
    n.getReferencedResource.return_value = None
    n.getDefinition.return_value.getId.return_value = 'sbs::compositing::levels'
    n.getPosition.return_value = SimpleNamespace(x=0, y=0)
    return n


EDITOR = FakeGraph('G', mock.MagicMock())


@pytest.fixture
def selection_helpers(faked_helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch) -> types.ModuleType:
    """The helpers, sd's graph classes the fakes above."""
    vars(faked_helpers).update(SDSBSCompGraph=FakeGraph, SDSBSFunctionGraph=Function)
    fake_graph_objects(monkeypatch)
    return faked_helpers


@pytest.fixture
def helpers(selection_helpers: types.ModuleType) -> types.ModuleType:
    """selection_helpers, describe_graph printing the graph, ids, include_params and limit it was given."""

    def describe_graph(g: FakeGraph, node_ids: list[str], include_params: bool, limit: int, hint: str) -> None:
        print('describe_graph(%s, %r, %r, %d)' % (g.getIdentifier(), node_ids, include_params, limit))

    vars(selection_helpers)['describe_graph'] = describe_graph
    return selection_helpers


def in_editor(
    helpers: types.ModuleType,
    graph: object,
    nodes: Callable[[], Sequence[object] | None] = never,
    objects: Callable[[], Sequence[object] | None] = never,
) -> None:
    """The UI manager, `graph` in the editor, its getters of the selected nodes and objects."""
    ui = SimpleNamespace(
        getCurrentGraph=lambda: graph, getCurrentGraphSelectedNodes=nodes, getCurrentGraphSelectedObjects=objects
    )
    vars(helpers)['_ui'] = lambda: ui


@pytest.mark.parametrize('empty', [[], None], ids=['empty arrays', 'None'])
def test_nothing_selected_is_one_line(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], empty: list[object] | None
) -> None:
    # empty arrays measured; the API types both getters as optional
    in_editor(helpers, EDITOR, lambda: empty, lambda: empty)
    helpers.describe_selected(None, False, 400)
    assert capsys.readouterr().out == 'graph G: nothing selected in the editor\n'


@pytest.mark.parametrize('identifier', [None, 'G'], ids=['no graph given', 'the graph in the editor given'])
def test_the_selected_nodes_are_described_as_node_ids_focuses_them(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], identifier: str | None
) -> None:
    in_editor(helpers, EDITOR, lambda: [Node('2'), Node('1')], list)
    helpers.describe_selected(identifier, True, 5)
    assert capsys.readouterr().out == "describe_graph(G, ['2', '1'], True, 5)\n"


def test_frames_comments_and_pins_selected_too_are_counted_then_frames_and_comments_listed_after_the_nodes(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # frames first, then comments, each in the getter's order; pins only counted
    in_editor(helpers, EDITOR, lambda: [Node('1')], lambda: [SHAPE, FREE, PIN, WOOD, ON_NODE])
    helpers.describe_selected(None, False, 400)
    assert capsys.readouterr().out.splitlines() == [
        "describe_graph(G, ['1'], False, 400)",
        'also selected: 2 frames, 2 comments, 1 pin',
        SHAPE_LINE,
        WOOD_LINE,
        FREE_LINE,
        ON_NODE_LINE,
    ]


def test_frames_and_comments_alone_selected_say_no_node_is_then_list_them(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    in_editor(helpers, EDITOR, list, lambda: [ON_NODE, SHAPE])
    helpers.describe_selected(None, False, 400)
    assert capsys.readouterr().out.splitlines() == [
        'graph G: no node selected in the editor, only 1 frame, 1 comment',
        SHAPE_LINE,
        ON_NODE_LINE,
    ]


def test_pins_alone_selected_are_counted(helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]) -> None:
    in_editor(helpers, EDITOR, list, lambda: [PIN, PIN])
    helpers.describe_selected(None, False, 400)
    assert capsys.readouterr().out == 'graph G: no node selected in the editor, only 2 pins\n'


def test_another_graph_is_refused_naming_the_one_in_the_editor(helpers: types.ModuleType) -> None:
    in_editor(helpers, EDITOR)
    with pytest.raises(RuntimeError) as raised:
        helpers.describe_selected('H', False, 400)
    assert str(raised.value) == (
        "selected reads the selection of the graph in Designer's editor, which is 'G', not 'H'. To read one in 'H', "
        'have the user open it there and select in it.'
    )


def test_an_address_is_that_of_the_graph_in_the_editor_or_refused(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    in_editor(helpers, FakeGraph('G', mock.MagicMock(), 'mats/'), list, list)
    for given in ('pkg:///mats/G', 'mats/G'):
        helpers.describe_selected(given, False, 400)
        assert capsys.readouterr().out == 'graph G: nothing selected in the editor\n'
    with pytest.raises(RuntimeError) as raised:
        helpers.describe_selected('pkg:///G', False, 400)
    assert str(raised.value) == (
        "selected reads the selection of the graph in Designer's editor, which is 'pkg:///mats/G', not 'pkg:///G'. To "
        "read one in 'pkg:///G', have the user open it there and select in it."
    )


def test_no_graph_in_the_editor_is_refused_before_the_getters(helpers: types.ModuleType) -> None:
    in_editor(helpers, None)
    with pytest.raises(RuntimeError) as raised:
        helpers.describe_selected('H', False, 400)
    assert str(raised.value) == "No graph is open in Designer's editor, so nothing is selected there."


@pytest.mark.parametrize(
    ('graph', 'named', 'hint'),
    [
        (Function('paint', Package()), 'paint', BY_A_SCRIPT % "read a function graph's"),
        # no live check opens one in the editor, as no call does (the fx_maps check of openResourceInEditor)
        (Body([]), "a node's own", ''),
    ],
    ids=['a function graph', "an FX-Map's graph"],
)
def test_another_kind_of_graph_in_the_editor_is_refused_before_the_getters(
    helpers: types.ModuleType, graph: Function | Body, named: str, hint: str
) -> None:
    in_editor(helpers, graph)
    with pytest.raises(RuntimeError) as raised:
        helpers.describe_selected(None, False, 400)
    assert str(raised.value) == (
        "The graph open in Designer's editor (%s) is not a compositing graph: selected reads a compositing graph's "
        'selection only%s.' % (named, hint)
    )


def test_a_capped_selection_says_to_raise_limit_not_to_filter_node_ids(
    selection_helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md HLP-254: describe_graph's own line said "or filter node_ids", which selected refuses
    nodes = [listed_node(i) for i in ('1', '2', '3')]
    in_editor(selection_helpers, ListedGraph('G', nodes), lambda: nodes, list)
    selection_helpers.describe_selected(None, False, 1)
    out = capsys.readouterr().out
    assert out.splitlines()[-1] == '... 2 more nodes (raise limit)', out
