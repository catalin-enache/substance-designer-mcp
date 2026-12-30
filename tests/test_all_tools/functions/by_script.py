"""What a script builds where set_function and describe_graph can't, which is what their refusals say of one: "a script
can ... (search_api finds the calls)". designer_scripts/by_script.py builds it."""

import os
from textwrap import dedent

from project_constants import Json
from test_all_tools.common import (
    BY_A_SCRIPT,
    Ctx,
    Ops,
    call_failed,
    check,
    designer_script,
    near,
    pixel_values,
    refs,
    refused,
    text,
)
from test_all_tools.functions.cases import GREY
from test_all_tools.functions.loop_parameters import FONT

NO_FORM = "set_function's grammar has no form for this node" + BY_A_SCRIPT % 'build one'
LOOP = BY_A_SCRIPT % 'build a loop that ends on a test'
# each Pixel Processor the script gives a function, what that computes, and why describe_graph writes no text of it: ''
# for a reason that names no script
BUILT = {
    'loop': (0.3, 'write a new loop with `for`' + LOOP),
    'passthrough': (0.4, NO_FORM),
    'variable': (0.6, NO_FORM),
    'untested': (0.9, ''),
    'elsewhere': (0.4, "functions_hash.sbs and 3d_functions.sbs in Designer's library" + BY_A_SCRIPT % 'call it'),
    'named': (0.35, "which an expression can't write as a name" + BY_A_SCRIPT % 'call it'),
}
TEXTS: dict[str, Json] = {'plain': 'AB', 'none': '', 'text': 'Z', 'lost': 'Z'}  # the text nodes, with their texts


async def check_a_script_builds_what_set_function_refuses(ctx: Ctx) -> None:
    """Designer computes what the script builds, and describe_graph says why it writes no text of it: a loop that ends
    on a test, the nodes that the grammar has no form for, a call of a function graph of another .sbs file, and names
    that an expression can't write. A text node whose `text` calls a function graph draws the string that the call
    gives, but nothing when it comes out of a `sequence` node (GUIDE.md, Loops and lists)."""
    c, name = ctx.c, 'mcp_selftest_by_script'
    G = {'graph': name}
    if refused(await c('create_graph', {'name': name, 'size_log2': 6})):
        return
    ops: Ops = [{'op': 'add', 'definition': 'pixelprocessor', 'ref': ref, 'params': GREY} for ref in BUILT]
    ops += [
        {'op': 'add', 'definition': 'text', 'ref': ref, 'params': {'text': words, 'fontsize': 0.5}}
        for ref, words in TEXTS.items()
    ]
    ops.append({'op': 'add_input', 'input_id': 'k', 'type': 'int', 'default': 3})
    added = await c('apply_edits', {'ops': ops, **G})
    if refused(added):
        return
    nodes = refs(text(added))
    font = FONT % (name, [nodes[ref] for ref in TEXTS])
    if refused(await c('execute_designer_code', {'code': ctx.helper_source + font})):
        return
    path = os.path.join(ctx.scratch, 'by_script.sbs')
    given = {ref: nodes[ref] for ref in (*BUILT, 'text', 'lost')}
    if refused(await designer_script(c, 'functions/by_script', graph=name, path=path, **given)):
        return
    for ref, (value, why) in BUILT.items():
        t = text(await c('node_stats', {'node_id': nodes[ref], 'points': [[0, 0]], **G}))
        check('designer facts', 'a function by a script: %s' % ref, near(pixel_values(t).get((0, 0)), [value]), t)
        t = text(await c('describe_graph', {'node_id': nodes[ref], **G}))
        check('describe_graph', 'why no text is written of it: %s' % ref, "can't write node" in t and why in t, t)
    t = text(await c('describe_graph', {'function': 'tested', **G}))
    check('describe_graph', 'why no text is written of an isdefined node', '(isdefined): ' + NO_FORM in t, t)

    for ref, held in (('text', 'plain'), ('lost', 'none')):
        t = text(await c('node_stats', {'node_id': nodes[ref], 'against': nodes[held], **G}))
        same = 'max 0 at' in t.splitlines()[-1]
        check('designer facts', 'a text through a function graph: %s draws %s' % (ref, held), same, t)
    t = text(await c('node_stats', {'node_id': nodes['plain'], 'against': nodes['none'], **G}))
    check('designer facts', 'the text held draws', 'max 0 at' not in t.splitlines()[-1], t)
    computed = dedent("""
        x = 0.0
        for i in range(k):
            x = x + 0.1
        x""")
    r = await c('set_function', {'expression': computed, 'node_id': nodes['loop'], **G})
    check('set_function', 'a loop of a computed number names a script', call_failed(r) and LOOP in text(r), text(r))
