"""Two graphs of a package with one identifier, in different folders, as a person makes them in Designer (REVIEW.md
SRV-440). Given that name, the tools take the one in the editor. set_link_display and diff_graph look for a graph in the
package's file by its name: they refuse one that two have, with nothing saved and no snapshot taken, until one of the
two is renamed and the package saved."""

import os
import shutil
from pathlib import Path
from textwrap import dedent

from test_all_tools.common import Ctx, Ops, ToolArgs, check, refs, refused, snapshot_folder, text

NAME = 'mcp_selftest_same_name'
# a graph of the same identifier, in a folder: a uniform colour into a levels node. It is opened in the editor
SECOND = dedent("""
    folder = SDResourceFolder.sNew(find_graph(%r).getPackage())
    folder.setIdentifier(%r)
    g = SDSBSCompGraph.sNew(folder)
    g.setIdentifier(%r)
    uniform, levels = (g.newNode('sbs::compositing::' + kind) for kind in ('uniform', 'levels'))
    uniform.newPropertyConnectionFromId('unique_filter_output', levels, 'input1')
    _ui_mgr().openResourceInEditor(g)
    print('ID=' + uniform.getIdentifier())""")
# nothing uses the graph: renaming one that a node uses may open a dialog
RENAMED = dedent("""
    g = next(p for p in _PM.getUserPackages() if p.getFilePath() == %r).findResourceFromUrl(%r)
    g.setIdentifier(%r)
    print('renamed', g.getIdentifier())""")


async def check_two_graphs_of_one_name(ctx: Ctx) -> None:
    c, graph = ctx.c, {'graph': NAME}
    sbs = os.path.join(ctx.scratch, NAME + '.sbs')
    if refused(await c('create_graph', {'name': NAME, 'size_log2': 4, 'save_path': sbs})):
        return
    try:
        ops: Ops = [
            {'op': 'add', 'definition': 'uniform', 'ref': 'colour'},
            {'op': 'add', 'definition': 'levels', 'ref': 'levels'},
            {'op': 'connect', 'from': 'colour', 'to': 'levels', 'input': 'input1'},
        ]
        added = await c('apply_edits', {'ops': ops, **graph})
        second = await c('execute_designer_code', {'code': ctx.helper_source + SECOND % (NAME, 'v2', NAME)})
        saved = await c('save_package', {'graph_or_path': sbs})
        if refused(added) or refused(second) or refused(saved):
            return
        colour = {'outputcolor': [0.2, 0.4, 0.6, 1]}
        nodes = {'the root': refs(text(added))['colour'], 'v2': text(second).split('ID=')[1].split()[0]}
        edits = {
            where: text(await c('apply_edits', {'ops': [{'op': 'set', 'node': node, 'params': colour}], **graph}))
            for where, node in nodes.items()
        }
        ok = 'applied 1 op(s)' in edits['v2'] and 'not found in graph %s;' % NAME in edits['the root']
        check('apply_edits', 'the name of two graphs of a package: the one in the editor', ok, str(edits))

        file = Path(sbs)
        before, snapshots = file.read_bytes(), snapshot_folder(NAME)
        said = 'has 2 graphs named %s: pkg:///%s, pkg:///v2/%s. Ask the user to delete or rename one in Designer'
        said %= NAME, NAME, NAME
        portals: ToolArgs = {'mode': 'portal', 'fanout_at_least': 1, **graph}
        r = await c('set_link_display', portals)
        ok = r.is_error and 'the package ' + said in text(r)
        check('set_link_display', 'the name of two graphs of a package is refused', ok, text(r))
        ok = file.read_bytes() == before and not os.path.exists(snapshots)
        check('set_link_display', 'that refusal saves nothing and leaves no snapshot', ok, snapshots)
        r = await c('diff_graph', graph)
        check('diff_graph', 'the name of two graphs of a package is refused', r.is_error and said in text(r), text(r))

        beside: ToolArgs = {'graph': NAME + '_beside'}
        made = await c('create_graph', {'name': beside['graph'], 'size_log2': 4})
        if refused(made) or refused(await c('open_graph', beside)):
            return
        r = await c('describe_graph', graph)
        said_of_each = 'pkg:///%s in %s, pkg:///v2/%s in %s. Open the one you mean in Designer.' % (
            NAME,
            sbs,
            NAME,
            sbs,
        )
        ok = r.is_error and "2 open graphs are named '%s': %s" % (NAME, said_of_each) in text(r)
        check('describe_graph', 'the name of two graphs of a package, none in the editor: refused', ok, text(r))

        # what the refusals say to do
        code = ctx.helper_source + RENAMED % (sbs, 'v2/' + NAME, NAME + '_v2')
        if refused(await c('execute_designer_code', {'code': code})):
            return
        r = await c('diff_graph', graph)
        ok = r.is_error and '%s %s' % (sbs, said) in text(r)
        check('diff_graph', 'the name of two graphs of the saved file is refused, one renamed since', ok, text(r))
        if refused(await c('save_package', {'graph_or_path': sbs})):
            return
        t = text(await c('diff_graph', graph))
        check('diff_graph', 'one of the two renamed and the package saved: compared', 'No differences.' in t, t)
        t = text(await c('set_link_display', portals))
        ok = '1 of 1 selected link(s) changed to portal in %s ' % NAME in t
        check('set_link_display', 'one of the two renamed and the package saved: changed', ok, t)
    finally:
        await c('close_package', {'graph_or_path': sbs})
        shutil.rmtree(snapshot_folder(NAME), ignore_errors=True)
