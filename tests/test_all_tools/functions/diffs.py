"""diff_graph on functions, against the package as saved:
- check_a_diff_shows_what_changed_in_functions: a Pixel Processor's function, a function graph it calls and the function
  of a node inside an FX-Map. Each is built again from its text, changed through its text, and changed by hand. A
  function graph is built again with an input of another type, one is added and one deleted;
- check_a_constant_set_back_is_no_difference: every node kind's constant, changed and set back to its default."""

import os
from textwrap import dedent

from mcp.types import CallToolResult

from function_compiler import DEFINITIONS
from project_constants import Json
from test_all_tools.common import Ctx, Ops, ToolArgs, check, designer_script, refs, refused, text
from test_all_tools.functions.cases import GREY, columns
from test_all_tools.functions.kept_texts import column_of, with_opacity

GRAPH = 'mcp_selftest_function_diff'
SHADE = dedent("""\
    # darker
    share = 0.5
    x - k * share""")
CALLING = dedent("""\
    total = 0.0
    for i in range(3):
        total = total + shade($pos.x, 0.25)
    total""")
OPACITY = dedent("""\
    grey = 0.625
    float4(0, 0, 0, grey * $number)""")
SPARE = 'k * k'
SAME_TEXT = ": its nodes changed, its text didn't"


async def check_a_diff_shows_what_changed_in_functions(ctx: Ctx) -> None:
    c, graph = ctx.c, {'graph': GRAPH}
    if refused(await c('create_graph', {'name': GRAPH, 'size_log2': 3})):
        return
    ops: Ops = [
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': 'calling', 'params': GREY},
        {'op': 'add', 'definition': 'fxmaps', 'ref': 'fx_map', 'params': GREY},
    ]
    added = await c('apply_edits', {'ops': ops, **graph})
    if refused(added):
        return
    nodes = refs(text(added))
    calling: ToolArgs = {'node_id': nodes['calling'], **graph}
    fx_map: ToolArgs = {'node_id': nodes['fx_map'], **graph}
    shade: ToolArgs = {'function': 'shade', **graph}
    spare: ToolArgs = {'function': 'spare', 'inputs': {'k': 'float'}, 'expression': SPARE, **graph}
    for built in (
        await c('set_function', {'expression': SHADE, 'inputs': {'x': 'float', 'k': 'float'}, **shade}),
        await c('set_function', {'expression': CALLING, **calling}),
        await c('set_fx_map', {'fx_map': columns(OPACITY), **fx_map}),
        await c('set_function', spare),
        await c('save_package', {'graph_or_path': GRAPH, 'save_as': os.path.join(ctx.scratch, GRAPH + '.sbs')}),
    ):
        if refused(built):
            return
    column = column_of(text(await c('describe_graph', fx_map)))

    async def give_opacity(opacity: Json) -> CallToolResult:
        listed = text(await c('describe_graph', fx_map))
        return await c('set_fx_map', {'fx_map': with_opacity(listed, column, opacity), **fx_map})

    async def differences() -> list[str]:
        """The lines diff_graph gives under its first."""
        return text(await c('diff_graph', {'against': 'saved', **graph})).strip().split('\n')[1:]

    async def undone(what: str, count: int = 1) -> None:
        """Takes back the last calls, and checks that nothing differs then."""
        if not refused(await c('undo_edits', {'count': count})):
            found = await differences()
            check('diff_graph', '%s, taken back: no differences' % what, found == ['No differences.'], str(found))

    for other, by, opacity in (('x', 'shade($pos.x, 1)', 'float4(0, 0, 0, 1)'), (SHADE, CALLING, OPACITY)):
        if refused(await c('set_function', {'expression': other, **shade})):
            return
        if refused(await c('set_function', {'expression': by, **calling})) or refused(await give_opacity(opacity)):
            return
    found = await differences()
    name = 'the same text set again on a node, a function graph and in an FX-Map: no differences'
    check('diff_graph', name, found == ['No differences.'], str(found))

    places = {
        'calling': '~ node %s pixelprocessor: perpixel' % nodes['calling'],
        'fx_map': '~ node %s fxmaps: paramset %s opacity' % (nodes['fx_map'], column),
        'shade': '~ function graph shade',
    }
    changes: dict[str, tuple[str, str]] = {
        'calling': ('shade($pos.x, 0.25)', 'shade($pos.x, 0.375)'),
        'shade': ('share = 0.5', 'share = 0.75'),
        'fx_map': ('grey = 0.625', 'grey = 0.5'),
    }
    given: dict[str, list[Json]] = {what: [{'old': old, 'new': new}] for what, (old, new) in changes.items()}
    for where, what in ((calling, 'calling'), (shade, 'shade')):
        if refused(await c('set_function', {'changes': given[what], **where})):
            return
    if refused(await give_opacity({'changes': given['fx_map']})):
        return
    found = await differences()
    expected = [
        places['calling'] + ': its text changed:',
        '    @@ -3 +3 @@',
        '    -    total = total + shade($pos.x, 0.25)',
        '    +    total = total + shade($pos.x, 0.375)',
        places['fx_map'] + ': its text changed:',
        '    @@ -1 +1 @@',
        '    -grey = 0.625',
        '    +grey = 0.5',
        places['shade'] + ': its text changed:',
        '    @@ -2 +2 @@',
        '    -share = 0.5',
        '    +share = 0.75',
    ]
    name = "one constant changed in each: the text's line before and after"
    check('diff_graph', name, found == expected, '\n'.join(found))
    await undone('texts changed', 3)

    where_held: dict[str, Json] = {
        'calling': {'node_id': nodes['calling'], 'parameter': 'perpixel'},
        'shade': {'function': 'shade'},
        'fx_map': {'node_id': nodes['fx_map'], 'inner': column, 'parameter': 'opacity'},
    }
    by_hand: ToolArgs = {'note': '', 'on_node': '', 'constant': 0.75}
    if refused(await designer_script(c, 'functions/kept_comments', functions=where_held, **by_hand, **graph)):
        return
    found = await differences()
    said = [line for line in found if line.startswith('~')]
    check('diff_graph', 'a constant changed by hand in each: it says so', said == [
        places[what] + SAME_TEXT + ':' for what in ('calling', 'fx_map', 'shade')
    ], '\n'.join(found))  # fmt: skip
    in_shade = [
        '    -const_float1 0.5',
        "    -mul(a=get_float1 'k', b=const_float1 0.5)",
        '    +const_float1 0.75',
        "    +mul(a=get_float1 'k', b=const_float1 0.75)",
    ]
    name = 'a constant changed by hand: the constant and what it feeds, before and after'
    check('diff_graph', name, sorted(found[-4:]) == sorted(in_shade), '\n'.join(found))
    await undone('changed by hand')

    if refused(await designer_script(c, 'functions/links_by_hand', function='shade', **calling)):
        return
    found = await differences()
    expected = [
        places['calling'] + SAME_TEXT + ': the same nodes, connected otherwise',
        places['shade'] + SAME_TEXT + ':',
        "    -output: sub(a=get_float1 'x', b=mul)",
        "    +output: sub(a=mul, b=get_float1 'x')",
    ]
    name = 'links moved by hand: to the other node reading a variable, and two inputs swapped'
    check('diff_graph', name, found == expected, '\n'.join(found))
    await undone('links moved')

    if refused(await c('set_function', {**spare, 'inputs': {'k': 'int'}})):
        return
    found = await differences()
    expected = [
        '~ function graph spare: inputs (k float) -> (k int)',
        '~ function graph spare: output float -> int',
        '~ function graph spare' + SAME_TEXT + ':',
        "    -get_float1 'k'",
        "    -output: mul(a=get_float1 'k', b=get_float1 'k')",
        "    +get_integer1 'k'",
        "    +output: mul(a=get_integer1 'k', b=get_integer1 'k')",
    ]
    name = 'the same text set again with an input of another type: the nodes changed, and no change by hand is named'
    check('diff_graph', name, found[:3] == expected[:3] and sorted(found[3:]) == sorted(expected[3:]), '\n'.join(found))
    await undone('an input of another type')

    if refused(await c('set_function', {**spare, 'function': 'added'})):
        return
    if refused(await c('apply_edits', {'ops': [{'op': 'delete_function', 'function': 'spare'}], **graph})):
        return
    found = await differences()
    expected = [
        '+ function graph added: inputs (k float), output float',
        '- function graph spare: inputs (k float), output float',
    ]
    check('diff_graph', 'a function graph added, and one gone', found == expected, '\n'.join(found))


async def check_a_constant_set_back_is_no_difference(ctx: Ctx) -> None:
    """A constant never set isn't stored in the file, and one set back to its default is, as a while's always is."""
    c, name = ctx.c, 'mcp_selftest_constants'
    graph = {'graph': name}
    script = {'function': 'kinds', **graph}
    if refused(await c('create_graph', {'name': name, 'size_log2': 3})):
        return
    made = await designer_script(c, 'functions/every_constant', step='make', **script)
    path = os.path.join(ctx.scratch, name + '.sbs')
    if refused(made) or refused(await c('save_package', {'graph_or_path': name, 'save_as': path})):
        return
    holding = sum('__constant__' in definition.inputs for definition in DEFINITIONS.values())
    said = []
    for step in ('away', 'back'):
        if refused(await designer_script(c, 'functions/every_constant', step=step, **script)):
            return
        said.append(text(await c('diff_graph', {'against': 'saved', **graph})).strip().split('\n')[1:])
    away, back = said
    ok = 'CONSTANTS=%d' % holding in text(made) and '~ function graph kinds' in away[0] and back == ['No differences.']
    detail = '%s of %d; %s; %s' % (text(made).strip(), holding, away[:2], back)
    check(
        'diff_graph',
        "each function node's constant set to another value, then back to its default: no differences",
        ok,
        detail,
    )
