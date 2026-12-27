"""Function graphs reached by their addresses, in each way a tool takes one: pkg:///second/shade as Designer writes it,
pkg://second/shade or second/shade. Two share an identifier, in different folders, as a person makes them in Designer
(same_identifier.py has what their name alone gives). Each is described, opened, changed and deleted, and the other
stays as it was. Then one alone with its identifier, and addresses that no function graph has."""

from project_constants import Json
from test_all_tools.common import (
    FUNCTION_IN_A_FOLDER,
    Ctx,
    Ops,
    ToolArgs,
    address_in_editor,
    check,
    refs,
    refused,
    text,
)
from test_all_tools.functions.cases import GREY
from test_all_tools.functions.deleted_functions import POINTS, delete_function
from test_all_tools.functions.results import PER_PIXEL
from test_all_tools.functions.same_identifier import HELD, held_by_address, is_shaded, shade_and_its_caller

GRAPH = 'mcp_selftest_function_address'
ELSEWHERE = GRAPH + '_2'  # of another package, whose function graph tint shares no name with this one's
ROOT, IN_FOLDER = 'pkg:///shade', 'pkg:///second/shade'


def _others(holding: dict[str, str], address: str) -> dict[str, str]:
    return {at: what for at, what in holding.items() if at != address}


async def check_function_graphs_by_their_addresses(ctx: Ctx) -> None:
    c = ctx.c
    graph: ToolArgs = {'graph': GRAPH}
    if refused(await c('create_graph', {'name': GRAPH, 'size_log2': 4})):
        return
    ops: Ops = [{'op': 'add', 'definition': 'pixelprocessor', 'ref': 'pixels', 'params': GREY}]
    added = await c('apply_edits', {'ops': ops, **graph})
    if refused(added):
        return
    pixels: ToolArgs = {'node_id': refs(text(added))['pixels'], **graph}
    in_folders = [FUNCTION_IN_A_FOLDER % (GRAPH, *at) for at in (('second', 'shade'), ('third', 'tint'))]
    for built in (
        *[await c('set_function', args) for args in shade_and_its_caller(pixels)],
        await c('execute_designer_code', {'code': ctx.helper_source + ''.join(in_folders)}),
        await c('create_graph', {'name': ELSEWHERE, 'size_log2': 4}),
        await c('set_function', {'function': 'tint', 'expression': '0.5', 'graph': ELSEWHERE}),
    ):
        if refused(built):
            return

    async def held() -> dict[str, str]:
        return held_by_address(text(await c('execute_designer_code', {'code': ctx.helper_source + HELD % GRAPH})))

    async def shaded(factor: float) -> bool:
        """Whether the Pixel Processor computes the shade at the root, which it calls, given `factor`."""
        return is_shaded(text(await c('node_stats', {'points': POINTS, **pixels})), factor)

    async def changes_only(address: str, how: str, args: ToolArgs, shade: str) -> str:
        """set_function given `args` changes the function graph at `address` alone, to the text `shade`. Its result."""
        before = await held()
        t = text(await c('set_function', {**args, **graph}))
        after = await held()
        ok = t.startswith(address + '(') and len(before) == 4 and _others(after, address) == _others(before, address)
        ok = ok and after[address].endswith('%r]' % shade) and after[address] != before[address]
        check('set_function', how + ': that one is changed, no other', ok, '%s | %s' % (t, after))
        return t

    whole: ToolArgs = {'function': 'second/shade', 'inputs': {'x': 'float'}, 'expression': 'helper(x) * 0.75'}
    await changes_only(IN_FOLDER, 'an address, second/shade, and a whole expression', whole, 'helper(x) * 0.75')
    pieces: list[Json] = [{'old': '0.75', 'new': '0.25'}]
    piecewise: ToolArgs = {'function': 'pkg://second/shade', 'changes': pieces}
    await changes_only(IN_FOLDER, 'an address, pkg://second/shade, and changes', piecewise, 'helper(x) * 0.25')
    pieces = [{'old': '0.5', 'new': '0.125'}]
    await changes_only(
        ROOT, "the root one's address, and changes", {'function': ROOT, 'changes': pieces}, 'helper(x) * 0.125'
    )
    check('set_function', 'the node calling the root one computes its new function', await shaded(0.125), '')

    # what calls each: the Pixel Processor calls the root one alone
    two: ToolArgs = {'inputs': {'x': 'float', 'k': 'float'}}
    called = "pkg:///shade's inputs or output changed, and %s/%s.%s calls it: " % (
        GRAPH,
        pixels['node_id'],
        PER_PIXEL,
    )
    more = 'helper(x) * 0.5 + k'
    t = await changes_only(
        ROOT, "the root one's address, and more inputs", {'function': ROOT, 'expression': more, **two}, more
    )
    ok = called in t and await shaded(0.5)
    check('set_function', 'an address: what calls it is named', ok, t)
    t = await changes_only(
        IN_FOLDER, 'an address, and more inputs', {'function': IN_FOLDER, 'expression': more, **two}, more
    )
    ok = t.startswith(IN_FOLDER + '(') and 'calls it' not in t
    check('set_function', "an address: what calls its namesake isn't named", ok, t)

    for given, name, shown in (
        ('second/shade', IN_FOLDER, IN_FOLDER),
        (ROOT, ROOT, ROOT),
        ('third/tint', 'tint', 'pkg:///third/tint'),  # alone with its identifier, which goes on being its name
    ):
        t = text(await c('describe_graph', {'function': given, **graph}))
        ok = t.startswith('function graph %s of ' % name) and (more in t) == (name != 'tint')
        check('describe_graph', 'the address %s of a function graph: shown' % given, ok, t)
        t = text(await c('open_graph', {'function': given, **graph}))
        now = await address_in_editor(c)
        ok = t.startswith('opened function graph %s\n' % name) and now == shown
        check('open_graph', 'the address %s of a function graph: opened' % given, ok, '%s | %s' % (now, t))
        t = text(await c('designer_status', {}))
        ok = '\nopen graph: SDSBSFunctionGraph %s in ' % name in t
        check('designer_status', 'the function graph %s in the editor: named' % given, ok, t)
    t = text(await c('set_function', {'function': 'pkg:///third/tint', 'expression': '0.5', **graph}))
    check('set_function', 'the address of one alone with its identifier: built', t.startswith('tint(): built '), t)

    await check_addresses_no_function_graph_has(ctx)

    before = await held()
    r = await c('apply_edits', {'ops': [delete_function(ROOT)], **graph})
    said = "%s isn't deleted, as it is still called by %s/%s.%s. " % (ROOT, GRAPH, pixels['node_id'], PER_PIXEL)
    check(
        'apply_edits',
        'delete_function of the one of two that a node calls: refused',
        r.is_error and said in text(r),
        text(r),
    )
    for given, name, gone in (('second/shade', IN_FOLDER, IN_FOLDER), ('third/tint', 'tint', 'pkg:///third/tint')):
        t = text(await c('apply_edits', {'ops': [delete_function(given)], **graph}))
        after = await held()
        ok = 'deleted the function graph %s' % name in t and after == _others(before, gone) != before
        check(
            'apply_edits',
            'delete_function of the address %s: that one goes, no other' % given,
            ok,
            '%s | %s' % (t, after),
        )
        before = after
    t = text(await c('describe_graph', {'function': 'shade', **graph}))
    ok = t.startswith('function graph shade of ') and more in t and await shaded(0.5)
    check('describe_graph', 'the name of the one left of two works again', ok, t)


async def check_addresses_no_function_graph_has(ctx: Ctx) -> None:
    """Each tool refuses them, set_function too, which makes a function graph of a name that none has."""
    c, graph = ctx.c, {'graph': GRAPH}
    holding: ToolArgs = {'code': ctx.helper_source + HELD % GRAPH}
    before = held_by_address(text(await c('execute_designer_code', holding)))
    made: ToolArgs = {'expression': '0.5'}
    for tool, given, args in (
        ('set_function', 'second/none', {'function': 'second/none', **made}),
        ('set_function', 'pkg:///tint', {'function': 'pkg:///tint', **made}),  # it is in a folder
        ('set_function', 'pkg:///' + GRAPH, {'function': 'pkg:///' + GRAPH, **made}),  # a compositing graph's
        ('describe_graph', 'second/none', {'function': 'second/none'}),
        ('open_graph', 'second/none', {'function': 'second/none'}),
        ('apply_edits', 'second/none', {'ops': [delete_function('second/none')]}),
    ):
        r = await c(tool, {**args, **graph})
        said = 'the package of graph %s has no function graph %r; its function graphs: ' % (GRAPH, given)
        check(
            tool,
            'the address %s, which no function graph has: refused' % given,
            r.is_error and said in text(r),
            text(r),
        )
    after = held_by_address(text(await c('execute_designer_code', holding)))
    check(
        'set_function', 'those refusals make, rename and change none', len(before) == 4 and after == before, str(after)
    )
