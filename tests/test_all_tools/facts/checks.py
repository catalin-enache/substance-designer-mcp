"""Designer facts GUIDE.md relies on (they fail if a Designer update changes them)."""

import ast
import base64
import contextlib
import json
import os
import pathlib
import re
import shutil
import sys
from collections.abc import Sequence
from itertools import product
from textwrap import dedent
from typing import TYPE_CHECKING, Literal

from mcp.types import CallToolResult

import designer_helpers
from test_all_tools import common
from test_all_tools.common import (
    NO_LINE,
    TEST_GRAPH,
    Ctx,
    Ops,
    ToolArgs,
    added_id,
    check,
    designer_script,
    expect,
    is_image,
    pixel_values,
    refs,
    refused,
    skip,
    text,
)
from test_all_tools.facts import aov_menu, channel_menus, mesh_renders, state_camera, state_file
from test_all_tools.facts.blend_cases import (
    COLOURS,
    DESTINATION,
    HALF,
    MODES,
    MODES_DEPTH,
    MODES_GRAPH,
    TYPE_FEEDS,
    Feeds,
    blend_lines,
    by_mode,
    by_types,
    expected_lines,
    image,
    listed,
)
from test_all_tools.facts.preparations import (
    DIFFUSE_GRAPH,
    GLOSSY_GRAPH,
    METAL_GRAPH,
    ONE_GRAPH,
    PATTERN_GRAPH,
    RELIEF_GRAPH,
    STATE_GRAPH,
    TWO_GRAPH,
)
from test_all_tools.facts.state_file import held_now, imported, in_designer

if TYPE_CHECKING:  # for the checker: the part as the helpers hold it
    from designer_helpers import state3d
    from designer_helpers.state3d import StateField, StateFields
else:
    state3d = designer_helpers.standalone('state3d')

# the state file checks write the Designer's own default 3D view state, in its own home: never the user's (off macOS,
# the self-test's Designer has no home of its own, and writes the user's AppData: REVIEW.md TST-890)
STATE_FILE_USERS = "it would write the user's default 3D view state: Designer has no home of its own here"
# every field the set-up writes but the camera, which a load gives back with float rounding (state_camera.alike)
NOT_THE_CAMERA: 'list[StateField]' = [name for name in state3d._PLACES if name != 'camera']


async def check_a_blend_opacity_fed_a_colour_image(ctx: Ctx) -> None:
    """What an atomic blend, copy, its opacitymult at its default, 1, gives with its opacity input fed each image of
    `feeds`, a row each: the opacity the blend takes from it, and the image it computes, LUM or RGBA. Its sides are
    colour, white over (0.2, 0.4, 0.6, 1), or grey, white over 0.2, each in an 8-bit, a 16-bit and a 32-bit float graph
    (facts/designer_scripts/blend_opacity.py). Then, in the float graph, each blendingmode, the enum listing MODES:
    a grey uniform 0.5 gives the blend opacitymult 0.5 gives with nothing connected, and a colour uniform (0.5, 0.5,
    0.5, 1) the one opacitymult 0 gives, the destination; those two blends differ. The cases, as GUIDE.md states
    them: A blend's opacity; Grayscale Conversion's mean: The greys of a colour image."""
    t = await blend_lines(ctx)
    feeds: Feeds = {
        'nothing': (1, ()),
        'a grey uniform 0.5': (0.5, (0.5,)),
        **{'a colour uniform %s' % listed(rgba): (0, rgba) for rgba in COLOURS},
        "a Pixel Processor's float 0.5, colorswitch on": (0, HALF),
        "a Pixel Processor's float 0.5, colorswitch off": (0.5, (0.5,)),
        'Grayscale Conversion of a colour uniform (0.2, 0.4, 0.6, 1)': (0.4, (0.4,)),
        'a bitmap of an 8-bit grey PNG at 128': (0.5, (0.5,)),
        'a bitmap of an RGB PNG at (128, 128, 128)': (0, HALF),
        # two colour images made a mask by a Grayscale Conversion, as GUIDE.md's core says
        "Grayscale Conversion of a Pixel Processor's float 0.5, colorswitch on": (0.5, (0.5,)),
        'Grayscale Conversion of a bitmap of an RGB PNG at (128, 128, 128)': (0.5, (0.5,)),
    }
    expect(t, "a blend's opacity", {**expected_lines(feeds), '%s, blendingmode ids' % MODES_GRAPH: ', '.join(MODES)})
    destination = 'blend ' + image(MODES_DEPTH, *DESTINATION)
    for mode in MODES:
        got = by_mode(t, mode)
        told = 'grey %(grey)s; colour %(colour)s; opacitymult 0.5 %(half)s; opacitymult 0 %(zero)s' % got
        apart = got['half'] != got['zero']
        check(
            'designer facts',
            "a blend's opacity, %s mode: a grey uniform 0.5 gives what opacitymult 0.5 gives" % mode,
            apart and got['grey'] == got['half'],
            told,
        )
        check(
            'designer facts',
            "a blend's opacity, %s mode: a colour uniform (0.5, 0.5, 0.5, 1) gives what opacitymult 0 gives, the "
            'destination' % mode,
            apart and got['colour'] == got['zero'] == destination,
            told,
        )


async def check_a_blend_of_a_grey_image_and_a_colour_one(ctx: Ctx) -> None:
    """What an atomic blend gives when its source and destination differ in type, LUM and RGBA (ROADMAP item 127), in
    the float graph of facts/designer_scripts/blend_opacity.py: in each blendingmode of MODES, with nothing in its
    opacity and with a grey uniform 0.5 there. A grey source 0.3 over the colour destination (0.2, 0.4, 0.6, 1) gives
    what a colour source (0, 0, 0, 0) gives, the destination in every mode but switch. A colour source (0.3, 0.3, 0.3,
    1) over the grey destination 0.2 gives what a grey source 0 gives. Each differs from the blend of a source 0.3 of
    the destination's type. The case, as GUIDE.md states it: A blend of a grey image and a colour one."""
    t = await blend_lines(ctx)
    destination = 'blend ' + image(MODES_DEPTH, *DESTINATION)
    for mode, feed in product(MODES, TYPE_FEEDS):
        got = by_types(t, mode, feed)
        told = '; '.join('%s %s' % item for item in got.items())
        # every line compared is there: said() gives a note starting NO_LINE for a missing one, which differs from any
        # line (REVIEW.md TST-824)
        present = NO_LINE not in told
        name = 'a blend of a grey image and a colour one, %s mode, opacity %s: ' % (mode, feed)
        gives_destination = mode != 'switch'
        check(
            'designer facts',
            name + 'a grey source over a colour destination gives what a colour source (0, 0, 0, 0) gives, '
            '%sthe destination' % ('' if gives_destination else 'not '),
            present
            and got['grey_over_colour'] == got['clear_over_colour'] != got['colour_over_colour']
            and (got['grey_over_colour'] == destination) == gives_destination,
            told,
        )
        check(
            'designer facts',
            name + 'a colour source over a grey destination gives what a grey source 0 gives',
            present and got['colour_over_grey'] == got['black_over_grey'] != got['grey_over_grey'],
            told,
        )


async def check_curvature_smooth_takes_the_format_of_its_normals(ctx: Ctx) -> None:
    """What library curvature_smooth gives on the crest of a horizontal ridge, from atomic normal's normals of it,
    inversedy True and False, at each normal_format, DirectX 0 and OpenGL 1, as describe_node lists them. The ridge is
    a Pixel Processor's exp(-60 d²), d the distance along y to the middle of the 512 px graph. Its crest reads above
    0.5 where curvature_smooth takes it as convex, below where concave. normal_format 1 reads it convex from normals of
    inversedy True, and 0 from those of False. The other format reads it concave. The fact, as GUIDE.md states it:
    What goes wrong without an error, curvature_smooth (REVIEW.md INS-47)."""
    c, G = ctx.c, ctx.G
    F = 'designer facts'
    t = text(await c('describe_node', {'definition': 'curvature_smooth'}))
    check(
        F,
        'curvature_smooth normal_format ids: DirectX 0, OpenGL 1',
        re.search(r'^\s+normal_format\s.*\n\s+enum: DirectX=0, OpenGL=1$', t, re.M) is not None,
        '\n'.join(line for line in t.splitlines() if 'normal_format' in line or 'DirectX' in line),
    )
    curvatures = {(inversedy, fmt): 'c_%s_%d' % (inversedy, fmt) for inversedy, fmt in product((True, False), (0, 1))}
    ops: Ops = [{'op': 'add', 'definition': 'pixelprocessor', 'ref': 'ridge', 'params': {'colorswitch': False}}]
    for inversedy in (True, False):
        normal = 'n_%s' % inversedy
        ops += [
            {'op': 'add', 'definition': 'normal', 'ref': normal, 'params': {'inversedy': inversedy}},
            {'op': 'connect', 'from': 'ridge', 'to': normal, 'input': 'input1'},
        ]
        for fmt in (0, 1):
            curvature = curvatures[inversedy, fmt]
            ops += [
                {'op': 'add', 'definition': 'curvature_smooth', 'ref': curvature, 'params': {'normal_format': fmt}},
                {'op': 'connect', 'from': normal, 'to': curvature, 'input': 'input'},
            ]
    added = refs(text(await c('apply_edits', {'ops': ops, **G})))
    try:
        if refused(
            await c(
                'set_function', {'node_id': added['ridge'], 'expression': 'd = $pos.y - 0.5; exp(-d * d * 60)', **G}
            )
        ):
            return
        for (inversedy, fmt), curvature in curvatures.items():
            got = text(await c('node_stats', {'node_id': added[curvature], 'points': [[256, 256]], **G}))
            crest = pixel_values(got).get((256, 256))
            convex = fmt == int(inversedy)  # OpenGL 1 for the normals of inversedy True, DirectX 0 for False
            check(
                F,
                'curvature_smooth normal_format %d on normals of inversedy=%s: a horizontal ridge reads %s'
                % (fmt, inversedy, 'convex' if convex else 'concave'),
                crest is not None and (crest[0] > 0.505 if convex else crest[0] < 0.495),
                'its crest %s' % crest,
            )
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': node} for node in added.values()], **G})


async def check_unsaved_bitmap_copies(ctx: Ctx) -> None:
    c, png = ctx.c, ctx.png
    F = 'designer facts'
    # two unsaved packages copy the same file, one after the other: GUIDE.md says the copy
    # goes to <Designer's temp folder>/Adobe/Adobe Substance 3D Designer/ with an XXXXXX- prefix, stays
    # after its package closes, and so the next copy of that name gets 1- in front
    # (REVIEW.md TST-15: the check used to test only "under the temp folder"). Designer's temp folder, not this
    # process's: launch_designer gives each Designer it starts one of its own
    t = text(await designer_script(c, 'facts/unsaved_bitmap_copies', png=png))
    copies = re.findall(r'COPY=(.*) STAYS=(\w+)', t)
    names = [os.path.basename(p) for p, _ in copies]
    folders = {os.path.normcase(os.path.realpath(os.path.dirname(p))) for p, _ in copies}
    temp = re.search(r'^TEMP=(.+)$', t, re.M)
    expected_folder = os.path.normcase(
        os.path.realpath(os.path.join(temp.group(1) if temp else '?', 'Adobe', 'Adobe Substance 3D Designer'))
    )
    check(
        F,
        "CopiedAndLinked before the first save: XXXXXX- copy in <Designer's temp folder>/Adobe/Adobe Substance 3D "
        'Designer/, kept after closing, the next one numbered',
        len(copies) == 2
        and all(stays == 'True' for _, stays in copies)
        and folders == {expected_folder}
        and names[0].endswith('XXXXXX-' + os.path.basename(png))
        and names[1] != names[0]
        and re.match(r'^\d+-%s$' % re.escape(re.sub(r'^\d+-', '', names[0])), names[1]) is not None,
        t.strip(),
    )
    for copy_path, _ in copies:
        if os.path.isfile(copy_path) and 'XXXXXX-' in os.path.basename(copy_path):
            os.remove(copy_path)  # Designer leaves them there


async def check_the_largest_output_size(ctx: Ctx) -> None:
    """An absolute $outputsize of 13 computes 8192 px, and a larger one no more: why apply_edits and sweep_param refuse
    above 13, the largest that the tools' descriptions give."""
    c = ctx.c
    t = text(await designer_script(c, 'facts/largest_output_size'))
    check(
        'designer facts',
        '$outputsize: 13 is 8192 px, and larger values compute no more',
        all('SIZE %d 8192' % log2 in t for log2 in (13, 14, 15)),
        t,
    )


async def check_what_a_pass_over_a_graphs_nodes_reads(ctx: Ctx) -> None:
    """What reading every node of a graph once gives, in a package of the script's own (graph_reads.py), for a graph's
    overview (ROADMAP item 128): getNodes() lists the Dots, and the node a Dot feeds reads the Dot, not the Dot's
    source. An input value (#v) is a connectable input, which reads the Value Processor feeding it. A bitmap node and an
    SVG node refer to their image resource, and a text node to the font resource its `fontdata` names. Each node is of
    its own definition, and its resource has an identifier (node_kind names the node by it). A Pixel Processor and a
    Value Processor once given a function graph (GUIDE.md), and an FX-Map, refer to a graph of their own, which has
    none."""
    c = ctx.c
    t = text(await designer_script(c, 'facts/graph_reads', png=ctx.png))
    expect(
        t,
        "what a pass over a graph's nodes reads",
        {
            'nodes': 'A, B, C, bitmap, blend, dot1, dot2, fx-map, out1, out2, pixel processor, svg, text, '
            'value processor',
            'reads': 'blend.#v<-value processor, dot1.input<-A, dot2.input<-B, out1.inputNodeOutput<-dot1, '
            'out2.inputNodeOutput<-blend',
            'bitmap': 'sbs::compositing::bitmap, SDResourceBitmap, identifier=True',
            'svg': 'sbs::compositing::svg, SDResourceSVG, identifier=True',
            'text': 'sbs::compositing::text, SDResourceFont, identifier=True',
            'pixel processor': 'sbs::compositing::pixelprocessor, SDSBSFunctionGraph, identifier=False',
            'value processor': 'sbs::compositing::valueprocessor, SDSBSFunctionGraph, identifier=False',
            'fx-map': 'sbs::compositing::fxmaps, SDSBSFxMapGraph, identifier=False',
        },
    )


async def check_compute_floor(ctx: Ctx) -> None:
    """graph.compute() of a graph with an output node takes over 0.5 s, with nothing changed too (GUIDE.md, Images): why
    function_states reads many cells after one compute. Measured by facts/designer_scripts/compute_floor.py: each
    compute of a 3-node 4x4 graph, as built and unchanged, and of a larger one, unchanged."""
    c = ctx.c
    t = text(await designer_script(c, 'facts/compute_floor'))

    waits = [float(s) for s in re.findall(r'^(?:SMALL|LARGER)=([\d.]+)$', t, re.M)]
    check(
        'designer facts',
        'graph.compute() takes over 0.5 s: a 3-node 4x4 graph, as built and recomputed unchanged, and a larger one',
        len(waits) == 3 and all(w > 0.5 for w in waits) and 'SIZE=4x4' in t.splitlines(),
        t,
    )


async def check_function_graph_states(ctx: Ctx) -> None:
    """The table in GUIDE.md on function graphs on parameters, measured in packages of its own
    (facts/designer_scripts/function_states.py): it needs nothing of the suite."""
    c, F = ctx.c, 'designer facts'
    # the table in GUIDE.md: what a function graph on a parameter does, per state. The stored value
    # is 0.5 before any function graph, the function reads an input at 0.25, expose adds a second at 0.75
    t = text(await designer_script(c, 'facts/function_states'))
    for state, cells in (
        (
            'none',
            'stored 0.50, output 0.50 | set: function none, output 0.60 '
            '| expose: function 1 nodes 1 outputs, output 0.75 | delete: stored 0.50, output 0.50',
        ),
        (
            'empty',
            'stored 1.00, output 1.00 | set: function none, output 0.60 '
            '| expose: function 1 nodes 1 outputs, output 0.75 | delete: stored 1.00, output 1.00',
        ),
        (
            'no-output',
            'stored 1.00, output 1.00 | set: function none, output 0.60 '
            '| expose: function 2 nodes 1 outputs, output 0.75 | delete: stored 1.00, output 1.00',
        ),
        (
            'output',
            'stored 1.00, output 0.25 | set: function none, output 0.60 '
            '| expose: function 2 nodes 1 outputs, output 0.75 | delete: stored 1.00, output 1.00',
        ),
    ):
        check(F, 'function graph on a parameter, state %s' % state, '%s | %s' % (state, cells) in t, t)
    deleted = 'function none, output 0.60'
    expect(t, 'a value set where a function is, which it deletes', {'setInputPropertyValueFromId': deleted})
    check(
        F,
        'an unconnected get node has no effect; removing an input a connected one reads changes the output',
        'unconnected get | output 0.25, its input changed 0.25, the connected input removed 1.00' in t,
        t,
    )
    check(
        F,
        'a function graph keeps its output node, or lack of one, after a reload',
        'reloaded | 1 nodes 1 outputs | 1 nodes 0 outputs' in t,
        t,
    )
    # the table on other kinds of parameter: an enum's and an instance node's follow it, $outputsize doesn't
    for row in (
        'enum none | output 1.00 | set: function none, output 0.50 | delete: output 1.00',
        'enum empty | output 0.50 | set: function none, output 0.50 | delete: output 0.50',
        'enum no-output | output 0.50 | set: function none, output 0.50 | delete: output 0.50',
        'enum output | output 0.25 | set: function none, output 0.50 | delete: output 0.50',
        'instance none | output 0.50 | set: function none, output 0.60 | delete: output 0.50',
        'instance empty | output 1.00 | set: function none, output 0.60 | delete: output 1.00',
        'instance no-output | output 1.00 | set: function none, output 0.60 | delete: output 1.00',
        'instance output | output 0.25 | set: function none, output 0.60 | delete: output 1.00',
        '$outputsize Absolute none | Absolute, stored 5,5, 32 px | delete: Absolute',
        '$outputsize Absolute empty | Absolute, stored 8,8, 16 px | delete: RelativeToInput',
        '$outputsize Absolute no-output | Absolute, stored 8,8, 16 px | delete: RelativeToInput',
        '$outputsize Absolute output | Absolute, stored 8,8, 8 px | delete: RelativeToInput',
        '$outputsize RelativeToParent none | RelativeToParent, stored 5,5, 512 px | delete: RelativeToParent',
        '$outputsize RelativeToParent empty | RelativeToParent, stored 0,0, 16 px | delete: RelativeToInput',
        '$outputsize RelativeToParent no-output | RelativeToParent, stored 0,0, 16 px | delete: RelativeToInput',
        '$outputsize RelativeToParent output | RelativeToParent, stored 0,0, 128 px | delete: RelativeToInput',
        '$format on levels: delete: Absolute -> RelativeToInput, RelativeToParent -> RelativeToInput',
        '$tiling on levels: delete: Absolute -> RelativeToInput, RelativeToParent -> RelativeToInput',
        '$pixelratio on levels: delete: Absolute -> RelativeToInput, RelativeToParent -> RelativeToInput',
        '$pixelsize on levels: delete: Absolute -> RelativeToInput, RelativeToParent -> RelativeToInput',
        '$randomseed on levels: delete: Absolute -> RelativeToInput, RelativeToParent -> RelativeToInput',
        '$outputsize on instance: delete: Absolute -> RelativeToParent, RelativeToParent -> RelativeToParent',
    ):
        check(F, 'function graph: %s' % row, row in t, t)
    check(
        F,
        "an FX-Map's function reads the input, and removing it changes the output",
        'fx-map | input at 0.25 0.25 | at 0.75 0.75 | removed 1.00' in t,
        t,
    )


async def check_a_packages_uid_survives_saving_and_a_restamped_one_loads(ctx: Ctx) -> None:
    """A package's UID is its file's <fileUID>: unchanged by saving and Save As, shared by a copy of the file loaded
    again; mHandle differs for every Python object wrapping one package. What snapshots' package notes rely on
    (REVIEW.md SRV-34, SRV-36). And _fresh_uid's byte edit loads with the new UID (REVIEW.md SRV-42)."""
    c, scratch = ctx.c, ctx.scratch
    F = 'designer facts'
    uid_dir = os.path.join(scratch, 'uid_probe')
    t = text(await designer_script(c, 'facts/package_uid', folder=uid_dir))
    check(
        F,
        "a package's UID survives saving, a loaded copy and a snapshot copy share it; mHandle isn't stable",
        'SAME_UID=True' in t and 'HANDLES_DIFFER=True' in t and 'COPY_KEEPS_UID=True' in t,
        t.strip()[-150:],
    )
    # _fresh_uid's byte edit (snapshots of unsaved packages, REVIEW.md SRV-42) loads with the new UID; and
    # re-stamping a package's own file (a snapshot restored over it) leaves a package using its graph
    # working: the dependency is stored by file name, with <fileUID> "0"
    from server_tools.snapshots import _fresh_uid

    def own_uid(path: str) -> str | None:
        return _file_uid(pathlib.Path(path).read_text(encoding='utf-8'))

    s_sbs, b_sbs, d_sbs = (os.path.join(uid_dir, n) for n in ('S.sbs', 'B.sbs', 'D.sbs'))
    # a package saved with no fileUID fails the check, and the category goes on (REVIEW.md TST-945)
    if not all(os.path.isfile(p) for p in (s_sbs, b_sbs, d_sbs)) or None in (own_uid(s_sbs), own_uid(b_sbs)):
        check(F, 'a re-stamped UID loads, and a package using its graph still finds it', False, t.strip()[-150:])
        return
    b_uid = own_uid(b_sbs)
    _fresh_uid(s_sbs)
    _fresh_uid(b_sbs)
    with open(d_sbs, encoding='utf-8') as f:
        dep_zero = bool(re.search(r'<dependency><filename v="B\.sbs"/>.*?<fileUID v="0"/>', f.read()))
    t = text(
        await designer_script(
            c,
            'facts/reload_uid',
            snapshot=s_sbs,
            snapshot_uid=own_uid(s_sbs),
            user=d_sbs,
            dependency=b_sbs,
            dependency_uid=own_uid(b_sbs),
        )
    )
    check(
        F,
        'a re-stamped UID loads, and a package using its graph still finds it (stored by file name)',
        own_uid(b_sbs) != b_uid and dep_zero and 'SNAP_LOADS_NEW=True' in t and 'DEP_FOUND=True' in t,
        'dependency fileUID "0": %s; %s' % (dep_zero, t.strip()[-150:]),
    )


def _file_uid(package: str) -> str | None:
    """The UID in a package's file text `package`, its first <fileUID>; None when it holds none."""
    found = re.search(r'<fileUID v="([^"]+)"', package)
    return found.group(1) if found else None


def skipped_in_users(ctx: Ctx, *names: str, shots: Sequence[str] = ()) -> bool:
    """Whether the run's Designer has no home of its own, the checks then skipped: `names` as designer facts, `shots`
    as screenshot_designer's, each under the tool it is checked under (REVIEW.md TST-959). Such a Designer is the user's,
    or one started off macOS. The state file checks write the Designer's own default 3D view state."""
    users = ctx.was_running or sys.platform != 'darwin'
    if users:
        for name in names:
            skip('designer facts', name, STATE_FILE_USERS)
        for name in shots:
            skip('screenshot_designer', name, STATE_FILE_USERS)
    return users


# a plane's right edge, which RELIEF_GRAPH's ridges reach, seen close from 12 degrees above. The Material albedo AOV
# gives the mesh one colour, so that no shading passes for its edge
LOW_ORBIT, LOW_PAN, LOW_ZOOM = (0.0, 12.0), (0.0, -0.05), 6
LOW_EDGE: ToolArgs = {'view': 'Right', 'orbit': LOW_ORBIT, 'pan': LOW_PAN, 'zoom': LOW_ZOOM, 'aov': 'Material albedo'}


def low_edge(mesh: str, size: tuple[float, float]) -> 'state3d.Pose':
    """LOW_EDGE's camera on the plane of the state file's id `mesh`, in a viewport `size` [width, height]."""
    framed = state3d._framed(mesh, 'Right', size)
    return state3d._camera_moved(framed, size, LOW_ORBIT, LOW_PAN, LOW_ZOOM)


def render_saved(ctx: Ctx, name: str, r: CallToolResult) -> str:
    """The path of the 3D shot `r`'s render, saved as `name`: no file there without one. A shot with no image has its
    text printed, on a line of its own, so that the check its missing render fails says why (REVIEW.md TST-1407)."""
    render = pathlib.Path(ctx.scratch, name + '.png')
    if is_image(r):
        render.write_bytes(base64.b64decode(common.picture(r)))
    else:
        print('the 3D shot %s returned no image: %s' % (name, ' '.join(text(r).split())))
    return str(render)


def rise_shown(ctx: Ctx, name: str, r: CallToolResult) -> float:
    """How many rows the mesh's edge rises and falls by in the 3D shot `r`, saved as `name` (mesh_renders.edge_rise):
    NaN without a render, or without the edge in it."""
    return mesh_renders.edge_rise(render_saved(ctx, name, r))


def set_up_said(r: CallToolResult) -> str:
    """What the 3D shot `r` says of its set-up and its put-back, on one line."""
    return ' / '.join(line for line in text(r).splitlines() if line.startswith('3D view: '))


PlanesCase = Literal['hi_res', 'usd', 'plane']  # the two planes' check's cases (REVIEW.md TST-1401)


async def check_plane_hi_res_shows_the_height_output_as_relief_and_plane_stays_flat(ctx: Ctx) -> None:
    """What `mesh`'s description says of the two planes, with one graph, whose height is eight ridges (RELIEF_GRAPH).
    The edge seen (LOW_EDGE) rises and falls on Plane (hi-res), and is straight there under UsdPreviewSurface, and on
    Plane. Measured 2026-12-16, in views of 306 x 357 and 353 x 357 px:
    - Plane (hi-res): 9 to 11 rows with the view's own shader model, AdobeStandardMaterial or OpenPBR Surface, and 0
      under UsdPreviewSurface, or with the height output deleted;
    - Plane: 0 rows, under UsdPreviewSurface too."""
    names: dict[PlanesCase, str] = {
        'hi_res': "screenshot_designer('3d', mesh='Plane (hi-res)') shows the graph's height output as relief",
        'usd': "screenshot_designer('3d', mesh='Plane (hi-res)', shader_model='UsdPreviewSurface') stays flat",
        'plane': "screenshot_designer('3d', mesh='Plane') stays flat with a graph that has a height output",
    }
    if skipped_in_users(ctx, shots=list(names.values())):
        return
    options: dict[PlanesCase, ToolArgs] = {
        'hi_res': {'mesh': 'Plane (hi-res)'},
        'usd': {'mesh': 'Plane (hi-res)', 'shader_model': 'UsdPreviewSurface'},
        'plane': {'mesh': 'Plane'},
    }
    for case, name in names.items():
        r = await ctx.c('screenshot_designer', {'panel': '3d', 'graph': RELIEF_GRAPH, **options[case], **LOW_EDGE})
        rise = rise_shown(ctx, 'relief_' + case, r)
        check(
            'screenshot_designer',
            name,
            rise >= 5 if case == 'hi_res' else rise <= 1,
            'the edge rises and falls by %g rows | %s' % (rise, ' '.join(text(r).split())[-200:]),
        )


async def check_height_scale_sets_the_reliefs_strength_and_a_shot_shows_the_users_own(ctx: Ctx) -> None:
    """The user's view on Plane (hi-res) at Height scale 3, showing no graph, its camera on the edge the check of the two
    planes sees. It is loaded before each shot from a file saved so, as Designer loads the user's default state when it
    starts. Three shots put RELIEF_GRAPH's outputs on the mesh: height_scale=1 shows a fainter relief than
    height_scale=3, the one the view holds, and a shot asking for none shows the user's 3. The last two have nothing else
    to set, the view at the tessellation a height scale takes by default, so each takes the load that keeps the relief
    (scene3d.RELIEF_KEPT; REVIEW.md TST-1388). A Save after each shot holds the user's 3. Then the user puts the graph's
    outputs on the mesh: the relief shows at their 3 (REVIEW.md HLP-400). Measured 2026-12-16, in a view of 497 x 357
    px: 8 rows at 1 and 25 at 3, and 8 at 3 too with the renderer's copy of the height scale loaded at 3 by the shot
    (state3d._relief_reset). Last, the user's view at 3 under AdobeStandardMaterial, whose file holds neither
    `geometry_*` copy: a shot of the graph at 3 that switches to OpenPBR Surface shows 3 too (REVIEW.md HLP-407; 8 rows
    before). Also the range of Designer's own field, which height_scale= takes."""
    strength = "screenshot_designer('3d', height_scale=...) shows a stronger relief at 3, held already, than at 1"
    users = "screenshot_designer('3d', graph=...) alone shows the relief at the user's own Height scale"
    back = "screenshot_designer('3d', height_scale=...) gives the user's Height scale back"
    after = "a graph's outputs the user puts on the mesh after a 3D shot show the relief at their own Height scale"
    switched = "screenshot_designer('3d', shader_model='OpenPBR Surface', height_scale=3) over another model shows 3"
    field = "the 3D view's Displacement button's Height scale takes 0 to 10000"
    if skipped_in_users(ctx, field, shots=[strength, users, back, after, switched]):
        return
    rises: list[float] = []
    said: list[str] = []
    held: list[StateFields | None] = []
    aov = LOW_EDGE['aov']
    async with state_file.kept(ctx) as kept:
        t = await in_designer(ctx, '_sf_sized(None)\n' + state_file.DISPLACEMENT_FIELDS)
        limits, size = state_file.printed(t, 'HEIGHT_SCALE'), state_file.pair(t, 'VIEWPORT')
        rest = state_file.at_rest(kept)
        tuned = state3d.StateFields(mesh='plane_hires', height_scale=3.0, tessellation=16)
        view = state3d._state_edited(rest, {**tuned, 'camera': low_edge('plane_hires', size)})
        # as a Save holds it at 3: the renderer's copy too
        saved = state_file.edited(view, r'(<geometry_height_scale>)[^<]*', r'\g<1>float(3)')
        for asked in (1, 3, None):  # None: no height scale asked
            state3d._state_write(kept.path, saved)
            await in_designer(ctx, '_sf_load()')
            r = await ctx.c(
                'screenshot_designer', {'panel': '3d', 'graph': RELIEF_GRAPH, 'height_scale': asked, 'aov': aov}
            )
            rises.append(rise_shown(ctx, 'height_scale_%s' % asked, r))
            said.append(set_up_said(r))
            held.append(await held_now(ctx, kept, ['height_scale']))
        await in_designer(ctx, state_file.OUTPUTS_PUT % RELIEF_GRAPH + '\n_sf_save()')
        put = state_file.saved_fields(kept.path, ['height_scale'])
        r = await ctx.c('screenshot_designer', {'panel': '3d', 'aov': aov})
        at_last = rise_shown(ctx, 'height_scale_after', r)
        state3d._state_write(kept.path, saved)
        await in_designer(ctx, '_sf_load()\n' + state_file.MODEL_PICKED % 'AdobeStandardMaterial')
        picked = state_file.saved_fields(kept.path, ['shader', 'height_scale'])
        given: ToolArgs = {'graph': RELIEF_GRAPH, 'shader_model': 'OpenPBR Surface', 'height_scale': 3, 'aov': aov}
        over = await ctx.c('screenshot_designer', {'panel': '3d', **given})
        at_switched = rise_shown(ctx, 'height_scale_switched', over)
    at_1, at_3, at_users = rises
    detail = 'the edge rises and falls by %s rows, then %s | %s' % (rises, at_last, ' | '.join(said))
    # each ends at its step's name: a load that settled late says so after it (REVIEW.md TST-1402)
    kept_relief = "the material's height scale and level kept"
    # twice the rows at least: three times, measured
    check(
        'screenshot_designer',
        strength,
        at_3 >= 2 * at_1 >= 10
        and 'height scale 1, tessellation 16 by default' in said[0]
        and 'height scale 3, tessellation 16 by default' in said[1]
        and kept_relief in said[1],
        detail,
    )
    check('screenshot_designer', users, at_users >= 2 * at_1 and said[2].startswith('3D view: ' + kept_relief), detail)
    check('screenshot_designer', back, held == [{'height_scale': 3.0}] * 3, 'held after each: %s' % held)
    check('screenshot_designer', after, at_last >= 2 * at_1, 'a Save then holds %s; %s' % (put, detail))
    adobe = picked == {'shader': state3d.SHADER_MODELS['AdobeStandardMaterial'], 'height_scale': 3.0}
    detail = '%s rows, the view before at %s; %s | %s' % (at_switched, picked, set_up_said(over), detail)
    check('screenshot_designer', switched, adobe and at_switched >= 2 * at_1, detail)
    check('designer facts', field, limits == '(0.0, 10000.0)', 'from and to: %s' % limits)


# the tessellation's check's shots (REVIEW.md TST-1401)
TessellationCase = Literal['flat', 'farther', 'after', 'default']


async def check_a_tessellation_shows_the_relief_on_the_plane_and_the_users_own_comes_back(ctx: Ctx) -> None:
    """The user's view: the Plane at Height scale 3 and tessellation 16, showing RELIEF_GRAPH, the editor on it, the
    camera on LOW_EDGE's edge. That edge is flat at tessellation 1, and rises under half as high at Height scale 1, so the
    rows of one shot tell whether it lost either (measured 2026-12-16, in a view of 206 x 357 px: 14 rows, 6 and 0):
    - tessellation=1 shows the edge flat;
    - a shot from farther, that gives no graph, shows both of the user's, and so does the view after it (REVIEW.md
      TST-1391). A Save then holds both.
    Then the user's view on the Sphere, at other values. A shot of the Plane with a height scale and no tessellation
    shows the relief, the new mesh at 16 by default in one load: a load takes the level by the name of the mesh's part
    (state3d.MESH_PARTS). A Save after it holds the Sphere and the user's values."""
    flat = "screenshot_designer('3d', tessellation=1) shows the Plane flat at the user's Height scale 3"
    farther = (
        "screenshot_designer('3d', zoom=...) on a view showing a graph keeps the user's Height scale and tessellation"
    )
    default = "screenshot_designer('3d', mesh='Plane', height_scale=3) shows the relief, at tessellation 16 by default"
    back = "screenshot_designer('3d') gives the user's Height scale and tessellation back, the mesh switched or not"
    if skipped_in_users(ctx, shots=[flat, farther, default, back]):
        return
    aov = LOW_EDGE['aov']
    rises: dict[TessellationCase, float] = {}
    said: dict[TessellationCase, str] = {}
    held: list[StateFields | None] = []
    names: list[StateField] = ['mesh', 'height_scale', 'tessellation']

    async def shot(case: TessellationCase, options: ToolArgs) -> None:
        r = await ctx.c('screenshot_designer', {'panel': '3d', 'aov': aov, **options})
        rises[case] = rise_shown(ctx, 'tessellation_' + case, r)
        said[case] = set_up_said(r)

    async with state_file.kept(ctx) as kept:
        size = state_file.pair(await in_designer(ctx, '_sf_sized(None)'), 'VIEWPORT')
        rest = state_file.at_rest(kept)
        plane = state3d.StateFields(mesh='plane', height_scale=3.0, tessellation=16)
        sphere = state3d.StateFields(mesh='sphere', height_scale=2.5, tessellation=5)
        try:
            # opened before the load: after it, the graph would put the height scale back (check_opening_a_graph_...)
            await ctx.c('open_graph', {'graph': RELIEF_GRAPH})
            state3d._state_write(kept.path, state3d._state_edited(rest, {**plane, 'camera': low_edge('plane', size)}))
            await in_designer(ctx, '_sf_load()\n' + state_file.OUTPUTS_PUT % RELIEF_GRAPH)
            await shot('flat', {'tessellation': 1})
            await shot('farther', {'zoom': -1})
            await shot('after', {})
            held.append(await held_now(ctx, kept, names))
            state3d._state_write(kept.path, state3d._state_edited(rest, sphere))
            await in_designer(ctx, '_sf_load()')
            await shot('default', {'graph': RELIEF_GRAPH, 'mesh': 'Plane', 'height_scale': 3, **LOW_EDGE})
            held.append(await held_now(ctx, kept, names))
        finally:
            await ctx.c('open_graph', ctx.G)  # the editor back on the category's graph
    detail = 'the edge rises and falls by %s rows | %s' % (rises, said)
    check(
        'screenshot_designer',
        flat,
        rises['flat'] <= 1 and re.match(r'3D view: tessellation 1\b', said['flat']) is not None,
        detail,
    )
    # the last shot's plane is as the user's, seen as their view is. At Height scale 1 the rows are under half of its
    least = max(10.0, rises['default'] * 2 / 3)
    # each on its own: min() passes over a NaN, a render without the edge (REVIEW.md TST-1399)
    check('screenshot_designer', farther, rises['farther'] >= least and rises['after'] >= least, detail)
    check(
        'screenshot_designer',
        default,
        rises['default'] >= 10 and ', height scale 3, tessellation 16 by default' in said['default'],
        detail,
    )
    check('screenshot_designer', back, held == [plane, sphere], 'held after each: %s' % held)


async def check_a_tessellation_is_refused_with_the_path_tracer_and_a_height_scale_leaves_it(ctx: Ctx) -> None:
    """With the GPU path tracer, a tessellation is refused before anything changes, with no render (the user,
    2026-12-16: "refuse this combo"). A height scale there shows the relief on Plane (hi-res), and says that the
    tessellation isn't set, and why. The Rasterizer is set back whatever happened."""
    refused = "screenshot_designer('3d', tessellation=...) is refused with the GPU path tracer before any change"
    left = "screenshot_designer('3d', height_scale=...) with the GPU path tracer shows the relief, no tessellation set"
    if skipped_in_users(ctx, shots=[refused, left]):
        return
    async with state_file.kept(ctx):
        try:
            picked = await in_designer(ctx, "print('PICKED=%s' % _sf_renderer('GPU path tracer'))")
            r = await ctx.c('screenshot_designer', {'panel': '3d', 'mesh': 'Plane (hi-res)', 'tessellation': 4})
            given: ToolArgs = {'mesh': 'Plane (hi-res)', 'height_scale': 3}
            shown = await ctx.c('screenshot_designer', {'panel': '3d', 'graph': RELIEF_GRAPH, **given, **LOW_EDGE})
        finally:
            back = await in_designer(ctx, "print('BACK=%s' % _sf_renderer('Rasterizer'))")
    set_so = (state_file.printed(picked, 'PICKED'), state_file.printed(back, 'BACK')) == ('True', 'True')
    why = 'with the GPU path tracer, as it takes much more memory there'
    check(
        'screenshot_designer',
        refused,
        set_so and not is_image(r) and 'tessellation is refused ' + why in text(r) and '3D view: ' not in text(r),
        'the renderer set, then back: %s | %s' % (set_so, ' '.join(text(r).split())[-400:]),
    )
    rise = rise_shown(ctx, 'path_traced', shown)  # 11 rows at most at Height scale 1 (the check of the two planes)
    check(
        'screenshot_designer',
        left,
        rise >= 12 and 'height scale 3, the tessellation not set ' + why in text(shown),
        'the edge rises and falls by %g rows | %s' % (rise, ' '.join(text(shown).split())[-400:]),
    )


async def check_a_mesh_file_shot_takes_no_tessellation_from_the_users_of_the_same_parts(ctx: Ctx) -> None:
    """The user's view showing a mesh file of two parts, `Left` and `Right`, each at tessellation 16, then a shot of
    another file of the same parts: a load gives each part the level the state file holds for the part of its name
    (designer_helpers/state3d.py), and a Save at the render holds both at Designer's own (REVIEW.md HLP-410: the second
    was at 16)."""
    name = "screenshot_designer('3d', mesh=<a mesh file>) takes no tessellation from the user's, of the same parts"
    if skipped_in_users(ctx, shots=[name]):
        return
    users, other = (state_file.two_parts_usda(ctx.scratch, file) for file in ('users.usda', 'other.usda'))
    copy, shot = (os.path.join(ctx.scratch, file) for file in ('two_parts.sbsscn', 'two_parts.png'))
    async with state_file.kept(ctx) as kept:
        await imported(ctx, kept.path, state3d._state_edited(kept.base, {'mesh': state3d._mesh_id(users)}))
        fine = re.sub(state_file.LEVEL, 'int(16)', state3d._state_text(kept.path))
        await imported(ctx, kept.path, fine)
        before = re.findall(state_file.LEVEL, state3d._state_text(kept.path))
        t = await in_designer(ctx, state_file.SET_UP_THEN_SAVED % (copy, shot, {'mesh': other}))
    at_render = re.findall(state_file.LEVEL, state3d._state_text(copy)) if os.path.isfile(copy) else []
    check(
        'screenshot_designer',
        name,
        before == ['int(16)'] * 2 and at_render == ['int(0)'] * 2,
        "the user's parts at %s, the shot's at %s | %s" % (before, at_render, ' '.join(t.split())[-200:]),
    )


async def check_a_level_set_in_designers_tessellation_field_outlasts_the_loads_and_a_shot_says_so(ctx: Ctx) -> None:
    """The Tessellation factor of the 3D view's Displacement button takes 1 to 16, and a Save holds the number it shows.
    Set there for the Cylinder, by a script sending the field's own signal, the level stays through a load of a file
    that holds another, and through another mesh loaded in between. So a shot of the Cylinder with another tessellation
    says the level shown (designer_helpers/state3d.py). The field is set to 1 last: in this Designer the Cylinder stays
    at 1 from then on, as an untouched mesh shows, and no other check sets its tessellation."""
    field = "the 3D view's Displacement button's Tessellation factor takes 1 to 16, and a Save holds its number"
    stays = "a load doesn't change the tessellation of a mesh whose Tessellation factor was set in Designer's field"
    said = "screenshot_designer('3d', tessellation=...) says the level Designer kept instead of the one asked"
    if skipped_in_users(ctx, field, stays, shots=[said]):
        return
    levels: list[StateFields | None] = []

    async def level(body: str) -> None:
        await in_designer(ctx, body)
        levels.append(await held_now(ctx, kept, ['tessellation']))

    async with state_file.kept(ctx) as kept:
        limits = state_file.printed(await in_designer(ctx, state_file.DISPLACEMENT_FIELDS), 'TESSELLATION')
        cylinder = state3d._state_edited(kept.base, {'mesh': 'cylinder', 'tessellation': 9})
        state3d._state_write(kept.path, cylinder)
        try:
            await level('_sf_load()\n' + state_file.TESSELLATION_SET % 3.0)
            state3d._state_write(kept.path, cylinder)
            await level('_sf_load()')
            state3d._state_write(kept.path, kept.base)
            await in_designer(ctx, '_sf_load()')
            given: ToolArgs = {'mesh': 'Cylinder', 'tessellation': 7}
            r = await ctx.c('screenshot_designer', {'panel': '3d', 'max_size': 128, **given})
        finally:
            state3d._state_write(kept.path, cylinder)
            await in_designer(ctx, '_sf_load()\n' + state_file.TESSELLATION_SET % 1.0)
    at_3: StateFields = {'tessellation': 3}
    check(
        'designer facts', field, limits == '(1.0, 16.0)' and levels[0] == at_3, 'from and to %s; %s' % (limits, levels)
    )
    check('designer facts', stays, levels == [at_3, at_3], 'set to 3, then a file at 9 loaded: %s' % levels)
    check(
        'screenshot_designer',
        said,
        is_image(r) and '3D view: Cylinder, tessellation 7 (but the view shows 3; ' in text(r),
        ' '.join(text(r).split())[-400:],
    )


async def check_opening_a_graph_puts_the_material_back_at_designers_own_tiling_and_height_scale(ctx: Ctx) -> None:
    """A material at tiling 2 and Height scale 3. METAL_GRAPH opened in the editor puts its outputs on the mesh, and a
    Save then holds both at Designer's own, 1. Put there by the Explorer's menu, as graph= and a relink do, the same
    outputs leave both as they are (designer_helpers/state3d.py; REVIEW.md TST-1392). Designer's "View outputs in 3D
    view when opening a graph" preference is at its default."""
    fact = "a graph opened in the editor puts the material's tiling and Height scale at Designer's own, the Explorer's "
    fact += 'menu leaves them'
    if skipped_in_users(ctx, fact):
        return
    users = state3d.StateFields(tiling=2.0, height_scale=3.0)
    held: list[StateFields | None] = []
    async with state_file.kept(ctx) as kept:
        rest = state_file.at_rest(kept)
        try:
            for opened in (False, True):
                state3d._state_write(kept.path, state3d._state_edited(rest, users))
                await in_designer(ctx, '_sf_load()' + ('' if opened else '\n' + state_file.OUTPUTS_PUT % METAL_GRAPH))
                if opened:
                    await ctx.c('open_graph', {'graph': METAL_GRAPH})
                held.append(await held_now(ctx, kept, ['tiling', 'height_scale']))
        finally:
            await ctx.c('open_graph', ctx.G)  # the editor back on the category's graph
    own = state3d.StateFields(tiling=1.0, height_scale=1.0)
    check('designer facts', fact, held == [users, own], 'by the menu, then opened: %s' % held)


async def check_shots_keep_the_material_of_a_view_whose_graph_cant_be_put_back(ctx: Ctx) -> None:
    """The user's view showing METAL_GRAPH's outputs, the editor on DIFFUSE_GRAPH, whose relink is refused once Designer's
    menu listed the channels (REVIEW.md HLP-405, HLP-408). Two shots in a row: one of a mesh file with a view, which
    makes a Save after its first load, then a camera's, whose first Save finds the view following no graph. Then the
    user's own default state, saved with METAL_GRAPH's textures and loaded, as when Designer starts, and a camera's shot
    over it. The view renders as before after each, and the user's default state file and its textures are theirs
    (designer_helpers/scene3d.py; REVIEW.md HLP-401). Each of the three lost the material before."""
    lost = "screenshot_designer('3d') twice leaves the user's material on a view whose graph can't be put back"
    own = "screenshot_designer('3d') leaves the material of the user's own default state, and its files"
    if skipped_in_users(ctx, shots=[lost, own]):
        return
    one = state_file.one_material_obj(ctx.scratch)
    said: list[str] = []

    async def shot(name: str, options: ToolArgs) -> str:
        r = await ctx.c('screenshot_designer', {'panel': '3d', **options})
        said.append(set_up_said(r))
        return render_saved(ctx, 'hlp401_' + name, r)

    async with state_file.kept(ctx) as kept:
        shown = '_sf_load()\n' + state_file.OUTPUTS_PUT % METAL_GRAPH
        try:
            await ctx.c('open_graph', {'graph': DIFFUSE_GRAPH})
            state3d._state_write(kept.path, state_file.at_rest(kept))
            await in_designer(ctx, shown)
            before = await shot('before', {})
            await shot('file', {'mesh': one, 'view': 'Top'})
            await shot('camera', {'orbit': [30, 0]})
            after = await shot('after', {})
            state3d._state_write(kept.path, state_file.at_rest(kept))
            await in_designer(ctx, shown)
            await in_designer(ctx, '_sf_save()')  # their default state, with its textures
            await in_designer(ctx, '_sf_load()')
            theirs = kept_files(kept.path)
            await shot('own', {'orbit': [30, 0]})
            files = kept_files(kept.path)
            after_own = await shot('after_own', {})
        finally:
            await ctx.c('open_graph', ctx.G)  # the editor back on the category's graph
    twice, over_own = mesh_renders.apart(before, after), mesh_renders.apart(before, after_own)
    detail = '%.2f, then %.2f grey levels from the view before | %s' % (twice, over_own, ' | '.join(said))
    # the first shot found the view following a graph, so the render before shows its material
    check('screenshot_designer', lost, twice < 1 and 'of usage diffuse, has no channel' in said[1], detail)
    kept_own = files == theirs and len(theirs) > 1
    check('screenshot_designer', own, over_own < 1 and kept_own, 'files kept %s | %s' % (kept_own, detail))


# the yaws a glossy plane is seen from, 5 degrees above: the one the default light stands in front of first, then one
# 60 degrees off it on each side
LIGHT_YAWS = (-104, -164, -44)


async def check_the_default_light_whitens_a_glossy_plane_seen_low_from_yaw_minus_104(ctx: Ctx) -> None:
    """With no default 3D state of the user's own, a Designer starts with the environment panorama_map at rotation 0.
    Its light stands in front of a camera at yaw -104: a glossy plane seen 5 degrees above from there comes out white,
    and darker from 60 degrees off on each side. Measured 2026-12-22 on the Plane, grey at roughness 0.05
    (GLOSSY_GRAPH), as the mesh's mean grey: 239 at -104, 226 to 242 from -134 to -74, 113 at -164, 190 at -44 and 108
    at 76. At roughness 0.9 it was 112 to 126 from every yaw. Skipped in the user's Designer, and in one the run started
    off macOS, which has no home of its own: each may start from the user's own default 3D state."""
    default = "with no default 3D state of the user's own, a Designer starts with panorama_map at rotation 0"
    whitens = 'the default light whitens a glossy plane seen low from yaw -104, and less from 60 degrees off'
    if ctx.was_running or sys.platform != 'darwin':
        why = (
            "the user's Designer shows the user's own environment"
            if ctx.was_running
            else "off macOS, the run's Designer has no home of its own: it starts from the user's saved default 3D state, if any"
        )
        for name in (default, whitens):
            skip('designer facts', name, why)
        return
    t = text(await ctx.c('screenshot_designer', {'panel': '3d', 'as_text': True}))
    check(
        'designer facts',
        default,
        '\nenvironment: panorama_map\n' in t and '\nenvironment_rotation: 0\n' in t,
        ' / '.join(t.strip().splitlines()),
    )
    greys: dict[int, float] = {}
    for yaw in LIGHT_YAWS:
        r = await ctx.c(
            'screenshot_designer',
            {
                'panel': '3d',
                'graph': GLOSSY_GRAPH,
                'mesh': 'Plane',
                'view': 'Front',
                'orbit': [yaw, 5],
                'environment': 'panorama_map',
                'environment_rotation': 0,
                'max_size': 320,
            },
        )
        greys[yaw] = mesh_renders.mesh_grey(render_saved(ctx, 'light_yaw_%d' % yaw, r))
    lit = greys[LIGHT_YAWS[0]]
    check(
        'designer facts',
        whitens,
        lit >= 200 and all(lit > greys[yaw] + 30 for yaw in LIGHT_YAWS[1:]),
        "the mesh's mean grey by yaw: %s" % ', '.join('%d: %.0f' % item for item in greys.items()),
    )


async def check_the_3d_views_state_file_is_saved_and_loaded_in_designers_own_home_showing_nothing(ctx: Ctx) -> None:
    """Save Current State As Default and Reset Scene, where the file is and what they show (state_file.py)."""
    F = 'designer facts'
    what = "Save Current State As Default and Reset Scene: the state file in Designer's own home, nothing shown"
    if skipped_in_users(ctx, what):
        return
    from server_tools.core import _designer_data_dir

    async with state_file.kept(ctx) as kept:
        t = await in_designer(ctx, state_file.ENTRIES)
        saved = state3d._state_text(kept.path) if os.path.isfile(kept.path) else ''
    home, version = state_file.printed(t, 'HOME') or '', state_file.printed(t, 'VERSION') or ''
    where = os.path.join(_designer_data_dir(home), '.'.join(version.split('.')[:2]), state_file.NAME)
    format_version = state_file.fields(saved).get('/settingsInfo/version') if saved else None
    untrue = [key for key in state_file.ENTRIES_SAID if state_file.printed(t, key) != 'True']
    check(
        F,
        what,
        # common.PORT, read now: alone.run(port=...) sets it after this module is imported
        home == os.path.join(common.agent_folder(common.PORT), 'home')
        and state_file.printed(t, 'PATH') == where
        and format_version == state3d.STATE_VERSION
        and not untrue,
        'not so: %s; format version %s; %s' % (untrue, format_version, ' '.join(t.split())[-200:]),
    )


# what the 3D view as text says of state_file.SET_UP_THEN_SAVED's shot as it renders, its fields before the camera
RENDERED_SAID = [
    'mesh: Sphere',
    'tiling: 2.5',
    'environment: airport',
    'environment_rotation: 90',
    'environment_exposure: 1.5',
]
# what it says of the shot's shader model, height scale and tessellation, 16 by default, after the camera
RENDERED_LAST = ['shader_model: AdobeStandardMaterial', 'height_scale: 2.5', 'tessellation: 16']
# the shot's options: every field but the camera, then the state file checks' graph's outputs put on the mesh
AS_IT_RENDERS = {
    'graph': STATE_GRAPH,
    'mesh': 'Sphere',
    'tiling': 2.5,
    'environment': 'airport',
    'environment_rotation': 90,
    'environment_exposure': 1.5,
    'shader_model': 'AdobeStandardMaterial',
    'height_scale': 2.5,
}
RELINKED_MODEL = 'UsdPreviewSurface'  # the model of the shot after which the editor's graph is relinked


def held_shader(path: str) -> str | None:
    """The shader model a Save copied to `path` holds; None when nothing was copied there."""
    return state3d._state_fields(state3d._state_text(path), ['shader'])['shader'] if os.path.isfile(path) else None


async def check_a_3d_shots_set_up_is_designers_state_as_it_renders(ctx: Ctx) -> None:
    """A shot's mesh, tiling, light, shader model and height scale, through the state file, are what Designer holds as
    it renders, as a Save then writes them and state3d.py reads them: the tiling written with no *, the background's map
    the environment's (designer_helpers/scene3d.py). The tiling, the model and the height scale are of one material, in
    a load switching the mesh too, and `graph=`'s outputs put on the mesh after that load keep them (AS_IT_RENDERS). The
    user's camera is put away from Frame's framing first: the shot's new mesh is framed as the Scene menu frames it, the
    user's camera's direction kept (check_the_scene_menus_mesh_switch_...). The 3D view as text's reader, run as the
    shot renders, says the shot's mesh, tiling, light, shader model and height scale (ROADMAP items 85, 88). Then, the
    view showing the graph's outputs and the editor on the graph, a shot of another model alone keeps it at its render,
    the graph relinked after its load (REVIEW.md TST-982)."""
    what = (
        "screenshot_designer('3d', graph=...)'s mesh, tiling, light, shader model and height scale are Designer's"
        " state as it renders, the graph's outputs on the mesh"
    )
    framed = "screenshot_designer('3d', mesh=...) frames the new mesh from the user's camera's direction"
    shown = (
        "the 3D view as text's reader says a 3D shot's mesh, tiling, light, shader model and height scale as it renders"
    )
    relinked = (
        "screenshot_designer('3d', shader_model=...) keeps the model at its render, the editor's graph relinked after"
        ' its load'
    )
    if skipped_in_users(ctx, shots=[what, framed, shown, relinked]):
        return
    c = ctx.c
    copy, again = (os.path.join(ctx.scratch, 'state_saved_as_%s.sbsscn' % name) for name in ('rendered', 'relinked'))
    shot = os.path.join(ctx.scratch, 'state_shot.png')
    async with state_file.kept(ctx) as kept:
        at = state_camera.pose(kept.base)
        users = state3d.Pose(state_camera.UNFRAMED, 60.0, 15.0, at.distance * 1.4)
        state3d._state_write(kept.path, state3d._state_edited(kept.base, {'camera': users}))
        t = await in_designer(ctx, state_file.DOCKED_THEN_LOADED)
        viewport = state_file.pair(t, 'VIEWPORT')
        t = await in_designer(ctx, state_file.SET_UP_THEN_SAVED % (copy, shot, AS_IT_RENDERS))
        await c('open_graph', ctx.G)  # another graph, then STATE_GRAPH: its outputs on the mesh, the editor on it
        await c('open_graph', {'graph': STATE_GRAPH})
        try:
            relinked_t = await in_designer(
                ctx, state_file.SET_UP_THEN_SAVED % (again, shot, {'shader_model': RELINKED_MODEL})
            )
        finally:
            await c('open_graph', ctx.G)  # the editor back on the category's graph
        saved = state3d._state_text(copy) if os.path.isfile(copy) else ''
    model = held_shader(again)
    said_again, linked_again = state_file.at_the_render(relinked_t)
    check(
        'screenshot_designer',
        relinked,
        model == state3d.SHADER_MODELS[RELINKED_MODEL]
        and 'shader_model: ' + RELINKED_MODEL in said_again
        and linked_again
        and 'no longer follows' not in relinked_t,
        'held at the render %s, linked %s | %s' % (model, linked_again, ' '.join(relinked_t.split())[-200:]),
    )
    if not saved:
        check('screenshot_designer', what, False, 'nothing saved as the shot rendered: %s' % ' '.join(t.split())[-200:])
        check('screenshot_designer', framed, False, 'nothing saved as the shot rendered')
        check('screenshot_designer', shown, False, 'nothing saved as the shot rendered')
        return
    said, linked = state_file.at_the_render(t)
    check(
        'screenshot_designer',
        shown,
        said[:5] == RENDERED_SAID and said[6:9] == RENDERED_LAST,
        ' / '.join(said) or ' '.join(t.split())[-200:],
    )
    values = state3d._state_fields(saved, NOT_THE_CAMERA)
    held = state_file.fields(saved)
    tiling = held.get('/database/materials/materials/_1/material/parameters/___usd___tiling')
    background = held.get('/database/scene_textures/panorama')
    check(
        'screenshot_designer',
        what,
        values
        == {
            'mesh': 'sphere',
            'tiling': 2.5,
            'environment': state_file.AIRPORT,
            'rotation': 0.25,
            'exposure': 1.5,
            'shader': state3d.SHADER_MODELS['AdobeStandardMaterial'],
            'height_scale': 2.5,
            'tessellation': 16,  # by default, with the height scale
        }
        and tiling == 'float(2.5)'
        and background == '[(loaderType)(file)][(file)(%s)]' % state_file.AIRPORT
        and linked,
        '%s; the tiling written %s, the background %s, linked %s' % (values, tiling, background, linked),
    )
    rendered = state_camera.pose(saved)
    check(
        'screenshot_designer',
        framed,
        state_camera.alike(rendered, state3d._reframed(users, 'sphere', viewport)),
        'the user at %s; as it rendered %s' % (state_camera.said(users), state_camera.said(rendered)),
    )


async def check_the_state_files_rotation_is_in_turns_and_its_intensity_the_exposure(ctx: Ctx) -> None:
    """A state file with the tiling 2.3, the environment's rotation 0.3 and its intensity 0.7, loaded: Designer's own
    Environment > Edit properties shows 108 degrees and an Exposure of 0.7, the units the set-up writes them in. A Save
    then holds each as the 32-bit float Designer holds, to 9 significant digits, so the set-up compares them so
    (state3d.py, _float32)."""
    units = "the state file's environment rotation is in turns and its intensity the Exposure, as Designer shows them"
    held = "Designer holds the state file's tiling, rotation and exposure as 32-bit floats, and saves them so"
    if skipped_in_users(ctx, units, held):
        return
    async with state_file.kept(ctx) as kept:
        edited = state3d._state_edited(kept.base, {'tiling': 2.3, 'rotation': 0.3, 'exposure': 0.7})
        state3d._state_write(kept.path, edited)
        t = await in_designer(ctx, state_file.LOADED_THEN_SAVED + '\n_sf_environment_shown()')
        saved = state3d._state_text(kept.path)
    shown = [float(state_file.printed(t, key) or 'nan') for key in ('DEGREES', 'EXPOSURE')]
    check(
        'designer facts',
        units,
        abs(shown[0] - 108) < 1e-3 and abs(shown[1] - 0.7) < 1e-6,
        'degrees %s, exposure %s | %s' % (*shown, ' '.join(t.split())[-150:]),
    )
    # each number's text as saved, where state3d.py finds it
    numbers = [state3d._located(saved, field)[0].group(2) for field in ('tiling', 'rotation', 'exposure')]
    check('designer facts', held, numbers == ['2.29999995', '0.300000012', '0.699999988'], 'saved: %s' % numbers)


async def check_a_dropped_maps_url_is_the_one_the_set_up_writes(ctx: Ctx) -> None:
    """Designer's maps dropped on the 3D view, as from its Library: a Save holds each as the URL
    view3d._environment_maps gives it, `sd-3dview-maps://` and the file's name, a space and a capital kept. A graph's
    outputs on the mesh, the folder beside the state file holds their textures, and no map (state3d.py; all 34
    measured, 2026-11-26)."""
    what = "a map dropped on the 3D view is saved as the URL the set-up writes, and isn't copied beside the state file"
    if skipped_in_users(ctx, what):
        return
    c = ctx.c
    async with state_file.kept(ctx):
        await c('open_graph', ctx.G)  # another graph, then STATE_GRAPH: its outputs on the mesh
        await c('open_graph', {'graph': STATE_GRAPH})
        t = await in_designer(ctx, state_file.DROPPED % ['studio 02', 'Soft_1Front'])
        await c('open_graph', ctx.G)  # the editor back on the category's graph
    dropped = [line.split('=', 1)[1].split('|') for line in t.splitlines() if line.startswith('DROPPED=')]
    check(
        'designer facts',
        what,
        len(dropped) == 2
        and all(
            saved == written and 'default_baseColor.png' in files and not re.search(r'\.(exr|hdr)', files)
            for _, saved, written, files in dropped
        ),
        '; '.join(' '.join(d) for d in dropped) or ' '.join(t.split())[-200:],
    )


async def check_the_scene_menus_mesh_switch_frames_the_mesh_from_the_cameras_direction(ctx: Ctx) -> None:
    """Each mesh picked in the Scene menu, with no Frame, from a camera put at another direction, away from any mesh's
    framing: the file holds the mesh by the table's id, and the camera keeps its direction and looks at the new mesh's
    point from its distance at the viewport's aspect (state3d._framing), docked and floated wider than tall. mesh=
    frames the new mesh so, through the state file (designer_helpers/scene3d.py)."""
    switched = "the Scene menu's mesh switch frames the mesh from the camera's direction, in a viewport %s"
    sizes = {'docked': None, 'wider than tall': (700, 420)}
    if skipped_in_users(ctx, *(switched % size for size in sizes)):
        return
    async with state_file.kept(ctx) as kept:
        # each a mesh the view doesn't show as it is picked: one shown already, picked again, changes nothing
        docked = ['Plane', 'Torus', 'Cylinder', 'Mat ball', 'Sphere', 'Cloth']
        if state3d.FRAMING[docked[0]][0] == state3d._state_fields(kept.base, ['mesh'])['mesh']:
            docked = docked[1:] + docked[:1]
        wider = ['Torus', 'Plane'] if docked[-1] == 'Plane' else ['Plane', 'Torus']
        meshes = {'docked': docked, 'wider than tall': wider}
        at = state_camera.pose(kept.base)
        away = state3d.Pose(state_camera.UNFRAMED, 30.0, 20.0, at.distance * 1.4)
        state3d._state_write(kept.path, state3d._state_edited(kept.base, {'camera': away}))
        await in_designer(ctx, '_sf_load()')
        switches = [
            (
                size,
                [
                    (mesh, os.path.join(ctx.scratch, 'state_switched_%d_%d.sbsscn' % (i, j)))
                    for j, mesh in enumerate(meshes[name])
                ],
            )
            for i, (name, size) in enumerate(sizes.items())
        ]
        t = await in_designer(ctx, state_file.SWITCHED % switches)
        seen = [state_file.pair(line, 'VIEWPORT') for line in t.splitlines() if line.startswith('VIEWPORT=')]
    for i, (name, (_, pairs)) in enumerate(zip(sizes, switches, strict=True)):
        if len(seen) <= i:
            check('designer facts', switched % name, False, 'no viewport said: %s' % ' '.join(t.split())[-200:])
            continue
        off = []
        for mesh, path in pairs:
            got = state3d._state_fields(state3d._state_text(path), ['mesh', 'camera']) if os.path.isfile(path) else None
            mesh_id = state3d.FRAMING[mesh][0]  # the mesh's id in the file, which the table holds
            want = state3d._reframed(away, mesh_id, seen[i])
            if got is None or got['mesh'] != mesh_id or not state_camera.alike(got['camera'], want):
                held = got and '%s %s' % (got['mesh'], state_camera.said(got['camera']))
                off.append('%s %s, framed %s' % (mesh, held, state_camera.said(want)))
        check(
            'designer facts',
            switched % name,
            not off,
            'viewport %dx%d; %s' % (*seen[i], '; '.join(off) or 'each mesh framed so'),
        )


async def check_a_state_file_with_another_mesh_loads_it_keeping_the_files_camera(ctx: Ctx) -> None:
    """A state file with another mesh's id and a camera away from that mesh's framing, loaded: Designer shows the mesh
    and keeps the file's camera, framing nothing, so the set-up writes the camera framed with the mesh (state3d.py)."""
    what = "a state file with another mesh loads it with the file's camera: Designer doesn't frame the new mesh"
    if skipped_in_users(ctx, what):
        return
    async with state_file.kept(ctx) as kept:
        held = state3d._state_fields(kept.base, ['mesh', 'camera'])
        other = 'plane' if held['mesh'] != 'plane' else 'sphere'
        written = state3d.Pose(state_camera.UNFRAMED, 60.0, 15.0, held['camera'].distance * 1.3)
        state3d._state_write(kept.path, state3d._state_edited(kept.base, {'mesh': other, 'camera': written}))
        t = await in_designer(ctx, '_sf_sized(None)\n' + state_file.LOADED_THEN_SAVED)
        after = state3d._state_fields(state3d._state_text(kept.path), ['mesh', 'camera'])
    framed = state3d._reframed(written, other, state_file.pair(t, 'VIEWPORT'))
    check(
        'designer facts',
        what,
        after['mesh'] == other
        and state_camera.alike(after['camera'], written)
        and not state_camera.alike(after['camera'], framed),
        'mesh %s, camera %s; written %s, framed %s'
        % (after['mesh'], state_camera.said(after['camera']), state_camera.said(written), state_camera.said(framed)),
    )


# the materials each mesh file maps, as the Materials menu names those in use (measured 2026-11-27): the project's OBJ
# one per object, Designer's box.fbx its default, the Samba FBX its own two
OBJ_MATERIALS = ['first', 'second']
BOX_MATERIALS = ['Default (overridden)']
SAMBA_MATERIALS = ['Alpha_Body_MAT', 'Alpha_Joints_MAT']


def ended_with(said: state_file.Imported, materials: list[str]) -> bool:
    """Whether state_file.IMPORTED printed of a mesh file's load what imported_as says, the view settled or not: a
    check that only needs the mesh shown (REVIEW.md TST-1008)."""
    return {**said, 'SETTLED': 'True'} == imported_as(materials)


def imported_as(materials: list[str]) -> state_file.Imported:
    """What state_file.IMPORTED prints of a mesh file's load whose import ends with `materials` in use: none in use and
    no mesh checked as Reset Scene returns, then those, and the view settled."""
    return state_file.Imported(AT_TRIGGER='[[], []]', ENDED='True', IMPORTED=repr([materials, []]), SETTLED='True')


async def check_a_mesh_files_import_ends_once_the_materials_menu_lists_its_materials(ctx: Ctx) -> None:
    """A state file holding a mesh file of the user's own by its file:// URL, loaded: as Reset Scene returns, the
    Materials menu lists no material in use and the Scene menu checks no mesh; once the import has ended, the Materials
    menu lists the file's own materials, and a Save then holds the mesh: a load of a mesh file waits for its materials
    (designer_helpers/scene3d.py, _state_load; REVIEW.md HLP-283, HLP-289; the lead, 2026-11-27). That the Samba FBX's
    import outlasts the view's restart and settle was measured once (scene3d.py), and isn't checked here. The project's OBJ maps two materials, Designer's box.fbx one and
    the Samba FBX two; a reload of the Samba FBX, its camera alone changed, imports it again, and holds that camera. A
    3D shot with a camera option over the Samba FBX takes each load as ended then: it says nothing of a view that
    hadn't settled, and a Save after it holds the FBX, which its put-back loaded again."""
    fact = "a mesh file's import ends once the Materials menu lists its own materials, %s"
    cases = ['the OBJ', 'box.fbx', 'the Samba FBX', 'the Samba FBX again']
    shot = "screenshot_designer('3d') over the Samba FBX takes each load as ended once its import ended"
    if skipped_in_users(ctx, *(fact % case for case in cases), shots=[shot]):
        return
    box = state_file.printed(await in_designer(ctx, state_file.BOX_PATH), 'BOX')
    if not box:
        check('designer facts', fact % 'box.fbx', False, "Designer's resources hold no python/tests/assets/box.fbx")
        return
    moved = state3d.Pose(state_camera.UNFRAMED, 60.0, 15.0, 400.0)
    # each case's mesh file, the materials it maps, and the camera loaded with it (None: the one before, kept)
    rows = zip(
        cases,
        [state_file.OBJ, box, state_file.SAMBA, state_file.SAMBA],
        [OBJ_MATERIALS, BOX_MATERIALS, SAMBA_MATERIALS, SAMBA_MATERIALS],
        [None, None, None, moved],
        strict=True,
    )
    read: list[tuple[str, state_file.Imported, StateFields | None, bool]] = []
    async with state_file.kept(ctx) as kept:
        content = kept.base
        for case, path, materials, camera in rows:
            content = state3d._state_edited(content, {'mesh': state3d._mesh_id(path)})
            content = state3d._state_edited(content, {'camera': camera}) if camera is not None else content
            said = await imported(ctx, kept.path, content)
            held = state_file.saved_fields(kept.path, ['mesh', 'camera'])
            ok = (
                ended_with(said, materials)
                and held is not None
                and held['mesh'] == state3d._mesh_id(path)
                and (camera is None or state_camera.alike(held['camera'], camera))
            )
            read.append((case, said, held, ok))
        r = await ctx.c('screenshot_designer', ORBIT)
        await in_designer(ctx, '_sf_save()')
        after = state_file.saved_fields(kept.path, ['mesh'])
    for case, said, held, ok in read:
        check(
            'designer facts',
            fact % case,
            ok,
            'read %s; the state saved holds %s' % (said, held and (held['mesh'], state_camera.said(held['camera']))),
        )
    check(
        'screenshot_designer',
        shot,
        is_image(r)
        and "hadn't settled" not in text(r)
        and '3D view: put back as it was' in text(r)
        and after == {'mesh': state3d._mesh_id(state_file.SAMBA)},
        'the state saved after holds %s | %s'
        % (after, ' / '.join(line for line in text(r).splitlines() if line.startswith('3D view'))[-250:]),
    )


def ten_cubes(viewport: tuple[float, float], yaw: float, pitch: float) -> state3d.Pose:
    """The pose Designer's Frame gives the project's OBJ, ten times the Cube, from `yaw` and `pitch`: ten times the
    Cube's point and distance at the viewport's aspect (state3d._framing)."""
    target, distance = state3d._framing('cube', viewport)
    return state3d.Pose((target[0] * 10, target[1] * 10, target[2] * 10), yaw, pitch, distance * 10)


async def check_designers_frame_frames_a_mesh_file_as_its_size_says(ctx: Ctx) -> None:
    """The project's OBJ, ten times the Cube, loaded, then Designer's own Frame from the camera's direction, and from
    Camera > Top: each looks at ten times the Cube's point, the middle of the OBJ, from ten times the Cube's distance
    at the viewport's aspect, the direction kept. So mesh= frames a mesh file by Frame, and view= turns Frame's pose
    (designer_helpers/scene3d.py; the user, 2026-11-27)."""
    fact = "Designer's Frame frames a mesh file as its size says, from the camera's direction and from Top"
    if skipped_in_users(ctx, fact):
        return
    # Frame from the camera's direction (None), then from Top, each saved there
    views = {view: os.path.join(ctx.scratch, 'state_framed_obj_%s.sbsscn' % view) for view in (None, 'Top')}
    async with state_file.kept(ctx) as kept:
        obj = state3d._state_edited(kept.base, {'mesh': state3d._mesh_id(state_file.OBJ)})
        said = await imported(ctx, kept.path, obj)
        at = state_camera.pose(kept.base)  # the camera a load of another mesh keeps (state3d.py)
        t = await in_designer(ctx, '_sf_sized(None)\n' + state_file.VIEWED % (list(views.items()), None))
    viewport = state_file.pair(t, 'VIEWPORT')
    framed = [state_file.saved_fields(path, ['camera']) for path in views.values()]
    wanted = [ten_cubes(viewport, at.yaw, at.pitch), ten_cubes(viewport, *state3d.VIEW_DIRECTIONS['Top'])]
    check(
        'designer facts',
        fact,
        ended_with(said, OBJ_MATERIALS)
        and all(got and state_camera.alike(got['camera'], want) for got, want in zip(framed, wanted, strict=True)),
        'the load %s; viewport %dx%d; framed %s, the OBJ ten cubes %s'
        % (
            said,
            *viewport,
            [got and state_camera.said(got['camera']) for got in framed],
            [state_camera.said(w) for w in wanted],
        ),
    )


def materials_said(materials: dict[str, state_file.Material]) -> str:
    """Each material's outputs and Override Material, as said under a failed check."""
    return ', '.join('%s %s %s' % (k, v.linked, v.overridden) for k, v in materials.items())


def every_material(held: dict[str, state_file.Material], ids: list[str], printed: str) -> tuple[bool, str]:
    """Whether a Save at a graph= shot's render holds the graph's outputs on each material of `ids`, each overridden,
    and the shot answered Designer's menu asking which once per material, the menu transparent and click-through
    (state_file.MENU_LOOKS printed in `printed`); what they were."""
    looks: list[str] = re.findall(r'^MENU materialSelectionMenu (.*)$', printed, re.M)
    ok = all(i in held and held[i].linked and held[i].overridden for i in ids)
    return ok and looks == ['opacity=0 through=True'] * len(ids), 'at the render: %s; the menus of materials %s' % (
        materials_said(held),
        looks,
    )


# the mesh-file framing check's cases: the user's view, the OBJ, from Top, the Samba FBX, box.fbx (REVIEW.md TST-1023)
FramedCase = Literal['user', 'obj', 'top', 'samba', 'box']


async def check_a_3d_shot_shows_a_mesh_file_framed_by_designers_frame(ctx: Ctx) -> None:
    """screenshot_designer('3d', mesh=<a mesh file's path>): the shot's state as it renders holds the file by its URL,
    the 3D view as text's reader says its path, and the render shows the mesh (ROADMAP item 84):
    - the project's OBJ, copied into a folder whose name holds a #, which a URL reads as a fragment unless encoded, and
      a |, which Designer saves encoded (state3d._mesh_id; REVIEW.md HLP-300, HLP-308): the saved id the one written,
      in both its materials' colours, framed by Designer's Frame from the user's camera's direction at ten times the
      Cube's distance (check_designers_frame_frames_a_mesh_file_...);
    - with view='Top', framed so from Top, in a second load from Frame's pose;
    - the Samba FBX with graph=, its import waited for: its pixels against the user's view's render, and the graph's
      outputs on both its materials, each overridden, Designer's menu asking which answered once per material, made
      transparent and click-through (the user, 2026-11-27, "Every material"; REVIEW.md HLP-312);
    - Designer's box.fbx with a tiling and graph=: the tiling in its one material, written in a second load after its
      import, and the graph's outputs on it (designer_helpers/scene3d.py; the lead, 2026-11-27). Its tessellation is
      Designer's own, not the user's 16, though its part has the name of their mesh's (REVIEW.md HLP-406)."""
    names: dict[FramedCase, str] = {
        'obj': "screenshot_designer('3d', mesh=<an OBJ, a # and a | in its path>) shows it, framed by Designer's Frame,"
        ' in its two materials',
        'top': "screenshot_designer('3d', mesh=<an OBJ>, view='Top') frames it from Top in a second load",
        'samba': "screenshot_designer('3d', mesh=<the Samba FBX>, graph=...) shows it once its import has ended, the"
        " graph's outputs on both its materials",
        'box': "screenshot_designer('3d', mesh=<box.fbx>, tiling=..., graph=...) tiles its one material, outputs on it,"
        " not at the tessellation of the user's mesh",
    }
    if skipped_in_users(ctx, shots=list(names.values())):
        return
    box = state_file.printed(await in_designer(ctx, state_file.BOX_PATH), 'BOX') or ''
    # a # and a |, which Designer saves as %23 and %7C (REVIEW.md HLP-300, HLP-308); its .mtl beside it
    hashed = os.path.join(ctx.scratch, 'mesh #2|', os.path.basename(state_file.OBJ))
    os.makedirs(os.path.dirname(hashed), exist_ok=True)
    for path in (state_file.OBJ, os.path.splitext(state_file.OBJ)[0] + '.mtl'):
        shutil.copy(path, os.path.dirname(hashed))
    options: dict[FramedCase, ToolArgs] = {
        'user': {},
        'obj': {'mesh': hashed},
        'top': {'mesh': state_file.OBJ, 'view': 'Top'},
        'samba': {'mesh': state_file.SAMBA, 'graph': STATE_GRAPH},
        'box': {'mesh': box, 'tiling': 2.0, 'graph': STATE_GRAPH},
    }
    copies = {case: os.path.join(ctx.scratch, 'state_mesh_file_%s.sbsscn' % case) for case in options}
    shots = {case: os.path.join(ctx.scratch, 'mesh_file_%s.png' % case) for case in options}
    printed: dict[FramedCase, str] = {}
    async with state_file.kept(ctx) as kept:
        at = state_camera.pose(kept.base)
        viewport = state_file.pair(await in_designer(ctx, '_sf_sized(None)'), 'VIEWPORT')
        state3d._state_write(kept.path, state3d._state_edited(kept.base, {'tessellation': 16}))
        await in_designer(ctx, '_sf_load()')
        for case, given in options.items():
            code = state_file.MENU_LOOKS + state_file.SET_UP_THEN_SAVED % (copies[case], shots[case], given)
            printed[case] = await in_designer(ctx, code)
    saved = {case: state_file.saved_fields(path, ['mesh', 'camera']) for case, path in copies.items()}
    held = {case: fields for case, fields in saved.items() if fields is not None}  # a Save at the render held them

    # the shot's state as it rendered holds the file, said by its path
    def rendered(case: FramedCase, mesh: str) -> bool:
        said, _ = state_file.at_the_render(printed[case])
        return (
            case in held
            and held[case]['mesh'] == state3d._mesh_id(mesh)
            and said[:1] == ['mesh: ' + mesh]
            and os.path.isfile(shots[case])
        )

    def detail(case: FramedCase) -> str:
        camera = state_camera.said(held[case]['camera']) if case in held else 'nothing saved'
        return '%s | %s' % (camera, ' '.join(printed[case].split())[-200:])

    red, blue = mesh_renders.coloured(shots['obj']) if os.path.isfile(shots['obj']) else (0.0, 0.0)
    framed = ten_cubes(viewport, at.yaw, at.pitch)
    check(
        'screenshot_designer',
        names['obj'],
        rendered('obj', hashed) and state_camera.alike(held['obj']['camera'], framed) and min(red, blue) > 0.01,
        'red %.3f, blue %.3f of the render; framed %s; %s' % (red, blue, state_camera.said(framed), detail('obj')),
    )
    top = ten_cubes(viewport, *state3d.VIEW_DIRECTIONS['Top'])
    check(
        'screenshot_designer',
        names['top'],
        rendered('top', state_file.OBJ) and state_camera.alike(held['top']['camera'], top),
        'framed %s; %s' % (state_camera.said(top), detail('top')),
    )
    samba = mesh_renders.shown(shots['samba']) if rendered('samba', state_file.SAMBA) else 0.0
    apart = mesh_renders.apart(shots['samba'], shots['user']) if samba else float('nan')
    on_both = every_material(state_file.saved_materials(copies['samba']), SAMBA_MATERIALS, printed['samba'])
    check(
        'screenshot_designer',
        names['samba'],
        samba > 0.01 and apart > 1 and on_both[0],
        "shown on %.3f of the render, %.2f grey levels from the user view's; %s; %s"
        % (samba, apart, on_both[1], detail('samba')),
    )
    tiled = state_file.saved_fields(copies['box'], ['tiling', 'tessellation'])
    users = state_file.saved_fields(copies['user'], ['tessellation'])
    _, linked = state_file.at_the_render(printed['box'])
    # its geometry by pixels too (REVIEW.md TST-1002: a runner measured 0.334 for box.fbx, 0.0 for an empty view)
    box_shown = mesh_renders.shown(shots['box']) if os.path.isfile(shots['box']) else 0.0
    check(
        'screenshot_designer',
        names['box'],
        bool(box)
        and rendered('box', box)
        and tiled == {'tiling': 2.0, 'tessellation': 1}
        and users == {'tessellation': 16}
        and linked
        and box_shown > 0.01,
        "%s, the user's %s, linked %s, shown on %.3f of the render; %s"
        % (tiled, users, linked, box_shown, detail('box')),
    )


async def check_a_mesh_file_shown_already_takes_no_load_and_the_3d_view_as_text_says_its_path(ctx: Ctx) -> None:
    """The user's view showing the project's OBJ, their camera away from its framing: screenshot_designer('3d',
    as_text=True) says the mesh by the OBJ's path, and the Override Material of its two materials, `first` and `second`,
    each by its name (scene3d._shown_said; REVIEW.md TST-1027). Given back to mesh=, the shot loads nothing, waits on
    nothing, says the mesh set and puts nothing back: the base holds the URL asked, so neither the mesh nor a framed
    camera is written (designer_helpers/scene3d.py; REVIEW.md HLP-195)."""
    said = (
        "screenshot_designer('3d', as_text=True) says a mesh file of the user's own by its path, and its materials'"
        ' Override Material by name'
    )
    shown = "screenshot_designer('3d', mesh=<the mesh file shown>) loads nothing and waits on nothing"
    if skipped_in_users(ctx, shots=[said, shown]):
        return
    shot = os.path.join(ctx.scratch, 'mesh_file_shown.png')
    async with state_file.kept(ctx) as kept:
        users = state3d.Pose(state_camera.UNFRAMED, 60.0, 15.0, 3000.0)
        obj = state3d._state_edited(kept.base, {'mesh': state3d._mesh_id(state_file.OBJ), 'camera': users})
        await imported(ctx, kept.path, obj)
        lines = text(await ctx.c('screenshot_designer', AS_TEXT)).splitlines()
        mesh = lines[0][len('mesh: ') :] if lines and lines[0].startswith('mesh: ') else ''
        t = await in_designer(ctx, state_file.COUNTED % (shot, {'mesh': mesh}))
    override = [line for line in lines if line.startswith('Override Material: ')]
    entries = override[0][len('Override Material: ') :].split(', ') if len(override) == 1 else []
    # each entry `<name> on` or `<name> off`, in either order; one of another form reads as no name
    named = sorted(m.group(1) if m else '' for m in (re.fullmatch(r'(.+) (?:on|off)', e) for e in entries))
    check(
        'screenshot_designer',
        said,
        mesh == state_file.OBJ and named == sorted(OBJ_MATERIALS),
        'the Override line %s | %s' % (override, ' / '.join(lines)),
    )
    counted = [state_file.printed(t, key) for key in ('LOADS', 'WAITS')]
    check(
        'screenshot_designer',
        shown,
        counted == ['0', '0']
        and '3D view: %s\n' % state_file.OBJ in t + '\n'
        and '3D view: put back' not in t
        and os.path.isfile(shot),
        'loads, waits %s | %s' % (counted, ' '.join(t.split())[-250:]),
    )


async def check_a_material_setting_on_a_mesh_file_of_several_materials_is_refused(ctx: Ctx) -> None:
    """The project's OBJ maps two materials. With mesh= the OBJ, a tiling and a shader model are each refused once it
    has loaded, as its materials are known only then: the error names both materials and what was set, and the user's
    view is put back. With the OBJ shown already, a tiling is refused before anything changes (MATERIALS_USED;
    designer_helpers/scene3d.py; the lead, 2026-11-27)."""
    after = (
        "screenshot_designer('3d', mesh=<an OBJ of two materials>, %s=...) is refused once loaded, the view put back"
    )
    first = "screenshot_designer('3d', tiling=...) on a mesh file of two materials shown is refused before any change"
    settings: ToolArgs = {'tiling': 2.0, 'shader_model': 'AdobeStandardMaterial'}
    if skipped_in_users(ctx, shots=[*(after % name for name in settings), first]):
        return
    refused = state3d.MATERIALS_USED % (2, ' (%s)' % ', '.join(OBJ_MATERIALS))
    shots: dict[str, str] = {}
    meshes: dict[str, str] = {}
    async with state_file.kept(ctx) as kept:
        for name, value in settings.items():
            given: ToolArgs = {'panel': '3d', 'max_size': 128, 'mesh': state_file.OBJ, name: value}
            shots[name] = text(await ctx.c('screenshot_designer', given))
            await in_designer(ctx, '_sf_save()')
            meshes[name] = (state_file.saved_fields(kept.path, ['mesh']) or {}).get('mesh', '')
        obj = state3d._state_edited(kept.base, {'mesh': state3d._mesh_id(state_file.OBJ)})
        await imported(ctx, kept.path, obj)
        shown = text(await ctx.c('screenshot_designer', {'panel': '3d', 'mesh': state_file.OBJ, 'tiling': 2.0}))
    users = state3d._state_fields(kept.base, ['mesh'])['mesh']
    for name in settings:
        check(
            'screenshot_designer',
            after % name,
            refused in shots[name]
            and 'the 3D view was already set: %s' % state_file.OBJ in shots[name]
            and '3D view: put back as it was' in shots[name]
            and meshes[name] == users,
            'the view holds %s | %s' % (meshes[name], ' '.join(shots[name].split())[-300:]),
        )
    check(
        'screenshot_designer',
        first,
        refused in shown and '3D view, setting' not in shown and 'put back' not in shown,
        ' '.join(shown.split())[-300:],
    )


# the over-another check's cases: a mesh file loaded by the call, one shown (REVIEW.md TST-1023)
OverAnotherCase = Literal['new', 'shown']


async def check_a_tiling_on_a_mesh_file_over_another_ones_view_is_set_in_its_own_material(ctx: Ctx) -> None:
    """A mesh file loaded over another mesh file's view: the state file's mapping table keeps the earlier file's
    entries beside the new file's, and the Materials menu lists the earlier file's unused (REVIEW.md HLP-322, measured
    2026-11-28). The user's view showing the project's OBJ, of two materials: screenshot_designer('3d', mesh=<an OBJ of
    one material, `only`>, tiling=...) sets the tiling in `only`, which a Save at the render holds. The view showing the
    OBJ of one material loaded so, tiling=... alone sets it there too, and mesh=<the OBJ of two>, tiling=... is
    refused, naming the two materials of that OBJ alone (designer_helpers/state3d.py, _used_material). The 3D view as
    text then names the Override Material of `only` alone, the earlier file's materials left out (scene3d._shown_said;
    the user, 2026-11-28: "Name them"). On that OBJ, shown or given, a tessellation is refused before anything changes,
    and the shot of the tiling, given a height scale too, sets none and says so (the user, 2026-12-16: "custom mesh
    refuse tesselation, builtin mesh allows it")."""
    names: dict[OverAnotherCase, str] = {
        'new': "screenshot_designer('3d', mesh=<a mesh file of one material>, tiling=...) over a mesh file of two sets"
        ' the tiling in its material',
        'shown': "screenshot_designer('3d', tiling=...) on a mesh file loaded over another sets the tiling in its"
        ' material',
    }
    refused = (
        "screenshot_designer('3d', mesh=<a mesh file of two materials>, tiling=...) over a mesh file of one is refused,"
        ' naming its two'
    )
    named = (
        "screenshot_designer('3d', as_text=True) names the Override Material of the materials the mesh uses, an"
        " earlier mesh file's left out"
    )
    no_level = (
        "screenshot_designer('3d', tessellation=...) is refused on a mesh file, shown or given, before any change"
    )
    left = "screenshot_designer('3d', height_scale=...) on a mesh file sets no tessellation, and says so"
    if skipped_in_users(ctx, shots=[*names.values(), refused, named, no_level, left]):
        return
    one = state_file.one_material_obj(ctx.scratch)
    copies = {case: os.path.join(ctx.scratch, 'state_over_another_%s.sbsscn' % case) for case in names}
    shots = {case: os.path.join(ctx.scratch, 'over_another_%s.png' % case) for case in names}
    printed: dict[OverAnotherCase, str] = {}
    ended: list[bool] = []  # whether each load's import ended with the file's own materials
    async with state_file.kept(ctx) as kept:

        async def load(path: str, over: str, materials: list[str]) -> None:
            said = await imported(ctx, kept.path, state3d._state_edited(over, {'mesh': state3d._mesh_id(path)}))
            ended.append(ended_with(said, materials))

        async def shot(case: OverAnotherCase, options: ToolArgs) -> None:
            printed[case] = await in_designer(ctx, state_file.SET_UP_THEN_SAVED % (copies[case], shots[case], options))

        await load(state_file.OBJ, kept.base, OBJ_MATERIALS)
        await shot('new', {'mesh': one, 'tiling': 2.0})
        await load(one, state3d._state_text(kept.path), ['only'])  # over the OBJ's view, which the put-back loaded
        lines = text(await ctx.c('screenshot_designer', AS_TEXT)).splitlines()
        levels = [
            text(await ctx.c('screenshot_designer', {'panel': '3d', 'mesh': mesh, 'tessellation': 4}))
            for mesh in (None, one)
        ]
        await shot('shown', {'tiling': 2.0, 'height_scale': 3.0})
        given: ToolArgs = {'panel': '3d', 'max_size': 128, 'mesh': state_file.OBJ, 'tiling': 2.0}
        shown = text(await ctx.c('screenshot_designer', given))
    for case, name in names.items():
        only = state_file.saved_materials(copies[case]).get('only')
        mesh = state_file.saved_fields(copies[case], ['mesh'])
        said = ' / '.join(line for line in printed[case].splitlines() if line.startswith('3D view'))[-250:]
        check(
            'screenshot_designer',
            name,
            all(ended) and mesh == {'mesh': state3d._mesh_id(one)} and only is not None and only.tiling == 'float(2)',
            'the loads ended %s; at the render, the mesh %s and only %s | %s' % (ended, mesh, only, said),
        )
    check(
        'screenshot_designer',
        refused,
        all(ended)
        and state3d.MATERIALS_USED % (2, ' (first, second)') in shown
        and '3D view: put back as it was' in shown,
        'the loads ended %s | %s' % (ended, ' '.join(shown.split())[-300:]),
    )
    on_a_file = 'on a mesh file, as one with many polygons could take too much memory'
    check(
        'screenshot_designer',
        no_level,
        all(ended) and all('tessellation is refused ' + on_a_file in t and '3D view: ' not in t for t in levels),
        ' | '.join(' '.join(t.split())[-300:] for t in levels),
    )
    at_render, _ = state_file.at_the_render(printed['shown'])
    check(
        'screenshot_designer',
        left,
        {'mesh: ' + one, 'height_scale: 3', 'tessellation: 1'} <= set(at_render)
        and 'height scale 3, the tessellation not set ' + on_a_file in printed['shown'],
        'at the render %s | %s' % (at_render, ' '.join(printed['shown'].split())[-400:]),
    )
    override = [line for line in lines if line.startswith('Override Material: ')]
    check(
        'screenshot_designer',
        named,
        all(ended)
        and len(override) == 1
        and re.fullmatch(r'Override Material: only (on|off)', override[0]) is not None,
        'said %s; the loads ended %s | %s' % (override, ended, ' / '.join(lines)),
    )


# the every-material check's cases: graph= on the OBJ, the relink after an orbit (REVIEW.md TST-1023)
EveryMaterialCase = Literal['obj', 'relink']


async def check_graph_puts_its_outputs_on_every_material_of_a_mesh_file(ctx: Ctx) -> None:
    """screenshot_designer('3d', mesh=<the project's OBJ, of two materials>, graph=...): as "View Outputs In 3D View"
    runs, Designer asks which material in a menu of its own, and the shot answers it once per material, the menu
    transparent and click-through as the Explorer's is. A Save at the render holds the graph's outputs on both
    materials, each overridden, and the OBJ's own red and blue are gone from the render (designer_helpers/view3d.py;
    the user, 2026-11-27, "Every material"; REVIEW.md HLP-312). The Samba FBX's: check_a_3d_shot_shows_a_mesh_file_...
    Then the user's view showing the OBJ with the graph's outputs on `first` alone, the editor on the graph: a shot with
    an orbit relinks the graph on `first` alone after its load, which a Save at its render holds, and after its
    put-back's, which a Save after it holds (designer_helpers/scene3d.py)."""
    names: dict[EveryMaterialCase, str] = {
        'obj': "screenshot_designer('3d', mesh=<an OBJ of two materials>, graph=...) puts the outputs on both, its red"
        ' and blue replaced',
        'relink': "screenshot_designer('3d', orbit=...) on an OBJ showing a graph's outputs on one of its two materials"
        ' relinks the graph on that one',
    }
    if skipped_in_users(ctx, shots=list(names.values())):
        return
    options: dict[EveryMaterialCase, ToolArgs] = {
        'obj': {'mesh': state_file.OBJ, 'graph': STATE_GRAPH},
        'relink': {'orbit': [30.0, 0.0]},
    }
    copies = {case: os.path.join(ctx.scratch, 'state_every_material_%s.sbsscn' % case) for case in options}
    shots = {case: os.path.join(ctx.scratch, 'every_material_%s.png' % case) for case in options}
    printed: dict[EveryMaterialCase, str] = {}
    async with state_file.kept(ctx) as kept:
        code = state_file.MENU_LOOKS + state_file.SET_UP_THEN_SAVED % (copies['obj'], shots['obj'], options['obj'])
        printed['obj'] = await in_designer(ctx, code)
        obj = state3d._state_edited(kept.base, {'mesh': state3d._mesh_id(state_file.OBJ)})
        said = await imported(ctx, kept.path, obj)
        try:
            applied = await in_designer(ctx, state_file.APPLIED % (STATE_GRAPH, ['first']))
            code = state_file.SET_UP_THEN_SAVED % (copies['relink'], shots['relink'], options['relink'])
            printed['relink'] = await in_designer(ctx, code)
            await in_designer(ctx, '_sf_save()')
            after = state_file.saved_materials(kept.path)
        finally:
            await ctx.c('open_graph', ctx.G)  # the editor back on the category's graph

    red, blue = mesh_renders.coloured(shots['obj']) if os.path.isfile(shots['obj']) else (1.0, 1.0)
    on_both = every_material(state_file.saved_materials(copies['obj']), OBJ_MATERIALS, printed['obj'])
    check(
        'screenshot_designer',
        names['obj'],
        on_both[0] and max(red, blue) < 0.05 and mesh_renders.shown(shots['obj']) > 0.01,
        '%s; red %.3f, blue %.3f | %s' % (on_both[1], red, blue, ' '.join(printed['obj'].split())[-250:]),
    )
    rendered = state_file.saved_materials(copies['relink'])
    alone = {'first': True, 'second': False}  # the outputs on `first` alone
    check(
        'screenshot_designer',
        names['relink'],
        ended_with(said, OBJ_MATERIALS)
        and state_file.printed(applied, 'APPLIED') == 'True'
        and all({k: m[k].linked for k in alone if k in m} == alone for m in (rendered, after))
        and 'no longer follows' not in printed['relink'],
        'the load %s; at the render: %s; after: %s | %s | %s'
        % (
            said,
            materials_said(rendered),
            materials_said(after),
            ' '.join(applied.split())[-150:],
            ' '.join(printed['relink'].split())[-250:],
        ),
    )


# the shader models measured, as the Materials menu names them, and how many channels Designer's menu lists of each
CHANNELS_MEASURED = {'AdobeStandardMaterial': 40, 'OpenPBR Surface': 45, 'UsdPreviewSurface': 14}
CHANNEL_MENU_NAME = 'materialSelectionMenu'
PANORAMA = 'Latitude/Longitude Panorama'


def listed_menus(t: str) -> list[dict[str, object]]:
    """Each menu channel_menus.LISTED printed in `t`: its shader model, name, entries, and the usages of
    view3d.EVERY_MODEL its channels left without one ('missing')."""
    menus: list[object] = [json.loads(line[len('MENU=') :]) for line in t.splitlines() if line.startswith('MENU=')]
    return [menu for menu in menus if isinstance(menu, dict)]


def flat_channels(menu: dict[str, object]) -> list[str] | None:
    """The channels of a menu channel_menus.LISTED printed, when it lists them as Designer's flat menu does: entries
    with no submenu, then a separator, then the panorama. None otherwise."""
    rows = menu.get('entries')
    if not isinstance(rows, list) or len(rows) < 3:
        return None
    *channels, separator, panorama = rows
    flat = all(isinstance(r, list) and len(r) == 3 and not r[1] and r[2] is None for r in channels)
    if not flat or separator[1] is not True or panorama[:2] != [PANORAMA, False]:
        return None
    return [str(r[0]) for r in channels]


async def check_designers_channel_menu_lists_the_materials_channels_flat_or_per_material(ctx: Ctx) -> None:
    """The Explorer's View Outputs In 3D View on a graph of one output: Designer asks which channel shows it in a menu of
    the name its menu of a mesh's materials has, `materialSelectionMenu` (designer_helpers/view3d.py,
    channel_menus.py). On one material, under each shader model, it lists the model's channels, then a separator, then
    "Latitude/Longitude Panorama", and the shot's reading of them finds a channel for each usage of
    view3d.EVERY_MODEL. On the project's OBJ, of two materials, it lists each material as a submenu of its channels."""
    flat = "Designer asks a one-output graph's channel in materialSelectionMenu: each model's channels, then a panorama"
    nested = 'on a mesh of several materials, its menu of the channels lists each material, a submenu of its channels'
    if skipped_in_users(ctx, flat, nested):
        return
    async with state_file.kept(ctx) as kept:
        models = list(CHANNELS_MEASURED)
        t = await in_designer(ctx, channel_menus.LISTED % (ONE_GRAPH, models))
        said = await imported(
            ctx, kept.path, state3d._state_edited(kept.base, {'mesh': state3d._mesh_id(state_file.OBJ)})
        )
        on_obj = await in_designer(ctx, channel_menus.LISTED % (ONE_GRAPH, [None]))
    menus = listed_menus(t)
    got = [(m.get('model'), m.get('name'), len(flat_channels(m) or []), m.get('missing')) for m in menus]
    check(
        'designer facts',
        flat,
        got == [(model, CHANNEL_MENU_NAME, count, []) for model, count in CHANNELS_MEASURED.items()],
        '; '.join('%s: %s, %d channels, none for %s' % row for row in got) or ' '.join(t.split())[-300:],
    )
    obj = listed_menus(on_obj)
    menu = obj[0] if len(obj) == 1 else {}  # the one menu Designer opened after the Explorer's
    rows = menu.get('entries')
    materials = [r for r in rows if isinstance(r, list) and isinstance(r[2], list)] if isinstance(rows, list) else []
    check(
        'designer facts',
        nested,
        ended_with(said, OBJ_MATERIALS)
        and menu.get('name') == CHANNEL_MENU_NAME
        and [r[0] for r in materials] == OBJ_MATERIALS
        and isinstance(rows, list)
        and [r[:2] for r in rows[len(materials) :]] == [['', True], [PANORAMA, False]]
        and all('Base Color' in r[2] and PANORAMA not in r[2] for r in materials),
        'the load %s; %s' % (said, ' '.join(on_obj.split())[-400:]),
    )


async def check_opening_a_one_output_graph_shows_its_output_in_its_usages_channel_with_no_menu(ctx: Ctx) -> None:
    """ONE_GRAPH opened in the editor, from the base, Designer's "View outputs in 3D view when opening a graph"
    preference at its default: Designer opens no menu asking the channel, and a Save holds the output in `baseColor`
    alone, its usage's channel (designer_helpers/view3d.py; REVIEW.md HLP-334). A menu opening there would hold the
    job, and with it the bridge: nothing closes it on `open_graph`; here the snippet's watcher does. The editor is back
    on the category's graph after."""
    fact = "a one-output graph opened in the editor goes in its usage's channel, with no menu asking it"
    if skipped_in_users(ctx, fact):
        return
    saved = os.path.join(ctx.scratch, 'state_one_output_opened.sbsscn')
    async with state_file.kept(ctx) as kept:
        # a view no graph's outputs feed: the base loaded with none named
        state3d._state_write(kept.path, state_file.at_rest(kept))
        try:
            t = await in_designer(ctx, channel_menus.OPENED % (ONE_GRAPH, saved))
        finally:
            await ctx.c('open_graph', ctx.G)  # the editor back on the category's graph
    held = channel_menus.textures(saved)
    check(
        'designer facts',
        fact,
        state_file.printed(t, 'MENUS') == '[]' and held.get('Default') == {'baseColor': 'default_baseColor.png'},
        'the menus opened %s; the Save %s | %s' % (state_file.printed(t, 'MENUS'), held, ' '.join(t.split())[-200:]),
    )


async def check_designers_mapping_by_usage_feeds_each_channel_its_usages_alias(ctx: Ctx) -> None:
    """A graph of several outputs, each of one usage of a pair of view3d.CHANNEL_ALIASES, put on the mesh through the
    Explorer, Designer mapping them by usage: a Save holds each output's texture in the channel of its usage and in the
    channel of its alias, for the first usage of each pair and, in a graph of its own, for the second. So the shot picks
    a one-output graph's channel by the usage or its alias (designer_helpers/view3d.py, _channel_entry)."""
    fact = "Designer's mapping by usage feeds each output to the channel of its usage and of its alias"
    if skipped_in_users(ctx, fact):
        return
    parsed: object = json.loads(state_file.printed(await in_designer(ctx, channel_menus.ALIASES), 'ALIASES') or '[]')
    # each [usage, alias] pair printed; a malformed one is left out, which the verdict's count of 16 says
    pairs = [
        (str(p[0]), str(p[1]))
        for p in (parsed if isinstance(parsed, list) else [])
        if isinstance(p, list) and len(p) == 2
    ]
    sides = {'mcp_selftest_aliases_first': [a for a, _ in pairs], 'mcp_selftest_aliases_second': [b for _, b in pairs]}
    for name, usages in sides.items():
        await ctx.c('create_graph', {'name': name, 'size_log2': 4})
        await ctx.c('apply_edits', {'graph': name, 'ops': channel_menus.alias_ops(usages)})
    saved = {name: os.path.join(ctx.scratch, 'state_%s.sbsscn' % name) for name in sides}
    async with state_file.kept(ctx) as kept:
        for name in sides:
            state3d._state_write(kept.path, kept.base)
            await in_designer(ctx, channel_menus.APPLIED_COMPUTED % name)
            shutil.copyfile(kept.path, saved[name])
    wrong = []
    for name, usages in sides.items():
        held = next(iter(channel_menus.textures(saved[name]).values()), {})
        for usage, (a, b) in zip(usages, pairs, strict=True):
            texture = '_%s.png' % usage
            if not (held.get(a, '').endswith(texture) and held.get(b, '').endswith(texture)):
                wrong.append('%s: %s %s, %s %s' % (usage, a, held.get(a), b, held.get(b)))
    check(
        'designer facts', fact, len(pairs) == 16 and not wrong, '%d pairs; %s' % (len(pairs), '; '.join(wrong)[-400:])
    )


# the one-output check's cases: on the user's view, the same output in a graph of two, on the OBJ, the OBJ relinked
OneOutputCase = Literal['one', 'two', 'obj', 'relink']


async def check_graph_shows_a_one_output_graph_in_the_channel_its_usage_names(ctx: Ctx) -> None:
    """screenshot_designer('3d', graph=<a graph of one output, base colour>) answers Designer's menu of the channels with
    Base Color, the menus transparent and click-through, and says so; a Save at the render holds the output in that
    channel alone, and the render is the one Designer's own mapping of the same output gives, the same gradient beside a
    white opacity in a graph of two (designer_helpers/view3d.py; ROADMAP item 79). On the project's OBJ, of two
    materials, it answers each material's submenu, once per material (the user, 2026-11-27, "Every material"). Then the
    user's view showing the graph's output on `first` alone, the editor on the graph: a shot with an orbit relinks it on
    `first` alone after its load and after its put-back's (designer_helpers/scene3d.py)."""
    names: dict[OneOutputCase, str] = {
        'one': "screenshot_designer('3d', graph=<one output>) shows it in the channel its usage names, said",
        'two': "screenshot_designer('3d', graph=<one output>) renders as Designer's own mapping of that output",
        'obj': "screenshot_designer('3d', mesh=<an OBJ of two materials>, graph=<one output>) shows it on both",
        'relink': "screenshot_designer('3d', orbit=...) on an OBJ showing a one-output graph on one material relinks it",
    }
    if skipped_in_users(ctx, shots=list(names.values())):
        return
    options: dict[OneOutputCase, ToolArgs] = {
        'one': {'graph': ONE_GRAPH},
        'two': {'graph': TWO_GRAPH},
        'obj': {'mesh': state_file.OBJ, 'graph': ONE_GRAPH},
        'relink': {'orbit': [30.0, 0.0]},
    }
    copies = {case: os.path.join(ctx.scratch, 'state_one_output_%s.sbsscn' % case) for case in options}
    shots = {case: os.path.join(ctx.scratch, 'one_output_%s.png' % case) for case in options}
    printed: dict[OneOutputCase, str] = {}
    async with state_file.kept(ctx) as kept:
        for case in ('one', 'two', 'obj'):
            looked = state_file.MENU_LOOKS if case != 'two' else ''  # the menus' looks of 'one' and 'obj' are read
            code = looked + state_file.SET_UP_THEN_SAVED % (copies[case], shots[case], options[case])
            printed[case] = await in_designer(ctx, code)
        obj = state3d._state_edited(kept.base, {'mesh': state3d._mesh_id(state_file.OBJ)})
        said = await imported(ctx, kept.path, obj)
        try:
            # the user's view, then the shot, then a Save after its put-back, in one call
            shot = state_file.SET_UP_THEN_SAVED % (copies['relink'], shots['relink'], options['relink'])
            applied = state_file.APPLIED % (ONE_GRAPH, ['first'])
            printed['relink'] = await in_designer(ctx, applied + shot + '\n_sf_save()')
            after = channel_menus.textures(kept.path)
        finally:
            await ctx.c('open_graph', ctx.G)  # the editor back on the category's graph
    held = {case: channel_menus.textures(path) for case, path in copies.items()}
    base_colour = {'baseColor': 'default_baseColor.png'}
    looks: dict[OneOutputCase, list[tuple[str, str]]] = {
        case: re.findall(r'^MENU (\S+) (.*)$', printed.get(case, ''), re.M) for case in ('one', 'obj')
    }
    faded = 'opacity=0 through=True'
    check(
        'screenshot_designer',
        names['one'],
        held['one'].get('Default') == base_colour
        and "graph %s's output as Base Color" % ONE_GRAPH in printed['one']
        and looks['one'] == [('explorer', faded), (CHANNEL_MENU_NAME, faded)],
        'at the render %s; the menus %s | %s' % (held['one'], looks['one'], ' '.join(printed['one'].split())[-250:]),
    )
    apart = mesh_renders.apart(shots['one'], shots['two'])  # NaN unless both were rendered (REVIEW.md TST-1044)
    check(
        'screenshot_designer',
        names['two'],
        apart < 0.5 and held['two'].get('Default', {}).keys() == {'baseColor', 'opacity'},
        '%.2f grey levels apart; the two outputs at the render %s' % (apart, held['two']),
    )
    on_obj = {name: held['obj'].get(name) for name in OBJ_MATERIALS}
    saved_obj = state_file.saved_materials(copies['obj'])  # each found, overridden (REVIEW.md TST-1044)
    check(
        'screenshot_designer',
        names['obj'],
        on_obj == {'first': {'baseColor': 'first_baseColor.png'}, 'second': {'baseColor': 'second_baseColor.png'}}
        and looks['obj'] == [('explorer', faded), (CHANNEL_MENU_NAME, faded), ('submenu', faded)] * 2
        and all(k in saved_obj and saved_obj[k].overridden for k in OBJ_MATERIALS),
        'at the render %s; the menus %s | %s' % (on_obj, looks['obj'], ' '.join(printed['obj'].split())[-250:]),
    )
    alone = {'first': {'baseColor': 'first_baseColor.png'}, 'second': {}}
    check(
        'screenshot_designer',
        names['relink'],
        ended_with(said, OBJ_MATERIALS)
        and state_file.printed(printed['relink'], 'APPLIED') == 'True'
        and all({k: m.get(k) for k in alone} == alone for m in (held['relink'], after))
        and 'no longer follows' not in printed['relink'],
        'the load %s; at the render %s; after %s | %s'
        % (said, held['relink'], after, ' '.join(printed['relink'].split())[-300:]),
    )


async def check_graph_clears_the_channels_an_earlier_graph_fed_and_puts_them_back(ctx: Ctx) -> None:
    """REVIEW.md HLP-332: Designer's View Outputs In 3D View feeds the channels a graph's outputs map to and leaves the
    others as an earlier graph fed them. The user's view showing METAL_GRAPH's grey and white metallic, the editor on
    it: screenshot_designer('3d', graph=STATE_GRAPH) shows STATE_GRAPH's outputs alone, a Save at the render holding
    the channels a shot of it from the base holds, its render the same; then the user's view is back, METAL_GRAPH's
    channels and its render with it. The designer fact behind it: a load of the user's state with no material naming a
    texture of the textures' folder (state3d._state_unlinked) renders as the base, no graph's outputs on the mesh
    (designer_helpers/scene3d.py, the graph step)."""
    fact = 'a load of a state whose materials name no texture clears the channels a graph fed (REVIEW.md HLP-332)'
    shot = "screenshot_designer('3d', graph=...) shows the graph's channels alone, then puts the user's view back"
    if skipped_in_users(ctx, fact, shots=[shot]):
        return

    def at(name: str, suffix: str) -> str:
        return os.path.join(ctx.scratch, 'hlp332_%s.%s' % (name, suffix))

    def shot_then_saved(name: str) -> str:
        return channel_menus.SHOT_THEN_SAVED % (at(name, 'png'), at(name, 'sbsscn'))

    async with state_file.kept(ctx) as kept:
        clean = state_file.SET_UP_THEN_SAVED % (at('clean', 'sbsscn'), at('clean', 'png'), {'graph': STATE_GRAPH})
        clean_t = await in_designer(ctx, 'shoot_3d(%r)\n' % at('base', 'png') + clean)
        try:
            await in_designer(ctx, state_file.APPLIED % (METAL_GRAPH, []) + shot_then_saved('user'))
            over = state_file.SET_UP_THEN_SAVED % (at('over', 'sbsscn'), at('over', 'png'), {'graph': STATE_GRAPH})
            over_t = await in_designer(ctx, over)
            await in_designer(ctx, shot_then_saved('after'))
            user = state3d._state_text(at('user', 'sbsscn')) if os.path.isfile(at('user', 'sbsscn')) else ''
            state3d._state_write(kept.path, state3d._state_unlinked(user, state3d._state_resources(kept.path)))
            await in_designer(ctx, '_sf_load()\n' + shot_then_saved('cleared'))
        finally:
            await ctx.c('open_graph', ctx.G)  # the editor back on the category's graph
    held = {name: channel_menus.textures(at(name, 'sbsscn')) for name in ('clean', 'user', 'over', 'after', 'cleared')}

    # each two renders apart, NaN unless both were rendered (REVIEW.md TST-1044)
    pairs = (('cleared', 'base'), ('user', 'base'), ('over', 'clean'), ('after', 'user'))
    apart = {pair: mesh_renders.apart(at(pair[0], 'png'), at(pair[1], 'png')) for pair in pairs}
    metal = {'baseColor', 'metallic', 'metalness'}
    check(
        'designer facts',
        fact,
        held['user'].get('Default', {}).keys() == metal
        and held['cleared'].get('Default') == {}
        and apart['cleared', 'base'] < 0.5
        and apart['user', 'base'] > 1,
        'the user %s, cleared %s; cleared %.2f from the base, the user %.2f'
        % (held['user'], held['cleared'], apart['cleared', 'base'], apart['user', 'base']),
    )
    check(
        'screenshot_designer',
        shot,
        held['over'] == held['clean']
        and held['clean'].get('Default', {}).keys() == {'baseColor', 'roughness', 'specularRoughness'}
        and apart['over', 'clean'] < 0.5
        and held['after'].get('Default', {}).keys() == metal
        and apart['after', 'user'] < 0.5
        and '3D view: put back as it was' in over_t,
        "at the render %s, from the base %s, %.2f apart; after %s, %.2f from the user's view | %s | %s"
        % (
            held['over'],
            held['clean'],
            apart['over', 'clean'],
            held['after'],
            apart['after', 'user'],
            ' '.join(over_t.split())[-250:],
            ' '.join(clean_t.split())[-120:],
        ),
    )


# the Plane-over-OBJ check's cases: a Scene menu's mesh shot over the OBJ's view, then a stale one (REVIEW.md TST-1023)
OverObjCase = Literal['over', 'stale']


async def check_a_scene_menus_mesh_shot_over_a_mesh_files_view_takes_the_material_settings_in_its_own(
    ctx: Ctx,
) -> None:
    """The user's view showing the project's OBJ, of two materials: screenshot_designer('3d', mesh='Plane', tiling=4,
    shader_model='UsdPreviewSurface') sets the tiling and the model in Default, the Plane's own material, which the Plane
    uses once loaded over the OBJ's state, the OBJ's entries left in its table; the model with Default held overridden
    (scene3d.py). A Save at the render holds them so, the OBJ's materials as they were. Then, the user's view the Plane
    loaded over the OBJ's state, a tiling alone is set so too (designer_helpers/state3d.py, _used_material; REVIEW.md
    HLP-311)."""
    over = (
        "screenshot_designer('3d', mesh='Plane', tiling=..., shader_model=...) over an OBJ of two materials sets them"
        " in the Plane's material"
    )
    stale = (
        "screenshot_designer('3d', tiling=...) on the Plane loaded over an OBJ's state sets it in the Plane's material"
    )
    if skipped_in_users(ctx, shots=[over, stale]):
        return
    cases: list[OverObjCase] = ['over', 'stale']
    copies = {case: os.path.join(ctx.scratch, 'state_plane_over_obj_%s.sbsscn' % case) for case in cases}
    shot = os.path.join(ctx.scratch, 'plane_over_obj.png')
    usd = state3d.SHADER_MODELS['UsdPreviewSurface']
    async with state_file.kept(ctx) as kept:
        await imported(ctx, kept.path, state3d._state_edited(kept.base, {'mesh': state3d._mesh_id(state_file.OBJ)}))
        users = state_file.saved_materials(kept.path)  # the OBJ's, as the user's view holds them
        given: ToolArgs = {'mesh': 'Plane', 'tiling': 4.0, 'shader_model': 'UsdPreviewSurface'}
        over_t = await in_designer(ctx, state_file.SET_UP_THEN_SAVED % (copies['over'], shot, given))
        await in_designer(ctx, '_sf_save()')
        state3d._state_write(kept.path, state3d._state_edited(state3d._state_text(kept.path), {'mesh': 'plane'}))
        loaded = state_file.printed(await in_designer(ctx, '_sf_load()'), 'LOADED')
        stale_t = await in_designer(ctx, state_file.SET_UP_THEN_SAVED % (copies['stale'], shot, {'tiling': 3.0}))

    def judged(case: OverObjCase, tiling: str, model: str, t: str) -> tuple[bool, str]:
        """Whether the Save at the case's render holds Default's tiling and model as given, the Plane, and the OBJ's
        materials as the user had them; what it holds."""
        held = state_file.saved_materials(copies[case])
        default = held.get('default')
        ok = (
            default is not None
            and (default.tiling, default.shader) == (tiling, model)
            and all(held.get(m) == users[m] for m in OBJ_MATERIALS)
            and state_file.saved_fields(copies[case], ['mesh']) == {'mesh': 'plane'}
        )
        return ok, "Default at the render %s; the OBJ's %s, as the user had them %s | %s" % (
            default,
            [held.get(m) for m in OBJ_MATERIALS],
            [users[m] for m in OBJ_MATERIALS],
            ' '.join(t.split())[-250:],
        )

    check('screenshot_designer', over, *judged('over', 'float(4)', usd, over_t))
    ok, said = judged('stale', 'float(3)', users['default'].shader, stale_t)
    check('screenshot_designer', stale, ok, 'loaded %s; %s' % (loaded, said))


# the Override check's cases: another model, the one the view holds, a tiling (REVIEW.md TST-1011, HLP-321)
OverrideCase = Literal['new', 'held', 'tiling']
OVERRIDE_TILING = 4.0  # the Override check's tiling: 5.8 grey levels on average from a plain shot, measured (HLP-321)


async def check_a_tiling_or_a_shader_model_on_a_material_with_override_off_renders_it_overridden(ctx: Ctx) -> None:
    """The user's view showing the Plane, a gradient's outputs on it, Default's Override Material off and OpenPBR
    Surface: screenshot_designer('3d', shader_model=...) renders Default overridden, as graph= leaves it, and says so,
    with a model the view doesn't hold (AdobeStandardMaterial) and with the one it holds (OpenPBR Surface); and so does
    screenshot_designer('3d', tiling=...). A Save at each render holds the model or the tiling and Default overridden,
    and the render differs from a plain shot's, as Override on makes it (the two models overridden came 0.05 grey levels
    apart on average on the Plane, a probe). After each call the user's Override Material is off again, and a Save holds
    the user's model and tiling in Default (designer_helpers/scene3d.py; the user, 2026-11-27, "Render with Override
    on", then "Same as shader_model" for the tiling; REVIEW.md HLP-316: measured, the model not taken with Override off,
    the render a plain shot's; HLP-318; HLP-321: the tiling held, the render a plain shot's; TST-1020)."""
    said_of: dict[OverrideCase, str] = {
        'new': 'shader_model=<another model>',
        'held': 'shader_model=<the model the view holds>',
        'tiling': 'tiling=...',
    }
    word: dict[OverrideCase, str] = {case: 'tiling' if case == 'tiling' else 'shader model' for case in said_of}
    shown = {
        case: "screenshot_designer('3d', %s) on a material whose Override Material is off renders it overridden, the"
        ' %s held, the 3D view as text saying Default on' % (said, word[case])
        for case, said in said_of.items()
    }
    back = (
        "screenshot_designer('3d', ...) on a material whose Override Material is off gives it back off, with the user's"
        ' model and tiling'
    )
    if skipped_in_users(ctx, shots=[*shown.values(), back]):
        return
    copies = {case: os.path.join(ctx.scratch, 'state_override_off_%s.sbsscn' % case) for case in shown}
    shots = {case: os.path.join(ctx.scratch, 'override_off_%s.png' % case) for case in shown}
    given: dict[OverrideCase, ToolArgs] = {'tiling': {'tiling': OVERRIDE_TILING}}  # the models': read from the view
    plain = os.path.join(ctx.scratch, 'override_off_plain.png')
    printed: dict[OverrideCase, str] = {}
    after: dict[OverrideCase, str | None] = {}
    back_as: dict[OverrideCase, state_file.Material | None] = {}  # Default as a Save after each call holds it
    users: state_file.Material | None = None
    async with state_file.kept(ctx) as kept:
        state3d._state_write(kept.path, state3d._state_edited(kept.base, {'mesh': 'plane'}))
        loaded = state_file.printed(await in_designer(ctx, '_sf_load()'), 'LOADED')
        try:
            applied = state_file.printed(await in_designer(ctx, state_file.APPLIED % (PATTERN_GRAPH, [])), 'APPLIED')
            off = state_file.printed(await in_designer(ctx, "print('OFF=%s' % _sf_override(False))"), 'OFF')
            await in_designer(ctx, 'shoot_3d(%r)' % plain)
            await in_designer(ctx, '_sf_save()')
            users = state_file.saved_materials(kept.path).get('default')
            held = state3d._shader_said(users.shader) if users is not None else 'OpenPBR Surface'
            given['held'] = {'shader_model': held}
            given['new'] = {
                'shader_model': next(m for m in ('AdobeStandardMaterial', 'UsdPreviewSurface') if m != held)
            }
            for case, options in given.items():
                printed[case] = await in_designer(
                    ctx, state_file.SET_UP_THEN_SAVED % (copies[case], shots[case], options)
                )
                t = await in_designer(ctx, "print('OVERRIDE=%s' % _sf_override()); _sf_save()")
                after[case] = state_file.printed(t, 'OVERRIDE')
                back_as[case] = state_file.saved_materials(kept.path).get('default')
        finally:
            await ctx.c('open_graph', ctx.G)  # the editor back on the category's graph
    for case, options in given.items():
        default = state_file.saved_materials(copies[case]).get('default')
        plane = state_file.saved_fields(copies[case], ['mesh'])  # the Plane shown, its load's own wait settled or not
        apart = mesh_renders.apart(shots[case], plain)
        said = ' / '.join(line for line in printed[case].splitlines() if line.startswith('3D view'))[-300:]
        tiled = case == 'tiling'
        wanted = 'float(%g)' % OVERRIDE_TILING if tiled else state3d.SHADER_MODELS[str(options['shader_model'])]
        check(
            'screenshot_designer',
            shown[case],
            plane == {'mesh': 'plane'}
            and (applied, off) == ('True', 'False')
            and default is not None
            and default.overridden
            and (default.tiling if tiled else default.shader) == wanted
            and apart > 1
            and 'Override Material on in Default, to show its %s' % word[case] in printed[case]
            and 'Override Material: Default on' in state_file.at_the_render(printed[case])[0],
            'loaded %s, applied %s, off %s; Default at the render %s; %.2f grey levels from the plain shot | %s'
            % (loaded, applied, off, default, apart, said),
        )
    as_users = (False, users.shader, users.tiling) if users is not None else None  # the user's Default
    check(
        'screenshot_designer',
        back,
        list(after.values()) == ['False'] * len(shown)
        and all(m is not None and (m.overridden, m.shader, m.tiling) == as_users for m in back_as.values())
        and all('3D view: put back as it was' in t for t in printed.values()),
        "Override Material after each call %s; the user's Default %s, then %s" % (after, users, back_as),
    )


async def check_a_mesh_file_that_doesnt_import_is_said_so(ctx: Ctx) -> None:
    """A file Designer can't import, bytes that are no mesh as an .fbx, with a zoom, a tiling and graph=: the shot
    says that the mesh file didn't import within IMPORT_LIMIT, and puts the view back. It is neither framed nor loaded
    again, its tiling isn't refused for a mesh of no material, and the graph's outputs aren't put on it: there is no
    mesh to work on (designer_helpers/scene3d.py; REVIEW.md HLP-299, HLP-307). The zoom and the tiling one at a time:
    the unit tests, each such shot waiting IMPORT_LIMIT."""
    what = "screenshot_designer('3d', mesh=<a file Designer can't import>) with a zoom, tiling and graph says so"
    if skipped_in_users(ctx, shots=[what]):
        return
    corrupt = os.path.join(ctx.scratch, 'not_a_mesh.fbx')
    with open(corrupt, 'wb') as f:
        f.write(bytes(range(256)) * 16)
    given: ToolArgs = {'panel': '3d', 'max_size': 128, 'mesh': corrupt, 'zoom': 1, 'tiling': 2.0, 'graph': STATE_GRAPH}
    async with state_file.kept(ctx) as kept:
        users = state3d._state_fields(kept.base, ['mesh'])
        r = await ctx.c('screenshot_designer', given)
        await in_designer(ctx, '_sf_save()')
        held = state_file.saved_fields(kept.path, ['mesh'])
    said = text(r) if is_image(r) else 'no image: ' + text(r)
    check(
        'screenshot_designer',
        what,
        "(the mesh file didn't import within 30 s" in said
        and "hadn't settled" not in said
        and 'outputs on the mesh' not in said
        and '3D view: put back as it was' in said
        and held == users,
        'the view holds %s | %s' % (held, ' / '.join(said.splitlines())[-300:]),
    )


async def check_a_3d_shot_puts_a_mesh_file_the_user_showed_back(ctx: Ctx) -> None:
    """The user's view showing the Samba FBX, their camera away from its framing, and a default state file and folder
    of bytes no Save writes: a shot with mesh= the project's OBJ and an orbit puts them back. The user's files are back
    byte for byte, and a Save then holds the Samba FBX and their camera: the put-back's load waited for the FBX's import
    (designer_helpers/scene3d.py; ROADMAP item 131's put-back)."""
    what = "screenshot_designer('3d', mesh=<an OBJ>) puts back the user's view showing their own FBX, and their files"
    if skipped_in_users(ctx, shots=[what]):
        return
    samba = state3d._mesh_id(state_file.SAMBA)
    async with state_file.kept(ctx) as kept:
        users = state3d.Pose(state_camera.UNFRAMED, 60.0, 15.0, 300.0)
        said = await imported(ctx, kept.path, state3d._state_edited(kept.base, {'mesh': samba, 'camera': users}))
        users_files(kept.path)
        before = kept_files(kept.path)
        r = await ctx.c(
            'screenshot_designer', {'panel': '3d', 'max_size': 128, 'mesh': state_file.OBJ, 'orbit': [30, 0]}
        )
        after = kept_files(kept.path)
        await in_designer(ctx, '_sf_save()')
        held = state_file.saved_fields(kept.path, ['mesh', 'camera'])
    check(
        'screenshot_designer',
        what,
        ended_with(said, SAMBA_MATERIALS)
        and is_image(r)
        and after == before
        and held is not None
        and held['mesh'] == samba
        and state_camera.alike(held['camera'], users)
        and '3D view: put back as it was' in text(r),
        'the load %s; the files back %s; held %s | %s'
        % (
            said,
            after == before,
            held and (held['mesh'], state_camera.said(held['camera'])),
            ' / '.join(text(r).splitlines())[-250:],
        ),
    )


RENDERERS = ['Rasterizer', 'GPU path tracer', 'OpenGL']  # the 3D view's Renderer menu's, in its order (2026-12-11)


async def check_the_3d_panels_title_names_the_mesh_then_the_renderer(ctx: Ctx) -> None:
    """The 3D panel's title is `<mesh> - <renderer>` with each renderer the Renderer menu lists (RENDERERS) picked. The
    mesh is the Scene menu's name of the one it checks, Sphere, or the file's name without its extension for a mesh of
    the user's own, Designer's box.fbx, which it checks none of: read once its import has ended, when the title names
    it (scene3d.py; REVIEW.md TST-1018). The renderer is the one the menu checks. The 3D view as text reads the
    renderer from the title so (designer_helpers/scene3d.py, _renderer_shown)."""
    fact = "the 3D panel's title is <mesh> - <renderer> with each renderer picked, on Sphere and on box.fbx"
    if skipped_in_users(ctx, fact):
        return
    box = state_file.printed(await in_designer(ctx, state_file.BOX_PATH), 'BOX')
    if not box:
        check('designer facts', fact, False, "Designer's resources hold no python/tests/assets/box.fbx")
        return
    meshes = {'sphere': (['Sphere'], 'Sphere'), state3d._mesh_id(box): ([], 'box')}
    read: dict[str, list[object]] = {}
    ended: state_file.Imported | None = None  # what the box.fbx's load printed
    async with state_file.kept(ctx) as kept:
        for mesh in meshes:
            content = state3d._state_edited(kept.base, {'mesh': mesh})
            if state3d._mesh_listed(content):
                state3d._state_write(kept.path, content)
                t = await in_designer(ctx, '_sf_load()\n' + state_file.TITLES)
            else:
                ended = await imported(ctx, kept.path, content)
                t = await in_designer(ctx, state_file.TITLES)
            read[mesh] = [
                ast.literal_eval(line[len('TITLE=') :]) for line in t.splitlines() if line.startswith('TITLE=')
            ]
    expected = {
        mesh: [[checked, '%s - %s' % (title, name), [name], name] for name in RENDERERS]
        for mesh, (checked, title) in meshes.items()
    }
    check('designer facts', fact, read == expected, "read %s; box.fbx's load %s" % (read, ended))


# a 3D view differing from Designer's defaults in each field the 3D view as text says from the state file, as the file
# holds them, then the lines the text says for them, in its order
KNOWN = state3d.StateFields(
    mesh='sphere',
    tiling=2.3,
    environment=state_file.AIRPORT,
    rotation=0.3,
    exposure=0.7,
    camera=state3d.Pose(state_camera.UNFRAMED, 60.0, 15.0, 200.0),
    shader=state3d.SHADER_MODELS['AdobeStandardMaterial'],
    height_scale=2.3,
    tessellation=5,
)
KNOWN_SAID = [
    'mesh: Sphere',
    'tiling: 2.3',
    'environment: airport',
    'environment_rotation: 108',
    'environment_exposure: 0.7',
    'camera: yaw 60, pitch 15 degrees (view Front then orbit [60, 15]), looking at (10, 5, -20) from 200 away',
    'shader_model: AdobeStandardMaterial',
    'height_scale: 2.3',
    'tessellation: 5',
]
HIDDEN = "print('HIDDEN=%s' % _mac_window(_main_window()).hidden())"  # whether Designer is hidden, as at rest


async def check_the_3d_view_as_text_says_a_known_view_and_the_camera_it_drew(ctx: Ctx) -> None:
    """A 3D view loaded from a state file differing from Designer's defaults in the mesh, the tiling, the light, the
    camera, the shader model, the height scale and the tessellation (KNOWN), the view settled with Designer's window on
    screen, then hidden again as the self-test keeps it.
    screenshot_designer('3d', as_text=True) then says exactly those values, and the renderer. Its Save, made with
    Designer hidden, holds the camera the view drew on screen: as_text leaves the window as it is
    (designer_helpers/scene3d.py; a camera still moving with Designer hidden: state_file.py)."""
    said = (
        "screenshot_designer('3d', as_text=True) says a known 3D view's mesh, tiling, light, camera, shader model,"
        ' height scale and tessellation, exactly'
    )
    fact = 'a Save made with Designer hidden holds the camera the view drew on screen before it'
    if skipped_in_users(ctx, fact, shots=[said]):
        return
    c = ctx.c
    async with state_file.kept(ctx) as kept:
        state3d._state_write(kept.path, state3d._state_edited(kept.base, KNOWN))
        loaded = await in_designer(ctx, '_sf_load()\n' + HIDDEN)
        r = await c('screenshot_designer', {'panel': '3d', 'as_text': True})
        hidden = state_file.printed(await in_designer(ctx, HIDDEN), 'HIDDEN')
    lines = text(r).splitlines()
    check(
        'screenshot_designer',
        said,
        lines[:9] == KNOWN_SAID and 'renderer: Rasterizer' in lines,
        ' / '.join(lines) + ' | ' + ' '.join(loaded.split())[-120:],
    )
    before = state_file.printed(loaded, 'HIDDEN')
    check(
        'designer facts',
        fact,
        (before, hidden) == ('True', 'True') and lines[5:6] == KNOWN_SAID[5:6],
        'hidden as it read %s, after %s; %s' % (before, hidden, lines[5:6]),
    )


async def check_a_state_file_with_one_field_edited_loads_that_field_alone(ctx: Ctx) -> None:
    """Each field the set-up edits, edited alone (state_file.ONE_FIELD), loads: the state saved once the load has ended
    is the one written, the camera turned by its row among them, but the fields that follow it (state_file.py)."""
    F = 'designer facts'
    loads = 'a state file with only its %s edited loads it'
    if skipped_in_users(ctx, *(loads % row.name for row in state_file.ONE_FIELD)):
        return
    async with state_file.kept(ctx) as kept:
        # the state once drawn: a view that hasn't drawn yet saves fields it sets as it draws (a material's blue noise,
        # the rasterizer's settings), which a load drawn on screen would show as changed
        state3d._state_write(kept.path, kept.base)
        await in_designer(ctx, state_file.LOADED_THEN_SAVED)
        base = state3d._state_text(kept.path)
        for row in state_file.ONE_FIELD:
            written = row.edit(base)
            state3d._state_write(kept.path, written)
            t = await in_designer(ctx, state_file.LOADED_THEN_SAVED)
            changed = state_file.differing(base, written)
            left = state_file.not_loaded(changed, written, state3d._state_text(kept.path), row.follows)
            check(
                F,
                loads % row.name,
                bool(changed) and not left,
                'differing after the load %s; edited %s; the load ended %s'
                % (left[:4], changed[:3], state_file.printed(t, 'LOADED')),
            )


MODELS_ORDER = [
    'AdobeStandardMaterial',
    'UsdPreviewSurface',
    'OpenPBR Surface',
]  # each picked a change, Designer's last


async def check_each_shader_model_picked_is_saved_as_the_set_up_writes_it_and_kept_by_a_relink(ctx: Ctx) -> None:
    """The Materials menu's submenu of the mesh's material lists the shader models of state3d.SHADER_MODELS, in its
    order. Each picked there, Designer's window on screen, the graph's outputs on the mesh: a Save holds it as the
    table names it, in the renderer plugin's entry of that material (state3d._located). Then the graph's outputs put on
    the mesh again through the Explorer, as a set-up relinks them after its load, keep it: the submenu checks it,
    Override Material on beside it, and a Save holds it (designer_helpers/scene3d.py; measured 2026-11-27)."""
    saved = 'a Save holds each shader model picked in the Materials menu as the set-up writes it'
    relinked = "a graph's outputs put on the mesh again through the Explorer keep the shader model"
    if skipped_in_users(ctx, saved, relinked):
        return
    c = ctx.c
    picks = [
        (model, *(os.path.join(ctx.scratch, 'model_%d_%s.sbsscn' % (i, when)) for when in ('picked', 'relinked')))
        for i, model in enumerate(MODELS_ORDER)
    ]
    async with state_file.kept(ctx):
        await c('open_graph', ctx.G)  # another graph, then STATE_GRAPH: its outputs on the mesh
        await c('open_graph', {'graph': STATE_GRAPH})
        t = await in_designer(ctx, state_file.MODELS_PICKED % (picks, STATE_GRAPH))
        await c('open_graph', ctx.G)  # the editor back on the category's graph

    wanted = [state3d.SHADER_MODELS[model] for model in MODELS_ORDER]
    listed = state_file.printed(t, 'MODELS')
    after_pick = [held_shader(path) for _, path, _ in picks]
    check(
        'designer facts',
        saved,
        listed == repr(list(state3d.SHADER_MODELS)) and after_pick == wanted,
        'the menu lists %s; held after each pick %s | %s' % (listed, after_pick, ' '.join(t.split())[-150:]),
    )
    checked = [line[len('PICKED=') :] for line in t.splitlines() if line.startswith('PICKED=')]
    after_relink = [held_shader(path) for _, _, path in picks]
    check(
        'designer facts',
        relinked,
        checked == [repr(['Override Material', model]) for model in MODELS_ORDER] and after_relink == wanted,
        'checked after each relink %s; held %s' % (checked, after_relink),
    )


async def check_a_state_file_missing_its_lights_loads_them_at_designers_defaults(ctx: Ctx) -> None:
    """A file with the camera alone of the scene's entities, after one turning Point Light 1 on loaded, brings the
    light back off (state_file.py, the format)."""
    F = 'designer facts'
    what = "a state file missing its lights loads them at Designer's defaults"
    if skipped_in_users(ctx, what):
        return
    async with state_file.kept(ctx) as kept:
        lit = state_file.edited(kept.base, state_file.LIGHT_ON, r'\1true\2')
        state3d._state_write(kept.path, lit)
        t = await in_designer(ctx, state_file.LOADED_THEN_SAVED)
        on = state_file.entity(state3d._state_text(kept.path), 'Point Light 1')
        state3d._state_write(kept.path, state_file.edited(lit, state_file.LIGHTS, state_file.CAMERA_ONLY))
        t += await in_designer(ctx, state_file.LOADED_THEN_SAVED)
        off = state_file.entity(state3d._state_text(kept.path), 'Point Light 1')
    check(
        F,
        what,
        on.get('/is_enabled') == 'true' and off.get('/is_enabled') == 'false',
        'Point Light 1 on: %s, after the file without it: %s' % (on.get('/is_enabled'), off.get('/is_enabled')),
    )


async def check_reset_scene_reads_the_state_file_once_it_has_returned(ctx: Ctx) -> None:
    """A file written right after Reset Scene's trigger, in the same job, is the one loaded (state_file.py)."""
    F = 'designer facts'
    what = 'Reset Scene reads the state file once it has returned'
    if skipped_in_users(ctx, what):
        return
    async with state_file.kept(ctx) as kept:
        later = os.path.join(ctx.scratch, 'state_written_after_the_trigger.sbsscn')
        state3d._state_write(later, state3d._state_edited(kept.base, {'rotation': 0.375}))
        state3d._state_write(kept.path, state3d._state_edited(kept.base, {'rotation': 0.125}))
        t = await in_designer(ctx, state_file.WRITTEN_AFTER_THE_TRIGGER % later)
        rotation = state3d._state_fields(state3d._state_text(kept.path), ['rotation']).get('rotation')
    check(
        F,
        what,
        rotation == 0.375,
        'rotation loaded %s; the load ended %s' % (rotation, state_file.printed(t, 'LOADED')),
    )


async def check_designers_frame_gives_the_view_tables_poses(ctx: Ctx) -> None:
    """Designer's own Camera > <view>, then Frame, against the pose `view=` writes (state3d._framed): each view on the
    Plane, in the self-test's 3D panel as it is, looks along its direction at the table's point and distance. Then each
    mesh of the Scene menu, framed by Frame in the 3D panel floated to a size taller than wide, then to one wider than
    tall: the file holds it by the table's id, its part by the table's name, and the camera looks at the table's point
    from its distance at the viewport's aspect (state3d.FRAMING, FRAME_ANGLE; the user's design, 2026-11-25). The
    camera's decode is state3d's (state_camera.pose)."""
    F = 'designer facts'
    what_views = "the state file camera: each view framed on the Plane is view='s pose"
    framed = "the state file camera: each mesh framed in a viewport of %s is the view table's pose"
    # 300 x 500 floats 300 to 358 wide from run to run, its viewport 159 to 214 x 423: mostly in the band (up to about
    # 183 wide) where Designer frames a tall viewport farther, by up to 1.52 times (state3d.py; REVIEW.md HLP-306), as
    # the viewport read says
    sizes = {'a panel taller than wide': (300, 500), 'a panel wider than tall': (700, 420)}
    if skipped_in_users(ctx, what_views, *(framed % size for size in sizes)):
        return
    async with state_file.kept(ctx):
        paths = {view: os.path.join(ctx.scratch, 'state_view_%s.sbsscn' % view) for view in state3d.VIEW_DIRECTIONS}
        t = await in_designer(ctx, '_sf_sized(None)\n' + state_file.VIEWED % (list(paths.items()), 'Plane'))
        viewport = state_file.pair(t, 'VIEWPORT')
        poses = {view: state_camera.pose(state3d._state_text(path)) for view, path in paths.items()}
        wanted = {view: state3d._framed('plane', view, viewport) for view in poses}
        check(
            F,
            what_views,
            all(state_camera.alike(at, wanted[view]) for view, at in poses.items()),
            '; '.join(
                '%s %s, the table %s' % (v, state_camera.said(p), state_camera.said(wanted[v]))
                for v, p in poses.items()
            ),
        )
        framings = [
            (
                size,
                [
                    (mesh, os.path.join(ctx.scratch, 'state_framed_%d_%d.sbsscn' % (i, j)))
                    for j, mesh in enumerate(state3d.FRAMING)
                ],
            )
            for i, size in enumerate(sizes.values())
        ]
        t = await in_designer(ctx, state_file.FRAMED % framings)
        # the viewport of each size, then docked again
        seen = [state_file.pair(line, 'VIEWPORT') for line in t.splitlines() if line.startswith('VIEWPORT=')]
    for i, (name, (_, meshes)) in enumerate(zip(sizes, framings, strict=True)):
        if len(seen) <= i:
            check(F, framed % name, False, 'no viewport said: %s' % ' '.join(t.split())[-200:])
            continue
        width, height = seen[i]
        off = []
        for mesh, path in meshes:
            saved = state3d._state_text(path) if os.path.isfile(path) else ''
            got = state3d._state_fields(saved, ['mesh', 'camera']) if saved else None
            named = (
                state3d._located(saved, 'tessellation')[0].group(2) if saved else None
            )  # its part, as the file has it
            # the mesh's id in the file, which the table holds (REVIEW.md TST-933), and its part's name there
            mesh_id = state3d.FRAMING[mesh][0]
            part = state3d.MESH_PARTS.get(mesh_id, state3d.FILE_PART)
            want = state3d._framed(mesh_id, 'Front', seen[i])
            # Frame keeps the camera's direction: its point and distance compared
            if (
                got is None
                or got['mesh'] != mesh_id
                or named != part
                or not state_camera.alike(got['camera']._replace(yaw=0.0, pitch=0.0), want)
            ):
                held = got and '%s of part %s %s' % (got['mesh'], named, state_camera.said(got['camera']))
                off.append('%s %s, the table %s %s' % (mesh, held, part, state_camera.said(want)))
        check(
            F,
            framed % name,
            (width < height) == (name == 'a panel taller than wide') and not off,
            'viewport %dx%d; %s' % (width, height, '; '.join(off) or 'each mesh as the table'),
        )


async def check_after_a_load_the_3d_view_follows_the_graph_once_another_graph_and_it_are_opened(ctx: Ctx) -> None:
    """A graph opened puts its outputs on the mesh, Save writing their textures. A load leaves them. A Save after it
    writes no texture files, though the materials still name them, and deletes their folder, until another graph,
    then that one, are opened (state_file.py; REVIEW.md TST-901, TST-909)."""
    F = 'designer facts'
    what = 'after a load the 3D view follows the graph again once another graph, then it, are opened'
    if skipped_in_users(ctx, what):
        return
    c = ctx.c
    async with state_file.kept(ctx) as kept:
        folder = state3d._state_resources(kept.path)

        def listed() -> list[str] | None:  # the folder's textures; None: no folder
            return sorted(os.listdir(folder)) if os.path.isdir(folder) else None

        async def textures_saved() -> list[str] | None:
            await in_designer(ctx, state_file.COMPUTED_THEN_SAVED % STATE_GRAPH)
            return listed()

        await c('open_graph', {'graph': STATE_GRAPH})
        linked = await textures_saved()
        await in_designer(ctx, '_sf_load()')
        left_by_the_load = listed()  # REVIEW.md TST-909: the Save, not the load, deletes the folder
        loaded = await textures_saved()
        await c('open_graph', ctx.G)  # another graph, then STATE_GRAPH again
        await c('open_graph', {'graph': STATE_GRAPH})
        relinked = await textures_saved()
        await c('open_graph', ctx.G)  # the editor back on the category's graph
    textures = ['default_baseColor.png', 'default_roughness.png']
    check(
        F,
        what,
        linked == left_by_the_load == relinked == textures and loaded is None,
        'textures saved: linked %s; after a load %s, then saved %s; relinked %s'
        % (linked, left_by_the_load, loaded, relinked),
    )


async def check_a_state_file_load_resets_the_aov_and_keeps_the_renderer_and_displacement(ctx: Ctx) -> None:
    """The AOV set to Material roughness, then a load. Then, the file saved with the Rasterizer and the Displacement
    toggle as they were, the GPU path tracer set and the toggle flipped, then a load: both stay as the session has them
    (state_file.py; REVIEW.md TST-893, TST-904)."""
    F = 'designer facts'
    what_aov = "a state file's load puts the 3D view's AOV back to Beauty"
    what_renderer = "a state file's load keeps the session's renderer and Displacement toggle, the GPU path tracer set"
    if skipped_in_users(ctx, what_aov, what_renderer):
        return
    async with state_file.kept(ctx):
        t = await in_designer(ctx, state_file.VIEW_SETTINGS)
    said = {key: state_file.printed(t, key) for key in state_file.VIEW_SETTINGS_SAID}
    detail = ', '.join('%s %s' % (key.lower(), value) for key, value in said.items())
    check(F, what_aov, (said['AOV_SET'], said['AOV_LOADED']) == ("['Material roughness']", "['Beauty']"), detail)
    check(
        F,
        what_renderer,
        said['RENDERER_SAVED'] == "['Rasterizer']"
        and said['RENDERER_SET'] == said['RENDERER_LOADED'] == "['GPU path tracer']"
        and said['DISPLACEMENT_SET'] == said['DISPLACEMENT_LOADED'] != said['DISPLACEMENT_SAVED']
        and said['PUT_BACK'] == 'True',
        detail,
    )


async def check_the_3d_views_aov_menu_lists_its_entries_under_each_shader_model_and_the_gpu_path_tracer(
    ctx: Ctx,
) -> None:
    """With the Rasterizer set, Designer's window on screen and the graph's outputs on the mesh, the 3D view's AOV
    menu lists aov_menu.AOVS under each shader model of MODELS_ORDER, Beauty checked. Each entry picked is then the one
    checked. With the GPU path tracer set, it lists the same once the view has drawn, and the same again once the
    renderer is set back. A Renderer menu lacking the GPU path tracer fails, Designer's error said (aov_menu.py; ROADMAP
    item 81)."""
    models = "the 3D view's AOV menu lists Beauty and 7 more under each shader model, each picked the one checked"
    gpu = "the 3D view's AOV menu lists the same entries under the GPU path tracer once it has drawn"
    if skipped_in_users(ctx, models, gpu):
        return
    c = ctx.c
    async with state_file.kept(ctx):  # its end loads the base, which puts the AOV back to Beauty
        await c('open_graph', ctx.G)  # another graph, then STATE_GRAPH: its outputs on the mesh
        await c('open_graph', {'graph': STATE_GRAPH})
        t = await in_designer(ctx, aov_menu.LISTED % (MODELS_ORDER,))
        await c('open_graph', ctx.G)  # the editor back on the category's graph
    listed, picked = state_file.printed_rows(t, 'LISTED'), state_file.printed_rows(t, 'PICKED')
    renderer = state_file.printed_rows(t, 'RENDERER')
    each = [[name] for name in reversed(aov_menu.AOVS)]  # Beauty, checked first, picked last
    check(
        'designer facts',
        models,
        renderer == [['Rasterizer']]
        and listed == [[model, aov_menu.AOVS, ['Beauty']] for model in MODELS_ORDER]
        and picked == [[model, each] for model in MODELS_ORDER],
        'the renderer %s; listed, then checked, %s; checked after each pick %s | %s'
        % (renderer, listed, picked, ' '.join(t.split())[-150:]),
    )
    gpu_listed, back = state_file.printed_rows(t, 'GPU'), state_file.printed_rows(t, 'BACK')
    check(
        'designer facts',
        gpu,
        gpu_listed == [[['GPU path tracer'], aov_menu.AOVS]] and back == [[['Rasterizer'], aov_menu.AOVS]],
        'the renderer checked, then listed %s; listed again with the renderer set back %s | %s'
        % (gpu_listed, back, ' '.join(t.split())[-100:]),
    )


async def check_an_aov_picked_restarts_the_3d_views_count_on_screen_and_draws_nothing_hidden(ctx: Ctx) -> None:
    """An AOV picked with Designer's window on screen restarts the 3D view's sample count, which counts back to 8: a
    step of the set-up waits so (_Waiting). One picked with Designer hidden, as the self-test keeps it, is the one
    checked. The view asks for a frame and draws none, so its render is the one before the pick. On screen again, its
    render is the one drawn on screen after that AOV's pick. The menu still lists its entries hidden, once the view has
    drawn (aov_menu.py; ROADMAP item 81)."""
    on = "an AOV picked on screen restarts the 3D view's sample count, which counts back to 8"
    hidden = 'an AOV picked with Designer hidden asks for a frame and draws none, its render the one before till shown'
    if skipped_in_users(ctx, on, hidden):
        return
    pair = ['Material roughness', 'Beauty']
    async with state_file.kept(ctx):
        t = await in_designer(ctx, aov_menu.PICKS % (pair,))
    restarted, off, shown = (state_file.printed_rows(t, key) for key in ('ON', 'HIDDEN', 'SHOWN'))
    check('designer facts', on, restarted == [[name, True] for name in pair], 'restarted and back: %s' % restarted)
    check(
        'designer facts',
        hidden,
        off == [[name, [name], True, True, True, True] for name in pair] and shown == [[name, True] for name in pair],
        'hidden: [picked, checked, off screen, a frame asked, none drawn, the render the one before] %s; shown: the'
        " render that AOV's on screen %s" % (off, shown),
    )


async def check_view_outputs_in_3d_view_and_the_relink_keep_the_aov(ctx: Ctx) -> None:
    """Material roughness picked, then the outputs of a graph of two outputs and of one put on the mesh through the
    Explorer, as graph= puts them. Then a load, which puts the AOV back to Beauty, Material roughness picked again, and
    the editor's graph relinked, as the set-up's put-back relinks it after showing the user's AOV again. Each keeps the
    AOV (aov_menu.py; designer_helpers/scene3d.py)."""
    what = "View Outputs In 3D View keeps the 3D view's AOV, on a graph of one output too, and so does the relink"
    if skipped_in_users(ctx, what):
        return
    c = ctx.c
    aov = 'Material roughness'
    async with state_file.kept(ctx):
        await c('open_graph', ctx.G)  # another graph, then STATE_GRAPH: the editor's graph, which the relink relinks
        await c('open_graph', {'graph': STATE_GRAPH})
        t = await in_designer(ctx, aov_menu.KEPT % (aov, [STATE_GRAPH, ONE_GRAPH]))
        await c('open_graph', ctx.G)  # the editor back on the category's graph
    kept, relinked = state_file.printed_rows(t, 'KEPT'), state_file.printed_rows(t, 'RELINKED')
    check(
        'designer facts',
        what,
        kept == [[[aov], [aov], ['Beauty'], [aov]]] and relinked == [''],  # Beauty: the load's
        'checked after each graph, the load and the relink %s; the relink said %s | %s'
        % (kept, relinked, ' '.join(t.split())[-100:]),
    )


async def check_under_opengl_aov_is_refused_before_anything_changes(ctx: Ctx) -> None:
    """With OpenGL set, the 3D panel's title names it, as the set-up reads the renderer; set back, the renderer lists
    aov_menu.AOVS again. screenshot_designer('3d', aov=...) under OpenGL is refused before anything changes, saying so:
    the user's default state file and its folder stay byte for byte, no step said (designer_helpers/scene3d.py; ROADMAP
    item 81, the user's choice, 2026-11-29: Adobe's 3D view page gives AOVs to the Rasterizer and the GPU path tracer
    only, scene3d.py's docstring). The renderer is set back in a `finally`."""
    fact = "the 3D panel's title names OpenGL once it is set, and the renderer set back lists the 8 AOVs again"
    refused = "screenshot_designer('3d', aov=...) under OpenGL is refused before anything changes, saying so"
    if skipped_in_users(ctx, fact, shots=[refused]):
        return
    async with state_file.kept(ctx) as kept:  # its end loads the base, which checks Beauty again (aov_menu.py)
        users_files(kept.path)
        before = kept_files(kept.path)
        t = ''  # read by the finally
        try:
            t = await in_designer(ctx, aov_menu.OPENGL)
            r = await ctx.c('screenshot_designer', {'panel': '3d', 'max_size': 64, 'aov': 'Shading normal'})
            after = kept_files(kept.path)
        finally:
            back = await in_designer(ctx, aov_menu.RENDERER_BACK % (state_file.printed(t, 'RENDERER') or 'Rasterizer'))
    opengl, listed = state_file.printed(t, 'OPENGL'), state_file.printed_rows(back, 'BACK')
    check(
        'designer facts',
        fact,
        opengl == 'OpenGL' and listed == [aov_menu.AOVS],
        'the renderer the title names %s; the entries set back %s | %s' % (opengl, listed, ' '.join(t.split())[-100:]),
    )
    said = text(r)
    check(
        'screenshot_designer',
        refused,
        r.is_error
        and "the 3D view's renderer, OpenGL, lists no AOV" in said
        and '3D view: ' not in said
        and after == before,
        'the files the same %s | %s' % (after == before, said.strip()[-200:]),
    )


async def check_a_state_file_load_turns_override_material_on_though_the_file_holds_it_off(ctx: Ctx) -> None:
    """Materials > Override Material turned off, a graph's outputs on the mesh, then the state saved and loaded: the
    file holds it off, and the load turns it on (state_file.py; REVIEW.md HLP-267: the set-up sets it back after each
    load, designer_helpers/scene3d.py)."""
    what = "a state file's load turns Materials > Override Material on, though the file holds it off"
    if skipped_in_users(ctx, what):
        return
    c = ctx.c
    async with state_file.kept(ctx):  # its end loads the base again, which turns it on
        await c('open_graph', ctx.G)  # another graph, then STATE_GRAPH: its outputs on the mesh, and the entry there
        await c('open_graph', {'graph': STATE_GRAPH})
        t = await in_designer(ctx, state_file.OVERRIDE_LOADED)
        await c('open_graph', ctx.G)  # the editor back on the category's graph
    said = {key: state_file.printed(t, key) for key in ('OFF', 'SAVED_OFF', 'OVERRIDDEN')}
    check(
        'designer facts',
        what,
        said == {'OFF': 'False', 'SAVED_OFF': 'True', 'OVERRIDDEN': 'True'},
        'turned off: checked %s; the file holds it off %s; loaded: checked %s | %s'
        % (said['OFF'], said['SAVED_OFF'], said['OVERRIDDEN'], t.strip()[-200:]),
    )


# a 3D shot with every set-up option the state file and the menus set, through the tool
EVERY_SET_UP: ToolArgs = {
    'panel': '3d',
    'max_size': 256,
    'graph': STATE_GRAPH,
    'mesh': 'Sphere',
    'view': 'Top',
    'orbit': [30, 10],
    'pan': [0.1, 0.05],
    'zoom': 2,
    'tiling': 2.0,
    'environment': 'airport',
    'environment_rotation': 90,
    'environment_exposure': 1.0,
    'shader_model': 'AdobeStandardMaterial',
    'height_scale': 2.0,
    'tessellation': 3,
    'aov': 'Shading normal',  # the menu's, not the state file's: a step of its own (ROADMAP item 81)
}
ORBIT: ToolArgs = {'panel': '3d', 'max_size': 256, 'orbit': [30, 0]}  # a shot with a camera option alone
AS_TEXT: ToolArgs = {'panel': '3d', 'as_text': True}  # the 3D view as text


def kept_files(path: str) -> dict[str, bytes]:
    """The state file `path` and the textures' folder beside it, each file by its path, as bytes."""
    folder = state3d._state_resources(path)
    files = [path] if os.path.isfile(path) else []
    files += [os.path.join(folder, name) for name in sorted(os.listdir(folder))] if os.path.isdir(folder) else []
    return {file: pathlib.Path(file).read_bytes() for file in files}


def users_files(path: str) -> None:
    """A default state file and textures' folder of the user's own at `path`: bytes no Save writes."""
    with open(path, 'wb') as f:
        f.write(b'<the users own default, not even a state file/>\r\n')
    os.makedirs(state3d._state_resources(path), exist_ok=True)
    with open(os.path.join(state3d._state_resources(path), 'theirs.png'), 'wb') as f:
        f.write(b'their texture')


async def check_a_3d_shot_puts_the_users_3d_view_and_default_state_file_back(ctx: Ctx) -> None:
    """A shot with every set-up option: the user's default state file and textures' folder, of bytes no Save writes, are
    back byte for byte after it, the shot's backup gone; and the state saved then holds the same camera, mesh,
    environment, tiling, shader model, height scale and tessellation as the one saved before it
    (designer_helpers/scene3d.py; the user's design, ROADMAP item 131). The shot says what it set, then that the view
    was put back. With neither file nor folder, a shot leaves neither, and it leaves Override Material off when the user
    had it off, which a load turns on (REVIEW.md HLP-267). The user's AOV, Material roughness, is shown again after it,
    which a load puts back to Beauty (REVIEW.md TST-941). The 3D view as text says the same before the shot and after
    it, the camera aside (its put-back: the first check), and leaves the user's file and folder byte for byte too
    (ROADMAP item 85)."""
    view = (
        "screenshot_designer('3d') with a set-up puts the user's 3D view back: camera, mesh, environment, tiling,"
        ' shader model, height scale and tessellation'
    )
    what = "screenshot_designer('3d') with a set-up puts the default state file and its folder back byte for byte"
    none = "screenshot_designer('3d') with a set-up leaves no default state file where there was none"
    overridden = "screenshot_designer('3d') with a set-up leaves Materials > Override Material off, as the user had it"
    aov_back = "screenshot_designer('3d') with a set-up shows the user's AOV again, which a load puts back to Beauty"
    as_text = (
        "screenshot_designer('3d', as_text=True) says the same before and after a shot, and puts the default state file"
        ' and its folder back byte for byte'
    )
    if skipped_in_users(ctx, shots=[view, what, none, overridden, aov_back, as_text]):
        return
    async with state_file.kept(ctx) as kept:
        users_files(kept.path)
        before = kept_files(kept.path)
        picked = state_file.printed(await in_designer(ctx, state_file.AOV_SHOWN % 'Material roughness'), 'AOV')
        # whether each call left its backup, read right after it: the next call puts back or removes a leftover before
        # its own (state3d._state_back_up; REVIEW.md TST-1001)
        backups: list[bool] = []
        try:
            first = await ctx.c('screenshot_designer', AS_TEXT)
            backups.append(os.path.exists(state_file.backup(kept.path)))
            read_first = kept_files(kept.path)
            r = await ctx.c('screenshot_designer', EVERY_SET_UP)
            backups.append(os.path.exists(state_file.backup(kept.path)))
            after = kept_files(kept.path)
            again = await ctx.c('screenshot_designer', AS_TEXT)
            backups.append(os.path.exists(state_file.backup(kept.path)))
            read_again = kept_files(kept.path)
        finally:  # the AOV after the shot, then Beauty again
            aov = state_file.printed(await in_designer(ctx, state_file.AOV_READ_BACK), 'AOV')
        check(
            'screenshot_designer',
            aov_back,
            is_image(r) and picked == aov == "['Material roughness']",
            'picked %s; after the shot %s' % (picked, aov),
        )
        shown = [[line for line in text(t).splitlines() if not line.startswith('camera: ')] for t in (first, again)]
        check(
            'screenshot_designer',
            as_text,
            read_first == read_again == before
            and backups[0::2] == [False, False]
            and len(shown[0]) >= 5
            and shown[0] == shown[1],
            'files after the first %s, the second %s; a backup left after each %s | %s | %s'
            % (sorted(read_first), sorted(read_again), backups[0::2], ' / '.join(shown[0]), ' / '.join(shown[1])),
        )
        check(
            'screenshot_designer',
            what,
            is_image(r) and after == before and backups[1:2] == [False],
            'files before %s, after %s; a backup left %s | %s'
            % (sorted(before), sorted(after), backups[1:2], text(r).strip()[-200:]),
        )
        # saved, then the user's Override Material off, which a load turns on (REVIEW.md HLP-267); kept's end loads it
        # on again
        turned_off = state_file.printed(
            await in_designer(ctx, "_sf_save(); print('OFF=%s' % _sf_override(False))"), 'OFF'
        )
        saved = state3d._state_text(kept.path)
        with contextlib.suppress(FileNotFoundError):
            os.remove(kept.path)
        shutil.rmtree(state3d._state_resources(kept.path), ignore_errors=True)
        orbit = await ctx.c('screenshot_designer', ORBIT)
        left = kept_files(kept.path)
        override = state_file.printed(await in_designer(ctx, "print('OVERRIDE=%s' % _sf_override())"), 'OVERRIDE')
        check(
            'screenshot_designer',
            overridden,
            is_image(orbit) and (turned_off, override) == ('False', 'False'),
            'checked when turned off %s, after the shot %s | %s' % (turned_off, override, text(orbit).strip()[-200:]),
        )
        check(
            'screenshot_designer',
            none,
            is_image(orbit) and not left,
            'left %s | %s' % (sorted(left), text(orbit)[-200:]),
        )
    before_fields, after_fields = (state3d._state_fields(content, NOT_THE_CAMERA) for content in (kept.base, saved))
    camera = [state_camera.pose(content) for content in (kept.base, saved)]
    said = [line for line in text(r).splitlines() if line.startswith('3D view: ')]
    check(
        'screenshot_designer',
        view,
        is_image(r)
        and before_fields == after_fields
        and state_camera.alike(*camera)
        and bool(said)
        and said[-1].startswith('3D view: put back as it was')  # a load that settled late says so after it (TST-1402)
        and any('Sphere' in line and 'view Top' in line and 'AOV Shading normal' in line for line in said),
        'before %s, %s; after %s, %s | %s'
        % (before_fields, state_camera.said(camera[0]), after_fields, state_camera.said(camera[1]), ' / '.join(said)),
    )


async def check_a_3d_shot_puts_a_leftover_backup_back_first(ctx: Ctx) -> None:
    """A backup an earlier call left, as a crash between its backup and its put-back would, is put back before the
    shot's own, and said: the user's file comes back, not ours (scene3d.py, state3d._state_back_up)."""
    what = "screenshot_designer('3d') puts a backup an earlier call left back first, and says so"
    if skipped_in_users(ctx, shots=[what]):
        return
    async with state_file.kept(ctx) as kept:
        users_files(kept.path)
        before = kept_files(kept.path)
        state3d._state_back_up(kept.path, state_file.backup(kept.path))
        state3d._state_write(kept.path, '<ours, left by a call that never ended/>')
        r = await ctx.c('screenshot_designer', ORBIT)
        after = kept_files(kept.path)
    check(
        'screenshot_designer',
        what,
        is_image(r) and after == before and '3D view: ' + state3d.LEFTOVER_PUT_BACK % kept.path in text(r),
        'the files back: %s | %s' % (after == before, text(r).strip()[-300:]),
    )


async def check_a_3d_shot_removes_a_leftover_backup_it_cant_put_back_and_says_so(ctx: Ctx) -> None:
    """A backup an earlier call left that records no path (one made before REVIEW.md HLP-257's fix) is removed, said,
    and the shot goes on, putting the user's file back (the user, 2026-11-26)."""
    what = "screenshot_designer('3d') removes a backup it can't put back, says so, and goes on"
    if skipped_in_users(ctx, shots=[what]):
        return
    async with state_file.kept(ctx) as kept:
        users_files(kept.path)
        before = kept_files(kept.path)
        os.makedirs(os.path.join(state_file.backup(kept.path), 'folder'))  # a backup, recording no path
        r = await ctx.c('screenshot_designer', ORBIT)
        after = kept_files(kept.path)
        gone = not os.path.exists(state_file.backup(kept.path))
    said = '3D view: ' + state3d.LEFTOVER_REMOVED % 'it records no path'
    check(
        'screenshot_designer',
        what,
        is_image(r) and gone and after == before and said in text(r),
        'removed %s, the files back %s | %s' % (gone, after == before, text(r).strip()[-300:]),
    )


# shoot_3d with the base saved without its camera, as a file of another layout would be: refused before anything changes
CAMERA_LEFT_OUT = dedent("""
    _sf_real_save = _state_save
    def _state_save(bar, keep):
        _sf_real_save(bar, keep)
        _state_write(_sf_path(), _state_text(_sf_path()).replace('<name>Default Camera</name>', '<name>Other</name>'))
    shoot_3d(%r, None, None, None, 0, None, (30.0, 0.0))""")


async def check_a_3d_shot_refuses_a_state_file_missing_a_field_and_writes_nothing(ctx: Ctx) -> None:
    """A base saved without the field a call edits (the camera) is refused before anything changes: no render, the
    user's files back byte for byte, and the session's camera as it was (scene3d.py)."""
    what = "screenshot_designer('3d') refuses a state file missing a field it edits, and writes nothing"
    if skipped_in_users(ctx, shots=[what]):
        return
    async with state_file.kept(ctx) as kept:
        users_files(kept.path)
        before = kept_files(kept.path)
        shot = os.path.join(ctx.scratch, 'state_refused.png')
        t = await in_designer(ctx, CAMERA_LEFT_OUT % shot, raises=True)  # the refusal, read below
        after = kept_files(kept.path)
        await in_designer(ctx, '_sf_save()')
        camera = [state_camera.pose(content) for content in (kept.base, state3d._state_text(kept.path))]
    refused = "holds the camera's <local_transform> 0 times" in t and not os.path.exists(shot)
    check(
        'screenshot_designer',
        what,
        refused and after == before and state_camera.alike(*camera) and '3D view, setting: ' not in t,  # TST-923
        'refused %s, the files back %s, the camera %s then %s | %s'
        % (refused, after == before, state_camera.said(camera[0]), state_camera.said(camera[1]), t.strip()[-200:]),
    )


async def run(ctx: Ctx) -> None:
    c, scratch, G, slope, lv, png = ctx.c, ctx.scratch, ctx.G, ctx.slope, ctx.lv, ctx.png
    # --- Designer facts that GUIDE.md relies on (fail if a Designer update changes them)
    F = 'designer facts'
    t = text(await c('describe_node', {'definition': 'blend'}))
    check(
        F,
        'blend mode ids',
        'copy=0, add=1, substract=2, multiply=3, addsub=4, max=5, min=6, '
        'switch=7, divide=8, overlay=9, screen=10, softlight=11' in t,
        '',
    )
    check(
        F,
        '$format ids',
        '8_bits_per_channel=0, 16_bits_per_channel=1, hdr_low_precision=2, hdr_high_precision=3' in t,
        '',
    )
    for definition, ins, outs in [
        ('bevel', ['input'], ['height', 'normal']),
        ('tile_generator', [], ['TileGenerator']),
        ('hbao', ['input'], ['output']),
        ('curvature_smooth', ['input'], ['height']),
    ]:
        t = text(await c('describe_node', {'definition': definition}))
        out_line = re.search(r'output connector ids: (.*)', t)
        ok = (
            out_line is not None
            and all("'%s'" % o in out_line.group(1) for o in outs)
            and all(re.search(r'^\s+%s\s+CONNECTOR' % i, t, re.M) for i in ins)
        )
        check(F, '%s connectors' % definition, ok, out_line.group(0) if out_line else t)
    t = text(await designer_script(c, 'facts/api_basics', graph=TEST_GRAPH, node=lv, source=slope))
    check(F, '29 atomic nodes', 'ATOMIC=29' in t, t)
    check(F, 'APIException is not an Exception', 'APIEXC_BASE_ONLY=True' in t, t)
    check(F, 'connections reported from queried side', 'QUERIED_SIDE=True' in t, t)
    t = text(await designer_script(c, 'facts/output_annotations'))
    check(F, 'a new output gets a name of its own', 'DEFAULTS=output,output_1' in t, t)
    check(F, 'two outputs can be given one identifier', 'DUPLICATES_KEPT=True' in t, t)
    check(F, "an identifier's other characters are rewritten", 'REWRITTEN=___a_b_c' in t, t)
    check(
        F, 'the characters apply_edits allows in an identifier are kept', t.count('KEPT ') == 3 and '=False' not in t, t
    )
    check(F, 'a usage tag is taken unchecked', 'USAGE_UNCHECKED=True' in t, t)
    check(F, 'only an output node has an identifier', 'OTHER_NODE_RAISES=True' in t, t)
    # what a rename reaches (GUIDE.md, Output nodes). A pixel, not only the link: a closed graph's looks untouched
    # (measured: the closed graph's pixel went from 407fbfff to 00000000)
    t = text(
        await designer_script(c, 'facts/rename_output_instance', folder=os.path.join(ctx.scratch, 'rename_output'))
    )
    fine = re.search(r'BEFORE connectors=base link=base pixel=(\w+)', t)
    pixel = fine.group(1) if fine else '?'
    check(
        F,
        'an output renamed: an open graph using it follows, also reloaded',
        all(
            '%s connectors=albedo link=albedo pixel=%s' % (case, pixel) in t
            for case in ('SAME_PACKAGE', 'OTHER_PACKAGE', 'RELOADED')
        )
        and pixel not in ('?', '00000000'),
        t,
    )
    check(
        F,
        'an output renamed: a closed graph using it keeps the old connector and computes black, unmarked',
        'CLOSED connectors=base link=base pixel=00000000' in t and 'CLOSED_MARKED_MODIFIED=False' in t,
        t,
    )
    check(
        F,
        'an output renamed: a new instance repairs a closed graph that broke',
        'REPAIRED_BY_NEW_INSTANCE connectors=albedo link=albedo pixel=%s' % pixel in t,
        t,
    )
    check(
        F,
        'an output renamed: renaming back, that graph open, loses the connector and link',
        'REPAIRED_BY_OLD_NAME connectors= link= pixel=00000000' in t,
        t,
    )
    await check_function_graph_states(ctx)
    await check_compute_floor(ctx)
    # a graph's model is the same through a save and a reload, so a diff against a saved file reports no change
    # (REVIEW.md SRV-70)
    first, second = os.path.join(scratch, 'round_trip_1.sbs'), os.path.join(scratch, 'round_trip_2.sbs')
    await designer_script(c, 'facts/save_round_trip', graph=TEST_GRAPH, first=first, second=second)
    from server_tools.snapshots import _graph_model

    one, two = _graph_model(first, TEST_GRAPH), _graph_model(second, TEST_GRAPH)
    differing = [key for key in one if one[key] != two[key]]  # type: ignore[literal-required]
    nodes: list[tuple[str, str, object, object]] = [
        (node, field, one['nodes'][node][field], two['nodes'][node][field])  # type: ignore[literal-required]
        for node in one['nodes']
        if node in two['nodes']
        for field in one['nodes'][node]
        if one['nodes'][node][field] != two['nodes'][node][field]  # type: ignore[literal-required]
    ]
    # what the comparison covers, or it would pass on a graph with nothing in it to change (REVIEW.md TST-231)
    levels = [n for n in one['nodes'].values() if n['params'].get('levelinhigh')]
    covers = (
        'floor' in one['inputs'] and len(levels) == 1 and "reads 'floor'" in str(levels[0]['params'].get('leveloutlow'))
    )
    check(
        F,
        "a graph's model is the same after a save and a reload",
        covers and not differing,
        '%s %s; a value, an input and a function compared: %s' % (differing, nodes[:2], covers),
    )
    # an int on an enum parameter is accepted whatever it is, and one beyond the enum's can't be read back: why
    # remove_graph_input checks first (GUIDE.md; REVIEW.md HLP-73)
    t = text(await designer_script(c, 'facts/enum_int_beyond_values'))
    check(
        F,
        "an int beyond an enum's values is accepted and can't be read back",
        'ENUM_5=5' in t and 'ACCEPTED_99' in t and 'READ_99_RAISES' in t,
        t,
    )
    # how a .sbs stores size inheritance (server._RELATIVE_TO): measure it
    inherit_dir = os.path.join(scratch, 'inherit')
    t = text(await designer_script(c, 'facts/size_inheritance_files', folder=inherit_dir))
    stored: dict[str, tuple[list[str | None], list[str | None]]] = {}
    for name in ('Absolute', 'RelativeToInput', 'RelativeToParent'):
        import xml.etree.ElementTree as ET

        g_el = next(ET.parse(os.path.join(inherit_dir, name + '.sbs')).getroot().iter('graph'))
        # a missing element raises AttributeError, reported by the run's except (TST-63)
        graph_rel = [p.find('relativeTo').get('v') for p in g_el.find('baseParameters') or []]  # type: ignore[union-attr]
        node_rel = [
            p.find('relativeTo').get('v')  # type: ignore[union-attr]
            for p in g_el.iter('parameter')
            if p.find('name').get('v') == 'outputsize'  # type: ignore[union-attr]
            and p not in list(g_el.find('baseParameters') or [])
        ]
        stored[name] = (graph_rel, node_rel)
    check(
        F,
        '.sbs size inheritance: 0 absolute, 1 parent, 2 input, defaults unstored',
        stored == {'Absolute': (['0'], ['0']), 'RelativeToInput': (['2'], []), 'RelativeToParent': ([], ['1'])},
        str(stored),
    )
    # a node's default is its own: an instance with no input stores nothing for relative to parent (REVIEW.md TST-222)
    instance_stored: dict[str, list[str | None]] = {}
    for name in ('Absolute', 'RelativeToInput', 'RelativeToParent'):
        outer = next(
            g
            for g in ET.parse(os.path.join(inherit_dir, 'instance_%s.sbs' % name)).getroot().iter('graph')
            if g.find('identifier').get('v') == 'mcp_selftest_inherit_outer'  # type: ignore[union-attr]
        )
        instance_stored[name] = [
            p.find('relativeTo').get('v')  # type: ignore[union-attr]
            for p in outer.iter('parameter')
            if p.find('name').get('v') == 'outputsize' and p.find('relativeTo') is not None  # type: ignore[union-attr]
        ]
    check(
        F,
        '.sbs size inheritance: an instance with no input stores nothing for its default, relative to parent',
        instance_stored == {'Absolute': ['0'], 'RelativeToInput': ['2'], 'RelativeToParent': []}
        and 'instance default RelativeToParent' in t,
        '%s %s' % (instance_stored, t),
    )
    # REVIEW.md TST-3: the remaining GUIDE.md facts, measured
    t = text(
        await c(
            'execute_designer_code',
            {
                'code': dedent("""\
                    from sd.api.sdproperty import SDPropertyInheritanceMethod as M
                    print('API_INHERIT=%d,%d,%d' % (M.RelativeToInput.value, M.RelativeToParent.value, M.Absolute.value))""")
            },
        )
    )
    check(F, 'API inheritance: RelativeToInput 0, RelativeToParent 1, Absolute 2', 'API_INHERIT=0,1,2' in t, t)
    await check_unsaved_bitmap_copies(ctx)
    await check_the_largest_output_size(ctx)
    await check_a_blend_opacity_fed_a_colour_image(ctx)
    await check_a_blend_of_a_grey_image_and_a_colour_one(ctx)
    t = text(await c('describe_node', {'definition': 'tile_generator'}))
    ids_ok = all(
        re.search(r'^\s+%s\s' % re.escape(i), t, re.M)
        for i in (
            'Nb_X',
            'Nb_Y',
            'Pattern_Type',
            'Scale',
            'Offset',
            'Offset_Random',
            'Offset_Random_Seed',
            'Free_Rotation',
            'Luminance_Variation-Contrast',
        )
    )
    pattern = re.search(r'^\s+Pattern_Type\s.*default=(\d+)\n\s+enum: (.*)$', t, re.M)
    check(
        F,
        'tile_generator ids; Pattern_Type 1 image input, 2 square, 9 brick (default)',
        ids_ok
        and pattern is not None
        and pattern.group(1) == '9'
        and 'Image input=1, Square=2' in pattern.group(2)
        and 'Brick=9' in pattern.group(2),
        pattern.group(0).strip() if pattern else 'Pattern_Type not found',
    )
    aniso = added_id(
        text(
            await c(
                'apply_edits',
                {'ops': [{'op': 'add', 'definition': 'noise_anisotropic_noise.sbs/anisotropic_noise'}], **G},
            )
        )
    )
    r_ = await c('preview_node', {'node_id': aniso, 'max_size': 256, **G})
    if is_image(r_):
        import io as _io

        import numpy as np
        from PIL import Image as PILImage

        img = next(x for x in r_.content if x.type == 'image')
        a_ = np.asarray(PILImage.open(_io.BytesIO(base64.b64decode(img.data))).convert('L'), dtype=float)
        along_x, along_y = np.abs(np.diff(a_, axis=1)).mean(), np.abs(np.diff(a_, axis=0)).mean()
        check(
            F,
            'anisotropic noise streaks run horizontally by default',
            bool(along_y > 2 * along_x),
            'mean step along x %.2f, along y %.2f' % (along_x, along_y),
        )
    else:
        check(F, 'anisotropic noise streaks run horizontally by default', False, text(r_))
    await c('apply_edits', {'ops': [{'op': 'delete', 'node': aniso}], **G})
    # exposing a parameter logs these until the function node is named (both in this graph, which has an output node;
    # read_designer_log's docstring says no more of the first than that it may be logged, REVIEW.md TST-246): count
    # each message before and after an exposure made here, so earlier lines can't satisfy the check (REVIEW.md TST-13:
    # it once compared against a header it could never match)
    noise = ('No output node defined', "nodes don't have a variable name")  # logged as "Some <b>Get</b> nodes ..."

    async def noise_counts() -> list[int]:
        found: list[int] = []
        for message in noise:
            header = text(await c('read_designer_log', {'contains': message, 'lines': 1})).splitlines()[0]
            # no match raises AttributeError, which the run's except reports (REVIEW.md TST-63)
            found.append(int(re.search(r'\((\d+) matching line', header).group(1)))  # type: ignore[union-attr]
        return found

    before = await noise_counts()
    log_lv = added_id(text(await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'levels'}], **G})))
    await c(
        'apply_edits',
        {'ops': [{'op': 'expose', 'node': log_lv, 'param': 'levelinlow', 'input_id': 'log_noise_check'}], **G},
    )
    after = await noise_counts()
    await c('remove_graph_input', {'input_id': 'log_noise_check', **G})
    await c('apply_edits', {'ops': [{'op': 'delete', 'node': log_lv}], **G})
    check(
        F,
        'exposing an input logs the documented harmless messages',
        all(b > a for a, b in zip(before, after, strict=False)),
        'counts before %s, after %s' % (before, after),
    )
    # widget capture can't see the GPU-drawn 3D render: a grab of its viewport (leftover
    # content that changes from call to call) is clearly unlike the view's own render
    grab_png = os.path.join(scratch, 'grab3d.png')
    t = text(await designer_script(c, 'facts/grab_3d_view', path=grab_png))
    render = await c('screenshot_designer', {'panel': '3d', 'max_size': 128})
    # the preparation opens the graph, so a Designer the self-test started shows its 3D view; only the user's own
    # layout may hide it (REVIEW.md TST-229: skipped whatever the answer, it was skipped in every run)
    hidden = 'NO_3D_VIEW' in t or 'not visible' in text(render)
    if hidden and ctx.was_running:
        skip(F, 'widget capture of the 3D view is not the render', "no 3D View visible in the user's Designer")
    elif hidden or not is_image(render):
        check(F, 'widget capture of the 3D view is not the render', False, '%s / %s' % (t.strip(), text(render)[:200]))
    else:
        import io as _io

        import numpy as np
        from PIL import Image as PILImage

        shot = PILImage.open(_io.BytesIO(base64.b64decode(next(x for x in render.content if x.type == 'image').data)))
        size = (64, 40)
        a_ = np.asarray(shot.convert('L').resize(size), dtype=float)
        b_ = np.asarray(PILImage.open(grab_png).convert('L').resize(size), dtype=float)
        diff = float(np.abs(a_ - b_).mean())
        check(
            F,
            'widget capture of the 3D view is not the render',
            diff > 20,
            'mean difference %.1f of 255 between the grab and the render' % diff,
        )
    t = text(await designer_script(c, 'facts/embed_and_parent_size', graph=TEST_GRAPH, png=png))
    check(F, 'bitmaps cannot be embedded (NotSupported)', 'EMBED=SDApiError.NotSupported' in t, t)
    check(F, 'setDefaultParentSize takes pixels, not log2', 'PARENT=256' in t, t)
    grad = added_id(
        text(
            await c(
                'apply_edits', {'ops': [{'op': 'add', 'definition': 'gradient_linear_1', 'position': [-600, 600]}], **G}
            )
        )
    )
    nrm = added_id(
        text(
            await c(
                'apply_edits',
                {
                    'ops': [
                        {
                            'op': 'add',
                            'definition': 'normal',
                            'position': [-400, 600],
                            'params': {'intensity': 5.0, 'inversedy': True},
                        }
                    ],
                    **G,
                },
            )
        )
    )
    await c('apply_edits', {'ops': [{'op': 'connect', 'from': grad, 'to': nrm, 'input': 'input1'}], **G})
    px = pixel_values(
        text(await c('node_stats', {'node_id': grad, 'points': [[0, 0], [511, 0], [0, 511], [300, 511]], **G}))
    )
    check(
        F,
        'gradient_linear_1: 1 at top, 0 at bottom',
        min(px[(0, 0)][0], px[(511, 0)][0]) > 0.99 and max(px[(0, 511)][0], px[(300, 511)][0]) < 0.01,
        str(px),
    )
    # height rises towards the top: OpenGL (Y up) normals lean down there, so green < 0.5
    t_gl = text(await c('node_stats', {'node_id': nrm, 'points': [[256, 256]], **G}))
    await c('apply_edits', {'ops': [{'op': 'set', 'node': nrm, 'params': {'inversedy': False}}], **G})
    t_dx = text(await c('node_stats', {'node_id': nrm, 'points': [[256, 256]], **G}))
    # an answer with no pixel fails this check alone, not the rest of the category (REVIEW.md HLP-100)
    gl, dx = pixel_values(t_gl).get((256, 256)), pixel_values(t_dx).get((256, 256))
    # a full-height ramp is a gentle slope (G about 0.49 vs 0.51); the sign is what matters
    check(
        F,
        'normal inversedy=True is OpenGL',
        gl is not None and dx is not None and gl[1] < 0.497 and dx[1] > 0.503 and abs(gl[1] + dx[1] - 1) < 0.002,
        'OpenGL G=%.3f, DirectX G=%.3f' % (gl[1], dx[1]) if gl and dx else '%s / %s' % (t_gl[:150], t_dx[:150]),
    )
    await c('apply_edits', {'ops': [{'op': 'delete', 'node': grad}, {'op': 'delete', 'node': nrm}], **G})
    await check_curvature_smooth_takes_the_format_of_its_normals(ctx)
    # a Dot node (passthrough) has no ID property: Designer's UI portals store it as <userId> in the
    # file and in Designer's memory, not exposed to the API, so the API can't make one (server_tools/layout.py). Any id-like property here would be new
    t = text(await designer_script(c, 'facts/dot_properties'))
    props = re.search(r'DOT_PROPS=(.*)', t)
    check(
        F,
        'a Dot node has no ID property (portal IDs are not exposed to the API)',
        props is not None
        and props.group(1).split(',')
        == sorted(
            [
                '$format',
                '$outputsize',
                '$pixelratio',
                '$pixelsize',
                '$randomseed',
                '$tiling',
                'input',
                'unique_filter_output',
            ]
        ),
        t.strip()[-200:],
    )
    await check_what_a_pass_over_a_graphs_nodes_reads(ctx)
    await check_a_packages_uid_survives_saving_and_a_restamped_one_loads(ctx)
    await check_plane_hi_res_shows_the_height_output_as_relief_and_plane_stays_flat(ctx)
    # it reads the state a Designer starts with, so it comes before the checks below, which save and load that state
    await check_the_default_light_whitens_a_glossy_plane_seen_low_from_yaw_minus_104(ctx)
    # the checks on the 3D view's own state file (ROADMAP item 131), its view put back after each; last, as one raising
    # on a format it doesn't know ends the category's run (REVIEW.md TST-898): any other check goes above this line
    # (REVIEW.md TST-1420)
    await check_height_scale_sets_the_reliefs_strength_and_a_shot_shows_the_users_own(ctx)
    await check_a_tessellation_shows_the_relief_on_the_plane_and_the_users_own_comes_back(ctx)
    await check_a_tessellation_is_refused_with_the_path_tracer_and_a_height_scale_leaves_it(ctx)
    await check_a_mesh_file_shot_takes_no_tessellation_from_the_users_of_the_same_parts(ctx)
    await check_a_level_set_in_designers_tessellation_field_outlasts_the_loads_and_a_shot_says_so(ctx)
    await check_opening_a_graph_puts_the_material_back_at_designers_own_tiling_and_height_scale(ctx)
    await check_shots_keep_the_material_of_a_view_whose_graph_cant_be_put_back(ctx)
    await check_the_3d_views_state_file_is_saved_and_loaded_in_designers_own_home_showing_nothing(ctx)
    await check_a_3d_shots_set_up_is_designers_state_as_it_renders(ctx)
    await check_the_state_files_rotation_is_in_turns_and_its_intensity_the_exposure(ctx)
    await check_a_dropped_maps_url_is_the_one_the_set_up_writes(ctx)
    await check_the_scene_menus_mesh_switch_frames_the_mesh_from_the_cameras_direction(ctx)
    await check_a_state_file_with_another_mesh_loads_it_keeping_the_files_camera(ctx)
    await check_a_mesh_files_import_ends_once_the_materials_menu_lists_its_materials(ctx)
    await check_designers_frame_frames_a_mesh_file_as_its_size_says(ctx)
    await check_a_3d_shot_shows_a_mesh_file_framed_by_designers_frame(ctx)
    await check_a_mesh_file_shown_already_takes_no_load_and_the_3d_view_as_text_says_its_path(ctx)
    await check_a_material_setting_on_a_mesh_file_of_several_materials_is_refused(ctx)
    await check_a_tiling_on_a_mesh_file_over_another_ones_view_is_set_in_its_own_material(ctx)
    await check_graph_puts_its_outputs_on_every_material_of_a_mesh_file(ctx)
    await check_designers_channel_menu_lists_the_materials_channels_flat_or_per_material(ctx)
    await check_opening_a_one_output_graph_shows_its_output_in_its_usages_channel_with_no_menu(ctx)
    await check_designers_mapping_by_usage_feeds_each_channel_its_usages_alias(ctx)
    await check_graph_shows_a_one_output_graph_in_the_channel_its_usage_names(ctx)
    await check_graph_clears_the_channels_an_earlier_graph_fed_and_puts_them_back(ctx)
    await check_a_scene_menus_mesh_shot_over_a_mesh_files_view_takes_the_material_settings_in_its_own(ctx)
    await check_a_tiling_or_a_shader_model_on_a_material_with_override_off_renders_it_overridden(ctx)
    await check_a_mesh_file_that_doesnt_import_is_said_so(ctx)
    await check_a_3d_shot_puts_a_mesh_file_the_user_showed_back(ctx)
    await check_the_3d_panels_title_names_the_mesh_then_the_renderer(ctx)
    await check_the_3d_view_as_text_says_a_known_view_and_the_camera_it_drew(ctx)
    await check_a_state_file_with_one_field_edited_loads_that_field_alone(ctx)
    await check_each_shader_model_picked_is_saved_as_the_set_up_writes_it_and_kept_by_a_relink(ctx)
    await check_a_state_file_missing_its_lights_loads_them_at_designers_defaults(ctx)
    await check_reset_scene_reads_the_state_file_once_it_has_returned(ctx)
    await check_designers_frame_gives_the_view_tables_poses(ctx)
    await check_after_a_load_the_3d_view_follows_the_graph_once_another_graph_and_it_are_opened(ctx)
    await check_a_state_file_load_resets_the_aov_and_keeps_the_renderer_and_displacement(ctx)
    await check_the_3d_views_aov_menu_lists_its_entries_under_each_shader_model_and_the_gpu_path_tracer(ctx)
    await check_an_aov_picked_restarts_the_3d_views_count_on_screen_and_draws_nothing_hidden(ctx)
    await check_view_outputs_in_3d_view_and_the_relink_keep_the_aov(ctx)
    await check_under_opengl_aov_is_refused_before_anything_changes(ctx)
    await check_a_state_file_load_turns_override_material_on_though_the_file_holds_it_off(ctx)
    await check_a_3d_shot_puts_the_users_3d_view_and_default_state_file_back(ctx)
    await check_a_3d_shot_puts_a_leftover_backup_back_first(ctx)
    await check_a_3d_shot_removes_a_leftover_backup_it_cant_put_back_and_says_so(ctx)
    await check_a_3d_shot_refuses_a_state_file_missing_a_field_and_writes_nothing(ctx)
