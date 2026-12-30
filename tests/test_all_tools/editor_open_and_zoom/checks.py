"""The editor: open_graph's targets and zoom, screenshot_designer('graph') with crops, describe_graph's reading of the
editor's selection, the graph views as graphs open, the Properties panel as setSelected selects and a package is
unloaded, parentItem() on the graph view's items, a node's comment as its node moves and goes, a node's body as
getGraphNodeBBox gives it and apply_edits' comment below it and frame around it, behind the Home screen too, a comment's
scene item, the comments of a column of nodes 200 apart, and the nodes a frame's drag moves."""

import asyncio
import json
import re
from collections.abc import Sequence
from textwrap import dedent

from test_all_tools.common import (
    BY_A_SCRIPT,
    GRAPH_OF,
    POLL_S,
    TEST_GRAPH,
    Ctx,
    call_failed,
    check,
    delete_frames,
    designer_script,
    drawn_rects,
    expect,
    holds,
    image_size,
    is_image,
    object_lines,
    positions,
    refs,
    refused,
    said,
    script_path,
    skip,
    text,
)


def visible(t: str) -> tuple[int | None, list[int] | None]:
    """The zoom, in whole %, and the visible area that open_graph's result `t` gives."""
    m = re.search(r'zoom (\d+)%, visible (-?\d+),(-?\d+) to (-?\d+),(-?\d+)', t)
    return (int(m.group(1)), [int(v) for v in m.groups()[1:]]) if m else (None, None)


def contains(box: list[int] | None, points: Sequence[tuple[float, float]]) -> bool:
    return box is not None and bool(points) and all(box[0] <= x <= box[2] and box[1] <= y <= box[3] for x, y in points)


async def check_a_small_rect_is_fitted_near_100(ctx: Ctx) -> None:
    """The fit zooms in Designer's wheel steps of 1.2 and stops at the last one that stays within 100 %, so above
    83.33 %. open_graph prints a whole number."""
    t = text(await ctx.c('open_graph', {'graph': TEST_GRAPH, 'rect': [0, 0, 10, 10]}))
    zoom, box = visible(t)
    ok = zoom is not None and round(100 / 1.2) <= zoom <= 100 and contains(box, [(0, 0), (10, 10)])
    check('open_graph', 'rect, zoom capped at 100%', ok, t)


async def run(ctx: Ctx) -> None:
    """open_graph targets and zoom, the graph screenshot with crops, describe_graph of the editor's selection, and
    add_comment's spot below a node's body, with the Designer facts of the graph views, the Properties panel,
    parentItem, a node's comment, a node's body, the selection getters and a frame's drag."""
    c, G, clouds, slope = ctx.c, ctx.G, ctx.clouds, ctx.slope
    # --- editor + screenshots
    t = text(await c('open_graph', {'graph': TEST_GRAPH, 'node_id': slope}))
    check('open_graph', 'open + focus', 'focused node' in t, t)
    r_ = await c('open_graph', {'graph': 'no_such_graph'})
    check('open_graph', 'error on unknown graph', r_.is_error and 'not found' in text(r_), '')

    t = text(await designer_script(c, 'editor_open_and_zoom/frame_bounds', graph=TEST_GRAPH))
    # no match raises AttributeError, which the run's except reports (REVIEW.md TST-63)
    fx0, fy0, fx1, fy1 = [int(v) for v in re.search(r'FRAME=(-?\d+),(-?\d+),(-?\d+),(-?\d+)', t).groups()]  # type: ignore[union-attr]
    t = text(await c('open_graph', {'graph': TEST_GRAPH, 'frame': 'shape'}))  # title, any case
    zoom, box = visible(t)
    check(
        'open_graph',
        'frame fits in view',
        "fitted frame 'Shape'" in t and zoom is not None and zoom <= 100 and contains(box, [(fx0, fy0), (fx1, fy1)]),
        t,
    )
    shape_nodes = [clouds, slope]
    points = [
        (float(x), float(y))
        for x, y in re.findall(
            r'^\d+ \S+ @\((-?[\d.]+),(-?[\d.]+)\)',
            text(await c('describe_graph', {'node_ids': shape_nodes, **G})),
            re.M,
        )
    ]
    t = text(await c('open_graph', {'graph': TEST_GRAPH, 'node_ids': shape_nodes}))
    zoom, box = visible(t)
    check(
        'open_graph',
        'node_ids fit their bounding box',
        'fitted 2 node(s)' in t and len(points) == 2 and contains(box, points),
        t,
    )
    # REVIEW.md SRV-180: '' for frame is not given, as for every optional name (SRV-147); it looked for a frame titled ''
    t = text(await c('open_graph', {'graph': TEST_GRAPH, 'node_ids': shape_nodes, 'frame': ''}))
    check('open_graph', 'an empty frame is not given: node_ids fit', 'fitted 2 node(s)' in t, t)
    await check_a_small_rect_is_fitted_near_100(ctx)
    # the fit zooms through Designer's own wheel handling, so the user's next wheel step
    # continues from the fitted zoom (setting the view's transform directly made it jump)
    t = text(await designer_script(c, 'editor_open_and_zoom/wheel_step'))
    step = re.search(r'STEP=([\d.]+)', t)
    check(
        'open_graph',
        'a wheel step after a fit continues from the fitted zoom',
        step is not None and abs(float(step.group(1)) - 1.2) < 0.01,
        t.strip(),
    )
    # an area too big for Designer's smallest zoom (5 %) isn't reported as fitted (REVIEW.md HLP-56)
    t = text(await c('open_graph', {'graph': TEST_GRAPH, 'rect': [0, 0, 100000, 100000]}))
    zoom, box = visible(t)
    check(
        'open_graph',
        "says when an area doesn't fit",
        'could not fit rect' in t and 'fitted' not in t and zoom == 5 and not contains(box, [(0, 0), (100000, 100000)]),
        t,
    )
    # an area in view at that zoom is fitted, though its padding wouldn't be (HLP-59)
    width = 0.95 * (box[2] - box[0]) if box else 0.0
    t = text(await c('open_graph', {'graph': TEST_GRAPH, 'rect': [0, 0, width, 10]}))
    zoom, box = visible(t)
    check(
        'open_graph',
        'an area in view at the smallest zoom counts as fitted',
        'fitted rect' in t and zoom == 5 and contains(box, [(0, 0), (width, 10)]),
        t,
    )
    r_ = await c('open_graph', {'graph': TEST_GRAPH, 'node_id': slope, 'frame': 'Shape'})
    check(
        'open_graph',
        'refuses two view targets at once',
        r_.is_error and 'choose one of' in text(r_) and 'node_id, frame' in text(r_),
        text(r_),
    )
    r_ = await c('open_graph', {'graph': TEST_GRAPH, 'node_ids': ['graph']})
    check(
        'open_graph',
        'node_ids never means the graph itself',
        r_.is_error and "node 'graph' not found" in text(r_),
        text(r_),
    )
    r_ = await c('open_graph', {'graph': TEST_GRAPH, 'frame': 'no such frame'})
    check('open_graph', 'error on unknown frame lists the frames', r_.is_error and "'Shape'" in text(r_), text(r_))
    # 'graph' captures the node view alone (no title bar, no toolbars); crop takes a part of it
    full = await c('screenshot_designer', {'panel': 'graph', 'max_size': 4000})
    t = text(await designer_script(c, 'editor_open_and_zoom/graph_view_size'))
    sizes = re.search(r'VIEW=(\d+),(\d+) DOCK=(\d+),(\d+)', t)
    view_size = (int(sizes.group(1)), int(sizes.group(2))) if sizes else None
    check(
        'screenshot_designer',
        'graph is the node view, without toolbars',
        is_image(full) and sizes is not None and image_size(full) == view_size and int(sizes.group(4)) > view_size[1],
        '%s vs %s' % (image_size(full) if is_image(full) else text(full), t.strip()[-120:]),
    )
    part = await c('screenshot_designer', {'panel': 'graph', 'max_size': 4000, 'crop': [0, 0, 0.5, 0.25]})
    check(
        'screenshot_designer',
        'crop',
        is_image(part)
        and view_size is not None
        and image_size(part) == (round(view_size[0] * 0.5), round(view_size[1] * 0.25)),
        str(image_size(part)) if is_image(part) else text(part),
    )
    r_ = await c('screenshot_designer', {'panel': 'graph', 'crop': [0, 0, 0.0001, 1]})
    check(
        'screenshot_designer',
        'error on a crop under a pixel',
        r_.is_error and 'less than a pixel' in text(r_),
        text(r_),
    )
    r_ = await c('screenshot_designer', {'panel': 'graph', 'crop': [0.5, 0, 0.2, 1]})
    check('screenshot_designer', 'error on a bad crop', r_.is_error and 'left < right' in text(r_), text(r_))
    await check_describe_graph_lists_the_editors_selection(ctx)
    await check_describe_graph_refuses_a_function_graph_in_front(ctx)
    await check_how_graph_views_come_and_go(ctx)
    await check_a_comment_and_a_frame_around_a_tall_nodes_body_in_the_editor(ctx)
    await check_a_column_200_apart_keeps_each_nodes_comment_off_the_node_below(ctx)
    await check_a_frames_nodes_fit_behind_the_home_screen_takes_comments_as_their_corners(ctx)
    # these six last: each leaves no graph in the editor
    await check_a_nodes_body_and_a_comment_below_it(ctx)
    await check_set_selected_leaves_the_parameters_panel_alone(ctx)
    await check_parent_item_hands_a_scene_item_to_python(ctx)
    await check_a_nodes_comment_goes_with_its_node(ctx)
    await check_what_the_selection_getters_give(ctx)
    await check_a_frames_drag_moves_the_nodes_whose_centre_it_holds(ctx)


async def check_describe_graph_lists_the_editors_selection(ctx: Ctx) -> None:
    """describe_graph(selected=True) lists the nodes selected in the editor, one of the graph's two here, counts the
    frames and comments selected too and gives each the line the whole graph's listing gives it, also with no node
    selected; takes the editor's graph by name, refuses another, and says when nothing is selected. The items are
    selected through the graph view, as a person would, since the API can't select."""
    c, G, clouds, slope = ctx.c, ctx.G, ctx.clouds, ctx.slope
    whole = object_lines(text(await c('describe_graph', G)))
    await c('open_graph', G)
    try:
        chosen = text(
            await designer_script(
                c,
                'editor_open_and_zoom/select_items',
                nodes=[slope],
                frames=['Shape'],
                comments=['on the slope', 'below the frame'],
            )
        )
        listed = text(await c('describe_graph', {'selected': True}))
        # REVIEW.md TST-808: one of the graph's two nodes, so that a listing of every node fails. The graph's one frame
        # and two comments, the slope's among them, each on the whole graph's line. The selection's getter gave the two
        # comments in either order, the graph's or the other, from one run to the next (measured)
        the_selection = (
            set(positions(listed)) == {slope}
            and 'also selected: 1 frame, 2 comments' in listed.splitlines()
            and len(whole) == 3
            and 'comment on node %s at ' % slope in '\n'.join(whole)
            and sorted(object_lines(listed)) == sorted(whole)
        )
        check(
            'describe_graph',
            'selected lists only the node selected in the editor, then the frame and comments selected too, each on '
            "the whole graph's line",
            the_selection,
            chosen.strip() + ' | ' + listed,
        )
        given = text(await c('describe_graph', {'selected': True, **G}))
        check('describe_graph', "selected takes the editor's graph by name", the_selection and given == listed, given)
        r_ = await c('describe_graph', {'selected': True, 'graph': 'mcp_selftest_elsewhere'})
        check(
            'describe_graph',
            'selected refuses another graph, naming the one in the editor and saying to have the user open the other',
            r_.is_error
            and "which is '%s', not 'mcp_selftest_elsewhere'" % TEST_GRAPH in text(r_)
            and "To read one in 'mcp_selftest_elsewhere', have the user open it there and select in it." in text(r_),
            text(r_),
        )
        r_ = await c('describe_graph', {'selected': True, 'node_ids': [clouds]})
        check('describe_graph', 'selected refuses node_ids', r_.is_error and 'takes no node_ids' in text(r_), text(r_))
        await designer_script(c, 'editor_open_and_zoom/select_items', nodes=[], frames=[], comments=['below the frame'])
        t = text(await c('describe_graph', {'selected': True}))
        free = [line for line in whole if line.startswith('comment at ')]
        check(
            'describe_graph',
            "selected with no node selected says so, then gives the comment selected the whole graph's line",
            t.splitlines() == ['graph %s: no node selected in the editor, only 1 comment' % TEST_GRAPH, *free]
            and len(free) == 1,
            t,
        )
    finally:
        await designer_script(c, 'editor_open_and_zoom/select_items', nodes=[], frames=[], comments=[])
    t = text(await c('describe_graph', {'selected': True}))
    check(
        'describe_graph',
        'selected says in one line that nothing is selected',
        t.strip() == 'graph %s: nothing selected in the editor' % TEST_GRAPH,
        t,
    )


# after the helpers: selects the one node of the function graph in the editor by its scene item, as selection_facts.py does
# in a graph
SELECTED_IN_A_FUNCTION = dedent("""
    window = _main_window()  # kept while its view is used (_graph_view)
    for item in _graph_view(window).scene().items():
        if item.flags() & QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemIsSelectable:
            item.setSelected(True)
    print('SELECTED=%s' % [n.getDefinition().getId() for n in _ui().getCurrentGraphSelectedNodes()])""")


async def check_describe_graph_refuses_a_function_graph_in_front(ctx: Ctx) -> None:
    """describe_graph(selected=True) refuses plainly with a function graph of the package in the editor, which
    openResourceInEditor makes the current graph (GUIDE.md, Designer UI). A script reads what is selected there, as the
    refusal says."""
    c, G = ctx.c, ctx.G
    if refused(await c('set_function', {'function': 'selection_probe', 'expression': '1.0', **G})):
        return
    try:
        await c('open_graph', {'function': 'selection_probe', **G})
        r_ = await c('describe_graph', {'selected': True})
        check(
            'describe_graph',
            'selected refuses plainly with a function graph in the editor',
            r_.is_error
            and "The graph open in Designer's editor (selection_probe) is not a compositing graph" in text(r_)
            and BY_A_SCRIPT % "read a function graph's" in text(r_),
            text(r_),
        )
        t = text(await c('execute_designer_code', {'code': ctx.helper_source + SELECTED_IN_A_FUNCTION}))
        what = 'getCurrentGraphSelectedNodes gives the node selected in a function graph'
        check('designer facts', what, "SELECTED=['sbs::function::const_float1']" in t, t)
    finally:
        await c('open_graph', G)


# The script runs after the helpers, which run_designer_script doesn't send, and calls their open_graph
WITH_OPEN_GRAPH = dedent("""
    import runpy
    runpy.run_path(%r, {'ARGS': %r, 'OPEN_GRAPH': open_graph})""")
# What graph_views_facts.py prints for each opening, after `<case> | `
VIEWS_ADDED = {
    'A opened': 'its views +1',
    'A opened again': 'its views +0',
    'B opened': 'its views +1',
    'A opened after B': 'its views +1',
    'the self-test graph opened again': 'its views +1',
}


async def check_how_graph_views_come_and_go(ctx: Ctx) -> None:
    """In one call, through the helpers' open_graph: opening a graph other than the editor's adds a graph view, also
    for a graph that has one already, and opening the editor's graph again adds none. Each opening is read as the change
    in the graph's own views. A graph's older views stay in the count, hidden, and the one shown is the last of them in
    getGraphViewIDAt's order, which open_graph's node_id focuses. A later call finds the older views gone: one view
    left in all, the self-test graph's (GUIDE.md, Designer UI). The script works in a package of its own, closed
    again."""
    c = ctx.c
    path = script_path('editor_open_and_zoom/graph_views_facts')
    result = await c(
        'execute_designer_code', {'code': ctx.helper_source + WITH_OPEN_GRAPH % (path, {'graph': TEST_GRAPH})}
    )
    t = text(result)
    if call_failed(result):  # as designer_script says a script's error, which the lines below wouldn't show
        print(t)
        check('execute_designer_code', 'graph_views_facts ran', False, t.strip().splitlines()[-1])
    expect(
        t,
        "opening a graph other than the editor's adds a graph view, also for a graph that has one, opening the editor's "
        'graph again adds none, and the older views stay in the count till the call ends (GUIDE.md, Designer UI)',
        VIEWS_ADDED,
    )
    expect(
        t,
        "the view shown is the last of the graph's views in getGraphViewIDAt's order (GUIDE.md, Designer UI)",
        {"A's views shown": '[False, True]'},
    )
    focused = said(t, "node_id with A's views piled")
    check(
        'open_graph',
        "node_id focuses the view shown, with the graph's views piled in one call",
        focused == 'the node nearest the centre of the view shown: far',
        focused,
    )
    _panel_left(t, 'graph_views_facts.py')
    # the views in all, every graph's, read in later calls until one is left, the self-test graph's. Nothing signals
    # when: read every POLL_S
    want = 'VIEWS=1 %s' % [TEST_GRAPH]
    for _ in range(30):  # a safety net, not the reads expected
        left = text(await designer_script(c, 'editor_open_and_zoom/graph_views'))
        if want in left:
            break
        await asyncio.sleep(POLL_S)
    check(
        'designer facts',
        "a later call finds the older views gone: one view left in all, the self-test graph's (GUIDE.md, Designer UI)",
        want in left,
        left.strip(),
    )


# What parameters_panel_facts.py prints for each case, after `<case> | `
PANEL_GRAPH = 'mcp_selftest_panel'
PANEL_OTHER = PANEL_GRAPH + '_other'


def _shown(scene: int, panel: str) -> str:
    """A case's line: the script's graph stays in the editor throughout."""
    return 'editor=%s scene=%d panel=%s' % (PANEL_GRAPH, scene, panel)


WHAT_THE_PANEL_SHOWS = {
    'the graph opened': _shown(0, PANEL_GRAPH),
    'from the graph, a node': _shown(1, PANEL_GRAPH),
    'from the graph, a dot': _shown(1, PANEL_GRAPH),
    'from the graph, a frame': _shown(1, PANEL_GRAPH),
    'from the graph, a comment': _shown(1, PANEL_GRAPH),
    'from the graph, cleared': _shown(0, PANEL_GRAPH),
    'the other graph selected in the Explorer': _shown(0, PANEL_OTHER),
    'from the other graph, a node': _shown(1, PANEL_OTHER),
    'from the other graph, a dot': _shown(1, PANEL_OTHER),
    'from the other graph, a frame': _shown(1, PANEL_OTHER),
    'from the other graph, a comment': _shown(1, PANEL_OTHER),
    'from the other graph, cleared': _shown(0, PANEL_OTHER),
}


async def check_set_selected_leaves_the_parameters_panel_alone(ctx: Ctx) -> None:
    """setSelected on a node's, a Dot's, a frame's and a comment's scene item, and clearSelection(), leave the
    Properties panel on what it showed, and unloading a package leaves the panel on its graph (GUIDE.md, Designer UI).
    The script reads the panel in a package of its own, from the panel on the graph in the editor, then from the panel
    on another graph, which the Explorer's selection turns it to. It unloads the package with its graph in the editor,
    which leaves no graph there. Then it selects the self-test's graph in the Explorer, which turns the panel to it."""
    c = ctx.c
    t = text(await designer_script(c, 'editor_open_and_zoom/parameters_panel_facts', graph=TEST_GRAPH))
    expect(
        t,
        'setSelected and clearSelection() leave the Properties panel as it was (GUIDE.md, Designer UI)',
        WHAT_THE_PANEL_SHOWS,
    )
    expect(
        t,
        'unloading a package leaves the Properties panel on its graph, and setExplorerSelection of a graph still loaded '
        'turns it to that graph (GUIDE.md, Designer UI)',
        {'the package unloaded': 'panel=%s' % PANEL_GRAPH, 'panel left': TEST_GRAPH},
    )
    # the name our texts give the panel. The dock's own title, `panel=` above, holds only what the panel shows
    expect(t, "the panel's title on screen ends with PROPERTIES", {'the title on screen': TEST_GRAPH + ' - PROPERTIES'})


def _panel_left(t: str, script: str) -> None:
    """The script's line `panel left | <title>`: once it has unloaded its package, it selects the self-test's graph in
    the Explorer, which turns the Properties panel off that package, as the Properties panel check measures (GUIDE.md,
    Designer UI)."""
    left = said(t, 'panel left')
    check('self-test', '%s leaves the Properties panel on the self-test graph' % script, left == TEST_GRAPH, left)


async def check_parent_item_hands_a_scene_item_to_python(ctx: Ctx) -> None:
    """parentItem() on a node's comment item in the graph view hands the node's item to Python, in a package of the
    script's own (GUIDE.md, Designer UI). Skipped in the user's Designer."""
    c = ctx.c
    if ctx.was_running:
        skip(
            'designer facts',
            "parentItem() on a node's comment item",
            "parentItem() is never called in the user's Designer: its guard is measured only on macOS, in Designers the "
            'self-test started',
        )
        return
    t = text(await designer_script(c, 'editor_open_and_zoom/parent_item_facts', graph=TEST_GRAPH))
    expect(
        t,
        "parentItem() on a node's comment item makes the node's item Python's (ownedByPython), and Shiboken.invalidate "
        'at once leaves the item in the view (GUIDE.md, Designer UI)',
        {'owned': 'before=False after=True', 'node items': 'before=2 after=2'},
    )
    _panel_left(t, 'parent_item_facts.py')


async def check_a_nodes_comment_goes_with_its_node(ctx: Ctx) -> None:
    """A comment made with sNewAsChild is its node's: its position is its top-left corner's offset from the node's
    centre, (0, 0) as made, and the graph view draws it there, the item's origin and the top-left corner of its
    rectangle both; it moves with the node, its offset unchanged; deleting the node deletes it, a free comment left. A
    free comment's position is its top-left corner, where the view draws it (GUIDE.md, Nodes and graphs). Read in a
    package of the script's own (node_comment_facts.py). describe_graph's line of a node's comment, which relies on
    this, is read by layout's check_describe_graph_lists_frames_and_comments."""
    c = ctx.c
    t = text(await designer_script(c, 'editor_open_and_zoom/node_comment_facts', graph=TEST_GRAPH))
    expect(
        t,
        "a node's comment sits at an offset from its node's centre, moves with the node and goes with it; a free "
        'comment sits at its position; each drawn from its top-left corner',
        {
            'made': "offset (0, 0), item (0, 0), its top-left (0, 0) from the node's centre",
            'offset set': "offset (-48, 70), item (-48, 70), its top-left (-48, 70) from the node's centre",
            'node moved': "offset (-48, 70), item (-48, 70), its top-left (-48, 70) from the node's centre",
            'node deleted': "comments: ['free']",
            'free': 'position (-500, -300), item (-500, -300), its top-left (-500, -300)',
        },
    )
    _panel_left(t, 'node_comment_facts.py')


async def check_a_nodes_body_and_a_comment_below_it(ctx: Ctx) -> None:
    """getGraphNodeBBox gives a node's body: 96 units square on a levels node, 136.67 high on a Pixel Processor fed
    four images. It gives the taller body at once, before Designer processes any event, as after. A node's comment at
    (-48, the body's bottom + 32) from its centre is drawn there, its top at or below the bottom of the node's scene
    item. A comment's scene item is drawn at its corner at once, before any event, as large as after, and follows a
    change of its text at once: the fits of a frame's nodes and open_graph read it so (REVIEW.md HLP-387). Read in a
    package of the script's own (node_body_facts.py). Where add_comment puts a comment, and a frame's nodes fit:
    check_a_comment_and_a_frame_around_a_tall_nodes_body_in_the_editor, here, and layout's checks out of the editor."""
    c = ctx.c
    t = text(await designer_script(c, 'editor_open_and_zoom/node_body_facts', graph=TEST_GRAPH))
    taller = 'body x -48..48, y -68.3333..68.3333'
    expect(
        t,
        "a node's body as getGraphNodeBBox gives it, and a comment 32 units below it",
        {
            '96 node': 'body x -48..48, y -48..48',
            'taller node, before any event': taller,
            'taller node, after the events': taller,
            'comment on the 96 node': "at (-48, 80), clear of the node's item: True",
            'comment on the taller node': "at (-48, 100.333), clear of the node's item: True",
            'a comment, before any event': '1 item(s) at its corner, as large as after the events: True',
            'its text made two lines, before any event': 'its item taller: True, as large as after the events: True',
        },
    )
    _panel_left(t, 'node_body_facts.py')


async def check_a_comment_and_a_frame_around_a_tall_nodes_body_in_the_editor(ctx: Ctx) -> None:
    """add_comment on a node, with no position, and add_frame around it, the graph in the editor, the node added in the
    same call and named by its ref: each reads the node's body from getGraphNodeBBox. The comment goes 32 units below
    the body, its left edge on the body's, and its line says so. The frame fits 40 units out from the body and the
    comment, as the graph view draws it, and 30 more on top, and its line says it took the comment and nothing of
    96-unit squares (REVIEW.md HLP-387). open_graph's node_ids then shows the node's comment too. A Tile Sampler's body
    is taller than 96 units, which the spot and the fit out of the editor take every node as (layout's checks;
    REVIEW.md HLP-382)."""
    c, G = ctx.c, ctx.G
    await c('open_graph', G)
    t = text(
        await c(
            'apply_edits',
            {
                'ops': [
                    {'op': 'add', 'definition': 'tile_sampler', 'ref': 's', 'position': [1500, 1500]},
                    {'op': 'add_comment', 'text': 'below the body', 'on': 's'},
                    {'op': 'add_frame', 'title': 'Tall', 'nodes': ['s']},
                ],
                **G,
            },
        )
    )
    sampler = refs(t).get('s', '')  # none when the call failed, taken back whole
    if not sampler:  # the run's except reports the call's text (REVIEW.md TST-1312)
        raise RuntimeError('the node and its comment and frame were not added: %s' % t.strip()[-300:])
    try:
        measured = text(await c('execute_designer_code', {'code': GRAPH_OF % TEST_GRAPH + BODY % sampler})).strip()
        body = re.search(r'BODY=(\S+),(\S+),(\S+),(\S+)', measured)
        fitted = text(await c('open_graph', {'node_ids': [sampler], **G}))
        drawn = drawn_rects(text(await designer_script(c, 'shared/drawn_rects', nodes=[], comments=['below the body'])))
        note, seen = drawn.get('COMMENT "below the body"'), drawn.get('VIEW')
        if body is None or note is None:  # the run's except reports it, as the check can't go on (REVIEW.md TST-63)
            raise RuntimeError('the body or the comment was not read: %s | %s' % (measured[-200:], drawn))
        left, top, width, height = (float(v) for v in body.groups())
        listed = object_lines(text(await c('describe_graph', G)))
        at = (round(1500 + left), round(1500 + top + height + 32))
        check(
            'apply_edits',
            "add_comment on a node in the editor: 32 below its body, read from the graph view, a tall node's too",
            top + height > 48
            and 'added comment "below the body" on node %s at (%d, %d), below its node' % (sampler, *at) in t
            and 'comment on node %s at (%d, %d): "below the body"' % (sampler, *at) in listed,
            '%s | %s | %s' % (measured, t, listed),
        )
        # around the body and the comment as drawn. Designer keeps whole units of a frame's size, dropping the
        # fraction, and describe_graph rounds the corner
        x0, y0 = min(1500 + left, note[0]), min(1500 + top, note[1])
        x1, y1 = max(1500 + left + width, note[2]), max(1500 + top + height, note[3])
        at, size = (round(x0 - 40), round(y0 - 70)), (int(x1 - x0 + 80), int(y1 - y0 + 110))
        check(
            'apply_edits',
            'add_frame around a node in the editor: around its body and its comment, read from the graph view, a tall '
            "node's too",
            height > 96
            and 'added frame "Tall" at (%d, %d) size %dx%d, its position and size fitted around 1 node(s) and their 1 '
            'comment(s)\n'
            % (*at, *size)
            in t
            and 'frame "Tall" at (%d, %d) size %dx%d color (0.1, 0.55, 1, 0.25)' % (*at, *size) in listed,
            '%s | %s | %s | %s' % (measured, note, t, listed),
        )
        check(
            'open_graph',
            'node_ids: the nodes and their comments in view, the line saying so',
            'fitted 1 node(s) and their 1 comment(s)' in fitted and seen is not None and holds(seen, note),
            '%s | view %s | comment %s' % (fitted.strip(), seen, note),
        )
    finally:
        await delete_frames(c, 'Tall')
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': sampler}], **G})


async def check_a_column_200_apart_keeps_each_nodes_comment_off_the_node_below(ctx: Ctx) -> None:
    """GUIDE.md's advice, a vertical spacing of 200 for arrange_graph when nodes carry comments: three levels nodes
    arranged in a column, the top one with a default comment of one line below it and the middle one with one of two
    lines. At arrange_graph's default spacing, 150, the one-line comment reaches into the scene item of the node below
    it; 200 apart, neither comment reaches the node below it. Read where the graph view draws them, the graph in the
    editor (designer_scripts/shared/drawn_rects.py; REVIEW.md HLP-387)."""
    c, G = ctx.c, ctx.G
    await c('open_graph', G)
    two = 'first line\nsecond line'
    t = text(
        await c(
            'apply_edits',
            {
                'ops': [
                    *(
                        {'op': 'add', 'definition': 'levels', 'ref': ref, 'position': [3000, y]}
                        for ref, y in (('a', 3000), ('b', 3100), ('c', 3200))
                    ),
                    {'op': 'add_comment', 'text': 'one line', 'on': 'a'},
                    {'op': 'add_comment', 'text': two, 'on': 'b'},
                ],
                **G,
            },
        )
    )
    added = refs(t)
    try:
        column = [added['a'], added['b'], added['c']]  # KeyError when the call failed: the run's except reports it
        gaps: dict[int, tuple[float, float]] = {}
        for spacing in (150, 200):
            await c('arrange_graph', {'node_ids': column, **({} if spacing == 150 else {'spacing': [200, 200]}), **G})
            drawn = drawn_rects(
                text(await designer_script(c, 'shared/drawn_rects', nodes=column[1:], comments=['one line', two]))
            )
            # from each comment's bottom to the top of the next node's item: below 0, the comment reaches into it
            gaps[spacing] = (
                drawn['NODE %s' % column[1]][1] - drawn['COMMENT "one line"'][3],
                drawn['NODE %s' % column[2]][1] - drawn['COMMENT %s' % json.dumps(two)][3],
            )
        check(
            'arrange_graph',
            "a column at the default spacing, 150: a node's comment reaches the node below; 200 apart, comments of one and "
            'two lines reach none',
            gaps[150][0] < 0 and min(gaps[200]) >= 0,
            'from each comment to the next node, at 150 and 200: %s' % gaps,
        )
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': n} for n in added.values()], **G})


# how a frame op's line ends when the fit measured the bodies but took a comment the graph view doesn't draw as its
# corner, as behind Designer's Home screen (REVIEW.md HLP-388, HLP-389)
CORNERS = (
    ", 1 of the comments taken as their top-left corner(s), as the graph view doesn't draw them, so a comment's text may "
    'reach past the frame'
)


async def check_a_frames_nodes_fit_behind_the_home_screen_takes_comments_as_their_corners(ctx: Ctx) -> None:
    """add_frame's nodes with the graph in the editor and Designer's Home screen in front, shown through Help > "Home
    screen..." (show_home_screen.py), as a person can, and read as open_graph finds it (_home_screen). The graph keeps
    its graph view's id, which still reads the bodies, while no graph view is visible to read a comment's drawn size
    from (REVIEW.md HLP-388):
    - the frame's top is 70 above a Tile Sampler's body, taller than 96 units, measured before the Home screen shows;
    - its bottom is 40 below a box of one unit at the top-left corner of the node's comment of three lines, 32 below the
      body (REVIEW.md HLP-390);
    - its line says the comment was taken as its corner, and nothing of 96-unit squares;
    - the call leaves the Home screen in front, as the user put it.
    open_graph, which closes the Home screen, cleans up. The script drives Designer's Help menu as the tools drive its
    menus (GUIDE.md, Designer UI), its wrappers released with its job. Skipped in the user's Designer, as the parentItem
    check is: its menu texts are measured only on macOS, in Designers the self-test started."""
    c, G = ctx.c, ctx.G
    if ctx.was_running:
        skip(
            'apply_edits',
            "add_frame's nodes behind the Home screen",
            "the Home screen is never shown in the user's Designer: its menu is driven only in Designers the self-test "
            'started',
        )
        return
    await c('open_graph', G)
    t = text(
        await c(
            'apply_edits',
            {
                'ops': [
                    {'op': 'add', 'definition': 'tile_sampler', 'ref': 's', 'position': [5000, 5000]},
                    {'op': 'add_comment', 'text': 'behind home\nsecond line\nthird line', 'on': 's'},
                ],
                **G,
            },
        )
    )
    sampler = refs(t).get('s', '')  # none when the call failed, taken back whole
    if not sampler:  # the run's except reports the call's text (REVIEW.md TST-1312)
        raise RuntimeError('the node and its comment were not added: %s' % t.strip()[-300:])
    try:
        measured = text(await c('execute_designer_code', {'code': GRAPH_OF % TEST_GRAPH + BODY % sampler})).strip()
        body = re.search(r'BODY=(\S+),(\S+),(\S+),(\S+)', measured)
        if body is None:  # the run's except reports it, as the check can't go on (REVIEW.md TST-63)
            raise RuntimeError('the body was not read: %s' % measured[-200:])
        left, top, width, height = (float(v) for v in body.groups())
        await designer_script(c, 'editor_open_and_zoom/show_home_screen')
        home = ctx.helper_source + "\nprint('HOME=%s' % (_home_screen() is not None))"
        shown = text(await c('execute_designer_code', {'code': home}))
        t = text(
            await c('apply_edits', {'ops': [{'op': 'add_frame', 'title': 'Behind home', 'nodes': [sampler]}], **G})
        )
        still = text(await c('execute_designer_code', {'code': home}))
        # the comment's corner 32 below the body, a box of one unit there, the frame 40 below it; Designer keeps whole
        # units of a frame's size
        at, size = (round(5000 + left - 40), round(5000 + top - 70)), (int(width + 80), int(height + 32 + 1 + 110))
        check(
            'apply_edits',
            "add_frame's nodes behind the Home screen: the body measured, the node's comment taken as its corner, the "
            'line saying so, the Home screen left in front',
            height > 96
            and 'HOME=True' in shown
            and 'added frame "Behind home" at (%d, %d) size %dx%d, its position and size fitted around 1 node(s) and '
            'their 1 comment(s)%s\n'
            % (*at, *size, CORNERS)
            in t
            and 'HOME=True' in still,
            '%s | %s | %s | %s' % (measured, shown.strip(), t.strip(), still.strip()),
        )
    finally:
        await c('open_graph', G)  # closes the Home screen
        await delete_frames(c, 'Behind home')
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': sampler}], **G})


# A node's body from its centre in the graph view of the graph `g`, its last view, the one shown (GUIDE.md, Graph views):
# `BODY=<left>,<top>,<width>,<height>`
BODY = dedent("""\
    ui = sd.getContext().getSDApplication().getUIMgr()
    views = [ui.getGraphViewIDAt(k) for k in range(ui.getGraphViewIDCount())]
    view = [v for v in views if (shown := ui.getGraphFromGraphViewID(v)) and shown.getIdentifier() == g.getIdentifier()][-1]
    n = g.getNodeFromId(%r)
    box, centre = ui.getGraphNodeBBox(view, n), n.getPosition()
    print('BODY=%%r,%%r,%%r,%%r' %% (box.x - centre.x, box.y - centre.y, box.z, box.w))""")


# What selection_facts.py prints for each case, after `current=` (the graph in the editor)
GRAPH = 'mcp_selftest_selection'
WHAT_IS_SELECTED = {
    'none': '%s scene=0 nodes=[] objects=[]' % GRAPH,
    'two nodes': "%s scene=2 nodes=['levels', 'uniform'] objects=[]" % GRAPH,
    'a dot': "%s scene=1 nodes=['passthrough'] objects=[]" % GRAPH,
    'a frame': "%s scene=1 nodes=[] objects=['SDGraphObjectFrame'] same=True" % GRAPH,
    'a comment': "%s scene=1 nodes=[] objects=['SDGraphObjectComment'] same=True" % GRAPH,
    "a node's comment": "%s scene=1 nodes=[] objects=['SDGraphObjectComment'] same=True" % GRAPH,
    'a pin': "%s scene=1 nodes=[] objects=['SDGraphObjectPin'] same=True" % GRAPH,
    'a link': '%s scene=1 nodes=[] objects=[]' % GRAPH,
}
WHICH_GRAPH = {
    'the same graph opened again': "%s scene=1 nodes=['uniform'] objects=[]" % GRAPH,
    'another graph opened': '%s_other scene=0 nodes=[] objects=[]' % GRAPH,
    'a node selected in it': "%s_other scene=1 nodes=['uniform'] objects=[]" % GRAPH,
    'the first opened again': '%s scene=0 nodes=[] objects=[]' % GRAPH,
}


async def check_what_the_selection_getters_give(ctx: Ctx) -> None:
    """The UI manager's selection getters, as describe_graph(selected=True) relies on them (GUIDE.md, Designer UI), read
    in a package of the script's own, which it closes: the editor is left with no graph, read once its view is gone,
    with the tool's refusal in that state."""
    c = ctx.c
    t = text(await designer_script(c, 'editor_open_and_zoom/selection_facts', graph=TEST_GRAPH))
    _panel_left(t, 'selection_facts.py')
    # the closed graph's view goes when Designer's own event loop runs, between calls, one or two calls later
    # (measured), and the getters give empty arrays till then. Nothing signals it inside a call: read every POLL_S
    for _ in range(30):  # a safety net, not the reads expected
        no_graph = text(await designer_script(c, 'editor_open_and_zoom/no_graph_selection'))
        if 'VIEWS=0' in no_graph:
            break
        await asyncio.sleep(POLL_S)
    lines = {m.group(1): m.group(2) for m in re.finditer(r'^CASE=(.+?) current=(.*)$', t, re.M)}
    for expected, what in (
        (
            WHAT_IS_SELECTED,
            'the selection getters give the nodes selected, a Dot too, and the frames, comments and pins, at once '
            "after setSelected, each reading as getGraphObjects()'s does; empty, not None, when nothing is; a selected "
            'link in neither (GUIDE.md, Designer UI)',
        ),
        (
            WHICH_GRAPH,
            "the selection read is the editor's graph's: the same graph opened again keeps it, another opened gives "
            'its own, and the first opened again has lost it (GUIDE.md, Designer UI)',
        ),
    ):
        wrong = [case for case, line in expected.items() if lines.get(case) != line]
        check('designer facts', what, not wrong, 'differ: %s | %s' % (wrong, t.strip()))
    check(
        'designer facts',
        'with no graph in the editor and no graph view left, the selection getters raise APIException (GUIDE.md, '
        'Designer UI)',
        'CURRENT=None VIEWS=0' in no_graph
        and all(
            re.search(r'^%s=raised APIException\(.*InvalidArgument' % getter, no_graph, re.M)
            for getter in ('getCurrentGraphSelectedNodes', 'getCurrentGraphSelectedObjects')
        ),
        no_graph.strip(),
    )
    # REVIEW.md TST-809: the tool's refusal in that state, read live
    r_ = await c('describe_graph', {'selected': True})
    check(
        'describe_graph',
        'selected refuses plainly with no graph in the editor',
        r_.is_error and "No graph is open in Designer's editor, so nothing is selected there." in text(r_),
        text(r_),
    )


async def check_a_frames_drag_moves_the_nodes_whose_centre_it_holds(ctx: Ctx) -> None:
    """Designer's own drag of a frame by its title bar moves the nodes whose centre lies in the frame's rectangle, a Dot
    too, and a node in two overlapping frames with each: Adobe's rule for what a frame holds (its Frame page), which
    describe_graph(frame=) follows (designer_helpers/describe.py's docstring). Measured in a package of the script's
    own, with nodes 2 graph units inside and outside each edge (frame_drag_facts.py, whose docstring gives the edges at
    a unit's precision). Skipped in the user's Designer, as the parent-item check is: its script drives the graph view
    with synthetic mouse events (GUIDE.md, Designer UI)."""
    c = ctx.c
    if ctx.was_running:
        skip(
            'designer facts',
            "a frame's drag moves the nodes whose centre it holds",
            "a frame is never dragged in the user's Designer: the drag runs only in Designers the self-test started",
        )
        return
    t = text(await designer_script(c, 'editor_open_and_zoom/frame_drag_facts', graph=TEST_GRAPH))
    expect(
        t,
        "a frame's drag moves the nodes whose centre it holds, a Dot too, and a node in two frames with each",
        {
            'A dragged': 'frame moved=True, nodes moved: both, dot inside, inside bottom, inside left, inside right, '
            'inside top',
            'B dragged': 'frame moved=True, nodes moved: both',
        },
    )
    _panel_left(t, 'frame_drag_facts.py')
