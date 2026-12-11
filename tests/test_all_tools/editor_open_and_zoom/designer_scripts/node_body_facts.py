"""Runs inside Designer: a node's body as getGraphNodeBBox gives it, a node's comment put below it, and a comment's scene
item as drawn at once (checks.py, the designer facts of a node's body; apply_edits' add_comment, a frame's nodes and
open_graph's fits rely on them: designer_helpers/layout.py),
in a package of its own, opened in the editor and closed again. A levels node at (0, 0) and a Pixel Processor at
(400, 0), its four input images fed by the levels node. One line per case, `<case> | <what it measured>`, positions
from the node's centre:

- `96 node` and `taller node, before any event`: `body x <left>..<right>, y <top>..<bottom>`, read at once after the
  node and its connections are made, before Designer processes any event;
- `taller node, after the events`: the same, once Designer has processed its events;
- `comment on the 96 node` and `comment on the taller node`: a comment made with sNewAsChild, its offset (-48, the
  body's bottom + 32): `at (x, y), clear of the node's item: <True|False>`, where the view draws the comment's top-left
  corner, and whether its top is at or below the bottom of the node's scene item;
- `a comment, before any event`: `<n> item(s) at its corner, as large as after the events: <True|False>`, a comment
  of one line made on the 96 node, its scene items at the comments' z whose top-left corner is the comment's, read at
  once, before Designer processes any event, then once it has;
- `its text made two lines, before any event`: `its item taller: <True|False>, as large as after the events:
  <True|False>`, that comment's text changed, its item read the same way.

Where apply_edits' add_comment puts a comment, and its frames' nodes fit, in the editor and out of it: layout's and
editor_open_and_zoom's checks of the ops.

ARGS: graph, the self-test's graph. Once its package is unloaded, the script selects that graph in the Explorer, which
turns the Parameters panel off the package (GUIDE.md, Designer UI), and prints `panel left | <the panel's title>`. Never
parentItem() (GUIDE.md, Designer UI)."""

from typing import TypedDict, cast

import sd
from PySide6.QtCore import QPointF
from PySide6.QtWidgets import QApplication, QDockWidget, QGraphicsItem, QGraphicsView, QMainWindow
from sd.api.qtforpythonuimgrwrapper import QtForPythonUIMgrWrapper
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sdbasetypes import float2
from sd.api.sdgraphobjectcomment import SDGraphObjectComment
from sd.api.sdnode import SDNode
from sd.api.sdpackagemgr import SDPackageMgr
from sd.api.sduimgr import SDUIMgr


class Args(TypedDict):
    graph: str


ARGS: Args = globals()['ARGS']
app = sd.getContext().getSDApplication()
pm: SDPackageMgr = app.getPackageMgr()
# sd's getQtForPythonUIMgr() has no annotations; it, getUIMgr() and getMainWindow() give None only without Designer's UI
ui: QtForPythonUIMgrWrapper = app.getQtForPythonUIMgr()
editor = cast(SDUIMgr, app.getUIMgr())
mw = cast(QMainWindow, ui.getMainWindow())  # kept referenced while its view is used (GUIDE.md, Designer UI)
panel = next(w for w in mw.findChildren(QDockWidget) if w.objectName().startswith('areaC_'))
selftest = next(
    r for p in pm.getUserPackages() for r in p.getChildrenResources(False) if r.getIdentifier() == ARGS['graph']
)


def process_events() -> None:
    cast(QApplication, QApplication.instance()).processEvents()


def body(g: SDSBSCompGraph, node: SDNode) -> tuple[float, float, float, float]:
    """The node's body as getGraphNodeBBox gives it, from its centre: left, top, right, bottom (of the last of the
    graph's views, the one shown: GUIDE.md, Graph views)."""
    views = [editor.getGraphViewIDAt(k) for k in range(editor.getGraphViewIDCount())]
    view = [
        v for v in views if (shown := editor.getGraphFromGraphViewID(v)) and shown.getIdentifier() == g.getIdentifier()
    ][-1]
    box, centre = editor.getGraphNodeBBox(view, node), node.getPosition()
    left, top = box.x - centre.x, box.y - centre.y
    return left, top, left + box.z, top + box.w


def said_body(case: str, g: SDSBSCompGraph, node: SDNode) -> tuple[float, float, float, float]:
    left, top, right, bottom = body(g, node)
    print('%s | body x %g..%g, y %g..%g' % (case, left, right, top, bottom))
    return left, top, right, bottom


def selectable(z: float, events: bool = True) -> list[QGraphicsItem]:
    """The selectable items of the graph view in the editor at `z`: 0 for nodes, -100 for frames and comments
    (select_items.py), read once Designer has processed its events, or with `events` False before."""
    if events:
        process_events()
    dock = next(w for w in mw.findChildren(QDockWidget) if w.objectName().startswith('areaB_') and w.isVisible())
    scene = max(
        (v for v in dock.findChildren(QGraphicsView) if v.isVisible()), key=lambda v: v.width() * v.height()
    ).scene()
    return [i for i in scene.items() if i.flags() & QGraphicsItem.GraphicsItemFlag.ItemIsSelectable and i.zValue() == z]


def comment_below(case: str, g: SDSBSCompGraph, node: SDNode) -> None:
    """Prints the case's line: a comment of the node's at (-48, the body's bottom + 32), where the view draws its
    corner, and whether its top clears the node's scene item."""
    left, _, _, bottom = body(g, node)
    comment = SDGraphObjectComment.sNewAsChild(node)
    comment.setDescription('below the body')
    comment.setPosition(float2(left, bottom + 32))
    centre = node.getPosition()
    items = selectable(-100.0)
    assert len(items) == 1, 'comment items: %d' % len(items)
    corner = items[0].sceneBoundingRect().topLeft()
    held = [i for i in selectable(0.0) if i.sceneBoundingRect().contains(QPointF(centre.x, centre.y))]
    assert len(held) == 1, "items holding the node's centre: %d" % len(held)
    clear = corner.y() >= held[0].sceneBoundingRect().bottom()
    print(
        "%s | at (%g, %g), clear of the node's item: %s" % (case, corner.x() - centre.x, corner.y() - centre.y, clear)
    )
    g.deleteGraphObject(comment)


def drawn_at(x: float, y: float, events: bool) -> list[tuple[float, float]]:
    """The width and height of each selectable item at the comments' z whose top-left corner is (x, y), read as
    selectable reads them."""
    rects = [i.sceneBoundingRect() for i in selectable(-100.0, events)]
    return [(r.width(), r.height()) for r in rects if abs(r.left() - x) < 0.5 and abs(r.top() - y) < 0.5]


def comment_drawn_at_once(g: SDSBSCompGraph, node: SDNode) -> None:
    """Prints the two cases' lines of a comment of the node's at (-48, 200) from its centre, its items read before any
    event and after: made with a text of one line, then given one of two lines."""
    centre = node.getPosition()
    x, y = centre.x - 48, centre.y + 200
    comment = SDGraphObjectComment.sNewAsChild(node)
    comment.setPosition(float2(-48, 200))
    comment.setDescription('one line')
    before = drawn_at(x, y, events=False)
    after = drawn_at(x, y, events=True)
    print(
        'a comment, before any event | %d item(s) at its corner, as large as after the events: %s'
        % (len(before), before == after)
    )
    comment.setDescription('first line\nsecond line')
    longer = drawn_at(x, y, events=False)
    taller = len(longer) == len(before) == 1 and longer[0][1] > before[0][1]
    print(
        'its text made two lines, before any event | its item taller: %s, as large as after the events: %s'
        % (taller, longer == drawn_at(x, y, events=True))
    )
    g.deleteGraphObject(comment)


pkg = pm.newUserPackage()
try:
    g = SDSBSCompGraph.sNew(pkg)
    g.setIdentifier('mcp_selftest_node_body')
    editor.openResourceInEditor(g)
    process_events()
    levels: SDNode = g.newNode('sbs::compositing::levels')
    levels.setPosition(float2(0, 0))
    said_body('96 node', g, levels)
    processor: SDNode = g.newNode('sbs::compositing::pixelprocessor')
    processor.setPosition(float2(400, 0))
    for k in range(4):  # each input image appears once the one before it is fed (apply_edits' ops, connect)
        levels.newPropertyConnectionFromId('unique_filter_output', processor, 'input:%d' % k if k else 'input')
    said_body('taller node, before any event', g, processor)
    process_events()
    said_body('taller node, after the events', g, processor)
    comment_below('comment on the 96 node', g, levels)
    comment_below('comment on the taller node', g, processor)
    comment_drawn_at_once(g, levels)
finally:
    pm.unloadUserPackage(pkg)
    editor.setExplorerSelection(selftest)  # the panel off the package unloaded (the module docstring)
process_events()
print('panel left | %s' % panel.windowTitle())
