"""Output: open_package, save_package, close_package, export_outputs, render_sbs, sbsar_info, preview_maps
(sbscooker, sbsrender)."""

import contextlib
import os
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from typing import Annotated, cast

import numpy as np
from mcp.server.mcpserver import Image
from mcp.server.mcpserver.exceptions import ToolError
from PIL import Image as PILImage
from pydantic import Field

from .core import (
    SBSCOOKER,
    SBSRENDER,
    Box,
    Graph,
    GraphOrPath,
    NoneIfEmpty,
    _bridge,
    _checked,
    _edit,
    _helpers_call,
    _local_path,
    _tool,
)
from .discovery import _graphs_in
from .image_reading import _integer_scale, _open_image
from .map_comparison import _compared_maps
from .measure import _crop_box, _fitted, _sheet
from .snapshots import _v

# a value for an exposed input (render_sbs params)
_Value = float | int | bool | list[float]

# the image formats that sbsrender writes, as its help lists them (Designer 16.1.2)
RENDER_FORMATS = (
    'surface, dds, bmp, jpg, jif, jpeg, jpe, png, tga, targa, tif, tiff, wap, wbmp, wbm, psd, psb, hdr, exr, webp'
)


def _graph_or_file(graph_or_path: str | None) -> str | None:
    """A graph's identifier or address as it is, or a .sbs file made absolute (_local_path)."""
    if graph_or_path and graph_or_path.lower().endswith('.sbs'):
        return _local_path(graph_or_path)
    return graph_or_path


@_tool(read_only=False, destructive=False, idempotent=True, open_world=False)
def open_package(path: Annotated[str, Field(description='The .sbs file.')]) -> str:
    """Open a saved package, a .sbs file, in Designer. The result lists its graphs with their addresses, which the other
    tools take. The editor keeps the graph it shows: open_graph opens one there. A file open already isn't opened twice,
    nor read again: the result says so, and whether it has unsaved changes. A package that Designer has loaded already
    because another one uses it opens as Designer holds it, its file not read again, which the result says too. An open
    is one undo step: undo_edits takes it back. A file open already makes none.
    The result also names:
    - what is missing for the package, or for one it uses: a package it uses that Designer can't find or read, or a
      linked file, such as an image, that is gone. It opens without them;
    - the graphs of other open packages with a name of its graphs, as when the file is a copy of an open package's. The
      two packages stay apart in Designer, but no call can tell apart two graphs that share their address too:
      close_package one of the two by its file.
    Refused, with nothing opened: no such file, one that isn't a .sbs, one that Designer can't read (broken, or saved by
    a newer Designer), and a package of Designer's library."""
    path = _local_path(path) or path  # a path given, a path back
    return _edit('open_package(%r)' % path, 'Claude: open package ' + path)


@_tool(read_only=False, destructive=True, idempotent=True, open_world=False)
def save_package(
    graph_or_path: GraphOrPath = None,
    save_as: Annotated[
        str | None, Field(description='New absolute .sbs path (required for packages that were never saved).')
    ] = None,
) -> str:
    """Save an open package from Designer. A package using a graph of a never-saved package is refused until
    that one is saved: Designer would open a dialog and wait for a person. So is a save_as in the folder of Designer's
    library."""
    call = 'save_package(%r, %r)' % (_graph_or_file(graph_or_path), _local_path(save_as))
    return _checked(_bridge(_helpers_call(call), timeout=120))


# not idempotent: a name two open builds share closes the one in the editor, and the same call again the other
# (REVIEW.md SRV-360)
@_tool(read_only=False, destructive=True, idempotent=False, open_world=False)
def close_package(graph_or_path: GraphOrPath = None) -> str:
    """Close an open package in Designer as it is, saved or not: its unsaved changes are dropped, with no dialog and
    no save. To keep them, save_package first. The result names each package closed, says whether unsaved changes
    were dropped, and says when the graph in the editor was closed: the editor then shows no graph. One undo step:
    undo_edits takes the close back, the package with it.
    Refused: a package of Designer's library, and a package another open package uses, saved or not: closed, it would
    stay loaded as that one's dependency, outside the user packages. Close the one using it first."""
    target = _graph_or_file(graph_or_path)
    return _edit('close_package(%r)' % target, 'Claude: close package' + (' ' + target if target else ''))


# why renders differ run to run: ROADMAP item 17
@_tool(read_only=False, destructive=True, idempotent=True, open_world=False)
def export_outputs(
    output_dir: Annotated[str, Field(description='The folder the textures are saved to.')],
    graph: Graph = None,
    outputs: Annotated[list[str] | None, Field(description='Subset of output identifiers (default: all).')] = None,
    file_format: Annotated[str, Field(description="The files' extension, which sets their format.")] = 'png',
) -> str:
    """Compute a graph inside Designer and save its output nodes' textures directly (no
    sbscooker/sbsrender), named after the output identifiers. Reflects the current, possibly
    unsaved, state of the graph; the result names the graph. It gives what Designer's 2D view shows. An
    exported height map was within a few 1/65535 steps of the cooked render (render_sbs), which a published .sbsar
    gives. In a graph whose size follows its parent, a library noise that computes a size inside it
    (fractal_sum_base_2) was another noise in the cooked render. With the graph's size fixed (set_graph_size
    with overridable=False), the two matched. Names in outputs that match no output are listed, and so are outputs that
    computed no image or hold one value instead, such as a Value Processor's. Two outputs with one identifier are refused
    (one file each). PIL reads a 16-bit grey PNG as I;16 (normalise by 65535), but a 16-bit RGBA one as 8-bit."""
    return _checked(
        _bridge(
            _helpers_call('export_outputs(%r, %r, %r, %r)' % (graph, _local_path(output_dir), outputs, file_format)),
            timeout=600,
        )
    )


def _value_arg(value: _Value) -> str:
    if isinstance(value, (list, tuple)):
        return ','.join(str(v) for v in value)
    if isinstance(value, bool):
        return '1' if value else '0'
    return str(value)


@_tool(read_only=False, destructive=True, idempotent=True, open_world=False)
def render_sbs(
    sbs_path: Annotated[str, Field(description='The .sbs or .sbsar file.')],
    output_dir: Annotated[str, Field(description='The folder the files are rendered to.')],
    size_log2: Annotated[
        int | None,
        Field(
            description="Output size override (11 = 2048). Without it a .sbs renders at the graph's default parent "
            'size (as in Designer) and a .sbsar at its own stored default (often 256 px). It sets the parent size: a '
            "graph's non-zero relative offset applies on top."
        ),
    ] = None,
    graph: Annotated[
        str | None,
        Field(
            description='Graph identifier inside the package, after its folder if it is in one, such as mats/wall, or '
            'its address, such as pkg:///mats/wall (default: every graph).'
        ),
    ] = None,
    outputs: Annotated[list[str] | None, Field(description='Output identifiers to render (default: all).')] = None,
    params: Annotated[
        dict[str, float | int | bool | list[float]] | None,
        Field(description='Exposed input values, e.g. {"wear": 0.5, "tint": [1, 0.8, 0.6]}.'),
    ] = None,
    output_format: Annotated[str, Field(description='png, tga, exr, jpg, ...')] = 'png',
) -> str:
    """Cook a .sbs in a temporary folder (or take a .sbsar) and render outputs to files named after
    the output nodes (graph_output when several graphs render, so same-named outputs don't collide, in a folder of
    output_dir named as the graph's own if it is in one).
    It gives the published look, which can differ from what Designer shows: export_outputs says when.
    Use sbsar_info to list graphs/inputs/outputs. PIL reads its 16-bit PNGs as export_outputs says."""
    if not (SBSCOOKER and SBSRENDER):
        raise ToolError(
            'sbscooker/sbsrender not found. Set SD_DESIGNER_BIN_DIR to the folder containing '
            'them (the Designer install folder on Windows, .app/Contents/MacOS on macOS).'
        )
    # sbsrender opens the output's file before it judges the format: for any other, measured with sbs, sbsar, gif, foo and
    # an empty one, it fails and leaves a file that was there empty (REVIEW.md HLP-455, SRV-465)
    if output_format.lower() not in RENDER_FORMATS.split(', '):
        raise ToolError(
            "render_sbs doesn't write the format '%s', so nothing was rendered. It writes %s."
            % (output_format, RENDER_FORMATS)
        )
    with _cooked(sbs_path) as sbsar:
        return _render_sbsar(sbsar, sbs_path, output_dir, size_log2, graph, outputs, params, output_format)


def _render_sbsar(
    sbsar: str,
    sbs_path: str,
    output_dir: str,
    size_log2: int | None,
    graph: str | None,
    outputs: list[str] | None,
    params: dict[str, _Value] | None,
    output_format: str,
) -> str:
    output_dir = os.path.abspath(os.path.expanduser(output_dir))
    os.makedirs(output_dir, exist_ok=True)
    # its path alone: Designer's addresses start with pkg:///, sbsrender's with pkg://
    graph = graph and graph.removeprefix('pkg://').removeprefix('/')
    exposed, graphs = _sbsar_contents(sbsar)
    # files are named after the outputs; with several graphs rendered, after the graph too, or two
    # graphs' outputs of the same name would write one file (REVIEW.md SRV-26)
    several = not graph and len(graphs) > 1
    name = '{inputGraphUrl}_{outputNodeName}' if several else '{outputNodeName}'
    # a graph in a folder is mats/wall there, and sbsrender makes no folder: it fails, writing no file (REVIEW.md SRV-443)
    folders = {os.path.dirname(url.split('://')[-1]) for url in graphs} if several else {''}
    for folder in folders:
        os.makedirs(os.path.join(output_dir, folder), exist_ok=True)
    cmd = [
        cast(str, SBSRENDER),  # render_sbs checked SBSRENDER
        'render',
        sbsar,
        '--output-path',
        output_dir,
        '--output-name',
        name,
        '--output-format',
        output_format,
    ]
    if output_format == 'png':
        cmd += ['--png-format-compression', 'best_speed']
    if graph:
        cmd += ['--input-graph', 'pkg://' + graph]
    for name in outputs or []:
        cmd += ['--input-graph-output', name]
    values = dict(params or {})
    # sbsrender silently ignores values for inputs the graph doesn't expose, so warn up front
    notes: list[str] = []
    if size_log2:
        values['$outputsize'] = [size_log2, size_log2]
    elif '$outputsize' in exposed and '$outputsize' not in values:
        # An overridable graph renders at sbsrender's own 256 px default unless told otherwise;
        # use the graph's default parent size from the .sbs so the result matches Designer
        default = _default_parent_log2(sbs_path, graph)
        if default:
            values['$outputsize'] = [default, default]
            notes.append("size: using the graph's default parent size, %d px (from the .sbs)" % 2**default)
        elif sbs_path.endswith('.sbs') and not graph and len(set(_default_parent_sizes(sbs_path).values())) > 1:
            notes.append(
                'size: the graphs in this package have different default sizes, so each renders at '
                "sbsrender's 256 px default; pass graph or size_log2"
            )
        elif sbs_path.endswith('.sbsar'):
            cooked = _sbsar_default_log2(sbsar, graph)
            notes.append(
                "size: the .sbsar's own default%s; the cooker doesn't keep the graph's default "
                'parent size, so pass size_log2 (or render the .sbs) for another size'
                % (', %d px' % 2**cooked if cooked else '')
            )
    warnings = [
        'WARNING: input %r is not exposed by this .sbsar, so the value is ignored%s'
        % (
            key,
            ' (graph output size is fixed; expose $outputsize or make it relative to parent to allow size overrides)'
            if key == '$outputsize'
            else '',
        )
        for key in values
        if key not in exposed
    ]
    for key, value in values.items():
        cmd += ['--set-value', '%s@%s' % (key, _value_arg(value))]
    before = _snapshot(output_dir, folders)
    render = _run_tool(cmd, 900)
    if render.returncode != 0:
        raise ToolError('sbsrender failed:\n' + render.stdout[-3000:] + render.stderr[-3000:])
    after = _snapshot(output_dir, folders)
    files = sorted(f for f, stamp in after.items() if before.get(f) != stamp)
    if not files:
        raise ToolError(
            'sbsrender produced no files (check graph/output names with sbsar_info).\n' + render.stdout[-2000:]
        )
    lines = ['%s  %s' % (f, _image_size(os.path.join(output_dir, f))) for f in files]
    return '\n'.join(warnings + notes + ['Rendered %d file(s) to %s:' % (len(files), output_dir)] + lines)


def _default_parent_sizes(sbs_path: str) -> dict[str, int]:
    """{graph's path in the package: defaultParentSize as log2} from a .sbs ("9x9" = 512 px); {} if unreadable. The path
    is what sbsrender takes: two graphs in different folders can share an identifier (REVIEW.md SRV-440)."""
    path = os.path.abspath(os.path.expanduser(sbs_path))
    if not path.endswith('.sbs') or not os.path.exists(path):
        return {}
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError:
        return {}
    sizes: dict[str, int] = {}
    for graph, g in _graphs_in(root):
        for option in g.iter('option'):
            name = option.find('name')
            if name is not None and name.get('v') == 'defaultParentSize':
                width = _v(option, 'value').split('x')[0]
                if width.isdigit():
                    sizes[graph] = int(width)
    return sizes


def _default_parent_log2(sbs_path: str, graph: str | None = None) -> int | None:
    """The default parent size (log2) of `graph`, or of every graph when they all agree; else None."""
    sizes = _default_parent_sizes(sbs_path)
    if graph:
        return sizes.get(graph)
    return next(iter(sizes.values())) if len(set(sizes.values())) == 1 else None


def _sbsar_default_log2(sbsar: str, graph: str | None = None) -> int | None:
    """Default $outputsize (log2) stored in a .sbsar, or None. A .sbsar is a 7-zip archive whose
    .xml description lists each input's default; the system tar (bsdtar on macOS and Windows 10+)
    can read it. sbscooker writes the default 8,8 (256 px) whatever the graph's defaultParentSize, and no cooker option
    changes it."""
    tar = shutil.which('tar')
    if not tar:
        return None
    try:
        # a member's name may hold a byte the locale doesn't define (REVIEW.md INS-53)
        listing = subprocess.run([tar, '-tf', sbsar], capture_output=True, text=True, errors='replace', timeout=60)
    except subprocess.TimeoutExpired:
        return None
    for member in [m for m in listing.stdout.splitlines() if m.endswith('.xml')] if listing.returncode == 0 else []:
        try:
            xml = subprocess.run([tar, '-xOf', sbsar, member], capture_output=True, timeout=60).stdout
        except subprocess.TimeoutExpired:
            return None
        try:
            root = ET.fromstring(xml)
        except ET.ParseError:
            continue
        for g in root.iter('graph'):
            if graph and g.get('pkgurl', '').split('://')[-1] != graph:
                continue
            for inp in g.iter('input'):
                if inp.get('identifier') == '$outputsize':
                    width = inp.get('default', '').split(',')[0]
                    return int(width) if width.isdigit() else None
    return None


def _run_tool(cmd: list[str], timeout: float) -> subprocess.CompletedProcess[str]:
    """Run one of Designer's command-line tools; a hang becomes a ToolError, not a stuck server."""
    try:
        # UTF-8 whatever the locale (cp1252 on many Windows machines); a stray byte can't fail the call
        return subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
    except subprocess.TimeoutExpired as e:
        raise ToolError('%s did not finish within %ds' % (os.path.basename(cmd[0]), timeout)) from e


def _sbsar_contents(sbsar: str) -> tuple[set[str], list[str]]:
    """(the input ids it exposes, its graph URLs), from `sbsrender info`."""
    result = _run_tool([cast(str, SBSRENDER), 'info', sbsar], 120)  # callers checked it
    if result.returncode != 0:
        raise ToolError('sbsrender info failed:\n' + result.stdout[-2000:] + result.stderr[-2000:])
    lines = [line.strip() for line in result.stdout.splitlines()]
    return (
        {line.split()[1] for line in lines if line.startswith('INPUT ')},
        [line.split()[1] for line in lines if line.startswith('GRAPH-URL ')],
    )


def _image_size(path: str) -> str:
    try:
        with PILImage.open(path) as im:
            return '%dx%d' % im.size
    except Exception:
        return ''


def _snapshot(output_dir: str, folders: set[str]) -> dict[str, tuple[int, int]]:
    # each file in these folders of output_dir -> (mtime_ns, size), to tell which files a render wrote
    return {
        os.path.join(folder, f.name): (f.stat().st_mtime_ns, f.stat().st_size)
        for folder in folders
        for f in os.scandir(os.path.join(output_dir, folder))
        if f.is_file()
    }


@contextlib.contextmanager
def _cooked(sbs_path: str) -> Iterator[str]:
    """A .sbsar for this .sbs, cooked into a temporary folder (never next to the user's file,
    where it would replace one of theirs); a .sbsar is used as it is."""
    path = os.path.abspath(os.path.expanduser(sbs_path))
    if path.endswith('.sbsar'):
        yield path
        return
    tmp = tempfile.mkdtemp(prefix='sd_cook_')
    try:
        cook = _run_tool([cast(str, SBSCOOKER), '--inputs', path, '--output-path', tmp], 900)  # callers checked it
        sbsar = os.path.join(tmp, os.path.splitext(os.path.basename(path))[0] + '.sbsar')
        if cook.returncode != 0 or not os.path.exists(sbsar):
            raise ToolError('sbscooker failed:\n' + cook.stdout[-3000:] + cook.stderr[-3000:])
        yield sbsar
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@_tool(read_only=True, destructive=False, idempotent=True, open_world=False)
def sbsar_info(sbs_path: Annotated[str, Field(description='The .sbs or .sbsar file.')]) -> str:
    """List graphs, exposed inputs (with types) and outputs of a .sbs/.sbsar, i.e. what
    render_sbs can take as graph/outputs/params. A .sbs is cooked in a temporary folder."""
    if not (SBSCOOKER and SBSRENDER):
        raise ToolError('sbscooker/sbsrender not found. Set SD_DESIGNER_BIN_DIR.')
    with _cooked(sbs_path) as sbsar:
        info = _run_tool([SBSRENDER, 'info', sbsar], 120)
    if info.returncode != 0:
        raise ToolError(
            'sbsrender info failed (exit %d): %s' % (info.returncode, (info.stderr or info.stdout).strip()[-1500:])
        )
    return info.stdout.strip() or info.stderr.strip()


def _load_8bit(path: str) -> PILImage.Image:
    im = _open_image(path)
    scale = _integer_scale(im)  # a 16-bit PNG is 0..65535 however dark it is; plain 'I' has no fixed range
    if scale:
        a = (np.array(im).astype('float32') / scale * 255).clip(0, 255).astype('uint8')
        im = PILImage.fromarray(a)
    return im.convert('RGB')


def _maps_folder(path: str) -> str:
    """The folder `path`, absolute; a ToolError when it is no folder."""
    path = os.path.abspath(os.path.expanduser(path))
    if not os.path.isdir(path):
        raise ToolError('%s is not a folder' % path)
    return path


def _maps(folder: str) -> dict[str, str]:
    """The PNG maps in `folder`, by file stem: stem -> path."""
    return {os.path.splitext(f)[0]: os.path.join(folder, f) for f in os.listdir(folder) if f.endswith('.png')}


@_tool(read_only=True, destructive=False, idempotent=True, open_world=False)
def preview_maps(
    map_dir: Annotated[str, Field(description='The folder holding the maps.')],
    names: Annotated[
        list[str] | None,
        Field(description='Picks maps by file stem (default: all, those of both folders with compare_to).'),
    ] = None,
    tile_size: Annotated[int, Field(description="Each map's longest side in the preview, in pixels.")] = 384,
    crop: Annotated[
        NoneIfEmpty[Box],
        Field(
            description='[x0, y0, x1, y1] in source pixels to zoom in; with compare_to, the part of both maps compared.'
        ),
    ] = None,
    compare_to: Annotated[
        str | None,
        Field(description="A folder of maps to compare map_dir's with, such as an export made before a change."),
    ] = None,
    tolerance: Annotated[
        float,
        Field(
            ge=0,
            description='With compare_to: a map matches when no pixel differs by more than this, in 0..1 units (the '
            'default is about two 8-bit steps).',
        ),
        # the default: twice the largest noise measured between two exports of a graph computed again, one 8-bit step
        # (257/65535), rounded up (ROADMAP.md item 17)
    ] = 0.008,
) -> list[str | Image]:
    """Return a side-by-side preview of rendered maps (PNG files in map_dir).
    With compare_to, it compares the maps of map_dir with those of compare_to instead, paired by file stem, and returns
    text, then a sheet of difference tiles, or the text alone when no map could be compared. The first line counts the
    maps that match within tolerance and names the others. A line per map then gives PASS or FAIL, the largest
    difference and the mean, in 1/65535 and in 8-bit steps, how many pixels differ at all and how many by more than
    tolerance, and the precision each map was read at. A pixel's difference is the largest over its channels. These
    maps fail, not compared:
    - a map missing from one folder;
    - maps of different sizes;
    - a grey map against a colour one.
    Pillow reads a 16-bit colour PNG at 8 bits only, so its figures are no finer than an 8-bit step. A compared map's
    tile is white at its largest difference and black where none. Renders computed again aren't bit-identical, so a
    FAIL with a few pixels over the tolerance can be that noise. The line's counts tell it from a change."""
    folder = _maps_folder(map_dir)
    other = _maps_folder(compare_to) if compare_to else None
    mine, theirs = _maps(folder), _maps(other) if other else {}
    found = sorted(mine.keys() | theirs.keys())
    folders = folder if other is None else '%s or %s' % (folder, other)
    if not found:
        raise ToolError('no .png files in %s' % folders)
    missing = [n for n in names or [] if n not in found]
    if missing:
        raise ToolError(
            'no map called %s in %s; there are: %s' % (', '.join(repr(n) for n in missing), folders, ', '.join(found))
        )
    if other is None:
        tiles: list[PILImage.Image] = []
        for stem in names or found:
            im = _load_8bit(mine[stem])
            if crop:  # checked like every other region (REVIEW.md SRV-23)
                im = im.crop(_crop_box(crop, im.width, im.height, 'crop for %s' % stem))
            tiles.append(_fitted(im, tile_size))
        return [_sheet(tiles)]
    return _compared_maps(names or found, mine, theirs, crop, tolerance, tile_size)
