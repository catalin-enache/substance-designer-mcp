"""Saving and closing: save_package, close_package, snapshots of a saved package, diff against a .sbs, copied
bitmaps."""

import os
import re
from textwrap import dedent
from typing import cast

from test_all_tools.common import (
    GRAPH_IN_EDITOR,
    GRAPH_OF,
    TEST_GRAPH,
    Ctx,
    added_id,
    check,
    graph_in_editor,
    libs,
    positions,
    skip,
    text,
)
from test_all_tools.save.in_use import used_by_another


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
    await check_close_package_closes_a_never_saved_package_as_it_is(ctx)
    await check_close_package_closes_a_saved_package_by_its_file(ctx)
    await check_close_package_closes_the_editors_graph(ctx)
    await check_close_package_refuses_a_package_in_use(ctx)
    await check_undo_edits_takes_a_close_back(ctx)
    await check_close_package_refuses_a_library_package(ctx)
    await check_a_package_unloaded_while_in_use_stays_loaded(ctx)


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
    unload = dedent("""\
        import sd
        pm = sd.getContext().getSDApplication().getPackageMgr()
        pm.unloadUserPackage([p for p in pm.getUserPackages() if p.getFilePath() == %r][0])
    """)
    t = text(await c('execute_designer_code', {'code': unload % dep_sbs + package_loaded(dep_sbs)}))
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
