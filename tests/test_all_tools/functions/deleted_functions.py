"""apply_edits' delete_function (ROADMAP item 151). Each check builds a graph of its own:
- check_a_function_graph_is_deleted_once_nothing_calls_it: each kind of caller refuses it by name. One call then deletes
  the callers and the function graph, one Undo brings all of them back, and a call failing after a delete_function
  leaves the function graph there;
- check_a_function_on_a_graphs_own_parameter_is_a_caller: read from the package's file, it refuses the op until it is
  gone and the package saved, as the refusal says to do. What replaces it there, and says so: apply_edits' set op and
  set_graph_size. sweep_param refuses it;
- check_deleting_the_function_graph_in_the_editor closes its view, which neither Undo nor a failed call opens again.
What it does with function graphs that share an identifier: same_identifier.py."""

import os
import re

from project_constants import Json
from test_all_tools.common import (
    ROLLED_BACK,
    Ctx,
    Ops,
    ToolArgs,
    check,
    designer_script,
    graph_in_editor,
    line_starting,
    pixel_values,
    refs,
    refused,
    text,
)
from test_all_tools.functions.cases import GREY, SIZE, columns
from test_all_tools.functions.kept_texts import column_of
from test_all_tools.functions.results import PER_PIXEL, QUADRANT_OPACITY, VALUE_FUNCTION, all_near, at

SHADE: ToolArgs = {'function': 'shade', 'inputs': {'x': 'float'}, 'expression': '# darker\nx * 0.5'}
HELPER: ToolArgs = {'function': 'helper', 'inputs': {'x': 'float'}, 'expression': 'shade(x) + 0.25'}
POINTS = [[0, 0], [12, 3]]  # pixels of a graph of SIZE pixels a side


def delete_function(name: str) -> dict[str, Json]:
    return {'op': 'delete_function', 'function': name}


async def check_a_function_graph_is_deleted_once_nothing_calls_it(ctx: Ctx) -> None:
    c, name = ctx.c, 'mcp_selftest_deleted_functions'
    graph = {'graph': name}
    if refused(await c('create_graph', {'name': name, 'size_log2': 4})):
        return
    ops: Ops = [
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': 'pixels', 'params': GREY},
        {'op': 'add', 'definition': 'valueprocessor', 'ref': 'value'},
        {'op': 'add', 'definition': 'uniform', 'ref': 'colour'},
        {'op': 'add', 'definition': 'fxmaps', 'ref': 'fx_map', 'params': GREY},
    ]
    added = await c('apply_edits', {'ops': ops, **graph})
    if refused(added):
        return
    nodes = refs(text(added))
    pixels: ToolArgs = {'node_id': nodes['pixels'], **graph}
    colour: ToolArgs = {'node_id': nodes['colour'], 'parameter': 'outputcolor', **graph}
    fx_map: ToolArgs = {'node_id': nodes['fx_map'], **graph}
    for built in (
        await c('set_function', {**SHADE, **graph}),
        await c('set_function', {**HELPER, **graph}),
        await c('set_function', {'expression': 'shade($pos.x)', **pixels}),
        await c('set_function', {'expression': 'shade(0.5)', 'node_id': nodes['value'], **graph}),
        await c('set_function', {'expression': 'float4(shade(0.5), 0, 0, 1)', **colour}),
        await c('set_fx_map', {'fx_map': columns('float4(0, 0, 0, shade(1.0))'), **fx_map}),
    ):
        if refused(built):
            return
    column = column_of(text(await c('describe_graph', fx_map)))
    callers = [
        'helper',
        '%s/%s.%s' % (name, nodes['pixels'], PER_PIXEL),
        '%s/%s.%s' % (name, nodes['value'], VALUE_FUNCTION),
        '%s/%s.outputcolor' % (name, nodes['colour']),
        '%s/%s/%s.%s' % (name, nodes['fx_map'], column, QUADRANT_OPACITY),
    ]

    async def there() -> tuple[str, str, str]:
        """What describe_graph shows of the graph's nodes, of shade and of helper."""
        return (
            text(await c('describe_graph', {'include_params': True, **graph})),
            text(await c('describe_graph', {'function': 'shade', 'list_nodes': True, **graph})),
            text(await c('describe_graph', {'function': 'helper', 'list_nodes': True, **graph})),
        )

    async def shaded() -> bool:
        """Whether the Pixel Processor computes shade."""
        want = {(x, y): [at(x, y, SIZE)[0] * 0.5] for x, y in POINTS}
        return all_near(pixel_values(text(await c('node_stats', {'points': POINTS, **pixels}))), want)

    before = await there()
    r = await c('apply_edits', {'ops': [delete_function('shade')], **graph})
    t = text(r)
    said = re.search(
        r"op 0 \(delete_function\) failed: the function graph shade isn't deleted, as it is still called by (.*?)\. "
        r"set_function\(function='shade'\) changes what it does and keeps its callers\. To use another function graph, "
        r'change these callers first, then delete it\.',
        t,
    )
    named = said is not None and sorted(said.group(1).split(', ')) == sorted(callers)
    check(
        'apply_edits',
        'delete_function names what still calls the function graph, and deletes nothing',
        r.is_error and named and await there() == before,
        '%s | %s' % (t, callers),
    )

    r = await c('apply_edits', {'ops': [delete_function('shades')], **graph})
    missing = 'the package of graph %s has no function graph %r; its function graphs: helper, shade' % (name, 'shades')
    check('apply_edits', 'delete_function, an identifier of none: names those there are', missing in text(r), text(r))

    deletes: Ops = [{'op': 'delete', 'node': node} for node in nodes.values()]
    deletes += [delete_function('helper'), delete_function('shade')]
    t = text(await c('apply_edits', {'ops': deletes, **graph}))
    lines = ['deleted the function graph helper', 'deleted the function graph shade', 'applied 6 op(s); refs: {}']
    left = line_starting(text(await c('describe_graph', {'summary': True, **graph})), 'function graphs')
    check(
        'apply_edits',
        'delete_function, once ops before it deleted every caller: deleted, and said so',
        t.splitlines()[-3:] == lines and left == 'function graphs: none',
        '%s | %s' % (t, left),
    )
    undone = text(await c('undo_edits', {}))
    back = await there()
    ok = 'Undid 1 step' in undone and back == before and await shaded()
    check(
        'apply_edits',
        "one Undo brings back a call's delete_function: the text, the nodes, the inputs and the callers, computing",
        ok,
        '%s | %s | before: %s' % (undone, back, before),
    )

    # helper has no caller, so its delete lands before the op after it fails
    fails: dict[str, Json] = {'op': 'connect', 'from': nodes['colour'], 'to': nodes['colour'], 'input': 'nope'}
    r = await c('apply_edits', {'ops': [delete_function('helper'), fails], **graph})
    t, back = text(r), await there()
    check(
        'apply_edits',
        'a call failing after its delete_function leaves the function graph there',
        r.is_error and 'op 1 (connect) failed' in t and ROLLED_BACK in t and back == before,
        '%s | %s' % (t, back),
    )


# the end of the line of a value given to a graph's own parameter whose function the saved file holds
REPLACED = '; this replaces the function last saved there, if it is still there'
NOT_REPLACED = '; this value, the one shown, leaves the function last saved there, if it is still there'


def graph_size(log2: int) -> ToolArgs:
    """apply_edits' set op on the graph's own $outputsize."""
    return {'ops': [{'op': 'set', 'node': 'graph', 'params': {'$outputsize': [log2, log2]}}]}


async def check_a_function_on_a_graphs_own_parameter_is_a_caller(ctx: Ctx) -> None:
    c = ctx.c

    async def computed(node: ToolArgs) -> str:
        size = re.search(r'\d+x\d+', text(await c('node_stats', node)))
        return size[0] if size else 'no size'

    # the function gives 3, and the graph at a fixed size shows 8, the value that alone leaves the function there
    for name, follows, tool, value, line, pixels in (
        (
            'mcp_selftest_own_parameter',
            False,
            'apply_edits',
            graph_size(5),
            'graph.$outputsize: (8, 8) -> (5, 5)',
            '32x32',
        ),
        (
            'mcp_selftest_own_inherited',
            True,
            'set_graph_size',
            {'size_log2': 5, 'overridable': True},
            'size: overridable, default 32 px',
            '32x32',
        ),
        (
            'mcp_selftest_own_shown',
            False,
            'set_graph_size',
            {'size_log2': 8, 'overridable': False},
            'size: fixed 256 px',
            '256x256',
        ),
    ):
        graph: ToolArgs = {'graph': name}
        path = os.path.join(ctx.scratch, name + '.sbs')
        script = 'shared/graph_parameter_function'
        if refused(await designer_script(c, script, identifier=name, path=path, called='size', follows=follows)):
            return
        what, called = '%s, %s' % (tool, line), name + '.$outputsize'
        other: ToolArgs = {'function': 'size', 'expression': 'int2(3, 3) + k', 'inputs': {'k': 'int2'}}
        t = text(await c('set_function', {**other, **graph}))
        ok = "size's inputs or output changed, and %s calls it, in the package's file as last saved: " % called in t
        check('set_function', "names a function on a graph's own parameter calling it: " + what, ok, t)
        deletes: ToolArgs = {'ops': [delete_function('size')], **graph}
        r = await c('apply_edits', deletes)
        ok = r.is_error and 'as it is still called by %s. ' % called in text(r) and tool in text(r)
        check('apply_edits', "delete_function sees a call from a graph's own parameter: " + what, ok, text(r))
        added = await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'uniform', 'ref': 'seen'}], **graph})
        if refused(added):
            return
        seen: ToolArgs = {'node_id': refs(text(added))['seen'], **graph}
        swept: ToolArgs = {'param': '$outputsize', 'values': [[4, 4], [6, 6]], 'view_node': seen['node_id']}
        r = await c('sweep_param', {**graph, **swept, 'node_id': 'graph'})
        ok = r.is_error and 'graph.$outputsize holds a function, which a value tried would replace' in text(r)
        check('sweep_param', "refuses a graph's own parameter holding a function: " + what, ok, text(r))
        if not follows:
            t = text(await c('apply_edits', {**graph_size(8), **graph}))
            ok = 'graph.$outputsize: (8, 8) -> (8, 8)' + NOT_REPLACED in t.splitlines()
            check('apply_edits', "set: the value a graph's own parameter shows leaves its function: " + what, ok, t)

        before = await computed(seen)
        t = text(await c(tool, {**value, **graph}))
        check(tool, "says that it replaces the function on a graph's own parameter: " + what, line + REPLACED in t, t)
        # Undo's function isn't saved here: its call of size would be lost (graph_inputs.py, _READ_FROM_THE_FILE)
        given = await computed(seen)
        undone = text(await c('undo_edits', {}))
        back = await computed(seen)
        ok = given == pixels and back == before != given
        check(
            tool, 'one undo_edits brings that function back: ' + what, ok, '%s | %s' % ([before, given, back], undone)
        )

        if refused(await c(tool, {**value, **graph})):
            return
        r = await c('apply_edits', deletes)
        ok = r.is_error and 'still called by %s. ' % called in text(r)
        check('apply_edits', 'delete_function reads that call from the file, as last saved: ' + what, ok, text(r))
        if refused(await c('save_package', {'graph_or_path': path})):
            return
        t = text(await c('apply_edits', deletes))
        ok = 'deleted the function graph size' in t.splitlines()
        check('apply_edits', 'delete_function, a value given instead and the package saved: ' + what, ok, t)


async def check_deleting_the_function_graph_in_the_editor(ctx: Ctx) -> None:
    c, graph = ctx.c, {'graph': 'mcp_selftest_deleted_shown'}
    for built in (
        await c('create_graph', {'name': graph['graph'], 'size_log2': 4}),
        await c('set_function', {**SHADE, **graph}),
        await c('open_graph', {'function': 'shade', **graph}),
    ):
        if refused(built):
            return
    shown = await graph_in_editor(c)
    deletes: ToolArgs = {'ops': [delete_function('shade')], **graph}
    t = text(await c('apply_edits', deletes))
    after = await graph_in_editor(c)
    line = (
        "deleted the function graph shade; Designer's editor showed it, so its view was closed: the editor shows no "
        'graph now'
    )
    ok = shown == 'shade' and line in t.splitlines() and after == ''
    check(
        'apply_edits', 'delete_function of the one in the editor says its view was closed', ok, '%s | %r' % (t, after)
    )
    undone = text(await c('undo_edits', {}))
    described, after = text(await c('describe_graph', {'function': 'shade', **graph})), await graph_in_editor(c)
    t = text(await c('apply_edits', deletes))
    ok = '# darker' in described and after == '' and 'deleted the function graph shade' in t.splitlines()
    check(
        'apply_edits',
        'Undo brings that function graph back, not its view, and deleted again it closes none',
        ok,
        '%s | %s | %r | %s' % (undone, described, after, t),
    )
    undone = text(await c('undo_edits', {}))
    if refused(await c('open_graph', {'function': 'shade', **graph})):
        return
    shown = await graph_in_editor(c)
    t = text(await c('apply_edits', {'ops': [delete_function('shade'), delete_function('none')], **graph}))
    described, after = text(await c('describe_graph', {'function': 'shade', **graph})), await graph_in_editor(c)
    ok = shown == 'shade' and ROLLED_BACK in t and '# darker' in described and after == ''
    check(
        'apply_edits',
        'a call failing after it deleted the function graph in the editor brings it back, not its view',
        ok,
        '%s | %r | %s | %s | %r' % (undone, shown, t, described, after),
    )
