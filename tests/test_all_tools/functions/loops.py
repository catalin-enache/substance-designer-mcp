"""The loops check_loops_compute_what_python_does gives set_function and set_fx_map, and what each must give at a pixel,
computed by Python in another form (cases.py)."""

import math
from textwrap import dedent

from test_all_tools.functions.cases import COLUMNS, TINT, Case, Cases

TWICE = 'v * 2'  # the function graph `twice`, which holds no loop
# the function graph `shade`, called from loops whose names are its own: half of v
SHADE = dedent("""
    total = 0.0
    for i in range(4):
        total = total + v * float(i)
    total / 12""")


def _nearest(x: float) -> int:
    return min(range(8), key=lambda i: abs(x - (i + 0.3) / 8))


LOOPS = [
    Case(
        'sum',
        'a sum over the pass number',
        """
        total = 0.0
        for i in range(16):
            total = total + float(i * i) * $pos.x
        total / 1240
        """,
        lambda x, y: x,
    ),
    Case(
        'smallest',
        'the smallest of 8 distances',
        """
        best = 9.0
        for i in range(8):
            best = min(best, length($pos - float2((float(i) + 0.3) / 8, 0.5)))
        best
        """,
        lambda x, y: min(math.hypot(x - (i + 0.3) / 8, y - 0.5) for i in range(8)),
    ),
    Case(
        'nearest',
        'the index of the nearest',
        """
        best = 9.0
        which = 0
        for i in range(8):
            d = abs($pos.x - (float(i) + 0.3) / 8)
            which = i if d < best else which
            best = min(best, d)
        float(which) / 8
        """,
        lambda x, y: _nearest(x) / 8,
    ),
    Case(
        'nested',
        'nested loops, the inner one reading and changing names of the outer one',
        """
        total = 0.0
        for i in range(3):
            row = float(i) * $pos.y
            cells = 0
            for j in range(5):
                total = total + row + float(j) * $pos.x
                cells = cells + j
            total = total + float(cells) * row
        total / 75
        """,
        lambda x, y: (sum(i * y + j * x for i in range(3) for j in range(5)) + sum(10 * i * y for i in range(3))) / 75,
    ),
    Case(
        'outside',
        'a part of an expression, a number, $pos, a graph input and a sample, each read in the loop and after it',
        """
        p = $pos * 0.5
        half = 0.5
        grey = sample_lum(0, $pos)
        total = 0.0
        for i in range(3):
            total = total + p.x * half + $pos.y * tint.x + grey + sample_lum(0, $pos)
        (total + p.x + $pos.y * half + tint.x * grey + sample_lum(0, $pos)) / 12
        """,
        lambda x, y: (3 * (x / 4 + y * TINT[0] + 2 * x * y) + x / 2 + y / 2 + (TINT[0] + 1) * x * y) / 12,
    ),
    Case(
        'in_a_row',
        'two loops in a row, their names alike, one of another type',
        """
        a = 0.0
        b = float2(0, 0)
        for i in range(4):
            d = float(i) * $pos.x
            a = a + d
        for i in range(3):
            d = $pos * a
            b = b + d
        (a + b.y) / 24
        """,
        lambda x, y: (6 * x + 3 * y * 6 * x) / 24,
    ),
    Case(
        'none',
        'no pass: the names keep their values',
        """
        a = $pos.x
        for i in range(0):
            a = a + 1
        a * 0.5
        """,
        lambda x, y: x / 2,
    ),
    Case(
        'forty',
        '40 passes, more than the 32 a new while node makes',
        """
        n = 0
        for i in range(40):
            n = n + 1
        float(n) / 50
        """,
        lambda x, y: 0.8,
    ),
    Case(
        'halved',
        'an int divided by an int truncates, the counter included',
        """
        n = 0
        for i in range(4):
            n = n + i / 2
        float(n) / 4
        """,
        lambda x, y: 0.5,
    ),
    # each value is read before the name it came from is given another: Designer reads a name when a node needs it
    Case(
        'in_order',
        'the statements of a pass run in order: a, b = b, a + b',
        """
        a = $pos.x
        b = $pos.y
        for i in range(7):
            old = a
            a = b
            b = old + b
        a / 32
        """,
        lambda x, y: (8 * x + 13 * y) / 32,
    ),
    Case(
        'types',
        'a bool, an int2 and a float3 kept from pass to pass',
        """
        odd = false
        n = int2(0, 1)
        c = float3(0, 0, 0)
        for i in range(5):
            odd = not odd
            n = n + int2(i, 1)
            c = c + float3($pos, 0.1)
        dot(c, float3(1, 2, 1)) / 30 + float(n.x + n.y) / 64 if odd else 0
        """,
        lambda x, y: (5 * x + 10 * y + 0.5) / 30 + 16 / 64,
    ),
    Case(
        'calls',
        'a function graph with a loop, called in a loop: both count with i and add up total',
        """
        total = 0.0
        for i in range(5):
            total = total + shade($pos.x * float(i))
        total / 5
        """,
        lambda x, y: x,
    ),
    Case(
        'calls_without',
        "a function graph without a loop, called in a loop: its argument is each pass's",
        """
        total = 0.0
        for i in range(5):
            total = total + twice($pos.x * float(i))
        total / 20
        """,
        lambda x, y: x,
    ),
    Case(
        'calls_itself',
        'a function graph with a loop, called with a call of itself',
        'shade(shade($pos.x) + $pos.y)',
        lambda x, y: (x / 2 + y) / 2,
    ),
]

# where there is no $pos: a Value Processor's function, and one on a uniform colour's outputcolor
IN_A_VALUE = Case(
    'value',
    "a loop in a Value Processor's function",
    """
    total = 0.0
    for i in range(4):
        total = total + tint.x * float(i)
    total / 4
    """,
    lambda x, y: 1.5 * TINT[0],
)
ON_A_PARAMETER = Case(
    'parameter',
    "a loop in a parameter's function",
    """
    total = float4(0, 0, 0, 0)
    for i in range(3):
        total = total + tint * float(i)
    float4(total.yyy / 4, 1)
    """,
    lambda x, y: 0.75 * TINT[1],
)

# the opacity of copy n of an FX-Map, whose alpha a grey FX-Map draws, is n / 4
OPACITY = dedent("""
    total = 0.0
    for i in range(5):
        total = total + $number * float(i)
    float4(0, 0, 0, total / 40)""")
IN_AN_FX_MAP = Case('fx_map', "a loop in an FX-Map's opacity", OPACITY, lambda x, y: int(x * COLUMNS) / COLUMNS)

LOOP_CASES = Cases(
    graph='mcp_selftest_loops',
    functions={'shade': ({'v': 'float'}, SHADE), 'twice': ({'v': 'float'}, TWICE)},
    pixels=LOOPS,
    value=IN_A_VALUE,
    parameter=ON_A_PARAMETER,
    in_fx_map=IN_AN_FX_MAP,
)
