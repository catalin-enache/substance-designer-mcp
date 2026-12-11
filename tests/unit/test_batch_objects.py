"""apply_edits' pre-check of the frame and comment ops (designer_helpers/batch.py, _check_batch), on a faked graph: each op
names a frame by its title and a comment by its text, narrowed by its node and its position, matched against the graph
as the call found it before any op runs; and their fields. What the ops do in Designer: layout's checks."""

import types
from types import SimpleNamespace

import pytest
from describe_fakes import Comment, Frame, Graph, Node, fake_graph_objects

from project_constants import Json


@pytest.fixture
def helpers(faked_helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch) -> types.ModuleType:
    """The helpers, sd's frame, comment and pin classes the fake ones."""
    fake_graph_objects(monkeypatch)
    return faked_helpers


N = Node('1', x=300, y=200)
M = Node('2', x=0, y=0)
WEAR_A = Frame('Wear', (100.4, -2000.6), (300, 200))
WEAR_B = Frame('Wear', (500, -2000), (240, 150))
BASE = Frame('Base', (0, 0), (100, 100))
FREE = Comment('note', (-400.7, -1800.2))
ON_N = Comment('note', (-48, 80), N)
ON_M = Comment('other', (-48, 80), M)
# alike in all that describe_graph lists of them: a retry's duplicates
TWIN_A, TWIN_B = Frame('Twin', (0, 500), (100, 100)), Frame('Twin', (0, 500), (100, 100))
COPY_A, COPY_B = Comment('copy', (0, 700)), Comment('copy', (0, 700))
# alike but in their size, or their description, which describe_graph doesn't list
SIZED_A, SIZED_B = Frame('Sized', (0, 900), (100, 100)), Frame('Sized', (0, 900), (100, 120))
NOTED_A = Frame('Noted', (0, 1100), (100, 100), description='first')
NOTED_B = Frame('Noted', (0, 1100), (100, 100), description='second')
# at one spot, (-48, 1380), but on two nodes
P, Q = Node('3', x=0, y=1300), Node('4', x=100, y=1300)
SPOT_P, SPOT_Q = Comment('spot', (-48, 80), P), Comment('spot', (-148, 80), Q)


def graph() -> Graph:
    objects: list[Frame | Comment] = [
        WEAR_A,
        WEAR_B,
        BASE,
        FREE,
        ON_N,
        ON_M,
        TWIN_A,
        TWIN_B,
        COPY_A,
        COPY_B,
        SIZED_A,
        SIZED_B,
    ]
    return Graph([N, M, P, Q], [*objects, NOTED_A, NOTED_B, SPOT_P, SPOT_Q])


def refused(helpers: types.ModuleType, ops: list[dict[str, Json]]) -> str:
    with pytest.raises(RuntimeError) as raised:
        helpers._check_batch(graph(), ops)
    message = str(raised.value)
    assert message.endswith('; nothing was applied'), message
    return message


def test_a_frame_is_matched_by_its_title(helpers: types.ModuleType) -> None:
    assert helpers._check_batch(graph(), [{'op': 'delete_frame', 'frame': 'Base'}]) == {0: (BASE, 1, 1)}


def test_a_comment_is_matched_by_its_text_and_on_narrows_it_to_its_nodes(helpers: types.ModuleType) -> None:
    ops: list[dict[str, Json]] = [
        {'op': 'edit_comment', 'comment': 'other', 'text': 'changed'},
        {'op': 'delete_comment', 'comment': 'note', 'on': '1'},
    ]
    assert helpers._check_batch(graph(), ops) == {0: (ON_M, 1, 1), 1: (ON_N, 1, 1)}


def test_at_narrows_a_name_to_the_object_listed_there(helpers: types.ModuleType) -> None:
    # at as describe_graph lists the corner: in the graph's coordinates, rounded; a node's comment at its node's centre
    # plus its offset
    ops: list[dict[str, Json]] = [
        {'op': 'edit_frame', 'frame': 'Wear', 'at': [100, -2001], 'title': 'A'},
        {'op': 'edit_frame', 'frame': 'Wear', 'at': [500, -2000], 'title': 'B'},
        {'op': 'delete_comment', 'comment': 'note', 'at': [-401, -1800]},
        {'op': 'delete_comment', 'comment': 'note', 'at': [252, 280]},
    ]
    assert helpers._check_batch(graph(), ops) == {
        0: (WEAR_A, 1, 1),
        1: (WEAR_B, 1, 1),
        2: (FREE, 1, 1),
        3: (ON_N, 1, 1),
    }


def test_names_are_matched_against_the_graph_as_the_call_found_it(helpers: types.ModuleType) -> None:
    # a later op finds by its old title the frame an earlier op retitles
    ops: list[dict[str, Json]] = [
        {'op': 'edit_frame', 'frame': 'Base', 'title': 'Renamed'},
        {'op': 'edit_frame', 'frame': 'Base', 'color': [1, 0, 0]},
    ]
    assert helpers._check_batch(graph(), ops) == {0: (BASE, 1, 1), 1: (BASE, 1, 1)}


def test_a_name_with_no_match_is_refused(helpers: types.ModuleType) -> None:
    said = refused(helpers, [{'op': 'add', 'definition': 'blur'}, {'op': 'delete_frame', 'frame': 'Walls'}])
    assert said.startswith('op 1 (delete_frame): no frame titled "Walls" in graph G as the call found it'), said
    said = refused(helpers, [{'op': 'edit_comment', 'comment': 'other', 'on': '1', 'text': 'x'}])
    assert said.startswith('op 0 (edit_comment): no comment "other" on node 1 in graph G as the call found it'), said


def test_a_frame_added_in_the_call_cant_be_named_in_it(helpers: types.ModuleType) -> None:
    said = refused(
        helpers, [{'op': 'add_frame', 'title': 'New', 'nodes': ['1']}, {'op': 'delete_frame', 'frame': 'New'}]
    )
    assert said.startswith('op 1 (delete_frame): no frame titled "New" in graph G as the call found it'), said


def test_an_ambiguous_name_is_refused_listing_each_match_where_it_is(helpers: types.ModuleType) -> None:
    said = refused(helpers, [{'op': 'edit_frame', 'frame': 'Wear', 'title': 'x'}])
    assert said == (
        'op 0 (edit_frame): 2 frames titled "Wear": at (100, -2001), at (500, -2000); give "at" to name one; nothing '
        'was applied'
    )
    said = refused(helpers, [{'op': 'delete_comment', 'comment': 'note'}])
    assert said == (
        'op 0 (delete_comment): 2 comments "note": at (-401, -1800), on node 1 at (252, 280); give "at" or "on" to name '
        'one; nothing was applied'
    )


def test_comments_at_one_spot_on_two_nodes_are_refused_naming_on(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-376: at can't tell them apart, on can
    said = refused(helpers, [{'op': 'delete_comment', 'comment': 'spot'}])
    assert said == (
        'op 0 (delete_comment): 2 comments "spot": on node 3 at (-48, 1380), on node 4 at (-48, 1380); give "on" to '
        'name one; nothing was applied'
    )


def test_one_of_identical_matches_is_taken_with_their_count(helpers: types.ModuleType) -> None:
    # alike in all that describe_graph lists, they can't be told apart, and either gives the same graph
    ops: list[dict[str, Json]] = [
        {'op': 'delete_comment', 'comment': 'copy'},
        {'op': 'edit_frame', 'frame': 'Twin', 'at': [0, 500], 'title': 'x'},
    ]
    assert helpers._check_batch(graph(), ops) == {0: (COPY_A, 1, 2), 1: (TWIN_A, 1, 2)}


def test_a_second_delete_of_identical_matches_takes_the_one_left(helpers: types.ModuleType) -> None:
    ops: list[dict[str, Json]] = [{'op': 'delete_comment', 'comment': 'copy'}] * 2
    assert helpers._check_batch(graph(), ops) == {0: (COPY_A, 1, 2), 1: (COPY_B, 2, 2)}


def test_each_op_naming_identical_copies_takes_one_no_earlier_op_took(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-374: an edit takes its copy too, so a later op of the call takes the other
    ops: list[dict[str, Json]] = [
        {'op': 'edit_comment', 'comment': 'copy', 'text': 'new'},
        {'op': 'delete_comment', 'comment': 'copy'},
        {'op': 'edit_frame', 'frame': 'Twin', 'title': 'a'},
        {'op': 'edit_frame', 'frame': 'Twin', 'color': [1, 0, 0]},
    ]
    assert helpers._check_batch(graph(), ops) == {
        0: (COPY_A, 1, 2),
        1: (COPY_B, 2, 2),
        2: (TWIN_A, 1, 2),
        3: (TWIN_B, 2, 2),
    }


def test_an_op_naming_identical_copies_all_taken_is_refused(helpers: types.ModuleType) -> None:
    ops: list[dict[str, Json]] = [
        {'op': 'edit_comment', 'comment': 'copy', 'text': 'a'},
        {'op': 'edit_comment', 'comment': 'copy', 'text': 'b'},
        {'op': 'delete_comment', 'comment': 'copy'},
    ]
    assert refused(helpers, ops) == (
        'op 2 (delete_comment): all 2 copies of comment "copy" at (0, 700) are taken by earlier ops of the call: ops 0, '
        '1; nothing was applied'
    )


def test_an_ops_line_numbers_its_copy_in_the_order_describe_graph_lists_them(helpers: types.ModuleType) -> None:
    # the user, 2026-12-11: "keep different copies and number the copy"
    assert helpers._named(COPY_B, 2, 2) == 'comment "copy" at (0, 700), copy 2 of 2 identical comments'
    assert helpers._named(TWIN_A, 1, 2) == 'frame "Twin" at (0, 500), copy 1 of 2 identical frames'
    assert helpers._named(BASE) == 'frame "Base" at (0, 0)'


def test_matches_alike_but_in_their_size_are_refused_saying_so(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-376: at can't tell them apart, so no hint names it
    said = refused(helpers, [{'op': 'delete_frame', 'frame': 'Sized'}])
    assert said == (
        'op 0 (delete_frame): 2 frames titled "Sized": at (0, 900), at (0, 900); they share one position and differ in '
        'their size, which no op field tells apart; nothing was applied'
    )


def test_frames_alike_but_in_their_description_are_refused(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-375: describe_graph doesn't list a description, but it tells them apart
    said = refused(helpers, [{'op': 'edit_frame', 'frame': 'Noted', 'title': 'x'}])
    assert said == (
        'op 0 (edit_frame): 2 frames titled "Noted": at (0, 1100), at (0, 1100); they share one position and differ in '
        'their description, which no op field tells apart; nothing was applied'
    )


def test_at_is_rounded_as_the_listing_rounds_it(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-378: WEAR_A is listed at (100, -2001), its corner at (100.4, -2000.6)
    assert helpers._check_batch(graph(), [{'op': 'delete_frame', 'frame': 'Wear', 'at': [100.4, -2000.6]}]) == {
        0: (WEAR_A, 1, 1)
    }


def test_on_given_as_a_number_names_that_node(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-377: JSON can send a node id as a number, as the other node fields take it
    assert helpers._check_batch(graph(), [{'op': 'delete_comment', 'comment': 'note', 'on': 1}]) == {0: (ON_N, 1, 1)}


def test_at_matching_none_of_the_names_matches_is_refused_listing_them(helpers: types.ModuleType) -> None:
    said = refused(helpers, [{'op': 'delete_frame', 'frame': 'Wear', 'at': [101, -2001]}])
    assert said == (
        'op 0 (delete_frame): no frame titled "Wear" at (101, -2001) in graph G as the call found it; frames titled '
        '"Wear": at (100, -2001), at (500, -2000); nothing was applied'
    )


def test_an_object_an_earlier_op_deletes_is_refused(helpers: types.ModuleType) -> None:
    said = refused(
        helpers, [{'op': 'delete_frame', 'frame': 'Base'}, {'op': 'edit_frame', 'frame': 'Base', 'title': 'x'}]
    )
    assert said.startswith('op 1 (edit_frame): frame "Base" at (0, 0) was deleted by op 0'), said
    said = refused(helpers, [{'op': 'delete', 'node': '2'}, {'op': 'edit_comment', 'comment': 'other', 'text': 'x'}])
    assert said.startswith(
        'op 1 (edit_comment): comment "other" on node 2 at (-48, 80) went with its node, deleted by op 0'
    )


MISSING: list[tuple[dict[str, Json], str]] = [
    ({'op': 'add_frame', 'nodes': ['1']}, 'needs "title"'),
    ({'op': 'add_frame', 'title': 't'}, 'needs "nodes", or both "position" and "size"'),
    ({'op': 'add_frame', 'title': 't', 'position': [0, 0]}, 'needs "nodes", or both "position" and "size"'),
    ({'op': 'edit_frame', 'title': 't'}, 'needs "frame"'),
    ({'op': 'edit_frame', 'frame': 'Base'}, 'changes nothing: give title, nodes, position, size, color or description'),
    ({'op': 'edit_frame', 'frame': 'Base', 'at': [0, 0]}, 'changes nothing'),
    ({'op': 'delete_frame', 'at': [0, 0]}, 'needs "frame"'),
    ({'op': 'add_comment', 'on': '1'}, 'needs "text"'),
    ({'op': 'add_comment', 'text': 't'}, 'a free comment needs "position"'),
    ({'op': 'edit_comment', 'comment': 'other'}, 'changes nothing: give text or position'),
    ({'op': 'delete_comment', 'on': '1'}, 'needs "comment"'),
]


@pytest.mark.parametrize(('op', 'said'), MISSING, ids=[str(i) for i in range(len(MISSING))])
def test_a_missing_field_or_an_edit_of_nothing_is_refused(
    helpers: types.ModuleType, op: dict[str, Json], said: str
) -> None:
    message = refused(helpers, [op])
    assert message.startswith('op 0 (%s): %s' % (op['op'], said)), message


BAD: list[tuple[dict[str, Json], str]] = [
    ({'op': 'add_frame', 'title': 5, 'nodes': ['1']}, 'title must be text, not 5'),
    ({'op': 'add_frame', 'title': 't', 'nodes': ['1'], 'description': ['d']}, "description must be text, not ['d']"),
    ({'op': 'edit_frame', 'frame': 'Base', 'title': None}, 'changes nothing'),
    ({'op': 'edit_frame', 'frame': 7, 'title': 'x'}, 'frame must be text, not 7'),
    ({'op': 'add_comment', 'text': 3, 'position': [0, 0]}, 'text must be text, not 3'),
    ({'op': 'edit_comment', 'comment': 'other', 'text': False}, 'text must be text, not False'),
    ({'op': 'add_frame', 'title': 't', 'nodes': ['1'], 'color': [1, 0]}, 'color must be [r, g, b(, a)]'),
    ({'op': 'add_frame', 'title': 't', 'nodes': ['1'], 'color': [1, 0, 0, 1, 1]}, 'color must be [r, g, b(, a)]'),
    ({'op': 'edit_frame', 'frame': 'Base', 'color': [1, True, 0]}, 'color must be [r, g, b(, a)]'),
    ({'op': 'edit_frame', 'frame': 'Base', 'color': 'red'}, 'color must be [r, g, b(, a)]'),
    ({'op': 'add_frame', 'title': 't', 'position': [0, 0], 'size': [100]}, 'size must be [x, y]'),
    ({'op': 'add_frame', 'title': 't', 'position': [0, 0], 'size': [0, -50]}, 'size must be at least 1, not [0, -50]'),
    ({'op': 'edit_frame', 'frame': 'Base', 'size': [10, 0]}, 'size must be at least 1, not [10, 0]'),
    # Designer keeps whole units of a size, so 0.5 would be 0 (REVIEW.md HLP-383)
    ({'op': 'edit_frame', 'frame': 'Base', 'size': [0.5, 100]}, 'size must be at least 1, not [0.5, 100]'),
    ({'op': 'add_frame', 'title': 't', 'position': [0, 'a'], 'size': [1, 1]}, 'position must be [x, y]'),
    ({'op': 'edit_comment', 'comment': 'other', 'position': 5}, 'position must be [x, y]'),
    ({'op': 'delete_frame', 'frame': 'Base', 'at': [0]}, 'at must be [x, y]'),
    ({'op': 'add_frame', 'title': 't', 'nodes': '1'}, "nodes must be a list of nodes, not '1'"),
    ({'op': 'add_frame', 'title': 't', 'nodes': []}, 'nodes must be a list of nodes, not []'),
    ({'op': 'edit_frame', 'frame': 'Base', 'nodes': ['1', '9']}, "node '9' not found in graph G"),
    ({'op': 'add_comment', 'text': 't', 'on': '9'}, "node '9' not found in graph G"),
    ({'op': 'delete_comment', 'comment': 'note', 'on': '9'}, "node '9' not found in graph G"),
]


@pytest.mark.parametrize(('op', 'said'), BAD, ids=[str(i) for i in range(len(BAD))])
def test_a_bad_value_is_refused(helpers: types.ModuleType, op: dict[str, Json], said: str) -> None:
    message = refused(helpers, [op])
    assert message.startswith('op 0 (%s): %s' % (op['op'], said)), message


def test_nodes_and_on_take_the_refs_of_nodes_added_earlier_but_not_a_node_deleted(helpers: types.ModuleType) -> None:
    ops: list[dict[str, Json]] = [
        {'op': 'add', 'definition': 'blur', 'ref': 'b'},
        {'op': 'add_frame', 'title': 't', 'nodes': ['b', '1']},
        {'op': 'add_comment', 'text': 't', 'on': 'b'},
    ]
    assert helpers._check_batch(graph(), ops) == {}
    said = refused(helpers, [{'op': 'delete', 'node': '1'}, {'op': 'add_frame', 'title': 't', 'nodes': ['2', '1']}])
    assert said.startswith("op 1 (add_frame): node '1' was deleted by op 0"), said


DOCUMENTED: list[dict[str, Json]] = [
    {
        'op': 'add_frame',
        'title': 't',
        'nodes': ['1'],
        'position': [0, 0],
        'size': [10, 10],
        'color': [0.1, 0.2, 0.3, 0.5],
        'description': 'd',
    },
    {
        'op': 'edit_frame',
        'frame': 'Wear',
        'at': [500, -2000],
        'title': 't',
        'nodes': ['1'],
        'position': [0, 0],
        'size': [10, 10],
        'color': [0.1, 0.2, 0.3],
        'description': 'd',
    },
    {'op': 'delete_frame', 'frame': 'Base', 'at': [0, 0]},
    {'op': 'add_comment', 'text': 't', 'on': '1', 'position': [0, 0]},
    {'op': 'add_comment', 'text': 't', 'position': [0, 0]},
    {'op': 'edit_comment', 'comment': 'note', 'on': '1', 'at': [252, 280], 'text': 't', 'position': [0, 0]},
    {'op': 'delete_comment', 'comment': 'note', 'on': '1', 'at': [252, 280]},
]


@pytest.mark.parametrize('op', DOCUMENTED, ids=[str(i) for i in range(len(DOCUMENTED))])
def test_every_documented_field_passes(helpers: types.ModuleType, op: dict[str, Json]) -> None:
    helpers._check_batch(graph(), [op])


# a fit around nodes counts, comments, whether the bodies were measured, how many comments were taken as their corners,
# position, size, and how the line ends
FITTED: list[tuple[int, int, bool, int, list[float] | None, list[float] | None, str]] = [
    (2, 0, True, 0, None, None, ', its position and size fitted around 2 node(s)'),
    (
        2,
        0,
        False,
        0,
        None,
        None,
        ", its position and size fitted around 2 node(s), each taken as a 96-unit square: the graph isn't in the "
        'editor, so a taller node may reach past the frame',
    ),
    (1, 0, True, 0, [0, 0], None, ', its size fitted around 1 node(s) and its position as given'),
    (1, 0, True, 0, None, [5, 5], ', its position fitted around 1 node(s) and its size as given'),
    (1, 0, False, 0, [0, 0], [5, 5], ', its position and size as given, not fitted around its 1 node(s)'),
    # REVIEW.md HLP-387: the fit takes the nodes' comments in, and the line says how many
    (2, 1, True, 0, None, None, ', its position and size fitted around 2 node(s) and their 1 comment(s)'),
    (
        2,
        3,
        False,
        3,
        None,
        None,
        ', its position and size fitted around 2 node(s) and their 3 comment(s), each node taken as a 96-unit square '
        "and each comment as its top-left corner: the graph isn't in the editor, so a taller node or a comment's text "
        'may reach past the frame',
    ),
    (
        1,
        1,
        True,
        0,
        [0, 0],
        None,
        ', its size fitted around 1 node(s) and their 1 comment(s) and its position as given',
    ),
    (1, 1, True, 1, [0, 0], [5, 5], ', its position and size as given, not fitted around its 1 node(s)'),
    # REVIEW.md HLP-388, HLP-389: the bodies measured, and the comments the graph view doesn't draw taken as their
    # corners, whatever the reason: all of them behind the Home screen, or one whose item wasn't found
    (
        1,
        2,
        True,
        2,
        None,
        None,
        ', its position and size fitted around 1 node(s) and their 2 comment(s), 2 of the comments taken as their '
        "top-left corner(s), as the graph view doesn't draw them, so a comment's text may reach past the frame",
    ),
    (
        1,
        2,
        True,
        1,
        [0, 0],
        None,
        ', its size fitted around 1 node(s) and their 2 comment(s) and its position as given, 1 of the comments taken '
        "as their top-left corner(s), as the graph view doesn't draw them, so a comment's text may reach past the frame",
    ),
]


@pytest.mark.parametrize(
    ('count', 'comments', 'measured', 'undrawn', 'position', 'size', 'said'),
    FITTED,
    ids=[str(i) for i in range(len(FITTED))],
)
def test_a_frames_line_says_what_its_nodes_set(
    helpers: types.ModuleType,
    count: int,
    comments: int,
    measured: bool,
    undrawn: int,
    position: list[float] | None,
    size: list[float] | None,
    said: str,
) -> None:
    # REVIEW.md HLP-379, HLP-382: around its nodes only what position and size leave, as each node's body was known
    assert helpers._fitted(count, measured, position, size, comments, undrawn) == said


def test_a_frames_fit_takes_the_corners_of_its_nodes_comments_out_of_the_editor(
    helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    # REVIEW.md HLP-387: out of the editor nothing gives a comment's size, so a box of one unit at its top-left corner
    # counts (HLP-390). ON_N's is at (252, 280), 32 below N's 96-unit body, (252, 152) to (348, 248); ON_M, another
    # node's, is left out
    monkeypatch.setitem(vars(helpers), '_graph_view_id', lambda g: None)
    assert helpers._fit(graph(), ['1']) == ((212.0, 82.0, 176.0, 239.0), False, 1, 1)
    assert helpers._fit(graph(), ['3']) == ((-88.0, 1182.0, 176.0, 239.0), False, 1, 1)


def in_the_editor(
    helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch, drawn: list[tuple[float, float, float, float]] | None
) -> None:
    """The graph in the editor: a view id, the bodies 96-unit squares from getGraphNodeBBox, and the boxes of the
    frames and comments `drawn` in the visible graph view, None when no graph view is visible (_drawn_objects)."""

    def box(view: int, node: Node) -> SimpleNamespace:
        return SimpleNamespace(x=node.x - 48, y=node.y - 48, z=96, w=96)

    monkeypatch.setitem(vars(helpers), '_graph_view_id', lambda g: 7)
    monkeypatch.setitem(vars(helpers), '_ui_mgr', lambda: SimpleNamespace(getGraphNodeBBox=box))
    monkeypatch.setitem(vars(helpers), '_drawn_objects', lambda: drawn)


# ON_N's box as the graph view draws it, at its corner (252, 280), ending at y 320; and another, at another corner
ON_N_DRAWN, ELSEWHERE = (252.0, 280.0, 330.0, 320.0), (1000.0, 1000.0, 1100.0, 1040.0)


def test_a_frames_fit_takes_its_nodes_comments_as_the_graph_view_draws_them(
    helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    # REVIEW.md HLP-387: a box at another corner is left out
    in_the_editor(helpers, monkeypatch, [ON_N_DRAWN, ELSEWHERE])
    assert helpers._fit(graph(), ['1']) == ((212.0, 82.0, 176.0, 278.0), True, 1, 0)


@pytest.mark.parametrize('drawn', [None, [ELSEWHERE]], ids=['no graph view visible', 'its item not in the view'])
def test_a_frames_fit_counts_a_comment_the_graph_view_doesnt_draw_as_its_corner(
    helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch, drawn: list[tuple[float, float, float, float]] | None
) -> None:
    # REVIEW.md HLP-388, HLP-389: behind the Home screen the graph keeps its view id, which reads the bodies, while no
    # graph view is visible to read the comments from; a visible view can lack a comment's item too. Either way the
    # comment is counted as taken as its corner
    in_the_editor(helpers, monkeypatch, drawn)
    assert helpers._fit(graph(), ['1']) == ((212.0, 82.0, 176.0, 239.0), True, 1, 1)


@pytest.mark.parametrize(
    ('drawn', 'said'),
    [
        ([ON_N_DRAWN], (252.0, 152.0, 96.0, 168.0, '1 node(s) and their 1 comment(s)')),
        (
            [ELSEWHERE],
            (
                252.0,
                152.0,
                96.0,
                129.0,
                '1 node(s) and their 1 comment(s), 1 of the comments taken as their top-left corner(s), as the graph '
                "view doesn't draw them",
            ),
        ),
    ],
    ids=['drawn', 'its item not in the view'],
)
def test_open_graphs_fit_of_nodes_says_when_it_took_a_comment_as_its_corner(
    helpers: types.ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    drawn: list[tuple[float, float, float, float]],
    said: tuple[float, float, float, float, str],
) -> None:
    # REVIEW.md HLP-389: open_graph's line counts the comments the graph view doesn't draw, as a frame's does
    monkeypatch.setitem(vars(helpers), '_drawn_objects', lambda: drawn)
    assert helpers._fit_area(graph(), ['1']) == said


def test_open_graph_of_comments_alone_with_the_graph_panel_hidden_says_the_view_isnt_visible(
    helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    # REVIEW.md HLP-390: a comment taken as its corner is a box of one unit, so the fit's area isn't empty and the fit
    # names the view it can't find, not a rect the call never gave
    g = Graph([], [Comment('alone', (10, 20))])
    monkeypatch.setitem(vars(helpers), '_drawn_objects', lambda: None)  # the Graph panel hidden
    monkeypatch.setitem(vars(helpers), '_current_graph', lambda: g)
    monkeypatch.setitem(vars(helpers), '_same_graph', lambda a, b: True)
    monkeypatch.setitem(vars(helpers), '_graph_view', lambda mw: None)
    area = helpers._whole_graph_rect(g)
    with pytest.raises(RuntimeError, match=r'^the graph view is not visible in Designer$'):
        helpers._fit_view_to(g, rect=area[:4], what=area[4])
    assert area == (
        10.0,
        20.0,
        1.0,
        1.0,
        'the whole graph (0 node(s), 0 frame(s), 1 comment(s), 1 of the comments taken as their top-left corner(s), '
        "as the graph view doesn't draw them)",
    )
