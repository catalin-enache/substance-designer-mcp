"""The text a function was built from, kept in the function's own graph (ROADMAP item 154): one comment, its first line
_BUILT_FROM, then the expression set_function or set_fx_map was given, whole. A function's nodes don't hold it all: its
names, comments, line breaks, loops and lists are nowhere in them.

- _built_beside (functions.py) keeps it, within the call's undo step, in place of the one kept before.
- _declare_above adds the lines that declare a copy's constants (copied_constants.py).
- _nodes_read (function_nodes.py) reads it. The server shows it when it compiles to the nodes that are there, and,
  under a line that says so, when the compiler refuses it or a call among the nodes was lost (function_shown.py). One
  that compiles to other nodes, as after a change by hand, isn't shown.

The comment is the only place Designer gives: getMetadataDict() is None on a function's graph. Whoever opens the
function sees it below the nodes. It is saved in the .sbs. A copy of the graph takes it along, and a cooked .sbsar
doesn't hold it (probes, not checks). A comment that doesn't start with _BUILT_FROM on a line of its own is the user's.
It stays, and one on a node that a build replaces is made a free one (layout._free_comments; REVIEW.md HLP-413).

No length is refused, as a text cut short could not be set back. A long one only slows the editor when a person opens
the function: 1 s at 10,000 characters, 6 s at 100,000 (a probe, not a check)."""

from .core import SDGraph, SDGraphObjectComment, Sequence
from .layout import _NODE_SIZE

# the comment's first line, for the person who opens the function, and by which these tools know the comment as theirs
_BUILT_FROM = "substance-designer-mcp built these nodes from the text below. Designer doesn't use it."


def _text_comments(fg: SDGraph) -> list[SDGraphObjectComment]:
    """The comments of the function's graph `fg` that keep a text: one, or none, unless a person copied it."""
    return [
        o
        for o in fg.getGraphObjects()
        if isinstance(o, SDGraphObjectComment) and o.getDescription().startswith(_BUILT_FROM + '\n')
    ]


def _made_by_hand(fg: SDGraph) -> int:
    """How many comments the function's graph `fg` holds beside the text kept: free ones and its nodes'."""
    comments = [o for o in fg.getGraphObjects() if isinstance(o, SDGraphObjectComment)]
    return len(comments) - len(_text_comments(fg))


def _kept_text(fg: SDGraph) -> str | None:
    """The text kept in the function's graph `fg`, None for none."""
    kept = _text_comments(fg)
    return kept[0].getDescription().removeprefix(_BUILT_FROM + '\n') if kept else None


def _keep_text(fg: SDGraph, text: str, top: float) -> None:
    """Keeps `text` in the function's graph `fg` in place of the one kept before: its top at `top`, below the nodes, its
    left edge on the first column's."""
    from sd.api.sdbasetypes import float2

    for old in _text_comments(fg):
        fg.deleteGraphObject(old)
    comment = SDGraphObjectComment.sNew(fg)
    comment.setDescription('%s\n%s' % (_BUILT_FROM, text))
    comment.setPosition(float2(-_NODE_SIZE / 2, top))


def _declare_above(fg: SDGraph, lines: Sequence[str]) -> None:
    """Puts `lines` above the text kept in the function's graph `fg`, if it keeps one."""
    for comment in _text_comments(fg):
        first, _, text = comment.getDescription().partition('\n')
        comment.setDescription('\n'.join([first, *lines, text]))
