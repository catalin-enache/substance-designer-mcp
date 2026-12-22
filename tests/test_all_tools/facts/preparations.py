"""What facts' checks read: the self-test graph at exactly 512 px (a gradient sampled at its bottom row), a slope
blur connected into a levels node's input1 (the sd API facts about a connection), and a PNG on disk, also as a bitmap
node in the graph (the save round trip strips its dependency path: SRV-70). The levels node feeds an output, has a
parameter set and one driven by the graph input `floor` (what the save round trip compares: values, an input and a
function graph), and the graph has a default parent size (embed_and_parent_size puts it back: create_graph's graph has
none, which setDefaultParentSize refuses), overridable at 512 px. The graph is open in the editor, so the 3D view
shows it. In a Designer the self-test started, the state file checks' graph, left closed: two outputs of one colour,
base colour and roughness (STATE_GRAPH); one of a gradient's two outputs, a pattern a tiling shows on the mesh
(PATTERN_GRAPH); that gradient in one output, base colour (ONE_GRAPH), and as base colour beside a white opacity
(TWO_GRAPH); grey beside a white metallic (METAL_GRAPH); and the gradient in one output that no channel takes
(DIFFUSE_GRAPH). Left closed too, for the checks of the relief: that grey beside a height of eight ridges
(RELIEF_GRAPH); and for the check of the default light, that grey beside a roughness of 0.05 (GLOSSY_GRAPH)."""

import os

from test_all_tools.common import TEST_GRAPH, Ctx, Ops, prepared_call, refs

STATE_GRAPH = 'mcp_selftest_state_file'  # its outputs on the mesh: their textures saved beside the state file
# two outputs, so Designer maps them by usage rather than asking which channel to show a single one in
STATE_OPS: Ops = [
    {'op': 'add', 'definition': 'uniform', 'ref': 'n', 'position': [-300, 0]},
    {'op': 'add', 'definition': 'output', 'ref': 'o', 'usage': 'baseColor', 'identifier': 'basecolor'},
    {'op': 'connect', 'from': 'n', 'to': 'o', 'input': 'inputNodeOutput'},
    {
        'op': 'add',
        'definition': 'output',
        'ref': 'r',
        'usage': 'roughness',
        'identifier': 'roughness',
        'position': [0, 150],
    },
    {'op': 'connect', 'from': 'n', 'to': 'r', 'input': 'inputNodeOutput'},
]

PATTERN_GRAPH = 'mcp_selftest_pattern'  # a gradient's outputs on the mesh, whose tiling shows (REVIEW.md HLP-321)
PATTERN_OPS: Ops = [
    {'op': 'add', 'definition': 'gradient_linear_1', 'ref': 'n', 'position': [-300, 0]},
    *STATE_OPS[1:],
]

# a gradient in one output, base colour: Designer asks which channel of the material shows it (designer_helpers/view3d.py)
ONE_GRAPH = 'mcp_selftest_one_output'
ONE_OPS: Ops = PATTERN_OPS[:3]
# the same gradient as base colour, and white as opacity, which a material holds at rest: two outputs, which Designer
# maps by usage, its own way of showing that output
TWO_GRAPH = 'mcp_selftest_two_outputs'
TWO_OPS: Ops = [
    *ONE_OPS,
    {'op': 'add', 'definition': 'uniform', 'ref': 'w', 'position': [-300, 150], 'params': {'outputcolor': [1] * 4}},
    {
        'op': 'add',
        'definition': 'output',
        'ref': 'p',
        'usage': 'opacity',
        'identifier': 'opacity',
        'position': [0, 150],
    },
    {'op': 'connect', 'from': 'w', 'to': 'p', 'input': 'inputNodeOutput'},
]
# grey as base colour and white as metallic: a channel STATE_GRAPH's outputs don't feed (REVIEW.md HLP-332)
METAL_GRAPH = 'mcp_selftest_metal'
METAL_OPS: Ops = [
    {
        'op': 'add',
        'definition': 'uniform',
        'ref': 'g',
        'position': [-300, 0],
        'params': {'outputcolor': [0.5, 0.5, 0.5, 1]},
    },
    {'op': 'add', 'definition': 'output', 'ref': 'o', 'usage': 'baseColor', 'identifier': 'basecolor'},
    {'op': 'connect', 'from': 'g', 'to': 'o', 'input': 'inputNodeOutput'},
    {'op': 'add', 'definition': 'uniform', 'ref': 'w', 'position': [-300, 150], 'params': {'outputcolor': [1] * 4}},
    {
        'op': 'add',
        'definition': 'output',
        'ref': 'm',
        'usage': 'metallic',
        'identifier': 'metallic',
        'position': [0, 150],
    },
    {'op': 'connect', 'from': 'w', 'to': 'm', 'input': 'inputNodeOutput'},
]
# a gradient in one output of a usage that no shader model's channels take: a relink of it is refused once Designer's menu
# listed them (designer_helpers/view3d.py, NO_CHANNEL)
DIFFUSE_GRAPH = 'mcp_selftest_diffuse'
DIFFUSE_OPS: Ops = [ONE_OPS[0], {**ONE_OPS[1], 'usage': 'diffuse'}, ONE_OPS[2]]
# the same grey as base colour, and as height eight ridges one under the other, each as wide as the image: shown as
# relief, they make the mesh's left and right edges bumpy
RELIEF_GRAPH = 'mcp_selftest_relief'
RELIEF_OPS: Ops = [
    *METAL_OPS[:3],
    {'op': 'add', 'definition': 'gradient_linear_2', 'ref': 'h', 'position': [-300, 150], 'params': {'Tiling': 8}},
    {'op': 'add', 'definition': 'output', 'ref': 'p', 'usage': 'height', 'identifier': 'height', 'position': [0, 150]},
    {'op': 'connect', 'from': 'h', 'to': 'p', 'input': 'inputNodeOutput'},
]

# the same grey as base colour, glossy: a roughness of 0.05, which shows where the environment's light stands
GLOSSY_GRAPH = 'mcp_selftest_glossy'
GLOSSY_OPS: Ops = [
    *METAL_OPS[:3],
    {
        'op': 'add',
        'definition': 'uniform',
        'ref': 'r',
        'position': [-300, 150],
        'params': {'colorswitch': False, 'outputcolor': [0.05, 0.05, 0.05, 1]},
    },
    {
        'op': 'add',
        'definition': 'output',
        'ref': 'p',
        'usage': 'roughness',
        'identifier': 'roughness',
        'position': [0, 150],
    },
    {'op': 'connect', 'from': 'r', 'to': 'p', 'input': 'inputNodeOutput'},
]


async def prepare(ctx: Ctx) -> None:
    c = ctx.c
    await prepared_call(c, 'create_graph', {'name': TEST_GRAPH, 'size_log2': 9})
    ctx.G = {'graph': TEST_GRAPH}
    from PIL import Image

    ctx.png = os.path.join(ctx.scratch, 'selftest_bitmap.png')
    Image.new('RGB', (64, 32), (200, 100, 50)).save(ctx.png)
    added = refs(
        await prepared_call(
            c,
            'apply_edits',
            {
                'ops': [
                    {
                        'op': 'add',
                        'definition': 'slope_blur.sbs/slope_blur_grayscale_2',
                        'ref': 'slope',
                        'position': [-300, 0],
                    },
                    {
                        'op': 'add',
                        'definition': 'levels',
                        'ref': 'lv',
                        'position': [0, 0],
                        'params': {'levelinhigh': [0.8] * 4},
                    },
                    {'op': 'add', 'definition': 'output', 'ref': 'out', 'position': [300, 0]},
                    {'op': 'connect', 'from': 'slope', 'to': 'lv', 'input': 'input1'},
                    {'op': 'connect', 'from': 'lv', 'to': 'out', 'input': 'inputNodeOutput'},
                    {'op': 'bitmap', 'path': ctx.png, 'position': [-600, 300]},
                    {'op': 'expose', 'node': 'lv', 'param': 'leveloutlow', 'input_id': 'floor', 'default': [0.25] * 4},
                ],
                **ctx.G,
            },
        )
    )
    ctx.slope = added['slope']
    ctx.lv = added['lv']
    await prepared_call(c, 'set_graph_size', {'size_log2': 9, 'overridable': True, **ctx.G})
    await prepared_call(c, 'open_graph', ctx.G)  # its 3D view: a Designer just started has none, with no graph open
    if not ctx.was_running:  # the state file checks, which use it, skip in the user's Designer
        await prepared_call(c, 'create_graph', {'name': STATE_GRAPH, 'size_log2': 8})  # not opened: the editor stays
        await prepared_call(c, 'apply_edits', {'graph': STATE_GRAPH, 'ops': STATE_OPS})
        await prepared_call(c, 'create_graph', {'name': PATTERN_GRAPH, 'size_log2': 8})
        await prepared_call(c, 'apply_edits', {'graph': PATTERN_GRAPH, 'ops': PATTERN_OPS})
        for name, ops in (
            (ONE_GRAPH, ONE_OPS),
            (TWO_GRAPH, TWO_OPS),
            (METAL_GRAPH, METAL_OPS),
            (RELIEF_GRAPH, RELIEF_OPS),
            (DIFFUSE_GRAPH, DIFFUSE_OPS),
            (GLOSSY_GRAPH, GLOSSY_OPS),
        ):
            await prepared_call(c, 'create_graph', {'name': name, 'size_log2': 8})
            await prepared_call(c, 'apply_edits', {'graph': name, 'ops': ops})
