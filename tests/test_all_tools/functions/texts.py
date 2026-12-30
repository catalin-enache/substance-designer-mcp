"""Function graphs that take strings and give one, made by set_function: called on text nodes' `text`, and by functions
that need a number. What a loop loses on a `text`: loop_parameters.py. What a `sequence` node loses there: by_script.py."""

import os
from itertools import combinations
from textwrap import dedent

from test_all_tools.common import (
    Ctx,
    Ops,
    ToolArgs,
    call_failed,
    check,
    line_starting,
    refs,
    refused,
    shown_by_output,
    text,
)
from test_all_tools.functions.loop_parameters import CARRIED, FONT, NO_VALUE, PICK, PICKS
from test_all_tools.functions.results import expression_shown

HELD = {'one': 'A', 'two': 'BBB', 'nothing': ''}  # the text nodes that show a string held, `one` and `two` graph inputs
CALLS = {'chosen': 'pick(one, two, int(2))', 'relayed': 'relay(one, two, int(1))', 'echoed': 'echo(one)'}
CALLED_AGAIN = "echo's inputs or output changed, and %s/%s.text calls it: give each its function again"

# the texts that `one` and `two` hold, named in the first lines of an expression, and one of them picked by a number
NAMED = dedent("""\
    a: const = 'A'
    b: const = 'BBB'
    a if %s > 1 else b""")
NAMED_FIRST = "`'A'` is not part of the grammar: name it in a first line, `a: const = 'A'`, and read that name"

MAY_NOT_RENDER = 'its caller may then compute a wrong value, and the saved file may not render'


async def check_a_text_goes_through_function_graphs(ctx: Ctx) -> None:
    """set_function makes function graphs that take strings and give one, and a text node whose `text` calls one draws
    what it gives: `echo` its input, `pick` one of its two by a number, and `relay` the one that `pick` gives it.
    describe_graph lists their inputs and shows their text, and `changes` changes pick's: the text node draws the other
    string. An input is made a float, then a string again. Each time the call loses it, the text node draws nothing and
    the result names it, until the node is given its function again. A function graph whose loop carries a string is
    built, and refused on a text's `text`. Texts in quotes inside an expression are refused, and the refusal names the
    way: named in first lines, they are drawn, picked in a node's own function or in a function graph (REVIEW.md
    SRV-538)."""
    c, name = ctx.c, 'mcp_selftest_text_calls'
    G = {'graph': name}
    if refused(await c('create_graph', {'name': name, 'size_log2': 5})):
        return
    texts = {**HELD, **dict.fromkeys(CALLS, 'ZZ')}
    ops: Ops = [
        {'op': 'add', 'definition': 'text', 'ref': ref, 'params': {'text': held, 'fontsize': 0.3}}
        for ref, held in texts.items()
    ]
    ops += [{'op': 'expose', 'node': ref, 'param': 'text', 'input_id': ref} for ref in ('one', 'two')]
    added = await c('apply_edits', {'ops': ops, **G})
    if refused(added):
        return
    nodes = refs(text(added))
    if refused(await c('execute_designer_code', {'code': ctx.helper_source + FONT % (name, list(nodes.values()))})):
        return

    async def compared(ref: str, held: str) -> tuple[bool, str]:
        """Whether the text nodes `ref` and `held` draw the same, and what node_stats said."""
        t = text(await c('node_stats', {'node_id': nodes[ref], 'against': nodes[held], **G}))
        return 'max 0 at' in t.splitlines()[-1], t

    async def draws(ref: str, held: str, when: str) -> None:
        same, t = await compared(ref, held)
        check('designer facts', "a text's `text`, %s: %s draws %s" % (when, ref, held), same, t)

    for one, other in combinations(HELD, 2):
        same, t = await compared(one, other)
        check('designer facts', 'the texts held, %s and %s, draw apart' % (one, other), not same, t)
    made: ToolArgs = {'function': 'pick', 'inputs': PICK.inputs, 'expression': PICKS, **G}
    t = text(await c('set_function', made))
    ok = t.startswith('pick(a string, b string, k int), a new function graph') and 'its output a string' in t
    check('set_function', 'a function graph takes two strings and gives one', ok, t)
    for function, inputs, expression in (
        ('relay', PICK.inputs, 'pick(a, b, k)'),
        ('echo', {'s': 'string'}, 's'),
        ('looped', {'a': 'string', 'b': 'string'}, CARRIED % ('b', 'a')),
    ):
        made = {'function': function, 'inputs': inputs, 'expression': expression, **G}
        if refused(await c('set_function', made)):
            return
    for ref, call in CALLS.items():
        if refused(await c('set_function', {'expression': call, 'node_id': nodes[ref], 'parameter': 'text', **G})):
            return
    for ref, held in (('chosen', 'one'), ('relayed', 'two'), ('echoed', 'one')):
        await draws(ref, held, 'called')
    on_text: ToolArgs = {'expression': 'looped(one, two)', 'node_id': nodes['echoed'], 'parameter': 'text', **G}
    r = await c('set_function', on_text)
    check('set_function', "a string that a loop carries is refused on a text's", call_failed(r) and NO_VALUE in text(r))

    t = text(await c('describe_graph', {'function': 'pick', **G}))
    ok = 'inputs: a string, b string, k int\n' in t and expression_shown(t) == PICKS
    check('describe_graph', "a function graph's strings are listed, and its text", ok, t)
    changes = [{'old': 'k > 1', 'new': 'k < 2'}]
    t = text(await c('set_function', {'function': 'pick', 'changes': changes, **G}))
    check('set_function', 'a function graph of strings is changed by `changes`', '\n+a if k < 2 else b' in t, t)
    await draws('chosen', 'two', 'pick changed')

    for kind in ('float', 'string'):
        t = text(await c('set_function', {'function': 'echo', 'inputs': {'s': kind}, 'expression': 's', **G}))
        ok = t.startswith('echo(s %s): ' % kind) and CALLED_AGAIN % (name, nodes['echoed']) in t
        check('set_function', "a function graph's input made a %s names what calls it" % kind, ok, t)
        await draws('echoed', 'nothing', 'its input made a %s' % kind)
    again: ToolArgs = {'expression': CALLS['echoed'], 'node_id': nodes['echoed'], 'parameter': 'text', **G}
    if not refused(await c('set_function', again)):
        await draws('echoed', 'one', 'given its function again')

    r = await c('set_function', {**again, 'expression': "'A' if int(1) > 1 else 'BBB'"})
    ok = call_failed(r) and NAMED_FIRST in text(r)
    check('set_function', 'a text in quotes is refused with the first line to write', ok, text(r))
    made = {'function': 'words', 'inputs': {'k': 'int'}, 'expression': NAMED % 'k', **G}
    if refused(await c('set_function', made)):
        return
    for ref, expression, held in (('echoed', NAMED % 'int(1)', 'two'), ('chosen', 'words(int(2))', 'one')):
        if not refused(await c('set_function', {**again, 'node_id': nodes[ref], 'expression': expression})):
            await draws(ref, held, 'texts named in first lines')


async def check_a_function_graph_made_to_give_a_string_is_no_number(ctx: Ctx) -> None:
    """A function graph that gives 0.5, called on a blend's `opacitymult`, white over black, and by a Value Processor,
    is changed to give a string. The result names both and says that the saved file may not render. The blend then
    draws white, as with an opacity of 1, and sbscooker refuses the file. The Value Processor's output is a string whose
    value is 0: node_stats says so, and preview_node refuses it as one value (REVIEW.md SRV-537, HLP-487)."""
    c, name = ctx.c, 'mcp_selftest_no_number'
    G = {'graph': name}
    path = os.path.join(ctx.scratch, name + '.sbs')
    if refused(await c('create_graph', {'name': name, 'size_log2': 4, 'save_path': path})):
        return
    ops: Ops = [
        {'op': 'add', 'definition': 'uniform', 'ref': 'white', 'params': {'outputcolor': [1, 1, 1, 1]}},
        {'op': 'add', 'definition': 'uniform', 'ref': 'black', 'params': {'outputcolor': [0, 0, 0, 1]}},
        {'op': 'add', 'definition': 'blend', 'ref': 'blend'},
        {'op': 'connect', 'from': 'white', 'to': 'blend', 'input': 'source'},
        {'op': 'connect', 'from': 'black', 'to': 'blend', 'input': 'destination'},
        *shown_by_output('blend'),
        {'op': 'add', 'definition': 'valueprocessor', 'ref': 'value'},
    ]
    added = await c('apply_edits', {'ops': ops, **G})
    if refused(added) or refused(await c('set_function', {'function': 'half', 'expression': '0.5', **G})):
        return
    nodes = refs(text(added))
    blend, value = nodes['blend'], nodes['value']
    for on in ({'node_id': blend, 'parameter': 'opacitymult'}, {'node_id': value}):
        if refused(await c('set_function', {'expression': 'half()', **on, **G})):
            return

    async def drawn() -> str:
        """The blend's red, as node_stats gives it."""
        return line_starting(text(await c('node_stats', {'node_id': blend, **G})), 'R:')

    half = await drawn()
    r = await c('set_function', {'function': 'half', 'inputs': {'s': 'string'}, 'expression': 's', **G})
    t = text(r)
    ok = all('%s/%s.' % (name, node) in t for node in (blend, value)) and MAY_NOT_RENDER in t
    check('set_function', 'an output of another type may keep the saved file from rendering, it says', ok, t)
    white = await drawn()
    ok = 'mean 0.50' in half and 'min 1.0  max 1.0' in white
    check('designer facts', "a string on a blend's opacitymult draws as 1", ok, '%s; then %s' % (half, white))
    if refused(await c('save_package', {'graph_or_path': name})):
        return
    r = await c('render_sbs', {'sbs_path': path, 'output_dir': os.path.join(ctx.scratch, name)})
    ok = call_failed(r) and 'Root node type mismatch' in text(r) and 'opacitymult' in text(r)
    check('designer facts', "sbscooker refuses a string on a blend's opacitymult", ok, text(r))
    output = '%s valueprocessor.unique_filter_output' % value
    t = text(await c('node_stats', {'node_id': value, **G}))
    ok = t == '%s: one value, a string, for which Designer holds 0\nvalue: 0.0' % output
    check('node_stats', "a Value Processor's string is said to be held as 0", ok, t)
    r = await c('preview_node', {'node_id': value, **G})
    ok = call_failed(r) and output + ' gives one value (string), not an image' in text(r)
    check('preview_node', "a Value Processor's string is refused as one value", ok, text(r))
