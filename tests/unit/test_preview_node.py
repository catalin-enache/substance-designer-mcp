"""preview_node's tiled and crop (ROADMAP item 51): the node's image shifted by half its size, wrapping round, so that
its edges meet in the middle, and a part of it cut at full resolution, both before max_size scales the image down. The
shift and the crop are tested on synthetic images, through views._previewed and through the tool with a fake bridge.
The live check is measure's."""

import io
from pathlib import Path

import numpy as np
import numpy.typing as npt
import pytest
from image_files import png
from mcp.server.mcpserver import Image
from mcp.server.mcpserver.exceptions import ToolError
from PIL import Image as PILImage

from conftest import fake_bridge
from server_tools import views
from server_tools.core import Four

Pixels = npt.NDArray[np.uint8]


def _ramp(w: int, h: int) -> Pixels:
    """A w x h RGB image whose every pixel is its own: red is its x, green its y."""
    a = np.zeros((h, w, 3), np.uint8)
    a[:, :, 0] = np.arange(w)[None, :]
    a[:, :, 1] = np.arange(h)[:, None]
    return a


def _pixels(im: PILImage.Image | Image) -> Pixels:
    if isinstance(im, Image):
        assert im.data is not None
        im = PILImage.open(io.BytesIO(im.data))
    return np.array(im.convert('RGB'))


def _previewed(
    a: Pixels, max_size: int = 512, tiled: bool = False, crop: Four | None = None
) -> tuple[Pixels, str | None]:
    im, line = views._previewed(PILImage.fromarray(a), tiled, crop, max_size, 'image of node 1')
    return _pixels(im), line


@pytest.mark.parametrize(('w', 'h'), [(4, 6), (5, 7)], ids=['even', 'odd'])
def test_tiled_shifts_the_image_by_its_integer_halves_wrapping_round(w: int, h: int) -> None:
    shown, _ = _previewed(_ramp(w, h), tiled=True)
    assert np.array_equal(shown, np.roll(_ramp(w, h), (h // 2, w // 2), axis=(0, 1)))
    assert tuple(shown[h // 2, w // 2, :2]) == (0, 0)  # the image's corner, where its edges meet, in the middle


def test_a_crop_is_that_part_at_full_resolution() -> None:
    a = _ramp(100, 80)
    shown, _ = _previewed(a, crop=(0.1, 0.25, 0.6, 0.75))
    assert np.array_equal(shown, a[20:60, 10:60])


def test_a_crop_is_taken_after_the_shift() -> None:
    a = _ramp(100, 80)
    shown, _ = _previewed(a, tiled=True, crop=(0.4, 0.4, 0.6, 0.6))
    assert np.array_equal(shown, np.roll(a, (40, 50), axis=(0, 1))[32:48, 40:60])


def test_max_size_scales_the_crop_down_after_it_is_taken() -> None:
    shown, line = _previewed(_ramp(100, 80), max_size=10, crop=(0.0, 0.0, 0.5, 1.0))
    assert shown.shape == (10, 6, 3)  # the 50x80 crop scaled down, keeping its proportions
    assert line is not None and line.endswith('Shown scaled down to 6x10.')


@pytest.mark.parametrize(
    ('tiled', 'crop', 'said'),
    [
        (
            True,
            None,
            "The node's image is 100x80. Shifted 50 px right and 40 px down, wrapping round: its edges meet at x=50 "
            'and y=40. Shown at 100x80, at full resolution.',
        ),
        (
            False,
            (0.1, 0.25, 0.6, 0.75),
            "The node's image is 100x80. Cropped to pixels [10, 20, 60, 60] (left, top, right, bottom). Shown at "
            '50x40, at full resolution.',
        ),
        (
            True,
            (0.4, 0.4, 0.6, 0.6),
            "The node's image is 100x80. Shifted 50 px right and 40 px down, wrapping round: its edges meet at x=50 "
            'and y=40. Cropped to pixels [40, 32, 60, 48] (left, top, right, bottom) of the shifted image. Shown at '
            '20x16, at full resolution.',
        ),
    ],
    ids=['tiled', 'crop', 'both'],
)
def test_the_line_says_what_was_done(tiled: bool, crop: Four | None, said: str) -> None:
    assert _previewed(_ramp(100, 80), tiled=tiled, crop=crop)[1] == said


def _scaled(a: Pixels, max_size: int) -> Pixels:
    """`a` scaled down to max_size as Pillow's thumbnail scales an image."""
    im = PILImage.fromarray(a)
    im.thumbnail((max_size, max_size))
    return _pixels(im)


def test_with_neither_the_image_is_only_scaled_and_no_line_comes() -> None:
    a = _ramp(100, 80)
    shown, line = _previewed(a, max_size=10)
    assert shown.shape == (8, 10, 3) and np.array_equal(shown, _scaled(a, 10)) and line is None


def test_tiled_shifts_the_image_before_max_size_scales_it_down() -> None:
    # the shift is in the image's own pixels, before the scaling blurs its seams (REVIEW.md TST-1349)
    a = _ramp(100, 80)
    shown, line = _previewed(a, max_size=10, tiled=True)
    assert np.array_equal(shown, _scaled(np.roll(a, (40, 50), axis=(0, 1)), 10))
    assert line == (
        "The node's image is 100x80. Shifted 50 px right and 40 px down, wrapping round: its edges meet at x=50 and "
        'y=40. Shown scaled down to 10x8.'
    )


def _preview(
    monkeypatch: pytest.MonkeyPatch, folders: list[str], a: Pixels, tiled: bool = False, crop: Four | None = None
) -> list[str | Image]:
    """preview_node with a bridge saving `a` as the node's image in the folder the server made (the temp_folders
    fixture, as test_default_output.py's _preview)."""

    def bridge(code: str) -> str:
        png(Path(folders[-1]) / 'node.png', a)
        return '1 a.height %dx%d RGBA8\n' % (a.shape[1], a.shape[0])

    fake_bridge(monkeypatch, bridge)
    return views.preview_node('1', tiled=tiled, crop=crop)


def test_preview_node_returns_the_line_beside_the_shifted_image(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str]
) -> None:
    # without tiled or crop, only the image comes (test_default_output.py), as _previewed gives no line
    a = _ramp(6, 4)
    result = _preview(monkeypatch, temp_folders, a, tiled=True)
    assert len(result) == 2 and isinstance(result[0], Image)
    assert np.array_equal(_pixels(result[0]), np.roll(a, (2, 3), axis=(0, 1)))
    assert isinstance(result[1], str) and result[1].startswith("The node's image is 6x4. Shifted 3 px right")


@pytest.mark.parametrize(
    'crop', [(0.5, 0.0, 0.2, 1.0), (0.0, 0.6, 1.0, 0.6), (-0.1, 0.0, 0.5, 0.5), (0.0, 0.0, 1.5, 1.0)]
)
def test_a_bad_crop_is_refused_before_designer(sent: list[str], crop: Four) -> None:
    # screenshot_designer's refusal, shared
    with pytest.raises(ToolError, match=r'crop is \[left, top, right, bottom\] as fractions 0-1, with left < right'):
        views.preview_node('1', crop=crop)
    assert sent == []


def test_a_crop_under_a_pixel_is_refused_naming_the_nodes_image(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str]
) -> None:
    with pytest.raises(ToolError) as raised:
        _preview(monkeypatch, temp_folders, _ramp(4, 4), crop=(0.0, 0.0, 0.1, 1.0))
    assert str(raised.value) == 'crop [0.0, 0.0, 0.1, 1.0] is less than a pixel of the 4x4 image of node 1'
