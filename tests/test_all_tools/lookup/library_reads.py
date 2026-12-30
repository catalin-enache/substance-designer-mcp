"""describe_graph and list_graph_inputs on graphs of Designer's library that aren't loaded, by the names search_nodes and
describe_graph give; and a copy of a library file, which takes the edits the library graph is refused."""

import os
import re
import shutil
from textwrap import dedent
from typing import NamedTuple

from test_all_tools.common import Ctx, ToolArgs, check, libs, skip, text

NO_LIBRARY_LOAD = "loads packages of Designer's library, which a run in your Designer shouldn't"
# prints every package Designer holds, those only another package uses too
SHOWN: ToolArgs = {
    'code': dedent("""\
    import os, sd
    for p in sd.getContext().getSDApplication().getPackageMgr().getPackages():
        print('PACKAGE %s modified=%s' % (os.path.basename(p.getFilePath() or ''), p.isModified()))""")
}
# how apply_edits refuses a library graph's name: one it finds loaded, a definition with its file, and any other name
REFUSED = r"(only|names) a graph of Designer's library\b|not found in open user packages"
EDIT: ToolArgs = {'ops': [{'op': 'add', 'definition': 'blur', 'position': [600, 600]}]}


# opens the library graph of a definition, loaded already, in the editor
IN_EDITOR = """
_ui_mgr().openResourceInEditor(find_graph(%r, library=True))"""


class Library(NamedTuple):
    """A library graph: the tool that reads it first, its name in the call, its file, and what each tool shows of it."""

    first: str
    name: str
    file: str
    described: str
    inputs: str


# no other check of the category, nor its preparation, loads one of these files, themselves or for another that uses them
GRAPHS = (
    Library(
        'describe_graph',
        'slope_blur.sbs/slope_blur_grayscale_2',
        'slope_blur.sbs',
        'intensity <- a function',
        'Samples (int)',
    ),
    Library('list_graph_inputs', 'edge_detect', 'edge_detect.sbs', ' instance:invert_grayscale ', 'edge_width (float)'),
    Library(
        'describe_graph', 'instance:highpass_grayscale', 'highpass.sbs', "<- graph input 'Radius'", 'Radius (float)'
    ),
    Library(
        'list_graph_inputs',
        'constant_values.sbs/float/constant_float',
        'constant_values.sbs',
        "<- graph input 'float_value'",
        'float_value (float)',
    ),
)


async def check_two_tools_read_a_library_graph_not_loaded(ctx: Ctx) -> None:
    """Each graph of GRAPHS, its package not loaded: apply_edits refuses its name and loads nothing. Then its first tool
    loads the package and reads the graph, and so does the other tool. The package isn't marked as modified, and
    apply_edits still refuses the graph."""
    c = ctx.c
    for graph in GRAPHS:
        named, loaded = {'graph': graph.name}, 'PACKAGE %s modified=' % graph.file
        r_ = await c('apply_edits', {**EDIT, **named})
        before = text(await c('execute_designer_code', SHOWN))
        ok = re.search(REFUSED, text(r_)) is not None and 'PACKAGE ' in before and loaded not in before
        check('apply_edits', '%s, not loaded: refused, and still not loaded' % graph.name, ok, text(r_)[-250:])
        second = next(tool for tool in ('describe_graph', 'list_graph_inputs') if tool != graph.first)
        for tool, when in ((graph.first, 'not loaded'), (second, 'loaded')):
            options = {'include_params': True} if tool == 'describe_graph' else {}
            r_ = await c(tool, {**named, **options})
            said, now = (
                graph.described if tool == 'describe_graph' else graph.inputs,
                text(await c('execute_designer_code', SHOWN)),
            )
            check(
                tool,
                "reads %s of Designer's library, %s, and leaves its package unmodified" % (graph.name, when),
                not r_.is_error and said in text(r_) and loaded + 'False' in now and loaded + 'True' not in now,
                '%s | %s' % (text(r_)[:150], re.findall(re.escape(loaded) + r'\w+', now)),
            )
            first, _, rest = text(r_).partition('\n')
            whose = "graph %s (Designer's library)" % graph.name.removeprefix('instance:').rpartition('/')[2]
            check(tool, "%s: said to be Designer's library's" % graph.name, first.startswith(whose), first)
            if tool == 'list_graph_inputs':  # Designer gives -2147483648 for a graph with no default size
                size = rest.partition('\n')[0]
                ok = re.fullmatch(r'size: overridable, (default \d+ px|no default size set)', size) is not None
                check(tool, '%s: its default size, or that it has none' % graph.name, ok, size)
        r_ = await c('apply_edits', {**EDIT, **named})
        ok = re.search(REFUSED, text(r_)) is not None and loaded + 'False' in text(
            await c('execute_designer_code', SHOWN)
        )
        check('apply_edits', '%s, loaded: refused, its package unmodified' % graph.name, ok, text(r_)[-250:])


async def check_a_part_of_a_library_graph_is_read(ctx: Ctx) -> None:
    """describe_graph's other views of a library graph: the function of a node's parameter, what feeds a node, the
    overview and a frame's nodes. invert.sbs is loaded, as the preparation's bevel uses it."""
    c = ctx.c
    t = text(await c('describe_graph', {'graph': 'invert_grayscale'}))
    levels, output = (re.search(r'(?m)^(\d+) %s ' % kind, t) for kind in ('levels', 'output'))
    if levels is None or output is None:
        check('describe_graph', 'the nodes of invert_grayscale, whose parts the next checks read', False, t)
        return
    views = (
        ("a parameter's function", {'node_id': levels[1], 'parameter': 'leveloutlow'}, r'\binvert\b'),
        ('what feeds a node', {'upstream_of': output[1]}, r'(?m)^%s levels ' % levels[1]),
        ('the overview', {'summary': True}, r'(?m)^graph inputs \(1\).*\binvert\b'),
    )
    for what, options, said in views:
        r_ = await c('describe_graph', {'graph': 'invert.sbs/invert_grayscale', **options})
        ok = not r_.is_error and re.search(said, text(r_)) is not None
        check('describe_graph', 'a library graph: %s' % what, ok, text(r_)[:300])
    r_ = await c('describe_graph', {'graph': 'edge_detect', 'frame': 'roundness'})
    ok = not r_.is_error and "'roundness'" in text(r_).splitlines()[0]
    check('describe_graph', 'a library graph: the nodes in a frame', ok, text(r_)[:300])


async def check_a_copy_of_a_library_file_takes_edits(ctx: Ctx) -> None:
    """What the refusal of an edit says to do. With the copy open, the graph's name alone is the copy's, after `instance:`
    too. The name with the library file's still reads Adobe's, and each view's first words name Adobe's so. Adobe's is in
    the editor, where code opens it, as the user can: that name reaches it there before the copy is open, and after. The
    copy is closed unsaved."""
    c, copys, adobes = ctx.c, 'highpass_grayscale', 'highpass.sbs/highpass_grayscale'
    loaded, why = await libs(c)
    file = next((path for path in loaded or [] if os.path.basename(path) == 'highpass.sbs'), None)
    if file is None:
        check('open_package', 'highpass.sbs loaded, to copy it', False, why or str(loaded))
        return
    before = text(await c('describe_graph', {'graph': adobes}))
    copy = os.path.join(ctx.scratch, 'mcp_selftest_library_copy.sbs')
    shutil.copy(file, copy)
    whose = "graph %s (Designer's library)" % adobes
    await c('execute_designer_code', {'code': ctx.helper_source + IN_EDITOR % adobes})
    r_ = await c('describe_graph', {'graph': adobes, 'selected': True})
    ok = text(r_).strip() == "graph %s (Designer's library): nothing selected in the editor" % copys
    check('describe_graph', 'selected, a library graph in the editor by its definition', ok, text(r_)[:200])
    try:
        opened = await c('open_package', {'path': copy})
        added = await c('apply_edits', {'graph': copys, **EDIT})
        t, after = [text(await c('describe_graph', {'graph': name})) for name in (copys, adobes)]
        nodes = before.partition('\n')[2]
        ok = not opened.is_error and not added.is_error and before.startswith('graph %s ' % copys)
        ok = ok and nodes != '' and after.partition('\n')[2] == nodes != t.partition('\n')[2]
        ok = ok and t.startswith('graph %s: ' % copys) and after.startswith(whose + ': ')
        what = "edits a copy of a library file, found first by the graph's name, and Adobe's stays as it was"
        check('apply_edits', what, ok, ' | '.join(a[:150] for a in (text(opened), text(added), before, t, after)))
        instance = {'graph': 'instance:' + copys}  # as an instance of the user's graph is listed (REVIEW.md HLP-481)
        r_ = await c('describe_graph', instance)
        check(
            'describe_graph', "an instance of the user's graph, by its name in a listing", text(r_) == t, text(r_)[:200]
        )
        r_ = await c('list_graph_inputs', instance)
        ok = text(r_).startswith('size: ') and text(r_) == text(await c('list_graph_inputs', {'graph': copys}))
        check('list_graph_inputs', "an instance of the user's graph, by its name in a listing", ok, text(r_)[:200])
        blur = re.search(r'(?m)^(\d+) blur ', after)
        node = blur[1] if blur else ''
        views: tuple[tuple[str, str, ToolArgs, str], ...] = (
            ('the overview', 'describe_graph', {'summary': True}, whose + ': '),
            (
                "a parameter's function",
                'describe_graph',
                {'node_id': node, 'parameter': 'intensity'},
                "%s.intensity, a parameter's function, in %s: " % (node, whose),
            ),
            ('its inputs', 'list_graph_inputs', {}, whose + '\n'),
        )
        for what, tool, options, said in views:  # a refusal quotes the name too (REVIEW.md TST-1556)
            r_ = await c(tool, {'graph': adobes, **options})
            ok = not r_.is_error and text(r_).startswith(said)
            check(tool, "a library graph with a copy open, %s: names Adobe's" % what, ok, text(r_)[:200])
        # a tool that takes a library graph only while it is in the editor (REVIEW.md HLP-479)
        r_ = await c('export_outputs', {'graph': adobes, 'output_dir': os.path.join(ctx.scratch, 'library_shown')})
        check('export_outputs', 'a library graph in the editor by its definition', not r_.is_error, text(r_)[:200])
    finally:
        await c('close_package', {'graph_or_path': copy})


async def check_library_reads(ctx: Ctx) -> None:
    """The checks above, in this order: the later ones read graphs that the first one loads."""
    if ctx.was_running:
        for tool in ('describe_graph', 'list_graph_inputs'):
            skip(tool, "reads a graph of Designer's library that isn't loaded", NO_LIBRARY_LOAD)
        return
    await check_two_tools_read_a_library_graph_not_loaded(ctx)
    await check_a_part_of_a_library_graph_is_read(ctx)
    await check_a_copy_of_a_library_file_takes_edits(ctx)
