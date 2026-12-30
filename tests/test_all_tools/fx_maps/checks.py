"""An FX-Map's own graph (ROADMAP item 115): the Designer facts that reading, building and opening one rely on,
measured in fx_maps/designer_scripts/fx_map_graphs.py, each part in a package of its own, closed again; the undo of an
edit inside one, on the FX-Map the preparation adds to the self-test graph (preparations.py); what the editor opens of
one; describe_graph showing one's graph as a node list, on an FX-Map the script adds to the self-test graph; and
set_fx_map building and changing one (the lists it is given: node_lists.py). GUIDE.md, FX-Maps, states the facts an
agent's code needs, each with the script's part that measures it, and the docstring of
mcp_server/designer_helpers/fx_maps.py the others, each with its check."""

import json
import os
from textwrap import dedent

from function_compiler import VARIABLES, getter_of
from project_constants import Json
from test_all_tools.common import (
    BY_A_SCRIPT,
    Ctx,
    ToolArgs,
    call_failed,
    check,
    designer_script,
    expect,
    exported_and_rendered,
    positions as positions_by_id,
    refs,
    refused,
    said,
    script_path,
    shown_by_output,
    text,
)
from test_all_tools.fx_maps.draws import (
    check_rand_in_an_fx_maps_copies,
    check_the_unit_of_patternrotation,
    check_what_a_function_on_a_nodes_seed_gives,
    check_what_a_seeds_function_gives,
    check_where_rand_gives_0_in_an_fx_map,
)
from test_all_tools.fx_maps.node_lists import (
    AT_POS,
    SAMPLED,
    SCRATCH,
    SCRATCH_PLACES,
    at,
    cells,
    differing,
    made_ids,
    positions,
    printed_ids,
    renamed,
)
from test_all_tools.fx_maps.readings import (
    BLENDED_BY_NUMBER,
    QUARTERS,
    RETURNS,
    SAME_EVERYWHERE,
    SAMPLED_AT,
    SEED_STRIPS,
    variable_lines,
)
from test_all_tools.node_lists import AS_LIST, LISTED, node_list, nodes_of

F = 'designer facts'
QUADRANT = (
    'opacity float4 1,1,1,1; branchoffset float2 0,0; patterntype sbs::fxmap::patterntype 0; frameoffset float2 0,0; '
    'patternsize float2 1,1; patternrotation float 0; patternsuppl float 0; blendingmode sbs::compositing::blendingmode '
    '0; randomseed int 0; randominherited bool True; imageindex int 0; imagepremul bool False; imagefiltering '
    'sbs::fxmap::imagefiltering 0'
)
OUTPUTS = '%s (no type) -> unique_filter_output (Undefined)'
# what the state lines of the undo check name, in the order the script prints them
ASPECTS = ('nodes', 'links', 'root', 'parameters', 'functions')
# two copies of one Quadrant, by blendingmode's int. The copy whose $number is 0 has one opacity, the copy whose
# $number is 1 the other: LIGHT then DARK, and DARK then LIGHT. What they drew: in a colour FX-Map, red and alpha; in a
# grey one, the value
LIGHT, DARK = '(0.2, 0.2, 0.2, 0.6)', '(0.1, 0.1, 0.1, 0.3)'
ORDERS = ((LIGHT, DARK), (DARK, LIGHT))
# each row: the FX-Map, the blendingmode, and what each of ORDERS drew
BLENDED = [
    ('colour', 0, '0.150, 0.720', '0.150, 0.720'),
    ('colour', 1, '0.114, 0.720', '0.132, 0.720'),
    ('colour', 2, '0.114, 0.720', '0.132, 0.720'),
    ('grey', 0, '0.900', '0.900'),
    ('grey', 1, '0.600', '0.600'),
    ('grey', 2, '0.600', '0.600'),
]
BLENDS = {
    'two copies in a %s FX-Map, blendingmode %d, opacity %s in copy 0 and %s in copy 1'
    % (kind, mode, first, second): drew
    for kind, mode, *drawn in BLENDED
    for (first, second), drew in zip(ORDERS, drawn, strict=True)
}


# runs fx_map_graphs.py, part `kind`, with the helpers' _function_kind as KIND, from a snippet sent after the helpers
# (Ctx.helper_source): run_designer_script doesn't send them. runpy runs the script with its own globals, so that its
# names (get, op, link...) don't replace the helpers' own
WITH_HELPERS = dedent("""
    import runpy
    runpy.run_path(%r, {'ARGS': %r, 'KIND': _function_kind})""")


# the variables the `others` part reads, each with the compiler's getter of it (function_compiler.VARIABLES)
OTHERS = {
    v: getter_of(VARIABLES[v]) for v in ('$size', '$sizelog2', '$tiling', '$time', '$physicalsize', '$pixelratio')
}


# the FX-Map node's own parameter whose function describe_graph reads with parameter, and the function set_function
# gives it
OWN, OWN_FUNCTION = 'hurst', '0.5 + 0.25'
# the function graph the `listed` part adds, which its p's patternsuppl calls (fx_map_graphs.py, TWICE)
TWICE = 'mcp_selftest_twice'


def listed(ids: dict[str, str]) -> dict[str, dict[str, object]]:
    """describe_graph's node list of the FX-Map the `listed` part builds (fx_map_graphs.py, build_listed), each node by
    its id, `ids` the script's names of them, in the order the list gives them: from the root down, then the node
    under no node."""
    it, dot, sw, q, p, c, first = (ids[name] for name in ('it', 'dot', 'sw', 'q', 'p', 'c', 'first'))
    four = {'top_left': c, 'top_right': c, 'bottom_left': c, 'bottom_right': c}
    functions = {'patternsize': '$pos', 'patternrotation': '$depth * 0.25', 'patternsuppl': '$depthpow2'}
    return {
        it: {'type': 'iterate', 'numberadded': 3, 'background': dot, 'repeated': sw},
        dot: {'type': 'dot', 'child': q},
        sw: {'type': 'switch', 'randomseed': 7, 'if_false': q, 'if_true': p, 'functions': {'switch': '$number > 1'}},
        q: {
            'type': 'quadrant',
            'patterntype': 'square',
            'blendingmode': 'alphablend',
            'top_left': c,
            'functions': {'opacity': {'kept': True}, 'patternrotation': 'listed_k'},
        },
        p: {
            'type': 'quadrant',
            'patterntype': 'disc',
            'patternsize': [0.5, 0.25],
            'patternrotation': 0.3,
            'blendingmode': 'max',
            **four,
            'functions': {'frameoffset': 'float2($depth, $depth)', 'patternsuppl': '%s($depth)' % TWICE},
        },
        c: {'type': 'quadrant', 'imagefiltering': 'nearest', 'functions': functions},
        first: {'type': 'quadrant', 'functions': {'patternrotation': {'kept': True}}},
    }


def graph_and_kept(t: str, q: str, first: str) -> tuple[list[str], list[str], list[str]]:
    """The lines of describe_graph's result `t` with list_nodes, of the FX-Map the `listed` part builds, after its node
    list: the graph's nodes, then the nodes of q's opacity function and of first's patternrotation function, the two it
    keeps."""
    after = t.partition('\n%s\n' % LISTED)[2]
    graph_nodes, _, kept = after.partition("The nodes of %s.opacity's function, as Designer holds them:\n" % q)
    sequence, _, constant = kept.partition(
        "The nodes of %s.patternrotation's function, as Designer holds them:\n" % first
    )
    return graph_nodes.splitlines(), sequence.splitlines(), constant.splitlines()


def repeated(value: str, n: int) -> str:
    """A line of `n` points that each read `value`."""
    return ', '.join((value,) * n)


async def run(ctx: Ctx) -> None:
    await check_what_an_fx_maps_graph_holds(ctx)
    await check_linking_an_fx_maps_nodes(ctx)
    await check_nodes_sharing_one_parameter_set(ctx)
    await check_what_an_fx_maps_variables_read(ctx)
    await check_what_the_other_variables_read_in_an_fx_map(ctx)
    await check_the_helpers_kind_of_an_fx_maps_function(ctx)
    await check_variables_of_a_functions_own_in_an_fx_map(ctx)
    await check_a_function_on_patterntype(ctx)
    await check_what_each_parameters_function_returns(ctx)
    await check_what_an_fx_map_draws(ctx)
    await check_what_a_seeds_function_gives(ctx)
    await check_what_a_function_on_a_nodes_seed_gives(ctx)
    await check_rand_in_an_fx_maps_copies(ctx)
    await check_where_rand_gives_0_in_an_fx_map(ctx)
    await check_the_unit_of_patternrotation(ctx)
    await check_one_undo_takes_back_edits_in_an_fx_maps_graph(ctx)
    await check_an_fx_maps_graph_after_a_save_and_a_reload(ctx)
    await check_describe_graph_shows_an_fx_maps_graph_as_a_node_list(ctx)
    await check_set_fx_map_builds_an_fx_map_from_scratch(ctx)
    await check_set_fx_map_changes_an_fx_map_in_place(ctx)
    await check_set_fx_map_says_the_functions_and_comments_it_deletes(ctx)
    await check_set_fx_map_refuses_before_changing_anything(ctx)
    await check_set_fx_map_warns_where_a_variable_gives_one_value(ctx)
    await check_set_fx_map_builds_functions_reading_each_variable(ctx)
    await check_set_fx_map_builds_functions_reading_a_connected_value(ctx)
    await check_opening_an_fx_maps_graph_in_the_editor(ctx)
    await check_open_graph_says_an_fx_maps_own_graph_is_not_opened(ctx)


async def check_what_an_fx_maps_graph_holds(ctx: Ctx) -> None:
    """The classes of an FX-Map node, of its graph and of the nodes in it; the definitions the graph lists, a new
    FX-Map's one node and its root; and each of the four definitions made with newNode, its connectors, its parameters'
    types and defaults as the API reads them, and the ids of the Quadrant's enums (part `graph`)."""
    c = ctx.c
    t = text(await designer_script(c, 'fx_maps/fx_map_graphs', part='graph'))
    expect(
        t,
        "what an FX-Map's graph holds",
        {
            'the FX-Map node': 'SDSBSCompNode sbs::compositing::fxmaps',
            'its graph': "SDSBSFxMapGraph, identifier ''",
            "its graph's inputs": 'none',
            'the definitions its graph lists': (
                'sbs::fxmap::paramset, sbs::fxmap::markov2, sbs::fxmap::addnode, sbs::fxmap::passthrough'
            ),
            "a new FX-Map's nodes": 'SDSBSFxMapNode sbs::fxmap::paramset',
            "a new FX-Map's root": 'its one node',
            'sbs::compositing::blur made with newNode': 'raised APIException SDApiError.InvalidArgument',
            'sbs::fxmap::paramset made with newNode': 'SDSBSFxMapNode',
            'sbs::fxmap::paramset connectors': OUTPUTS % 'output0 output1 output2 output3',
            'sbs::fxmap::paramset parameters': QUADRANT,
            # what set_fx_map reads of each type, from its definition, against what a node holds (REVIEW.md TST-1177)
            "sbs::fxmap::paramset's parameters, its definition's against a new node's": (
                'blendingmode: sbs::fxmap::blendingmode 0 on the definition, sbs::compositing::blendingmode 0 on the node'
            ),
            "sbs::fxmap::markov2's parameters, its definition's against a new node's": 'the same',
            "sbs::fxmap::addnode's parameters, its definition's against a new node's": 'the same',
            "sbs::fxmap::passthrough's parameters, its definition's against a new node's": 'the same',
            'sbs::fxmap::markov2 made with newNode': 'SDSBSFxMapNode',
            'sbs::fxmap::markov2 connectors': OUTPUTS % 'output0 output1',
            'sbs::fxmap::markov2 parameters': 'switch bool False; randomseed int 0; randominherited bool True',
            'sbs::fxmap::addnode made with newNode': 'SDSBSFxMapNode',
            'sbs::fxmap::addnode connectors': OUTPUTS % 'output0 output1',
            'sbs::fxmap::addnode parameters': 'numberadded int 1; randomseed int 0; randominherited bool True',
            'sbs::fxmap::passthrough made with newNode': 'SDSBSFxMapNode',
            'sbs::fxmap::passthrough connectors': OUTPUTS % 'output',
            'sbs::fxmap::passthrough parameters': 'none',
            "the Quadrant's patterntype ids": (
                'null 0, image_entry 1, square 2, disc 3, paraboloid 4, bell 5, gaussian 6, thorn 7, pyramid 8, '
                'brick 9, gradation 10, waves 11, halfbell 12, ridgebell 13, crescent 14, capsule 15, cone 16, '
                'gradoffset 17, hemisphere 18'
            ),
            "the Quadrant's blendingmode ids": (
                'copy 0, add 1, substract 2, multiply 3, addsub 4, max 5, min 6, switch 7, divide 8, overlay 9, '
                'screen 10, softlight 11'
            ),
            "the Quadrant's imagefiltering ids": 'bilinearmipmaps 0, bilinear 1, nearest 2',
            "sbs::fxmap::blendingmode's ids, each set and read back": 'addsub 0, max 1, alphablend 2',
            'blendingmode set to the id max of sbs::fxmap::blendingmode, then of sbs::compositing::blendingmode': (
                'sbs::compositing::blendingmode 1, sbs::compositing::blendingmode 5'
            ),
        },
    )


async def check_linking_an_fx_maps_nodes(ctx: Ctx) -> None:
    """A child's unique_filter_output connected to a parent's outputN, as read on both ends; one child under two
    parents, and under all four inputs of one; a second connection into an input; inputs that don't exist; deleting a
    connected node; deletePropertyConnections; and setOutputNode moving the root, unsetting it, and the root deleted
    (part `links`). The nodes: root (the new FX-Map's Quadrant), it (an Iterate), sw (a Switch), q (a Quadrant), dot,
    p and c (two more Quadrants)."""
    c = ctx.c
    t = text(await designer_script(c, 'fx_maps/fx_map_graphs', part='links'))
    expect(
        t,
        "linking an FX-Map's nodes",
        {
            "q into it's output1, read on that input": 'it.output1<-q',
            "read on q's output": 'q->it.output1',
            "q into sw's output0 too": 'raised nothing',
            "read on q's output then": 'q->it.output1, q->sw.output0',
            "read on it's output1 and sw's output0 then": 'it.output1<-q, sw.output0<-q',
            "c into all four of p's inputs, read on them": 'p.output0<-c, p.output1<-c, p.output2<-c, p.output3<-c',
            "read on c's output": 'c->p.output0, c->p.output1, c->p.output2, c->p.output3',
            "dot into it's output1, which q feeds: it's output1, q's output": 'it.output1<-dot; q->sw.output0',
            "q into root's output7": 'raised APIException SDApiError.ItemNotFound',
            "q into dot's output0": 'raised APIException SDApiError.ItemNotFound',
            "q into dot's output": 'dot.output<-q',
            "it into root's output0, then it deleted: root's output0, dot's output, the nodes left": (
                'nothing; nothing; c, dot, p, q, root, sw'
            ),
            "deletePropertyConnections on q's output: q's output, sw's output0, dot's output": (
                'nothing; nothing; nothing'
            ),
            'the root before': 'root',
            'setOutputNode(sw, True)': 'sw',
            'setOutputNode(sw, False)': 'none',
            'setOutputNode(root, True), then root deleted': 'none',
        },
    )


async def check_nodes_sharing_one_parameter_set(ctx: Ctx) -> None:
    """Two Quadrants a and b of one FX-Map, saved, then the file edited so that b's node refers to a's parameter set,
    as Designer's own packages store nodes that share one, and loaded again (part `shared`): the nodes keep their ids,
    a value set on b's opacity is a's, a function made on a's patternsize is b's, a save keeps them sharing, and b
    keeps that value and that function once a is deleted."""
    c = ctx.c
    t = text(await designer_script(c, 'fx_maps/fx_map_graphs', part='shared'))
    expect(
        t,
        'nodes sharing one parameter set',
        {
            'after the reload, the nodes': 'a, b, root',
            "a's opacity and b's": '0.25, 0.25',
            "b's opacity set to 0.75: a's and b's": '0.75, 0.75',
            "a function made on a's patternsize: on b's too": 'yes',
            'saved again: the nodes of each parameter set in the file': 'a b; root',
            "a deleted: b's opacity and its patternsize function": '0.75, kept',
        },
    )


async def check_what_an_fx_maps_variables_read(ctx: Ctx) -> None:
    """What $depth, $depthpow2, $number and $pos read in a Quadrant's, a Switch's and an Iterate's function, at the root,
    at depth 1 and 2 of a Quadrant's children, and in an Iterate's copies, decoded from the pixels drawn; and $number in
    nested Iterates and in a Quadrant under a Quadrant in an Iterate's copies (part `variables`, fx_maps/readings.py)."""
    c = ctx.c
    t = text(await designer_script(c, 'fx_maps/fx_map_graphs', part='variables'))
    expect(t, "what an FX-Map's variables read", variable_lines())


async def check_what_the_other_variables_read_in_an_fx_map(ctx: Ctx) -> None:
    """What $size, $sizelog2, $tiling, $time, $physicalsize and $pixelratio read in a Quadrant's function at depth 1,
    and in a Pixel Processor's function of the same graph, where they give their value; and $pos read through a
    function graph the Quadrant's function calls (part `others`). $pixelratio is read at the FX-Map's and the Pixel
    Processor's default inheritance, then with each made Absolute at stretch (REVIEW.md SRV-300)."""
    c = ctx.c
    t = text(await designer_script(c, 'fx_maps/fx_map_graphs', part='others', getters=OTHERS))
    reads = {
        '$size': '(64.000, 64.000)',
        '$sizelog2': '(6.000, 6.000)',
        '$tiling': '3.000',
        '$time': '0.000',
        '$physicalsize': '(40.000, 80.000, 120.000)',
        '$pixelratio, its node at its default': '1.000',
        '$pixelratio, its node Absolute at stretch': '0.000',
    }
    expect(
        t,
        'what the other variables read in an FX-Map',
        {
            **{'%s read in a Quadrant at depth 1' % read: repeated(value, 4) for read, value in reads.items()},
            **{'%s read in a Pixel Processor' % read: value for read, value in reads.items()},
            '$pos read through a function graph a Quadrant at depth 1 calls': ', '.join(QUARTERS),
        },
    )


async def check_the_helpers_kind_of_an_fx_maps_function(ctx: Ctx) -> None:
    """The helpers' _function_kind of a real Quadrant's, Switch's and Iterate's parameter (part `kind`, REVIEW.md
    TST-1172). The script runs after the helpers, which run_designer_script doesn't send (WITH_HELPERS)."""
    code = ctx.helper_source + WITH_HELPERS % (script_path('fx_maps/fx_map_graphs'), {'part': 'kind'})
    result = await ctx.c('execute_designer_code', {'code': code, 'timeout_s': 120})
    if call_failed(result):  # as designer_script says a script's error, which the lines below wouldn't show
        print(text(result))
        check('execute_designer_code', 'fx_map_graphs, part kind, ran', False, text(result).strip().splitlines()[-1])
    expect(
        text(result),
        "the helpers' kind of an FX-Map's function",
        {
            "_function_kind of a Quadrant's opacity": 'fxmap',
            "_function_kind of a Switch's switch": 'fxmap',
            "_function_kind of an Iterate's numberadded": 'fxmap',
        },
    )


async def check_variables_of_a_functions_own_in_an_fx_map(ctx: Ctx) -> None:
    """A variable of the function's own, 0.75, set in one node's function and read with a get_float1 in a Quadrant
    below it (part `set_and_get`): from a Switch's switch, an Iterate's numberadded, through a second Iterate, and from
    a Quadrant's opacity, patternsize, branchoffset and patterntype, with a pattern or none. A name set nowhere reads
    0."""
    c = ctx.c
    t = text(await designer_script(c, 'fx_maps/fx_map_graphs', part='set_and_get'))
    four, none = repeated('0.750', 4), repeated('0.000', 4)
    expect(
        t,
        "a function's own variable in an FX-Map",
        {
            "0.75 set in a Switch's switch, read in its child": '0.750',
            "0.75 set in an Iterate's numberadded, read in its child": '0.750',
            "0.75 set in an Iterate's numberadded, read below a second Iterate": '0.750',
            "0.75 set in a square Quadrant's opacity, read in its children": four,
            '0.75 set in the opacity of a Quadrant with no pattern, read in its children': none,
            '0.75 set in the patternsize of a Quadrant with no pattern, read in its children': none,
            '0.75 set in the branchoffset of a Quadrant with no pattern, read in its children': four,
            '0.75 set in the patterntype of a Quadrant with no pattern, read in its children': four,
            'a name set nowhere': '0.000',
        },
    )


async def check_a_function_on_patterntype(ctx: Ctx) -> None:
    """A function on a Quadrant's patterntype, its stored value null (part `patterntype`): one giving 2 draws a square.
    One drawing a square where a variable reads 0 draws it for $number in every copy, for $depth and $pos.x at depth 1,
    for $depthpow2 at the root, and for a variable the Iterate above sets to 1; one drawing it where $number reads 1
    draws none."""
    c = ctx.c
    t = text(await designer_script(c, 'fx_maps/fx_map_graphs', part='patterntype'))
    four = repeated('square', 4)
    expect(
        t,
        'a function on patterntype',
        {
            "patterntype's function giving 2, at the root": 'square',
            "square where $number == 0, in an Iterate's 4 copies": four,
            "square where $number == 1, in an Iterate's 4 copies": repeated('none', 4),
            'square where $depth == 0, at depth 1': four,
            'square where $pos.x == 0, at depth 1': four,
            'square where $depthpow2 == 0, at the root': 'square',
            "square where a variable its Iterate sets to 1 == 0, in the Iterate's 4 copies": four,
        },
    )


async def check_what_each_parameters_function_returns(ctx: Ctx) -> None:
    """What the function of each parameter of a Quadrant, a Switch and an Iterate returns, by each of $number, $depth,
    $depthpow2 and $pos (part `returns`, run for the Quadrant's, then for the Switch's and the Iterate's; REVIEW.md
    SRV-311): each value seen in what the FX-Map draws, against the two values the function returns held. RETURNS
    gives each; SEED_STRIPS the seeds' strips, and BLENDED_BY_NUMBER blendingmode's draw, by $number. Whether each gives
    the value its loop computes, and the one it chooses by an input value of the FX-Map node: all but SAME_EVERYWHERE's
    (REVIEW.md SRV-410, SRV-423). And a Quadrant's patterntype function reading a graph input of 2, at the root."""
    lines: dict[str, str] = {
        "a Quadrant's patterntype function reading a graph input of 2, at the root": 'square',
        "a Quadrant's blendingmode by $number, in 3 copies of opacities 0.5, 0.2 and 0.125: drew": BLENDED_BY_NUMBER,
    }
    t = ''
    for readers in (['a Quadrant'], ['a Switch', 'an Iterate']):
        t += text(await designer_script(ctx.c, 'fx_maps/fx_map_graphs', part='returns', readers=readers))
    for reader, by_pid in RETURNS.items():
        for pid, by_variable in by_pid.items():
            for variable, returned in by_variable.items():
                lines["%s's %s function by %s: what it returned" % (reader, pid, variable)] = returned
            gave = 'no' if pid in SAME_EVERYWHERE[reader] else 'yes'
            for how in ('holding a loop', 'reading an input value'):
                lines["%s's %s function %s: whether it gave its value" % (reader, pid, how)] = gave
    for reader, strips in SEED_STRIPS.items():
        lines["%s's randomseed by $number, its two values held, then its function: drew" % reader] = strips
    expect(t, "what each parameter's function returns", lines)


# patterns of opacity 1 at depths 0, 1 and 2, each under the one before it, and one more at depth 1 under the first
# with h the hurst, h^depth / (1 + h + h^2), whether the deepest draws or not; at 0, each in full
WEIGHED = {
    'patterns at depths 0, 1, 2 and 1, hurst 1, the deepest a square': repeated('0.333', 4),
    'patterns at depths 0, 1, 2 and 1, hurst 0.5, the deepest a square': '0.571, 0.286, 0.143, 0.286',
    'patterns at depths 0, 1, 2 and 1, hurst 0, the deepest a square': repeated('1.000', 4),
    'patterns at depths 0, 1, 2 and 1, hurst 1, the deepest a null': '0.333, 0.333, 0.000, 0.333',
}


async def check_what_an_fx_map_draws(ctx: Ctx) -> None:
    """What an FX-Map draws (part `drawing`), at depth 1 read in the top-left, top-right, bottom-left and bottom-right
    quarters: a pattern of opacity 1 at each depth, alone and with others below it, by the FX-Map's hurst (WEIGHED); a
    Quadrant's four inputs; one Quadrant under two parents, drawn under each; the pixels a square covers by its
    patternsize and frameoffset, at depths 0 to 2 and under an Iterate; a Switch with a child under each input, switch
    false then true; one opacity, stored and from a function, in a colour and in a grey FX-Map; two copies of one
    Quadrant in each blendingmode, by its int, in a colour FX-Map and in a grey one, their opacities from a function and
    their fourth components below 1 (BLENDS); the FX-Maps' hurst, as made; and samplecol and samplelum in a Quadrant's
    function, reading the FX-Map's input image at $pos."""
    c = ctx.c
    t = text(await designer_script(c, 'fx_maps/fx_map_graphs', part='drawing'))
    expect(
        t,
        'what an FX-Map draws',
        {
            'a pattern of opacity 1 at the root': '1.000',
            'a pattern of opacity 1 at depth 1, the root drawing none': repeated('0.500', 4),
            'a pattern of opacity 1 at depth 2, the two above drawing none': repeated('0.333', 5),
            "a pattern of opacity 1 in an Iterate's 4 copies": repeated('1.000', 4),
            **WEIGHED,
            "Quadrants of opacity 0.25, 0.5, 0.75 and 1 under the root's output0 to output3": (
                '0.250, 0.500, 0.750, 1.000'
            ),
            "one Quadrant under an Iterate on the root's output0 and a Switch on its output3": (
                'square, none, none, square'
            ),
            # its size shrinks with its frame, of 64, 32 and 16 px, whose centre is (32, 32), (16, 48) and (8, 56). Its
            # offset stays 16 px, a quarter of the image
            'a square of patternsize (0.25, 0.5) and frameoffset (0.25, -0.25), the pixels it covers at the root': (
                'x 40 to 55, y 0 to 31'
            ),
            "that square under the root's output2": 'x 28 to 35, y 24 to 39',
            'that square under the output2 of a Quadrant there': 'x 22 to 25, y 36 to 43',
            # an Iterate leaves its child's frame as it is
            'that square under an Iterate at the root': 'x 40 to 55, y 0 to 31',
            "that square under an Iterate under the root's output2": 'x 28 to 35, y 24 to 39',
            'a Switch, a square of opacity 0.25 under its output0 and one of 0.75 under its output1, switch false': (
                '0.250'
            ),
            'a Switch, a square of opacity 0.25 under its output0 and one of 0.75 under its output1, switch true': (
                '0.750'
            ),
            **BLENDS,
            # one square of an opacity whose components, their sum (1.2) and the mean of the first three (0.4) all differ:
            # in grey, a stored one draws that mean and a function's its fourth; in colour, each channel times the
            # fourth, and alpha the fourth, either way
            'one square of opacity (0.1, 0.2, 0.9, 0.5), stored, in a grey FX-Map': '0.400',
            'one square of opacity (0.1, 0.2, 0.9, 0.5), from a function, in a grey FX-Map': '0.500',
            'one square of opacity (0.1, 0.2, 0.9, 0.5), stored, in a colour FX-Map': '0.050, 0.100, 0.450, 0.500',
            'one square of opacity (0.1, 0.2, 0.9, 0.5), from a function, in a colour FX-Map': (
                '0.050, 0.100, 0.450, 0.500'
            ),
            "the FX-Maps' hurst, as made": '1',
            'samplecol(0, $pos) at depth 1, of an input image of pixels ($pos.x, $pos.y, 0, 1)': SAMPLED_AT['sample'],
            'samplelum(0, $pos) at depth 1, of that image': SAMPLED_AT['sample_lum'],
        },
    )


async def check_one_undo_takes_back_edits_in_an_fx_maps_graph(ctx: Ctx) -> None:
    """One run_designer_script call, one of the tools' undo steps, editing inside the prepared FX-Map's graph: an
    Iterate added, the Quadrant connected under it, the root moved to it, the Quadrant's patterntype set and a function
    made on its opacity (part `undo_edit`). undo_edits then takes back the call: each aspect the state (part
    `undo_state`) reads is as before the call, where the call had changed it. When the edit fails, the check undoes
    nothing: designer_script has failed it already, and undo_edits would take back the preparation's call instead."""
    c, args = ctx.c, {**ctx.G, 'node': ctx.fx}
    before = text(await designer_script(c, 'fx_maps/fx_map_graphs', part='undo_state', **args))
    edit = await designer_script(c, 'fx_maps/fx_map_graphs', part='undo_edit', **args)
    if call_failed(edit):
        return
    edited = text(edit)
    undone = text(await c('undo_edits', {}))
    after = text(await designer_script(c, 'fx_maps/fx_map_graphs', part='undo_state', **args))
    for aspect in ASPECTS:
        was, changed, now = said(before, aspect), said(edited, aspect), said(after, aspect)
        check(
            F,
            "one undo of a call that edited an FX-Map's graph takes back its %s" % aspect,
            changed != was and now == was,
            'before %s | edited %s | after the undo %s | %s' % (was, changed, now, undone.strip()[:120]),
        )


async def check_an_fx_maps_graph_after_a_save_and_a_reload(ctx: Ctx) -> None:
    """An FX-Map saved with savePackageAs, unloaded and loaded again (part `reload`): an Iterate root over a Switch over
    two Quadrants, one of them under the Iterate too and the other with a Quadrant under all four of its inputs, with
    functions and parameters set. Each aspect read before is the same after, and holds the items expected; a function
    is read with its nodes' constants and links. The file stores each node under its API id, each with a parameter set
    of its own."""
    c = ctx.c
    t = text(await designer_script(c, 'fx_maps/fx_map_graphs', part='reload'))
    expect(
        t,
        "an FX-Map's graph after a save and a reload",
        {
            # the count of each aspect's items, so that a state reading nothing can't pass
            **{
                '%s after the reload' % aspect: 'the same, %d' % count
                for aspect, count in {'nodes': 5, 'links': 8, 'root': 1, 'parameters': 4, 'functions': 3}.items()
            },
            "the Iterate's numberadded function, as read after the reload": (
                'const_float1 0.1; const_int1 3; sequence seqin<-set seqlast<-const_int1; set probe '
                'value<-const_float1 -> sequence'
            ),
            "the Switch's switch function, as read after the reload": (
                'const_float1 0.5; get_float1 $number; gt a<-get_float1 b<-const_float1 -> gt'
            ),
            "q's opacity function, as read after the reload": (
                'const_float1 1; get_float1 probe; vector2 componentsin<-get_float1 componentslast<-const_float1; '
                'vector2 componentsin<-get_float1 componentslast<-get_float1; vector4 componentsin<-vector2 '
                'componentslast<-vector2 -> vector4'
            ),
            "the file's nodes": "the API's node ids, each with a parameter set of its own",
        },
    )


async def check_describe_graph_shows_an_fx_maps_graph_as_a_node_list(ctx: Ctx) -> None:
    """describe_graph(node_id=...) of an FX-Map the script adds to the self-test graph (part `listed`): its first line;
    the lines saying why q's opacity and first's patternrotation are kept, and what building p's frameoffset from its
    expression changes; then its graph as a node list (listed), from the root down, a node on each line. The list
    holds a child under all four inputs of a Quadrant and under two parents, a Switch's, an Iterate's and a Dot's
    children, enums, the FX-Map's blending modes, a float of 32 bits, and functions reading $depth, $depthpow2, $number
    and $pos, a graph input, and calling a function graph of the package (REVIEW.md HLP-366). With list_nodes, the
    graph's nodes follow, then each kept function's (SRV-304); limit cuts only the graph's (SRV-305). With node_ids,
    only the nodes asked for, and no list. Then check_set_function_names_an_fx_maps_call_of_a_function_graph, on this
    FX-Map. With parameter, it shows the function of the FX-Map node's own parameter, which set_function gives it."""
    c, graph = ctx.c, ctx.G
    got = said(text(await designer_script(c, 'fx_maps/fx_map_graphs', part='listed', **graph)), 'ids')
    ids = printed_ids(got)
    if ids is None:
        check('describe_graph', "the `listed` part printed its nodes' ids", False, got)
        return
    fx, it, q, first = ids['fx'], ids['it'], ids['q'], ids['first']
    shown = text(await c('describe_graph', {**graph, 'node_id': fx}))
    head, _, rest = shown.partition(AS_LIST + '\n')
    first_lines = (
        '%s, an FX-Map, in graph %s: 7 nodes, root %s\n'
        % (fx, graph['graph'], it)
        + "%s.opacity: the nodes of its function are kept as Designer holds them, as set_function's expression can't "
        "write node %s (sequence): set_function's grammar has no form for this node%s.\n"
        % (q, ids['sequence'], BY_A_SCRIPT % 'build one')
        + '%s.frameoffset: built from its expression, as set_fx_map builds a changed one, it makes one get node of '
        'each name (1 fewer) and '
        'drops 1 node that feeds nothing the output reads.\n'
        % ids['p']
        + '%s.patternrotation: the nodes of its function are kept as Designer holds them, as it has no output node.\n'
        % first
    )
    check(
        'describe_graph',
        "an FX-Map's first line, then the lines on the functions kept or changed when built",
        head == first_lines,
        head,
    )
    fx_map: object = None
    try:
        fx_map = json.loads(rest)
    except ValueError:
        pass
    nodes = listed(ids)
    check('describe_graph', "an FX-Map's graph as a node list", fx_map == {'root': it, 'nodes': nodes}, rest)
    order = list(fx_map['nodes']) if isinstance(fx_map, dict) and isinstance(fx_map.get('nodes'), dict) else []
    check(
        'describe_graph',
        'the node list from the root down, a node on each line',
        order == list(nodes) and len(rest.splitlines()) == len(nodes) + 3,
        rest,
    )
    # the list, every kind of entry in it, given back to set_fx_map (REVIEW.md TST-1177)
    back = text(await c('set_fx_map', {**graph, 'node_id': fx, 'fx_map': node_list(shown)}))
    check(
        'set_fx_map',
        "describe_graph's richest list given back changes nothing",
        'kept 7 nodes, made 0, deleted 0\n' in back
        and NOTHING_SET in back
        and text(await c('describe_graph', {**graph, 'node_id': fx})) == shown,
        back,
    )
    with_nodes = text(await c('describe_graph', {**graph, 'node_id': fx, 'list_nodes': True}))
    listing, sequence, constant = graph_and_kept(with_nodes, q, first)
    q_line = next((line for line in listing if line.startswith(q + ' ')), '')
    check(
        'describe_graph',
        "list_nodes: the FX-Map's nodes, as Designer holds them, after its list",
        with_nodes.startswith(shown)
        and sorted(line.split()[0] for line in listing) == sorted(nodes)
        and 'output0<-%s.unique_filter_output' % ids['c'] in q_line,
        with_nodes[len(shown) :],
    )
    check(
        'describe_graph',
        "list_nodes: each kept function's nodes, as describe_graph lists a function's, after the FX-Map's",
        len(sequence) == 4
        and any(line.startswith(ids['sequence'] + ' sequence ') for line in sequence)
        and len(constant) == 1
        and ' const_float1 ' in constant[0],
        ' / '.join(sequence + constant),
    )
    cut = text(await c('describe_graph', {**graph, 'node_id': fx, 'list_nodes': True, 'limit': 2}))
    listing, sequence, constant = graph_and_kept(cut, q, first)
    check(
        'describe_graph',
        "limit: the list holds every node, and the graph's nodes after it are cut",
        cut.startswith(shown) and len(listing) == 3 and listing[2].startswith('... 5 more') and len(sequence) == 4,
        ' / '.join(listing),
    )
    focused = text(await c('describe_graph', {**graph, 'node_id': fx, 'node_ids': [ids['c']]})).splitlines()
    check(
        'describe_graph',
        'node_ids: only the nodes of the FX-Map asked for, and no list',
        len(focused) == 2 and focused[0] == first_lines.splitlines()[0] and focused[1].startswith(ids['c'] + ' '),
        ' / '.join(focused),
    )
    await check_set_function_names_an_fx_maps_call_of_a_function_graph(ctx, ids)
    if refused(await c('set_function', {**graph, 'node_id': fx, 'parameter': OWN, 'expression': OWN_FUNCTION})):
        return
    own = text(await c('describe_graph', {**graph, 'node_id': fx, 'parameter': OWN}))
    check(
        'describe_graph',
        "parameter: the function of an FX-Map node's own parameter",
        own.startswith('%s.%s (label "Roughness"), a parameter\'s function' % (fx, OWN))
        and own.endswith("as set_function's expression:\n" + OWN_FUNCTION),
        own,
    )


async def check_set_function_names_an_fx_maps_call_of_a_function_graph(ctx: Ctx, ids: dict[str, str]) -> None:
    """set_function giving TWICE another output, a float2, names p's patternsuppl, which calls it in the FX-Map of the
    `listed` part (`ids`, its nodes' ids by name), as a call in an FX-Map (REVIEW.md SRV-315). undo_edits then takes
    the change back."""
    c, graph = ctx.c, ctx.G
    changed = await c('set_function', {**graph, 'function': TWICE, 'expression': 'float2(k, k)'})
    t = text(changed)
    call = '%s/%s/%s.patternsuppl (label "Pattern variation")' % (graph['graph'], ids['fx'], ids['p'])
    check(
        'set_function',
        "a function graph an FX-Map's node calls, its output changed: the result names the call",
        "%s's inputs or output changed, and %s, in an FX-Map, calls it: " % (TWICE, call) in t,
        t.partition('\n')[2] or t,  # the lines after the build's
    )
    if not changed.is_error:
        await c('undo_edits', {})


VALUE_GRAPH = 'mcp_selftest_fx_value'


async def check_set_fx_map_builds_functions_reading_a_connected_value(ctx: Ctx) -> None:
    """set_fx_map building functions of a Quadrant that read `#m`, an input value of the FX-Map node which a Value
    Processor's 0.25 is connected into (REVIEW.md SRV-423):
    - before it is connected, `#m` is refused, as the FX-Map node has no input value;
    - the FX-Map draws what one holding that value draws, in Designer and rendered from the saved file;
    - describe_graph lists the functions as given, after one line for `#m`, which both read, saying what feeds it; that
      list given back builds nothing;
    - once `#m` is disconnected, that line says so (REVIEW.md HLP-423)."""
    import numpy as np
    from PIL import Image

    c, graph = ctx.c, {'graph': VALUE_GRAPH}
    if refused(await c('create_graph', {'name': VALUE_GRAPH, 'size_log2': 6})):
        return
    ops: list[dict[str, Json]] = [{'op': 'add', 'definition': 'valueprocessor', 'ref': 'value'}]
    for name in ('read', 'held'):
        ops.append({'op': 'add', 'definition': 'fxmaps', 'ref': name})
        ops += shown_by_output(name)
    added = await c('apply_edits', {**graph, 'ops': ops})
    if refused(added):
        return
    made = refs(text(added))
    read: ToolArgs = {**graph, 'node_id': made['read']}
    if refused(await c('set_function', {**graph, 'node_id': made['value'], 'expression': '0.5 * 0.5'})):
        return
    functions: dict[str, Json] = {'patternsize': 'float2(#m, #m * 2)', 'frameoffset': 'float2(#m, 0)'}

    def square(**given: Json) -> dict[str, Json]:
        nodes: dict[str, Json] = {'square': {'type': 'quadrant', 'patterntype': 'square', **given}}
        return {'root': 'square', 'nodes': nodes}

    result = await c('set_fx_map', {**read, 'fx_map': square(functions=functions)})
    t = text(result)
    ok = call_failed(result) and 'the FX-Map node has no input value `#m`, nor any other' in t and t.endswith(NOTHING)
    check('set_fx_map', 'refuses a function reading an input value the FX-Map node lacks', ok, t)
    into: list[dict[str, Json]] = [{'op': 'connect', 'from': made['value'], 'to': made['read'], 'input': '#m'}]
    if refused(await c('apply_edits', {**graph, 'ops': into})):
        return
    held = square(patternsize=[0.25, 0.5], frameoffset=[0.25, 0])
    if refused(await c('set_fx_map', {**graph, 'node_id': made['held'], 'fx_map': held})):
        return
    result = await c('set_fx_map', {**read, 'fx_map': square(functions=functions)})
    check(
        'set_fx_map',
        'builds functions reading a value connected into the FX-Map node',
        not result.is_error,
        text(result),
    )
    if result.is_error:
        return
    t = text(await c('describe_graph', read))
    fed = 'reads #m: an input value of type float, fed by %s.unique_filter_output, of type float' % made['value']
    ok = t.splitlines()[1:3] == [fed, AS_LIST]
    check('describe_graph', "an input value an FX-Map's functions read: what feeds it, once", ok, t)
    listed = node_list(t)
    [node] = nodes_of(listed).values()
    ok = node.get('functions') == functions
    check('describe_graph', "lists an FX-Map's functions reading #m as given", ok, json.dumps(listed))
    t = text(await c('set_fx_map', {**read, 'fx_map': listed}))
    check('set_fx_map', 'that list given back builds nothing', t.rstrip().endswith(NOTHING_SET), t)
    folders = await exported_and_rendered(ctx, VALUE_GRAPH)
    if folders is None:
        return
    for where, folder in zip(('in Designer', 'rendered'), folders, strict=True):
        drawn, wanted = (np.array(Image.open(os.path.join(folder, n + '.png'))).astype(int) for n in ('read', 'held'))
        same = drawn.shape == wanted.shape and int(np.abs(drawn - wanted).max()) <= 1
        ok = same and int(wanted.min()) < int(wanted.max())
        check('set_fx_map', 'the connected value draws as that value held does, ' + where, ok, 'same: %s' % same)
    out: list[dict[str, Json]] = [{'op': 'disconnect', 'node': made['read'], 'input': '#m'}]
    if refused(await c('apply_edits', {**graph, 'ops': out})):
        return
    t = text(await c('describe_graph', read))
    unfed = 'reads #m: an input value of type float, with nothing connected'
    ok = t.splitlines()[1:3] == [unfed, AS_LIST]
    check('describe_graph', "an input value an FX-Map's functions read left with nothing connected: says so", ok, t)


async def check_opening_an_fx_maps_graph_in_the_editor(ctx: Ctx) -> None:
    """What openResourceInEditor does with an FX-Map's graph (part `opening`), which open_graph relies on. The FX-Map
    sits in its package's second graph. From the package's first graph in the editor, and from another package's graph,
    the editor shows the graph holding the FX-Map, current and titling the graph panel, and no view holds the FX-Map's
    graph; focusGraphNode of one of its nodes raises. The self-test graph is opened first, which closes Designer's Home
    screen if it shows."""
    c = ctx.c
    await c('open_graph', {**ctx.G})
    t = text(await designer_script(c, 'fx_maps/fx_map_graphs', part='opening'))
    graph = "SDSBSCompGraph mcp_selftest_fx_open | panel 'mcp_selftest_fx_open'"
    expect(
        t,
        "opening an FX-Map's graph in the editor",
        {
            "opened the package's first graph": "SDSBSCompGraph mcp_selftest_fx_maps | panel 'mcp_selftest_fx_maps'",
            "opened then the FX-Map's graph, which the package's second graph holds": graph,
            "opened another package's graph": "SDSBSCompGraph mcp_selftest_fx_other | panel 'mcp_selftest_fx_other'",
            "opened then the FX-Map's graph": graph,
            "the graphs the editor's views hold": (
                'SDSBSCompGraph mcp_selftest_fx_maps, SDSBSCompGraph mcp_selftest_fx_open, '
                'SDSBSCompGraph mcp_selftest_fx_other'
            ),
            "focusGraphNode of a node of the FX-Map's graph": 'raised APIException SDApiError.Undefined',
        },
    )


async def check_open_graph_says_an_fx_maps_own_graph_is_not_opened(ctx: Ctx) -> None:
    """open_graph on the FX-Map node `fx`, centred on it (node_id) or fitted to a list holding it and a uniform node
    (node_ids), shows the graph holding it, as for any node. Its result then adds a line saying that the FX-Map's own
    graph isn't opened, which no call does (check_opening_an_fx_maps_graph_in_the_editor), and naming describe_graph,
    which lists it. Centred on the uniform node, the result adds nothing."""
    c, graph = ctx.c, ctx.G
    added = await c('apply_edits', {**graph, 'ops': [{'op': 'add', 'definition': 'uniform', 'ref': 'u'}]})
    if refused(added):
        return
    other, opened = refs(text(added))['u'], 'opened %s' % graph['graph']
    note = (
        "Node %s is an FX-Map. Its own graph isn't opened from Python: openResourceInEditor opens the graph holding it "
        'instead. describe_graph(graph=%r, node_id=%r) lists it, or the user opens it in Designer.'
        % (ctx.fx, graph['graph'], ctx.fx)
    )
    centred = text(await c('open_graph', {**graph, 'node_id': ctx.fx}))
    check(
        'open_graph',
        "node_id: centred on an FX-Map node, the result saying that the FX-Map's own graph isn't opened",
        centred.splitlines() == [opened, 'focused node %s fxmaps' % ctx.fx, note],
        centred,
    )
    fitted = text(await c('open_graph', {**graph, 'node_ids': [other, ctx.fx]}))
    lines = fitted.splitlines()
    check(
        'open_graph',
        'node_ids: fitted to nodes including an FX-Map, the result saying so of the FX-Map alone',
        len(lines) == 3 and lines[0] == opened and lines[1].startswith('fitted 2 node(s): ') and lines[2] == note,
        fitted,
    )
    plain = text(await c('open_graph', {**graph, 'node_id': other}))
    check(
        'open_graph',
        'node_id: centred on another node, the result adds nothing',
        plain.splitlines() == [opened, 'focused node %s uniform' % other],
        plain,
    )


async def check_set_fx_map_builds_an_fx_map_from_scratch(ctx: Ctx) -> None:
    """set_fx_map filling an FX-Map apply_edits adds with a list of new names (SCRATCH): an Iterate, a Switch, a
    Quadrant, a Dot and a leaf in the blending mode max, with two functions. The new FX-Map's Quadrant is deleted and
    each node made; describe_graph then lists the FX-Map as given, its functions as the texts kept in them (functions'
    kept_texts.py), each name its new id, and the nodes made in a row for each depth below the root (SCRATCH_PLACES;
    REVIEW.md TST-1177)."""
    c, graph = ctx.c, ctx.G
    added = await c('apply_edits', {**graph, 'ops': [{'op': 'add', 'definition': 'fxmaps', 'ref': 'fx'}]})
    if refused(added):
        return
    fx = refs(text(added))['fx']
    first = list(nodes_of(node_list(text(await c('describe_graph', {**graph, 'node_id': fx})))))
    done = text(await c('set_fx_map', {**graph, 'node_id': fx, 'fx_map': SCRATCH}))
    made = made_ids(done)
    check(
        'set_fx_map',
        'a list of new names fills an FX-Map apply_edits added: its Quadrant deleted, each node made',
        done.startswith('FX-Map %s of graph %s: kept 0 nodes, made 5, deleted 1\n' % (fx, graph['graph']))
        and sorted(made) == sorted(SCRATCH_PLACES)
        and 'built 2 functions (' in done
        and 'the root is copies (%s)' % made.get('copies') in done,
        done,
    )
    shown = text(await c('describe_graph', {**graph, 'node_id': fx, 'list_nodes': True}))
    listed = node_list(shown)
    check(
        'set_fx_map',
        'describe_graph lists the FX-Map built as given, each name its new id',
        len(first) == 1 and first[0] not in nodes_of(listed) and listed == renamed(SCRATCH, made),
        differing(listed, renamed(SCRATCH, made)),
    )
    at = positions_by_id(shown)
    at_places = {name: at.get(node_id) for name, node_id in made.items()}
    check(
        'set_fx_map',
        'the nodes made laid out in a row for each depth below the root',
        at_places == SCRATCH_PLACES,
        json.dumps(at_places),
    )


NOTHING_SET = 'set 0 values and 0 inputs; built 0 functions (0 function nodes); deleted 0 functions'
NOTHING = 'Nothing was changed.'  # how set_fx_map's refusals end
# after the functions it counts, when a node it deletes held one
WITH_NODES = '; the functions that only the deleted nodes held went with them, and any comments in those'
LINKED = 'mcp_selftest_fx_linked'  # the graph of the `linked` part's package, which the clean-up unloads


# a function made on a node's patternrotation, one const_float1 node its output, with a comment made by hand in it
IN_BOTH = dedent("""
    node = _fx_map_graph(_node(find_graph(%r), %r)).getNodeFromId(%r)
    fg = node.newPropertyGraph(_parameter(node, node.getIdentifier(), 'patternrotation'), 'SDSBSFunctionGraph')
    fg.setOutputNode(_new_node(fg, 'sbs::function::const_float1'), True)
    SDGraphObjectComment.sNew(fg).setDescription('by hand')
""")


async def check_set_fx_map_changes_an_fx_map_in_place(ctx: Ctx) -> None:
    """set_fx_map on the FX-Map of the `linked` part, in a package of its own: its root r over the Quadrants a, b, c and
    d, a and b sharing one parameter set, c's opacity a function no expression writes, and r's and c's patternrotation
    functions.
    - describe_graph's list given back changes nothing: every node kept, nothing set, describe_graph's result with the
      nodes' positions as before;
    - a's opacity changed, b's old value left in the list: only that value is set, and both nodes show it, still linked;
      every node keeps its id and position;
    - a node added, d deleted, c moved under a; c's patternrotation function given a new expression, its patterntype
      left out and its opacity's function kept ({"kept": true}); r's function left out for a value (REVIEW.md
      TST-1177): describe_graph lists the FX-Map as given, the function built as the text kept in it;
    - one undo_edits takes that call back whole. A refused call leaves no step, so the check ends before the undo
      (REVIEW.md TST-1189);
    - a function made on a, and so on b, with a comment by hand in it (IN_BOTH). With a left out, then, that call
      undone, a and b, the result counts no function and no comment, and says in words that those only the deleted
      nodes held went with them (REVIEW.md HLP-421). With both kept and that function left out of both, it counts one
      function and one comment (REVIEW.md HLP-419).
    A list that lacks a node the next step edits ends the check, its failure recorded (REVIEW.md TST-1178)."""
    c = ctx.c
    linked = await designer_script(c, 'fx_maps/fx_map_graphs', part='linked', graph=LINKED, folder=ctx.scratch)
    got = said(text(linked), 'ids')
    ids = printed_ids(got)
    if ids is None:
        check('set_fx_map', "the `linked` part printed its nodes' ids", False, got)
        return
    fx, r, a, b, cq, d = (ids[name] for name in ('fx', 'r', 'a', 'b', 'c', 'd'))
    graph = {'graph': LINKED}

    async def shown() -> str:
        return text(await c('describe_graph', {**graph, 'node_id': fx, 'list_nodes': True}))

    before = await shown()
    given = node_list(before)
    nodes = nodes_of(given)
    if not {r, a, b, cq, d} <= set(nodes):
        check('set_fx_map', "describe_graph lists the `linked` part's nodes", False, before)
        return
    same = text(await c('set_fx_map', {**graph, 'node_id': fx, 'fx_map': given}))
    check(
        'set_fx_map',
        "describe_graph's list given back changes nothing",
        'kept 5 nodes, made 0, deleted 0\n' in same and NOTHING_SET in same and await shown() == before,
        same,
    )
    one: dict[str, Json] = {'root': r, 'nodes': {**nodes, a: {**nodes[a], 'opacity': [0.75, 0.75, 0.75, 1]}}}
    changed = text(await c('set_fx_map', {**graph, 'node_id': fx, 'fx_map': one}))
    after = await shown()
    now = nodes_of(node_list(after))
    check(
        'set_fx_map',
        'one value changed: only it is set, every node keeping its id and position',
        'set 1 value and 0 inputs; built 0 functions' in changed and positions(after) == positions(before),
        changed,
    )
    check(
        'set_fx_map',
        "a linked pair stays linked: b, its old value left in the list, shows a's new one",
        now.get(a, {}).get('opacity') == now.get(b, {}).get('opacity') == [0.75, 0.75, 0.75, 1],
        json.dumps(now),
    )
    if not {r, a, b, cq} <= set(now):
        check('set_fx_map', "describe_graph lists the `linked` part's nodes after the change", False, after)
        return
    left = {key: value for key, value in now[r].items() if key not in ('bottom_left', 'bottom_right', 'functions')}
    moved: dict[str, Json] = {
        'root': r,
        'nodes': {
            r: {**left, 'patternrotation': 0.5, 'bottom_right': 'extra'},
            a: {**now[a], 'top_left': cq},
            b: now[b],
            cq: {'type': 'quadrant', 'functions': {'opacity': {'kept': True}, 'patternrotation': '$depth * 0.5'}},
            'extra': {'type': 'quadrant', 'patterntype': 'square'},
        },
    }
    result = await c('set_fx_map', {**graph, 'node_id': fx, 'fx_map': moved})
    done = text(result)
    final = node_list(await shown())
    check(
        'set_fx_map',
        'a node added and one deleted, a child moved, a function replaced, one deleted for a value and one kept, a '
        'value left out',
        done.startswith('FX-Map %s of graph %s: kept 4 nodes, made 1, deleted 1\n' % (fx, LINKED))
        and 'set 3 values and 3 inputs; built 1 function (' in done
        and 'deleted 1 function' in done
        and d not in nodes_of(final)
        and final == renamed(moved, made_ids(done)),
        done + ' / ' + differing(final, renamed(moved, made_ids(done))),
    )
    if result.is_error:  # no step to undo (REVIEW.md TST-1189)
        return
    undone = text(await c('undo_edits', {}))
    check('set_fx_map', 'one undo_edits takes the call back whole', await shown() == after, undone)
    if refused(await c('execute_designer_code', {'code': ctx.helper_source + IN_BOTH % (LINKED, fx, a)})):
        return
    nodes = nodes_of(node_list(await shown()))
    both_hold = 'functions' in nodes.get(a, {}) and 'functions' in nodes.get(b, {})
    check('set_fx_map', 'a function made on one of a linked pair is on both', both_hold, json.dumps(nodes))
    plain = {n: {key: value for key, value in nodes[n].items() if key != 'functions'} for n in (a, b)}
    for what, out, kept, deleted in (
        ('one of a linked pair left out', (a,), {}, 'deleted 0 functions of the nodes kept' + WITH_NODES),
        ('both of a linked pair left out', (a, b), {}, 'deleted 0 functions of the nodes kept' + WITH_NODES),
        ('the function of a linked pair left out of both', (), plain, 'deleted 1 function and 1 comment'),
    ):
        root = {key: value for key, value in nodes[r].items() if value not in out}
        listed: dict[str, Json] = {**{n: v for n, v in nodes.items() if n not in out}, **kept, r: root}
        rest: dict[str, Json] = {'root': r, 'nodes': listed}
        result = await c('set_fx_map', {**graph, 'node_id': fx, 'fx_map': rest})
        done = text(result)
        ok = 'deleted %d\n' % len(out) in done and done.rstrip().endswith('; ' + deleted)
        check('set_fx_map', '%s: %s' % (what, deleted), ok, done)
        if result.is_error or refused(await c('undo_edits', {})):
            return


# comments made by hand in an FX-Map: a free one and one on its node `inner`; then a free one and one on the output node
# in the functions of inner's opacity and of its root's patternrotation. The free one of its own graph alone stays
COMMENTED = dedent("""
    def commented(graph, node):
        SDGraphObjectComment.sNew(graph).setDescription('by hand')
        SDGraphObjectComment.sNewAsChild(node).setDescription('by hand, on a node')
    fx_graph = _fx_map_graph(_node(find_graph(%r), %r))
    root, inner = (fx_graph.getNodeFromId(i) for i in %r)
    commented(fx_graph, inner)
    for node, pid in ((inner, 'opacity'), (root, 'patternrotation')):
        fg = node.getPropertyGraph(_parameter(node, node.getIdentifier(), pid))
        commented(fg, next(iter(fg.getOutputNodes())))
""")


async def check_set_fx_map_says_the_functions_and_comments_it_deletes(ctx: Ctx) -> None:
    """set_fx_map on an FX-Map whose Quadrant `inner` and root each have a function, with comments made by hand on inner
    and in both functions (COMMENTED). A list leaving out inner, its function with it, and the root's function: the
    result counts the root's function, the two comments in it and the one on inner, not the texts the tools keep, nor
    the free comment that stays. It says in words that inner's function went with it, and its comments (REVIEW.md
    HLP-421). One undo_edits brings them back. The same list given twice deletes nothing the second time, and the
    result names no comment (REVIEW.md HLP-418)."""
    c, graph = ctx.c, ctx.G
    added = await c('apply_edits', {**graph, 'ops': [{'op': 'add', 'definition': 'fxmaps', 'ref': 'fx'}]})
    if refused(added):
        return
    fx = refs(text(added))['fx']
    inner: Json = {'type': 'quadrant', 'functions': {'opacity': 'float4(0.5, 0.5, 0.5, 1)'}}
    root: Json = {'type': 'quadrant', 'top_left': 'inner', 'functions': {'patternrotation': '0.1 + 0.2'}}
    first: Json = {'root': 'outer', 'nodes': {'outer': root, 'inner': inner}}
    built = await c('set_fx_map', {**graph, 'node_id': fx, 'fx_map': first})
    if refused(built):
        return
    made = made_ids(text(built))
    code = ctx.helper_source + COMMENTED % (graph['graph'], fx, (made['outer'], made['inner']))
    if refused(await c('execute_designer_code', {'code': code})):
        return
    alone: Json = {'root': made['outer'], 'nodes': {made['outer']: {'type': 'quadrant'}}}
    counted = (
        'deleted 1\nset 1 value and 1 input; built 0 functions (0 function nodes); deleted 1 function of the nodes '
        'kept and 3 comments' + WITH_NODES
    )
    for when in ('left out', 'left out again after one undo_edits'):
        done = text(await c('set_fx_map', {**graph, 'node_id': fx, 'fx_map': alone}))
        check('set_fx_map', 'counts the functions and the comments of a node ' + when, counted in done, done)
        if when == 'left out' and refused(await c('undo_edits', {})):
            return
    done = text(await c('set_fx_map', {**graph, 'node_id': fx, 'fx_map': alone}))
    check('set_fx_map', 'names no comment when it deletes none', done.rstrip().endswith(NOTHING_SET), done)


LOOPED = dedent("""\
    n = 0
    for i in range(2):
        n = n + 1
    n > 1""")


async def check_set_fx_map_refuses_before_changing_anything(ctx: Ctx) -> None:
    """set_fx_map refusing each list below, on an FX-Map SCRATCH built, each refusal saying why and that nothing was
    changed; and a node that is no FX-Map, refused as not an FX-Map. Then describe_graph lists the FX-Map and its nodes
    as before them."""
    c, graph = ctx.c, ctx.G
    ops: list[dict[str, Json]] = [
        {'op': 'add', 'definition': 'fxmaps', 'ref': 'fx'},
        {'op': 'add', 'definition': 'uniform', 'ref': 'u'},
    ]
    added = await c('apply_edits', {**graph, 'ops': ops})
    if refused(added):
        return
    made = refs(text(added))
    fx = made['fx']
    if refused(await c('set_fx_map', {**graph, 'node_id': fx, 'fx_map': SCRATCH})):
        return
    before = text(await c('describe_graph', {**graph, 'node_id': fx, 'list_nodes': True}))
    listed = node_list(before)
    nodes = nodes_of(listed)
    root = str(listed.get('root'))
    leaf = next((name for name, node in nodes.items() if node.get('patterntype') == 'disc'), '')

    def with_leaf(**changes: Json) -> dict[str, Json]:
        """The list, its leaf given `changes`."""
        return {**listed, 'nodes': {**nodes, leaf: {**nodes.get(leaf, {}), **changes}}}

    # each list refused, with what its refusal says
    lists: dict[str, tuple[Json, str]] = {
        'an unknown type': ({**listed, 'nodes': {**nodes, 'extra': {'type': 'star'}}}, "extra: its type, 'star', is"),
        'an unknown parameter': (with_leaf(size=2), 'a quadrant has no parameter or child size'),
        'a child naming no node': (
            {**listed, 'nodes': {**nodes, root: {**nodes.get(root, {}), 'repeated': 'gone'}}},
            '.repeated names gone, which is no node of the list',
        ),
        'a cycle': (with_leaf(top_left=root), 'the list holds a cycle'),
        'no root': ({**listed, 'root': None}, 'fx_map has no root'),
        'a value of another type': (with_leaf(patternsuppl='big'), ".patternsuppl takes a number, not 'big'"),
        'a function the compiler refuses': (with_leaf(functions={'opacity': 'nope + 1'}), 'nope'),
        "a function giving another type than its parameter's": (
            with_leaf(functions={'patternrotation': 'float2(1, 2)'}),
            '.patternrotation takes a float, and the expression gives a float2',
        ),
        "a float for a seed, where int() doesn't give its number": (
            with_leaf(functions={'randomseed': '$number'}),
            '.randomseed takes an int, and the expression gives a float: in a seed, Designer computes int() of a float',
        ),
        'a loop where it gives no value': (
            with_leaf(functions={'randominherited': LOOPED}),
            '.randominherited: its function holds a loop, or calls a function graph holding one',
        ),
        '{"kept": true} where no function is held': (
            with_leaf(functions={'patternsuppl': {'kept': True}}),
            '{"kept": true} keeps a function Designer holds',
        ),
    }
    for what, (fx_map, why) in lists.items():
        result = await c('set_fx_map', {**graph, 'node_id': fx, 'fx_map': fx_map})
        said_ = text(result)
        check(
            'set_fx_map',
            'refuses %s, changing nothing' % what,
            result.is_error and why in said_ and said_.endswith(NOTHING),
            said_,
        )
    result = await c('set_fx_map', {**graph, 'node_id': made['u'], 'fx_map': listed})
    check(
        'set_fx_map',
        'refuses a node that is no FX-Map',
        result.is_error and 'not an FX-Map' in text(result),
        text(result),
    )
    after = text(await c('describe_graph', {**graph, 'node_id': fx, 'list_nodes': True}))
    check('set_fx_map', 'after the refusals, the FX-Map and its nodes as before', after == before, after)


async def check_set_fx_map_warns_where_a_variable_gives_one_value(ctx: Ctx) -> None:
    """set_fx_map building, on an FX-Map SCRATCH built, its leaf's functions on patterntype reading $depth and on
    blendingmode reading $number, the result warning of each, naming the variable (REVIEW.md SRV-311; the user,
    2026-12-02: warn, not refuse). Then the list describe_graph writes, holding those functions, sent back unchanged,
    with no warning."""
    c, graph = ctx.c, ctx.G
    added = await c('apply_edits', {**graph, 'ops': [{'op': 'add', 'definition': 'fxmaps', 'ref': 'fx'}]})
    if refused(added):
        return
    fx = refs(text(added))['fx']
    if refused(await c('set_fx_map', {**graph, 'node_id': fx, 'fx_map': SCRATCH})):
        return
    listed = node_list(text(await c('describe_graph', {**graph, 'node_id': fx, 'list_nodes': True})))
    nodes = nodes_of(listed)
    leaf = next((name for name, node in nodes.items() if node.get('patterntype') == 'disc'), '')
    functions: dict[str, Json] = {'patterntype': 'int($depth)', 'blendingmode': 'int($number)'}
    node: dict[str, Json] = {pid: value for pid, value in nodes.get(leaf, {}).items() if pid not in functions}
    node['functions'] = functions  # the values those parameters had give way to the functions
    changed: dict[str, Json] = {**listed, 'nodes': {**nodes, leaf: node}}
    result = await c('set_fx_map', {**graph, 'node_id': fx, 'fx_map': changed})
    warnings = [line for line in text(result).splitlines() if line.startswith('Warning: ')]
    expected = [
        'Warning: %s.patterntype reads `$depth`, but there it reads 0: give it a value, or a function of graph '
        'inputs and numbers.' % leaf,
        'Warning: %s.blendingmode reads `$number`, but there every copy and every node gets the same value: give it a '
        'value.' % leaf,
    ]
    check(
        'set_fx_map',
        'builds functions reading a variable where it gives one value, warning of each',
        not result.is_error and warnings == expected,
        text(result),
    )
    again = node_list(text(await c('describe_graph', {**graph, 'node_id': fx, 'list_nodes': True})))
    held = nodes_of(again).get(leaf, {}).get('functions')
    result = await c('set_fx_map', {**graph, 'node_id': fx, 'fx_map': again})
    check(
        'set_fx_map',
        'keeps those functions given back as describe_graph wrote them, with no warning',
        isinstance(held, dict)
        and set(functions) <= set(held)
        and not result.is_error
        and 'Warning' not in text(result),
        '%s | %s' % (held, text(result)),
    )


# the graph of set_fx_map's FX-Maps whose pixels are read: 64 px, as the script reads its own (fx_map_graphs.py)
READS_GRAPH = 'mcp_selftest_fx_reads'


async def check_set_fx_map_builds_functions_reading_each_variable(ctx: Ctx) -> None:
    """Functions set_fx_map builds on a Quadrant's opacity (node_lists.cells), read in a 64 px graph of their own (part
    `built_reads`):
    - each FX-Map variable (SHOWN) at each place the `variables` part reads, reading there what that part's raw
      functions read (READS);
    - $pos read through AT_POS, a function graph of the package the opacity calls, at depth 1: each quarter's centre;
    - sample and sample_lum of the FX-Map node's input image, a Pixel Processor of pixels ($pos.x, $pos.y, 0, 1), at
      $pos at depth 1, directly and through SAMPLED, a function graph sampling at its input: what the `drawing` part's
      samplecol and samplelum read (SAMPLED_AT).
    The script divides each place's reads by what an FX-Map of its own, its leaf there of opacity 1, draws."""
    c, graph = ctx.c, {'graph': READS_GRAPH}
    if refused(await c('create_graph', {'name': READS_GRAPH, 'size_log2': 6})):
        return
    built = cells()
    ops: list[dict[str, Json]] = [{'op': 'add', 'definition': 'fxmaps', 'ref': 'fx%d' % i} for i in range(len(built))]
    ops.append({'op': 'add', 'definition': 'pixelprocessor', 'ref': 'img', 'params': {'$format': 'hdr_high_precision'}})
    added = await c('apply_edits', {**graph, 'ops': ops})
    if refused(added):
        return
    made = refs(text(added))
    fxs = [made['fx%d' % i] for i in range(len(built))]
    links: list[dict[str, Json]] = [
        {'op': 'connect', 'from': made['img'], 'to': fx, 'input': 'inputpattern'}
        for fx, cell in zip(fxs, built, strict=True)
        if 'sample' in cell.opacity
    ]
    if refused(await c('apply_edits', {**graph, 'ops': links})):
        return
    if refused(await c('set_function', {**graph, 'node_id': made['img'], 'expression': 'float4($pos, 0, 1)'})):
        return
    if refused(await c('set_function', {**graph, 'function': AT_POS, 'expression': '$pos'})):
        return
    sampling = await c(
        'set_function', {**graph, 'function': SAMPLED, 'inputs': {'uv': 'float2'}, 'expression': 'sample(0, uv)'}
    )
    if refused(sampling):
        return
    for fx, cell in zip(fxs, built, strict=True):
        if refused(await c('set_fx_map', {**graph, 'node_id': fx, 'fx_map': at(cell.place, cell.opacity)})):
            return
    read = [[cell.label, fx, cell.place, cell.kind] for fx, cell in zip(fxs, built, strict=True)]
    t = text(await designer_script(c, 'fx_maps/fx_map_graphs', part='built_reads', graph=READS_GRAPH, cells=read))
    for cell in built:
        got = said(t, cell.label)
        check('set_fx_map', cell.label, got == cell.value, got)
