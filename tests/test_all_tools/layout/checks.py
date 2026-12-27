"""Snapshots, diffs and readable graphs: snapshot_graph, list_snapshots, diff_graph, arrange_graph, apply_edits' frame
and comment ops, and describe_graph's lines of frames and comments."""

import os
import re
from textwrap import dedent

from test_all_tools.common import (
    GRAPH_OF,
    ROLLED_BACK,
    TEST_GRAPH,
    Ctx,
    JsonSent,
    added_id,
    check,
    delete_comments,
    delete_frames,
    described,
    designer_script,
    frame_descriptions,
    graph_in_editor,
    line_starting,
    object_lines,
    positions,
    refs,
    text,
)

# how a frame op's line ends when it fitted the frame around nodes of a graph not in the editor (REVIEW.md HLP-382), and
# around their comments too (HLP-387)
FIT_96 = ", each taken as a 96-unit square: the graph isn't in the editor, so a taller node may reach past the frame"
FIT_96_COMMENTS = (
    ", each node taken as a 96-unit square and each comment as its top-left corner: the graph isn't in the editor, so "
    "a taller node or a comment's text may reach past the frame"
)


async def run(ctx: Ctx) -> None:
    c, G, clouds, slope, lv, out = ctx.c, ctx.G, ctx.clouds, ctx.slope, ctx.lv, ctx.out
    # --- snapshots, diff, layout, frames
    t = text(await c('snapshot_graph', {'label': 'before tweak', **G}))
    check('snapshot_graph', 'saved', 'snapshot of %s saved' % TEST_GRAPH in t, t)
    snap_path = t.split('saved: ', 1)[1].strip()
    # the package is still unsaved here, so its snapshot has a UID of its own: opened in Designer, it isn't
    # its package (REVIEW.md SRV-42; a saved package's keeps the UID: save/checks.py). Loaded and unloaded in
    # one call, so no second graph of this name is ever open between calls
    t = text(
        await c(
            'execute_designer_code',
            {
                'code': GRAPH_OF % TEST_GRAPH
                + dedent("""\
                    pm = sd.getContext().getSDApplication().getPackageMgr()
                    snap = pm.loadUserPackage(%r)
                    try:
                        print('SNAPSHOT_UID_DIFFERS=%%s' %% (snap.getUID() != g.getPackage().getUID()))
                    finally:
                        pm.unloadUserPackage(snap)""")
                % snap_path
            },
        )
    )
    check(
        'snapshot_graph', 'a snapshot loads with a UID of its own', 'SNAPSHOT_UID_DIFFERS=True' in t, t.strip()[-150:]
    )
    t = text(await c('list_snapshots', G))
    check('list_snapshots', 'lists it', snap_path in t, '')
    t = text(await c('list_snapshots'))
    check('list_snapshots', 'all graphs', snap_path in t, t[:200])
    r_ = await c('diff_graph', {'against': 'no such label', **G})
    check('diff_graph', 'error: unknown snapshot label', r_.is_error and 'no snapshot matching' in text(r_), text(r_))
    await c('apply_edits', {'ops': [{'op': 'set', 'node': lv, 'params': {'levelinhigh': [0.8] * 4}}], **G})
    tmp_node = added_id(text(await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'blur'}], **G})))
    t = text(await c('diff_graph', {'against': 'latest', **G}))
    check(
        'diff_graph',
        'sees param change + new node',
        'levelinhigh' in t and '+ node %s blur' % tmp_node in t,
        t.splitlines()[0],
    )
    t = text(await c('diff_graph', {'against': 'before tweak', **G}))
    check('diff_graph', 'by label', 'levelinhigh' in t, '')
    await c('apply_edits', {'ops': [{'op': 'delete', 'node': tmp_node}], **G})
    # undo the tweak
    await c('apply_edits', {'ops': [{'op': 'set', 'node': lv, 'params': {'levelinhigh': [1.0] * 4}}], **G})
    t = text(await c('diff_graph', {'against': 'latest', **G}))
    check(
        'diff_graph',
        'no differences after reverting',
        'No differences' in t or 'Only node positions' in t,
        t.splitlines()[-1],
    )
    os.remove(snap_path)
    # a change inside a function shows, the loss of its output node by name (REVIEW.md SRV-63)
    fn_node = added_id(text(await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'levels'}], **G})))
    try:
        await c(
            'apply_edits',
            {'ops': [{'op': 'expose', 'node': fn_node, 'param': 'levelinlow', 'input_id': 'diff_in'}], **G},
        )
        await c('snapshot_graph', {'label': 'function kept', **G})
        same = text(await c('diff_graph', {'against': 'function kept', **G}))
        check('diff_graph', 'a function nothing changed compares equal', 'levelinlow' not in same, same)
        await c(
            'execute_designer_code',
            {
                'code': GRAPH_OF % TEST_GRAPH
                + dedent("""\
                    from sd.api.sdproperty import SDPropertyCategory
                    fg = g.getNodeFromId(%r).getPropertyGraph(g.getNodeFromId(%r).getPropertyFromId('levelinlow', SDPropertyCategory.Input))
                    fg.setOutputNode(fg.getNodes()[0], False)""")
                % (fn_node, fn_node)
            },
        )
        t = text(await c('diff_graph', {'against': 'function kept', **G}))
        check('diff_graph', 'a function losing its output node shows', 'levelinlow' in t and 'no output' in t, t)
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': fn_node}], **G})
        await c('remove_graph_input', {'input_id': 'diff_in', **G})
    if os.path.isfile(snap_path + '.json'):  # its note of the package (REVIEW.md SRV-34)
        os.remove(snap_path + '.json')
    if not os.listdir(os.path.dirname(snap_path)):
        os.rmdir(os.path.dirname(snap_path))
    # an id that names no node is refused, nothing moved (REVIEW.md HLP-47)
    before = text(await c('describe_graph', G))
    r_ = await c('arrange_graph', {'node_ids': [clouds, slope, 'no_such_node'], **G})
    after = text(await c('describe_graph', G))
    check(
        'arrange_graph',
        'an unknown id is refused, nothing moved',
        r_.is_error and "node 'no_such_node' not found" in text(r_) and before == after,
        text(r_).strip()[-120:],
    )
    # describe_graph says which ids it didn't find, instead of dropping them (REVIEW.md HLP-47)
    t = text(await c('describe_graph', {'node_ids': [clouds, 'no_such_node'], **G}))
    check(
        'describe_graph',
        'an unknown id in node_ids is named',
        'not found: no_such_node' in t and '%s instance:' % clouds in t,
        t.strip()[-150:],
    )
    t = text(await c('arrange_graph', G))
    check('arrange_graph', 'columns by data flow', 'arranged' in t and 'column' in t, t)
    t = text(await c('describe_graph', G))
    x_of = {
        l.split()[0]: int(re.search(r'@\((-?\d+),', l).group(1))  # type: ignore[union-attr]  # '@(' lines match
        for l in t.splitlines()
        if '@(' in l
    }
    check('arrange_graph', 'upstream left of downstream', x_of[clouds] < x_of[slope] < x_of[lv] < x_of[out], str(x_of))
    # two frames and two comments, for describe_graph's count below. The ops' own checks are check_*_by_ops
    await c(
        'apply_edits',
        {
            'ops': [
                {'op': 'add_frame', 'title': 'Shape', 'nodes': [clouds, slope], 'color': [0.2, 0.4, 0.8]},
                {'op': 'add_comment', 'text': 'self-test note', 'on': lv},
                {'op': 'add_comment', 'text': 'free note', 'position': [0, -300]},
                {'op': 'add_frame', 'title': 'Described', 'nodes': [lv], 'description': 'why this frame'},
            ],
            **G,
        },
    )
    await c('arrange_graph', {'node_ids': [clouds, slope], 'spacing': [300, 150], **G})
    xs = positions(text(await c('describe_graph', G)))
    check('arrange_graph', 'node_ids + spacing', abs(xs[slope][0] - xs[clouds][0] - 300) < 1, str(xs))
    await c('arrange_graph', G)
    t = text(await c('describe_graph', {'limit': 2, **G}))
    check('describe_graph', 'limit', re.search(r'\.\.\. \d+ more nodes', t) is not None, t.splitlines()[-1])
    t = text(await c('describe_graph', G))
    check(
        'describe_graph',
        'lists frames + comments',
        "frames: 'Shape', 'Described'" in t and 'comments: 2' in t,
        next((l for l in t.splitlines() if 'frames' in l), t.splitlines()[1]),
    )
    t = text(await c('describe_node', {'definition': 'bevel'}))
    check('describe_node', 'library slider range', 'range -1.0..1.0' in t, '')
    await check_describe_graph_lists_frames_and_comments(ctx)
    await check_a_move_from_the_origin_shows_both_positions(ctx)
    await check_describe_graph_lists_the_nodes_in_a_frame(ctx)
    await check_describe_graph_lists_what_feeds_a_node(ctx)
    await check_a_part_listed_says_what_it_feeds_outside(ctx)
    await check_describe_graph_summarises_the_graph(ctx)
    await check_frames_added_edited_and_deleted_by_ops(ctx)
    await check_nodes_refits_a_frame_after_its_nodes_moved(ctx)
    await check_position_and_size_set_a_frame_over_its_nodes(ctx)
    await check_comments_added_edited_and_deleted_by_ops(ctx)
    await check_a_nodes_comment_goes_below_a_96_unit_node_out_of_the_editor(ctx)
    await check_at_names_one_of_two_frames_or_comments_alike(ctx)
    await check_ops_naming_identical_comments_each_take_one(ctx)
    await check_ops_naming_identical_frames_each_take_one(ctx)
    await check_a_frames_nodes_fit_takes_their_comments_out_of_the_editor(ctx)
    await check_names_are_matched_against_the_graph_before_the_call(ctx)
    await check_frame_and_comment_refusals_leave_the_graph_unchanged(ctx)
    await check_undo_edits_takes_back_a_call_of_frame_and_comment_ops(ctx)
    await check_a_failed_call_after_an_add_frame_leaves_no_frame(ctx)


async def check_describe_graph_lists_frames_and_comments(ctx: Ctx) -> None:
    """describe_graph lists each frame, then each comment, a line each: a frame's title, top-left corner, size and
    colour, a comment's top-left corner and text. Positions are in the graph's coordinates, and they and sizes are
    rounded to whole units, the colour to 2 decimals. Titles and texts are written as JSON writes a string. A node's
    comment shows at its node's centre plus its offset. A pin is listed nowhere (describe_graph's docstring: "Pins
    aren't listed"). The frames, the comments and the pin are made by frames_and_comments.py, its docstring giving
    where, on a blur added far from the chain."""
    c, G = ctx.c, ctx.G
    blur = added_id(
        text(await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'blur', 'position': [2000, -2000]}], **G}))
    )
    try:
        await designer_script(c, 'layout/frames_and_comments', graph=TEST_GRAPH, node=blur, remove=False)
        t = text(await c('describe_graph', G))
        wanted = [
            'frame "Listed A" at (100, -2001) size 300x200 color (0.1, 0.55, 1, 0.25)',
            'frame "Listed B" at (500, -2000) size 240x150 color (0.2, 0.4, 0.6, 0.5)',
            r'comment at (-401, -1800): "a \"quoted\" line\nand a second, caf\u00e9"',
            'comment on node %s at (1952, -1930): "on the blur"' % blur,
        ]
        check(
            'describe_graph',
            "a line per frame, then per comment: positions in the graph's coordinates, rounded, a node's comment's "
            "from its node's centre, a frame's size and colour, a comment's text quoted",
            [line for line in t.splitlines() if line in wanted] == wanted,
            t,
        )
        check('describe_graph', 'a pin is listed nowhere', 'pin text' not in t and '(0, -1700)' not in t, t)
    finally:
        await designer_script(c, 'layout/frames_and_comments', graph=TEST_GRAPH, node=blur, remove=True)
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': blur}], **G})


async def check_describe_graph_lists_the_nodes_in_a_frame(ctx: Ctx) -> None:
    """describe_graph(frame=) lists the nodes whose centre lies in the frame's rectangle, a node in two overlapping frames
    in each, and finds a title in another case too. An unknown title is refused, naming the frames (ROADMAP item 129).
    add_frame ops draw Arches around a and b and Pillars around b and c, in a row far below the chain; d lies in
    neither."""
    c, G = ctx.c, ctx.G
    t = text(
        await c(
            'apply_edits',
            {
                'ops': [
                    {'op': 'add', 'definition': 'blur', 'ref': ref, 'position': [x, 3000]}
                    for ref, x in (('a', 0), ('b', 300), ('c', 600), ('d', 1200))
                ],
                **G,
            },
        )
    )
    added = refs(t)
    try:
        await c(
            'apply_edits',
            {
                'ops': [
                    {'op': 'add_frame', 'title': 'Arches', 'nodes': [added['a'], added['b']]},
                    {'op': 'add_frame', 'title': 'Pillars', 'nodes': [added['b'], added['c']]},
                ],
                **G,
            },
        )
        t = text(await c('describe_graph', {'frame': 'Arches', **G}))
        check(
            'describe_graph',
            'frame: the nodes whose centre it holds',
            set(positions(t)) == {added['a'], added['b']} and "; frame 'Arches': 2 nodes" in t,
            t,
        )
        t = text(await c('describe_graph', {'frame': 'pillars', **G}))
        check(
            'describe_graph',
            'frame: a title in another case, a node in two overlapping frames listed in each',
            set(positions(t)) == {added['b'], added['c']} and "; frame 'Pillars': 2 nodes" in t,
            t,
        )
        r_ = await c('describe_graph', {'frame': 'Walls', **G})
        check(
            'describe_graph',
            'frame: an unknown title is refused, naming the frames',
            r_.is_error and "no frame titled 'Walls'; frames: " in text(r_) and "'Arches', 'Pillars'" in text(r_),
            text(r_),
        )
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': n} for n in added.values()], **G})
        await delete_frames(c, 'Arches', 'Pillars')


async def check_describe_graph_lists_what_feeds_a_node(ctx: Ctx) -> None:
    """describe_graph(upstream_of=) lists the node, then the nodes feeding it, nearest first, and depth stops the walk
    that many steps back. A branch fed by the chain, which doesn't feed the node, isn't listed, nor the output the node
    feeds. A node the graph lacks is refused (ROADMAP item 130)."""
    c, G, clouds, slope, lv = ctx.c, ctx.G, ctx.clouds, ctx.slope, ctx.lv
    branch = added_id(
        text(
            await c(
                'apply_edits',
                {
                    'ops': [
                        {'op': 'add', 'definition': 'blur', 'ref': 'branch', 'position': [0, 400]},
                        {'op': 'connect', 'from': slope, 'to': 'branch', 'input': 'input1'},
                    ],
                    **G,
                },
            )
        )
    )
    try:
        t = text(await c('describe_graph', {'upstream_of': lv, **G}))
        check(
            'describe_graph',
            'upstream_of: the node, then what feeds it, nearest first',
            list(positions(t)) == [lv, slope, clouds] and '; upstream of %s: 3 nodes, 2 steps back' % lv in t,
            t,
        )
        t = text(await c('describe_graph', {'upstream_of': lv, 'depth': 1, **G}))
        check(
            'describe_graph',
            'upstream_of: depth stops the walk that many steps back',
            list(positions(t)) == [lv, slope] and '; upstream of %s: 2 nodes, 1 step back' % lv in t,
            t,
        )
        r_ = await c('describe_graph', {'upstream_of': 'no_such_node', **G})
        check(
            'describe_graph',
            'upstream_of: a node the graph lacks is refused',
            r_.is_error and "node 'no_such_node' not found" in text(r_),
            text(r_),
        )
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': branch}], **G})


async def check_a_part_listed_says_what_it_feeds_outside(ctx: Ctx) -> None:
    """A listing of some nodes says what each feeds outside it: the node fed, with its frame, or an output with its
    identifier; through Dots, as the user follows a portal; and nothing for a whole graph's listing. Two fresh Claudes
    read a frame alone, and told the user that it doesn't reach the base colour, which it did."""
    c, G = ctx.c, ctx.G
    t = text(
        await c(
            'apply_edits',
            {
                'ops': [
                    {'op': 'add', 'definition': 'blur', 'ref': 'a', 'position': [0, 3000]},
                    {'op': 'add', 'definition': 'blur', 'ref': 'b', 'position': [300, 3000]},
                    {'op': 'add', 'definition': 'passthrough', 'ref': 'sends', 'position': [0, 3600]},
                    {'op': 'add', 'definition': 'passthrough', 'ref': 'receives', 'position': [900, 3600]},
                    {'op': 'add', 'definition': 'blur', 'ref': 'tint', 'position': [1200, 3000]},
                    {
                        'op': 'add',
                        'definition': 'output',
                        'ref': 'out',
                        'position': [1800, 3000],
                        'identifier': 'rough',
                    },
                    {'op': 'connect', 'from': 'a', 'to': 'b', 'input': 'input1'},
                    {'op': 'connect', 'from': 'a', 'to': 'sends', 'input': 'input'},
                    {'op': 'connect', 'from': 'sends', 'to': 'receives', 'input': 'input'},
                    {'op': 'connect', 'from': 'receives', 'to': 'tint', 'input': 'input1'},
                    {'op': 'connect', 'from': 'b', 'to': 'out', 'input': 'inputNodeOutput'},
                    {'op': 'add_frame', 'title': 'Planks', 'nodes': ['a', 'b']},
                    {'op': 'add_frame', 'title': 'Colour', 'nodes': ['tint']},
                ],
                **G,
            },
        )
    )
    n = refs(t)
    try:
        tint, rough = "%s blur (frame 'Colour')" % n['tint'], "%s output 'rough'" % n['out']
        for what, args, said in (
            ('frame', {'frame': 'Planks'}, {'a': tint, 'b': rough}),
            ('node_ids', {'node_ids': [n['a']]}, {'a': "%s blur (frame 'Planks'), %s" % (n['b'], tint)}),
            ('upstream_of', {'upstream_of': n['out']}, {'out': '', 'b': '', 'a': tint}),
            ('the whole graph', {}, dict.fromkeys(n, '')),
        ):
            t = text(await c('describe_graph', {**args, **G}))
            fed = {ref: line_starting(t, node + ' ').partition('  feeds outside: ')[2] for ref, node in n.items()}
            listed = {ref: fed[ref] for ref in n if line_starting(t, n[ref] + ' ')}
            check('describe_graph', 'what a node feeds outside the listing: %s' % what, listed == said, t)
        t = text(await c('describe_graph', {'limit': 1, **G}))
        check(
            'describe_graph',
            'what a node feeds outside the listing: one cut by limit',
            '  feeds outside: %s ' % ctx.slope in line_starting(t, ctx.clouds + ' '),
            t,
        )
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': node} for node in n.values()], **G})
        await delete_frames(c, 'Planks', 'Colour')


async def check_a_move_from_the_origin_shows_both_positions(ctx: Ctx) -> None:
    """Designer writes no position for a node at (0, 0): diff_graph read none there, and a move from it showed as
    'moved  -> ...' (ROADMAP item 63)."""
    c, G = ctx.c, ctx.G
    node = added_id(
        text(await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'blur', 'position': [0, 0]}], **G}))
    )
    try:
        await c('snapshot_graph', {'label': 'at the origin', **G})
        await c('apply_edits', {'ops': [{'op': 'move', 'node': node, 'position': [150, 75]}], **G})
        t = text(await c('diff_graph', {'against': 'at the origin', 'show_positions': True, **G}))
        moved = next((l for l in t.splitlines() if l.startswith('~ node %s' % node)), t)
        check(
            'diff_graph',
            'a move from (0, 0) shows both positions',
            re.search(r'~ node %s blur: moved 0 0 0 -> 150 75 0' % node, t) is not None,
            moved,
        )
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': node}], **G})


async def check_describe_graph_summarises_the_graph(ctx: Ctx) -> None:
    """describe_graph(summary=True) gives an overview instead of the nodes (ROADMAP item 128): the output, its own node
    and the node feeding it; the node types, the two library graphs among them; each frame's node count by the rule
    frame= follows, and the nodes in none; the library graphs instanced, from Designer's library; the package's function
    graphs, none here; and a blur added beside the chain, which feeds nothing. add_frame ops draw Source around clouds
    and slope, and Filter around levels; the output and the blur lie in neither."""
    c, G, clouds, slope, lv, out = ctx.c, ctx.G, ctx.clouds, ctx.slope, ctx.lv, ctx.out
    lone = added_id(
        text(await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'blur', 'position': [0, 3000]}], **G}))
    )
    try:
        await c(
            'apply_edits',
            {
                'ops': [
                    {'op': 'add_frame', 'title': 'Source', 'nodes': [clouds, slope]},
                    {'op': 'add_frame', 'title': 'Filter', 'nodes': [lv]},
                ],
                **G,
            },
        )
        t = text(await c('describe_graph', {'summary': True, **G}))
        outputs = line_starting(t, 'outputs')
        check(
            'describe_graph',
            'summary: the output, its own node and the node feeding it',
            t.startswith('graph %s: 5 nodes\n' % TEST_GRAPH)
            and re.fullmatch(r'outputs \(1\): \S+ \(node %s, usage [\w,]+\) <- %s' % (out, lv), outputs) is not None
            and '@(' not in t,  # no node lines
            t,
        )
        check(
            'describe_graph',
            'summary: the node types',
            line_starting(t, 'node types')
            == 'node types (5): 1 blur, 1 instance:noise_clouds_2.sbs/clouds_2, 1 instance:slope_blur_grayscale_2, '
            '1 levels, 1 output',  # three library graphs are named clouds_2
            t,
        )
        frames = line_starting(t, 'frames')
        check(
            'describe_graph',
            "summary: each frame's node count, and the nodes in none",
            "'Source' 2 nodes" in frames and "'Filter' 1 node" in frames and frames.endswith('; in no frame: 2 nodes'),
            frames,
        )
        check(
            'describe_graph',
            "summary: the library graphs instanced, from Designer's library",
            line_starting(t, 'dependency graphs')
            == "dependency graphs (2): noise_clouds_2.sbs/clouds_2 x1 (Designer's library), slope_blur_grayscale_2 x1 "
            "(Designer's library)",
            t,
        )
        check(
            'describe_graph',
            'summary: no function graph, and the node that feeds nothing',
            'function graphs: none\nnodes feeding nothing (1): %s blur' % lone in t,
            t,
        )
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': lone}], **G})
        await delete_frames(c, 'Source', 'Filter')


async def check_frames_added_edited_and_deleted_by_ops(ctx: Ctx) -> None:
    """apply_edits' add_frame fits a frame around its nodes, 40 units out and 30 more on top for the title, or takes
    a position and a size, Designer keeping whole units of the size; edit_frame changes each field given; delete_frame
    deletes it. Each op's line says what it did, as describe_graph lists the frame, which the check reads back. The
    descriptions, which describe_graph doesn't list, are read in Designer."""
    c, G = ctx.c, ctx.G
    t = text(
        await c(
            'apply_edits',
            {
                'ops': [
                    {'op': 'add', 'definition': 'blur', 'ref': 'a', 'position': [4000, 1000]},
                    {'op': 'add', 'definition': 'blur', 'ref': 'b', 'position': [4300, 1000]},
                    {
                        'op': 'add_frame',
                        'title': 'Ops A',
                        'nodes': ['a', 'b'],
                        'color': [0.2, 0.4, 0.6, 0.5],
                        'description': 'first',
                    },
                    {'op': 'add_frame', 'title': 'Ops B', 'position': [4000, 1500], 'size': [300.4, 200.6]},
                ],
                **G,
            },
        )
    )
    added = refs(t)
    try:
        listed = text(await c('describe_graph', G))
        check(
            'apply_edits',
            'add_frame: around its nodes, or at a position and a size, Designer keeping whole units of it',
            'added frame "Ops A" at (3912, 882) size 476x206, its position and size fitted around 2 node(s)%s' % FIT_96
            in t
            and 'added frame "Ops B" at (4000, 1500) size 300x200\n' in t
            and [line for line in object_lines(listed) if '"Ops ' in line]
            == [
                'frame "Ops A" at (3912, 882) size 476x206 color (0.2, 0.4, 0.6, 0.5)',
                'frame "Ops B" at (4000, 1500) size 300x200 color (0.1, 0.55, 1, 0.25)',
            ],
            t + ' | ' + listed,
        )
        r_ = await c(
            'apply_edits',
            {
                'ops': [
                    {
                        'op': 'edit_frame',
                        'frame': 'Ops A',
                        'title': 'Ops A2',
                        'color': [1, 0, 0],
                        'description': 'second',
                    },
                    {'op': 'edit_frame', 'frame': 'Ops B', 'position': [4100, 1600], 'size': [250, 120]},
                ],
                **G,
            },
        )
        t = text(r_)
        check(
            'apply_edits',
            "edit_frame: each field given, old -> new, on the frame's line",
            'edited frame "Ops A" at (3912, 882): title "Ops A" -> "Ops A2", color (0.2, 0.4, 0.6, 0.5) -> (1, 0, 0, '
            '1), description "first" -> "second"'
            in t
            and 'edited frame "Ops B" at (4000, 1500): position (4000, 1500) -> (4100, 1600), size 300x200 -> 250x120'
            in t,
            t,
        )
        t = text(await c('describe_graph', G))
        descriptions = await frame_descriptions(c)
        check(
            'apply_edits',
            'edit_frame: the frame changed as said, its title, colour, description, position and size',
            [line for line in object_lines(t) if '"Ops ' in line]
            == [
                'frame "Ops A2" at (3912, 882) size 476x206 color (1, 0, 0, 1)',
                'frame "Ops B" at (4100, 1600) size 250x120 color (0.1, 0.55, 1, 0.25)',
            ]
            and [d for d in descriptions if d[0].startswith('Ops ')] == [('Ops A2', 'second'), ('Ops B', '')],
            t + ' | ' + str(descriptions),
        )
        t = text(
            await c(
                'apply_edits',
                {'ops': [{'op': 'delete_frame', 'frame': 'Ops A2'}, {'op': 'delete_frame', 'frame': 'Ops B'}], **G},
            )
        )
        listed = text(await c('describe_graph', G))
        check(
            'apply_edits',
            'delete_frame: the frames gone, each line saying which',
            'deleted frame "Ops A2" at (3912, 882)' in t
            and 'deleted frame "Ops B" at (4100, 1600)' in t
            and '"Ops ' not in listed,
            t + ' | ' + listed,
        )
    finally:
        await delete_frames(c, 'Ops A', 'Ops A2', 'Ops B')
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': n} for n in added.values()], **G})


async def check_nodes_refits_a_frame_after_its_nodes_moved(ctx: Ctx) -> None:
    """edit_frame's nodes fits the frame again around its nodes once both moved, as add_frame fits it, its corner and
    its size; its line says so, with the position and size before and after."""
    c, G = ctx.c, ctx.G
    added = refs(
        text(
            await c(
                'apply_edits',
                {
                    'ops': [
                        {'op': 'add', 'definition': 'blur', 'ref': 'a', 'position': [4000, 2000]},
                        {'op': 'add', 'definition': 'blur', 'ref': 'b', 'position': [4300, 2000]},
                        {'op': 'add_frame', 'title': 'Refit', 'nodes': ['a', 'b']},
                    ],
                    **G,
                },
            )
        )
    )
    try:
        t = text(
            await c(
                'apply_edits',
                {
                    'ops': [
                        {'op': 'move', 'node': added['a'], 'position': [3900, 1900]},
                        {'op': 'move', 'node': added['b'], 'position': [4300, 2300]},
                        {'op': 'edit_frame', 'frame': 'Refit', 'nodes': [added['a'], added['b']]},
                    ],
                    **G,
                },
            )
        )
        listed = text(await c('describe_graph', G))
        check(
            'apply_edits',
            'edit_frame: nodes refits the frame around its nodes after they moved, its corner and its size',
            'edited frame "Refit" at (3912, 1882): position (3912, 1882) -> (3812, 1782), size 476x206 -> 576x606, its '
            'position and size fitted around 2 node(s)%s'
            % FIT_96
            in t
            and 'frame "Refit" at (3812, 1782) size 576x606 color (0.1, 0.55, 1, 0.25)' in object_lines(listed),
            t + ' | ' + listed,
        )
    finally:
        await delete_frames(c, 'Refit')
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': n} for n in added.values()], **G})


async def check_position_and_size_set_a_frame_over_its_nodes(ctx: Ctx) -> None:
    """add_frame and edit_frame given nodes, a position and a size: the frame takes the position and the size, not the
    fit around the nodes, and each line says so (REVIEW.md TST-1311, HLP-379)."""
    c, G = ctx.c, ctx.G
    n = added_id(
        text(await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'blur', 'position': [4000, 2700]}], **G}))
    )
    try:
        t = text(
            await c(
                'apply_edits',
                {
                    'ops': [
                        {
                            'op': 'add_frame',
                            'title': 'Given',
                            'nodes': [n],
                            'position': [4500, 2600],
                            'size': [150, 90],
                        },
                        {'op': 'add_frame', 'title': 'Placed', 'nodes': [n], 'position': [4700, 2600]},
                    ],
                    **G,
                },
            )
        )
        t += text(
            await c(
                'apply_edits',
                {
                    'ops': [
                        {
                            'op': 'edit_frame',
                            'frame': 'Placed',
                            'nodes': [n],
                            'position': [4900, 2600],
                            'size': [120, 80],
                        },
                    ],
                    **G,
                },
            )
        )
        listed = object_lines(text(await c('describe_graph', G)))
        check(
            'apply_edits',
            'position and size set a frame over the fit around its nodes, in add_frame and edit_frame',
            'added frame "Given" at (4500, 2600) size 150x90, its position and size as given, not fitted around its 1 '
            'node(s)'
            in t
            and 'added frame "Placed" at (4700, 2600) size 176x206, its size fitted around 1 node(s) and its position as '
            'given%s'
            % FIT_96
            in t
            and 'edited frame "Placed" at (4700, 2600): position (4700, 2600) -> (4900, 2600), size 176x206 -> 120x80, '
            'its position and size as given, not fitted around its 1 node(s)'
            in t
            and 'frame "Given" at (4500, 2600) size 150x90 color (0.1, 0.55, 1, 0.25)' in listed
            and 'frame "Placed" at (4900, 2600) size 120x80 color (0.1, 0.55, 1, 0.25)' in listed,
            t + ' | ' + str(listed),
        )
    finally:
        await delete_frames(c, 'Given', 'Placed')
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': n}], **G})


async def check_comments_added_edited_and_deleted_by_ops(ctx: Ctx) -> None:
    """add_comment makes a free comment at its position, or a node's at a position given in the graph's coordinates;
    edit_comment changes a comment's text and position, a node's comment staying its node's, so that it moves with
    it; delete_comment deletes a free comment and a node's, the node staying. Each op's line says what it did, where
    describe_graph lists the comment."""
    c, G = ctx.c, ctx.G
    n = added_id(
        text(await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'blur', 'position': [4000, 3000]}], **G}))
    )
    try:
        t = text(
            await c(
                'apply_edits',
                {
                    'ops': [
                        {'op': 'add_comment', 'text': 'free ops note', 'position': [3800.4, 2800.6]},
                        {'op': 'add_comment', 'text': 'placed note', 'on': n, 'position': [4100, 3100]},
                    ],
                    **G,
                },
            )
        )
        listed = object_lines(text(await c('describe_graph', G)))
        check(
            'apply_edits',
            "add_comment: a free one at its position, a node's at a position in the graph's coordinates",
            'added comment "free ops note" at (3800, 2801)' in t
            and 'added comment "placed note" on node %s at (4100, 3100)' % n in t
            and 'comment at (3800, 2801): "free ops note"' in listed
            and 'comment on node %s at (4100, 3100): "placed note"' % n in listed,
            t + ' | ' + str(listed),
        )
        t = text(
            await c(
                'apply_edits',
                {
                    'ops': [
                        {
                            'op': 'edit_comment',
                            'comment': 'free ops note',
                            'text': 'free note edited',
                            'position': [3700, 2700],
                        },
                        {'op': 'edit_comment', 'comment': 'placed note', 'on': n, 'position': [4200, 3200]},
                        {'op': 'move', 'node': n, 'position': [4500, 3500]},
                    ],
                    **G,
                },
            )
        )
        listed = object_lines(text(await c('describe_graph', G)))
        check(
            'apply_edits',
            "edit_comment: its text and position, a node's comment staying its node's as the node moves",
            'edited comment "free ops note" at (3800, 2801): text "free ops note" -> "free note edited", position '
            '(3800, 2801) -> (3700, 2700)'
            in t
            and 'edited comment "placed note" on node %s at (4100, 3100): position (4100, 3100) -> (4200, 3200)' % n
            in t
            and 'comment at (3700, 2700): "free note edited"' in listed
            and 'comment on node %s at (4700, 3700): "placed note"' % n in listed,
            t + ' | ' + str(listed),
        )
        t = text(
            await c(
                'apply_edits',
                {
                    'ops': [
                        {'op': 'delete_comment', 'comment': 'free note edited'},
                        {'op': 'delete_comment', 'comment': 'placed note', 'on': int(n)},  # a JSON number
                    ],
                    **G,
                },
            )
        )
        listed_text = text(await c('describe_graph', G))
        check(
            'apply_edits',
            "delete_comment: a free comment and a node's gone, the node kept, each line saying which",
            'deleted comment "free note edited" at (3700, 2700)' in t
            and 'deleted comment "placed note" on node %s at (4700, 3700)' % n in t
            and not [
                line for line in object_lines(listed_text) if line.endswith(('"free note edited"', '"placed note"'))
            ]
            and n in positions(listed_text),
            t + ' | ' + listed_text,
        )
    finally:
        await delete_comments(c, 'free ops note', 'free note edited')
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': n}], **G})


async def check_a_nodes_comment_goes_below_a_96_unit_node_out_of_the_editor(ctx: Ctx) -> None:
    """add_comment on a node added in the same call, named by its ref, with no position, in a graph not in the editor,
    where no graph view gives the node's body (getGraphNodeBBox needs one): the comment goes at (-48, 80) from the
    node's centre, 32 below a 96-unit body (editor_open_and_zoom's designer facts of a node's body), and its line says
    that a taller node may hide its top. The comment in the editor: editor_open_and_zoom's check."""
    c, G = ctx.c, ctx.G
    shown = await graph_in_editor(c)
    t = text(
        await c(
            'apply_edits',
            {
                'ops': [
                    {'op': 'add', 'definition': 'blur', 'ref': 'n', 'position': [4000, 4000]},
                    {'op': 'add_comment', 'text': 'below by default', 'on': 'n'},
                ],
                **G,
            },
        )
    )
    n = refs(t).get('n', '')  # none when the call failed, taken back whole
    try:
        listed = object_lines(text(await c('describe_graph', G)))
        check(
            'apply_edits',
            'add_comment on a node out of the editor: below a 96-unit node, the line saying a taller one may hide it',
            shown != TEST_GRAPH
            and 'added comment "below by default" on node %s at (3952, 4080), below where a 96-unit node ends: the '
            "graph isn't in the editor, so a taller node may hide its top"
            % n
            in t
            and 'comment on node %s at (3952, 4080): "below by default"' % n in listed,
            'in the editor: %r | %s | %s' % (shown, t, listed),
        )
    finally:
        if n:
            await c('apply_edits', {'ops': [{'op': 'delete', 'node': n}], **G})


async def check_at_names_one_of_two_frames_or_comments_alike(ctx: Ctx) -> None:
    """Two frames with one title and two comments with one text: at, the position describe_graph lists, names one of
    each for an edit and the other for a delete, and only the one named changes."""
    c, G = ctx.c, ctx.G
    try:
        await c(
            'apply_edits',
            {
                'ops': [
                    {'op': 'add_frame', 'title': 'Twin', 'position': [4000, 5000], 'size': [100, 100]},
                    {'op': 'add_frame', 'title': 'Twin', 'position': [4200, 5000], 'size': [100, 100]},
                    {'op': 'add_comment', 'text': 'twin note', 'position': [4000, 5200]},
                    {'op': 'add_comment', 'text': 'twin note', 'position': [4200, 5200]},
                ],
                **G,
            },
        )
        t = text(
            await c(
                'apply_edits',
                {
                    'ops': [
                        # within the listing's rounding (REVIEW.md HLP-378)
                        {'op': 'edit_frame', 'frame': 'Twin', 'at': [4200.4, 4999.6], 'title': 'Twin right'},
                        {'op': 'delete_frame', 'frame': 'Twin', 'at': [4000, 5000]},
                        {'op': 'edit_comment', 'comment': 'twin note', 'at': [4200, 5200], 'text': 'twin edited'},
                        {'op': 'delete_comment', 'comment': 'twin note', 'at': [4000, 5200]},
                    ],
                    **G,
                },
            )
        )
        listed = [
            line for line in object_lines(text(await c('describe_graph', G))) if '"Twin' in line or '"twin' in line
        ]
        check(
            'apply_edits',
            'at names one of two frames titled alike, and one of two comments alike, for an edit and a delete',
            listed
            == [
                'frame "Twin right" at (4200, 5000) size 100x100 color (0.1, 0.55, 1, 0.25)',
                'comment at (4200, 5200): "twin edited"',
            ],
            t + ' | ' + str(listed),
        )
    finally:
        await delete_frames(c, 'Twin', 'Twin right')
        await delete_comments(c, 'twin note', 'twin edited')


async def check_ops_naming_identical_comments_each_take_one(ctx: Ctx) -> None:
    """Two comments alike in all describe_graph lists of them, as a retry leaves them: nothing tells them apart, so an
    op naming them takes one, and a later op of the call another (REVIEW.md HLP-374). An edit_comment then a
    delete_comment leave the edited one, each line numbering its copy in the order describe_graph lists them (the user,
    2026-12-11)."""
    c, G = ctx.c, ctx.G
    copy: dict[str, JsonSent] = {'op': 'add_comment', 'text': 'copy note', 'position': [4000, 10000]}
    try:
        await c('apply_edits', {'ops': [copy, copy], **G})
        r_ = await c(
            'apply_edits',
            {
                'ops': [
                    {'op': 'edit_comment', 'comment': 'copy note', 'text': 'copy edited'},
                    {'op': 'delete_comment', 'comment': 'copy note'},
                ],
                **G,
            },
        )
        listed = [line for line in object_lines(text(await c('describe_graph', G))) if '"copy ' in line]
        check(
            'apply_edits',
            'two ops naming identical comments take one each, the lines numbering it: one edited and left, one deleted',
            'edited comment "copy note" at (4000, 10000), copy 1 of 2 identical comments: text "copy note" -> "copy '
            'edited"'
            in text(r_)
            and 'deleted comment "copy note" at (4000, 10000), copy 2 of 2 identical comments' in text(r_)
            and listed == ['comment at (4000, 10000): "copy edited"'],
            text(r_) + ' | ' + str(listed),
        )
    finally:
        await delete_comments(c, 'copy note', 'copy edited')


async def check_ops_naming_identical_frames_each_take_one(ctx: Ctx) -> None:
    """Two add_frame ops alike, with no colour, as a retry leaves them: add_frame gives each the same colour, so nothing
    tells the frames apart (REVIEW.md HLP-386). An edit_frame then a delete_frame naming them take one each and leave
    the edited one, each line numbering its copy in the order describe_graph lists them (the user, 2026-12-11)."""
    c, G = ctx.c, ctx.G
    retry: dict[str, JsonSent] = {'op': 'add_frame', 'title': 'Retry', 'position': [4000, 11000], 'size': [100, 100]}
    try:
        await c('apply_edits', {'ops': [retry, retry], **G})
        r_ = await c(
            'apply_edits',
            {
                'ops': [
                    {'op': 'edit_frame', 'frame': 'Retry', 'color': [1, 0, 0]},
                    {'op': 'delete_frame', 'frame': 'Retry'},
                ],
                **G,
            },
        )
        listed = [line for line in object_lines(text(await c('describe_graph', G))) if '"Retry"' in line]
        check(
            'apply_edits',
            "two ops naming a retry's identical frames take one each, the lines numbering it: one edited, one deleted",
            'edited frame "Retry" at (4000, 11000), copy 1 of 2 identical frames: color (0.1, 0.55, 1, 0.25) -> (1, 0, '
            '0, 1)'
            in text(r_)
            and 'deleted frame "Retry" at (4000, 11000), copy 2 of 2 identical frames' in text(r_)
            and listed == ['frame "Retry" at (4000, 11000) size 100x100 color (1, 0, 0, 1)'],
            text(r_) + ' | ' + str(listed),
        )
    finally:
        await delete_frames(c, 'Retry')


async def check_a_frames_nodes_fit_takes_their_comments_out_of_the_editor(ctx: Ctx) -> None:
    """add_frame's nodes, in a graph not in the editor, fits the frame around the nodes and their comments (REVIEW.md
    HLP-387): b's comment, added below it by default, at (-48, 80) from its centre (a 96-unit node), counts as a box of
    one unit at its top-left corner, as nothing out of the editor gives its size, and the frame reaches 40 below that box
    (HLP-390). The line says the fit took 1 comment, as its top-left corner. The fit in the editor:
    editor_open_and_zoom's check."""
    c, G = ctx.c, ctx.G
    shown = await graph_in_editor(c)
    t = text(
        await c(
            'apply_edits',
            {
                'ops': [
                    {'op': 'add', 'definition': 'blur', 'ref': 'a', 'position': [4000, 12000]},
                    {'op': 'add', 'definition': 'blur', 'ref': 'b', 'position': [4300, 12000]},
                    {'op': 'add_comment', 'text': 'framed note', 'on': 'b'},
                    {'op': 'add_frame', 'title': 'With notes', 'nodes': ['a', 'b']},
                ],
                **G,
            },
        )
    )
    added = refs(t)
    try:
        listed = object_lines(text(await c('describe_graph', G)))
        check(
            'apply_edits',
            "add_frame's nodes out of the editor: around the nodes and their comments' corners, the line saying so",
            shown != TEST_GRAPH
            and 'added frame "With notes" at (3912, 11882) size 476x239, its position and size fitted around 2 node(s) '
            'and their 1 comment(s)%s'
            % FIT_96_COMMENTS
            in t
            and 'frame "With notes" at (3912, 11882) size 476x239 color (0.1, 0.55, 1, 0.25)' in listed
            and 'comment on node %s at (4252, 12080): "framed note"' % added.get('b') in listed,
            'in the editor: %r | %s | %s' % (shown, t, listed),
        )
    finally:
        await delete_frames(c, 'With notes')
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': n} for n in added.values()], **G})


async def check_names_are_matched_against_the_graph_before_the_call(ctx: Ctx) -> None:
    """A frame an op of a call retitles is still found by its old title by a later op of that call: every name is
    matched against the graph as the call found it."""
    c, G = ctx.c, ctx.G
    try:
        await c(
            'apply_edits',
            {'ops': [{'op': 'add_frame', 'title': 'Before', 'position': [4000, 6000], 'size': [100, 100]}], **G},
        )
        r_ = await c(
            'apply_edits',
            {
                'ops': [
                    {'op': 'edit_frame', 'frame': 'Before', 'title': 'After'},
                    {'op': 'edit_frame', 'frame': 'Before', 'color': [0, 1, 0]},
                ],
                **G,
            },
        )
        listed = object_lines(text(await c('describe_graph', G)))
        check(
            'apply_edits',
            'a later op finds by its old title the frame an earlier op of the call retitled',
            not r_.is_error
            and 'frame "After" at (4000, 6000) size 100x100 color (0, 1, 0, 1)' in listed
            and not any('"Before"' in line for line in listed),
            text(r_) + ' | ' + str(listed),
        )
    finally:
        await delete_frames(c, 'Before', 'After')


async def check_frame_and_comment_refusals_leave_the_graph_unchanged(ctx: Ctx) -> None:
    """Each refusal of the frame and comment ops comes before any op runs, and the graph is as before: an unknown field,
    a missing field, an edit of nothing, a name with no match, an ambiguous one (the error listing each match where it
    is), a bad colour, position, size or at, a size of no area, an object an earlier op deletes, a node that isn't
    there, and two frames alike in all but their size or their description, at one position, the error saying so."""
    c, G = ctx.c, ctx.G
    n = added_id(
        text(await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'blur', 'position': [4000, 7400]}], **G}))
    )
    cases: list[tuple[str, list[dict[str, JsonSent]], str]] = [
        ('an unknown field', [{'op': 'add_frame', 'title': 'x', 'nodes': [n], 'colour': [1, 0, 0]}], "field 'colour'"),
        ('no nodes, position or size', [{'op': 'add_frame', 'title': 'x'}], 'needs "nodes", or both "position"'),
        ('a free comment without position', [{'op': 'add_comment', 'text': 'x'}], 'a free comment needs "position"'),
        ('an edit of nothing', [{'op': 'edit_frame', 'frame': 'Unique'}], 'changes nothing'),
        ('a title with no match', [{'op': 'delete_frame', 'frame': 'Nowhere'}], 'no frame titled "Nowhere"'),
        (
            'an ambiguous title, each match listed',
            [{'op': 'edit_frame', 'frame': 'Same', 'title': 'x'}],
            '2 frames titled "Same": at (4000, 7000), at (4200, 7000); give "at" to name one',
        ),
        ('a bad colour', [{'op': 'add_frame', 'title': 'x', 'nodes': [n], 'color': [1, 0]}], 'color must be'),
        ('a bad position', [{'op': 'add_comment', 'text': 'x', 'on': n, 'position': [0]}], 'position must be'),
        ('a bad size', [{'op': 'add_frame', 'title': 'x', 'position': [0, 0], 'size': [10]}], 'size must be'),
        ('a bad at', [{'op': 'delete_comment', 'comment': 'refusal note', 'at': ['a', 0]}], 'at must be'),
        (
            'a frame an earlier op deletes',
            [{'op': 'delete_frame', 'frame': 'Unique'}, {'op': 'edit_frame', 'frame': 'Unique', 'title': 'x'}],
            'was deleted by op 0',
        ),
        ('a node not there', [{'op': 'add_comment', 'text': 'x', 'on': 'no_such_node'}], "node 'no_such_node' not"),
        (
            'a comment not on the node named',
            [{'op': 'edit_comment', 'comment': 'refusal note', 'on': n, 'text': 'x'}],
            'no comment "refusal note" on node %s' % n,
        ),
        (
            'two frames alike but in their size, which at cannot tell apart',
            [{'op': 'delete_frame', 'frame': 'Sized'}],
            '2 frames titled "Sized": at (4600, 7000), at (4600, 7000); they share one position and differ in their '
            'size, which no op field tells apart',
        ),
        (
            'two frames alike but in their description',
            [{'op': 'delete_frame', 'frame': 'Noted'}],
            '2 frames titled "Noted": at (4800, 7000), at (4800, 7000); they share one position and differ in their '
            'description, which no op field tells apart',
        ),
        # Designer keeps whole units of a size: 0.5 would be 0 (REVIEW.md HLP-383)
        ('a size of no area', [{'op': 'edit_frame', 'frame': 'Unique', 'size': [0.5, 100]}], 'size must be at least 1'),
    ]
    try:
        await c(
            'apply_edits',
            {
                'ops': [
                    {'op': 'add_frame', 'title': 'Same', 'position': [4000, 7000], 'size': [100, 100]},
                    {'op': 'add_frame', 'title': 'Same', 'position': [4200, 7000], 'size': [100, 100]},
                    {'op': 'add_frame', 'title': 'Unique', 'position': [4400, 7000], 'size': [100, 100]},
                    {'op': 'add_frame', 'title': 'Sized', 'position': [4600, 7000], 'size': [100, 100]},
                    {'op': 'add_frame', 'title': 'Sized', 'position': [4600, 7000], 'size': [100, 120]},
                    {
                        'op': 'add_frame',
                        'title': 'Noted',
                        'position': [4800, 7000],
                        'size': [100, 100],
                        'description': 'first',
                    },
                    {
                        'op': 'add_frame',
                        'title': 'Noted',
                        'position': [4800, 7000],
                        'size': [100, 100],
                        'description': 'second',
                    },
                    {'op': 'add_comment', 'text': 'refusal note', 'position': [4000, 7200]},
                ],
                **G,
            },
        )
        before = await described(ctx)
        for name, ops, said in cases:
            r_ = await c('apply_edits', {'ops': ops, **G})
            after = await described(ctx)
            check(
                'apply_edits',
                'refused before any op runs, the graph unchanged: %s' % name,
                r_.is_error and said in text(r_) and 'nothing was applied' in text(r_) and after == before,
                text(r_) + ('' if after == before else ' | the graph changed'),
            )
            before = after  # each case against the graph just before it
    finally:
        await delete_frames(c, 'Same', 'Unique', 'Sized', 'Noted', 'x')
        await delete_comments(c, 'refusal note', 'x')
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': n}], **G})


async def check_undo_edits_takes_back_a_call_of_frame_and_comment_ops(ctx: Ctx) -> None:
    """undo_edits takes back a call that added a frame and a node's comment, edited a frame and deleted a comment: the
    graph as before the call, the frames' descriptions included (designer_rollback.py)."""
    c, G = ctx.c, ctx.G
    n = added_id(
        text(
            await c(
                'apply_edits',
                {
                    'ops': [
                        {'op': 'add', 'definition': 'blur', 'position': [4000, 8400]},
                        {'op': 'add_frame', 'title': 'Undo base', 'position': [4000, 8000], 'size': [100, 100]},
                        {'op': 'add_comment', 'text': 'undo note', 'position': [4000, 8200]},
                    ],
                    **G,
                },
            )
        )
    )
    try:
        before = await described(ctx) + str(await frame_descriptions(c))
        r_ = await c(
            'apply_edits',
            {
                'ops': [
                    {'op': 'add_frame', 'title': 'Undo new', 'position': [4200, 8000], 'size': [100, 100]},
                    {'op': 'add_comment', 'text': 'undo new note', 'on': n},
                    {'op': 'edit_frame', 'frame': 'Undo base', 'title': 'Undo edited', 'description': 'changed'},
                    {'op': 'delete_comment', 'comment': 'undo note'},
                ],
                **G,
            },
        )
        undone = await c('undo_edits', {'count': 1})
        after = await described(ctx) + str(await frame_descriptions(c))
        check(
            'undo_edits',
            'takes back a call of frame and comment ops: the graph as before it',
            not r_.is_error and not undone.is_error and after == before,
            text(undone).strip()[-200:] + ('' if after == before else ' | the graph differs: ' + after),
        )
    finally:
        await delete_frames(c, 'Undo base', 'Undo new', 'Undo edited')
        await delete_comments(c, 'undo note')
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': n}], **G})


async def check_a_failed_call_after_an_add_frame_leaves_no_frame(ctx: Ctx) -> None:
    """A call that adds a frame and a comment, then fails on a connection to an input its node lacks, is rolled back
    whole: no frame or comment left, and the error says its step was taken back."""
    c, G = ctx.c, ctx.G
    try:
        before = await described(ctx)
        r_ = await c(
            'apply_edits',
            {
                'ops': [
                    {'op': 'add_frame', 'title': 'Rolled', 'position': [4000, 9000], 'size': [100, 100]},
                    {'op': 'add_comment', 'text': 'rolled note', 'position': [4000, 9200]},
                    {'op': 'connect', 'from': ctx.lv, 'to': ctx.out, 'input': 'nope'},
                ],
                **G,
            },
        )
        after = await described(ctx)
        check(
            'apply_edits',
            'a call failing after an add_frame and an add_comment is rolled back, no frame or comment left',
            r_.is_error and 'op 2 (connect) failed' in text(r_) and ROLLED_BACK in text(r_) and after == before,
            text(r_).strip()[-300:] + ('' if after == before else ' | the graph changed'),
        )
    finally:
        await delete_frames(c, 'Rolled')
        await delete_comments(c, 'rolled note')
