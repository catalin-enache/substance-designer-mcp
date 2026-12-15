import re
from pathlib import Path

import numpy as np
import numpy.typing as npt
import pytest
from image_files import DARK, LIGHT, drawn_labels, png, swatch_strip, tiff_32, tiff_float
from PIL import Image

from conftest import patch_server, server
from server_tools.compare import _compare_report
from server_tools.measure import PixelLayout, Pixels, Values


def _rgba(color: list[float], w: int = 8, h: int = 8) -> npt.NDArray[np.float64]:
    a = np.zeros((h, w, 4))
    a[:, :] = color
    return a


def _report(
    node: Pixels, node_layout: PixelLayout, ref: Pixels, ref_layout: PixelLayout, aligned: bool = False
) -> tuple[str, Values | None]:
    lines, diff = _compare_report(node, node_layout, ref, ref_layout, aligned)
    return '\n'.join(lines), diff


def test_load_reference_modes(tmp_path: Path) -> None:
    Image.new('RGB', (4, 2), (255, 0, 51)).save(tmp_path / 'rgb.png')
    data, layout = server._load_reference(str(tmp_path / 'rgb.png'))
    assert layout == 'RGBA' and data.shape == (2, 4, 4)
    np.testing.assert_allclose(data[0, 0], [1, 0, 0.2, 1])
    Image.fromarray(np.full((3, 3), 32768, np.uint16)).save(tmp_path / 'gray16.png')
    data, layout = server._load_reference(str(tmp_path / 'gray16.png'))
    assert layout == 'L' and abs(data[0, 0, 0] - 32768 / 65535) < 1e-9  # 16-bit precision kept
    Image.new('L', (3, 3), 51).save(tmp_path / 'gray8.png')
    assert server._load_reference(str(tmp_path / 'gray8.png'))[0][0, 0, 0] == pytest.approx(0.2)
    Image.new('F', (3, 3), 0.25).save(tmp_path / 'float.tif')
    assert server._load_reference(str(tmp_path / 'float.tif'))[0][0, 0, 0] == pytest.approx(0.25)


def test_load_reference_region_and_errors(tmp_path: Path) -> None:
    a = np.zeros((10, 20), np.uint8)
    a[2:4, 5:9] = 255
    path = png(tmp_path / 'm.png', a)
    data, _ = server._load_reference(path, [5, 2, 9, 4])
    assert data.shape == (2, 4, 1) and data.min() == 1
    with pytest.raises(server.ToolError, match='is empty'):
        server._load_reference(path, [30, 30, 40, 40])
    with pytest.raises(server.ToolError, match='cannot read'):
        server._load_reference(str(tmp_path / 'missing.png'))


def test_a_region_of_a_32_bit_image_keeps_the_whole_images_range(tmp_path: Path) -> None:
    # a plain 'I' image is 16-bit when any of its values is over 255: a dark region of it is too
    a = np.full((4, 8), 100, np.int32)
    a[:, 4:] = 40000
    data, _ = server._load_reference(tiff_32(tmp_path / 'i32.tif', a), (0, 0, 4, 4))
    assert data[0, 0, 0] == pytest.approx(100 / 65535)


def test_a_reference_holding_non_finite_pixels_is_refused(tmp_path: Path) -> None:
    # REVIEW.md SRV-231: a float reference's NaN gave NaN statistics and "luma distributions: different"
    values = np.full((4, 8), 0.5, np.float32)
    values[0, 0], values[1, 1] = np.nan, np.inf
    path = tiff_float(tmp_path / 'float.tif', values)
    with pytest.raises(server.ToolError, match=r'the reference holds 2 non-finite pixels \(NaN or infinite\)'):
        server._load_reference(path)
    data, _ = server._load_reference(path, (2, 2, 8, 4))  # a region without them
    assert np.isfinite(data).all()


@pytest.mark.parametrize(
    ('name', 'region', 'refusal'),
    [
        ('missing.tif', None, 'cannot read'),
        ('ref.tif', (30, 30, 40, 40), 'is empty'),
        ('ref.tif', None, 'non-finite'),
        ('clear.png', None, 'the reference is fully transparent'),
        ('half.png', (10, 0, 20, 10), 'the reference is fully transparent'),
    ],
    ids=['missing', 'empty region', 'non-finite', 'transparent', 'transparent region'],
)
def test_a_refused_reference_sends_nothing_to_designer(
    tmp_path: Path, sent: list[str], name: str, region: tuple[int, int, int, int] | None, refusal: str
) -> None:
    """REVIEW.md SRV-236: the node was computed in Designer, through a temporary output, before the reference was read
    and refused. So was a reference with no opaque pixel, or none in its region (REVIEW.md SRV-365). The float file
    holds a NaN: an empty region is refused before it."""
    values = np.full((4, 8), 0.5, np.float32)
    values[0, 0] = np.nan
    tiff_float(tmp_path / 'ref.tif', values)
    png(tmp_path / 'clear.png', swatch_strip((*LIGHT, 0)))
    png(tmp_path / 'half.png', swatch_strip((*DARK, 255), (*LIGHT, 0)))  # transparent from x 10 on
    with pytest.raises(server.ToolError, match=refusal):
        server.compare_to_reference('n', str(tmp_path / name), reference_region=region)
    assert sent == []


def test_identical_images() -> None:
    rng = np.random.default_rng(1)
    a = rng.random((16, 16, 4))
    a[:, :, 3] = 1
    text, diff = _report(a, 'RGBA', a.copy(), 'RGBA', aligned=True)
    assert 'luma distributions: close (EMD 0.000; rough guide: < 0.02 close, < 0.05 similar)' in text
    assert diff is not None
    assert 'mean abs diff 0.0000' in text and np.max(diff) == 0
    assert 'x*1.000 +0.000' in text


def test_shift_and_contrast_are_measured_and_fixable() -> None:
    rng = np.random.default_rng(2)
    node = rng.random((32, 32, 1)) * 0.5 + 0.25  # mean ~0.5, narrow range
    m = node.mean()
    ref = (node - m) * 1.5 + m + 0.1  # brighter, more contrast
    text, diff = _report(node, 'L', ref, 'L')
    assert diff is None and 'pixel by pixel' not in text
    luma = next(l for l in text.splitlines() if 'contrast x' in l)
    assert 'mean +0.100' in luma and 'contrast x1.50' in luma
    assert 'luma: x*1.500 %+.3f' % (0.1 - 0.5 * m) in text  # gain and bias that map node onto ref
    assert '(EMD 0.1' in text and 'different' in text


def test_colour_vs_grayscale_compares_luma_only() -> None:
    text, _ = _report(_rgba([1, 0, 0, 1]), 'RGBA', np.full((8, 8, 1), 0.2126), 'L')
    rows = [l.split()[0] for l in text.splitlines() if 'contrast x' in l]
    assert rows == ['luma'] and 'EMD 0.000' in text


def test_colour_channels_reported() -> None:
    text, _ = _report(_rgba([0.2, 0.4, 0.6, 1]), 'RGBA', _rgba([0.3, 0.4, 0.5, 1]), 'RGBA')
    assert [l.split()[0] for l in text.splitlines()[1:5]] == ['R', 'G', 'B', 'luma']
    assert 'mean +0.100' in text.splitlines()[1] and 'mean -0.100' in text.splitlines()[3]


def test_transparent_reference_pixels_ignored() -> None:
    ref = _rgba([0.5, 0.5, 0.5, 1])
    ref[:, :4] = [1, 1, 1, 0]  # left half transparent and white
    text, _ = _report(_rgba([0.5, 0.5, 0.5, 1]), 'RGBA', ref, 'RGBA')
    assert 'ignoring 50.0% transparent reference pixels' in text and 'EMD 0.000' in text
    with pytest.raises(server.ToolError, match='fully transparent'):
        _report(_rgba([0.5] * 4), 'RGBA', _rgba([1, 1, 1, 0]), 'RGBA')


@pytest.mark.parametrize('aligned', [False, True], ids=['tones', 'aligned'])
@pytest.mark.parametrize('bad', [np.nan, np.inf], ids=['NaN', 'infinite'])
def test_a_node_holding_non_finite_pixels_is_shown_but_not_compared(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, bad: float, aligned: bool
) -> None:
    """REVIEW.md SRV-366: its other pixels are the reference's, and it read "different (EMD nan ...)". A region without
    the bad pixels is compared as any other."""
    node = np.full((8, 16, 1), 0.4)
    node[0, 0, 0] = node[3, 1, 0] = bad
    meta = {'node': '1 x.out', 'note': None, 'format': 'LUM32F'}
    patch_server(monkeypatch, '_node_pixels', lambda node_id, graph, output, tool: (node, 'L', meta))
    path = png(tmp_path / 'ref.png', np.full((8, 16), 102, np.uint8))
    drawn = drawn_labels(monkeypatch)
    text, strip = server.compare_to_reference('1', path, aligned=aligned)
    assert text.splitlines() == [
        '1 x.out (16x8 LUM32F) vs ref.png (16x8)',
        "no comparison: the node's output holds 2 non-finite pixels (NaN or infinite), which the histogram leaves out. "
        'Give a region without them',
    ]
    # the two tiles, then the histogram's own legend and its label; no difference
    assert drawn == ['node', 'reference', 'node', 'reference', 'luma histograms'] and strip.data
    text, _ = server.compare_to_reference('1', path, aligned=aligned, region=(2, 0, 16, 8))
    assert 'luma distributions: close (EMD 0.000' in text and 'nan' not in text
    assert ('pixel by pixel' in text) is aligned


def test_the_histogram_leaves_non_finite_values_out() -> None:
    values = np.random.default_rng(0).random(500)
    holed = np.concatenate([values, [np.nan, np.inf, -np.inf]])
    ref = np.full(500, 0.5)
    tile, expected = server._histogram_tile(holed, ref, 200, 120), server._histogram_tile(values, ref, 200, 120)
    assert tile.tobytes() == expected.tobytes()


def test_aligned_resizes_reference_and_warns_on_aspect() -> None:
    node = np.zeros((8, 8, 1))
    node[:, 4:] = 1
    ref = np.zeros((32, 32, 1))
    ref[:, 16:] = 1  # same picture, 4x larger
    text, diff = _report(node, 'L', ref, 'L', aligned=True)
    assert 'reference resized to 8x8' in text and 'mean abs diff 0.0000' in text and 'WARNING' not in text
    assert diff is not None and diff.shape == (8, 8)
    text, _ = _report(node, 'L', np.zeros((8, 16, 1)), 'L', aligned=True)
    assert 'WARNING: aspect ratios differ' in text


def test_emd_is_in_value_units() -> None:
    x = np.linspace(0, 1, 1000)
    assert server._emd(x, x + 0.1) == pytest.approx(0.1)


@pytest.mark.parametrize(
    ('node', 'ref', 'difference'),
    [
        # R, G and B 0.1, 0.0 and 0.2 apart, and R-G, G-B and B-R 0.1, 0.2 and 0.3; their luma only 0.0068
        ((_rgba([0.2, 0.4, 0.6, 1]), 'RGBA'), (_rgba([0.3, 0.4, 0.4, 1]), 'RGBA'), 0.15),
        ((_rgba([1, 0, 0, 1]), 'RGBA'), (np.full((8, 8, 1), 0.3126), 'L'), 0.1),  # red's luma is 0.2126
        ((np.full((8, 8, 1), 0.3126), 'L'), (_rgba([1, 0, 0, 1]), 'RGBA'), 0.1),
    ],
    ids=['both colour: R, G, B and their differences', 'a grey reference: luma', 'a grey node: luma'],
)
def test_the_tone_difference_is_the_mean_over_the_channels_and_their_differences_or_the_lumas(
    node: tuple[Pixels, PixelLayout], ref: tuple[Pixels, PixelLayout], difference: float
) -> None:
    assert server._tone_difference(*node, server._tones(*ref)) == pytest.approx(difference)


def test_a_large_image_is_scored_by_fewer_pixels_spread_over_it() -> None:
    """One column of `width` coloured: a step that shares a factor with the width keeps to some columns, and sees too much
    of that colour, or none of it."""
    for size, width in ((1024, 2), (1500, 3), (2000, 5)):
        columns = np.zeros((size, size, 4))
        columns[:, ::width] = (0.9, 0.3, 0.2, 1)
        thinned = server._thinned(columns)
        assert len(thinned) <= size * size / 4
        assert np.abs(thinned.mean(axis=(0, 1)) - columns.mean(axis=(0, 1))).max() < 0.001, size
        tile = server._tones(np.tile(columns[:width, :width], (40, 40, 1)), 'RGBA')
        assert server._tone_difference(columns, 'RGBA', tile) < 0.001, size


def test_colourfulness_is_the_mean_spread_of_r_g_and_b() -> None:
    colours = np.random.default_rng(0).random((64, 64, 4))
    reference = server._tones(colours, 'RGBA')
    ours, theirs = server._compared_tones(colours * 0.5, 'RGBA', reference)
    spread = np.ptp(colours[:, :, :3], axis=2).mean()
    assert server._colourfulness(theirs) == pytest.approx(spread, abs=0.002)
    assert server._colourfulness(ours) == pytest.approx(spread / 2, abs=0.002)
    grey, _ = server._compared_tones(np.full((2, 2, 4), 0.5), 'RGBA', reference)
    assert server._colourfulness(grey) == 0
    one_channel, _ = server._compared_tones(np.full((2, 2, 1), 0.5), 'L', reference)
    assert server._colourfulness(one_channel) is None


def test_histogram_tile_size() -> None:
    im = server._histogram_tile(np.random.default_rng(0).random(500), np.full(500, 0.5), 200, 120)
    assert im.size == (200, 120)


def test_compare_ignores_transparent_pixels_of_a_grayscale_alpha_reference(tmp_path: Path) -> None:
    # REVIEW.md SRV-9: an 'LA' reference was converted to 'L', so its transparent pixels counted
    a = np.zeros((4, 8, 2), np.uint8)
    a[:, :4] = (128, 255)  # left half opaque mid-grey
    a[:, 4:] = (0, 0)  # right half transparent black
    Image.fromarray(a, 'LA').save(tmp_path / 'la.png')
    ref, layout = server._load_reference(str(tmp_path / 'la.png'))
    lines, _ = server._compare_report(np.full((4, 8, 1), 128 / 255), 'L', ref, layout)
    text = '\n'.join(lines)
    assert 'ignoring 50.0% transparent reference pixels' in text
    assert re.search(r'^luma .*\+0\.000', text, re.M), text
