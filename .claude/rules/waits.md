---
paths:
  - "mcp_server/**/*.py"
  - "plugin/**/*.py"
  - "client/**/*.py"
  - "examples/**/*.py"
  - "tests/**/*.py"
  - "scripts/**/*.py"
  - "designer_preferences.py"
---

# Waiting for Designer, Qt or the OS

(AGENTS.md, Working on this project, points here.)

**Wait for callbacks, never for measured times.** Code that waits for Designer, Qt or the OS waits for the callback
that says the thing happened. That covers the tools, the helpers and the tests, for things like a window shown, the 3D
view drawn, a menu open or a process gone. A callback can be a Qt signal, an event seen by an event filter, or a
notification of the API.
- **Hunt for one** when you don't know of any, before writing a wait. Look at the object's signals, at the events an
  event filter logs as the thing happens, at what its widgets show (a label, a count), and at the API.
- **Poll the state every 100 ms** only where no callback exists.
- **Give either wait a limit,** so it ends if the callback never comes. The limit is a safety net, never the time the
  wait is expected to take.
- **Never wait a time measured here:** no fixed sleep, and no margin after a state. Another machine, or the same one
  under another load, takes longer or shorter.
- **The exceptions the user chose** (the user, 2026-11-20):
  - the 30 ms between two jobs, `WAKE_DELAY_MS` in the plugin, for which no callback was found (DECISIONS.md, "No job
    starts sooner than 30 ms after the one before ended");
  - the 300 ms before an older plugin's quit closes Designer's windows, where no reply callback exists to wait on
    (`mcp_server/designer_helpers/quit.py`; REVIEW.md SRV-151);
  - the 0.5 s and 1 s the self-test's click and window-under facts wait after a window is shown or its look is set,
    before they read what macOS reports: they time macOS's covered state on purpose
    (`tests/test_all_tools/editor_panels_and_fit/window_states.py`; REVIEW.md TST-412);
  - LATE_CHANGES, the 2 s a shot of the 2D view, the graph or the window lets Designer run its events once the engine's
    run it waited for has ended (`mcp_server/designer_helpers/screenshots.py`). It covers only a run the shot finds: a
    2D shot right after an `open_graph` that waited out its render showed the previous graph's 2D image 1 of 39 under
    load, 0 of 52 without (REVIEW.md HLP-348, HLP-349). Under load, the graph's thumbnails changed 0.24 to 0.26 s after
    the run's end (14 of 14), and the 2D view's image after `open_graph` 34 to 616 ms after it (37 of 42 opens). Nothing
    measured at the run's end says either is coming (the module's docstring). The user chose the 2 s on 2026-11-29,
    about three times the slowest. It was AGAIN before, the engine's 1 s for the gap between two passes, which also
    covered these changes (REVIEW.md HLP-339, HLP-340). Since 2026-11-29 the gap's wait ends on Designer's main thread,
    which tells a gap from a run's end, or at DRAIN_CAP (below).
  - DRAIN_CAP, a limit of 1 s, checked between events, on the run of Designer's events the engine's wait makes once the
    progress label empties, before it reads the label again (`mcp_server/designer_helpers/engine.py`). The event
    dispatcher's aboutToBlock ends it sooner. With Designer hidden, at a gap the next pass had begun by then (36 of 36),
    and at a run's end the label was still empty (60 of 60). Those gaps lasted 5 to 57 ms under load. A 3D view that
    keeps drawing on screen keeps the main thread from waiting for events: with the GPU Pathtracer, a drain limited to
    10 s reached its limit in 3 of 5 edits (REVIEW.md HLP-343). Past the cap the label decides: busy is the next pass,
    empty the run's end. The GPU Pathtracer's gaps on screen, and why the cap holds through them: the module's
    docstring. The user chose it on 2026-11-29.
  - NO_RESTART, the 1 s a step of the 3D view's set-up waits for the view to restart before taking the step as one that
    changed nothing (`mcp_server/designer_helpers/frames3d.py`). Under load, the view's first UpdateRequest came 5 to
    228 ms after a step that restarted it. A marker posted to Designer's event queue and the event dispatcher's
    aboutToBlock came first in 39 to 42 of 42 such steps on screen and 19 of 19 hidden, so nothing tells a step that
    changed nothing at once (the module's docstring). The user chose it on 2026-11-29.
  - the 1 s each retake of an identical 3D render waits for the view's next frame (`_Frames.next_frame`, NO_RESTART as
    its limit; `mcp_server/designer_helpers/shot3d.py`, RETAKES). The next frame's UpdateRequest comes as a step's
    does: mid-accumulation it came after a posted marker in 15 of 20, with it in 5, and after aboutToBlock in 6, 17 to
    211 ms later, so nothing tells a view that draws no more at once (the module's docstring). The user chose it on
    2026-11-29.

Measuring what Designer does in each case still comes first (AGENTS.md, Start with the tests): what happens, not how
long it takes.
