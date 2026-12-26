"""Opening, saving and closing: open_package (opening.py), save_package, close_package, snapshots of a saved package,
diff against a .sbs, copied bitmaps."""

import os
import re
from textwrap import dedent
from typing import cast

from test_all_tools.common import (
    GRAPH_IN_EDITOR,
    GRAPH_OF,
    TEST_GRAPH,
    Ctx,
    Ops,
    added_id,
    chained_packages,
    check,
    designer_script,
    graph_in_editor,
    libs,
    opened_again,
    positions,
    refs,
    refused,
    skip,
    text,
)
from test_all_tools.save.in_use import used_by_another
from test_all_tools.save.opening import (
    LIBRARY_FILE,
    UNLOAD,
    check_a_copy_of_an_open_file_opens_beside_it,
    check_open_package_leaves_a_file_open_already_as_it_is,
    check_open_package_names_the_files_that_are_gone,
    check_open_package_of_one_loaded_for_another_says_so,
    check_open_package_opens_a_file_and_names_its_graphs,
    check_open_package_refuses_a_library_package,
    check_open_package_refuses_what_isnt_a_package_it_can_read,
)


async def run(ctx: Ctx) -> None:
    c, scratch, G, clouds, png = ctx.c, ctx.scratch, ctx.G, ctx.clouds, ctx.png
    # --- save (export and render: render/checks.py)
    sbs = os.path.join(scratch, TEST_GRAPH + '.sbs')
    t = text(await c('save_package', {'graph_or_path': TEST_GRAPH, 'save_as': sbs}))
    check('save_package', 'save as', os.path.exists(sbs), t)
    r_ = await c('save_package', {'graph_or_path': TEST_GRAPH})
    t = text(r_)
    check('save_package', 'save in place', not r_.is_error and 'saved %s' % sbs in t, t)
    t = text(await c('save_package', {'graph_or_path': sbs}))
    check('save_package', 'by file path', 'saved %s' % sbs in t, t)
    state = package_state(TEST_GRAPH)
    before = text(await c('execute_designer_code', {'code': state}))
    snap_path = text(await c('snapshot_graph', {'label': 'state check', **G})).split('saved: ', 1)[1].strip()
    after = text(await c('execute_designer_code', {'code': state}))
    check(
        'snapshot_graph',
        "leaves the package's file and saved state alone",
        'STATE=%s False' % sbs in before and before == after,
        before + after,
    )
    # a saved package's snapshot is Designer's exact copy, UID included: the notes tell it apart by file
    # (REVIEW.md SRV-42, Option 1b; the unsaved case: layout/checks.py). Loaded and unloaded in one call
    t = text(
        await c(
            'execute_designer_code',
            {
                'code': GRAPH_OF % TEST_GRAPH
                + dedent("""\
                    pm = sd.getContext().getSDApplication().getPackageMgr()
                    snap = pm.loadUserPackage(%r)
                    try:
                        print('SNAPSHOT_UID_SAME=%%s' %% (snap.getUID() == g.getPackage().getUID()))
                    finally:
                        pm.unloadUserPackage(snap)""")
                % snap_path
            },
        )
    )
    check('snapshot_graph', "a saved package's snapshot keeps its UID", 'SNAPSHOT_UID_SAME=True' in t, t.strip()[-150:])
    xs = positions(text(await c('describe_graph', G)))
    await c(
        'apply_edits', {'ops': [{'op': 'move', 'node': clouds, 'position': [xs[clouds][0] + 50, xs[clouds][1]]}], **G}
    )
    t = text(await c('diff_graph', {'against': sbs, 'show_positions': True, **G}))
    check(
        'diff_graph',
        'against a .sbs path, with positions',
        '1 node(s) moved' in t and '~ node %s' % clouds in t and 'moved' in t,
        t,
    )
    await c('apply_edits', {'ops': [{'op': 'move', 'node': clouds, 'position': list(xs[clouds])}], **G})
    t = text(
        await c('apply_edits', {'ops': [{'op': 'bitmap', 'path': png, 'embed': 'copy', 'name': 'selftest_copy'}], **G})
    )
    copied = re.search(r'selftest_copy \(copy\): (.*)', t)
    check(
        'apply_edits',
        'bitmap: copy into <package>.resources, named',
        copied is not None
        and os.path.isfile(copied.group(1))
        and os.path.dirname(copied.group(1)) == os.path.join(scratch, TEST_GRAPH + '.resources')
        and os.path.basename(copied.group(1)).startswith('XXXXXX-'),
        t,
    )
    copied_node = added_id(t)
    # a snapshot keeps copied bitmaps reachable (REVIEW.md SRV-3): every bitmap file the
    # snapshot's .sbs points to exists, relative to the snapshot or absolute
    snap = text(await c('snapshot_graph', {'label': 'with copied bitmap', **G})).split('saved: ', 1)[1].strip()
    import xml.etree.ElementTree as ET

    refs = [
        cast(str, f.get('v'))
        for r in ET.parse(snap).getroot().iter('resource')
        if r.find('filepath') is not None
        for f in [cast(ET.Element, r.find('filepath'))]
    ]
    missing = [r for r in refs if not os.path.isfile(os.path.join(os.path.dirname(snap), r))]
    check(
        'snapshot_graph',
        'copied bitmaps stay reachable',
        any('selftest_copy' in r or 'XXXXXX-' in r for r in refs) and not missing,
        'refs %s, missing %s' % (refs, missing),
    )
    await c('apply_edits', {'ops': [{'op': 'delete', 'node': copied_node}], **G})
    await check_nothing_is_saved_into_the_library_folder(ctx)
    await check_close_package_closes_a_never_saved_package_as_it_is(ctx)
    await check_close_package_closes_a_saved_package_by_its_file(ctx)
    await check_close_package_closes_the_editors_graph(ctx)
    await check_close_package_refuses_a_package_in_use(ctx)
    await check_close_package_refuses_a_package_used_through_another(ctx)
    await check_undo_edits_takes_a_close_back(ctx)
    await check_close_package_refuses_a_library_package(ctx)
    await check_a_package_unloaded_while_in_use_stays_loaded(ctx)
    await check_save_package_names_a_call_the_file_loses(ctx)
    await check_open_package_opens_a_file_and_names_its_graphs(ctx)
    await check_open_package_leaves_a_file_open_already_as_it_is(ctx)
    await check_open_package_of_one_loaded_for_another_says_so(ctx)
    await check_open_package_refuses_what_isnt_a_package_it_can_read(ctx)
    await check_open_package_refuses_a_library_package(ctx)
    await check_open_package_names_the_files_that_are_gone(ctx)
    await check_a_copy_of_an_open_file_opens_beside_it(ctx)


def package_state(graph: str) -> str:
    """The code printing the file of the package of `graph`, and whether it has unsaved changes."""
    return GRAPH_OF % graph + dedent("""\
        p = g.getPackage()
        print('STATE=%s %s' % (p.getFilePath(), p.isModified()))""")


def package_loaded(sbs: str) -> str:
    """The code printing whether the package of the file `sbs` is a user package (USER) and loaded at all (LOADED)."""
    return dedent("""\
        import sd
        pm = sd.getContext().getSDApplication().getPackageMgr()
        print('USER=%%s' %% any(p.getFilePath() == %r for p in pm.getUserPackages()))
        print('LOADED=%%s' %% any(p.getFilePath() == %r for p in pm.getPackages()))""") % (sbs, sbs)


def not_found(t: str, graph: str) -> bool:
    """Whether describe_graph's answer `t` says that no open package holds `graph`."""
    return 'Graph %r not found in open user packages' % graph in t


# With the helpers: save_package of the graph %r, then create_graph of the name %r, to the path %r, with a package manager
# that saves nothing. REFUSED= and how many refused
DRY_RUN = dedent("""
    class SavesNothing:
        def __getattr__(self, name):
            return getattr(manager, name)
        def savePackageAs(self, package, path):
            print('WOULD SAVE', path)
    manager, _PM = _PM, SavesNothing()
    refused = 0
    for call, name in ((save_package, %r), (create_graph, %r)):
        try:
            call(name, %r)
        except RuntimeError as e:
            refused += "the folder of Designer's library" in str(e)
    print('REFUSED=%%d' %% refused)""")


async def check_nothing_is_saved_into_the_library_folder(ctx: Ctx) -> None:
    """save_package's save_as and create_graph's save_path refuse a path in Designer's library folder, where they would
    replace a file of Designer's own (REVIEW.md HLP-455). The name asked for isn't there, and the tools are called only
    once the helpers refused it with a package manager that saves nothing: no run writes in that folder."""
    c, name = ctx.c, 'mcp_selftest_not_in_the_library'
    r = await c('execute_designer_code', {'code': ctx.helper_source + LIBRARY_FILE % (name + '.sbs')})
    found = re.search('LIBRARY=(.*)', text(r))
    if found is None or not os.path.isdir(os.path.dirname(found[1])) or os.path.exists(found[1]):
        check('save_package', 'a free name in the library folder, for the checks of its refusal', False, text(r))
        return
    path = found[1]
    t = text(await c('execute_designer_code', {'code': ctx.helper_source + DRY_RUN % (TEST_GRAPH, name, path)}))
    if 'REFUSED=2' not in t or 'WOULD SAVE' in t:
        check('save_package', "a path in Designer's library folder is refused in a dry run", False, t)
        return
    for tool, args, refusal in (
        ('save_package', {'graph_or_path': TEST_GRAPH, 'save_as': path}, "the package wasn't saved"),
        ('create_graph', {'name': name, 'save_path': path}, 'no graph was created'),
    ):
        r = await c(tool, args)
        said = "%s is in the folder of Designer's library, so %s. Give a path outside it." % (path, refusal)
        ok = r.is_error and said in text(r) and not os.path.exists(path)
        check(tool, "refuses a path in Designer's library folder, writing nothing", ok, text(r))
    t = text(await c('describe_graph', {'graph': name}))
    check('create_graph', "a path in Designer's library folder: no graph is left", not_found(t, name), t)


async def check_close_package_closes_a_never_saved_package_as_it_is(ctx: Ctx) -> None:
    """A package never saved, with an edit, is closed with no dialog and no save, and the result says all of it was
    dropped. Its graph is no longer found."""
    c, name = ctx.c, TEST_GRAPH + '_close_unsaved'
    await c('create_graph', {'name': name, 'size_log2': 4})
    await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'uniform', 'ref': 'u'}], 'graph': name})
    r_ = await c('close_package', {'graph_or_path': name})
    said = 'closed a never-saved package holding %r (UID ' % name
    check(
        'close_package',
        'closes a never-saved package with unsaved changes, saying all of it was dropped',
        not r_.is_error and said in text(r_) and 'dropping all of it, as it had no file' in text(r_),
        text(r_),
    )
    t = text(await c('describe_graph', {'graph': name}))
    check('close_package', "a closed package's graph is no longer found", not_found(t, name), t)


async def check_close_package_closes_a_saved_package_by_its_file(ctx: Ctx) -> None:
    """A saved package named by its file is closed as it is: its unsaved change is dropped, and its file stays as it was
    saved. Copies of one file, which a close takes together, are covered by the unit tests (test_close_package.py)."""
    c, name = ctx.c, TEST_GRAPH + '_close_saved'
    sbs = os.path.join(ctx.scratch, name + '.sbs')
    await c('create_graph', {'name': name, 'size_log2': 4, 'save_path': sbs})
    with open(sbs, 'rb') as f:
        saved = f.read()
    await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'uniform', 'ref': 'u'}], 'graph': name})
    r_ = await c('close_package', {'graph_or_path': sbs})
    check(
        'close_package',
        'closes a saved package by its file, saying its unsaved changes were dropped',
        not r_.is_error and text(r_).strip() == 'closed %s, dropping its unsaved changes' % sbs,
        text(r_),
    )
    with open(sbs, 'rb') as f:
        check('close_package', 'leaves the file as it was saved', f.read() == saved)
    t = text(await c('describe_graph', {'graph': name}))
    check('close_package', 'the package closed by its file is no longer found', not_found(t, name), t)


async def check_close_package_closes_the_editors_graph(ctx: Ctx) -> None:
    """With no package named, the package of the graph in the editor is closed. The result says so, the editor shows no
    graph afterwards, and a later edit and compute in another graph work (12 of 12, measured 2026-12-11). The close
    comes only once the editor shows the check's own graph, never another one (REVIEW.md TST-1336). The self-test graph
    is opened in the editor again at the end."""
    c, G, name = ctx.c, ctx.G, TEST_GRAPH + '_close_editor'
    what = "with no package named, closes the editor's graph and says so"
    await c('create_graph', {'name': name, 'size_log2': 4})
    try:
        await c('open_graph', {'graph': name})
        shown = await graph_in_editor(c)
        if shown != name:
            check('close_package', what, False, 'not closed, as the editor shows another graph: %r' % shown)
            return
        r_ = await c('close_package', {})
        check(
            'close_package',
            what,
            not r_.is_error
            and "the graph in Designer's editor, %s, was closed: the editor shows no graph now" % name in text(r_),
            text(r_),
        )
        t = text(await c('execute_designer_code', {'code': GRAPH_IN_EDITOR}))
        check('close_package', 'the editor shows no graph afterwards', 'CURRENT=\n' in t + '\n', t.strip())
        edited = await c(
            'apply_edits',
            {'ops': [{'op': 'add', 'definition': 'uniform', 'ref': 'u'}, {'op': 'delete', 'node': 'u'}], **G},
        )
        stats = await c('node_stats', {'node_id': ctx.clouds, **G})
        check(
            'close_package',
            'then an edit and a compute in another graph work',
            not edited.is_error and not stats.is_error and 'mean' in text(stats),
            text(edited)[-100:] + ' / ' + text(stats)[-100:],
        )
    finally:
        await c('open_graph', G)


async def check_close_package_refuses_a_package_in_use(ctx: Ctx) -> None:
    """A package another open package uses, saved or never saved, is refused, naming the package that uses it, and stays
    a user package: closed, it would stay loaded as that package's dependency, outside the user packages (REVIEW.md
    HLP-391, HLP-394; the user's decision, 2026-12-11). Once the package using it is closed, it closes. A never-saved
    package in use is the user's main case, a scratch build (REVIEW.md TST-1343)."""
    c = ctx.c
    for saved, kind, dropped in (
        (True, 'saved', 'which had no unsaved changes'),
        (False, 'never-saved', 'dropping all of it, as it had no file'),
    ):
        named = kind.replace('-', '_')
        dep, host = TEST_GRAPH + '_close_dep_' + named, TEST_GRAPH + '_close_host_' + named
        dep_sbs, host_sbs, _ = await used_by_another(ctx, dep, host, saved)
        dep_named = dep_sbs or 'a never-saved package holding %r (UID ' % dep
        host_named = host_sbs or 'a never-saved package holding %r (UID ' % host
        r_ = await c('close_package', {'graph_or_path': dep})
        t = text(r_)
        check(
            'close_package',
            'refuses a %s package another uses, naming the one using it' % kind,
            r_.is_error
            and 'RuntimeError: ' + dep_named in t
            and ' is used by ' + host_named in t
            and "so it wasn't closed" in t,
            t[-300:],
        )
        t = text(await c('describe_graph', {'graph': dep}))
        check('close_package', 'the %s package refused stays a user package' % kind, not not_found(t, dep), t[-150:])
        await c('close_package', {'graph_or_path': host})
        r_ = await c('close_package', {'graph_or_path': dep})
        t = text(r_).strip()
        check(
            'close_package',
            'once the package using it is closed, the %s package closes' % kind,
            not r_.is_error and t.startswith('closed ' + dep_named) and t.endswith(dropped),
            t,
        )


async def check_close_package_refuses_a_package_used_through_another(ctx: Ctx) -> None:
    """host uses mid, which uses dep. With mid loaded only for host, dep closed would stay loaded too, so it is refused,
    naming host, the package that can be closed (REVIEW.md SRV-463)."""
    c = ctx.c
    files = await chained_packages(ctx, *(TEST_GRAPH + '_chain_' + part for part in ('dep', 'mid', 'host')))
    if not files:
        return
    dep, mid, host = files
    for file in (host, mid):
        if refused(await c('close_package', {'graph_or_path': file})):
            return
    if refused(await c('open_package', {'path': host})):
        return
    r = await c('close_package', {'graph_or_path': dep})
    ok = r.is_error and "%s is used by %s, so it wasn't closed." % (dep, host) in text(r)
    check('close_package', 'refuses a package used through one loaded only for the open one', ok, text(r))
    if refused(await c('close_package', {'graph_or_path': host})):
        return
    t = text(await c('close_package', {'graph_or_path': dep})).strip()
    ok = t == 'closed %s, which had no unsaved changes' % dep
    check('close_package', 'then, with the open one closed, closes it', ok, t)


async def check_undo_edits_takes_a_close_back(ctx: Ctx) -> None:
    """The close is one undo step of the call's own: undo_edits takes it back alone, and the package comes back with
    its file, with no unsaved changes."""
    c, name = ctx.c, TEST_GRAPH + '_close_undo'
    sbs = os.path.join(ctx.scratch, name + '.sbs')
    await c('create_graph', {'name': name, 'size_log2': 4, 'save_path': sbs})
    closed = await c('close_package', {'graph_or_path': name})
    if closed.is_error:
        # undo_edits would take back an earlier call instead
        check('undo_edits', 'takes a close back as one step', False, 'not closed: ' + text(closed))
        return
    r_ = await c('undo_edits', {})
    t = text(await c('execute_designer_code', {'code': package_state(name)}))
    check(
        'undo_edits',
        'takes a close back as one step, the package with its file and no unsaved changes',
        not r_.is_error
        and text(r_).startswith("Undid 1 step, newest first: 'Claude: close package")
        and 'STATE=%s False' % sbs in t,
        text(r_)[-200:] + ' / ' + t.strip()[-120:],
    )


async def check_close_package_refuses_a_library_package(ctx: Ctx) -> None:
    """A package of Designer's library is refused, by its file, and stays open. The preparation's clouds_2 node loaded
    one. Only in a Designer the self-test started: a close that wasn't refused would close a library package the user
    may use."""
    c = ctx.c
    if ctx.was_running:
        skip('close_package', 'refuses a library package', 'a close not refused would close it in your Designer')
        return
    what = 'refuses a library package, which stays open'
    loaded, said = await libs(c)
    if not loaded:
        # no file would take the editor's graph, the self-test's (REVIEW.md TST-1337)
        check('close_package', what, False, 'not closed, as no library package is loaded: ' + said)
        return
    library = loaded[0]
    r_ = await c('close_package', {'graph_or_path': library})
    after, _ = await libs(c)
    check(
        'close_package',
        what,
        r_.is_error
        and "%s belongs to Designer's library; not closing it" % library in text(r_)
        and library in (after or []),
        text(r_)[-200:],
    )


async def check_a_package_unloaded_while_in_use_stays_loaded(ctx: Ctx) -> None:
    """ "designer facts": a saved package unloaded (unloadUserPackage) while another uses it leaves the user packages but
    stays loaded, and the nodes using it compute again as before: at the host's new size, with the same means
    (REVIEW.md TST-1346). This is why close_package refuses a package in use (GUIDE.md, Packages and files). Its
    graph's name doesn't find it while that graph isn't in the editor. Its graph, opened from the instance, then shows in the editor, and
    close_package with no package named refuses it, closing nothing (REVIEW.md HLP-392). The self-test graph is opened
    in the editor again, and the check closes the package using it: the package unloaded leaves getPackages() then,
    the control of its staying loaded (REVIEW.md HLP-394)."""
    c, G, dep, host = ctx.c, ctx.G, TEST_GRAPH + '_unloaded_dep', TEST_GRAPH + '_unloaded_host'
    dep_sbs, _, instance = await used_by_another(ctx, dep, host)
    before = text(await c('node_stats', {'node_id': instance, 'graph': host}))
    t = text(await c('execute_designer_code', {'code': UNLOAD % dep_sbs + '\n' + package_loaded(dep_sbs)}))
    # a new size makes the instance compute again: a second read alone gives the same output, computed or not
    await c('set_graph_size', {'graph': host, 'size_log2': 5})
    after = text(await c('node_stats', {'node_id': instance, 'graph': host}))
    check(
        'designer facts',
        'a package unloaded while another uses it leaves the user packages but stays loaded',
        'USER=False' in t and 'LOADED=True' in t,
        t.strip()[-120:],
    )
    t = text(await c('describe_graph', {'graph': dep}))
    check(
        'describe_graph',
        "a package unloaded while in use isn't found by its graph's name, while that graph isn't in the editor",
        not_found(t, dep),
        t,
    )
    means = re.findall(r'mean ([0-9.]+)', before)
    check(
        'designer facts',
        "the nodes using a package unloaded while in use compute again at the host's new size, with the same means",
        '16x16' in before and '32x32' in after and bool(means) and re.findall(r'mean ([0-9.]+)', after) == means,
        before[-120:] + ' / ' + after[-120:],
    )
    what = 'refuses a package only loaded as a dependency, open in the editor, closing nothing'
    try:
        opened = GRAPH_OF % host + dedent("""\
            sd.getContext().getSDApplication().getUIMgr().openResourceInEditor(g.getNodeFromId(%r).getReferencedResource())
        """)
        await c('execute_designer_code', {'code': opened % instance})
        shown = await graph_in_editor(c)
        if shown != dep:
            check('close_package', what, False, 'not closed, as the editor shows another graph: %r' % shown)
            return
        r_ = await c('close_package', {})
        shown = await graph_in_editor(c)
        check(
            'close_package',
            what,
            r_.is_error
            and "%s isn't one of the open user packages, so nothing was closed" % dep_sbs in text(r_)
            and shown == dep,
            text(r_)[-200:] + ' / the editor shows %r' % shown,
        )
    finally:
        await c('open_graph', G)
    # the control of LOADED: once the package using it is closed, the editor back on the self-test graph, it goes
    r_ = await c('close_package', {'graph_or_path': host})
    t = text(await c('execute_designer_code', {'code': package_loaded(dep_sbs)}))
    check(
        'designer facts',
        'a package unloaded while in use leaves getPackages() once the package using it is closed',
        not r_.is_error and 'LOADED=False' in t,
        text(r_)[-120:] + ' / ' + t.strip()[-60:],
    )


async def check_save_package_names_a_call_the_file_loses(ctx: Ctx) -> None:
    """A graph's own $outputsize calling a function graph, put back by the rollback of a failed call: it computes, and
    the next save loses its call. save_package says so. Done as GUIDE.md says to keep it (Input values and function
    graphs), the graph computes the same once the package is closed and opened again, without the node made for it too
    (REVIEW.md HLP-439, HLP-442)."""
    c, name = ctx.c, 'mcp_selftest_lost_call'
    path, graph = os.path.join(ctx.scratch, name + '.sbs'), {'graph': name}
    script = 'shared/graph_parameter_function'
    if refused(await designer_script(c, script, identifier=name, path=path, called='size')):
        return
    ops: Ops = [
        {'op': 'add', 'definition': 'uniform', 'ref': 'seen'},
        {'op': 'add', 'definition': 'uniform', 'ref': 'kept'},
    ]
    added = await c('apply_edits', {'ops': ops, **graph})
    if refused(added):
        return
    seen, kept = (refs(text(added))[ref] for ref in ('seen', 'kept'))

    async def save_says() -> list[str]:
        return text(await c('save_package', {'graph_or_path': path})).splitlines()

    async def computes() -> str:
        """The first line of node_stats on `seen`, once the package is closed and opened again, or why it wasn't."""
        said = await opened_again(c, path)
        return said or text(await c('node_stats', {'node_id': seen, **graph})).splitlines()[0]

    good = await save_says()
    check('save_package', 'a call saved right: only the file is said', good == ['saved ' + path], str(good))
    fails: Ops = [
        {'op': 'set', 'node': 'graph', 'params': {'$outputsize': [5, 5]}},
        {'op': 'connect', 'from': seen, 'to': seen, 'input': 'nope'},
    ]
    r = await c('apply_edits', {'ops': fails, **graph})
    lines = await save_says()
    lost = 'WARNING: opened again, this file loses these calls of function graphs: %s.$outputsize calls size. ' % name
    ok = r.is_error and len(lines) == 2 and lines[1].startswith(lost)
    check('save_package', 'names a call the file loses, after a rollback', ok, '%s | %s' % (text(r), lines))
    calls = {'node_id': kept, 'parameter': 'outputcolor', 'expression': 'float4(float2(size()) / 8, 0, 1)', **graph}
    if refused(await c('set_function', calls)):
        return
    said, t = await save_says(), await computes()
    ok = said == ['saved ' + path] and ' 8x8 ' in t
    check(
        'save_package',
        'done as GUIDE.md says, the call is saved: opened again, the graph computes the same',
        ok,
        '%s | %s' % (said, t),
    )
    if refused(await c('apply_edits', {'ops': [{'op': 'delete', 'node': kept}], **graph})):
        return
    said, t = await save_says(), await computes()
    ok = said == ['saved ' + path] and ' 8x8 ' in t
    check('save_package', 'the node made for it deleted then, the call is still saved', ok, '%s | %s' % (said, t))
