"""Two function graphs of a package with one identifier, in different folders, as a person makes them in Designer
(REVIEW.md HLP-426, HLP-428). The tools refuse that name wherever they act on it, show it or call it, and go on with
every other name. The package's lists show both by their addresses, and a caller sharing its name is told apart. Then a
function graph with the identifier of the compositing graph in the editor (HLP-429, HLP-431)."""

from textwrap import dedent
from typing import cast

from project_constants import Json
from test_all_tools.common import (
    Ctx,
    Ops,
    ToolArgs,
    check,
    graph_in_editor,
    line_starting,
    pixel_values,
    refs,
    refused,
    text,
)
from test_all_tools.functions.cases import GREY, SIZE, columns
from test_all_tools.functions.deleted_functions import POINTS, delete_function
from test_all_tools.functions.kept_texts import node_list
from test_all_tools.functions.results import all_near, at

GRAPH = 'mcp_selftest_same_identifier'
REFUSAL = (
    'the package has 2 function graphs named shade: pkg:///shade, pkg:///second/shade. Ask the user to delete or '
    'rename one in Designer'
)
# a function graph in a folder of its own
IN_A_FOLDER = dedent("""
    folder = SDResourceFolder.sNew(find_graph(%r).getPackage())
    folder.setIdentifier(%r)
    fg = SDSBSFunctionGraph.sNew(folder)
    fg.setIdentifier(%r)
    fg.setOutputNode(_new_node(fg, 'sbs::function::const_float1'), True)""")
# the function graphs, and the nodes of each
HELD = dedent("""
    for r in find_graph(%r).getPackage().getChildrenResources(True):
        if isinstance(r, SDSBSFunctionGraph):
            print(_address(r), [(n.getIdentifier(), _definition_id(n)) for n in _nodes(r)])""")
# nothing calls the one in the folder: renaming one that is called opens a dialog
RENAMED = dedent("""
    fg = _package_functions(find_graph(%r).getPackage())['pkg:///second/shade']
    fg.setIdentifier(%r)
    print('renamed', fg.getIdentifier())""")


# the Pixel Processor's function made a call to the function graph in the folder, which no tool calls by name
CALLED_IN_THE_FOLDER = dedent("""
    g = find_graph(%r)
    node = g.getNodeFromId(%r)
    fg = node.getPropertyGraph(node.getPropertyFromId('perpixel', SDPropertyCategory.Input))
    call = fg.newInstanceNode(_package_functions(g.getPackage())['pkg:///second/shade'])
    fg.setOutputNode(call, True)
    print('calls', call.getReferencedResource().getUrl())""")


async def check_a_call_to_the_one_in_a_folder(ctx: Ctx) -> None:
    """A call is told from one to its namesake at the root by the URL of the resource it references, which holds the
    folder. The tools name the function graph a call calls so (designer_helpers/function_nodes.py, _called)."""
    c, name = ctx.c, 'mcp_selftest_same_identifier_called'
    graph: ToolArgs = {'graph': name}
    if refused(await c('create_graph', {'name': name, 'size_log2': 4})):
        return
    ops: Ops = [{'op': 'add', 'definition': 'pixelprocessor', 'ref': 'pixels', 'params': GREY}]
    added = await c('apply_edits', {'ops': ops, **graph})
    if refused(added):
        return
    pixels = refs(text(added))['pixels']
    for built in (
        await c('set_function', {'function': 'shade', 'expression': '0.5', **graph}),
        await c('set_function', {'node_id': pixels, 'expression': '0.25', **graph}),
        await c('execute_designer_code', {'code': ctx.helper_source + IN_A_FOLDER % (name, 'second', 'shade')}),
    ):
        if refused(built):
            return
    code = ctx.helper_source + CALLED_IN_THE_FOLDER % (name, pixels)
    t = text(await c('execute_designer_code', {'code': code}))
    check('designer facts', "a call's resource has its folder in its URL", 'calls pkg:///second/shade?' in t, t)
    left = line_starting(text(await c('describe_graph', {'summary': True, **graph})), 'function graphs')
    ok = left == "function graphs (2), called by no node's function: pkg:///shade"
    check('describe_graph', 'a call to the one in a folder is told from its namesake at the root', ok, left)


async def check_a_function_graph_named_like_the_graph_in_the_editor(ctx: Ctx) -> None:
    """set_function changes the one in a folder, as delete_function says to while something calls it (REVIEW.md
    HLP-431). The editor shows the compositing graph, so deleting its namesake closes no view (HLP-429)."""
    c, name = ctx.c, 'mcp_selftest_same_identifier_shown'
    graph: ToolArgs = {'graph': name}
    if refused(await c('create_graph', {'name': name, 'size_log2': 4})):
        return
    ops: Ops = [{'op': 'add', 'definition': 'pixelprocessor', 'ref': 'pixels', 'params': GREY}]
    added = await c('apply_edits', {'ops': ops, **graph})
    if refused(added):
        return
    pixels: ToolArgs = {'node_id': refs(text(added))['pixels'], **graph}
    for built in (
        await c('execute_designer_code', {'code': ctx.helper_source + IN_A_FOLDER % (name, 'second', name)}),
        await c('set_function', {'expression': '%s()' % name, **pixels}),
        await c('open_graph', graph),
    ):
        if refused(built):
            return
    r = await c('apply_edits', {'ops': [delete_function(name)], **graph})
    advised = r.is_error and 'set_function(function=%r) changes what it does' % name in text(r)
    t = text(await c('set_function', {'function': name, 'expression': '0.25', **graph}))
    computed = pixel_values(text(await c('node_stats', {'points': POINTS, **pixels})))
    ok = advised and 'built 1 function node' in t and all_near(computed, {(x, y): [0.25] for x, y in POINTS})
    check('set_function', "a function graph in a folder, with the graph's name: changed", ok, '%s | %s' % (t, computed))
    if refused(await c('set_function', {'expression': '0.5', **pixels})):  # which calls it no more
        return
    t = text(await c('apply_edits', {'ops': [delete_function(name)], **graph}))
    after = await graph_in_editor(c)
    ok = 'deleted the function graph %s' % name in t.splitlines() and after == name
    check('apply_edits', "delete_function of the graph in the editor's namesake: no view closed, none said", ok, t)


async def check_two_function_graphs_of_one_identifier(ctx: Ctx) -> None:
    c = ctx.c
    graph: ToolArgs = {'graph': GRAPH}
    if refused(await c('create_graph', {'name': GRAPH, 'size_log2': 4})):
        return
    ops: Ops = [
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': 'pixels', 'params': GREY},
        {'op': 'add', 'definition': 'fxmaps', 'ref': 'fx_map', 'params': GREY},
    ]
    added = await c('apply_edits', {'ops': ops, **graph})
    if refused(added):
        return
    nodes = refs(text(added))
    pixels: ToolArgs = {'node_id': nodes['pixels'], **graph}
    fx_map: ToolArgs = {'node_id': nodes['fx_map'], **graph}
    x: ToolArgs = {'inputs': {'x': 'float'}, **graph}
    for built in (
        await c('set_function', {'function': 'helper', 'expression': 'x + 0.25', **x}),
        await c('set_function', {'function': 'shade', 'expression': 'helper(x) * 0.5', **x}),
        await c('set_function', {'expression': 'shade($pos.x)', **pixels}),
        await c('set_fx_map', {'fx_map': columns('float4(0, 0, 0, shade(1.0))'), **fx_map}),
        await c('execute_designer_code', {'code': ctx.helper_source + IN_A_FOLDER % (GRAPH, 'second', 'shade')}),
    ):
        if refused(built):
            return

    async def held() -> str:
        return text(await c('execute_designer_code', {'code': ctx.helper_source + HELD % GRAPH}))

    async def shaded(factor: float = 0.5) -> bool:
        """Whether the Pixel Processor computes the shade it called before there were two, given `factor`."""
        want = {(px, py): [(at(px, py, SIZE)[0] + 0.25) * factor] for px, py in POINTS}
        return all_near(pixel_values(text(await c('node_stats', {'points': POINTS, **pixels}))), want)

    before = await held()
    halved: list[Json] = [{'old': '0.5', 'new': '0.75'}]
    for tool, what, args in (
        ('set_function', 'to replace', {'function': 'shade', 'expression': '0.75', **graph}),
        ('set_function', 'to change', {'function': 'shade', 'changes': halved, **graph}),
        ('set_function', "in a node's call", {'expression': 'shade($pos.x) * 0.5', **pixels}),
        ('set_function', "in a new function graph's call", {'function': 'other', 'expression': 'shade(0.5)', **graph}),
        ('set_fx_map', 'in a call', {'fx_map': columns('float4(0, 0, 0, shade(0.5))'), **fx_map}),
        ('describe_graph', 'to show', {'function': 'shade', **graph}),
        ('open_graph', 'to open', {'function': 'shade', **graph}),
        ('apply_edits', 'to delete', {'ops': [delete_function('shade')], **graph}),
    ):
        r = await c(tool, args)
        t = text(r)
        name = 'a name that two function graphs have, %s: refused with their addresses' % what
        check(tool, name, r.is_error and REFUSAL in t, t)
    after = await held()
    ok = before.count('pkg:///') == 3 and after == before and await shaded()
    check('set_function', 'those refusals changed nothing', ok, '%s | %s' % (before, after))

    t = text(await c('describe_graph', pixels))
    ok = 'shade($pos.x)' in t and REFUSAL in t
    check(
        'describe_graph', 'a function calling one of the two shows its text, and why it can no longer be built', ok, t
    )
    listed = cast(Json, node_list(text(await c('describe_graph', fx_map))))
    t = text(await c('set_fx_map', {'fx_map': listed, **fx_map}))
    check('set_fx_map', 'a function calling one of the two, given back as listed, is kept', 'built 0' in t, t)
    shown = line_starting(text(await c('describe_graph', graph)), 'function graphs of the package: ')
    left = line_starting(text(await c('describe_graph', {'summary': True, **graph})), 'function graphs')
    ok = 'pkg:///shade(x float) -> float' in shown and 'pkg:///second/shade() -> float' in shown
    ok = ok and left == "function graphs (3), called by no node's function: pkg:///second/shade"
    check('describe_graph', "the package's function graphs: both are listed", ok, '%s | %s' % (shown, left))

    # every other name goes on, and a caller that shares its name is named by its address
    t = text(await c('apply_edits', {'ops': [delete_function('helper')], **graph}))
    ok = "the function graph helper isn't deleted, as it is still called by pkg:///shade. " in t
    check('apply_edits', 'delete_function names the caller that shares its name by its address', ok, t)
    two = {'x': 'float', 'k': 'float'}
    t = text(await c('set_function', {'function': 'helper', 'inputs': two, 'expression': 'x + k + 0.25', **graph}))
    ok = "helper's inputs or output changed, and pkg:///shade calls it: " in t and await shaded()
    check('set_function', 'another name of the package is built, and that caller named by its address', ok, t)

    t = text(await c('execute_designer_code', {'code': ctx.helper_source + RENAMED % (GRAPH, 'tint')}))
    r = await c(
        'set_function',
        {'function': 'shade', 'changes': [{'old': 'helper(x) * 0.5', 'new': 'helper(x, 0.0) * 0.25'}], **graph},
    )
    ok = 'renamed tint' in t and not r.is_error and await shaded(0.25)
    check('set_function', 'once one of the two is renamed, the name works again', ok, '%s | %s' % (t, text(r)))
