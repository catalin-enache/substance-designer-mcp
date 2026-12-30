"""Measuring pixels: node_stats, check_tiling, and the pixel decoding and tiles the tools that measure or compare share.
sweep_param is sweep.py's, and reading image files image_reading.py's."""

import functools
import io
import json
import os
import re
import shutil
import tempfile
from collections.abc import Callable, Iterable, Iterator
from typing import Annotated, Literal, TypedDict

import numpy as np
import numpy.typing as npt
from mcp.server.mcpserver import Image
from mcp.server.mcpserver.exceptions import ToolError
from PIL import Image as PILImage
from pydantic import Field

from function_compiler import joined_with, with_article

from .core import (
    Box,
    Graph,
    NoneIfEmpty,
    Output,
    Pixel,
    _bridge,
    _helpers_call,
    _output_note_in,
    _tool,
    _with_undo,
)
from .function_steps import _computed_steps

# decoded pixels: (H, W, C) floats
Pixels = npt.NDArray[np.float64]
Values = npt.NDArray[np.float64]  # one channel of them, (H, W) or flattened
# what decoded pixels hold: colour ('RGBA', 3 or 4 channels) or grey ('L', 1 channel, or 2 with alpha)
PixelLayout = Literal['RGBA', 'L']
PixelDtype = np.uint8 | np.uint16 | np.float16 | np.float32  # one channel of a raw pixel
# its type, by Designer's pixel format (_PIXEL_TYPES)
PixelType = type[PixelDtype]

_PIXEL_TYPES: dict[str, tuple[PixelType, float]] = {
    '8': (np.uint8, 255.0),
    '16': (np.uint16, 65535.0),
    '16F': (np.float16, 1.0),
    '32F': (np.float32, 1.0),
}


# Designer's SBSPixelFormat names: channel prefix -> (channel count, order to put them in RGB(A)/L(A)).
# Longest prefixes first: LUMALPHA before LUM, RGBA before RGB. Outputs seen so far are RGBA* or LUM* (GUIDE.md, Pixel
# buffers): the other layouts (RGB*, BGR8, BGRA8, LUMALPHA*) are decoded untested against Designer.
_PIXEL_LAYOUTS: list[tuple[str, int, list[int]]] = [
    ('LUMALPHA', 2, [0, 1]),
    ('LUM', 1, [0]),
    ('RGBA', 4, [0, 1, 2, 3]),
    ('BGRA', 4, [2, 1, 0, 3]),
    ('RGB', 3, [0, 1, 2]),
    ('BGR', 3, [2, 1, 0]),
]


type _Number = bool | int | float


class _Layout(TypedDict):
    """A raw pixel buffer's layout, as the helpers give it (describe.py, _write_pixels) and print it in JSON: its size in
    pixels, bytes per row and per pixel, and Designer's pixel format (e.g. RGBA16)."""

    width: int
    height: int
    pitch: int
    bpp: int
    format: str


class _NodeValue(TypedDict):
    """dump_node_pixels' VALUE= line: an output giving one value instead of an image, as a Value Processor's does. The
    node read, as _NodePixels has it, the value's type (float, int3...) and the value, a list for a vector."""

    node: str
    type: str
    value: _Number | list[_Number]


class _NodePixels(_Layout):
    """dump_node_pixels' PIXELS= line: the layout and the node read ('<id> <kind>.<output>'). _decoded adds the
    note: the helpers' line saying which output was taken (_output_note_in), or None without one."""

    node: str
    note: str | None


def _decode_pixels(raw: bytes, meta: _Layout) -> tuple[Pixels, PixelLayout]:
    """Raw Designer pixel buffer -> (float array (H, W, C), values normalised to 0..1 for ints;
    'RGBA' for colour (3 or 4 channels, B and R swapped back for BGR formats) or 'L' for
    grayscale (1 channel, or 2 with alpha))."""
    fmt_name = meta['format']  # e.g. RGBA16, LUM8, RGBA32F, BGR8, LUMALPHA16F
    prefix, channels, order = next((l for l in _PIXEL_LAYOUTS if fmt_name.startswith(l[0])), ('', 0, None))
    depth = fmt_name[len(prefix) :]
    if not prefix or depth not in _PIXEL_TYPES:
        raise ToolError('unsupported pixel format %s' % fmt_name)
    dtype, scale = _PIXEL_TYPES[depth]
    rows = np.frombuffer(raw, dtype=np.uint8).reshape(meta['height'], meta['pitch'])
    rows = rows[:, : meta['width'] * meta['bpp']].copy()
    data = rows.view(dtype).reshape(meta['height'], meta['width'], channels)[:, :, order].astype(np.float64)
    return data / scale, ('RGBA' if channels >= 3 else 'L')


def _channel_names(data: Pixels, layout: PixelLayout) -> str:
    """Channel letters of decoded pixels: 'RGBA', 'RGB', 'LA' or 'L'."""
    return ('RGBA', 'RGB')[data.shape[2] == 3] if layout == 'RGBA' else 'LA'[: data.shape[2]]


def _crop_box(region: Box, w: int, h: int, what: str) -> Box:
    """(x0, y0, x1, y1) for region [x0, y0, x1, y1] in pixels, clamped to a w x h image. An empty
    or inverted region is an error (numpy would silently wrap negative coordinates)."""
    x0, y0, x1, y1 = region
    x0, x1 = max(0, min(x0, w)), max(0, min(x1, w))
    y0, y1 = max(0, min(y0, h)), max(0, min(y1, h))
    if x1 <= x0 or y1 <= y0:
        raise ToolError('%s %s is empty for the %dx%d image' % (what, list(region), w, h))
    return x0, y0, x1, y1


def _crop(data: Pixels, region: Box, what: str) -> Pixels:
    """data[y0:y1, x0:x1] for region [x0, y0, x1, y1], clamped to the image (see _crop_box)."""
    x0, y0, x1, y1 = _crop_box(region, data.shape[1], data.shape[0], what)
    return data[y0:y1, x0:x1]


def _node_output(node_id: str, graph: str | None, output: str | None, tool: str, values: bool) -> tuple[str, bytes]:
    """A node's output computed in Designer: what dump_node_pixels printed, and the raw pixels, none for a value. An
    output giving a value is refused unless `values`."""
    tmp_dir = tempfile.mkdtemp(prefix='sd_px_')
    raw_path = os.path.join(tmp_dir, 'pixels.raw')
    try:
        text = _bridge(
            _with_undo(
                _helpers_call('dump_node_pixels(%r, %r, %r, %r, %r)' % (node_id, raw_path, graph, output, values)),
                'Claude: ' + tool.replace('_', ' '),
                edit=False,  # its step, a temporary node added and removed, changes nothing (core.py, SessionStep)
            ),
            '<%s>' % tool,
            300,
        )
        if not os.path.exists(raw_path):
            return text, b''
        with open(raw_path, 'rb') as f:
            return text, f.read()
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def _decoded(text: str, raw: bytes) -> tuple[Pixels, PixelLayout, _NodePixels]:
    """What _node_output gave for an image: (pixels 0..1 as (H, W, C) floats, 'RGBA' or 'L', meta); see
    _decode_pixels."""
    found = re.search(r'PIXELS=(\{.*\})', text)
    if not found or not raw:
        raise ToolError(text.strip().splitlines()[-1] if text.strip() else 'no pixel data')
    meta: _NodePixels = json.loads(found.group(1))
    meta['note'] = _output_note_in(text)
    data, layout = _decode_pixels(raw, meta)
    return data, layout, meta


def _node_pixels(
    node_id: str, graph: str | None, output: str | None, tool: str
) -> tuple[Pixels, PixelLayout, _NodePixels]:
    """A node's image computed in Designer, as _decoded gives it. An output giving a value is refused."""
    return _decoded(*_node_output(node_id, graph, output, tool, values=False))


def _every_digit(value: float) -> str:
    """The shortest text that reads back as the same 32-bit float, so that two of them print alike only when equal:
    0.5, 0.49999997, 16777216.0, 1e-07, inf, nan. A 32-bit float tells apart every value of each pixel format, the
    0..1 values of the integer ones included. The digits are the 32-bit float's, from numpy: as a float64, 0.1 would
    print 0.10000000149011612. The notation is Python's, plain from 0.0001 to below 1e16. numpy 2.5 writes 1234567 as
    1.234567e+06. float_text (function_text.py), for a function's numbers, drops the sign of -0.0 and takes no nan."""
    return repr(float(str(np.float32(value))))


def _value_lines(text: str) -> list[str] | None:
    """node_stats' result for an output giving a value, from what dump_node_pixels printed; None for an image."""
    found = re.search(r'^VALUE=(\{.*\})$', text, re.M)
    if not found:
        return None
    held: _NodeValue = json.loads(found.group(1))
    value = held['value']
    parts = [
        _every_digit(v) if isinstance(v, float) else str(v).lower()  # a bool as an expression writes it: true
        for v in (value if isinstance(value, list) else [value])
    ]
    first = '%s: one value, %s' % (held['node'], with_article(held['type']))
    if held['type'] == 'string':  # a Value Processor's whose function gives one (REVIEW.md HLP-487)
        first += ', for which Designer holds 0'
    return [first, *filter(None, [_output_note_in(text)]), 'value: %s' % ', '.join(parts)]


def _over(differences: Values, tolerance: float) -> int:
    """How many of the differences are over `tolerance`. One equal to it isn't, nor one equal to it as the lines print
    it, to six digits: 1/65535 is above the 0.000015259 printed for it (REVIEW.md SRV-481). The margin, a hundred
    thousandth of the tolerance, is twice the most that this rounding takes off. It covers the floats' own rounding too:
    132/255 - 130/255 is above 2/255 by about 1e-16 (REVIEW.md SRV-352). At 0 there is none, as equal values differ by
    exactly 0 (REVIEW.md SRV-468)."""
    return int(np.count_nonzero(differences > tolerance * (1 + 1e-5)))


def _figure(value: float, digits: int = 3) -> str:
    """`value` to `digits` significant digits, never in scientific notation: a mean of a few pixels' noise reads
    0.000000678, and one of a whole map's change 22900."""
    return np.format_float_positional(value, precision=digits, unique=False, fractional=False, trim='-')


def _diff_lines(a: Pixels, a_names: str, b: Pixels, b_names: str, box: Box, tolerance: float) -> list[str]:
    """One line per channel both images have, by name (_channel_names), in a's order. Each line gives the largest
    absolute difference and where it is, the mean, and how many pixels differ by more than `tolerance`. a and b are
    whole images of one size, and box (x0, y0, x1, y1) the part compared. The location is in the whole image's pixels,
    on a tie the first pixel in row order. The difference and the mean read 0 only when nothing differs (_figure;
    REVIEW.md SRV-467)."""
    x0, y0, x1, y1 = box
    lines = []
    for name in (n for n in a_names if n in b_names):
        d = a[y0:y1, x0:x1, a_names.index(name)] - b[y0:y1, x0:x1, b_names.index(name)]
        np.abs(d, out=d)
        y, x = np.unravel_index(np.argmax(d), d.shape)
        over = _over(d, tolerance)
        lines.append(
            '%s diff: max %s at (%d,%d)  mean %s  over %s: %d px (%.2f%%)'
            % (
                name,
                _figure(d[y, x], 6),
                x + x0,
                y + y0,
                _figure(d.mean(), 6),
                _figure(tolerance, 6),
                over,
                100 * over / d.size,
            )
        )
    return lines


type _Channel = tuple[str, Values, Callable[[float], str]]  # its name, its values (H, W), and how one is written


def _figures(
    channels: Iterable[_Channel], size: tuple[int, int], box: Box, points: list[Pixel]
) -> tuple[list[str], list[str]]:
    """node_stats' lines on images of one `size`: one per channel, its values over `box`, then one per point, the
    channels' values there. The channels are taken one at a time, so a generator need not hold every image at once."""
    w, h = size
    x0, y0, x1, y1 = box
    lines: list[str] = []
    sampled: list[list[str]] = [[] for _ in points]
    for name, values, written in channels:
        a = values[y0:y1, x0:x1]
        low, high = written(a.min()), written(a.max())
        lines.append('%s: min %s  max %s  mean %.4f  std %.4f' % (name, low, high, a.mean(), a.std()))
        for (x, y), said in zip(points, sampled, strict=True):
            if 0 <= x < w and 0 <= y < h:
                said.append('%s=%s' % (name, written(values[y, x])))
    outside = 'outside the %dx%d image' % (w, h)
    return lines, [
        'pixel (%d,%d): %s' % (x, y, ', '.join(said) or outside) for (x, y), said in zip(points, sampled, strict=True)
    ]


def _region_of(region: Box | None, w: int, h: int) -> tuple[Box, list[str]]:
    """The part of a `w`x`h` image that the figures are of: `region` clamped to it, or all of it. With a region, also the
    line saying so."""
    box = x0, y0, x1, y1 = _crop_box(region or (0, 0, w, h), w, h, 'region')
    return box, ['region %s (%dx%d px)' % (list(region), x1 - x0, y1 - y0)] if region else []


def _whole_number(value: float) -> str:
    """An int read through a 32-bit float, which rounds the odd ones above 16777216."""
    return ('about %d' if abs(value) >= 2**24 else '%d') % value


def _written(type_: str) -> Callable[[float], str]:
    """How a step of `type_` writes one of its numbers: true or false, a whole number, or a float's every digit."""
    if type_ == 'bool':
        return lambda value: 'true' if value else 'false'
    return _whole_number if type_.startswith('int') else _every_digit


# said of the numbers of steps that function_compiler reads apart (its docstring, Steps)
NOT_ITS_OWN = "the values of %s may not be the function's own: a `rand` in each may draw another number here"


def _steps_lines(node_id: str, graph: str | None, names: list[str], region: Box | None, points: list[Pixel]) -> str:
    """node_stats' result for the steps `names` of a Pixel Processor's function."""
    folder = tempfile.mkdtemp(prefix='sd_px_')
    try:
        steps, text = _computed_steps(node_id, graph, names, folder)
        reads: list[_Layout] = [json.loads(line) for line in re.findall(r'^STEPS=(\{.*\})$', text, re.M)]
        numbers = [
            ('%s.%s' % (step.name, 'xyzw'[i]) if len(step.parts) > 1 else step.name, step.type, part)
            for step in steps
            for i, part in enumerate(step.parts)
        ]

        @functools.lru_cache(maxsize=2)  # the numbers go from a read of several to one apart, and back
        def pixels(read: int) -> Pixels:
            with open(os.path.join(folder, '%d.raw' % read), 'rb') as f:
                return _decode_pixels(f.read(), reads[read])[0]

        def channels() -> Iterator[_Channel]:
            for label, type_, part in numbers:
                yield label, pixels(part.read)[:, :, part.channel], _written(type_)

        w, h = reads[0]['width'], reads[0]['height']
        listed = ', '.join('%s (%s)' % (s.name, s.type) for s in steps)
        lines = ['%s pixelprocessor: %dx%d, steps of its function: %s' % (node_id, w, h, listed)]
        if apart := [label for label, _, part in numbers if part.apart]:
            lines.append(NOT_ITS_OWN % joined_with(apart, 'and'))
        box, named = _region_of(region, w, h)
        figures, sampled = _figures(channels(), (w, h), box, points)
        return '\n'.join([*lines, *named, *figures, *sampled])
    finally:
        shutil.rmtree(folder, ignore_errors=True)


@_tool(read_only=False, destructive=False, idempotent=True, open_world=False)
def node_stats(
    node_id: Annotated[str, Field(description='The node whose output is measured.')],
    graph: Graph = None,
    output: Output = None,
    region: Annotated[
        NoneIfEmpty[Box],
        Field(description='[x0, y0, x1, y1] in pixels to restrict the stats, and the comparison with against.'),
    ] = None,
    points: Annotated[
        list[Pixel] | None, Field(description="[[x, y], ...] pixel values of node_id's output to sample.")
    ] = None,
    steps: Annotated[
        list[str] | None,
        Field(
            description="Names that a Pixel Processor's function binds, such as ['mask', 'uv'] for `mask = ...` and "
            '`uv = ...`: measures their values instead of the output, over region and at points. Inside a loop, add the '
            "pass, counted from 0: 't@2' is t's value as that pass ends, and 't@1,2' that of nested loops, the outer "
            "loop's pass first. Without a pass, a name bound before the loop gives its last value. Not with output or "
            'against.'
        ),
    ] = None,
    against: Annotated[
        str | None,
        Field(
            description='A node of the same graph, whose output is compared pixel by pixel. node_id itself compares two '
            'of its outputs: output and against_output.'
        ),
    ] = None,
    against_output: Annotated[
        str | None,
        Field(
            description="Which of against's outputs (default: the one tagged base colour, else the first; the result "
            'says which).'
        ),
    ] = None,
    tolerance: Annotated[
        float,
        Field(
            ge=0,
            description='With against: a pixel counts as differing where a channel differs by more than this, in 0..1 '
            'units (the default is about half an 8-bit step).',
        ),
    ] = 0.002,
) -> str:
    """Exact pixel statistics of any node's output (computed in Designer, read from the raw
    buffer, so 16-bit/float precision is kept). Per channel: min, max, mean, std.
    Values are 0..1 for integer formats. Use it to verify results numerically.
    Points, min and max print every digit a 32-bit float holds (0.5, 0.49999997), so two values print alike only when
    they are equal. Mean and std print 4 decimals.
    An output that gives one value instead of an image, such as a Value Processor's, gives its type and that value,
    every digit too. It has no pixels: region, points and against are refused there.
    With against, it also compares the output with another node's, or with another output of node_id, pixel by pixel,
    over the channels both have (in region if given). Per channel it gives the largest absolute difference and where
    it is, the mean, and how many pixels differ by more than tolerance. Two outputs of different sizes, or a grey one
    against a colour one (with alpha or not), are refused, naming both.
    With steps, it gives the values inside a Pixel Processor's function, by name, to find where it goes wrong. It reads
    them on a copy of the node, which it deletes: the function stays as it is. They are the function's own, but for:
    - the numbers that the result names: each needs a `rand`, which may draw another number here;
    - a last digit, which Designer rounds by what else it computes: two pixels a last digit apart here may be equal in
      the function, or the reverse;
    - an int of 16777216 or more, which is rounded.
    Refused: a name the function's result doesn't use, and a function made or changed by hand, which has no text to name
    its steps.
    The call may add temporary nodes and delete them, one undo step per output read, or for all the steps."""
    if steps:
        if output or against:
            given = 'output' if output else 'against'
            raise ToolError("Give steps or %s, not both: steps reads the function's own values" % given)
        return _steps_lines(node_id, graph, steps, region, points or [])
    text, raw = _node_output(node_id, graph, output, 'node_stats', values=not (region or points or against))
    if value := _value_lines(text):
        return '\n'.join(value)
    data, layout, meta = _decoded(text, raw)
    del raw  # up to 1 GB, which against's read would otherwise add to its own
    h, w, _ = data.shape
    lines = ['%s: %dx%d %s' % (meta['node'], w, h, meta['format'])]
    if meta['note']:
        lines.append(meta['note'])
    box, named = _region_of(region, w, h)
    names = _channel_names(data, layout)
    channels: Iterator[_Channel] = ((name, data[:, :, ch], _every_digit) for ch, name in enumerate(names))
    figures, sampled = _figures(channels, (w, h), box, points or [])
    lines += [*named, *figures]
    if against:
        other, other_layout, other_meta = _node_pixels(against, graph, against_output, 'node_stats')
        oh, ow, _ = other.shape
        if (ow, oh) != (w, h):
            raise ToolError(
                "can't compare outputs of different sizes: %s is %dx%d, %s is %dx%d"
                % (meta['node'], w, h, other_meta['node'], ow, oh)
            )
        if other_layout != layout:
            raise ToolError(
                '%s is %s and %s is %s: one is grey and the other colour. Compare one channel of the colour output, '
                'taken with an rgba_split node, or another output'
                % (meta['node'], meta['format'], other_meta['node'], other_meta['format'])
            )
        lines.append('against %s: %dx%d %s' % (other_meta['node'], ow, oh, other_meta['format']))
        if other_meta['note']:
            lines.append(other_meta['note'])
        lines += _diff_lines(data, names, other, _channel_names(other, other_layout), box, tolerance)
    return '\n'.join([*lines, *sampled])


def _rgb(data: Pixels, layout: PixelLayout) -> Pixels:
    """Decoded pixels -> their R, G, B as (H, W, 3): a grey image's one channel three times, alpha left out."""
    return data[:, :, :3] if layout == 'RGBA' else np.repeat(data[:, :, :1], 3, axis=2)


def _to_display(data: Pixels, layout: PixelLayout) -> PILImage.Image:
    """Decoded pixels (0..1 floats) -> 8-bit RGB PIL image for previews."""
    return PILImage.fromarray((np.clip(_rgb(data, layout), 0, 1) * 255 + 0.5).astype(np.uint8), 'RGB')


LABEL_CHARS = 48  # the most characters of a tile's label drawn


def _labelled(im: PILImage.Image, label: str, short: str | None = None) -> PILImage.Image:
    """Image with a dark caption bar on top: `label` on one line, its newlines as spaces (Pillow can't measure a
    newline), or `short` where `label` would be cut: longer than LABEL_CHARS, or wider than the image."""
    from PIL import ImageDraw

    tile = PILImage.new('RGB', (im.width, im.height + 18), (30, 30, 30))
    tile.paste(im, (0, 18))
    draw = ImageDraw.Draw(tile)
    shown = ' '.join(label.splitlines())
    if short is not None and (len(shown) > LABEL_CHARS or draw.textlength(shown) > im.width - 4):
        shown = short
    draw.text((4, 3), shown[:LABEL_CHARS], fill=(230, 230, 230))
    return tile


def _tile(im: PILImage.Image, tile_size: int, label: str, short: str | None = None) -> PILImage.Image:
    """The image as a labelled tile (_labelled), scaled down in place when its longest side is over `tile_size` px."""
    im.thumbnail((tile_size, tile_size))
    return _labelled(im, label, short)


def _fitted(im: PILImage.Image, tile_size: int, resample: PILImage.Resampling | None = None) -> PILImage.Image:
    """The image scaled, up or down, so that its longest side is `tile_size` pixels, as preview_maps shows a map;
    `resample` as Pillow's resize takes it, its own filter if None."""
    scale = tile_size / max(im.size)
    return im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), resample)


def _sheet(tiles: list[PILImage.Image], gap: int = 6) -> Image:
    """Tiles side by side on white -> MCP PNG image."""
    sheet = PILImage.new(
        'RGB', (sum(t.width for t in tiles) + gap * (len(tiles) - 1), max(t.height for t in tiles)), 'white'
    )
    x = 0
    for t in tiles:
        sheet.paste(t, (x, 0))
        x += t.width + gap
    buf = io.BytesIO()
    sheet.save(buf, format='PNG')
    return Image(data=buf.getvalue(), format='png')


FLAT = 1e-9  # a mean step this small is zero: check_tiling's steps beside the seam, or over its whole image


def _seam_report(data: Pixels, axis_name: str, seam_axis: int) -> str:
    """check_tiling's line for one axis: the wrap-around seam's step against the steps beside it, their ratio, its
    verdict and the seam's worst row or column.

    The seam step is the mean step from the last line of pixels to the first, which meet when the image is tiled. The
    ratio compares it with the mean step beside the seam, from the first line to the second and from the last but one
    to the last. Each mean runs over every row or column and every channel. The line says which case it took:
    - the steps beside the seam;
    - the mean step over the whole image, where the steps beside the seam are zero (their mean is at most FLAT);
    - a ratio of 0, where the whole image is flat along the axis or is one pixel across it;
    - no verdict, where the seam's step or the one it is compared with isn't finite: the image holds NaN or infinite
      pixels (REVIEW.md SRV-363).
    The verdict: up to 1.5 the image tiles seamlessly, up to 3 probably fine, above that the seam is visible.

    Against the mean step over the whole image alone, a seamless sine whose steepest part sat on the seam scored 1.58
    (ROADMAP item 13)."""
    a = np.moveaxis(data, seam_axis, 0)  # axis 0 = direction across the seam
    seam = np.abs(a[0] - a[-1])  # first vs last line (they meet when tiled)
    seam_mean = float(seam.mean())
    across = len(a) > 1  # one pixel across has no step, and the mean of none would warn
    # the two steps beside the seam, of equal size: the mean of their means is the mean over both
    beside = float(np.abs(a[1] - a[0]).mean() + np.abs(a[-1] - a[-2]).mean()) / 2 if across else 0.0
    horizontal = axis_name == 'horizontal'
    edges = '%s tiling (%s edges)' % (axis_name.capitalize(), 'left/right' if horizontal else 'top/bottom')
    if beside > FLAT:
        typical, against = beside, 'against the mean step beside the seam'
    else:  # only then is every step of the image read
        typical = float(np.abs(np.diff(a, axis=0)).mean()) if across else 0.0
        against = (
            'against the mean step over the whole image, as the steps beside the seam are zero'
            if typical > FLAT
            else 'as the image is flat from %s' % ('left to right' if horizontal else 'top to bottom')
        )
    # NaN fails every comparison with FLAT, and read as a flat image that tiles seamlessly
    if not np.isfinite([seam_mean, typical]).all():
        return '%s: no verdict, as the image holds NaN or infinite pixels' % edges
    ratio = seam_mean / typical if typical > FLAT else 0.0
    worst = float(seam.max())
    per_pos = seam.max(axis=-1)  # worst channel per position along the seam
    worst_at = int(np.argmax(per_pos))
    verdict = 'tiles seamlessly' if ratio <= 1.5 else 'probably fine' if ratio <= 3 else 'VISIBLE SEAM'
    return '%s: seam step %.4f vs %.4f (ratio %.2f), %s; worst %.4f at %s %d: %s' % (
        edges,
        seam_mean,
        typical,
        ratio,
        against,
        worst,
        'row' if horizontal else 'column',
        worst_at,
        verdict,
    )


@_tool(read_only=False, destructive=False, idempotent=True, open_world=False)
def check_tiling(
    node_id: Annotated[str, Field(description='The node whose output is measured.')],
    graph: Graph = None,
    output: Output = None,
    axis: Annotated[
        str, Field(description="'horizontal', 'vertical' or 'both' (trim sheets usually only need horizontal).")
    ] = 'both',
) -> str:
    """Measure whether a node's output tiles: compares the jump across the wrap-around seam
    (left/right edges for 'horizontal', top/bottom for 'vertical') with the jumps right beside it.
    Where those are zero, it compares it with the mean jump over the whole image, and the line says so.
    Ratio ~1 = seamless; above ~3 a seam is likely visible.
    The call may add a temporary output node and delete it, within one undo step."""
    if axis not in ('horizontal', 'vertical', 'both'):
        raise ToolError("axis must be 'horizontal', 'vertical' or 'both'")
    data, _, meta = _node_pixels(node_id, graph, output, 'check_tiling')
    lines = ['%s: %dx%d %s' % (meta['node'], meta['width'], meta['height'], meta['format'])]
    if meta['note']:
        lines.append(meta['note'])
    if axis in ('horizontal', 'both'):
        lines.append(_seam_report(data, 'horizontal', 1))
    if axis in ('vertical', 'both'):
        lines.append(_seam_report(data, 'vertical', 0))
    return '\n'.join(lines)
