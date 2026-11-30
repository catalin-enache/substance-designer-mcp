"""Runs inside Designer: which nodes Designer's own drag of a frame moves (checks.py, the designer facts of a frame's
drag), in a package of its own, opened in the editor and closed again.

Two frames of 400 x 300 overlap: A at (0, 0) and B at (300, 200). One node lies in both. Other nodes lie 2 graph units
inside and 2 outside each edge of A, and a Dot inside A and one outside. The script drags each frame by its title bar
with synthetic left-button events on the graph view, as a person drags it. Then it reads by the API which nodes moved,
and puts them back. Prints `A dragged | <...>` and `B dragged | <...>`: whether the frame moved, then the nodes that
moved, by name.

ARGS: graph, the self-test's graph. Once its package is unloaded, the script selects that graph in the Explorer, which
turns the Parameters panel off the package (GUIDE.md, Designer UI), and prints `panel left | <the panel's title>`.

Measured by probes, not checked here (macOS, Designer 16.0.7, 2026-11-30, in Designers an agent started):
- the edges at a unit's precision: with a frame at (0, 0), 2000 x 1200, a drag moved the nodes whose centre had x from
  0 to 1999 and y from 1 to 1200. x -0.1, x 1999.4, y 0.5 and y 1200.5 stayed. So Designer's own rule differs from
  the centre in the rectangle only within one graph unit of the right and top edges. The frame of 400 x 300 agreed:
  x 0.5 and y 299.5 moved, x 399.5 and y 0.5 stayed;
- the title bar is part of the frame: nodes whose centre lay in it, y 1 to 20, moved;
- a Dot is drawn as a 53 x 32 item centred on its position, a node's item centred on its x and 6.5 lower (its label
  below), a frame's as its rectangle, its title bar the top 20 units;
- the nodes in a frame moved by as much as the frame, which a drag moved a little more or less than the mouse: 448
  for 450, 608 for 600.
"""

from typing import TypedDict, cast

import sd
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication, QDockWidget, QGraphicsView, QMainWindow
from sd.api.qtforpythonuimgrwrapper import QtForPythonUIMgrWrapper
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sdbasetypes import float2
from sd.api.sdgraphobjectframe import SDGraphObjectFrame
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

SIZE = (400.0, 300.0)
FRAMES = {'A': (0.0, 0.0), 'B': (300.0, 200.0)}  # each frame's top-left corner
# where each frame's drag starts, on its title bar and clear of every node's item, and how far it goes
GRIPS = {'A': ((250.0, 10.0), (-160.0, 0.0)), 'B': ((550.0, 210.0), (160.0, 0.0))}
PLACES = {
    'both': ('levels', (350.0, 250.0)),
    'inside left': ('levels', (2.0, 150.0)),
    'outside left': ('levels', (-2.0, 150.0)),
    'inside right': ('levels', (398.0, 100.0)),
    'outside right': ('levels', (402.0, 100.0)),
    'inside top': ('levels', (100.0, 2.0)),
    'outside top': ('levels', (100.0, -2.0)),
    'inside bottom': ('levels', (50.0, 298.0)),
    'outside bottom': ('levels', (50.0, 302.0)),
    'dot inside': ('passthrough', (396.0, 150.0)),
    'dot outside': ('passthrough', (-2.0, 60.0)),
}


def process_events() -> None:
    cast(QApplication, QApplication.instance()).processEvents()


def graph_view() -> QGraphicsView:
    """The graph view in the editor (parent_item_facts.py)."""
    process_events()
    dock = next(w for w in mw.findChildren(QDockWidget) if w.objectName().startswith('areaB_') and w.isVisible())
    return max((v for v in dock.findChildren(QGraphicsView) if v.isVisible()), key=lambda v: v.width() * v.height())


def drag(view: QGraphicsView, start: tuple[float, float], delta: tuple[float, float]) -> None:
    """A left-button drag from `start` by `delta`, in graph units, in ten moves, as the self-test's pan drags
    (editor_panels_and_fit/window_states.py); the view centred on it first, so that it stays in the viewport."""
    viewport = view.viewport()
    view.centerOn(QPointF(start[0] + delta[0] / 2.0, start[1] + delta[1] / 2.0))
    left, none = Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton
    steps = [(QEvent.Type.MouseButtonPress, 0.0, left, left)]
    steps += [(QEvent.Type.MouseMove, i / 10.0, none, left) for i in range(1, 11)]
    steps += [(QEvent.Type.MouseButtonRelease, 1.0, left, none)]
    for kind, share, button, held in steps:
        scene_point = QPointF(start[0] + delta[0] * share, start[1] + delta[1] * share)
        point = QPointF(view.mapFromScene(scene_point))
        event = QMouseEvent(
            kind, point, QPointF(viewport.mapToGlobal(point.toPoint())), button, held, Qt.KeyboardModifier.NoModifier
        )
        QApplication.sendEvent(viewport, event)
        process_events()


def at(position: float2) -> tuple[float, float]:
    return position.x, position.y


pkg = pm.newUserPackage()
try:
    g = SDSBSCompGraph.sNew(pkg)
    g.setIdentifier('mcp_selftest_frame_drag')
    frames: dict[str, SDGraphObjectFrame] = {}
    for title, corner in FRAMES.items():
        frame = SDGraphObjectFrame.sNew(g)
        frame.setTitle(title)
        frame.setPosition(float2(*corner))
        frame.setSize(float2(*SIZE))
        frames[title] = frame
    nodes: dict[str, SDNode] = {}
    for name, (definition, xy) in PLACES.items():
        node: SDNode = g.newNode('sbs::compositing::' + definition)
        node.setPosition(float2(*xy))
        nodes[name] = node
    editor.openResourceInEditor(g)
    shown = graph_view()
    for title, (grip, move) in GRIPS.items():
        drag(shown, grip, move)
        frame_moved = at(frames[title].getPosition()) != FRAMES[title]
        moved = sorted(name for name, node in nodes.items() if at(node.getPosition()) != PLACES[name][1])
        print('%s dragged | frame moved=%s, nodes moved: %s' % (title, frame_moved, ', '.join(moved)))
        for name, node in nodes.items():  # back, for the next frame's drag
            node.setPosition(float2(*PLACES[name][1]))
        frames[title].setPosition(float2(*FRAMES[title]))
finally:
    pm.unloadUserPackage(pkg)
    editor.setExplorerSelection(selftest)  # the panel off the package unloaded (the module docstring)
process_events()
print('panel left | %s' % panel.windowTitle())
