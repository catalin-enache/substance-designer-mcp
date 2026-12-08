"""Runs inside Designer, from a snippet sent after the helpers, which gives it their open_graph as OPEN_GRAPH (checks.py,
WITH_OPEN_GRAPH): how graph views come and go as the editor opens graphs, and which view open_graph's node_id focuses,
all read in one call. It works in a package of its own, closed again. Its graph A holds three nodes in a row, near,
middle and far; its graph B holds one. The script opens the self-test's graph, then A, A again, B, A again, A with
node_id, and the self-test's graph again. One line per case, `<case> | <what it measured>`:

- each opening without node_id but the first: by how many the views of the graph opened changed;
- `A's views shown`: whether each of A's views is visible, in `getGraphViewIDAt`'s order;
- `node_id with A's views piled`: the node of A nearest the centre of the view shown, after open_graph(A, node_id=<far>).

checks.py reads the views in all, every graph's, in the calls after it (graph_views.py).

ARGS: graph, the self-test's graph. Once its package is unloaded, the script selects that graph in the Explorer, which
turns the Parameters panel off the package (GUIDE.md, Designer UI), and prints `panel left | <the panel's title>`."""

from typing import Protocol, TypedDict, cast

import sd
from PySide6.QtWidgets import QApplication, QDockWidget, QGraphicsView, QMainWindow
from sd.api.qtforpythonuimgrwrapper import QtForPythonUIMgrWrapper
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sdbasetypes import float2
from sd.api.sdgraph import SDGraph
from sd.api.sdnode import SDNode
from sd.api.sdpackagemgr import SDPackageMgr
from sd.api.sduimgr import SDUIMgr


class Args(TypedDict):
    graph: str


class OpenGraph(Protocol):
    """The helpers' open_graph, as the script calls it."""

    def __call__(self, identifier: SDSBSCompGraph, node_id: str | None = None) -> None: ...


ARGS: Args = globals()['ARGS']
open_graph: OpenGraph = globals()['OPEN_GRAPH']
app = sd.getContext().getSDApplication()
pm: SDPackageMgr = app.getPackageMgr()
# sd's getQtForPythonUIMgr() has no annotations; it, getUIMgr() and getMainWindow() give None only without Designer's UI
ui: QtForPythonUIMgrWrapper = app.getQtForPythonUIMgr()
editor = cast(SDUIMgr, app.getUIMgr())
mw = cast(QMainWindow, ui.getMainWindow())  # kept referenced while its view is used (GUIDE.md, Designer UI)
panel = next(w for w in mw.findChildren(QDockWidget) if w.objectName().startswith('areaC_'))
selftest = next(
    r
    for p in pm.getUserPackages()
    for r in p.getChildrenResources(False)
    if r.getIdentifier() == ARGS['graph'] and isinstance(r, SDSBSCompGraph)
)


def views_of(g: SDGraph) -> list[int]:
    """The ids of g's graph views, in getGraphViewIDAt's order. g is told by its identifier, which no other open graph
    has."""
    ids = [editor.getGraphViewIDAt(i) for i in range(editor.getGraphViewIDCount())]
    graphs = [editor.getGraphFromGraphViewID(v) for v in ids]
    return [v for v, of in zip(ids, graphs, strict=True) if of is not None and of.getIdentifier() == g.getIdentifier()]


def opened(case: str, g: SDSBSCompGraph) -> None:
    """Opens g with the helpers' open_graph, then prints the case's line: by how many g's own views changed. Only g's
    views count, so another graph's view, left by an earlier call, changes nothing read here."""
    before = len(views_of(g))
    open_graph(g)
    print('%s | its views %+d' % (case, len(views_of(g)) - before))


def shown_view() -> QGraphicsView:
    """The graph view the editor shows (frame_drag_facts.py)."""
    cast(QApplication, QApplication.instance()).processEvents()
    dock = next(w for w in mw.findChildren(QDockWidget) if w.objectName().startswith('areaB_') and w.isVisible())
    return max((v for v in dock.findChildren(QGraphicsView) if v.isVisible()), key=lambda v: v.width() * v.height())


def nearest_the_centre(nodes: dict[str, SDNode]) -> str:
    """The name of the node nearest the centre of the view shown, in graph units (its scene's coordinates)."""
    view = shown_view()
    centre = view.mapToScene(view.viewport().rect()).boundingRect().center()

    def distance(name: str) -> float:
        p = nodes[name].getPosition()
        return float((p.x - centre.x()) ** 2 + (p.y - centre.y()) ** 2)

    return min(nodes, key=distance)


pkg = pm.newUserPackage()
try:
    a = SDSBSCompGraph.sNew(pkg)
    a.setIdentifier('mcp_selftest_views_a')
    in_a: dict[str, SDNode] = {}
    for name, x in [('near', 0), ('middle', 1500), ('far', 3000)]:
        in_a[name] = a.newNode('sbs::compositing::uniform')
        in_a[name].setPosition(float2(x, 0))
    b = SDSBSCompGraph.sNew(pkg)
    b.setIdentifier('mcp_selftest_views_b')
    b.newNode('sbs::compositing::uniform')
    open_graph(selftest)  # the editor's graph at the start, whatever it was
    opened('A opened', a)
    opened('A opened again', a)
    opened('B opened', b)
    opened('A opened after B', a)
    print("A's views shown | %s" % [ui.getGraphView(v).isVisible() for v in views_of(a)])
    open_graph(a, node_id=in_a['far'].getIdentifier())
    print("node_id with A's views piled | the node nearest the centre of the view shown: %s" % nearest_the_centre(in_a))
    opened('the self-test graph opened again', selftest)  # which leaves the editor on it
finally:
    pm.unloadUserPackage(pkg)
    editor.setExplorerSelection(selftest)  # the panel off the package unloaded (the module docstring)
cast(QApplication, QApplication.instance()).processEvents()
print('panel left | %s' % panel.windowTitle())
