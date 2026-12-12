"""Measuring: node_stats, sweep_param, check_tiling, preview_node's tiled and crop, and read_designer_log."""

import os
import re
from textwrap import dedent

import numpy as np
from mcp.types import CallToolResult

from test_all_tools.common import (
    ABORT_AT,
    PLUGIN,
    TEST_GRAPH,
    Ctx,
    Json,
    added_id,
    check,
    designer_script,
    helper_lines,
    image_size,
    is_image,
    near,
    refs,
    refused,
    text,
)
from test_all_tools.measure.parsing import compared, diffs, largest, pixels, refusal


def _a_feeding_pair(G: dict[str, str]) -> dict[str, Json]:
    """apply_edits' arguments: a fresh gradient feeding a fresh normal."""
    return {
        'ops': [
            {'op': 'add', 'definition': 'gradient_linear_1', 'ref': 'up', 'position': [-600, 900]},
            {'op': 'add', 'definition': 'normal', 'ref': 'down', 'position': [-300, 900]},
            {'op': 'connect', 'from': 'up', 'to': 'down', 'input': 'input1'},
        ],
        **G,
    }


def _its_nodes(result: CallToolResult) -> tuple[str, str]:
    added = refs(text(result))
    return added['up'], added['down']


async def check_an_output_added_right_after_the_node_feeding_it_was_measured(ctx: Ctx) -> None:
    """With the graph open in the editor and an output node in it: export_outputs of an output node added right after
    the node feeding it was measured said "computed no image" (REVIEW.md HLP-101, seen in the first trials in a
    Designer just started: this runs first in `run`, as nothing has been computed yet). Fresh nodes for each."""
    c, G = ctx.c, ctx.G
    first = added_id(text(await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'output'}], **G})))
    opened = await c('open_graph', G)
    name = 'an output added right after the node feeding it was measured, the graph open'
    if opened.is_error or 'opened' not in text(opened):
        check('export_outputs', name, False, 'the graph did not open: ' + text(opened))
        return
    wrong = []
    for trial in range(3):
        up, down = _its_nodes(await c('apply_edits', _a_feeding_pair(G)))
        measured = text(await c('node_stats', {'node_id': up, 'points': [[0, 0]], **G}))
        if 'pixel (0,0)' not in measured:
            wrong.append('the node feeding it: ' + measured)
        identifier = 'just_added_%d' % trial
        out = refs(
            text(
                await c(
                    'apply_edits',
                    {
                        'ops': [
                            {'op': 'add', 'definition': 'output', 'ref': 'o', 'identifier': identifier},
                            {'op': 'connect', 'from': down, 'to': 'o', 'input': 'inputNodeOutput'},
                        ],
                        **G,
                    },
                )
            )
        )['o']
        t = text(
            await c(
                'export_outputs',
                {'output_dir': os.path.join(ctx.scratch, 'just_added'), 'outputs': [identifier], **G},
            )
        )
        if identifier + '.png' not in t:
            wrong.append(t.strip())
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': n} for n in (out, down, up)], **G})
    await c('apply_edits', {'ops': [{'op': 'delete', 'node': first}], **G})
    check('export_outputs', name, not wrong, '; '.join(wrong))


async def check_a_node_measured_right_after_the_one_feeding_it(ctx: Ctx) -> None:
    """With the graph open in the editor and an output node in it, as the user works: a node measured right after the
    node feeding it was. node_stats, preview_node and sweep_param's view, which compute a node through a temporary
    output, said "produced no texture (are its inputs connected?)" (REVIEW.md HLP-100; measured: never without an output
    node in the graph). A fresh pair of nodes for each, so a retry can't pass it. Without
    the graph open, or the node feeding it measured, that state isn't reached: a failure (REVIEW.md TST-259). The tools
    compute twice when the first gives no texture, so the last one runs the helper's steps with one compute: that the
    plugin lets Designer settle between jobs, which was the cause (REVIEW.md PLG-38)."""
    c, G = ctx.c, ctx.G
    # its own output node: measure's graph has none, and with none it never happened
    out = added_id(text(await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'output'}], **G})))
    opened = await c('open_graph', G)
    if opened.is_error or 'opened' not in text(opened):
        check('open_graph', 'the graph opens, for a node measured right after the one feeding it', False, text(opened))
        return

    async def feeding_it_measured(up: str) -> str:
        """Empty when the node feeding it was measured, else what went wrong."""
        t = text(await c('node_stats', {'node_id': up, 'points': [[0, 0]], **G}))
        return '' if 'pixel (0,0)' in t else 'the node feeding it: %s; ' % t

    up, down = _its_nodes(await c('apply_edits', _a_feeding_pair(G)))
    before = await feeding_it_measured(up)
    t = text(await c('node_stats', {'node_id': down, 'points': [[256, 256]], **G}))
    check(
        'node_stats',
        'a node right after the one feeding it, the graph open',
        not before and 'pixel (256,256)' in t,
        before + t,
    )
    await c('apply_edits', {'ops': [{'op': 'delete', 'node': up}, {'op': 'delete', 'node': down}], **G})

    up, down = _its_nodes(await c('apply_edits', _a_feeding_pair(G)))
    before = await feeding_it_measured(up)  # the measure seen to bring it on every time
    r_ = await c('preview_node', {'node_id': down, **G})
    check(
        'preview_node',
        'a node right after the one feeding it, the graph open',
        not before and is_image(r_),
        before + ('' if is_image(r_) else text(r_)),
    )
    await c('apply_edits', {'ops': [{'op': 'delete', 'node': up}, {'op': 'delete', 'node': down}], **G})

    up, down = _its_nodes(await c('apply_edits', _a_feeding_pair(G)))
    before = await feeding_it_measured(up)
    r_ = await c('sweep_param', {'node_id': down, 'param': 'intensity', 'values': [1, 5], 'view_node': down, **G})
    check(
        'sweep_param',
        'its view right after the node feeding it was measured, the graph open',
        not before and any(x.type == 'image' for x in r_.content) and not r_.is_error,
        before + text(r_)[:300],
    )
    await c('apply_edits', {'ops': [{'op': 'delete', 'node': n} for n in (up, down)], **G})

    up, down = _its_nodes(await c('apply_edits', _a_feeding_pair(G)))
    before = await feeding_it_measured(up)
    one_compute = dedent("""
        g = find_graph(%r)
        node = g.getNodeFromId(%r)
        out = list(node.getProperties(SDPropertyCategory.Output))[0]
        temp = g.newNode('sbs::compositing::output')
        node.newPropertyConnectionFromId(out.getId(), temp, 'inputNodeOutput')
        try:
            g.compute()
            value = node.getPropertyValue(out)
            print('TEXTURE=%%s' %% (value is not None and value.get() is not None))
        finally:
            g.deleteNode(temp)
    """) % (G['graph'], down)
    t = text(await c('execute_designer_code', {'code': ctx.helper_source + '\n' + one_compute}))
    check(
        'execute_designer_code',
        'a job right after the node feeding it was measured: one compute gives the texture (the plugin waits)',
        not before and 'TEXTURE=True' in t,
        before + t.strip()[-300:],
    )
    await c('apply_edits', {'ops': [{'op': 'delete', 'node': n} for n in (up, down, out)], **G})


# sweep_param on $outputsize, aborted at the first of __LINES__ it reaches (common.ABORT_AT); the node's inheritance and
# value are read after it by the check
SWEEP_ABORTED = dedent("""
    import shutil, tempfile
    out = tempfile.mkdtemp()
    _aborted_at(__LINES__, lambda: sweep_param(__GRAPH__, __NODE__, '$outputsize', [[7, 7], [8, 8]], out))
    shutil.rmtree(out, ignore_errors=True)
""")


async def check_an_abort_putting_a_sweeps_parameter_back_still_puts_it_back(ctx: Ctx) -> None:
    """An abort landing on sweep_param's put-back of the parameter's inheritance, or of its value, still puts both back,
    a relative $outputsize with its offset (REVIEW.md HLP-177: it skipped the rest of the `finally`, and the node kept
    an Absolute inheritance, or the last value swept). The abort is the plugin's, raised by a tracer of the check's at
    that line."""
    c, lv = ctx.c, ctx.lv
    put_backs = {
        'its inheritance': r'target\.setPropertyInheritanceMethod\(prop, inherit\)',
        'its value': r'target\.setPropertyValue\(prop, original\)',
    }
    try:
        for what, line in put_backs.items():
            await designer_script(c, 'measure/relative_size', graph=TEST_GRAPH, node=lv)
            before = text(await designer_script(c, 'shared/node_size_inheritance', graph=TEST_GRAPH, node=lv))
            code = SWEEP_ABORTED.replace('__LINES__', repr(helper_lines(ctx.helper_source, line)))
            code = code.replace('__GRAPH__', repr(TEST_GRAPH)).replace('__NODE__', repr(lv))
            t = text(await c('execute_designer_code', {'code': ctx.helper_source + ABORT_AT + code}))
            after = text(await designer_script(c, 'shared/node_size_inheritance', graph=TEST_GRAPH, node=lv))
            check(
                'sweep_param',
                'an abort putting back %s still puts the parameter back' % what,
                'ABORTED' in t and 'RelativeToParent' in before and after == before,
                'before %s | after %s | %s' % (before.strip(), after.strip(), t.strip()[-60:]),
            )
    finally:  # as the checks after it find the node (run)
        await designer_script(c, 'shared/node_size_inheritance', graph=TEST_GRAPH, node=lv, relative_to_input=True)


# sweep_param whose second value fails, as one giving no texture would: _with_node_texture, a name of the helpers' script,
# replaced for the call, then put back
SWEEP_STOPPED = dedent("""
    import shutil, tempfile
    out = tempfile.mkdtemp()
    measured, measures = _with_node_texture, []
    def _with_node_texture(g, node, output, use):
        measures.append(node)
        if len(measures) == 2:
            raise RuntimeError('the self-test: no texture for the second value')
        measured(g, node, output, use)
    try:
        sweep_param(__GRAPH__, __NODE__, '$outputsize', [[7, 7], [8, 8]], out)
    except RuntimeError as e:
        print('STOPPED: %s' % e)
    finally:
        _with_node_texture = measured
        shutil.rmtree(out, ignore_errors=True)
""")


async def check_a_sweep_stopped_by_an_error_says_its_parameter_is_back(ctx: Ctx) -> None:
    """A sweep stopped by an error on a later value says it put the parameter back, which it did: the server warns that
    the parameter may not be back unless the helper says so (REVIEW.md HLP-179: the line came after the put-back's
    `try`, and the error skipped it)."""
    c, lv = ctx.c, ctx.lv
    try:
        await designer_script(c, 'measure/relative_size', graph=TEST_GRAPH, node=lv)
        before = text(await designer_script(c, 'shared/node_size_inheritance', graph=TEST_GRAPH, node=lv))
        code = SWEEP_STOPPED.replace('__GRAPH__', repr(TEST_GRAPH)).replace('__NODE__', repr(lv))
        t = text(await c('execute_designer_code', {'code': ctx.helper_source + code}))
        after = text(await designer_script(c, 'shared/node_size_inheritance', graph=TEST_GRAPH, node=lv))
        said = re.search(r'^restored .*$', t, re.M)
        stopped = re.search(r'^STOPPED: .*$', t, re.M)
        check(
            'sweep_param',
            'a sweep stopped by an error on a later value says its parameter is back',
            stopped is not None and said is not None and after == before,
            '%s | %s | before %s | after %s'
            % (
                stopped.group(0) if stopped else 'not stopped',
                said.group(0) if said else 'no restored line',
                before.strip(),
                after.strip(),
            ),
        )
    finally:  # as the checks after it find the node (run)
        await designer_script(c, 'shared/node_size_inheritance', graph=TEST_GRAPH, node=lv, relative_to_input=True)


# _with_node_texture on a node feeding no output, so through a temporary output, aborted at the first of __LINES__ it
# reaches (common.ABORT_AT); the graph's nodes counted before and after
TEXTURE_ABORTED = dedent("""
    g = find_graph(__GRAPH__)
    node = g.getNodeFromId(__NODE__)
    before = g.getNodes().getSize()
    _aborted_at(__LINES__, lambda: _with_node_texture(g, node, None, lambda texture, prop: None))
    print('NODES=%d,%d' % (before, g.getNodes().getSize()))
""")


async def check_an_abort_removing_a_measures_temporary_output_still_removes_it(ctx: Ctx) -> None:
    """An abort landing on the removal of the temporary output node, through which node_stats, preview_node and
    sweep_param compute a node feeding no output, still removes it (REVIEW.md HLP-177: it was left in the user's
    graph). The abort is the plugin's, raised by a tracer of the check's at that line."""
    c, G = ctx.c, ctx.G
    alone = added_id(text(await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'levels'}], **G})))
    try:
        code = TEXTURE_ABORTED.replace('__LINES__', repr(helper_lines(ctx.helper_source, r'g\.deleteNode\(')))
        code = code.replace('__GRAPH__', repr(TEST_GRAPH)).replace('__NODE__', repr(alone))
        t = text(await c('execute_designer_code', {'code': ctx.helper_source + ABORT_AT + code}))
        counted = re.search(r'NODES=(\d+),(\d+)', t)
        check(
            'node_stats',
            "an abort removing a measure's temporary output still removes it",
            'ABORTED' in t and counted is not None and counted.group(1) == counted.group(2),
            t.strip()[-200:],
        )
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': alone}], **G})


async def check_preview_node_shows_the_seams_and_a_part_at_full_size(ctx: Ctx) -> None:
    """preview_node's tiled and crop on the tileable clouds, at the node's own size (node_stats gives it). Tiled, the
    image is the whole one shifted by half its width and half its height, wrapping round, so that its edges meet in
    the middle: it differs from the whole image as it is. A crop inside the image, away from its edges, is that part of
    the node's image, pixel for pixel. Each result says what was done in a line beside the image. Two computes of the
    node may differ by an 8-bit step."""
    c, G, clouds = ctx.c, ctx.G, ctx.clouds
    size = re.search(r': (\d+)x(\d+) ', text(await c('node_stats', {'node_id': clouds, **G})))
    w, h = (int(size.group(1)), int(size.group(2))) if size else (0, 0)
    whole = await c('preview_node', {'node_id': clouds, 'max_size': 4096, **G})
    plain = pixels(whole) if is_image(whole) and image_size(whole) == (w, h) else None  # (0, 0) without a size
    tiled = await c('preview_node', {'node_id': clouds, 'tiled': True, 'max_size': 4096, **G})
    said = (
        "The node's image is %dx%d. Shifted %d px right and %d px down, wrapping round: its edges meet at x=%d and "
        'y=%d. Shown at %dx%d, at full resolution.' % (w, h, w // 2, h // 2, w // 2, h // 2, w, h)
    )
    # the largest differences from the whole image shifted, at most an 8-bit step, and from it as it is, more
    shifted: int | None = None
    unshifted: int | None = None
    if plain is not None and is_image(tiled) and image_size(tiled) == (w, h):
        got = pixels(tiled)
        shifted = largest(got - np.roll(plain, (h // 2, w // 2), axis=(0, 1)))
        unshifted = largest(got - plain)
    check(
        'preview_node',
        'tiled: the image shifted by half its size, wrapping round, and a line saying so',
        shifted is not None and unshifted is not None and shifted <= 1 < unshifted and said in text(tiled),
        'largest difference from the whole image shifted %s, as it is %s | %s'
        % (shifted, unshifted, text(tiled) or text(whole)),
    )
    crop = [0.25, 0.5, 0.75, 0.75]
    left, top, right, bottom = box = [round(w * crop[0]), round(h * crop[1]), round(w * crop[2]), round(h * crop[3])]
    part = await c('preview_node', {'node_id': clouds, 'crop': crop, 'max_size': 4096, **G})
    said = (
        "The node's image is %dx%d. Cropped to pixels %s (left, top, right, bottom). Shown at %dx%d, at full "
        'resolution.' % (w, h, box, right - left, bottom - top)
    )
    apart = (
        largest(pixels(part) - plain[top:bottom, left:right])
        if plain is not None and is_image(part) and image_size(part) == (right - left, bottom - top)
        else None
    )
    check(
        'preview_node',
        "crop: that part of the node's image, pixel for pixel, and a line saying so",
        apart is not None and apart <= 1 and said in text(part),
        '%s, largest difference from that part of the whole image %s | %s'
        % (image_size(part) if is_image(part) else '', apart, text(part)),
    )


async def check_tiling_a_sine_steepest_on_the_seam_tiles(ctx: Ctx) -> None:
    """check_tiling compares the seam with the steps beside it (ROADMAP item 13). A Pixel Processor computes a sine of
    one period across the width, at 16 bits. It is 0.5 at the left and right edges, where it is steepest: tiled, the
    seam is as steep as the steps beside it, so it tiles seamlessly. Against the mean step over the whole image, it read
    1.58, 'probably fine'."""
    c, G = ctx.c, ctx.G
    ops: list[dict[str, Json]] = [
        {'op': 'add', 'definition': 'pixelprocessor', 'params': {'colorswitch': False, '$format': 1}}
    ]
    sine = added_id(text(await c('apply_edits', {'ops': ops, **G})))
    try:
        if refused(
            await c('set_function', {'node_id': sine, 'expression': '0.5 + 0.5 * sin(6.2831853 * $pos.x)', **G})
        ):
            return
        t = text(await c('check_tiling', {'node_id': sine, 'axis': 'horizontal', **G}))
        check(
            'check_tiling',
            'a sine steepest on the seam tiles seamlessly, against the steps beside the seam',
            'against the mean step beside the seam;' in t and t.endswith(': tiles seamlessly'),
            t.splitlines()[-1],
        )
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': sine}], **G})


async def check_node_stats_against(ctx: Ctx) -> None:
    """node_stats(against=...) on uniform colours, whose 8-bit values are exact (the 'exact known colour' check in
    `run`). A node against itself differs nowhere. Against one whose R is 0.2 higher, R differs by 0.2 at each of the
    graph's 512x512 px and the other channels nowhere, and no pixel by more than a tolerance of 0.3. Against one of
    another size, or a grey one, it is refused, naming both. Against an output its node lacks, the refusal names that
    node. An rgba_split of the first, against itself, compares two of its outputs: its R against its G, 0.2 apart at
    every pixel. Fresh nodes, removed at the end."""
    c, G = ctx.c, ctx.G
    colour: list[Json] = [0.2, 0.4, 0.6, 0.8]
    ops: list[Json] = [
        {'op': 'add', 'definition': 'uniform', 'ref': 'base', 'params': {'outputcolor': colour}},
        {'op': 'add', 'definition': 'uniform', 'ref': 'redder', 'params': {'outputcolor': [0.4, 0.4, 0.6, 0.8]}},
        {
            'op': 'add',
            'definition': 'uniform',
            'ref': 'small',
            'params': {'outputcolor': colour, '$outputsize': [8, 8]},
        },
        {'op': 'add', 'definition': 'uniform', 'ref': 'grey', 'params': {'colorswitch': False, 'outputcolor': colour}},
        {'op': 'add', 'definition': 'rgba_split', 'ref': 'split'},
        {'op': 'connect', 'from': 'base', 'to': 'split', 'input': 'RGBA'},
    ]
    added = refs(text(await c('apply_edits', {'ops': ops, **G})))
    try:
        base, redder, small, grey, split = (added[ref] for ref in ('base', 'redder', 'small', 'grey', 'split'))
        nowhere = (0.0, 0.0, 0)  # a channel's diffs() where nothing differs
        t = text(
            await c('node_stats', {'node_id': base, 'against': base, 'against_output': 'unique_filter_output', **G})
        )
        found = diffs(t)
        check(
            'node_stats',
            'against itself: no difference in any channel',
            'against %s ' % base in t and found == dict.fromkeys('RGBA', nowhere),
            compared(t),
        )
        t = text(await c('node_stats', {'node_id': base, 'against': redder, **G}))
        found = diffs(t)
        r = found.get('R')
        check(
            'node_stats',
            'against R 0.2 higher: R 0.2 at every pixel, the other channels 0',
            r is not None
            and near(list(r[:2]), [0.2, 0.2])
            and r[2] == 512 * 512
            and all(found.get(n) == nowhere for n in 'GBA'),
            compared(t),
        )
        t = text(await c('node_stats', {'node_id': base, 'against': redder, 'tolerance': 0.3, **G}))
        r = diffs(t).get('R')
        check(
            'node_stats',
            'against R 0.2 higher, tolerance 0.3: no pixel over it',
            r is not None and r[2] == 0,
            compared(t),
        )
        r_ = await c('node_stats', {'node_id': base, 'against': small, **G})
        check(
            'node_stats',
            'against another size: refused, naming both sizes',
            r_.is_error and '512x512' in text(r_) and '256x256' in text(r_),
            refusal(text(r_)),
        )
        r_ = await c('node_stats', {'node_id': base, 'against': grey, **G})
        check(
            'node_stats',
            'against a grey node: refused, naming both formats',
            r_.is_error and 'RGBA8' in text(r_) and 'LUM' in text(r_),
            refusal(text(r_)),
        )
        # REVIEW.md HLP-255: of the two nodes read, the error names the one lacking the output
        r_ = await c('node_stats', {'node_id': base, 'against': redder, 'against_output': 'nope', **G})
        check(
            'node_stats',
            'against an output its node lacks: refused, naming that node',
            r_.is_error and "'nope'" in text(r_) and redder in text(r_),
            refusal(text(r_)),
        )
        # node_id itself, to compare two of its outputs (the user, 2026-11-24)
        t = text(await c('node_stats', {'node_id': split, 'output': 'R', 'against': split, 'against_output': 'G', **G}))
        grey_diff = diffs(t).get('L')
        check(
            'node_stats',
            "against itself, another output: an rgba_split's R against its G, 0.2 apart at every pixel",
            re.match(r'%s \S+\.R: ' % split, t) is not None
            and re.search(r'^against %s \S+\.G: ' % split, t, re.M) is not None
            and grey_diff is not None
            and near(list(grey_diff[:2]), [0.2, 0.2])
            and grey_diff[2] == 512 * 512,
            '\n'.join([t.splitlines()[0], compared(t)]),
        )
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': node} for node in added.values()], **G})


async def run(ctx: Ctx) -> None:
    c, G, clouds, slope, lv = ctx.c, ctx.G, ctx.clouds, ctx.slope, ctx.lv
    await check_an_output_added_right_after_the_node_feeding_it_was_measured(ctx)
    # --- pixel statistics
    t = text(await c('node_stats', {'node_id': lv, 'points': [[0, 0]], 'region': [0, 0, 64, 64], **G}))
    check(
        'node_stats', 'stats + region + point', 'min' in t and 'pixel (0,0)' in t and 'region' in t, t.splitlines()[0]
    )
    uni = added_id(
        text(
            await c(
                'apply_edits',
                {'ops': [{'op': 'add', 'definition': 'uniform', 'params': {'outputcolor': [0.2, 0.4, 0.6, 0.8]}}], **G},
            )
        )
    )
    t = text(await c('node_stats', {'node_id': uni, 'points': [[1, 1]], **G}))
    check('node_stats', 'exact known colour', 'R=0.2000, G=0.4000, B=0.6000, A=0.8000' in t, t.splitlines()[-1])
    await c('apply_edits', {'ops': [{'op': 'delete', 'node': uni}], **G})
    await check_node_stats_against(ctx)

    # --- parameter sweep, tiling, log
    before = text(await c('describe_graph', {'node_ids': [clouds], 'include_params': True, **G}))
    r_ = await c(
        'sweep_param',
        {'node_id': clouds, 'param': 'scale', 'values': [1, 4, 16], 'view_node': slope, 'tile_size': 128, **G},
    )
    sweep_text = text(r_)
    images = [x for x in r_.content if x.type == 'image']
    after = text(await c('describe_graph', {'node_ids': [clouds], 'include_params': True, **G}))
    check(
        'sweep_param',
        '3 values + image',
        len(images) == 1 and sweep_text.count('scale = ') == 3,
        sweep_text.splitlines()[0],
    )
    # the original differs from the default, which describe_graph doesn't list: a sweep that put the default back
    # instead would pass otherwise (REVIEW.md TST-231)
    check(
        'sweep_param',
        'original restored',
        'restored' in sweep_text and before == after and re.search(r'scale = 4\b', before) is not None,
        before[-200:],
    )
    before = text(await designer_script(c, 'shared/node_size_inheritance', graph=TEST_GRAPH, node=lv))
    t = text(await c('sweep_param', {'node_id': lv, 'param': '$outputsize', 'values': [[7, 7], [8, 8]], **G}))
    after = text(await designer_script(c, 'shared/node_size_inheritance', graph=TEST_GRAPH, node=lv))
    check(
        'sweep_param',
        '$outputsize takes effect and is restored',
        '(128x128)' in t and '(256x256)' in t and before == after,
        t + before + after,
    )
    # changing a parameter's inheritance resets its value to the default (GUIDE.md), so a sweep
    # of one that isn't Absolute must put the inheritance back before the value (REVIEW.md HLP-26)
    # each switch on its own, on a node and on the graph (REVIEW.md TST-42)
    fact = text(await designer_script(c, 'measure/inheritance_resets', graph=TEST_GRAPH, node=lv))
    # neither switch keeps the value set (1, 1 / 5), and back to inherited gives the default
    # (REVIEW.md TST-45)
    kept_any = re.search(r'\(1, 1\)|SEED=\[[^]]*\b5\b', fact)
    default_back = re.search(r'NODE_SIZE=\[\([^)]*\), \(0, 0\)\]', fact) and re.search(r'GRAPH_SEED=\[-?\d+, 0\]', fact)
    check(
        'designer facts',
        "changing a parameter's inheritance doesn't keep its value, either way, node or graph (GUIDE.md)",
        default_back is not None and kept_any is None,
        fact.strip(),
    )
    await designer_script(c, 'measure/relative_size', graph=TEST_GRAPH, node=lv)
    t = text(await c('sweep_param', {'node_id': lv, 'param': '$outputsize', 'values': [[7, 7]], **G}))
    after = text(await designer_script(c, 'shared/node_size_inheritance', graph=TEST_GRAPH, node=lv))
    check(
        'sweep_param',
        'a relative $outputsize comes back with its offset',
        'INHERIT=RelativeToParent' in after and 'VALUE=x: 1, y: 1' in after,
        t.splitlines()[-1] + ' | ' + after.strip(),
    )
    await designer_script(
        c, 'shared/node_size_inheritance', graph=TEST_GRAPH, node=lv, relative_to_input=True
    )  # back as before
    r_ = await c('sweep_param', {'node_id': lv, 'param': 'nope', 'values': [1], **G})
    check('sweep_param', 'error on bad param', r_.is_error and 'not a parameter' in text(r_), text(r_))
    t = text(await c('check_tiling', {'node_id': clouds, **G}))
    check('check_tiling', 'tileable noise passes both axes', t.count('tiles seamlessly') == 2, t)
    grad = added_id(text(await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'gradient_linear_1'}], **G})))
    r_ = await c('check_tiling', {'node_id': grad, 'axis': 'diagonal', **G})
    check('check_tiling', 'error on bad axis', r_.is_error and 'axis must be' in text(r_), text(r_))
    t = text(await c('check_tiling', {'node_id': grad, 'axis': 'vertical', **G}))
    check('check_tiling', 'vertical gradient has a seam', 'VISIBLE SEAM' in t, t.splitlines()[-1])
    await c('apply_edits', {'ops': [{'op': 'delete', 'node': grad}], **G})
    await check_tiling_a_sine_steepest_on_the_seam_tiles(ctx)
    await check_preview_node_shows_the_seams_and_a_part_at_full_size(ctx)
    t = text(await c('read_designer_log', {'contains': PLUGIN, 'lines': 5}))
    check('read_designer_log', 'finds bridge start', 'listening on' in t, t.splitlines()[0])
    # a warning of our own, so the filter has something to find (REVIEW.md TST-4)
    marker = 'mcp self-test warning %d' % os.getpid()
    await c(
        'execute_designer_code',
        {
            'code': dedent("""\
                import sd
                sd.getContext().getLogger().warning(%r)""")
            % marker
        },
    )
    t = text(await c('read_designer_log', {'errors_only': True, 'lines': 400}))
    found = t.splitlines()[1:]
    check(
        'read_designer_log',
        'errors_only filter',
        any(marker in l for l in found) and all(('[ERROR]' in l or '[WARNING]' in l) for l in found),
        t.splitlines()[0],
    )
    t = text(await c('read_designer_log', {'lines': 5, 'since_last_start': False}))
    check('read_designer_log', 'whole log', 'log.txt' in t, t.splitlines()[0])
    await check_a_node_measured_right_after_the_one_feeding_it(ctx)
    await check_a_sweep_stopped_by_an_error_says_its_parameter_is_back(ctx)
    await check_an_abort_putting_a_sweeps_parameter_back_still_puts_it_back(ctx)
    await check_an_abort_removing_a_measures_temporary_output_still_removes_it(ctx)
