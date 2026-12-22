"""What the 3D view checks measure in a render (editor_panels_and_fit/renders.py), on made-up images, the check of a
reference picture beside the shot in 3D panels of several sizes, and the check of a shot taken right after an edit
(_check_edited)."""

import asyncio
import base64
import io
import math
import os
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import numpy as np
import pytest
from mcp.types import CallToolResult, InputRequiredResult
from PIL import Image as PILImage
from selftest_fakes import FakeCall, fresh, tool_result

from conftest import call_tool, fake_bridge
from project_constants import Json, ToolArgs

BACKGROUND = 33.0


def _checker(
    squares: int, size: int = 80, left: int = 10, width: int = 48
) -> 'np.ndarray[tuple[int, int], np.dtype[np.float64]]':
    """A dark background with a plane `width` columns wide from `left`, a checker of `squares` per side on it."""
    a = np.full((size, size), BACKGROUND)
    cell = width / squares
    for y in range(left, left + width):
        for x in range(left, left + width):
            a[y, x] = 220.0 if (int((x - left) / cell) + int((y - left) / cell)) % 2 else 20.0
    return a


@pytest.fixture
def renders() -> ModuleType:
    return fresh('editor_panels_and_fit.renders')


def test_the_planes_width_is_what_differs_from_the_background(renders: ModuleType) -> None:
    assert renders.plane_width(_checker(8)) == 48
    assert renders.plane_width(np.full((20, 20), BACKGROUND)) == 0


def test_the_planes_height_is_measured_on_the_rows(renders: ModuleType) -> None:
    a = np.full((80, 80), BACKGROUND)
    a[10:30, 5:65] = 200.0  # 60 wide, 20 high: a plane seen at a slant
    assert (renders.plane_width(a), renders.plane_height(a)) == (60, 20)


def test_a_checker_twice_as_fine_has_about_twice_the_transitions(renders: ModuleType) -> None:
    coarse, fine = renders.transitions(_checker(8)), renders.transitions(_checker(16))
    assert coarse == 7 and fine == 15


def test_a_middle_row_on_the_edge_between_two_rows_of_squares_still_counts_the_checker(renders: ModuleType) -> None:
    # REVIEW.md TST-395: a render blends the two rows of squares into one grey along their edge (a 442x345 render's
    # middle row read 160 to 171 grey levels there, the rows around it 15 transitions)
    a = _checker(8)
    a[40, 10:58] = 165.0
    assert renders.transitions(a) == 7


def _plane_at(left: int, width: int = 850, plane: int = 250) -> 'np.ndarray[tuple[int, int], np.dtype[np.float64]]':
    a = np.full((300, width), BACKGROUND)
    a[50:250, left : left + plane] = 200.0
    return a


def test_a_planes_move_is_measured_as_a_fraction_of_each_renders_width(renders: ModuleType) -> None:
    # REVIEW.md TST-396: a tool's shot is shrunk to max_size, a render saved by shoot_3d isn't; a quarter of an 850
    # pixel render measured 0.196 against a shot shrunk to 700
    before, after = _plane_at(300), _plane_at(300 - 212)  # moved a quarter of 850 left
    shot = PILImage.fromarray(before.astype(np.uint8))
    shot.thumbnail((700, 700))
    small = np.asarray(shot, dtype=float)
    assert renders.moved_left(before, after) == pytest.approx(0.25, abs=0.002)
    assert renders.moved_left(small, after) == pytest.approx(0.25, abs=0.005)


def test_shading_on_a_plain_plane_is_no_pattern(renders: ModuleType) -> None:
    a = np.full((40, 40), BACKGROUND)
    a[5:35, 5:35] = 170.0 + np.tile(np.arange(30) % 3, (30, 1))  # a few levels of noise
    assert renders.transitions(a) == 0


def test_grey_reads_the_image_of_a_tool_result(renders: ModuleType) -> None:
    buf = io.BytesIO()
    PILImage.fromarray(_checker(8).astype(np.uint8)).save(buf, format='PNG')
    result = SimpleNamespace(content=[SimpleNamespace(type='image', data=base64.b64encode(buf.getvalue()).decode())])
    assert renders.plane_width(renders.grey(result)) == 48


def test_the_difference_of_two_renders(renders: ModuleType) -> None:
    a = _checker(8)
    assert renders.difference(a, a.copy()) == 0.0
    assert renders.difference(a, _checker(16)) > 20
    # two sizes: NaN, which no comparison passes (REVIEW.md TST-540: 255 passed every "the render changed"; TST-544: a
    # value from 2 to 3 passed the test's own comparisons)
    assert math.isnan(renders.difference(a, a[:-1]))


def _shot(
    a: 'np.ndarray[tuple[int, ...], np.dtype[np.float64 | np.uint8]]', said: str = ''
) -> SimpleNamespace:  # a CallToolResult
    """A screenshot_designer result holding the image `a`, grey or colour, then the text `said`."""
    buf = io.BytesIO()
    PILImage.fromarray(a.astype(np.uint8)).save(buf, format='PNG')
    image = SimpleNamespace(type='image', data=base64.b64encode(buf.getvalue()).decode())
    return SimpleNamespace(content=[image, SimpleNamespace(type='text', text=said)], is_error=False)


def test_a_failed_shot_is_said_whole_on_a_line_of_its_own(
    renders: ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md TST-334: a check's detail was cut at 150 characters, which hid why a shot failed
    error = 'Error executing tool screenshot_designer: RuntimeError: ' + 'why it failed, ' * 20
    failed = tool_result(error + '\nits last line', error=True)
    renders.say_failed('the set-up check', _shot(_checker(8)), failed)
    assert capsys.readouterr().out == '      the set-up check: shot 2 of 2 failed: %s / its last line\n' % error.strip()


def test_two_shots_of_two_sizes_are_said(renders: ModuleType, capsys: pytest.CaptureFixture[str]) -> None:
    # the other way difference() says two sizes: it gives NaN
    renders.say_failed('the set-up check', _shot(_checker(8)), _shot(_checker(8)[:-1]))
    assert capsys.readouterr().out == '      the set-up check: the shots are of two sizes: 80x80, 80x79 px\n'


def test_shots_that_worked_say_nothing(renders: ModuleType, capsys: pytest.CaptureFixture[str]) -> None:
    renders.say_failed('the set-up check', _shot(_checker(8)), _shot(_checker(16)))
    assert capsys.readouterr().out == ''


def test_renders_saved_are_said_by_their_planes_width_and_their_mean_grey(
    renders: ModuleType, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    # ROADMAP item 112: a zoom check's mean difference alone couldn't tell which of its two renders was off
    saved = {'framed': _plain(), 'all plane': np.full((80, 80), 150.0)}
    for name, a in saved.items():
        PILImage.fromarray(a.astype(np.uint8)).save(tmp_path / (name + '.png'))
    renders.say_renders(*((name, str(tmp_path / (name + '.png'))) for name in saved))
    assert capsys.readouterr().out.splitlines() == [
        '      framed: the plane 48 px wide of 80, mean grey %.1f: %s' % (_plain().mean(), tmp_path / 'framed.png'),
        '      all plane: no plane edge in its 80 px, mean grey 150.0: %s' % (tmp_path / 'all plane.png'),
    ]


def _plain(size: int = 80) -> 'np.ndarray[tuple[int, int], np.dtype[np.float64]]':
    """The plane with nothing on it: the 3D view before a graph's material shows on the mesh."""
    a = np.full((size, size), BACKGROUND)
    a[10:58, 10:58] = 150.0
    return a


Calls = list[tuple[str, ToolArgs | None]]


def _shots_in_turn(
    monkeypatch: pytest.MonkeyPatch, shots: list[SimpleNamespace]
) -> tuple[FakeCall, Calls, list[float]]:
    """A fake tool call giving `shots` in turn, the last again once they run out, the calls it got, and the pauses
    asked of asyncio.sleep, which returns at once."""
    calls: Calls = []
    pauses: list[float] = []

    async def c(name: str, args: ToolArgs | None = None) -> SimpleNamespace:
        calls.append((name, args))
        return shots.pop(0) if len(shots) > 1 else shots[0]

    async def no_pause(seconds: float) -> None:
        pauses.append(seconds)

    # setitem: PyCharm can't resolve 'sleep' through asyncio's star re-export of asyncio.tasks (`.claude/rules/unit-tests.md`)
    monkeypatch.setitem(vars(asyncio), 'sleep', no_pause)
    return c, calls, pauses


ARGS: dict[str, Json] = {'panel': '3d', 'max_size': 700, 'mesh': 'Rounded cube', 'graph': 'g', 'view': 'Front'}


def test_a_shot_is_taken_again_until_the_checker_shows_on_the_mesh(
    renders: ModuleType, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md TST-383, TST-388: in a full run the 3D shots once didn't follow the camera for about 20 s, the cause
    # unknown. TST-421: retaken a second apart, so that the retakes last (TST-386); now as each shot returns, each
    # waiting for the 3D view itself (frames3d.py), until RETAKE_S have passed. Each retake sets the view up again: each
    # call starts from the view the user left (designer_helpers/scene3d.py)
    c, calls, pauses = _shots_in_turn(monkeypatch, [_shot(_plain()), _shot(_plain()), _shot(_checker(8))])
    r = asyncio.run(renders.with_checker(c, ARGS))
    assert renders.transitions(renders.grey(r)) >= renders.CHECKER and pauses == []
    assert calls == [('screenshot_designer', ARGS)] * 3
    assert 'the checker showed on the mesh after 2 retakes' in capsys.readouterr().out


def test_a_shot_with_the_checker_at_once_is_taken_once(
    renders: ModuleType, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    edge = _shot(_checker(7))  # exactly CHECKER changes: the checker shows (TST-386)
    assert renders.transitions(renders.grey(edge)) == renders.CHECKER
    for shot in (_shot(_checker(8)), edge):
        c, calls, pauses = _shots_in_turn(monkeypatch, [shot])
        asyncio.run(renders.with_checker(c, ARGS))
        assert calls == [('screenshot_designer', ARGS)] and pauses == [] and capsys.readouterr().out == ''


def test_a_shot_waits_for_the_checker_only_so_long(
    renders: ModuleType, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    c, calls, _pauses = _shots_in_turn(monkeypatch, [_shot(_plain())])
    now = [0.0]

    async def a_second_a_shot(name: str, args: ToolArgs | None = None) -> SimpleNamespace:
        now[0] += 1.0
        return await c(name, args)

    monkeypatch.setitem(vars(renders), '_now', lambda: now[0])
    r = asyncio.run(renders.with_checker(a_second_a_shot, ARGS))
    assert renders.transitions(renders.grey(r)) == 0 and len(calls) == renders.RETAKE_S  # the first, then retakes
    retakes = renders.RETAKE_S - 1
    assert "the checker didn't show on the mesh after %d retakes" % retakes in capsys.readouterr().out


def test_a_shot_that_failed_isnt_taken_again(renders: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    failed = tool_result('Error executing tool', error=True)
    c, calls, _pauses = _shots_in_turn(monkeypatch, [failed])
    assert asyncio.run(renders.with_checker(c, ARGS)) is failed and len(calls) == 1


def test_a_render_not_saved_is_said_so(renders: ModuleType, capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    # REVIEW.md TST-688: a plain shot after that saved nothing raised FileNotFoundError in the failure's report, and
    # the category's later checks didn't run
    renders.say_renders(('a shot after', str(tmp_path / 'after.png')))
    assert capsys.readouterr().out.splitlines() == ['      a shot after: not saved: %s' % (tmp_path / 'after.png')]


@pytest.mark.parametrize('panel', [(305, 356), (1222, 715), (715, 1240)], ids=lambda size: '%dx%d' % size)
def test_the_check_of_a_reference_beside_the_shot_passes_in_a_panel_of_any_size(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], tmp_path: Path, panel: tuple[int, int]
) -> None:
    """The live check on the tool's own images, the render made up: a checker in a panel of the size (REVIEW.md
    TST-1383). It failed where the shot is as high as the picture's region or higher, and, in the wide panel, where the
    shot's width with the picture is 1 px off its width without it."""
    checks = fresh('editor_panels_and_fit.checks')
    render = PILImage.new('L', panel, int(BACKGROUND))
    side = round(0.6 * min(panel))  # the plane, in the middle as framed from the Top
    plane = PILImage.fromarray(_checker(8)[10:58, 10:58].astype(np.uint8)).resize((side, side), 0)
    render.paste(plane, ((panel[0] - side) // 2, (panel[1] - side) // 2))

    def bridge(code: str) -> str:
        render.save(os.path.join(temp_folders[-1], 'shot.png'))
        return '3d render'

    async def c(name: str, args: dict[str, Json]) -> CallToolResult | InputRequiredResult:
        return await asyncio.to_thread(call_tool, name, args)

    fake_bridge(monkeypatch, bridge)
    ctx = SimpleNamespace(c=c, was_running=False, scratch=str(tmp_path))
    asyncio.run(checks.check_a_reference_picture_comes_beside_a_3d_shot(ctx))
    assert sys.modules['test_all_tools.common'].results == {'screenshot_designer': [True, True, True]}


RED, GREEN = [0.8, 0.1, 0.1, 1.0], [0.1, 0.7, 0.2, 1.0]  # VIEW3D_SLOW's colours, as a check edits one to the other
RED_TO_GREEN = 39.0  # grey levels between the two, as a shot shows them


def _window(
    colour: list[float], side: int = 20, library: int = 33, shaded: float = 1.0
) -> 'np.ndarray[tuple[int, int, int], np.dtype[np.uint8]]':
    """A shot of 100 x 100 px, dark, as edited: a square of `side` px showing `colour`, darker by `shaded`, as the 2D
    view does, and 40 x 100 px of `library` grey, as the Library's thumbnails."""
    a = np.full((100, 100, 3), BACKGROUND, dtype=np.uint8)
    a[:, :40] = library
    a[10 : 10 + side, 50 : 50 + side] = [round(255 * shaded * level) for level in colour[:3]]
    return a


def test_an_edits_change_is_measured_where_its_starting_colour_showed(renders: ModuleType) -> None:
    # REVIEW.md TST-1421: over the whole window, the size of the 2D view set the number: 1.56 here
    before, after = _shot(_window(RED)), _shot(_window(GREEN))
    assert renders.difference(renders.grey(before), renders.grey(after)) < 2
    change, share = renders.colour_change(before, after, RED)
    assert abs(change - RED_TO_GREEN) < 1 and share == 0.04


def test_a_change_elsewhere_is_no_change_of_the_colour(renders: ModuleType) -> None:
    # REVIEW.md TST-1421: the Library's thumbnails, still loading in the shot before, changed the window by 6.29
    before, after = _shot(_window(RED)), _shot(_window(RED, library=90))
    assert renders.difference(renders.grey(before), renders.grey(after)) > 20
    assert renders.colour_change(before, after, RED) == (0.0, 0.04)


def test_the_colour_as_the_3d_view_lights_it_is_the_colour(renders: ModuleType) -> None:
    # 171, 41, 43 measured for red, 204, 26, 26, on a plane from the Top
    before, after = _shot(_window(RED, shaded=0.84)), _shot(_window(GREEN, shaded=0.84))
    change, share = renders.colour_change(before, after, RED)
    assert change > 25 and share == 0.04


@pytest.mark.parametrize('side, enough', [(8, True), (7, False), (0, False)])
def test_too_few_pixels_of_the_colour_give_no_change(renders: ModuleType, side: int, enough: bool) -> None:
    change, share = renders.colour_change(_shot(_window(RED, side)), _shot(_window(GREEN, side)), RED)
    assert (change > 30) if enough else math.isnan(change)
    assert share == side * side / 10000


def test_two_sizes_give_no_change_of_the_colour(renders: ModuleType) -> None:
    change, _ = renders.colour_change(_shot(_window(RED)), _shot(_window(GREEN)[:-1]), RED)
    assert math.isnan(change)


@pytest.mark.parametrize(
    'before, shot, oracle, passes, says',
    [
        (_window(RED), _window(GREEN), _window(GREEN), True, 'the edits changed its starting colour by 39.'),
        (_window(RED), _window(RED), _window(GREEN), False, 'differs from a shot at rest after by 1.5'),
        (_window(RED), _window(RED, library=90), _window(RED, library=90), False, 'starting colour by 0.00'),
        (_window(RED, 7), _window(GREEN, 7), _window(GREEN, 7), False, 'only 0.49% of the shot before shows'),
        (_window(GREEN), _window(GREEN), _window(GREEN), False, 'only 0.00% of the shot before shows'),
    ],
    ids=['edited', 'from before the edit', 'another change alone', 'too few pixels', 'another starting colour'],
)
def test_the_check_of_a_shot_after_an_edit_fails_one_that_doesnt_show_it(
    capsys: pytest.CaptureFixture[str],
    before: 'np.ndarray[tuple[int, int, int], np.dtype[np.uint8]]',
    shot: 'np.ndarray[tuple[int, int, int], np.dtype[np.uint8]]',
    oracle: 'np.ndarray[tuple[int, int, int], np.dtype[np.uint8]]',
    passes: bool,
    says: str,
) -> None:
    # REVIEW.md TST-1421
    checks = fresh('editor_panels_and_fit.checks')
    said = checks.COMPUTED_SHOT_SAID
    checks._check_edited('an edit', _shot(before), _shot(shot, said), _shot(oracle), said, RED)
    assert sys.modules['test_all_tools.common'].results == {'screenshot_designer': [passes]}
    out = capsys.readouterr().out
    assert says in out, out
