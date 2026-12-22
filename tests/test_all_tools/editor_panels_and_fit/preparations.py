"""What editor_panels_and_fit's checks read: the self-test graph in the editor (no Home screen; the selection is read
from its view), with nodes spread apart and a frame around two of them: fitting the view to one item must leave a node
out of view, and fitting the whole graph must show every frame whole. Then the 3D view's checks' graphs, left closed: a
checker in two outputs (VIEW3D_GRAPH), one colour in two outputs, no pattern (VIEW3D_PLAIN), and one colour that
Designer's engine takes seconds to compute after an edit (VIEW3D_SLOW, its colour's node ctx.slow_colour)."""

from collections.abc import Sequence

from test_all_tools.common import TEST_GRAPH, Ctx, Ops, prepared_call, refs


async def prepare(ctx: Ctx) -> None:
    c = ctx.c
    await prepared_call(c, 'create_graph', {'name': TEST_GRAPH, 'size_log2': 9})
    ctx.G = {'graph': TEST_GRAPH}
    added = refs(
        await prepared_call(
            c,
            'apply_edits',
            {
                'ops': [
                    {'op': 'add', 'definition': 'noise_clouds_2.sbs/clouds_2', 'ref': 'clouds', 'position': [-600, 0]},
                    {
                        'op': 'add',
                        'definition': 'slope_blur.sbs/slope_blur_grayscale_2',
                        'ref': 'slope',
                        'position': [-300, 0],
                    },
                    {'op': 'add', 'definition': 'levels', 'ref': 'lv', 'position': [0, 0]},
                    {'op': 'add', 'definition': 'output', 'ref': 'out', 'position': [300, 0]},
                    {'op': 'add_frame', 'title': 'Shape', 'nodes': ['clouds', 'slope']},
                ],
                **ctx.G,
            },
        )
    )
    ctx.clouds = added['clouds']
    ctx.slope = added['slope']
    await prepared_call(c, 'open_graph', {'graph': TEST_GRAPH})
    if not ctx.was_running:  # the 3D view's checks, which use it, skip in the user's Designer
        await prepared_call(c, 'create_graph', {'name': VIEW3D_GRAPH, 'size_log2': 9})  # not opened: the editor stays
        await prepared_call(c, 'apply_edits', {'graph': VIEW3D_GRAPH, 'ops': CHECKER_OPS})
        await prepared_call(c, 'create_graph', {'name': VIEW3D_PLAIN, 'size_log2': 9})
        await prepared_call(c, 'apply_edits', {'graph': VIEW3D_PLAIN, 'ops': PLAIN_OPS})
        await prepared_call(c, 'create_graph', {'name': VIEW3D_SLOW, 'size_log2': 12})
        slow = refs(await prepared_call(c, 'apply_edits', {'graph': VIEW3D_SLOW, 'ops': SLOW_OPS}))
        for i in range(SLOW_PROCESSORS):
            args = {'graph': VIEW3D_SLOW, 'node_id': slow['p%d' % i], 'expression': SLOW_FUNCTION}
            await prepared_call(c, 'set_function', args)
        ctx.slow_colour = slow['u']


VIEW3D_GRAPH = 'mcp_selftest_view3d'  # the 3D view checks' own
VIEW3D_ADDED = 'mcp_selftest_view3d_added'  # the designer fact's: opened, then given its outputs
VIEW3D_EMPTY = 'mcp_selftest_view3d_empty'  # a graph with no outputs, opened in the editor (REVIEW.md HLP-282)
# one output of a usage, diffuse, that no channel of the mesh's shader model takes: Designer asks which channel shows
# it, and the shot finds none named after it (designer_helpers/view3d.py)
VIEW3D_NO_CHANNEL = 'mcp_selftest_view3d_no_channel'
NO_CHANNEL_OPS: Ops = [
    {'op': 'add', 'definition': 'uniform', 'ref': 'n', 'position': [-300, 0]},
    {'op': 'add', 'definition': 'output', 'ref': 'o', 'usage': 'diffuse', 'identifier': 'diffuse'},
    {'op': 'connect', 'from': 'n', 'to': 'o', 'input': 'inputNodeOutput'},
]
# a checker into two outputs, base colour and roughness: two, so Designer maps them by usage rather than asking which
# channel to show a single one in (designer_helpers/view3d.py)
CHECKER_OPS: Ops = [
    {'op': 'add', 'definition': 'pattern_checker_1.sbs/checker_1', 'ref': 'n', 'position': [-300, 0]},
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
VIEW3D_PLAIN = 'mcp_selftest_view3d_plain'  # one colour on the mesh: no pattern
PLAIN_OPS: Ops = [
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
# one colour, which Designer's engine takes about 6.6 s to compute after an edit at 4096 px (designer_helpers/engine.py,
# measured): a Uniform Color into SLOW_PROCESSORS Pixel Processors, each the mean of SLOW_SAMPLES samples of its input
# at places spread at random over it, into two outputs. Spread so, the samples defeat the texture cache, which kept
# samples near each pixel fast
VIEW3D_SLOW = 'mcp_selftest_view3d_slow'
SLOW_PROCESSORS = 4
SLOW_SAMPLES = 48
SLOW_RED: Sequence[float] = [0.8, 0.1, 0.1, 1.0]  # its colour as built, and the colours the checks edit it to
SLOW_GREEN: Sequence[float] = [0.1, 0.7, 0.2, 1.0]
SLOW_BLUE: Sequence[float] = [0.1, 0.2, 0.8, 1.0]  # for two edits back to back that end on a colour of their own


def _spread_mean(samples: int) -> str:
    """set_function's expression for a Pixel Processor: the mean of `samples` samples of its input, each at a place a
    hash of the pixel's position gives, the same at every compute."""
    places = [
        'h%d = sin(dot($pos, float2(%g, 78.233))) * 43758.5453; v%d = sin(dot($pos, float2(%g, 11.135))) * 24634.6345'
        % (k, 12.9898 + k, k, 39.3468 + k)
        for k in range(samples)
    ]
    terms = ' + '.join(
        "sample(0, float2(h%d - floor(h%d), v%d - floor(v%d)), filter='bilinear')" % (k, k, k, k)
        for k in range(samples)
    )
    return '; '.join(places) + '; (%s) * %r' % (terms, 1.0 / samples)


SLOW_FUNCTION = _spread_mean(SLOW_SAMPLES)


def _slow_ops() -> Ops:
    """VIEW3D_SLOW's ops: its Uniform Color ('u'), red, into its Pixel Processors ('p0', 'p1'...) in a chain, into its
    two outputs, base colour and roughness, as CHECKER_OPS has them."""
    ops: Ops = [
        {
            'op': 'add',
            'definition': 'uniform',
            'ref': 'u',
            'position': [-900, 0],
            'params': {'outputcolor': [*SLOW_RED]},
        }
    ]
    before = 'u'
    for i in range(SLOW_PROCESSORS):
        ref = 'p%d' % i
        ops += [
            {'op': 'add', 'definition': 'pixelprocessor', 'ref': ref, 'position': [-750 + 150 * i, 0]},
            {'op': 'connect', 'from': before, 'to': ref, 'input': 'input'},
        ]
        before = ref
    for usage, y in (('baseColor', 0), ('roughness', 150)):
        identifier = usage.lower()
        ops += [
            {
                'op': 'add',
                'definition': 'output',
                'ref': identifier,
                'usage': usage,
                'identifier': identifier,
                'position': [0, y],
            },
            {'op': 'connect', 'from': before, 'to': identifier, 'input': 'inputNodeOutput'},
        ]
    return ops


SLOW_OPS = _slow_ops()
