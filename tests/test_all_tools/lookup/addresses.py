"""A graph given by its address, as Designer writes it (pkg:///mats/wall, pkg://mats/wall) or without the scheme
(mats/wall): of several open graphs with one name, each tool called here reaches the one addressed, whichever is in the
editor."""

import os
import re
import shutil
from textwrap import dedent

from PIL import Image

from test_all_tools.common import Ctx, Ops, check, refs, refused, shown_by_output, snapshot_folder, text

NAME = 'mcp_selftest_addressed'
# a graph of NAME in a folder of the package of the graph %r
IN_A_FOLDER = dedent("""
    folder = SDResourceFolder.sNew(find_graph(%r).getPackage())
    folder.setIdentifier(%r)
    SDSBSCompGraph.sNew(folder).setIdentifier(%r)""")
# in the graph %r, an instance of the graph at each address
INSTANCES = dedent("""
    g = find_graph(%r)
    for address in %r:
        print(g.newInstanceNode(find_graph(address)).getIdentifier())""")
# an instance of the graph at %r in the graph %r, then the first one's package unloaded: it stays loaded, as the instance
# uses it ("designer facts", save's check of a package unloaded while in use)
UNLOADED_IN_USE = dedent("""
    used = find_graph(%r)
    node = find_graph(%r).newInstanceNode(used)
    print(node.getIdentifier(), node_kind(node))
    _PM.unloadUserPackage(used.getPackage())""")
# in the graph %r, the graph that node %r instances, opened in the editor
OPEN_INSTANCED = dedent("""
    _ui_mgr().openResourceInEditor(_node(find_graph(%r), %r).getReferencedResource())""")
# "designer facts": what lets a `/` tell an address from an identifier
SLASHES = dedent("""
    package = find_graph(%r).getPackage()
    for kind in (SDSBSCompGraph, SDSBSFunctionGraph, SDResourceFolder):
        made = kind.sNew(package)
        made.setIdentifier('mcp_selftest_a/b')
        print(kind.__name__, made.getIdentifier())
        made.delete()""")
COLOURS = {'': (255, 0, 0), 'mats/': (0, 255, 0), 'old/': (0, 0, 255)}  # each graph's, by its folder


def _colour_ops(colour: tuple[int, int, int]) -> Ops:
    """A uniform colour into an output."""
    red, green, blue = (channel / 255 for channel in colour)
    return [
        {'op': 'add', 'definition': 'uniform', 'ref': 'colour', 'params': {'outputcolor': [red, green, blue, 1]}},
        *shown_by_output('colour'),
    ]


async def check_a_graph_is_found_by_its_address(ctx: Ctx) -> None:
    """NAME at the root and in the folder mats of a saved package, and in the folder old of another. A graph beside them
    is in the editor."""
    c, beside = ctx.c, {'graph': NAME + '_beside'}
    sbs, other = (os.path.join(ctx.scratch, name + '.sbs') for name in (NAME, NAME + '_other'))
    try:
        code = ctx.helper_source
        for file, name, folder in ((sbs, NAME, 'mats'), (other, beside['graph'], 'old')):
            if refused(await c('create_graph', {'name': name, 'size_log2': 4, 'save_path': file})):
                return
            code += IN_A_FOLDER % (name, folder, NAME)
        r = await c('execute_designer_code', {'code': code + SLASHES % beside['graph']})
        if refused(r):
            return
        t = text(r)
        made = ('SDSBSCompGraph', 'SDSBSFunctionGraph', 'SDResourceFolder')
        ok = all('%s mcp_selftest_a_b\n' % kind in t for kind in made)
        what = "no graph's, function graph's or folder's identifier holds a `/`: Designer makes it a `_`"
        check('designer facts', what, ok, t.strip())
        if refused(await c('open_graph', beside)):
            return

        address = {folder: 'pkg:///%s%s' % (folder, NAME) for folder in COLOURS}
        r = await c('describe_graph', {'graph': NAME})
        said = "3 open graphs are named '%s': %s. Pass the address of the one you mean instead of the name." % (
            NAME,
            ', '.join('%s in %s' % (address[folder], other if folder == 'old/' else sbs) for folder in COLOURS),
        )
        ok = r.is_error and said in text(r)
        check('describe_graph', 'a name several graphs have: refused, with the addresses to pass', ok, text(r))

        edits = {
            folder: text(await c('apply_edits', {'ops': _colour_ops(colour), 'graph': address[folder]}))
            for folder, colour in COLOURS.items()
        }
        nodes = {folder: refs(t)['colour'] for folder, t in edits.items() if 'colour' in refs(t)}
        check('apply_edits', 'graphs of one name edited, each by its address', len(nodes) == 3, str(edits))
        if len(nodes) < 3:
            return

        # each graph holds its own nodes alone, by each way to write its address
        written = {'': [address['']], 'old/': [address['old/']]}
        written['mats/'] = [address['mats/'], 'pkg://mats/' + NAME, 'mats/' + NAME]
        shown = {
            given: text(await c('describe_graph', {'graph': given})) for each in written.values() for given in each
        }
        ok = all(
            shown[given].startswith('graph %s: 2 nodes' % address[folder])
            and nodes[folder] + ' uniform' in shown[given]
            for folder, each in written.items()
            for given in each
        )
        check('describe_graph', 'each way to write an address: its graph, named by its address', ok, str(shown))
        t = text(await c('describe_graph', {'summary': True, 'graph': address['mats/']}))
        check('describe_graph', 'summary by an address', t.startswith('graph %s: 2 nodes' % address['mats/']), t)

        pixels = {}
        for folder in COLOURS:
            out = os.path.join(ctx.scratch, NAME, folder or 'root')
            t = text(await c('export_outputs', {'output_dir': out, 'graph': address[folder]}))
            image = os.path.join(out, 'colour.png')
            pixels[folder] = Image.open(image).convert('RGB').getpixel((0, 0)) if os.path.exists(image) else t
        check('export_outputs', "each address: its graph's colour", pixels == COLOURS, str(pixels))
        t = text(await c('node_stats', {'node_id': nodes['mats/'], 'graph': address['mats/']}))
        check('node_stats', "an address: its graph's node", 'G: min 1.0000' in t, t)

        t = text(await c('designer_status'))
        listed = re.findall(r'(?m)^ +SDSBSCompGraph (.*%s)$' % NAME, t)
        ok = sorted(listed) == sorted(address.values()) and 'SDSBSCompGraph %s\n' % beside['graph'] in t
        check('designer_status', 'graphs of one name listed by their addresses, another by its name', ok, t)

        taken = ''
        for folder in ('mats/', 'old/'):
            taken += text(await c('snapshot_graph', {'graph': address[folder], 'label': 'of_' + folder[:-1]})) + '\n'
        by_address = text(await c('list_snapshots', {'graph': address['old/']}))
        packages = re.findall(r'(?m)-of_(\w+)\.sbs  from (.*)$', by_address)
        ok = packages == [('mats', sbs), ('old', other)]
        check('snapshot_graph', "each address: its graph's package copied", ok, taken + by_address)
        ok = by_address == text(await c('list_snapshots', {'graph': NAME}))
        check('list_snapshots', "an address lists its name's snapshots", ok, by_address)

        for folder in ('mats/', ''):
            opened = text(await c('open_graph', {'graph': address[folder]}))
            t = text(await c('designer_status'))
            ok = 'open graph: SDSBSCompGraph %s in %s\n' % (address[folder], sbs) in t + '\n'
            check('open_graph', 'the address %r: that graph in the editor' % address[folder], ok, opened + t)
        # the root's is in the editor now
        t = text(await c('describe_graph', {'graph': address[''], 'selected': True}))
        ok = t.strip() == 'graph %s: nothing selected in the editor' % address['']
        check('describe_graph', "selected, the address of the editor's graph", ok, t)
        r = await c('describe_graph', {'graph': address['mats/'], 'selected': True})
        ok = r.is_error and 'which is %r, not %r.' % (address[''], address['mats/']) in text(r)
        check('describe_graph', 'selected, the address of another graph of its name: refused', ok, text(r))
        moved: Ops = [{'op': 'move', 'node': nodes['mats/'], 'position': [-300, 0]}]
        t = text(await c('apply_edits', {'ops': moved, 'graph': address['mats/']}))
        check('apply_edits', 'an address, another graph of its name in the editor', 'applied 1 op(s)' in t, t)

        # an instance of one of them, then of each. The name read, given to a tool, reaches the graph instanced, with
        # another one in the editor (REVIEW.md HLP-444). The summary lists them in their addresses' order
        instanced: list[str] = []
        for added in (['mats/'], ['', 'old/']):
            code = ctx.helper_source + INSTANCES % (beside['graph'], [address[folder] for folder in added])
            if refused(await c('execute_designer_code', {'code': code})):
                return
            instanced += added
            t = text(await c('describe_graph', beside))
            read = dict(re.findall(r'(?m)^(\d+) instance:(\S+) @', t))
            what = 'instances of %d of the graphs of one name: ' % len(instanced)
            ok = sorted(read.values()) == sorted(address[folder] for folder in instanced)
            check('describe_graph', what + 'each named by its address', ok, t)
            reached = {name: text(await c('describe_graph', {'graph': name})) for name in read.values()}
            ok = len(reached) == len(instanced)
            ok = ok and all(nodes[folder] + ' uniform' in reached.get(address[folder], '') for folder in instanced)
            check('describe_graph', what + 'the name read reaches the graph instanced', ok, str(reached))
            t = text(await c('describe_graph', {'summary': True, **beside}))
            kinds = ', '.join('1 instance:' + address[folder] for folder in instanced)
            files = ('%s x1 (%s)' % (address[folder], other if folder == 'old/' else sbs) for folder in instanced)
            ok = 'node types (%d): %s\n' % (len(instanced), kinds) in t
            ok = ok and 'dependency graphs (%d): %s\n' % (len(instanced), ', '.join(files)) in t
            check('describe_graph', what + 'the summary names each by its address', ok, t)
        node = next(iter(read))
        t = text(await c('open_graph', {'node_id': node, **beside}))
        ok = 'focused node %s instance:%s' % (node, read[node]) in t
        check('open_graph', 'an instance of one of them, focused: named by its address', ok, t)

        r = await c('describe_graph', {'graph': 'gone/' + NAME})
        ok = r.is_error and "No graph of the open user packages has the address 'gone/%s'." % NAME in text(r)
        check('describe_graph', 'an address no open graph has', ok, text(r))

        t = text(await c('save_package', {'graph_or_path': address['mats/']}))
        check('save_package', "an address: its graph's package", 'saved %s' % sbs in t, t)
        t = text(await c('close_package', {'graph_or_path': address['old/']}))
        check('close_package', "an address: its graph's package", 'closed %s' % other in t, t)
    finally:
        for file in (other, sbs):  # other uses sbs once it holds the instances
            await c('close_package', {'graph_or_path': file})
        shutil.rmtree(snapshot_folder(NAME), ignore_errors=True)


async def check_the_open_graph_of_a_dependency_is_told_from_its_listed_namesake(ctx: Ctx) -> None:
    """designer_status with a graph in the editor, opened from its instance, whose package is loaded only as a dependency,
    while a graph of a listed package has its name, which reaches that one (REVIEW.md SRV-451)."""
    c, name, host = ctx.c, 'mcp_selftest_dependency', 'mcp_selftest_dependency_host'
    sbs = os.path.join(ctx.scratch, name + '.sbs')
    try:
        for built in (
            await c('create_graph', {'name': name, 'size_log2': 4, 'save_path': sbs}),
            await c('create_graph', {'name': host, 'size_log2': 4}),
        ):
            if refused(built):
                return
        code = ctx.helper_source + UNLOADED_IN_USE % (name, host) + IN_A_FOLDER % (host, 'mats', name)
        made = await c('execute_designer_code', {'code': code})
        if refused(made):
            return
        node, kind = text(made).split()[:2]
        what = 'an instance of an open graph whose name no other has: named by it'
        check('describe_graph', what, kind == 'instance:' + name, text(made))
        code = ctx.helper_source + OPEN_INSTANCED % (host, node)
        if refused(await c('execute_designer_code', {'code': code})):
            return
        t = text(await c('designer_status'))
        ok = t.strip().endswith('\nopen graph: SDSBSCompGraph pkg:///%s in %s' % (name, sbs))
        ok = (
            ok
            and 'package: %s\n' % sbs not in t
            and re.search(r'(?m)^ +SDSBSCompGraph (\S+/)?%s$' % name, t) is not None
        )
        what = 'the open graph of a package loaded only as a dependency: its address, as a listed graph has its name'
        check('designer_status', what, ok, t)
    finally:
        await c('open_graph', {'graph': host})  # the editor's graph keeps its package loaded
        await c('close_package', {'graph_or_path': host})
        await c('close_package', {'graph_or_path': sbs})
