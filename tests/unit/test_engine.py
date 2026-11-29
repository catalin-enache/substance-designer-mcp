"""Designer's engine, read from the status bar's progress widget (designer_helpers/engine.py): whether it is computing,
and the wait for its run's end, which the 3D shot waits on after an edit (shot3d.py; ROADMAP item 83). The live
self-test re-measures the widget (editor_panels_and_fit's engine fact)."""

import time
import types
from collections.abc import Callable, Sequence
from types import SimpleNamespace
from typing import TYPE_CHECKING, NoReturn

import pytest

from conftest import no_wait

if TYPE_CHECKING:  # for the checker only: the type the faked helpers give; PySide6 is faked at run time
    from designer_helpers.engine import _Engine


@pytest.fixture
def helpers(faked_helpers: types.ModuleType) -> types.ModuleType:
    return faked_helpers


class Progress:
    """The status bar's Alg::Gui::ProgressWidget, faked: its label, whose text is `texts`' next one at each read (the
    last one again once they run out). `filters` holds its event filters."""

    def __init__(self, *texts: str) -> None:
        self.texts = list(texts)
        self.filters: list[object] = []
        self.metaObject = lambda: SimpleNamespace(className=lambda: 'Alg::Gui::ProgressWidget')

    def _text(self) -> str:
        return self.texts.pop(0) if len(self.texts) > 1 else self.texts[0]

    def findChildren(self, kind: object) -> list[SimpleNamespace]:  # its label, the one child read
        return [SimpleNamespace(text=self._text)]

    def installEventFilter(self, spy: object) -> None:
        self.filters.append(spy)

    def removeEventFilter(self, spy: object) -> None:
        self.filters.remove(spy)


def window(helpers: types.ModuleType, progress: Progress | None, name: str = 'main-statusBar') -> SimpleNamespace:
    """Designer's main window, faked: its status bar, of object name `name`, holds a label of its own, then
    `progress`."""
    other = SimpleNamespace(metaObject=lambda: SimpleNamespace(className=lambda: 'QLabel'))
    bar = SimpleNamespace(findChildren=lambda kind: [other] + ([progress] if progress is not None else []))
    qt = helpers.QtWidgets
    return SimpleNamespace(findChild=lambda kind, found: bar if kind is qt.QStatusBar and found == name else None)


def engine(helpers: types.ModuleType, progress: Progress | None, name: str = 'main-statusBar') -> '_Engine':
    made: _Engine = helpers._Engine(window(helpers, progress, name))
    return made


@pytest.mark.parametrize(
    'text, busy',
    [('', False), ('Cooking...', True), ('Rendering outputs...', True), ('Rendering cache...', True)],
)
def test_the_engine_is_busy_while_the_progress_label_says_what_it_does(
    helpers: types.ModuleType, text: str, busy: bool
) -> None:
    # measured (engine.py): empty at rest, each step of a run said in turn, emptied at its end
    assert engine(helpers, Progress(text)).busy() is busy


def waits_for_nothing(helpers: types.ModuleType) -> None:
    """The engine's two waits, the label's and the run of Designer's events, each failing the test if called (REVIEW.md
    TST-1077: the drain, left on PySide6's fake, ran unseen)."""
    vars(helpers)['_until'] = no_wait

    def drained(limit: float) -> NoReturn:
        raise AssertionError("a run of Designer's events")

    vars(helpers)['_drained'] = drained


def test_a_status_bar_without_the_progress_widget_reads_as_idle_and_waits_for_nothing(
    helpers: types.ModuleType,
) -> None:
    # another version of Designer: the shot goes on as before the wait
    waits_for_nothing(helpers)
    read = engine(helpers, None)
    assert read.busy() is False and read.idle(30.0) is True


def test_a_window_without_the_status_bar_reads_as_idle_and_waits_for_nothing(helpers: types.ModuleType) -> None:
    waits_for_nothing(helpers)
    read = engine(helpers, Progress('Cooking...'), 'another-statusBar')
    assert read.busy() is False and read.idle(30.0) is True


def test_an_idle_engine_waits_for_nothing(helpers: types.ModuleType) -> None:
    waits_for_nothing(helpers)
    assert engine(helpers, Progress('')).idle(30.0) is True


@pytest.mark.parametrize(
    'texts, waits, ended',
    [
        # the run's end: the label emptied, and still empty once Designer's main thread has handled its events
        (('Rendering outputs...', 'Rendering cache...', ''), ['label 30', 'drained 1'], True),
        # an edit made during a run cuts it short: the label empties for a few ms, and the next pass has begun by the
        # time Designer's main thread has handled its events; that pass's end is waited for too (measured, engine.py)
        (
            ('Rendering outputs...', '', 'Cooking...', 'Rendering outputs...', ''),
            ['label 30', 'drained 1', 'label 30', 'drained 1'],
            True,
        ),
        # the run going on past the limit, a safety net
        (('Rendering outputs...', 'Rendering cache...'), ['label 30'], False),
    ],
    ids=['the run ends', 'a gap between two passes', 'the run never ends'],
)
def test_a_busy_engine_is_waited_for_on_the_labels_changes_and_designers_events_within_the_limit(
    helpers: types.ModuleType, texts: tuple[str, ...], waits: list[str], ended: bool
) -> None:
    # measured: the widget's LayoutRequest comes at each change of the label, its emptying at the run's end included,
    # which the bar's valueChanged doesn't say. At a gap the next pass began before Designer's main thread waited for
    # events again, at a run's end the label was still empty then (engine.py; REVIEW.md HLP-339: AGAIN, a second after
    # each emptying, was taken whole at every run's end). The run of Designer's events has DRAIN_CAP, 1 s, as its
    # limit, checked between events, then the label decides alike: with the GPU Pathtracer drawing on screen, the main
    # thread didn't wait for events in 3 of 5, and the drain ran to the shot's limit, which then said Designer was
    # still computing (REVIEW.md HLP-343; the user's choice, 2026-11-29: "1 s, listed")
    progress = Progress(*texts)
    made: list[tuple[object, tuple[str, ...]]] = []
    waited: list[str] = []

    def event_signal(watched: Progress, kinds: Sequence[str], seen: object = None) -> SimpleNamespace:
        spy = SimpleNamespace(fired='its LayoutRequest')
        watched.installEventFilter(spy)
        made.append((watched, tuple(kinds)))
        return spy

    def until(state: Callable[[], bool], limit: float, signals: Sequence[str] = ()) -> bool:
        assert list(signals) == ['its LayoutRequest'] and len(progress.filters) == 1
        waited.append('label %g' % round(limit, 1))
        return any(state() for _ in range(5))

    def drained(limit: float) -> None:
        assert len(progress.filters) == 1
        waited.append('drained %g' % round(limit, 1))

    vars(helpers)['_event_signal'] = event_signal
    vars(helpers)['_until'] = until
    vars(helpers)['_drained'] = drained
    vars(helpers)['_unwatch'] = lambda watched, spy: watched.removeEventFilter(spy)
    assert helpers.DRAIN_CAP == 1.0
    assert engine(helpers, progress).idle(30.0) is ended
    assert made == [(progress, ('LayoutRequest',))]  # one spy for every wait
    assert waited == waits
    assert progress.filters == []  # the spy removed, the run ended or not


def test_a_gap_waits_within_what_is_left_of_the_limit(
    helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    # the net covers every pass: each wait is limited to what is left of it, the run of Designer's events to
    # DRAIN_CAP too
    progress = Progress('Rendering outputs...', '', 'Cooking...', 'Rendering outputs...', '')
    now = [100.0]  # monotonic()
    taken = iter([28.0, 0.5, 0.8, 0.0])  # how long each wait takes
    limits: list[float] = []

    def drained(limit: float) -> None:
        limits.append(round(limit, 1))
        now[0] += next(taken)

    def until(state: Callable[[], bool], limit: float, signals: Sequence[str] = ()) -> bool:
        drained(limit)
        return any(state() for _ in range(5))

    vars(helpers)['_event_signal'] = lambda watched, kinds, seen=None: SimpleNamespace(fired='its LayoutRequest')
    vars(helpers)['_until'] = until
    vars(helpers)['_drained'] = drained
    vars(helpers)['_unwatch'] = lambda watched, spy: None
    monkeypatch.setattr(time, 'monotonic', lambda: now[0])
    assert engine(helpers, progress).idle(30.0) is True
    assert limits == [30.0, 1.0, 1.5, 0.7]
