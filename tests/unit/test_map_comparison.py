"""preview_maps(compare_to=...) (ROADMAP item 1): two folders of maps compared by map_comparison.py, the result's text
first, then a sheet of difference tiles; and the tool's checks of the second folder (output.py)."""

import io
from pathlib import Path
from typing import TypedDict, Unpack

import numpy as np
import numpy.typing as npt
import pytest
from image_files import drawn_labels, png_rgba16
from mcp.server.mcpserver import Image as MCPImage
from PIL import Image

from conftest import call_tool, server

MapPixels = npt.NDArray[np.uint8] | npt.NDArray[np.uint16]  # a grey map at 8 or 16 bits, or a colour one
Maps = dict[str, MapPixels]
ZEROS = np.zeros((2, 2), np.uint8)
DEFAULT_TOLERANCE = 'the tolerance 0.008 (524.3/65535, 2.04 8-bit steps)'


class _CompareOptions(TypedDict, total=False):
    """preview_maps' parameters besides the two folders."""

    names: list[str] | None
    crop: tuple[int, int, int, int] | None
    tolerance: float
    tile_size: int


def _folder(path: Path, maps: Maps) -> str:
    """The maps as PNGs in the new folder `path`, each named after its key; 8-bit or 16-bit grey, or colour, by its
    array."""
    path.mkdir()
    for stem, pixels in maps.items():
        Image.fromarray(pixels).save(path / (stem + '.png'))
    return str(path)


def _compared(tmp_path: Path, mine: Maps, theirs: Maps, **options: Unpack[_CompareOptions]) -> list[str | MCPImage]:
    """preview_maps' result for `mine` (map_dir) compared to `theirs` (compare_to)."""
    result: list[str | MCPImage] = server.preview_maps(
        _folder(tmp_path / 'mine', mine), compare_to=_folder(tmp_path / 'theirs', theirs), **options
    )
    return result


def _lines(result: list[str | MCPImage]) -> list[str]:
    text = result[0]
    assert isinstance(text, str)
    return text.splitlines()


def _sheet_pixels(result: list[str | MCPImage]) -> npt.NDArray[np.uint8]:
    """The pixels of the sheet the result ends with, as (H, W, 3)."""
    sheet = result[-1]
    assert isinstance(sheet, MCPImage) and sheet.data is not None
    return np.array(Image.open(io.BytesIO(sheet.data)))


def test_identical_maps_pass_with_a_black_tile_labelled_identical(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    labels = drawn_labels(monkeypatch)
    pixels = (np.arange(16, dtype=np.uint8) * 16).reshape(4, 4)
    result = _compared(tmp_path, {'height': pixels}, {'height': pixels.copy()})
    assert _lines(result) == [
        '1 of 1 maps match within %s' % DEFAULT_TOLERANCE,
        'PASS  height: identical; 8-bit grey in both',
    ]
    assert len(result) == 2 and labels == ['height: identical']
    assert not _sheet_pixels(result)[18:].any()  # black below the label's bar


@pytest.mark.parametrize('tolerance, verdict, over', [(2 / 255, 'PASS', '0 over'), (1 / 255, 'FAIL', '1 over')])
def test_a_map_fails_on_a_difference_above_the_tolerance_and_passes_on_one_equal_to_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, tolerance: float, verdict: str, over: str
) -> None:
    labels = drawn_labels(monkeypatch)
    changed = np.array([[0, 2], [1, 0]], np.uint8)
    result = _compared(tmp_path, {'height': ZEROS}, {'height': changed}, tolerance=tolerance)
    line = _lines(result)[1]
    assert line.startswith('%s  height: max 514/65535 (2 8-bit steps)' % verdict), line
    assert '%s the tolerance' % over in line, line
    assert labels == ['height: max 514/65535']
    assert _sheet_pixels(result)[18:].max() == 255  # white is the largest difference


@pytest.mark.parametrize(
    'mine, theirs, tolerance',
    [
        (np.array([[31, 130]], np.uint8), np.array([[33, 132]], np.uint8), 2 / 255),
        (np.array([[30, 64509]], np.uint16), np.array([[33, 64512]], np.uint16), 3 / 65535),
        # as the tools print a tolerance, to six digits: this one is below 1/65535 (REVIEW.md SRV-481)
        (np.array([[30, 64509]], np.uint16), np.array([[31, 64510]], np.uint16), 0.000015259),
    ],
    ids=['8-bit', '16-bit', 'as printed'],
)
def test_a_difference_equal_to_the_tolerance_passes_between_values_neither_0(
    tmp_path: Path, mine: MapPixels, theirs: MapPixels, tolerance: float
) -> None:
    # REVIEW.md SRV-352: fl(132/255) - fl(130/255) is above fl(2/255), so a difference equal to the tolerance failed;
    # one pair of each is dark and one bright, each of those its float subtraction rounds up
    line = _lines(_compared(tmp_path, {'height': mine}, {'height': theirs}, tolerance=tolerance))[1]
    assert line.startswith('PASS') and '0 over the tolerance' in line, line


def test_a_lone_differing_pixel_stays_white_on_a_tile_much_smaller_than_the_map(tmp_path: Path) -> None:
    changed = np.zeros((1000, 1000), np.uint8)
    changed[333, 777] = 9  # one pixel of the 15 or 16 a side shrunk into each of the tile's
    result = _compared(tmp_path, {'height': np.zeros_like(changed)}, {'height': changed}, tile_size=64)
    tile = _sheet_pixels(result)
    assert tile.shape == (18 + 64, 64, 3)  # the label's bar, then the tile at tile_size
    assert tile[18:].max() == 255  # white is the largest difference, still there


@pytest.mark.parametrize(
    'mine, theirs, line',
    [
        (
            ZEROS,
            np.array([[0, 1], [3, 0]], np.uint8),
            'FAIL  height: max 771/65535 (3 8-bit steps), mean 257/65535 (1 8-bit steps); 2 px differ (50.00%), '
            '1 over the tolerance (25.00%); 8-bit grey in both',
        ),
        (
            np.zeros((2, 2), np.uint16),
            np.array([[0, 3], [1, 0]], np.uint16),
            'PASS  height: max 3/65535 (0.0117 8-bit steps), mean 1/65535 (0.00389 8-bit steps); 2 px differ '
            '(50.00%), 0 over the tolerance (0.00%); 16-bit grey in both',
        ),
        (
            ZEROS,
            np.full((2, 2), 257, np.uint16),
            'PASS  height: max 257/65535 (1 8-bit steps), mean 257/65535 (1 8-bit steps); 4 px differ (100.00%), '
            '0 over the tolerance (0.00%); 8-bit grey in map_dir, 16-bit grey in compare_to',
        ),
    ],
    ids=['8-bit grey', '16-bit grey', '8-bit against 16-bit grey'],
)
def test_the_figures_are_in_65535ths_and_8_bit_steps(
    tmp_path: Path, mine: MapPixels, theirs: MapPixels, line: str
) -> None:
    assert _lines(_compared(tmp_path, {'height': mine}, {'height': theirs}))[1] == line


def test_no_figure_is_in_scientific_notation(tmp_path: Path) -> None:
    # the tolerance too, which '%g' wrote as 4.57771e-05 (REVIEW.md SRV-359)
    changed = np.zeros((64, 64), np.uint16)
    changed[0, 0] = 1  # a mean of 1/4096 of a 65535th
    result = _compared(tmp_path, {'height': np.zeros((64, 64), np.uint16)}, {'height': changed}, tolerance=3 / 65535)
    assert _lines(result) == [
        '1 of 1 maps match within the tolerance 0.0000457771 (3.0/65535, 0.0117 8-bit steps)',
        'PASS  height: max 1/65535 (0.00389 8-bit steps), mean 0.000244/65535 (0.00000095 8-bit steps); 1 px differ '
        '(0.02%), 0 over the tolerance (0.00%); 16-bit grey in both',
    ]


def test_a_lone_differing_pixel_stays_white_and_alone_on_a_tile_larger_than_the_map(tmp_path: Path) -> None:
    # REVIEW.md SRV-358: enlarged by 8, the pixel is an 8 x 8 white block and the rest black, not a blur
    changed = np.zeros((8, 8), np.uint8)
    changed[5, 3] = 9
    tile = _sheet_pixels(_compared(tmp_path, {'height': np.zeros_like(changed)}, {'height': changed}, tile_size=64))
    shown = tile[18:].max(axis=2)  # below the label's bar
    assert shown[40:48, 24:32].min() == 255 and np.count_nonzero(shown) == 64, np.unique(shown)


def test_a_tiles_white_is_its_largest_difference(tmp_path: Path) -> None:
    # REVIEW.md TST-1334: a 64-pixel map on a 64-pixel tile, shown as it is: 6/65535 reads white and 3/65535 half, as a
    # fixed amplification of 16-bit noise would not
    changed = np.zeros((64, 64), np.uint16)
    changed[10, 20], changed[30, 40] = 6, 3
    tile = _sheet_pixels(_compared(tmp_path, {'height': np.zeros_like(changed)}, {'height': changed}, tile_size=64))
    shown = tile[18:].max(axis=2)
    assert (int(shown[10, 20]), int(shown[30, 40]), int(np.count_nonzero(shown))) == (255, 128, 2)


def test_a_16_bit_colour_map_is_said_read_at_8_bits(tmp_path: Path) -> None:
    pixels = np.full((2, 2, 4), [40000, 1000, 65535, 65535], np.uint16)
    changed = pixels.copy()
    changed[0, 0, 0] = 40300  # 156 -> 157 at 8 bits, the high byte Pillow keeps (test_pil_facts.py)
    for folder, maps in (('mine', pixels), ('theirs', changed)):
        (tmp_path / folder).mkdir()
        png_rgba16(tmp_path / folder / 'basecolor.png', maps)
    result = server.preview_maps(str(tmp_path / 'mine'), compare_to=str(tmp_path / 'theirs'))
    line = _lines(result)[1]
    assert line.startswith('PASS  basecolor: max 257/65535 (1 8-bit steps)'), line
    assert line.endswith('; 16-bit colour read at 8 bits in both'), line


@pytest.mark.parametrize('crop', [None, (0, 0, 2, 2)], ids=['whole', 'cropped'])
def test_maps_not_compared_fail_saying_why_with_no_tile(tmp_path: Path, crop: tuple[int, int, int, int] | None) -> None:
    # cropped: the sizes are those of the whole maps, checked before the crop (REVIEW.md TST-1333)
    grey, colour = ZEROS, np.zeros((2, 2, 3), np.uint8)
    result = _compared(
        tmp_path,
        {'only_mine': ZEROS, 'sizes': ZEROS, 'kinds': grey},
        {'only_theirs': ZEROS, 'sizes': np.zeros((4, 2), np.uint8), 'kinds': colour},
        crop=crop,
    )
    assert _lines(result) == [
        '0 of 4 maps match within %s; not matching: kinds, only_mine, only_theirs, sizes' % DEFAULT_TOLERANCE,
        'FAIL  kinds: not compared, grey against colour: 8-bit grey in map_dir, 8-bit colour in compare_to',
        'FAIL  only_mine: not in compare_to',
        'FAIL  only_theirs: not in map_dir',
        'FAIL  sizes: not compared, sizes differ: 2x2 in map_dir, 2x4 in compare_to',
    ]
    assert len(result) == 1  # the text alone


def test_names_and_crop_apply_to_both_folders(tmp_path: Path) -> None:
    height = np.zeros((8, 8), np.uint8)
    changed = height.copy()
    changed[6, 6] = 255  # outside the crop
    result = _compared(
        tmp_path,
        {'height': height, 'other': ZEROS},
        {'height': changed, 'other': np.full((2, 2), 9, np.uint8), 'extra': ZEROS},
        names=['height', 'extra'],
        crop=(0, 0, 4, 4),
    )
    assert _lines(result) == [
        '1 of 2 maps match within %s; not matching: extra' % DEFAULT_TOLERANCE,
        'PASS  height: identical; 8-bit grey in both',
        'FAIL  extra: not in map_dir',
    ]


def test_the_first_line_counts_the_maps_that_match_and_names_the_others(tmp_path: Path) -> None:
    changed = np.array([[0, 99], [0, 0]], np.uint8)
    result = _compared(tmp_path, {'same': ZEROS, 'changed': ZEROS}, {'same': ZEROS, 'changed': changed})
    assert _lines(result)[0] == '1 of 2 maps match within %s; not matching: changed' % DEFAULT_TOLERANCE
    assert [line[:6] for line in _lines(result)[1:]] == ['FAIL  ', 'PASS  ']  # by stem: changed, then same


def test_compare_to_must_be_a_folder(tmp_path: Path) -> None:
    folder = _folder(tmp_path / 'mine', {'height': ZEROS})
    with pytest.raises(server.ToolError, match='nowhere is not a folder'):
        server.preview_maps(folder, compare_to=str(tmp_path / 'nowhere'))


def test_a_pixels_difference_is_the_largest_over_its_channels(tmp_path: Path) -> None:
    # REVIEW.md TST-1322, TST-1328: G by 3 and B by 5 at one pixel, G alone by 2 at another; a read of any one channel,
    # or a sum, differs
    pixels = np.zeros((2, 2, 3), np.uint8)
    changed = pixels.copy()
    changed[0, 0, 1:] = [3, 5]
    changed[0, 1, 1] = 2
    assert _lines(_compared(tmp_path, {'basecolor': pixels}, {'basecolor': changed}))[1] == (
        'FAIL  basecolor: max 1285/65535 (5 8-bit steps), mean 450/65535 (1.75 8-bit steps); 2 px differ (50.00%), '
        '1 over the tolerance (25.00%); 8-bit colour in both'
    )


def test_a_tile_per_compared_map_in_order_and_none_for_a_map_not_compared(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # REVIEW.md TST-1325
    labels = drawn_labels(monkeypatch)
    changed = np.array([[0, 2], [0, 0]], np.uint8)
    result = _compared(tmp_path, {'a': ZEROS, 'b': ZEROS, 'c': ZEROS}, {'a': ZEROS, 'b': changed}, tile_size=160)
    assert labels == ['a: identical', 'b: max 514/65535']
    assert _sheet_pixels(result).shape == (18 + 160, 160 + 6 + 160, 3)  # two tiles of 160 px, 6 px apart


def test_a_negative_tolerance_is_refused(tmp_path: Path) -> None:
    # REVIEW.md TST-1325: its schema's ge=0, as node_stats' (test_default_output.py)
    folder = _folder(tmp_path / 'mine', {'height': ZEROS})
    with pytest.raises(server.ToolError, match=r'validation error(.|\n)*tolerance'):
        call_tool('preview_maps', {'map_dir': folder, 'compare_to': folder, 'tolerance': -0.1})


@pytest.mark.parametrize(
    'theirs_maps, names, said',
    [({}, None, 'no .png files in'), ({'a': ZEROS}, ['b'], "no map called 'b' in")],
    ids=['no pngs in either', 'a name in neither'],
)
def test_the_errors_of_a_comparison_name_both_folders(
    tmp_path: Path, theirs_maps: Maps, names: list[str] | None, said: str
) -> None:
    # REVIEW.md TST-1325, TST-1332
    mine, theirs = _folder(tmp_path / 'mine', {}), _folder(tmp_path / 'theirs', theirs_maps)
    with pytest.raises(server.ToolError) as error:
        server.preview_maps(mine, compare_to=theirs, names=names)
    assert '%s %s or %s' % (said, mine, theirs) in str(error.value), error.value


def test_an_empty_crop_is_refused_in_a_comparison(tmp_path: Path) -> None:
    # REVIEW.md TST-1325: checked as preview_maps checks it without compare_to (test_output.py)
    with pytest.raises(server.ToolError, match=r'crop for height .* is empty'):
        _compared(tmp_path, {'height': ZEROS}, {'height': ZEROS}, crop=(10, 10, 20, 20))
