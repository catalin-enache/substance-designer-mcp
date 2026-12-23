"""The functions holding lists that check_lists_compute_what_python_does gives set_function and set_fx_map, and what
each must give at a pixel, computed by Python (cases.py). An index out of range gives the item at the nearest end, and
one with `%` or an `if` of its own what these give in Python."""

import math
from collections.abc import Sequence
from textwrap import dedent

from test_all_tools.functions.cases import COLUMNS, SIZE, TINT, Case, Cases

# the items, none alike and none 0, what a function computing nothing gives (REVIEW.md TST-1427): x in (0, 1), given as
# 8 x - 4, so that some are negative and some above 1
INTS = [(k * 37 + 20) % 101 for k in range(64)]
SPREAD = [k / 101 for k in INTS]
POINTS = [((k * 5 % 16 + 0.3) / 16, (k * 11 % 16 + 0.6) / 16) for k in range(16)]
QUADS = [(0.1, 0.2, 0.3, 0.4), (0.9, -5, 0.7, 60), TINT]
# the index at a pixel, from 8 below 0 to 247
INDEX = 'i = int($pos.x * 16) + 16 * int($pos.y * 16) - 8'


def index(x: float, y: float) -> int:
    return int(x * SIZE) + SIZE * int(y * SIZE) - 8


def nearest_end[T](items: Sequence[T], i: int) -> T:
    return items[min(max(i, 0), len(items) - 1)]


def written(items: Sequence[object]) -> str:
    return '[%s]' % ', '.join(str(item) for item in items)


def _dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


def _floats(count: int) -> Case:
    items = SPREAD[:count]
    source = 'items = %s; %s; (items[i] + 4) / 8' % (written([8 * v - 4 for v in items]), INDEX)
    what = '%d item%s' % (count, '' if count == 1 else 's')
    return Case('floats_%d' % count, what, source, lambda x, y: nearest_end(items, index(x, y)))


def _to_the_nearest(x: float, y: float) -> float:
    """The distance to the nearest of POINTS, on the tile of (x, y) and the 8 around it."""
    shifts = (-1, 0, 1)
    return min(math.hypot(x - px - dx, y - py - dy) for px, py in POINTS for dx in shifts for dy in shifts)


def _between(x: float, y: float) -> float:
    a = SPREAD[:5]
    return sum(abs(nearest_end(a, i - 1) - a[i]) + abs(nearest_end(a, i + 1) - a[i]) for i in range(5)) * x / 10


def _carried(x: float, y: float) -> float:
    """What `x = x + kept[i]` gives, the list holding what x was before the loop."""
    kept = [x, 0.25, x * y]
    return x + sum(kept) + kept[0]


RING = POINTS[:5]  # no power of 2, by which a negative int read as a large number would wrap right


def _wrapped(x: float, y: float) -> float:
    """The distances from each point of RING to the one before, times x, and to the one after, times y."""
    around = sum(math.dist(p, RING[i - 1]) for i, p in enumerate(RING))
    return around * (x + y) / 8


# the function graph `item`: a list chosen from by its input
ITEM = 'items = [0.7, 0.1, 0.4]; items[k]'
# the function graph `mixed`: its lists and names are those of the loop calling it
MIXED = dedent("""
    items = [v, 0.5, v * v]
    total = 0.0
    for i in range(len(items)):
        total = total + items[i]
    total""")

LISTS = [
    *(_floats(count) for count in (1, 2, 3, 16, 64)),
    Case(
        'ints',
        'int items',
        'items = %s; %s; float(items[i]) / 101' % (written(INTS[:16]), INDEX),
        lambda x, y: nearest_end(SPREAD[:16], index(x, y)),
    ),
    Case(
        'float2s',
        'float2 items',
        'items = %s; %s; (items[i].x * $pos.x + items[i].y * $pos.y) / 2'
        % (written(['float2(%r, %r)' % p for p in POINTS]), INDEX),
        lambda x, y: _dot(nearest_end(POINTS, index(x, y)), (x, y)) / 2,
    ),
    Case(
        'float4s',
        'float4 items',
        """
        items = [float4(0.1, 0.2, 0.3, 0.4), float4(0.9, -5, 0.7, 60), tint]
        %s
        dot(items[i], float4($pos, 1, 0.5)) / 50 + 0.2
        """
        % INDEX,
        lambda x, y: _dot(nearest_end(QUADS, index(x, y)), (x, y, 1, 0.5)) / 50 + 0.2,
    ),
    Case(
        'computed',
        'items computed, of a pixel, a graph input, a sample and a function graph, read twice',
        """
        items = [$pos.x, tint.x, sample_lum(0, $pos), item(1), 0.5]
        (items[int($pos.y * 5)] + items[int($pos.x * 5)]) / 2
        """,
        lambda x, y: sum([x, TINT[0], x * y, 0.1, 0.5][int(5 * v)] for v in (x, y)) / 2,
    ),
    Case(
        'bools',
        'bool items, and an index a function graph takes',
        """
        items = [true, false, false, true]
        item(int($pos.x * 3)) if items[int($pos.y * 4)] else 0
        """,
        lambda x, y: [0.7, 0.1, 0.4][int(x * 3)] if int(y * 4) in (0, 3) else 0,
    ),
    Case(
        'in_a_loop',
        'a list read in a loop, and one before and one past its counter',
        """
        items = %s
        total = 0.0
        for i in range(len(items)):
            total = total + abs(items[i - 1] - items[i]) + abs(items[i + 1] - items[i])
        total * $pos.x / 10
        """
        % written(SPREAD[:5]),
        _between,
    ),
    Case(
        'kept',
        'computed items in a loop: each keeps the value it had where the list is bound',
        """
        x = $pos.x
        items = [x, 0.25, x * $pos.y]
        for i in range(3):
            x = x + items[i]
        (x + items[0]) / 5
        """,
        lambda x, y: _carried(x, y) / 5,
    ),
    Case(
        'nested',
        "lists read in nested loops, one by another's items, one bound in the outer body, and after the loops",
        """
        order = [2, 0, 1]
        items = [0.2, $pos.x, 0.6]
        total = 0.0
        for i in range(len(order)):
            row = [float(i) * $pos.y, items[order[i]] * float(i + 1)]
            for j in range(len(items)):
                total = total + items[order[j]] * float(j + 1) * float(i) + row[j]
        (total + items[order[0]]) / 24
        """,
        # each item weighs what its pass does, so that the order counts (REVIEW.md TST-1428): 0.6 + 2 * 0.2 + 3 x
        lambda x, y: (3 * (1 + 3 * x) + 3 * y + 2 * (1 + 3 * x) + 0.6) / 24,
    ),
    Case(
        'wrapped',
        "each point's distance to the one before and to the one after, an index past either end wrapping by `%`",
        """
        p = %s
        total = 0.0
        for i in range(len(p)):
            before = p[(i - 1) %% len(p)]
            after = p[(i + 1) %% len(p)]
            total = total + length(p[i] - before) * $pos.x + length(p[i] - after) * $pos.y
        total / 8
        """
        % written(['float2(%r, %r)' % p for p in RING]),
        _wrapped,
    ),
    Case(
        'own_end',
        "each point's distance to the one before, and the first's to a point of the function's own",
        """
        p = %s
        total = 0.0
        for i in range(len(p)):
            before = p[i - 1] if i > 0 else float2(0.5, 0.5)
            total = total + length(p[i] - before)
        total * $pos.x / 4
        """
        % written(['float2(%r, %r)' % p for p in RING]),
        lambda x, y: sum(math.dist(p, q) for p, q in zip(RING, [(0.5, 0.5), *RING], strict=False)) * x / 4,
    ),
    Case(
        'backwards',
        'a list read from its end, and by the next pass, in a loop of one pass less than its items',
        """
        items = [$pos.x, 0.25, $pos.y, 0.5]
        total = 0.0
        for i in range(len(items) - 1):
            total = total + items[len(items) - 1 - i] * float(i + 1) + items[i + 1]
        (total + items[len(items) - 1]) / 6
        """,
        lambda x, y: (0.5 + 2 * y + 0.75 + 0.75 + y + 0.5) / 6,
    ),
    Case(
        'nearest',
        'the nearest of 16 points on 9 tiles, in nested loops',
        """
        points = %s
        shifts = [-1.0, 0, 1]
        best = 9.0
        for i in range(len(points)):
            p = points[i]
            for j in range(9):
                best = min(best, length($pos - p - float2(shifts[j %% 3], shifts[j / 3])))
        best
        """
        % written(['float2(%r, %r)' % p for p in POINTS]),
        _to_the_nearest,
    ),
    Case(
        'calls',
        'a function graph with a list and a loop, called in a loop with the same names',
        """
        items = [$pos.x, $pos.y]
        total = 0.0
        for i in range(len(items)):
            total = total + mixed(items[i]) + items[i]
        total / 7
        """,
        lambda x, y: sum(v + 0.5 + v * v + v for v in (x, y)) / 7,
    ),
]

IN_A_VALUE = Case(
    'value',
    "a list in a Value Processor's function",
    """
    items = [tint.x, 0.25, tint.y]
    total = 0.0
    for i in range(len(items)):
        total = total + items[i] * float(i)
    (total + items[0]) / 4
    """,
    lambda x, y: (0.25 + 2 * TINT[1] + TINT[0]) / 4,
)
ON_A_PARAMETER = Case(
    'parameter',
    "a list in a parameter's function",
    """
    items = [float4(0.1, 0.2, 0.3, 1), tint, float4(0.7, 0.7, 0.7, 1)]
    items[int(tint.w)].yyyw
    """,
    lambda x, y: TINT[1],
)
# the opacity of copy n of an FX-Map's COLUMNS, whose alpha a grey FX-Map draws
LEVELS = (0.8, 0.2, 0.6, 0.4)
IN_AN_FX_MAP = Case(
    'fx_map',
    "a list in an FX-Map's opacity",
    'items = %s; float4(0, 0, 0, items[int($number)])' % written(LEVELS),
    lambda x, y: LEVELS[int(x * COLUMNS)],
)

LIST_CASES = Cases(
    graph='mcp_selftest_lists',
    functions={'item': ({'k': 'int'}, ITEM), 'mixed': ({'v': 'float'}, MIXED)},
    pixels=LISTS,
    value=IN_A_VALUE,
    parameter=ON_A_PARAMETER,
    in_fx_map=IN_AN_FX_MAP,
)
