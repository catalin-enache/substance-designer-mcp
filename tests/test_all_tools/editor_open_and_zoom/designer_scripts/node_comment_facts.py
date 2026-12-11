"""Runs inside Designer: where a node's comment is, and what becomes of it as its node moves and goes, and where a free
comment is (checks.py, the designer facts of a node's comment; GUIDE.md, Nodes and graphs), in a package of its own,
opened in the editor and closed again. A blur at (300, 200) gets a comment through sNewAsChild. A comment's scene item
is read for where the graph view draws it: the one selectable item at the comments' z, -100 (select_items.py), as the
graph holds no frame and one comment at a time when it is read. Its origin (scenePos()) and the top-left corner of its
rectangle (sceneBoundingRect()) are both read. One line per case, `<case> | <what it measured>`:

- `made`, `offset set` (setPosition(-48, 70)) and `node moved` (the blur to (600, 500)): `offset (x, y), item (x, y),
  its top-left (x, y) from the node's centre`, the comment's getPosition(), and its item's origin and corner less the
  blur's centre;
- `node deleted`: `comments: [<texts>]`, the comments getGraphObjects() gives once a free comment, 'free', is made at
  (-500, -300) and the blur deleted;
- `free`: `position (x, y), item (x, y), its top-left (x, y)`, that free comment's getPosition(), and its item's origin
  and corner.

ARGS: graph, the self-test's graph. Once its package is unloaded, the script selects that graph in the Explorer, which
turns the Parameters panel off the package (GUIDE.md, Designer UI), and prints `panel left | <the panel's title>`."""

from typing import TypedDict, cast

import sd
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


def comment_item() -> QGraphicsItem:
    """The one selectable item at the comments' z in the graph view in the editor (select_items.py)."""
    cast(QApplication, QApplication.instance()).processEvents()
    dock = next(w for w in mw.findChildren(QDockWidget) if w.objectName().startswith('areaB_') and w.isVisible())
    scene = max(
        (v for v in dock.findChildren(QGraphicsView) if v.isVisible()), key=lambda v: v.width() * v.height()
    ).scene()
    items = [
        i for i in scene.items() if i.flags() & QGraphicsItem.GraphicsItemFlag.ItemIsSelectable and i.zValue() == -100.0
    ]
    assert len(items) == 1, 'comment items: %d' % len(items)
    return items[0]


def where(case: str, comment: SDGraphObjectComment, node: SDNode | None = None) -> None:
    """Prints the case's line: the comment's position, and its item's origin and top-left corner, from the node's
    centre for a node's comment."""
    position, item = comment.getPosition(), comment_item()
    origin, corner = item.scenePos(), item.sceneBoundingRect().topLeft()
    centre = node.getPosition() if node else float2(0, 0)
    print(
        '%s | %s (%g, %g), item (%g, %g), its top-left (%g, %g)%s'
        % (
            case,
            'offset' if node else 'position',
            position.x,
            position.y,
            origin.x() - centre.x,
            origin.y() - centre.y,
            corner.x() - centre.x,
            corner.y() - centre.y,
            " from the node's centre" if node else '',
        )
    )


pkg = pm.newUserPackage()
try:
    g = SDSBSCompGraph.sNew(pkg)
    g.setIdentifier('mcp_selftest_node_comment')
    blur = g.newNode('sbs::compositing::blur')
    blur.setPosition(float2(300, 200))
    comment = SDGraphObjectComment.sNewAsChild(blur)
    comment.setDescription('on the blur')
    editor.openResourceInEditor(g)
    where('made', comment, blur)
    comment.setPosition(float2(-48, 70))
    where('offset set', comment, blur)
    blur.setPosition(float2(600, 500))
    where('node moved', comment, blur)
    free = SDGraphObjectComment.sNew(g)
    free.setPosition(float2(-500, -300))
    free.setDescription('free')
    g.deleteNode(blur)
    texts = [o.getDescription() for o in g.getGraphObjects() if isinstance(o, SDGraphObjectComment)]
    print('node deleted | comments: %s' % texts)
    where('free', free)
finally:
    pm.unloadUserPackage(pkg)
    editor.setExplorerSelection(selftest)  # the panel off the package unloaded (the module docstring)
cast(QApplication, QApplication.instance()).processEvents()
print('panel left | %s' % panel.windowTitle())
