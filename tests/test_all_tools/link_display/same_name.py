"""Two graphs of a package with one identifier, in different folders, as a person makes them in Designer (REVIEW.md
SRV-440). snapshot_graph, diff_graph and set_link_display work on the one whose address they are given, or, given the
name, on the one in the editor. The other stays as it was, in the saved file and in Designer, and the editor shows the
graph it showed before."""

import os
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path
from textwrap import dedent

from project_constants import Json
from test_all_tools.common import Ctx, Ops, ToolArgs, check, refs, refused, snapshot_folder, text

NAME = 'mcp_selftest_same_name'
# characters Designer leaves as they are in an address and in the file, where the tools look the address up
FOLDER = 'é%20+v2'
ROOT, IN_FOLDER = 'pkg:///' + NAME, 'pkg:///%s/%s' % (FOLDER, NAME)
# a graph of the same identifier, in FOLDER: a uniform colour into a levels node
SECOND = dedent("""
    folder = SDResourceFolder.sNew(find_graph(%r).getPackage())
    folder.setIdentifier(%r)
    g = SDSBSCompGraph.sNew(folder)
    g.setIdentifier(%r)
    uniform, levels = (g.newNode('sbs::compositing::' + kind) for kind in ('uniform', 'levels'))
    uniform.newPropertyConnectionFromId('unique_filter_output', levels, 'input1')
    print('ID=' + uniform.getIdentifier())""")
# in the graph %r, an instance of the graph at %r
INSTANCE = dedent("""
    print('ID=' + find_graph(%r).newInstanceNode(find_graph(%r)).getIdentifier())""")
# as a person moves the graph, renaming the folder that holds it
MOVED = dedent("""
    folder = find_graph(%r).getPackage().findResourceFromUrl(%r)
    folder.setIdentifier(%r)
    print('FOLDER=' + folder.getIdentifier())""")


def _in_file(sbs: str) -> dict[str, tuple[str, int]]:
    """Each graph of the saved file, by its address: its XML, and how many of its links show as portals."""
    content = ET.parse(sbs).getroot().find('content')
    assert content is not None
    folder = content.find('group/content')
    held = {ROOT: content.find('graph'), IN_FOLDER: folder.find('graph') if folder is not None else None}
    return {
        at: (ET.tostring(g, 'unicode'), len(list(g.iter('displayType')))) for at, g in held.items() if g is not None
    }


async def check_two_graphs_of_one_name(ctx: Ctx) -> None:
    c = ctx.c
    sbs = os.path.join(ctx.scratch, NAME + '.sbs')
    if refused(await c('create_graph', {'name': NAME, 'size_log2': 4, 'save_path': sbs})):
        return
    try:
        ops: Ops = [
            {'op': 'add', 'definition': 'uniform', 'ref': 'colour'},
            {'op': 'add', 'definition': 'levels', 'ref': 'levels'},
            {'op': 'connect', 'from': 'colour', 'to': 'levels', 'input': 'input1'},
        ]
        added = await c('apply_edits', {'ops': ops, 'graph': NAME})
        second = await c('execute_designer_code', {'code': ctx.helper_source + SECOND % (NAME, FOLDER, NAME)})
        if refused(added) or refused(second) or refused(await c('save_package', {'graph_or_path': sbs})):
            return
        colour = {ROOT: refs(text(added))['colour'], IN_FOLDER: text(second).split('ID=')[1].split()[0]}
        await check_each_of_the_two_graphs_in_turn(ctx, sbs, colour)

        r = await c('execute_designer_code', {'code': ctx.helper_source + MOVED % (ROOT, FOLDER, 'v3')})
        moved = 'pkg:///v3/' + NAME
        if refused(r) or 'FOLDER=v3' not in text(r):
            check('diff_graph', "the folder of the second graph renamed, for the check of its file's", False, text(r))
            return
        t = text(await c('diff_graph', {'graph': moved}))
        said = (
            '\nThat file has no graph at %s. Compared with its graph %s, which has the same name and is no longer at '
            'that address in the open package.\n' % (moved, IN_FOLDER)
        )
        ok = t.startswith('%s (live) vs %s: ' % (moved, sbs)) and said in t and 'No differences.' in t
        check('diff_graph', 'a graph moved since the save: compared with the one it was, not its namesake', ok, t)

        made = await c('execute_designer_code', {'code': ctx.helper_source + INSTANCE % (moved, ROOT)})
        if refused(made) or refused(await c('open_graph', {'graph': moved})):
            return
        node = '%s instance:%s' % (text(made).split('ID=')[1].split()[0], ROOT)
        t = text(await c('diff_graph', {}))
        # its name reaches the one in the editor (REVIEW.md SRV-454)
        what = "an instance of the root's graph of two of a name: by its address, as describe_graph gives it"
        ok = '\n+ node ' + node in t and node in text(await c('describe_graph', {}))
        check('diff_graph', what, ok, t)

        beside: ToolArgs = {'graph': NAME + '_beside'}
        made = await c('create_graph', {'name': beside['graph'], 'size_log2': 4})
        if refused(made) or refused(await c('open_graph', beside)):
            return
        file = Path(sbs)
        before, snapshots = file.read_bytes(), sorted(os.listdir(snapshot_folder(NAME)))
        said = "2 open graphs are named '%s': %s in %s, %s in %s. Pass the address" % (NAME, ROOT, sbs, moved, sbs)
        portals: ToolArgs = {'mode': 'portal', 'fanout_at_least': 1}
        asked: dict[str, ToolArgs] = {'diff_graph': {}, 'set_link_display': portals, 'snapshot_graph': {}}
        for tool, args in asked.items():
            r = await c(tool, {**args, 'graph': NAME})
            check(
                tool, 'the name of two graphs, neither in the editor: refused', r.is_error and said in text(r), text(r)
            )
        ok = file.read_bytes() == before and sorted(os.listdir(snapshot_folder(NAME))) == snapshots
        check('set_link_display', 'those refusals save nothing and leave no snapshot', ok, str(snapshots))
    finally:
        await c('close_package', {'graph_or_path': sbs})
        shutil.rmtree(snapshot_folder(NAME), ignore_errors=True)


async def check_each_of_the_two_graphs_in_turn(ctx: Ctx, sbs: str, colour: dict[str, str]) -> None:
    """The three tools on each graph of `colour`, by its address while the other is in the editor, then on the one in
    the editor by its name. `colour` gives each graph's uniform node, by the graph's address."""
    c = ctx.c
    turns = [
        (FOLDER + '/' + NAME, IN_FOLDER, ROOT, ROOT, 'portal'),
        (ROOT, ROOT, IN_FOLDER, IN_FOLDER, 'portal'),
        (NAME, IN_FOLDER, ROOT, IN_FOLDER, 'wire'),
    ]
    for n, (given, address, other, shown, mode) in enumerate(turns):
        how = 'given the name of two graphs, one in the editor' if given == NAME else 'given ' + given
        if refused(await c('open_graph', {'graph': shown})):
            return
        r = await c('snapshot_graph', {'graph': given})
        taken = re.fullmatch(r'snapshot of (\S+) saved: (.+)', text(r).strip())
        ok = taken is not None and taken[1] == address
        check('snapshot_graph', how + ': says which it was taken for', ok, text(r))
        if taken is None:
            return
        params: dict[str, Json] = {'outputcolor': [0.2 * (n + 1), 0.4, 0.6, 1]}
        edit: Ops = [{'op': 'set', 'node': colour[address], 'params': params}]
        r = await c('apply_edits', {'ops': edit, 'graph': given})
        check('apply_edits', how + ': edited', 'applied 1 op(s)' in text(r), text(r))
        # newer than the first and holding the edit: the wrong one to compare with
        others = text(await c('snapshot_graph', {'graph': other})).partition(' saved: ')[2].strip()
        t = text(await c('diff_graph', {'graph': given, 'against': 'latest'}))
        ok = t.startswith('%s (live) vs %s: 0 added, 0 removed, 1 changed line(s)' % (address, taken[2]))
        check('diff_graph', how + ": 'latest' is the snapshot taken for it, not the other's", ok, t)

        before = _in_file(sbs)
        r = await c('set_link_display', {'mode': mode, 'fanout_at_least': 1, 'graph': given})
        said = '1 of 1 selected link(s) changed to %s in %s (of 1 links in the graph)' % (mode, address)
        check('set_link_display', how + ': its link changed', text(r).startswith(said), text(r))
        after = _in_file(sbs)
        portals = {at: after[at][1] for at in after}
        ok = after[other] == before[other] and portals[address] == (mode == 'portal') and 'WARNING' not in text(r)
        check('set_link_display', how + ': the other is as it was in the saved file', ok, str(portals))
        t = text(await c('diff_graph', {'graph': other, 'against': 'latest'}))
        ok = t.startswith('%s (live) vs %s: ' % (other, others)) and t.endswith('No differences.')
        check('set_link_display', how + ': the other is as it was in Designer', ok, t)
        t = text(await c('diff_graph', {'graph': address, 'against': 'latest'}))
        ok = '1 changed line(s)' in t and ('shown as %s' % mode) in t
        check('set_link_display', how + ': its link alone changed in Designer', ok, t)
        t = text(await c('describe_graph', {}))
        ok = t.startswith('graph %s: 2 nodes' % shown)
        check('set_link_display', how + ': the graph the editor showed is back in it', ok, t)
