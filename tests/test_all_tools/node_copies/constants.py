"""What the checks of the constants of apply_edits' copy op (mcp_server/designer_helpers/copied_constants.py) read: the
graph inputs, a node for each kind of function reading them, the constants put in the copies and the lines that declare
those, and what an op refused says. What no tool makes: designer_scripts/constants_by_hand.py."""

import re
from textwrap import dedent
from typing import cast

from project_constants import Json
from test_all_tools.common import (
    TEST_GRAPH,
    Ctx,
    Ops,
    ToolArgs,
    described,
    designer_script,
    refs,
    refused,
    text,
)
from test_all_tools.node_copies.readings import described_function

# graph inputs: the type of each, its default, and the constant put in its place
INPUTS: dict[str, tuple[str, Json, Json]] = {
    'mcp_k': ('float', 0.25, 0.7),
    'mcp_tint': ('ColorRGBA', [0.2, 0.9, 0.1, 1], [1, 0.5, 0.3, 1]),
    'mcp_count': ('int', 1, 3),
    'mcp_on': ('bool', False, True),
    'mcp_at': ('float2', [0.9, 0.1], [0.1, 0.45]),
}
# those that an expose op makes, on the parameter of a node each
EXPOSED: dict[str, tuple[str, str, Json, Json]] = {
    'mcp_colour': ('uniform', 'outputcolor', [0.2, 0.9, 0.1, 1], [1, 0.5, 0.3, 1]),
    'mcp_words': ('text', 'text', 'no', "it's # on"),
}
CONSTANTS: dict[str, Json] = {
    **{name: constant for name, (_, _, constant) in INPUTS.items()},
    **{name: constant for name, (_, _, _, constant) in EXPOSED.items()},
    '#x': 0.3,  # the input value, fed 0.75
}
# a text with what the constants leave alone: a name in a comment, a longer name, the variables of a loop
SOURCE = dedent("""\
    # mcp_k sets how much, and #x moves it
    mcp_k2 = mcp_k / 2  # half of mcp_k
    points = [float2(0.1, 0.2), mcp_at]
    total = 0.0
    for i in range(len(points)):
        total = total + points[i].x * mcp_k2
    edge = mcp_tint if mcp_on else float4(0, 0, 1, 1)
    float4(edge.rgb * (total + #x * mcp_k) * $pos.x, float(mcp_count) / 4)""")
DECLARED = {
    'mcp_k': 'float(0.7)',
    'mcp_tint': 'float4(1, 0.5, 0.3, 1)',
    'mcp_count': 'int(3)',
    'mcp_on': 'true',
    'mcp_at': 'float2(0.1, 0.45)',
    'mcp_colour': 'float4(1, 0.5, 0.3, 1)',
    'mcp_words': '"it\'s # on"',
    '#x': 'float(0.3)',
}
OPACITY = dedent("""\
    # mcp_k of the tint
    float4(mcp_tint.rgb * mcp_k, 1)""")
FX_NODES: Json = {
    'many': {'type': 'iterate', 'repeated': 'mark', 'functions': {'numberadded': 'mcp_count'}},
    'mark': {
        'type': 'quadrant',
        'patterntype': 'square',
        'functions': {
            'opacity': OPACITY,
            'patternsize': 'float2(0.3, 0.1 + #x)',
            'frameoffset': 'float2($number * 0.2 - 0.2, 0)',
        },
    },
}
TEXTS = {'pixels': 'perpixel', 'value': 'function', 'parameter': 'opacitymult'}  # the parameters set_function is given
# by the node copied: how many reads of each name its functions hold, in the order the constants are given
READS = {
    'pixels': {'mcp_k': 2, 'mcp_tint': 1, 'mcp_count': 1, 'mcp_on': 1, 'mcp_at': 1, '#x': 1},
    'value': {'mcp_k': 1, '#x': 1},
    'parameter': {'mcp_k': 1},
    'fx': {'mcp_k': 1, 'mcp_tint': 1, 'mcp_count': 1, '#x': 1},
    'mcp_colour': {'mcp_colour': 1},
    'mcp_words': {'mcp_words': 1},
}


def declared(*names: str) -> str:
    """The lines a copy's text starts with, for the constants `names`."""
    return ''.join('%s: const = %s\n' % (name, DECLARED[name]) for name in names)


async def inputs_added(ctx: Ctx) -> bool:
    """INPUTS in the graph, added by the first check that needs them."""
    if 'mcp_k' in text(await ctx.c('list_graph_inputs', dict(ctx.G))):
        return True
    ops: Ops = [
        {'op': 'add_input', 'input_id': name, 'type': kind, 'default': default}
        for name, (kind, default, _) in INPUTS.items()
    ]
    return not refused(await ctx.c('apply_edits', {'ops': ops, **ctx.G}))


async def differences(ctx: Ctx, pairs: dict[str, tuple[str, str]]) -> dict[str, float]:
    """The largest difference of the images of each pair of nodes, over their pixels and channels, by the pair's name;
    -1 for those that weren't compared."""
    c = ctx.c
    t = text(await designer_script(c, 'node_copies/differences', graph=TEST_GRAPH, pairs=cast(Json, pairs)))
    found = dict(re.findall(r'^(\w+): ([\d.-]+)$', t, re.M))
    return {name: float(found.get(name, -1)) for name in pairs}


async def nodes_reading_inputs(ctx: Ctx) -> dict[str, str]:
    """A node for each kind of function there is, by READS' names, with what they need; {} when a call failed. `view`
    shows what the Value Processor `value` gives."""
    c, G = ctx.c, ctx.G
    ops: Ops = [
        {'op': 'add', 'definition': 'uniform', 'ref': 'white', 'params': {'outputcolor': [1, 1, 1, 1]}},
        {'op': 'add', 'definition': 'uniform', 'ref': 'black', 'params': {'outputcolor': [0, 0, 0, 1]}},
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': 'pixels', 'params': {'colorswitch': True}},
        {'op': 'add', 'definition': 'valueprocessor', 'ref': 'value'},
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': 'view', 'params': {'colorswitch': False}},
        {'op': 'add', 'definition': 'blend', 'ref': 'parameter'},
        {'op': 'add', 'definition': 'fxmaps', 'ref': 'fx', 'params': {'colorswitch': True}},
        {'op': 'connect', 'from': 'white', 'to': 'parameter', 'input': 'source'},
        {'op': 'connect', 'from': 'black', 'to': 'parameter', 'input': 'destination'},
    ]
    ops += [{'op': 'connect', 'from': ctx.vp, 'to': i, 'input': '#x'} for i in ('pixels', 'value', 'fx')]
    for name, (definition, parameter, default, _) in EXPOSED.items():
        ops += [
            {'op': 'add', 'definition': definition, 'ref': name},
            {'op': 'expose', 'node': name, 'param': parameter, 'input_id': name, 'default': default},
        ]
    if refused(added := await c('apply_edits', {'ops': ops, **G})):
        return {}
    ids = refs(text(added))
    calls: list[tuple[str, ToolArgs]] = [
        ('set_function', {'node_id': ids['pixels'], 'expression': SOURCE}),
        ('set_function', {'node_id': ids['value'], 'expression': 'mcp_k * 0.5 + #x'}),
        ('set_function', {'node_id': ids['parameter'], 'parameter': 'opacitymult', 'expression': 'mcp_k'}),
        ('set_fx_map', {'node_id': ids['fx'], 'fx_map': {'root': 'many', 'nodes': FX_NODES}}),
        ('apply_edits', {'ops': [{'op': 'connect', 'from': ids['value'], 'to': ids['view'], 'input': '#v'}]}),
        ('set_function', {'node_id': ids['view'], 'expression': '#v'}),
    ]
    for tool, args in calls:
        if refused(await c(tool, {**args, **G})):
            return {}
    return ids


async def functions_of(ctx: Ctx, ids: dict[str, str]) -> dict[str, str]:
    """describe_graph of the functions that a text was given for, by the node's name in READS."""
    read = {name: await described_function(ctx, ids[name], parameter) for name, parameter in TEXTS.items()}
    return {**read, 'fx': text(await ctx.c('describe_graph', {'node_id': ids['fx'], **ctx.G}))}


async def refusal(ctx: Ctx, ops: Ops, *whys: str) -> tuple[bool, str]:
    """Whether apply_edits refuses `ops` for `whys`, each in what it says, and leaves the graph as it was (REVIEW.md
    TST-1473); and what it says."""
    before = await described(ctx)
    r = await ctx.c('apply_edits', {'ops': ops, **ctx.G})
    t = text(r)
    return r.is_error and all(why in t for why in whys) and await described(ctx) == before, t
