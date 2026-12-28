"""The checks of the functions of Designer's library that a formula calls (mcp_server/library_functions.py): their
values against Python's, what the server reads of them in Designer's files against what Designer gives, and the
variables they share with the function calling them."""

import json
import math
import re
from collections.abc import Mapping
from textwrap import dedent
from typing import TypedDict

from function_compiler import Resource, called_by
from library_functions import FILES, library_functions
from project_constants import Json
from server_tools.functions import _Callable, _callable
from test_all_tools.common import (
    Ctx,
    Ops,
    ToolArgs,
    check,
    designer_script,
    line_starting,
    near,
    pixel_values,
    refs,
    refused,
    shown_by_output,
    text,
)
from test_all_tools.functions.cases import (
    COLUMNS,
    GREY,
    SIZE,
    TINT,
    Case,
    Cases,
    compute_what_python_does,
    maps_are_pythons,
    shown_by_outputs,
)
from test_all_tools.functions.results import at, expression_shown
from test_all_tools.functions.saved_calls import map_computed, package_with


def _sphere(p: tuple[float, float, float], centre: tuple[float, float, float] = (0, 0, 0)) -> float:
    """What 3d_sdf_sphere gives of radius 0.25 at p: the distance to its surface."""
    return math.dist(p, centre) - 0.25


def _smoothstep(a: float, b: float, x: float) -> float:
    t = min(max((x - a) / (b - a), 0), 1)
    return t * t * (3 - 2 * t)


def _hash11(p: float) -> float:
    p = p * 0.1031 % 1
    p *= p + 33.33
    p *= p + p
    return p % 1


# each formula of a kind of function calls the library by both forms: `bare(...)` and `library("any name", ...)`
CALLS = Cases(
    graph='mcp_selftest_library_calls',
    functions={'mcp_inverses': ({'x': 'float'}, 'oneminus(x) * library("[0_1]_to_[1_0]", x)')},
    pixels=[
        Case(
            'both',
            "a Pixel Processor calls the library's functions by both forms",
            """
            inside = oneminus($pos.x)
            across = library("[a,b]_to_[0,1]", $pos.y, -1, 1)
            inside * across
            """,
            lambda x, y: (1 - x) * (y + 1) / 2,
        ),
        Case(
            'called',
            "a function graph of the package calls the library's functions by both forms",
            'mcp_inverses($pos.x)',
            lambda x, y: (1 - x) ** 2,
        ),
        Case(
            'left_out',
            "a call leaves out an input that isn't the last: the function's own value is read",
            'library("3d_sdf_sphere", 0.25, p_input=float3($pos, 0)) * 0.5 + 0.25',
            lambda x, y: _sphere((x, y, 0)) * 0.5 + 0.25,
        ),
        Case(
            'by_name',
            "arguments given by their inputs' names, in another order",
            'smoothstep(x=$pos.x, b=0.8, a=0.1)',
            lambda x, y: _smoothstep(0.1, 0.8, x),
        ),
        Case(
            'hash',
            'a function of functions_hash.sbs',
            'hash11($pos.x)',
            lambda x, y: _hash11(x),
        ),
        Case(
            'hidden',
            "functions that Designer's library hides, which don't compute what their names say",
            'Ln($pos.x + 1) + library("2d_sdf_circle", float3($pos, 0), 0.25) + 0.25',
            lambda x, y: math.log(x + 1) / math.e,  # the circle's is -0.25 wherever its `position` is
        ),
        Case(
            'builtin_too',
            'a function of a name the grammar has too, by library()',
            'library("clamp", $pos.x, 0.25, max=0.75)',
            lambda x, y: min(max(x, 0.25), 0.75),
        ),
    ],
    value=Case(
        'value',
        "a Value Processor calls the library's functions by both forms",
        'oneminus(tint.x) * library("oneminus", 0.5)',
        lambda x, y: (1 - TINT[0]) / 2,
    ),
    parameter=Case(
        'parameter',
        "a parameter's function calls the library's functions by both forms",
        'float4(oneminus(tint.x), oneminus(tint.x), library("oneminus", tint.x), 1)',
        lambda x, y: 1 - TINT[0],
    ),
    in_fx_map=Case(
        'fx_map',
        "an FX-Map's function calls the library's functions by both forms",
        'float4(0, 0, 0, oneminus($number * 0.2) * library("[0_1]_to_[1_0]", 0.5))',
        lambda x, y: (1 - int(x * COLUMNS) * 0.2) / 2,
    ),
)
ROCK = 'library("3d_sdf_rock", 8, 0.1, 0.5, 1.0, 0.3, float3(0.5, 0.5, 0), float3($pos, 0))'  # holds a loop


async def check_a_formula_calls_library_functions(ctx: Ctx) -> None:
    """A formula calls the functions of Designer's library, by both forms in each kind of function: the maps are what
    Python computes, in Designer and rendered from the saved package. node_stats' steps give those of a function calling
    them. A name that no function has is refused with the nearest ones. A function holding a loop, 3d_sdf_rock, is
    refused on a parameter where a loop's value is lost, called directly or through a function graph of the package."""
    c, graph = ctx.c, {'graph': CALLS.graph}
    nodes = await compute_what_python_does(ctx, CALLS)
    if nodes is None:
        return
    for case in CALLS.pixels:
        await check_its_text_comes_back(ctx, {'node_id': nodes[case.name], **graph}, case)
    points: list[Json] = [[0, 0], [5, 9]]
    t = text(
        await c('node_stats', {'node_id': nodes['both'], 'steps': ['inside', 'across'], 'points': points, **graph})
    )
    got = pixel_values(t)
    want = {(x, y): [1 - at(x, y, SIZE)[0], (at(x, y, SIZE)[1] + 1) / 2] for x, y in [(0, 0), (5, 9)]}
    same = all(near(got.get(point), values, 1e-6) for point, values in want.items())
    check('node_stats', "the steps of a function calling the library's functions", same, t)
    blend = await c('apply_edits', {'ops': [{'op': 'add', 'definition': 'blend', 'ref': 'blend'}], **graph})
    if refused(blend):
        return
    mode: ToolArgs = {'node_id': refs(text(blend))['blend'], 'parameter': 'blendingmode'}
    rock = 'int(%s)' % ROCK.replace('$pos', 'float2(0, 0)')
    if refused(await c('set_function', {'function': 'mcp_rocky', 'expression': rock, **graph})):
        return
    lost = "its function holds a loop, or calls a function graph holding one, and a loop's value is lost there"
    refusals: list[tuple[str, ToolArgs, str]] = [
        (
            'a name no function has, with the nearest ones',
            {'node_id': nodes['both'], 'expression': 'one_minus($pos.x)'},
            "functions of Designer's library are oneminus, ",
        ),
        (
            "a library function's loop, where a loop's value is lost",
            {**mode, 'expression': rock},
            lost,
        ),
        (
            "the loop of a library function that the package's function graph calls, where a loop's value is lost",
            {**mode, 'expression': 'mcp_rocky()'},
            lost,
        ),
    ]
    for what, call, why in refusals:
        result = await c('set_function', {**call, **graph})
        check('set_function', 'refuses %s' % what, result.is_error and why in text(result), text(result)[-400:])


SPHERE_AT = '3d_functions.sbs/3d_sdf_primitives/3d_sdf_sphere'
# what library_calls_by_hand.py makes, as describe_graph writes it, and the lines and kinds that name its calls
BY_HAND = (
    'library("clamp", oneminus($pos.x) * (library("3d_sdf_sphere", 0.25, p_input=float3($pos, 0)) * 0.5 + 0.25), 0, 1)'
)
CALLED_BY_HAND = "library functions called by its nodes' functions (3): %s, functions.sbs/Functions/Math/clamp, %s" % (
    SPHERE_AT,
    'functions.sbs/Functions/Math/oneminus',
)
KINDS_BY_HAND = ['3d_sdf_sphere', 'functions.sbs/Functions/Math/clamp', 'oneminus']
# with a sphere of radius 0.5, once set_function has changed it
WIDER = Case(
    'by_hand',
    "a function made by hand with calls of the library's functions, changed through its text",
    BY_HAND.replace('0.25, p_input', '0.5, p_input'),
    lambda x, y: (1 - x) * ((_sphere((x, y, 0)) - 0.25) * 0.5 + 0.25),
)


async def check_a_function_made_by_hand_reads_as_text(ctx: Ctx) -> None:
    """A Pixel Processor's function made by hand (library_calls_by_hand.py), calling a function of Designer's library by
    its name, one by a name that no expression can write and with an input left out, and one that a library graph has the
    name of. describe_graph shows it as a formula. Its nodes, listed, have the library's names, never the address in a
    file. The FX-Map's node list shows a call too. The graph's summary names the three functions with their files.
    set_function's `changes` change the text shown, and every pixel is then what Python computes."""
    c, name = ctx.c, 'mcp_selftest_library_by_hand'
    graph = {'graph': name}
    if refused(await c('create_graph', {'name': name, 'size_log2': 4})):
        return
    ops: Ops = [
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': 'loader'},
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': WIDER.name, 'params': GREY},
        {'op': 'add', 'definition': 'fxmaps', 'ref': 'fx', 'params': GREY},
        *shown_by_outputs([WIDER]),
    ]
    added = await c('apply_edits', {'ops': ops, **graph})
    if refused(added):
        return
    nodes = refs(text(added))
    # a call loads the file of its function, which the script finds loaded
    loads = 'oneminus($pos.x) * library("3d_sdf_sphere")'
    if refused(await c('set_function', {'node_id': nodes['loader'], 'expression': loads, **graph})):
        return
    await designer_script(c, 'functions/library_calls_by_hand', graph=name, pp=nodes[WIDER.name], fx=nodes['fx'])
    if refused(await c('apply_edits', {'ops': [{'op': 'delete', 'node': nodes['loader']}], **graph})):
        return

    where: ToolArgs = {'node_id': nodes[WIDER.name], **graph}
    t = text(await c('describe_graph', {**where, 'list_nodes': True}))
    shown = expression_shown(t) or ''
    formula = shown.partition('\nIts nodes, as Designer holds them:')[0]
    check('describe_graph', "a function made by hand calling the library's: as a formula", formula == BY_HAND, t)
    kinds = sorted(re.findall(r'(?m)^\d+ instance:(\S+) @', t))
    check('describe_graph', "a function's nodes: the library function each calls", kinds == KINDS_BY_HAND, str(kinds))
    t = text(await c('describe_graph', {'node_id': nodes['fx'], **graph}))
    check('describe_graph', "an FX-Map's node list: a call by hand", '"patternrotation": "oneminus(0.25)"' in t, t)
    t = text(await c('describe_graph', {'summary': True, **graph}))
    line = line_starting(t, 'library functions')
    check('describe_graph', "summary: the library's functions called, with their files", line == CALLED_BY_HAND, t)

    changes: Json = [{'old': '0.25, p_input', 'new': '0.5, p_input'}]
    if refused(await c('set_function', {'changes': changes, **where})):
        return
    await check_its_text_comes_back(ctx, where, WIDER)
    await maps_are_pythons(ctx, name, [('set_function', WIDER)])


# what the helpers read of each function graph of FILES, and of the files that these call, by definition, as a read gives
# the package's (_Callable): what it calls is named by its definition too
READ = dedent("""
    files, functions = list(%r), {}
    for file in files:
        pkg = _load_library(os.path.join(_library_folder(), file))
        names = _package_functions(pkg)
        definitions = {name: file + _address(fn).removeprefix('pkg://') for name, fn in names.items()}
        for name, fn in names.items():
            r = _resource(fn, pkg, names)
            r['calls'] = [definitions.get(called, called) for called in r['calls']]
            files += {called.partition('.sbs/')[0] + '.sbs' for called in r['calls']}.difference(files)
            functions[definitions[name]] = r
    print('LIBRARY=' + json.dumps({'functions': functions, 'library': _library_folder()}))""")


class _Facts(TypedDict):
    """What the server and Designer must agree on of a library function, with what those it calls do."""

    inputs: list[tuple[str, str]]
    output: str | None
    loops: bool
    rand: bool
    variables: list[str]


def _facts(name: str, functions: Mapping[str, Resource]) -> _Facts | None:
    """Those of the function `name` of `functions`, None when it isn't there."""
    if name not in functions:
        return None
    reached = called_by(name, functions)
    return {
        'inputs': list(functions[name].inputs.items()),
        'output': functions[name].output,
        'loops': any(r.loops for r in reached),
        'rand': any(r.rand for r in reached),
        'variables': sorted({v for r in reached for v in r.variables}),
    }


# the package's own, linear, with the library's name and types, its inputs in another order
OWN_SMOOTHSTEP: ToolArgs = {
    'function': 'smoothstep',
    'inputs': {'x': 'float', 'low': 'float', 'high': 'float'},
    'expression': '(x - low) / (high - low)',
}
CALLS_IT = Case('ramp', "the package's own smoothstep", 'smoothstep($pos.x, 0, 1)', lambda x, y: x)
CALLS_THE_LIBRARYS = Case(
    'ramp', "the library's smoothstep", 'smoothstep(0, 1, $pos.x)', lambda x, y: _smoothstep(0, 1, x)
)
# deletes the function graph smoothstep of the package of the graph %r, as by hand
DELETES_IT = dedent("""
    _package_functions(find_graph(%r).getPackage())['smoothstep'].delete()""")


async def check_a_deleted_functions_text_calls_what_it_names_now(ctx: Ctx) -> None:
    """A node calls a function graph of the package that has a library function's name and types, and that is then
    deleted. describe_graph still shows the text, which compiles, and says that it calls what it names now, as does the
    result of `changes` made in it. Built again, it calls the library's (REVIEW.md SRV-502, SRV-507, SRV-508)."""
    c, graph = ctx.c, 'mcp_selftest_deleted_function'
    calls = "the text calls what it names now, in the package or in Designer's library."
    ops: Ops = [
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': CALLS_IT.name, 'params': GREY},
        *shown_by_output(CALLS_IT.name),
    ]
    nodes = await package_with(ctx, graph, ops, OWN_SMOOTHSTEP)
    if nodes is None:
        return
    where: ToolArgs = {'node_id': nodes[CALLS_IT.name], 'graph': graph}
    if refused(await c('set_function', {**where, 'expression': CALLS_IT.source})):
        return
    wrong = await map_computed(ctx, graph, 'own', CALLS_IT)
    if wrong or refused(await c('execute_designer_code', {'code': ctx.helper_source + DELETES_IT % graph})):
        check('designer facts', "the package's own smoothstep computed, then deleted", False, wrong)
        return
    t = text(await c('describe_graph', where))
    said = expression_shown(t) == CALLS_IT.source and 'Given back, ' + calls in t
    check('describe_graph', "a deleted function's text: it is said to call what it names now", said, t)
    changes: Json = [{'old': CALLS_IT.source, 'new': CALLS_THE_LIBRARYS.source}]
    r = await c('set_function', {**where, 'changes': changes})
    if refused(r):
        return
    said = 'A call in the old nodes found no function graph: ' + calls in text(r)
    check('set_function', 'changes to that text: it is said so too, and why', said, text(r))
    wrong = await map_computed(ctx, graph, 'librarys', CALLS_THE_LIBRARYS)
    check('set_function', "that text built again calls the library's", wrong == '', wrong)


async def check_the_library_functions_read(ctx: Ctx) -> None:
    """What the server reads in Designer's files of each function of FILES is what Designer gives of it: its inputs in
    their order, its types, and, through the functions it calls, whether it holds a loop or a `rand`, and Designer's
    variables it reads. The check loads those packages. A formula loads the file of a function it calls alone."""
    t = text(await ctx.c('execute_designer_code', {'code': ctx.helper_source + READ % (FILES,)}))
    found = line_starting(t, 'LIBRARY=')
    if not found:
        check('designer facts', "reads the library's functions in Designer", False, t[-400:])
        return
    said: _Callable = json.loads(found.removeprefix('LIBRARY='))
    # without those that only the server read, which _callable adds
    designers = {d: r for d, r in _callable(said).items() if d in said['functions']}
    ours = library_functions(said['library'])
    names = {*ours, *(d for d in designers if d.startswith(tuple(file + '/' for file in FILES)))}
    facts = {d: (_facts(d, ours), _facts(d, designers)) for d in names}
    differ = {d: pair for d, pair in facts.items() if pair[0] != pair[1]}
    held = {k: sum(bool(f and f[k]) for f, _ in facts.values()) for k in ('loops', 'rand', 'variables')}
    check(
        'designer facts',
        "the library's functions read in its files: the names, inputs, types, loops, rands and variables Designer gives",
        len(ours) > 200 and all(held.values()) and not differ,
        '%d read, with %s; %d differ: %s' % (len(ours), held, len(differ), differ),
    )


async def check_its_text_comes_back(ctx: Ctx, where: ToolArgs, case: Case) -> None:
    """describe_graph shows the text that the function `where`, `case`'s, was built from, as the one its nodes give."""
    t = text(await ctx.c('describe_graph', {**where, 'parameter': 'perpixel'}))
    whole = expression_shown(t) == dedent(case.source) and 'no longer' not in t
    check('describe_graph', '%s: shows the text it was built from' % case.label, whole, t)


async def check_what_cases_compute_and_say(
    ctx: Ctx, graph: str, cases: list[tuple[Case, list[str]]], inputs: Ops, functions: list[ToolArgs]
) -> None:
    """set_function builds each case in a Pixel Processor of a graph of its own, with the graph inputs of the ops `inputs`
    and after the function graphs `functions`. The lines of its result after the first two, the nodes built and how a
    grey processor shows them, are those given with it. describe_graph shows its text. Every pixel is what Python computes (maps_are_pythons)."""
    c = ctx.c
    if refused(await c('create_graph', {'name': graph, 'size_log2': 4})):
        return
    built = [case for case, _ in cases]
    added: Ops = [{'op': 'add', 'definition': 'pixelprocessor', 'ref': case.name, 'params': GREY} for case in built]
    done = await c('apply_edits', {'ops': [*inputs, *added, *shown_by_outputs(built)], 'graph': graph})
    if refused(done):
        return
    nodes = refs(text(done))
    for function in functions:
        if refused(await c('set_function', {**function, 'graph': graph})):
            return
    for case, lines in cases:
        call: ToolArgs = {'expression': dedent(case.source), 'node_id': nodes[case.name], 'graph': graph}
        result = await c('set_function', call)
        if refused(result):
            return
        said = text(result).splitlines()[2:]
        check('set_function', '%s: names the variables shared' % case.label, said == lines, str(said))
        await check_its_text_comes_back(ctx, {'node_id': nodes[case.name], 'graph': graph}, case)
    await maps_are_pythons(ctx, graph, [('set_function', case) for case in built])


# a sphere of radius 0.25 at CENTRE, its p_input left out: at the caller's `p`
SPHERE = 'library("3d_sdf_sphere", 0.25, float3(0.3, 0.1, 0))'
CENTRE = (0.3, 0.1, 0)
# writes p, the third argument less (0.5, 0.5, 0), then gives its first
OFFSET = 'library("3d_sdf_transform_offset", %s, float3(0.5, 0.5, 0), %s)'
HERE = 'float3($pos, 0)'
SET_P = 'library("3d_sdf_transform_offset", 0.0, p_input=float3($pos, 0))'  # gives 0, and leaves p at the pixel
SCALED = '(%s + 0.25) / 2'  # from 0 to 1, as the maps hold it
FROM_0 = 'library("3d_sdf_sphere", 0.25) + 0.25'  # how far from 0 the variable p is


def _moved(x: float, y: float) -> float:
    """The sphere of SPHERE where OFFSET moves (x, y, 0)."""
    return _sphere((x - 0.5, y - 0.5, 0), CENTRE)


MATERIAL = 'v_color, v_roughness, v_metalness, v_ior and v_id'  # what 3d_sdf_sphere writes
WRITTEN = 'Variables written, which a library function computed later can read: %s.'
READ_BEFORE = (
    '3d_sdf_sphere reads the variable p, as its call leaves out p_input, and nothing in this function writes p before it: '
    'it reads what another function of this node or FX-Map wrote, or 0.'
)
# with a graph input `p`
OVERWRITES = 'Another function of this node or FX-Map that reads the graph input p can get the value written.'
MOVED_LINES = [WRITTEN % ('3d_sdf_transform_offset writes p; 3d_sdf_sphere writes ' + MATERIAL)]
ORDER = [
    (
        Case(
            'nested',
            'a shape given to a transform, its p_input left out: moved, as the transform writes p first',
            SCALED % OFFSET % (SPHERE, HERE),
            lambda x, y: (_moved(x, y) + 0.25) / 2,
        ),
        MOVED_LINES,
    ),
    (
        Case(
            'own_p',
            'a shape given its p_input: not moved',
            SCALED % OFFSET % (SPHERE[:-1] + ', %s)' % HERE, HERE),
            lambda x, y: (_sphere((x, y, 0), CENTRE) + 0.25) / 2,
        ),
        MOVED_LINES,
    ),
    (
        Case(
            'bound',
            'a shape bound to a name that only the transform reads: moved',
            """
            shape = %s
            %s
            """
            % (SPHERE, SCALED % OFFSET % ('shape', HERE)),
            lambda x, y: (_moved(x, y) + 0.25) / 2,
        ),
        MOVED_LINES,
    ),
    (
        Case(
            'in_order',
            'the same in a function holding a loop, computed where it is bound: at the p set before it',
            """
            start = %s
            shape = %s
            n = 0.0
            for i in range(3):
                n = n + 0.05
            %s + n + start
            """
            % (SET_P, SPHERE, SCALED % OFFSET % ('shape', HERE)),
            lambda x, y: (_sphere((x, y, 0), CENTRE) + 0.25) / 2 + 0.15,
        ),
        MOVED_LINES,
    ),
    (
        Case(
            'read_first',
            'a shape read before the transform too, computed once: at the p set before it in both',
            """
            shape = %s
            %s + shape * 0.25 + 0.1 + %s
            """
            % (SPHERE, SET_P, SCALED % OFFSET % ('shape', HERE)),
            lambda x, y: _sphere((x, y, 0), CENTRE) * 0.75 + 0.225,
        ),
        MOVED_LINES,
    ),
    (
        Case(
            'after',
            'a shape after the transform given its p_input: at the p it left',
            '(%s + library("3d_sdf_sphere", 0.25) + 0.5) / 4' % OFFSET % (SPHERE, HERE),
            lambda x, y: (_moved(x, y) + _sphere((x - 0.5, y - 0.5, 0)) + 0.5) / 4,
        ),
        MOVED_LINES,
    ),
    (
        Case(
            'put_back',
            'a shape after the transform given no p_input: at the p set before it',
            '%s + (library("3d_sdf_transform_offset", %s, float3(0.5, 0.5, 0)) + library("3d_sdf_sphere", 0.25) + 0.5) / 4'
            % (SET_P, SPHERE),
            lambda x, y: (_moved(x, y) + _sphere((x, y, 0)) + 0.5) / 4,
        ),
        MOVED_LINES,
    ),
    (
        Case(
            'unset',
            'a shape given no p_input in a function that sets no p: at 0',
            SCALED % SPHERE,
            lambda x, y: (_sphere((0, 0, 0), CENTRE) + 0.25) / 2,
        ),
        [READ_BEFORE, WRITTEN % ('3d_sdf_sphere writes ' + MATERIAL)],
    ),
]


async def check_a_library_function_computes_its_argument_after_it_writes(ctx: Ctx) -> None:
    """3d_sdf_transform_offset writes `p`, its caller's variable, then reads the shape given to it. A shape that leaves
    out its p_input reads that p, so it is moved. One computed before the transform reads the p set before it. One after
    it reads the p the transform leaves: moved, or the one set before, which it puts back when it was given no p_input.
    A p that nothing sets reads 0. set_function's result names what is written, and by which function, and what is read
    with nothing written before it."""
    await check_what_cases_compute_and_say(ctx, 'mcp_selftest_library_order', ORDER, [], [])


P = (0.7, 0.2, 0.1)  # the graph input `p`
INPUT_P: Ops = [{'op': 'add_input', 'input_id': 'p', 'type': 'float3', 'default': list(P)}]
FROM_P = _sphere((P[0] - 0.5, P[1] - 0.5, P[2]), CENTRE)  # what OFFSET gives of SPHERE from there
NAMED_P = [
    (
        Case(
            'after',
            "a graph input `p` read after a library function wrote p: the input's value",
            '(%s + p.x) / 4' % OFFSET % (SPHERE, HERE),
            lambda x, y: (_moved(x, y) + P[0]) / 4,
        ),
        [*MOVED_LINES, OVERWRITES],
    ),
    (
        Case(
            'argument',
            'a graph input `p` given to the function that writes p, and read after it',
            '(%s + p.x) / 4' % OFFSET % (SPHERE, 'p'),
            lambda x, y: (FROM_P + P[0]) / 4,
        ),
        [*MOVED_LINES, OVERWRITES],
    ),
    (
        Case(
            'through',
            'a graph input `p` given to a function graph of the package that calls it',
            '(mcp_moved(p) + p.x) / 4',
            lambda x, y: (FROM_P + P[0]) / 4,
        ),
        [WRITTEN % ('mcp_moved writes p, ' + MATERIAL), OVERWRITES],
    ),
    (
        Case(
            'after_a_loop',
            'a graph input `p` read after a loop, itself after the call that writes p',
            """
            moved = %s
            total = 0.0
            for i in range(3):
                total = total + moved
            (total + p.x + 1) / 8
            """
            % OFFSET
            % (SPHERE, HERE),
            lambda x, y: (3 * _moved(x, y) + P[0] + 1) / 8,
        ),
        [*MOVED_LINES, OVERWRITES],
    ),
    (
        Case(
            'own_input',
            "a function graph's own input `p`",
            'mcp_own_p(float3($pos, 0)) / 4',
            lambda x, y: (_moved(x, y) + x) / 4,
        ),
        [WRITTEN % ('mcp_own_p writes p, ' + MATERIAL), OVERWRITES],
    ),
    (
        Case(
            'unseen',
            'a shape given no p_input in a function graph of an input `p`: at 0, not at the input',
            'mcp_unseen(float3($pos, 0)) / 4',
            lambda x, y: x / 4,
        ),
        [WRITTEN % ('mcp_unseen writes ' + MATERIAL)],
    ),
]


async def check_a_library_function_writes_a_graph_inputs_name(ctx: Ctx) -> None:
    """A library function that writes `p` leaves the graph input `p` as it was for the formula, wherever it is read:
    after the call, in it, through a function graph of the package and after a loop. A function graph's own input `p` too,
    which a library function that it calls doesn't read as the variable `p`."""
    functions: list[ToolArgs] = [
        {'function': 'mcp_moved', 'inputs': {'at': 'float3'}, 'expression': OFFSET % (SPHERE, 'at')},
        {'function': 'mcp_own_p', 'inputs': {'p': 'float3'}, 'expression': '%s + p.x' % OFFSET % (SPHERE, 'p')},
        {'function': 'mcp_unseen', 'inputs': {'p': 'float3'}, 'expression': FROM_0 + ' + p.x'},
    ]
    await check_what_cases_compute_and_say(ctx, 'mcp_selftest_library_names', NAMED_P, INPUT_P, functions)


async def check_a_changed_function_graph_writes_a_graph_inputs_name(ctx: Ctx) -> None:
    """A function graph is changed to call a library function that writes `p`. The functions calling it were built when
    it wrote nothing, so they read the graph input `p` in place: after the call it gives the moved p, and in the call's
    arguments another value than its own. set_function's result names them. Given again, they read the input's value."""
    c, graph = ctx.c, {'graph': 'mcp_selftest_library_changed'}
    if refused(await c('create_graph', {'name': graph['graph'], 'size_log2': 4})):
        return
    callers = {'after': '(mcp_changed(float3($pos, 0)) + p.x) / 4', 'argument': 'mcp_changed(p)'}
    added: Ops = [{'op': 'add', 'definition': 'pixelprocessor', 'ref': name, 'params': GREY} for name in callers]
    done = await c('apply_edits', {'ops': [*INPUT_P, *added], **graph})
    if refused(done):
        return
    nodes = refs(text(done))
    calls: list[ToolArgs] = [{'expression': callers[name], 'node_id': nodes[name], **graph} for name in callers]
    changed: ToolArgs = {'function': 'mcp_changed', 'inputs': {'at': 'float3'}, **graph}
    for call in [{'expression': 'at.x', **changed}, *calls]:
        if refused(await c('set_function', call)):
            return

    async def values() -> tuple[float, float]:
        """What `after` and `argument` give at the pixel (5, 9)."""
        point: list[Json] = [[5, 9]]
        read = [text(await c('node_stats', {'node_id': nodes[name], 'points': point, **graph})) for name in callers]
        after, argument = (pixel_values(t).get((5, 9), [math.nan])[0] for t in read)
        return after, argument

    x, _ = at(5, 9, SIZE)
    own = (x + P[0]) / 4, P[0]
    before = await values()
    now = await c('set_function', {'expression': 'library("3d_sdf_transform_offset", at.x, p_input=at)', **changed})
    if refused(now):
        return
    line = line_starting(text(now), 'mcp_changed now writes p, and ')
    named = all('%s.perpixel' % node in line for node in nodes.values()) and line.endswith(
        ' call it. Read there, the graph input p can give the value written.'
    )
    check('set_function', 'names the callers of a function graph that now writes a variable', named, text(now))
    after, argument = await values()
    check(
        'designer facts',
        'a graph input `p` read after a call that writes p, in a function built before it did, gives the p written',
        near(list(before), list(own)) and near([after], [x / 2]) and abs(argument - P[0]) > 0.1,
        'before %s, then %s' % (before, (after, argument)),
    )
    for call in calls:
        if refused(await c('set_function', call)):
            return
    again = await values()
    check(
        'set_function',
        "a caller given again reads the graph input's own value",
        near(list(again), list(own)),
        str(again),
    )


# gives 0.6, and leaves p at 0.9, 0.9, 0
SETTER = 'library("3d_sdf_transform_offset", 0.6, p_input=float3(0.9, 0.9, 0))'
SETS_P = [WRITTEN % '3d_sdf_transform_offset writes p', OVERWRITES]


async def check_a_nodes_other_functions_read_what_one_wrote(ctx: Ctx) -> None:
    """The functions of one node's parameters share the variables that a library function writes, and so do those of an
    FX-Map's nodes. After the one that writes `p`, another reads that p in the place of the graph input `p`, and a shape
    given no p_input is at that p: on an hsl's luminosity after its saturation, on a quadrant's patternsize after its
    opacity, and on a child's opacity after its parent's. The results say so. In an FX-Map they go downward only: a child
    that writes `p` changes it for none of its siblings (REVIEW.md SRV-511)."""
    c, graph = ctx.c, {'graph': 'mcp_selftest_library_elsewhere'}
    if refused(await c('create_graph', {'name': graph['graph'], 'size_log2': 4})):
        return
    colour: dict[str, Json] = {'outputcolor': [0.5, 0.3, 0.2, 1]}
    ops: Ops = [
        {'op': 'add_input', 'input_id': 'p', 'type': 'float3', 'default': [0.2, 0.4, 0.6]},
        {'op': 'add', 'definition': 'uniform', 'ref': 'colour', 'params': colour},
        {'op': 'add', 'definition': 'fxmaps', 'ref': 'fx_map', 'params': GREY},
    ]
    readers = {
        'input': ('p.x', []),
        'shape': ('(%s) / 2' % FROM_0, [READ_BEFORE, WRITTEN % ('3d_sdf_sphere writes ' + MATERIAL)]),
    }
    for name in readers:
        ops.append({'op': 'add', 'definition': 'hsl', 'ref': name})
        ops.append({'op': 'connect', 'from': 'colour', 'to': name, 'input': 'input1'})
    done = await c('apply_edits', {'ops': ops, **graph})
    if refused(done):
        return
    nodes = refs(text(done))
    middle: list[Json] = [[8, 8]]
    for name, (reader, lines) in readers.items():
        for parameter, source, want in (('saturation', SETTER, SETS_P), ('luminosity', reader, lines)):
            call: ToolArgs = {'node_id': nodes[name], 'parameter': parameter, 'expression': source, **graph}
            result = await c('set_function', call)
            if refused(result):
                return
            said = text(result).splitlines()[1:]
            check('set_function', '%s on hsl: names the variables shared' % parameter, said == want, str(said))
        t = text(await c('node_stats', {'node_id': nodes[name], 'points': middle, **graph}))
        # 0.2, the input's, or the 0 of a p that nothing wrote darkens the colour, and what p was written lightens it
        red = pixel_values(t).get((8, 8), [0])[0]
        check('designer facts', "an hsl's luminosity reads the p its saturation wrote: %s" % name, red > 0.8, t)
    # two readers, one on each side of the writer, whatever order Designer computes them in
    reading: dict[str, Json] = {
        'type': 'quadrant',
        'patterntype': 'square',
        'patternsize': [0.5, 0.5],
        'functions': {'opacity': 'float4(0, 0, 0, (%s) / 2)' % FROM_0},
    }
    writes = SETTER.replace('0.9, 0.9', '0.3, 0.4')
    fx_map: dict[str, Json] = {
        'root': 'parent',
        'nodes': {
            'parent': {
                'type': 'quadrant',
                'patterntype': 'square',
                'top_left': 'child',
                'top_right': 'writer',
                'bottom_left': 'sibling',
                'functions': {'opacity': 'float4(0, 0, 0, %s)' % SETTER, 'patternsize': 'float2(p.x / 4, p.x)'},
            },
            'child': reading,
            'writer': {**reading, 'functions': {'opacity': 'float4(0, 0, 0, %s)' % writes}},
            'sibling': reading,
        },
    }
    result = await c('set_fx_map', {'node_id': nodes['fx_map'], 'fx_map': fx_map, **graph})
    if refused(result):
        return
    said = [line for line in text(result).splitlines() if '.opacity: ' in line or '.patternsize: ' in line]
    told = {'parent': SETS_P, 'child': readers['shape'][1], 'writer': SETS_P, 'sibling': readers['shape'][1]}
    lines = ['%s.opacity: %s' % (name, line) for name, its_lines in told.items() for line in its_lines]
    check('set_fx_map', 'names the variables shared', said == lines, text(result))
    # near the end of the parent's height, 0.9 of the image's, where 0.2 ends far sooner; and the middle of each child.
    # Each draws half its opacity (fx_maps/checks.py, check_what_an_fx_map_draws)
    points: list[Json] = [[8, 2], [4, 4], [12, 4], [4, 12]]
    t = text(await c('node_stats', {'node_id': nodes['fx_map'], 'points': points, **graph}))
    got = pixel_values(t)
    drawn = near(got.get((8, 2)), [0.6 / 2]) and near(got.get((4, 4)), [math.hypot(0.9, 0.9) / 4])
    check('designer facts', "an FX-Map's functions read the p that one computed before them wrote", drawn, t)
    # it reads the parent's p, as the child does above, not (0.3, 0.4, 0)
    apart = near(got.get((12, 4)), [0.6 / 2]) and near(got.get((4, 12)), [math.hypot(0.9, 0.9) / 4])
    check('designer facts', "an FX-Map's node doesn't read the p that its sibling wrote", apart, t)
