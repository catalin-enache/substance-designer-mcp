"""What node_copies' checks read: the self-test graph, 16 px, holding a Value Processor that gives a float, 0.75. Each
check adds the nodes it copies."""

from test_all_tools.common import TEST_GRAPH, Ctx, prepared_call, refs


async def prepare(ctx: Ctx) -> None:
    c = ctx.c
    await prepared_call(c, 'create_graph', {'name': TEST_GRAPH, 'size_log2': 4})
    ctx.G = {'graph': TEST_GRAPH}
    ops = [{'op': 'add', 'definition': 'valueprocessor', 'ref': 'vp'}]
    ctx.vp = refs(await prepared_call(c, 'apply_edits', {'ops': ops, **ctx.G}))['vp']
    await prepared_call(c, 'set_function', {'node_id': ctx.vp, 'expression': '0.25 + 0.5', **ctx.G})
