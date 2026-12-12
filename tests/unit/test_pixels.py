import json
import os

import numpy as np
import numpy.typing as npt
import pytest
from image_files import drawn_labels

from conftest import fake_bridge, server
from project_constants import Json
from server_tools import measure
from server_tools.measure import Pixels, PixelType


def _buffer(
    values: npt.ArrayLike, dtype: npt.DTypeLike, width: int, height: int, channels: int, padding: int
) -> tuple[bytes, int]:
    """Raw bytes like Designer's texture buffer: rows of pixels plus `padding` bytes per row."""
    rows = np.asarray(values, dtype=dtype).reshape(height, width * channels).view(np.uint8)
    pad = np.full((height, padding), 0xAB, dtype=np.uint8)
    return np.hstack([rows, pad]).tobytes(), rows.shape[1] + padding


@pytest.mark.parametrize(
    'fmt, dtype, scale',
    [('RGBA8', np.uint8, 255), ('RGBA16', np.uint16, 65535), ('RGBA16F', np.float16, 1), ('RGBA32F', np.float32, 1)],
)
def test_decode_rgba_skips_row_padding(fmt: str, dtype: PixelType, scale: int) -> None:
    w, h = 3, 2
    values = (np.arange(w * h * 4) * (scale // 30 if scale > 1 else 0.03)).astype(dtype)
    raw, pitch = _buffer(values, dtype, w, h, 4, padding=8)
    bpp = 4 * np.dtype(dtype).itemsize
    data, layout = server._decode_pixels(raw, {'format': fmt, 'width': w, 'height': h, 'pitch': pitch, 'bpp': bpp})
    assert layout == 'RGBA' and data.shape == (h, w, 4)
    np.testing.assert_allclose(data.ravel(), values.astype(np.float64) / scale, rtol=1e-6)


def test_decode_lum16() -> None:
    raw, pitch = _buffer([0, 65535, 32768, 1000], np.uint16, 2, 2, 1, padding=4)
    data, layout = server._decode_pixels(raw, {'format': 'LUM16', 'width': 2, 'height': 2, 'pitch': pitch, 'bpp': 2})
    assert layout == 'L' and data.shape == (2, 2, 1)
    np.testing.assert_allclose(data[:, :, 0], [[0.0, 1.0], [32768 / 65535, 1000 / 65535]])


def test_decode_unknown_format() -> None:
    with pytest.raises(server.ToolError, match='unsupported pixel format'):
        server._decode_pixels(b'\0' * 16, {'format': 'RGBA12', 'width': 1, 'height': 1, 'pitch': 16, 'bpp': 6})


def _seam(data: Pixels, axis_name: str) -> str:
    report = measure._seam_report(data, axis_name, 1 if axis_name == 'horizontal' else 0)
    return report


def test_seam_periodic_pattern_tiles() -> None:
    # triangle wave, one period across the width: every step (seam included) is the same size
    wave = 1 - np.abs(np.arange(64) - 32) / 32
    data = np.tile(wave, (32, 1))[:, :, None]
    report = _seam(data, 'horizontal')
    assert report.startswith('Horizontal tiling (left/right edges)') and '(ratio 1.00)' in report
    assert 'tiles seamlessly' in report


def test_seam_ramp_has_visible_seam_at_worst_row() -> None:
    data = np.tile(np.linspace(0, 1, 64), (32, 1))[:, :, None].copy()
    data[7, 0] = -1.0  # make row 7 the worst
    report = _seam(data, 'horizontal')
    assert 'VISIBLE SEAM' in report and 'at row 7' in report


def test_seam_vertical_axis() -> None:
    data = np.tile(np.linspace(0, 1, 16)[:, None], (1, 8))[:, :, None]  # ramp top to bottom
    assert 'VISIBLE SEAM' in _seam(data, 'vertical')
    assert 'tiles seamlessly' in _seam(data, 'horizontal')  # constant across x


def test_seam_flat_image() -> None:
    assert '(ratio 0.00)' in _seam(np.zeros((8, 8, 1)), 'horizontal')


def test_seam_a_sine_steepest_on_the_seam_tiles() -> None:
    # one period across the width, starting at 0: its steepest part sits on the seam, which is as steep as the steps
    # beside it. Against the mean step of the whole image, it scored 1.58, 'probably fine' (ROADMAP item 13).
    wave = 0.5 + 0.5 * np.sin(2 * np.pi * np.arange(64) / 64)
    report = _seam(np.tile(wave, (32, 1))[:, :, None], 'horizontal')
    assert '(ratio 1.00), against the mean step beside the seam;' in report and 'tiles seamlessly' in report


@pytest.mark.parametrize(
    'axis_name, said',
    [
        (
            'horizontal',
            'Horizontal tiling (left/right edges): seam step 1.0000 vs 0.0159 (ratio 63.00), against the mean step over'
            ' the whole image, as the steps beside the seam are zero; worst 1.0000 at row 0: VISIBLE SEAM',
        ),
        (
            'vertical',
            'Vertical tiling (top/bottom edges): seam step 1.0000 vs 0.0159 (ratio 63.00), against the mean step over'
            ' the whole image, as the steps beside the seam are zero; worst 1.0000 at column 0: VISIBLE SEAM',
        ),
    ],
)
def test_seam_between_equal_lines_falls_back_to_the_whole_image(axis_name: str, said: str) -> None:
    # a ramp from 0 to 1 with two equal lines at each end, as a clamped edge gives: the steps beside the seam are 0.
    # Those lines change along their length, so they aren't flat, as the line said of them (REVIEW.md SRV-362).
    ramp = np.concatenate([[0.0, 0.0], np.linspace(0, 1, 60), [1.0, 1.0]])
    data = np.tile(ramp, (32, 1))[:, :, None] + np.linspace(0, 0.5, 32)[:, None, None]
    assert _seam(data if axis_name == 'horizontal' else data.transpose(1, 0, 2), axis_name) == said


def test_seam_a_busy_image_with_smooth_edges_shows_its_seam() -> None:
    # columns alternating 0 and 1, between two gentle steps of 0.01 at each edge: the seam's 0.1 is ten times the steps
    # beside it, though far below the image's mean step, against which it read 'tiles seamlessly'
    row = np.concatenate([[0.40, 0.41], np.arange(60) % 2, [0.51, 0.50]])
    report = _seam(np.tile(row, (32, 1))[:, :, None], 'horizontal')
    assert '(ratio 10.00), against the mean step beside the seam;' in report and 'VISIBLE SEAM' in report


def test_seam_a_step_too_small_to_count_is_flat() -> None:
    # one 16-bit step in one row, away from the seam's neighbours: the mean step over the image is below FLAT, the
    # seam's is not. gradient_linear_2 at 512 px read so from left to right in Designer, and its ratio was inf.
    data = np.full((64, 512, 1), 0.25)
    data[3, 100:] += 1 / 65535
    report = _seam(data, 'horizontal')
    assert '(ratio 0.00), as the image is flat from left to right;' in report and 'tiles seamlessly' in report


@pytest.mark.filterwarnings('error')
@pytest.mark.parametrize(
    'axis_name, shape, said',
    [
        (
            'horizontal',
            (8, 1, 1),
            'Horizontal tiling (left/right edges): seam step 0.0000 vs 0.0000 (ratio 0.00), as the image is flat from'
            ' left to right; worst 0.0000 at row 0: tiles seamlessly',
        ),
        (
            'vertical',
            (1, 8, 1),
            'Vertical tiling (top/bottom edges): seam step 0.0000 vs 0.0000 (ratio 0.00), as the image is flat from'
            ' top to bottom; worst 0.0000 at column 0: tiles seamlessly',
        ),
    ],
)
def test_seam_one_pixel_across_is_flat(axis_name: str, shape: tuple[int, int, int], said: str) -> None:
    # an image 1 pixel across the seam has no step: numpy's mean of an empty slice warned, which the mark raises
    assert _seam(np.full(shape, 0.5), axis_name) == said


# inf minus inf warns before the line reports it: the warning, listed in every run's summary, says nothing more (the
# user, 2026-12-12)
@pytest.mark.filterwarnings('ignore:invalid value encountered in subtract:RuntimeWarning')
@pytest.mark.parametrize('bad', [np.nan, np.inf], ids=['nan', 'inf'])
@pytest.mark.parametrize(
    'axis_name, said',
    [
        ('horizontal', 'Horizontal tiling (left/right edges): no verdict, as the image holds NaN or infinite pixels'),
        ('vertical', 'Vertical tiling (top/bottom edges): no verdict, as the image holds NaN or infinite pixels'),
    ],
    ids=['horizontal', 'vertical'],
)
def test_seam_nan_or_infinite_pixels_get_no_verdict(bad: float, axis_name: str, said: str) -> None:
    # a seamless sine whose left tenth is NaN or inf, as a Pixel Processor at hdr_high_precision dividing by a zero
    # taken from $pos.x gave in Designer. It read as a flat image that tiles seamlessly (REVIEW.md SRV-363).
    data = np.tile(0.5 + 0.5 * np.sin(2 * np.pi * np.arange(64) / 64), (32, 1))[:, :, None]
    data[:, :6] = bad
    assert _seam(data, axis_name) == said


@pytest.mark.parametrize('shape, column', [((32, 64, 1), 30), ((8, 1, 1), 0)], ids=['inside', 'one pixel across'])
def test_seam_nan_off_the_seam_gets_no_verdict(shape: tuple[int, int, int], column: int) -> None:
    # each half of the guard on its own (REVIEW.md TST-1354). Inside a flat image, a column of NaN makes only the step
    # the seam is compared with NaN: the seam's own step is 0. One pixel across, the seam's step is NaN and there is no
    # step to compare it with.
    data = np.zeros(shape)
    data[:, column] = np.nan
    said = 'Horizontal tiling (left/right edges): no verdict, as the image holds NaN or infinite pixels'
    assert _seam(data, 'horizontal') == said


# REVIEW.md SRV-8: Designer's SBSPixelFormat also has RGB*, BGR8, BGRA8 and LUMALPHA*
@pytest.mark.parametrize(
    'fmt, dtype, scale, channels, names, order',
    [
        ('RGB8', np.uint8, 255, 3, 'RGB', [0, 1, 2]),
        ('RGB16', np.uint16, 65535, 3, 'RGB', [0, 1, 2]),
        ('RGB16F', np.float16, 1, 3, 'RGB', [0, 1, 2]),
        ('RGB32F', np.float32, 1, 3, 'RGB', [0, 1, 2]),
        ('BGR8', np.uint8, 255, 3, 'RGB', [2, 1, 0]),
        ('BGRA8', np.uint8, 255, 4, 'RGBA', [2, 1, 0, 3]),
        ('LUMALPHA8', np.uint8, 255, 2, 'LA', [0, 1]),
        ('LUMALPHA16', np.uint16, 65535, 2, 'LA', [0, 1]),
        ('LUMALPHA16F', np.float16, 1, 2, 'LA', [0, 1]),
        ('LUMALPHA32F', np.float32, 1, 2, 'LA', [0, 1]),
    ],
)
def test_decode_other_channel_layouts(
    fmt: str,
    dtype: PixelType,
    scale: int,
    channels: int,
    names: str,
    order: list[int],
) -> None:
    w, h = 3, 2
    stored = (np.arange(w * h * channels) * (scale // 20 if scale > 1 else 0.04)).astype(dtype)
    raw, pitch = _buffer(stored, dtype, w, h, channels, padding=8)
    bpp = channels * np.dtype(dtype).itemsize
    data, layout = server._decode_pixels(raw, {'format': fmt, 'width': w, 'height': h, 'pitch': pitch, 'bpp': bpp})
    assert data.shape == (h, w, channels) and server._channel_names(data, layout) == names
    expected = stored.astype(np.float64).reshape(h, w, channels)[:, :, order] / scale
    np.testing.assert_allclose(data, expected, rtol=1e-6)
    assert layout == ('L' if names == 'LA' else 'RGBA')


# [1, 2, 3]: its schema refuses it (test_server.py, REVIEW.md SRV-177)
@pytest.mark.parametrize('region', [[10, 10, 5, 20], [0, 0, 0, 5], [50, 50, 60, 60]])
def test_bad_regions_are_errors(region: list[int]) -> None:
    with pytest.raises(server.ToolError):
        server._crop(np.zeros((20, 20, 1)), region, 'region')


def test_region_is_clamped_not_wrapped() -> None:
    data = np.arange(100).reshape(10, 10, 1)
    assert server._crop(data, [-5, -5, 2, 2], 'region').shape == (2, 2, 1)  # not data[-5:2] (empty)
    assert server._crop(data, [8, 8, 50, 50], 'region').shape == (2, 2, 1)


def test_sweep_reports_a_value_that_failed(monkeypatch: pytest.MonkeyPatch, temp_folders: list[str]) -> None:
    # REVIEW.md SRV-2: tiles for the first values, then "restored" from the put-back, then the error (HLP-179)
    def bridge(code: str) -> str:
        with open(os.path.join(temp_folders[-1], '0.raw'), 'wb') as f:  # the folder the server made
            f.write(bytes([128]))
        return (
            'SWEEP={"index": 0, "value": 0.1, "width": 1, "height": 1, "pitch": 1, "bpp": 1, "format": "LUM8"}\n'
            'restored n.p to 0.5\n--- ERROR ---\nTraceback ...\nRuntimeError: bad value for p'
        )

    fake_bridge(monkeypatch, bridge)
    text = server.sweep_param('n', 'p', [0.1, 'bogus', 0.9])[0]
    assert 'RuntimeError: bad value for p' in text and 'stopped' in text


def _swept_labels(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], param: str, values: list[Json], tile_size: int
) -> list[str]:
    """The labels sweep_param draws on its tiles, one value of `values` read back per tile, each a row of `tile_size`
    px, so its tile is that wide."""

    def bridge(code: str) -> str:
        lines = []
        for i, value in enumerate(values):
            with open(os.path.join(temp_folders[-1], '%d.raw' % i), 'wb') as f:  # the folder the server made
                f.write(bytes([128] * tile_size))
            meta = {
                'index': i,
                'value': value,
                'width': tile_size,
                'height': 1,
                'pitch': tile_size,
                'bpp': 1,
                'format': 'LUM8',
            }
            lines.append('SWEEP=' + json.dumps(meta))
        return '\n'.join([*lines, 'restored n.%s to ()' % param])

    fake_bridge(monkeypatch, bridge)
    drawn = drawn_labels(monkeypatch)
    server.sweep_param('n', param, values, tile_size=tile_size)
    return drawn


KEYS: list[Json] = [
    [[0.0, [1.0, 0.0, 0.0, 1.0]], [1.0, [0.0, 0.0, 1.0, 1.0]]],
    [[0.0, [1.0, 0.0, 0.0, 1.0]], [1.0, [0.0, 1.0, 0.0, 1.0]]],
]
VECTORS: list[Json] = [[0.4, 0.4, 0.4, 0.4], [0.4, 0.4, 0.4, 0.5]]


@pytest.mark.parametrize(
    'param, values, tile_size, labels',
    [
        # REVIEW.md SRV-222: keys were cut to the first key, so every tile read the same
        ('gradientrgba', KEYS, 256, ['#1 gradientrgba', '#2 gradientrgba']),
        # REVIEW.md SRV-223: wide enough for its 75 characters, the label was still cut to 48
        ('gradientrgba', KEYS, 512, ['#1 gradientrgba', '#2 gradientrgba']),
        ('levelouthigh', VECTORS, 256, ['levelouthigh = [0.4, 0.4, 0.4, 0.4]', 'levelouthigh = [0.4, 0.4, 0.4, 0.5]']),
        # the place first, so a narrow tile that clips the label keeps it (REVIEW.md SRV-223)
        ('levelouthigh', VECTORS, 64, ['#1 levelouthigh', '#2 levelouthigh']),
        # Pillow refuses to measure a newline (REVIEW.md SRV-223): one is drawn as a space
        ('name', ['a\nb', 'c'], 256, ['name = a b', 'name = c']),
    ],
    ids=['keys', 'keys on a wide tile', 'vectors', 'vectors on a narrow tile', 'a newline'],
)
def test_a_value_too_long_for_its_tile_is_labelled_by_its_place(
    monkeypatch: pytest.MonkeyPatch,
    temp_folders: list[str],
    param: str,
    values: list[Json],
    tile_size: int,
    labels: list[str],
) -> None:
    assert _swept_labels(monkeypatch, temp_folders, param, values, tile_size) == labels


def _diff(
    a: Pixels, b: Pixels, names: str = 'RGBA', box: tuple[int, int, int, int] | None = None, tolerance: float = 0.002
) -> list[str]:
    """node_stats(against=...)'s lines for a against b, both of `names`, over the whole image or `box`, at `tolerance`
    (node_stats' default unless given)."""
    return measure._diff_lines(a, names, b, names, box or (0, 0, a.shape[1], a.shape[0]), tolerance)


def _same(names: str) -> list[str]:
    return ['%s diff: max 0.000000 at (0,0)  mean 0.000000  over 0.002: 0 px (0.00%%)' % n for n in names]


def test_identical_outputs_differ_nowhere() -> None:
    a = np.random.default_rng(1).random((3, 4, 4))
    assert _diff(a, a.copy()) == _same('RGBA')


def test_an_offset_in_one_channel_is_its_max_and_mean_at_every_pixel() -> None:
    a = np.random.default_rng(2).integers(0, 128, (4, 5, 4)) / 256  # exact in binary, so the offset is too
    b = a.copy()
    b[:, :, 1] += 0.25
    lines = _diff(a, b)
    assert lines[1] == 'G diff: max 0.250000 at (0,0)  mean 0.250000  over 0.002: 20 px (100.00%)'
    assert [lines[0], *lines[2:]] == _same('RBA')


def test_the_largest_difference_in_a_region_is_located_in_the_whole_image() -> None:
    a = np.zeros((8, 10, 4))
    b = a.copy()
    b[5, 6, 2] = 0.5  # (6,5), inside the region
    b[0, 0, 2] = 1.0  # outside it
    lines = _diff(a, b, box=(4, 3, 9, 7))  # 5x4 px from (4,3)
    assert lines[2] == 'B diff: max 0.500000 at (6,5)  mean 0.025000  over 0.002: 1 px (5.00%)'


def test_a_tie_is_located_at_the_first_pixel_in_row_order() -> None:
    a = np.zeros((4, 5, 1))
    b = a.copy()
    b[1, 3, 0] = b[2, 1, 0] = 0.5  # (3,1) comes first in row order, (1,2) in column order
    assert _diff(a, b, 'L')[0].startswith('L diff: max 0.500000 at (3,1) ')


def test_a_difference_equal_to_the_tolerance_is_not_counted() -> None:
    a = np.zeros((1, 3, 1))
    b = np.array([0.002, 0.0021, 0.001]).reshape(1, 3, 1)
    assert _diff(a, b, 'L') == ['L diff: max 0.002100 at (1,0)  mean 0.001700  over 0.002: 1 px (33.33%)']


def test_a_difference_equal_to_the_tolerance_is_not_counted_between_values_neither_0() -> None:
    # REVIEW.md SRV-352: fl(132/255) - fl(130/255) is above fl(2/255), as Designer's 8-bit values decode
    a = np.array([31, 130]).reshape(1, 2, 1) / 255
    b = np.array([33, 132]).reshape(1, 2, 1) / 255
    lines = _diff(a, b, 'L', tolerance=2 / 255)
    assert len(lines) == 1 and lines[0].endswith('over 0.00784314: 0 px (0.00%)'), lines


def test_a_small_tolerance_is_in_plain_notation() -> None:
    # REVIEW.md SRV-359, the same '%g' as preview_maps' first line: 3/65535 read 4.57771e-05
    lines = _diff(np.zeros((1, 1, 1)), np.zeros((1, 1, 1)), 'L', tolerance=3 / 65535)
    assert lines == ['L diff: max 0.000000 at (0,0)  mean 0.000000  over 0.0000457771: 0 px (0.00%)'], lines


def test_colour_with_alpha_against_colour_compares_r_g_and_b() -> None:
    a = np.zeros((2, 2, 4))
    b = np.zeros((2, 2, 3))
    b[:, :, 0] = 0.1
    lines = measure._diff_lines(a, 'RGBA', b, 'RGB', (0, 0, 2, 2), 0.002)
    assert lines == ['R diff: max 0.100000 at (0,0)  mean 0.100000  over 0.002: 4 px (100.00%)', *_same('GB')]
