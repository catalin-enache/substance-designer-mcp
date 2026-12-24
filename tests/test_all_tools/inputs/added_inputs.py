"""apply_edits' add_input, a graph input that drives nothing until a function reads it (ROADMAP item 156). Each check
builds a graph of its own:
- check_add_input_makes_an_input_of_each_type, with every setting and with none, and one Undo takes the call back;
- check_a_pixel_processor_reads_an_input_added, by its id, and a .sbsar holds an input once a node feeding an output
  reads it;
- check_what_add_input_refuses_changes_nothing, nor does a call failing after an add_input;
- check_what_designer_gives_a_new_input: no value, whatever its type, and no range on a bool or a string."""

import os
from textwrap import dedent

from project_constants import Json
from test_all_tools.common import (
    ROLLED_BACK,
    Ctx,
    Ops,
    check,
    line_starting,
    near,
    pixel_values,
    refs,
    refused,
    text,
)

UNREAD = '; a .sbsar leaves it out until a node feeding an output reads it'  # how an add_input's line ends
# each type, a default, how it reads back, how an input made with none does, and its range: an int's in whole numbers,
# none on a bool or a string
FLOATS = {'min': -1.0, 'max': 1.0, 'step': 0.25}
INTS: dict[str, float] = {'min': -8, 'max': 8, 'step': 2}
EACH_TYPE: dict[str, tuple[Json, str, str, dict[str, float]]] = {
    'float': (0.25, '0.25', '0.0', FLOATS),
    'float2': ([0.25, 0.5], '(0.25, 0.5)', '(0.0, 0.0)', FLOATS),
    'float3': ([0.25, 0.5, 0.75], '(0.25, 0.5, 0.75)', '(0.0, 0.0, 0.0)', FLOATS),
    'float4': ([0.25, 0.5, 0.75, 0], '(0.25, 0.5, 0.75, 0.0)', '(0.0, 0.0, 0.0, 0.0)', FLOATS),
    'ColorRGBA': ([0.25, 0.5, 0.75], '(0.25, 0.5, 0.75, 1.0)', '(0.0, 0.0, 0.0, 0.0)', FLOATS),
    'int': (3, '3', '0', INTS),
    'int2': ([3, 4], '(3, 4)', '(0, 0)', INTS),
    'int3': ([3, 4, 5], '(3, 4, 5)', '(0, 0, 0)', INTS),
    'int4': ([3, 4, 5, 6], '(3, 4, 5, 6)', '(0, 0, 0, 0)', INTS),
    'bool': (True, 'True', 'False', {}),
    'string': ('oak', "'oak'", "''", {}),
}


async def check_add_input_makes_an_input_of_each_type(ctx: Ctx) -> None:
    """One call makes two inputs of each type: one with its default, label, group and range, and one with none of them,
    which starts at zero. list_graph_inputs shows each as given, driving nothing, a ColorRGBA as a float4, and each op's
    line gives its id, type and value. One Undo takes back the whole call."""
    c, graph = ctx.c, {'graph': 'mcp_selftest_added'}
    if refused(await c('create_graph', {'name': graph['graph'], 'size_log2': 4})):
        return
    ops: Ops = []
    lines, listed = [], []
    for type_id, (default, value, zero, ranged) in EACH_TYPE.items():
        full, bare = 'full_' + type_id, 'bare_' + type_id
        ops.append(
            {
                'op': 'add_input',
                'input_id': full,
                'type': type_id,
                'default': default,
                'label': 'A ' + type_id,
                'group': 'Added',
                'min': ranged.get('min'),  # null is as if left out
                'max': ranged.get('max'),
                'step': ranged.get('step'),
            }
        )
        ops.append({'op': 'add_input', 'input_id': bare, 'type': type_id})
        for input_id, held in ((full, value), (bare, zero)):
            lines.append('added graph input %r (%s, default %s)' % (input_id, type_id, held) + UNREAD)
        reads = 'float4' if type_id == 'ColorRGBA' else type_id
        slider = ''.join(' %s=%r' % setting for setting in ranged.items())
        listed.append("%s (%s) = %s  label='A %s'%s group='Added'  drives: -" % (full, reads, value, type_id, slider))
        label = bare.replace('_', ' ').capitalize()
        listed.append('%s (%s) = %s  label=%r  drives: -' % (bare, reads, zero, label))
    made = await c('apply_edits', {'ops': ops, **graph})
    if refused(made):
        return
    said = [line for line in text(made).splitlines() if line.startswith('added graph input')]
    check('apply_edits', "add_input: each input's id, type and value", said == lines, str({*said} ^ {*lines}))
    shown = text(await c('list_graph_inputs', graph)).strip().splitlines()[1:]
    check('list_graph_inputs', 'inputs of each type added, driving nothing', shown == listed, str({*shown} ^ {*listed}))
    if refused(await c('undo_edits', {'count': 1})):
        return
    left = text(await c('list_graph_inputs', graph))
    check('undo_edits', 'one Undo takes back every add_input of a call', 'no graph inputs' in left, left)


async def check_a_pixel_processor_reads_an_input_added(ctx: Ctx) -> None:
    """A Pixel Processor's function reads one of three inputs added, by the id Designer kept, `a b` made a_b: the pixels
    are its default, then the value it is set to. The saved graph's .sbsar holds that input. It leaves out one that
    nothing reads, and one that only a node feeding no output reads, added or exposed. remove_graph_input removes one
    that nothing reads."""
    c, name = ctx.c, 'mcp_selftest_input_read'
    graph = {'graph': name}
    if refused(await c('create_graph', {'name': name, 'size_log2': 4})):
        return
    ops: Ops = [
        {'op': 'add_input', 'input_id': 'a b', 'type': 'float', 'default': 0.25},
        {'op': 'add_input', 'input_id': 'other', 'type': 'float', 'default': 1},
        {'op': 'add_input', 'input_id': 'gone', 'type': 'float'},
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': 'pp'},
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': 'stray'},
        {'op': 'add', 'definition': 'uniform', 'ref': 'apart'},
        {'op': 'expose', 'node': 'apart', 'param': 'outputcolor', 'input_id': 'exposed'},
        {'op': 'add', 'definition': 'output', 'ref': 'out', 'identifier': 'shade'},
        {'op': 'connect', 'from': 'pp', 'to': 'out', 'input': 'inputNodeOutput'},
    ]
    added = await c('apply_edits', {'ops': ops, **graph})
    if refused(added):
        return
    line = line_starting(text(added), "added graph input 'a_b'")
    named = "added graph input 'a_b' (float, default 0.25); Designer changed the id asked, 'a b'" + UNREAD
    check('apply_edits', 'add_input names the input Designer made, and the id it changed', line == named, line)
    nodes = refs(text(added))
    pp = nodes['pp']
    if refused(await c('set_function', {'expression': 'a_b', 'node_id': pp, **graph})):
        return
    values: Ops = [{'op': 'set', 'node': 'graph', 'params': {'a_b': 0.75}}]
    for grey, change in ((0.25, None), (0.75, values)):
        if change and refused(await c('apply_edits', {'ops': change, **graph})):
            return
        got = pixel_values(text(await c('node_stats', {'node_id': pp, 'points': [[3, 5]], **graph}))).get((3, 5))
        what = "a Pixel Processor's function reads an input added: %s" % grey
        check('set_function', what, near(got, [grey] * 3 + [1]), str(got))
    listed = text(await c('list_graph_inputs', graph))
    drives = [line_starting(listed, i + ' (').rpartition('drives: ')[2] for i in ('a_b', 'other', 'gone')]
    what = 'drives: the function reading an input added, and none for the others'
    check('list_graph_inputs', what, drives == [pp + '.perpixel', '-', '-'], listed)
    sbs = os.path.join(ctx.scratch, name + '.sbs')
    for what, node, expression, held in (
        ('not one nothing reads, nor one only a node feeding none reads', nodes['stray'], 'other', ['a_b']),
        ('each that one reads', pp, 'a_b * other', ['a_b', 'other']),
    ):
        if refused(await c('set_function', {'expression': expression, 'node_id': node, **graph})):
            return
        if refused(await c('save_package', {'graph_or_path': name, 'save_as': sbs})):
            return
        info = text(await c('sbsar_info', {'sbs_path': sbs}))
        inputs = [i for i in ('a_b', 'other', 'gone', 'exposed') if 'INPUT %s ' % i in info]
        check(
            'designer facts', 'a .sbsar holds the inputs a node feeding an output reads: ' + what, inputs == held, info
        )
    t = text(await c('remove_graph_input', {'input_id': 'gone', **graph}))
    listed = text(await c('list_graph_inputs', graph))
    gone = 'removed graph input gone' in t and 'gone (' not in listed
    check('remove_graph_input', 'removes an input that nothing reads', gone, '%s | %s' % (t, listed))


async def check_what_add_input_refuses_changes_nothing(ctx: Ctx) -> None:
    """Each refusal of add_input says what is wrong and makes no input, before anything is changed: an id the graph's
    inputs have, a type no input takes, a default of another type, and a min, max or step on a bool or a string. expose
    refuses the last alike. A step an int input can't take, and an op after an add_input that fails, show once the input
    is made: the rollback leaves the inputs as they were."""
    c, graph = ctx.c, {'graph': 'mcp_selftest_not_added'}
    if refused(await c('create_graph', {'name': graph['graph'], 'size_log2': 4})):
        return
    ops: Ops = [
        {'op': 'add_input', 'input_id': 'taken', 'type': 'float', 'default': 0.25},
        {'op': 'add', 'definition': 'curve', 'ref': 'curve'},
    ]
    added = await c('apply_edits', {'ops': ops, **graph})
    if refused(added):
        return
    curve = refs(text(added))['curve']
    no_range = 'input takes no min, max or step'
    k: dict[str, Json] = {'op': 'add_input', 'input_id': 'k'}
    refusals: list[tuple[str, Ops, str, bool]] = [
        (
            'an id taken',
            [{'op': 'add_input', 'input_id': 'taken', 'type': 'int'}],
            "graph already has an input 'taken'; pick another input_id",
            False,
        ),
        ('a type no input takes', [{**k, 'type': 'colour'}], "no graph input is of type 'colour'", False),
        ('three numbers for a float4', [{**k, 'type': 'float4', 'default': [1, 2, 3]}], 'k expects 4 values', False),
        ('a min on a bool', [{**k, 'type': 'bool', 'min': 0}], 'a bool ' + no_range, False),
        ('a max on a string', [{**k, 'type': 'string', 'max': 1}], 'a string ' + no_range, False),
        ('a step on a bool', [{**k, 'type': 'bool', 'step': 1}], 'a bool ' + no_range, False),
        (
            'expose: a max on a bool',
            [{'op': 'expose', 'node': curve, 'param': 'addressingrepeat', 'input_id': 'k', 'max': 1}],
            'a bool ' + no_range,
            False,
        ),
        ("a step that isn't whole on an int", [{**k, 'type': 'int', 'step': 0.5}], 'takes whole numbers', True),
        (
            'an op failing after it',
            [{**k, 'type': 'float'}, {'op': 'connect', 'from': curve, 'to': curve, 'input': 'nope'}],
            'op 1 (connect) failed',
            True,
        ),
    ]
    before = text(await c('list_graph_inputs', graph))
    for what, refused_ops, why, undone in refusals:
        r = await c('apply_edits', {'ops': refused_ops, **graph})
        t, after = text(r), text(await c('list_graph_inputs', graph))
        ok = r.is_error and why in t and (ROLLED_BACK in t) == undone and after == before
        ending = 'rolled back, no input left' if undone else 'refused before any change'
        check('apply_edits', 'add_input, %s: %s' % (what, ending), ok, '%s | %s' % (t, after))


FRESH_INPUTS = dedent("""
    g = find_graph(%r)
    values = []
    for type_id in _GETTERS:
        made = g.newProperty('new_' + type_id, _new_type(type_id), SDPropertyCategory.Input)
        values.append(g.getPropertyValue(made))
        if type_id in ('bool', 'string'):
            for key in ('min', 'max', 'step'):
                try:
                    _set_annotation(g, made, key, 1)
                except APIException as e:
                    print(type_id, key, e)
                else:
                    print(type_id, key, 'taken')
    print(len(values), 'inputs, no value:', values == [None] * len(values))""")


async def check_what_designer_gives_a_new_input(ctx: Ctx) -> None:
    """What add_input adds to newProperty (designer_helpers/graph_inputs.py): an input Designer just made holds no
    value, whatever its type, and it refuses a min, a max and a step on a bool and on a string."""
    c, graph = ctx.c, {'graph': 'mcp_selftest_new_inputs'}
    if refused(await c('create_graph', {'name': graph['graph'], 'size_log2': 4})):
        return
    said = text(await c('execute_designer_code', {'code': ctx.helper_source + FRESH_INPUTS % graph['graph']}))
    lines = ['%s %s SDApiError.InvalidValue' % (t, key) for t in ('bool', 'string') for key in ('min', 'max', 'step')]
    lines.append('%d inputs, no value: True' % len(EACH_TYPE))
    check(
        'designer facts',
        'a new graph input: no value, no range on a bool or string',
        said.split('\n')[: len(lines)] == lines,
        said,
    )
