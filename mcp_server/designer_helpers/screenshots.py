"""Screenshots of Designer's panels, the 3D view's own render included.

A shot of a panel showing what Designer's engine computes (COMPUTING: the 2D view, the graph's node thumbnails, the
window holding both) that finds the engine computing, as after an edit, waits for the engine's run to end before its
grab (_computed_shown, _Engine.idle: edits made back to back included; the user's "do it now", 2026-11-28, for the 2D
view, then for the graph and the window). An idle engine adds nothing. Measured on macOS in Designers an agent started
(2026-11-28), on the self-test's VIEW3D_SLOW graph opened in the editor, its base colour output in the 2D view, a run
of about 6.6 s after an edit of its colour, by probes timing the progress label's events and the 2D view's, and
comparing shots with one at rest after:
- right after an edit, the 2D view showed the image from before it, the engine computing: 42 of 42;
- Designer hidden, the image changed during the run, about 0.2 s after "Rendering cache..." began: 28 of 28. On screen,
  as a 3D shot puts it, it changed during the run in 12 of 14, and 27 ms and 49 ms after the run's end (the label
  emptied) in the other 2;
- after open_graph of a graph never computed, the image came after the run's end: 5 of 5, 0.23 to 0.35 s after it in
  the 4 timed. Opened again, the graph ran again, and the image came 0.13 to 0.15 s after the run's end, 10 of 10
  (REVIEW.md TST-1062);
- an edit made during the run open_graph started left the 2D view black through the next runs, twice: no shot can show
  an image the view never got;
- right after an edit, a window shot showed the window as it was before: 0.86 grey levels from the shot before the
  edit, 8 to 11 from the one at rest after, 10 of 10. A graph shot showed the thumbnails half recomputed: the edited
  node's new, the others black or empty, 10 of 10;
- once the engine's run had ended (the label empty, and Designer's main thread waiting for events: engine.py), the 2D
  view's image was final after an edit, 57 of 57 (21 on screen as a 3D shot puts it). After open_graph it was late in 37
  of 42: black, its image coming with a MetaCall event on its scene 34 to 616 ms later. The graph's thumbnails changed
  235 to 262 ms later, after every edit (14 of 14). Nothing at the run's end said either was coming: no QTimer of
  Designer's widgets was active for it, nor did the 2D view's cursor, its labels, its scene's items or the global thread
  pool tell. The 2D view's placeholder is a QGraphicsItem of 512 px, as an image of 512 px is. Measured by probes,
  2026-11-29, Designer hidden but where said, under load (engine.py);
- once the engine's wait and a second after it had ended, a window or graph shot was final: identical to one taken
  later, 9 of 9 each, the window but for the status bar's memory figure (2026-11-28).
So a wait for the label's emptying alone sometimes grabbed the image from before, and the engine's wait alone the
thumbnails from before. After the engine's wait, the shot lets Designer run its events for LATE_CHANGES (2 s), about
three times the slowest late change measured under load: a time, the user's exception (the user, 2026-11-29;
.claude/rules/waits.md; REVIEW.md HLP-340: the 2D view's own change, a MetaCall event on its scene, was dropped as a
second wait, and none was found for the thumbnails). The self-test's editor_panels_and_fit re-measures the first
point, and that the edited image is there once the shot's wait ended, in its 2D fact. Its shots of each panel right
after an edit check that each is final once its wait ended. The rest is the probes' alone.
LATE_CHANGES covers only a run the shot finds. An open_graph that waited out its graph's render leaves none to find: a
2D shot right after it showed the previous graph's 2D image in 1 of 39 under load (the open took 7.3 s; the load
average 9.4 to 17.4), 0 of 52 without (a runner's probe, 2026-11-29; REVIEW.md HLP-348). open_graph adds no wait for it,
as re-opens of a graph Designer runs again render too (engine.py), so a wait there would follow most opens (the user's
choice, 2026-11-29: "Record it only"; REVIEW.md HLP-349).
"""

from .core import QtCore, QtGui, QtWidgets, _main_window, _menu, _qt_app, _shown_as, _ui
from .editor import _home_screen
from .engine import ENGINE_LIMIT, _Engine
from .mac_window import _mac_window
from .waits import _settle, _until

RENDER_LIMIT = 5.0  # s at most for Copy Render to Clipboard to put the render there: a safety net
# the panels showing what Designer's engine computes: the 2D view, the graph's node thumbnails, and the window holding
# both. A shot of one waits for the engine's run it finds as it begins (_computed_shown)
COMPUTING = ('2d', 'graph', 'window')
# the panels showing the graph in the editor, or what is open of it: a shot of one names that graph, as another agent's
# open_graph can change it just before (REVIEW.md SRV-340)
OF_THE_EDITOR = (*COMPUTING, 'parameters')
# s such a shot lets Designer run its events once the engine's run it waited for has ended (_computed_shown), for the
# panels' changes after it, which nothing announces (the module docstring): a time, the user's exception
# (.claude/rules/waits.md)
LATE_CHANGES = 2.0
# said after such a shot when it waited, whatever started the run (the 3D shot's line: shot3d.COMPUTED)
COMPUTED_SHOT = "Shot: waited for Designer's render: Designer was computing as the shot began"
# said after such a shot when that run went on past its limit, naming no cause either (REVIEW.md HLP-341)
STILL_COMPUTING_SHOT = (
    'Shot: Designer was still computing %g s after the shot began, so the image may show the panel as it was before the '
    'run. Shoot again: the next shot waits for it again'
)

PANELS = ('window', 'graph', '2d', '3d', 'explorer', 'parameters', 'library', 'console')
# Dock titles change with content ("dwarf_trimsheet", "Blend"), but their object names are stable. On screen the
# parameters' reads "Blend - PROPERTIES", or "PARAMETERS" while nothing is in it, as after a start (Designer 16.1.2)
_PANEL_AREAS = {
    'explorer': 'areaA_',
    'graph': 'areaB_',
    'parameters': 'areaC_',
    '3d': 'areaD_',
    '2d': 'areaE_',
    'console': 'areaF_',
    'library': 'areaG_',
}


def _visible_dock(mw: QtWidgets.QMainWindow, prefix: str) -> QtWidgets.QDockWidget | None:
    for d in mw.findChildren(QtWidgets.QDockWidget):
        if d.objectName().startswith(prefix) and d.isVisible():
            return d
    return None


def _3d_dock(mw: QtWidgets.QMainWindow) -> QtWidgets.QDockWidget:
    """The 3D View's dock; refused when it isn't visible, or not built yet: Designer builds its menu bar and viewport
    once a graph is opened (REVIEW.md HLP-115)."""
    dock = _visible_dock(mw, _PANEL_AREAS['3d'])
    if dock is None:
        raise RuntimeError(
            'the 3D View panel is not visible in Designer'
            + (" (it's showing its Home screen; open_graph closes it)" if _home_screen() is not None else '')
        )
    if not dock.findChildren(QtWidgets.QMenuBar):
        raise RuntimeError("the 3D view isn't built yet: Designer builds it once a graph is opened (open_graph)")
    return dock


def _3d_render(mw: QtWidgets.QMainWindow) -> QtGui.QImage:
    """The 3D view's render, a QImage. The 3D view is GPU-drawn, so a QWidget.grab() of its viewport is leftover black
    or grey blocks, varying between calls. Use the view's own Camera > 'Copy Render to Clipboard' (the renderer's image,
    never screen pixels; its last frame while Designer's window is off screen: shot3d.py), then put back what Qt can
    copy of the user's clipboard: its text; the rest may be lost (DECISIONS.md, the user's choice). On macOS the text is
    then handed over to the pasteboard (mac_window.py, _MacWindow.hand_over_clipboard). The render is read once the clipboard
    says it changed (its dataChanged), at most RENDER_LIMIT."""
    app = _qt_app()
    dock = _3d_dock(mw)
    bars = dock.findChildren(QtWidgets.QMenuBar)
    if not bars:
        raise RuntimeError('3D View menu bar not found')
    # Keep Python references alive: Designer rebuilds these menus and stale wrappers raise
    keep: list[QtGui.QAction | QtWidgets.QMenu] = []
    copy_action = None
    for top in list(bars[0].actions()):
        if top.text().replace('&', '') != 'Camera':
            continue
        menu = _menu(top)  # the Camera menu
        keep += [top, menu]
        menu.aboutToShow.emit()  # menus are populated lazily
        app.processEvents()
        for action in menu.actions():
            if action.text().replace('&', '') == 'Copy Render to Clipboard':
                copy_action = action
                keep.append(action)
    if copy_action is None:
        raise RuntimeError("3D View has no 'Camera > Copy Render to Clipboard' action")

    clipboard = app.clipboard()
    mac = _mac_window(mw)
    original = clipboard.mimeData()
    saved = [(fmt, original.data(fmt)) for fmt in original.formats()] if original is not None else []  # None: none
    put = [False]

    def put_back() -> None:  # a QMimeData of its own each time: the clipboard takes it, and frees the one before
        backup = QtCore.QMimeData()
        for fmt, data in saved:
            backup.setData(fmt, data)
        clipboard.setMimeData(backup)
        if mac is not None:  # the pasteboard's at once, not Designer's to hand over when asked (REVIEW.md HLP-181)
            mac.hand_over_clipboard()
        put[0] = True

    try:
        try:
            clipboard.clear()
            copy_action.trigger()
            _until(lambda: not clipboard.image().isNull(), RENDER_LIMIT, [clipboard.dataChanged])
            image = clipboard.image()
            if image.isNull():
                raise RuntimeError('the 3D view did not produce a render (is a material shown?)')
            return image
        finally:
            put_back()
            app.processEvents()
    except BaseException:
        # the plugin raises an abort at a traced line, then stops tracing; landed on the `finally`'s first line, it
        # skipped the put-back. Here, untraced, it is put back unless it was: at worst twice, the same text (REVIEW.md
        # HLP-171)
        if not put[0]:
            put_back()
        raise


def _graph_view(mw: QtWidgets.QMainWindow) -> QtWidgets.QGraphicsView | None:
    """The graph editor's node view (a QGraphicsView in the graph dock; its scene coordinates
    are graph units), or None. The dock's title bar and toolbars are not part of it. The
    caller keeps `mw` (the main window) referenced while using the view, or PySide reports
    its wrappers as already deleted."""
    dock = _visible_dock(mw, _PANEL_AREAS['graph'])
    if dock is None:
        return None
    views = [v for v in dock.findChildren(QtWidgets.QGraphicsView) if v.isVisible()]

    def area(view: QtWidgets.QGraphicsView) -> int:
        return view.width() * view.height()

    return max(views, key=area) if views else None


def _computed_shown(engine: _Engine, limit: float) -> str:
    """As a shot of a panel of COMPUTING begins: when Designer's engine is computing (an edit's run), waits for the
    run's end, at most `limit` s, a safety net (_Engine.idle), then lets Designer run its events for LATE_CHANGES, the
    panels' changes after the run's end (the module docstring). Returns what the shot says of it: COMPUTED_SHOT, or
    STILL_COMPUTING_SHOT when the run went on past `limit`, with no LATE_CHANGES then; '' when the engine was idle, which
    adds no wait (the user's choice for the 3D shot, 2026-11-28: "Wait until done")."""
    if not engine.busy():
        return ''
    if not engine.idle(limit):
        return STILL_COMPUTING_SHOT % limit
    _settle(LATE_CHANGES)
    return COMPUTED_SHOT


def _panel_widget(mw: QtWidgets.QMainWindow, panel: str) -> QtWidgets.QWidget:
    """The widget save_screenshot grabs for `panel`, as Designer shows it now: the main window `mw` for 'window', the
    graph editor's node view for 'graph' (its dock when it has none), else the panel's dock. Refused when the panel is
    unknown or not shown."""
    if panel == 'window':
        return mw
    prefix = _PANEL_AREAS.get(panel)
    if prefix is None:
        raise RuntimeError('unknown panel %r; use one of %s' % (panel, ', '.join(PANELS)))
    dock = _visible_dock(mw, prefix)
    if dock is None:
        if _home_screen() is not None:
            raise RuntimeError('Designer is showing its Home screen, which hides the panels; open_graph closes it')
        raise RuntimeError('panel %r is not visible in Designer (open it via the Windows menu)' % panel)
    return (_graph_view(mw) or dock) if panel == 'graph' else dock


def save_screenshot(panel: str, out_path: str) -> None:
    """Render one of Designer's own widgets to PNG with QWidget.grab(); not the 3D view, which shoot_3d renders.
    Screen/window grabs are deliberately not used: on macOS they copy whatever
    covers Designer, i.e. other apps. 'graph' is the node view alone, without the dock's
    title bar and toolbars. A shot of a panel of COMPUTING that finds Designer's engine computing waits for its render
    first (_computed_shown), ENGINE_LIMIT at most, and says so after the grab."""
    mw = _main_window()
    if panel == '3d':
        raise RuntimeError("the 3D view is shot by shoot_3d, which puts Designer's window on screen first (shot3d.py)")
    widget = _panel_widget(mw, panel)  # refused before any wait
    computed = _computed_shown(_Engine(mw), ENGINE_LIMIT) if panel in COMPUTING else ''
    _qt_app().processEvents()
    if computed:
        # picked again once the wait has ended, as the editor's graph the line names is read then: the user may turn to
        # another graph's tab meanwhile (REVIEW.md HLP-346)
        widget = _panel_widget(mw, panel)
    pixmap = widget.grab()
    if not pixmap.save(out_path):
        raise RuntimeError('could not save screenshot')
    if panel in OF_THE_EDITOR:
        print("Shot: the graph in Designer's editor is " + _shown_as(_ui().getCurrentGraph()))
    if computed:
        print(computed)
