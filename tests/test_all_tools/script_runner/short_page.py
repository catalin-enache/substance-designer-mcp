"""The guide's page before a first script (GUIDE.md, the start of its scripting part): its code, run as it stands, and
the calls and claims that no other category measures. Where the others are measured:

- current graph, None with none open: `editor_open_and_zoom`;
- a package never saved is the one of `getDependencies()` with an empty `getFilePath()`: `safeguards`, whose refusal
  finds it so;
- inheritance set first, then the value: `measure`;
- a script holds Designer's events until it ends: checks.py here;
- `loadUserPackage` of a changed package, `reloadIfModified=False`: `save` (opening.py);
- a function deleted by the value set on its parameter, an output renamed: `facts`;
- a call lost at the save, or kept by `set_function`, an input deleted and made again: `functions`;
- parameter sets that FX-Map nodes share: `fx_maps`;
- one Undo step a call: `undo`;
- `search_api`: `discovery`.

Nothing here measures what crashes Designer (a function graph calling itself, an FX-Map's cycle, a function on a curve's
`exposecurve`, a quit from a script) or opens a dialog that waits for a person (renaming a called function graph, saving
a package that uses a package never saved). GUIDE.md's sections give the probe that measured each but the quit, which
server_tools/lifecycle.py tells of."""

import os
import re
from textwrap import dedent

from test_all_tools.common import (
    Ctx,
    Ops,
    ToolArgs,
    check,
    designer_script,
    expect,
    line_starting,
    near,
    pixel_values,
    positions,
    refs,
    refused,
    skip,
    text,
)

FIRST_SCRIPT = 'mcp_selftest_first_script'
# the page's code
CODE = re.compile(r'(?ms)^```python\n(.*?)^```$')
# what the page says to print to learn a name
ASKS = dedent("""\
    import sd
    manager = sd.getContext().getSDApplication().getPackageMgr()
    print('LISTS', 'loadUserPackage' in dir(manager))
    help(manager.loadUserPackage)""")
# a loop until the abort of the call's timeout comes, which it catches, then more code; 60 s at most
CATCHES = dedent("""\
    import time
    caught, end = [], time.monotonic() + 60
    while not caught and time.monotonic() < end:
        try:
            try:
                while time.monotonic() < end:
                    pass
            except Exception:
                caught.append('by except Exception')
        except BaseException as e:
            caught.append(type(e).__name__)
    for i in range(100_000):
        pass
    print('CAUGHT', caught, 'and went on')""")

LIBRARY_USER = 'mcp_selftest_library_user'
INPUT_READER = 'mcp_selftest_input_reader'
# With the helpers: INPUT_READER's input deleted
DELETES_THE_INPUT = dedent(
    """
    g = find_graph(%r)
    g.deleteProperty(g.getPropertyFromId('amount', SDPropertyCategory.Input))"""
    % INPUT_READER
)


async def check_the_guides_first_script_runs_as_it_stands(ctx: Ctx) -> None:
    """The page's code, word for word as get_guide gives it, on the graph in the editor, which holds a blur. It lists
    that node, adds a uniform colour linked into a levels node at (200, 0), whose `leveloutlow` makes the uniform's black
    0.2, and lists the levels' inputs with their types."""
    c, graph = ctx.c, {'graph': FIRST_SCRIPT}
    if refused(await c('create_graph', {'name': FIRST_SCRIPT, 'size_log2': 4})):
        return
    blur: Ops = [{'op': 'add', 'definition': 'blur', 'ref': 'blur'}]
    r = await c('apply_edits', {'ops': blur, **graph})
    if refused(r) or refused(await c('open_graph', graph)):
        return
    listed = refs(text(r))['blur'] + ' sbs::compositing::blur'
    code = CODE.search(text(await c('get_guide', {'part': 'scripting'})))
    ran = await c('execute_designer_code', {'code': code.group(1) if code else ''})
    lines = text(ran).split('\n')
    ok = lines[0] == listed and 'input1 SDTypeTexture' in lines and 'leveloutlow float4' in lines
    check('designer facts', "the guide's first script, run as it stands: its nodes and inputs listed", ok, text(ran))
    t = text(await c('describe_graph', {'include_params': True, **graph}))
    levels = re.search(r'(\d+) levels .*', t)
    fed = re.search(r'(\d+) uniform ', t)
    ok = levels is not None and fed is not None and 'input1<-%s.unique_filter_output' % fed.group(1) in levels.group()
    check('designer facts', "the guide's first script: a uniform linked into a levels node", ok, t)
    if levels is None:
        return
    ok = positions(t)[levels.group(1)] == (200, 0)
    check('designer facts', "the guide's first script: the levels node at (200, 0)", ok, t)
    t = text(await c('node_stats', {'node_id': levels.group(1), 'points': [[3, 3]], **graph}))
    ok = near(pixel_values(t).get((3, 3), [])[:3], [0.2] * 3)
    check('designer facts', "the guide's first script: leveloutlow set, black gives 0.2", ok, t)


async def check_dir_and_help_say_what_the_api_takes(ctx: Ctx) -> None:
    t = text(await ctx.c('execute_designer_code', {'code': ASKS}))
    ok = 'LISTS True' in t and 'reloadIfModified' in t and 'Load a package from its file path' in t
    check('designer facts', "dir() lists an object's methods, and help() prints what one takes", ok, t)


async def check_code_that_catches_base_exception_swallows_the_abort(ctx: Ctx) -> None:
    """The abort of a timeout reaches a script once, as an exception that `except Exception` lets through. Code that
    catches BaseException goes on."""
    t = text(await ctx.c('execute_designer_code', {'code': CATCHES, 'timeout_s': 1}))
    ok = "CAUGHT ['ScriptAborted'] and went on" in t
    check(
        'designer facts', "a timeout's abort: except Exception lets it through, except BaseException swallows it", ok, t
    )


async def check_what_plain_calls_of_the_api_do(ctx: Ctx) -> None:
    """Claims of the page, measured in one script (designer_scripts/page_claims.py), which runs the calls that the
    page's lines give, word for word."""
    c, folder = ctx.c, os.path.join(ctx.scratch, 'page_claims')
    os.makedirs(folder, exist_ok=True)
    lines = CODE.sub('', text(await c('get_guide', {'part': 'scripting'})))
    calls = re.findall('`([^`]+)`', ' '.join(lines.split()))
    t = text(await designer_script(c, 'script_runner/page_claims', folder=folder, page=calls))
    # each input that takes grey or colour alone, fed the other
    wrong = {
        **dict.fromkeys(('normal', 'gradient', 'dyngradient'), 'a colour image into input1'),
        **dict.fromkeys(('warp', 'emboss'), 'a colour image into inputgradient'),
        'directionalwarp': 'a colour image into inputintensity',
        'distance': 'a colour image into mask',
        **dict.fromkeys(('hsl', 'grayscaleconversion'), 'a grey image into input1'),
        'input_grayscale': 'a colour image into fed',
        'input_color': 'a grey image into fed',
    }
    as_nothing = 'linked True, as with nothing connected True; the right type False'
    expect(t, 'a link of the wrong type', {'%s, %s' % case: as_nothing for case in wrong.items()})
    in_a_folder = 'pkg:///mcp_selftest_folder, pkg:///mcp_selftest_folder/mcp_selftest_theirs, computes 0.25, '
    files = {
        'a graph of their_file.sbs': in_a_folder + 'unsaved changes True',
        'a graph of their_file.sbsar': in_a_folder + 'unsaved changes False',
    }
    expect(t, "another file's graph as a node", files)
    named = 'pkg:///mcp_selftest_named, pkg:///mcp_selftest_folder/mcp_selftest_named'
    expect(t, "the page's call for a graph by its name", {'graphs found by their name': named})
    expect(t, "the page's call for an inheritance", {"a node's size, set once it is Absolute": '64 pixels'})
    saves = {
        'open, a node added': 'first.sbs, unsaved changes True',
        'after saveCopyOfPackageAs': 'first.sbs, unsaved changes True; nodes in the copy 1, in the file 0',
        'after savePackageAs': 'moved.sbs, unsaved changes False; nodes in the new file 1, in the old 0',
    }
    expect(t, 'the two ways to save', saves)
    deleted = {
        'a function graph called': 'the caller 0.50, its call refers to mcp_selftest_half',
        'it is deleted': 'the caller 0.50, its call refers to None',
        'the caller is computed again': 'the caller 0.00, its call refers to None',
    }
    expect(t, 'a called function graph deleted', deleted)


def grey(stats: str) -> str:
    """The first channel of the pixel (3, 3) in an answer of node_stats."""
    return ' '.join('%.2f' % v for v in pixel_values(stats).get((3, 3), [])[:1])


async def check_undo_gives_back_what_a_deleted_input_took(ctx: Ctx) -> None:
    """A Pixel Processor's function reads a graph input, 0.3. A script deletes the input: the function reads 0.
    undo_edits gives it what it read."""
    c, graph = ctx.c, {'graph': INPUT_READER}
    if refused(await c('create_graph', {'name': INPUT_READER, 'size_log2': 4})):
        return
    ops: Ops = [
        {'op': 'add_input', 'input_id': 'amount', 'type': 'float', 'default': 0.3},
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': 'reader'},
    ]
    r = await c('apply_edits', {'ops': ops, **graph})
    if refused(r):
        return
    node = refs(text(r))['reader']
    reads = {'expression': 'float4(amount, amount, amount, 1)', 'node_id': node, **graph}
    if refused(await c('set_function', reads)):
        return
    pixel: ToolArgs = {'node_id': node, 'points': [[3, 3]], **graph}
    got = [grey(text(await c('node_stats', pixel)))]
    if refused(await c('execute_designer_code', {'code': ctx.helper_source + DELETES_THE_INPUT})):
        return
    got.append(grey(text(await c('node_stats', pixel))))
    t = text(await c('undo_edits'))
    got.append(grey(text(await c('node_stats', pixel))))
    ok = got == ['0.30', '0.00', '0.30']
    check('undo_edits', 'gives a function the input it read, which a script deleted', ok, '%s | %s' % (t, got))


# With the helpers: the library's graph that LIBRARY_USER uses, changed to give the image it is given
CHANGES_THE_LIBRARY = dedent("""
    pkg = next(p for p in _PM.getUserPackages() if os.path.basename(p.getFilePath()) == 'invert.sbs')
    nodes = {n.getDefinition().getId(): n for n in _nodes(pkg.findResourceFromUrl('invert_grayscale'))}
    fed, given = nodes['sbs::compositing::input_grayscale'], nodes['sbs::compositing::output']
    fed.newPropertyConnectionFromId('unique_filter_output', given, 'inputNodeOutput')""")


async def check_a_script_can_change_a_graph_of_designers_library(ctx: Ctx) -> None:
    """A script loads a file of Designer's library by the page's path, and makes a node of one of its graphs. It then
    changes that graph, raising nothing: the graph using it computes the change. The file isn't touched. undo_edits takes
    the change back."""
    c, was_running, graph = ctx.c, ctx.was_running, {'graph': LIBRARY_USER}
    changed = "a graph of Designer's library changed by a script: a graph using it computes the change"
    if was_running:
        skip('designer facts', changed, "it changes a package of the library, which a graph of the user's may use")
    else:
        if refused(await c('create_graph', {'name': LIBRARY_USER, 'size_log2': 4})):
            return
        ops: Ops = [
            {
                'op': 'add',
                'definition': 'uniform',
                'ref': 'grey',
                'params': {'colorswitch': False, 'outputcolor': [0.2, 0.2, 0.2, 1]},
            },
            {'op': 'add', 'definition': 'output', 'ref': 'shown', 'identifier': 'shown'},
        ]
        r = await c('apply_edits', {'ops': ops, **graph})
        if refused(r):
            return
        nodes = refs(text(r))
        uses = dedent("""
            from sd.api.sdapplication import SDApplicationPath
            pkg = _PM.loadUserPackage(_APP.getPath(SDApplicationPath.DefaultResourcesDir) + '/packages' + '/invert.sbs')
            print('FILE=' + pkg.getFilePath())
            g = find_graph(%r)
            node = g.newInstanceNode(pkg.findResourceFromUrl('invert_grayscale'))
            g.getNodeFromId(%r).newPropertyConnectionFromId('unique_filter_output', node, 'Source')
            node.newPropertyConnectionFromId('Invert_Grayscale', g.getNodeFromId(%r), 'inputNodeOutput')
            print('NODE=' + node.getIdentifier())""")
        used = uses % (LIBRARY_USER, nodes['grey'], nodes['shown'])
        r = await c('execute_designer_code', {'code': ctx.helper_source + used})
        if refused(r):
            return
        made = text(r)
        path, node = line_starting(made, 'FILE=')[5:], line_starting(made, 'NODE=')[5:]
        with open(path, 'rb') as f:
            file = f.read()
        pixel: ToolArgs = {'node_id': node, 'points': [[3, 3]], **graph}
        got = [grey(text(await c('node_stats', pixel)))]
        if refused(await c('execute_designer_code', {'code': ctx.helper_source + CHANGES_THE_LIBRARY})):
            return
        got.append(grey(text(await c('node_stats', pixel))))
        t = text(await c('undo_edits'))
        got.append(grey(text(await c('node_stats', pixel))))
        check('designer facts', changed, got[:2] == ['0.80', '0.20'], str(got))
        ok = t.startswith('Undid 1 step') and got[2] == '0.80'
        check('undo_edits', "takes back a script's change of a library graph", ok, '%s | %s' % (t, got))
        with open(path, 'rb') as f:
            check('designer facts', "%s: the library's file is as it was" % changed, f.read() == file, path)
