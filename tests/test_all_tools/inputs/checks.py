"""Exposed inputs and graph size: set_graph_size, apply_edits' expose and add_input ops (added_inputs.py),
list_graph_inputs, remove_graph_input, and parameters driven by functions."""

import os
import re
from collections.abc import Mapping
from textwrap import dedent

from test_all_tools.common import (
    GRAPH_OF,
    TEST_GRAPH,
    Ctx,
    Json,
    Ops,
    added_id,
    check,
    designer_script,
    helpers_source,
    line_starting,
    near,
    pixel_values,
    refs,
    refused,
    text,
)
from test_all_tools.inputs.added_inputs import (
    check_a_pixel_processor_reads_an_input_added,
    check_add_input_makes_an_input_of_each_type,
    check_what_add_input_refuses_changes_nothing,
    check_what_designer_gives_a_new_input,
)
from test_all_tools.inputs.own_parameters import (
    check_a_diff_names_a_dollar_parameter_with_its_dollar,
    check_the_tools_say_when_a_function_computes_a_graphs_own_parameter,
)

# how a refusal offers set_function, where it reaches the function (designer_helpers/graph_inputs.py, REPLACE)
REPLACE = 'replace the function with set_function'


async def run(ctx: Ctx) -> None:
    c, G, slope, lv = ctx.c, ctx.G, ctx.slope, ctx.lv
    # --- exposed inputs and graph size
    t = text(await c('set_graph_size', {'size_log2': 9, 'overridable': True, **G}))
    check('set_graph_size', 'overridable 512', 'overridable, default 512 px' in t, t)
    t = text(await c('set_graph_size', {'size_log2': 9, 'overridable': False, **G}))
    check('set_graph_size', 'fixed 512', 'size: fixed' in t, t)
    t = text(
        await c(
            'apply_edits',
            {
                'ops': [
                    {
                        'op': 'expose',
                        'node': lv,
                        'param': 'leveloutlow',
                        'input_id': 'floor',
                        'label': 'Floor',
                        'default': [0.25] * 4,
                        'min': 0,
                        'max': 1,
                    }
                ],
                **G,
            },
        )
    )
    check('apply_edits', 'expose: float4 with range', "graph input 'floor'" in t, t)
    t = text(await c('apply_edits', {'ops': [{'op': 'expose', 'node': slope, 'param': 'Samples'}], **G}))
    check('apply_edits', 'expose: int, defaults to current value', "'Samples'" in t and 'default 16' in t, t)
    # a failure after the function graph was created leaves no function graph behind
    # (REVIEW.md HLP-3): the getter for float4 renamed to a type that doesn't exist
    helpers_src = helpers_source()
    t = text(
        await c(
            'execute_designer_code',
            {
                'code': helpers_src
                + (
                    dedent("""
                        set_params(%r, %r, {'levelinhigh': [0.8] * 4})
                        _GETTERS['float4'] = 'get_no_such_type'
                        try:
                            expose_param(%r, %r, 'levelinhigh', input_id='broken')
                        except (Exception, APIException) as e:
                            print('FAILED', type(e).__name__)
                        g = find_graph(%r); n = g.getNodeFromId(%r)
                        p = n.getPropertyFromId('levelinhigh', SDPropertyCategory.Input)
                        print('LEFT_GRAPH=%%s LEFT_INPUT=%%s VALUE=%%.2f' %% (n.getPropertyGraph(p) is not None, g.getPropertyFromId('broken', SDPropertyCategory.Input) is not None, n.getPropertyValue(p).get().x))
                        set_params(%r, %r, {'levelinhigh': [1.0] * 4})""")
                )
                % (TEST_GRAPH, lv, TEST_GRAPH, lv, TEST_GRAPH, lv, TEST_GRAPH, lv)
            },
        )
    )
    # ...and the parameter keeps the value it had (adding the graph reset it; REVIEW.md HLP-21)
    check(
        'apply_edits',
        'expose: a failure midway leaves nothing behind',
        'FAILED' in t and 'LEFT_GRAPH=False LEFT_INPUT=False VALUE=0.80' in t,
        t.strip()[-160:],
    )
    # and when the parameter already had an empty function graph, which is reused, a
    # failure leaves no half-made get node in it (REVIEW.md HLP-15)
    t = text(
        await c(
            'execute_designer_code',
            {
                'code': helpers_src
                + (
                    dedent("""
                        g = find_graph(%r); n = g.newNode('sbs::compositing::levels')
                        p = n.getPropertyFromId('levelinhigh', SDPropertyCategory.Input)
                        n.newPropertyGraph(p, 'SDSBSFunctionGraph')
                        cls = type(n.getPropertyGraph(p))
                        real = cls.setOutputNode
                        def _fails(*a, **k):
                            raise RuntimeError('fails on purpose')
                        cls.setOutputNode = _fails
                        try:
                            try:
                                expose_param(%r, n.getIdentifier(), 'levelinhigh', input_id='broken_reused')
                            except (Exception, APIException) as e:
                                print('FAILED', type(e).__name__)
                        finally:
                            cls.setOutputNode = real
                        fg = n.getPropertyGraph(p)
                        print('LEFT_NODES=%%d LEFT_INPUT=%%s' %% (len(fg.getNodes()) if fg is not None else 0, g.getPropertyFromId('broken_reused', SDPropertyCategory.Input) is not None))
                        g.deleteNode(n)""")
                )
                % (TEST_GRAPH, TEST_GRAPH)
            },
        )
    )
    check(
        'apply_edits',
        'expose: a failure on a reused empty function graph leaves no node in it',
        'FAILED' in t and 'LEFT_NODES=0 LEFT_INPUT=False' in t,
        t.strip()[-160:],
    )
    # setting a driven parameter would change only a hidden constant (REVIEW.md HLP-2)
    r_ = await c('apply_edits', {'ops': [{'op': 'set', 'node': lv, 'params': {'leveloutlow': [0.5] * 4}}], **G})
    check(
        'apply_edits',
        'set: refuses a parameter driven by a graph input, naming no set_function',
        r_.is_error and "driven by graph input 'floor'" in text(r_) and 'set_function' not in text(r_),
        text(r_),
    )
    r_ = await c(
        'apply_edits', {'ops': [{'op': 'expose', 'node': lv, 'param': 'leveloutlow', 'input_id': 'floor'}], **G}
    )
    check(
        'apply_edits', 'expose: error on duplicate input', r_.is_error and 'already has an input' in text(r_), text(r_)
    )
    # bound to a graph input, its way out is removing that input, not set_function (REVIEW.md HLP-231)
    r_ = await c(
        'apply_edits', {'ops': [{'op': 'expose', 'node': lv, 'param': 'leveloutlow', 'input_id': 'floor2'}], **G}
    )
    check(
        'apply_edits',
        'expose: refuses a parameter bound to a graph input, naming no set_function',
        r_.is_error and 'remove its graph input first' in text(r_) and 'set_function' not in text(r_),
        text(r_),
    )
    t = text(await c('list_graph_inputs', G))
    check(
        'list_graph_inputs',
        'inputs + users',
        'floor (float4)' in t and "label='Floor'" in t and '%s.leveloutlow' % lv in t and 'Samples' in t,
        t,
    )
    await c(
        'apply_edits',
        {
            'ops': [
                {
                    'op': 'expose',
                    'node': slope,
                    'param': 'Intensity',
                    'input_id': 'slope_amount',
                    'group': 'Shape',
                    'step': 0.5,
                    'min': 0,
                    'max': 20,
                }
            ],
            **G,
        },
    )
    t = text(await c('list_graph_inputs', G))
    line = next((l for l in t.splitlines() if l.startswith('slope_amount')), '')
    check('apply_edits', 'expose: group + step', "group='Shape'" in line and 'step=0.5' in line, line)
    await c('remove_graph_input', {'input_id': 'slope_amount', **G})
    await c('apply_edits', {'ops': [{'op': 'expose', 'node': lv, 'param': 'levelinmid', 'input_id': 'mid'}], **G})
    await designer_script(c, 'inputs/function_add_node', graph=TEST_GRAPH, node=lv)
    r_ = await c('remove_graph_input', {'input_id': 'mid', **G})
    still = 'mid (float4)' in text(await c('list_graph_inputs', G))
    check(
        'remove_graph_input',
        'refuses while a larger function reads it, naming set_function',
        r_.is_error and 'read inside the functions' in text(r_) and REPLACE in text(r_) and still,
        text(r_),
    )

    # an empty function graph on a parameter drives nothing (REVIEW.md HLP-13, HLP-16),
    # measured: adding one resets the stored value to its default and the output follows
    # that value; a set op then sets the value (which deletes the empty graph) and the
    # output follows again
    def stats_max(text_: str) -> float | None:
        m = re.search(r'^\w: min \S+  max (\S+)', text_, re.M)
        return float(m.group(1)) if m else None

    max_default = stats_max(text(await c('node_stats', {'node_id': lv, **G})))
    await c('apply_edits', {'ops': [{'op': 'set', 'node': lv, 'params': {'levelouthigh': [0.5, 0.5, 0.5, 1]}}], **G})
    max_half = stats_max(text(await c('node_stats', {'node_id': lv, **G})))
    empty_fn = text(await designer_script(c, 'inputs/add_empty_function', graph=TEST_GRAPH, node=lv))
    max_empty = stats_max(text(await c('node_stats', {'node_id': lv, **G})))
    check(
        'designer facts',
        'adding a function graph resets the stored value; the output follows the stored value',
        'EMPTY_FUNCTION nodes=0 value=(1.0, 1.0, 1.0, 1.0)' in empty_fn
        and max_half is not None
        and max_default is not None
        and max_half < max_default - 0.3
        and max_empty is not None
        and abs(max_empty - max_default) < 0.002,  # render noise (TST-22)
        'max %s at 1.0, %s at 0.5, %s with an empty graph added; %s'
        % (max_default, max_half, max_empty, empty_fn.strip()),
    )
    t = text(await c('describe_graph', {'node_ids': [lv], 'include_params': True, **G}))
    r_ = await c(
        'apply_edits', {'ops': [{'op': 'set', 'node': lv, 'params': {'levelouthigh': [0.5, 0.5, 0.5, 1]}}], **G}
    )
    kept = text(
        await c(
            'execute_designer_code',
            {
                'code': GRAPH_OF % TEST_GRAPH
                + dedent("""\
                    from sd.api.sdproperty import SDPropertyCategory
                    n = g.getNodeFromId(%r)
                    print('GRAPH_KEPT=%%s' %% (n.getPropertyGraph(n.getPropertyFromId('levelouthigh', SDPropertyCategory.Input)) is not None))""")
                % lv
            },
        )
    )
    max_set = stats_max(text(await c('node_stats', {'node_id': lv, **G})))
    check(
        'apply_edits',
        'set: an empty function graph is not "driven": the value is set and drives the output',
        not r_.is_error
        and 'levelouthigh <-' not in t
        and 'GRAPH_KEPT=False' in kept
        and max_set is not None
        and max_half is not None
        and abs(max_set - max_half) < 0.002,
        '%s | %s | max %s' % (text(r_).strip()[-80:], kept.strip(), max_set),
    )
    # sweep_param and the expose op agree (they use the same test, REVIEW.md TST-20)
    await designer_script(c, 'inputs/add_empty_function', graph=TEST_GRAPH, node=lv)
    r_sweep = await c(
        'sweep_param', {'node_id': lv, 'param': 'levelouthigh', 'values': [[0.4] * 4, [0.6] * 4], 'tile_size': 64, **G}
    )
    await designer_script(c, 'inputs/add_empty_function', graph=TEST_GRAPH, node=lv)
    r_expose = await c(
        'apply_edits',
        {'ops': [{'op': 'expose', 'node': lv, 'param': 'levelouthigh', 'input_id': 'empty_fn_check'}], **G},
    )
    await c('remove_graph_input', {'input_id': 'empty_fn_check', **G})
    check(
        'sweep_param',
        'an empty function graph is not "driven" for sweep_param and the expose op',
        not r_sweep.is_error and not r_expose.is_error,
        (text(r_sweep) if r_sweep.is_error else '') + (text(r_expose) if r_expose.is_error else '') or 'both ran',
    )
    # a driven parameter shows its source, not the constant it hides (REVIEW.md HLP-9)
    t = text(await c('describe_graph', {'node_ids': [lv], 'include_params': True, **G}))
    check(
        'describe_graph',
        'driven parameters show what drives them',
        "leveloutlow <- graph input 'floor'" in t and 'levelinmid <- a function' in t,
        t,
    )
    r_ = await c('apply_edits', {'ops': [{'op': 'expose', 'node': lv, 'param': 'levelinmid', 'input_id': 'mid2'}], **G})
    check(
        'apply_edits',
        'expose: refuses a parameter driven by a function, naming set_function',
        r_.is_error and 'already driven by a function' in text(r_) and REPLACE in text(r_),
        text(r_),
    )
    # set_function replaces a function, which a graph input can't stand for (REVIEW.md HLP-230)
    r_ = await c('apply_edits', {'ops': [{'op': 'set', 'node': lv, 'params': {'levelinmid': [0.5] * 4}}], **G})
    check(
        'apply_edits',
        'set: refuses a parameter driven by a function, naming set_function',
        r_.is_error and REPLACE in text(r_) and "node 'graph'" not in text(r_),
        text(r_),
    )
    # sweeping either kind of driven parameter would delete what drives it
    for param, driver in (('leveloutlow', 'graph input'), ('levelinmid', 'function')):
        r_ = await c('sweep_param', {'node_id': lv, 'param': param, 'values': [[0.4] * 4, [0.6] * 4], **G})
        check(
            'sweep_param',
            'refuses a parameter driven by a %s, naming set_function for a function' % driver,
            r_.is_error
            and 'is driven by a graph input or function' in text(r_)
            and (REPLACE in text(r_)) == (driver == 'function')
            and ('set_function' in text(r_)) == (driver == 'function'),
            text(r_),
        )
    # a function with nodes but no output node drives nothing (designer facts), yet setting the
    # value would delete it, so the tools leave it alone and say what it is
    stub = added_id(text(await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'levels'}], **G})))
    try:
        await c(
            'apply_edits', {'ops': [{'op': 'expose', 'node': stub, 'param': 'levelinlow', 'input_id': 'stub_in'}], **G}
        )
        await designer_script(c, 'inputs/function_no_output', graph=TEST_GRAPH, node=stub)

        t = text(await c('describe_graph', {'node_ids': [stub], 'include_params': True, **G}))
        check(
            'describe_graph',
            'a function with no output node is not shown as what drives the value',
            len(re.findall(r'^\s+levelouthigh\b', t, re.M)) == 1
            and 'no output node' in t
            and 'levelouthigh <-' not in t,
            t,
        )
        attempts: dict[str, tuple[str, Mapping[str, Json]]] = {
            'set': (
                'apply_edits',
                {'ops': [{'op': 'set', 'node': stub, 'params': {'levelouthigh': [0.5] * 4}}], **G},
            ),
            'expose': (
                'apply_edits',
                {'ops': [{'op': 'expose', 'node': stub, 'param': 'levelouthigh', 'input_id': 'stub_other'}], **G},
            ),
            'sweep': (
                'sweep_param',
                {'node_id': stub, 'param': 'levelouthigh', 'values': [[0.4] * 4, [0.6] * 4], **G},
            ),
        }
        count_nodes = (
            GRAPH_OF % TEST_GRAPH
            + dedent("""\
                from sd.api.sdproperty import SDPropertyCategory
                n = g.getNodeFromId(%r)
                print('STUB_NODES=%%d' %% len(n.getPropertyGraph(n.getPropertyFromId('levelouthigh', SDPropertyCategory.Input)).getNodes()))""")
            % stub
        )
        for what, (tool, args) in attempts.items():
            r_ = await c(tool, args)
            left = text(await c('execute_designer_code', {'code': count_nodes}))
            check(
                tool,
                '%s: says a function with no output node drives nothing, and keeps it' % what,
                r_.is_error
                and 'no output node' in text(r_)
                and 'drives nothing' in text(r_)
                and REPLACE in text(r_)
                and 'STUB_NODES=1' in left,
                '%s | %s' % (text(r_), left.strip()),
            )
        line = next((l for l in text(await c('list_graph_inputs', G)).splitlines() if l.startswith('stub_in')), '')
        check(
            'list_graph_inputs',
            'a function with no output node is not listed as driven',
            '%s.levelinlow' % stub in line and 'levelouthigh' not in line,
            line,
        )
        r_ = await c('remove_graph_input', {'input_id': 'stub_in', **G})
        left = text(await c('execute_designer_code', {'code': count_nodes}))
        check(
            'remove_graph_input',
            'refuses while a function with no output node reads it, and keeps it',
            r_.is_error
            and 'levelouthigh' in text(r_)
            and 'no effect on the output today' in text(r_)
            and 'STUB_NODES=1' in left,
            '%s | %s' % (text(r_), left.strip()),
        )
        # GUIDE.md's table says set_function replaces a function with no output node (REVIEW.md TST-720): its one node
        # gives way to the three of the new one (const_float4, const_float1, mulscalar), which drive the value
        r_ = await c(
            'set_function',
            {'expression': 'float4(0.5, 0.5, 0.5, 1) * 0.5', 'node_id': stub, 'parameter': 'levelouthigh', **G},
        )
        left = text(await c('execute_designer_code', {'code': count_nodes}))
        t = text(await c('describe_graph', {'node_ids': [stub], 'include_params': True, **G}))
        check(
            'set_function',
            'replaces a function with no output node, which then drives the value',
            not r_.is_error and 'STUB_NODES=3' in left and 'levelouthigh <- a function' in t,
            '%s | %s | %s' % (text(r_), left.strip(), t),
        )
        # a get node only counts as driving when it is connected to the function's output: here
        # stub_wired goes through an add node, and stub_orphan is connected to nothing
        await c(
            'apply_edits',
            {
                'ops': [
                    {'op': 'expose', 'node': stub, 'param': 'levelinmid', 'input_id': 'stub_wired'},
                    {'op': 'expose', 'node': stub, 'param': 'levelinhigh', 'input_id': 'stub_orphan'},
                ],
                **G,
            },
        )
        await designer_script(c, 'inputs/function_with_unconnected_get', graph=TEST_GRAPH, node=stub)
        lines = text(await c('list_graph_inputs', G)).splitlines()
        wired = next((l for l in lines if l.startswith('stub_wired')), '')
        orphan = next((l for l in lines if l.startswith('stub_orphan')), '')
        check(
            'list_graph_inputs',
            'drives: a connected get node counts, an unconnected one does not',
            wired.count('%s.leveloutlow' % stub) == 1
            and '%s.levelinmid' % stub in wired
            and '%s.levelinhigh' % stub in orphan
            and 'leveloutlow' not in orphan,
            '%s / %s' % (wired, orphan),
        )
        r_ = await c('remove_graph_input', {'input_id': 'stub_orphan', **G})
        kept = text(await c('list_graph_inputs', G))
        check(
            'remove_graph_input',
            'refuses while an unconnected get node names the input',
            r_.is_error and 'leveloutlow' in text(r_) and 'stub_orphan' in kept,
            text(r_),
        )
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': stub}], **G})
        for input_id in ('stub_in', 'stub_wired', 'stub_orphan'):
            await c('remove_graph_input', {'input_id': input_id, **G})
    await designer_script(c, 'inputs/function_delete', graph=TEST_GRAPH, node=lv)
    t = text(await c('remove_graph_input', {'input_id': 'mid', **G}))
    check('remove_graph_input', 'removes once nothing reads it', 'removed graph input mid' in t, t)
    # an FX-Map's functions read the graph's inputs too (measured on a copy of brick_1: the output follows such an
    # input, and changes when it is removed; REVIEW.md HLP-71)
    t = text(await designer_script(c, 'inputs/fxmap_reads_input', graph=TEST_GRAPH, input_id='fx_in'))
    fx = re.search(r'FX=(\d+)', t)
    try:
        line = next((l for l in text(await c('list_graph_inputs', G)).splitlines() if l.startswith('fx_in')), '')
        check('list_graph_inputs', "drives: an FX-Map's function counts", fx is not None and fx.group(1) in line, line)
        t = text(await c('describe_graph', {'node_ids': [fx.group(1)] if fx else [], 'include_params': True, **G}))
        check('describe_graph', "an FX-Map's function shows", "patternsize <- graph input 'fx_in'" in t, t)
        check(
            'describe_graph', 'an FX-Map is named, not a blank instance', ' fxmaps @' in t and 'instance: @' not in t, t
        )
        r_ = await c('remove_graph_input', {'input_id': 'fx_in', **G})
        still = 'fx_in' in text(await c('list_graph_inputs', G))
        check(
            'remove_graph_input',
            "refuses while an FX-Map's function reads it, and keeps it, naming no set_function",
            r_.is_error and fx is not None and fx.group(1) in text(r_) and 'set_function' not in text(r_) and still,
            text(r_),
        )
    finally:
        if fx:
            await c('apply_edits', {'ops': [{'op': 'delete', 'node': fx.group(1)}], **G})
        await c('remove_graph_input', {'input_id': 'fx_in', **G})
    # deleting a function on $outputsize switches its inheritance (designer facts): an unbound or rolled back one keeps
    # both, and so the size it had
    sized = added_id(text(await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'levels'}], **G})))
    try:
        await c('apply_edits', {'ops': [{'op': 'set', 'node': sized, 'params': {'$outputsize': [5, 5]}}], **G})
        await c(
            'apply_edits',
            {
                'ops': [
                    {'op': 'expose', 'node': sized, 'param': '$outputsize', 'input_id': 'size_in', 'default': [3, 3]}
                ],
                **G,
            },
        )
        await c('remove_graph_input', {'input_id': 'size_in', **G})
        t = text(await designer_script(c, 'shared/node_size_inheritance', graph=TEST_GRAPH, node=sized))
        check(
            'remove_graph_input',
            '$outputsize keeps its inheritance and value when unbound',
            'INHERIT=Absolute' in t and 'x: 3, y: 3' in t,
            t,
        )
        t = text(
            await c(
                'execute_designer_code',
                {
                    'code': helpers_src
                    + dedent("""
                        _GETTERS['int2'] = 'get_no_such_type'
                        try:
                            expose_param(%r, %r, '$outputsize', input_id='broken_size')
                        except (Exception, APIException) as e:
                            print('FAILED', type(e).__name__)
                    """)
                    % (TEST_GRAPH, sized)
                },
            )
        )
        after = text(await designer_script(c, 'shared/node_size_inheritance', graph=TEST_GRAPH, node=sized))
        check(
            'apply_edits',
            'expose: a failure midway leaves $outputsize as it was, inheritance included',
            'FAILED' in t and 'INHERIT=Absolute' in after and 'x: 3, y: 3' in after,
            t.strip()[-100:] + ' | ' + after.strip(),
        )
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': sized}], **G})
        await c('remove_graph_input', {'input_id': 'size_in', **G})
    # a function reading a name that is no graph input isn't reported as one, and a name Designer provides isn't
    # called broken (REVIEW.md HLP-72, HLP-79, HLP-80)
    for name, missing in (('no_such_input', True), ('$sizelog2', False), ('$tiling', False), ('#opacity', False)):
        gone = added_id(text(await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'levels'}], **G})))
        try:
            await designer_script(c, 'inputs/function_reads_missing_input', graph=TEST_GRAPH, node=gone, name=name)
            t = text(await c('describe_graph', {'node_ids': [gone], 'include_params': True, **G}))
            check(
                'describe_graph',
                'a function reading %s says what it reads' % name,
                'levelinhigh <- a function reading %r' % name in t
                and ('not an input of this graph' in t) == missing
                and 'graph input' not in t,
                t,
            )
            refusals: tuple[tuple[str, Mapping[str, Json]], ...] = (
                ('apply_edits', {'ops': [{'op': 'set', 'node': gone, 'params': {'levelinhigh': [0.5] * 4}}], **G}),
                ('sweep_param', {'node_id': gone, 'param': 'levelinhigh', 'values': [[0.4] * 4, [0.6] * 4], **G}),
                (
                    'apply_edits',
                    {'ops': [{'op': 'expose', 'node': gone, 'param': 'levelinhigh', 'input_id': 'stray'}], **G},
                ),
            )
            for tool, args in refusals:
                r_ = await c(tool, args)
                refusal = text(r_)
                check(
                    tool,
                    'a function reading %s: refused, with advice that can work' % name,
                    r_.is_error
                    and repr(name) in refusal
                    and ('not an input of this graph' in refusal) == missing
                    and ('delete it first' in refusal) == missing
                    and REPLACE in refusal
                    and "node 'graph'" not in refusal
                    and 'node_id="graph"' not in refusal
                    and 'remove its graph input' not in refusal,
                    refusal,
                )
        finally:
            await c('apply_edits', {'ops': [{'op': 'delete', 'node': gone}], **G})
    # a processor's function is the processor's program, not a binding, even as one get (REVIEW.md HLP-77)
    t = text(await designer_script(c, 'inputs/processors_read_input', graph=TEST_GRAPH, input_id='proc_in'))
    procs = re.search(r'PROCESSORS=(\d+),(\d+)', t)
    try:
        r_ = await c('remove_graph_input', {'input_id': 'proc_in', **G})
        kept = text(await c('list_graph_inputs', G))
        check(
            'remove_graph_input',
            "refuses while a processor's function is one get of it, and keeps it",
            r_.is_error
            and procs is not None
            and '%s.function' % procs.group(1) in text(r_)
            and '%s.perpixel' % procs.group(2) in text(r_)
            and 'proc_in' in kept,
            text(r_),
        )
    finally:
        if procs:
            await c('apply_edits', {'ops': [{'op': 'delete', 'node': n} for n in procs.groups()], **G})
        await c('remove_graph_input', {'input_id': 'proc_in', **G})
    # a function on the graph's own parameter reads inputs too; the API can't reach it, so the saved file is read
    # (REVIEW.md HLP-76)
    base_sbs = os.path.join(ctx.scratch, 'graph_parameter_function.sbs')
    base_graph = TEST_GRAPH + '_base_function'
    B = {'graph': base_graph}
    t = text(await designer_script(c, 'shared/graph_parameter_function', identifier=base_graph, path=base_sbs))
    try:
        check(
            'designer facts',
            "a function on a graph's own $outputsize drives it",
            'GRAPH_SIZE input 3,3 8 px, input 5,5 32 px' in t,
            t,
        )
        line = next((l for l in text(await c('list_graph_inputs', B)).splitlines() if l.startswith('size_in')), '')
        check(
            'list_graph_inputs',
            "drives: a function on the graph's own parameter counts",
            'graph.$outputsize' in line,
            line,
        )
        r_ = await c('remove_graph_input', {'input_id': 'size_in', **B})
        still = 'size_in' in text(await c('list_graph_inputs', B))
        read = "The function of graph.$outputsize is read from the package's file, as last saved: "
        check(
            'remove_graph_input',
            "refuses while a function on the graph's own parameter reads it, and keeps it, saying what replaces it",
            r_.is_error and read in text(r_) and 'set_function' not in text(r_) and still,
            text(r_),
        )
    finally:
        await designer_script(c, 'shared/unload_packages', paths=[base_sbs])
    # an enum parameter: the int input's value must fit before anything is deleted (REVIEW.md HLP-73)
    blend = added_id(text(await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'blend'}], **G})))
    try:
        await c(
            'apply_edits',
            {'ops': [{'op': 'expose', 'node': blend, 'param': 'blendingmode', 'input_id': 'mode_in'}], **G},
        )
        await c('apply_edits', {'ops': [{'op': 'set', 'node': 'graph', 'params': {'mode_in': 99}}], **G})
        r_ = await c('remove_graph_input', {'input_id': 'mode_in', **G})
        t = text(await c('describe_graph', {'node_ids': [blend], 'include_params': True, **G}))
        check(
            'remove_graph_input',
            "refuses when an enum parameter can't keep the input's value, changing nothing",
            r_.is_error and 'nothing was changed' in text(r_) and "blendingmode <- graph input 'mode_in'" in t,
            '%s | %s' % (text(r_), t),
        )
        await c('apply_edits', {'ops': [{'op': 'set', 'node': 'graph', 'params': {'mode_in': 5}}], **G})
        t = text(await c('remove_graph_input', {'input_id': 'mode_in', **G}))
        check('remove_graph_input', 'an enum parameter keeps a value that fits', 'removed graph input mode_in' in t, t)
        t = text(await c('describe_graph', {'node_ids': [blend], 'include_params': True, **G}))
        check(
            'remove_graph_input',
            'the enum parameter holds that value',
            re.search(r'blendingmode = .*\b(5|max)\b', t) is not None,
            t,
        )
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': blend}], **G})
        await c('remove_graph_input', {'input_id': 'mode_in', **G})
    r_ = await c(
        'sweep_param',
        {'node_id': 'graph', 'param': 'floor', 'values': [[0.1] * 4, [0.9] * 4], 'view_node': lv, 'tile_size': 96, **G},
    )
    means = [float(m) for m in re.findall(r'L [0-9.]+\.\.[0-9.]+ \(mean ([0-9.]+)\)', text(r_))]
    check('sweep_param', 'graph input changes output', len(means) == 2 and means[1] > means[0] + 0.3, text(r_))
    t = text(await c('remove_graph_input', {'input_id': 'Samples', **G}))
    check('remove_graph_input', 'unbinds + keeps value', 'kept value 16' in t and 'removed graph input' in t, t)
    await check_an_int_input_takes_a_range_of_whole_numbers(ctx)
    await check_expose_reads_the_input_by_the_id_designer_gives_it(ctx)
    await check_a_diff_shows_inputs_settings_and_presets(ctx)
    await check_add_input_makes_an_input_of_each_type(ctx)
    await check_a_pixel_processor_reads_an_input_added(ctx)
    await check_what_add_input_refuses_changes_nothing(ctx)
    await check_what_designer_gives_a_new_input(ctx)
    await check_the_tools_say_when_a_function_computes_a_graphs_own_parameter(ctx)
    await check_a_diff_names_a_dollar_parameter_with_its_dollar(ctx)
    await check_the_tools_name_an_input_as_the_user_sees_it(ctx)


async def check_a_diff_shows_inputs_settings_and_presets(ctx: Ctx) -> None:
    """diff_graph against the package as saved: each setting of an input changed, another input's type, the name a bool
    gives to true, a bool and two images added, and a preset changed, one added and one deleted."""
    c, name = ctx.c, 'mcp_selftest_settings'
    graph = {'graph': name}
    if refused(await c('create_graph', {'name': name, 'size_log2': 4})):
        return
    slider: dict[str, Json] = {'label': 'Amount', 'min': 0, 'max': 1, 'step': 0.125, 'group': 'Wear'}
    ops: Ops = [
        {'op': 'add_input', 'input_id': 'amount', 'type': 'float', 'default': 0.25, **slider},
        {'op': 'add_input', 'input_id': 'mode', 'type': 'int'},
        {'op': 'add_input', 'input_id': 'on', 'type': 'bool'},
    ]
    before: dict[str, Json] = {
        'settings': {
            'amount': {'description': 'How much', 'editor': 'slider', 'clamp': True, 'visible_if': 'input["on"]'},
            'on': {'editor': 'buttons', 'label_true': 'Yes', 'label_false': 'No'},
        },
        'presets': {'Old "stone"': {'amount': 0.75}, 'Gone': {'amount': 0.5}},
    }
    after: dict[str, Json] = {
        'settings': {
            'amount': {
                'label': 'Strength',
                'description': 'How much\nof it',
                'group': 'Edges',
                'editor': 'angle',
                'clamp': False,
                'visible_if': '',
                'min': -1.0,
                'max': 2.0,
                'step': 0.25,
            },
            'on': {'label_true': 'On'},
        },
        'presets': {'Old "stone"': {'amount': 0.5}, 'Gone': None, 'New': {'amount': 0.125}},
    }
    if refused(await c('apply_edits', {'ops': ops, **graph})):
        return
    if refused(await designer_script(c, 'inputs/settings_and_presets', **graph, **before)):
        return
    if refused(await c('save_package', {'graph_or_path': name, 'save_as': os.path.join(ctx.scratch, name + '.sbs')})):
        return
    t = text(await c('diff_graph', {'against': 'saved', **graph}))
    check('diff_graph', "inputs' settings and presets as saved: no differences", 'No differences.' in t, t)
    default: Ops = [
        {'op': 'set', 'node': 'graph', 'params': {'amount': 0.5}},
        {'op': 'add', 'definition': 'input_color', 'ref': 'colour'},
        {'op': 'add', 'definition': 'input_grayscale', 'ref': 'grey'},
        {'op': 'add_input', 'input_id': 'mode', 'type': 'float'},
        {'op': 'add_input', 'input_id': 'flag', 'type': 'bool'},
    ]
    if refused(await c('remove_graph_input', {'input_id': 'mode', **graph})):
        return
    if refused(await c('apply_edits', {'ops': default, **graph})):
        return
    if refused(await designer_script(c, 'inputs/settings_and_presets', **graph, **after)):
        return
    t = text(await c('diff_graph', {'against': 'saved', **graph}))
    changed = (
        'default 0.25 -> 0.5',
        "label 'Amount' -> 'Strength'",
        "description 'How much' -> 'How much\\nof it'",
        "group 'Wear' -> 'Edges'",
        'visibleIf \'input["on"]\' -> (not set)',
        'widget slider -> angle',
        'clamp True -> False',
        'min 0 -> -1',
        'max 1 -> 2',
        'step 0.125 -> 0.25',
    )
    expected = {
        *("~ graph input amount (label 'Strength', group 'Edges'): " + said for said in changed),
        "~ graph input mode (label 'Mode'): type int -> float",
        "~ graph input on (label 'On'): label1 Yes -> On",
        "+ graph input flag: type bool, default 0, label 'Flag'",
        "+ graph input input: type colour image, default 0 0 0 0, isConnectable '1'",
        "+ graph input input_1: type grey image, default 0, isConnectable '1'",
        """~ preset 'Old "stone"': amount 0.75 -> 0.5""",
        "+ preset 'New': amount 0.125",
        "- preset 'Gone': amount 0.5",
    }
    differ = {line for line in t.strip().split('\n')[1:] if not line.startswith('+ node')} ^ expected
    check('diff_graph', "each setting of an input, an input's type, and presets", not differ, '%s | %s' % (differ, t))


async def check_the_tools_name_an_input_as_the_user_sees_it(ctx: Ctx) -> None:
    """The tools name a graph's input by its label and its group beside its identifier, and a library node's parameter
    by its label where the identifier doesn't tell it: tile_generator's `Nb_X`, "Number X" to the user. Fresh Claudes
    gave the user identifiers, names not on their screen."""
    c, G = ctx.c, ctx.G
    named = '(label "Rust Amount", group "Rust")'
    t = text(
        await c(
            'apply_edits',
            {
                'ops': [
                    {
                        'op': 'add',
                        'definition': 'tile_generator',
                        'ref': 'tiles',
                        'position': [0, 900],
                        'params': {'Nb_Y': 5, 'Offset': 0.5},
                    },
                    {
                        'op': 'expose',
                        'node': 'tiles',
                        'param': 'Nb_X',
                        'input_id': 'Amount_2',
                        'label': 'Rust Amount',
                        'group': 'Rust',
                        'default': 7,
                    },
                ],
                **G,
            },
        )
    )
    tiles = refs(t)['tiles']
    try:
        t = text(await c('describe_graph', {'node_ids': [tiles], 'include_params': True, **G}))
        check(
            'describe_graph',
            "include_params: a parameter's label, and an input's label and group",
            '\n    Nb_X (label "Number X") <- graph input \'Amount_2\' %s\n' % named in t
            and '\n    Nb_Y (label "Number Y") = 5\n' in t
            and '\n    Offset = 0.5' in t,
            t,
        )
        t = text(await c('describe_graph', {'summary': True, **G}))
        line = line_starting(t, 'graph inputs')
        check(
            'describe_graph',
            "summary: the graph's inputs by group, each with its label",
            'in group "Rust": \'Amount_2\' "Rust Amount"' in line,
            line or t,
        )
        reading = {'node_id': tiles, 'parameter': 'Offset', 'expression': 'float(Amount_2) * 0.1'}
        if refused(await c('set_function', {**reading, **G})):
            return
        t = text(await c('describe_graph', {'node_id': tiles, 'parameter': 'Offset', **G}))
        check(
            'describe_graph',
            "a function: the label and the group of the graph's inputs it reads",
            "reads graph inputs 'Amount_2' %s\n" % named in t,
            t,
        )
        r_ = await c('apply_edits', {'ops': [{'op': 'set', 'node': tiles, 'params': {'Nb_X': 3}}], **G})
        check(
            'apply_edits',
            "set: the refusal of a parameter an input drives gives the input's label and group",
            r_.is_error and "driven by graph input 'Amount_2' %s; set that instead" % named in text(r_),
            text(r_),
        )
        await c('snapshot_graph', {'label': 'named', **G})
        ops: Ops = [
            {'op': 'set', 'node': 'graph', 'params': {'Amount_2': 9}},
            {'op': 'set', 'node': tiles, 'params': {'Nb_Y': 6}},
        ]
        t = text(await c('apply_edits', {'ops': ops, **G}))
        check(
            'apply_edits',
            'set: what it set, by its label too',
            'graph.Amount_2 %s: 7 -> 9\n' % named in t and '%s.Nb_Y (label "Number Y"): 5 -> 6\n' % tiles in t,
            t,
        )
        t = text(await c('diff_graph', {'against': 'named', **G}))
        check(
            'diff_graph',
            "a changed input's label and group",
            "~ graph input Amount_2 (label 'Rust Amount', group 'Rust'): default 7 -> 9" in t,
            t,
        )
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': tiles}], **G})
        await c('remove_graph_input', {'input_id': 'Amount_2', **G})


async def check_expose_reads_the_input_by_the_id_designer_gives_it(ctx: Ctx) -> None:
    """Designer changes an id holding a `.`, `total.1` to total_1, or to the next number free, total_2, when the graph
    has a total_1 (REVIEW.md HLP-412). expose then says which it gave, and the colour it drives is that input's: set
    to another value, the pixels follow. So no input's id holds a `.`, which the names of a loop's variables rely on
    (function_compiler.py, is_own_variable)."""
    c, G = ctx.c, ctx.G
    given = {'one': ('total_1', 0.2), 'two': ('total_2', 0.6)}  # each node's input, and the grey it is set to
    ops: Ops = [{'op': 'add', 'definition': 'uniform', 'ref': ref} for ref in given]
    ops += [{'op': 'expose', 'node': ref, 'param': 'outputcolor', 'input_id': 'total.1'} for ref in given]
    ops.append({'op': 'set', 'node': 'graph', 'params': {made: [grey, grey, grey, 1] for made, grey in given.values()}})
    added = await c('apply_edits', {'ops': ops, **G})
    if refused(added):
        return
    nodes = refs(text(added))
    try:
        for ref, (made, grey) in given.items():
            line = line_starting(text(added), 'exposed %s.' % nodes[ref])
            check(
                'apply_edits',
                "expose 'total.1': the result names the input Designer made, %s, and the id it changed" % made,
                "as graph input '%s'" % made in line and "changed the id asked, 'total.1'" in line,
                line,
            )
            read = text(await c('node_stats', {'node_id': nodes[ref], 'points': [[0, 0]], **G}))
            got = pixel_values(read).get((0, 0))
            check('apply_edits', 'expose: %s drives the parameter' % made, near(got, [grey] * 3 + [1]), str(got))
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': n} for n in nodes.values()], **G})
        for made, _ in given.values():
            await c('remove_graph_input', {'input_id': made, **G})


async def check_an_int_input_takes_a_range_of_whole_numbers(ctx: Ctx) -> None:
    """An int parameter exposed with min, max and step gets that range, and so does an int2 one, a uniform's
    $outputsize. In item 31's trial each of the three was refused with SDApiError.InvalidValue: they were set as floats,
    which an int input's annotations refuse. A number that isn't whole is refused, naming it, with no input made."""
    c, G, slope = ctx.c, ctx.G, ctx.slope
    sized = added_id(text(await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'uniform'}], **G})))
    ranged: dict[str, Json] = {
        'op': 'expose',
        'node': slope,
        'param': 'Samples',
        'input_id': 'samples_range',
        'min': 1,
        'max': 32,
    }
    try:
        r_ = await c('apply_edits', {'ops': [{**ranged, 'step': 0.5}], **G})
        listed = text(await c('list_graph_inputs', G))
        check(
            'apply_edits',
            "expose: refuses a step that isn't whole for an int input, making no input",
            r_.is_error and 'step 0.5' in text(r_) and 'samples_range' not in listed,
            '%s | %s' % (text(r_), listed),
        )
        t = text(await c('apply_edits', {'ops': [{**ranged, 'step': 1}], **G}))
        line = line_starting(text(await c('list_graph_inputs', G)), 'samples_range')
        check(
            'apply_edits',
            'expose: an int parameter with min, max and step',
            "graph input 'samples_range'" in t and 'min=1 max=32 step=1' in line,
            '%s | %s' % (t, line),
        )
        size_range: dict[str, Json] = {
            'op': 'expose',
            'node': sized,
            'param': '$outputsize',
            'input_id': 'size_range',
            'min': 0,
            'max': 13,
            'step': 1,
        }
        t = text(await c('apply_edits', {'ops': [size_range], **G}))
        line = line_starting(text(await c('list_graph_inputs', G)), 'size_range')
        check(
            'apply_edits',
            'expose: an int2 parameter with min, max and step',
            "graph input 'size_range'" in t and 'size_range (int2)' in line and 'min=0 max=13 step=1' in line,
            '%s | %s' % (t, line),
        )
    finally:
        await c('remove_graph_input', {'input_id': 'samples_range', **G})
        await c('remove_graph_input', {'input_id': 'size_range', **G})
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': sized}], **G})
