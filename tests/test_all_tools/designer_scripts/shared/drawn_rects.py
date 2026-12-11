"""Runs inside Designer: where the graph view in the editor draws some nodes and comments, and what it shows, each as a
rectangle in graph units, `<left>,<top>,<right>,<bottom>`, one line each:

- `NODE <id> | <rect>`: the node's scene item, the one selectable item at the nodes' z, 0, holding its centre;
- `COMMENT <its text as JSON writes it> | <rect>`: each comment whose text is one of `comments`, its scene item the
  selectable one at the comments' z, -100, whose top-left corner is the comment's (GUIDE.md, Nodes and graphs). A node's
  comment holds its corner as an offset from the node's centre;
- `VIEW | <rect>`: the part of the graph the view shows.

ARGS: nodes (ids) and comments (texts), of the graph in the editor. Never parentItem() (GUIDE.md, Designer UI)."""

import json
from typing import TypedDict, cast

import sd
from PySide6.QtCore import QPointF, QRectF
from PySide6.QtWidgets import QApplication, QDockWidget, QGraphicsItem, QGraphicsView, QMainWindow
from sd.api.qtforpythonuimgrwrapper import QtForPythonUIMgrWrapper
from sd.api.sdgraphobjectcomment import SDGraphObjectComment


class Args(TypedDict):
    nodes: list[str]
    comments: list[str]


ARGS: Args = globals()['ARGS']
# sd's getQtForPythonUIMgr() has no annotations. It and getMainWindow() give None only without Designer's UI.
ui: QtForPythonUIMgrWrapper = sd.getContext().getSDApplication().getQtForPythonUIMgr()
mw = cast(QMainWindow, ui.getMainWindow())  # kept referenced while its view is used (GUIDE.md, Designer UI)
g = ui.getCurrentGraph()
assert g is not None, 'no graph in the editor'
cast(QApplication, QApplication.instance()).processEvents()
dock = next(w for w in mw.findChildren(QDockWidget) if w.objectName().startswith('areaB_') and w.isVisible())
view = max((v for v in dock.findChildren(QGraphicsView) if v.isVisible()), key=lambda v: v.width() * v.height())
items = view.scene().items()  # held while read: their wrappers stay alive


def selectable(z: float) -> list[QGraphicsItem]:
    return [i for i in items if i.flags() & QGraphicsItem.GraphicsItemFlag.ItemIsSelectable and i.zValue() == z]


def shown(rect: QRectF) -> str:
    return '%g,%g,%g,%g' % (rect.left(), rect.top(), rect.right(), rect.bottom())


for node_id in ARGS['nodes']:
    node = g.getNodeFromId(node_id)
    assert node is not None, 'no node %s' % node_id
    centre = node.getPosition()
    held = [i for i in selectable(0.0) if i.sceneBoundingRect().contains(QPointF(centre.x, centre.y))]
    assert len(held) == 1, "items holding node %s's centre: %d" % (node_id, len(held))
    print('NODE %s | %s' % (node_id, shown(held[0].sceneBoundingRect())))
for o in g.getGraphObjects():
    if isinstance(o, SDGraphObjectComment) and o.getDescription() in ARGS['comments']:
        corner, on = o.getPosition(), o.getParent()
        x, y = (
            (corner.x + on.getPosition().x, corner.y + on.getPosition().y) if on is not None else (corner.x, corner.y)
        )
        drawn = [
            r
            for r in (i.sceneBoundingRect() for i in selectable(-100.0))
            if abs(r.left() - x) < 0.5 and abs(r.top() - y) < 0.5
        ]
        assert len(drawn) == 1, 'items at comment %r: %d' % (o.getDescription(), len(drawn))
        print('COMMENT %s | %s' % (json.dumps(o.getDescription()), shown(drawn[0])))
print('VIEW | %s' % shown(view.mapToScene(view.viewport().rect()).boundingRect()))
