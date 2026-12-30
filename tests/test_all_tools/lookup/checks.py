"""Graph lookup (same-named graphs, addresses, library graphs) and a node with several outputs (bevel)."""

import re

from test_all_tools.common import DUP_GRAPH, Ctx, added_id, check, image_size, is_image, libs, text
from test_all_tools.lookup.addresses import (
    check_a_graph_is_found_by_its_address,
    check_the_open_graph_of_a_dependency_is_told_from_its_listed_namesake,
)
from test_all_tools.lookup.library_reads import check_library_reads


async def run(ctx: Ctx) -> None:
    c, G, clouds, png = ctx.c, ctx.G, ctx.clouds, ctx.png
    # --- graph lookup: same-named graphs are ambiguous; loaded library graphs aren't yours
    made = [text(await c('create_graph', {'name': DUP_GRAPH, 'size_log2': 4})) for _ in range(2)]
    r_ = await c('describe_graph', {'graph': DUP_GRAPH})
    check(
        'describe_graph',
        'error on two graphs with one name',
        r_.is_error and '2 open graphs are named' in text(r_),
        text(r_),
    )
    # an unsaved package is named by its UID, as list_snapshots names it, so the agent can match the
    # two (REVIEW.md SRV-45): in the refusal, and in designer_status
    uid_form = r'\(an unsaved package, UID \{[0-9a-fA-F-]{36}\}\)'
    named = set(re.findall(uid_form, text(r_)))
    check('describe_graph', 'the refusal names each unsaved package by its UID', len(named) == 2, text(r_))
    # a second library package holding a clouds_2 at its root, beside the preparation's
    await c('describe_node', {'definition': 'noise_clouds_2_v2.sbs/clouds_2'})
    t = text(await c('designer_status'))
    check(
        'designer_status',
        'unsaved packages listed by their UID',
        len(named) == 2 and named <= set(re.findall(uid_form, t)),
        ' | '.join(l for l in t.splitlines() if 'unsaved' in l),
    )
    for whose, name in (('two unsaved packages', DUP_GRAPH), ("two of Designer's library", 'clouds_2')):
        listed = re.findall(r'(?m)^ +SDSBSCompGraph (\S*%s)$' % name, t)
        # REVIEW.md SRV-455
        what = 'graphs at one address in %s: by their name, as their address tells them apart no more' % whose
        check('designer_status', what, listed == [name] * 2, str(listed))
    what = 'a second graph at one address, in a package of its own: named as designer_status lists it'
    check('create_graph', what, made[1].startswith('created graph %s (' % DUP_GRAPH), made[1])  # REVIEW.md HLP-449
    await check_a_graph_is_found_by_its_address(ctx)
    await check_the_open_graph_of_a_dependency_is_told_from_its_listed_namesake(ctx)
    # bevel.sbs is loaded by now (describe_node): the checks mean something only then (REVIEW.md TST-97)
    loaded, why = await libs(c)
    ready = loaded is not None and any(p.endswith('bevel.sbs') for p in loaded)
    said = ' | loaded: %s' % (loaded if loaded is not None else why)
    r_ = await c('describe_graph', {'graph': 'bevel'})
    ok = ready and not r_.is_error and text(r_).startswith("graph bevel (Designer's library): ")
    check('describe_graph', 'reads a library graph that Designer has loaded', ok, text(r_)[:200] + said)
    r_ = await c('arrange_graph', {'graph': 'bevel'})
    ok = ready and r_.is_error and "No user graph is named 'bevel', only a graph of Designer's library" in text(r_)
    check('arrange_graph', 'library graphs are not user graphs', ok, text(r_).strip()[-100:] + said)
    r_ = await c('arrange_graph', {'graph': 'instance:noise_clouds_2.sbs/clouds_2'})  # REVIEW.md HLP-476
    ok = r_.is_error and "'<file>.sbs/<graph>' names a graph of Designer's library. describe_graph and " in text(r_)
    check('arrange_graph', "a library graph's name in a listing: no user graph's either", ok, text(r_))
    await check_library_reads(ctx)

    # --- a node with several outputs (bevel: height, normal)
    bev = added_id(
        text(await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'bevel', 'position': [-400, 300]}], **G}))
    )
    await c('apply_edits', {'ops': [{'op': 'connect', 'from': clouds, 'to': bev, 'input': 'input'}], **G})
    lvn = added_id(
        text(await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'levels', 'position': [-200, 300]}], **G}))
    )
    t = text(
        await c(
            'apply_edits',
            {'ops': [{'op': 'connect', 'from': bev, 'to': lvn, 'input': 'input1', 'output': 'normal'}], **G},
        )
    )
    t2 = text(await c('describe_graph', {'node_ids': [lvn], **G}))
    check('apply_edits', "connect: 'output' picks the output", 'input1<-%s.normal' % bev in t2, t2)
    # no tags: the first output, and it says so (REVIEW.md HLP-65, HLP-66)
    r_ = await c('preview_node', {'node_id': bev, 'max_size': 64, **G})
    check(
        'preview_node',
        'an untagged node: the first output, stated',
        "'height', the first of 2" in text(r_),
        text(r_),
    )
    r_ = await c('preview_node', {'node_id': bev, 'output': 'normal', 'max_size': 128, **G})
    check(
        'preview_node',
        'output + max_size',
        is_image(r_) and max(image_size(r_)) <= 128,
        str(image_size(r_)) if is_image(r_) else text(r_),
    )
    t = text(await c('node_stats', {'node_id': bev, 'output': 'normal', **G}))
    check(
        'node_stats', 'output picks the output', '%s instance:bevel.normal' % bev in t and 'B:' in t, t.splitlines()[0]
    )
    t = text(await c('check_tiling', {'node_id': bev, 'output': 'height', 'axis': 'horizontal', **G}))
    check('check_tiling', 'output + one axis', '.height' in t and 'Horizontal' in t and 'Vertical' not in t, t)
    r_ = await c(
        'sweep_param',
        {
            'node_id': clouds,
            'param': 'scale',
            'values': [2, 8],
            'view_node': bev,
            'output': 'normal',
            'tile_size': 64,
            **G,
        },
    )
    t = text(r_)
    check(
        'sweep_param',
        'view_node + output',
        'restored %s.scale' % clouds in t and t.count('scale = ') == 2 and any(x.type == 'image' for x in r_.content),
        t,
    )
    per_value = [l.split(': ', 1)[1] for l in t.splitlines() if l.startswith('scale = ')]
    check(
        'sweep_param',
        'a node feeding no output is recomputed per value',
        len(per_value) == 2 and per_value[0] != per_value[1],
        str(per_value),
    )
    r_ = await c(
        'compare_to_reference',
        {
            'node_id': bev,
            'output': 'normal',
            'reference_path': png,
            'reference_region': [0, 0, 32, 16],
            'tile_size': 128,
            **G,
        },
    )
    t = text(r_)
    check(
        'compare_to_reference',
        'output + reference_region',
        '.normal' in t.splitlines()[0] and '(32x16)' in t.splitlines()[0],
        t.splitlines()[0],
    )
    await c('apply_edits', {'ops': [{'op': 'delete', 'node': bev}, {'op': 'delete', 'node': lvn}], **G})
