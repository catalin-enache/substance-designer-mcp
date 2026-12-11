"""Designer's engine, read from its status bar (_Engine): whether it is computing, and a wait for its run's end. The
shots of the 3D view, the 2D view, the graph and the window read it as they begin (shot3d.py, screenshots.py). After an
edit, Designer recomputes the graph and redraws the 3D view a moment later, so a shot taken right after it showed the
material from before the edit (ROADMAP item 83). The 2D view, the graph's thumbnails and the window did the same
(screenshots.py).

Measured on macOS in Designers an agent started, in English (2026-11-28). The graph: a Uniform Color at 4096 px into
four Pixel Processors of 48 samples each, into two outputs on the 3D view's mesh, a run of about 6.6 s after an edit
of its colour by apply_edits. Opaque on screen in 20 runs, transparent in front as a 3D shot puts it in 20, and hidden
in 13. Of the hidden ones, 3 were brought on screen as the job after the edit began, and 10 stayed off screen until the
run had ended: so 43 ran on screen and 10 off. Ten of the opaque, ten of the transparent and the ten kept off screen
ran under load: three other Designers running self-test categories, and four processes taking a core each. The self-test's editor_panels_and_fit re-measures the label, the view's restart and the renders, in its engine
fact.

- The main window's status bar (object name main-statusBar) holds an Alg::Gui::ProgressWidget: a QLabel and a
  QProgressBar. At rest the label is empty. A run sets it to "Cooking...", "Linking...", "Rendering outputs..." and
  "Rendering cache..." in turn, the bar's valueChanged firing at each step. At the run's end it empties the label with
  no valueChanged. A LayoutRequest event on the widget came at each change of the label, its emptying included, with
  Designer hidden too.
- An apply_edits that changes an output starts a run as its job ends: the label read "Cooking..." 3 ms after the job's
  end in 5 runs of 7, 32 and 93 ms after it in the other two. In those two the next job began after the cook, which
  holds Designer's main thread (0.2 s). At the start of the job right after apply_edits' reply, the label was busy in
  73 of 73: a one-line job began 26 to 34 ms after the reply (20 jobs), a 3D shot's 72 to 165 ms after it (53). An edit
  that changes nothing started no run: the label stayed empty (2 of 2).
- The label didn't empty before the run's end: every change of it logged, in 12 runs of 12. An edit made inside a job
  that then ran Designer's events itself (a wait in the job) ran the engine twice, the label empty for 26 ms between
  the two runs (2 of 2).
- The label empties between two runs, too, when an edit comes while a run goes on: the run is cut short, the label
  empties for 4 to 37 ms, then a new pass begins ("Cooking..."). Seen after two apply_edits back to back (7 of 7), and
  after an apply_edits right after open_graph of a graph being computed (2 of 2), each change of the label logged
  (probes, 2026-11-28; REVIEW.md HLP-338: a wait for the label empty alone ended in that gap, and the shot showed the
  image from before the last edit). The self-test's editor_panels_and_fit re-measures it in its gap fact.
- Nothing of the progress widget tells that gap from a run's end as the label empties (33 of 33, REVIEW.md HLP-339).
  Nor does a marker posted to Designer's event queue then, a QTimer.singleShot(0): at a gap, posted as the bar reset
  it fired with the label still empty, 24 of 24, and posted as the wait woke on the LayoutRequest, 4 of 12.
- Designer's main thread tells them. From the emptying to the next pass's "Cooking...", it went on handling events:
  the event dispatcher's first aboutToBlock came after "Cooking..." at every gap (36 of 36: 24 after two edits, 6 after
  three, 6 after an edit right after open_graph; 5 to 57 ms long where timed). At a run's end it came with the label
  empty (60 of 60: after one edit, the last of two or three, and open_graph; 0.4 to 43 ms after the emptying where
  timed). Measured 2026-11-29, Designer hidden, under load: two other Designers running self-test categories and six
  processes taking a core each, the load average 9 to 11 on 10 cores (probes, 2026-11-29). The self-test's gap fact
  re-measures it after two edits.
- A 3D view that keeps drawing keeps Designer's main thread from waiting for events. With the GPU Pathtracer and
  Designer's window on screen, the view accumulates on after the run's end: a drain from the label's emptying, limited
  to 10 s, reached the limit in 3 of 5 single edits, 35 to 255 paints during it (REVIEW.md HLP-343, a runner's probe,
  2026-11-29). With the Rasterizer on screen, the drain ended within the accumulation, 0.02 to 0.73 s (10 of 10), and
  read the gap busy (5 of 5). The self-test's editor_panels_and_fit checks a 2D shot right after an edit with the GPU
  path tracer drawing, the renderer Designer 16.0.7 named GPU Pathtracer.
  With the GPU Pathtracer on screen, some gaps lasted seconds. Of 10 gaps, each after two edits back to back, 7 lasted
  0.019 to 0.158 s and 3 lasted 3.38 to 3.51 s. Through each long gap, Designer's main thread held the drain's loop. The
  drain's limit is checked between events, not a deadline: in each of the 10 pairs, the first drain, limited to 1 s, ran
  3.4 to 4.0 s. It returned with the label busy, the next pass begun, so the cap held: idle(30.0) returned at the last
  pass's end in 15 of 15 (the 10 pairs and 5 single edits). Measured with Designer's window transparent in front, under
  load: two other Designers running self-test categories and six busy processes, the load average 7 to 12.5 (a runner's
  probe, 2026-11-29).
- An interrupted run didn't leave the label busy for good, in the three cases probed: the label stayed busy to the
  run's end, then emptied by itself within about 10 s of the interruption, and stayed empty, in 3 runs of 3 for each
  case. The cases: a second colour edit mid-run (a new pass, emptied at its end), open_graph of another graph mid-run,
  and the graph's outputs deleted mid-run. A probe measured it (2026-11-28), Designer hidden, the label read every
  100 ms through the bridge, which misses the gap above.
- An edit isn't the only start of a run: open_graph of a graph never computed set the label to "Rendering outputs..."
  for 3.56 s on that graph, a shot's put-back relink of it didn't (a runner's probe, once, 2026-11-28). So the shot's
  line names no cause (shot3d.COMPUTED; REVIEW.md HLP-337).
- Every open_graph made the label read "Cooking..." during the open, on the progress widget's LayoutRequest, of graphs
  opened before too (22 of 22). A render stage ("Rendering outputs...") followed where Designer rendered: the
  category's graph opened again, its run ended within the open (1 of 1), and VIEW3D_SLOW, still rendering as
  open_graph returned (4 of 4). Fast graphs (256 px) and VIEW3D_PLAIN read "Cooking..." alone, then empty (17 of 17).
  Under load, a 2D shot right after a fast graph's open, which found Designer idle, matched one 3 s later (13 of 13;
  two other Designers running self-test categories and six busy processes, the load average 5.6 to 12). Probes,
  2026-11-29, Designer hidden. So the label doesn't tell an open of a graph computed already, and open_graph waits for
  nothing (screenshots.py; REVIEW.md HLP-348, HLP-349).
- What the 3D view did meanwhile: frames3d.py.

So busy() reads the label as it is. idle() waits for it to empty, woken by the widget's LayoutRequest, then runs
Designer's events until its main thread waits for more (waits._drained) or DRAIN_CAP, a limit checked between events,
has passed, and reads the label again: busy again, it is the gap above, and the next pass's end is waited for too. All
within a limit, a safety net. A status bar without the widget (another version of Designer) reads as idle, so the shot
goes on as it did before this wait.
"""

from .core import QtWidgets, _children_of_class
from .waits import _drained, _event_signal, _until, _unwatch

STATUS_BAR = 'main-statusBar'  # the main window's status bar, by its object name
PROGRESS = 'Alg::Gui::ProgressWidget'  # the engine's progress in it: a label and a bar
# s at most a shot waits for the run of Designer's engine it finds as it begins (_Engine.idle), a safety net: a shot
# with nothing set up (2D, graph, window or 3D), and a 3D shot with a set-up. Each is half the bridge's limit for the
# call (server_tools/views.py: 60 s, 120 s with a set-up), so that the shot returns, saying Designer was still
# computing, before the bridge ends it
ENGINE_LIMIT = 30.0
ENGINE_LIMIT_SET_UP = 60.0
# s, a limit checked between events, on the run of Designer's events the wait makes once the label empties
# (_Engine.idle, waits._drained), as a 3D view that keeps drawing on screen (the GPU Pathtracer's) keeps the main thread
# from waiting for events; past it the label decides, busy the next pass, empty the run's end. With Designer hidden, the
# gaps between two passes lasted 5 to 57 ms under load. The GPU Pathtracer's gaps on screen, and why the cap holds
# through them: the module docstring. A time, the user's exception (the user, 2026-11-29: "1 s, listed";
# .claude/rules/waits.md)
DRAIN_CAP = 1.0


class _Engine:
    """Designer's engine, read from the progress widget of the status bar of Designer's main window `mw` (the module
    docstring)."""

    def __init__(self, mw: QtWidgets.QMainWindow) -> None:
        bar = mw.findChild(QtWidgets.QStatusBar, STATUS_BAR)
        found = _children_of_class(bar, PROGRESS) if bar is not None else []
        self._widget = found[0] if found else None
        labels = self._widget.findChildren(QtWidgets.QLabel) if self._widget is not None else []
        self._label = labels[0] if labels else None

    def busy(self) -> bool:
        """Whether the engine is computing: the progress widget's label says what it does. False without the
        widget."""
        return self._label is not None and self._label.text() != ''

    def idle(self, limit: float) -> bool:
        """Waits for the engine's run to end, at most `limit` s, a safety net: the label emptied, and still empty once
        Designer's main thread has handled the events it had (_drained), or after DRAIN_CAP when a view that keeps
        drawing keeps it busy. A label busy again then is the next pass of a run an edit cut short, and its end is
        waited for too. Woken by the widget's LayoutRequest events, which come at each change of the label. Returns
        whether the run ended, False when the limit came with the label busy; True at once when it isn't busy."""
        import time

        widget = self._widget
        if widget is None or not self.busy():
            return True
        end = time.monotonic() + limit

        def left() -> float:
            return max(0.0, end - time.monotonic())

        spy = _event_signal(widget, ('LayoutRequest',))
        try:
            while _until(lambda: not self.busy(), left(), [spy.fired]):
                # ended by Designer's main thread, at the cap or at the limit's end: the label decides in each case
                _drained(min(DRAIN_CAP, left()))
                if not self.busy():
                    return True
            return False
        finally:
            _unwatch(widget, spy)
