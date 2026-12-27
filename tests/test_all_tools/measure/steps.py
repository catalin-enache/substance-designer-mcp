"""What the measure checks of node_stats' `steps` read (ROADMAP item 146): the functions, the nodes holding them, and the
numbers node_stats prints. Each step is compared, bit for bit over every pixel, with the same value given by a function
that outputs it. All is read at 32-bit float, where node_stats prints two values alike only when they are equal."""

import re
from textwrap import dedent
from typing import NamedTuple

from project_constants import Json
from test_all_tools.common import (
    Ctx,
    Ops,
    ToolArgs,
    refs,
    refused,
    shown_by_output,
    text,
)

SIDE = 32
PIXELS: list[list[int]] = [[x, y] for y in range(SIDE) for x in range(SIDE)]
# what the nodes that give a value directly are read with: every number a 32-bit float holds, in four channels
PRECISE: dict[str, Json] = {'colorswitch': True, '$format': 'hdr_high_precision', '$outputsize': [5, 5]}
# as a mask is made, and stored at 8 bits
GREY: dict[str, Json] = {'colorswitch': False, '$outputsize': [5, 5]}
# grey at 32-bit float; and with draws of its own, which a copy that lost the seed wouldn't make
PRECISE_GREY: dict[str, Json] = {**PRECISE, 'colorswitch': False}
SEEDED: dict[str, Json] = {**PRECISE_GREY, '$randomseed': 7}


class Case(NamedTuple):
    """A function, and for each step read the float4 that gives it, written after the same statements in place of the
    result. For a step at a pass, a comment ends the body of each loop, the outer one's counter `i` and the inner one's
    `j`. A step that `rand` reaches has none, as another function draws other values: the function's own result then
    holds the steps, `in_result`, one after the other. `params` are its node's."""

    source: str
    steps: dict[str, str]
    in_result: tuple[str, ...] = ()
    params: dict[str, Json] = GREY

    @property
    def lines(self) -> list[str]:
        return dedent(self.source).strip().splitlines()

    def giving(self, step: str) -> str:
        """The function that outputs `step`: at a pass, `t@1,2`, it keeps the value where that loop's body ends."""
        value, statements = self.steps[step], self.lines[:-1]
        _, at, passes = step.partition('@')
        if not at:
            return '\n'.join([*statements, value])
        counters = dict(zip('ij', passes.split(','), strict=False))
        there = ' and '.join('%s == %s' % counted for counted in counters.items())
        kept = 'seen = %s if %s else seen' % (value, there)
        body = [line.replace('# end of %s' % max(counters), kept) for line in statements]
        return '\n'.join(['seen = float4(0, 0, 0, 0)', *body, 'seen'])


# function graphs of the package: among them, one draws twice, and one draws in a loop and gives a vector
CALLED = {
    'mcp_picked': ('x if c else 0.0', {'x': 'float', 'c': 'bool'}),
    'mcp_pair': ('float2(rand(x), rand(1.0))', {'x': 'float'}),
    'mcp_swapped': ('v.yx', {'v': 'float2'}),
    'mcp_drawn': ('rand(x) + rand(x) * 2.0', {'x': 'float'}),
    'mcp_drawn_in_a_loop': (
        dedent("""\
            s = float2(0, 0)
            for i in range(3):
                s = s * 0.5 + float2(rand(x), rand(1))
            s"""),
        {'x': 'float'},
    ),
}
CASES = {
    # eleven steps of 23 numbers, more than one read holds
    'each number type and bool, below 0, above 1, infinite and NaN, no loop': Case(
        """
        a = sin($pos.x * 37.1) * 1.7
        p = float2(a, $pos.y * 0.3) * 0.7
        q = float3(p, a * a) + p.xyx / 3
        r = float4(q, exp(a))
        k = int($pos.x * 64) * 3
        m = int3(k, int($pos.y * 64), 7)
        o = int2(k, 5)
        u = int4(m, k)
        far = $pos.x > $pos.y
        big = a / ($pos.x - $pos.x)
        none = big - big
        low = 0.5 if big > none else 0.25
        r * low + float4(p, float(k + m.y + o.x + u.w), 1.0 if far else 0.0)
        """,
        {
            'a': 'float4(a, 0, 0, 1)',
            'p': 'float4(p, 0, 1)',
            'q': 'float4(q, 1)',
            'r': 'r',
            'k': 'float4(float(k), 0, 0, 1)',
            'm': 'float4(float3(m), 1)',
            'o': 'float4(float2(o), 0, 1)',
            'u': 'float4(u)',
            'far': 'float4(1.0 if far else 0.0, 0, 0, 1)',
            'big': 'float4(big, 0, 0, 1)',
            'none': 'float4(none, 0, 0, 1)',
        },
    ),
    'a function holding loops, one in the other': Case(
        """
        best = 9.0
        which = 0
        row = float3(0, 0, 0)
        k = $pos * 3.3
        half = 0.5
        for i in range(12):
            d = length($pos - float2(float(i) / 12, sin(float(i))))
            which = i if d < best else which
            best = min(best, d)
            for j in range(3):
                row = row + float3(d, k * float(j)) * half
        near = best < 0.1
        row.x * 0.1 + best + float(which) + (1.0 if near else 0.0)
        """,
        {
            'best': 'float4(best, 0, 0, 1)',
            'which': 'float4(float(which), 0, 0, 1)',
            'row': 'float4(row, 1)',
            'k': 'float4(k, 0, 1)',
            'half': 'float4(half, 0, 0, 1)',
            'near': 'float4(1.0 if near else 0.0, 0, 0, 1)',
        },
    ),
    'steps at the passes of a loop, of each type, beside others': Case(
        """
        h = $pos * 3.3
        k = 0.25
        total = 0.0
        which = 0
        for i in range(4):
            w = [0.2, h.x, k, sin(h.y)]
            t = w[i] * h.y + float(i) * 0.37
            u = float2(t, h.x) * 1.7
            v = float3(u, t * t) / 3
            q = float4(v, exp(t * 0.1))
            n = int(t * 64) * 3
            p = int2(n, i) + 5
            m = int3(p, int(h.x * 64))
            o = int4(m, n)
            far = t > total
            half = 0.5
            total = total * half + q.w * v.z if far else total + t * 0.3
            which = which + m.y + o.w
            total = total * 0.9 + u.y * 0.01
            # end of i
        total + float(which) * 0.001
        """,
        {
            't@0': 'float4(t, 0, 0, 1)',
            'total': 'float4(total, 0, 0, 1)',
            't@3': 'float4(t, 0, 0, 1)',
            'u@0': 'float4(u, 0, 1)',
            'k': 'float4(k, 0, 0, 1)',
            'v@2': 'float4(v, 1)',
            'q@3': 'q',
            'n@1': 'float4(float(n), 0, 0, 1)',
            'p@3': 'float4(float2(p), 0, 1)',
            'm@2': 'float4(float3(m), 1)',
            'o@1': 'float4(o)',
            'far@2': 'float4(1.0 if far else 0.0, 0, 0, 1)',
            'half@1': 'float4(half, 0, 0, 1)',
            'total@0': 'float4(total, 0, 0, 1)',
            'total@2': 'float4(total, 0, 0, 1)',
            'which@3': 'float4(float(which), 0, 0, 1)',
            'i@2': 'float4(float(i), 0, 0, 1)',
        },
    ),
    'steps at the passes of nested loops': Case(
        """
        x = $pos.x
        row = float2(0, 0)
        for i in range(3):
            u = x * 1.3 + float(i)
            for j in range(4):
                t = u * $pos.y + float(j) * 0.37
                u = u * 0.9 + t * 0.1
                row = row * 0.7 + float2(t, u)
                # end of j
            x = x * 0.5 + u
            # end of i
        x + row.x * row.y
        """,
        {
            't@0,0': 'float4(t, 0, 0, 1)',
            't@2,3': 'float4(t, 0, 0, 1)',
            't@1,2': 'float4(t, 0, 0, 1)',
            'u@1,0': 'float4(u, 0, 0, 1)',
            'u@1': 'float4(u, 0, 0, 1)',
            'row@0': 'float4(row, 0, 1)',
            'row@2,3': 'float4(row, 0, 1)',
            'row': 'float4(row, 0, 1)',
            'x@1': 'float4(x, 0, 0, 1)',
            'x@2': 'float4(x, 0, 0, 1)',
        },
    ),
    'rand in a loop, one on a side of a condition, and after it, the steps at passes': Case(
        """
        a = rand(1)
        total = 0.0
        first = 0.0
        last = 0.0
        for i in range(5):
            t = rand(1) * a
            side = rand(1) if $pos.x > 0.5 else 0.25
            total = total * 0.5 + t - rand(2) * side
            first = t if i == 0 else first
            last = side if i == 4 else last
        b = rand(1)
        float4(first, last, total, b)
        """,
        {},
        in_result=('t@0', 'side@4', 'total', 'b'),
        params=PRECISE,
    ),
    'rand in nested loops, one of a function graph called, the steps at passes': Case(
        """
        total = 0.0
        one = 0.0
        other = 0.0
        middle = 0.0
        for i in range(2):
            u = rand(1)
            for j in range(3):
                t = mcp_drawn(u) if rand(1) > 0.5 else rand(2)
                total = total + t
                one = t if i == 1 and j == 2 else one
                middle = total if i == 0 and j == 1 else middle
            other = u if i == 0 else other
        float4(one, other, middle, total + rand(1))
        """,
        {},
        in_result=('t@1,2', 'u@0', 'total@0,1'),
        params=PRECISE,
    ),
    'steps sampling an input image': Case(
        """
        s = sample(0, $pos)
        g = sample_lum(0, $pos * 1.7, filter='bilinear')
        s.x + s.w + g
        """,
        {'s': 's', 'g': 'float4(g, 0, 0, 1)'},
    ),
    'steps reading an input value and a graph input': Case(
        """
        v = #v * 2
        w = mcp_gain + $pos.x
        q = v * w
        v + w + q
        """,
        {'v': 'float4(v, 0, 0, 1)', 'w': 'float4(w, 0, 0, 1)', 'q': 'float4(q, 0, 0, 1)'},
    ),
    # Designer holds 1e39 as infinity (REVIEW.md SRV-469)
    'a constant past the largest float': Case(
        """
        a = $pos.x * 1e39
        b = $pos.y * 2
        min(a, 1) + b
        """,
        {'a': 'float4(a, 0, 0, 1)', 'b': 'float4(b, 0, 0, 1)'},
    ),
    'rand with a name and without, no loop': Case(
        """
        a = rand(1)
        b = rand(1) * a
        float4(b, a, rand(1), rand(1) + a)
        """,
        {},
        in_result=('b', 'a'),
        params=PRECISE,
    ),
    'rand with a name and without, in a loop and out of it': Case(
        """
        a = rand(1)
        total = 0.0
        for i in range(5):
            total = total * 0.5 + rand(1) - rand(2)
        b = rand(1)
        float4(total, b, a, rand(1))
        """,
        {},
        in_result=('total', 'b', 'a'),
        params=PRECISE,
    ),
    'rand of the function graphs called, one of them with a loop': Case(
        """
        a = mcp_drawn(0.5)
        b = mcp_drawn_in_a_loop(a)
        c = mcp_drawn(1) * rand(1)
        float4(c, b, a)
        """,
        {},
        in_result=('c', 'b', 'a'),
        params=PRECISE,
    ),
    'rand in a function giving a float': Case(
        """
        a = rand(1)
        b = rand(1)
        b * 0.0 + a
        """,
        {},
        in_result=('a',),
        params=PRECISE,
    ),
    'rand in a function giving infinity and NaN': Case(
        """
        a = rand(1)
        b = rand(1)
        big = b / ($pos.x - $pos.x)
        float4(b, a, big, big - big)
        """,
        {},
        in_result=('b', 'a', 'big'),
        params=PRECISE,
    ),
    'rand with a name that one side of a condition reads': Case(
        """
        b = rand(1)
        c = rand(1)
        a = b if $pos.x > 0.5 else 0.25
        float4(a, c, 0, 1)
        """,
        {},
        in_result=('a', 'c'),
        params=PRECISE,
    ),
    'rand in a grey node with a seed of its own': Case(
        """
        a = rand(1)
        a
        """,
        {},
        in_result=('a',),
        params=SEEDED,
    ),
    # a read needing the first number of the result alone would leave `a` out, and give its number to c.z
    'a float4 of rands, with one among them that only the result reads': Case(
        """
        a = rand(1)
        c = float4(rand(1), rand(2), rand(1), rand(2))
        float4(c.x, c.y + a * 0.0, c.zw)
        """,
        {},
        in_result=('c',),
        params=PRECISE,
    ),
    'rand that one side of a condition reads, in a function holding a loop': Case(
        """
        d = rand(1)
        x = 0.0
        for i in range(2):
            x = x + 0.25
        m = d if $pos.x > 0.5 else x
        k = rand(1)
        float4(m, k, x, 1)
        """,
        {},
        in_result=('m', 'k', 'x'),
        params=PRECISE,
    ),
    'rand drawn on both sides of a condition': Case(
        """
        a = rand(1) if $pos.x > 0.5 else rand(2) + rand(1)
        b = rand(1)
        float4(b, a, 0, 1)
        """,
        {},
        in_result=('b', 'a'),
        params=PRECISE,
    ),
}
SHOWN = re.compile(r'pixel \((\d+),(\d+)\): (.*)')


def values_named(t: str) -> list[list[str]]:
    """What node_stats printed at each pixel, `name=value` each."""
    return [m.group(3).split(', ') for line in t.splitlines() if (m := SHOWN.fullmatch(line))]


def numbers_printed(t: str) -> list[str]:
    """The step of each number that node_stats printed at the first pixel: a float2 step twice."""
    return [n.partition('=')[0].partition('.')[0] for n in (values_named(t) or [[]])[0]]


def numbers_listed(t: str) -> list[str]:
    """The step of each number that node_stats' first line promises by its types: 'a (float), p (float2)'."""
    listed = re.findall(r'(\S+) \((?:bool|int|float)(\d?)\)', t.partition('\n')[0])
    return [name for name, size in listed for _ in range(int(size or 1))]


def by_pixel(t: str) -> list[list[str]]:
    """The numbers node_stats printed at each pixel, a bool as 1.0 or 0.0 and an int as a float."""
    numbers = {'true': '1.0', 'false': '0.0'}
    return [[repr(float(numbers.get(v, v))) for v in (n.split('=')[1] for n in line)] for line in values_named(t)]


def not_its_own(t: str) -> str:
    """The numbers of node_stats' result `t` that it says may not be the function's own, '' for none."""
    named = re.search(r"^the values of (.+) may not be the function's own: ", t, re.M)
    return named.group(1) if named else ''


async def numbers_given(ctx: Ctx, node: str, expression: str) -> list[list[str]]:
    """The numbers of each pixel of `node` with the function `expression`, none when a call failed."""
    given = await function_given(ctx, node, expression)
    return by_pixel(await at_every_pixel(ctx, node)) if given else []


def differing(got: list[list[str]], want: list[list[str]]) -> str:
    """'' when every pixel's numbers are alike, a NaN alike to a NaN; else how many aren't, and the first."""
    if len(got) != len(PIXELS) or len(want) != len(PIXELS):
        return 'pixels read: %d and %d' % (len(got), len(want))
    wrong = [(PIXELS[k], g, w) for k, (g, w) in enumerate(zip(got, want, strict=True)) if g != w]
    return '%d pixels differ, the first %s' % (len(wrong), wrong[0]) if wrong else ''


async def processor_added(ctx: Ctx, params: dict[str, Json], shown: bool = False) -> dict[str, str]:
    """A new Pixel Processor with `params`, {'pp': its id}, or {} when the call failed. If `shown`, it feeds an output
    node, 'to_pp'."""
    ops: Ops = [{'op': 'add', 'definition': 'pixelprocessor', 'ref': 'pp', 'params': params}]
    if shown:
        ops += shown_by_output('pp')
    added = await ctx.c('apply_edits', {'ops': ops, **ctx.G})
    return {} if refused(added) else refs(text(added))


def direct(case: str, step: str) -> str:
    """The name, in cases_made's, of the node that gives `step` of `case` directly (Case.giving)."""
    return '%s: %s' % (case, step)


async def cases_made(ctx: Ctx) -> dict[str, str]:
    """The nodes of the checks, by name: a Pixel Processor for each case, and one for each of its steps (direct). Each has
    an image, `source`, connected into its input, and a Value Processor's 0.3, `value`, into its input value #v. The
    graph has the input mcp_gain. {} when a call failed, nothing left."""
    c, G = ctx.c, ctx.G
    given = {name: ('\n'.join(case.lines), case.params) for name, case in CASES.items()}
    given |= {direct(name, step): (case.giving(step), PRECISE) for name, case in CASES.items() for step in case.steps}
    by_ref = {'node%d' % k: name for k, name in enumerate(given)}  # an op's result names a ref up to a space
    ops: Ops = [
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': 'source', 'params': PRECISE},
        {'op': 'add', 'definition': 'valueprocessor', 'ref': 'value'},
        {'op': 'add_input', 'input_id': 'mcp_gain', 'type': 'float', 'default': 0.7},
    ]
    for ref, name in by_ref.items():
        ops += [
            {'op': 'add', 'definition': 'pixelprocessor', 'ref': ref, 'params': given[name][1]},
            {'op': 'connect', 'from': 'source', 'to': ref, 'input': 'input'},
            *shown_by_output(ref),
        ]
    added = await c('apply_edits', {'ops': ops, **G})
    if refused(added):
        return {}
    nodes = {by_ref.get(ref, ref): node for ref, node in refs(text(added)).items()}
    functions: list[ToolArgs] = [
        {'node_id': nodes['source'], 'expression': 'float4($pos * 1.3 - 0.2, sin($pos.x * 50), $pos.y)'},
        {'node_id': nodes['value'], 'expression': '0.3'},
    ]
    fed: Ops = [{'op': 'connect', 'from': nodes['value'], 'to': nodes[name], 'input': '#v'} for name in given]
    for name, (body, inputs) in CALLED.items():
        functions.append({'function': name, 'expression': body, 'inputs': dict(inputs)})
    calls: list[tuple[str, ToolArgs]] = [('set_function', args) for args in functions]
    calls.append(('apply_edits', {'ops': fed}))  # once the value has its function, which gives it its type
    calls += [('set_function', {'node_id': nodes[name], 'expression': text_}) for name, (text_, _) in given.items()]
    for tool, args in calls:
        if refused(await c(tool, {**args, **G})):
            await cases_deleted(ctx, nodes)
            return {}
    # A compute takes over a second in a graph with an output node. One gives every image here, as each node feeds such a
    # node, and a node keeps its image once those are gone: each read's compute is then quick (REVIEW.md TST-1505).
    await c('node_stats', {'node_id': nodes['source'], **G})
    await nodes_deleted(ctx, {ref: nodes.pop('to_' + ref) for ref in by_ref})
    return nodes


async def cases_deleted(ctx: Ctx, nodes: dict[str, str]) -> None:
    """Takes back cases_made: its nodes, then the graph input that their functions read."""
    await nodes_deleted(ctx, nodes)
    await ctx.c('remove_graph_input', {'input_id': 'mcp_gain', **ctx.G})


async def function_given(ctx: Ctx, node: str, expression: str) -> bool:
    """Whether set_function gave `node` the function `expression`."""
    return not refused(await ctx.c('set_function', {'node_id': node, 'expression': expression, **ctx.G}))


async def nodes_deleted(ctx: Ctx, nodes: dict[str, str]) -> None:
    await ctx.c('apply_edits', {'ops': [{'op': 'delete', 'node': node} for node in nodes.values()], **ctx.G})


async def at_every_pixel(ctx: Ctx, node: str, steps: list[str] | None = None) -> str:
    args: ToolArgs = {'node_id': node, 'points': PIXELS, **ctx.G}
    return text(await ctx.c('node_stats', args if steps is None else {**args, 'steps': list(steps)}))


class Apart(NamedTuple):
    """A function without a loop, holding `rand`s that it may not compute at every pixel. `holds`: for each number of the
    steps read, the number of the function's own result that it is, and the first column and row of the pixels where it
    is. `said`: the numbers whose values the result says may not be the function's own."""

    source: str
    steps: list[str]
    holds: dict[str, tuple[int, int, int]]
    said: str


HALF = SIDE // 2
APART = {
    'on one side of a condition': Apart(
        """
        d = rand(1)
        b = rand(1)
        m = d if $pos.x > 0.5 else 0.0
        n = mcp_picked(b, $pos.y > 0.5)
        k = rand(1)
        float4(m, n, k, 1)
        """,
        ['d', 'm', 'b', 'n', 'k'],
        {'d': (0, HALF, 0), 'b': (1, 0, HALF), 'm': (0, 0, 0), 'n': (1, 0, 0), 'k': (2, 0, 0)},
        'd and b',
    ),
    # read with v.x, v.y was the second draw everywhere: on the left it is the first
    'on one side, the next component on both': Apart(
        """
        d = rand(1)
        e = rand(1)
        v = float2(d, e)
        float4(v.x if $pos.x > 0.5 else 0.0, v.y, 0, 1)
        """,
        ['v'],
        {'v.x': (0, HALF, 0), 'v.y': (1, 0, 0)},
        'v.x',
    ),
    "a function graph's, on one side, the next component on both": Apart(
        """
        v = mcp_pair(1)
        float4(v.x if $pos.x > 0.5 else 0.0, v.y, 0, 1)
        """,
        ['v'],
        {'v.x': (0, HALF, 0), 'v.y': (1, 0, 0)},
        'v.x',
    ),
    # by the argument's own `y`, v.y holds no rand
    'through a function graph that swaps two numbers, on one side': Apart(
        """
        v = mcp_swapped(float2(rand(1), $pos.x))
        k = rand(1)
        float4(v.y if $pos.x > 0.5 else 0.0, k, v.x, 1)
        """,
        ['v', 'k'],
        {'v.y': (0, HALF, 0), 'k': (1, 0, 0), 'v.x': (2, 0, 0)},
        'v.y',
    ),
    "in a component the result doesn't use": Apart(
        """
        n = float3(rand(1), rand(1), rand(1))
        p = mcp_pair(1) * 2
        k = rand(1)
        float4(n.x, p.y, k, n.z)
        """,
        ['n', 'p', 'k'],
        {'n.x': (0, 0, 0), 'n.z': (3, 0, 0), 'p.y': (1, 0, 0), 'k': (2, 0, 0)},
        'n.y and p.x',
    ),
    'at every pixel, what one side computes of it aside': Apart(
        """
        h = rand(1)
        a = h * 2
        b = a if $pos.x > 0.5 else 0.0
        float4(b, h, 0, 1)
        """,
        ['a', 'h', 'b'],
        {'a': (0, HALF, 0), 'h': (1, 0, 0), 'b': (0, 0, 0)},
        '',
    ),
}
# the functions of the other checks
HALVES = """\
far = $pos.x > 0.5
s = 0.49999997 if far else 0.5
n = int($pos.x * 2) * 16777217
at = $pos * 2
s * at.x + (1.0 if far else 0.0) + float(n)"""
HALVES_READ = """\
%s pixelprocessor: 32x32, steps of its function: s (float), far (bool), n (int), at (float2)
region [0, 0, 32, 1] (32x1 px)
s: min 0.49999997  max 0.5  mean 0.5000  std 0.0000
far: min false  max true  mean 0.5000  std 0.5000
n: min 0  max about 16777216  mean 8388608.0000  std 8388608.0000
at.x: min 0.03125  max 1.96875  mean 1.0000  std 0.5771
at.y: min 0.03125  max 0.03125  mean 0.0312  std 0.0000
pixel (0,0): s=0.5, far=false, n=0, at.x=0.03125, at.y=0.03125
pixel (31,0): s=0.49999997, far=true, n=about 16777216, at.x=1.96875, at.y=0.03125
pixel (32,0): outside the 32x32 image"""
# a node's function changed by hand: its text kept, one of its constants another
CHANGED_BY_HAND = dedent("""
    from sd.api.sdvaluefloat import SDValueFloat
    node = find_graph(__GRAPH__).getNodeFromId(__NODE__)
    fg = node.getPropertyGraph(node.getPropertyFromId('perpixel', SDPropertyCategory.Input))
    constant = next(n for n in _nodes(fg) if _definition_id(n) == 'sbs::function::const_float1')
    constant.setInputPropertyValueFromId('__constant__', SDValueFloat.sNew(0.75))
""")
# the text its function keeps, deleted: as one made by hand has none
MADE_BY_HAND = dedent("""
    node = find_graph(__GRAPH__).getNodeFromId(__NODE__)
    fg = node.getPropertyGraph(node.getPropertyFromId('perpixel', SDPropertyCategory.Input))
    for comment in _text_comments(fg):
        fg.deleteGraphObject(comment)
""")
LOOPED = """\
k = 0.2
points = [k, 0.4]
x = points[int($pos.x * 2)]
stray = x + 1
for i in range(3):
    t = x * 0.5
    x = x + t
x"""
# v.x, read apart, isn't the function's own where v.y is what the function draws beside it (REVIEW.md SRV-474)
MOVED = """\
v = float2(rand(2), rand(1)) if $pos.x < 0.5 else float2(0.5, 0.5)
float4(1, 0.5, v.y if $pos.x > $pos.y else v.x, 0.5)"""
# makes `mcp_borrowed`, a function graph of the graph __HOST__'s package, a call of `mcp_lent`, of __LENDER__'s: no text can
# say it
BORROWED = dedent("""
    own = _package_functions(find_graph(__HOST__).getPackage())['mcp_borrowed']
    lent = _package_functions(find_graph(__LENDER__).getPackage())['mcp_lent']
    [k] = [n for n in _nodes(own) if '::get_' in _definition_id(n)]
    call = own.newInstanceNode(lent)
    k.newPropertyConnectionFromId('unique_filter_output', call, 'k')
    own.setOutputNode(call, True)
    print('BORROWED', call.getReferencedResource().getIdentifier())
""")
# its last digit, by what else the function computes: the same 32 rows of $pos.y, negated
ALONE, BESIDE = 'b = -$pos.y; float4(b, 0, 0, 1)', 'a = rand(1); b = -$pos.y; float4(b, a, 0, 1)'
# dump_steps on two reads of a colour, its function's second node __SECOND__, stopped by an abort at the first of
# __LINES__ it reaches (common.ABORT_AT), or by that node, a call of a function graph the package lacks. The graph's nodes
# before and after
STOPPED = dedent("""
    import shutil, tempfile
    g = find_graph(__GRAPH__)
    before = [n.getIdentifier() for n in _nodes(g)]
    out = tempfile.mkdtemp()
    colour = {'definition': 'const_float4', 'type': 'float4', 'constant': (0.1, 0.2, 0.3, 1.0), 'inputs': {}}
    nodes = [colour, {**colour, **__SECOND__}]
    _, _, target = _target_of(g, __NODE__, None, True)
    try:
        _aborted_at(__LINES__, lambda: dump_steps(__GRAPH__, _as_sent(target), nodes, [0, 1], out))
    except (Exception, APIException) as e:
        print('FAILED', e)
    finally:
        print('READ', sorted(os.listdir(out)))
        shutil.rmtree(out, ignore_errors=True)
    print('LEFT', [n.getIdentifier() for n in _nodes(g)] == before)
""")
