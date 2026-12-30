"""apply_edits' copy op (ROADMAP item 161): that a copy holds what its node holds, before and after a save and a reload,
for every atomic node, an FX-Map's graph included, and each kind of instance; its links; what its line says; copies in
one batch, and one that fails; the nodes no copy is made of; and the Designer facts the op relies on
(mcp_server/designer_helpers/node_copies.py), measured in node_copies/designer_scripts/copy_facts.py.

The nodes copied are made by sources.py, and compared.py compares each with its copy, both in that folder. What the
checks read of a node and of its copy: readings.py; the FX-Map they copy: fx_map.py. The op's constants, and the nodes
reading what they replace: constants.py."""

import json
import os
import re
from textwrap import dedent
from typing import cast

from project_constants import Json
from test_all_tools.common import (
    TEST_GRAPH,
    Ctx,
    Ops,
    ToolArgs,
    call_failed,
    check,
    designer_script,
    expect,
    object_lines,
    opened_again,
    positions,
    refs,
    refused,
    text,
)
from test_all_tools.node_copies.constants import (
    CONSTANTS,
    DECLARED,
    EXPOSED,
    INPUTS,
    OPACITY,
    READS,
    SOURCE,
    declared,
    differences,
    functions_of,
    inputs_added,
    nodes_reading_inputs,
    refusal,
)
from test_all_tools.node_copies.fx_map import (
    FX_MAP,
    GREY,
    HALF,
    PARAMETERS,
    K,
    held,
)
from test_all_tools.node_copies.readings import (
    compared,
    described_function,
    links_into,
    nameless,
    not_the_same,
    same_image,
)
from test_all_tools.node_lists import node_list, nodes_of

# the types of the parameters that sources.py changes, and the arrays, which it leaves to BY_TOOL
KINDS = {
    'ColorRGBA',
    'an array',
    'an enum',
    'bool',
    'float',
    'float2',
    'float3',
    'float4',
    'int',
    'int2',
    'string',
}
# an FX-Map's input images, in the order it lists them, the third to be unlinked
FX_IMAGES = ('background', 'inputpattern', 'inputpattern:1', 'inputpattern:2')
# the nodes the tools give what sources.py leaves alone: a library graph with enums and colours; an array of keys
BY_TOOL: Ops = [
    {'op': 'add', 'definition': 'tile_generator', 'ref': 'library'},
    {
        'op': 'add',
        'definition': 'gradient',
        'ref': 'gradient',
        'params': {'gradientrgba': [[0, [1, 0, 0]], [0.5, [0, 1, 0, 0.5], 0.25], [1, [0, 0, 1]]]},
    },
    {
        'op': 'add',
        'definition': 'curve',
        'ref': 'curve',
        'params': {'curveluminance': [[0, 0.1], [[0.5, 0.7], [0.4, 0.6], [0.6, 0.8]], [1, 0.9]]},
    },
]


async def run(ctx: Ctx) -> None:
    # these first, while the graph holds few nodes: check_constants_refused reads the whole graph 14 times
    await check_a_copy_with_constants(ctx)
    await check_constants_refused(ctx)
    await check_a_size_given_as_a_constant(ctx)
    await check_constants_in_functions_made_by_hand(ctx)
    await check_a_copy_holds_what_its_node_holds(ctx)
    await check_a_copys_calls_outlive_its_node(ctx)
    await check_a_copys_function_reads_and_computes_as_its_nodes(ctx)
    await check_a_copied_fx_map_holds_reads_and_changes_as_its_node(ctx)
    await check_the_links_of_a_copy(ctx)
    await check_what_a_copys_line_says(ctx)
    await check_copies_in_one_batch(ctx)
    await check_what_is_not_copied(ctx)
    await check_what_a_copy_relies_on(ctx)


async def check_a_copy_holds_what_its_node_holds(ctx: Ctx) -> None:
    """Every node sources.py makes, copied in one call: the copies compared at once, then once the package is saved,
    closed and opened again."""
    from PIL import Image

    c, G = ctx.c, ctx.G
    sbs = os.path.join(ctx.scratch, 'node_copies.sbs')
    Image.new('RGB', (32, 16), (200, 100, 50)).save(os.path.join(ctx.scratch, 'mcp_picture.png'))
    if refused(await c('save_package', {'graph_or_path': TEST_GRAPH, 'save_as': sbs})):
        return
    if refused(added := await c('apply_edits', {'ops': BY_TOOL, **G})):
        return
    made = await designer_script(
        c, 'node_copies/sources', graph=TEST_GRAPH, folder=ctx.scratch, nodes=refs(text(added))
    )
    if call_failed(made):
        return
    found: dict[str, str] = dict(re.findall(r'^(NODES|KINDS|LISTED|FEEDERS)=(.*)$', text(made), re.M))
    nodes: dict[str, str] = json.loads(found['NODES'])
    check(
        'designer facts',
        'the nodes to copy had a parameter of each type changed, and over 30 image inputs fed',
        set(found['KINDS'].split(', ')) == KINDS and int(found['FEEDERS']) > 30,
        '%s; %s fed' % (found['KINDS'], found['FEEDERS']),
    )
    check(
        'designer facts',
        'a function lists its nodes as they were made, here each before those feeding it',
        found['LISTED'] == 'vector4, mulscalar, add, instance, const_float2, const_float2',
        found['LISTED'],
    )
    r = await c('apply_edits', {'ops': [{'op': 'copy', 'node': i, 'ref': name} for name, i in nodes.items()], **G})
    copies = refs(text(r))
    check(
        'apply_edits',
        'copy: every atomic node but the refused ones, and an instance of a graph of the package, of a .sbsar and of '
        'the library, is copied',
        set(copies) == set(nodes) and len(nodes) > 25,
        '%d nodes, %d copies: %s' % (len(nodes), len(copies), text(r)[-200:]),
    )
    pairs = {name: (i, copies[name]) for name, i in nodes.items() if name in copies}
    for when in ('', ', saved and opened again'):
        if when:
            if refused(await c('save_package', {'graph_or_path': TEST_GRAPH})):
                return
            again = await opened_again(c, sbs)
            check('apply_edits', 'copy: the package of the copies opens again', not again, again)
        lines = await compared(ctx, pairs)
        wrong = not_the_same(lines, pairs)
        check('apply_edits', 'copy: each copy holds what its node holds' + when, bool(pairs) and not wrong, wrong)
        by_hand = lines.get('by_hand', '')
        check(
            'apply_edits',
            'copy: functions made by hand, one listed from its output back, one with no output node, one with no node, '
            'one on an inherited $outputsize' + when,
            by_hand.startswith('same, ') and '4 functions, 10 function nodes' in by_hand,
            by_hand,
        )


CALLS = {
    'a call on a parameter that held a value': ('blend', 'opacitymult', 'half()', {'opacitymult': 0.2}),
    'a call on a $ parameter': ('levels', '$outputsize', 'int2(float2(half() * 8, 4))', None),
    'a call in a processor': ('pixelprocessor', 'perpixel', 'float4($pos, half(), 1)', None),
    'a call in an FX-Map': ('fxmaps', 'patternsuppl', 'half()', None),
}


async def check_a_copys_calls_outlive_its_node(ctx: Ctx) -> None:
    """The file says which function graph a copy's function calls, the node it copies deleted before the save (REVIEW.md
    HLP-416). Each case in a package of its own, as one call saved right brings the others right."""
    c = ctx.c
    for k, (what, (definition, parameter, source, params)) in enumerate(CALLS.items()):
        graph = 'mcp_selftest_copied_call_%d' % k
        G: ToolArgs = {'graph': graph}
        node: dict[str, Json] = {'op': 'add', 'definition': definition, 'ref': 'node'}
        if params is not None:
            node['params'] = dict(params)
        if refused(await c('create_graph', {'name': graph, 'size_log2': 4})):
            return
        if refused(await c('set_function', {'function': 'half', 'expression': '0.5', **G})):
            return
        if refused(added := await c('apply_edits', {'ops': [node], **G})):
            return
        i = refs(text(added))['node']
        read: ToolArgs = {'parameter': parameter}
        shown = [source, 'instance:half']
        if definition == 'fxmaps':  # the parameter of a node inside it, whose list gives no text for a lost call
            read, shown = {}, ['{"%s": "%s"}' % (parameter, source)]
            inner: Json = {'q': {'type': 'quadrant', 'functions': {parameter: source}}}
            if refused(await c('set_fx_map', {'node_id': i, 'fx_map': {'root': 'q', 'nodes': inner}, **G})):
                return
        elif refused(await c('set_function', {'node_id': i, 'parameter': parameter, 'expression': source, **G})):
            return
        r = await c('apply_edits', {'ops': [{'op': 'copy', 'node': i, 'ref': 'b'}, {'op': 'delete', 'node': i}], **G})
        copy = refs(text(r)).get('b', '')
        sbs = os.path.join(ctx.scratch, graph + '.sbs')
        if refused(await c('save_package', {'graph_or_path': graph, 'save_as': sbs})):
            return
        again = await opened_again(c, sbs)
        t = text(await c('describe_graph', {'node_id': copy, 'list_nodes': True, **read, **G}))
        check(
            'apply_edits',
            'copy: %s is there once the node it copies is deleted and the package saved and opened again' % what,
            not again and all(s in t for s in shown),
            again or t[-300:],
        )


async def check_a_copys_function_reads_and_computes_as_its_nodes(ctx: Ctx) -> None:
    """describe_graph shows the copy's function as its node's, the text kept in it included; its image is its node's;
    and set_function changes the copy's from that text, and leaves the node's."""
    c, G = ctx.c, ctx.G
    ops: Ops = [
        {'op': 'add', 'definition': 'tile_generator', 'ref': 'tiles'},
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': 'node', 'params': {'colorswitch': False}},
        {'op': 'connect', 'from': 'tiles', 'to': 'node', 'input': 'input'},
        {'op': 'connect', 'from': ctx.vp, 'to': 'node', 'input': '#k'},
    ]
    if refused(added := await c('apply_edits', {'ops': ops, **G})):
        return
    ids = refs(text(added))
    source = (
        '# a sum of reads\ntotal = 0.0\nfor i in range(4):\n    total = total + sample_lum(0, $pos + float(i) * 0.1)\n'
    )
    source += 'total * #k / 4'
    if refused(await c('set_function', {'node_id': ids['node'], 'expression': source, **G})):
        return
    copied = await c('apply_edits', {'ops': [{'op': 'copy', 'node': ids['node'], 'ref': 'copy'}], **G})
    copy = refs(text(copied)).get('copy', '')
    before = await described_function(ctx, ids['node'], 'perpixel')
    after = await described_function(ctx, copy, 'perpixel')
    check(
        'describe_graph',
        "a copy's function shows as its node's: the text it was built from, and its nodes in their order",
        '# a sum of reads' in after and nameless(before) == nameless(after),
        after[:300],
    )
    t = text(await c('node_stats', {'node_id': ids['node'], 'against': copy, 'tolerance': 0, **G}))
    check(
        'node_stats',
        'a copy computes the image its node computes',
        same_image(t, 1),
        t,
    )
    changes: list[Json] = [{'old': 'total * #k / 4', 'new': 'total * #k'}]
    r = await c('set_function', {'node_id': copy, 'changes': changes, **G})
    now = await described_function(ctx, copy, 'perpixel')
    check(
        'set_function',
        "changes a copy's function from its text, and leaves its node's",
        'total * #k' in now
        and 'total * #k / 4' not in now
        and await described_function(ctx, ids['node'], 'perpixel') == before,
        text(r),
    )


async def check_a_copied_fx_map_holds_reads_and_changes_as_its_node(ctx: Ctx) -> None:
    """An FX-Map holding NODES, input images with one unlinked between two, an input value, and what no tool makes
    (in_fx_maps.py), and one with no node, copied: what the line says; the copies compared; describe_graph's list of the
    copy, its image; a change of the copy by set_fx_map, given that list; the copies as saved and opened again."""
    c, G = ctx.c, ctx.G
    fed_by = ['colour', 'tiles', 'tiles', 'tiles']  # over a grey background it would be grey
    images: Ops = [
        {'op': 'connect', 'from': i, 'to': 'fx', 'input': pid} for i, pid in zip(fed_by, FX_IMAGES, strict=True)
    ]
    ops: Ops = [
        {'op': 'add_input', 'input_id': K, 'type': 'float', 'default': 0.1},
        {'op': 'add', 'definition': 'tile_generator', 'ref': 'tiles'},
        {'op': 'add', 'definition': 'uniform', 'ref': 'colour', 'params': {'outputcolor': [0.1, 0.2, 0.3, 1]}},
        {'op': 'add', 'definition': 'fxmaps', 'ref': 'fx', 'params': {'colorswitch': True}},
        {'op': 'add', 'definition': 'fxmaps', 'ref': 'empty'},
        *images,
        {'op': 'disconnect', 'node': 'fx', 'input': FX_IMAGES[2]},
        {'op': 'connect', 'from': ctx.vp, 'to': 'fx', 'input': '#k'},
    ]
    if refused(await c('set_function', {'function': HALF, 'expression': '0.5', **G})):
        return
    if refused(added := await c('apply_edits', {'ops': ops, **G})):
        return
    ids = refs(text(added))
    fx = ids['fx']
    if refused(await c('set_fx_map', {'node_id': fx, 'fx_map': FX_MAP, **G})):
        return
    whole = held(node_list(text(await c('describe_graph', {'node_id': fx, **G}))))
    check(
        'designer facts', 'the FX-Map to copy holds every parameter of every node type', whole == PARAMETERS, str(whole)
    )
    by_hand = await designer_script(c, 'node_copies/in_fx_maps', graph=TEST_GRAPH, fx=fx, empty=ids['empty'])
    if call_failed(by_hand):
        return
    expect_objects = 'OBJECTS=4' in text(by_hand)
    check('designer facts', "an FX-Map's own graph holds a frame, a pin and comments", expect_objects, text(by_hand))
    both: Ops = [{'op': 'copy', 'node': fx, 'ref': 'fx'}, {'op': 'copy', 'node': ids['empty'], 'ref': 'empty'}]
    r = text(await c('apply_edits', {'ops': both, **G}))
    copies = refs(r)
    copy = copies.get('fx', '')
    linked = ', '.join(i for i in FX_IMAGES if i != FX_IMAGES[2])
    said = re.search(r'copied %s as %s fxmaps @\(\S+\); (.*)' % (fx, copy), r)
    line = r'its graph: 6 nodes, 7 functions \(\d+ nodes\); linked %s, #k' % linked
    check(
        'apply_edits',
        "copy: an FX-Map's line counts its nodes and their functions, naming none",
        said is not None and re.fullmatch(line, said.group(1)) is not None and '; its graph: 0 nodes; no link' in r,
        r,
    )
    if len(copies) != 2:
        return
    pairs = {name: (ids[name], copies[name]) for name in ('fx', 'empty')}

    async def the_same(when: str) -> None:
        lines = await compared(ctx, pairs)
        wrong = not_the_same(lines, pairs)
        # what was compared: the nodes in there, and the functions and comments on them (REVIEW.md TST-1471)
        read = re.search(r' 7 functions, \d\d function nodes, 6 inner nodes$', lines.get('fx', '')) is not None
        check(
            'apply_edits',
            "copy: an FX-Map's graph, and one with no node" + when,
            not wrong and read,
            wrong or lines.get('fx', ''),
        )
        t = text(await c('node_stats', {'node_id': fx, 'against': pairs['fx'][1], 'tolerance': 0, **G}))
        check('node_stats', 'the copy of an FX-Map computes the image its node computes' + when, same_image(t, 4), t)

    await the_same('')
    before = text(await c('describe_graph', {'node_id': fx, 'list_nodes': True, **G}))
    after = text(await c('describe_graph', {'node_id': copy, 'list_nodes': True, **G}))
    check(
        'describe_graph',
        "a copied FX-Map's graph shows as its node's: the node list, its functions' texts, and its nodes",
        '# %s' % GREY in after and nameless(before) == nameless(after),
        after[:600],
    )
    if nameless(before) != nameless(after):
        return  # no node of the copy to change
    fx_map = node_list(after)
    leaf = next(n for n in nodes_of(fx_map).values() if n.get('patterntype') == 'bell')
    changes: Json = [{'old': 'grey.rgb + 0.1', 'new': 'grey.rgb + 0.2'}]
    leaf['functions'] = {**cast(dict[str, Json], leaf['functions']), 'opacity': {'changes': changes}}
    leaf['patterntype'] = 'disc'
    r = text(await c('set_fx_map', {'node_id': copy, 'fx_map': fx_map, **G}))
    now = text(await c('describe_graph', {'node_id': copy, 'list_nodes': True, **G}))
    check(
        'set_fx_map',
        "changes a copied FX-Map given describe_graph's list of it, a function from its text, and leaves its node's",
        'kept 6 nodes, made 0, deleted 0' in r
        and 'set 1 value and 0 inputs; built 1 function ' in r
        and 'grey.rgb + 0.2' in now
        and text(await c('describe_graph', {'node_id': fx, 'list_nodes': True, **G})) == before,
        r,
    )
    again = refs(text(await c('apply_edits', {'ops': [{'op': 'copy', 'node': fx, 'ref': 'fx'}], **G})))
    pairs['fx'] = (fx, again.get('fx', ''))
    sbs = os.path.join(ctx.scratch, 'fx_copies.sbs')
    if refused(await c('save_package', {'graph_or_path': TEST_GRAPH, 'save_as': sbs})):
        return
    not_opened = await opened_again(c, sbs)
    check('apply_edits', 'copy: the package of the copied FX-Maps opens again', not not_opened, not_opened)
    await the_same(', saved and opened again')


async def check_the_links_of_a_copy(ctx: Ctx) -> None:
    """A processor's input images past the tenth, some of the earlier ones unlinked, and an input value; the same with
    links false; and what reads the node, which reads no copy."""
    c, G = ctx.c, ctx.G
    images = ['input'] + ['input:%d' % k for k in range(1, 12)]
    unlinked = ('input', 'input:1', 'input:5')
    ops: Ops = [
        {'op': 'add', 'definition': 'uniform', 'ref': 'grey', 'params': {'colorswitch': False}},
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': 'node'},
        {'op': 'add', 'definition': 'levels', 'ref': 'reader'},
        {'op': 'connect', 'from': 'node', 'to': 'reader', 'input': 'input1'},
    ]
    ops += [{'op': 'connect', 'from': 'grey', 'to': 'node', 'input': i} for i in images]
    ops += [{'op': 'disconnect', 'node': 'node', 'input': i} for i in unlinked]
    ops.append({'op': 'connect', 'from': ctx.vp, 'to': 'node', 'input': '#k'})
    if refused(added := await c('apply_edits', {'ops': ops, **G})):
        return
    ids = refs(text(added))
    node = ids['node']
    read, reads = await links_into(ctx, node), await links_into(ctx, ids['reader'])
    linked = [i for i in images if i not in unlinked]
    check(
        'designer facts',
        'a processor lists its linked inputs by their numbers, past the tenth and past those unlinked, its value last',
        list(read) == [*linked, '#k'],
        ', '.join(read),
    )
    r = text(await c('apply_edits', {'ops': [{'op': 'copy', 'node': node, 'ref': 'copy'}], **G}))
    copy = refs(r).get('copy', '')
    lines = await compared(ctx, {'copy': (node, copy)})
    check(
        'apply_edits',
        "copy: links each input to what feeds its node's, past the tenth image and past those with no link",
        lines.get('copy', '').startswith('same, '),
        lines.get('copy', r),
    )
    check(
        'apply_edits',
        'copy: its line names the inputs linked, and not those linked for a moment past a gap',
        'linked %s\n' % ', '.join([*linked, '#k']) in r,
        r,
    )
    check('apply_edits', 'copy: what reads the node reads no copy', await links_into(ctx, ids['reader']) == reads, '')
    r = text(await c('apply_edits', {'ops': [{'op': 'copy', 'node': node, 'ref': 'copy', 'links': False}], **G}))
    copy = refs(r).get('copy', '')
    expression: ToolArgs = {'node_id': copy, 'expression': 'float4(#k, 0, 0, 1)', **G}
    empty = text(await c('set_function', expression))
    check(
        'apply_edits',
        'copy: links false leaves every input empty, its input values there, and its line says so',
        not await links_into(ctx, copy) and '10 links into its node not copied, as links is false' in r,
        r,
    )
    check(
        'set_function',
        'an input value of a copy with no links is there, with nothing connected',
        '%s.#k has nothing connected' % copy in empty,
        empty,
    )


async def check_what_a_copys_line_says(ctx: Ctx) -> None:
    """Where the copy goes, what it copied, and what it didn't: the comments on the node, which stay its own."""
    c, G = ctx.c, ctx.G
    ops: Ops = [
        {'op': 'add', 'definition': 'blend', 'ref': 'node', 'position': [5000, 40]},
        {'op': 'add_comment', 'text': 'about this one', 'on': 'node'},
        {'op': 'add_comment', 'text': 'and this', 'on': 'node'},
        {'op': 'add_comment', 'text': 'of the graph', 'position': [5000, 300]},
    ]
    if refused(added := await c('apply_edits', {'ops': ops, **G})):
        return
    node = refs(text(added))['node']
    if refused(await c('set_function', {'node_id': node, 'parameter': 'opacitymult', 'expression': '0.1 + 0.2', **G})):
        return
    furthest = max(x for x, _ in positions(text(await c('describe_graph', dict(G)))).values())
    twice: Ops = [
        {'op': 'copy', 'node': node, 'ref': 'placed', 'position': [5010, 500]},
        {'op': 'copy', 'node': node, 'ref': 'aside'},
    ]
    r = text(await c('apply_edits', {'ops': twice, **G}))
    copies = refs(r)
    said = '; functions: opacitymult (3 nodes); no link to copy; not copied: 2 comments on its node (add_comment makes one)'
    placed = 'copied %s as %s blend @(5010,500)%s' % (node, copies.get('placed'), said)
    check('apply_edits', "copy: a position given, a function, and the node's comments not copied", placed in r, r)
    aside = re.search(r'copied %s as %s blend @\((\d+),' % (node, copies.get('aside')), r)
    check(
        'apply_edits',
        'copy: with no position, goes to the right of every node, as an add does',
        aside is not None and int(aside.group(1)) == max(furthest, 5010) + 200,
        aside.group(0) if aside else r,
    )
    whole = text(await c('describe_graph', dict(G)))
    its = [line for line in object_lines(whole) if line.endswith(('"about this one"', '"and this"'))]
    check(
        'apply_edits',
        "copy: leaves the node's comments on the node, each once",
        len(its) == 2 and all(line.startswith('comment on node %s at ' % node) for line in its),
        'node %s: %s' % (node, its),
    )


async def check_copies_in_one_batch(ctx: Ctx) -> None:
    """A copy of a node made earlier in the call, by its ref, a copy of that copy, and one with a constant for the input
    that an expose op of the call makes; one undo takes the batch back; a batch failing after its copies leaves
    nothing."""
    c, G = ctx.c, ctx.G
    before = text(await c('describe_graph', dict(G)))
    chain: Ops = [
        {'op': 'add', 'definition': 'levels', 'ref': 'a', 'params': {'levelinlow': [0.1, 0.1, 0.1, 0.1]}},
        {'op': 'copy', 'node': 'a', 'ref': 'b'},
        {'op': 'set', 'node': 'b', 'params': {'levelinhigh': [0.8, 0.8, 0.8, 0.8]}},
        {'op': 'copy', 'node': 'b', 'ref': 'c'},
        {'op': 'connect', 'from': 'b', 'to': 'c', 'input': 'input1'},
        {'op': 'add', 'definition': 'fxmaps', 'ref': 'fx'},
        {'op': 'copy', 'node': 'fx', 'ref': 'fx_copy'},
        {'op': 'expose', 'node': 'a', 'param': 'levelinlow', 'input_id': 'mcp_low'},
        {'op': 'copy', 'node': 'a', 'ref': 'fixed', 'constants': {'mcp_low': [0.3, 0.2, 0.1, 1]}},
    ]
    r = text(await c('apply_edits', {'ops': chain, **G}))
    ids = refs(r)
    t = text(await c('describe_graph', {'node_ids': [ids.get('c', '')], 'include_params': True, **G}))
    check(
        'apply_edits',
        'copy: a node added earlier in the call, by its ref, and the copy of a copy, changed before it',
        set(ids) == {'a', 'b', 'c', 'fx', 'fx_copy', 'fixed'}
        and '0.1, 0.1' in t
        and '0.8, 0.8' in t
        and 'input1<-%s.' % ids['b'] in t,
        t + r,
    )
    of_node = await described_function(ctx, ids.get('a', ''), 'levelinlow')
    of_copy = await described_function(ctx, ids.get('fixed', ''), 'levelinlow')
    check(
        'apply_edits',
        'copy: with a constant for the input that the call exposes on its node',
        'expression:\nmcp_low' in of_node and 'expression:\nfloat4(0.3, 0.2, 0.1, 1)' in of_copy,
        r + of_node + of_copy,
    )
    undone = text(await c('undo_edits', {}))
    check(
        'undo_edits',
        'takes back a batch of copies in one step',
        text(await c('describe_graph', dict(G))) == before,
        undone,
    )
    failing: Ops = [*chain[:4], {'op': 'connect', 'from': 'b', 'to': 'c', 'input': 'no such input'}]
    r_ = await c('apply_edits', {'ops': failing, **G})
    check(
        'apply_edits',
        'copy: a batch failing after its copies leaves nothing',
        r_.is_error and "'no such input'" in text(r_) and text(await c('describe_graph', dict(G))) == before,
        text(r_),
    )


async def check_what_is_not_copied(ctx: Ctx) -> None:
    """The nodes no copy is made of, each refused before any op runs, saying what to do; and a function where Designer
    takes none, left out of the copy, whose line says so."""
    c, G = ctx.c, ctx.G
    names = ('output', 'input_color', 'input_grayscale', 'input_value', 'fxmaps', 'blend')
    if refused(r_ := await c('apply_edits', {'ops': [{'op': 'add', 'definition': n, 'ref': n} for n in names], **G})):
        return
    ids = refs(text(r_))
    made = text(
        await designer_script(c, 'node_copies/uncopied', graph=TEST_GRAPH, blend=ids['blend'], fx=ids['fxmaps'])
    )
    by_hand: dict[str, str] = dict(re.findall(r'^(\w+)=(\d+)$', made, re.M))
    own = 'each needs an identifier of its own: make another with an add op'
    before = text(await c('describe_graph', dict(G)))
    for what, node, why in (
        ('an output node', ids['output'], 'is an output node, and ' + own),
        ('a colour input node', ids['input_color'], 'is an input node, and ' + own),
        ('a grey input node', ids['input_grayscale'], 'is an input node, and ' + own),
        ('a value input node', ids['input_value'], 'with an add_input op'),
        ('an FX-Map with a function that lost a call', ids['fxmaps'], 'has a function on patternsuppl of its node '),
        (
            'an instance whose graph is gone',
            by_hand.get('INSTANCE', ''),
            'is an instance of a graph that Designer no longer finds',
        ),
        ('a node whose function lost a call', ids['blend'], 'has a function on opacitymult calling a function graph'),
    ):
        both: Ops = [{'op': 'add', 'definition': 'blur'}, {'op': 'copy', 'node': node}]
        r_ = await c('apply_edits', {'ops': both, **G})
        t = text(r_)
        check(
            'apply_edits',
            'copy: refuses %s before any op runs' % what,
            r_.is_error
            and "op 1 (copy): node '%s' " % node in t
            and why in t
            and 'nothing was applied' in t
            and text(await c('describe_graph', dict(G))) == before,
            t,
        )
    expect(made, 'a function where it takes none', {'colorswitch': 'a function giving false: it reads true'})
    r = text(await c('apply_edits', {'ops': [{'op': 'copy', 'node': by_hand.get('SWITCH', ''), 'ref': 'copy'}], **G}))
    copy = refs(r).get('copy', '')
    t = text(await c('describe_graph', {'node_ids': [copy], 'include_params': True, **G}))
    check(
        'apply_edits',
        'copy: leaves out a function on a colorswitch, where Designer takes none, and its line says so',
        '; not copied: the function on colorswitch, where Designer takes none: the copy has its value\n' in r
        and copy in t
        and 'colorswitch' not in t,
        r,
    )


async def check_a_copy_with_constants(ctx: Ctx) -> None:
    """Over the kinds of functions: a Pixel Processor's, holding a loop, a Value Processor's, a parameter's, an FX-Map's,
    and those an expose op makes, on a colour and on a text. The copies' lines, their images, their texts, and a change
    of two."""
    c, G = ctx.c, ctx.G
    if not await inputs_added(ctx) or not (ids := await nodes_reading_inputs(ctx)):
        return
    sources = await functions_of(ctx, ids)
    ops: Ops = [
        {'op': 'copy', 'node': ids[name], 'ref': name, 'constants': {i: CONSTANTS[i] for i in reads}}
        for name, reads in READS.items()
    ]
    ops += [
        {'op': 'copy', 'node': ids['view'], 'ref': 'view'},
        {'op': 'connect', 'from': 'value', 'to': 'view', 'input': '#v'},
    ]
    copies = refs(r := text(await c('apply_edits', {'ops': ops, **G})))
    for name, reads in READS.items():
        said = re.search(r'copied %s as .*' % ids[name], r)
        put_in = ', '.join(
            '%s = %s in place of %d read%s' % (i, DECLARED[i], n, 's' if n > 1 else '') for i, n in reads.items()
        )
        check(
            'apply_edits',
            'copy: the line of a copy with constants says each, and how many reads it replaces: %s' % name,
            said is not None and '; constants: %s; ' % put_in in said.group(),
            said.group() if said else r,
        )
    if set(copies) != {*READS, 'view'}:
        return
    check(
        'apply_edits', "copy: with constants, leaves its node's functions", await functions_of(ctx, ids) == sources, ''
    )
    # the nodes whose image shows them; a text shows none with no font
    seen = ['view' if name == 'value' else name for name in READS if name != 'mcp_words']
    t = await described_function(ctx, copies['mcp_words'], 'text')
    check('apply_edits', 'copy: puts a text in as a constant', 'const_string ' in t and '= "it\'s # on" ' in t, t)
    pairs = {i: (ids[i], copies[i]) for i in seen}
    apart = await differences(ctx, pairs)
    # by more than an 8-bit step, so that the images found the same below had something to show
    check('apply_edits', 'copy: with constants, each differs from its node', min(apart.values()) > 0.02, str(apart))
    values: Ops = [
        {'op': 'set', 'node': 'graph', 'params': {name: CONSTANTS[name] for name in (*INPUTS, *EXPOSED)}},
        {'op': 'add', 'definition': 'valueprocessor', 'ref': 'x'},
    ]
    if refused(added := await c('apply_edits', {'ops': values, **G})):
        return
    x = refs(text(added))['x']
    if refused(await c('set_function', {'node_id': x, 'expression': '0.3', **G})):
        return
    links: Ops = [{'op': 'connect', 'from': x, 'to': ids[i], 'input': '#x'} for i in ('pixels', 'value', 'fx')]
    if refused(await c('apply_edits', {'ops': links, **G})):
        return
    after = await functions_of(ctx, copies)
    kept = {'pixels': SOURCE, 'value': 'mcp_k * 0.5 + #x', 'parameter': 'mcp_k'}
    wrong = [
        n for n, body in kept.items() if 'expression:\n%s%s\n' % (declared(*READS[n]), body) not in after[n] + '\n'
    ]
    check(
        'describe_graph',
        "shows a copy's text with its constants declared above, the text below as its node's",
        not wrong,
        '%s: %s' % (wrong, after['pixels']),
    )
    functions = [cast(dict[str, Json], n['functions']) for n in nodes_of(node_list(after['fx'])).values()]
    check(
        'describe_graph',
        "shows a copied FX-Map's texts so too, and leaves alone one that reads no constant",
        {k: v for f in functions for k, v in f.items()}
        == {
            'numberadded': declared('mcp_count') + 'mcp_count',
            'opacity': declared('mcp_k', 'mcp_tint') + OPACITY,
            'patternsize': declared('#x') + 'float2(0.3, 0.1 + #x)',
            'frameoffset': 'float2($number * 0.2 - 0.2, 0)',
        },
        after['fx'],
    )
    sbs = os.path.join(ctx.scratch, 'constants.sbs')
    for when in ('', ', saved and opened again'):
        if when:
            if refused(await c('save_package', {'graph_or_path': TEST_GRAPH, 'save_as': sbs})):
                return
            again = await opened_again(c, sbs)
            check('apply_edits', 'copy: the package of the copies with constants opens again', not again, again)
        apart = await differences(ctx, pairs)
        check(
            'apply_edits',
            'copy: with constants, computes the image its node does with its inputs set to them' + when,
            set(apart.values()) == {0},
            str(apart),
        )
    changes: Json = [{'old': 'mcp_k: const = float(0.7)', 'new': 'mcp_k: const = float(0.1)'}]
    r = text(await c('set_function', {'node_id': copies['pixels'], 'changes': changes, **G}))
    now = await described_function(ctx, copies['pixels'], 'perpixel')
    fx_map = node_list(after['fx'])
    mark = next(n for n in nodes_of(fx_map).values() if n['type'] == 'quadrant')
    mark['functions'] = {**cast(dict[str, Json], mark['functions']), 'opacity': {'changes': changes}}
    fx = text(await c('set_fx_map', {'node_id': copies['fx'], 'fx_map': fx_map, **G}))
    fx_now = text(await c('describe_graph', {'node_id': copies['fx'], **G}))
    apart = await differences(ctx, pairs)
    body = (declared(*READS['pixels']) + SOURCE).replace('const = float(0.7)', 'const = float(0.1)')
    check(
        'set_function',
        "changes a constant in a copy's text, and so its image",
        'expression:\n%s\n' % body in now and apart['pixels'] > 0.02,
        r + now + str(apart),
    )
    check(
        'set_fx_map',
        "changes a constant in a copied FX-Map's text, building that function alone, and so its image",
        'built 1 function ' in fx and 'mcp_k: const = float(0.1)' in fx_now and apart['fx'] > 0.02,
        fx + str(apart),
    )


async def check_constants_refused(ctx: Ctx) -> None:
    """Each by a node's id, before any op runs; one, a name nothing reads, by the ref of a copy made in the call too, as
    its copy starts; and the constants of a copy that has some."""
    c, G = ctx.c, ctx.G
    if not await inputs_added(ctx):
        return
    ops: Ops = [
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': 'node', 'params': {'colorswitch': False}},
        {'op': 'connect', 'from': ctx.vp, 'to': 'node', 'input': '#x'},
    ]
    if refused(added := await c('apply_edits', {'ops': ops, **G})):
        return
    node = refs(text(added))['node']
    source = 'mcp_k * mcp_at.x + float(mcp_count) * #x + mcp_tint.r'
    if refused(await c('set_function', {'node_id': node, 'expression': source, **G})):
        return
    cases: list[tuple[str, dict[str, Json], str]] = [
        (
            'a name nothing reads',
            {'mcp_k': 0.5, 'mcp_on': True},
            "no function of node '%s' reads mcp_on, only #x, mcp_at, mcp_count, mcp_k, mcp_tint" % node,
        ),
        (
            'one number for a float2',
            {'mcp_at': 0.5},
            'constants: mcp_at takes a value of type float2, not 0.5: mcp_at expects 2 values',
        ),
        ('two numbers for a float', {'mcp_k': [1, 2]}, 'constants: mcp_k takes a value of type float, not [1, 2]: '),
        ('a fraction for an int', {'mcp_count': 1.5}, 'mcp_count is an integer parameter; 1.5 is not a whole number'),
        (
            'a negative int',
            {'mcp_count': -1},
            'constants: mcp_count takes no negative int, as in -1: Designer computes a constant one wrongly',
        ),
        ('no alpha for a colour', {'mcp_tint': [1, 0, 0]}, 'mcp_tint expects 4 values'),
    ]
    for what, constants, why in cases:
        ops = [{'op': 'add', 'definition': 'blur'}, {'op': 'copy', 'node': node, 'constants': constants}]
        ok, t = await refusal(ctx, ops, 'op 1 (copy): ', why, 'nothing was applied')
        check('apply_edits', 'copy: refuses constants before any op runs: %s' % what, ok, t)
    of_a_copy: Ops = [
        {'op': 'copy', 'node': node, 'ref': 'a', 'constants': {'mcp_k': 0.5}},
        {'op': 'copy', 'node': 'a', 'constants': {'mcp_k': 0.7}},
    ]
    ok, t = await refusal(ctx, of_a_copy, 'op 1 (copy) failed: ', 'reads mcp_k, only #x, mcp_at, mcp_count, mcp_tint')
    check(
        'apply_edits',
        'copy: refuses as it starts the constants of a node made in the call, one a constant there already, and takes '
        'the whole call back',
        ok,
        t,
    )
    of_a_copy[1]['constants'] = {'#x': 0.3, 'mcp_at': [0.1, 0.45]}
    r = text(await c('apply_edits', {'ops': of_a_copy, **G}))
    ids = re.findall(r'copied \d+ as (\d+)', r)
    t = await described_function(ctx, ids[-1] if ids else '', 'perpixel')
    lines = dedent("""\
        #x: const = float(0.3)
        mcp_at: const = float2(0.1, 0.45)
        mcp_k: const = float(0.5)
        """)
    check(
        'apply_edits',
        "copy: a copy's copy declares its constants above those its node has",
        'expression:\n%s%s\n' % (lines, source) in t + '\n',
        t + r,
    )


async def check_a_size_given_as_a_constant(ctx: Ctx) -> None:
    """Where a function on $outputsize gives the constant as it is, one in pixels, which Designer computes as 8192 px, is
    refused as set_function refuses it: read from a graph input, or from an input value, and as the offset an expose op
    leaves (REVIEW.md HLP-450). One in log2 is taken, and so is what a function computes from one."""
    c, G = ctx.c, ctx.G
    ops: Ops = [
        {'op': 'add_input', 'input_id': 'mcp_size', 'type': 'int2', 'default': [4, 4]},
        {'op': 'add', 'definition': 'valueprocessor', 'ref': 'size'},
        {'op': 'add', 'definition': 'uniform', 'ref': 'input'},
        {'op': 'add', 'definition': 'uniform', 'ref': 'value'},
        {'op': 'add', 'definition': 'uniform', 'ref': 'computed'},
        {'op': 'add', 'definition': 'uniform', 'ref': 'offset'},
        {'op': 'expose', 'node': 'offset', 'param': '$outputsize', 'input_id': 'mcp_offset'},
    ]
    if refused(added := await c('apply_edits', {'ops': ops, **G})):
        return
    ids = refs(text(added))
    link: Ops = [{'op': 'connect', 'from': ids['size'], 'to': ids['value'], 'input': '#s'}]
    if refused(await c('set_function', {'node_id': ids['size'], 'expression': 'int2(4, 4)', **G})):
        return
    if refused(await c('apply_edits', {'ops': link, **G})):
        return
    divided = 'int2(mcp_size.x / 128, mcp_size.y / 128)'
    for name, expression in (('input', 'mcp_size'), ('value', '#s'), ('computed', divided)):
        size: ToolArgs = {'node_id': ids[name], 'parameter': '$outputsize', 'expression': expression, **G}
        if refused(await c('set_function', size)):
            return
    log2, offset = 'log2 of the size in pixels', 'a log2 offset while the parameter is inherited'
    bad: list[tuple[str, dict[str, Json], str]] = [
        ('input', {'mcp_size': [512, 512]}, 'constants: the $outputsize that mcp_size gives is %s' % log2),
        ('value', {'#s': [4, 14]}, 'constants: the $outputsize that #s gives is %s' % log2),
        ('offset', {'mcp_offset': [512, 0]}, 'constants: the $outputsize that mcp_offset gives is %s' % offset),
        ('input', {'mcp_size': [4, -1]}, 'constants: mcp_size takes no negative int, as in [4, -1]: '),
    ]
    for name, constants, why in bad:
        copy: Ops = [{'op': 'copy', 'node': ids[name], 'constants': constants}]
        ok, t = await refusal(ctx, copy, 'op 0 (copy): ' + why, 'nothing was applied')
        check('apply_edits', 'copy: refuses a size as a constant: %s, %s' % (name, constants), ok, t)
    good: list[tuple[str, dict[str, Json], str]] = [
        ('input', {'mcp_size': [3, 5]}, '8x32'),
        ('value', {'#s': [3, 5]}, '8x32'),
        ('offset', {'mcp_offset': [1, 0]}, '32x16'),
        ('computed', {'mcp_size': [512, 640]}, '16x32'),
    ]
    copy = [{'op': 'copy', 'node': ids[name], 'ref': name, 'constants': constants} for name, constants, _ in good]
    r = text(await c('apply_edits', {'ops': copy, **G}))
    for name, constants, computed in good:
        t = text(await c('node_stats', {'node_id': refs(r).get(name, ''), **G}))
        ok = 'unique_filter_output: %s ' % computed in t
        check('apply_edits', 'copy: takes a size as a constant: %s, %s' % (name, constants), ok, t + r)


async def check_constants_in_functions_made_by_hand(ctx: Ctx) -> None:
    """Functions no tool makes: what Designer reads in them, a name set or read in a function graph they call among them,
    and what a copy with constants makes of each; and a function changed by hand since its text was kept."""
    c, G = ctx.c, ctx.G
    if not await inputs_added(ctx):
        return
    default: Ops = [{'op': 'set', 'node': 'graph', 'params': {'mcp_k': 0.25}}]
    grey: Ops = [{'op': 'add', 'definition': 'pixelprocessor', 'ref': 'node', 'params': {'colorswitch': False}}]
    if refused(added := await c('apply_edits', {'ops': [*default, *grey], **G})):
        return
    changed = refs(text(added))['node']
    if refused(await c('set_function', {'node_id': changed, 'expression': 'mcp_k * 0.5  # half', **G})):
        return
    r_ = await designer_script(c, 'node_copies/constants_by_hand', graph=TEST_GRAPH, k='mcp_k', changed=changed)
    if call_failed(r_):
        return
    ids: dict[str, str] = dict(re.findall(r'^(\w+)=(\d+)$', text(r_), re.M))

    async def mean(node: str) -> float:
        found = re.search(r'mean ([\d.]+)', text(await c('node_stats', {'node_id': node, **G})))
        return round(float(found.group(1)), 2) if found else -1

    for name, what, value in (
        ('SET', 'a name set in a function, then read, gives what was set, not the graph input', 0.7),
        ('SET_IN_A_CALL', 'so does one set in a function graph it calls', 0.6),
        ('CALLED', "a function graph that reads a name it has no input of reads 0, not the calling graph's input", 0),
        ('GIVEN', 'one with an input of that name reads what the call gives it', 0.9),
        ('BOTH', 'the graph input is read beside the call of a function graph that reads its name', 0.25),
    ):
        got = await mean(ids[name])
        check('designer facts', what, got == value, str(got))
    for name, put_in, value in (('SQUARED', '2 reads', 0.25), ('BOTH', '1 read', 0.5), ('CHANGED', '1 read', 0.45)):
        r = text(await c('apply_edits', {'ops': [{'op': 'copy', 'node': ids[name], 'constants': {'mcp_k': 0.5}}], **G}))
        copy = re.search(r'copied \d+ as (\d+) .*; constants: mcp_k = float\(0.5\) in place of %s; ' % put_in, r)
        got = await mean(copy.group(1)) if copy else -1
        check(
            'apply_edits',
            'copy: puts a constant in a function made by hand, %s' % name.lower(),
            got == value,
            '%s: %s' % (got, r),
        )
        if name == 'CHANGED' and copy:
            shown = await described_function(ctx, copy.group(1), 'perpixel')
            said = 'no longer compiles to'
            check(
                'describe_graph',
                'claims no text for a copy whose node was changed by hand since its text was kept',
                said in shown and said in await described_function(ctx, changed, 'perpixel') and '# half' not in shown,
                shown,
            )
    for name, why in (
        (
            'SET',
            "the function on perpixel sets mcp_k itself, and the nodes don't tell its reads from those of the input",
        ),
        ('SET_IN_A_CALL', 'the function graph mcp_selftest_sets sets mcp_k itself, and the nodes'),
        ('CALLED', '; the function graph mcp_selftest_reads, which they call, reads a mcp_k of its own, not the input'),
        ('GIVEN', '; the function graph mcp_selftest_own, which they call, reads a mcp_k of its own, not the input'),
    ):
        ops: Ops = [{'op': 'copy', 'node': ids[name], 'constants': {'mcp_k': 0.5}}]
        ok, t = await refusal(ctx, ops, why, 'nothing was applied')
        check('apply_edits', 'copy: refuses the constant: %s' % name.lower(), ok, t)


async def check_what_a_copy_relies_on(ctx: Ctx) -> None:
    c = ctx.c
    t = text(await designer_script(c, 'node_copies/copy_facts', graph=TEST_GRAPH))
    expect(
        t,
        'what the copy op relies on',
        {
            'a seed set to 7, its inheritance changed after': '7, then 0',
            'inputs with no inheritance to read': 'a connector, an array, 0 other',
            'nodes with an annotation to write': 'input_color, input_grayscale, input_value, output',
            'inputs whose function graph cannot be asked for': '0 of over 200',
            "an instance's definition": 'sbs::compositing::sbscompgraph_instance, not one the graph lists',
            "an instance's annotations to write": '0',
            'instances set to 0.5, the default, and to 0.7, once the default is 0.7': '0.7, 0.7',
            'instances set to 0.5, the default, and to 0.7, once the default is 0.9': '0.9, 0.7',
            'an instance whose graph was deleted refers to': 'None',
            'a new processor linked at input:2': 'SDApiError.ItemNotFound',
            "a new processor's input:1 made as an input value is": 'SDApiError.InvalidType',
            'linked at three, the middle one unlinked': 'input*, input:1, input:2*, input:3',
            'linked at nine more': 'input*, input:1, %s, input:12' % ', '.join('input:%d*' % k for k in range(2, 12)),
            'the inputs of function nodes that hold a value': '__constant__',
            'a function on a $outputsize, RelativeToInput made Absolute, then its value set': '1 node, then gone',
        },
    )
