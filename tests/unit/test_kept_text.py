"""The comments of a function's own graph, faked: the text it was built from, kept as one (designer_helpers/kept_text.py;
ROADMAP item 154), and the user's on the nodes a build replaces (layout._free_comments). What Designer does with them:
the functions category of the live self-test."""

import sys
import types

import pytest
from describe_fakes import Comment, Node


class _Frame:
    """Stands for a graph object that is no comment."""


class _Comment(Comment):
    """Stands for SDGraphObjectComment: sNew adds one to the graph, as Designer does."""

    def __init__(self, text: str, position: tuple[float, float] = (0, 0), node: Node | None = None) -> None:
        super().__init__(text, position, node)

    @staticmethod
    def sNew(graph: '_FunctionGraph') -> '_Comment':
        graph.objects.append(made := _Comment(''))
        return made

    def setDescription(self, text: str) -> None:
        self.text = text

    def setPosition(self, position: tuple[float, float]) -> None:
        self.position = position


class _FunctionGraph:
    """Stands for a function's graph holding `objects`."""

    def __init__(self, *objects: _Frame | _Comment) -> None:
        self.objects = list(objects)

    def getGraphObjects(self) -> list[_Frame | _Comment]:
        return list(self.objects)

    def deleteGraphObject(self, o: _Frame | _Comment) -> None:
        self.objects.remove(o)


@pytest.fixture
def keeping(faked_helpers: types.ModuleType) -> types.ModuleType:
    """The helpers, sd's comment class and float2 faked."""
    vars(sys.modules['sd.api.sdgraphobjectcomment']).update(SDGraphObjectComment=_Comment)
    vars(faked_helpers)['SDGraphObjectComment'] = _Comment
    vars(sys.modules['sd.api.sdbasetypes']).update(float2=lambda x, y: (x, y))
    return faked_helpers


TEXT = "# <b>two</b> marks\n\ntotal = 0.0\nfor i in range(2):\n    total = total + f * i  # 'each'\ntotal\n"


def test_a_text_is_kept_whole_in_one_comment_below_the_nodes(keeping: types.ModuleType) -> None:
    fg = _FunctionGraph()
    keeping._keep_text(fg, TEXT, 300.0)
    [comment] = fg.objects
    assert isinstance(comment, _Comment)
    # a line for the person who opens the function, then the text as given
    line, given = comment.text.split('\n', 1)
    assert 'substance-designer-mcp' in line and given == TEXT
    assert comment.position == (-48.0, 300.0)  # its left edge on the nodes' own
    assert keeping._kept_text(fg) == TEXT


def test_keeping_a_text_replaces_the_one_kept_and_leaves_the_users_objects(keeping: types.ModuleType) -> None:
    frame, own = _Frame(), _Comment('my note\non two lines')
    fg = _FunctionGraph(frame, own)
    assert keeping._kept_text(fg) is None
    keeping._keep_text(fg, 'f + 1', 300.0)
    fg.objects.append(_Comment(keeping._BUILT_FROM + '\nf + 1'))  # a copy made by hand: replaced too
    keeping._keep_text(fg, TEXT, 300.0)
    assert fg.objects[:2] == [frame, own] and own.text == 'my note\non two lines'
    assert len(fg.objects) == 3 and keeping._kept_text(fg) == TEXT


def test_the_comments_on_the_nodes_a_build_replaces_are_made_again_as_free_ones(keeping: types.ModuleType) -> None:
    # deleting a node deletes its comments (REVIEW.md HLP-413)
    old, other = Node('1', x=150, y=100), Node('2', x=300)
    free, on_other = _Comment('mine', (5, 6)), _Comment('on another', (1, 2), other)
    fg = _FunctionGraph(_Frame(), free, _Comment('why\n0.3', (60, -40), old), on_other)
    assert keeping._free_comments(fg, [old]) == 1
    made = fg.objects[4:]  # the one on the node goes with it
    assert [(o.text, o.position, o.node) for o in made if isinstance(o, _Comment)] == [('why\n0.3', (210, 60), None)]
    assert (free.position, on_other.node) == ((5, 6), other)


def test_the_comments_made_by_hand_in_a_function_are_counted_without_the_text_kept(keeping: types.ModuleType) -> None:
    # set_fx_map says how many go with the functions it deletes (REVIEW.md HLP-418)
    fg = _FunctionGraph(_Frame(), _Comment('mine'), _Comment('on a node', node=Node('1')))
    assert keeping._made_by_hand(fg) == 2
    keeping._keep_text(fg, TEXT, 300.0)
    assert keeping._made_by_hand(fg) == 2


def test_a_comment_starting_with_the_line_alone_is_the_users(keeping: types.ModuleType) -> None:
    # the line is followed by the text on a line of its own: a comment that only quotes it isn't ours
    fg = _FunctionGraph(_Comment(keeping._BUILT_FROM + ' A note of mine'))
    keeping._keep_text(fg, TEXT, 300.0)
    assert len(fg.objects) == 2 and keeping._kept_text(fg) == TEXT


def test_a_copys_constants_are_declared_above_the_text_it_keeps(keeping: types.ModuleType) -> None:
    own = _Comment('my note\nk')
    fg = _FunctionGraph(own)
    keeping._keep_text(fg, TEXT, 300.0)
    keeping._declare_above(fg, ['k: const = float(0.5)', '#x: const = float2(1, 0)'])
    assert keeping._kept_text(fg) == 'k: const = float(0.5)\n#x: const = float2(1, 0)\n' + TEXT
    assert len(fg.objects) == 2 and own.text == 'my note\nk'


def test_constants_are_declared_nowhere_in_a_function_with_no_text_kept(keeping: types.ModuleType) -> None:
    fg = _FunctionGraph(own := _Comment('my note\nk'))
    keeping._declare_above(fg, ['k: const = float(0.5)'])
    assert fg.objects == [own] and own.text == 'my note\nk'
