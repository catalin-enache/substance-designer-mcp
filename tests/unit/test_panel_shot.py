"""screenshot_designer('2d'), ('window') and ('graph') right after an edit (designer_helpers/screenshots.py,
save_screenshot): a shot of a panel showing what Designer's engine computes, that finds the engine computing, waits for
the run's end (engine.py) before it grabs the panel, and says so beside the image. sd and PySide6 are faked; the live
self-test checks Designer itself (editor_panels_and_fit)."""

import os
import types
from types import SimpleNamespace
from unittest import mock

import pytest
from mcp.server.mcpserver import Image
from PIL import Image as PILImage

from conftest import fake_bridge, no_wait
from server_tools import views

EDITOR_NONE = "Shot: the graph in Designer's editor is none"
COMPUTED = "Shot: waited for Designer's render: Designer was computing as the shot began"
STILL_COMPUTING = (
    'Shot: Designer was still computing 30 s after the shot began, so the image may show the panel as it was before the '
    'run. Shoot again: the next shot waits for it again'
)
# the panels showing what Designer's engine computes, each by its dock's object name: the 2D view, the graph's node
# thumbnails, and the window, which holds both ('' : no dock, the main window itself)
COMPUTING = [('2d', 'areaE_0'), ('window', ''), ('graph', 'areaB_0')]
COMPUTING_IDS = [panel for panel, _ in COMPUTING]
GRAB = ['events', 'grab', 'grab saved']  # the panel grabbed, once Designer's pending events have run


class Shot:
    """save_screenshot's Designer, faked: the panel's dock, by its object name (`area`), shown or not; the graph in the editor; Designer's
    engine, `busy` as the shot begins, its run ending within the wait's limit or not (`ends`); and what happened, in
    order."""

    def __init__(
        self,
        helpers: types.ModuleType,
        busy: bool = False,
        ends: bool = True,
        shown: bool = True,
        area: str = 'areaE_0',
        graph: str | None = None,
    ) -> None:
        self.events: list[str] = []

        def save(path: str) -> bool:
            self.events.append('grab saved')
            return True

        pixmap = SimpleNamespace(save=save, width=lambda: 4, height=lambda: 3)

        def grab() -> SimpleNamespace:
            self.events.append('grab')
            return pixmap

        dock = SimpleNamespace(objectName=lambda: area, isVisible=lambda: shown, grab=grab)
        mw = SimpleNamespace(findChildren=lambda kind: [dock], grab=grab)

        def busy_read() -> bool:
            self.events.append('engine read')
            return busy

        def idle(limit: float) -> bool:
            self.events.append('engine idle within %g' % limit)
            return ends

        vars(helpers)['_main_window'] = lambda: mw
        vars(helpers)['_qt_app'] = lambda: SimpleNamespace(processEvents=lambda: self.events.append('events'))
        in_editor = None if graph is None else SimpleNamespace(getIdentifier=lambda: graph, getPackage=mock.MagicMock())
        vars(helpers)['_ui'] = lambda: SimpleNamespace(getCurrentGraph=lambda: in_editor)
        vars(helpers)['_home_screen'] = lambda: None
        vars(helpers)['_Engine'] = lambda window: SimpleNamespace(busy=busy_read, idle=idle)
        vars(helpers)['_until'] = no_wait
        vars(helpers)['_settle'] = lambda seconds: self.events.append('events for %g s' % seconds)
        vars(helpers)['_graph_view'] = lambda window: None  # the graph panel's dock grabbed whole


@pytest.fixture
def helpers(faked_helpers: types.ModuleType) -> types.ModuleType:
    return faked_helpers


@pytest.mark.parametrize('panel, area', COMPUTING, ids=COMPUTING_IDS)
def test_a_shot_with_designer_idle_adds_nothing(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], panel: str, area: str
) -> None:
    # the user's choice for the 3D shot (2026-11-28, "Wait until done"), kept: an idle engine adds no wait, and nothing
    # is said of it
    shot = Shot(helpers, area=area)
    helpers.save_screenshot(panel, 'out.png')
    assert shot.events == ['engine read', *GRAB]
    assert capsys.readouterr().out.splitlines() == [EDITOR_NONE]


@pytest.mark.parametrize('panel, area', COMPUTING, ids=COMPUTING_IDS)
@pytest.mark.parametrize('ends, said', [(True, COMPUTED), (False, STILL_COMPUTING)], ids=['ends', 'never ends'])
def test_a_shot_finding_designer_computing_waits_for_its_render_first(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], panel: str, area: str, ends: bool, said: str
) -> None:
    # the user's "do it now" (2026-11-28), measured (screenshots.py): right after an edit the 2D view showed the image
    # from before it, the window the same, and the graph's thumbnails half recomputed. The engine's wait (engine.py)
    # ends with the run; its limit, a safety net, is the 3D shot's with nothing set up: half the bridge's limit for the
    # shot. Then LATE_CHANGES, for the panels' changes after the run's end, which nothing in Designer announces
    # (screenshots.py): a time, the user's exception. A run going on past the limit is said, as the 3D shot says it,
    # with no LATE_CHANGES after it
    shot = Shot(helpers, busy=True, ends=ends, area=area)
    helpers.save_screenshot(panel, 'out.png')
    late = ['events for %g s' % helpers.LATE_CHANGES] if ends else []
    assert helpers.LATE_CHANGES == 2.0
    assert shot.events == ['engine read', 'engine idle within 30', *late, *GRAB]
    assert capsys.readouterr().out.splitlines() == [EDITOR_NONE, said]


def test_a_shot_of_a_panel_that_follows_the_editor_names_its_graph(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md SRV-340: another agent's open_graph can land between this agent's and its shot, and the picture was then
    # taken for its own graph's
    named = set()
    for panel in (panel for panel in helpers.PANELS if panel != '3d'):
        Shot(helpers, area=helpers._PANEL_AREAS.get(panel, '') + '0', graph='mine')
        helpers.save_screenshot(panel, 'out.png')
        if capsys.readouterr().out.splitlines() == ["Shot: the graph in Designer's editor is mine"]:
            named.add(panel)
    assert named == {'window', 'graph', '2d', 'parameters'}


def test_every_other_panel_waits_for_no_render(helpers: types.ModuleType) -> None:
    # every panel the shot takes but those measured to show what Designer's engine computes (COMPUTING, the test's own
    # list) and the 3D view, shot by shoot_3d: each by its dock, of the code's names (REVIEW.md TST-1058: a panel added
    # to the code's COMPUTING would wait up to 30 s after an edit, unmeasured)
    measured = {panel for panel, _ in COMPUTING}
    others = [panel for panel in helpers.PANELS if panel not in measured and panel != '3d']
    assert others  # explorer, parameters, library and console today
    for panel in others:
        shot = Shot(helpers, busy=True, area=helpers._PANEL_AREAS[panel] + '0')
        helpers.save_screenshot(panel, 'out.png')
        assert shot.events == GRAB, panel


@pytest.mark.parametrize('panel, area', [('2d', 'areaE_0'), ('graph', 'areaB_0')], ids=['2d', 'graph'])
def test_a_shot_finding_designer_computing_picks_its_panel_once_the_wait_has_ended(
    helpers: types.ModuleType, panel: str, area: str
) -> None:
    # the user may turn to another graph's tab while the shot waits: the image is of the panel shown at the grab, as
    # the editor's graph its line names is read then (REVIEW.md HLP-346: the panel was picked before the wait)
    shot = Shot(helpers, busy=True, area=area)
    waited = [False]
    grabbed: list[str] = []

    def shown(name: str) -> SimpleNamespace:
        def grab() -> SimpleNamespace:
            grabbed.append(name)
            return SimpleNamespace(save=lambda path: True, width=lambda: 4, height=lambda: 3)

        return SimpleNamespace(objectName=lambda: area, isVisible=lambda: True, grab=grab)

    before, after = shown('before the wait'), shown('after the wait')

    def now() -> SimpleNamespace:
        return after if waited[0] else before

    engine = helpers._Engine(None)

    def idle(limit: float) -> bool:
        waited[0] = True
        return bool(engine.idle(limit))

    vars(helpers)['_main_window'] = lambda: SimpleNamespace(findChildren=lambda kind: [now()])
    vars(helpers)['_graph_view'] = lambda window: now()
    vars(helpers)['_Engine'] = lambda window: SimpleNamespace(busy=engine.busy, idle=idle)
    helpers.save_screenshot(panel, 'out.png')
    assert grabbed == ['after the wait']
    assert shot.events[:2] == ['engine read', 'engine idle within 30']


def test_a_2d_panel_not_shown_is_refused_before_any_wait(helpers: types.ModuleType) -> None:
    shot = Shot(helpers, busy=True, shown=False)
    with pytest.raises(RuntimeError, match="panel '2d' is not visible"):
        helpers.save_screenshot('2d', 'out.png')
    assert shot.events == []


def test_a_shots_wait_comes_beside_the_image(monkeypatch: pytest.MonkeyPatch, temp_folders: list[str]) -> None:
    # what the helper says of its wait reaches the agent, as the 3D shot's lines do (views.NOTES)
    def bridge(code: str) -> str:
        PILImage.new('RGB', (4, 4)).save(os.path.join(temp_folders[-1], 'shot.png'))
        return EDITOR_NONE + '\n' + COMPUTED + '\n'

    fake_bridge(monkeypatch, bridge)
    result = views.screenshot_designer('2d')
    assert isinstance(result[0], Image) and result[1:] == [EDITOR_NONE, COMPUTED]
