"""What fx_maps' checks read: the self-test graph, 16 px, holding an FX-Map node (`fx`), its graph the one Quadrant a
new FX-Map has, which the undo check edits inside. The opening check opens the graph itself. And DRAWS_GRAPH, 64 px
and empty, in which the checks of draws.py build."""

from test_all_tools.common import TEST_GRAPH, Ctx, prepared_call, refs

DRAWS_GRAPH = 'mcp_selftest_fx_draws'


async def prepare(ctx: Ctx) -> None:
    c = ctx.c
    await prepared_call(c, 'create_graph', {'name': TEST_GRAPH, 'size_log2': 4})
    ctx.G = {'graph': TEST_GRAPH}
    added = refs(
        await prepared_call(c, 'apply_edits', {'ops': [{'op': 'add', 'definition': 'fxmaps', 'ref': 'fx'}], **ctx.G})
    )
    ctx.fx = added['fx']
    await prepared_call(c, 'create_graph', {'name': DRAWS_GRAPH, 'size_log2': 6})
