"""The helpers' side of screenshot_designer('3d', ...) (designer_helpers/view3d.py and scene3d.py), with sd and
PySide6 faked: what is checked before anything changes, what an error says was set, the graph's row found before its
context menu opens there, what the timers do while that menu runs, Designer's menus of a mesh's materials and of a
material's channels answered, and the set-up through the 3D view's state file: the camera, the mesh, the tiling, the
environment and the shader model written in its loads and put back with the user's view, a mesh file of the user's own
framed by Designer's Frame first, the backup, the relinks and the channels an earlier graph fed cleared; and the 3D
view as text. The live self-test checks the 3D view itself (editor_panels_and_fit, facts)."""

import math
import os
import re
import shutil
import sys
import types
from collections.abc import Callable, Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Literal, NoReturn, Unpack, cast
from unittest import mock

import pytest
from selftest_fakes import fresh

import designer_helpers
from conftest import (
    FIXTURES,
    FakeOutput,
    View3dOptions,
    held_by,
    held_overridden,
    mapped,
    over_two,
    overridden_as,
    with_added_material,
    with_materials,
)

if TYPE_CHECKING:  # for the checker only: the types the faked helpers take; sd and PySide6 are faked at run time
    from PySide6 import QtCore, QtGui, QtWidgets
    from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph

    from designer_helpers import state3d
    from designer_helpers.core import Kept
    from designer_helpers.state3d import Pose, StateField, StateFields
else:  # the part as a module of its own: the URL of a mesh file as the set-up writes it, whatever the system
    state3d = designer_helpers.standalone('state3d')

# a state file a fresh Designer saved, edited by hand (test_selftest_state_file.py)
SAVED = Path(FIXTURES, 'state_file.sbsscn').read_text(encoding='utf-8')


def showing(path: str) -> str:
    """The fixture's state, its mesh the file `path`, by the URL the set-up writes (state3d._mesh_id: a Windows path's
    backslashes encoded; REVIEW.md TST-999)."""
    return SAVED.replace('<id>Rounded Cube</id>', '<id>%s</id>' % state3d._mesh_id(path))


USERS = showing('/Users/u/box.fbx')  # a mesh of the user's own, by URL


class MenuWindow:
    """_MacWindow of a menu, faked: what was done to the menu's own window, in the menu's `native`."""

    def __init__(self, menu: 'Menu') -> None:
        self.menu = menu

    def windows(self, every: bool) -> list[int]:
        return [7]

    def hold(self, window: int) -> None:
        self.menu.native.append('hold')

    def set_appearance(self, window: int, opacity: float, through: bool) -> None:
        self.menu.native.append('look %g %s' % (opacity, through))

    def let_go(self, window: int) -> None:
        self.menu.native.append('let go')


@pytest.fixture
def helpers(faked_helpers: types.ModuleType, tmp_path: Path, temp: Path) -> types.ModuleType:
    """The helpers faked, Designer's version folder in `tmp_path` (`16.0`), where its state file goes."""
    module = faked_helpers
    vars(module)['_process_events'] = lambda n=10: None
    vars(module)['_settle'] = lambda seconds: None
    vars(module)['_MacWindow'] = MenuWindow
    os.makedirs(tmp_path / '16.0')
    vars(module)['_version_folder'] = lambda: str(tmp_path / '16.0')
    qt('QtCore').QDir.tempPath.return_value = str(temp)
    return module


@pytest.fixture
def temp(tmp_path: Path) -> Path:
    """The system's temp folder, as Designer's Qt gives it: the textures a set-up keeps go there."""
    folder = tmp_path / 'temp'
    os.makedirs(folder)
    return folder


def qt(name: str) -> mock.MagicMock:
    """The faked PySide6 module `name` (QtCore, QtWidgets...), as the helpers import it: an attribute of the one fake
    every sd and PySide6 module is (conftest)."""
    return cast(mock.MagicMock, getattr(sys.modules['PySide6'], name))


class Index:
    """A model index: a parent chain ending at an invalid root."""

    def __init__(self, parent: 'Index | None' = None) -> None:
        self._parent = parent

    def parent(self) -> 'Index':
        return self._parent if self._parent is not None else Index.ROOT

    def isValid(self) -> bool:
        return self is not Index.ROOT

    ROOT: 'Index'


Index.ROOT = Index()


def _tree(row: Index, under: Index | None = None, inside: bool = True) -> SimpleNamespace:
    """The Explorer's tree: `under` is the row its point falls on (row by default), `inside` whether that point is in
    view. The row's point is only in view once scrolled to."""
    point = SimpleNamespace(name='the middle of the row')
    away = SimpleNamespace(name='out of view, not scrolled to')
    tree = SimpleNamespace(scrolled=[])
    tree.scrollTo = tree.scrolled.append
    tree.visualRect = lambda index: SimpleNamespace(center=lambda: point if index in tree.scrolled else away)
    tree.viewport = lambda: SimpleNamespace(rect=lambda: SimpleNamespace(contains=lambda at: inside and at is point))
    tree.indexAt = lambda at: row if under is None else under
    tree.point = point
    return tree


def test_a_graphs_row_is_scrolled_into_view_before_its_point_is_read(helpers: types.ModuleType) -> None:
    row = Index(Index())
    tree = _tree(row)
    assert helpers._row_point(tree, row, 'g') is tree.point
    assert tree.scrolled == [row]


@pytest.mark.parametrize('under, inside', [(Index(), True), (None, False)], ids=['another row there', 'out of view'])
def test_a_point_that_isnt_on_the_graphs_row_is_refused(
    helpers: types.ModuleType, under: Index | None, inside: bool
) -> None:
    # the menu opens for the row under the point: another graph's outputs would go on the mesh
    row = Index(Index())
    with pytest.raises(RuntimeError, match="graph g's row isn't showing in the Explorer"):
        helpers._row_point(_tree(row, under, inside), row, 'g')


SEPARATOR = '---'  # a Menu's entry given so is a separator


class Menu:
    """The Explorer's context menu, its entries `texts` (SEPARATOR: a separator). `closed_as_faded`: something else closes it as the fade makes it transparent, before
    its action is picked (the live check does so: popups.closed_early). `on_trigger` runs as an action is triggered,
    as Designer's menu of the mesh's materials runs its own loop then (_asks)."""

    def __init__(
        self, *texts: str, disabled: tuple[str, ...] = (), raising: bool = False, closed_as_faded: bool = False
    ) -> None:
        self.triggered: list[str] = []
        self.closed = False
        self.closed_as_faded = closed_as_faded
        self.opacity_at_trigger: float | None = None
        self.opacity: float | None = None  # what setWindowOpacity set last
        self.opacities: list[float] = []  # each opacity setWindowOpacity set, in order
        self.native: list[str] = []  # what was done to its own window through _MacWindow (MenuWindow)
        self.flags: list[tuple[QtCore.Qt.WindowType, bool]] = []  # what its window's setFlag set
        self.on_trigger: Callable[[], None] = lambda: None

        def trigger(t: str) -> None:
            if raising:
                raise KeyboardInterrupt('an abort landing in the trigger')
            self.opacity_at_trigger = self.opacity
            self.triggered.append(t)
            self.on_trigger()

        self._actions = [
            SimpleNamespace(
                text=lambda t=t: '' if t == SEPARATOR else t,
                isEnabled=lambda t=t: t not in disabled,
                isSeparator=lambda t=t: t == SEPARATOR,
                trigger=lambda t=t: trigger(t),
                menu=lambda: None,
            )
            for t in texts
        ]

    def actions(self) -> list[SimpleNamespace]:
        return self._actions

    def objectName(self) -> str:  # the Explorer's menu has none
        return ''

    def close(self) -> None:
        self.closed = True

    def isVisible(self) -> bool:
        return not self.closed

    def windowOpacity(self) -> float:
        return 1.0 if self.opacity is None else self.opacity

    def setWindowOpacity(self, opacity: float) -> None:
        self.opacity = opacity
        self.opacities.append(opacity)
        if self.closed_as_faded:
            self.closed = True

    def windowHandle(self) -> SimpleNamespace:
        return SimpleNamespace(setFlag=lambda flag, on: self.flags.append((flag, on)))


VIEW = 'View Outputs In 3D View'


class Materials(Menu):
    """Designer's menu of the mesh's materials, `materialSelectionMenu`, which View Outputs In 3D View opens as it runs on
    a mesh of several: an entry per material. A key event sent to it (Return, the tests check) picks the entry made
    active and closes it, as measured (REVIEW.md HLP-312); `stuck`: it picks nothing and stays open. The menu's
    opacity as each key event came is recorded in `opacities_at_key` (_outputs_applied): made transparent before its
    pick (REVIEW.md TST-1040)."""

    def __init__(self, *names: str, stuck: bool = False) -> None:
        super().__init__(*names)
        self.stuck = stuck
        self.active: SimpleNamespace | None = None
        self.picked: list[str] = []  # the entries picked
        self.opacities_at_key: list[float | None] = []  # what setWindowOpacity had set as each key event came

    def objectName(self) -> str:
        return 'materialSelectionMenu'

    def setActiveAction(self, action: SimpleNamespace) -> None:
        self.active = action

    def key(self) -> None:
        if not self.stuck and self.active is not None:
            self.picked.append(self.active.text())
            self.closed = True


PANORAMA = 'Latitude/Longitude Panorama'  # Designer's menu of the channels' last entry (view3d.PANORAMA)


class Channels(Materials):
    """Designer's menu of a material's channels, which View Outputs In 3D View opens as it runs on a graph of one output:
    `materialSelectionMenu` on a mesh of one material, listing the shader model's channels, then a separator and
    PANORAMA (measured 2026-11-28); with `submenu`, a material's submenu of Nested on a mesh of several, with no object
    name, listing the channels alone (measured: facts' check of the menu). Return picks the entry made active and
    closes it, and the Nested menu it is a submenu of; `stuck`: it picks nothing."""

    def __init__(self, *channels: str, stuck: bool = False, submenu: bool = False) -> None:
        super().__init__(*channels, *(() if submenu else (SEPARATOR, PANORAMA)), stuck=stuck)
        self.submenu = submenu
        self.parent: Menu | None = None  # the Nested menu it is a submenu of

    def objectName(self) -> str:
        return '' if self.submenu else super().objectName()

    def key(self) -> None:
        super().key()
        if self.closed and self.parent is not None:
            self.parent.closed = True


class Wrapper:
    """Another Python wrapper of a menu: what a QAction's menu() gave of a material's submenu, the menu
    activePopupWidget() gives once it opened, but not the same Python object (measured 2026-11-28: one C++ pointer)."""

    def __init__(self, menu: Menu) -> None:
        self._menu = menu

    def __getattr__(self, name: str) -> object:
        return getattr(self._menu, name)


class Nested(Materials):
    """Designer's `materialSelectionMenu` for a graph of one output on a mesh of several materials: each material a
    submenu of its channels (Channels, `submenu`), then a separator and PANORAMA (measured 2026-11-28); an entry's
    menu() gives its submenu's Wrapper. Return on a material opens its submenu, by `opens`, this menu staying open; on another entry
    it picks it, as Materials does."""

    def __init__(self, submenus: dict[str, Channels]) -> None:
        super().__init__(*submenus, SEPARATOR, PANORAMA)
        self.submenus = submenus
        for action, name in zip(self._actions, [*submenus, SEPARATOR, PANORAMA], strict=True):
            action.menu = lambda name=name: Wrapper(self.submenus[name]) if name in self.submenus else None
        self.opens: Callable[[Menu], None] = lambda menu: None
        self.opened: list[str] = []  # the materials whose submenu Return opened

    def key(self) -> None:
        submenu = self.submenus.get(self.active.text()) if self.active is not None else None
        if submenu is None:
            super().key()
            return
        self.opened.append(cast(SimpleNamespace, self.active).text())
        submenu.parent = self
        self.opens(submenu)


def test_the_pick_looks_again_until_the_menu_opens_then_triggers_the_action(helpers: types.ModuleType) -> None:
    pick = helpers._MenuPick(VIEW, None)
    menu = Menu('Open', '&View Outputs In 3D View', 'Compute Outputs')
    assert pick.pick(None) is False  # not open yet: its timer starts again
    assert pick.pick(menu) is True
    assert menu.triggered == ['&View Outputs In 3D View'] and menu.closed
    assert pick.failure('g', held=False) is None


def test_the_menu_is_made_transparent_once_it_opens(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-134: a popup above every window, it showed for 240 ms during a shot otherwise invisible
    pick = helpers._MenuPick(VIEW, None)
    menu = Menu(VIEW)
    assert pick.fade(None) is False  # not open yet: its timer starts again
    assert pick.fade(menu) is True and menu.opacity == 0.0
    assert menu.triggered == [] and not menu.closed  # the pick's, still to come


@pytest.mark.parametrize('platform', ['darwin', 'win32'])
def test_the_menu_made_transparent_lets_clicks_through_on_macos(
    helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch, platform: str
) -> None:
    # the user's choice (DECISIONS.md): a click the user makes at its place goes to the window under it, as through
    # Designer's window; measured on macOS only
    monkeypatch.setattr(sys, 'platform', platform)
    menu = Menu(VIEW)
    assert helpers._MenuPick(VIEW, None).fade(menu) is True
    through = (qt('QtCore').Qt.WindowType.WindowTransparentForInput, True)
    assert menu.flags == ([through] if platform == 'darwin' else [])


def test_a_popup_open_before_the_menu_isnt_made_transparent(helpers: types.ModuleType) -> None:
    users = Menu('Cut', VIEW)
    pick = helpers._MenuPick(VIEW, users)
    assert pick.fade(users) is False and users.opacity is None and users.flags == []


def test_a_popup_open_before_the_menu_isnt_taken_for_it(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-109: a menu of the user's, open as the job runs
    users = Menu('Cut', VIEW)
    pick = helpers._MenuPick(VIEW, users)
    assert pick.pick(users) is False
    assert not users.closed and users.triggered == []


def test_a_menu_without_the_action_is_closed_and_said(helpers: types.ModuleType) -> None:
    pick = helpers._MenuPick(VIEW, None)
    menu = Menu('Open', 'Rename')
    pick.pick(menu)
    assert menu.closed and menu.triggered == []
    assert pick.failure('g', held=False) == "the Explorer's menu for graph g had no 'View Outputs In 3D View'"


def test_a_disabled_action_isnt_triggered_and_is_said(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-110
    pick = helpers._MenuPick(VIEW, None)
    menu = Menu('Open', VIEW, disabled=(VIEW,))
    pick.pick(menu)
    assert menu.closed and menu.triggered == []
    assert pick.failure('g', held=False) == "the Explorer's menu for graph g had 'View Outputs In 3D View' disabled"


def test_the_menu_is_closed_even_when_the_trigger_raises(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-108: an abort (cancel, timeout) landing in the pick; an open menu holds the job
    pick = helpers._MenuPick(VIEW, None)
    menu = Menu(VIEW, raising=True)
    with pytest.raises(KeyboardInterrupt):
        pick.pick(menu)
    assert menu.closed


def test_a_menu_that_never_opened_is_said(helpers: types.ModuleType) -> None:
    pick = helpers._MenuPick(VIEW, None)
    pick.pick(None)
    assert pick.failure('g', held=False) == "the Explorer's menu for graph g didn't open"


def test_a_menu_closed_before_its_pick_isnt_looked_in_and_is_said(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-146, HLP-147: closed by something else once open, before its action was picked
    pick = helpers._MenuPick(VIEW, None)
    menu = Menu(VIEW)
    menu.close()
    assert pick.pick(menu) is True  # its timer stops looking
    assert menu.triggered == [] and pick.closed
    assert pick.failure('g', held=False) == "the Explorer's menu for graph g closed before its action was picked"


def test_a_failure_in_every_try_says_how_many(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-147: the menu is opened again when it closed before its pick, MENU_TRIES times at most
    pick = helpers._MenuPick(VIEW, None)
    pick.pick(None)
    assert pick.failure('g', held=False, tries=3) == "the Explorer's menu for graph g didn't open, in each of 3 tries"


def test_a_menu_the_guard_closed_after_the_action_is_a_failure(helpers: types.ModuleType) -> None:
    # a second menu (Designer asking which channel) holds the job until the guard closes it, unanswered
    pick = helpers._MenuPick(VIEW, None)
    pick.pick(Menu(VIEW))
    assert pick.failure('g', held=True) == (
        "a menu was still open 5 s after 'View Outputs In 3D View' (Designer asking something more?), and was closed "
        'unanswered'
    )


def test_the_guard_closes_the_popups_above_the_one_open_before_and_runs_no_python(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-108: an abort is dropped in a Python slot, so the guard is C callables only; HLP-109: it leaves a
    # popup open before (the user's) alone. Popups whose close() is C too, so any Python frame would be the guard's
    import functools

    closed: list[str] = []
    users = SimpleNamespace(close=functools.partial(closed.append, 'users'))
    popups = [SimpleNamespace(close=functools.partial(closed.append, name)) for name in ('second', 'menu')]
    active = iter([*popups, users, users]).__next__  # what activePopupWidget() returns, call after call
    guard = helpers._popup_closer(active, users)
    frames: list[str] = []
    previous = sys.gettrace()
    sys.settrace(lambda frame, event, arg: frames.append(frame.f_code.co_name))
    try:
        guard()
    finally:
        sys.settrace(previous)
    assert closed == ['second', 'menu'] and frames == []


def test_the_guard_closes_at_most_five_popups(helpers: types.ModuleType) -> None:
    # a popup refusing to close stays the active one: the guard doesn't loop on it
    closes: list[str] = []
    stuck = SimpleNamespace(close=lambda: closes.append('close'))
    active = iter([stuck] * 50 + [None]).__next__
    helpers._popup_closer(active, None)()
    assert len(closes) == 5


class Timer:
    """A QTimer: started, stopped, never firing by itself; `run` is what its timeout was connected to. `aborted`: its
    start raises, as an abort landing there would."""

    def __init__(self, aborted: bool = False, parent: 'QtCore.QObject | None' = None) -> None:
        self.active = False
        self.aborted = aborted
        self.parent = parent
        self.run: Callable[[], object] = lambda: None
        self.timeout = SimpleNamespace(connect=lambda run: setattr(self, 'run', run))
        self.starts: list[int] = []  # each start's interval, in ms

    def setSingleShot(self, single: bool) -> None:
        pass

    def start(self, after: int) -> None:
        if self.aborted:
            raise KeyboardInterrupt('an abort as the timer starts')
        self.active = True
        self.starts.append(after)

    def stop(self) -> None:
        self.active = False

    def isActive(self) -> bool:
        return self.active


def _outputs_applied(
    helpers: types.ModuleType,
    send_event: Callable[[list[Timer]], None],
    aborted_start: int | None = None,
    timers: list[Timer] | None = None,
    materials: Sequence[str] = (),
    usages: Sequence[str] | None = None,
) -> str | None:
    """_apply_outputs on a faked Explorer, each menu's run being `send_event(timers)`; the timers it makes go in
    `timers`, two a try (the look, the guard), the one numbered `aborted_start` raising as it starts. `materials` are
    the materials the outputs go on when Designer asks which. The graph has two outputs, or one of `usages` when given.
    Returns what _apply_outputs returns: the channel a one-output graph's output went to."""
    made: list[Timer] = [] if timers is None else timers

    def new_timer(parent: 'QtCore.QObject | None' = None) -> Timer:
        made.append(Timer(aborted=len(made) == aborted_start, parent=parent))
        return made[-1]

    def sent(
        to: object, event: object
    ) -> None:  # the context menu's event to the tree, or a key to a menu of materials, its opacity then recorded
        if isinstance(to, Materials):
            to.opacities_at_key.append(to.opacity)
            to.key()
        else:
            send_event(made)

    qt('QtCore').QTimer.side_effect = new_timer
    qt('QtWidgets').QApplication.sendEvent.side_effect = sent
    qt('QtWidgets').QApplication.activePopupWidget.return_value = None
    vars(helpers)['_row_point'] = lambda tree, row, graph: 'the point'
    tree = SimpleNamespace(selectionModel=lambda: SimpleNamespace(selectedRows=lambda: [Index()]), viewport=mock.Mock())
    outputs = [FakeOutput('baseColor'), FakeOutput('roughness')] if usages is None else [FakeOutput(*usages)]
    graph = SimpleNamespace(getIdentifier=lambda: 'g', getUrl=lambda: 'pkg:///g', getOutputNodes=lambda: outputs)
    return cast(str | None, helpers._apply_outputs(tree, graph, [], materials))


def _menus(*menus: 'Menu | None') -> None:
    """The popups open as each try begins (none), then as its look runs: `menus`, one a try (None: none opened)."""
    qt('QtWidgets').QMenu = Menu
    qt('QtWidgets').QApplication.activePopupWidget.side_effect = [x for menu in menus for x in (None, menu)]


def _asking(timers: list[Timer], *tries: tuple[Menu, Menu]) -> None:
    """Each try's popups: none as it begins, then the Explorer's menu as its look runs, then, once its action is
    triggered, Designer's menu of the mesh's materials, in that action's own loop (measured: REVIEW.md HLP-312). That
    loop runs the try's look again if it was started again since it was first started, as a single-shot timer started
    again fires there."""
    qt('QtWidgets').QMenu = Menu
    qt('QtWidgets').QApplication.activePopupWidget.side_effect = [
        x for explorers, materials in tries for x in (None, explorers, materials)
    ]

    def loop() -> None:
        if len(timers[-2].starts) > 1:
            timers[-2].run()

    for explorers, _ in tries:
        explorers.on_trigger = loop


def _in_designer(timers: list[Timer], *tries: tuple[Menu, Menu]) -> Callable[[list[Timer]], None]:
    """Each try's popups as Designer opens them, the top one open the active popup: the try's Explorer menu as its
    event is sent (the send_event returned), then once its action is triggered, Designer's menu asking the material or
    the channel, and a Nested menu's submenu as Return opens it. The action's own loop runs the try's look each time
    it was started again, as a single-shot timer started again fires there."""
    popups: list[Menu] = []
    qt('QtWidgets').QMenu = Menu
    qt('QtWidgets').QApplication.activePopupWidget.side_effect = lambda: next(
        (menu for menu in reversed(popups) if menu.isVisible()), None
    )
    left = list(tries)

    def loop() -> None:
        for _ in range(10):  # a look started again more often fails the test: the timers' checks
            if not timers[-2].active:
                return
            timers[-2].active = False
            timers[-2].run()

    def asks(menu: Menu) -> Callable[[], None]:
        def opened() -> None:
            popups.append(menu)
            if isinstance(menu, Nested):
                menu.opens = popups.append
            loop()

        return opened

    def send_event(made: list[Timer]) -> None:
        explorers, second = left.pop(0)
        explorers.on_trigger = asks(second)
        popups.append(explorers)
        made[-2].run()

    return send_event


def _looked(timers: list[Timer]) -> None:
    """A try's menu run: its look, the first of its two timers."""
    timers[-2].run()


@pytest.mark.parametrize('menu_run', ['returns', 'raises', 'aborted as the guard starts'])
def test_every_timer_is_stopped_whatever_the_menu_does(helpers: types.ModuleType, menu_run: str) -> None:
    # REVIEW.md TST-316: a timer left running would later pick from, close or fade a menu of the user's; HLP-112: an
    # abort landing as a timer starts, the ones before it already running
    def send_event(timers: list[Timer]) -> None:
        if menu_run == 'raises':
            raise KeyboardInterrupt('an abort as the menu runs')

    timers: list[Timer] = []
    aborted = 1 if menu_run == 'aborted as the guard starts' else None
    with pytest.raises((RuntimeError, KeyboardInterrupt)):  # returning without a menu: it didn't open
        _outputs_applied(helpers, send_event, aborted, timers)
    tries = helpers.MENU_TRIES if menu_run == 'returns' else 1  # an abort isn't tried again
    assert len(timers) == 2 * tries and not any(t.active for t in timers)


def test_the_timers_go_with_the_function_whatever_runs_of_its_finally(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-118: an abort landing on the finally's first line skips the stops; the timers' parent, made for
    # this call and held by its frame alone, takes them with it (the live designer fact: editor_panels_and_fit)
    timers: list[Timer] = []
    with pytest.raises(RuntimeError):  # no menu: it didn't open
        _outputs_applied(helpers, lambda made: None, timers=timers)
    assert [t.parent for t in timers] == [qt('QtCore').QObject.return_value] * (2 * helpers.MENU_TRIES)


def test_a_menu_the_guard_had_to_close_is_a_failure(helpers: types.ModuleType) -> None:
    # REVIEW.md TST-326: the guard's timer has run (no longer active) as the menu's loop ends
    def send_event(timers: list[Timer]) -> None:
        _looked(timers)  # the menu open: picked
        timers[-1].active = False

    _menus(Menu(VIEW))
    with pytest.raises(RuntimeError, match="a menu was still open 5 s after 'View Outputs In 3D View'"):
        _outputs_applied(helpers, send_event)


def test_the_menu_is_made_transparent_and_picked_as_soon_as_it_opens(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-134: transparent as it opens; HLP-147: its action is there at the first look (measured), so it is
    # picked then too, leaving nothing the time to close the menu before
    menu = Menu(VIEW)
    _menus(menu)
    _outputs_applied(helpers, _looked)
    assert menu.opacity_at_trigger == 0.0 and menu.triggered == [VIEW] and menu.closed


def test_the_look_starts_at_once_and_the_guard_after_menu_guard(helpers: types.ModuleType) -> None:
    # REVIEW.md TST-406: the look at once, so the menu is transparent as it opens; the guard after MENU_GUARD
    timers: list[Timer] = []
    with pytest.raises(RuntimeError):  # no menu: it didn't open
        _outputs_applied(helpers, lambda made: None, timers=timers)
    assert [t.starts for t in timers] == [[0], [helpers.MENU_GUARD]] * helpers.MENU_TRIES


def test_the_look_looks_again_until_the_menu_opens_then_stops(helpers: types.ModuleType) -> None:
    # REVIEW.md TST-406
    menu = Menu(VIEW)
    timers: list[Timer] = []

    def send_event(made: list[Timer]) -> None:
        made[0].run()  # no popup open yet
        made[0].run()  # the menu open

    qt('QtWidgets').QMenu = Menu
    qt('QtWidgets').QApplication.activePopupWidget.side_effect = [None, None, menu]  # before the menu, two looks
    _outputs_applied(helpers, send_event, timers=timers)
    assert menu.opacities[0] == 0.0 and menu.triggered == [VIEW]
    # started again while the action ran, as Designer may ask which material then (REVIEW.md HLP-312), then stopped
    assert timers[0].starts == [0, 0, 0] and not timers[0].active


def test_a_menu_closed_before_its_pick_is_opened_again(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-147: something closed the menu before its action was picked, and the whole shot was refused
    first, second = Menu(VIEW, closed_as_faded=True), Menu(VIEW)
    _menus(first, second)
    _outputs_applied(helpers, _looked)
    assert first.triggered == [] and second.triggered == [VIEW]


def test_a_menu_that_didnt_open_is_opened_again(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-147: closed before the look saw it, a menu is one that didn't open
    menu = Menu(VIEW)
    _menus(None, menu)
    _outputs_applied(helpers, _looked)
    assert menu.triggered == [VIEW]


@pytest.mark.parametrize('platform', ['darwin', 'win32'])
def test_a_menu_closed_before_its_pick_in_every_try_is_said_so_and_each_window_gets_its_look_back(
    helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch, platform: str
) -> None:
    # REVIEW.md HLP-146: made transparent and click-through at once, then closed by something else before the pick.
    # "didn't open" was said, and on macOS its window stayed so: the Explorer deletes the menu as it closes, and its
    # window was kept. Off macOS nothing was measured: only transparent, nothing held. HLP-147: tried again each time
    monkeypatch.setattr(sys, 'platform', platform)
    menus = [Menu(VIEW, closed_as_faded=True) for _ in range(helpers.MENU_TRIES)]
    _menus(*menus)
    with pytest.raises(
        RuntimeError,
        match="the Explorer's menu for graph g closed before its action was picked, in each of %d tries"
        % helpers.MENU_TRIES,
    ):
        _outputs_applied(helpers, _looked)
    for menu in menus:
        assert menu.native == (['hold', 'look 1 False', 'let go'] if platform == 'darwin' else [])
        assert not menu.triggered


def test_a_menu_without_the_action_isnt_opened_again(helpers: types.ModuleType) -> None:
    # Designer's answer, not something closing the menu: the same in every try
    _menus(Menu('Open', 'Rename'), Menu(VIEW))
    with pytest.raises(RuntimeError, match=r"the Explorer's menu for graph g had no 'View Outputs In 3D View'$"):
        _outputs_applied(helpers, _looked)


@pytest.mark.skipif(sys.platform != 'darwin', reason='only macOS holds a window transparent (view3d.py)')
def test_a_menu_picked_has_its_window_given_its_look_back_once_closed(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-146: the shot leaves no window of Designer's transparent, the menu's included
    menu = Menu(VIEW)

    def send_event(timers: list[Timer]) -> None:
        _looked(timers)  # the fade and the pick, which closes the menu
        assert menu.native == ['hold']  # still transparent while it ran

    _menus(menu)
    _outputs_applied(helpers, send_event)
    assert menu.native == ['hold', 'look 1 False', 'let go'] and menu.triggered == [VIEW] and menu.closed


def test_designers_menu_of_the_materials_is_answered_once_per_material(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-312, measured: on a mesh of several materials View Outputs In 3D View opens a menu of Designer's own
    # as it runs, listing them, and nothing answered it; each pick puts the outputs on one, the picks adding up. The
    # user's choice (2026-11-27, "Every material")
    timers: list[Timer] = []
    tries = [(Menu(VIEW), Materials('first', 'second')) for _ in range(2)]
    _asking(timers, *tries)
    _outputs_applied(helpers, _looked, timers=timers)
    assert [materials.picked for _, materials in tries] == [['first'], ['second']]
    assert all(explorers.triggered == [VIEW] and explorers.closed for explorers, _ in tries)
    key = qt('QtGui').QKeyEvent.call_args.args
    assert key[1:] == (qt('QtCore').Qt.Key.Key_Return, qt('QtCore').Qt.KeyboardModifier.NoModifier)
    assert not any(timer.active for timer in timers)


@pytest.mark.parametrize(
    'materials, picked',
    [(['second'], [['second']]), (['other'], [['first'], ['second']]), ([], [['first'], ['second']])],
    ids=['those given', 'none of those given listed: every one', 'none given: every one'],
)
def test_the_outputs_go_on_the_materials_given_that_designers_menu_lists(
    helpers: types.ModuleType, materials: list[str], picked: list[list[str]]
) -> None:
    # a relink puts them back on those that showed them (scene3d.py); on another mesh, none of those is listed
    timers: list[Timer] = []
    tries = [(Menu(VIEW), Materials('first', 'second')) for _ in range(2)]
    _asking(timers, *tries)
    _outputs_applied(helpers, _looked, timers=timers, materials=materials)
    assert [answered.picked for _, answered in tries[: len(picked)]] == picked
    assert [len(explorers.triggered) for explorers, _ in tries] == [1] * len(picked) + [0] * (2 - len(picked))


@pytest.mark.parametrize('platform', ['darwin', 'win32'])
def test_designers_menu_of_the_materials_is_made_transparent_as_it_opens_then_gets_its_look_back(
    helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch, platform: str
) -> None:
    # as the Explorer's (REVIEW.md HLP-134, HLP-146; the user's choice: DECISIONS.md), before its material is picked
    monkeypatch.setattr(sys, 'platform', platform)
    timers: list[Timer] = []
    materials = Materials('only', 'other')
    _asking(timers, (Menu(VIEW), materials), (Menu(VIEW), Materials('only', 'other')))
    _outputs_applied(helpers, _looked, timers=timers)
    through = (qt('QtCore').Qt.WindowType.WindowTransparentForInput, True)
    assert materials.opacities == [0.0] and materials.flags == ([through] if platform == 'darwin' else [])
    assert materials.native == (['hold', 'look 1 False', 'let go'] if platform == 'darwin' else [])
    assert materials.picked == ['only'] and materials.opacities_at_key == [0.0]  # transparent as it was picked


def test_designers_menu_of_the_materials_closed_with_none_picked_is_said_and_closed(helpers: types.ModuleType) -> None:
    # left open, it would hold the job until the guard closed it, the outputs on no material
    timers: list[Timer] = []
    materials = Materials('first', 'second', stuck=True)
    _asking(timers, (Menu(VIEW), materials))
    with pytest.raises(
        RuntimeError,
        match=r"^the Explorer's menu for graph g had 'View Outputs In 3D View' picked, then Designer's menu of the "
        r"mesh's materials \(first, second\) closed with none picked$",
    ):
        _outputs_applied(helpers, _looked, timers=timers)
    assert materials.closed and materials.picked == []


@pytest.mark.parametrize('platform', ['darwin', 'win32'])
def test_the_explorers_menu_found_again_as_the_action_runs_is_neither_faded_nor_picked_again(
    helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch, platform: str
) -> None:
    # REVIEW.md HLP-312, TST-1007: Designer's menu of the materials opens 6 to 17 ms after the action begins (measured),
    # so the look started again finds the Explorer's still the active popup first
    monkeypatch.setattr(sys, 'platform', platform)
    timers: list[Timer] = []
    explorers, materials = Menu(VIEW), Materials('first', 'second')
    qt('QtWidgets').QMenu = Menu
    qt('QtWidgets').QApplication.activePopupWidget.side_effect = [None, explorers, explorers, materials]

    def loop() -> None:  # the action's loop: the look runs while it is started again, twice here
        for _ in range(2):
            if timers[0].active:
                timers[0].active = False  # fired: a single-shot timer started again runs once
                timers[0].run()

    explorers.on_trigger = loop
    _outputs_applied(helpers, _looked, timers=timers, materials=['first'])
    assert explorers.triggered == [VIEW] and explorers.opacities == [0.0] and materials.picked == ['first']
    held = ['hold', 'look 1 False', 'let go'] if platform == 'darwin' else []
    assert explorers.native == held and materials.native == held


def test_another_menu_opening_as_the_action_runs_is_left_to_the_guard(helpers: types.ModuleType) -> None:
    # only Designer's menu of the materials is answered (its object name, measured): a Return in another would trigger
    # an entry of it, where the guard closes it unanswered and the shot says so
    timers: list[Timer] = []
    other = Menu('Something', 'Else')
    _asking(timers, (Menu(VIEW), other))
    _outputs_applied(helpers, _looked, timers=timers)
    assert other.triggered == [] and not other.closed and other.opacities == [0.0]


CHANNELS = ('Ambient Occlusion', 'Base Color', 'Metalness', 'Normal', 'Specular Roughness')  # some of OpenPBR's


def test_a_one_output_graphs_menu_of_the_channels_is_answered_with_the_one_its_usage_names(
    helpers: types.ModuleType,
) -> None:
    # ROADMAP item 79, measured 2026-11-28: on a graph of one output Designer asks which channel shows it, in a menu
    # named as its menu of the materials is; the entry made active, then a Return, picks it
    timers: list[Timer] = []
    channels = Channels(*CHANNELS)
    send_event = _in_designer(timers, (Menu(VIEW), channels))
    assert _outputs_applied(helpers, send_event, timers=timers, usages=['baseColor']) == 'Base Color'
    assert channels.picked == ['Base Color'] and channels.closed
    assert len(timers) == 2 and not any(timer.active for timer in timers)  # one try, the look stopped


@pytest.mark.parametrize(
    'usages, entries, entry',
    [
        (['baseColor'], CHANNELS, 'Base Color'),
        (['BASECOLOR'], ('&Base Color',), '&Base Color'),  # case, spaces and & dropped
        (['roughness'], CHANNELS, 'Specular Roughness'),  # its alias, Designer's own mapping's (CHANNEL_ALIASES)
        (['metalness'], ('Metallic', 'Roughness'), 'Metallic'),  # the alias the other way
        (['roughness'], ('Roughness', 'Specular Roughness'), 'Roughness'),  # its own name before its alias's
        (['diffuse', 'normal'], CHANNELS, 'Normal'),  # an output of two usages: the first a channel takes
        (['diffuse'], CHANNELS, None),
        ([], CHANNELS, None),
    ],
    ids=['by name', 'case', 'alias', 'alias back', 'name first', 'two usages', 'none', 'no usage'],
)
def test_the_channel_is_the_entry_named_after_the_usage_or_its_alias(
    helpers: types.ModuleType, usages: list[str], entries: tuple[str, ...], entry: str | None
) -> None:
    assert helpers._channel_entry(entries, usages) == entry


def test_the_aliases_are_the_pairs_designers_mapping_feeds_one_channel_from(helpers: types.ModuleType) -> None:
    # measured once, 2026-11-28, in a probe, the same under the three shader models; facts' check of the mapping reads
    # it under the mesh's own model. Designer's OpenPBR template gives its outputs both usages of each pair
    pairs = helpers.CHANNEL_ALIASES
    assert len(pairs) == 16 and len({u.lower() for pair in pairs for u in pair}) == 32
    assert ('metallic', 'metalness') in pairs and ('roughness', 'specularRoughness') in pairs


def test_a_usage_no_channel_takes_is_refused_the_menu_closed_naming_the_usages_its_channels_take(
    helpers: types.ModuleType,
) -> None:
    # the user's choice (2026-11-28, "Refuse, naming them"): each channel's usage, and its alias
    timers: list[Timer] = []
    channels = Channels(*CHANNELS)
    send_event = _in_designer(timers, (Menu(VIEW), channels))
    with pytest.raises(
        RuntimeError,
        match=r"^graph g's one output, of usage diffuse, has no channel in the mesh's material: its shader model's "
        r'channels take ambientOcclusion, baseColor, metalness \(metallic\), normal and specularRoughness \(roughness\)$',
    ):
        _outputs_applied(helpers, send_event, timers=timers, usages=['diffuse'])
    assert channels.closed and channels.picked == [] and not any(timer.active for timer in timers)


def test_designers_menu_of_the_channels_closed_with_none_picked_is_said_and_closed(helpers: types.ModuleType) -> None:
    # left open, it would hold the job until the guard closed it
    timers: list[Timer] = []
    channels = Channels(*CHANNELS, stuck=True)
    send_event = _in_designer(timers, (Menu(VIEW), channels))
    with pytest.raises(
        RuntimeError,
        match=r"^the Explorer's menu for graph g had 'View Outputs In 3D View' picked, then Designer's menu of the "
        r"material's 5 channels closed with none picked$",
    ):
        _outputs_applied(helpers, send_event, timers=timers, usages=['baseColor'])
    assert channels.closed and channels.picked == []


def _nested(*materials: str) -> Nested:
    """Designer's menu of a one-output graph's channels on a mesh of `materials`: each a submenu of CHANNELS."""
    return Nested({name: Channels(*CHANNELS, submenu=True) for name in materials})


def test_on_a_mesh_of_several_materials_each_materials_submenu_of_channels_is_answered_once_per_material(
    helpers: types.ModuleType,
) -> None:
    # measured 2026-11-28: Return on a material opens its submenu; the channel picked there puts the output on that
    # material alone, the picks adding up. The user's choice (2026-11-27, "Every material")
    timers: list[Timer] = []
    tries = [(Menu(VIEW), _nested('first', 'second')) for _ in range(2)]
    send_event = _in_designer(timers, *tries)
    assert _outputs_applied(helpers, send_event, timers=timers, usages=['baseColor']) == 'Base Color'
    assert [nested.opened for _, nested in tries] == [['first'], ['second']]
    picked = [{name: sub.picked for name, sub in nested.submenus.items()} for _, nested in tries]
    assert picked == [{'first': ['Base Color'], 'second': []}, {'first': [], 'second': ['Base Color']}]
    assert all(nested.closed for _, nested in tries) and not any(timer.active for timer in timers)


def test_a_relink_answers_the_submenus_of_the_materials_given(helpers: types.ModuleType) -> None:
    # the materials that showed the outputs in the base (scene3d.py), as for a graph of several outputs
    timers: list[Timer] = []
    tries = [(Menu(VIEW), _nested('first', 'second'))]
    send_event = _in_designer(timers, *tries)
    _outputs_applied(helpers, send_event, timers=timers, materials=['second'], usages=['baseColor'])
    assert tries[0][1].opened == ['second'] and tries[0][1].submenus['second'].picked == ['Base Color']


def test_a_materials_submenu_with_no_channel_for_the_usage_is_refused_and_both_menus_closed(
    helpers: types.ModuleType,
) -> None:
    timers: list[Timer] = []
    nested = _nested('first', 'second')
    send_event = _in_designer(timers, (Menu(VIEW), nested))
    with pytest.raises(RuntimeError, match=r"^graph g's one output, of usage diffuse, has no channel"):
        _outputs_applied(helpers, send_event, timers=timers, usages=['diffuse'])
    assert nested.closed and nested.submenus['first'].closed and not any(timer.active for timer in timers)


@pytest.mark.parametrize('platform', ['darwin', 'win32'])
def test_designers_menus_of_the_channels_are_made_transparent_as_they_open_then_get_their_look_back(
    helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch, platform: str
) -> None:
    # as the Explorer's (REVIEW.md HLP-134, HLP-146; the user's choice: DECISIONS.md): the menu of one material's
    # channels, and on several materials the menu of the materials and each submenu
    monkeypatch.setattr(sys, 'platform', platform)
    timers: list[Timer] = []
    flat, nested = Channels(*CHANNELS), _nested('only')
    _outputs_applied(helpers, _in_designer(timers, (Menu(VIEW), flat)), timers=timers, usages=['baseColor'])
    _outputs_applied(helpers, _in_designer(timers, (Menu(VIEW), nested)), timers=timers, usages=['baseColor'])
    through = (qt('QtCore').Qt.WindowType.WindowTransparentForInput, True)
    for menu in (flat, nested, nested.submenus['only']):
        assert menu.opacities == [0.0] and menu.flags == ([through] if platform == 'darwin' else [])
        assert menu.native == (['hold', 'look 1 False', 'let go'] if platform == 'darwin' else [])
        assert menu.opacities_at_key == [0.0]  # transparent before its pick (REVIEW.md TST-1040)


def test_a_graph_of_several_outputs_takes_designers_menu_for_its_materials(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-312: the menu of one name asks the material then, its entries no submenus (measured 2026-11-28 on
    # the OBJ: its two materials alone, no panorama); nothing said of a channel
    timers: list[Timer] = []
    tries = [(Menu(VIEW), Materials('first', 'second')) for _ in range(2)]
    send_event = _in_designer(timers, *tries)
    assert _outputs_applied(helpers, send_event, timers=timers) is None
    assert [materials.picked for _, materials in tries] == [['first'], ['second']]


@pytest.mark.parametrize(
    'listed, materials, wanted',
    [
        (['a', 'b'], ['b', 'c'], ['b']),
        (['a', 'b'], ['c'], ['a', 'b']),
        (['a', 'b'], [], ['a', 'b']),
    ],
    ids=['those listed', 'none listed', 'none given'],
)
def test_the_materials_wanted_are_those_given_designers_menu_lists_else_every_one(
    helpers: types.ModuleType, listed: list[str], materials: list[str], wanted: list[str]
) -> None:
    assert helpers._materials_wanted(listed, materials) == wanted


def _materials_menu(helpers: types.ModuleType, *names: str) -> None:
    menu = SimpleNamespace(
        aboutToShow=mock.Mock(),
        actions=lambda: (
            [SimpleNamespace(text=lambda n=n: n, menu=lambda: object()) for n in names]
            + [SimpleNamespace(text=lambda: 'Add', menu=lambda: None)]
        ),
    )
    vars(helpers)['_menu_action'] = lambda bar, keep, *path: SimpleNamespace(menu=lambda: menu)


def test_override_material_is_read_by_the_materials_name_its_marks_left_out(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-315: set back by name, as the menu lists the materials overridden first (measured 2026-11-27)
    def material(text: str) -> SimpleNamespace:
        override = SimpleNamespace(isCheckable=lambda: True, text=lambda: '&Override Material', name=text)
        model = SimpleNamespace(isCheckable=lambda: True, text=lambda: 'OpenPBR Surface')
        submenu = SimpleNamespace(aboutToShow=mock.Mock(), actions=lambda: [override, model])
        return SimpleNamespace(text=lambda: text, menu=lambda: submenu)

    texts = ['first (overridden)', 'Default (unused) (overridden)', 'second']
    menu = SimpleNamespace(
        aboutToShow=mock.Mock(),
        actions=lambda: [*map(material, texts), SimpleNamespace(text=lambda: 'Add', menu=lambda: None)],
    )
    vars(helpers)['_menu_action'] = lambda bar, keep, *path: SimpleNamespace(menu=lambda: menu)
    found = helpers._overrides(object(), [])
    assert {name: entry.name for name, entry in found.items()} == dict(
        zip(['first', 'Default', 'second'], texts, strict=True)
    )


def test_a_mesh_using_one_material_is_taken(helpers: types.ModuleType) -> None:
    _materials_menu(helpers, '&Default (overridden)')
    helpers._material_checked(object(), [])


def test_a_material_the_mesh_doesnt_use_isnt_counted(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-114: Materials > Add's, as Designer lists it (measured)
    _materials_menu(helpers, 'Default (overridden)', 'Second (unused) (overridden)')
    helpers._material_checked(object(), [])


def test_a_mesh_with_several_materials_is_refused(helpers: types.ModuleType) -> None:
    # each option of the material would set one of them (REVIEW.md TST-315)
    _materials_menu(helpers, 'Body', 'Glass')
    with pytest.raises(
        RuntimeError,
        match=r"^the 3D view's mesh uses 2 materials \(Body, Glass\): tiling=, shader_model= and height_scale= set the "
        'material of a mesh with one$',
    ):
        helpers._material_checked(object(), [])


# an event the set-up's fakes record, by its kind: the menu path, the step or the line it names (REVIEW.md TST-952)
Event = tuple[Literal['between', 'lookup', 'print', 'render', 'trigger', 'wait'], tuple[str, ...]]


class Frames:
    """_Frames, faked: each wait recorded in `events` as ('wait', (what,)), and raising as an abort would at the
    `abort_at`-th (from 1). Designer's event loop (`events_ran`), where a load triggered before happens, runs in each
    settled(), and in until() when its state is false as it starts: until() reads it then and once the loop has run,
    each reading recorded in `states`, and returns the last, or the next of `ends` while there are."""

    def __init__(self, events: list[Event]) -> None:
        self.events = events
        self.settles: list[bool] = []  # what each settled() says, True once they run out
        self.ends: list[bool] = []  # what each until() says, its state's reading once they run out
        self.states: list[list[bool]] = []  # each until()'s readings of its state
        self.limits: list[float] = []  # each until()'s limit
        self.events_ran: Callable[[], None] = lambda: None  # Designer's event loop, run in each wait
        self.abort_at = 0
        self.settle_error = ''  # settled() raising a RuntimeError of this text, when not empty
        self.draws = True  # what drew() says: whether the view was seen drawing on screen since a mark
        self.drew_since: list[list[Event]] = []  # what was recorded since the mark of each drew()
        self.below = ''  # what below_rest() says
        self._waits = 0

    def _wait(self, what: str) -> None:
        self._waits += 1
        if self._waits == self.abort_at:
            raise KeyboardInterrupt('an abort in a wait')
        self.events.append(('wait', (what,)))

    def mark(self) -> int:
        return len(self.events)

    def settled(self, since: int) -> bool:
        self.events_ran()
        if self.settle_error:
            raise RuntimeError(self.settle_error)
        self._wait('settled')
        return self.settles.pop(0) if self.settles else True

    def until(self, state: Callable[[], bool], limit: float) -> bool:
        self._wait('loaded')
        self.limits.append(limit)
        read = [state()]  # before the event loop ran: as the wait starts
        if not read[-1]:
            self.events_ran()
            read.append(state())
        self.states.append(read)
        return self.ends.pop(0) if self.ends else read[-1]

    def below_rest(self) -> str:
        return self.below

    def drew(self, since: int) -> bool:
        self.drew_since.append(self.events[since:])
        return self.draws


# Designer's environment maps, faked, each by the URL the state file names it by: the fixture's map among them
MAPS = {
    'corsica_beach': 'sd-3dview-maps://corsica_beach.exr',
    'panorama_map': 'sd-3dview-maps://panorama_map.hdr',
    'studio': 'sd-3dview-maps://studio.hdr',
}


SAVE, RESET = ('Scene', 'Save Current State As Default'), ('Scene', 'Reset Scene')
# the AOV menu's entries once the view has drawn, as facts' check of them measures them (ROADMAP item 81; REVIEW.md
# TST-1108)
AOVS = tuple(fresh('facts.aov_menu').AOVS)
# an action of the fake's AOV menu that isn't checkable, as a separator or a header would be: no entry (REVIEW.md
# TST-1096)
HEADER = SimpleNamespace(text=lambda: 'AOVs', isCheckable=lambda: False, isChecked=lambda: False)
FRAME = ('Camera', 'Frame')  # Designer's own framing, which a mesh of the user's own takes (scene3d.py)
TORUS = 'sd-3dview-shapes://Torus.FBX'  # the Torus's id in the state file
OWN = (SAVE, RESET)  # the state file's own entries, which every set-up triggers
OPENPBR, USD_MODEL = 'usd::ND_open_pbr_surface_surfaceshader', 'usd::UsdPreviewSurface'  # as the file names them
# where Frame looks at the project's test OBJ, and from how far, in the docked viewport (measured 2026-11-27)
FRAMED = ((0.0, 500.0, 0.0), 1809.924)
FAR = 1e-8 * FRAMED[1]  # how far a camera so far away, as written and read back, is from the one written: alike()
CLEARED = 'the channels of the graph shown before cleared'  # graph='s step before its outputs (scene3d.CLEARED)
BY_DEFAULT = 16  # the tessellation a height scale takes on a mesh of the Scene menu's with none asked
# each option of the material the mesh uses (state3d.PER_MATERIAL)
OF_THE_MATERIAL = [
    pytest.param({'tiling': 2.0}, id='a tiling'),
    pytest.param({'shader_model': 'AdobeStandardMaterial'}, id='a shader model'),
    pytest.param({'height_scale': 3.0}, id='a height scale'),
]


def on_screen(*args: object, **kwargs: object) -> NoReturn:
    """_on_screen and _Screen, faked: Designer's window put on screen, which the set-up and the text never do."""
    raise AssertionError("Designer's window put on screen")


class Graph:
    """A compositing graph, faked: its identifier and its outputs, each of `usages` (none: an output with no usage).
    It stands for SDSBSCompGraph, as the editor's."""

    def __init__(self, name: str, outputs: int = 2, usages: Sequence[str] = ('baseColor',)) -> None:
        self.name, self.outputs, self.usages = name, outputs, usages

    def getIdentifier(self) -> str:
        return self.name

    def getUrl(self) -> str:
        return 'pkg:///' + self.name

    def getOutputNodes(self) -> list[FakeOutput]:
        return [FakeOutput(*self.usages)] * self.outputs

    def compute(self) -> None:
        pass


# the folder of the textures the fixture names, and the pattern of the one a set-up keeps them in (state3d._textures_kept)
RESOURCES = (
    '/tmp/home/Library/Application Support/Adobe/Adobe Substance 3D Designer/16.0/user_view3d_settings_resources'
)
KEPT_TEXTURES = r'(?<=\(file\)\()[^)<]*%s[^)<]*_resources(?=/)' % state3d.STATE_TEXTURES


class Designer:
    """The set-up's Designer, faked: its panels (`hidden` ones not visible), the 3D view's menus (each path looked up
    and each triggered recorded), its environment maps (MAPS), the graph `graph=` names with `outputs` outputs, each
    of `usages`, the editor's graph `editor`, with `editor_outputs`, and its 3D viewport, `viewport` [width, height].
    Its state file: a
    Save writes `state` (the fixture by default) to the default state file, or to `saves_to` (the Default State File
    Designer started with, set since), with a texture in the folder beside it while the view shows a graph's outputs
    (`linked`). Reset Scene raises `load_error` at the load it names (from 1), as Designer would; else Designer loads
    the file once the trigger has returned, in its event loop (a wait's, Frames.events_ran): it records the file in
    `read`, makes it the state as `imported` gives it (a mesh's import maps its own materials), unlinks the view, puts
    the AOV back to Beauty and turns each material's Override Material on. Till then the Scene menu checks no mesh
    (_scene_checked) and the Materials menu lists no material in use (_materials_used), and after it `mesh` (None:
    none, as for a mesh of the user's own) and `in_use`, each Scene menu's read recorded as a lookup of ('Scene',).
    `in_use` left None, the menu lists Default for a mesh the Scene menu lists, else each material the state's table
    maps, by its id (the fixtures' materials are named after their ids).
    Camera > Frame looks at `framed`'s point from its distance, the camera's direction kept. A mesh file's import never
    ends, its materials never listed in use, while `unimportable`. Its 3D panel's title is
    `title`. A graph's outputs applied link it again,
    and turn each material's Override Material on, as the Explorer's View Outputs In 3D View does (REVIEW.md HLP-291,
    measured), a one-output graph's as Base Color. A one-output graph of a usage no channel of CHANNELS takes is
    refused as Designer's menu of them would be (view3d.NO_CHANNEL). Its toolbar has the AOV button while `aov_button`,
    and its AOV menu lists HEADER, an action that isn't checkable, then `aovs`, AOVS at first: no entry while the menu
    isn't filled yet, or under OpenGL. The AOV shown is `aov`, and each material's
    Override Material `overridden`, by the material's name: the Materials menu lists those on first (measured
    2026-11-27). `applied` records the materials each application was given."""

    def __init__(
        self,
        helpers: types.ModuleType,
        hidden: tuple[str, ...] = (),
        outputs: int = 2,
        editor_outputs: int = 2,
        linked: bool = True,
        usages: Sequence[str] = ('baseColor',),
        viewport: tuple[int, int] = (400, 300),
    ) -> None:
        self.events: list[Event] = []  # ('lookup' or 'trigger', the menu path or step)
        self.order: list[str] = []
        self.state = SAVED  # what a Save writes: the session's state
        self.linked = linked  # the view shows a graph's outputs: a Save writes their textures
        self.read: list[str] = []  # each state file Reset Scene loaded
        self.loading = False  # Reset Scene triggered, the file not read yet
        self.load_error: tuple[int, str] = (0, '')  # (the Reset Scene that raises, from 1; its error)
        self.loaded_materials: list[str] = []  # the materials a load lists instead, when given: another mesh's
        self.saves_to = ''  # where a Save writes, when not the default state file
        self.aov = 'Beauty'
        self.aovs = list(AOVS)  # the AOV menu's entries (the class docstring)
        self.aov_button = True  # the 3D view's toolbar has its AOV button
        self.overridden = {'Default': True}  # each material's Override Material, by its name
        self.editor: Graph | None = Graph('editor', editor_outputs)
        self.mesh: str | None = 'Rounded cube'  # the mesh the Scene menu checks once a load has ended
        self.title = 'Rounded cube - Rasterizer'  # the 3D panel's
        self.imported: Callable[[str], str] = lambda content: content  # a loaded file, as the state it makes
        self.framed = FRAMED  # where Camera > Frame looks, and from how far
        self.unimportable = False  # a mesh file's import never ends, as a corrupt file's (REVIEW.md HLP-299)
        self.applied: list[Sequence[str]] = []  # the materials each application of a graph's outputs was given
        self.in_use: list[str] | None = None  # the materials the Materials menu lists in use once loaded (above)
        self.helpers = helpers
        self.path = os.path.join(helpers._version_folder(), helpers.STATE_NAME)
        self.resources = cast(Callable[[str], str], helpers._state_resources)
        widgets = qt('QtWidgets')
        viewport_widget = SimpleNamespace(
            metaObject=lambda: SimpleNamespace(className=lambda: 'Alg::Gui3D::ViewportWidget'),
            width=lambda: viewport[0],
            height=lambda: viewport[1],
        )
        tree = SimpleNamespace(objectName=lambda: 'mTreeView')
        children = {widgets.QMenuBar: [object()], widgets.QTreeView: [tree], widgets.QWidget: [viewport_widget]}
        dock = SimpleNamespace(findChildren=lambda cls: children[cls], windowTitle=lambda: self.title)
        areas = {helpers._PANEL_AREAS[name] for name in hidden}

        def visible_dock(mw: 'QtWidgets.QMainWindow', area: str) -> SimpleNamespace | None:
            self.order.append(area)
            return None if area in areas else dock

        def menu_action(bar: 'QtWidgets.QMenuBar', keep: list['Kept'], *path: str) -> SimpleNamespace:
            self.events.append(('lookup', path))
            return SimpleNamespace(trigger=lambda: self._trigger(path))

        vars(helpers)['_visible_dock'] = visible_dock
        vars(helpers)['_menu_action'] = menu_action
        vars(helpers)['_scene_checked'] = self._scene_checked
        vars(helpers)['_overrides'] = lambda bar, keep: {
            name: self._override(name) for name in sorted(self.overridden, key=lambda n: not self.overridden[n])
        }
        vars(helpers)['_aov_menu'] = lambda dock, keep: (
            SimpleNamespace(actions=lambda: [HEADER, *(self._aov(name) for name in self.aovs)])
            if self.aov_button
            else None
        )
        vars(helpers)['_material_checked'] = lambda bar, keep: None
        vars(helpers)['_materials_used'] = self._materials_used
        vars(helpers)['_home_screen'] = lambda: None
        vars(helpers)['SDSBSCompGraph'] = Graph
        vars(helpers)['_current_graph'] = lambda: self.editor

        def apply_outputs(
            tree: 'QtWidgets.QTreeView', g: Graph, keep: list['Kept'], materials: Sequence[str] = ()
        ) -> str | None:
            if g.outputs == 1 and helpers._channel_entry(CHANNELS, g.usages) is None:  # as Designer's menu of CHANNELS
                said = helpers._usages_said(helpers._channel_usages(CHANNELS))
                raise RuntimeError(helpers.NO_CHANNEL % (g.getIdentifier(), ', '.join(g.usages), said))
            self.events.append(('trigger', ('outputs', g.getIdentifier())))
            self.applied.append(materials)
            self.linked = True
            self.overridden = dict.fromkeys(self.overridden, True)
            return 'Base Color' if g.outputs == 1 else None  # the channel a one-output graph's output went to

        vars(helpers)['_apply_outputs'] = apply_outputs

        vars(helpers)['_environment_maps'] = lambda: dict(MAPS)
        # Designer's window, which the set-up and the 3D view as text leave as it is: a 3D shot alone puts it on
        # screen (shot3d.py; REVIEW.md TST-960)
        assert {'_on_screen', '_Screen'} <= vars(helpers).keys(), 'the guard would guard nothing'
        vars(helpers)['_on_screen'] = vars(helpers)['_Screen'] = on_screen
        self.frames = Frames(self.events)
        frames = self.frames

        class Watching:  # a class, as _Frames is: the set-up's own annotation names it
            def __new__(  # type: ignore[misc]  # a fake made by its class
                cls, viewport: 'QtWidgets.QWidget', render: 'Callable[[], QtGui.QImage]'
            ) -> Frames:
                return frames

        vars(helpers)['_Frames'] = Watching
        vars(helpers)['find_graph'] = lambda name: Graph(name, outputs, usages)
        frames.events_ran = self._loaded

    def _scene_checked(self, bar: 'QtWidgets.QMenuBar', keep: list['Kept']) -> set[str]:
        """The Scene menu's checked entries: the mesh once a load has ended, Display UVs in 2D View throughout."""
        self.events.append(('lookup', ('Scene',)))
        return {'Display UVs in 2D View'} | (set() if self.loading or self.mesh is None else {self.mesh})

    def _materials_used(self, bar: 'QtWidgets.QMenuBar', keep: list['Kept']) -> list[str]:
        """The materials the Materials menu lists in use: none while a load or an import is under way, else `in_use`
        (the class docstring)."""
        if self.loading or self.unimportable:
            return []
        if self.in_use is not None:
            return self.in_use
        if self.helpers._mesh_listed(self.state):
            return ['Default']
        table = re.search(r'<material_mapping_table>.*?</material_mapping_table>', self.state, re.S)
        ids: list[str] = re.findall(r'<material_instance_id>([^<]*)<', table.group(0) if table else '')
        return sorted({'Default' if i == 'default' else i for i in ids})

    def _trigger(self, path: tuple[str, ...]) -> None:
        self.events.append(('trigger', path))
        saved = self.saves_to or self.path
        folder = self.resources(saved)
        if path == SAVE:
            written = os.stat(saved).st_mtime_ns if os.path.exists(saved) else 0
            Path(saved).write_text(self.state, encoding='utf-8')
            # a later time than the file had, as Designer's Save gives it seconds after the file was last written: a
            # clock of coarse steps would leave the time of a write milliseconds later as it was (REVIEW.md TST-927)
            os.utime(saved, ns=(written + 10**9, written + 10**9))
            shutil.rmtree(folder, ignore_errors=True)
            if self.linked:
                os.makedirs(folder)
                Path(folder, 'default_baseColor.png').write_bytes(b'ours')
        elif path == RESET:
            if self.triggered().count(RESET) == self.load_error[0]:
                raise RuntimeError(self.load_error[1])
            self.loading = True
        elif path == FRAME:
            fields = self.helpers._state_fields
            at = fields(self.state, ['camera'])['camera']._replace(target=self.framed[0], distance=self.framed[1])
            self.state = self.helpers._state_edited(self.state, {'camera': at})

    def _loaded(self) -> None:
        """The load triggered, as Designer makes it in its event loop: the file read then."""
        if self.loading:
            self.loading = False
            self.read.append(Path(self.saves_to or self.path).read_text(encoding='utf-8'))
            self.state = self.imported(self.read[-1])
            self.linked, self.aov = False, 'Beauty'
            self.overridden = dict.fromkeys(self.loaded_materials or self.overridden, True)

    @property
    def loads(self) -> list[str]:
        """Each state file Reset Scene loaded, the folder of the textures the set-up kept named as the fixture names
        it."""
        return [re.sub(KEPT_TEXTURES, RESOURCES, content) for content in self.read]

    def _override(self, name: str) -> SimpleNamespace:
        def trigger() -> None:
            self.events.append(('trigger', ('override', name)))
            self.overridden[name] = not self.overridden[name]

        return SimpleNamespace(isChecked=lambda: self.overridden[name], trigger=trigger)

    def _aov(self, name: str) -> SimpleNamespace:
        def trigger() -> None:
            self.events.append(('trigger', ('aov', name)))
            self.aov = name

        return SimpleNamespace(
            text=lambda: name, isCheckable=lambda: True, isChecked=lambda: self.aov == name, trigger=trigger
        )

    def steps(self, events: list[Event]) -> list[tuple[str, ...] | str]:
        """The changes triggered and the waits in `events`, in order: each change by its path, each wait by its name."""
        return [path if kind == 'trigger' else path[0] for kind, path in events if kind in ('trigger', 'wait')]

    def users_default(self) -> dict[str, bytes]:
        """The user's default state file and a texture beside it, written; files() of them."""
        Path(self.path).write_bytes(b'<the users own default/>\r\n')
        os.makedirs(self.resources(self.path))
        Path(self.resources(self.path), 'users.png').write_bytes(b'theirs')
        return files(self.path)

    def triggered(self) -> list[tuple[str, ...]]:
        return [path for kind, path in self.events if kind == 'trigger']

    def changes(self) -> list[tuple[str, ...]]:
        """What was triggered, less the state file's own Save and Reset Scene."""
        return [path for path in self.triggered() if path not in OWN]

    def set_up(self) -> list[Event]:
        """The events before the render: the set-up's, not its put-back's."""
        return self.events[: self.events.index(('render', ()))]

    def put_back(self) -> list[Event]:
        """The events after the render: the put-back's."""
        return self.events[self.events.index(('render', ())) + 1 :]

    def looked_up_first(self) -> list[tuple[str, ...]]:
        """The menu paths looked up before the first change."""
        kinds = [kind for kind, _ in self.events]
        return [path for kind, path in self.events[: kinds.index('trigger')]]


def set_up(
    helpers: types.ModuleType,
    *args: object,
    between: Callable[[], None] | None = None,
    render: Callable[[], None] | None = None,
    **options: Unpack[View3dOptions],
) -> bool:
    """The 3D view's set-up run as a 3D shot runs it (shot3d.py), on the Designer the test faked: on its watch of the
    frames, `between` before each step, around a render, recorded in its events as ('render', ()), then `render` if
    given. Returns whether it changed what the view shows."""
    frames = helpers._Frames(None, None)
    with helpers._3d_set_up(*args, **options).applied(between, frames) as applied:
        frames.events.append(('render', ()))
        if render is not None:
            render()
    return cast(bool, applied.changed)


@pytest.mark.parametrize(
    'outputs, said', [(1, 'graph g has one output, with no usage: '), (0, 'graph g has no outputs to show')]
)
def test_a_graph_with_no_outputs_or_one_with_no_usage_is_refused_before_the_panels_are_looked_at(
    helpers: types.ModuleType, outputs: int, said: str
) -> None:
    # REVIEW.md TST-318: the refusal doesn't hang on the 3D View being visible; HLP-110: no outputs said plainly. One
    # output with no usage: no channel is named after it (the user, 2026-11-28: "before anything changes where
    # possible")
    designer = Designer(helpers, hidden=('3d',), outputs=outputs, usages=())
    with pytest.raises(RuntimeError, match=said):
        set_up(helpers, 'g', 'Plane')
    assert designer.order == [] and designer.triggered() == []


def test_a_one_output_with_no_usage_is_refused_naming_the_usages_every_shader_models_channels_take(
    helpers: types.ModuleType,
) -> None:
    # the user's choice (2026-11-28, "Refuse, naming them"), each with its alias (CHANNEL_ALIASES): measured, each
    # model's channels take them (facts' check of Designer's menu of the channels)
    Designer(helpers, outputs=1, usages=())
    with pytest.raises(RuntimeError) as refused:
        set_up(helpers, 'g')
    assert str(refused.value) == (
        'graph g has one output, with no usage: Designer would ask which channel of the material shows it, and the '
        "shot picks the one named after the output's usage. Every shader model has a channel for ambientOcclusion, "
        'baseColor, coatRoughness, coatWeight (coatOpacity), emissive (emissionColor), IOR (specularIOR), metallic '
        '(metalness), normal, opacity, roughness (specularRoughness) and specularColor (specularEdgeColor); '
        "apply_edits' set op gives the output a usage"
    )


def test_a_one_output_graphs_output_goes_on_the_mesh_and_the_set_up_says_its_channel(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # ROADMAP item 79: the channel its usage names (view3d._channel_entry), said; the view naming no texture, nothing
    # cleared first (REVIEW.md HLP-332)
    designer = Designer(helpers, outputs=1)
    designer.state = helpers._state_unlinked(SAVED, designer.resources(designer.path))
    set_up(helpers, 'g')
    assert ('trigger', ('outputs', 'g')) in designer.set_up()
    lines = [line for line in capsys.readouterr().out.splitlines() if line.startswith(('3D view', '3D view, '))]
    assert "3D view, setting: graph g's output on the mesh" in lines
    assert "3D view: graph g's output as Base Color" in lines


def test_graph_is_refused_before_anything_changes_with_the_explorer_hidden(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-107: the mesh changed, then the panel's error
    designer = Designer(helpers, hidden=('explorer',))
    with pytest.raises(RuntimeError, match='Explorer panel'):
        set_up(helpers, mesh='Plane', graph='g')
    assert designer.triggered() == []


def test_the_mesh_the_tiling_and_the_light_need_no_parameters_panel(helpers: types.ModuleType) -> None:
    # through the state file: no Parameters panel, nor the material's or the environment's menu entries
    designer = Designer(helpers, hidden=('parameters',))
    set_up(helpers, mesh='Plane', tiling=2.0, environment='studio', environment_rotation=90.0)
    assert helpers._PANEL_AREAS['parameters'] not in designer.order
    assert [path for kind, path in designer.events if kind == 'lookup' and path[0] == 'Environment'] == []
    assert [path for kind, path in designer.events if kind == 'lookup' and len(path) > 2] == []


@pytest.mark.parametrize('mesh', [None, 'Plane'], ids=['no mesh', 'a mesh'])
def test_the_menu_entries_it_needs_are_looked_up_before_anything_changes(
    helpers: types.ModuleType, mesh: str | None
) -> None:
    # the Scene menu's checked entries, which tell whether the mesh shows already (_SetUp.may_change): read as the text
    # reads them (_mesh_shown)
    designer = Designer(helpers)
    set_up(helpers, mesh=mesh, view='Top', tiling=2.0)
    first = designer.looked_up_first()
    assert {SAVE, RESET, ('Materials',), FRAME} <= set(first)  # Frame: a mesh of the user's own takes it
    assert mesh is None or ('Scene',) in first


def test_the_materials_menu_every_set_up_reads_is_looked_up_before_anything_changes(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-276: each set-up reads Override Material there (_overrides), after the Save
    designer = Designer(helpers)
    set_up(helpers, orbit=[30.0, 0.0])
    assert ('Materials',) in designer.looked_up_first()


def test_an_unknown_environment_is_refused_before_anything_changes_naming_the_maps(helpers: types.ModuleType) -> None:
    designer = Designer(helpers)
    with pytest.raises(
        RuntimeError, match=r"^unknown environment 'Studio'; Designer has corsica_beach, panorama_map, studio$"
    ):
        set_up(helpers, mesh='Plane', environment='Studio')
    assert designer.order == [] and designer.events == []


def test_an_unknown_shader_model_is_refused_before_anything_changes_naming_the_models(
    helpers: types.ModuleType,
) -> None:
    designer = Designer(helpers)
    with pytest.raises(
        RuntimeError,
        match=r"^unknown shader model 'Principled BSDF'; the 3D view's Materials menu has AdobeStandardMaterial, "
        r'OpenPBR Surface, UsdPreviewSurface$',
    ):
        set_up(helpers, mesh='Plane', shader_model='Principled BSDF')
    assert designer.order == [] and designer.events == []


UNKNOWN_AOV = "unknown AOV 'Normal'; the 3D view's AOV menu has " + ', '.join(AOVS)  # scene3d._aov_entry's refusal


def test_an_unknown_aov_is_refused_before_anything_changes_naming_the_entries(helpers: types.ModuleType) -> None:
    # ROADMAP item 81: Designer's names, as its AOV menu lists them once the view has drawn, on screen or not (facts'
    # aov_menu.py), never a list of the code's own (the user, 2026-11-29)
    designer = Designer(helpers)
    with pytest.raises(RuntimeError) as refused:
        helpers._3d_set_up(mesh='Sphere', aov='Normal')
    assert str(refused.value) == UNKNOWN_AOV
    assert designer.triggered() == []


def test_an_action_of_the_aov_menu_that_isnt_checkable_is_no_entry(helpers: types.ModuleType) -> None:
    # REVIEW.md TST-1096: a separator or a header, as HEADER is, neither listed in the refusal nor taken
    designer = Designer(helpers)
    with pytest.raises(RuntimeError) as refused:
        helpers._3d_set_up(aov='AOVs')
    assert str(refused.value) == "unknown AOV 'AOVs'; the 3D view's AOV menu has " + ', '.join(AOVS)
    assert designer.triggered() == []


def test_a_toolbar_without_the_aov_button_is_refused_before_anything_changes(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-352: looked up with the set-up's other menus, not taken for a menu not filled yet (UNLISTED)
    designer = Designer(helpers)
    designer.aov_button = False
    with pytest.raises(RuntimeError) as refused:
        helpers._3d_set_up(orbit=[30.0, 0.0], aov='Shading normal')
    assert str(refused.value) == (
        "aov 'Shading normal': the 3D view's toolbar has no 3D render AOVs button (3dview.display.aov)"
    )
    assert designer.triggered() == []


def test_under_opengl_an_aov_is_refused_before_anything_changes(helpers: types.ModuleType) -> None:
    # its menu lists none, as Adobe's 3D view page says (scene3d.py's docstring): the user's choice, 2026-11-29, over
    # switching the renderer
    designer = Designer(helpers)
    designer.title, designer.aovs = 'Rounded cube - OpenGL', []
    with pytest.raises(RuntimeError) as refused:
        helpers._3d_set_up(aov='Shading normal')
    assert str(refused.value) == (
        "aov 'Shading normal': the 3D view's renderer, OpenGL, lists no AOV; the Rasterizer and the GPU path tracer "
        'list them (its Renderer menu)'
    )
    assert designer.triggered() == []


def look_filling(designer: Designer) -> Callable[[], None]:
    """The shot's look before each step, faked: the window on screen, where the view draws and its AOV menu lists its
    entries (facts' aov_menu.py, measured at each look of 14 shots)."""

    def look() -> None:
        designer.aovs = list(AOVS)

    return look


def test_an_aov_the_menu_lists_none_of_at_first_is_set_once_the_step_finds_it(helpers: types.ModuleType) -> None:
    # the menu is empty before the view's first frame and right after a renderer switch (facts' aov_menu.py): the name
    # is checked at the step, after the shot's look put the window on screen
    designer = Designer(helpers)
    designer.aovs = []
    rendered: list[str] = []
    assert set_up(
        helpers, aov='Shading normal', between=look_filling(designer), render=lambda: rendered.append(designer.aov)
    )
    assert rendered == ['Shading normal']


def test_an_unknown_aov_the_menu_lists_none_of_at_first_is_refused_at_the_step_changing_nothing(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # refused before its step changed anything: nothing loaded back, and no step said begun, which would tell the
    # agent the user's view may be changed (REVIEW.md HLP-351)
    designer = Designer(helpers)
    designer.aovs = []
    with pytest.raises(RuntimeError) as refused:
        set_up(helpers, aov='Normal', between=look_filling(designer))
    assert str(refused.value) == UNKNOWN_AOV
    assert designer.triggered() == [SAVE] and designer.loads == [] and capsys.readouterr().out == ''


def test_an_aov_the_menu_still_lists_none_of_at_the_step_is_refused_saying_what_was_set(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # still empty at the step, after the shot's look (never seen at a look: facts' aov_menu.py), refused through the
    # set-up's error, the view put back, as a mesh file's materials are refused once loaded (ROADMAP.md, Checked
    # first)
    designer = Designer(helpers, linked=False)
    designer.aovs = []
    with pytest.raises(RuntimeError) as refused:
        set_up(helpers, orbit=[30.0, 0.0], aov='Shading normal')
    assert str(refused.value) == (
        "aov 'Shading normal': the 3D view's AOV menu lists no entry yet, as before the view's first frame or for a "
        'while after a renderer switch; shoot again; the 3D view was already set: orbit 30 degrees right'
    )
    assert designer.triggered() == [SAVE, RESET, RESET]  # the orbit's load, then the put-back's
    # the orbit's step said, not the AOV's, which began nothing (REVIEW.md HLP-351)
    assert [line for line in capsys.readouterr().out.splitlines() if line.startswith('3D view, setting: ')] == [
        '3D view, setting: orbit 30 degrees right',
        '3D view, setting: the 3D view as it was',
    ]


@pytest.mark.parametrize(
    'name, rotation, exposure, said',
    [
        ('studio', 90.0, 1.0, 'environment studio, rotation 90 degrees, exposure 1'),
        (None, 0.0, None, 'environment rotation 0 degrees'),
        (None, None, -0.25, 'environment exposure -0.25'),
        ('corsica_beach', None, None, 'environment corsica_beach'),
    ],
)
def test_the_environment_is_said_with_what_was_given(
    helpers: types.ModuleType, name: str | None, rotation: float | None, exposure: float | None, said: str
) -> None:
    assert helpers._environment_said(name, rotation, exposure) == said


def test_the_environment_maps_are_designers_files_each_by_the_url_the_state_file_names_it_by(
    helpers: types.ModuleType, tmp_path: Path
) -> None:
    # measured 2026-11-26: each of Designer's 34 maps dropped on the view was saved as sd-3dview-maps:// and its file's
    # name, a space and a capital kept (the self-test's facts check of a map's URL)
    folder = tmp_path / 'view3d' / 'maps'
    os.makedirs(folder)
    for name in ('studio 02.exr', 'panorama_map.hdr', 'Soft_1Front.exr'):
        (folder / name).write_bytes(b'')
    vars(helpers)['_APP'] = SimpleNamespace(getPath=lambda which: str(tmp_path))
    assert list(helpers._environment_maps().items()) == [
        ('panorama_map', 'sd-3dview-maps://panorama_map.hdr'),
        ('Soft_1Front', 'sd-3dview-maps://Soft_1Front.exr'),
        ('studio 02', 'sd-3dview-maps://studio 02.exr'),
    ]


def test_every_option_is_written_in_one_load_the_rest_of_the_file_kept(helpers: types.ModuleType) -> None:
    # one Save, one edit, one load (the lead, 2026-11-26): the mesh by its id, the camera framed for it, the tiling, the
    # map by its URL, the rotation in turns and the exposure (the self-test's facts checks of the state file)
    designer = Designer(helpers, linked=False)
    set_up(
        helpers,
        mesh='Torus',
        view='Top',
        tiling=2.0,
        environment='studio',
        environment_rotation=90.0,
        environment_exposure=1.5,
        shader_model='UsdPreviewSurface',
        height_scale=3.0,
        tessellation=5,
    )
    framed = helpers._framed(TORUS, 'Top', (400.0, 300.0))
    written = {
        'mesh': TORUS,
        'camera': framed,
        'tiling': 2.0,
        'environment': MAPS['studio'],
        'rotation': 0.25,
        'exposure': 1.5,
        'shader': 'usd::UsdPreviewSurface',
        'height_scale': 3.0,
        'tessellation': 5,
    }
    assert designer.loads == [helpers._state_edited(SAVED, written), SAVED]
    # a Save for the base, and one after the load for the tessellation the view shows
    assert designer.triggered().count(RESET) == 2 and designer.triggered().count(SAVE) == 2


@pytest.mark.parametrize('viewport', [(400, 300), (300, 400)], ids=['wider than tall', 'taller than wide'])
def test_a_mesh_is_framed_as_the_scene_menu_frames_it_from_the_users_cameras_direction(
    helpers: types.ModuleType, viewport: tuple[int, int]
) -> None:
    # the Scene menu's switch frames the new mesh as Frame does, the camera's direction kept, while a load of another
    # mesh's id keeps the file's camera (measured 2026-11-26; the self-test's facts checks of both). The fixture's camera
    # is Designer's Default view
    designer = Designer(helpers, linked=False, viewport=viewport)
    set_up(helpers, mesh='Torus')
    start = helpers._state_fields(SAVED, ['camera'])['camera']
    framed = helpers._framed(TORUS, 'Default', viewport)
    camera = helpers._state_fields(designer.loads[0], ['camera'])['camera']
    assert alike(camera, framed._replace(yaw=start.yaw, pitch=start.pitch))
    assert helpers._state_fields(designer.loads[0], ['mesh'])['mesh'] == TORUS


def test_a_mesh_and_an_orbit_turn_from_the_new_meshs_framing(helpers: types.ModuleType) -> None:
    designer = Designer(helpers, linked=False)
    set_up(helpers, mesh='Plane', orbit=[30.0, 0.0])
    start = helpers._state_fields(SAVED, ['camera'])['camera']
    framed = helpers._framed('plane', 'Default', (400, 300))._replace(yaw=start.yaw, pitch=start.pitch)
    moved = helpers._camera_moved(framed, (400.0, 300.0), (30.0, 0.0), (0.0, 0.0), 0)
    assert alike(helpers._state_fields(designer.loads[0], ['camera'])['camera'], moved)


def test_a_tiling_sets_the_material_the_mesh_uses_and_leaves_an_unused_one(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-114, HLP-280: one Materials > Add added, which Designer lists as unused, isn't counted
    designer = Designer(helpers, linked=False)
    users = designer.state = with_added_material(SAVED)  # kept: each load makes the state the file it read (TST-956)
    set_up(helpers, tiling=2.0)
    tiled = users.replace('<___usd___tiling>*float(1)</___usd___tiling>', '<___usd___tiling>float(2)</___usd___tiling>')
    assert designer.loads == [tiled, users]


def levelled(content: str, level: int) -> str:
    """The state file `content`, its mesh at the tessellation `level`."""
    return re.sub(r'(?<=<refine_level>)[^<]*', 'int(%d)' % level, content)


def lines_set(capsys: pytest.CaptureFixture[str]) -> list[str]:
    """The lines a set-up printed of what it set and put back."""
    return [line for line in capsys.readouterr().out.splitlines() if line.startswith('3D view: ')]


def test_a_tessellation_is_written_alone_at_the_users_height_scale(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    designer = Designer(helpers, linked=False)
    users = designer.state = levelled(SAVED.replace('<heightScale>*float(1)<', '<heightScale>float(3)<'), 5)
    set_up(helpers, tessellation=16)
    assert designer.loads == [levelled(users, 16), users]
    assert lines_set(capsys) == ['3D view: tessellation 16', '3D view: put back as it was']


@pytest.mark.parametrize('mesh', [None, 'Plane'], ids=['the mesh shown', 'another mesh'])
def test_a_height_scale_alone_takes_a_tessellation_by_default_and_says_so(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], mesh: str | None
) -> None:
    # the user, 2026-12-16: "let the agents to also set tesselation or if not make it maximum by default"
    designer = Designer(helpers, linked=False)
    set_up(helpers, mesh=mesh, height_scale=3.0)
    names: list[StateField] = ['height_scale', 'tessellation']
    assert helpers._state_fields(designer.loads[0], names) == {'height_scale': 3.0, 'tessellation': BY_DEFAULT}
    assert ('<name>plane</name>' in designer.loads[0]) is (mesh is not None)  # the part's, which the level goes by
    assert designer.loads[1:] == [SAVED]
    said = '3D view: %sheight scale 3, tessellation %d by default' % ('Plane, ' if mesh else '', BY_DEFAULT)
    assert lines_set(capsys)[0] == said


@pytest.mark.parametrize(
    'options, level', [({'tiling': 2.0}, 5), ({'mesh': 'Plane'}, 1)], ids=['a tiling', 'another mesh']
)
def test_with_no_height_scale_nor_tessellation_the_mesh_shown_keeps_the_users_and_another_takes_designers_own(
    helpers: types.ModuleType, options: View3dOptions, level: int
) -> None:
    designer = Designer(helpers, linked=False)
    users = designer.state = levelled(SAVED, 5)
    set_up(helpers, **options)
    assert helpers._state_fields(designer.loads[0], ['tessellation']) == {'tessellation': level}
    assert designer.loads[1:] == [users] and designer.triggered() == [SAVE, RESET, RESET]


# where no shot sets the mesh's tessellation, and why, as the refusal of tessellation= and a height scale say it
LEFT_ON_A_FILE = 'on a mesh file, as one with many polygons could take too much memory'
LEFT_PATH_TRACED = (
    'with the GPU path tracer, as it takes much more memory there (13 GB more at 16 on Plane (hi-res), measured)'
)


def where_left(designer: Designer, mine: str, where: str) -> tuple[str | None, str]:
    """`designer` set where no shot sets a mesh's tessellation, the user's 5: a mesh file shown or given, or a path
    tracer, by the name Designer 16.1 or 16.0.7 gives it in the 3D panel's title. Returns the mesh to give, and why."""
    designer.state = levelled(showing(mine) if where == 'shown' else SAVED, 5)
    if where == 'shown':
        designer.mesh = None
    elif where != 'given':
        designer.title = 'Rounded cube - ' + where
    return mine if where == 'given' else None, LEFT_ON_A_FILE if where in ('shown', 'given') else LEFT_PATH_TRACED


WHERE_LEFT = ['shown', 'given', 'GPU path tracer', 'GPU Pathtracer']


@pytest.mark.parametrize('where', WHERE_LEFT)
def test_a_tessellation_is_refused_on_a_mesh_file_and_with_the_path_tracer_before_anything_changes(
    helpers: types.ModuleType, mine: str, where: str
) -> None:
    # the user, 2026-12-16: "custom mesh refuse tesselation, builtin mesh allows it", and "path tracer is eating
    # unexpected amount of memory, if that;s the case refuse this combo"
    designer = Designer(helpers)
    mesh, why = where_left(designer, mine, where)
    with pytest.raises(RuntimeError) as refused:
        helpers._3d_set_up(mesh=mesh, tessellation=1, height_scale=3.0)
    assert str(refused.value) == (
        "tessellation is refused %s. Leave it out, or shoot one of the 3D view's own meshes with the Rasterizer, which "
        'the user picks in its Renderer menu' % why
    )
    assert designer.triggered() == []


def test_a_mesh_switched_with_the_path_tracer_takes_designers_own_tessellation(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-406, measured: the user's Plane at 16, a shot of Plane (hi-res) with a height scale rendered at 16,
    # the memory a tessellation is refused for there
    designer = Designer(helpers, linked=False)
    designer.title = 'Plane - GPU path tracer'
    users = designer.state = state3d._state_edited(SAVED, {'mesh': 'plane', 'tessellation': 16})
    set_up(helpers, mesh='Plane (hi-res)', height_scale=3.0)
    assert helpers._state_fields(designer.loads[0], ['tessellation']) == {'tessellation': 1}
    assert designer.loads[1:] == [users]


@pytest.mark.parametrize('where', WHERE_LEFT)
def test_a_height_scale_on_a_mesh_file_or_with_the_path_tracer_sets_no_tessellation_and_says_so(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], mine: str, where: str
) -> None:
    designer = Designer(helpers, linked=False)
    mesh, why = where_left(designer, mine, where)
    set_up(helpers, mesh=mesh, height_scale=3.0)
    levels = [helpers._state_fields(load, ['tessellation'])['tessellation'] for load in designer.loads]
    assert levels == ([1, 1, 5] if mesh else [5, 5])  # a new mesh at Designer's own (REVIEW.md HLP-406)
    assert helpers._state_fields(designer.loads[-2], ['height_scale']) == {'height_scale': 3.0}
    said = '%sheight scale 3, the tessellation not set %s' % (mine + ', ' if mesh else '', why)
    assert lines_set(capsys)[0] == '3D view: ' + said


@pytest.mark.parametrize(
    'options, said',
    [
        ({'mesh': 'Plane', 'tessellation': 16}, 'Plane, tessellation 16'),
        ({'height_scale': 3.0}, 'height scale 3, tessellation %d by default' % BY_DEFAULT),
    ],
    ids=['asked', 'by default'],
)
def test_a_tessellation_designer_keeps_over_the_loads_is_said(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], options: View3dOptions, said: str
) -> None:
    # measured 2026-12-16 (state3d.py): once Designer's own field was set for a mesh, each load left it at that level
    designer = Designer(helpers, linked=False)
    designer.imported = lambda content: levelled(content, 3)
    set_up(helpers, **options)
    # the cause as the one known, not as this case's: the code only reads the level (REVIEW.md HLP-402)
    why = 'Designer keeps a level set in its own Tessellation factor field until it starts again, which may be why'
    assert lines_set(capsys)[0] == '3D view: %s (but the view shows %d; %s)' % (said, 3, why)


UNREAD = ' (the tessellation it then shows was not read%s)'


def test_a_tessellation_that_cant_be_read_back_is_said_so_and_the_shot_goes_on(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md HLP-403: the reading only adds to what is said, and its error ended the shot with no render
    designer = Designer(helpers, linked=False)
    designer.imported = lambda content: content.replace('<refine_level>int(16)</refine_level>', '')
    rendered: list[bool] = []
    set_up(helpers, tessellation=16, render=lambda: rendered.append(True))
    why = "the 3D view's state file holds the tessellation's <refine_level> 0 times, not once: refused"
    assert lines_set(capsys) == ['3D view: tessellation 16' + UNREAD % (': ' + why), '3D view: put back as it was']
    assert rendered == [True] and designer.loads[-1] == SAVED


def test_a_tessellation_isnt_read_back_from_a_view_that_hadnt_settled(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # a Save before a load has ended held a scene without its mesh, and the scene then ended at Designer's defaults
    # (scene3d.py's docstring): none is made then (REVIEW.md HLP-403)
    designer = Designer(helpers, linked=False)
    designer.frames.settles = [False]
    set_up(helpers, tessellation=16)
    assert designer.triggered() == [SAVE, RESET, RESET]
    assert lines_set(capsys)[0] == '3D view: tessellation 16' + UNREAD % '' + UNSETTLED


def base_colour(content: str) -> bytes | None:
    """The texture the state file `content` names as its material's base colour; None when no such file is there."""
    named = re.search(r'<baseColor>[^<]*\(file\)\(([^)<]*)\)', content)
    path = Path(named.group(1)) if named else None
    return path.read_bytes() if path is not None and path.is_file() else None


@pytest.mark.parametrize(
    'options',
    [{'orbit': [30.0, 0.0]}, {'mesh': 'Plane'}, {'tessellation': 4}, {'view': 'Top'}],
    ids=['a camera', 'another mesh', 'a tessellation', 'a mesh file framed'],
)
def test_the_material_of_a_view_the_editors_graph_cant_be_put_back_on_keeps_its_textures(
    helpers: types.ModuleType, mine: str, options: View3dOptions
) -> None:
    # REVIEW.md HLP-401, measured: a material reads its textures from the folder its state names, at times after the
    # load's wait ended. With none relinked after it, the user's view showed a bare material: 8 of 8 after a mesh file's
    # shot, whose Save after a load deletes Designer's folder; 3 of 8 with 2 s before that folder went with the
    # put-back; and 2 of 2 after a second shot, whose first Save deletes it, the view following no graph since the first
    designer = Designer(helpers)
    designer.editor = None
    read: list[bytes | None] = []

    def imported(content: str) -> str:
        read.append(base_colour(content))
        return content

    designer.imported = imported
    before = designer.users_default()
    set_up(helpers, **({'mesh': mine} | options if 'view' in options else options))
    set_up(helpers, orbit=[-30.0, 0.0])
    assert len(read) >= 4 and set(read) == {b'ours'}
    assert base_colour(designer.read[-1]) == b'ours'  # still there once the call has ended
    assert files(designer.path) == before  # the user's own default state and its textures, as they were


def test_one_set_of_textures_is_kept_at_most(helpers: types.ModuleType, temp: Path) -> None:
    # REVIEW.md HLP-408: kept on every shot that finds some, the editor's graph put back or not
    designer = Designer(helpers)
    for editor in (Graph('editor'), None):
        designer.editor, designer.linked = editor, True
        set_up(helpers, orbit=[30.0, 0.0])
        assert base_colour(designer.read[-1]) == b'ours'
        assert len(list(temp.rglob('default_baseColor.png'))) == 1
    # a folder of another name each time: a state the user saved between names one that is gone, never another graph's
    named = [re.findall(r'%s/([^)]*)/default_baseColor' % state3d.STATE_TEXTURES, load)[0] for load in designer.read]
    assert named[0] == named[1] != named[2] == named[3]


def test_the_textures_of_the_users_own_default_state_are_kept_for_the_loads(helpers: types.ModuleType) -> None:
    # measured: a view showing the user's own default state, saved with a graph's textures, follows no graph, so the
    # shot's first Save deletes their folder, and their material was lost after it, 2 of 2
    designer = Designer(helpers, linked=False)
    folder = designer.resources(designer.path)
    designer.state = re.sub(r'(?<=\(file\)\()[^)<]*_resources(?=/)', folder, SAVED)
    Path(designer.path).write_text(designer.state, encoding='utf-8')
    os.makedirs(folder)
    Path(folder, 'default_baseColor.png').write_bytes(b'theirs')
    before = files(designer.path)
    set_up(helpers, orbit=[30.0, 0.0])
    assert [base_colour(load) for load in designer.read] == [b'theirs'] * 2
    assert files(designer.path) == before


def test_a_shot_goes_on_once_the_temp_folder_was_cleared(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], temp: Path
) -> None:
    designer = Designer(helpers)
    designer.editor = None
    set_up(helpers, orbit=[30.0, 0.0])
    for cleared in temp.iterdir():
        shutil.rmtree(cleared)
    capsys.readouterr()
    set_up(helpers, orbit=[30.0, 0.0])
    assert lines_set(capsys) == ['3D view: orbit 30 degrees right', '3D view: put back as it was']
    assert base_colour(designer.read[-1]) is None  # the material shows bare


@pytest.mark.parametrize('options', OF_THE_MATERIAL)
def test_a_material_setting_is_refused_before_anything_changes_for_a_mesh_using_several_materials(
    helpers: types.ModuleType, options: View3dOptions
) -> None:
    # REVIEW.md HLP-127: refused before the window comes on screen; with mesh=, the new mesh's, which isn't the menu's
    designer = Designer(helpers)

    def two(bar: 'QtWidgets.QMenuBar', keep: list['Kept']) -> NoReturn:
        raise RuntimeError(
            "the 3D view's mesh uses 2 materials (A, B): tiling=, shader_model= and height_scale= set one"
        )

    vars(helpers)['_material_checked'] = two
    with pytest.raises(RuntimeError, match='2 materials'):
        helpers._3d_set_up(**options)
    assert designer.triggered() == []
    set_up(helpers, **(options | {'mesh': 'Plane'}))
    assert RESET in designer.triggered()


@pytest.mark.parametrize(
    'options, changed',
    [
        ({'tiling': 2.0}, True),
        ({'environment': 'studio'}, True),
        ({'environment_exposure': 1.0}, True),
        ({'environment_rotation': 90.0}, True),
        ({'mesh': 'Sphere'}, True),
        ({'orbit': [90.0, 0.0]}, True),
        ({'zoom': 2}, True),
        # through the state file, the camera's pose is known: the fixture's is Designer's Default view
        ({'view': 'Top'}, True),
        ({'orbit': [0.0, 0.0]}, False),
        ({'graph': 'g'}, False),
        # the fixture's values: REVIEW.md TST-552, 0 is a value set, not one left out
        ({'tiling': 1.0}, False),
        ({'environment': 'panorama_map'}, False),
        ({'environment_rotation': 0.0, 'environment_exposure': 0.0}, False),
        ({'shader_model': 'AdobeStandardMaterial'}, True),
        ({'shader_model': 'OpenPBR Surface'}, False),  # the fixture's
        ({'height_scale': 3.0}, True),
        ({'height_scale': 1.0, 'tessellation': 1}, False),  # the fixture's
        ({'height_scale': 1.0}, True),  # its tessellation, by default another than the fixture's
        ({'tessellation': 16}, True),
        ({'tessellation': 1}, False),  # the fixture's
        ({'aov': 'Shading normal'}, True),
        ({'aov': 'Beauty'}, False),  # the fixture's Designer's
    ],
    ids=[
        'a tiling',
        'a map',
        'an exposure',
        'a rotation',
        'a mesh switch',
        'an orbit',
        'a zoom',
        'a view',
        'an orbit of 0',
        'a graph',
        'the tiling shown',
        'the map shown',
        'the rotation and exposure shown',
        'a shader model',
        'the shader model shown',
        'a height scale',
        'the height scale and the tessellation shown',
        'the height scale shown alone',
        'a tessellation',
        'the tessellation shown',
        'an AOV',
        'the AOV shown',
    ],
)
def test_a_set_up_says_whether_it_changed_what_the_view_shows(
    helpers: types.ModuleType, options: View3dOptions, changed: bool
) -> None:
    # the user's ask (2026-11-18): the shot compares its render with the one before only after such a change, the light
    # and the tiling as the camera. A graph may be what is shown already, so it is no sign
    Designer(helpers)
    assert set_up(helpers, **options) is changed


@pytest.mark.parametrize(
    'options, shown, may_change',
    [
        ({'orbit': [90.0, 0.0]}, False, True),
        ({'zoom': 2}, False, True),
        ({'mesh': 'Sphere'}, False, True),
        ({'mesh': 'Sphere'}, True, False),
        ({'tiling': 2.0}, False, True),
        ({'environment_exposure': 1.0}, False, True),
        ({'environment': 'studio'}, False, True),
        ({'view': 'Top'}, False, True),
        ({'graph': 'g'}, False, False),
        ({'shader_model': 'AdobeStandardMaterial'}, False, True),
        ({'height_scale': 3.0}, False, True),
        ({'tessellation': 16}, False, True),
        ({'aov': 'Shading normal'}, False, True),
    ],
    ids=[
        'an orbit',
        'a zoom',
        'a mesh switch',
        'a mesh shown',
        'a tiling',
        'an exposure',
        'a map',
        'a view',
        'a graph',
        'a shader model',
        'a height scale',
        'a tessellation',
        'an AOV',
    ],
)
def test_a_set_up_says_beforehand_whether_it_may_change_what_the_view_shows(
    helpers: types.ModuleType, options: View3dOptions, shown: bool, may_change: bool
) -> None:
    # a 3D shot takes a render before such a set-up, to compare with (shot3d.py)
    designer = Designer(helpers)
    if shown:
        designer.mesh = 'Sphere'
    assert helpers._3d_set_up(**options).may_change is may_change


def test_a_mesh_shown_already_is_neither_loaded_again_nor_waited_for(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md HLP-195: picked again, it restarted nothing, and its wait ran to its limit (1.0 s measured). The Scene
    # menu checks it: the fixture's id is Designer's own Rounded cube's, which isn't the menu's (state3d.py)
    designer = Designer(helpers)
    designer.mesh = 'Sphere'
    set_up(helpers, mesh='Sphere')
    # the base saved, and nothing loaded back after: the view as it was
    assert [e for e in designer.events if e[0] in ('trigger', 'wait')] == [('trigger', SAVE)], designer.events
    assert capsys.readouterr().out.splitlines() == ['3D view, setting: Sphere', '3D view: Sphere']
    assert not os.path.exists(designer.path)  # the Designer had none: none left


def test_the_editor_checks_beauty_snippet_shows_beauty_again_after_another_aov(helpers: types.ModuleType) -> None:
    # REVIEW.md TST-1104: the clean-up of editor_panels_and_fit's AOV checks (BEAUTY), whose pick no passing run reaches,
    # Beauty being shown already there
    designer = Designer(helpers)
    designer.aov = 'Shading normal'
    exec(fresh('editor_panels_and_fit.renders').BEAUTY, {**vars(helpers)})
    assert designer.triggered() == [('aov', 'Beauty')] and designer.aov == 'Beauty'


def test_an_aov_shown_already_is_neither_picked_again_nor_waited_for(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # facts' aov_menu.py: picking the entry checked restarts nothing, so its wait would run to its limit; nothing
    # loaded back after
    designer = Designer(helpers)
    designer.aov = 'Material roughness'
    assert set_up(helpers, aov='Material roughness') is False
    assert [e for e in designer.events if e[0] in ('trigger', 'wait')] == [('trigger', SAVE)], designer.events
    lines = capsys.readouterr().out.splitlines()
    assert lines == ['3D view, setting: AOV Material roughness', '3D view: AOV Material roughness']


@pytest.mark.parametrize(
    'options, said',
    [
        ({'mesh': 'Sphere'}, 'Sphere'),
        ({'graph': 'g'}, CLEARED),  # REVIEW.md HLP-332: its load first
        ({'view': 'Top'}, 'view Top, framed'),
        ({'tiling': 2.0}, 'tiling 2'),
        ({'environment': 'studio'}, 'environment studio'),
        ({'shader_model': 'UsdPreviewSurface'}, 'shader model UsdPreviewSurface'),
        ({'height_scale': 3.0}, 'height scale 3, tessellation %d by default' % BY_DEFAULT),
        ({'tessellation': 16}, 'tessellation 16'),
        ({'aov': 'Shading normal'}, 'AOV Shading normal'),
    ],
    ids=[
        'a mesh',
        'a graph',
        'a view',
        'a tiling',
        'a map',
        'a shader model',
        'a height scale',
        'a tessellation',
        'an AOV',
    ],
)
def test_a_wait_failing_after_a_steps_change_says_it_was_set(
    helpers: types.ModuleType, options: View3dOptions, said: str
) -> None:
    # REVIEW.md HLP-200: each step was said once its wait ended, so an error in that wait left out the change made
    designer = Designer(helpers)
    designer.frames.settle_error = 'the view took no frame'
    with pytest.raises(RuntimeError) as raised:
        set_up(helpers, **options)
    assert str(raised.value).startswith('the view took no frame;') and said in str(raised.value), raised.value


def test_a_wait_failing_after_a_graphs_outputs_says_they_were_set(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-200, on a view naming no texture: no load first (HLP-332)
    designer = Designer(helpers)
    designer.state = helpers._state_unlinked(SAVED, designer.resources(designer.path))
    designer.frames.settle_error = 'the view took no frame'
    with pytest.raises(RuntimeError, match=r"^the view took no frame; the 3D view was already set: graph g's outputs"):
        set_up(helpers, graph='g')


def test_an_abort_after_a_change_says_what_was_set_and_goes_on(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md HLP-113: the plugin's abort is a BaseException, raised again unchanged so the plugin reports it. The
    # backup is put back, and the view left as the call left it: no load (scene3d.py)
    designer = Designer(helpers)

    def aborted(tree: 'QtWidgets.QTreeView', g: 'SDSBSCompGraph', keep: list['Kept'], *rest: object) -> None:
        raise KeyboardInterrupt('an abort as the outputs are applied')

    vars(helpers)['_apply_outputs'] = aborted
    with pytest.raises(KeyboardInterrupt, match='an abort as the outputs are applied'):
        set_up(helpers, 'g', 'Plane', 'Top')
    assert capsys.readouterr().out.splitlines() == [
        '3D view, setting: Plane, view Top, framed',
        "3D view, setting: graph g's outputs on the mesh",
    ]
    assert len(designer.loads) == 1 and not os.path.exists(designer.path)  # the set-up's load alone; no file left


def test_an_abort_during_a_steps_wait_says_that_step(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md HLP-116: the mesh changed, then the abort in the wait after it: most of a set-up's time is its waits
    designer = Designer(helpers)
    designer.frames.abort_at = 1
    with pytest.raises(KeyboardInterrupt):
        set_up(helpers, mesh='Plane')
    assert capsys.readouterr().out == '3D view, setting: Plane\n'
    assert designer.loads == [] and not os.path.exists(designer.path)


def test_an_abort_in_the_last_wait_says_each_step_begun(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md HLP-116: the waits after the load, its end, the view's settle, then the relink's, the last one
    designer = Designer(helpers)
    designer.frames.abort_at = 3
    with pytest.raises(KeyboardInterrupt):
        set_up(helpers, mesh='Plane', view='Top')
    assert capsys.readouterr().out.splitlines() == ['3D view, setting: Plane, view Top, framed']
    assert len(designer.loads) == 1 and not os.path.exists(designer.path)


@pytest.mark.parametrize(
    'options, waits',
    [
        # through the state file: the load's end, then the camera's glide (scene3d.py). The view showed a graph's
        # outputs, so after a load, the editor's graph's are put on the mesh again
        ({'mesh': 'Sphere'}, [RESET, 'loaded', 'settled', ('outputs', 'editor'), 'settled']),
        # the channels the view showed cleared first, by a load (REVIEW.md HLP-332)
        ({'graph': 'g'}, [RESET, 'loaded', 'settled', ('outputs', 'g'), 'settled']),
        ({'view': 'Top'}, [RESET, 'loaded', 'settled', ('outputs', 'editor'), 'settled']),
        ({'orbit': [90.0, 0.0]}, [RESET, 'loaded', 'settled', ('outputs', 'editor'), 'settled']),
        ({'zoom': 2}, [RESET, 'loaded', 'settled', ('outputs', 'editor'), 'settled']),
        ({'tiling': 2.0}, [RESET, 'loaded', 'settled', ('outputs', 'editor'), 'settled']),
        ({'environment': 'studio'}, [RESET, 'loaded', 'settled', ('outputs', 'editor'), 'settled']),
        # the Save of the tessellation the view shows, once the load has settled
        ({'height_scale': 3.0}, [RESET, 'loaded', 'settled', SAVE, ('outputs', 'editor'), 'settled']),
        ({'aov': 'Shading normal'}, [('aov', 'Shading normal'), 'settled']),  # REVIEW.md TST-1095: the pick, waited for
    ],
    ids=['mesh', 'graph', 'view', 'orbit', 'zoom', 'tiling', 'environment', 'height scale', 'aov'],
)
def test_each_step_waits_for_the_3d_view_to_take_it(
    helpers: types.ModuleType, options: View3dOptions, waits: list[tuple[str, ...] | str]
) -> None:
    # REVIEW.md HLP-148: on the view's frames, never a fixed time (frames3d.py)
    designer = Designer(helpers)
    set_up(helpers, **options)
    assert designer.steps(designer.set_up()) == [SAVE, *waits]


UNSETTLED = " (the 3D view hadn't settled within 3 s after it)"


def test_a_wait_failing_after_the_aov_pick_still_picks_the_users_aov_back(helpers: types.ModuleType) -> None:
    # REVIEW.md TST-1095: the pick recorded as a change before its wait, so the error's put-back picks the user's AOV,
    # Beauty here, back: the AOV alone, with no load (the user, 2026-11-30)
    designer = Designer(helpers, linked=False)
    designer.frames.settle_error = 'the view took no frame'
    with pytest.raises(
        RuntimeError, match=r'^the view took no frame; the 3D view was already set: AOV Shading normal;'
    ):
        set_up(helpers, aov='Shading normal')
    assert designer.triggered() == [SAVE, ('aov', 'Shading normal'), ('aov', 'Beauty')]


@pytest.mark.parametrize(
    'options, settles, ends, said',
    [
        ({'zoom': 2}, [False], [], '+2 zoom steps' + UNSETTLED),
        ({'view': 'Top'}, [], [False], 'view Top, framed' + UNSETTLED),
        ({'mesh': 'Sphere'}, [False], [], 'Sphere' + UNSETTLED),
        # REVIEW.md TST-673: the other steps, each its own wait
        # after the channels of the graph shown before are cleared, their load settled (REVIEW.md HLP-332)
        ({'graph': 'g'}, [True, False], [], "%s, graph g's outputs on the mesh" % CLEARED + UNSETTLED),
        # that load unsettled (REVIEW.md TST-1041)
        ({'graph': 'g'}, [False], [], CLEARED + UNSETTLED + ", graph g's outputs on the mesh"),
        ({'tiling': 2.0}, [False], [], 'tiling 2' + UNSETTLED),
        (
            {'environment': 'studio', 'environment_rotation': 90.0},
            [False],
            [],
            'environment studio, rotation 90 degrees' + UNSETTLED,
        ),
        ({'aov': 'Shading normal'}, [False], [], 'AOV Shading normal' + UNSETTLED),
    ],
    ids=[
        'the view settled after the load',
        "the load's end",
        'a mesh',
        "a graph's outputs",
        "the load clearing a graph's channels",
        'the tiling',
        'the environment',
        'the AOV',
    ],
)
def test_a_step_whose_view_never_settled_says_so(
    helpers: types.ModuleType,
    capsys: pytest.CaptureFixture[str],
    options: View3dOptions,
    settles: list[bool],
    ends: list[bool],
    said: str,
) -> None:
    # REVIEW.md HLP-214: the settle's wait ended at its net and the render followed, the result saying nothing
    designer = Designer(helpers)
    designer.frames.settles, designer.frames.ends = settles, ends
    set_up(helpers, **options)
    assert next(line for line in capsys.readouterr().out.splitlines() if line.startswith('3D view: ')) == (
        '3D view: ' + said
    )


def _current(helpers: types.ModuleType, **options: Unpack[View3dOptions]) -> bool:
    """What the set-up says as the render comes of `graph`'s outputs: whether the view was seen drawing them."""
    with helpers._3d_set_up(**options).applied(None, helpers._Frames(None, None)) as applied:
        return cast(bool, applied.current)


@pytest.mark.parametrize(
    'options', [{'graph': 'g'}, {'graph': 'g', 'mesh': 'Sphere', 'aov': 'Shading normal'}], ids=['alone', 'with more']
)
def test_a_set_up_says_the_graphs_outputs_are_shown_once_the_view_drew_them(
    helpers: types.ModuleType, options: View3dOptions
) -> None:
    # the 3D shot then says its render shows them as they are now (shot3d.CURRENT)
    designer = Designer(helpers)
    assert _current(helpers, **options)
    # drawn since the outputs were put on the mesh, not since a load before them, which restarts the view too
    (since,) = designer.frames.drew_since
    assert ('trigger', ('outputs', 'g')) in since and ('trigger', RESET) not in since


@pytest.mark.parametrize(
    'options, settles, draws',
    [
        ({'view': 'Top'}, [], True),
        ({'graph': 'g', 'view': 'Top'}, [False], True),
        ({'graph': 'g'}, [False], True),
        ({'graph': 'g'}, [True, False], True),
        ({'graph': 'g', 'aov': 'Shading normal'}, [True, True, False], True),
        ({'graph': 'g'}, [], False),
    ],
    ids=[
        "no graph=, the editor's relinked",
        "the set-up's load not settled",
        'the load clearing the channels not settled',
        "the graph's step not settled",
        "the AOV's step not settled",
        'the view not seen drawing',
    ],
)
def test_a_set_up_doesnt_say_the_graphs_outputs_are_shown_when_it_cant_know(
    helpers: types.ModuleType, options: View3dOptions, settles: list[bool], draws: bool
) -> None:
    designer = Designer(helpers)
    designer.frames.settles, designer.frames.draws = settles, draws
    assert not _current(helpers, **options)


def test_a_set_up_whose_mesh_file_didnt_import_doesnt_say_the_graphs_outputs_are_shown(
    helpers: types.ModuleType, mine: str
) -> None:
    Designer(helpers).unimportable = True
    assert not _current(helpers, graph='g', mesh=mine)


HELD = (
    ", its sample count at 4, below 8: it may still have been refining, or the Rasterizer's Samples may be set below 8 "
    'or its accumulation antialiasing off (Renderer > Edit settings)'
)


def test_a_view_held_below_8_samples_says_what_may_hold_it_there(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md HLP-215, the user's decision (2026-11-21): with the Rasterizer's Samples below 8 or its accumulation
    # antialiasing off, the count never comes back to 8, and the result names the setting and where to change it
    designer = Designer(helpers, linked=False)
    designer.frames.settles, designer.frames.below = [False], HELD
    set_up(helpers, zoom=2)
    said = [line for line in capsys.readouterr().out.splitlines() if line.startswith('3D view: ')]
    assert said[0] == "3D view: +2 zoom steps (the 3D view hadn't settled within 3 s after it" + HELD + ')'


def test_an_api_error_after_a_change_says_what_was_set(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-117: the sd API's error is a BaseException, not an abort
    Designer(helpers)

    def refused(tree: 'QtWidgets.QTreeView', g: 'SDSBSCompGraph', keep: list['Kept'], *rest: object) -> None:
        raise helpers.APIException('the API refused')

    vars(helpers)['_apply_outputs'] = refused
    with pytest.raises(RuntimeError) as raised:
        set_up(helpers, 'g', 'Plane')
    assert str(raised.value) == 'the API refused; the 3D view was already set: Plane'


def test_an_abort_while_the_menus_are_looked_up_says_nothing(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    designer = Designer(helpers)

    def aborted(bar: 'QtWidgets.QMenuBar', keep: list['Kept'], *path: str) -> NoReturn:
        raise KeyboardInterrupt('an abort as the menus are looked up')

    vars(helpers)['_menu_action'] = aborted
    with pytest.raises(KeyboardInterrupt):
        set_up(helpers, 'g', 'Plane')
    assert capsys.readouterr().out == '' and designer.triggered() == []


def test_the_3d_view_before_any_graph_was_opened_is_said(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-115: Designer builds its menu bar and viewport once a graph is opened
    vars(helpers)['_visible_dock'] = lambda mw, area: SimpleNamespace(findChildren=lambda cls: [])
    with pytest.raises(RuntimeError, match=r"the 3D view isn't built yet: .*open_graph"):
        helpers._3d_dock(object())


def test_an_error_after_a_change_says_what_was_set(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md HLP-107. Then the view gets the base back, and the backup is put back (scene3d.py)
    designer = Designer(helpers)

    def failing(tree: 'QtWidgets.QTreeView', g: 'SDSBSCompGraph', keep: list['Kept'], *rest: object) -> None:
        raise RuntimeError("the Explorer's menu for graph %s didn't open" % g.getIdentifier())

    vars(helpers)['_apply_outputs'] = failing
    with pytest.raises(RuntimeError) as raised:
        set_up(helpers, 'g', 'Plane', 'Top')
    assert str(raised.value) == (
        "the Explorer's menu for graph g didn't open; the 3D view was already set: Plane, view Top, framed"
    )
    assert designer.loads[-1] == SAVED and not os.path.exists(designer.path)
    assert capsys.readouterr().out.splitlines()[-1] == (
        '3D view: put back as it was (it no longer follows the graph it showed: graph editor in the editor: the '
        "Explorer's menu for graph editor didn't open)"
    )


EVERY_OPTION = (
    'g',
    'Plane',
    'Top',
    2,
    2.0,
    [90.0, 30.0],
    [0.25, -0.4],
    'studio',
    90.0,
    1.0,
    'AdobeStandardMaterial',
    'Shading normal',
    3.0,
    16,
)
# each option the state file holds, in one load, then the graph's outputs
LOADED = (
    'Plane, view Top, framed, orbit 90 degrees right, 30 up, pan 0.25 of the view right, 0.4 down, +2 zoom steps, '
    'tiling 2, environment studio, rotation 90 degrees, exposure 1, shader model AdobeStandardMaterial, height scale 3, '
    'tessellation 16'
)
EVERY_STEP = "3D view: %s, graph g's outputs on the mesh, AOV Shading normal" % LOADED  # the AOV's step last


def test_the_line_says_what_was_set_then_that_the_view_was_put_back(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    Designer(helpers)
    set_up(helpers, *EVERY_OPTION)
    said = [line for line in capsys.readouterr().out.splitlines() if line.startswith('3D view: ')]
    assert said == [EVERY_STEP, '3D view: put back as it was']


def test_each_step_is_said_before_its_change(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-119: an abort anywhere after a change finds it said; one before it finds the step said as begun
    designer = Designer(helpers)
    vars(helpers)['print'] = lambda line: designer.events.append(('print', (line,)))
    set_up(helpers, *EVERY_OPTION)
    said = [(kind, path) for kind, path in designer.events if kind in ('print', 'trigger')]
    assert said == [
        ('trigger', SAVE),  # the base, the user's view
        ('print', ('3D view, setting: ' + LOADED,)),
        ('trigger', RESET),  # one load of every field
        ('trigger', SAVE),  # the tessellation the view shows
        ('print', ("3D view, setting: graph g's outputs on the mesh",)),
        ('trigger', ('outputs', 'g')),
        ('print', ('3D view, setting: AOV Shading normal',)),
        ('trigger', ('aov', 'Shading normal')),
        ('print', (EVERY_STEP,)),
        ('print', ('3D view, setting: the 3D view as it was',)),
        ('trigger', RESET),  # the base
        ('trigger', ('outputs', 'editor')),  # the view showed a graph's outputs: the editor's graph's again
        ('print', ('3D view: put back as it was',)),
    ]


def test_the_set_up_runs_the_shots_look_at_the_active_app_before_each_step(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-136: the 3D shot's look whether the user made Designer the active app (shot3d.py), before each step,
    # and before the put-back's load (HLP-264: the windows stayed transparent through it)
    designer = Designer(helpers)
    vars(helpers)['print'] = lambda line: designer.events.append(('print', (line,)))
    set_up(helpers, *EVERY_OPTION, between=lambda: designer.events.append(('between', ())))
    said = [event for event in designer.events if event[0] in ('print', 'between')]
    steps = [i for i, (kind, line) in enumerate(said) if kind == 'print' and line[0].startswith('3D view, setting: ')]
    assert len(steps) == 4 and all(said[i - 1] == ('between', ()) for i in steps)
    assert said[steps[-1]] == ('print', ('3D view, setting: the 3D view as it was',))


def test_a_mesh_files_framing_runs_the_shots_look_before_frame_and_before_its_second_load(
    helpers: types.ModuleType, mine: str
) -> None:
    # REVIEW.md TST-1015: as before each step (HLP-136, HLP-264), Frame and the second load included
    designer = Designer(helpers, linked=False)
    set_up(helpers, mesh=mine, orbit=[30.0, 0.0], between=lambda: designer.events.append(('between', ())))
    order = [path if kind == 'trigger' else kind for kind, path in designer.set_up() if kind in ('trigger', 'between')]
    loads = [i for i, step in enumerate(order) if step == RESET]
    assert len(loads) == 2 and order[order.index(FRAME) - 1] == 'between' and order[loads[1] - 1] == 'between'


def test_the_camera_is_the_users_moved_by_the_options_the_rest_of_the_file_kept(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # each call's moves from the view the user left (ROADMAP item 131, the user's design): the fixture's camera, Designer's
    # Default view; a turn or pan of 0 one way isn't said
    designer = Designer(helpers)
    set_up(helpers, orbit=[0.0, -20.0], pan=[0.5, 0.0])
    start = helpers._state_fields(SAVED, ['camera'])['camera']
    moved = helpers._camera_moved(start, (400.0, 300.0), (0.0, -20.0), (0.5, 0.0), 0)
    assert designer.loads[0] == helpers._state_edited(SAVED, {'camera': moved})
    said = [line for line in capsys.readouterr().out.splitlines() if line.startswith('3D view: ')]
    assert said[0] == '3D view: orbit 20 degrees down, pan 0.5 of the view right'


def files(path: str) -> dict[str, bytes]:
    """The state file `path` and its textures' folder, each file by its path relative to the version folder."""
    folder = os.path.dirname(path)
    found = {}
    for here, _, names in os.walk(folder):
        for name in names:
            found[os.path.relpath(os.path.join(here, name), folder)] = Path(here, name).read_bytes()
    return found


@pytest.mark.parametrize(
    'options',
    [{'orbit': [30.0, 0.0]}, {'mesh': 'Plane', 'tiling': 2.0}, {'graph': 'g'}],
    ids=['camera', 'mesh', 'graph'],
)
def test_the_default_state_file_and_its_folder_are_put_back_byte_for_byte(
    helpers: types.ModuleType, options: View3dOptions
) -> None:
    # the user's default state, which Designer's next launch reads too (ROADMAP item 131, the user's design)
    designer = Designer(helpers)
    before = designer.users_default()
    set_up(helpers, **options)
    assert files(designer.path) == before
    assert designer.loads[-1] == SAVED  # the view as the user left it, loaded back


def test_with_no_default_state_file_none_is_left(helpers: types.ModuleType) -> None:
    designer = Designer(helpers)
    set_up(helpers, orbit=[30.0, 0.0])
    assert files(designer.path) == {}


def test_a_leftover_backup_is_put_back_before_anything_and_said(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # a crash between an earlier call's backup and its put-back left ours as the default (ROADMAP item 131)
    designer = Designer(helpers)
    Path(designer.path).write_text('<the users/>', encoding='utf-8')
    aside = os.path.join(helpers._version_folder(), helpers.STATE_BACKUP)
    helpers._state_back_up(designer.path, aside)
    Path(designer.path).write_text('<ours, left by a crash/>', encoding='utf-8')
    set_up(helpers, orbit=[30.0, 0.0])
    assert Path(designer.path).read_text(encoding='utf-8') == '<the users/>'
    out = capsys.readouterr().out.splitlines()
    assert out[0] == '3D view: ' + helpers.LEFTOVER_PUT_BACK % designer.path


def test_a_leftover_backup_that_cant_be_put_back_is_removed_and_said(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # the user, 2026-11-26: removed automatically and said, and the call goes on
    designer = Designer(helpers)
    aside = os.path.join(helpers._version_folder(), helpers.STATE_BACKUP)
    os.makedirs(aside)  # one that records no path
    set_up(helpers, orbit=[30.0, 0.0])
    assert capsys.readouterr().out.splitlines()[0] == '3D view: ' + helpers.LEFTOVER_REMOVED % 'it records no path'
    assert len(designer.loads) == 2 and files(designer.path) == {}


def test_a_state_file_lacking_the_camera_is_refused_and_nothing_is_loaded(helpers: types.ModuleType) -> None:
    # a field the call reads, refused before anything changes; the user's file put back
    designer = Designer(helpers)
    designer.state = SAVED.replace('<name>Default Camera</name>', '<name>Another Camera</name>')
    Path(designer.path).write_text('<the users/>', encoding='utf-8')
    with pytest.raises(RuntimeError, match="holds the camera's <local_transform> 0 times"):
        set_up(helpers, orbit=[30.0, 0.0])
    assert designer.loads == [] and designer.changes() == []
    assert files(designer.path) == {helpers.STATE_NAME: b'<the users/>'}


def alike(a: 'Pose', b: 'Pose', abs_tol: float = 1e-6) -> bool:
    """Two poses alike, as written in a state file and read back: each value to 9 significant digits, within `abs_tol`
    near 0. A camera far away gives the point it looks at back within 1e-8 of its distance."""
    values = zip([*a.target, *a[1:]], [*b.target, *b[1:]], strict=True)
    return all(math.isclose(x, y, rel_tol=1e-8, abs_tol=abs_tol) for x, y in values)


@pytest.mark.parametrize(
    'shown, mesh, framed',
    [('Rounded Cube', None, 'Rounded Cube'), ('plane', None, 'plane'), ('Rounded Cube', 'Torus', TORUS)],
    ids=["Designer's own mesh shown", 'the Plane shown', 'mesh='],
)
def test_a_view_is_framed_for_the_mesh_it_shows(
    helpers: types.ModuleType, shown: str, mesh: str | None, framed: str
) -> None:
    # the table of Frame's framing (state3d.FRAMING). The fixture's mesh is Designer's default, the Rounded cube, by
    # another id than the Scene menu's, and framed as the cube; the Plane's framing is another (REVIEW.md TST-948). With
    # mesh=, the new mesh's, written in the same load
    designer = Designer(helpers)
    users = designer.state = SAVED.replace('<id>Rounded Cube</id>', '<id>%s</id>' % shown)
    set_up(helpers, mesh=mesh, view='Top')
    assert alike(
        helpers._state_fields(designer.loads[0], ['camera'])['camera'], helpers._framed(framed, 'Top', (400, 300))
    )
    # REVIEW.md TST-921: the user's view loaded back, its mesh with it; the user's as it was before the run, as each load
    # makes the state the file it read (TST-956)
    assert designer.loads[-1] == users


@pytest.mark.parametrize(
    'options, viewport',
    [
        ({'tiling': 1.0}, (400, 300)),
        ({'environment': 'panorama_map', 'environment_rotation': 0.0, 'environment_exposure': 0.0}, (400, 300)),
        ({'mesh': 'Sphere'}, (400, 300)),
        # REVIEW.md HLP-265: Designer saves its Default camera at yaw 45.0000024 and pitch 29.9999973, its target 1e-5
        # off, the fixture's; framed in a viewport taller than wide, the cube's distance is FRAMING's
        ({'view': 'Default'}, (300, 400)),
    ],
    ids=['a tiling', 'the light', 'a mesh', 'a view'],
)
def test_a_set_up_that_changed_nothing_loads_nothing(
    helpers: types.ModuleType, options: View3dOptions, viewport: tuple[int, int]
) -> None:
    # values the view shows already, the fixture's (the mesh the Scene menu checks): no load, so nothing to put back,
    # and no load's wait (REVIEW.md HLP-195)
    designer = Designer(helpers, viewport=viewport)
    designer.mesh = 'Sphere'
    assert set_up(helpers, **options) is False
    assert designer.loads == [] and RESET not in designer.triggered()


AOV_BACK = ('aov', 'Material roughness')  # the user's AOV picked again: after a load, or by an AOV-only put-back


@pytest.mark.parametrize(
    'options, picks, loads',
    [
        ({'orbit': [30.0, 0.0]}, [], 2),  # the set-up's load and the put-back's, which leaves Beauty
        ({'aov': 'Shading normal'}, [('aov', 'Shading normal'), ('aov', 'Beauty')], 0),  # Beauty picked back
    ],
    ids=["the put-back's load", 'the AOV alone'],
)
def test_an_aov_menu_checking_none_is_left_on_beauty_by_the_put_back(
    helpers: types.ModuleType, options: View3dOptions, picks: list[tuple[str, ...]], loads: int
) -> None:
    # after a switch from OpenGL back to the Rasterizer the menu checks none until a load checks Beauty (facts'
    # aov_menu.py, a probe): the user's AOV reads as none, so no pick shows it again after a load, which leaves
    # Beauty. With the AOV alone nothing is loaded, and Beauty is picked back, as the load would leave it (scene3d.py's
    # step 6; the user, 2026-11-30: "One sentence in docs", then "Menu pick, no reload")
    designer = Designer(helpers, linked=False)
    designer.aov = 'none checked'  # a name the menu lacks: none of its entries checked
    assert helpers._aov_shown(object(), []) is None
    set_up(helpers, **options)
    assert designer.aov == 'Beauty' and [path for path in designer.triggered() if path[0] == 'aov'] == picks
    assert len(designer.loads) == loads


def test_the_aov_shown_is_set_back_after_each_load(helpers: types.ModuleType) -> None:
    # a load puts it back to Beauty (scene3d.py)
    designer = Designer(helpers)
    designer.aov = 'Material roughness'
    set_up(helpers, orbit=[30.0, 0.0])
    after = [path for path in designer.triggered() if path in (RESET, AOV_BACK)]
    assert after == [RESET, AOV_BACK] * 2 and designer.aov == 'Material roughness'


@pytest.mark.parametrize(
    'options, triggered',
    [
        # the AOV alone: the user's picked back, nothing loaded
        ({'aov': 'Shading normal'}, [SAVE, ('aov', 'Shading normal'), AOV_BACK]),
        (
            {'orbit': [30.0, 0.0], 'aov': 'Shading normal'},
            [SAVE, RESET, AOV_BACK, ('aov', 'Shading normal'), RESET, AOV_BACK],
        ),
    ],
    ids=['alone', 'after a load'],
)
def test_the_aov_given_is_rendered_and_the_users_set_back_after(
    helpers: types.ModuleType, options: View3dOptions, triggered: list[tuple[str, ...]]
) -> None:
    # ROADMAP item 81: its step last, after the user's AOV shown again after the loads. With another step, the
    # put-back's load, as for every other step, puts it back to Beauty, then shows the user's again (the plan's choice,
    # 2026-11-29); alone, one pick of the user's (the user, 2026-11-30: "Menu pick, no reload")
    designer = Designer(helpers, linked=False)
    designer.aov = 'Material roughness'
    rendered: list[str] = []
    set_up(helpers, render=lambda: rendered.append(designer.aov), **options)
    assert designer.triggered() == triggered
    assert rendered == ['Shading normal'] and designer.aov == 'Material roughness'


@pytest.mark.parametrize(
    'settles, unsettled', [([], ''), ([True, False], UNSETTLED)], ids=['settled', 'the view never settled']
)
def test_an_aov_alone_is_picked_back_after_the_shots_look_with_no_load_and_no_relink(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], settles: list[bool], unsettled: str
) -> None:
    # the user, 2026-11-30 ("Menu pick, no reload"): the base's load would import a mesh file of the user's again, and
    # relink the editor's graph through the Explorer, restoring nothing the shot changed. The view shows a graph's
    # outputs here, so a load would relink. The put-back's lines are said as after a load, its wait's too (REVIEW.md
    # TST-918)
    designer = Designer(helpers)
    designer.aov = 'Material roughness'
    designer.frames.settles = settles  # the step's pick, then the pick back
    set_up(helpers, aov='Shading normal', between=lambda: designer.events.append(('between', ())))
    assert [event for event in designer.put_back() if event[0] in ('between', 'trigger', 'wait')] == [
        ('between', ()),  # the shot's look first, as before each step (REVIEW.md HLP-264)
        ('trigger', AOV_BACK),
        ('wait', ('settled',)),  # the pick back waited for (_aov_back), as after a load
    ]
    assert designer.loads == [] and designer.aov == 'Material roughness'
    assert capsys.readouterr().out.splitlines() == [
        '3D view, setting: AOV Shading normal',
        '3D view: AOV Shading normal',
        '3D view, setting: the 3D view as it was',
        '3D view: put back as it was' + unsettled,
    ]
    assert not os.path.exists(designer.path)  # the Designer had no default state file: none left


@pytest.mark.parametrize(
    'options, linked, relinked',
    [
        ({'orbit': [30.0, 0.0]}, True, [('outputs', 'editor'), ('outputs', 'editor')]),
        ({'orbit': [30.0, 0.0], 'graph': 'g'}, True, [('outputs', 'g'), ('outputs', 'editor')]),
        ({'orbit': [30.0, 0.0]}, False, []),
        ({'graph': 'g'}, False, [('outputs', 'g')]),
        ({'tiling': 2.0}, True, [('outputs', 'editor'), ('outputs', 'editor')]),
    ],
    ids=['a camera', 'a camera and a graph', 'not linked', 'a graph, not linked', 'a tiling'],
)
def test_a_view_that_showed_a_graphs_outputs_shows_the_editors_graphs_after_each_load(
    helpers: types.ModuleType, options: View3dOptions, linked: bool, relinked: list[tuple[str, ...]]
) -> None:
    # nothing tells which graph it showed, so the editor's is relinked; a view that showed none is left so (the user's
    # choice, 2026-11-26)
    designer = Designer(helpers, linked=linked)
    set_up(helpers, **options)
    assert [path for path in designer.triggered() if path[0] == 'outputs'] == relinked


@pytest.mark.parametrize(
    'editor, said',
    [
        (
            Graph('one', 1, usages=()),
            # no channel is named after it (view3d._channel_entry); the relink keeps the Explorer's path (the lead,
            # 2026-11-28)
            'the graph it showed: graph one in the editor has one output, with no usage, which names the channel it'
            ' shows in',
        ),
        (
            Graph('one', 1, usages=('diffuse',)),
            # REVIEW.md TST-1050: refused once Designer's menu listed the channels (view3d.NO_CHANNEL), and said
            "the graph it showed: graph one in the editor: graph one's one output, of usage diffuse, has no channel in"
            " the mesh's material: its shader model's channels take ambientOcclusion, baseColor, metalness (metallic),"
            ' normal and specularRoughness (roughness)',
        ),
        (None, 'the graph it showed: no graph is open in the editor'),
        # REVIEW.md HLP-282, measured: the Explorer's menu takes it with no error and puts nothing on the mesh
        (Graph('empty', 0), 'the graph it showed: graph empty in the editor has no outputs to show'),
    ],
    ids=['one output with no usage', 'one output no channel takes', 'no graph', 'no outputs'],
)
def test_a_view_whose_graph_cant_be_relinked_is_said_to_follow_it_no_longer_and_keeps_its_textures(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], editor: Graph | None, said: str
) -> None:
    designer = Designer(helpers)
    designer.editor = editor
    set_up(helpers, orbit=[30.0, 0.0])
    # REVIEW.md HLP-405, HLP-408: also when Designer's menu is the first to tell
    assert base_colour(designer.read[-1]) == b'ours'
    lines = [line for line in capsys.readouterr().out.splitlines() if line.startswith('3D view: ')]
    assert lines == [
        '3D view: orbit 30 degrees right (it no longer follows %s)' % said,
        '3D view: put back as it was (it no longer follows %s)' % said,
    ]
    assert [path for path in designer.triggered() if path[0] == 'outputs'] == []


def test_an_editors_graph_of_one_output_is_relinked_after_each_load(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # ROADMAP item 79: through Designer's menu of the channels, as graph= puts it (the lead, 2026-11-28: the relink
    # puts a one-output graph back too)
    designer = Designer(helpers)
    designer.editor = Graph('one', 1)
    set_up(helpers, orbit=[30.0, 0.0])
    assert [path for path in designer.triggered() if path[0] == 'outputs'] == [('outputs', 'one')] * 2
    assert 'no longer follows' not in capsys.readouterr().out


def test_a_relink_puts_the_outputs_back_on_the_materials_that_showed_them(helpers: types.ModuleType, mine: str) -> None:
    # REVIEW.md HLP-312: on a mesh of several materials Designer asks which material; the base's Save names the
    # textures of each that showed a graph's outputs (state3d._materials_linked; measured 2026-11-27)
    designer = Designer(helpers)
    obj = mapped(with_materials(showing(mine), 'first', 'second'), 'first', 'second')
    designer.state = obj.replace('_resources/default_', '_moved/default_').replace('_resources/second_', '_moved/')
    designer.mesh = None
    set_up(helpers, orbit=[30.0, 0.0])
    assert designer.applied == [['first'], ['first']]  # the set-up's relink, then the put-back's


def test_graph_clears_the_channels_an_earlier_graph_fed_in_a_load_before_its_outputs(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md HLP-332, measured 2026-11-28: View Outputs In 3D View leaves the channels the graph's outputs don't feed
    # as an earlier graph fed them; a load of the state naming none of its textures clears them. The put-back loads the
    # user's view, its textures named
    designer = Designer(helpers)
    set_up(helpers, 'g')
    steps = [path for path in designer.triggered() if path in (RESET, ('outputs', 'g'))]
    assert steps == [RESET, ('outputs', 'g'), RESET]
    said = "3D view: %s, graph g's outputs on the mesh" % CLEARED
    assert said in capsys.readouterr().out.splitlines()
    folder = designer.resources(designer.path)
    assert designer.loads == [helpers._state_unlinked(SAVED, folder), SAVED]
    assert helpers._materials_linked(SAVED, folder) == ['Default']  # the fixture names textures: something cleared


def test_graph_on_a_view_naming_no_texture_takes_no_load_before_its_outputs(helpers: types.ModuleType) -> None:
    designer = Designer(helpers)
    designer.state = helpers._state_unlinked(SAVED, designer.resources(designer.path))
    set_up(helpers, 'g')
    assert [path for path in designer.set_up() if path == ('trigger', RESET)] == []
    assert designer.loads == [designer.state]  # the put-back's alone


def test_graph_on_a_view_naming_no_texture_at_the_users_height_scale_takes_a_load_said_as_it_is(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # measured 2026-12-16: such a view, loaded, then graph='s outputs, showed the relief at Designer's own strength. No
    # graph was shown before, so the line doesn't say its channels were cleared
    designer = Designer(helpers, linked=False)
    users = designer.state = of_the_users_relief(helpers._state_unlinked(SAVED, designer.resources(designer.path)))
    set_up(helpers, 'g')
    assert designer.loads == [given(users)] * 2  # then the put-back's
    said = "3D view: the material's height scale and level kept, graph g's outputs on the mesh"
    assert said in capsys.readouterr().out.splitlines()


def test_graph_clears_the_earlier_graphs_channels_in_the_load_the_set_up_makes_anyway(
    helpers: types.ModuleType,
) -> None:
    # one load, the camera's, not two
    designer = Designer(helpers)
    set_up(helpers, 'g', orbit=[30.0, 0.0])
    assert [path for kind, path in designer.set_up() if kind == 'trigger' and path == RESET] == [RESET]
    folder = designer.resources(designer.path)
    assert helpers._materials_linked(designer.loads[0], folder) == []
    assert helpers._state_fields(designer.loads[0], ['camera']) != helpers._state_fields(SAVED, ['camera'])


def of_the_users_relief(content: str) -> str:
    """The state file `content` as a Save holds it once the user set Height scale 3 under OpenPBR Surface: in the
    material's parameters, and in the renderer's copy of them (measured 2026-12-16)."""
    for tag in ('heightScale', 'geometry_height_scale'):
        content = content.replace('<%s>*float(1)<' % tag, '<%s>float(3)<' % tag)
    return content


def given(users: str) -> str:
    """The user's state file `users` (of_the_users_relief) as each load writes it: the renderer's copy at Designer's
    own."""
    return users.replace('<geometry_height_scale>float(3)<', '<geometry_height_scale>*float(1)<')


def reliefs(content: str) -> list[str]:
    """Each height scale the state file `content` holds: the renderer's copies, then the materials' own."""
    return re.findall(r'<(?:geometry_height_scale|heightScale)>([^<]*)<', content)


@pytest.mark.parametrize(
    'options',
    [{}, {'orbit': [30.0, 0.0]}, {'mesh': 'Plane'}, {'height_scale': 3.0, 'tessellation': 1}],
    ids=['graph= alone', 'a camera', 'another mesh', 'the height scale held already'],
)
def test_graphs_outputs_come_after_a_load_that_gives_the_renderer_the_users_height_scale(
    helpers: types.ModuleType, options: View3dOptions
) -> None:
    # measured 2026-12-16: with the renderer's copy at the user's 3 in that load, the outputs showed at Designer's own
    # strength, 1 (state3d.RELIEF_COPIES). One load, then the put-back's
    designer = Designer(helpers)
    users = designer.state = of_the_users_relief(SAVED)
    set_up(helpers, 'g', **options)
    assert len(designer.loads) == 2 and designer.loads[1] == given(users)
    assert (reliefs(designer.loads[0]), reliefs(users)) == (['*float(1)', 'float(3)'], ['float(3)'] * 2)


def test_a_switch_to_openpbr_gives_the_renderer_the_height_scale_before_graphs_outputs(
    helpers: types.ModuleType,
) -> None:
    # REVIEW.md HLP-407, measured: 8 rows of relief for the 3 asked, or for the user's own, from a view under another
    # model, whose file holds no copy of it; 25 with the copies written in that load
    designer = Designer(helpers)
    users = designer.state = re.sub(r'\s*<(geometry_height_\w+)>[^<]*</\1>', '', SAVED.replace(OPENPBR, USD_MODEL))
    assert reliefs(users) == ['*float(1)']
    set_up(helpers, 'g', shader_model='OpenPBR Surface', height_scale=3.0)
    assert [reliefs(load) for load in designer.loads] == [['*float(1)', 'float(3)'], ['*float(1)']]


@pytest.mark.parametrize('linked', [True, False], ids=["a view showing a graph's outputs", 'a view showing none'])
def test_the_put_back_gives_the_renderer_the_users_height_scale(helpers: types.ModuleType, linked: bool) -> None:
    # REVIEW.md HLP-400, measured: the user's state loaded back as it was saved, over a view showing no graph, then a
    # graph's outputs put on the mesh by the user: 8 rows of relief, Designer's own strength, not 25, their 3. With the
    # renderer's copy at Designer's own in that load, 25. So over a view that showed the graph, its textures named: 25.
    # A put-back after graph=: the tests above
    designer = Designer(helpers, linked=linked)
    view = SAVED if linked else helpers._state_unlinked(SAVED, designer.resources(designer.path))
    users = designer.state = of_the_users_relief(view)
    set_up(helpers, height_scale=1.0)
    assert designer.loads[-1] == given(users) != users


@pytest.mark.parametrize('shown', [True, False], ids=['the file shown already', 'the file loaded by the call'])
def test_graphs_outputs_on_a_mesh_file_framed_come_after_a_load_that_gives_the_renderer_its_height_scale(
    helpers: types.ModuleType, mine: str, shown: bool
) -> None:
    # the last load before the outputs is the one after Frame, written from a Save, whose copy holds the height scale
    # the renderer was given (`imported`, as Designer saves it). It names no texture either, so no other load clears the
    # channels
    designer = Designer(helpers)
    users = designer.state = of_the_users_relief(showing(mine) if shown else SAVED)
    designer.mesh = None if shown else 'Rounded cube'
    designer.imported = of_the_users_relief
    set_up(helpers, 'g', None if shown else mine, 'Top')
    assert len(designer.loads) == (2 if shown else 3) and designer.loads[-1] == given(users)
    assert reliefs(designer.loads[-2]) == ['*float(1)', 'float(3)']
    assert helpers._materials_linked(designer.loads[-2], designer.resources(designer.path)) == []


def test_a_set_up_without_graph_loads_the_users_state_its_textures_named(helpers: types.ModuleType) -> None:
    # REVIEW.md TST-1046: only graph= clears an earlier graph's channels; a set-up without graph= loads the textures
    # the user's state names (scene3d.py)
    designer = Designer(helpers)
    set_up(helpers, orbit=[30.0, 0.0])
    folder = designer.resources(designer.path)
    assert [helpers._materials_linked(load, folder) for load in designer.loads] == [['Default'], ['Default']]


def test_graphs_outputs_go_on_every_material(helpers: types.ModuleType) -> None:
    # the user's choice (2026-11-27, "Every material"): the call asked for those outputs (REVIEW.md HLP-312)
    designer = Designer(helpers)
    set_up(helpers, 'g')
    assert designer.applied[0] == ()


def test_the_users_default_state_file_is_the_one_backed_up_and_put_back(
    helpers: types.ModuleType, tmp_path: Path
) -> None:
    # Project settings > 3D View: Designer saves and loads that file, its textures beside it (measured 2026-11-26)
    own = tmp_path / 'project' / 'mine.sbsscn'
    os.makedirs(own.parent)
    own.write_text('<the users own/>', encoding='utf-8')
    Path(helpers._version_folder(), 'user_project.sbsprj').write_text(
        '<root><preferences><view3d><stateSaveFileUrl>file://%s</stateSaveFileUrl></view3d></preferences></root>' % own,
        encoding='utf-8',
    )
    designer = Designer(helpers)
    designer.path = str(own)
    set_up(helpers, orbit=[30.0, 0.0])
    assert own.read_text(encoding='utf-8') == '<the users own/>' and len(designer.loads) == 2
    assert not os.path.exists(os.path.join(helpers._version_folder(), helpers.STATE_NAME))


def test_an_error_in_the_render_still_puts_the_view_and_the_file_back(helpers: types.ModuleType) -> None:
    designer = Designer(helpers)

    def failing() -> NoReturn:
        raise RuntimeError("the 3D view isn't drawn")

    with pytest.raises(RuntimeError, match="isn't drawn"):
        set_up(helpers, orbit=[30.0, 0.0], render=failing)
    assert designer.loads[-1] == SAVED and files(designer.path) == {}


def test_a_load_ends_only_once_the_scene_menu_checks_a_mesh_again(helpers: types.ModuleType) -> None:
    # REVIEW.md TST-917: Designer reads the file once Reset Scene has returned; till the load has ended the Scene menu
    # checks no mesh, though it checks other entries (Display UVs in 2D View). Each load's end, read as its wait starts
    # and once Designer's event loop has run, then the camera's file loaded, and the user's after it
    designer = Designer(helpers)
    set_up(helpers, orbit=[30.0, 0.0])
    assert designer.frames.states == [[False, True], [False, True]]
    assert designer.loads[1] == SAVED


def test_a_load_of_a_mesh_of_the_users_own_ends_once_the_materials_menu_lists_one_in_use(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # measured 2026-11-27: the Scene menu checks no mesh for a mesh of the user's own, a file:// id (REVIEW.md
    # HLP-283), and the Samba FBX's import outlasted the view's restart and settle (REVIEW.md HLP-289): a Save then held
    # no mesh. As Reset Scene returns, the Materials menu lists none in use, and the mesh's own once its import ended,
    # the same file's again too. Read as each wait starts and once Designer's event loop has run, IMPORT_LIMIT at most
    designer = Designer(helpers, linked=False)
    designer.state, designer.mesh = USERS, None
    set_up(helpers, orbit=[30.0, 0.0])
    steps = [SAVE, RESET, 'loaded', 'settled', RESET, 'loaded', 'settled']
    assert designer.steps(designer.events) == steps, designer.events
    assert designer.frames.states == [[False, True], [False, True]]
    assert designer.frames.limits == [helpers.IMPORT_LIMIT] * 2
    said = [line for line in capsys.readouterr().out.splitlines() if line.startswith('3D view: ')]
    assert said == ['3D view: orbit 30 degrees right', '3D view: put back as it was']


def test_each_load_waits_as_the_mesh_of_the_file_it_loads_says(helpers: types.ModuleType) -> None:
    # REVIEW.md TST-949: the base a mesh of the user's own, the set-up's file the Sphere: the set-up's load waits on the
    # Scene menu, the put-back's on the Materials menu
    designer = Designer(helpers, linked=False)
    designer.state = USERS
    set_up(helpers, mesh='Sphere')
    assert designer.steps(designer.events) == [SAVE, RESET, 'loaded', 'settled', RESET, 'loaded', 'settled']
    assert designer.frames.limits == [helpers.SETTLE_LIMIT, helpers.IMPORT_LIMIT]


def test_a_light_set_in_a_file_with_no_mesh_id_is_loaded_as_one_of_a_listed_mesh(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-287: every load read the file's mesh after writing it, and refused one with none, though the call
    # read no mesh: refused after its step was said and the file written
    designer = Designer(helpers, linked=False)
    users = designer.state = SAVED.replace('<id>Rounded Cube</id>', '')  # kept: each load makes the state its file
    set_up(helpers, environment_exposure=1.0)
    assert designer.loads == [helpers._state_edited(users, {'exposure': 1.0}), users]
    assert designer.steps(designer.events) == [SAVE, RESET, 'loaded', 'settled', RESET, 'loaded', 'settled']


def test_the_put_back_loads_the_users_view_before_it_puts_the_backup_back(helpers: types.ModuleType) -> None:
    # REVIEW.md TST-917: Designer reads the file in the load's wait; the user's file put back before it would be loaded
    designer = Designer(helpers)
    Path(designer.path).write_text('<the users own default/>', encoding='utf-8')
    set_up(helpers, orbit=[30.0, 0.0])
    assert designer.loads[-1] == SAVED
    assert Path(designer.path).read_text(encoding='utf-8') == '<the users own default/>'


def test_the_put_backs_load_is_waited_for_its_end_then_the_view_at_rest(helpers: types.ModuleType) -> None:
    # REVIEW.md TST-918: the put-back's Reset Scene, then its waits, as the camera's (scene3d.py)
    designer = Designer(helpers, linked=False)
    set_up(helpers, orbit=[30.0, 0.0])
    assert designer.steps(designer.put_back()) == [RESET, 'loaded', 'settled']


@pytest.mark.parametrize(
    'settles, ends', [([True, False], []), ([], [True, False])], ids=['the view at rest', "the load's end"]
)
def test_a_put_back_whose_view_never_settled_says_so(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], settles: list[bool], ends: list[bool]
) -> None:
    # REVIEW.md TST-918: the put-back's wait, said as the steps' are
    designer = Designer(helpers, linked=False)
    designer.frames.settles, designer.frames.ends = settles, ends
    set_up(helpers, orbit=[30.0, 0.0])
    said = [line for line in capsys.readouterr().out.splitlines() if line.startswith('3D view: ')]
    assert said == ['3D view: orbit 30 degrees right', '3D view: put back as it was' + UNSETTLED]


@pytest.mark.parametrize('render_fails', [True, False], ids=['after an error', 'after the render'])
def test_a_put_back_that_fails_still_puts_the_file_back_and_says_so(
    helpers: types.ModuleType, render_fails: bool
) -> None:
    # REVIEW.md TST-918: the user's default state file and folder put back whatever the put-back's load did; after an
    # error, the put-back's own said after it, not in its place
    designer = Designer(helpers)
    before = designer.users_default()
    designer.load_error = (2, 'Reset Scene failed')  # the put-back's load

    def failing() -> NoReturn:
        raise RuntimeError("the 3D view isn't drawn")

    with pytest.raises(RuntimeError) as raised:
        set_up(helpers, orbit=[30.0, 0.0], render=failing if render_fails else None)
    assert str(raised.value) == (
        "the 3D view isn't drawn; and putting the 3D view back failed: Reset Scene failed"
        if render_fails
        else 'Reset Scene failed'
    )
    assert files(designer.path) == before


def test_a_put_backs_look_that_fails_is_said_and_the_users_view_loaded_all_the_same(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md HLP-272: the shot's look raises once Designer's window went off screen each time it was brought back;
    # raised at the put-back, the view kept the shot's camera
    designer = Designer(helpers, linked=False)
    failed = "the 3D view isn't drawn: Designer's window went off screen again"

    def between() -> None:
        if ('render', ()) in designer.events:
            raise RuntimeError(failed)

    set_up(helpers, orbit=[30.0, 0.0], between=between)
    assert designer.loads[-1] == SAVED
    said = [line for line in capsys.readouterr().out.splitlines() if line.startswith('3D view')]
    assert said[-2:] == [
        '3D view, setting: the 3D view as it was',
        '3D view: put back as it was (the look before it failed: %s)' % failed,
    ]


@pytest.mark.parametrize('yaw', [-180.0, -179.99999, 180.00001], ids=['-180', 'just past -180', 'just past 180'])
def test_a_pose_at_back_is_one_whichever_side_of_the_turn_its_yaw_is(helpers: types.ModuleType, yaw: float) -> None:
    # REVIEW.md HLP-273: Designer's Back camera decodes near 180, on either side by its noise's sign (179.999995 once,
    # 2026-11-26); view='Back' gives 180
    back = helpers.Pose((0.0, 0.0, 0.0), 180.0, 0.0, 147.78)
    assert helpers._same_pose(back, back._replace(yaw=yaw))
    assert not helpers._same_pose(back, back._replace(yaw=179.0))


def test_override_material_is_set_back_after_each_load(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-267, measured: a load turns each material's Materials > Override Material on, though the file holds
    # it off
    designer = Designer(helpers, linked=False)
    designer.overridden = {'Default': False}
    set_up(helpers, orbit=[30.0, 0.0])
    after = [path for path in designer.triggered() if path in (RESET, ('override', 'Default'))]
    assert after == [RESET, ('override', 'Default')] * 2 and designer.overridden == {'Default': False}


def test_override_material_is_set_back_on_each_material_by_its_name_whatever_the_menus_order(
    helpers: types.ModuleType,
) -> None:
    # measured 2026-11-27: the Materials menu lists the materials overridden first, so its order follows their Override
    # Material. Set back in that order, a load turning each on would set `second` off and leave `first` on; and the
    # Plane loaded over the project's OBJ's state took `first`'s off on its Default, which then didn't show its shader
    # model (REVIEW.md HLP-315, HLP-311)
    designer = Designer(helpers, linked=False)
    designer.overridden = {'first': False, 'second': True}
    set_up(helpers, orbit=[30.0, 0.0])
    assert designer.overridden == {'first': False, 'second': True}


def test_override_material_of_a_material_the_base_doesnt_name_is_left_as_a_load_lists_it(
    helpers: types.ModuleType, mine: str
) -> None:
    # REVIEW.md HLP-315, TST-1007: a preset view with Default's Override off, switched to a mesh file whose load lists
    # its own materials beside Default: Default set back, the new ones left on, as the fake's load turns each on
    designer = Designer(helpers, linked=False)
    designer.overridden, designer.loaded_materials = {'Default': False}, ['Default', 'only']
    rendered: list[dict[str, bool]] = []
    set_up(helpers, mesh=mine, render=lambda: rendered.append(dict(designer.overridden)))
    assert rendered == [{'Default': False, 'only': True}]


def test_override_material_is_set_back_after_each_relink(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-291, measured: the Explorer's View Outputs In 3D View turns Override Material on by itself, so the
    # relink after each load turned it on again once the load's had been set back; the render was overridden
    designer = Designer(helpers)
    designer.overridden = {'Default': False}
    rendered: list[dict[str, bool]] = []
    set_up(helpers, orbit=[30.0, 0.0], render=lambda: rendered.append(dict(designer.overridden)))
    after = [path for path in designer.triggered() if path in (RESET, ('override', 'Default')) or path[0] == 'outputs']
    assert after == [RESET, ('override', 'Default'), ('outputs', 'editor'), ('override', 'Default')] * 2
    assert rendered == [{'Default': False}] and designer.overridden == {'Default': False}


@pytest.mark.parametrize('settles', [[True, False], [False, False]], ids=['the relink alone', 'the load too'])
def test_a_relink_that_didnt_settle_is_said_once(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], settles: list[bool]
) -> None:
    # REVIEW.md HLP-292: the relink's wait after the load said nothing of a view that hadn't settled
    designer = Designer(helpers)
    designer.frames.settles = list(settles)  # the load's settle, then the relink's
    set_up(helpers, orbit=[30.0, 0.0])
    said = [line for line in capsys.readouterr().out.splitlines() if line.startswith('3D view: ')]
    assert said[0] == '3D view: orbit 30 degrees right' + UNSETTLED, said


def test_a_view_that_didnt_settle_after_the_aov_set_back_is_said(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md HLP-292: the waits after the AOV and Override Material set back after a load said nothing; with no
    # relink, the AOV's is the step's last
    designer = Designer(helpers, linked=False)
    designer.aov = 'Material roughness'
    designer.frames.settles = [True, False]  # the load's settle, then the AOV's
    set_up(helpers, orbit=[30.0, 0.0])
    said = [line for line in capsys.readouterr().out.splitlines() if line.startswith('3D view: ')]
    assert said[0] == '3D view: orbit 30 degrees right' + UNSETTLED, said


def test_a_view_that_didnt_settle_after_override_material_set_back_is_said(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md TST-954: the set-back's wait folded into the load's result, untested; with no relink, it is the step's
    # last
    designer = Designer(helpers, linked=False)
    designer.overridden = {'Default': False}
    designer.frames.settles = [True, False]  # the load's settle, then the set-back's
    set_up(helpers, orbit=[30.0, 0.0])
    said = [line for line in capsys.readouterr().out.splitlines() if line.startswith('3D view: ')]
    assert said[0] == '3D view: orbit 30 degrees right' + UNSETTLED, said


def test_graphs_outputs_put_on_the_mesh_leave_override_material_on(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-291: graph= turns it on, as the Explorer's menu does, and the call asked for those outputs; the
    # put-back sets it back
    designer = Designer(helpers)
    designer.overridden = {'Default': False}
    rendered: list[dict[str, bool]] = []
    set_up(helpers, 'g', render=lambda: rendered.append(dict(designer.overridden)))
    assert rendered == [{'Default': True}] and designer.overridden == {'Default': False}


def test_override_material_on_as_a_load_leaves_it_is_left_alone(helpers: types.ModuleType) -> None:
    designer = Designer(helpers, linked=False)
    set_up(helpers, orbit=[30.0, 0.0])
    assert ('override', 'Default') not in designer.triggered() and designer.overridden == {'Default': True}


@pytest.mark.parametrize('found', [True, False], ids=['a file of the users', 'none'])
def test_a_save_that_didnt_write_the_default_state_file_is_refused_and_nothing_loaded(
    helpers: types.ModuleType, tmp_path: Path, found: bool
) -> None:
    # REVIEW.md HLP-268: Designer saves the Default State File it started with; a call reading another, set in Project
    # settings since, would edit and load that one. Refused once the Save has run, what was backed up put back
    designer = Designer(helpers)
    designer.saves_to = str(tmp_path / 'started_with.sbsscn')
    if found:
        Path(designer.path).write_text('<the users/>', encoding='utf-8')
    with pytest.raises(RuntimeError, match='takes a restart of Designer') as raised:
        set_up(helpers, orbit=[30.0, 0.0])
    assert designer.path in str(raised.value)
    # REVIEW.md HLP-274: the file Designer started with lost what it held, with no backup
    assert "The file Designer started with now holds the session's state" in str(raised.value)
    assert designer.loads == [] and designer.changes() == []
    assert files(designer.path) == ({helpers.STATE_NAME: b'<the users/>'} if found else {})


def test_a_relink_with_the_explorer_hidden_is_said_to_follow_the_graph_no_longer(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md HLP-269: with no graph=, a hidden Explorer refuses nothing, and the relink after the load says why not
    designer = Designer(helpers, hidden=('explorer',))
    set_up(helpers, orbit=[30.0, 0.0])
    said = [line for line in capsys.readouterr().out.splitlines() if line.startswith('3D view: ')]
    assert said[0] == (
        '3D view: orbit 30 degrees right (it no longer follows the graph it showed: graph editor in the editor: the'
        " Explorer panel isn't visible (Windows > Explorer))"
    )
    assert [path for path in designer.triggered() if path[0] == 'outputs'] == []


def test_a_relink_that_didnt_run_isnt_waited_for(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-269: nothing changed, so no restart to wait for (scene3d.py); one output with no usage isn't
    # relinked
    designer = Designer(helpers)
    designer.editor = Graph('one', 1, usages=())
    set_up(helpers, orbit=[30.0, 0.0])
    assert designer.steps(designer.set_up()) == [SAVE, RESET, 'loaded', 'settled']


def test_the_camera_said_gives_each_value_to_3_digits(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-269
    said = helpers._camera_said(None, (12.3456, 0.0), (0.123456, -0.5), 0)
    assert said == 'orbit 12.3 degrees right, pan 0.123 of the view right, 0.5 down'


def test_tries_failing_for_different_reasons_say_each_one(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-153: "in each of N tries" was said with the last try's reason
    _menus(Menu(VIEW, closed_as_faded=True), None, None)
    with pytest.raises(RuntimeError) as raised:
        _outputs_applied(helpers, _looked)
    assert str(raised.value) == (
        "the Explorer's menu for graph g: closed before its action was picked, then didn't open, then didn't open "
        '(%d tries)' % helpers.MENU_TRIES
    )


def test_a_fade_that_raises_closes_the_menu_at_once_and_says_why(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-153: fade and pick run in one slot; a fade raising left the menu open until the guard closed it, 5 s
    # later, said not to have opened. Picked from then, the action would run with the menu not transparent
    class Unheld(MenuWindow):
        def hold(self, window: int) -> None:
            raise RuntimeError('no window to hold')

    vars(helpers)['_MacWindow'] = Unheld
    menu = Menu(VIEW)
    _menus(menu)
    # and still open as the look's handler asks for the popup it left open (REVIEW.md HLP-177)
    qt('QtWidgets').QApplication.activePopupWidget.side_effect = [None, menu, menu]

    def send_event(timers: list[Timer]) -> None:
        with pytest.raises(RuntimeError, match='no window to hold'):  # a slot's: Qt prints it and goes on
            _looked(timers)

    with pytest.MonkeyPatch.context() as patched:
        patched.setattr(sys, 'platform', 'darwin')
        with pytest.raises(RuntimeError) as raised:
            _outputs_applied(helpers, send_event)
    assert menu.closed and menu.triggered == []
    assert str(raised.value) == (
        "the Explorer's menu for graph g couldn't be made transparent (RuntimeError: no window to hold), and was closed"
    )


def test_a_menu_the_guard_closed_with_nothing_picked_is_said_so(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-153: it was said not to have opened
    pick = helpers._MenuPick(VIEW, None)
    assert pick.failure('g', held=True) == (
        "the Explorer's menu for graph g was still open %d s after it opened, and was closed with nothing picked"
        % (helpers.MENU_GUARD // 1000)
    )


# A mesh of the user's own (ROADMAP item 84): mesh= the path of a mesh file, which the server made absolute
@pytest.fixture
def mine(tmp_path: Path) -> str:
    """A mesh file of the user's own, its path."""
    path = tmp_path / 'mine.obj'
    path.write_text('o mine\n', encoding='utf-8')
    return str(path)


def two_materials(content: str) -> str:
    """The state file `content` with its mesh's parts mapped to two materials, `first` and `second`, as Designer maps
    the project's test OBJ (measured 2026-11-27)."""
    return mapped(content, 'first', 'second')


def camera(content: str, helpers: types.ModuleType) -> 'Pose':
    """The camera the state file `content` holds."""
    return cast('Pose', helpers._state_fields(content, ['camera'])['camera'])


# a mesh file not there, by a path absolute on every system: Python 3.13's ntpath takes /nowhere as not absolute
# (REVIEW.md TST-1016)
GONE = os.path.abspath('/nowhere/mine.obj')


@pytest.mark.parametrize(
    'mesh, refused',
    [
        (GONE, '^no such mesh file: %s$' % re.escape(GONE)),
        ('Teapot', r"^unknown mesh 'Teapot'; the 3D view has Cube, .*, Torus, and a mesh file is given by its path$"),
    ],
    ids=['a file that is not there', 'a name the Scene menu lacks'],
)
def test_a_mesh_neither_named_nor_a_file_is_refused_before_anything_changes(
    helpers: types.ModuleType, mesh: str, refused: str
) -> None:
    designer = Designer(helpers)
    with pytest.raises(RuntimeError, match=refused):
        set_up(helpers, mesh=mesh)
    assert designer.order == [] and designer.events == []


def test_a_mesh_file_is_loaded_by_its_url_then_framed_by_designers_frame(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], mine: str
) -> None:
    # measured 2026-11-27: a load of another mesh's id keeps the file's camera, and Frame then frames the mesh from the
    # camera's direction (the OBJ at exactly ten times the cube's distance), as the Scene menu's switch frames a preset
    designer = Designer(helpers, linked=False)
    assert set_up(helpers, mesh=mine) is True
    assert designer.loads == [helpers._state_edited(SAVED, {'mesh': state3d._mesh_id(mine)}), SAVED]  # no camera
    assert designer.steps(designer.set_up()) == [SAVE, RESET, 'loaded', 'settled', FRAME, 'settled']
    assert capsys.readouterr().out.splitlines() == [
        '3D view, setting: ' + mine,
        '3D view: ' + mine,
        '3D view, setting: the 3D view as it was',
        '3D view: put back as it was',
    ]


@pytest.mark.parametrize(
    'options',
    [{'view': 'Top'}, {'orbit': [30.0, -10.0]}, {'zoom': 2}, {'view': 'Front', 'pan': [0.25, 0.0]}],
    ids=['a view', 'an orbit', 'a zoom', 'a view and a pan'],
)
def test_the_camera_options_on_a_mesh_file_start_from_designers_frame_in_a_second_load(
    helpers: types.ModuleType, mine: str, options: View3dOptions
) -> None:
    # Frame's point and distance, the view's direction or else the user's camera's, then the moves (the user,
    # 2026-11-27)
    designer = Designer(helpers, linked=False)
    set_up(helpers, **(options | {'mesh': mine}))
    user = camera(SAVED, helpers)
    start = helpers.Pose(FRAMED[0], *helpers.VIEW_DIRECTIONS.get(options.get('view'), user[1:3]), FRAMED[1])
    turn, move = options.get('orbit') or (0.0, 0.0), options.get('pan') or (0.0, 0.0)
    moved = helpers._camera_moved(start, (400.0, 300.0), tuple(turn), tuple(move), options.get('zoom', 0))
    assert len(designer.loads) == 3 and alike(camera(designer.loads[1], helpers), moved, FAR)
    assert designer.loads[1].count(state3d._mesh_id(mine)) == 1 and designer.loads[-1] == SAVED
    loaded_twice = [SAVE, RESET, 'loaded', 'settled', FRAME, 'settled', SAVE, RESET, 'loaded', 'settled']
    assert designer.steps(designer.set_up()) == loaded_twice


@pytest.mark.parametrize('linked', [False, True], ids=['not linked', "a graph's outputs relinked"])
def test_a_view_on_a_mesh_file_shown_already_is_framed_by_designers_frame_in_one_load(
    helpers: types.ModuleType, mine: str, linked: bool
) -> None:
    # no load of the mesh first: Frame frames the mesh shown, then the view's camera is loaded. Without mesh= too. The
    # view changed, so the shot compares its render (STALE), and the editor's graph is relinked after the load
    # (REVIEW.md TST-1015)
    for mesh in (mine, None):
        designer = Designer(helpers, linked=linked)
        designer.state, designer.mesh = showing(mine), None
        assert set_up(helpers, mesh=mesh, view='Top') is True
        steps = designer.steps(designer.set_up())
        assert steps[:3] == [SAVE, FRAME, 'settled']
        assert (('outputs', 'editor') in steps[steps.index(RESET) :]) is linked
        framed = helpers.Pose(FRAMED[0], *helpers.VIEW_DIRECTIONS['Top'], FRAMED[1])
        assert len(designer.loads) == 2 and alike(camera(designer.loads[0], helpers), framed, FAR)


def test_a_mesh_file_shown_already_is_neither_loaded_nor_framed(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], mine: str
) -> None:
    # the file's mesh, the URL asked: no load and no camera written, so nothing to put back (REVIEW.md HLP-195)
    designer = Designer(helpers)
    designer.state, designer.mesh = showing(mine), None
    assert set_up(helpers, mesh=mine) is False
    assert designer.triggered() == [SAVE] and designer.loads == []
    assert capsys.readouterr().out.splitlines() == ['3D view, setting: ' + mine, '3D view: ' + mine]


def test_a_mesh_file_shown_already_moves_the_users_camera_with_no_frame(helpers: types.ModuleType, mine: str) -> None:
    designer = Designer(helpers, linked=False)
    users = designer.state = showing(mine)
    designer.mesh = None
    set_up(helpers, mesh=mine, orbit=[30.0, 0.0])
    moved = helpers._camera_moved(camera(users, helpers), (400.0, 300.0), (30.0, 0.0), (0.0, 0.0), 0)
    assert designer.loads == [helpers._state_edited(users, {'camera': moved}), users]
    assert FRAME not in designer.triggered()


def test_a_mesh_file_may_change_what_the_view_shows_shown_already_or_not(helpers: types.ModuleType, mine: str) -> None:
    # whether the view shows it is known only from the Save: a 3D shot takes a render before, to compare with
    designer = Designer(helpers)
    designer.state = showing(mine)
    assert helpers._3d_set_up(mesh=mine).may_change is True


def test_the_materials_options_on_a_new_mesh_file_are_written_after_its_import_in_its_material(
    helpers: types.ModuleType, mine: str
) -> None:
    # the lead's choice (2026-11-27): the mesh file's own materials are known once it is imported, so these go in a
    # second load, from a Save after Frame, in the material the new mesh uses
    designer = Designer(helpers, linked=False)
    set_up(helpers, mesh=mine, tiling=2.0, shader_model='UsdPreviewSurface', height_scale=3.0)
    names: list[StateField] = ['tiling', 'shader', 'height_scale']
    assert helpers._state_fields(designer.loads[0], names) == helpers._state_fields(SAVED, names)
    assert helpers._state_fields(designer.loads[1], names) == {
        'tiling': 2.0,
        'shader': 'usd::UsdPreviewSurface',
        'height_scale': 3.0,
    }
    framed = camera(SAVED, helpers)._replace(target=FRAMED[0], distance=FRAMED[1])
    assert alike(camera(designer.loads[1], helpers), framed, FAR)


@pytest.mark.parametrize('options', OF_THE_MATERIAL)
def test_a_material_setting_on_a_new_mesh_file_of_several_materials_is_refused_once_loaded_the_view_put_back(
    helpers: types.ModuleType, mine: str, options: View3dOptions
) -> None:
    # the lead's choice (2026-11-27): refused once the import says it uses several, the error saying what was set: the
    # mesh, not the setting refused (REVIEW.md TST-988)
    designer = Designer(helpers, linked=False)
    designer.imported = two_materials
    with pytest.raises(RuntimeError) as raised:
        set_up(helpers, **(options | {'mesh': mine, 'environment_exposure': 1.0}))
    assert str(raised.value) == '%s; the 3D view was already set: %s, environment exposure 1' % (
        helpers.MATERIALS_USED % (2, ' (first, second)'),
        mine,
    )
    assert len(designer.loads) == 2 and designer.loads[-1] == SAVED


@pytest.mark.parametrize('view', [None, 'Top'])
def test_a_material_setting_on_a_mesh_file_shown_already_of_several_materials_is_refused_before_anything_changes(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], mine: str, view: str | None
) -> None:
    # with a view too: the base holds the mesh's materials, so Frame isn't triggered first (REVIEW.md HLP-303)
    designer = Designer(helpers)
    designer.state, designer.mesh = two_materials(showing(mine)), None
    with pytest.raises(RuntimeError, match=r"^the 3D view's mesh uses 2 materials \(first, second\)"):
        set_up(helpers, mesh=mine, view=view, tiling=2.0)
    assert designer.triggered() == [SAVE] and capsys.readouterr().out == ''


@pytest.mark.parametrize('shown', [True, False], ids=['the file shown already', 'the file loaded by the call'])
def test_a_tiling_on_a_mesh_file_over_another_ones_view_goes_in_the_material_the_menu_lists_in_use(
    helpers: types.ModuleType, mine: str, shown: bool
) -> None:
    # REVIEW.md HLP-322, measured: the table kept both files' entries, and a tiling was refused as the mesh's 3
    # materials; the Materials menu listed the earlier file's unused
    designer = Designer(helpers, linked=False)
    designer.in_use = ['only']
    if shown:
        designer.state, designer.mesh = over_two(showing(mine)), None
    else:
        designer.imported = over_two
    set_up(helpers, mesh=None if shown else mine, tiling=4.0)
    loaded = designer.loads[0 if shown else 1]
    assert [held_by(loaded, m)[0] for m in ('first', 'second', 'only')] == ['*float(1)', '*float(1)', 'float(4)']


def test_a_tiling_on_a_mesh_file_of_default_over_another_ones_view_goes_in_default_as_the_menu_names_it(
    helpers: types.ModuleType, mine: str
) -> None:
    # REVIEW.md TST-1026: the menu lists box.fbx's material as `Default (overridden)`, its id `default` (measured): the
    # mark dropped, then the names compared, not the ids
    designer = Designer(helpers, linked=False)
    stale = mapped(with_materials(showing(mine), 'first', 'second'), 'default', 'first', 'second')
    designer.state, designer.mesh, designer.in_use = stale, None, ['Default (overridden)']
    set_up(helpers, tiling=2.0)
    assert [held_by(designer.loads[0], m)[0] for m in ('default', 'first', 'second')] == [
        'float(2)',
        '*float(1)',
        '*float(1)',
    ]


def test_a_tiling_on_a_mesh_file_of_two_materials_over_another_ones_view_is_refused_naming_its_own(
    helpers: types.ModuleType, mine: str
) -> None:
    # the reverse (REVIEW.md HLP-322)
    designer = Designer(helpers, linked=False)
    designer.in_use, designer.imported = ['first', 'second'], over_two
    with pytest.raises(RuntimeError, match=r"^the 3D view's mesh uses 2 materials \(first, second\)"):
        set_up(helpers, mesh=mine, tiling=4.0)
    assert designer.loads[-1] == SAVED


@pytest.mark.parametrize('materials', [('first', 'second'), ('only',)], ids=['two materials', 'one'])
@pytest.mark.parametrize(
    'options, held',
    [({'tiling': 4.0}, ('float(4)', OPENPBR)), ({'shader_model': 'UsdPreviewSurface'}, ('*float(1)', USD_MODEL))],
    ids=['a tiling', 'a shader model'],
)
def test_a_scene_menus_mesh_asked_over_a_mesh_file_takes_the_material_settings_in_its_own_material(
    helpers: types.ModuleType, mine: str, materials: tuple[str, ...], options: View3dOptions, held: tuple[str, str]
) -> None:
    # REVIEW.md HLP-311, measured: a mesh of the Scene menu's loaded over a mesh file's state maps to Default, the
    # file's entries left in the table. The base's materials were read: two refused, one's set. The last load before
    # the put-back's holds what the view renders
    designer = Designer(helpers, linked=False)
    base = designer.state = mapped(with_materials(showing(mine), *materials), *materials)
    designer.mesh = None
    set_up(helpers, **(options | {'mesh': 'Plane'}))
    assert helpers._state_fields(designer.loads[0], ['mesh']) == {'mesh': 'plane'}
    assert held_by(designer.loads[-2], 'default') == held
    assert [held_by(designer.loads[-2], m) for m in materials] == [('*float(1)', OPENPBR)] * len(materials)
    assert designer.loads[-1] == base


def test_a_shader_model_with_a_switch_from_a_mesh_file_to_a_scene_menus_mesh_is_written_in_one_load(
    helpers: types.ModuleType, mine: str
) -> None:
    # REVIEW.md HLP-311, HLP-316, measured 2026-11-27: a load set Default's model only with the file holding Default
    # overridden; so held, the Plane loaded over the project's OBJ's state took it in that one load
    designer = Designer(helpers, linked=False)
    base = designer.state = overridden_as(mapped(with_materials(showing(mine), 'only'), 'only'), 'default', False)
    designer.mesh = None
    set_up(helpers, mesh='Plane', tiling=4.0, shader_model='UsdPreviewSurface')
    assert held_by(designer.loads[0], 'default') == ('float(4)', USD_MODEL) and held_overridden(
        designer.loads[0], 'default'
    )
    assert designer.steps(designer.set_up()) == [SAVE, RESET, 'loaded', 'settled']
    assert designer.loads[1:] == [base]


# what a set-up says beside the tiling or the shader model it set on a material whose Override Material was off
# (REVIEW.md HLP-316, HLP-321)
SHOWN_ON = 'Override Material on in %s, to show its %s'
# a setting each of the material the mesh uses: its option, the field written, and what the set-up says of it. The
# fixture's material holds the other model, tiling 1 and height scale 1, and a mesh file's import copies them
# (with_materials)
ANOTHER = [
    pytest.param(
        {'shader_model': 'AdobeStandardMaterial'},
        {'shader': 'usd::AdobeStandardMaterial_4_0'},
        'shader model AdobeStandardMaterial',
        id='another model',
    ),
    pytest.param({'tiling': 4.0}, {'tiling': 4.0}, 'tiling 4', id='another tiling'),
    pytest.param({'height_scale': 3.0}, {'height_scale': 3.0}, 'height scale 3', id='another height scale'),
]
HELD_ALREADY = [
    pytest.param(
        {'shader_model': 'OpenPBR Surface'},
        {'shader': 'usd::ND_open_pbr_surface_surfaceshader'},
        'shader model OpenPBR Surface',
        id='the model held already',
    ),
    pytest.param({'tiling': 1.0}, {'tiling': 1.0}, 'tiling 1', id='the tiling held already'),
    pytest.param({'height_scale': 1.0}, {'height_scale': 1.0}, 'height scale 1', id='the height scale held already'),
]


def on_a_preset(field: 'StateFields', said: str) -> tuple['StateFields', str]:
    """`field` and `said` of a setting of ANOTHER or HELD_ALREADY on a mesh of the Scene menu's: a height scale takes a
    tessellation by default there. On a mesh file it sets none: one shown already keeps its own, and one the shot loads
    is at Designer's own."""
    if 'height_scale' not in field:
        return field, said
    return field | {'tessellation': BY_DEFAULT}, said + ', tessellation %d by default' % BY_DEFAULT


# each field of the material, as SHOWN_ON names it
OWN_SAID: dict['StateField', str] = {'shader': 'shader model', 'tiling': 'tiling', 'height_scale': 'height scale'}


def said_as(field: 'StateFields') -> str:
    """How SHOWN_ON names the material's field `field` holds (OWN_SAID)."""
    return next(word for name, word in OWN_SAID.items() if name in field)


@pytest.mark.parametrize('linked', [False, True], ids=['not linked', "a graph's outputs relinked"])
@pytest.mark.parametrize(('option', 'field', 'said'), ANOTHER + HELD_ALREADY)
def test_a_material_setting_on_a_material_with_override_off_renders_overridden_then_gives_it_back_off(
    helpers: types.ModuleType,
    capsys: pytest.CaptureFixture[str],
    linked: bool,
    option: View3dOptions,
    field: 'StateFields',
    said: str,
) -> None:
    # REVIEW.md HLP-316, measured 2026-11-27: with Override Material off, a load didn't take the model, and held
    # overridden in the file it took it but showed it only with Override on. The user (2026-11-27): "Render with
    # Override on", as graph= leaves it; their Override comes back with the view's put-back, and the result says so.
    # HLP-318: the model held already wasn't written, so its Override stayed off and the render was the plain look.
    # HLP-321, measured: tiling 4 was held but the render was a plain shot's; the user: "Same as shader_model"
    designer = Designer(helpers, linked=linked)
    base = designer.state = overridden_as(SAVED, 'default', False)
    designer.overridden = {'Default': False}
    rendered: list[dict[str, bool]] = []
    set_up(helpers, **option, render=lambda: rendered.append(dict(designer.overridden)))
    fields, all_said = on_a_preset(field, said)
    written = helpers._state_edited(base, fields)
    assert designer.loads == [overridden_as(written, 'default', True), base]
    assert rendered == [{'Default': True}] and designer.overridden == {'Default': False}
    lines = lines_set(capsys)
    assert lines[0].startswith('3D view: %s, %s' % (all_said, SHOWN_ON % ('Default', said_as(field)))), lines


@pytest.mark.parametrize(('option', 'field', 'said'), ANOTHER)
def test_a_material_setting_on_a_material_overridden_already_says_nothing_of_it(
    helpers: types.ModuleType,
    capsys: pytest.CaptureFixture[str],
    option: View3dOptions,
    field: 'StateFields',
    said: str,
) -> None:
    designer = Designer(helpers, linked=False)  # the fixture's Default held overridden, its Override on
    set_up(helpers, **option)
    assert designer.loads[0] == helpers._state_edited(SAVED, on_a_preset(field, said)[0])
    assert 'Override Material on' not in capsys.readouterr().out


def test_a_tiling_and_a_shader_model_on_a_material_with_override_off_are_said_together(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    Designer(helpers, linked=False).state = overridden_as(SAVED, 'default', False)
    set_up(helpers, tiling=2.0, shader_model='AdobeStandardMaterial')
    assert SHOWN_ON % ('Default', 'tiling and shader model') in capsys.readouterr().out


@pytest.mark.parametrize(('option', 'field', 'said'), ANOTHER + HELD_ALREADY)
def test_a_material_setting_on_a_new_mesh_files_own_material_is_written_overridden_in_the_second_load(
    helpers: types.ModuleType,
    capsys: pytest.CaptureFixture[str],
    mine: str,
    option: View3dOptions,
    field: 'StateFields',
    said: str,
) -> None:
    # measured 2026-11-27: the material of a one-material OBJ, its Override off as imported, took the model in the
    # second load, its render a plain shot's; held overridden, it showed (REVIEW.md HLP-316). HLP-318: the import's
    # model asked, nothing differed from the Save after Frame, and no second load came. HLP-321: a tiling as a model
    designer = Designer(helpers, linked=False)
    designer.imported = lambda content: overridden_as(mapped(with_materials(content, 'only'), 'only'), 'only', False)
    set_up(helpers, **(option | {'mesh': mine}))
    assert len(designer.loads) == 3 and helpers._state_fields(designer.loads[1], list(field)) == field
    assert held_overridden(designer.loads[1], 'only')
    lines = [line for line in capsys.readouterr().out.splitlines() if line.startswith('3D view: ')]
    assert SHOWN_ON % ('only', said_as(field)) in lines[0], lines


def test_a_scene_menus_mesh_shown_with_a_mesh_files_entries_left_in_its_table_takes_a_tiling_in_its_own_material(
    helpers: types.ModuleType,
) -> None:
    # REVIEW.md HLP-311, measured: the Plane loaded over the project's OBJ's state maps to Default, the OBJ's two
    # entries left in the table, which a tiling then read as three materials and refused
    designer = Designer(helpers, linked=False)
    plane = with_materials(SAVED.replace('<id>Rounded Cube</id>', '<id>plane</id>'), 'first', 'second')
    designer.state, designer.mesh = mapped(plane, 'default', 'first', 'second'), 'Plane'
    set_up(helpers, tiling=3.0)
    assert [held_by(designer.loads[0], m)[0] for m in ('default', 'first', 'second')] == [
        'float(3)',
        '*float(1)',
        '*float(1)',
    ]


UNIMPORTED = " (the mesh file didn't import within 30 s: Designer's log says if it failed, read_designer_log)"


@pytest.mark.parametrize('options', [{}, {'zoom': 1}, {'tiling': 2.0}], ids=['the mesh', 'a zoom', 'a tiling'])
def test_a_mesh_file_that_doesnt_import_is_said_so_and_neither_framed_nor_loaded_again(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], mine: str, options: View3dOptions
) -> None:
    # REVIEW.md HLP-299, measured: a corrupt file's import never ends; Frame and a second load then had no mesh to work
    # on, and the step said a view that hadn't settled within 3 s, though the wait was IMPORT_LIMIT's
    designer = Designer(helpers, linked=False)
    designer.unimportable = True
    set_up(helpers, **(options | {'mesh': mine}))
    assert FRAME not in designer.triggered() and len(designer.loads) == 2 and designer.loads[-1] == SAVED
    lines = [line for line in capsys.readouterr().out.splitlines() if line.startswith('3D view: ')]
    # what was set: the mesh alone, the zoom or tiling never written (REVIEW.md TST-988)
    assert lines == ['3D view: ' + mine + UNIMPORTED, '3D view: put back as it was']


@pytest.mark.parametrize('graph', ['g', None], ids=["graph='s", "the editor's, relinked"])
def test_a_graphs_outputs_arent_put_on_a_mesh_file_that_didnt_import(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], mine: str, graph: str | None
) -> None:
    # REVIEW.md HLP-307, measured: graph= after an import that didn't end said its outputs were on the mesh, with no
    # mesh shown; skipped, as Frame is, and so is the relink of a view that followed a graph: the put-back's alone
    designer = Designer(helpers)
    designer.unimportable = True
    set_up(helpers, graph, mine)
    assert [path for path in designer.triggered() if path[0] == 'outputs'] == [('outputs', 'editor')]  # the put-back's
    lines = [line for line in capsys.readouterr().out.splitlines() if line.startswith('3D view')]
    assert lines[:2] == ['3D view, setting: ' + mine, '3D view: ' + mine + UNIMPORTED], lines


def test_a_put_back_of_a_mesh_file_that_doesnt_import_says_so(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], mine: str
) -> None:
    # the user's view showing a mesh file whose import never ends (moved since, or corrupt): each load says it
    designer = Designer(helpers, linked=False)
    designer.state, designer.mesh, designer.unimportable = showing(mine), None, True
    set_up(helpers, orbit=[30.0, 0.0])
    lines = [line for line in capsys.readouterr().out.splitlines() if line.startswith('3D view: ')]
    assert lines == ['3D view: orbit 30 degrees right' + UNIMPORTED, '3D view: put back as it was' + UNIMPORTED]


# The 3D view as text (screenshot_designer's as_text, ROADMAP item 85: scene3d._3d_shown): the mesh the Scene menu
# checks, the rest from a Save of the state file, the user's file backed up and put back, nothing loaded
TEXT_TAIL = ['renderer: Rasterizer', 'aov: Beauty', 'Override Material: Default on']  # aov, as the option is named


def test_the_3d_view_is_read_as_text_from_a_save_with_nothing_loaded(helpers: types.ModuleType) -> None:
    designer = Designer(helpers)
    assert helpers._3d_shown() == [*helpers._state_said(SAVED, 'Rounded cube'), *TEXT_TAIL]
    assert designer.triggered() == [SAVE] and designer.loads == []


def test_the_3d_view_as_text_reads_a_mesh_files_tiling_in_the_material_the_menu_lists_in_use(
    helpers: types.ModuleType, mine: str
) -> None:
    # REVIEW.md HLP-322: a mesh file loaded over another's view, the table keeping both files' entries
    designer = Designer(helpers)
    designer.state, designer.mesh, designer.in_use = over_two(showing(mine)), None, ['only']
    assert helpers._3d_shown()[1] == 'tiling: 1'


def test_shown_3d_prints_the_text(helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]) -> None:
    Designer(helpers)
    helpers.shown_3d()
    assert capsys.readouterr().out.splitlines() == [*helpers._state_said(SAVED, 'Rounded cube'), *TEXT_TAIL]


def test_the_default_state_file_and_its_folder_are_back_byte_for_byte_after_the_text(helpers: types.ModuleType) -> None:
    designer = Designer(helpers)
    before = designer.users_default()
    helpers._3d_shown()
    assert files(designer.path) == before


def test_with_no_default_state_file_none_is_left_after_the_text(helpers: types.ModuleType) -> None:
    designer = Designer(helpers)
    helpers._3d_shown()
    assert files(designer.path) == {}


def test_a_leftover_backup_is_put_back_before_the_text_and_said(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # read with ours as the default, the backup in the folder a shot puts back from (REVIEW.md TST-944)
    designer = Designer(helpers)
    Path(designer.path).write_text('<the users/>', encoding='utf-8')
    aside = os.path.join(helpers._version_folder(), helpers.STATE_BACKUP)
    helpers._state_back_up(designer.path, aside)
    Path(designer.path).write_text('<ours, left by a crash/>', encoding='utf-8')
    helpers._3d_shown()
    assert Path(designer.path).read_text(encoding='utf-8') == '<the users/>'
    assert capsys.readouterr().out.splitlines() == ['3D view: ' + helpers.LEFTOVER_PUT_BACK % designer.path]


def test_a_save_that_didnt_write_the_default_state_file_refuses_the_text(
    helpers: types.ModuleType, tmp_path: Path
) -> None:
    # REVIEW.md HLP-268, as the set-up refuses it: the file read would be another than the one Designer saved
    designer = Designer(helpers)
    designer.saves_to = str(tmp_path / 'started_with.sbsscn')
    Path(designer.path).write_text('<the users/>', encoding='utf-8')
    with pytest.raises(RuntimeError, match='takes a restart of Designer'):
        helpers._3d_shown()
    assert files(designer.path) == {helpers.STATE_NAME: b'<the users/>'}


def test_a_mesh_the_scene_menu_checks_none_of_is_said_from_the_file(
    helpers: types.ModuleType, urls_as_posix: None
) -> None:
    # a mesh of the user's own, by its file's path (state3d._state_said)
    designer = Designer(helpers)
    designer.state, designer.mesh = USERS, None
    assert helpers._3d_shown()[0] == 'mesh: /Users/u/box.fbx'


@pytest.mark.parametrize('button', [True, False], ids=['an empty AOV menu', 'no AOV button'])
def test_what_the_menus_and_the_title_dont_give_is_left_out(helpers: types.ModuleType, button: bool) -> None:
    # no AOV listed before the view has drawn, or with no AOV button; no Override Material before a graph's outputs
    # were on the mesh (scene3d.py); and a title of another form than <mesh> - <renderer>
    designer = Designer(helpers)
    designer.title, designer.overridden, designer.aovs, designer.aov_button = 'Rounded cube', {}, [], button
    assert helpers._3d_shown() == helpers._state_said(SAVED, 'Rounded cube')


def test_the_aov_read_as_text_and_given_back_reads_as_shown_already(helpers: types.ModuleType) -> None:
    # ROADMAP item 85's principle: the line named after the option, aov=, its value as the option takes it
    designer = Designer(helpers)
    designer.aov = 'Material roughness'
    said = dict(line.split(': ', 1) for line in helpers._3d_shown())
    assert set_up(helpers, aov=said['aov']) is False
    assert ('trigger', ('aov', 'Material roughness')) not in designer.events


def test_override_material_is_said_for_each_material_in_the_menus_order(helpers: types.ModuleType) -> None:
    # the menu lists those on first (measured 2026-11-27); each by its name (the user, 2026-11-28: "Name them")
    designer = Designer(helpers)
    designer.overridden, designer.aov = {'first': False, 'second': True}, 'Material roughness'
    designer.in_use = ['first', 'second']
    assert helpers._3d_shown()[-2:] == ['aov: Material roughness', 'Override Material: second on, first off']


@pytest.mark.parametrize(
    'overridden, in_use, said',
    [
        ({'first': False, 'only': True, 'second': False}, ['only'], ['Override Material: only on']),
        ({'A&B': True}, ['AB'], ['Override Material: A&B on']),
        ({'first': True}, [], []),
    ],
    ids=["an earlier mesh file's left out", 'a name the menu lists without its &', 'none in use: no line'],
)
def test_override_material_is_said_for_the_materials_the_mesh_uses_alone(
    helpers: types.ModuleType, overridden: dict[str, bool], in_use: list[str], said: list[str]
) -> None:
    # the user (2026-11-28): the materials in use, the earlier file's "(unused)" ones left out; the menu's names in use
    # drop an & (view3d._materials_used; REVIEW.md HLP-325). With none in use, as while an import hasn't ended, the line
    # is left out (REVIEW.md TST-1028)
    designer = Designer(helpers)
    designer.overridden, designer.in_use = overridden, in_use
    assert [line for line in helpers._3d_shown() if line.startswith('Override Material: ')] == said


def test_the_set_up_and_the_text_read_the_mesh_shown_through_one_reader(helpers: types.ModuleType) -> None:
    # ROADMAP item 85: the mesh a set-up skips as shown already is the one the text says
    designer = Designer(helpers)
    read: list[str] = []

    def mesh_shown(bar: 'QtWidgets.QMenuBar', keep: list['Kept']) -> str:
        read.append('read')
        return 'Sphere'

    vars(helpers)['_mesh_shown'] = mesh_shown
    assert set_up(helpers, mesh='Sphere') is False and designer.loads == []
    assert helpers._3d_shown()[0] == 'mesh: Sphere'
    assert read == ['read', 'read']


def test_an_abort_landing_in_the_texts_put_back_still_puts_the_file_back(helpers: types.ModuleType) -> None:
    # the plugin raises an abort at a traced line, then stops tracing: landed on the put-back's first line, it skipped
    # it, and the user's file stayed the session's state (as screenshots._3d_render's clipboard: REVIEW.md HLP-171)
    designer = Designer(helpers)
    before = designer.users_default()
    put_back = helpers._state_put_back
    landed: list[str] = []

    def aborted_once(aside: str) -> bool:
        if not landed:
            landed.append(aside)
            raise KeyboardInterrupt('an abort, landing in the put-back')
        return cast(bool, put_back(aside))

    vars(helpers)['_state_put_back'] = aborted_once
    with pytest.raises(KeyboardInterrupt):
        helpers._3d_shown()
    assert files(designer.path) == before


def test_the_text_never_puts_designers_window_on_screen(helpers: types.ModuleType) -> None:
    # REVIEW.md TST-960: as_text leaves Designer's window as it is, off the user's screen (DECISIONS.md, the 3D
    # screenshot's window): a Save made with Designer hidden holds the camera the view drew (scene3d.py). The fake
    # Designer makes putting it on screen raise
    Designer(helpers)
    assert helpers._3d_shown()[0] == 'mesh: Rounded cube'


def test_the_text_is_refused_with_the_3d_view_panel_hidden_before_anything_is_saved(helpers: types.ModuleType) -> None:
    # REVIEW.md TST-968: refused before the backup, so no backup is left for the next call to put back first
    designer = Designer(helpers, hidden=('3d',))
    with pytest.raises(RuntimeError, match='the 3D View panel is not visible'):
        helpers._3d_shown()
    assert designer.triggered() == [] and files(designer.path) == {}
