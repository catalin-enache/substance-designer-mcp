"""check_pieces_of_a_functions_text_are_changed: `changes` given to set_function, for a Pixel Processor's function and a
function graph, and in set_fx_map's list. Each function has several lines, and a change replaces a line of it,
or a piece of one."""

import os
import re
from textwrap import dedent

from mcp.types import CallToolResult

from project_constants import Json
from test_all_tools.common import Ctx, Ops, ToolArgs, check, designer_script, near, refs, refused, text
from test_all_tools.functions.cases import (
    COLUMNS,
    GREY,
    Case,
    columns,
    maps_are_pythons,
    shown_by_outputs,
    wrong_maps,
)
from test_all_tools.functions.deleted_functions import delete_function
from test_all_tools.functions.kept_texts import column_of, functions_of, node_list, with_opacity
from test_all_tools.functions.results import PER_PIXEL, expression_shown, forget_the_text, pixel_at

GRAPH = 'mcp_selftest_changes'
SHADE = dedent("""\
    # what a caller gives, darker
    share = 0.5
    x * k * share""")
ACROSS = dedent("""\
    # the marks' weights: "light" < 'dark'
    weights = [0.1, 0.25, 0.4]
    total = 0.0

    for i in range(len(weights)):
        total = total + weights[i] * $pos.x  # each across the tile
    total""")
CALLING = dedent("""\
    # both function graphs' caller
    total = 0.0
    for i in range(2):
        total = total + shade($pos.y, 0.5)
    total""")
OPACITY = dedent("""\
    # darker to the right
    step = 0.1
    total = 0.9
    for i in range(2):
        total = total - step * shade($number, 1)
    float4(0, 0, 0, total)
    """)


def cases(across: float, share: float, step: float, lift: float = 0.0) -> list[Case]:
    """What each function gives with its constants so, the ones the changes set: the sum of ACROSS' weights, SHADE's
    share, and what a third input, added to it, holds; and OPACITY's step."""
    return [
        Case('across', "a Pixel Processor's function", ACROSS, lambda x, y: across * x),
        Case('calling', 'one calling a function graph', CALLING, lambda x, y: 2 * (y * 0.5 * share + lift)),
        Case(
            'fx_map',
            'a function inside an FX-Map',
            OPACITY,
            lambda x, y: 0.9 - 2 * step * (int(x * COLUMNS) * share + lift),
        ),
    ]


BUILT = cases(0.75, 0.5, 0.1)
CHANGED = cases(0.65, 0.25, 0.15)
LIFTED = cases(0.65, 0.25, 0.15, lift=0.01)
# the changes: ACROSS' in two, the second of what the first one left
IN_ACROSS: list[Json] = [{'old': '0.25', 'new': '0.2'}, {'old': '0.2, 0.4', 'new': '0.15, 0.4'}]
IN_SHADE: list[Json] = [{'old': 'share = 0.5', 'new': 'share = 0.25'}]
IN_OPACITY: list[Json] = [{'old': 'step = 0.1', 'new': 'step = 0.15'}]
ACROSS_CHANGED = ACROSS.replace('0.25', '0.15')
SHADE_CHANGED = SHADE.replace('0.5', '0.25')
OPACITY_CHANGED = OPACITY.replace('0.1', '0.15')
HEADER = '%s: the lines of its text changed:\n@@ -2 +2 @@\n-%s\n+%s'
BY_HAND = 'its nodes are no longer those its text gives. Building it from that text would lose any change made to them'
UNTOLD = "its text no longer gave its nodes, so whether they were changed by hand since couldn't be told"


async def check_pieces_of_a_functions_text_are_changed(ctx: Ctx) -> None:
    """Three functions built, then each changed by `changes`: a Pixel Processor's, a function graph's that a loop in
    another Pixel Processor and one in an FX-Map call, and the FX-Map's.
    - Each result gives the lines changed. describe_graph shows each text changed, the rest of it as it was, and every
      pixel is what Python computes, the callers' too.
    - undo_edits takes the three back, one step each: each shows its first text and computes what it did.
    - Refused, with nothing changed: an old that is missing and a function whose nodes were changed by hand, in each of
      the three places; an old found again, a function with no text and a parameter with no function, on the Pixel
      Processor alone.
    - A function graph changed with a third input leaves its callers' texts refused by the compiler. `changes` correct
      both, and each result says that a change by hand couldn't be told, as the other results don't."""
    c, graph = ctx.c, {'graph': GRAPH}
    if refused(await c('create_graph', {'name': GRAPH, 'size_log2': 4})):
        return
    ops: Ops = [
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': 'across', 'params': GREY},
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': 'calling', 'params': GREY},
        {'op': 'add', 'definition': 'fxmaps', 'ref': 'fx_map', 'params': GREY},
        *shown_by_outputs(BUILT),
    ]
    added = await c('apply_edits', {'ops': ops, **graph})
    if refused(added):
        return
    nodes = refs(text(added))
    across: ToolArgs = {'node_id': nodes['across'], **graph}
    calling: ToolArgs = {'node_id': nodes['calling'], **graph}
    shade: ToolArgs = {'function': 'shade', **graph}
    fx_map: ToolArgs = {'node_id': nodes['fx_map'], **graph}
    two = {'x': 'float', 'k': 'float'}
    if refused(await c('set_function', {'expression': SHADE, 'inputs': two, **shade})):
        return
    for expression, where in ((ACROSS, across), (CALLING, calling)):
        if refused(await c('set_function', {'expression': expression, **where})):
            return
    if refused(await c('set_fx_map', {'fx_map': columns(OPACITY), **fx_map})):
        return

    column = column_of(text(await c('describe_graph', fx_map)))

    async def give_opacity(opacity: Json) -> CallToolResult:
        listed = text(await c('describe_graph', fx_map))
        return await c('set_fx_map', {'fx_map': with_opacity(listed, column, opacity), **fx_map})

    async def texts() -> list[str | dict[str, bool] | None]:
        """The texts of ACROSS, SHADE and OPACITY as describe_graph shows them."""
        shown = [expression_shown(text(await c('describe_graph', where))) for where in (across, shade)]
        return [*shown, functions_of(node_list(text(await c('describe_graph', fx_map))), column).get('opacity')]

    async def compute(when: str, folder: str, expected: list[Case]) -> None:
        """Checks that every pixel of every map is what Python computes."""
        maps = os.path.join(ctx.scratch, GRAPH, folder)
        if not refused(await c('export_outputs', {'output_dir': maps, **graph})):
            wrong = wrong_maps(maps, expected)
            check('set_function', when, not any(wrong.values()), str(wrong))

    said = text(await c('set_function', {'changes': IN_ACROSS, **across}))
    weights = ('weights = [0.1, 0.25, 0.4]', 'weights = [0.1, 0.15, 0.4]')
    lines = HEADER % ('%s.%s' % (nodes['across'], PER_PIXEL), *weights)
    check('set_function', "changes in a Pixel Processor's function: its lines changed", lines in said, said)
    check(
        'set_function', 'changes: and what set_function says of any', ': built ' in said and '; deleted' in said, said
    )
    said = text(await c('set_function', {'changes': IN_SHADE, **shade}))
    ok = HEADER % ('shade', 'share = 0.5', 'share = 0.25') in said and 'inputs or output changed' not in said
    check('set_function', 'changes in a function graph: its lines changed, its inputs kept', ok, said)
    said = text(await give_opacity({'changes': IN_OPACITY}))
    ok = HEADER % ('.opacity', 'step = 0.1', 'step = 0.15') in said and 'built 1 function (' in said
    check('set_fx_map', "changes in an FX-Map's function: its lines changed, the others kept", ok, said)
    now = await texts()
    check(
        'describe_graph',
        'each text changed, the rest as it was',
        now == [ACROSS_CHANGED, SHADE_CHANGED, OPACITY_CHANGED],
        str(now),
    )
    tools = ['set_function', 'set_function', 'set_fx_map']
    if not await maps_are_pythons(ctx, GRAPH, list(zip(tools, CHANGED, strict=True))):
        return

    undone = text(await c('undo_edits', {'count': 3}))
    steps = re.findall(r'Claude: set (?:function|FX-Map)', undone)
    check('undo_edits', 'changes: one Undo step a call', len(steps) == 3, undone)
    now = await texts()
    check('undo_edits', 'changes taken back: each shows its first text', now == [ACROSS, SHADE, OPACITY], str(now))
    await compute('changes taken back: each computes what it did', 'undone', BUILT)

    async def refused_with_nothing_changed(*given: tuple[str, ToolArgs | None, list[Json], str]) -> None:
        """Checks that the changes of each of `given`, to the function at its place, or to the FX-Map's, None, are
        refused for its reason, and that nothing changed: neither the graph's nodes nor any text."""
        places = (graph, across, shade, fx_map)
        before = [text(await c('describe_graph', place)) for place in places]
        for name, where, changes, why in given:
            if where is None:
                tool, end = 'set_fx_map', 'Nothing was changed.'
                result = await give_opacity({'changes': changes})
            else:
                tool, end = 'set_function', 'Nothing was built.'
                result = await c('set_function', {'changes': changes, **where})
            t = text(result)
            after = [text(await c('describe_graph', place)) for place in places]
            ok = result.is_error and why in t and t.endswith(end) and after == before
            check(tool, 'changes refused, nothing changed: ' + name, ok, t)

    missing: list[Json] = [{'old': 'share = 0.7', 'new': 'share = 0.2'}]
    again: list[Json] = [{'old': 'total', 'new': 'sum'}]
    not_there = "changes[0]: its old isn't in the text"
    on_a_parameter: ToolArgs = {**across, 'parameter': '$randomseed'}
    await refused_with_nothing_changed(
        ('an old that is missing', across, missing, not_there),
        ("an old that is missing, a function graph's", shade, missing, not_there),
        ("an old that is missing, an FX-Map's", None, missing, not_there),
        ('an old found 4 times', across, again, 'changes[0]: its old is 4 times in the text'),
        ('a parameter with no function', on_a_parameter, missing, 'there is no function to change'),
    )

    three = {**two, 'lift': 'float'}
    lifted = [*IN_SHADE, {'old': '* share', 'new': '* share + lift'}]
    if refused(await c('set_function', {'changes': lifted, 'inputs': three, **shade})):
        return
    compiled = await c('set_function', {'changes': IN_ACROSS, **across})
    in_calling: list[Json] = [{'old': ', 0.5)', 'new': ', 0.5, 0.01)'}]
    in_opacity: list[Json] = [*IN_OPACITY, {'old': '$number, 1', 'new': '$number, 1, 0.01'}]
    corrected = [
        await c('set_function', {'changes': in_calling, **calling}),
        await give_opacity({'changes': in_opacity}),
    ]
    if any(refused(result) for result in (compiled, *corrected)):
        return
    results = [text(result) for result in (compiled, *corrected)]
    name = "changes to a text the compiler refuses: the result says a change by hand couldn't be told"
    check('set_function', name, [UNTOLD in t for t in results] == [False, True, True], str(results))
    await compute('changes correct the texts a third input of a function graph broke', 'lifted', LIFTED)

    places: dict[str, ToolArgs] = {
        'across': {'node_id': nodes['across'], 'parameter': 'perpixel'},
        'shade': {'function': 'shade'},
        'fx_map': {'node_id': nodes['fx_map'], 'inner': column, 'parameter': 'opacity'},
    }
    by_hand: ToolArgs = {'note': '', 'on_node': '', 'constant': 0.123}
    if refused(await designer_script(c, 'functions/kept_comments', functions=places, **by_hand, **graph)):
        return
    await refused_with_nothing_changed(
        ('nodes changed by hand', across, IN_ACROSS, BY_HAND),
        ("nodes changed by hand, a function graph's", shade, IN_SHADE, BY_HAND),
        ("nodes changed by hand, an FX-Map's", None, IN_OPACITY, BY_HAND),
    )
    if refused(await forget_the_text(ctx, node=nodes['across'], graph=GRAPH)):
        return
    no_text = "it has no text to change, as set_function's expression"
    await refused_with_nothing_changed(('a loop with no text', across, IN_ACROSS, no_text))


async def check_an_infinite_number_is_built_and_changed(ctx: Ctx) -> None:
    """A number past the largest 32-bit float, 1e400 or 1e39, is an infinity in the function built: times 1e-40, the
    largest float would give 0.034, and an infinity still gives itself. set_function builds it on a node and in a
    function graph, and set_fx_map in an FX-Map, then each changes the function that holds it (REVIEW.md SRV-469)."""
    c, G = ctx.c, ctx.G
    ops: Ops = [
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': 'pp', 'params': GREY},
        {'op': 'add', 'definition': 'fxmaps', 'ref': 'fx_map', 'params': GREY},
    ]
    added = await c('apply_edits', {'ops': ops, **G})
    if refused(added):
        return
    nodes = refs(text(added))
    node: ToolArgs = {'node_id': nodes['pp'], **G}
    function: ToolArgs = {'function': 'mcp_huge', **G}
    fx_map: ToolArgs = {'node_id': nodes['fx_map'], **G}
    lower: list[Json] = [{'old': '0.5', 'new': '0.25'}]
    try:
        for tool, args, change in (
            (
                'set_function',
                {**function, 'expression': 'min(x * 1e39 * 1e-20 * 1e-20, 0.5)', 'inputs': {'x': 'float'}},
                function,
            ),
            ('set_function', {**node, 'expression': 'min(min(mcp_huge($pos.x), 1e400 * 1e-20 * 1e-20), 0.5)'}, node),
        ):
            for what, given in (('built', args), ('changed', {**change, 'changes': lower})):
                r = await c(tool, given)
                on = next(iter(change))
                check(tool, 'a number past the largest float, %s: %s' % (what, on), not r.is_error, text(r))
        got = await pixel_at(ctx, nodes['pp'])
        check(
            'set_function', 'each of the two computes as an infinity', got is not None and near(got, [0.25]), str(got)
        )
        r = await c('set_fx_map', {**fx_map, 'fx_map': columns('float4(0, 0, 0, min(1e400, 0.5))')})
        check('set_fx_map', 'a number past the largest float, built', not r.is_error, text(r))
        listed = text(await c('describe_graph', fx_map))
        if not r.is_error:
            r = await c('set_fx_map', {**fx_map, 'fx_map': with_opacity(listed, column_of(listed), {'changes': lower})})
            check('set_fx_map', 'a number past the largest float, changed', not r.is_error, text(r))
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': node_id} for node_id in nodes.values()], **G})
        await c('apply_edits', {'ops': [delete_function('mcp_huge')], **G})
