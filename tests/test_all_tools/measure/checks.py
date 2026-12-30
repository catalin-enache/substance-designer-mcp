"""Measuring: node_stats, on one value too, sweep_param, fit_to_reference, check_tiling, compare_to_reference of an
output holding NaN, preview_node's tiled and crop, and read_designer_log."""

import asyncio
import json
import os
import re
from textwrap import dedent

import numpy as np
from mcp.types import CallToolResult
from PIL import Image

from test_all_tools.common import (
    ABORT_AT,
    PLUGIN,
    TEST_GRAPH,
    Ctx,
    Json,
    Ops,
    ToolArgs,
    added_id,
    check,
    described,
    designer_script,
    graph_in_editor,
    helper_lines,
    image_size,
    is_image,
    line_starting,
    near,
    pixel_values,
    refs,
    refused,
    text,
)
from test_all_tools.measure.fitting import (
    ORANGE_AND_BLUE,
    STONES,
    a_colour_to_fit,
    as_held,
    as_reference,
    batches_scored,
    first_tries_written,
    fit_steps,
)
from test_all_tools.measure.parsing import (
    best_values,
    compared,
    diffs,
    holding,
    largest,
    pixels,
    read_and_edit_undone,
    refusal,
    scores,
)
from test_all_tools.measure.steps import (
    ALONE,
    APART,
    BESIDE,
    BORROWED,
    CALLED,
    CASES,
    CHANGED_BY_HAND,
    GREY,
    HALVES,
    HALVES_READ,
    LOOPED,
    MADE_BY_HAND,
    MOVED,
    PIXELS,
    PRECISE,
    PRECISE_GREY,
    SIDE,
    STOPPED,
    at_every_pixel,
    by_pixel,
    cases_deleted,
    cases_made,
    differing,
    direct,
    function_given,
    nodes_deleted,
    not_its_own,
    numbers_given,
    numbers_listed,
    numbers_printed,
    processor_added,
    values_named,
)
from test_all_tools.measure.values import (
    check_node_stats_gives_a_value,
    check_node_stats_prints_every_digit,
    check_what_a_value_processors_output_holds,
    check_what_reads_an_image_refuses_a_value,
)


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


async def check_a_sweep_names_the_value_closest_to_a_reference(ctx: Ctx) -> None:
    """A sweep of an HSL's saturation against a reference made from the node's own image at 0.4, one of the values
    tried. That value is named the closest, with no difference, and the others score worse. The saturation is back
    after it at 0.3, which is not its default. The reference file's right half is white, and reference_region leaves
    it out. The strip holds the reference and the three values."""
    c, G = ctx.c, ctx.G
    async with a_colour_to_fit(ctx, saturation=0.4, light=0.5) as hsl:
        path, region = await as_reference(ctx, hsl, 'saturation.png')
        await c('apply_edits', {'ops': [{'op': 'set', 'node': hsl, 'params': {'saturation': 0.3}}], **G})
        before = text(await c('describe_graph', {'node_ids': [hsl], 'include_params': True, **G}))
        r_ = await c(
            'sweep_param',
            {
                'node_id': hsl,
                'param': 'saturation',
                'values': [0.5, 0.4, 0.25],
                'reference_path': path,
                'reference_region': region,
                'tile_size': 64,
                **G,
            },
        )
        t = text(r_)
        found = scores(t)
        size = None if r_.is_error else image_size(r_)
        check(
            'sweep_param',
            'a reference made from one of the values: that value is the closest, the others worse',
            len(found) == 3
            and found[1] <= 0.002  # the reference is 8-bit
            and min(found[0], found[2]) > 0.02
            and t.splitlines()[-1].startswith('closest to saturation.png: saturation = 0.4, tone difference 0.00')
            and ': close (' in t.splitlines()[-1],
            t,
        )
        check(
            'sweep_param',
            'the strip of a sweep with a reference: the reference and the three values',
            size == (4 * 64 + 3 * 6, 64 + 18),
            str(size),
        )
        after = text(await c('describe_graph', {'node_ids': [hsl], 'include_params': True, **G}))
        check(
            'sweep_param',
            'original restored after a sweep with a reference',
            'restored' in t and before == after and re.search(r'saturation = 0\.3\b', before) is not None,
            after[-200:],
        )


async def check_a_sweep_of_a_parameter_the_score_cant_see_names_no_value(ctx: Ctx) -> None:
    """A gradient's rotation swept against a ramp: turned by half a turn, it has the same tones elsewhere, so no value
    is named the closest."""
    c, G = ctx.c, ctx.G
    gradient = added_id(text(await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'gradient_linear_1'}], **G})))
    path = os.path.join(ctx.scratch, 'tones.png')
    Image.fromarray(np.arange(256, dtype=np.uint8)[None, :]).save(path)
    try:
        t = text(
            await c(
                'sweep_param',
                {
                    'node_id': gradient,
                    'param': 'rotation',
                    'values': [0, 2],
                    'reference_path': path,
                    'tile_size': 64,
                    **G,
                },
            )
        )
        check(
            'sweep_param',
            "a parameter that doesn't change the tone difference: no value is named the closest",
            re.search(
                r"^closest to tones\.png: none, as rotation doesn't change the tone difference, 0\.00\d for each of "
                r'the 2 values scored: close \(',
                t,
                re.M,
            )
            is not None,
            t,
        )
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': gradient}], **G})


async def check_nan_pixels_get_no_score_and_no_verdict(ctx: Ctx) -> None:
    """A Pixel Processor whose function gives NaN on the left tenth of the image, a ramp on the rest. Its output format
    is swept: the 32-bit float format keeps the NaN, so it gets no score. The 8-bit format has none: its output is the
    reference's ramp, and it is named the closest. compare_to_reference, at the 32-bit float format, counts the NaN
    pixels, gives no verdict and still shows its images. A region without them is compared (REVIEW.md SRV-366)."""
    c, G = ctx.c, ctx.G
    made = await c(
        'apply_edits',
        {'ops': [{'op': 'add', 'definition': 'pixelprocessor', 'params': {'colorswitch': False}}], **G},
    )
    ramp = added_id(text(made))
    try:
        # a division of constants is folded to 0 (REVIEW.md SRV-363), so the zero depends on $pos
        nan_then_ramp = '((0.0 * $pos.x) / (0.0 * $pos.x)) if $pos.x < 0.1 else $pos.x'
        if refused(await c('set_function', {'node_id': ramp, 'expression': nan_then_ramp, **G})):
            return
        x = (np.arange(512) + 0.5) / 512
        nan_columns = int((x < 0.1).sum())
        path = os.path.join(ctx.scratch, 'ramp.png')
        Image.fromarray(np.tile((np.where(x < 0.1, 0, x) * 255).round().astype(np.uint8), (8, 1))).save(path)
        t = text(
            await c(
                'sweep_param',
                {
                    'node_id': ramp,
                    'param': '$format',
                    'values': ['hdr_high_precision', '8_bits_per_channel'],
                    'reference_path': path,
                    'tile_size': 64,
                    **G,
                },
            )
        )
        check(
            'sweep_param',
            'a value whose output holds NaN gets no score and is not the closest',
            re.search(r'^\$format = 3 .*; no tone difference: \d+ non-finite pixels \(NaN or infinite\)$', t, re.M)
            is not None
            and t.splitlines()[-1].startswith('closest to ramp.png: $format = 0, tone difference 0.00'),
            t,
        )
        as_float: Json = {'op': 'set', 'node': ramp, 'params': {'$format': 'hdr_high_precision'}}
        await c('apply_edits', {'ops': [as_float], **G})
        r_ = await c('compare_to_reference', {'node_id': ramp, 'reference_path': path, 'tile_size': 64, **G})
        t = text(r_)
        check(
            'compare_to_reference',
            'a node whose output holds NaN: counted, shown, no verdict',
            "\nno comparison: the node's output holds %d non-finite pixels" % (nan_columns * 512) in t
            and 'distributions' not in t
            and 'to match' not in t
            and any(x.type == 'image' for x in r_.content),
            t,
        )
        t = text(
            await c(
                'compare_to_reference',
                {
                    'node_id': ramp,
                    'reference_path': path,
                    'region': [nan_columns, 0, 512, 512],
                    'reference_region': [nan_columns, 0, 512, 8],
                    **G,
                },
            )
        )
        check(
            'compare_to_reference',
            'a region without the NaN pixels is compared',
            'luma distributions: close (EMD 0.00' in t and 'no comparison' not in t,
            t,
        )
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': ramp}], **G})


FIT_BACK = 'every parameter is back as it was'  # fit_to_reference's last line


async def check_a_fit_finds_values_that_give_the_reference(ctx: Ctx) -> None:
    """A search over an HSL's saturation and a graph input, against a reference made from the node's own image at values
    the search isn't given. From values far from them, set by the last edit, it comes close. It gives the ops that set
    the best values, and both parameters are back. The reference file's right half is white, and reference_region
    leaves it out. undo_edits then takes back that edit, with the search's steps on the way: the values are those that
    made the reference."""
    c, G = ctx.c, ctx.G
    async with a_colour_to_fit(ctx, saturation=0.75, light=0.4) as hsl:
        made_with = await as_held(ctx, hsl)
        path, region = await as_reference(ctx, hsl, 'wanted.png')
        far: list[Json] = [
            {'op': 'set', 'node': hsl, 'params': {'saturation': 0.3}},
            {'op': 'set', 'node': 'graph', 'params': {'fit_light': 0.6}},
        ]
        await c('apply_edits', {'ops': far, **G})
        before = await as_held(ctx, hsl)
        r_ = await c(
            'fit_to_reference',
            {
                'parameters': [
                    {'node_id': hsl, 'param': 'saturation', 'min': 0, 'max': 1},
                    {'node_id': 'graph', 'param': 'fit_light', 'min': 0.2, 'max': 0.7},
                ],
                'reference_path': path,
                'reference_region': region,
                'view_node': hsl,
                'output': 'unique_filter_output',
                'tries': 20,
                'tile_size': 64,
                **G,
            },
        )
        t = text(r_)
        after = await as_held(ctx, hsl)
        score = re.search(r'^tone difference ([\d.]+) now, ([\d.]+) at the best values: close \(', t, re.M)
        check(
            'fit_to_reference',
            'far from the values that made the reference, it comes close in 20 tries',
            t.startswith('fit to wanted.png, 20 tries\n') and score is not None and float(score.group(1)) > 0.05,
            t,
        )
        size = None if r_.is_error else image_size(r_)
        check(
            'fit_to_reference',
            'its image: the reference, now and best',
            size == (3 * 64 + 2 * 6, 64 + 18),
            str(size),
        )
        check(
            'fit_to_reference',
            "every parameter is back after it, a node's and a graph input",
            t.endswith(FIT_BACK) and before == after and made_with != before,
            after[-300:],
        )
        undone = text(await c('undo_edits', {}))
        check(
            'undo_edits',
            "after a search, it takes back the agent's last edit, the search's steps on the way",
            fit_steps(undone) == 2 and await as_held(ctx, hsl) == made_with,
            undone,
        )
        ops: list[Json] = json.loads(line_starting(t, 'apply_edits ops').partition(': ')[2] or '[]')
        # from the far values again: the undo put back those that made the reference (REVIEW.md TST-1379)
        await c('apply_edits', {'ops': [*far, *ops], **G})
        held, best = await as_held(ctx, hsl), best_values(t)
        unset = [param for param, value in best.items() if not re.search(holding(param, value), held)]
        scored = text(
            await c(
                'compare_to_reference',
                {
                    'node_id': hsl,
                    'reference_path': path,
                    'reference_region': region,
                    **G,
                },
            )
        )
        check(
            'fit_to_reference',
            'the ops it gives set the best values, which it scored',
            len(best) == 2 and not unset and 'luma distributions: close' in scored,
            '%s | best %s, not set: %s | %s' % (ops, best, unset, line_starting(scored, 'luma distributions')),
        )


async def check_a_cancel_during_a_fit_gives_the_best_so_far(ctx: Ctx) -> None:
    """cancel_designer_job sent while a search's first batch runs, two of its tries made: the search ends, says after how
    many tries, gives the best of them, and every parameter is back, an int one among them."""
    c, G, clouds = ctx.c, ctx.G, ctx.clouds
    path = os.path.join(ctx.scratch, 'dark.png')
    Image.new('RGB', (8, 8), (40, 20, 10)).save(path)
    async with a_colour_to_fit(ctx, saturation=0.5, light=0.6) as hsl:
        before = await as_held(ctx, hsl, clouds)
        search = asyncio.create_task(
            c(
                'fit_to_reference',
                {
                    'parameters': [
                        {'node_id': clouds, 'param': 'scale', 'min': 1, 'max': 16},
                        {'node_id': 'graph', 'param': 'fit_light', 'min': 0, 'max': 1},
                    ],
                    'reference_path': path,
                    'view_node': hsl,
                    'tries': 60,
                    **G,
                },
            )
        )
        started = await first_tries_written(60)
        said = text(await c('cancel_designer_job', {}))
        t = text(await search)
        after = await as_held(ctx, hsl, clouds)
        stopped = re.match(r'fit to dark\.png, stopped after (\d+) of 60 tries: .*cancelled by client', t)
        check(
            'fit_to_reference',
            'a cancel partway: the best so far, and after how many tries',
            started
            and stopped is not None
            and 2 <= int(stopped.group(1)) < 60
            and re.search(r'^tone difference|^no value tried', t, re.M) is not None,
            '%s | %s' % (t, said),
        )
        check(
            'fit_to_reference',
            'every parameter is back after a cancel, an int one too',
            t.endswith(FIT_BACK) and before == after and re.search(r'scale = 4\b', before) is not None,
            after[-300:],
        )


async def check_a_search_the_client_cancels_sends_no_other_job(ctx: Ctx) -> None:
    """The client cancels a search's call while its first batch runs, as Esc in Claude Code does: the SDK's client sends
    `notifications/cancelled` when the call's task is cancelled. That batch ends by itself, no second one comes, and the
    parameter is back (REVIEW.md SRV-373). undo_edits then counts the batches, one step each, on its way to the edit made
    before the search (REVIEW.md TST-1377)."""
    c, G = ctx.c, ctx.G
    path = os.path.join(ctx.scratch, 'dark.png')
    Image.new('RGB', (8, 8), (40, 20, 10)).save(path)
    async with a_colour_to_fit(ctx, saturation=0.5, light=0.6) as hsl:
        await c('apply_edits', {'ops': [{'op': 'set', 'node': hsl, 'params': {'saturation': 0.45}}], **G})
        before = await as_held(ctx, hsl)
        asked: list[Json] = [{'node_id': hsl, 'param': 'saturation', 'min': 0, 'max': 1}]
        arguments: dict[str, Json] = {'parameters': asked, 'reference_path': path, 'view_node': hsl, 'tries': 20}
        search = asyncio.create_task(c('fit_to_reference', {**arguments, **G}))
        started = await first_tries_written(60)
        search.cancel()
        await batches_scored(60)
        after = await as_held(ctx, hsl)  # two calls, the second of which would wait behind a second batch
        undone = text(await c('undo_edits', {}))
        batches = fit_steps(undone)
        check(
            'fit_to_reference',
            'a call the client cancels sends no other job, the parameter back',
            started and search.cancelled() and batches == 1 and before == after,
            '%d batches | %s | %s' % (batches, undone, after[-200:]),
        )


async def check_an_hsl_nodes_hue_goes_round_once_every_half(ctx: Ctx) -> None:
    """An HSL's images at hue 0, 0.5 and 1 are the same, no pixel more than an 8-bit step apart, and those at 0.3 and
    0.8 too. Hue 0.25 gives another than 0. fit_to_reference searches a hue by it (server_tools/fit.py, HUE_TURN)."""
    c, G = ctx.c, ctx.G
    ops: list[Json] = [
        {'op': 'add', 'definition': 'gradient', 'ref': 'map', 'params': {'gradientrgba': ORANGE_AND_BLUE}},
        {'op': 'connect', 'from': ctx.clouds, 'to': 'map', 'input': 'input1'},
    ]
    at = {0.0: 'a', 0.25: 'b', 0.3: 'c', 0.5: 'd', 0.8: 'e', 1.0: 'f'}  # each hue's node
    for hue, ref in at.items():
        ops.append({'op': 'add', 'definition': 'hsl', 'ref': ref, 'params': {'hue': hue}})
        ops.append({'op': 'connect', 'from': 'map', 'to': ref, 'input': 'input1'})
    added = refs(text(await c('apply_edits', {'ops': ops, **G})))
    try:
        apart: dict[tuple[float, float], float] = {}
        for one, other in ((0.0, 0.5), (0.0, 1.0), (0.3, 0.8), (0.0, 0.25)):
            t = text(await c('node_stats', {'node_id': added[at[one]], 'against': added[at[other]], **G}))
            found = diffs(t)
            apart[one, other] = max(found[n][0] for n in 'RGB') if found else 1.0
        another = apart.pop((0.0, 0.25))
        check(
            'designer facts',
            "an HSL's hue goes round once every 0.5 (GUIDE.md)",
            max(apart.values()) <= 1 / 255 + 1e-6 and another > 0.2,
            'the largest difference of R, G and B between hues %s, and between 0 and 0.25 %s' % (apart, another),
        )
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': node} for node in added.values()], **G})


async def check_a_search_over_a_hue_ends_on_the_references_colour(ctx: Ctx) -> None:
    """Almost grey stones made purple by an HSL, searched from its middle values over every hue and every saturation, the
    plain grey ones too. The search ends near the purple. Before the score compared colours and the hue was a place on a
    circle, it ended on saturation 0, all grey, here (2026-12-15). A search whose saturations are all grey says that the
    colour is lost."""
    c, G = ctx.c, ctx.G
    async with a_colour_to_fit(ctx, saturation=0.7, light=0.6, keys=STONES) as hsl:
        await c('apply_edits', {'ops': [{'op': 'set', 'node': hsl, 'params': {'hue': 0.2}}], **G})
        path, region = await as_reference(ctx, hsl, 'purple.png')
        middle: list[Json] = [
            {'op': 'set', 'node': hsl, 'params': {'hue': 0.5, 'saturation': 0.5}},
            {'op': 'set', 'node': 'graph', 'params': {'fit_light': 0.5}},
        ]
        await c('apply_edits', {'ops': middle, **G})

        async def search(most_saturated: float, tries: int) -> str:
            asked: list[Json] = [
                {'node_id': hsl, 'param': 'hue', 'min': 0, 'max': 1},
                {'node_id': hsl, 'param': 'saturation', 'min': 0, 'max': most_saturated},
                {'node_id': 'graph', 'param': 'fit_light', 'min': 0.2, 'max': 0.8},
            ]
            arguments: dict[str, Json] = {'parameters': asked, 'reference_path': path, 'reference_region': region}
            return text(await c('fit_to_reference', {**arguments, 'view_node': hsl, 'tries': tries, **G}))

        t = await search(1, 30)
        check(
            'fit_to_reference',
            'a search over every hue and saturation ends on the colour, not on grey',
            best_values(t).get('saturation', 0) > 0.5 and 'WARNING' not in t and ': different' not in t,
            t,
        )
        t = await search(0.2, 10)
        check(
            'fit_to_reference',
            'a search of grey saturations alone says that the colour is lost',
            re.search(
                r"^WARNING: the closest output has lost the reference's colour: it is 0\.0\d\d colourful", t, re.M
            )
            is not None,
            t,
        )


async def check_a_region_scores_one_part_of_the_output(ctx: Ctx) -> None:
    """An output whose left half is an HSL's image and whose right half is green, as two strips of a trim sheet are, a
    Pixel Processor's. The reference is that left half at a saturation of 0.75. Of the left half alone, sweep_param names
    0.75 the closest and fit_to_reference finds it, both close. The whole output differs from it by 0.218 at 0.75
    (2026-12-15), so neither result holds without the region."""
    c, G = ctx.c, ctx.G
    async with a_colour_to_fit(ctx, saturation=0.75, light=0.4) as hsl:
        path, _ = await as_reference(ctx, hsl, 'half.png')
        half: list[Json] = [
            0,
            0,
            256,
            512,
        ]  # of the output, and of the reference's file, which holds the HSL's whole image
        added = await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'pixelprocessor', 'ref': 'halves'}], **G})
        halves = refs(text(added))['halves']
        try:
            edits: list[Json] = [
                {'op': 'connect', 'from': hsl, 'to': halves, 'input': 'input'},
                {'op': 'set', 'node': hsl, 'params': {'saturation': 0.3}},
            ]
            await c('apply_edits', {'ops': edits, **G})
            two_halves = 'sample(0, $pos) if $pos.x < 0.5 else float4(0.1, 0.8, 0.2, 1.0)'
            if refused(await c('set_function', {'node_id': halves, 'expression': two_halves, **G})):
                return
            scored: dict[str, Json] = {'view_node': halves, 'reference_path': path, 'reference_region': half, **G}
            swept: dict[str, Json] = {'node_id': hsl, 'param': 'saturation', 'values': [0.5, 0.75, 0.25], **scored}
            searched: list[Json] = [{'node_id': hsl, 'param': 'saturation', 'min': 0, 'max': 1}]
            fitted: dict[str, Json] = {'parameters': searched, 'tries': 10, **scored}
            t = text(await c('sweep_param', {**swept, 'region': half})).splitlines()[-1]
            check(
                'sweep_param',
                'a region of the output: its known value is the closest, and close',
                t.startswith('closest to half.png: saturation = 0.75, tone difference 0.0') and ': close (' in t,
                t,
            )
            t = text(await c('fit_to_reference', {**fitted, 'region': half}))
            check(
                'fit_to_reference',
                'a region of the output: it comes close',
                re.search(r'^tone difference [\d.]+ now, 0\.0\d\d at the best values: close \(', t, re.M) is not None
                and 'saturation: 0.3 now, 0.75 best' in t
                and '\nregion 256x512 of 512x512\n' in t
                and t.endswith(FIT_BACK),
                t,
            )
            outside = text(await c('sweep_param', {**swept, 'values': [0.5], 'region': [5000, 0, 5100, 10]}))
            check(
                'sweep_param',
                'a region outside the output is refused, the parameter back',
                re.search(r'region \[5000, 0, 5100, 10\] is empty for the 512x512 image\nrestored .* to 0\.3$', outside)
                is not None,
                outside,
            )
        finally:
            await c('apply_edits', {'ops': [{'op': 'delete', 'node': halves}], **G})


async def check_a_fit_refuses_what_it_cant_search(ctx: Ctx) -> None:
    """A parameter of four numbers, and one a graph input drives: each refused, saying what to fit instead. So is an
    output the view node lacks, before any parameter is set: no line then says they are back (REVIEW.md SRV-384)."""
    c, G = ctx.c, ctx.G
    path = os.path.join(ctx.scratch, 'grey.png')
    Image.new('L', (8, 8), 100).save(path)
    async with a_colour_to_fit(ctx, saturation=0.5, light=0.5) as hsl:
        for name, node, param, says in (
            (
                'a parameter of four numbers',
                ctx.lv,
                'levelinlow',
                'levelinlow is of type float4, and fit_to_reference takes',
            ),
            ('a driven parameter', hsl, 'luminosity', 'fit the graph input instead'),
        ):
            asked: list[Json] = [{'node_id': node, 'param': param, 'min': 0, 'max': 1}]
            r_ = await c('fit_to_reference', {'parameters': asked, 'reference_path': path, 'view_node': hsl, **G})
            check('fit_to_reference', name + ' is refused', r_.is_error and says in text(r_), text(r_))
        searched: list[Json] = [{'node_id': hsl, 'param': 'saturation', 'min': 0, 'max': 1}]
        r_ = await c(
            'fit_to_reference',
            {'parameters': searched, 'reference_path': path, 'view_node': hsl, 'output': 'nope', **G},
        )
        t = text(r_)
        check(
            'fit_to_reference',
            'an output the view node lacks is refused before anything is set',
            r_.is_error
            and "output 'nope' not on node %s; outputs: ['unique_filter_output']" % hsl in t
            and FIT_BACK not in t,
            t,
        )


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


async def check_each_step_is_what_the_function_computes(ctx: Ctx) -> None:
    """Each step of each function of CASES, read by its name, is bit for bit the value that a function written to output
    it gives, at every pixel, or that the function's own result holds."""
    nodes = await cases_made(ctx)
    if not nodes:
        return
    try:
        for what, case in CASES.items():
            steps = list(case.steps or case.in_result)
            t = await at_every_pixel(ctx, nodes[what], steps)
            got, columns = by_pixel(t), numbers_printed(t)
            whole = columns == numbers_listed(t) and list(dict.fromkeys(columns)) == steps
            check('node_stats', 'steps, all given: %s' % what, whole, t[:400])
            if case.in_result:
                own = by_pixel(await at_every_pixel(ctx, nodes[what]))
                width = len(got[0]) if got else 0
                wrong = differing(got, [numbers[:width] for numbers in own])
                check('node_stats', 'steps: %s' % what, not wrong, wrong + ' | ' + t[:400])
                continue
            for step in steps:
                its = [k for k, name in enumerate(columns) if name == step]
                given = by_pixel(await at_every_pixel(ctx, nodes[direct(what, step)]))
                want = [numbers[: len(its)] for numbers in given]
                wrong = differing([[numbers[k] for k in its] for numbers in got], want)
                check('node_stats', 'steps, `%s`: %s' % (step, what), not wrong, wrong + ' | ' + t[:400])
    finally:
        await cases_deleted(ctx, nodes)


async def check_a_rand_the_function_doesnt_compute_everywhere(ctx: Ctx) -> None:
    """In a function without a loop, Designer computes a `rand` that one side of a condition reads only where it takes that
    side, in a function graph called too, and none in a component that the result doesn't use. The result names each
    number that needs such a `rand`, as its values may not be the function's own, and in MOVED one isn't. Of each function
    of APART, every number of a step is right wherever the function computes it, those read with it too."""
    c, G = ctx.c, ctx.G
    nodes = await processor_added(ctx, PRECISE)
    if not nodes:
        return
    pp = nodes['pp']
    try:
        for name in ('mcp_picked', 'mcp_pair', 'mcp_swapped'):
            body, inputs = CALLED[name]
            if refused(await c('set_function', {'function': name, 'expression': body, 'inputs': dict(inputs), **G})):
                return
        for what, case in APART.items():
            if not await function_given(ctx, pp, dedent(case.source).strip()):
                return
            own = by_pixel(await at_every_pixel(ctx, pp))
            t = await at_every_pixel(ctx, pp, case.steps)
            got = by_pixel(t)
            if len(own) != len(PIXELS) or len(got) != len(PIXELS):
                check('node_stats', 'steps, a rand %s: every pixel read' % what, False, t[:400])
                return
            columns = [n.partition('=')[0] for n in values_named(t)[0]]
            for number, (held, left, top) in case.holds.items():
                computed = [y * SIDE + x for y in range(top, SIDE) for x in range(left, SIDE)]
                column = columns.index(number)
                wrong = [PIXELS[at] for at in computed if got[at][column] != own[at][held]]
                check('node_stats', 'steps, a rand %s: `%s`' % (what, number), not wrong, str(wrong[:5]))
            check('node_stats', 'steps, a rand %s: said' % what, not_its_own(t) == case.said, t[:400])
        if not await function_given(ctx, pp, MOVED):
            return
        own = by_pixel(await at_every_pixel(ctx, pp))
        t = await at_every_pixel(ctx, pp, ['v'])
        # where the function gives v.x, on the left and not above the diagonal
        drawn = {at for at in range(len(PIXELS)) if at % SIDE < SIDE // 2 and at % SIDE <= at // SIDE}
        moved = [
            PIXELS[at] for at, (g, o) in enumerate(zip(by_pixel(t), own, strict=False)) if at in drawn and g[0] != o[2]
        ]
        check(
            'node_stats',
            "steps, a rand whose value isn't the function's own: said",
            not_its_own(t) == 'v.x and v.y',
            t[:400],
        )
        check('designer facts', 'naming a rand can change what the function draws', bool(moved), str(moved[:5]))
    finally:
        await nodes_deleted(ctx, nodes)


async def check_a_rand_of_another_packages_function(ctx: Ctx) -> None:
    """A function graph made by hand can call one of another package, where a `rand` isn't seen. Its number is read apart
    and named, and the `rand` read with it is right at every pixel (REVIEW.md SRV-475)."""
    c = ctx.c
    host, lender = 'mcp_selftest_borrows', 'mcp_selftest_lends'
    there = ctx.fresh('measure')
    there.G = {'graph': host}
    made: list[tuple[str, ToolArgs]] = [
        ('create_graph', {'name': lender, 'size_log2': 5}),
        ('create_graph', {'name': host, 'size_log2': 5}),
        ('set_function', {'function': 'mcp_lent', 'expression': 'rand(k)', 'inputs': {'k': 'float'}, 'graph': lender}),
        ('set_function', {'function': 'mcp_borrowed', 'expression': 'k', 'inputs': {'k': 'float'}, 'graph': host}),
        (
            'execute_designer_code',
            {'code': ctx.helper_source + BORROWED.replace('__HOST__', repr(host)).replace('__LENDER__', repr(lender))},
        ),
    ]
    try:
        for tool, args in made:
            if refused(await c(tool, args)):
                return
        nodes = await processor_added(there, PRECISE)
        source = 'd = mcp_borrowed(1); k = rand(1); float4(d if $pos.x > 0.5 else 0.0, k, 0, 1)'
        if not nodes or not await function_given(there, nodes['pp'], source):
            return
        own = by_pixel(await at_every_pixel(there, nodes['pp']))
        t = await at_every_pixel(there, nodes['pp'], ['d', 'k'])
        wrong = differing([n[1:] for n in by_pixel(t)], [n[1:2] for n in own])
        what = "steps, a rand of another package's function"
        check('node_stats', '%s, on one side of a condition: the one beside it' % what, not wrong, wrong)
        check('node_stats', '%s: said' % what, not_its_own(t) == 'd', t[:400])
    finally:
        for name in (host, lender):  # the one using the other first
            await c('close_package', {'graph_or_path': name})


async def check_what_a_rand_draws(ctx: Ctx) -> None:
    """Designer facts (GUIDE.md, Processors): a pixel's `rand`s take its random numbers in the order Designer computes
    them. One that the output doesn't need takes none, a component of a vector among them, nor one on the side of a
    condition not taken. In a function holding a loop, a name's `rand` takes one there too, as each name is set at every
    pixel, but one without a name doesn't (REVIEW.md TST-1502). The second operand of `and` and `or` is computed at every
    pixel."""
    nodes = await processor_added(ctx, PRECISE)
    if not nodes:
        return

    async def drawn(expression: str) -> tuple[list[str], list[str]]:
        """The first number and the second of each pixel of the function `expression`, none when a call failed."""
        numbers = await numbers_given(ctx, nodes['pp'], expression)
        return [n[0] for n in numbers], [n[1] for n in numbers]

    try:
        first, second = await drawn('a = rand(1); b = rand(1); float4(a, b, 0, 1)')
        alike = sum(a == b for a, b in zip(first, second, strict=True))
        check('designer facts', 'two rands give two numbers', len(first) == len(PIXELS) and alike < 10, str(alike))
        only, _ = await drawn('a = rand(1); b = rand(1); float4(b, 0, 0, 1)')
        check('designer facts', 'the second rand, the first left out, takes the first number', only == first != [])
        by_side = [a if at % SIDE < SIDE // 2 else b for at, (a, b) in enumerate(zip(first, second, strict=True))]
        loop = dedent("""\
            x = 0.0
            for i in range(2):
                x = x + 0.25
            """)
        for what, m, expected in (
            ('on the side of a condition not taken, takes no number', 'm = rand(1) if $pos.x > 0.5 else 0.0', by_side),
            ('there in a function holding a loop, takes none', loop + 'm = rand(1) if $pos.x > 0.5 else x', by_side),
            (
                'that a name holds, there in a function holding a loop, takes one',
                loop + 'd = rand(1); m = d if $pos.x > 0.5 else x',
                second,
            ),
            ("in a component the result doesn't use, takes none", 'm = (float2(rand(1), rand(1)) * 2).x', second),
            ('as the second operand of `and`, takes one', 'm = 1.0 if $pos.x < 0.5 and rand(1) > 0.5 else 0.0', second),
            ('as the second operand of `or`, takes one', 'm = 1.0 if $pos.x < 0.5 or rand(1) > 0.5 else 0.0', second),
        ):
            _, after = await drawn(m + '; k = rand(1); float4(m, k, 0, 1)')
            pairs = list(zip(after, expected, strict=False))  # none when a call failed
            wrong = sum(a != b for a, b in pairs) if pairs else len(PIXELS)
            check('designer facts', 'a rand %s' % what, not wrong, 'the rand after it differs at %d pixels' % wrong)
    finally:
        await nodes_deleted(ctx, nodes)


async def check_what_else_is_computed_changes_a_last_digit(ctx: Ctx) -> None:
    """Designer fact (GUIDE.md, Processors): the last digit of a float changes with what else the function computes, so
    that two pixels of one value can be a last digit apart in one function, and equal in another (REVIEW.md SRV-476)."""
    nodes = await processor_added(ctx, PRECISE)
    if not nodes:
        return
    try:
        alone, beside = [
            [float(n[0]) for n in await numbers_given(ctx, nodes['pp'], expression)] for expression in (ALONE, BESIDE)
        ]
        far = [abs(a - b) for a, b in zip(alone, beside, strict=False) if a != b]
        rounded = bool(far) and max(far) < 2**-23
        check('designer facts', 'what else is computed changes a last digit', rounded, '%d pixels' % len(far))
        rows = [[values[at : at + SIDE] for at in range(0, len(values), SIDE)] for values in (alone, beside)]
        several = [sum(len(set(row)) > 1 for row in of) for of in rows]
        check('designer facts', 'pixels of one value differ in one of them', several[0] > several[1] == 0, str(several))
    finally:
        await nodes_deleted(ctx, nodes)


async def check_a_grey_processor_samples_in_colour(ctx: Ctx) -> None:
    """Designer fact (GUIDE.md, Processors): with colorswitch off, a Pixel Processor samples a colour image in colour."""
    c, G = ctx.c, ctx.G
    kinds = {'colour': PRECISE, 'grey': PRECISE_GREY}
    ops: Ops = [{'op': 'add', 'definition': 'pixelprocessor', 'ref': r, 'params': p} for r, p in kinds.items()]
    ops.append({'op': 'connect', 'from': 'colour', 'to': 'grey', 'input': 'input'})
    added = await c('apply_edits', {'ops': ops, **G})
    if refused(added):
        return
    nodes = refs(text(added))
    try:
        if not await function_given(ctx, nodes['colour'], 'float4(0.25, 0.75, 0, 1)'):
            return
        sampled = [float(n[0]) for n in await numbers_given(ctx, nodes['grey'], 's = sample(0, $pos); s.y - s.x')]
        check(
            'designer facts',
            'a grey processor samples a colour image in colour',
            set(sampled) == {0.5},
            str(sampled[:4]),
        )
    finally:
        await nodes_deleted(ctx, nodes)


async def check_steps_are_read_leaving_the_graph_as_it_was(ctx: Ctx) -> None:
    """Two values one last bit apart, the case that started ROADMAP item 146, read by one call that leaves the node's
    8-bit output, its function and the text the function keeps as they were. The graph has an output node, as nearly every
    material has. The call makes two reads, so an image left from the first would give `s` as `at.x` (REVIEW.md TST-1506).
    The result is the same with the graph in the editor and with another there, and undo_edits right after it takes back
    the edit made before it."""
    c, G = ctx.c, ctx.G
    nodes = await processor_added(ctx, GREY, shown=True)
    if not nodes:
        return
    pp = nodes['pp']
    try:
        if not await function_given(ctx, pp, HALVES):
            return
        read: ToolArgs = {
            'node_id': pp,
            'steps': ['s', 'far', 'n', 'at'],
            'region': [0, 0, 32, 1],
            'points': [[0, 0], [31, 0], [32, 0]],
            **G,
        }

        async def state() -> str:
            function = text(await c('describe_graph', {'node_id': pp, 'list_nodes': True, **G}))
            return await described(ctx) + function + text(await c('node_stats', {'node_id': pp, **G}))

        for where, opened in (
            ('with another graph in the editor', 'mcp_selftest_other'),
            ('in the editor', TEST_GRAPH),  # last: the graph the other checks have there
        ):
            if opened != TEST_GRAPH and refused(await c('create_graph', {'name': opened, 'size_log2': 5})):
                return
            if refused(await c('open_graph', {'graph': opened})):
                return
            check('open_graph', 'the graph to read a step %s' % where, await graph_in_editor(c) == opened, opened)
            before = await state()
            t = text(await c('node_stats', read))
            check('node_stats', 'steps, their numbers and types, the graph %s' % where, t == HALVES_READ % pp, t)
            after = await state()
            check(
                'node_stats', 'steps leave the graph and the function as they were, %s' % where, after == before, after
            )
        check('describe_graph', 'the function still shows the text it was built from', HALVES in after, after[-900:])
        if not await function_given(ctx, pp, '0.25'):
            return
        before = await state()
        if not await function_given(ctx, pp, HALVES):
            return
        await c('node_stats', read)
        undone = text(await c('undo_edits', {}))
        check(
            'undo_edits',
            'right after a read of steps, one step of its own, takes back the edit before it',
            read_and_edit_undone(undone, 'Claude: set function of %s.perpixel' % pp),
            undone,
        )
        after = await state()
        check(
            'undo_edits',
            'the function is the one before, and no node of the read is back',
            after == before and '0.25' in after and HALVES not in after,
            after[-900:],
        )
        if not await function_given(ctx, pp, LOOPED):
            return
        before = await state()
        t = text(await c('node_stats', {'node_id': pp, 'steps': ['t@0', 'x', 'x@1', 't@2'], 'points': [[0, 0]], **G}))
        # x is 0.2 there, and each pass adds its half
        got = pixel_values(t).get((0, 0))
        check('node_stats', 'steps at passes of a loop, by hand', near(got, [0.1, 0.675, 0.45, 0.225]), t)
        after = await state()
        check(
            'node_stats', 'steps at passes leave the graph and the function as they were', after == before, after[-900:]
        )
    finally:
        await nodes_deleted(ctx, nodes)


async def check_what_has_no_steps_is_refused(ctx: Ctx) -> None:
    """A node whose function isn't computed at each pixel, a name that is no step, a function without a text that compiles
    to its nodes, and steps given with output or against: each is refused with its reason, and the graph is left as it
    was. (A graph of Designer's library: the safeguards category.)"""
    c, G = ctx.c, ctx.G
    kinds = {
        'vp': 'valueprocessor',
        'fx': 'fxmaps',
        'blend': 'blend',
        'empty': 'pixelprocessor',
        'pp': 'pixelprocessor',
    }
    ops: Ops = [{'op': 'add', 'definition': kind, 'ref': ref} for ref, kind in kinds.items()]
    ops += [{'op': 'add', 'definition': 'pixelprocessor', 'ref': ref} for ref in ('changed', 'by_hand')]
    added = await c('apply_edits', {'ops': ops, **G})
    if refused(added):
        return
    nodes = refs(text(added))
    try:
        for ref, expression in (('vp', 'x = 0.5; x'), ('pp', LOOPED), ('changed', LOOPED), ('by_hand', LOOPED)):
            if not await function_given(ctx, nodes[ref], expression):
                return
        for ref, code in (('changed', CHANGED_BY_HAND), ('by_hand', MADE_BY_HAND)):
            code = code.replace('__GRAPH__', repr(TEST_GRAPH)).replace('__NODE__', repr(nodes[ref]))
            if refused(await c('execute_designer_code', {'code': ctx.helper_source + code})):
                return
        before = await described(ctx)
        refusals: list[tuple[str, str, ToolArgs, str]] = [
            (
                'a Value Processor',
                'vp',
                {},
                'is a Value Processor, whose function gives one value, not one at each pixel',
            ),
            ('an FX-Map', 'fx', {}, "is an FX-Map, whose functions aren't computed at each pixel"),
            ('a node with no function of its own', 'blend', {}, 'has no function computed at each pixel'),
            ('a Pixel Processor with no function', 'empty', {}, 'has no function yet'),
            ('a function made by hand', 'by_hand', {}, 'has no named steps: it keeps no text, as one made by hand'),
            (
                'a function changed by hand',
                'changed',
                {},
                'has no named steps now: its nodes are no longer those its text gives',
            ),
            (
                'a name it lacks',
                'pp',
                {'steps': ['nope']},
                'the function has no step `nope`; its steps are k and x; at a pass of its loops, t@0',
            ),
            (
                'a name bound in a loop, without its pass',
                'pp',
                {'steps': ['t']},
                '`t` asks for a value inside a loop, which changes with the pass: `for i in range(3):` makes 3 passes, so '
                'write `t@0` to `t@2`',
            ),
            (
                'a pass its loop does not make',
                'pp',
                {'steps': ['x', 't@3']},
                '`t@3` names no pass that gives `t` a value: `for i in range(3):` makes 3 passes, so write',
            ),
            ('passes of two loops for one', 'pp', {'steps': ['t@0,1']}, '`t@0,1` names no pass that gives `t` a value'),
            ('a pass outside loops', 'pp', {'steps': ['k@1']}, 'no loop gives `k` a value: write `k`'),
            (
                "a pass of a name the result doesn't use",
                'pp',
                {'steps': ['stray@1']},
                "the function doesn't compute `stray@1`",
            ),
            ('a list', 'pp', {'steps': ['points']}, '`points` is a list of 2 items, not one value'),
            ("a name the result doesn't use", 'pp', {'steps': ['stray']}, "the function doesn't compute `stray`"),
            ('an output', 'pp', {'output': 'unique_filter_output'}, 'Give steps or output, not both'),
            ('another node to compare', 'pp', {'against': nodes['by_hand']}, 'Give steps or against, not both'),
        ]
        for what, ref, more, want in refusals:
            r = await c('node_stats', {'node_id': nodes[ref], 'steps': ['x'], **more, **G})
            check('node_stats', 'steps refused, with why: %s' % what, r.is_error and want in text(r), text(r)[-300:])
        check('node_stats', 'steps refused leave the graph as it was', await described(ctx) == before, before[:200])
    finally:
        await nodes_deleted(ctx, nodes)


async def check_steps_stopped_leave_no_node(ctx: Ctx) -> None:
    """A read of steps that fails as it builds the function, or that an abort stops as it copies the node, before its first
    compute or as it removes its first node, leaves no node in the graph. The abort is the plugin's, raised by a tracer of
    the check's at that line (test_node_steps.py lands one on every line)."""
    c = ctx.c
    nodes = await processor_added(ctx, GREY)
    if not nodes:
        return
    try:
        if not await function_given(ctx, nodes['pp'], '0.25'):
            return
        # each with the files of the reads made before it
        lacking = {'definition': 'instance', 'constant': 'mcp_none'}
        stops: list[tuple[str, str, dict[str, str], str]] = [
            ('nothing', '^nothing$', {}, "READ ['0.raw', '1.raw']"),
            ('a function that can not be built', '^nothing$', lacking, "FAILED 'mcp_none'"),
            ('an abort once the node is copied', r'^ +_copy_inputs\(node, copy, links=True\)', {}, 'READ []'),
            ('an abort on the output node moved', r'^ +fg\.setOutputNode\(built\[output\], True\)', {}, 'READ []'),
            ('an abort on the first removal', r'g\.deleteNode\(', {}, "READ ['0.raw']"),
        ]
        for what, line, second, want in stops:
            lines = helper_lines(ctx.helper_source, line)
            code = STOPPED.replace('__LINES__', repr(lines)).replace('__SECOND__', repr(second))
            code = code.replace('__GRAPH__', repr(TEST_GRAPH)).replace('__NODE__', repr(nodes['pp']))
            t = text(await c('execute_designer_code', {'code': ctx.helper_source + ABORT_AT + code}))
            stopped = ('ABORTED' in t) == what.startswith('an abort')
            check(
                'node_stats', 'steps, stopped by %s: no node left' % what, stopped and want in t and 'LEFT True' in t, t
            )
    finally:
        await nodes_deleted(ctx, nodes)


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
    check('node_stats', 'exact known colour', t.endswith(': R=0.2, G=0.4, B=0.6, A=0.8'), t.splitlines()[-1])
    await c('apply_edits', {'ops': [{'op': 'delete', 'node': uni}], **G})
    await check_node_stats_against(ctx)
    await check_node_stats_prints_every_digit(ctx)
    await check_node_stats_gives_a_value(ctx)
    await check_what_reads_an_image_refuses_a_value(ctx)
    await check_what_a_value_processors_output_holds(ctx)
    await check_each_step_is_what_the_function_computes(ctx)
    await check_what_a_rand_draws(ctx)
    await check_what_else_is_computed_changes_a_last_digit(ctx)
    await check_a_grey_processor_samples_in_colour(ctx)
    await check_a_rand_the_function_doesnt_compute_everywhere(ctx)
    await check_a_rand_of_another_packages_function(ctx)
    await check_steps_are_read_leaving_the_graph_as_it_was(ctx)
    await check_what_has_no_steps_is_refused(ctx)
    await check_steps_stopped_leave_no_node(ctx)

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
    # neither switch keeps the value set (1, 1 / 3 / 5), and back to inherited gives the default
    # (REVIEW.md TST-45)
    kept_any = re.search(r'\(1, 1\)|FORMAT=\[[^]]*\b3\b|SEED=\[[^]]*\b5\b', fact)
    default_back = (
        re.search(r'NODE_SIZE=\[\([^)]*\), \(0, 0\)\]', fact)
        and re.search(r'NODE_FORMAT=\[\d+, 0\]; set: 3', fact)
        and re.search(r'GRAPH_SEED=\[-?\d+, 0\]', fact)
    )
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
    await check_a_sweep_names_the_value_closest_to_a_reference(ctx)
    await check_a_sweep_of_a_parameter_the_score_cant_see_names_no_value(ctx)
    await check_nan_pixels_get_no_score_and_no_verdict(ctx)
    await check_a_fit_finds_values_that_give_the_reference(ctx)
    await check_a_cancel_during_a_fit_gives_the_best_so_far(ctx)
    await check_a_search_the_client_cancels_sends_no_other_job(ctx)
    await check_an_hsl_nodes_hue_goes_round_once_every_half(ctx)
    await check_a_search_over_a_hue_ends_on_the_references_colour(ctx)
    await check_a_region_scores_one_part_of_the_output(ctx)
    await check_a_fit_refuses_what_it_cant_search(ctx)
