"""function_compiler: lists of values (ROADMAP item 160), read by an index as a tree of `ifelse` nodes. `compiled`
(test_function_compiler) checks each compiled function whole: no node feeds nothing, and a loop's nodes keep their
rules. What the lists compute is the functions category's to check, in Designer
(check_lists_compute_what_python_does)."""

from collections import Counter

import pytest
from test_function_compiler import SAMPLING, refused, tree
from test_function_loops import INPUTS, SUM, compiled, loop, variables
from test_function_text import written

from function_compiler import Function, Resource


def counted(f: Function) -> Counter[str]:
    """How many nodes of each definition a function has."""
    return Counter(n['definition'] for n in f['nodes'])


def picked(*items: str, by: str = 'get_integer1[m]', first: int = 0) -> str:
    """The tree picking one of `items`, the trees of the items, by the index `by`: halves, on `index < k`."""
    if len(items) == 1:
        return items[0]
    half = len(items) // 2
    below = 'lr(%s, const_int1[%d])' % (by, first + half)
    halves = picked(*items[:half], by=by, first=first), picked(*items[half:], by=by, first=first + half)
    return 'ifelse(%s, %s, %s)' % (below, *halves)


TENTHS = ['const_float1[%s]' % x for x in (0.1, 0.2, 0.3, 0.4)]

# lists read outside loops: the expression, the tree it compiles to and its type
READS = {
    'two items': ('a = [0.1, 0.2]; a[m]', picked(*TENTHS[:2]), 'float'),
    'three items': ('a = [0.1, 0.2, 0.3]; a[m]', picked(*TENTHS[:3]), 'float'),
    'four items': ('a = [0.1, 0.2, 0.3, 0.4]; a[m]', picked(*TENTHS), 'float'),
    # the index of a list of one item changes nothing: its nodes aren't built
    'one item': ('a = [0.1]; a[m + 1]', TENTHS[0], 'float'),
    'an index computed': (
        'a = [0.1, 0.2, 0.3]; a[int(f * 3)]',
        picked(*TENTHS[:3], by='toint1(mul(get_float1[f], const_float1[3.0]))'),
        'float',
    ),
    # a number written as the index picks the item itself, and what the others compute isn't built
    'a number': ('a = [f, v2.x, 0.5]; a[1]', 'swizzle1[0](get_float2[v2])', 'float'),
    'a number bound to a name': ('k = 2; a = [f, v2.x, 0.5]; a[k]', 'const_float1[0.5]', 'float'),
    'the last': ('a = [0.1, 0.2, 0.3]; a[2]', TENTHS[2], 'float'),
    # no name
    'a list not bound': ('[0.1, 0.2][m]', picked(*TENTHS[:2]), 'float'),
    # over several lines, with comments and a trailing comma
    'several lines': (
        'a = [\n    0.1,  # the first\n    0.2,\n]\na[m]',
        picked(*TENTHS[:2]),
        'float',
    ),
    # types: numbers take the type of the items computed, else int when all are whole, else float
    'whole numbers': ('a = [3, 5]; a[m]', picked('const_int1[3]', 'const_int1[5]'), 'int'),
    'whole and decimal numbers': ('a = [3, 0.5]; a[m]', picked('const_float1[3.0]', 'const_float1[0.5]'), 'float'),
    'negative decimal numbers': ('a = [-1.0, 0, 1]; a[2]', 'const_float1[1.0]', 'float'),
    'a number and an int': ('a = [3, m]; a[m]', picked('const_int1[3]', 'get_integer1[m]'), 'int'),
    'a number and a float2': ('a = [0, v2]; a[m]', picked('const_float2[0.0, 0.0]', 'get_float2[v2]'), 'float2'),
    'vectors': (
        'a = [float2(0.1, 0.2), float2(-3, 40)]; a[m].y',
        'swizzle1[1](%s)' % picked('const_float2[0.1, 0.2]', 'const_float2[-3.0, 40.0]'),
        'float',
    ),
    'bools': ('a = [true, false]; a[m]', picked('const_bool[True]', 'const_bool[False]'), 'bool'),
    'strings': ('a = [s, s]; a[m]', picked('get_string[s]', 'get_string[s]'), 'string'),
    # an item computed, read twice, is one node
    'read twice': (
        'a = [f * 2, f]; a[m] + a[0]',
        'add(%s, mul(get_float1[f], const_float1[2.0]))'
        % picked('mul(get_float1[f], const_float1[2.0])', 'get_float1[f]'),
        'float',
    ),
    # len
    'len': ('a = [f, 0.2, 0.3]; f / len(a)', 'div(get_float1[f], const_float1[3.0])', 'float'),
    'len of a list not bound': ('m + len([f, f])', 'add(get_integer1[m], const_int1[2])', 'int'),
    'an index that wraps': (
        'a = [0.1, 0.2]; a[(m + 1) % len(a)]',
        picked(*TENTHS[:2], by='mod(add(get_integer1[m], const_int1[1]), const_int1[2])'),
        'float',
    ),
}


@pytest.mark.parametrize(('expression', 'nodes', 'type_'), READS.values(), ids=READS)
def test_a_list_read_by_an_index_compiles_to_a_tree(expression: str, nodes: str, type_: str) -> None:
    f = compiled(expression)
    assert (tree(f), f['type']) == (nodes, type_)


@pytest.mark.parametrize('expression', [row[0] for row in READS.values()], ids=READS)
def test_a_list_reads_back_as_an_expression_building_its_nodes(expression: str) -> None:
    # describe_graph shows it as its conditionals: without a loop, the text still compiles to the same nodes
    written(expression, INPUTS)


def numbers(n: int) -> str:
    return 'a = [%s]\n' % ', '.join('%.2f' % (k / 8) for k in range(n))


# whole numbers and lengths computed where a number known when compiling is needed (REVIEW.md SRV-399, SRV-402): an
# index, and what it compiles to
WHOLE = {
    'the last item': ('a = [0.1, f, 0.2, 0.3]; a[len(a) - 1] + a[1]', 'add(const_float1[0.3], get_float1[f])'),
    'numbers alone': ('a = [0.1, 0.2, 0.3]; a[2 * 3 - 4]', 'const_float1[0.3]'),
    'the middle item': ('a = [0.1, 0.2, 0.3]; a[len(a) // 2]', 'const_float1[0.2]'),
    'a remainder': ('a = [0.1, 0.2, 0.3]; a[5 % len(a)]', 'const_float1[0.3]'),
    'a half added to an int': (
        'a = [0.1, 0.2, 0.3]; a[(m + len(a) // 2) % len(a)]',
        picked(*TENTHS[:3], by='mod(add(get_integer1[m], const_int1[1]), const_int1[3])'),
    ),
    'a length given a name': ('a = [0.1, 0.2, 0.3]; n = len(a); a[n - 1]', 'const_float1[0.3]'),
    'read backwards': (
        'a = [0.1, 0.2, 0.3]; a[len(a) - 1 - m]',
        picked(*TENTHS[:3], by='sub(const_int1[2], get_integer1[m])'),
    ),
    'backwards, and round again': (
        'a = [0.1, 0.2, 0.3]; a[(len(a) - 1 + m) % len(a)]',
        picked(*TENTHS[:3], by='mod(add(const_int1[2], get_integer1[m]), const_int1[3])'),
    ),
    'a product with an int': (
        'a = [0.1, 0.2, 0.3]; a[m * (len(a) - 1)]',
        picked(*TENTHS[:3], by='mul(get_integer1[m], const_int1[2])'),
    ),
    # what compiled before compiles to the same nodes: a sum under anything else is a float
    'a sum compared': (
        'a = [0.1, 0.2]; a[m if 1 + 2 > f else 0]',
        picked(
            *TENTHS[:2],
            by='ifelse(gt(add(const_float1[1.0], const_float1[2.0]), get_float1[f]), get_integer1[m], const_int1[0])',
        ),
    ),
    'a sum cast': (
        'a = [0.1, 0.2]; a[int(1 + 0)]',
        picked(*TENTHS[:2], by='toint1(add(const_float1[1.0], const_float1[0.0]))'),
    ),
    'a remainder cast': (
        'a = [0.1, 0.2]; a[int(5 % 2)]',
        picked(*TENTHS[:2], by='toint1(mod(const_float1[5.0], const_float1[2.0]))'),
    ),
    'out of an index': (
        'a = [0.1, 0.2]; len(a) - 1 + a[0]',
        'add(sub(const_float1[2.0], const_float1[1.0]), const_float1[0.1])',
    ),
}


@pytest.mark.parametrize(('expression', 'nodes'), WHOLE.values(), ids=WHOLE)
def test_whole_numbers_and_lengths_make_an_index(expression: str, nodes: str) -> None:
    assert tree(compiled(expression)) == nodes


@pytest.mark.parametrize(
    ('passes', 'n'),
    [
        ('len(a) - 1', 4),
        ('2 * len(a) + 1', 11),
        ('n - 1', 4),
        ('len(a) * (n - 2)', 15),
        ('5 - len(a)', 0),
        ('2 * 8', 16),
        ('len(a) // 2', 2),
        ('len(a) % 3', 2),
        ('n // 2 * 2 + n % 2', 5),
    ],
)
def test_whole_numbers_and_lengths_make_a_number_of_passes(passes: str, n: int) -> None:
    f = compiled(numbers(5) + 'n = len(a)\nx = a[0]\nfor i in range(%s):\n    x = x + 1\nx * n' % passes)
    assert [node['constant'] for node in f['nodes'] if node['definition'] == 'while'] == [n]


def test_a_function_names_what_its_nodes_sample_and_read_not_an_item_unread() -> None:
    # REVIEW.md SRV-400: set_function warned of an input image that no node samples
    f = compiled('a = [sample(0, $pos), sample(1, $size)]; a[0]', images=True)
    assert (f['samples'], f['variables']) == ([0], ['$pos'])
    called = compiled('a = [soft($size), sample(0, $pos)]; a[1]', functions=SAMPLING, images=True)
    assert (called['samples'], called['variables']) == ([0], ['$pos'])
    called = compiled('a = [soft($size), sample(0, $pos)]; a[0]', functions=SAMPLING, images=True)
    assert (called['samples'], called['variables']) == ([1], ['$size'])


@pytest.mark.parametrize('n', [2, 3, 16, 64, 100, 256])
def test_a_list_costs_four_nodes_an_item(n: int) -> None:
    f = compiled(numbers(n) + 'a[m]')
    assert counted(f) == {'get_integer1': 1, 'const_float1': n, 'const_int1': n - 1, 'lr': n - 1, 'ifelse': n - 1}


# lists in functions holding a loop: the source, and the variables set, each with its type
LOOPS = {
    'constants, which no variable holds': (
        """
        points = [float2(0.1, 0.2), float2(0.7, 0.4), float2(0.3, 0.9)]
        best = 9.0
        for i in range(len(points)):
            best = min(best, length($pos - points[i]))
        best
        """,
        {'best.1': 'float', 'i.1': 'int'},
    ),
    'read in nested loops, after them, and in the index of another': (
        """
        a = [0.1, 0.2, 0.3]
        order = [2, 0, 1]
        x = 0.0
        for i in range(len(a)):
            for j in range(len(order)):
                x = x + a[order[j]] * a[i]
            x = x + a[i]
        x + a[m] + a[2]
        """,
        {'x.1': 'float', 'i.1': 'int', 'j.1': 'int'},
    ),
    # an item computed is a variable: it keeps the value it had where the list is bound
    'computed items': (
        """
        x = f
        a = [x, 0.5, x * 2]
        for i in range(3):
            x = x + a[i]
        x + a[0]
        """,
        {'x.1': 'float', 'a.1.0': 'float', 'a.1.2': 'float', 'i.1': 'int'},
    ),
    'bound in a body, and again in the next': (
        """
        x = 0.0
        for i in range(3):
            a = [float(i), f]
            for j in range(2):
                x = x + a[j]
        for i in range(3):
            a = [i, m, 7]
            x = x + float(a[i])
        x
        """,
        {
            'x.1': 'float',
            'i.1': 'int',
            'a.1.0': 'float',
            'a.1.1': 'float',
            'j.1': 'int',
            'i.2': 'int',
            'a.2.0': 'int',
            'a.2.1': 'int',
        },
    ),
    'read backwards': (
        """
        a = [f, 0.2, 0.3]
        x = 0.0
        for i in range(len(a) - 1):
            x = x + a[len(a) - 1 - i] * a[i + 1]
        x
        """,
        {'a.1.0': 'float', 'x.1': 'float', 'i.1': 'int'},
    ),
    'a list not bound': (
        """
        x = 0.0
        for i in range(3):
            x = x + [f, 0.5, x][i]
        x
        """,
        {'x.1': 'float', 'i.1': 'int'},
    ),
    'a list only measured': (
        """
        a = [0.1, 0.2]
        n = len(a)
        x = 0.0
        for i in range(n):
            x = x + 1
        x
        """,
        {'x.1': 'float', 'i.1': 'int'},
    ),
}


@pytest.mark.parametrize(('source', 'held'), LOOPS.values(), ids=LOOPS)
def test_a_list_in_a_function_holding_a_loop_compiles(source: str, held: dict[str, str]) -> None:
    # compiled fails when a step shares a node with another, or reads a variable not set yet
    assert variables(compiled(loop(source))) == held


def test_a_list_read_in_a_loop_costs_four_nodes_an_item_at_each_read() -> None:
    once = compiled(numbers(16) + 'x = 0.0\nfor i in range(16):\n    x = x + a[i]\nx')
    twice = compiled(numbers(16) + 'x = 0.0\nfor i in range(16):\n    x = x + a[i]\nx + a[m]')
    assert counted(once)['ifelse'] == counted(once)['lr'] == 15
    assert len(twice['nodes']) - len(once['nodes']) == 4 * 16 - 1  # get m and an add, less one constant k


def test_an_item_computed_costs_two_nodes_more_in_a_function_holding_a_loop() -> None:
    source = 'a = [%s, 0.5]\nx = 0.0\nfor i in range(2):\n    x = x + a[i]\nx'
    constant, computed = compiled(source % '0.1'), compiled(source % 'f')
    # get f, a set and a sequence, and a get of the variable in place of the constant
    assert len(computed['nodes']) - len(constant['nodes']) == 1 + 2


def test_the_passes_of_a_loop_over_a_list_are_its_items() -> None:
    f = compiled(numbers(5) + 'x = 0.0\nfor i in range(len(a)):\n    x = x + a[i]\nx')
    assert [n['constant'] for n in f['nodes'] if n['definition'] == 'while'] == [5]


def test_a_function_graph_takes_an_item() -> None:
    f = compiled('a = [0.1, 0.2]; near(a[m])', functions={'near': Resource({'k': 'float'}, 'float', ())})
    assert tree(f) == 'instance[near](%s)' % picked(*TENTHS[:2])


A = 'a = [0.1, 0.2, 0.3]\n'
ONCE = 'a name is bound once, and a list takes no new value'
USED = '`a` is a list of 3 items, which is only read, as in `a[i]`, or measured, `len(a)`'
KEPT = 'a list keeps the items it is bound with, and is only read, as in `a[i]`, or measured, `len(a)`'
SWIZZLE = 'reads an item of a list: a swizzle reads a component, '
INDEX = 'write a whole number from 0, the first item, to 2, the last'
FLOORED = 'write floor(%s / 2), or %s / 2 of two ints, which truncates'


@pytest.mark.parametrize(
    ('expression', 'message'),
    [
        # what a list holds
        ('a = []; a[0]', 'column 5: `[]` is empty: a list holds one item or more'),
        (
            'a = [[0.1, 0.2], [0.3, 0.4]]; a[0]',
            'column 6: `[0.1, 0.2]` is in a list, whose items are single values: write a vector, such as float2(x, y), or '
            'bind each list to a name of its own',
        ),
        (
            'a = [(0.1, 0.2), (0.3, 0.4)]; a[0]',
            'column 6: `(0.1, 0.2)` is in a list, whose items are single values: write a vector, such as float2(x, y), or '
            'bind each list to a name of its own',
        ),
        (
            'a = [f, v2]; a[0]',
            'column 9: `v2` is a float2, and `f` a float, where the items of a list are of one type: write float2(f, f)',
        ),
        (
            'a = [0, m, f]; a[0]',
            'column 12: `f` is a float, and `m` an int, where the items of a list are of one type: write float(m)',
        ),
        ('a = [f, b2]; a[0]', 'column 9: unknown name `b2`; the graph inputs are f, m, m3, s, v2, v3, v4'),
        (
            'a = [f, true]; a[0]',
            'column 9: `true` is a bool, and `f` a float, where the items of a list are of one type',
        ),
        ('a = [m, 0.5]; a[0]', 'column 9: `0.5` must be an int here, as `m` is: write float(m)'),
        ('a = [m, -1]; a[0]', 'column 9: `-1` is a negative int, which Designer computes wrongly: write float(m)'),
        (
            'a = [-1, 0, 1]; a[0]',
            'column 6: `-1` is a negative int, which Designer computes wrongly: write -1.0, and the items are floats',
        ),
        (
            'a = [float(k) for k in v2]; a[0]',
            'column 5: `[float(k) for k in v2]` is not part of the grammar: write each item',
        ),
        # a list anywhere but under an index or in len
        (A + 'a', 'line 2, column 1: ' + USED),
        (A + 'b = a\nb[0]', 'line 2, column 5: ' + USED),
        (A + 'a + 1', 'line 2, column 1: ' + USED),
        (A + 'length(a)', 'line 2, column 8: ' + USED),
        (A + 'a.x', 'line 2, column 1: ' + USED),
        (A + 'b = [a, a]\nb[0]', 'line 2, column 6: ' + USED),
        (A + 'x = f\nfor i in range(a):\n    x = x + 1\nx', 'line 3, column 16: ' + USED),
        ('a = [f]; a', 'column 10: `a` is a list of 1 item, which is only read, as in `a[i]`, or measured, `len(a)`'),
        (
            '[0.1, 0.2]',
            'column 1: a list is only read or measured: bind it to a name, `name = [...]`, then write `name[i]` or '
            '`len(name)`',
        ),
        (
            'f + [0.1, 0.2]',
            'column 5: a list is only read or measured: bind it to a name, `name = [...]`, then write `name[i]` or '
            '`len(name)`',
        ),
        # the index
        (A + 'a[3]', 'line 2, column 3: `3` is no index of `a`: ' + INDEX),
        (A + 'a[-1]', 'line 2, column 3: `-1` is no index of `a`: ' + INDEX),
        (A + 'a[1.5]', 'line 2, column 3: `1.5` is no index of `a`: ' + INDEX),
        (A + 'a[len(a)]', 'line 2, column 3: `len(a)` is no index of `a`: ' + INDEX),
        (A + 'a[1 - len(a)]', 'line 2, column 3: `1 - len(a)` is no index of `a`: ' + INDEX),
        (
            A + 'a[len(a) - 1.0]',
            'line 2, column 3: `len(a) - 1.0` is a float, where `a[len(a) - 1.0]` takes an int: write int(len(a) - 1.0)',
        ),
        (A + 'a[len(a) // 0]', 'line 2, column 3: `len(a) // 0` divides by 0'),
        (
            A + 'x = f\nfor i in range(len(a) % (3 - len(a))):\n    x = x + 1\nx',
            'line 3, column 16: `len(a) % (3 - len(a))` divides by 0',
        ),
        # `//` of anything else has no node, and `/` of two ints is one (REVIEW.md SRV-402)
        (A + 'a[m // 2]', 'line 2, column 3: `m // 2` is not part of the grammar: ' + FLOORED % ('m', 'm')),
        (
            A + 'a[len(a) // 2.0]',
            'line 2, column 3: `len(a) // 2.0` is not part of the grammar: write floor(len(a) / 2.0), or '
            'len(a) / 2.0 of two ints, which truncates',
        ),
        (A + 'k = 5\na[k]', 'line 3, column 3: `k` is no index of `a`: ' + INDEX),
        (A + 'a[f]', 'line 2, column 3: `f` is a float, where `a[f]` takes an int: write int(f)'),
        (A + 'a[v2]', 'line 2, column 3: `v2` is a float2, where `a[v2]` takes an int: write int(v2.x)'),
        (A + 'a[true]', 'line 2, column 3: `true` is a bool, where `a[true]` takes an int'),
        (A + 'a[0:2]', 'line 2, column 3: `0:2` is not part of the grammar: an index is one int'),
        (
            A + 'a[0, 1]',
            'line 2, column 3: `0, 1` is not part of the grammar: an index is one int',
        ),
        # something else under an index or in len
        ('f[0]', 'column 1: `f` is a float, and `f[0]` reads an item of a list'),
        (
            'v2[0]',
            'column 1: `v2` is a float2, and `v2[0]` ' + SWIZZLE + '`v2.x` the first',
        ),
        ('v2[1]', 'column 1: `v2` is a float2, and `v2[1]` ' + SWIZZLE + '`v2.x` the first'),
        (
            '($pos * 2)[m]',
            'column 2: `$pos * 2` is a float2, and `($pos * 2)[m]` ' + SWIZZLE + '`($pos * 2).x` the first',
        ),
        ('k = 2; k[0]', 'column 8: `k` is a number, and `k[0]` reads an item of a list'),
        ('len(f)', 'column 5: `f` is a float, and len counts the items of a list'),
        ('len(v2)', "column 5: `v2` is a float2, and len counts the items of a list: a vector's length is length(v2)"),
        (A + 'len(a, a)', 'line 2, column 1: len takes 1 argument, and `len(a, a)` gives 2'),
        ('a[0]', 'column 1: unknown name `a`; the graph inputs are f, m, m3, s, v2, v3, v4'),
        (
            '_pos = [0.1, 0.2]; _pos[0] + $pos[0]',
            'column 30: `$pos` is a float2, and `$pos[0]` ' + SWIZZLE + '`$pos.x` the first',
        ),
        # a list changed
        (A + 'a[0] = f\na[1]', 'line 2, column 1: `a[0] = f` is not part of the grammar: ' + KEPT),
        (A + 'a[0] += f\na[1]', 'line 2, column 1: `a[0] += f` is not part of the grammar: ' + KEPT),
        (A + 'a += [f]\na[1]', 'line 2, column 1: `a += [f]` is not part of the grammar: ' + KEPT),
        (A + 'a.append(f)\na[1]', 'line 2, column 1: `a.append(f)` is not part of the grammar: ' + KEPT),
        (A + 'a.index(m)', 'line 2, column 1: `a.index(m)` is not part of the grammar: ' + KEPT),
        (A + 'a[0] = f', 'line 2, column 1: `a[0] = f` is not part of the grammar: ' + KEPT),
        (A + 'a += [f]', 'line 2, column 1: `a += [f]` is not part of the grammar: ' + KEPT),
        (A + 'a.append(f)', 'line 2, column 1: `a.append(f)` is not part of the grammar: ' + KEPT),
        (A + 'a = [f]\na[0]', 'line 2, column 1: `a` is bound already, at line 1, column 1: ' + ONCE),
        (A + SUM % 'a = [f]', 'line 4, column 5: `a` is bound already, at line 1, column 1: ' + ONCE),
        (
            SUM % 'c = [f, x]\n    for j in range(2):\n        c = [f, f]\n        x = x + c[j]',
            'line 5, column 9: `c` is bound already, at line 3, column 5: ' + ONCE,
        ),
        (
            A + SUM % 'a[i] = x',
            'line 4, column 5: `a[i] = x` is not part of the grammar: ' + KEPT,
        ),
        (
            SUM % 'x = [f, f]',
            'line 3, column 9: `[f, f]` gives `x` a list, and it is a float from line 1, column 1 on: bind the list to a '
            'name of its own',
        ),
        (
            'x = 0.0\nfor i in range(3):\n    c = [f, x]\n    x = x + c[i]\nc[0]',
            'line 5, column 1: `c` is bound in a loop, at line 3, column 5, and holds its value from there to the end of '
            'the pass: bind it before the loop to read it in the next pass or after the loop',
        ),
        # Python's loop over the items
        (
            A + 'x = 0.0\nfor p in a:\n    x = x + p\nx',
            'line 3, column 1: `for p in a:` is not part of the grammar: loop over `range(len(a))`, and read each item by '
            'the counter, as in `a[i]`',
        ),
        (
            A + 'x = 0.0\nfor i in a:\n    x = x + i\nx',
            'line 3, column 1: `for i in a:` is not part of the grammar: loop over `range(len(a))`, and read each item by '
            'the counter, as in `a[i]`',
        ),
    ],
)
def test_each_mistake_with_a_list_is_refused(expression: str, message: str) -> None:
    assert refused(expression, INPUTS) == message
