"""What the checks of Designer's engine run in Designer (checks.py), inline with the helpers' text: its progress label
read from the status bar as Designer shows it, not through the tool's own reader (designer_helpers/engine.py), the 3D
view's paints and renders and the 2D view's images around an edit's run, Designer waited for at rest, and a plain 3D
or 2D shot spied on. The 2D view's rest goes through the tool's own wait, the premise its fact checks. The renders and
images are saved to files, which the checks compare."""

from textwrap import dedent

from test_all_tools.editor_panels_and_fit.printed import Printed

# the status bar's progress widget and its label; prints the label as the snippet begins (AT_ONCE)
_LABEL_READ = dedent("""
    mw = _main_window()
    status = mw.findChild(QtWidgets.QStatusBar, 'main-statusBar')
    progress = [
        w for w in status.findChildren(QtWidgets.QWidget) if w.metaObject().className() == 'Alg::Gui::ProgressWidget'
    ][0]
    label = progress.findChildren(QtWidgets.QLabel)[0]
    print('AT_ONCE=%r' % label.text())
    keep = [mw, status, progress, label]
""")

# _LABEL_READ, and a spy on the widget's LayoutRequest events, which come at each change of the label, its emptying
# included (changes)
_LABEL = _LABEL_READ + dedent("""
    changes = _event_signal(progress, ('LayoutRequest',))
""")

# _LABEL, and the 3D view watched (frames), marked as the snippet begins (start)
_PROGRESS = _LABEL + dedent("""
    dock = _3d_dock(mw)
    viewport = _viewport(dock)
    keep.append(dock)
    frames = _frames_of(mw, viewport)
    start = frames.mark()
""")

# Designer at rest: Designer's window on screen as a 3D shot puts it, the label waited for empty. When the label was
# busy as the snippet began, the 3D view is then waited for its restart since then and its settle (_Frames.settled).
# Empty then, the look putting the window on screen waits for the view at rest (_Frames.shown), and the settle would
# wait its NO_RESTART whole for a restart that doesn't come (REVIEW.md TST-1079). The render saved to PATH when given.
# Prints whether the label emptied (IDLE). With PUT False, Designer's window is left as it is, for a check that put it
# on screen itself: _on_screen's look made a window the check left transparent opaque, in front of the user's windows
# (REVIEW.md TST-1082)
_AT_REST = _PROGRESS + dedent("""
    busy = label.text() != ''
    try:
        with _on_screen(mw, frames) if PUT else contextlib.nullcontext():
            idle = _until(lambda: label.text() == '', 60.0, [changes.fired])
            if busy:
                frames.settled(start)
            if PATH:
                _3d_render(mw).save(PATH)
    finally:
        _unwatch(progress, changes)
        frames.close()
    print('IDLE=%r' % idle)
""")

# right after an edit: the label read as the job begins (AT_ONCE); then Designer's window on screen as a 3D shot puts
# it, a render saved to BUSY, the label waited for empty, each text it showed recorded (LABELS), then the 3D view for
# its restart since the job began and its settle (SETTLED, _Frames.settled), a render saved to DONE. The view's count
# read at each paint by a spy of the snippet's own (COUNTS), and how many it had read as the label emptied (END)
_EDIT_RUN = _PROGRESS + dedent("""
    vlabels = viewport.findChildren(QtWidgets.QLabel)
    keep += vlabels
    read = []
    paints = _event_signal(viewport, ('Paint',), lambda kind: read.append(_samples([l.text() for l in vlabels])))
    seen = [label.text()]

    def label_now():
        if label.text() != seen[-1]:
            seen.append(label.text())
        return seen[-1]

    try:
        with _on_screen(mw, frames):
            label_now()
            _3d_render(mw).save(BUSY)
            idle = _until(lambda: label_now() == '', 60.0, [changes.fired])
            end = len(read)
            settled = frames.settled(start)
            _3d_render(mw).save(DONE)
    finally:
        _unwatch(viewport, paints)
        _unwatch(progress, changes)
        frames.close()
    print('IDLE=%r' % idle)
    print('LABELS=%r' % seen)
    print('COUNTS=%r' % read)
    print('END=%r' % end)
    print('SETTLED=%r' % settled)
""")

# Designer at rest, seen from the 2D View panel (dock2d): the panel grabbed to BUSY first when given, as the job
# begins; then the panel shot's own wait for the engine's run (designer_helpers/screenshots.py, _computed_shown: the
# engine's wait, then LATE_CHANGES for the panels' changes after the run; no wait when the label is empty already), and
# the panel grabbed to PATH when given. Prints whether the run ended (IDLE)
_AT_REST_2D = _LABEL_READ + dedent("""
    dock2d = _visible_dock(mw, _PANEL_AREAS['2d'])
    keep.append(dock2d)
    if BUSY:
        dock2d.grab().save(BUSY)
    rest_limit = 60.0
    idle = _computed_shown(_Engine(mw), rest_limit) != STILL_COMPUTING_SHOT % rest_limit
    if PATH:
        dock2d.grab().save(PATH)
    print('IDLE=%r' % idle)
""")

# Designer's engine at rest, its label alone: waited for empty. Prints whether it emptied (IDLE)
LABEL_IDLE = _LABEL + dedent("""
    try:
        idle = _until(lambda: label.text() == '', 60.0, [changes.fired])
    finally:
        _unwatch(progress, changes)
    print('IDLE=%r' % idle)
""")

# right after edits: each text the progress label showed, read at each of its LayoutRequests (LABELS), and, each time it
# emptied, its text once Designer's main thread had handled the events it had (designer_helpers/waits.py, _drained:
# the engine's own wait for that) (DRAINED): busy again at a gap between two passes, empty at the run's end, where
# the snippet stops
GAPS = _LABEL + dedent("""
    seen = [label.text()]

    def look(kind):
        if label.text() != seen[-1]:
            seen.append(label.text())

    looks = _event_signal(progress, ('LayoutRequest',), look)
    drained = []
    try:
        while _until(lambda: label.text() == '', 60.0, [changes.fired]):
            _drained(60.0)
            drained.append(label.text())
            if drained[-1] == '':
                break
    finally:
        _unwatch(progress, looks)
        _unwatch(progress, changes)
    print('LABELS=%r' % seen)
    print('DRAINED=%r' % drained)
""")

# a plain shot of PANEL, as screenshot_designer takes it (shoot_3d, or save_screenshot), saved to PATH, each read of
# Designer's engine recorded (READ): busy() as it returned, and 'waited' for a wait for its run
# (designer_helpers/engine.py, _Engine)
_IDLE_SHOT = dedent("""
    _real_engine = _Engine
    read = []

    class _Engine(_real_engine):  # the shot's: it looks the name up as it begins
        def busy(self):
            read.append(super().busy())
            return read[-1]

        def idle(self, limit):
            read.append('waited')
            return super().idle(limit)

    if PANEL == '3d':
        shoot_3d(PATH)
    else:
        save_screenshot(PANEL, PATH)
    print('READ=%r' % read)
""")


# a plain 3D shot's wait for Designer's run (designer_helpers/shot3d.py, _computed, shoot_3d's first step), then a
# render saved to PATH, with Designer's window left as it is: shoot_3d's look would make a window the check left
# transparent opaque, in front of the user's windows (REVIEW.md TST-1082). Each wait on the 3D view's frames the wait
# made recorded (WAITS: its limit in s, whether what it waited for came, and whether the view was off screen as it
# ended), then what the wait said
_COMPUTED_SHOT = dedent("""
    mw = _main_window()
    dock = _3d_dock(mw)  # held: without, the viewport's wrapper went stale (shot3d.py)
    frames = _frames_of(mw, _viewport(dock))
    waits = []
    real_until = frames.until

    def until(state, limit):
        came = real_until(state, limit)
        waits.append((limit, came, frames.off_screen()))
        return came

    frames.until = until
    try:
        said = _computed(_Engine(mw), frames, ENGINE_LIMIT)
        _3d_render(mw).save(PATH)
    finally:
        frames.close()
    print(said)
    print('WAITS=%r' % waits)
""")


# a shot of the 2D View panel, as screenshot_designer('2d') takes it (save_screenshot), saved to PATH, the limit in s of
# each run of Designer's events the engine's wait made recorded (DRAINS; designer_helpers/waits.py, _drained)
_DRAINED_SHOT = dedent("""
    _real_drained = _drained
    drains = []

    def _drained(limit):  # the engine's wait's: it looks the name up as it runs
        drains.append(round(limit, 3))
        _real_drained(limit)

    save_screenshot('2d', PATH)
    print('DRAINS=%r' % drains)
""")


# Sets the 3D view's renderer to __NAME__ through its Renderer menu, then waits for the 3D View panel's title to end with
# it (`<mesh> - <renderer>`: scene3d.py), SETTLE_LIMIT at most. Prints the title (RENDERER=...)
_RENDERER = dedent("""
    mw = _main_window()
    dock = _3d_dock(mw)
    bar = dock.findChildren(QtWidgets.QMenuBar)[0]
    keep = [mw, dock, bar]
    _menu_action(bar, keep, 'Renderer', __NAME__).trigger()
    _until(lambda: dock.windowTitle().endswith(' - ' + __NAME__), SETTLE_LIMIT, [dock.windowTitleChanged])
    print('RENDERER=%r' % dock.windowTitle())
""")


def set_renderer(name: str) -> str:
    """The snippet setting the 3D view's renderer to `name`, as its Renderer menu lists it (_RENDERER)."""
    return _RENDERER.replace('__NAME__', repr(name))


def at_rest(path: str | None = None, put: bool = True) -> str:
    """_AT_REST, saving its render to `path` when given, Designer's window put on screen unless `put` is False."""
    return 'PATH = %r\nPUT = %r\n' % (path, put) + _AT_REST


def edit_run(busy: str, done: str) -> str:
    """_EDIT_RUN, saving its renders to `busy` and `done`."""
    return 'BUSY = %r\nDONE = %r\n' % (busy, done) + _EDIT_RUN


def at_rest_2d(path: str | None = None, busy: str | None = None) -> str:
    """_AT_REST_2D, grabbing the 2D View panel to `busy` as the job begins and to `path` at rest, each when given."""
    return 'BUSY = %r\nPATH = %r\n' % (busy, path) + _AT_REST_2D


def computed_shot(path: str) -> str:
    """_COMPUTED_SHOT, a 3D shot saved to `path`."""
    return 'PATH = %r\n' % path + _COMPUTED_SHOT


def drained_shot(path: str) -> str:
    """_DRAINED_SHOT, a 2D shot saved to `path`."""
    return 'PATH = %r\n' % path + _DRAINED_SHOT


def idle_shot(path: str, panel: str = '3d') -> str:
    """_IDLE_SHOT, a shot of `panel`, saved to `path`."""
    return 'PATH = %r\nPANEL = %r\n' % (path, panel) + _IDLE_SHOT


def restarts(counts: Printed, end: Printed) -> tuple[int, int] | None:
    """_EDIT_RUN's COUNTS read: the restarts of the 3D view's count before the label emptied, at index `end` (END), and
    after it, each a count below 8 and below the count read before it; None when COUNTS isn't a list or END an index
    of it."""
    if not (isinstance(counts, list) and isinstance(end, int) and 0 <= end <= len(counts)):
        return None
    restarted = []
    before: int | None = None
    for n in counts:
        restarted.append(isinstance(n, int) and n < 8 and (before is None or n < before))
        if isinstance(n, int):
            before = n
    return sum(restarted[:end]), sum(restarted[end:])
