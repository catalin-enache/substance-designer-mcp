"""A graph's own parameters, as the tools show them. Each check builds a graph of its own:
- check_the_tools_say_when_a_function_computes_a_graphs_own_parameter: list_graph_inputs and describe_graph, its summary
  too, read those functions from the package's file, as last saved, and name them no more once one is replaced and the
  package saved;
- check_a_diff_names_a_dollar_parameter_with_its_dollar: diff_graph, on the graph's and a node's, and on the seed of an
  FX-Map's inner node, which has none."""

import os
import re

from test_all_tools.common import Ctx, Ops, ToolArgs, check, designer_script, refs, refused, text


async def check_the_tools_say_when_a_function_computes_a_graphs_own_parameter(ctx: Ctx) -> None:
    c, name = ctx.c, 'mcp_selftest_own_computed'
    graph: ToolArgs = {'graph': name}
    path = os.path.join(ctx.scratch, name + '.sbs')
    script = 'shared/graph_parameter_function'
    if refused(await designer_script(c, script, identifier=name, path=path, seeded=True)):
        return
    overview: ToolArgs = {'summary': True}
    seed = "the graph's own parameters that a function computes, as last saved: $randomseed"

    async def shown(size: int, function: str, when: str) -> None:
        """Checks each tool's line of the size, 2^`size` ending in `function`, and the one after it, the seed's."""
        for tool, args, first, line in (
            ('list_graph_inputs', {}, 0, 'size: fixed, log2 (%d, %d)'),
            ('describe_graph', {}, 1, '$outputsize (log2): %d x %d'),
            ('describe_graph', overview, 1, '$outputsize (log2): %d x %d'),
        ):
            t = text(await c(tool, {**args, **graph}))
            ok = t.splitlines()[first : first + 2] == [line % (size, size) + function, seed]
            check(tool, "a function on a graph's own parameters, %s: %s" % (when, args or 'no argument'), ok, t)

    await shown(8, '; a function computes it, as last saved', 'the size and the seed')
    # the file is Designer's own from here on, not the one the script edited
    replaced: ToolArgs = {'size_log2': 5, 'overridable': False}
    if refused(await c('set_graph_size', {**replaced, **graph})):
        return
    if refused(await c('save_package', {'graph_or_path': path})):
        return
    await shown(5, '', "the seed alone, once the size's is replaced and the package saved")


async def check_a_diff_names_a_dollar_parameter_with_its_dollar(ctx: Ctx) -> None:
    c, name = ctx.c, 'mcp_selftest_dollar_diff'
    graph: ToolArgs = {'graph': name}
    if refused(await c('create_graph', {'name': name, 'size_log2': 4})):
        return
    ops: Ops = [
        {'op': 'add', 'definition': 'uniform', 'ref': 'colour'},
        {'op': 'add', 'definition': 'fxmaps', 'ref': 'fx_map'},
    ]
    added = await c('apply_edits', {'ops': ops, **graph})
    if refused(added) or refused(await c('set_graph_size', {'size_log2': 4, **graph})):  # overridable
        return
    if refused(await c('snapshot_graph', {'label': 'before', **graph})):
        return
    nodes = refs(text(added))
    given: Ops = [{'op': 'set', 'node': nodes['colour'], 'params': {'$outputsize': [3, 3], '$randomseed': 5}}]
    seeded: ToolArgs = {'root': 'q', 'nodes': {'q': {'type': 'quadrant', 'randomseed': 7}}}
    for changed in (
        await c('set_graph_size', {'size_log2': 9, 'overridable': False, **graph}),
        await c('apply_edits', {'ops': given, **graph}),
        await c('set_fx_map', {'node_id': nodes['fx_map'], 'fx_map': seeded, **graph}),
    ):
        if refused(changed):
            return
    t = text(await c('diff_graph', {'against': 'before', **graph}))
    colour = '~ node %s uniform: ' % nodes['colour']
    wanted = {
        '~ graph $outputsize: (default: relative to parent) -> 9 9 (absolute)',
        colour + '$outputsize (default) -> 3 3 (absolute)',
        colour + '$randomseed (default) -> 5 (relative to parent)',
    }
    missing = wanted - set(t.splitlines())
    check('diff_graph', "a $ parameter of the graph's and of a node's has its $", not missing, '%s | %s' % (missing, t))
    inner = re.search(r'~ node %s fxmaps: paramset \d+ randomseed \(default\) -> 7\b' % nodes['fx_map'], t)
    check('diff_graph', "the seed of an FX-Map's inner node has none, as set_fx_map takes it", inner is not None, t)
