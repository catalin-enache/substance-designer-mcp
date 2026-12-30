"""sweep_param (server_tools/sweep.py), through a fake bridge that answers as the helper does: the labels of its tiles, a
sweep stopped partway, and the values scored against a reference image."""

import io
import json
import os
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import numpy.typing as npt
import pytest
from image_files import LA8, RGBA8, drawn_labels, png, swatch_strip, tiff_float
from mcp.server.mcpserver import Image
from PIL import Image as PILImage

from conftest import fake_bridge, server
from project_constants import Json

Output = npt.NDArray[np.float32]  # a value's output: (H, W, C), C 1 for grey and 4 for colour
RESTORED = 'restored n.p to 0.5'
FAILED = RESTORED + '\n--- ERROR ---\nTraceback ...\nRuntimeError: bad value for p'
PURPLE, WHITISH = (102, 51, 153), (204, 204, 204)  # 8-bit colours of a reference: 0.4, 0.2, 0.6 and 0.8
GUIDE = '(rough guide: < 0.02 close, < 0.05 similar)'
NO_MATCH = 'different, so no value tried matches the reference ' + GUIDE
# REVIEW.md SRV-367: with a value that has no score, whether it matches isn't known
NONE_SCORED_MATCHES = 'different, so no value scored matches the reference ' + GUIDE


def _grey_png(tmp_path: Path) -> str:
    """A reference of one grey, 0.4, as ref.png."""
    return png(tmp_path / 'ref.png', np.full((4, 4), 102, np.uint8))


def _flat(*channels: float, width: int = 4) -> Output:
    """An output of one colour (R, G, B, A) or one grey, `width` x 2 px."""
    return np.full((2, width, len(channels)), channels, np.float32)


def dumped(folder: str, index: int, values: Sequence[Json], pixels: Output) -> str:
    """One try as the helpers dump it: its output's float pixels written in `folder`, and its SWEEP= line."""
    pixels.tofile(os.path.join(folder, '%d.raw' % index))
    height, width, channels = pixels.shape
    meta: dict[str, Json] = {
        'index': index,
        'values': [*values],
        'width': width,
        'height': height,
        'pitch': width * channels * 4,
        'bpp': channels * 4,
        'format': 'LUM32F' if channels == 1 else 'RGBA32F',
    }
    return 'SWEEP=' + json.dumps(meta)


def _swept_by(
    monkeypatch: pytest.MonkeyPatch,
    temp_folders: list[str],
    outputs: Sequence[tuple[Json, Output]],
    ending: str = RESTORED,
) -> None:
    """Fakes the bridge of a sweep: each value read back and its output, as float pixels, then `ending`."""

    def bridge(code: str) -> str:
        # in the folder the server made
        lines = [dumped(temp_folders[-1], i, [value], pixels) for i, (value, pixels) in enumerate(outputs)]
        return '\n'.join([*lines, ending])

    fake_bridge(monkeypatch, bridge)


def text_of(result: list[str | Image]) -> str:
    assert isinstance(result[0], str)
    return result[0]


def strip_of(result: list[str | Image]) -> PILImage.Image:
    """The image beside the text."""
    assert len(result) == 2 and isinstance(result[1], Image) and result[1].data is not None
    return PILImage.open(io.BytesIO(result[1].data)).convert('RGB')


def test_a_sweep_stopped_by_an_error_says_so(monkeypatch: pytest.MonkeyPatch, temp_folders: list[str]) -> None:
    # REVIEW.md SRV-2: tiles for the first values, then "restored" from the put-back, then the error (HLP-179)
    _swept_by(monkeypatch, temp_folders, [(0.1, _flat(0.5))], FAILED)
    text = text_of(server.sweep_param('n', 'p', [0.1, 'bogus', 0.9]))
    assert 'RuntimeError: bad value for p' in text and 'stopped' in text


def test_a_sweep_passes_the_helpers_warning_on(monkeypatch: pytest.MonkeyPatch, temp_folders: list[str]) -> None:
    warning = 'WARNING: n.p was given a key at 255.'
    _swept_by(monkeypatch, temp_folders, [(0.1, _flat(0.5))], warning + '\n' + RESTORED)
    lines = text_of(server.sweep_param('n', 'p', [0.1])).splitlines()
    assert lines[:2] == ['n.p sweep (%s):' % RESTORED, warning]


@pytest.mark.parametrize(
    ('said', 'back'),
    [
        ('TRYING\n' + RESTORED, '\n' + RESTORED),
        ('TRYING', '\noriginal NOT restored!'),
        ('', ''),
    ],
    ids=['back', 'not back', 'refused before anything was set'],
)
def test_a_sweep_that_computes_no_value_says_whether_its_parameter_is_back(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], said: str, back: str
) -> None:
    # REVIEW.md SRV-385: the error's last line alone was given
    _swept_by(monkeypatch, temp_folders, [], said + '\n--- ERROR ---\nTraceback ...\nRuntimeError: timed out')
    with pytest.raises(server.ToolError) as raised:
        server.sweep_param('n', 'p', [1])
    assert str(raised.value) == 'RuntimeError: timed out' + back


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
    _swept_by(monkeypatch, temp_folders, [(value, _flat(0.5, width=tile_size)) for value in values])
    drawn = drawn_labels(monkeypatch)
    server.sweep_param('n', param, values, tile_size=tile_size)
    assert drawn == labels


@pytest.mark.parametrize('path', [None, ''], ids=['left out', 'empty'])
def test_without_a_reference_there_is_no_score(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], path: str | None
) -> None:
    """An empty path is one not given, as a client filling optional fields sends it (REVIEW.md SRV-147)."""
    _swept_by(monkeypatch, temp_folders, [(1, _flat(0.2)), (2, _flat(0.4, 0.2, 0.6, 1))])
    drawn = drawn_labels(monkeypatch)
    result = server.sweep_param('n', 'p', [1, 2], reference_path=path)
    assert text_of(result).splitlines() == [
        'n.p sweep (restored n.p to 0.5):',
        'p = 1 (4x2): L 0.200..0.200 (mean 0.200)',
        'p = 2 (4x2): R 0.400..0.400 (mean 0.400)  G 0.200..0.200 (mean 0.200)  B 0.600..0.600 (mean 0.600)  '
        'A 1.000..1.000 (mean 1.000)',
    ]
    assert drawn == ['#1 p', '#2 p']
    assert strip_of(result).size == (4 + 6 + 4, 2 + 18)  # two tiles, their gap and their labels' bar


def _scored(values: list[Json], path: str) -> list[str]:
    """The lines of a sweep of n.p scored against the reference at `path`."""
    return text_of(server.sweep_param('n', 'p', values, reference_path=path)).splitlines()


# three values and the colours they give: the second is the PURPLE of a reference, the third its WHITISH
COLOURS = [(0.1, _flat(0.2, 0.2, 0.2, 1)), (0.2, _flat(0.4, 0.2, 0.6, 1)), (0.3, _flat(0.8, 0.8, 0.8, 1))]


def test_each_value_is_scored_and_the_closest_named(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], tmp_path: Path
) -> None:
    _swept_by(monkeypatch, temp_folders, COLOURS)
    path = png(tmp_path / 'ref.png', swatch_strip(PURPLE))
    lines = _scored([0.1, 0.2, 0.3], path)
    # the mean of the moves of R, G, B, then of R-G, G-B and B-R: 0.2, 0, 0.4, 0.2, 0.4, 0.2 for the first, and
    # 0.4, 0.6, 0.2, 0.2, 0.4, 0.2 for the last
    assert [line.rsplit('; ', 1)[-1] for line in lines[1:4]] == [
        'tone difference 0.233',
        'tone difference 0.000',
        'tone difference 0.333',
    ]
    assert lines[4:] == ['closest to ref.png: p = 0.2, tone difference 0.000: close ' + GUIDE]


def test_colours_count_not_only_each_channels_tones(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], tmp_path: Path
) -> None:
    """Half red, half cyan, beside half black, half white: R, G and B are each half 0 and half 1 in both, so the score of
    R, G and B apart was 0 for the grey output."""
    black, white, red, cyan = (0, 0, 0, 1), (1, 1, 1, 1), (1, 0, 0, 1), (0, 1, 1, 1)
    halves: list[tuple[Json, Output]] = [
        (i, np.hstack([_flat(*one, width=100), _flat(*other, width=100)]))
        for i, (one, other) in enumerate([(black, white), (red, cyan)])
    ]
    _swept_by(monkeypatch, temp_folders, halves)
    lines = _scored([0, 1], png(tmp_path / 'ref.png', swatch_strip((255, 0, 0), (0, 255, 255))))
    assert float(lines[1].rsplit(' ', 1)[-1]) > 0.2 and lines[2].endswith('; tone difference 0.000')
    assert lines[3].startswith('closest to ref.png: p = 1, tone difference 0.000: close')


@pytest.mark.parametrize(
    ('grey', 'said'),
    [
        (0.53, '0.030: similar (rough guide'),
        (0.7, '0.200: different, so no value tried matches the reference (rough guide'),
    ],
    ids=['similar', 'different'],
)
def test_the_closest_values_word_says_how_well_it_matches(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], tmp_path: Path, grey: float, said: str
) -> None:
    _swept_by(monkeypatch, temp_folders, [(1, _flat(1.0)), (2, _flat(grey))])
    path = tiff_float(tmp_path / 'ref.tif', np.full((4, 4), 0.5, np.float32))
    last = _scored([1, 2], path)[-1]
    assert last.startswith('closest to ref.tif: p = 2, tone difference ' + said), last


@pytest.mark.parametrize('bad', [np.nan, np.inf], ids=['NaN', 'infinite'])
def test_a_value_with_non_finite_pixels_is_never_the_closest(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], tmp_path: Path, bad: float
) -> None:
    """Its other pixels are the reference's: only the NaN keeps it from being the closest. Compared as a number, NaN
    gives no order, and the first value stays the least whatever the others give (REVIEW.md SRV-231, SRV-363)."""
    holed = _flat(0.4)
    holed[0, 0, 0] = bad
    _swept_by(monkeypatch, temp_folders, [(1, holed), (2, _flat(0.8)), (3, _flat(0.6))])
    path = _grey_png(tmp_path)
    lines = _scored([1, 2, 3], path)
    assert lines[1].endswith('; no tone difference: 1 non-finite pixel (NaN or infinite)')
    assert lines[-1] == 'closest to ref.png: p = 3, tone difference 0.200: ' + NONE_SCORED_MATCHES


def test_no_value_is_the_closest_when_none_has_a_score(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], tmp_path: Path
) -> None:
    _swept_by(monkeypatch, temp_folders, [(1, _flat(np.nan)), (2, _flat(np.nan))])
    path = _grey_png(tmp_path)
    lines = _scored([1, 2], path)
    assert lines[-1] == 'closest to ref.png: none, as every output computed holds NaN or infinite pixels'


@pytest.mark.parametrize(
    ('greys', 'last'),
    [
        # 0.1004 and 0.0996 from the reference's 0.4: both print 0.100
        ([0.5004, 0.8, 0.3004], 'p = 1 and p = 3, tone difference 0.100 each: ' + NO_MATCH),
        (
            [0.41, 0.41, 0.41],
            "none, as p doesn't change the tone difference, 0.010 for each of the 3 values scored: close " + GUIDE,
        ),
        # as far on each side: the tones change, their distance doesn't
        (
            [0.3, 0.5],
            "none, as p doesn't change the tone difference, 0.100 for each of the 2 values scored: " + NO_MATCH,
        ),
        (
            [0.5, np.nan, 0.5],
            "none, as p doesn't change the tone difference, 0.100 for each of the 2 values scored: "
            + NONE_SCORED_MATCHES,
        ),
        ([np.nan, 0.5], 'p = 2, tone difference 0.100: ' + NONE_SCORED_MATCHES),
        ([0.5], 'p = 1, tone difference 0.100: ' + NO_MATCH),
    ],
    ids=[
        'two of three equal as printed',
        'all equal',
        'one on each side',
        'all equal but one with no score',
        'one with a score',
        'one tried',
    ],
)
def test_values_equally_close_are_all_named_and_none_when_the_score_cant_tell_them_apart(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], tmp_path: Path, greys: list[float], last: str
) -> None:
    outputs: list[tuple[Json, Output]] = [(i + 1, _flat(grey)) for i, grey in enumerate(greys)]
    _swept_by(monkeypatch, temp_folders, outputs)
    path = _grey_png(tmp_path)
    assert _scored([value for value, _ in outputs], path)[-1] == 'closest to ref.png: ' + last


def test_a_sweep_stopped_partway_names_the_closest_of_the_values_scored(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], tmp_path: Path
) -> None:
    """The value it stopped on was tried too, and has no score (REVIEW.md SRV-367)."""
    _swept_by(monkeypatch, temp_folders, COLOURS[:2], FAILED)
    path = png(tmp_path / 'ref.png', swatch_strip(WHITISH))
    lines = _scored([0.1, 0.2, 'bogus', 0.3], path)
    assert lines[-2] == 'Sweep stopped after 2 of 4 value(s): RuntimeError: bad value for p'
    # 0.6 three times for the first; 0.4, 0.6, 0.2, 0.2, 0.4, 0.2 for the second
    assert lines[-1] == 'closest to ref.png: p = 0.1, tone difference 0.300: ' + NONE_SCORED_MATCHES


def test_the_reference_cut_to_its_region_is_the_first_tile(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], tmp_path: Path
) -> None:
    """The region holds the purple alone, so the value giving it is 0.000 away, and no pixel of the file's other
    half is drawn."""
    _swept_by(monkeypatch, temp_folders, COLOURS)
    drawn = drawn_labels(monkeypatch)
    path = png(tmp_path / 'ref.png', swatch_strip(WHITISH, PURPLE))  # 20x10 px
    result = server.sweep_param(
        'n', 'p', [0.1, 0.2, 0.3], reference_path=path, reference_region=(10, 0, 18, 6), tile_size=100
    )
    assert 'p = 0.2, tone difference 0.000: close' in text_of(result)
    assert drawn[0] == 'reference' and len(drawn) == 4
    strip = strip_of(result)
    assert strip.size == (8 + 3 * (6 + 4), 6 + 18)  # the region's 8x6 px, then the three outputs
    assert strip.crop((0, 18, 8, 24)).getcolors() == [(8 * 6, PURPLE)]


def _in_halves(left: Output, right: Output) -> Output:
    return np.hstack([left, right])


def test_a_region_is_the_part_of_the_output_scored_shown_and_summed_up(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], tmp_path: Path
) -> None:
    """The left half is the value's colour. The right one is white, and holds a NaN pixel, which doesn't count."""
    white = _flat(1, 1, 1, 1, width=4)
    white[0, 0, 0] = np.nan
    _swept_by(monkeypatch, temp_folders, [(value, _in_halves(pixels, white)) for value, pixels in COLOURS])
    path = png(tmp_path / 'ref.png', swatch_strip(PURPLE))
    result = server.sweep_param('n', 'p', [0.1, 0.2, 0.3], region=(0, 0, 4, 2), reference_path=path, tile_size=10)
    lines = text_of(result).splitlines()
    assert lines[2] == (
        'p = 0.2 (4x2 of 8x2): R 0.400..0.400 (mean 0.400)  G 0.200..0.200 (mean 0.200)  B 0.600..0.600 (mean 0.600)  '
        'A 1.000..1.000 (mean 1.000); tone difference 0.000'
    )
    assert lines[-1] == 'closest to ref.png: p = 0.2, tone difference 0.000: close ' + GUIDE
    assert strip_of(result).width == 10 + 3 * (6 + 4), 'the reference, then each output cut to its region'


def test_a_region_needs_no_reference(monkeypatch: pytest.MonkeyPatch, temp_folders: list[str]) -> None:
    """One strip of a trim sheet, looked at by itself. The region is clamped to the output."""
    _swept_by(monkeypatch, temp_folders, [(1, _in_halves(_flat(0.2), _flat(0.7)))])
    result = server.sweep_param('n', 'p', [1], region=(4, 0, 100, 2))
    assert text_of(result).splitlines()[1:] == ['p = 1 (4x2 of 8x2): L 0.700..0.700 (mean 0.700)']
    assert strip_of(result).width == 4


def test_a_region_outside_the_output_is_refused_and_the_parameter_said_to_be_back(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str]
) -> None:
    """The output's size is known only once the sweep has run."""
    _swept_by(monkeypatch, temp_folders, [(1, _flat(0.2))])
    with pytest.raises(server.ToolError) as raised:
        server.sweep_param('n', 'p', [1], region=(9, 0, 12, 2))
    assert str(raised.value) == 'region [9, 0, 12, 2] is empty for the 4x2 image\n' + RESTORED


@pytest.mark.parametrize(
    ('opaque', 'clear', 'closest'),
    [((*PURPLE, 255), (255, 255, 255, 0), 0.2), ((51, 255), (255, 0), 0.1)],
    ids=['colour', 'grey'],
)
def test_the_references_transparent_pixels_are_left_out(
    monkeypatch: pytest.MonkeyPatch,
    temp_folders: list[str],
    tmp_path: Path,
    opaque: LA8 | RGBA8,
    clear: LA8 | RGBA8,
    closest: float,
) -> None:
    # REVIEW.md TST-1370: a grey reference with alpha (Pillow's LA) once lost its alpha (SRV-9)
    _swept_by(monkeypatch, temp_folders, COLOURS)
    path = png(tmp_path / 'ref.png', swatch_strip(opaque, clear))
    lines = _scored([0.1, 0.2, 0.3], path)
    assert lines[1] == 'ignoring 50.0% transparent reference pixels'
    assert lines[-1] == 'closest to ref.png: p = %s, tone difference 0.000: close %s' % (closest, GUIDE)


@pytest.mark.parametrize(
    ('name', 'region', 'refusal'),
    [
        ('missing.tif', None, 'cannot read'),
        ('nan.tif', (30, 30, 40, 40), 'is empty'),
        ('nan.tif', None, 'non-finite'),
        ('clear.png', None, 'the reference is fully transparent'),
        (None, (0, 0, 4, 4), 'reference_region needs reference_path'),
    ],
    ids=['missing', 'empty region', 'non-finite', 'transparent', 'a region alone'],
)
def test_a_refused_reference_sends_nothing_to_designer(
    tmp_path: Path, sent: list[str], name: str | None, region: tuple[int, int, int, int] | None, refusal: str
) -> None:
    # REVIEW.md SRV-236: compare_to_reference refused its reference only after Designer had computed the node
    tiff_float(tmp_path / 'nan.tif', np.full((4, 8), np.nan, np.float32))
    png(tmp_path / 'clear.png', swatch_strip((255, 255, 255, 0)))
    with pytest.raises(server.ToolError, match=refusal):
        server.sweep_param(
            'n', 'p', [1], reference_path=str(tmp_path / name) if name else None, reference_region=region
        )
    assert sent == []
