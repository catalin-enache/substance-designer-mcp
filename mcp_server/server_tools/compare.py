"""compare_to_reference: tones of a node against a reference image. The reference is read by image_reading.py's
_open_image, and its reference_region taken in the image it returns.

sweep_param and fit_to_reference read their reference the same way (_read_reference), and share one channel's distance
(_distance) and the words for a distance (_closeness, _verdict). What each takes the word from differs:
compare_to_reference the luma's distance alone, the other two the mean over R, G, B and their differences when both
images are colour (_compared_tones). So a grey against a colour of its luma is close to one and can be different to the
others.

The differences R-G, G-B and B-R are what tells colours apart: R, G and B alone have the same tones in an image half red
and half cyan as in one half black and half white. Of 8 searches in Designer, 5 ended nearer to their picture with the
differences in the score than without, and none further from it (2026-12-15)."""

import math
import os
from typing import Annotated, NamedTuple, cast

import numpy as np
import numpy.typing as npt
from mcp.server.mcpserver import Image
from mcp.server.mcpserver.exceptions import ToolError
from PIL import Image as PILImage
from pydantic import Field

from .core import Box, Graph, NoneIfEmpty, Output, TileSize, _tool
from .image_reading import (
    REFERENCE_ORIENTATION,
    _alpha,
    _finite,
    _integer_scale,
    _non_finite,
    _opaque,
    _open_image,
    _reference_pixels,
)
from .measure import PixelLayout, Pixels, Values, _crop, _labelled, _node_pixels, _sheet, _tile, _to_display

_LUMA: npt.NDArray[np.float64] = np.array([0.2126, 0.7152, 0.0722])
_CLOSE, _SIMILAR = 0.02, 0.05  # an earth mover's distance under the first is close, under the second similar
ROUGH_GUIDE = 'rough guide: < %s close, < %s similar' % (_CLOSE, _SIMILAR)

# The parameters that mean one thing in compare_to_reference, sweep_param and fit_to_reference
OutputRegion = Annotated[
    NoneIfEmpty[Box],
    Field(
        description='[x0, y0, x1, y1] in pixels of the output: the part of it to look at and compare, e.g. one strip of a '
        'trim sheet against a photo of that material.'
    ),
]
ReferenceRegion = Annotated[
    NoneIfEmpty[Box],
    Field(
        description='[x0, y0, x1, y1] in pixels: the part of the reference to compare, e.g. the matching area of '
        'a photo. Compare like with like: plain, lit material against the matching region. ' + REFERENCE_ORIENTATION
    ),
]
Tones = dict[str, Values]  # an image's rows by name (_tone_rows), each as its values' quantiles (_quantiles)
QUANTILES = 257
COLOUR_ROWS = ('R', 'G', 'B', 'R-G', 'G-B', 'B-R')  # what is compared when both images are colour
# The pixels a score reads, about: 512x512. All those of a 2048 px output took 1.0 s a try, these 0.07 s, and 18 scores of
# 1024 px outputs against pictures changed by 0.00013 at most (2026-12-15)
SCORED = 2**18


def _load_reference(path: str, region: Box | None = None) -> tuple[Pixels, PixelLayout]:
    """Image file -> its pixels as _reference_pixels gives them, cut to `region` [x0, y0, x1, y1] in pixels (clamped to
    the image: _crop_box). The cut comes after the conversion, so a plain 32-bit image's range is the whole image's.
    What can't be compared is refused here, so before anything is sent to Designer (REVIEW.md SRV-236, SRV-365): an
    unreadable file, an empty region, and a part read with no opaque pixel, or with NaN or infinite ones."""
    return _reference_part(_open_image(path), region)


def _reference_part(im: PILImage.Image, region: Box | None) -> tuple[Pixels, PixelLayout]:
    """_load_reference of an image _open_image has read."""
    data, layout = _reference_pixels(im, _integer_scale(im))
    if region:
        data = _crop(data, region, 'reference_region')
    _opaque(data)  # refuses a fully transparent part
    if im.mode == 'F':  # only a float image holds NaN or infinite values, which give NaN statistics (REVIEW.md SRV-231)
        _, not_finite = _finite(data)
        if not_finite:
            raise ToolError('the reference holds %s: give a reference_region without them' % _non_finite(not_finite))
    return data, layout


def _channels(data: Pixels, layout: PixelLayout) -> dict[str, Values]:
    """An image's channels to compare: R, G, B and luma of a colour one, luma only of a grey one."""
    if layout != 'RGBA':
        return {'luma': data[:, :, 0]}
    return {**{n: data[:, :, i] for i, n in enumerate('RGB')}, 'luma': data[:, :, :3] @ _LUMA}


def _compare_channels(
    a: Pixels, a_layout: PixelLayout, b: Pixels, b_layout: PixelLayout
) -> list[tuple[str, Values, Values]]:
    """Shared channels to compare: R, G, B and luma when both are colour, else luma only."""
    of_b = _channels(b, b_layout)
    return [(n, values, of_b[n]) for n, values in _channels(a, a_layout).items() if n in of_b]


def _quantiles(x: Values) -> Values:
    """A value distribution as its values at QUANTILES even steps, from the least to the greatest."""
    return np.quantile(x, np.linspace(0, 1, QUANTILES))


def _emd(x: Values, y: Values) -> float:
    """Earth mover's distance between two value distributions: how far values must move on
    average (0..1 units) to turn one histogram into the other."""
    return _distance(_quantiles(x), _quantiles(y))


def _distance(p: Values, q: Values) -> float:
    """_emd of two value distributions, each given as its _quantiles. tone_search.py takes the same mean, over many at
    once."""
    return float(np.abs(p - q).mean())


def _thinned(data: Pixels) -> Pixels:
    """About SCORED of an image's pixels, spread evenly over it, or all of a smaller one's, as (N, 1, C). The step shares
    no factor with the width: one that does keeps to some of the columns."""
    pixels = data.reshape(-1, 1, data.shape[-1])
    step = max(1, len(pixels) // SCORED)
    while math.gcd(step, data.shape[-2]) > 1:
        step += 1
    return pixels[::step]


def _tone_rows(data: Pixels, layout: PixelLayout) -> dict[str, Values]:
    """The values whose quantiles are an image's tones, of about SCORED of its pixels: its channels (_channels), and of
    a colour one their differences."""
    rows = _channels(_thinned(data), layout)
    if layout == 'RGBA':
        rows |= {'R-G': rows['R'] - rows['G'], 'G-B': rows['G'] - rows['B'], 'B-R': rows['B'] - rows['R']}
    return rows


def _tones(data: Pixels, layout: PixelLayout) -> Tones:
    """A reference's tones for _compared_tones. They are taken once and compared with many outputs."""
    return {n: _quantiles(v) for n, v in _tone_rows(data, layout).items()}


def _compared_tones(data: Pixels, layout: PixelLayout, reference: Tones) -> tuple[Values, Values] | None:
    """An image's tones and a reference's, each as one flat vector: those of COLOUR_ROWS when both are colour, else of
    their luma. Their _distance is the tone difference, how far the one's tones are from the other's in 0..1 units: the
    mean of _emd over those rows. None when the image holds NaN or infinite pixels: NaN has no order, so as a number it
    could come out the least of several (REVIEW.md SRV-231, SRV-363)."""
    _, not_finite = _finite(data)
    if not_finite:
        return None
    rows = _tone_rows(data, layout)
    names = COLOUR_ROWS if 'R' in rows and 'R' in reference else ('luma',)
    return np.concatenate([_quantiles(rows[n]) for n in names]), np.concatenate([reference[n] for n in names])


def _tone_difference(data: Pixels, layout: PixelLayout, reference: Tones) -> float | None:
    """The tone difference of an image from a reference (_compared_tones), None when the image has none."""
    tones = _compared_tones(data, layout, reference)
    return _distance(*tones) if tones else None


def _closeness(distance: float) -> str:
    """The word for an earth mover's distance."""
    return 'close' if distance < _CLOSE else 'similar' if distance < _SIMILAR else 'different'


def _verdict(closest: float, every_one_scored: bool) -> str:
    """How close the closest of the values tried is, by its tone difference, with the guide to the words. When it is
    'different', it says that none matches: none tried, or none scored when some have no score, as whether those match
    isn't known (REVIEW.md SRV-367)."""
    word = _closeness(closest)
    if word == 'different':
        word += ', so no value %s matches the reference' % ('tried' if every_one_scored else 'scored')
    return '%s (%s)' % (word, ROUGH_GUIDE)


def _colourfulness(tones: Values) -> float | None:
    """How colourful an image is, from its tones as _compared_tones gives them: the mean over its pixels of the largest
    of R, G and B less the smallest, 0 for a grey one. None when the tones are those of luma. At each pixel, the sizes
    of the three differences add up to twice that spread."""
    rows = tones.reshape(-1, QUANTILES)
    if len(rows) != len(COLOUR_ROWS):
        return None
    return float(np.trapezoid(np.abs(rows[3:]), dx=1 / (QUANTILES - 1)).sum()) / 2  # each a mean over the pixels


class _Reference(NamedTuple):
    """The reference that sweep_param and fit_to_reference score their tries against: its tones, the line saying what
    share of it is transparent and so left out (None when none is), and its tile. The pixels aren't kept: a large photo's
    take hundreds of MB."""

    name: str
    tones: Tones
    left_out: str | None
    tile: PILImage.Image


def _read_reference(path: str, region: Box | None, tile_size: int) -> _Reference:
    data, layout = _load_reference(path, region)
    opaque, left_out = _opaque(data)
    tile = _tile(_to_display(data, layout), tile_size, 'reference')
    if opaque is not None:
        data = data[opaque]
    return _Reference(os.path.basename(path), _tones(data, layout), left_out, tile)


def _resize(data: Pixels, size: tuple[int, int]) -> Pixels:
    """Float image (H, W, C) -> size (w, h), channel by channel (box when shrinking)."""
    shrink = size[0] < data.shape[1]
    method = PILImage.Resampling.BOX if shrink else PILImage.Resampling.BILINEAR
    return np.dstack(
        [
            np.array(PILImage.fromarray(data[:, :, c].astype(np.float32), 'F').resize(size, method))
            for c in range(data.shape[2])
        ]
    ).astype(np.float64)


def _compare_report(
    node: Pixels, node_layout: PixelLayout, ref: Pixels, ref_layout: PixelLayout, aligned: bool = False
) -> tuple[list[str], Values | None]:
    """Compare a node's pixels with a reference: value distributions always, pixel by pixel when
    aligned. Returns (text lines, absolute luma difference image or None). A node's output holding NaN or infinite
    pixels isn't compared: every figure would be NaN, and read "different" (REVIEW.md SRV-366)."""
    lines: list[str] = []
    mask_n: npt.NDArray[np.bool_] | None = None
    mask_r, left_out = _opaque(ref)
    if left_out:
        lines.append(left_out)
    _, not_finite = _finite(node)
    if not_finite:
        lines.append(
            "no comparison: the node's output holds %s, which the histogram leaves out. Give a region without them"
            % _non_finite(not_finite)
        )
        return lines, None
    diff: Values | None = None
    if aligned:
        h, w = node.shape[:2]
        if abs(ref.shape[1] / ref.shape[0] - w / h) > 0.01 * w / h:
            lines.append(
                'WARNING: aspect ratios differ (%dx%d vs %dx%d); the reference is stretched'
                % (w, h, ref.shape[1], ref.shape[0])
            )
        if ref.shape[:2] != (h, w):
            ref = _resize(ref, (w, h))
            if mask_r is not None:  # ref has alpha, and resizing keeps it
                mask_r = cast(Values, _alpha(ref)) >= 0.5
        mask_n = mask_r
    chans = _compare_channels(node, node_layout, ref, ref_layout)
    lines.append(
        '%-5s %-36s %-36s %s' % ('', 'node: mean std (p5 p50 p95)', 'reference: mean std (p5 p50 p95)', 'difference')
    )
    fixes: list[str] = []
    for name, a, b in chans:
        a = a[mask_n] if mask_n is not None else a.ravel()
        b = b[mask_r] if mask_r is not None else b.ravel()
        pa, pb = np.percentile(a, [5, 50, 95]), np.percentile(b, [5, 50, 95])
        sa, sb = float(a.std()), float(b.std())
        lines.append(
            '%-5s %.3f %.3f (%.3f %.3f %.3f)%s %.3f %.3f (%.3f %.3f %.3f)%s mean %+.3f  contrast x%.2f  EMD %.3f'
            % (
                name,
                a.mean(),
                sa,
                *pa,
                ' ' * 7,
                b.mean(),
                sb,
                *pb,
                ' ' * 7,
                b.mean() - a.mean(),
                sb / sa if sa > 1e-9 else float('inf'),
                _emd(a, b),
            )
        )
        if sa > 1e-9:
            gain = sb / sa
            fixes.append('%s: x*%.3f %+.3f' % (name, gain, b.mean() - a.mean() * gain))
    emd = _emd(
        chans[-1][1][mask_n] if mask_n is not None else chans[-1][1].ravel(),
        chans[-1][2][mask_r] if mask_r is not None else chans[-1][2].ravel(),
    )
    lines.append('luma distributions: %s (EMD %.3f; %s)' % (_closeness(emd), emd, ROUGH_GUIDE))
    if fixes:
        lines.append('to match mean and contrast (levels/linear map): ' + ', '.join(fixes))
    if aligned:
        lines.append('pixel by pixel (reference resized to %dx%d):' % (node.shape[1], node.shape[0]))
        for name, a, b in chans:
            d = np.abs(a - b)
            if mask_n is not None:
                d = d[mask_n]
            lines.append(
                '  %-5s mean abs diff %.4f  RMSE %.4f  max %.4f' % (name, d.mean(), np.sqrt((d**2).mean()), d.max())
            )
        diff = np.abs(chans[-1][1] - chans[-1][2])
        if mask_n is not None:
            diff = np.where(mask_n, diff, 0.0)
    return lines, diff


def _histogram_tile(node_luma: Values, ref_luma: Values, width: int, height: int, bins: int = 64) -> PILImage.Image:
    """Luma histograms: node as filled bars, reference as an orange line."""
    from PIL import ImageDraw

    hn = np.histogram(node_luma, bins=bins, range=(0, 1))[0].astype(float)
    hr = np.histogram(ref_luma, bins=bins, range=(0, 1))[0].astype(float)
    hn, hr = hn / max(hn.sum(), 1), hr / max(hr.sum(), 1)
    top: float = max(hn.max(), hr.max(), 1e-9)
    im = PILImage.new('RGB', (width, height), (24, 24, 24))
    d = ImageDraw.Draw(im)
    bw = width / bins

    def y(v: float) -> float:
        return height - 1 - v / top * (height - 20)

    for i, v in enumerate(hn):
        d.rectangle([i * bw, y(v), (i + 1) * bw - 1, height - 1], fill=(90, 150, 220))
    d.line([((i + 0.5) * bw, y(v)) for i, v in enumerate(hr)], fill=(255, 150, 40), width=2)
    d.text((4, 3), 'node', fill=(90, 150, 220))
    d.text((40, 3), 'reference', fill=(255, 150, 40))
    return im


@_tool(read_only=False, destructive=False, idempotent=True, open_world=False)
def compare_to_reference(
    node_id: Annotated[str, Field(description='The node whose output is compared.')],
    reference_path: Annotated[str, Field(description='The reference image file.')],
    graph: Graph = None,
    output: Output = None,
    region: OutputRegion = None,
    reference_region: ReferenceRegion = None,
    aligned: Annotated[
        bool,
        Field(
            description='True also compares pixel by pixel (reference resized to the node; for references made for the '
            'same layout, e.g. an earlier render) and adds a difference image.'
        ),
    ] = False,
    tile_size: TileSize = 256,
) -> list[str | Image]:
    """Compare a node's output with a reference image file, with numbers. Always compares value
    distributions (works for a photo that isn't pixel-aligned with the material): per channel
    mean, std, percentiles, the mean shift, the contrast ratio and the earth mover's distance
    (EMD: how far values must move on average, 0..1), plus a linear map (x*gain + bias) that
    would match mean and contrast. That map is a starting point for levels, not a target. A whole product shot is
    dominated by its background, and lit renders or photos include shading, so their contrast is higher than a
    baseColor's. R, G, B are compared when both are colour, luma always.
    Transparent reference pixels (alpha < 0.5) are ignored, and a reference holding NaN or infinite pixels (a float
    image's) is refused. A node's output holding them is shown, not compared: give a region without them.
    Returns the numbers and an image: node | reference | luma histograms | difference.
    The call may add a temporary output node and delete it, within one undo step."""
    ref, ref_layout = _load_reference(reference_path, reference_region)  # first: a refused one costs Designer nothing
    data, layout, meta = _node_pixels(node_id, graph, output, 'compare_to_reference')
    if region:
        data = _crop(data, region, 'region')
    lines, diff = _compare_report(data, layout, ref, ref_layout, aligned)
    lines.insert(
        0,
        '%s (%dx%d %s) vs %s (%dx%d)'
        % (
            meta['node'],
            data.shape[1],
            data.shape[0],
            meta['format'],
            os.path.basename(reference_path),
            ref.shape[1],
            ref.shape[0],
        ),
    )
    if meta['note']:
        lines.insert(1, meta['note'])
    tiles: list[PILImage.Image] = []
    for im, label in ((_to_display(data, layout), 'node'), (_to_display(ref, ref_layout), 'reference')):
        tiles.append(_tile(im, tile_size, label))
    chans = _compare_channels(data, layout, ref, ref_layout)
    opaque, _ = _opaque(ref)
    ref_luma = chans[-1][2] if opaque is None else chans[-1][2][opaque]
    tiles.append(
        _labelled(
            _histogram_tile(
                chans[-1][1].ravel(), ref_luma.ravel(), tile_size, max(max(t.height for t in tiles) - 18, 96)
            ),
            'luma histograms',
        )
    )
    if diff is not None:
        peak = max(float(diff.max()), 1e-9)
        im = _to_display((diff / peak)[:, :, None], 'L')
        tiles.append(_tile(im, tile_size, 'difference (white = %.3f)' % peak))
    return ['\n'.join(lines), _sheet(tiles)]
