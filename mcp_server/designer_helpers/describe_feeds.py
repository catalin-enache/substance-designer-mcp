"""What the nodes of a listing feed outside it (_feeds_outside), at the end of describe_graph's line of each: a listing
of some nodes shows what feeds each, never where its result goes. Two fresh Claudes read the wood planks' frame of a trim
sheet alone, and told the user that the planks were only height, though a node of that frame feeds the base colour
(2026-12-27).

A listing of the whole graph has no such text, as each node's inputs are in it, and reads no output."""

from .core import (
    Collection,
    SDNode,
    SDSBSCompGraph,
    _annotation_text,
    _fed,
    _xy,
    node_kind,
)
from .layout import _frame_rects, _inside, _Rect

FEEDS_SHOWN = 4  # the most nodes fed that a listing names for one node; node_ids names every one


def _titled_frames(g: SDSBSCompGraph) -> list[tuple[str, _Rect]]:
    """The frames of `g` with a title (_frame_rects), the smallest first: the first holding a node says best where it
    is."""
    return sorted((f for f in _frame_rects(g) if f[0]), key=lambda f: f[1][2] * f[1][3])


def _feeds_outside(
    n: SDNode, listed: Collection[str], frames: list[tuple[str, _Rect]], shared: Collection[str], every: bool
) -> str:
    """'  feeds outside: 1590417 blend (frame 'Base colour'), 1590500 output 'height', ... 2 more': the nodes `n` feeds
    whose ids aren't in `listed`, each once, with its kind (node_kind, given `shared`), an output's identifier, and the
    frame of `frames` (_titled_frames) holding it. '' for none.

    - A Dot outside is followed to what it feeds, as the user follows a portal, which is two Dots or a link's display.
    - Unless `every`, FEEDS_SHOWN at most, one of each frame before a second of any, so that no frame it feeds hides
      behind another."""
    seen = set(listed)
    held: dict[str, int] = {}  # how many are in each frame so far
    ranked = []
    waiting = _fed(n)
    for other in waiting:  # waiting grows as a Dot is met: it is the walk's queue
        if other.getIdentifier() in seen:
            continue
        seen.add(other.getIdentifier())
        kind = node_kind(other, shared)
        if kind == 'passthrough':
            waiting += _fed(other)
            continue
        text = '%s %s' % (other.getIdentifier(), kind)
        if kind == 'output':
            text += ' %r' % (_annotation_text(other, 'identifier') or '')
        centre = _xy(other.getPosition())
        frame = next((title for title, rect in frames if _inside(centre, rect)), '')
        held[frame] = held.get(frame, 0) + 1
        ranked.append((held[frame], text + (' (frame %r)' % frame if frame else '')))
    shown = [text for _, text in sorted(ranked, key=lambda r: r[0])]
    if len(shown) > FEEDS_SHOWN and not every:
        shown[FEEDS_SHOWN:] = ['... %d more' % (len(shown) - FEEDS_SHOWN)]
    return '  feeds outside: ' + ', '.join(shown) if shown else ''
