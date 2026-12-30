"""open_package: what it opens, refuses and leaves as it is, and the Designer behaviour it relies on, for the save category
(checks.py)."""

import os
import re
import shutil
from textwrap import dedent

from PIL import Image

from test_all_tools.common import (
    BY_A_SCRIPT,
    IN_A_FOLDER,
    TEST_GRAPH,
    Ctx,
    Ops,
    call_failed,
    chained_packages,
    check,
    graph_in_editor,
    packages_open,
    refs,
    refused,
    saved_and_closed,
    shown_by_output,
    skip,
    text,
)

# What loadUserPackage gives, passed the option %s, for each of the files %r
LOAD = dedent("""
    import sd
    manager = sd.getContext().getSDApplication().getPackageMgr()
    print('LOADED', [manager.loadUserPackage(path%s) for path in %r])""")
# FOUND and the file of the package Designer gives for the file %r
FOUND = dedent("""
    import sd
    p = sd.getContext().getSDApplication().getPackageMgr().getUserPackageFromFilePath(%r)
    print('FOUND', p and p.getFilePath())""")
# GIVEN and the file of the package Designer gives for each package that the loaded one of the file %r uses
GIVEN = dedent("""
    import sd
    for p in sd.getContext().getSDApplication().getPackageMgr().getPackages():
        if p.getFilePath() == %r:
            print('GIVEN', [d.getPackage() and d.getPackage().getFilePath() for d in p.getDependencies()])""")
# In the open package of the file %r, a node added to its graph
ADD_A_NODE = dedent("""
    _graph_at(next(p for p in _PM.getUserPackages() if p.getFilePath() == %r), %r).newNode('sbs::compositing::blur')""")

# The open package of the file %r unloaded, as close_package does it, but in use too
UNLOAD = dedent("""
    import sd
    manager = sd.getContext().getSDApplication().getPackageMgr()
    manager.unloadUserPackage(next(p for p in manager.getUserPackages() if p.getFilePath() == %r))""")
# With the helpers: LIBRARY= and the path of the file %r in the folder of Designer's library
LIBRARY_FILE = dedent("""
    print('LIBRARY=' + os.path.join(_APP.getPath(SDApplicationPath.DefaultResourcesDir), 'packages', %r))""")
A_BLUR: Ops = [{'op': 'add', 'definition': 'blur'}]

# For the open packages whose file is one of %r: UIDS, their count and the count of their UIDs, then the outputs of the
# graph %r of each exported to the folder <its file>_maps
EXPORT_EACH = dedent("""
    opened = [p for p in _PM.getUserPackages() if p.getFilePath() in %r]
    print('UIDS', len(opened), len({p.getUID() for p in opened}))
    for p in opened:
        export_outputs(_graph_at(p, %r), p.getFilePath() + '_maps')""")


async def check_open_package_opens_a_file_and_names_its_graphs(ctx: Ctx) -> None:
    """The graphs of the file, one of them in a folder, are named with their addresses, which a tool then takes. The
    graph in the editor stays the one it was, and undo_edits takes the open back."""
    c, name = ctx.c, TEST_GRAPH + '_opened'
    sbs = os.path.join(ctx.scratch, name + '.sbs')
    if refused(await c('create_graph', {'name': name, 'size_log2': 4, 'save_path': sbs})):
        return
    if refused(
        await c('execute_designer_code', {'code': ctx.helper_source + IN_A_FOLDER % (name, 'mats', name + '_brick')})
    ):
        return
    if not await saved_and_closed(c, sbs):
        return
    shown = name + '_shown'
    for tool, args in (('create_graph', {'name': shown}), ('open_graph', {'graph': shown})):
        if refused(await c(tool, args)):
            return
    r = await c('open_package', {'path': sbs})
    want = ['opened ' + sbs, 'graph %s: pkg:///%s' % (name, name)]
    want.append('graph %s_brick: pkg:///mats/%s_brick' % (name, name))
    check('open_package', 'opens a file, its graphs named with their addresses', text(r).splitlines() == want, text(r))
    t = text(await c('describe_graph', {'graph': 'pkg:///mats/%s_brick' % name}))
    check('open_package', 'a graph it named is found by its address', t.startswith('graph %s_brick: 0 nodes' % name), t)
    now = await graph_in_editor(c)
    check('open_package', 'the editor keeps the graph it shows', now == shown, '%s, then %s' % (shown, now))
    if r.is_error:
        return  # undo_edits would take back an earlier call instead
    t = text(await c('undo_edits', {}))
    left = await packages_open(c, sbs)
    ok = t.startswith("Undid 1 step, newest first: 'Claude: open package ") and not left
    check('undo_edits', 'takes an open back as one step, the package closed', ok, '%s | %s' % (t, left))


async def check_open_package_leaves_a_file_open_already_as_it_is(ctx: Ctx) -> None:
    """A file open with an unsaved change, asked for by its path, through a link and in another case: it stays open once,
    with its change, and with no undo step made. Then the Designer fact behind the option open_package passes:
    loadUserPackage as Designer defaults it reloads such a package, dropping the change, with no dialog and no error.
    Last, its file is gone: that is said, without the advice to close it (REVIEW.md HLP-453). Designer then gives that
    package for any path without a file, and one asked for is still refused."""
    c, name = ctx.c, TEST_GRAPH + '_open_already'
    folder = os.path.join(ctx.scratch, name)
    os.mkdir(folder)
    sbs, link = os.path.join(folder, name + '.sbs'), os.path.join(ctx.scratch, name + '_link')
    if refused(await c('create_graph', {'name': name, 'size_log2': 4, 'save_path': sbs})):
        return
    if refused(await c('close_package', {'graph_or_path': sbs})) or refused(await c('open_package', {'path': sbs})):
        return
    ways = {'its path': sbs}
    try:
        os.symlink(folder, link)
        ways['a link'] = os.path.join(link, name + '.sbs')
    except OSError as e:  # Windows without the right to make one
        skip('open_package', 'open already, by a link', str(e))
    other_case = os.path.join(folder, name.upper() + '.sbs')
    if os.path.exists(other_case):
        ways['another case'] = other_case
    else:
        skip('open_package', 'open already, by another case', 'the file system tells the cases apart')
    again = "Its file wasn't read again: to go back to what the file holds, close_package it, then open it again."
    graph = 'graph %s: pkg:///%s' % (name, name)
    said = text(await c('open_package', {'path': sbs})).splitlines()
    ok = said == ['%s is open already. %s' % (sbs, again), graph]
    check('open_package', 'a file open already, unchanged: said, not opened twice', ok, str(said))
    if refused(await c('apply_edits', {'ops': A_BLUR, 'graph': name})):
        return
    changed = ['%s [1] True' % sbs]
    for way, path in ways.items():
        said = text(await c('open_package', {'path': path})).splitlines()
        now = await packages_open(c, sbs, path)
        ok = said == ['%s is open already, with unsaved changes. %s' % (sbs, again), graph] and now == changed
        check(
            'open_package', 'open already with unsaved changes, by %s: they are kept' % way, ok, '%s %s' % (said, now)
        )
    t = text(await c('undo_edits', {}))
    now = await packages_open(c, sbs)
    ok = t.startswith('Undid 1 step, newest first: ') and 'open package' not in t and now[0].startswith(sbs + ' [0]')
    check(
        'open_package', 'open already: no undo step, undo_edits takes back the call before it', ok, '%s %s' % (t, now)
    )
    if refused(await c('apply_edits', {'ops': A_BLUR, 'graph': name})):
        return
    for option, want, does in (
        (', reloadIfModified=False', changed, 'keeps them'),
        ('', ['%s [0] False' % sbs], 'drops them, raising nothing'),
    ):
        r = await c('execute_designer_code', {'code': LOAD % (option, [sbs])})
        now = await packages_open(c, sbs)
        what = 'loadUserPackage(path%s) of a file open with unsaved changes %s' % (option, does)
        check('designer facts', what, not call_failed(r) and now == want, '%s | %s' % (text(r), now))
    os.remove(sbs)
    said = text(await c('open_package', {'path': sbs})).splitlines()
    ok = said == ['%s is open already. There is no file there any more.' % sbs, graph]
    check('open_package', 'open already, its file gone since: said, with no advice to close it', ok, str(said))
    other = os.path.join(ctx.scratch, name + '_never.sbs')
    found = text(await c('execute_designer_code', {'code': FOUND % other}))
    what = 'getUserPackageFromFilePath of a path with no file gives an open package whose file is gone'
    check('designer facts', what, 'FOUND ' + sbs in found, found)
    r = await c('open_package', {'path': other})
    ok = r.is_error and 'There is no file %s, so nothing was opened.' % other in text(r)
    check('open_package', "refuses no such file, while an open package's file is gone", ok, text(r))
    # left open, Designer would give it for the missing file of a later check
    t = text(await c('close_package', {'graph_or_path': sbs}))
    left = await packages_open(c, sbs)
    ok = t.splitlines() == ['closed %s, dropping all of it, as its file is gone' % sbs] and not left
    check('close_package', 'closes a package whose file is gone, which it says', ok, t)


async def check_open_package_of_one_loaded_for_another_says_so(ctx: Ctx) -> None:
    """A package that Designer loaded only for another one, its file changed since. It opens as Designer holds it, and the
    result says that the file wasn't read again, and whether there are unsaved changes (REVIEW.md HLP-452). undo_edits
    takes the open back. With both closed, the file is read."""
    c, name = ctx.c, TEST_GRAPH + '_held'
    files = await chained_packages(ctx, name, name + '_host')
    if not files:
        return
    dep, host = files
    with open(dep, 'rb') as f:
        before = f.read()
    if refused(await c('apply_edits', {'ops': A_BLUR * 2, 'graph': name})):
        return
    if refused(await c('close_package', {'graph_or_path': host})) or not await saved_and_closed(c, dep):
        return
    with open(dep, 'rb') as f:
        newer = f.read()
    with open(dep, 'wb') as f:
        f.write(before)
    if refused(await c('open_package', {'path': host})):
        return
    with open(dep, 'wb') as f:
        f.write(newer)
    graph = 'graph %s: pkg:///%s' % (name, name)
    held = "%s is open now%s. Designer had loaded it already for another package, so its file wasn't read again."
    r = await c('open_package', {'path': dep})
    now = await packages_open(c, dep)
    ok = text(r).splitlines() == [held % (dep, ''), graph] and now == [dep + ' [0] False']
    what = 'one loaded for another, its file changed since: open as Designer holds it, which it says'
    check('open_package', what, ok, '%s %s' % (text(r), now))
    if r.is_error:
        return  # undo_edits would take back an earlier call instead
    t = text(await c('undo_edits', {}))
    now = await packages_open(c, dep)
    ok = t.startswith("Undid 1 step, newest first: 'Claude: open package ") and not now
    check('undo_edits', 'takes back the open of one loaded for another', ok, '%s %s' % (t, now))
    if refused(await c('open_package', {'path': dep})):
        return
    if refused(await c('apply_edits', {'ops': A_BLUR, 'graph': name})):
        return
    if refused(await c('execute_designer_code', {'code': UNLOAD % dep})):
        return
    said = text(await c('open_package', {'path': dep})).splitlines()
    now = await packages_open(c, dep)
    ok = said == [held % (dep, ', with unsaved changes'), graph] and now == [dep + ' [1] True']
    check(
        'open_package', 'one loaded for another, changed in Designer: its changes kept and said', ok, str((said, now))
    )
    for file in (host, dep):
        if refused(await c('close_package', {'graph_or_path': file})):
            return
    said = text(await c('open_package', {'path': dep})).splitlines()
    now = await packages_open(c, dep)
    ok = said == ['opened ' + dep, graph] and now == [dep + ' [2] False']
    check('open_package', 'both closed, then opened again: its file is read', ok, str((said, now)))


async def check_open_package_refuses_what_isnt_a_package_it_can_read(ctx: Ctx) -> None:
    """Refused, no package opened: a folder, no such file, another kind of file, a broken file, and one of a newer format.
    For the last two, Designer's load gives None, raising nothing and opening no dialog, which would hold the call. A
    file of an older format opens updated, with unsaved changes."""
    c, name = ctx.c, TEST_GRAPH + '_unread'
    sbs = os.path.join(ctx.scratch, name + '.sbs')
    if refused(await c('create_graph', {'name': name, 'size_log2': 4, 'save_path': sbs})):
        return
    if refused(await c('close_package', {'graph_or_path': sbs})):
        return
    with open(sbs, encoding='utf-8') as f:
        saved = f.read()
    version = re.search(r'<formatVersion v="([^"]*\.)(\d{4})(\d\d)"', saved)
    if version is None:
        check('open_package', "a file's format version is read", False, saved[:300])
        return
    kept, year, month = version.groups()

    def of_format(years: int) -> str:
        """The file's text, its format's year moved by `years`."""
        return saved.replace(kept + year + month, '%s%d%s' % (kept, int(year) + years, month))

    files = {kind: os.path.join(ctx.scratch, '%s_%s.sbs' % (name, kind)) for kind in ('broken', 'newer', 'older')}
    for kind, content in (
        ('broken', saved[: len(saved) // 2]),
        ('newer', of_format(1)),
        ('older', of_format(-3)),
    ):
        with open(files[kind], 'w', encoding='utf-8') as f:
            f.write(content)
    folder, archive = os.path.join(ctx.scratch, name + '_folder.sbs'), os.path.join(ctx.scratch, name + '.sbsar')
    os.mkdir(folder)
    shutil.copy(sbs, archive)
    gone = os.path.join(ctx.scratch, name + '_gone.sbs')
    unread = (
        "Designer couldn't read %s, so nothing was opened: the file may be broken, closed to it, or saved by a newer "
    )
    for kind, path, why in (
        ('a folder', folder, 'There is no file %s, so nothing was opened.'),
        ('no such file', gone, 'There is no file %s, so nothing was opened.'),
        (
            'a .sbsar',
            archive,
            "%s isn't a .sbs file, so nothing was opened" + BY_A_SCRIPT % 'open a .sbsar' + '.',
        ),
        ('a broken file', files['broken'], unread),
        ('a file of a newer format', files['newer'], unread),
    ):
        r = await c('open_package', {'path': path})
        now = await packages_open(c, path)
        ok = r.is_error and 'RuntimeError: ' + why % path in text(r) and not now
        check('open_package', 'refuses %s, opening nothing' % kind, ok, '%s | %s' % (text(r), now))
    t = text(await c('execute_designer_code', {'code': LOAD % ('', [files['broken'], files['newer']])}))
    what = 'loadUserPackage of a broken file and of one of a newer format gives None, raising nothing'
    check('designer facts', what, 'LOADED [None, None]' in t, t)
    t = text(await c('open_package', {'path': files['older']}))
    changed = ', with unsaved changes already, as when Designer updates a file of an older format'
    now = await packages_open(c, files['older'])
    ok = t.splitlines()[0] == 'opened ' + files['older'] + changed and now == [files['older'] + ' [0] True']
    check(
        'open_package',
        'a file of an older format opens updated, with unsaved changes, which it says',
        ok,
        '%s | %s' % (t, now),
    )


async def check_open_package_refuses_a_library_package(ctx: Ctx) -> None:
    """A file of Designer's library is refused, by its path and in another letter case, which macOS finds too (REVIEW.md
    HLP-451): not loaded, where it stays closed, then loaded by describe_node. Only in a Designer the self-test started,
    as an open that wasn't refused would leave a library package open: the check closes it."""
    c, what = ctx.c, 'refuses a package of the library'
    if ctx.was_running:
        skip('open_package', what, 'an open not refused would leave it open in your Designer')
        return
    r = await c('execute_designer_code', {'code': ctx.helper_source + LIBRARY_FILE % 'hbao.sbs'})
    found = re.search('LIBRARY=(.*)', text(r))
    if found is None or not os.path.isfile(found[1]) or await packages_open(c, found[1]):
        check('open_package', what, False, 'no closed file of the library to ask for: %s' % (found and found[1]))
        return
    ways = {'by its path': found[1]}
    other_case = os.path.join(os.path.dirname(found[1]).upper(), 'HBAO.sbs')
    if os.path.exists(other_case):
        ways['in another letter case'] = other_case
    else:
        skip('open_package', what + ', in another letter case', 'the file system tells the cases apart')
    for state in ('not loaded', 'loaded'):
        if state == 'loaded' and refused(await c('describe_node', {'definition': 'hbao.sbs/hbao'})):
            return
        held = await packages_open(c, *ways.values())
        for way, path in ways.items():
            r = await c('open_package', {'path': path})
            now = await packages_open(c, *ways.values())
            ok = r.is_error and "%s belongs to Designer's library; not opening it" % path in text(r)
            ok = ok and now == held and bool(held) == (state == 'loaded')
            check('open_package', '%s, %s, %s' % (what, state, way), ok, '%s | %s, then %s' % (text(r), held, now))
            if now != held:
                await c('execute_designer_code', {'code': UNLOAD % path})


async def check_open_package_names_the_files_that_are_gone(ctx: Ctx) -> None:
    """A package that uses a graph of another, which uses one of a third, a node of Designer's library and a linked
    image. With every file there, none is named, the library's neither (REVIEW.md TST-1485). With the third package and
    the image gone, it opens, no dialog holding the call, and the two are named, the package that is there isn't. So it
    goes while an open package's own file is gone, though Designer then gives that package for the third. Then the
    package it uses itself is a broken file, which is named."""
    c, name = ctx.c, TEST_GRAPH + '_gone'
    host, dep, deep, lost = (name + '_' + part for part in ('host', 'dep', 'deep', 'lost'))
    files = await chained_packages(ctx, deep, dep, host)
    if not files:
        return
    deep_file, dep_file, host_file = files
    image = os.path.join(ctx.scratch, name + '.png')
    Image.new('RGB', (4, 4), (200, 100, 50)).save(image)
    ops: Ops = [{'op': 'bitmap', 'path': image, 'ref': 'i'}, {'op': 'add', 'definition': 'clouds_2'}]
    if refused(await c('apply_edits', {'ops': ops, 'graph': host})):
        return
    if not await saved_and_closed(c, host):
        return
    for graph in (dep, deep):
        if refused(await c('close_package', {'graph_or_path': graph})):
            return
    opened = ['opened ' + host_file, 'graph %s: pkg:///%s' % (host, host)]
    said = text(await c('open_package', {'path': host_file})).splitlines()
    check('open_package', 'with every file it needs there, none is named', said == opened, str(said))
    if refused(await c('close_package', {'graph_or_path': host})):
        return
    lost_file = os.path.join(ctx.scratch, lost + '.sbs')
    if refused(await c('create_graph', {'name': lost, 'size_log2': 4, 'save_path': lost_file})):
        return
    for file in (lost_file, deep_file, image):
        os.remove(file)
    warning = "WARNING: Designer can't find or read these files, which the package, or one it uses, needs: "
    for state, gone in (('gone', deep_file), ('broken', dep_file)):
        if state == 'broken':
            if refused(await c('close_package', {'graph_or_path': host})):
                return
            with open(dep_file, 'w', encoding='utf-8') as f:
                f.write('<package>')
        said = text(await c('open_package', {'path': host_file})).splitlines()
        named = [os.path.realpath(f) for f in said[-1].removeprefix(warning).split(', ')]
        ok = said[:-1] == opened and named == [os.path.realpath(f) for f in (image, gone)]
        check(
            'open_package',
            'opens without an image that is gone and a package that is %s, naming both' % state,
            ok,
            str(said),
        )
        if state == 'gone':
            given = text(await c('execute_designer_code', {'code': GIVEN % dep_file}))
            what = "a missing dependency's getPackage() gives an open package whose own file is gone"
            check('designer facts', what, 'GIVEN %s' % [lost_file] in given, given)
    await c('close_package', {'graph_or_path': lost_file})


async def check_a_copy_of_an_open_file_opens_beside_it(ctx: Ctx) -> None:
    """A copy of a file, its function graph changed, and the first file: two packages of one UID, whose graphs share their
    names and addresses. The result names the graph of the other package, and a call naming one is refused until one of
    the two is closed. "designer facts": Designer keeps the two apart, each computing with its own function graph, and
    an edit, its Undo and a save of one leaving the other as it was."""
    c, name = ctx.c, TEST_GRAPH + '_copied'
    first, copy = (os.path.join(ctx.scratch, name + end) for end in ('.sbs', '_again.sbs'))
    graph, address = {'graph': name}, 'pkg:///' + name
    if refused(await c('create_graph', {'name': name, 'size_log2': 4, 'save_path': first})):
        return
    if refused(await c('set_function', {'function': 'grey', 'expression': 'float(0.2)', **graph})):
        return
    ops: Ops = [
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': 'seen', 'params': {'colorswitch': False}},
        *shown_by_output('seen'),
    ]
    t = text(await c('apply_edits', {'ops': ops, **graph}))
    if refused(await c('set_function', {'node_id': refs(t).get('seen'), 'expression': 'grey()', **graph})):
        return
    if not await saved_and_closed(c, first):
        return
    shutil.copy(first, copy)
    if refused(await c('open_package', {'path': copy})):
        return
    if refused(await c('set_function', {'function': 'grey', 'expression': 'float(0.8)', **graph})):
        return
    if refused(await c('save_package', {'graph_or_path': copy})):
        return

    said = text(await c('open_package', {'path': first})).splitlines()
    warning = (
        'WARNING: other open packages have graphs of these names too: %s in %s. A call naming one takes the graph in '
        "Designer's editor, else is refused. Give the graph's address, or, where two have one address too, close_package "
        'one of the two by its file.' % (address, copy)
    )
    ok = said == ['opened ' + first, 'graph %s: %s' % (name, address), warning]
    check('open_package', "a copy of an open package's file: opened beside it, the other's graph named", ok, str(said))
    told = [await c('describe_graph', {'graph': given}) for given in (name, address)]
    ok = all(r.is_error and first in text(r) and copy in text(r) for r in told)
    check('open_package', "then a call can't tell the two apart, as it says", ok, str([text(r) for r in told]))

    export = ctx.helper_source + EXPORT_EACH % ((first, copy), address)
    t = text(await c('execute_designer_code', {'code': export}))
    maps = [os.path.join(file + '_maps', 'seen.png') for file in (first, copy)]
    greys = [Image.open(m).convert('L').getpixel((0, 0)) if os.path.exists(m) else None for m in maps]
    ok = 'UIDS 2 1' in t and greys == [51, 204]
    what = 'two open packages of one UID: each computes with its own function graph'
    check('designer facts', what, ok, '%s %s' % (greys, t.strip()[:200]))

    untouched = '%s [2] False' % copy
    with open(copy, 'rb') as f:
        saved = f.read()
    edit = ctx.helper_source + ADD_A_NODE % (first, address)
    if refused(await c('execute_designer_code', {'code': edit})):
        return
    edited = await packages_open(c, first, copy)
    t = text(await c('undo_edits', {}))
    undone = await packages_open(c, first, copy)
    ok = edited == [untouched, '%s [3] True' % first] and undone[0] == untouched and ' [2] ' in undone[1]
    what = 'two open packages of one UID: an edit of one and its Undo leave the other'
    check('designer facts', what, ok, '%s, then %s %s' % (edited, undone, t))
    if refused(await c('execute_designer_code', {'code': edit})):
        return
    if refused(await c('save_package', {'graph_or_path': first})):
        return
    with open(copy, 'rb') as f:
        ok = f.read() == saved
    now = await packages_open(c, first, copy)
    ok = ok and now == [untouched, '%s [3] False' % first]
    check('designer facts', 'two open packages of one UID: a save of one leaves the other and its file', ok, str(now))
    if refused(await c('close_package', {'graph_or_path': copy})):
        return
    t = text(await c('describe_graph', graph))
    check(
        'open_package', 'one of the two closed, the name finds the other', t.startswith('graph %s: 3 nodes' % name), t
    )
