"""check_a_name_the_result_doesnt_use: set_function and set_fx_map given a function that binds names its result doesn't
use (ROADMAP item 155), as one built bit by bit does. The function is built without them, and the result names each."""

import json
from textwrap import dedent

from project_constants import Json
from test_all_tools.common import Ctx, Ops, ToolArgs, check, near, pixel_values, refs, refused, text
from test_all_tools.functions.cases import COLUMNS, GREY, SIZE, columns
from test_all_tools.functions.kept_texts import AS_LIST
from test_all_tools.functions.results import PER_PIXEL, at, built, expression_shown

LEAN = dedent("""\
    total = 0.0
    for i in range(4):
        total = total + $pos.x / 4
    total""")
# LEAN with names nothing reads, ones only those read, a list, one in the loop, and a loop giving nothing else
SPARE = dedent("""\
    # the marks come later
    half = 0.5
    marks = [$pos.y, 0.2]
    mark = marks[1] + half  # not added yet

    total = 0.0
    for i in range(4):
        left = total * half
        total = total + $pos.x / 4
    other = 0.0
    for k in range(3):
        other = other + $pos.y
    total""")
SPARE_NAMES = (
    '`half` (line 2, column 1), `marks` (line 3, column 1), `mark` (line 4, column 1), `left` (line 8, column 5), '
    '`other` (line 10, column 1) or `for k in range(3):` (line 11, column 1)'
)
OPACITY = dedent("""\
    # darker to the right
    far = $depth * 2
    float4(0, 0, 0, 0.9 - 0.2 * $number)
    """)
WARNING = "Warning: %s's result doesn't use %s, left out of the nodes but kept in the text."


async def check_a_name_the_result_doesnt_use(ctx: Ctx) -> None:
    """A Pixel Processor's function, SPARE, and an FX-Map's, OPACITY, each binding names its result doesn't use:
    - each is built, and one line of the result names them, each where it is bound;
    - SPARE has as many nodes as LEAN, the same function without them, and computes what LEAN does;
    - describe_graph shows each text whole. SPARE given back is built the same, with the same line, and the FX-Map's
      list given back builds nothing, with no such line."""
    c, graph = ctx.c, {'graph': 'mcp_selftest_unused'}
    if refused(await c('create_graph', {'name': graph['graph'], 'size_log2': 4})):
        return
    ops: Ops = [
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': 'pp', 'params': GREY},
        {'op': 'add', 'definition': 'fxmaps', 'ref': 'fx', 'params': GREY},
    ]
    added = await c('apply_edits', {'ops': ops, **graph})
    if refused(added):
        return
    nodes = refs(text(added))
    pp = nodes['pp']
    function: ToolArgs = {'node_id': pp, **graph}
    fx_map: ToolArgs = {'node_id': nodes['fx'], **graph}

    async def computes(where: ToolArgs, want: list[float], tool: str) -> None:
        """Checks the first pixel of each quarter of the top row against `want`, as a check of `tool`."""
        points: list[Json] = [[x, 0] for x in range(0, SIZE, SIZE // COLUMNS)]
        t = text(await c('node_stats', {'points': points, **where}))
        got = pixel_values(t)
        check(
            tool,
            'computes what the function without them does',
            all(near(got.get((4 * k, 0)), [v], 1e-4) for k, v in enumerate(want)),
            t,
        )

    warning = WARNING % ('%s.%s' % (pp, PER_PIXEL), SPARE_NAMES)
    lines = text(await c('set_function', {'expression': SPARE, **function})).splitlines()
    check('set_function', "names what the result doesn't use", lines[-1] == warning, str(lines))
    check('set_function', 'builds no node for them', lines[0] == built(pp, LEAN), str(lines))
    await computes(function, [at(4 * k, 0, SIZE)[0] for k in range(COLUMNS)], 'set_function')
    t = text(await c('describe_graph', {'parameter': 'perpixel', **function}))
    shown = expression_shown(t) or ''
    whole = shown == SPARE and 'no longer' not in t and 'Setting the expression' not in t
    check('describe_graph', "shows the names the result doesn't use", whole, t)
    lines = text(await c('set_function', {'expression': shown, **function})).splitlines()
    same = [lines[0], lines[-1]] == [built(pp, LEAN, before=LEAN), warning]
    check('set_function', 'given that text back, builds the same and names the same', same, str(lines))
    result = await c('set_fx_map', {'fx_map': columns(OPACITY), **fx_map})
    warnings = [line for line in text(result).splitlines() if line.startswith('Warning: ')]
    expected = [WARNING % ('column.opacity', '`far` (line 2, column 1)')]
    ok = not result.is_error and warnings == expected
    check('set_fx_map', "names what a function's result doesn't use, and the function", ok, text(result))
    await computes(fx_map, [0.9 - 0.2 * k for k in range(COLUMNS)], 'set_fx_map')
    t = text(await c('describe_graph', fx_map))
    whole = json.dumps(OPACITY) in t and 'no longer' not in t
    check('describe_graph', "an FX-Map's function shows the name its result doesn't use", whole, t)
    if not whole:
        return
    now: Json = json.loads(t.partition(AS_LIST)[2])
    given_back = text(await c('set_fx_map', {'fx_map': now, **fx_map}))
    kept = 'built 0 functions (' in given_back and 'Warning' not in given_back
    check('set_fx_map', 'the list given back keeps that function', kept, given_back)
