"""Runs inside Designer: selects nodes, frames and comments of the graph in the editor through its graph view's scene
items, as a person's click would, since the API can't select (GUIDE.md, Designer UI). ARGS: nodes (ids), frames
(titles) and comments (texts); none of any clears the selection. Prints the count of scene items selected.

An item is found by a point it holds, the highest in z first (measured: nodes, Dots and pins are at 0, a link at -64,
frames and comments at -100), so a node's centre finds its own item before the frame's around it. A frame is found by
a point just inside its top-left corner. A comment is found the same way, among the items at -100 only, so that a
comment over a node, as sNewAsChild makes one, isn't taken for the node; its frame, larger, comes after it. A node's
comment's corner is its offset from its node's centre (GUIDE.md, Nodes and graphs). selection_facts.py measures that
each item so found is the one selected. Never parentItem() (GUIDE.md, Designer UI)."""

from typing import TypedDict, cast

import sd
from PySide6.QtCore import QPointF
from PySide6.QtWidgets import QDockWidget, QGraphicsItem, QGraphicsView, QMainWindow
from sd.api.qtforpythonuimgrwrapper import QtForPythonUIMgrWrapper
from sd.api.sdgraphobjectcomment import SDGraphObjectComment
from sd.api.sdgraphobjectframe import SDGraphObjectFrame


class Args(TypedDict):
    nodes: list[str]
    frames: list[str]
    comments: list[str]


ARGS: Args = globals()['ARGS']
# sd's getQtForPythonUIMgr() has no annotations. It and getMainWindow() give None only without Designer's UI.
ui: QtForPythonUIMgrWrapper = sd.getContext().getSDApplication().getQtForPythonUIMgr()
mw = cast(QMainWindow, ui.getMainWindow())  # kept referenced while its view is used (GUIDE.md, Designer UI)
g = ui.getCurrentGraph()
assert g is not None, 'no graph in the editor'
dock = next(w for w in mw.findChildren(QDockWidget) if w.objectName().startswith('areaB_') and w.isVisible())


def area(view: QGraphicsView) -> int:
    return view.width() * view.height()


scene = max((v for v in dock.findChildren(QGraphicsView) if v.isVisible()), key=area).scene()
items = [i for i in scene.items() if i.flags() & QGraphicsItem.GraphicsItemFlag.ItemIsSelectable]


def highest_then_smallest(i: QGraphicsItem) -> tuple[float, float]:
    rect = i.sceneBoundingRect()
    return i.zValue(), -rect.width() * rect.height()


def item_at(x: float, y: float, z: float | None = None) -> QGraphicsItem:
    """The selectable item holding (x, y), at `z` if given, the highest in z, then the smallest."""
    held = [i for i in items if (z is None or i.zValue() == z) and i.sceneBoundingRect().contains(QPointF(x, y))]
    assert held, 'no item at %s,%s' % (x, y)
    return max(held, key=highest_then_smallest)


scene.clearSelection()
for node_id in ARGS['nodes']:
    node = g.getNodeFromId(node_id)
    assert node is not None, 'no node %s' % node_id
    position = node.getPosition()
    item_at(position.x, position.y).setSelected(True)
for title in ARGS['frames']:
    frame = next(o for o in g.getGraphObjects() if isinstance(o, SDGraphObjectFrame) and o.getTitle() == title)
    corner = frame.getPosition()
    item_at(corner.x + 2, corner.y + 2).setSelected(True)
for text in ARGS['comments']:
    comment = next(o for o in g.getGraphObjects() if isinstance(o, SDGraphObjectComment) and o.getDescription() == text)
    corner, parent = comment.getPosition(), comment.getParent()
    x, y = corner.x, corner.y
    if parent is not None:  # the corner is an offset from its node's centre
        x, y = x + parent.getPosition().x, y + parent.getPosition().y
    item_at(x + 2, y + 2, -100.0).setSelected(True)
print('SELECTED=%d' % len(scene.selectedItems()))
