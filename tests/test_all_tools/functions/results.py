"""What functions' set_function checks (checks.py) expect and read: the result's first line, the pixels Python computes
for the normal map they build and for $pos, the pixels node_stats reads, the expression describe_graph shows of a
function, and a function read back through the sd API (read_nodes, read_lines, read_function); and the Pixel Processor
a check builds, to call function graphs from or to sample images. How close a pixel must be, and describe_graph of the
graph's nodes: common.py (near, described)."""

import ctypes
import math
import re
from textwrap import dedent

from mcp.types import CallToolResult

from function_compiler import (
    Constant,
    ExpressionError,
    Function,
    Kind,
    Node,
    Resource,
    compile_expression,
    image_input,
)
from function_text import same_function
from test_all_tools.common import Ctx, Json, Ops, near, pixel_values, refs, text
from test_all_tools.functions.parsing import ReadBack, ReadNode

# parameters of Designer's nodes as the tools' lines name them, with the label the user sees; one read from its identifier
# has none
OPACITY, COLOUR_MODE = 'opacitymult (label "Opacity")', 'colorswitch (label "Color mode")'
PER_PIXEL, VALUE_FUNCTION = 'perpixel (label "Per pixel function")', 'function (label "Value processor function")'
QUADRANT_OPACITY = 'opacity (label "Color / luminosity")'  # of a node inside an FX-Map

POINTS = [[0, 0], [3, 3], [5, 2]]  # pixels of the 8 px Pixel Processor: Z is 0, 0.98 and 0.85 there


def built(
    node: str,
    expression: str,
    parameter: str = 'perpixel',
    inputs: dict[str, str] | None = None,
    before: str = '',
    functions: dict[str, Resource] | None = None,
    images: bool = False,
) -> str:
    """set_function's first line for `expression` built on `node`'s `parameter`, replacing the function of the
    expression `before`, if given, of the same `inputs`, and calling the function graphs `functions`; `images` whether
    the node is a processor, which has input images to sample. Each expression compiles as set_function compiles it
    there, of the parameter's kind: a Pixel Processor's perpixel, a Value Processor's function, or another
    parameter's."""
    kind: Kind = 'perpixel' if parameter == 'perpixel' else 'function' if parameter == 'function' else 'parameter'
    function = compile_expression(expression, inputs or {}, functions, images=images, kind=kind)
    replaced = compile_expression(before, inputs or {}, images=images, kind=kind) if before else None
    named = {'perpixel': PER_PIXEL, 'function': VALUE_FUNCTION, 'opacitymult': OPACITY}.get(parameter, parameter)
    return '%s.%s: %s' % (node, named, outcome(function, replaced))


def function_built(
    name: str, inputs: dict[str, str], expression: str, before: tuple[str, dict[str, str]] | None = None
) -> tuple[str, str]:
    """set_function's first line for the function graph `name` with `inputs`, built of `expression`, calling no other
    function graph: what it starts with, and what it ends with. Between them, a new one's line names the package it was
    made in. `before` is the expression it replaced and its inputs (REVIEW.md TST-737)."""
    where = '%s(%s)' % (name, ', '.join('%s %s' % pair for pair in inputs.items()))
    function = compile_expression(expression, inputs, defining=name, images=True)
    replaced = compile_expression(before[0], before[1], defining=name, images=True) if before else None
    return where, ': ' + outcome(function, replaced)


def outcome(function: Function, replaced: Function | None) -> str:
    """What set_function's first line says after the place it built `function`, replacing the nodes of `replaced`."""
    said = 'built %s, its output a %s' % (counted(function['nodes'], 'function node'), function['type'])
    return said + ('; deleted the %s it replaced' % counted(replaced['nodes'], 'node') if replaced else '')


def counted(items: list[Node], what: str) -> str:
    """'1 node', '3 nodes', as set_function says them."""
    return '%d %s%s' % (len(items), what, '' if len(items) == 1 else 's')


def normal(x: int, y: int) -> list[float]:
    """The normal map's R, G, B and A at pixel (x, y) of the 8 px Pixel Processor, as Python computes them: x and y are
    $pos, the pixel's centre over the size, and Z is rebuilt from them taken from -1 to 1."""
    px, py = at(x, y)
    nx, ny = px * 2 - 1, py * 2 - 1
    return [px, py, math.sqrt(max(0.0, 1 - nx * nx - ny * ny)), 1.0]


def all_near(got: dict[tuple[int, int], list[float]], want: dict[tuple[int, int], list[float]]) -> bool:
    """Whether every pixel wanted was read, near its values; never with none wanted, such as a baseline read that failed
    (REVIEW.md TST-722)."""
    return bool(want) and all(near(got.get(p), w) for p, w in want.items())


async def pixels(ctx: Ctx, node: str, points: list[list[int]] = POINTS) -> dict[tuple[int, int], list[float]]:
    """`node`'s values at `points`, read with node_stats: {(x, y): [R, G, B, A]}, or [L] for a grayscale one."""
    return pixel_values(text(await ctx.c('node_stats', {'node_id': node, 'points': points, **ctx.G})))


async def pixel_at(ctx: Ctx, node: str) -> list[float] | None:
    """`node`'s values at pixel (0, 0), as pixels reads them, or None if none were read."""
    return (await pixels(ctx, node)).get((0, 0))


# forget_the_text's, of `graph`, `function`, `node` and `parameter` (designer_helpers/kept_text.py)
FORGET_THE_TEXT = dedent("""
    g = find_graph(%r)
    function, node_id, parameter = %r, %r, %r
    fg = _function_graph(g, function)[1] if function else _driving_graph(*_function_parameter(g, node_id, parameter)[:2])
    for kept in _text_comments(fg):
        fg.deleteGraphObject(kept)""")


async def forget_the_text(
    ctx: Ctx,
    function: str | None = None,
    node: str | None = None,
    parameter: str | None = None,
    graph: str | None = None,
) -> CallToolResult:
    """Deletes the text kept in the function graph `function`, or in `node`'s function on `parameter`, a processor's own
    when None, in `graph`, the category's when None. describe_graph then writes the text from the nodes, as for a function made by hand (REVIEW.md TST-1432)."""
    code = ctx.helper_source + FORGET_THE_TEXT % (graph or ctx.G['graph'], function, node, parameter)
    return await ctx.c('execute_designer_code', {'code': code})


async def sampler(ctx: Ctx, sources: list[str], size_log2: int | None = None) -> dict[str, str]:
    """A Pixel Processor feeding an output, `sources` connected into its input images in order (input, input:1...), of
    2^size_log2 px if given, else the graph's: {'pp': its id, 'out': the output's}."""
    sized: dict[str, Json] = {'params': {'$outputsize': [size_log2, size_log2]}} if size_log2 is not None else {}
    inputs: Ops = [{'op': 'connect', 'from': s, 'to': 'pp', 'input': image_input(k)} for k, s in enumerate(sources)]
    ops: Ops = [
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': 'pp', **sized},
        {'op': 'add', 'definition': 'output', 'ref': 'out'},
        {'op': 'connect', 'from': 'pp', 'to': 'out', 'input': 'inputNodeOutput'},
        *inputs,
    ]
    return refs(text(await ctx.c('apply_edits', {'ops': ops, **ctx.G})))


def differing(t: str, expected: str) -> str:
    """What a check comparing `t` with `expected` prints: the first line of `t` that differs from the line in its place,
    else its last line, past what check() keeps of a long result's head (REVIEW.md TST-747)."""
    got = t.splitlines()
    return next((g for g, w in zip(got, expected.splitlines(), strict=False) if g != w), got[-1] if got else '')


def nothing(node: str, image: str, before: str = '') -> str:
    """What set_function says of `node`'s input image `image` sampled with nothing connected (GUIDE.md, Sampling an
    image), the inputs `before` it to connect first, if any, such as 'input to input:1'."""
    order = ', and into %s before it, in order' % before if before else ''
    return (
        '%s.%s has nothing connected: sampling it reads (0, 0, 0, 0) until an image is connected into it%s '
        "(apply_edits' connect)." % (node, image, order)
    )


def at(x: int, y: int, size: int = 8) -> tuple[float, float]:
    """$pos at pixel (x, y) of a Pixel Processor of `size` px: the pixel's centre over the size."""
    return (x + 0.5) / size, (y + 0.5) / size


def _kept(constant: Constant | None) -> Constant | None:
    """A compiled constant as the sd API reads it back: each float rounded to the 32 bits of ctypes' c_float, which
    its get() reads a float, float2 to float4 in."""
    if isinstance(constant, float):
        return ctypes.c_float(constant).value
    if isinstance(constant, tuple) and all(isinstance(v, float) for v in constant):
        return tuple(ctypes.c_float(v).value for v in constant)
    return constant


def stored(function: Function) -> list[Node]:
    """`function`'s nodes as a read of them gives them back (read_nodes): their floats rounded to 32 bits."""
    return [{**n, 'constant': _kept(n['constant'])} for n in function['nodes']]


def nodes_differ(read: list[Node], built: list[Node]) -> str:
    """How the nodes `read` back differ from those `built`, short enough for a check's line: '' when they don't, else
    the first position where they differ and each field differing there, read then built, or else their counts
    (REVIEW.md TST-1139)."""
    for k, (a, b) in enumerate(zip(read, built, strict=False)):
        fields: dict[str, tuple[object, object]] = {
            'definition': (a['definition'], b['definition']),
            'type': (a['type'], b['type']),
            'constant': (a['constant'], b['constant']),
            'inputs': (a['inputs'], b['inputs']),
        }
        differing = ['%s %r read, %r built' % (name, x, y) for name, (x, y) in fields.items() if x != y]
        if differing:
            return 'node %d: %s' % (k, '; '.join(differing))
    return '' if len(read) == len(built) else '%d read, %d built' % (len(read), len(built))


def read_nodes(read: ReadBack) -> list[Node]:
    """The nodes read back, in Node's shape and getNodes()'s order: the definition without `sbs::function::`, the
    output's types, the constant (_read_constant), and each connected input's source by its place."""
    return [
        {
            'definition': _short(n),
            'type': ','.join(n['types']),
            'constant': _read_constant(n),
            'inputs': {i: place for i, (place, _) in n['inputs'].items()},
        }
        for n in read['nodes']
    ]


def _read_constant(n: ReadNode) -> Constant | None:
    """A node's constant read back, as Node holds it: an instance's is the identifier of the function graph it
    references, and a vector's components a tuple."""
    if n['resource']:
        return n['resource'][0]
    constant = n['constant']
    return tuple(constant) if isinstance(constant, list) else constant


def read_lines(read: ReadBack) -> str:
    """The lines expect() reads of a function read back, `label | what it read`, each node labelled by its definition
    without `sbs::function::`:
    - each node holding a `__constant__`: the class of its value, and the value;
    - each instance node: whether it holds a `__constant__`, the identifier and URL of the resource it references (the
      URL's number masked, as it changes with the package), and its connectable inputs;
    - each of the package's function graphs: its inputs;
    - the output nodes, and the outputs the connections come from."""
    lines = []
    for n in read['nodes']:
        if n['held'] is not None:
            lines.append('%s | %s %r' % (_short(n), n['held'], n['constant']))
        if n['resource'] is not None:
            identifier, url = n['resource']
            lines.append(
                '%s | __constant__ %s | resource %s %s | connectors %s'
                % (_short(n), n['held'], identifier, re.sub(r'=\d+$', '=<n>', url), ', '.join(n['connectors']))
            )
    lines += ["%s's inputs | %s" % (name, ', '.join(ids)) for name, ids in read['functions'].items()]
    outputs = [read['nodes'][i] for i in read['outputs']]
    lines.append('output | %s' % ', '.join('%s -> %s' % (_short(n), ','.join(n['types'])) for n in outputs))
    sources = sorted({output for n in read['nodes'] for _, output in n['inputs'].values()})
    lines.append('connections from | %s' % ', '.join(sources))
    return '\n'.join(lines)


def _short(n: ReadNode) -> str:
    """A node's definition without `sbs::function::`."""
    return n['definition'].removeprefix('sbs::function::')


EXPRESSION = "as set_function's expression:"  # the line before the expression describe_graph shows of a function


def expression_shown(t: str) -> str | None:
    """The expression describe_graph's text `t` shows of a function: the lines after EXPRESSION, None without it."""
    _, found, shown = t.partition('\n%s\n' % EXPRESSION)
    return shown if found else None


def expression_differs(
    t: str,
    expression: str,
    inputs: dict[str, str] | None = None,
    functions: dict[str, Resource] | None = None,
    defining: str | None = None,
    images: bool = False,
    kind: Kind | None = None,
) -> str:
    """How the expression describe_graph's text `t` shows of a function differs from `expression`, the one set_function
    built it from: '' when both compile, as set_function compiles them with these arguments, to the same nodes
    (same_function); else what is wrong, short enough for a check's line. With no text kept, describe_graph writes a
    function's normal form (function_shown.normalized), so a node more than compiled shows only in its first line's count, and in
    the line saying what setting the text back changes, which that count implies (REVIEW.md TST-1147)."""
    shown = expression_shown(t)
    if shown is None:
        return 'no expression shown: %s' % t[:200]
    built = compile_expression(expression, inputs or {}, functions, defining, images, kind)
    count = re.search(r': (\d+) nodes?, output node ', t)
    if count is None or int(count.group(1)) != len(built['nodes']):
        return '%d nodes built: %s' % (len(built['nodes']), t[:200])
    try:
        again = compile_expression(shown, inputs or {}, functions, defining, images, kind)
    except ExpressionError as e:
        return '%r: %s' % (shown, e)
    return '' if same_function(again, built) else '%r compiles to other nodes' % shown


def output_node(t: str) -> str:
    """The id of the output node describe_graph's first line names of a function, '' when it names none."""
    found = re.search(r'output node (\d+) ', t)
    return found.group(1) if found else ''


def read_function(read: ReadBack) -> Function:
    """The function read back, as compiled (read_nodes), its first output node the output. Its samples and variables
    are left empty: same_function compares the nodes alone."""
    nodes, output = read_nodes(read), read['outputs'][0]
    return {
        'type': nodes[output]['type'],
        'nodes': nodes,
        'output': output,
        'samples': [],
        'variables': [],
        'text': None,
    }
