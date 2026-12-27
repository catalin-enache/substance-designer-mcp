"""Looking: preview_node, screenshot_designer, open_graph."""

import io
import os
import shutil
import tempfile
from typing import Annotated, TypedDict

from mcp.server.mcpserver import Image
from mcp.server.mcpserver.exceptions import ToolError
from PIL import Image as PILImage, ImageChops
from pydantic import Field

from .compare import _reference_part
from .core import (
    XY,
    Box,
    Four,
    Graph,
    NoneIfEmpty,
    Output,
    _bridge,
    _checked,
    _helpers_call,
    _local_path,
    _output_note_in,
    _tool,
    _with_undo,
)
from .functions import NO_PARAMETER
from .image_reading import REFERENCE_ORIENTATION, _open_image
from .measure import _crop_box, _labelled, _sheet, _to_display
from .output import _load_8bit

# screenshot_designer('3d', zoom=...): steps either way (their size: designer_helpers/state3d.py)
ZOOM_STEPS = 30
# screenshot_designer('3d', environment_rotation=..., environment_exposure=...): degrees and Exposure either way, the
# tool's own limits (their units in the state file: designer_helpers/state3d.py)
ENVIRONMENT_ROTATION = 180
ENVIRONMENT_EXPOSURE = 10
# screenshot_designer('3d', height_scale=...): the most, as Designer's own field takes 0 to it (state3d.py)
HEIGHT_SCALE = 10000
# screenshot_designer('3d', tessellation=...): the most, as Designer's own field takes 1 to it (state3d.py)
TESSELLATION = 16
# screenshot_designer('3d', mesh=...): the extensions of the mesh files Designer imports (ROADMAP.md item 84)
MESH_FORMATS = ('usd', 'usda', 'usdz', 'fbx', 'obj', '3ds', 'dae', 'dxf', 'stl', 'ply', 'gltf', 'glb')
# the lines of a 3D shot that come beside its image, in the order printed: what was done to Designer's window, what was
# set up, and a render that may not have followed the set-up (designer_helpers/shot3d.py); and, of another shot, the graph
# in the editor and the wait for Designer's render (designer_helpers/screenshots.py)
WINDOW = "Designer's window: "
SET_UP = '3D view: '
NOTES = (WINDOW, SET_UP, '3D render: ', 'Shot: ')
# the last line of a 3D shot with a reference picture: the part of the picture shown and the file's size, both as
# reference_region counts them, so that an agent can pick the next region (REVIEW.md SRV-387)
SIDES = 'Left: the 3D shot. Right: the reference, %s of %dx%d px.'


@_tool(read_only=False, destructive=False, idempotent=True, open_world=False)
def preview_node(
    node_id: Annotated[str, Field(description="The node's id: get node ids from describe_graph.")],
    graph: Graph = None,
    output: Output = None,
    max_size: Annotated[
        int, Field(description="The image's longest side in pixels, at most (a larger image is scaled down).")
    ] = 512,
    tiled: Annotated[
        bool,
        Field(
            description='The image shifted by half its width and half its height, wrapping round, as the middle of a '
            '2x2 tiling shows it. Its edges then meet in a cross through the middle, where a seam shows as a line.'
        ),
    ] = False,
    crop: Annotated[
        NoneIfEmpty[Four],
        Field(
            description="[left, top, right, bottom] as fractions 0-1 of the node's image, after tiled: that part at "
            'full resolution, before max_size scales it down.'
        ),
    ] = None,
) -> list[str | Image]:
    """Compute the graph in Designer and return the image produced by one node (any node, not
    just outputs).
    With tiled or crop, a line beside the image says what was done: the size of the node's image, the shift, the crop's
    box in pixels of the image it was cut from (the shifted one with tiled), and the size shown.
    The call may add a temporary output node and delete it, within one undo step."""
    _check_crop(crop)
    tmp_dir = tempfile.mkdtemp(prefix='sd_preview_')
    out_path = os.path.join(tmp_dir, 'node.png')
    try:
        # Wrapped in an undo step because a temporary output node may be added and removed
        text = _bridge(
            _with_undo(
                _helpers_call('save_node_output(%r, %r, %r, %r)' % (node_id, out_path, graph, output)),
                'Claude: preview node',
                edit=False,  # its step, a temporary node added and removed, changes nothing (core.py, SessionStep)
            ),
            '<preview_node>',
            300,
        )
        if not os.path.exists(out_path):
            # Keep only the final error line(s) from Designer's traceback
            raise ToolError(text.strip().splitlines()[-1] if text.strip() else 'preview failed')
        im, line = _previewed(_load_8bit(out_path), tiled, crop, max_size, 'image of node %s' % node_id)
        buf = io.BytesIO()
        im.save(buf, format='PNG')
        note = _output_note_in(text)
        return [Image(data=buf.getvalue(), format='png'), *filter(None, (note, line))]
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def _previewed(
    im: PILImage.Image, tiled: bool, crop: Four | None, max_size: int, what: str
) -> tuple[PILImage.Image, str | None]:
    """Returns preview_node's image as shown, and the line saying what was done to it (None with neither tiled nor
    crop). The steps, in order:
    - tiled: the image shifted right and down by its integer halves, wrapping round;
    - crop: the part `crop`, at full resolution (_fraction_box, `what` naming the image in its refusal);
    - the image scaled down to max_size."""
    if not tiled and crop is None:
        im.thumbnail((max_size, max_size))
        return im, None
    w, h = im.size
    said = ["The node's image is %dx%d." % (w, h)]
    if tiled:
        dx, dy = w // 2, h // 2
        im = ImageChops.offset(im, dx, dy)
        said.append(
            'Shifted %d px right and %d px down, wrapping round: its edges meet at x=%d and y=%d.' % (dx, dy, dx, dy)
        )
    if crop is not None:
        box = _fraction_box(crop, im.size, what)
        im = im.crop(box)
        said.append(
            'Cropped to pixels %s (left, top, right, bottom)%s.' % (list(box), ' of the shifted image' if tiled else '')
        )
    full = im.size
    im.thumbnail((max_size, max_size))
    if im.size == full:
        said.append('Shown at %dx%d, at full resolution.' % full)
    else:
        said.append('Shown scaled down to %dx%d.' % im.size)
    return im, ' '.join(said)


def _check_crop(crop: Four | None) -> None:
    """Refuses a crop that isn't [left, top, right, bottom] as fractions 0-1, with left < right and top < bottom:
    screenshot_designer's and preview_node's, before anything reaches Designer."""
    if crop is not None and (not all(0.0 <= v <= 1.0 for v in crop) or not (crop[0] < crop[2] and crop[1] < crop[3])):
        raise ToolError('crop is [left, top, right, bottom] as fractions 0-1, with left < right and top < bottom')


def _fraction_box(crop: Four, size: tuple[int, int], what: str) -> Box:
    """The box in pixels of `crop`, [left, top, right, bottom] as fractions of an image of `size`. Refuses a crop
    under a pixel, ending its message with `what`: what the image is, and anything said after it."""
    w, h = size
    box = (round(crop[0] * w), round(crop[1] * h), round(crop[2] * w), round(crop[3] * h))
    if box[2] - box[0] < 1 or box[3] - box[1] < 1:
        raise ToolError('crop %r is less than a pixel of the %dx%d %s' % (list(crop), w, h, what))
    return box


def _picture(path: str, region: Box | None) -> tuple[PILImage.Image, str]:
    """The part of the reference picture to show beside a 3D shot, `region` as _crop_box clamps it or all of it, and the
    line for it (SIDES). Refuses what compare_to_reference refuses of a reference."""
    im = _open_image(path)
    box = _crop_box(region or (0, 0, *im.size), *im.size, 'reference_region')
    return _to_display(*_reference_part(im, box)), SIDES % (list(box), *im.size)


def _beside(shot: PILImage.Image, picture: PILImage.Image, max_size: int) -> Image:
    """The 3D shot and the reference picture side by side, labelled, at one height, neither stretched. The height is
    that of the taller one, so the other is enlarged, but for what keeps each side's longest side within max_size. It
    is 1 px at least, so a side over max_size times wider than high comes out wider than max_size."""
    both = (shot, picture)
    height = max(1, min(max(im.height for im in both), max_size, *(max_size * im.height // im.width for im in both)))
    shown = [im.resize((max(1, round(im.width * height / im.height)), height)) for im in both]
    return _sheet([_labelled(im, label) for im, label in zip(shown, ('3D shot', 'reference'), strict=True)])


class _SetUp(TypedDict):
    """screenshot_designer's options that set the 3D view up, as the shot takes them: None, or '', for one it doesn't
    set."""

    graph: str | None
    mesh: str | None
    view: str | None
    zoom: int | None
    tiling: float | None
    orbit: XY | None
    pan: XY | None
    environment: str | None
    environment_rotation: float | None
    environment_exposure: float | None
    shader_model: str | None
    aov: str | None
    height_scale: float | None
    tessellation: int | None


# a 3D shot that may be the view's last frame (the docstring): ROADMAP item 83's case of about 20 s, not targeted
@_tool(read_only=False, destructive=False, idempotent=False, open_world=False)
def screenshot_designer(
    panel: Annotated[
        str,
        Field(
            description="window, graph, 2d, 3d, explorer, parameters, library or console. 'graph' is the node view "
            "alone (no title bar or toolbars). '3d' returns the 3D view's own render (material on the mesh). Inside "
            "'window' the 3D area doesn't show the render. 'parameters' shows the Properties panel, titled PARAMETERS "
            'while nothing is in it.'
        ),
    ] = 'window',
    max_size: Annotated[
        int,
        Field(
            description="The image's longest side in pixels, at most (a larger image is scaled down). With "
            "reference_path, each side's, so the image is up to twice as wide."
        ),
    ] = 1000,
    crop: Annotated[
        NoneIfEmpty[Four],
        Field(description='[left, top, right, bottom] as fractions 0-1 of the panel, applied before max_size.'),
    ] = None,
    graph: Annotated[
        str | None,
        Field(
            description="Puts that graph's outputs on the mesh, on each of its materials, selecting it in the Explorer "
            "(outputs added to the graph open in the editor don't reach it by themselves); the channels they don't "
            "feed show as a material at rest. A graph of one output goes in the material's channel named after its "
            'usage; with no usage, or one the shader model has no channel for, it is refused, naming the usages.'
        ),
    ] = None,
    mesh: Annotated[
        str | None,
        Field(
            description="One of the 3D view's Scene menu (Plane, Sphere, Rounded cube...) or the path of a mesh file "
            "(%s), framed as Designer's Frame frames it, unless the view shows it already. Plane (hi-res) shows the "
            "graph's height output as relief (not under UsdPreviewSurface), and Plane stays flat at tessellation 1."
            % ', '.join(MESH_FORMATS)
        ),
    ] = None,
    view: Annotated[
        str | None,
        Field(
            description="Default, Front, Right, Back, Left, Top or Bottom, framed as Designer's Frame frames the mesh."
        ),
    ] = None,
    zoom: Annotated[
        int,
        Field(
            description="Steps closer, -%d to %d, x1.11 each (negative: away, x1.1 each), from view's framing, a new "
            "mesh's framing, or else the user's view; after pan it comes closer to what is in the middle."
            % (ZOOM_STEPS, ZOOM_STEPS)
        ),
    ] = 0,
    tiling: Annotated[
        float | None,
        Field(
            description='How often the material repeats on the mesh (refused for a mesh using more than one '
            "material). It shows only with the material's Override Material on: one off is turned on for the render, "
            "which says so, and the user's view comes back after."
        ),
    ] = None,
    height_scale: Annotated[
        float | None,
        Field(
            description="How strong the relief of the graph's height output is: the 3D view's Height scale, 0 to 10000 "
            '(Designer starts at 1). Cube and Plane, of few polygons, stay flat at tessellation 1 and show it coarsely '
            'at 16; UsdPreviewSurface shows none. As with tiling, a mesh using more than one material is refused, '
            "Override Material is turned on for the render, and the user's view comes back after."
        ),
    ] = None,
    tessellation: Annotated[
        int | None,
        Field(
            description="How finely the mesh's polygons are split, which cleans the edges of the relief: the 3D view's "
            'Tessellation factor, a whole number, 1 to 16 (Designer starts at 1). A shot with height_scale alone takes '
            '16. Refused on a mesh file, and with the GPU path tracer for the memory it takes there: height_scale alone '
            "then sets none, which the result says. It changes nothing with the OpenGL renderer. The user's "
            'comes back after. The result says when Designer showed another level than the one set.'
        ),
    ] = None,
    orbit: Annotated[
        NoneIfEmpty[XY],
        Field(
            description='[right, up] degrees the camera turns around the point it looks at, -180 to 180 and -90 to 90 '
            '(from Front, [90, 0] is Right, [0, 20] a low angle from above).'
        ),
    ] = None,
    pan: Annotated[
        NoneIfEmpty[XY],
        Field(
            description='[right, up] the camera moves sideways, in fractions of the view at that point, each -1 to 1 '
            '(nearer parts move more).'
        ),
    ] = None,
    environment: Annotated[
        str | None,
        Field(
            description="One of Designer's environment maps (its Library's HDRI environments, such as "
            'studio_white_soft_light or studio_black_soft_light; an unknown name lists them).'
        ),
    ] = None,
    environment_rotation: Annotated[
        float | None,
        Field(
            description='The angle in degrees the environment is set to around the mesh, -180 to 180 (not added to '
            'the angle before, unlike orbit). Set it to see relief lit from the side.'
        ),
    ] = None,
    environment_exposure: Annotated[
        float | None,
        Field(description="The environment's Exposure, -10 to 10, higher brighter (Designer starts at 0)."),
    ] = None,
    shader_model: Annotated[
        str | None,
        Field(
            description="The shader model of the mesh's material, as Materials > the material lists it: "
            "AdobeStandardMaterial, OpenPBR Surface (Designer's default) or UsdPreviewSurface. Refused for a mesh "
            "using more than one material. The model shows only with the material's Override Material on: one off "
            "is turned on for the render, which says so, and the user's view comes back after. Since Blender 4.0, its "
            'Principled BSDF is based on OpenPBR Surface.'
        ),
    ] = None,
    aov: Annotated[
        str | None,
        Field(
            description="One of the 3D view's AOVs, by the name its AOV menu gives it (Designer 16's Rasterizer: Beauty, "
            'Material albedo, Material IOR, Material metalness, Material roughness, Material transmission, Shading '
            "normal, World position): the render shows that channel, and the user's AOV comes back after. An unknown "
            'name lists them. Refused under the OpenGL renderer, which lists none.'
        ),
    ] = None,
    as_text: Annotated[
        bool,
        Field(
            description="With panel='3d': what the 3D view shows, as text, with no render, a line each. The lines "
            'mesh, tiling, environment, environment_rotation, environment_exposure, shader_model, height_scale, '
            'tessellation and aov give each value as that option takes it: given back to it, the value reads as shown '
            'already, but a tiling, a shader model or a height scale on a material whose Override Material is off, '
            "which the shot turns on, and a tessellation where it is refused. Where it isn't refused, give height_scale "
            "back with tessellation, or the tessellation becomes 16. A map not of Designer's own is said by its URL "
            'instead, and a shader model the Materials menu lacks by its name in the state file, which shader_model '
            "refuses. A field that can't be read says why. Also the camera, the "
            'renderer and the Override Material of each material the mesh uses, by name (`Override Material: Body on, '
            'Joints off`). The aov, renderer and Override Material lines are left out where Designer gives none. Takes '
            'no set-up option, no crop and no reference.'
        ),
    ] = False,
    reference_path: Annotated[
        str | None,
        Field(
            description="With panel='3d': the image file of a picture to match. The result is then one image, the shot "
            'on the left and the picture on the right, at one height, each side at most max_size.'
        ),
    ] = None,
    reference_region: Annotated[
        NoneIfEmpty[Box],
        Field(
            description='[x0, y0, x1, y1] in pixels: the part of the picture to show, e.g. the area that crop shows of '
            'the shot, for a close-up of both. ' + REFERENCE_ORIENTATION
        ),
    ] = None,
) -> list[str | Image]:
    """Capture Designer's own UI (never other apps). Shows what the user sees (node layout, 2D view, properties).
    open_graph(frame=... / node_ids=...) zooms the graph panel to a section first. A 'window', 'graph', '2d' or
    'parameters' shot says which graph is in the editor.
    '3d' goes through the clipboard: its text is put back, anything else on it may be lost. The 3D view draws only while Designer's window is on screen: on macOS '3d'
    puts a minimized, covered or hidden window there for the shot, transparent so the user doesn't see it, never
    taking focus, then puts it back as it was, and says so. It is left up if the user switched to Designer during
    the shot and Designer is still the app in front as it ends. Tell the user when the result says it left Designer's
    window up or in front, that a backup of their default 3D state it couldn't put back was removed, or that their 3D
    view no longer follows a graph. Tell them too when an aborted call (a cancel, or the time limit) names 3D view steps
    it began: their 3D view stays as the call left it, and Scene > Reset Scene then loads the default 3D state, not the
    view they had. After a set-up that moved the camera, switched the
    mesh, or changed the tiling, the height scale, the tessellation, the light, the shader model or the AOV, a render
    identical to the one before is said. If the 3D view redrew after the set-up, the change may show nothing: shoot
    again only if a difference was expected. Otherwise the view may not have been drawn: shoot again with the same
    set-up, as when the result says the 3D view hadn't settled within 3 s. A mesh file that didn't import within 30 s is
    said so: shooting again won't help, and read_designer_log says if Designer failed to import it.
    A '2d', '3d', 'graph' or 'window' shot that finds Designer computing, as after an edit, waits until Designer's
    render is done, and says so: at most 30 s (60 s with a set-up), then it says Designer was still computing, and the
    next shot waits for it again. Once the render is done, a '2d', 'graph' or 'window' shot waits 2 s more, for the
    panels' changes after it.
    With graph=, a 3D shot says when it shows the graph's outputs as they are now: until an edit, the same shot looks the
    same. Without graph=, it shows the 3D view's material, which an edit may not have reached: pass graph=. A 3D shot
    lacking the mesh or view the call set may be an old frame: shoot again with the same set-up.
    '3d' can set up the view first with graph, mesh, view, orbit, pan, zoom, tiling, height_scale, tessellation,
    the light, shader_model and aov, and says what it set (stopped partway, the steps it began). After the render it
    puts the user's 3D view back and says so, so each call starts from the view the user left. A view that showed a
    graph's outputs gets the editor's graph's back after each load, on the materials that showed them, through the
    Explorer: this selects that graph there, expanding its package, and turns the Properties panel to it. The camera,
    the mesh, the tiling, the height scale, the tessellation, the light and the shader model go through Designer's
    default 3D state file, which the call writes and puts back. When the view hadn't settled within 3 s after a step,
    or hadn't by the render since the window came back with no step restarting it, the result also gives the view's
    count if below 8 (off screen, as last drawn) and what may hold it there: still refining, or the Rasterizer's
    Samples below 8 or its accumulation antialiasing off (Renderer > Edit settings). A shot where nothing of this happens says nothing of the count.
    An image costs about width x height / 750 tokens (1000 x 700 is about 930), so keep
    max_size small and crop to what you need.

    With as_text, '3d' renders nothing and uses no clipboard: it says what the 3D view shows, a line each, and leaves
    Designer's window as it is. It saves the session's state to the default 3D state file to read it, then puts the
    user's file back. A backup an earlier call left is put back, or removed, before the Save, and said first."""
    _check_crop(crop)
    options: _SetUp = {
        'graph': graph,
        'mesh': mesh,
        'view': view,
        'zoom': zoom or None,
        'tiling': tiling,
        'orbit': orbit if orbit and any(orbit) else None,  # 0 both ways: nothing to set, as zoom=0
        'pan': pan if pan and any(pan) else None,
        'environment': environment,
        # values written in the state file, 0 included: unlike a turn, pan or zoom of 0, not nothing to do
        'environment_rotation': environment_rotation,
        'environment_exposure': environment_exposure,
        'shader_model': shader_model,
        'aov': aov,
        'height_scale': height_scale,  # 0 included, as the environment's values
        'tessellation': tessellation,
    }
    given = [name for name, value in options.items() if value not in (None, '')]
    if given and panel != '3d':
        raise ToolError("%s: these set up the 3D view, so they go with panel='3d'" % ', '.join(given))
    beside = [
        name for name, value in (('reference_path', reference_path), ('reference_region', reference_region)) if value
    ]
    if beside and panel != '3d':
        raise ToolError("%s: the picture comes beside a 3D shot, so it goes with panel='3d'" % ', '.join(beside))
    if as_text:
        return _3d_as_text(panel, given + beside + (['crop'] if crop is not None else []))
    if reference_region and not reference_path:
        raise ToolError('reference_region needs reference_path, the image it is a part of')
    if not -ZOOM_STEPS <= zoom <= ZOOM_STEPS:
        raise ToolError('zoom is -%d to %d steps (positive: closer), not %r' % (ZOOM_STEPS, ZOOM_STEPS, zoom))
    if tiling is not None and not tiling > 0:
        raise ToolError('tiling is how often the material repeats on the mesh: more than 0, not %r' % tiling)
    if orbit is not None and not (abs(orbit[0]) <= 180 and abs(orbit[1]) <= 90):
        raise ToolError(
            'orbit is [right, up] in degrees, -180 to 180 and -90 to 90 (negative: left, down), not %r' % list(orbit)
        )
    if pan is not None and not all(abs(v) <= 1 for v in pan):
        raise ToolError(
            'pan is [right, up] in fractions of the view, each -1 to 1 (negative: left, down), not %r' % list(pan)
        )
    if environment_rotation is not None and not abs(environment_rotation) <= ENVIRONMENT_ROTATION:
        raise ToolError(
            'environment_rotation is in degrees, -%d to %d, not %r'
            % (ENVIRONMENT_ROTATION, ENVIRONMENT_ROTATION, environment_rotation)
        )
    if environment_exposure is not None and not abs(environment_exposure) <= ENVIRONMENT_EXPOSURE:
        raise ToolError(
            "environment_exposure is the environment's Exposure, -%d to %d (Designer starts at 0), not %r"
            % (ENVIRONMENT_EXPOSURE, ENVIRONMENT_EXPOSURE, environment_exposure)
        )
    if height_scale is not None and not 0 <= height_scale <= HEIGHT_SCALE:
        raise ToolError(
            "height_scale is the material's Height scale, 0 to %d (Designer starts at 1), not %r"
            % (HEIGHT_SCALE, height_scale)
        )
    if tessellation is not None and not 1 <= tessellation <= TESSELLATION:
        raise ToolError(
            "tessellation is the mesh's Tessellation factor, a whole number, 1 to %d (Designer starts at 1), not %r"
            % (TESSELLATION, tessellation)
        )
    mesh = _mesh_file(mesh) if mesh else None
    picture = _picture(reference_path, reference_region) if reference_path else None
    tmp_dir = tempfile.mkdtemp(prefix='sd_shot_')
    out_path = os.path.join(tmp_dir, 'shot.png')
    call = 'save_screenshot(%r, %r)' % (panel, out_path)
    if panel == '3d':  # Designer's window on screen through the set-up and the render (designer_helpers/shot3d.py)
        setup = (  # '': none
            *(out_path, graph or None, mesh or None, view or None, zoom, tiling, options['orbit'], options['pan']),
            *(environment or None, environment_rotation, environment_exposure, shader_model or None, aov or None),
            *(height_scale, tessellation),
        )
        call = 'shoot_3d(%s)' % ', '.join(map(repr, setup))
    try:
        text = _bridge(_helpers_call(call), timeout=120 if given else 60)
        lines = text.splitlines()
        window = [line for line in lines if line.startswith(WINDOW)]
        set_up = [line for line in lines if line.startswith(SET_UP)]
        begun = [line for line in lines if line.startswith('3D view, setting: ')]
        # an error after the set-up, or partway: what was set, then that the view was put back; an abort: the steps it
        # began, the view left as they set it; and what became of the user's window (designer_helpers/scene3d.py,
        # shot3d.py)
        said = ''.join('\n' + line for line in window + (set_up or begun))
        if not os.path.exists(out_path):
            raise ToolError((text.strip().splitlines()[-1] if text.strip() else 'screenshot failed') + said)
        im = PILImage.open(out_path).convert('RGB')
        if crop is not None:
            im = im.crop(_fraction_box(crop, im.size, 'panel' + said))
        notes = [line for line in lines if line.startswith(NOTES)]
        if picture is not None:
            shown, sides = picture
            return [_beside(im, shown, max_size), *notes, sides]
        im.thumbnail((max_size, max_size))
        buf = io.BytesIO()
        im.save(buf, format='PNG')
        return [Image(data=buf.getvalue(), format='png'), *notes]
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def _mesh_file(mesh: str) -> str:
    """screenshot_designer's `mesh` as the helpers take it. A name of the 3D view's Scene menu holds no extension and no
    folder, and is sent as given: the helpers know the names. Anything else is a mesh file's path, made absolute
    (_local_path). Refuses a path whose extension isn't one of MESH_FORMATS, and one that is no file."""
    if not (os.path.splitext(mesh)[1] or os.sep in mesh or '/' in mesh):
        return mesh
    path = _local_path(mesh) or mesh  # a path given, a path back
    if os.path.splitext(path)[1][1:].lower() not in MESH_FORMATS:
        raise ToolError(
            "mesh %r is neither one of the 3D view's Scene menu nor a mesh file Designer imports (%s)"
            % (mesh, ', '.join(MESH_FORMATS))
        )
    if not os.path.isfile(path):
        raise ToolError('mesh: no such file: %s' % path)
    return path


def _3d_as_text(panel: str, given: list[str]) -> list[str | Image]:
    """screenshot_designer(panel='3d', as_text=True): the 3D view as text, a line each (designer_helpers/scene3d.py,
    shown_3d), or refused when `panel` isn't '3d' or `given` names options it doesn't take. Its error ends with what was
    done to the default state file first (a leftover backup put back or removed), as a shot's does."""
    if panel != '3d':
        raise ToolError("as_text says what the 3D view shows, so it goes with panel='3d'")
    if given:
        raise ToolError('as_text says what the 3D view shows, with no render: it takes no %s' % ', '.join(given))
    text = _bridge(_helpers_call('shown_3d()'), timeout=60).strip()
    if '--- ERROR ---' in text:
        lines = text.splitlines()
        raise ToolError(lines[-1] + ''.join('\n' + line for line in lines if line.startswith(SET_UP)))
    return [text]


@_tool(read_only=False, destructive=False, idempotent=True, open_world=False)
def open_graph(
    graph: Annotated[str, Field(description="The graph's identifier, or its address, such as pkg:///mats/wall.")],
    node_id: Annotated[
        str | None, Field(description="Centres the view on one node (Designer's own focus, zoomed in close).")
    ] = None,
    node_ids: Annotated[list[str] | None, Field(description='Fits the view to these nodes and their comments.')] = None,
    frame: Annotated[str | None, Field(description="Fits the view to a frame, by the frame's title.")] = None,
    rect: Annotated[
        NoneIfEmpty[Four], Field(description='Fits the view to [x, y, width, height] in graph units.')
    ] = None,
    function: Annotated[
        str | None,
        Field(
            description="Opens a function graph of the graph's package instead, by identifier or address: node_id, "
            'node_ids, frame and rect then name its nodes and frames.'
        ),
    ] = None,
    parameter: Annotated[
        str | None,
        Field(
            description="A node's function on this parameter: refused, as Designer's editor opens the node's graph "
            'instead; describe_graph shows it.'
        ),
    ] = None,
) -> str:
    """Open a graph in Designer's graph editor (so the user and screenshot_designer see it;
    closes Designer's Home screen if it is showing). A graph with outputs also shows in the 3D view, whose tiling and
    height scale go back to 1 (Designer's preference for this at its default). By default the whole graph is fitted in
    view. To look at one section, fit the view to a frame, to node_ids or to rect, with a little padding and
    at most 100 % zoom; it zooms in Designer's own wheel steps (1.2x), so the view may show up
    to one step more than the area. Or centre it on node_id. Prints the zoom and the visible area in graph units; "could not fit" instead of "fitted" when the
    view can't show the whole area (Designer's zoom stops at 5 %). With function, it opens a function graph of the
    package the same way. A node's function can't be opened (Designer's editor opens the node's graph instead):
    describe_graph shows it. An FX-Map's own graph can't be opened either. Centred on an FX-Map node, or fitted to
    nodes including one, the result says so and names describe_graph, which lists it."""
    if parameter:  # with node_id or without, as either would be refused next (REVIEW.md SRV-206)
        raise ToolError(
            NO_PARAMETER
            if function
            else "Designer's editor can't open a node's function: openResourceInEditor opens the node's graph "
            'instead. describe_graph(graph=%r, node_id=%s, parameter=%r) shows it, or the user opens it in '
            'Designer.' % (graph, repr(node_id) if node_id else "<the node's id>", parameter)
        )
    chosen = [
        name
        for name, value in (('node_id', node_id), ('node_ids', node_ids), ('frame', frame), ('rect', rect))
        if value not in (None, '', [])
    ]
    if len(chosen) > 1:
        raise ToolError('choose one of node_id, node_ids, frame or rect (got %s)' % ', '.join(chosen))
    return _checked(
        # '' or [] is no choice, as above: sent as one, frame='' was looked for as a title (REVIEW.md SRV-180)
        _bridge(
            _helpers_call(
                'open_graph(%r, %r, %r, %r, %r, %r)'
                % (graph, node_id or None, node_ids or None, frame or None, rect, function or None)
            ),
            timeout=60,
        )
    )
