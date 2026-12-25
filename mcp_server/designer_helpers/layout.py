"""Readable graphs: arrange_graph, apply_edits' frame and comment ops (the batch calls them, batch.py), and
describe_graph's lines of frames and comments."""

from .batch import Noun
from .core import (
    Json,
    QtWidgets,
    SDGraph,
    SDGraphObject,
    SDNode,
    SDSBSCompGraph,
    Sequence,
    TypedDict,
    _definition_id,
    _feeding,
    _finite,
    _graph_name,
    _graph_to_edit,
    _graph_view_id,
    _main_window,
    _nodes,
    _position,
    _ui_mgr,
    _xy,
    cast,
    json,
)
from .edits import _graph_node, _node
from .screenshots import _graph_view

_NODE_SIZE = 96.0  # graph-view size of a node; positions are node centres
# A node's comment's top, below the node's body: at or below the bottom of the node's scene item (the designer facts of
# a node's body, node_body_facts.py)
_BELOW_BODY = 32.0
# The colour add_frame gives a frame without one: the one Designer 16.0.7 gave a new frame. Designer 16.1.0 gives each
# new frame another, and a retry's frames then differ (the user, 2026-12-11, "Fixed default"; REVIEW.md HLP-386)
_FRAME_COLOR = (0.1, 0.55, 1.0, 0.25)
# The z of the graph view's scene items of frames and comments (select_items.py, of the editor_open_and_zoom checks)
_OBJECTS_Z = -100.0
_Box = tuple[float, float, float, float]  # left, top, right and bottom, in graph units
_Rect = tuple[float, float, float, float]  # a frame's rectangle in graph units: x, y of its top-left corner, w, h


def _bounds(boxes: Sequence[_Box]) -> _Box:
    """The box around `boxes`, one box at least."""
    return min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)


def _body(node: SDNode, view: int | None) -> _Box:
    """A node's body, its left, top, right and bottom in graph units: as getGraphNodeBBox gives it in the graph view
    `view`, or, with none, a 96-unit square around its centre. A body can be taller than 96 units, as a Pixel
    Processor's fed four images is (the designer facts of a node's body, node_body_facts.py)."""
    if view is None:
        (x, y), half = _xy(node.getPosition()), _NODE_SIZE / 2
        return x - half, y - half, x + half, y + half
    box = _ui_mgr().getGraphNodeBBox(view, node)
    return box.x, box.y, box.x + box.z, box.y + box.w


def _nodes_bbox(g: SDGraph, node_ids: Sequence[str], view: int | None = None) -> tuple[list[SDNode], _Box]:
    """The nodes (never the graph itself, which _target allows for parameters) and the bounding box (left, top, right,
    bottom) of their bodies (_body, from the graph view `view` if given) in graph units, in a compositing or a function
    graph."""
    nodes: list[SDNode] = [_graph_node(g, i) for i in node_ids]
    if not nodes:
        raise RuntimeError('no node ids given')
    return nodes, _bounds([_body(n, view) for n in nodes])


def _links(g: SDSBSCompGraph, nodes: list[SDNode]) -> set[tuple[str, str]]:
    """(upstream_id, downstream_id) pairs between the given nodes."""
    ids = {n.getIdentifier() for n in nodes}
    pairs = set()
    for n in nodes:
        for other in _feeding(n):
            if other.getIdentifier() in ids:
                pairs.add((other.getIdentifier(), n.getIdentifier()))
    return pairs


def arrange_graph(
    identifier: str | SDSBSCompGraph | None,
    node_ids: list[str] | None = None,
    spacing: Sequence[float] = (200.0, 150.0),
) -> None:
    """Layered left-to-right layout by data flow. Only positions change, never connections.
    With node_ids, only those nodes are arranged, starting at their current top-left corner."""
    from sd.api.sdbasetypes import float2

    g = _graph_to_edit(identifier)
    nodes = _nodes(g)
    if node_ids:
        # all found before anything moves, as apply_edits does (REVIEW.md HLP-47)
        wanted = {_node(g, i).getIdentifier() for i in node_ids}
        nodes = [n for n in nodes if n.getIdentifier() in wanted]
    if not nodes:
        raise RuntimeError('no nodes to arrange')
    by_id = {n.getIdentifier(): n for n in nodes}
    pairs = _links(g, nodes)
    preds = {i: [a for a, b in pairs if b == i] for i in by_id}
    succs = {i: [b for a, b in pairs if a == i] for i in by_id}
    # layer = longest path from a source (iterative, cycle-safe)
    layer = dict.fromkeys(by_id, 0)
    for _ in range(len(by_id)):
        changed = False
        for a, b in pairs:
            if layer[b] < layer[a] + 1:
                layer[b] = layer[a] + 1
                changed = True
        if not changed:
            break
    # outputs go to the last column
    last = max(layer.values())
    for i, n in by_id.items():
        if _definition_id(n) == 'sbs::compositing::output':
            layer[i] = last
    columns: dict[int, list[str]] = {}

    def y_then_x(i: str) -> tuple[float, float]:
        return _xy(by_id[i].getPosition())[::-1]

    for i in sorted(by_id, key=y_then_x):
        columns.setdefault(layer[i], []).append(i)
    # barycentre ordering to reduce crossings: a few sweeps in both directions
    order = {i: k for col in columns.values() for k, i in enumerate(col)}
    for sweep in range(4):
        keys = sorted(columns) if sweep % 2 == 0 else sorted(columns, reverse=True)
        for L in keys:
            neigh = preds if sweep % 2 == 0 else succs

            def bary(i: str) -> float:
                ns = neigh[i]  # noqa: B023 (bary is used by this iteration's sort only)
                return sum(order[j] for j in ns) / len(ns) if ns else order[i]

            columns[L].sort(key=bary)
            for k, i in enumerate(columns[L]):
                order[i] = k
    points = [_xy(n.getPosition()) for n in nodes]
    x0, y0 = min(x for x, _ in points), min(y for _, y in points)
    dx, dy = spacing
    tallest = max(len(c) for c in columns.values())
    for L, col in columns.items():
        top = y0 + (tallest - len(col)) * dy / 2.0  # centre each column vertically
        for k, i in enumerate(col):
            by_id[i].setPosition(float2(x0 + L * dx, top + k * dy))
    print(
        'arranged %d node(s) into %d column(s), %d link(s); spacing %dx%d'
        % (len(nodes), len(columns), len(pairs), dx, dy)
    )


def _fit(g: SDGraph, node_ids: Sequence[str]) -> tuple[_Rect, bool, int, int]:
    """The rectangle (x, y, w, h) of a frame around the nodes and their comments (_comment_boxes; REVIEW.md HLP-387):
    40 out from their bodies and the comments, and 30 more on top for the title bar. Then whether the bodies were
    measured: only the graph in the editor has a view to read them from (_body; REVIEW.md HLP-382). Then the count of
    those comments, and of those the graph view doesn't draw, taken as their corners (_comment_boxes; REVIEW.md
    HLP-389)."""
    view = _graph_view_id(g)
    margin = 40.0
    nodes, bodies = _nodes_bbox(g, node_ids, view)
    drawn = _drawn_objects() if view is not None else None
    (left, top, right, bottom), comments, undrawn = _with_comments(g, nodes, bodies, drawn)
    rect = left - margin, top - margin - 30.0, right - left + 2 * margin, bottom - top + 2 * margin + 30.0
    return rect, view is not None, comments, undrawn


def _around(nodes: int, comments: int) -> str:
    """What a fit took in, as its line says it: `<nodes> node(s)`, then ` and their <comments> comment(s)` if any."""
    return '%d node(s)' % nodes + (' and their %d comment(s)' % comments if comments else '')


def _undrawn(count: int) -> str:
    """How a fit's line counts the `count` comments it took as their top-left corners, as the graph view doesn't draw
    them, whatever the reason (_comment_boxes; REVIEW.md HLP-389). '' for none."""
    return (
        ", %d of the comments taken as their top-left corner(s), as the graph view doesn't draw them" % count
        if count
        else ''
    )


# How a frame op's line ends when the fit took each node as a 96-unit square (_fit; REVIEW.md HLP-382), and each of their
# comments as its top-left corner (HLP-387)
_SQUARES = ", each taken as a 96-unit square: the graph isn't in the editor, so a taller node may reach past the frame"
_SQUARES_AND_CORNERS = (
    ", each node taken as a 96-unit square and each comment as its top-left corner: the graph isn't in the editor, so a "
    "taller node or a comment's text may reach past the frame"
)
# ... and how it ends, after _undrawn, when it measured the bodies but took comments the graph view doesn't draw as their
# corners, whatever the reason: all of them behind Designer's Home screen, for one (REVIEW.md HLP-388, HLP-389)
_CORNERS = ", so a comment's text may reach past the frame"


def _fitted(
    count: int,
    measured: bool,
    position: Sequence[float] | None,
    size: Sequence[float] | None,
    comments: int,
    undrawn: int,
) -> str:
    """How a frame op's line ends when the op gave `count` nodes, which carry `comments` comments: what the fit around
    them set, what `position` and `size` set over it, and what it didn't measure (_fit): bodies not `measured`, each
    taken as a 96-unit square, and the `undrawn` comments, each taken as its top-left corner (REVIEW.md HLP-379,
    HLP-382, HLP-387, HLP-389)."""
    given = [field for field, value in (('position', position), ('size', size)) if value is not None]
    fitted = [field for field in ('position', 'size') if field not in given]
    if not fitted:
        return ', its position and size as given, not fitted around its %d node(s)' % count
    said = ', its %s fitted around %s' % (' and '.join(fitted), _around(count, comments))
    if given:
        said += ' and its %s as given' % given[0]
    if not measured:
        said += _SQUARES_AND_CORNERS if comments else _SQUARES
    elif undrawn:
        said += _undrawn(undrawn) + _CORNERS
    return said


def _rgba(value: Json | Sequence[float]) -> tuple[float, float, float, float]:
    """[r, g, b(, a)] as four numbers, alpha 1 when left out; refused before anything changes otherwise, as _position
    refuses a position."""
    if isinstance(value, (list, tuple)) and len(value) in (3, 4):
        items = cast(Sequence[object], value)
        if all(isinstance(v, (int, float)) and not isinstance(v, bool) and _finite(v) for v in items):
            r, g, b, *a = (float(cast(float, v)) for v in items)
            return r, g, b, a[0] if a else 1.0
    raise RuntimeError('color must be [r, g, b(, a)], 3 or 4 numbers, not %r' % (value,))


def _frame_rects(g: SDGraph) -> list[tuple[str, _Rect]]:
    """The frames of `g`, in its order: each one's title and rectangle."""
    from sd.api.sdgraphobjectframe import SDGraphObjectFrame

    frames = [o for o in g.getGraphObjects() if isinstance(o, SDGraphObjectFrame)]
    return [(f.getTitle(), (*_xy(f.getPosition()), *_xy(f.getSize()))) for f in frames]


def _inside(centre: tuple[float, float], rect: _Rect) -> bool:
    """Whether a node's centre lies in a frame's rectangle, edges included: the frame then holds the node (describe.py's
    docstring)."""
    (cx, cy), (x, y, w, h) = centre, rect
    return x <= cx <= x + w and y <= cy <= y + h


def _frame_area(g: SDGraph, title: str) -> tuple[float, float, float, float, str]:
    """The frame of `g` titled `title`: its rectangle (x, y, w, h) in graph units, then its own title. The title matches
    exactly, else in any case. None or several matching are refused, naming the graph's frames. open_graph(frame=) and
    describe_graph(frame=) find a frame so."""
    frames = _frame_rects(g)
    found = [f for f in frames if f[0] == title] or [f for f in frames if f[0].lower() == title.lower()]
    if len(found) != 1:
        raise RuntimeError(
            '%s frame titled %r; frames: %s'
            % ('more than one' if found else 'no', title, ', '.join(repr(t) for t, _ in frames) or 'none')
        )
    found_title, rect = found[0]
    return (*rect, found_title)


def _corner(o: SDGraphObject, node: SDNode | None) -> tuple[float, float]:
    """A frame's or comment's top-left corner in the graph's coordinates. `node` is a comment's node, None for a frame or
    a free comment: a node's comment holds its corner as an offset from the node's centre (GUIDE.md, Nodes and graphs),
    so the node's centre is added."""
    x, y = _xy(o.getPosition())
    if node is not None:
        nx, ny = _xy(node.getPosition())
        x, y = x + nx, y + ny
    return x, y


def _listed_at(o: SDGraphObject, node: SDNode | None) -> tuple[int, int]:
    """A frame's or comment's top-left corner as describe_graph lists it: _corner, rounded to whole graph units by
    round()."""
    x, y = _corner(o, node)
    return round(x), round(y)


def _offset(node: SDNode, xy: tuple[float, float]) -> tuple[float, float]:
    """A point of the graph as a node's comment holds its corner: its offset from the node's centre, the inverse of
    _corner's sum."""
    (x, y), (nx, ny) = xy, _xy(node.getPosition())
    return x - nx, y - ny


class _ShownFrame(TypedDict):
    """A frame's fields as describe_graph lists them (_shown_frame), and its description, which it doesn't list."""

    title: str
    position: str
    size: str
    color: str
    description: str


def _shown_frame(o: SDGraphObject) -> _ShownFrame:
    """A frame's fields as describe_graph lists them: its title as JSON writes it, its top-left corner (_listed_at), its
    size rounded to whole graph units, and its colour to 2 decimals (getColor reads 0.5 back as 0.500008). Then its
    description as JSON writes it."""
    from sd.api.sdgraphobjectframe import SDGraphObjectFrame

    frame = cast(SDGraphObjectFrame, o)  # a frame: object_lines and the frame ops pass only frames
    (w, h), c = _xy(frame.getSize()), frame.getColor()
    return {
        'title': json.dumps(frame.getTitle()),
        'position': '(%d, %d)' % _listed_at(frame, None),
        'size': '%dx%d' % (round(w), round(h)),
        'color': '(%s)' % ', '.join('%g' % round(v, 2) for v in (c.r, c.g, c.b, c.a)),
        'description': json.dumps(frame.getDescription()),
    }


def _node_of(o: SDGraphObject) -> SDNode | None:
    """A node's comment's node; None for a free comment or a frame."""
    from sd.api.sdgraphobjectcomment import SDGraphObjectComment

    return o.getParent() if isinstance(o, SDGraphObjectComment) else None


def _comments_on(g: SDGraph, nodes: Sequence[SDNode]) -> list[SDGraphObject]:
    """The comments of `g` that belong to one of `nodes`, in g's order."""
    ids = {n.getIdentifier() for n in nodes}
    return [o for o in g.getGraphObjects() if (node := _node_of(o)) is not None and node.getIdentifier() in ids]


def _free_comments(g: SDGraph, nodes: Sequence[SDNode]) -> int:
    """Makes each comment on one of `nodes` again as a free one, at the same place and with its text, all that a comment
    holds: deleting a node deletes the comments on it. Returns how many."""
    from sd.api.sdbasetypes import float2
    from sd.api.sdgraphobjectcomment import SDGraphObjectComment

    comments = _comments_on(g, nodes)
    for o in comments:
        free = SDGraphObjectComment.sNew(g)
        free.setDescription(o.getDescription())
        free.setPosition(float2(*_corner(o, _node_of(o))))
    return len(comments)


def _drawn_objects() -> list[_Box] | None:
    """The boxes of the frames' and comments' scene items in the editor's graph view: its selectable items at
    _OBJECTS_Z. None when no graph view is visible, as behind Designer's Home screen, though the graph keeps its view's
    id (REVIEW.md HLP-388)."""
    mw = _main_window()  # kept referenced while its view is read (GUIDE.md, Designer UI)
    shown = _graph_view(mw)
    if shown is None:
        return None
    selectable = QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
    items = [i for i in shown.scene().items() if i.zValue() == _OBJECTS_Z and i.flags() & selectable]
    return [(r.left(), r.top(), r.right(), r.bottom()) for r in (i.sceneBoundingRect() for i in items)]


def _comment_boxes(comments: Sequence[SDGraphObject], drawn: list[_Box] | None) -> tuple[list[_Box], int]:
    """Each comment's box (left, top, right, bottom), in the graph's coordinates, for a fit to take it in (REVIEW.md
    HLP-387), and how many of them the graph view doesn't draw. With `drawn`, the boxes the visible graph view draws
    (_drawn_objects), the box is the comment's scene item: the one whose top-left corner is the comment's. Designer
    draws it there at its text's size at once, and follows a change of its text at once (GUIDE.md, Nodes and graphs).
    A comment with no such box, whatever the reason, is taken as a box of one unit at its top-left corner, as nothing
    else gives its size, and counted (REVIEW.md HLP-389, HLP-390): out of the editor, with no graph view visible
    (`drawn` None), or with no item at its corner."""
    boxes: list[_Box] = []
    undrawn = 0
    for o in comments:
        x, y = _corner(o, _node_of(o))
        at = [b for b in drawn or [] if abs(b[0] - x) < 0.5 and abs(b[1] - y) < 0.5]
        boxes.append(_bounds(at) if at else (x, y, x + 1, y + 1))
        undrawn += not at
    return boxes, undrawn


def _with_comments(g: SDGraph, nodes: Sequence[SDNode], box: _Box, drawn: list[_Box] | None) -> tuple[_Box, int, int]:
    """`box`, around `nodes`, made to hold their comments too (_comments_on, _comment_boxes, from `drawn`), then their
    count, and how many of them the graph view doesn't draw."""
    comments = _comments_on(g, nodes)
    boxes, undrawn = _comment_boxes(comments, drawn)
    return _bounds([box, *boxes]), len(comments), undrawn


def _where(o: SDGraphObject) -> str:
    """Where describe_graph lists a frame or a comment: `at (x, y)`, or `on node <id> at (x, y)` for a node's comment."""
    node = _node_of(o)
    return '%sat (%d, %d)' % ('on node %s ' % node.getIdentifier() if node is not None else '', *_listed_at(o, node))


def _named(o: SDGraphObject, copy: int = 1, alike: int = 1) -> str:
    """A frame or a comment as an op's line or refusal names it: `frame "<title>" at (x, y)`, or `comment "<text>"`
    and where it is. Then `, copy <copy> of <alike> identical frames` when it is one of `alike` identical ones
    (match_object), `copy` numbering it in the order describe_graph lists them (the user, 2026-12-11)."""
    from sd.api.sdgraphobjectframe import SDGraphObjectFrame

    noun, name = ('frame', o.getTitle()) if isinstance(o, SDGraphObjectFrame) else ('comment', o.getDescription())
    one_of = ', copy %d of %d identical %ss' % (copy, alike, noun) if alike > 1 else ''
    return '%s %s %s%s' % (noun, json.dumps(name), _where(o), one_of)


def object_lines(objects: Sequence[SDGraphObject]) -> list[str]:
    """describe_graph's lines of `objects`: one per frame, then one per comment, each in their order; pins have none.

    - `frame "Wear" at (x, y) size WxH color (r, g, b, a)`, as _shown_frame gives the fields;
    - `comment on node <id> at (x, y): "<text>"`, or `comment at (x, y): "<text>"` for a free one.

    Positions are the top-left corners, as _listed_at gives them. A frame's title and a comment's text are written as
    JSON writes a string, every character past ASCII escaped, so that the line stays one and json.loads gives them back
    exactly (REVIEW.md HLP-373: Python's repr writes escapes JSON doesn't read). describe_graph's header keeps repr for
    the titles."""
    from sd.api.sdgraphobjectcomment import SDGraphObjectComment
    from sd.api.sdgraphobjectframe import SDGraphObjectFrame

    frames, comments = [], []
    for o in objects:
        if isinstance(o, SDGraphObjectFrame):
            frames.append('frame %(title)s at %(position)s size %(size)s color %(color)s' % _shown_frame(o))
        elif isinstance(o, SDGraphObjectComment):
            comments.append('comment %s: %s' % (_where(o), json.dumps(o.getDescription())))
    return frames + comments


def _traits(o: SDGraphObject) -> dict[str, str]:
    """What tells a frame or a comment from another of its name: its position as describe_graph lists it, and a
    frame's size, colour and description, or a comment's node."""
    from sd.api.sdgraphobjectframe import SDGraphObjectFrame

    if isinstance(o, SDGraphObjectFrame):
        f = _shown_frame(o)
        return {'position': f['position'], 'size': f['size'], 'color': f['color'], 'description': f['description']}
    node = _node_of(o)
    return {'position': '(%d, %d)' % _listed_at(o, node), 'node': node.getIdentifier() if node is not None else ''}


def match_object(
    g: SDGraph,
    objects: Sequence[SDGraphObject],
    noun: Noun,
    name: str,
    on: str | None,
    at: tuple[float, float] | None,
) -> list[SDGraphObject]:
    """The frame (`noun` 'frame') titled `name`, or the comment ('comment') whose text is `name`, among `objects`, g's
    frames and comments as an apply_edits call found them: narrowed to node `on`'s comments, and to the one listed at
    `at`, rounded as _listed_at rounds (REVIEW.md HLP-378). Returns that one, or several alike in all _traits gives,
    which nothing tells apart (a retry's duplicates: the user, 2026-12-08). None, or several that differ, are refused,
    naming each match where it is, then the field that tells them apart, at or on, or what differs when no field does
    (REVIEW.md HLP-376). _check_batch matches every op's name so before any op runs."""
    from sd.api.sdgraphobjectcomment import SDGraphObjectComment
    from sd.api.sdgraphobjectframe import SDGraphObjectFrame

    same: list[SDGraphObject]
    if noun == 'frame':
        which = 'titled ' + json.dumps(name)
        same = [o for o in objects if isinstance(o, SDGraphObjectFrame) and o.getTitle() == name]
    else:
        which = json.dumps(name) + (' on node %s' % on if on is not None else '')
        same = [
            o
            for o in objects
            if isinstance(o, SDGraphObjectComment)
            and o.getDescription() == name
            and (on is None or ((node := o.getParent()) is not None and node.getIdentifier() == on))
        ]
    listed_at = None if at is None else (round(at[0]), round(at[1]))
    found = same if listed_at is None else [o for o in same if _listed_at(o, _node_of(o)) == listed_at]
    traits = [_traits(o) for o in found] if len(found) > 1 else []
    if len(found) == 1 or (traits and all(t == traits[0] for t in traits)):
        return found
    at_shown = ' at (%g, %g)' % at if at is not None else ''
    if found:
        differ = [k for k in traits[0] if len({t[k] for t in traits}) > 1]
        hints = ['"%s"' % field for field, k in (('at', 'position'), ('on', 'node')) if k in differ]
        advice = (
            'give %s to name one' % ' or '.join(hints)
            if hints
            else 'they share one position and differ in their %s, which no op field tells apart' % ' and '.join(differ)
        )
        listed = ', '.join(_where(o) for o in found)
        raise RuntimeError('%d %ss %s%s: %s; %s' % (len(found), noun, which, at_shown, listed, advice))
    those = '; %ss %s: %s' % (noun, which, ', '.join(_where(o) for o in same)) if same else ''
    raise RuntimeError('no %s %s%s in graph %s as the call found it%s' % (noun, which, at_shown, _graph_name(g), those))


def _set_frame(
    g: SDGraph,
    o: SDGraphObject,
    *,
    title: str | None,
    nodes: Sequence[str] | None,
    position: Sequence[float] | None,
    size: Sequence[float] | None,
    color: Sequence[float] | None,
    description: str | None,
) -> str:
    """Sets the frame's fields given, None leaving one as it is: `nodes` fits it around them and their comments (_fit),
    and `position` and `size` then set its top-left corner and size, in graph units. Returns how the line ends
    (_fitted), '' without nodes."""
    from sd.api.sdbasetypes import ColorRGBA, float2
    from sd.api.sdgraphobjectframe import SDGraphObjectFrame

    frame, said = cast(SDGraphObjectFrame, o), ''  # the frame ops pass only frames
    if nodes:
        (x, y, w, h), measured, comments, undrawn = _fit(g, nodes)
        frame.setPosition(float2(x, y))
        frame.setSize(float2(w, h))
        said = _fitted(len(nodes), measured, position, size, comments, undrawn)
    if position is not None:
        frame.setPosition(float2(*_position(position)))
    if size is not None:
        frame.setSize(float2(*_position(size, 'size')))
    if color is not None:
        frame.setColor(ColorRGBA(*_rgba(color)))
    if title is not None:
        frame.setTitle(title)
    if description is not None:
        frame.setDescription(description)
    return said


def new_frame(
    g: SDGraph,
    *,
    title: str,
    nodes: Sequence[str] | None,
    position: Sequence[float] | None,
    size: Sequence[float] | None,
    color: Sequence[float] | None,
    description: str | None,
) -> None:
    """apply_edits' add_frame: a frame titled `title`, around `nodes` or at `position` and `size`, in `color` or
    _FRAME_COLOR. Prints where it is, as describe_graph lists it: Designer keeps whole units of a size."""
    from sd.api.sdgraphobjectframe import SDGraphObjectFrame

    frame = SDGraphObjectFrame.sNew(g)
    color = _FRAME_COLOR if color is None else color
    said = _set_frame(
        g, frame, title=title, nodes=nodes, position=position, size=size, color=color, description=description
    )
    shown = _shown_frame(frame)
    print('added frame %s at %s size %s%s' % (shown['title'], shown['position'], shown['size'], said))


def edit_frame(
    g: SDGraph,
    frame: SDGraphObject,
    copy: int,
    alike: int,
    *,
    title: str | None,
    nodes: Sequence[str] | None,
    position: Sequence[float] | None,
    size: Sequence[float] | None,
    color: Sequence[float] | None,
    description: str | None,
) -> None:
    """apply_edits' edit_frame: the fields given, as _set_frame sets them. Prints each one old -> new, as describe_graph
    lists it, the description as JSON writes it; `nodes` changes the position and the size, and the line ends saying
    what the fit set (_fitted). `copy` and `alike`: as _named takes them."""
    before, named = _shown_frame(frame), _named(frame, copy, alike)
    said = _set_frame(
        g, frame, title=title, nodes=nodes, position=position, size=size, color=color, description=description
    )
    after, refit = _shown_frame(frame), bool(nodes)
    given = {  # in _ShownFrame's order, which before.items() and after.values() follow
        'title': title is not None,
        'position': refit or position is not None,
        'size': refit or size is not None,
        'color': color is not None,
        'description': description is not None,
    }
    changes = [
        '%s %s -> %s' % (k, old, new) for (k, old), new in zip(before.items(), after.values(), strict=True) if given[k]
    ]
    print('edited %s: %s%s' % (named, ', '.join(changes), said))


def _below(g: SDGraph, node: SDNode) -> tuple[float, float, str]:
    """Where add_comment puts a node's comment by default, as its offset from the node's centre, and the note its line
    ends with. The offset puts the comment's top _BELOW_BODY below the body (_body), its left edge on the body's. Only
    the graph in the editor has a view to read the body from. Out of it, the offset is the one below a 96-unit body, and
    the note says so."""
    view = _graph_view_id(g)
    if view is None:
        note = ", below where a 96-unit node ends: the graph isn't in the editor, so a taller node may hide its top"
        return -_NODE_SIZE / 2, _NODE_SIZE / 2 + _BELOW_BODY, note
    (left, _, _, bottom), (x, y) = _body(node, view), _xy(node.getPosition())
    return left - x, bottom - y + _BELOW_BODY, ', below its node'


def new_comment(g: SDSBSCompGraph, text: str, node_id: str | None, position: Sequence[float] | None) -> None:
    """apply_edits' add_comment: a free comment at `position`, or node `node_id`'s, which moves with it, at `position` in
    the graph's coordinates or by default below it (_below). Prints where it went, as describe_graph lists it."""
    from sd.api.sdbasetypes import float2
    from sd.api.sdgraphobjectcomment import SDGraphObjectComment

    if node_id is None:
        comment = SDGraphObjectComment.sNew(g)
        comment.setPosition(float2(*_position(position)))
        how = ''
    else:
        node = _node(g, node_id)
        if position is None:
            x, y, how = _below(g, node)
        else:
            (x, y), how = _offset(node, _position(position)), ''
        comment = SDGraphObjectComment.sNewAsChild(node)
        comment.setPosition(float2(x, y))
    comment.setDescription(text)
    print('added %s%s' % (_named(comment), how))


def edit_comment(
    comment: SDGraphObject, copy: int, alike: int, text: str | None, position: Sequence[float] | None
) -> None:
    """apply_edits' edit_comment: its text, and its position in the graph's coordinates, a node's comment staying its
    node's. Prints each one old -> new, as describe_graph lists it. `copy` and `alike`: as _named takes them."""
    from sd.api.sdbasetypes import float2

    named, node, old_text = _named(comment, copy, alike), _node_of(comment), comment.getDescription()
    old_at = '(%d, %d)' % _listed_at(comment, node)
    if position is not None:
        xy = _position(position)
        comment.setPosition(float2(*(_offset(node, xy) if node is not None else xy)))
    if text is not None:
        comment.setDescription(text)
    changes = []
    if text is not None:
        changes.append('text %s -> %s' % (json.dumps(old_text), json.dumps(comment.getDescription())))
    if position is not None:
        changes.append('position %s -> (%d, %d)' % (old_at, *_listed_at(comment, node)))
    print('edited %s: %s' % (named, ', '.join(changes)))


def delete_graph_object(g: SDGraph, o: SDGraphObject, copy: int, alike: int) -> None:
    """apply_edits' delete_frame and delete_comment. Prints which it deleted, where it was. `copy` and `alike`: as
    _named takes them."""
    named = _named(o, copy, alike)
    g.deleteGraphObject(o)
    print('deleted %s' % named)


def graph_objects_summary(g: SDSBSCompGraph) -> tuple[list[str], int]:
    from sd.api.sdgraphobjectcomment import SDGraphObjectComment
    from sd.api.sdgraphobjectframe import SDGraphObjectFrame

    frames: list[str] = []
    comments = 0
    for obj in g.getGraphObjects():
        if isinstance(obj, SDGraphObjectFrame):
            frames.append(obj.getTitle())
        elif isinstance(obj, SDGraphObjectComment):
            comments += 1
    return frames, comments
