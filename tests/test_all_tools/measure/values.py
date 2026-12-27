"""node_stats' digits, and an output that gives one value instead of an image, as a Value Processor's: node_stats gives
it, and the tools that read an image refuse it (ROADMAP item 146)."""

import os
from textwrap import dedent

from PIL import Image

from project_constants import Json
from test_all_tools.common import ROLLED_BACK, Ctx, Ops, ToolArgs, check, described, refs, refused, text
from test_all_tools.measure.parsing import read_and_edit_undone

# A Value Processor's function of each type it can give, and its value as node_stats prints it
VALUES = {
    'bool': ('$size.x > 1.0', 'true'),
    'int': ('int(2) - int(7)', '-5'),
    'int2': ('int2(1, 0)', '1, 0'),
    'int3': ('int3(1, 2, 2147483520)', '1, 2, 2147483520'),  # the largest int a 32-bit float holds exactly
    'int4': ('int4(1, 2, 3, 4)', '1, 2, 3, 4'),
    'float': ('1.0 / 3.0', '0.33333334'),
    'float2': ('float2(0.5, 0.49999997)', '0.5, 0.49999997'),
    'float3': ('float3(0.1, 0.0000001, 16777216.0)', '0.1, 1e-07, 16777216.0'),
    'float4': ('float4(0.1, 0.2, 0.0, 1.0)', '0.1, 0.2, 0.0, 1.0'),
}


def _refusal(node: str, kind: str) -> str:
    """How a tool that reads an image refuses `node`, a Value Processor giving a `kind`."""
    return (
        '%s valueprocessor.unique_filter_output gives one value (%s), not an image, so it has no pixels. node_stats '
        'gives the value, without region, points and against' % (node, kind)
    )


async def check_node_stats_prints_every_digit(ctx: Ctx) -> None:
    """A Pixel Processor's 32-bit float image, its left half 0.5 and its right half the float just below: node_stats
    prints the two apart, at points and as min and max, where both printed 0.5000 (ROADMAP item 146). Against an image
    of 0.5, the difference isn't printed as zero (REVIEW.md SRV-467)."""
    c, G = ctx.c, ctx.G
    precise: dict[str, Json] = {'colorswitch': False, '$format': 'hdr_high_precision'}
    images = {'halves': '0.5 if $pos.x < 0.5 else 0.49999997', 'flat': '0.5'}
    ops: Ops = [{'op': 'add', 'definition': 'pixelprocessor', 'ref': ref, 'params': precise} for ref in images]
    added = await c('apply_edits', {'ops': ops, **G})
    if refused(added):
        return
    nodes = refs(text(added))
    pp = nodes['halves']
    try:
        for ref, expression in images.items():
            if refused(await c('set_function', {'node_id': nodes[ref], 'expression': expression, **G})):
                return
        args: ToolArgs = {'node_id': pp, 'points': [[0, 0], [511, 0]], 'against': nodes['flat'], **G}
        t = text(await c('node_stats', args))
        lines = t.splitlines()
        check(
            'node_stats',
            'two floats one last bit apart print differently, at points and as min and max',
            [lines[1], *lines[-2:]]
            == [
                'L: min 0.49999997  max 0.5  mean 0.5000  std 0.0000',
                'pixel (0,0): L=0.5',
                'pixel (511,0): L=0.49999997',
            ],
            t,
        )
        line = 'L diff: max 0.0000000298023 at (256,0)  mean 0.0000000149012  over 0.002: 0 px (0.00%)'
        check('node_stats', 'against an image one last bit apart: no difference reads as zero', line in lines, t)
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': node} for node in nodes.values()], **G})


async def check_node_stats_gives_a_value(ctx: Ctx) -> None:
    """node_stats on a Value Processor feeding nothing, of each type its function can give, prints the type and the
    value, every digit of it. So it does for one with no function, for a library graph's value, and for an output node a
    value feeds. The reads leave the graph as it was, and undo_edits right after one takes back the edit made before
    it, a function given to the Value Processor, whose value is then the one before."""
    c, G = ctx.c, ctx.G

    async def gives(
        node: str, kind: str, value: str, what: str, name: str = 'valueprocessor.unique_filter_output'
    ) -> None:
        t = text(await c('node_stats', {'node_id': node, **G}))
        article = 'an' if kind.startswith('int') else 'a'
        want = '%s %s: one value, %s %s\nvalue: %s' % (node, name, article, kind, value)
        check('node_stats', what, t == want, t)

    ops: Ops = [{'op': 'add', 'definition': 'valueprocessor', 'ref': kind} for kind in [*VALUES, 'empty']]
    library: dict[str, Json] = {'definition': 'constant_values/float/constant_float', 'params': {'float_value': 0.1}}
    ops.append({'op': 'add', 'ref': 'library', **library})
    added = await c('apply_edits', {'ops': ops, **G})
    if refused(added):
        return
    nodes = refs(text(added))
    try:
        for kind, (expression, _) in VALUES.items():
            if refused(await c('set_function', {'node_id': nodes[kind], 'expression': expression, **G})):
                return
        before = await described(ctx)
        for kind, (_, value) in VALUES.items():
            await gives(nodes[kind], kind, value, "a Value Processor's %s, feeding nothing" % kind)
        await gives(nodes['empty'], 'float', '0.0', 'a Value Processor with no function gives 0')
        await gives(nodes['library'], 'float', '0.1', "a library graph's value", 'instance:constant_float.output')
        check('node_stats', 'reading a value leaves the graph as it was', await described(ctx) == before, before[:200])
        if refused(await c('set_function', {'node_id': nodes['float'], 'expression': '0.25', **G})):
            return
        await gives(nodes['float'], 'float', '0.25', 'the value follows the function')
        undone = text(await c('undo_edits', {}))
        check(
            'undo_edits',
            "right after a value's read, takes back the edit before it, counting the read as none",
            read_and_edit_undone(undone, 'Claude: set function of %s.function' % nodes['float']),
            undone,
        )
        after = await described(ctx)
        check(
            'undo_edits', "right after a value's read, brings back no node of the read", after == before, after[-900:]
        )
        await gives(nodes['float'], 'float', '0.33333334', 'the value is the function before again')
        output: Ops = [
            {'op': 'add', 'definition': 'output', 'ref': 'out', 'identifier': 'mcp_value'},
            {'op': 'connect', 'from': nodes['float'], 'to': 'out', 'input': 'inputNodeOutput'},
        ]
        added = await c('apply_edits', {'ops': output, **G})
        if refused(added):
            return
        nodes |= refs(text(added))
        await gives(nodes['out'], 'float', '0.33333334', 'an output node a value feeds', 'output.mcp_value')
        await gives(nodes['float'], 'float', '0.33333334', 'a Value Processor feeding an output node')
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': node} for node in nodes.values()], **G})


async def check_what_reads_an_image_refuses_a_value(ctx: Ctx) -> None:
    """Each tool that reads a node's image refuses a Value Processor, saying what it gives and which tool reads that,
    where each failed on an AttributeError: node_stats asked for pixels among them, by region, points or against.
    export_outputs exports the images, and names the output node that holds a value."""
    c, G = ctx.c, ctx.G
    ops: Ops = [
        {'op': 'add', 'definition': 'valueprocessor', 'ref': 'vp'},
        {'op': 'add', 'definition': 'uniform', 'ref': 'image'},
        {'op': 'add', 'definition': 'output', 'ref': 'value_out', 'identifier': 'mcp_value'},
        {'op': 'add', 'definition': 'output', 'ref': 'image_out', 'identifier': 'mcp_image'},
        {'op': 'connect', 'from': 'vp', 'to': 'value_out', 'input': 'inputNodeOutput'},
        {'op': 'connect', 'from': 'image', 'to': 'image_out', 'input': 'inputNodeOutput'},
    ]
    added = await c('apply_edits', {'ops': ops, **G})
    if refused(added):
        return
    nodes = refs(text(added))
    vp, image = nodes['vp'], nodes['image']
    try:
        if refused(await c('set_function', {'node_id': vp, 'expression': 'int2(3, 4)', **G})):
            return
        white = os.path.join(ctx.scratch, 'white.png')
        Image.new('RGB', (8, 8), 'white').save(white)
        on: ToolArgs = {'node_id': vp, **G}
        seed: list[dict[str, str | int]] = [{'node_id': image, 'param': '$randomseed', 'min': 0, 'max': 9}]
        calls: list[tuple[str, str, ToolArgs]] = [
            ('node_stats', 'region', {**on, 'region': [0, 0, 8, 8]}),
            ('node_stats', 'points', {**on, 'points': [[0, 0]]}),
            ('node_stats', 'against an image', {**on, 'against': image}),
            ('node_stats', 'an image against it', {'node_id': image, 'against': vp, **G}),
            ('preview_node', 'it', on),
            ('check_tiling', 'it', on),
            ('compare_to_reference', 'it', {**on, 'reference_path': white}),
            (
                'sweep_param',
                'it as the view',
                {'node_id': image, 'param': '$randomseed', 'values': [1], 'view_node': vp, **G},
            ),
            ('fit_to_reference', 'it as the view', {'parameters': seed, 'reference_path': white, 'view_node': vp, **G}),
        ]
        for tool, what, args in calls:
            r = await c(tool, args)
            # before anything is set: sweep_param set its parameter, then put it back (REVIEW.md HLP-457)
            unset = 'restored' not in text(r) and ROLLED_BACK not in text(r)
            named = r.is_error and _refusal(vp, 'int2') in text(r)
            check(tool, 'refuses a value, changing nothing: %s' % what, named and unset, text(r))
        folder = os.path.join(ctx.scratch, 'a_value_and_an_image')
        t = text(await c('export_outputs', {'output_dir': folder, 'outputs': ['mcp_value', 'mcp_image'], **G}))
        said = t.strip().endswith('one value, not an image, not exported (node_stats gives it): mcp_value')
        exported = os.listdir(folder) == ['mcp_image.png']
        check('export_outputs', 'exports the image, and names the output holding a value', said and exported, t)
        r = await c('export_outputs', {'output_dir': folder, 'outputs': ['mcp_value'], **G})
        named = 'no outputs exported' in text(r) and 'one value, not an image: mcp_value' in text(r)
        check('export_outputs', 'only outputs holding a value: refused, naming them', r.is_error and named, text(r))
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': node} for node in nodes.values()], **G})


# A Value Processor's value, read from the output's property before an output node reads it and after
READ_RAW = dedent("""\
    from sd.api.sdproperty import SDPropertyCategory
    g = find_graph(%r)
    node = _node(g, %r)
    def held():
        g.compute()
        value = node.getPropertyValueFromId('unique_filter_output', SDPropertyCategory.Output)
        return None if value is None else '%%s %%r' %% (type(value).__name__, value.get())
    before = {n.getIdentifier() for n in _nodes(g)}
    alone = held()
    node.newPropertyConnectionFromId('unique_filter_output', _new_node(g, 'sbs::compositing::output'), 'inputNodeOutput')
    fed = held()
    _delete_new_nodes(g, before)
    print('HELD alone %%s | feeding an output node %%s' %% (alone, fed))""")
SPECIAL = {
    'an int past 2^24 comes out rounded to a 32-bit float': ('int(16777217)', 'an int\nvalue: 16777216'),
    'each int past 2^24 of a vector does too': ('int3(16777217, 5, 16777219)', 'an int3\nvalue: 16777216, 5, 16777220'),
    'inside the function it is exact': ('int(16777217) - int(16777216)', 'an int\nvalue: 1'),
    # these four with a number added, as a value that nothing computed reads 0 too
    'one over 0, of $size alone, is 0': ('1.0 / ($size.x - $size.x) + 0.25', 'a float\nvalue: 0.25'),
    'the root of a number below 0 is 0': ('sqrt(0.0 - $size.x) + 0.5', 'a float\nvalue: 0.5'),
    'a pow of $size alone, past the largest float, can be 0': ('pow(10.0, $size.x) + 0.75', 'a float\nvalue: 0.75'),
    'an exp of $size alone, past it, can be 0': ('exp($size.x) + 0.125', 'a float\nvalue: 0.125'),
    'a sum past it is an infinity': ('3e38 + 3e38', 'a float\nvalue: inf'),
    'a product past it is an infinity': ('3e38 * $size.x', 'a float\nvalue: inf'),
    'a division past it is an infinity': ('$size.x / 1e-37', 'a float\nvalue: inf'),
}


async def check_what_a_value_processors_output_holds(ctx: Ctx) -> None:
    """ "designer facts": a Value Processor's output holds nothing until an output node reads it, also after a compute,
    then its value. node_stats reads from SPECIAL's functions what each names. Another Value Processor reading the int
    past 2^24 through `#k` gets it rounded too."""
    c, G = ctx.c, ctx.G
    ops: Ops = [
        {'op': 'add', 'definition': 'valueprocessor', 'ref': 'vp'},
        {'op': 'add', 'definition': 'valueprocessor', 'ref': 'reader'},
    ]
    added = await c('apply_edits', {'ops': ops, **G})
    if refused(added):
        return
    nodes = refs(text(added))
    vp, reader = nodes['vp'], nodes['reader']
    try:
        for name, (expression, want) in SPECIAL.items():
            if refused(await c('set_function', {'node_id': vp, 'expression': expression, **G})):
                return
            t = text(await c('node_stats', {'node_id': vp, **G}))
            check('designer facts', "a Value Processor's value: %s" % name, t.endswith(': one value, ' + want), t)
        if refused(await c('set_function', {'node_id': vp, 'expression': 'int(16777217)', **G})):
            return
        code = ctx.helper_source + READ_RAW % (G['graph'], vp)
        t = text(await c('execute_designer_code', {'code': code}))
        want = 'HELD alone None | feeding an output node SDValueInt 16777216'
        check('designer facts', "a Value Processor's output holds nothing until an output node reads it", want in t, t)
        connected: Ops = [{'op': 'connect', 'from': vp, 'to': reader, 'input': '#k'}]
        if refused(await c('apply_edits', {'ops': connected, **G})):
            return
        if refused(await c('set_function', {'node_id': reader, 'expression': '#k - int(16777210)', **G})):
            return
        t = text(await c('node_stats', {'node_id': reader, **G}))
        check('designer facts', 'a node reading that int gets it rounded too', t.endswith('\nvalue: 6'), t)
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': node} for node in nodes.values()], **G})
