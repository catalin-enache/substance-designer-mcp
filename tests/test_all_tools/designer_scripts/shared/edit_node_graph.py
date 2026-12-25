"""Runs inside Designer: opens a node's own graph in the editor, a Pixel Processor's function or an FX-Map's graph, as a
person does. No API opens one (GUIDE.md, Designer UI). The script clicks the node in the graph view, which turns the
Parameters panel to it, then the panel's button for that graph. It waits for the button to show, and for the editor's
graph to be the node's own. Prints PRESSED=<the button's text>.

ARGS: position, the node's, in the graph open in the editor; button, the button's object name, or its text for one with
no object name."""

import time
from collections.abc import Callable
from typing import TypedDict, cast

import sd
from PySide6.QtCore import QEvent, QEventLoop, QPointF, Qt, QTimer
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QAbstractButton, QApplication, QDockWidget, QGraphicsView, QMainWindow
from sd.api.qtforpythonuimgrwrapper import QtForPythonUIMgrWrapper
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph

LIMIT_S = 10  # for each wait: a limit, never the time it should take
TICK = 100  # ms between looks


class Args(TypedDict):
    position: list[float]
    button: str


ARGS: Args = globals()['ARGS']
ui: QtForPythonUIMgrWrapper = sd.getContext().getSDApplication().getQtForPythonUIMgr()
mw = cast(QMainWindow, ui.getMainWindow())  # kept referenced while its docks are used (GUIDE.md, Designer UI)


def dock(area: str) -> QDockWidget:
    return next(w for w in mw.findChildren(QDockWidget) if w.objectName().startswith(area) and w.isVisible())


def until[T](what: str, look: Callable[[], T | None]) -> T:
    """What `look()` finds, Designer's events run until then and `look()` called every TICK. Raises after LIMIT_S. No
    signal says either thing waited for: the panel's title changes before its button shows, and the editor's title stays
    the same. The helpers' own wait (designer_helpers/waits.py) isn't sent with a script."""
    deadline = time.monotonic() + LIMIT_S
    loop, tick = QEventLoop(), QTimer()
    tick.timeout.connect(loop.quit)
    tick.start(TICK)
    while not (found := look()):
        if time.monotonic() > deadline:
            raise RuntimeError('%s: not within %d s' % (what, LIMIT_S))
        loop.exec()
    return found


def shown_button() -> QAbstractButton | None:
    buttons = (b for b in dock('areaC_').findChildren(QAbstractButton) if b.isVisible())
    return next((b for b in buttons if ARGS['button'] in (b.objectName(), b.objectName() or b.text())), None)


views = [v for v in dock('areaB_').findChildren(QGraphicsView) if v.isVisible()]
view = max(views, key=lambda v: v.width() * v.height())
node = QPointF(*ARGS['position'])
view.centerOn(node)
point = QPointF(view.mapFromScene(node))
left, none = Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton
for kind, held in ((QEvent.Type.MouseButtonPress, left), (QEvent.Type.MouseButtonRelease, none)):
    shown_at = QPointF(view.viewport().mapToGlobal(point.toPoint()))
    QApplication.sendEvent(
        view.viewport(), QMouseEvent(kind, point, shown_at, left, held, Qt.KeyboardModifier.NoModifier)
    )
button = until("the Parameters panel shows the node's button", shown_button)
text = button.text()
button.click()
until("the node's own graph is open", lambda: not isinstance(ui.getCurrentGraph(), SDSBSCompGraph))
print('PRESSED=' + text)
