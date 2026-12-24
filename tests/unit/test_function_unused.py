"""function_compiler: a name the result doesn't use (ROADMAP item 155). It gets no nodes, nor does a loop giving only
such names, and `unused` names each. `compiled` (test_function_compiler) checks each compiled function whole. The lines
the tools warn with are test_set_function's and test_set_fx_map's to check, and what Designer computes the functions
category's (check_a_name_the_result_doesnt_use)."""

from textwrap import dedent

import pytest
from test_function_compiler import refused
from test_function_lists import LOOPS as LISTS
from test_function_loops import INPUTS, LOOPS, compiled, nodes_unmarked

from function_compiler import Resource, compile_expression
from function_shown import Shown, shown

HALVED = """
    x = f
    for i in range(3):
        x = x * 0.5
    x
"""
# by what isn't used: the text, one without it that must build the same nodes, and what `unused` names
UNUSED = {
    'a name': ('x = f * 2; f', 'f', ['`x` (column 1)']),
    'a number': ('half = 0.5; f', 'f', ['`half` (column 1)']),
    'a list': ('a = [f, 0.2]; f', 'f', ['`a` (column 1)']),
    "an item's name": ('a = [f, 0.2]\np = a[1]\na[0]', 'a = [f, 0.2]\na[0]', ['`p` (line 2, column 1)']),
    'a name reading one the result uses': (
        'a = f * 2\nb = a + 1\nc = a + f\nc',
        'a = f * 2\nc = a + f\nc',
        ['`b` (line 2, column 1)'],
    ),
    'a name only an unused one reads': (
        'a = f * 2\nn = 2\nb = a + n\nf',
        'f',
        ['`a` (line 1, column 1)', '`n` (line 2, column 1)', '`b` (line 3, column 1)'],
    ),
    # in a function holding a loop, a name computed is a variable, and so is a list's item
    'a name and a list before a loop, and a name after it': (
        """
        d = f * 2
        a = [f + 1, d]
        x = f
        for i in range(3):
            x = x * 0.5
        e = x + d
        x
        """,
        HALVED,
        ['`d` (line 2, column 1)', '`a` (line 3, column 1)', '`e` (line 7, column 1)'],
    ),
    'names in a loop, one read by the other': (
        """
        x = f
        for i in range(3):
            d = float(i) * f
            e = d + x
            x = x * 0.5
        x
        """,
        HALVED,
        ['`d` (line 4, column 5)', '`e` (line 5, column 5)'],
    ),
    'a name read only for its own next value': (
        """
        x = f
        total = 0.0
        for i in range(3):
            total = total + x
            x = x * 0.5
        x
        """,
        HALVED,
        ['`total` (line 3, column 1)'],
    ),
    'a value given twice in a pass, never read': (
        """
        x = f
        last = 0.0
        for i in range(3):
            last = x
            last = f
            x = x * 0.5
        x
        """,
        HALVED,
        ['`last` (line 3, column 1)'],
    ),
    'a loop giving nothing used, and the number of its passes': (
        """
        n = 4
        total = 0.0
        for i in range(n):
            total = total + f
        f * 2
        """,
        'f * 2',
        ['`n` (line 2, column 1)', '`total` (line 3, column 1)', '`for i in range(n):` (line 4, column 1)'],
    ),
    'a loop in a loop': (
        """
        x = f
        for i in range(3):
            part = 0.0
            for j in range(2):
                part = part + float(j)
            x = x * 0.5
        x
        """,
        HALVED,
        ['`part` (line 4, column 5)', '`for j in range(2):` (line 5, column 5)'],
    ),
    'one of two names alike, each in its loop': (
        """
        x = f
        for i in range(3):
            d = x + 1
            x = x * 0.5
        for i in range(2):
            d = x + 1
            x = d
        x
        """,
        """
        x = f
        for i in range(3):
            x = x * 0.5
        for i in range(2):
            d = x + 1
            x = d
        x
        """,
        ['`d` (line 4, column 5)'],
    ),
}


@pytest.mark.parametrize(('source', 'without', 'unused'), UNUSED.values(), ids=UNUSED)
def test_a_name_the_result_doesnt_use_is_named_and_gets_no_nodes(source: str, without: str, unused: list[str]) -> None:
    source = dedent(source)
    f = compile_expression(source, INPUTS)
    assert (f['unused'], nodes_unmarked(f)) == (unused, nodes_unmarked(compiled(dedent(without))))
    # the text holds them, and describe_graph shows it whole
    assert shown({'function': f, 'ids': [], 'why': None}, INPUTS, {}, 'perpixel') == Shown(source, '', None)


@pytest.mark.parametrize(
    'source',
    [
        *(source for source, *_ in LOOPS.values()),
        *(source for source, _ in LISTS.values()),
        'a = [0.1, f]; float(len(a))',
        # only the loop's range reads `n` and `a`, bound just before it
        'x = f\nn = 3\na = [0.1, f]\nfor i in range(n * len(a)):\n    x = x * 0.5\nx',
        # only the next pass reads `prev`, for a name the result uses (REVIEW.md SRV-406)
        'x = f\nprev = 0.0\nfor i in range(3):\n    x = x + prev\n    prev = float(i)\nx',
    ],
)
def test_no_name_the_result_uses_is_named(source: str) -> None:
    assert compile_expression(dedent(source), INPUTS)['unused'] == []


def test_what_only_an_unused_name_samples_reads_and_calls_isnt_listed() -> None:
    soft = {'soft': Resource({'at': 'float2'}, 'float', (), (1,), ('$size',))}
    f = compiled('a = sample(2, $sizelog2); b = soft(v2); sample_lum(0, $pos)', functions=soft, images=True)
    assert (f['samples'], f['variables']) == ([0], ['$pos'])


@pytest.mark.parametrize(
    ('expression', 'message'),
    [
        ('x = foo; f', 'column 5: unknown name `foo`; the graph inputs are f, m, m3, s, v2, v3, v4'),
        ('x = -m; f', 'column 5: `-m` makes negative ints, which Designer computes wrongly: write -float(m)'),
        ('x = f; x = v2; f', 'column 8: `x` is bound already, at column 1: a name is bound once'),
        ('a = [f, v2.x]\np = a[2]\nf', 'line 2, column 7: `2` is no index of `a`: write a whole number from 0'),
        (
            'x = f\nfor i in range(2):\n    d = x + m\n    x = x + 1\nx',
            'line 3, column 9: `x + m` mixes a float (`x`) and an int (`m`): write float(m)',
        ),
        (
            'x = f\nfor i in range(2):\n    d = x + 1\n    x = x + 1\nx + d',
            'line 5, column 5: `d` is bound in a loop, at line 3, column 5, and holds its value from there to the end',
        ),
    ],
    ids=['an unknown name', 'a negative int', 'bound twice', 'an index', 'types, in a loop', 'read after its loop'],
)
def test_a_mistake_in_a_name_the_result_doesnt_use_is_still_refused(expression: str, message: str) -> None:
    assert refused(expression, INPUTS).startswith(message)


def test_a_function_graphs_variables_keep_the_hash_of_the_text_given() -> None:
    # with the name left out: describe_graph compiles the text kept, the name in it, and must find the same variables
    source = 'd = x * 2\ny = x\nfor i in range(3):\n    y = y + 1\ny'
    f = compile_expression(source, {'x': 'float'}, {}, 'shade', True)
    assert f['unused'] == ['`d` (line 1, column 1)'] and f['text'] == source
    assert shown({'function': f, 'ids': [], 'why': None}, {'x': 'float'}, {}, None, 'shade') == Shown(source, '', None)
