"""sweep_param: several values of one parameter, side by side, each scored against a reference image if one is given.
The reference is read as compare_to_reference reads it. The score is compare.py's _tone_difference: the mean over R, G,
B and their differences when both images are colour, where compare_to_reference's verdict is the luma's alone.

fit_to_reference reads its tries' outputs and its jobs' errors as sweep_param does (_tries_in, _output_of,
_error_in)."""

import json
import os
import re
import shutil
import tempfile
from typing import Annotated

from mcp.server.mcpserver import Image
from mcp.server.mcpserver.exceptions import ToolError
from PIL import Image as PILImage
from pydantic import Field

from project_constants import Json

from .compare import OutputRegion, ReferenceRegion, _read_reference, _tone_difference, _verdict
from .core import AnyJson, Box, Graph, TileSize, ViewOutput, _bridge, _helpers_call, _output_note_in, _tool, _with_undo
from .image_reading import _finite, _non_finite
from .measure import PixelLayout, Pixels, _channel_names, _crop, _decode_pixels, _Layout, _sheet, _tile, _to_display


class _SweepTile(_Layout):
    """The helpers' SWEEP= line, one per try: the layout, the try's index (its file is <index>.raw) and its values as
    the parameters hold them, one per parameter. sweep_param has one, and only prints it. They are in the helpers'
    fmt() form: a vector's or colour's components read back as a list, and a Gradient Map's keys or a Curve's points as
    nested lists."""

    index: int
    values: list[Json]


def _tries_in(text: str) -> list[_SweepTile]:
    """The tries whose output a job dumped, from its SWEEP= lines in `text`."""
    return [json.loads(line) for line in re.findall(r'SWEEP=(\{.*\})', text)]


def _output_of(meta: _SweepTile, folder: str, region: Box | None) -> tuple[Pixels, PixelLayout, str]:
    """The output a job dumped in `folder` for one try, as _decode_pixels gives it, cut to `region` as
    compare_to_reference cuts it, and its size: '512x512', or '256x512 of 512x512' with a region. A region outside the
    output is refused."""
    with open(os.path.join(folder, '%d.raw' % meta['index']), 'rb') as f:
        data, layout = _decode_pixels(f.read(), meta)
    size = '%dx%d' % (meta['width'], meta['height'])
    if region:
        data = _crop(data, region, 'region')
        size = '%dx%d of %s' % (data.shape[1], data.shape[0], size)
    return data, layout, size


def _set_any(text: str) -> bool:
    """Whether a job may have set a parameter: the helpers print TRYING before they set the first. A job refused before
    that has none to put back, and prints no line on one (REVIEW.md SRV-385)."""
    return 'TRYING' in text.splitlines()


def _error_in(text: str) -> str | None:
    """The last line of the error a job ended with, None when it ended without one."""
    if '--- ERROR ---' not in text:
        return None
    error = text.split('--- ERROR ---', 1)[1].strip().splitlines()
    return error[-1] if error else 'error'


def _channel_summary(data: Pixels, layout: PixelLayout) -> str:
    names = _channel_names(data, layout)
    return '  '.join(
        '%s %.3f..%.3f (mean %.3f)'
        % (
            n,
            data[:, :, i].min(),
            data[:, :, i].max(),
            data[:, :, i].mean(),
        )
        for i, n in enumerate(names)
    )


def _closest_line(param: str, reference_name: str, scored: list[tuple[float, Json]], asked: int) -> str:
    """The line naming the value closest to the reference, of the (tone difference, value) pairs of the values that have
    a score, and how close it is (_verdict). Fewer pairs than the `asked` values mean that some have no score: an output
    holding NaN, or a sweep stopped partway. Values are compared by the difference their own lines print:
    - every value with the least one is named;
    - none is when all of two or more have it. Their tones may still differ, as those of a value darker than the
      reference and of one as much lighter do, so the line speaks of the difference alone."""
    start = 'closest to %s: ' % reference_name
    if not scored:
        return start + 'none, as every output computed holds NaN or infinite pixels'
    closest = min(difference for difference, _ in scored)
    least = '%.3f' % closest
    named = ['%s = %r' % (param, value) for difference, value in scored if '%.3f' % difference == least]
    if len(named) == len(scored) > 1:
        found = "none, as %s doesn't change the tone difference, %s for each of the %d values scored" % (
            param,
            least,
            len(scored),
        )
    else:
        found = '%s, tone difference %s%s' % (' and '.join(named), least, ' each' if len(named) > 1 else '')
    return '%s%s: %s' % (start, found, _verdict(closest, len(scored) == asked))


@_tool(read_only=False, destructive=False, idempotent=True, open_world=False)
def sweep_param(
    node_id: Annotated[str, Field(description='The node whose parameter is swept.')],
    param: Annotated[str, Field(description="The parameter's id.")],
    values: Annotated[list[AnyJson], Field(description='The values to try.')],
    graph: Graph = None,
    view_node: Annotated[
        str | None,
        Field(
            description='The node to look at (default: the swept node), e.g. the final output while sweeping an early '
            'node.'
        ),
    ] = None,
    output: ViewOutput = None,
    region: OutputRegion = None,
    tile_size: TileSize = 256,
    reference_path: Annotated[
        str | None, Field(description='A reference image file: each value is scored against it.')
    ] = None,
    reference_region: ReferenceRegion = None,
) -> list[str | Image]:
    """Try several values of one parameter and see them side by side: returns a labelled image
    strip plus per-value channel ranges, then restores the original value. A value too long for its
    tile's label, such as keys, is labelled by its place in values (#1, #2...). node_id='graph' with
    param=<input id> sweeps a graph input (then view_node is required). Values are converted as in apply_edits' set op, but a $ parameter is made Absolute for the sweep
    even where a set op refuses it or leaves it inherited (an overridable graph's $outputsize, the
    graph's $randomseed), so its values are absolute ones. The parameter ends where it started,
    inheritance included, but the sweep is an undo step and marks the package as modified. A function put on the
    graph's own parameter since the last save is replaced, unseen. If the sweep fails after it
    set a value, Designer's Undo takes that step back while it is the newest, and the error says so.
    With reference_path, the strip starts with the reference, read as compare_to_reference reads it, each value's line
    ends with its tone difference, and a last line names the closest value and how close it is. Several are named when
    their differences print the same, and none when those of all the values do. The tone difference is how far the
    output's values must move on average (0..1) to be spread as the reference's: over R, G, B and their differences when
    both are colour, else luma. It sees tones and colours only, not the size, shape or layout of features. A lit photo's
    highlights and shadows keep a flat base colour from matching it closely. An output holding NaN or infinite pixels
    gets no score."""
    if not values:
        raise ToolError('values: give at least one value to try')  # REVIEW.md SRV-30
    if reference_region and not reference_path:
        raise ToolError('reference_region needs reference_path, the image it is a part of')
    # before anything is sent to Designer, so that a refused reference costs it nothing (REVIEW.md SRV-236)
    reference = _read_reference(reference_path, reference_region, tile_size) if reference_path else None
    tmp_dir = tempfile.mkdtemp(prefix='sd_sweep_')
    try:
        text = _bridge(
            _with_undo(
                _helpers_call(
                    'sweep_param(%r, %r, %r, %r, %r, %r, %r)'
                    % (graph, node_id, param, values, tmp_dir, view_node, output)
                ),
                'Claude: sweep ' + param,
                edit=False,  # its step, the values set and the first put back, changes nothing (core.py, SessionStep)
            ),
            '<sweep_param>',
            600,
        )
        metas = _tries_in(text)
        # the helper prints 'restored <node>.<param> to ...' once the value is back; a line of its own: an output's
        # name in the note can hold the word too (REVIEW.md SRV-61)
        restored = re.search(r'^restored .*$', text, re.M)
        back = restored.group(0) if restored else 'original NOT restored!'
        if not metas:
            why = text.strip().splitlines()[-1] if text.strip() else 'sweep produced nothing'
            raise ToolError('%s\n%s' % (why, back) if _set_any(text) else why)
        tiles: list[PILImage.Image] = []
        lines = ['%s.%s sweep (%s):' % (node_id, param, back)]
        note = _output_note_in(text)
        if note:
            lines.append(note)
        lines += re.findall(r'^WARNING: .*$', text, re.M)  # the helpers', on the values given (_warn_above_1)
        scored: list[tuple[float, Json]] = []
        if reference:
            tiles.append(reference.tile)
            if reference.left_out:
                lines.append(reference.left_out)
        for meta in metas:
            try:
                data, layout, size = _output_of(meta, tmp_dir, region)
            except ToolError as e:  # such as a region outside the output, whose size is known only now
                raise ToolError('%s\n%s' % (e, back)) from e
            [value] = meta['values']
            line = '%s = %r (%s): %s' % (param, value, size, _channel_summary(data, layout))
            if reference:
                difference = _tone_difference(data, layout, reference.tones)
                if difference is None:
                    line += '; no tone difference: ' + _non_finite(_finite(data)[1])
                else:
                    line += '; tone difference %.3f' % difference
                    scored.append((difference, value))
            lines.append(line)
            # a value too long for its label, such as keys, is labelled by its place in values, first so that a narrow
            # tile keeps it: cut, every tile would show its first key (REVIEW.md SRV-222, SRV-223)
            label, short = '%s = %s' % (param, value), '#%d %s' % (meta['index'] + 1, param)
            tiles.append(_tile(_to_display(data, layout), tile_size, label, short))
        error = _error_in(text)
        if error:
            lines.append('Sweep stopped after %d of %d value(s): %s' % (len(metas), len(values), error))
        if reference:
            lines.append(_closest_line(param, reference.name, scored, len(values)))
        if not restored:
            lines.append('WARNING: the original value may not have been restored:\n' + text[-1500:])
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    return ['\n'.join(lines), _sheet(tiles)]
