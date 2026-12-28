"""Two functions that run together, each holding a loop, with one name in two types (REVIEW.md SRV-408): Designer shares
a loop's variables between the parameters of a node, between a node of an FX-Map and those below it, and with the function
graphs a function calls. With the names they were given first, the ones without a hash of their text and type, such maps
were wrong, and sbscooker refused two of them."""

from textwrap import dedent

from test_all_tools.common import Ctx, Ops, ToolArgs, refs, refused, text
from test_all_tools.functions.cases import GREY, Case, columns, shown_by_outputs

# an FX-Map's columns, `total` a float4 in the opacity and a float2 in the frameoffset
OPACITY = dedent("""\
    total = float4(0, 0, 0, 0)
    for i in range(5):
        total = total + float4(0, 0, 0, $number) * float(i)
    total / 40""")
FRAMEOFFSET = dedent("""\
    total = float2(0, 0)
    for i in range(1):
        total = total + float2(($number + 0.5) / 4 - 0.5, 0)
    total""")
# `total` an int in the iterate's numberadded, and a float in the opacity of the quadrant below it
NUMBERADDED = dedent("""\
    total = 0
    for i in range(4):
        total = total + 1
    total""")
BELOW = dedent("""\
    total = 0.0
    for i in range(4):
        total = total + $number
    float4(0, 0, 0, total / 16)""")
# a transformation's: the identity, and 4 and 2 pixels of 16
MATRIX = dedent("""\
    total = float4(0, 0, 0, 0)
    for i in range(4):
        total = total + float4(0.25, 0, 0, 0.25)
    total""")
OFFSET = dedent("""\
    total = float2(0, 0)
    for i in range(2):
        total = total + float2(0.125, 0.0625)
    total""")
# one text of two function graphs, `x` a float in one and a float2 in the other
FOUR_TIMES = dedent("""\
    total = x
    for i in range(3):
        total = total + x
    total""")
RAMP = '$pos.x * 0.5 + $pos.y * 0.25'
IN_ONE_NODE = Case(
    'quadrant', "an FX-Map quadrant's opacity and frameoffset, one name in two types", '', lambda x, y: int(x * 4) / 4
)
ONE_BELOW = Case(
    'below', "an iterate's numberadded and a quadrant's opacity below it, the same", '', lambda x, y: int(x * 4) / 4
)
ONE_NODE = Case(
    'node',
    "a transformation's matrix and offset, the same",
    '',
    lambda x, y: (x + 0.25) % 1 * 0.5 + (y + 0.125) % 1 * 0.25,
)
CALLED = Case(
    'called',
    'two function graphs of one text, an input in two types, called by one function',
    'four_floats($pos.x) / 8 + four_float2s($pos).y / 8',
    lambda x, y: (x + y) / 2,
)


ALIKE_GRAPH = 'mcp_selftest_alike'
ALIKE = [  # each with the tool that builds it
    ('set_fx_map', IN_ONE_NODE),
    ('set_fx_map', ONE_BELOW),
    ('set_function', ONE_NODE),
    ('set_function', CALLED),
]


async def build_functions_alike(ctx: Ctx) -> bool:
    """Builds ALIKE in ALIKE_GRAPH, a graph of its own, each shown by an output. Whether no call was refused."""
    c, graph = ctx.c, {'graph': ALIKE_GRAPH}
    if refused(await c('create_graph', {'name': ALIKE_GRAPH, 'size_log2': 4})):
        return False
    ops: Ops = [
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': 'ramp', 'params': GREY},
        {'op': 'add', 'definition': 'fxmaps', 'ref': IN_ONE_NODE.name, 'params': GREY},
        {'op': 'add', 'definition': 'fxmaps', 'ref': ONE_BELOW.name, 'params': GREY},
        {'op': 'add', 'definition': 'transformation', 'ref': ONE_NODE.name},
        {'op': 'connect', 'from': 'ramp', 'to': ONE_NODE.name, 'input': 'input1'},
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': CALLED.name, 'params': GREY},
        *shown_by_outputs([case for _, case in ALIKE]),
    ]
    added = await c('apply_edits', {'ops': ops, **graph})
    if refused(added):
        return False
    nodes = refs(text(added))
    functions: list[ToolArgs] = [
        {'expression': RAMP, 'node_id': nodes['ramp']},
        {'expression': MATRIX, 'node_id': nodes[ONE_NODE.name], 'parameter': 'matrix22'},
        {'expression': OFFSET, 'node_id': nodes[ONE_NODE.name], 'parameter': 'offset'},
        {'expression': FOUR_TIMES, 'function': 'four_floats', 'inputs': {'x': 'float'}},
        {'expression': FOUR_TIMES, 'function': 'four_float2s', 'inputs': {'x': 'float2'}},
        {'expression': CALLED.source, 'node_id': nodes[CALLED.name]},
    ]
    for function in functions:
        if refused(await c('set_function', {**function, **graph})):
            return False
    fx_maps = {
        IN_ONE_NODE.name: columns(OPACITY, FRAMEOFFSET),
        ONE_BELOW.name: columns(BELOW, numberadded=NUMBERADDED),
    }
    for name, fx_map in fx_maps.items():
        if refused(await c('set_fx_map', {'node_id': nodes[name], 'fx_map': fx_map, **graph})):
            return False
    return True
