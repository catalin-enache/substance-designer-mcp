"""preview_maps' compare_to: the maps of two folders compared, one pair at a time. _compared_maps gives the tool's
result: a line per map from _compared_map, under a first line counting the maps that match, then a sheet of their
difference tiles (_difference_tile). _read_map reads a map with image_reading.py's reader and says the precision it was
read at."""

from typing import NamedTuple

import numpy as np
from mcp.server.mcpserver import Image
from PIL import Image as PILImage

from .core import Box
from .image_reading import _integer_scale, _open_image, _reference_pixels
from .measure import (
    PixelLayout,
    Pixels,
    Values,
    _crop,
    _figure,
    _fitted,
    _labelled,
    _over,
    _sheet,
    _to_display,
)

# a map's kind, by the layout of its pixels
_KIND: dict[PixelLayout, str] = {'L': 'grey', 'RGBA': 'colour'}


def _read_map(path: str) -> tuple[Pixels, PixelLayout, str]:
    """A PNG map's pixels and layout, as _reference_pixels gives them, and what it was read as: '8-bit grey',
    '16-bit colour read at 8 bits'... Pillow reads a 16-bit grey PNG at 16 bits and a 16-bit colour one at 8 bits only
    (test_pil_facts.py), so a figure of the colour one is no finer than an 8-bit step."""
    im = _open_image(path)
    scale = _integer_scale(im)
    data, layout = _reference_pixels(im, scale)
    with open(path, 'rb') as f:
        # a PNG's bit depth is its 25th byte: after the signature, the IHDR chunk's length and type, the width and
        # height
        sixteen = f.read(25)[24:] == b'\x10'
    cut = sixteen and scale is None  # Pillow kept 8 bits of each 16
    return data, layout, '%d-bit %s%s' % (16 if sixteen else 8, _KIND[layout], ' read at 8 bits' if cut else '')


class _MapDifference(NamedTuple):
    """One map of preview_maps' comparison: its line, whether it matches within the tolerance, and the difference of
    each pixel, the largest over its channels as (H, W) values 0..1, or None for a map not compared."""

    line: str
    matches: bool = False
    difference: Values | None = None


def _compared_map(
    stem: str, mine: str | None, theirs: str | None, crop: Box | None, tolerance: float
) -> _MapDifference:
    """map_dir's file `mine` against compare_to's file `theirs`, both of map `stem`; either is None where its folder
    has no such map. Both are read whole, checked for their sizes and their kinds, grey or colour, then cut to `crop`.
    A map passes when no pixel differs by more than `tolerance`, so a difference equal to it passes. A map not compared
    fails: one missing from a folder, maps of different sizes, a grey map against a colour one."""
    if mine is None or theirs is None:
        return _MapDifference('FAIL  %s: not in %s' % (stem, 'map_dir' if mine is None else 'compare_to'))
    a, a_layout, a_read = _read_map(mine)
    b, b_layout, b_read = _read_map(theirs)
    read = '%s in both' % a_read if a_read == b_read else '%s in map_dir, %s in compare_to' % (a_read, b_read)
    if a.shape[:2] != b.shape[:2]:
        sizes = (a.shape[1], a.shape[0], b.shape[1], b.shape[0])
        return _MapDifference(
            'FAIL  %s: not compared, sizes differ: %dx%d in map_dir, %dx%d in compare_to' % (stem, *sizes)
        )
    if a_layout != b_layout:
        return _MapDifference(
            'FAIL  %s: not compared, %s against %s: %s' % (stem, _KIND[a_layout], _KIND[b_layout], read)
        )
    if crop:
        a, b = _crop(a, crop, 'crop for %s' % stem), _crop(b, crop, 'crop for %s' % stem)
    channels = min(a.shape[2], b.shape[2])  # a grey map with alpha against one without: the grey alone
    each = a[:, :, :channels] - b[:, :, :channels]
    np.abs(each, out=each)
    difference = each.max(axis=2)
    differ, over = np.count_nonzero(difference), _over(difference, tolerance)
    if not differ:
        return _MapDifference('PASS  %s: identical; %s' % (stem, read), True, difference)
    peak, mean = float(difference.max()), float(difference.mean())
    return _MapDifference(
        '%s  %s: max %d/65535 (%s 8-bit steps), mean %s/65535 (%s 8-bit steps); %d px differ (%.2f%%), '
        '%d over the tolerance (%.2f%%); %s'
        % (
            'FAIL' if over else 'PASS',
            stem,
            round(peak * 65535),
            _figure(peak * 255),
            _figure(mean * 65535),
            _figure(mean * 255),
            differ,
            100 * differ / difference.size,
            over,
            100 * over / difference.size,
            read,
        ),
        not over,
        difference,
    )


def _max_pooled(values: Values, side: int) -> Values:
    """`values` (H, W) shrunk to `side` pixels on its longest side, each pixel the largest of its block, so that a lone
    differing pixel of a large map stays on its tile; as it is when no larger. The blocks differ by a pixel at most."""
    scale = side / max(values.shape)
    if scale >= 1:
        return values
    rows, cols = (np.linspace(0, n, max(1, round(n * scale)), endpoint=False).astype(int) for n in values.shape)
    return np.maximum.reduceat(np.maximum.reduceat(values, rows, axis=0), cols, axis=1)


def _difference_tile(stem: str, difference: Values, tile_size: int) -> PILImage.Image:
    """A map's difference as a tile of preview_maps' sheet, `tile_size` pixels on its longest side: white at its largest
    difference, black where none, labelled with the map's stem and that difference, or 'identical'. A map larger than
    the tile is shrunk by the largest difference in each block (_max_pooled), so isolated differing pixels stay
    visible. A smaller one is enlarged pixel by pixel, each a block, with no blur."""
    pooled = _max_pooled(difference, tile_size)
    peak = float(pooled.max())  # the map's largest difference: each block keeps its own
    shown = _to_display((pooled / max(peak, 1e-9))[:, :, None], 'L')
    im = _fitted(shown, tile_size, PILImage.Resampling.NEAREST)  # enlarged, each pixel a block (REVIEW.md SRV-358)
    return _labelled(im, '%s: max %d/65535' % (stem, round(peak * 65535)) if peak else '%s: identical' % stem, stem)


def _compared_maps(
    stems: list[str], mine: dict[str, str], theirs: dict[str, str], crop: Box | None, tolerance: float, tile_size: int
) -> list[str | Image]:
    """preview_maps' comparison of the maps `stems`, map_dir's `mine` against compare_to's `theirs` (stem -> file):
    the text, its first line counting the maps that match within the tolerance and naming the others, then the sheet of
    the compared maps' difference tiles, if any."""
    lines: list[str] = []
    failed: list[str] = []
    tiles: list[PILImage.Image] = []
    for stem in stems:
        compared = _compared_map(stem, mine.get(stem), theirs.get(stem), crop, tolerance)  # one pair read at a time
        lines.append(compared.line)
        if not compared.matches:
            failed.append(stem)
        if compared.difference is not None:
            tiles.append(_difference_tile(stem, compared.difference, tile_size))
    head = '%d of %d maps match within the tolerance %s (%.1f/65535, %s 8-bit steps)' % (
        len(stems) - len(failed),
        len(stems),
        _figure(tolerance, 6),  # as '%g' wrote it, but plain (REVIEW.md SRV-359)
        tolerance * 65535,
        _figure(tolerance * 255),
    )
    text = '\n'.join([head + ('; not matching: ' + ', '.join(failed) if failed else ''), *lines])
    return [text, _sheet(tiles)] if tiles else [text]
