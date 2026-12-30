"""function_compiler: `for` loops (ROADMAP item 159), compiled to Designer's `while` node. `compiled`
(test_function_compiler) checks each compiled function against what Designer computes wrongly in a loop, raising nothing
(`keeps_the_rules_of_loops`). What the loops compute is the functions category's to check, in Designer
(check_loops_compute_what_python_does)."""

from textwrap import dedent

import pytest
import test_function_compiler
from test_function_compiler import STATEMENT, refused, tree, unmarked

from conftest import BY_A_SCRIPT
from function_compiler import INT_MAX, Function, Node, Resource, compile_expression

# the graph inputs the loops read, by id: none named as a loop's counter
INPUTS = {
    'f': 'float',
    'v2': 'float2',
    'v3': 'float3',
    'v4': 'float4',
    'm': 'int',
    'm3': 'int3',
    's': 'string',
}


def compiled(
    expression: str,
    inputs: dict[str, str] = INPUTS,
    functions: dict[str, Resource] | None = None,
    images: bool = False,
    defining: str | None = None,
) -> Function:
    return test_function_compiler.compiled(expression, inputs, functions, images, defining)


def loop(source: str) -> str:
    return dedent(source).strip()


def variables(f: Function) -> dict[str, str]:
    """The variables a function sets, by name, `unmarked`, with their types."""
    return {str(n['constant']): n['type'] for n in nodes_unmarked(f) if n['definition'] == 'set'}


def nodes_unmarked(f: Function) -> list[Node]:
    """A function's nodes, each variable's name `unmarked`: the same for two texts that build the same."""
    return [{**n, 'constant': unmarked(n['constant'])} for n in f['nodes']]


def names(f: Function) -> set[str]:
    """The names of the variables a function sets, whole."""
    return {str(n['constant']) for n in f['nodes'] if n['definition'] == 'set'}


def test_a_loop_compiles_to_a_while_node_whose_values_pass_by_name() -> None:
    f = compiled(
        loop("""
            total = 0.0
            for i in range(3):
                total = total + f
            total
        """)
    )
    init = 'sequence(set[total.1](const_float1[0.0]), set[i.1](const_int1[0]))'
    end = 'gteq(get_integer1[i.1], const_int1[3])'  # asked before each pass: true ends the loop
    body = (
        'sequence(set[total.1](add(get_float1[total.1], get_float1[f])), '
        'set[i.1](add(get_integer1[i.1], const_int1[1])))'
    )
    assert tree(f) == 'sequence(while[3](%s, %s, %s), get_float1[total.1])' % (init, end, body)
    assert f['type'] == 'float'


# loops that compile: the source, the type of the result, and the variables set, each with its type
LOOPS = {
    'the index of the nearest': (
        """
        best = 9.0
        which = 0
        for i in range(16):
            d = length($pos - float2(float(i) / 16, 0.5))
            which = i if d < best else which
            best = min(best, d)
        float(which) + best
        """,
        'float',
        {'best.1': 'float', 'which.1': 'int', 'i.1': 'int', 'd.1': 'float'},
    ),
    # a value bound before the loop is one variable, read in the loop and after it; a number stays a number
    'values from outside, in the loop and after it': (
        """
        p = $pos * f
        half = 0.5
        total = float2(0, 0)
        for i in range(4):
            total = total + p * half + $pos + v2
        total * half + p + $pos + v2
        """,
        'float2',
        {'p.1': 'float2', 'total.1': 'float2', 'i.1': 'int'},
    ),
    'nested, the inner loop reading and changing names of both': (
        """
        total = 0.0
        for i in range(3):
            row = float(i) * f
            part = 0
            for j in range(4):
                cell = row + float(j)
                total = total + cell
                part = part + i
            total = total + float(part) + row
        total
        """,
        'float',
        {
            'total.1': 'float',
            'i.1': 'int',
            'row.1': 'float',
            'part.1': 'int',
            'j.1': 'int',
            'cell.1': 'float',
        },
    ),
    # each loop's own names end with it, so the next one may bind them again, with another type too
    'two in a row, naming alike': (
        """
        a = 0.0
        b = float2(0, 0)
        for i in range(3):
            d = float(i) + f
            a = a + d
        for i in range(5):
            d = v2 * a
            b = b + d
        d = b.x
        a + d
        """,
        'float',
        {
            'a.1': 'float',
            'b.1': 'float2',
            'i.1': 'int',
            'd.1': 'float',
            'i.2': 'int',
            'd.2': 'float2',
            'd.3': 'float',
        },
    ),
    'every type but a string': (
        """
        t = false
        a = int2(0, 0)
        b = int3(0, 0, 0)
        c4 = int4(0, 0, 0, 0)
        w = v4
        u = v3
        for i in range(2):
            t = not t
            a = a + 1
            b = b + m3
            c4 = c4 + 1
            w = w * f
            u = u + 1
        w if t else float4(u, float(a.x + b.y + c4.z))
        """,
        'float4',
        {
            't.1': 'bool',
            'a.1': 'int2',
            'b.1': 'int3',
            'c4.1': 'int4',
            'w.1': 'float4',
            'u.1': 'float3',
            'i.1': 'int',
        },
    ),
    'a string': (
        """
        name = s
        for i in range(2):
            name = name
        name
        """,
        'string',
        {'name.1': 'string', 'i.1': 'int'},
    ),
    # a number takes the type of the name it is given to
    'a number given in the loop': (
        """
        x = 1.0
        n = 0
        v = v2
        for i in range(3):
            x = 0
            n = 2
            v = 0
        v * (x + float(n))
        """,
        'float2',
        {'x.1': 'float', 'n.1': 'int', 'v.1': 'float2', 'i.1': 'int'},
    ),
    'passes that need no count': (
        """
        x = f
        for i in range(8):
            x = x * 0.5
        x
        """,
        'float',
        {'x.1': 'float', 'i.1': 'int'},
    ),
}


@pytest.mark.parametrize(('source', 'type_', 'held'), LOOPS.values(), ids=LOOPS)
def test_a_loop_compiles(source: str, type_: str, held: dict[str, str]) -> None:
    f = compiled(loop(source))
    assert (f['type'], variables(f)) == (type_, held)


def test_a_function_without_a_loop_sets_no_variable() -> None:
    assert variables(compiled('x = f * 2; x + x')) == {}


@pytest.mark.parametrize(('passes', 'cap'), [('0', 0), ('1', 1), ('40', 40), (str(INT_MAX), INT_MAX), ('n', 5)])
def test_the_cap_is_the_number_of_passes(passes: str, cap: int) -> None:
    # Designer stops at the cap, 32 on a new node, raising nothing (GUIDE.md, Functions: The while node)
    f = compiled('n = 5\nx = f\nfor i in range(%s):\n    x = x + 1\nx * n' % passes)
    [node] = [n for n in f['nodes'] if n['definition'] == 'while']
    assert node['constant'] == cap
    assert tree(f, node['inputs']['cond']) == 'gteq(get_integer1[i.1], const_int1[%d])' % cap


# what runs together shares its variables: a function and the function graphs it calls, the functions of a node's
# parameters, and in an FX-Map those of a node and of the nodes below it (REVIEW.md SRV-404, SRV-405, SRV-408). So the
# names of two functions differ:
def test_two_texts_share_no_variable() -> None:
    # one that starts like the other, of the same names
    source = 'x = k\na = [k, 0.5]\nfor i in range(2):\n    x = x + a[i]\nx'
    f, other = compiled(source, {'k': 'float'}), compiled(source + ' * 2', {'k': 'float'})
    assert variables(f) == variables(other) == {'x.1': 'float', 'a.1.0': 'float', 'i.1': 'int'}
    assert not names(f) & names(other)


def test_one_text_of_two_types_shares_the_variables_of_one_type_alone() -> None:
    # as in two function graphs of one text, an input a float in one and a float2 in the other
    source = 'x = k\na = [k, 0.5]\nfor i in range(2):\n    x = x + a[i]\nx'
    f, f2 = compiled(source, {'k': 'float'}), compiled(source, {'k': 'float2'})
    assert [unmarked(name) for name in names(f) & names(f2)] == ['i.1']


def test_a_text_kept_gives_the_names_it_was_built_with() -> None:
    # describe_graph compiles it again, on another day: names written down, the same whatever builds it, a node's own
    # function or a function graph, which the nodes keep once it is renamed (REVIEW.md SRV-404, SRV-405)
    source = 'x = k\nfor i in range(3):\n    x = x + near(x)\nx'
    near = {'near': Resource({'k': 'float'}, 'float', ())}
    for defining in ('far', 'other', None):
        assert names(compiled(source, {'k': 'float'}, near, defining=defining)) == {'x.1.00ab52b6', 'i.1.b693ef75'}


def test_the_function_lists_what_its_loops_sample_and_read() -> None:
    f = compiled('x = 0.0\nfor i in range(3):\n    x = x + sample_lum(2, $pos) * $size.x\nx', images=True)
    assert (f['samples'], f['variables']) == ([2], ['$pos', '$size'])


def test_a_function_says_whether_it_holds_a_loop_or_calls_a_function_graph_that_does() -> None:
    # by the while node, whatever its variables are called (REVIEW.md SRV-410, SRV-417)
    functions = {
        'looped': Resource({}, 'float', (), loops=True),
        'calling': Resource({}, 'float', ('looped',)),
        'plain': Resource({}, 'float', ()),
    }
    for expression, loops in (
        ('x = 0.0\nfor i in range(3):\n    x = x + 0.1\nx', True),
        ('looped()', True),
        ('calling()', True),
        ('plain()', False),
        ('x = 0.0\nfor i in range(3):\n    x = x + 0.1\nplain()', False),  # a loop the result doesn't use
    ):
        assert compile_expression(expression, INPUTS, functions)['loops'] is loops, expression


SUM = 'x = 0.0\nfor i in range(3):\n    %s\nx'  # a loop over one statement, on line 3
ONCE = 'a name is bound once, and a loop gives a new value only to one bound before it'
PASSES = 'the number of passes: write a whole number, 0 or more'
LOOP_BY_A_SCRIPT = BY_A_SCRIPT % 'build a loop that ends on a test'


@pytest.mark.parametrize(
    ('expression', 'message'),
    [
        # what a loop goes over
        (
            'x = f\nfor i in f:\n    x = x + i\nx',
            'line 2, column 1: `for i in f:` is not part of the grammar: write `for i in range(N):`, N the number of '
            'passes',
        ),
        (
            'x = f\nfor i in range(1, 5):\n    x = x + 1\nx',
            'line 2, column 10: `range(1, 5)`: range takes one number, the passes, and `i` counts them from 0: compute '
            'another start or step from `i` in the loop',
        ),
        (
            'x = f\nfor i in range():\n    x = x + 1\nx',
            'line 2, column 10: `range()`: range takes one number, the passes, and `i` counts them from 0: compute '
            'another start or step from `i` in the loop',
        ),
        ('x = f\nfor i in range(-1):\n    x = x + 1\nx', 'line 2, column 16: `-1` must be ' + PASSES),
        ('x = f\nfor i in range(2.0):\n    x = x + 1\nx', 'line 2, column 16: `2.0` must be ' + PASSES),
        (
            'x = f\nfor k in range(m):\n    x = x + 1\nx',
            'line 2, column 16: `m` is an int computed as the function runs, and range takes a number written in the '
            'expression: write the most passes there, and leave a name as it is in the passes past `m`, as in `name = '
            'name if done else value`' + LOOP_BY_A_SCRIPT,
        ),
        (
            'x = f\nfor k in range(16 / 2):\n    x = x + 1\nx',
            'line 2, column 16: `16 / 2` is a float computed as the function runs, and range takes a number written in '
            'the expression: write the most passes there, and leave a name as it is in the passes past `16 / 2`, as in '
            '`name = name if done else value`' + LOOP_BY_A_SCRIPT,
        ),
        (
            'x = f\nfor i in range(2147483648):\n    x = x + 1\nx',
            "line 2, column 16: `2147483648` is above 2147483647, the most passes Designer's `while` node holds",
        ),
        (
            'x = f\nfor i, j in range(3):\n    x = x + 1\nx',
            'line 2, column 1: `for i, j in range(3):` is not part of the grammar: write `for i in range(N):`, N the '
            'number of passes',
        ),
        (
            'x = f\nfor i in range(3):\n    x = x + 1\nelse:\n    x = f\nx',
            'line 2, column 1: `for i in range(3):` has an `else`, which is not part of the grammar: write its lines '
            'after the loop',
        ),
        # Python's other statements
        (
            'x = f\nwhile x < 1:\n    x = x + 1\nx',
            'line 2, column 1: `while x < 1:` is not part of the grammar: write `for i in range(N):`, N the most '
            'passes, and leave a name as it is once done, as in `name = name if done else value`' + LOOP_BY_A_SCRIPT,
        ),
        (
            SUM % 'break',
            'line 3, column 5: `break` is not part of the grammar: a loop makes all its passes, so leave a name as it is '
            'once done, as in `name = name if done else value`' + LOOP_BY_A_SCRIPT,
        ),
        (
            SUM % 'if f > 0: x = x + 1',
            'line 3, column 5: `if f > 0:` is not part of the grammar: write `name = value if f > 0 else other`',
        ),
        (SUM % 'x += f', 'line 3, column 5: `x += f` is not part of the grammar: write `x = x + f`'),
        (SUM % 'x *= f + 1', 'line 3, column 5: `x *= f + 1` is not part of the grammar: write `x = x * (f + 1)`'),
        # only a name bound before the loop can be given a new value under its own name
        (
            SUM % 'd = f\n    d += f\n    x = d',
            'line 4, column 5: `d += f` is not part of the grammar: write `name = d + f`',
        ),
        (SUM % 'i += 1', 'line 3, column 5: `i += 1` is not part of the grammar: write `name = i + 1`'),
        (
            'x = 0\nfor i in range(3):\n    x += 1\nx',
            'line 3, column 5: `x += 1` is not part of the grammar: write `x = x + 1`',
        ),
        (
            SUM % 'pass',
            'line 3, column 5: `pass`' + STATEMENT,
        ),
        (
            SUM % 'x + f',
            'line 3, column 5: `x + f` gives a value nothing reads: bind it to a name (`name = value`)',
        ),
        (
            'x = f\nfor i in range(3):\nx',
            "line 3, column 1: expected an indented block after 'for' statement on line 2",
        ),
        (
            'x = f; for i in range(3): x = x + 1\nx',
            'line 1, column 8: invalid syntax: a `for` starts a line of its own',
        ),
        (
            'x = f\nfor i in range(3):\n    x = x + 1',
            'line 2, column 1: `for i in range(3):` is a loop: the last statement gives the result, so end with a name '
            'the loop gave a value',
        ),
        # names
        (
            'x = 0.0\nfor i in range(3):\n    d = f\n    x = x + d\nx + d',
            'line 5, column 5: `d` is bound in a loop, at line 3, column 5, and holds its value from there to the end '
            'of the pass: bind it before the loop to read it in the next pass or after the loop',
        ),
        (
            'x = 0.0\nfor i in range(3):\n    x = x + d\n    d = f\nx',
            'line 3, column 13: `d` is bound in a loop, at line 4, column 5, and holds its value from there to the end '
            'of the pass: bind it before the loop to read it in the next pass or after the loop',
        ),
        (
            'x = 0.0\nfor k in range(3):\n    x = x + 1\nx + float(k)',
            'line 4, column 11: `k` counts the passes of the loop at line 2, column 5, which only its body reads: bind '
            'another name before the loop, and give it `k` in the body',
        ),
        (
            'x = 0.0\nfor k in range(3):\n    k = 2\nx',
            'line 3, column 5: `k` counts the passes of the loop at line 2, column 5: bind another name',
        ),
        (
            'x = 0.0\nfor k in range(3):\n    for j in range(3):\n        k = 2\nx',
            'line 4, column 9: `k` counts the passes of the loop at line 2, column 5: bind another name',
        ),
        (
            'x = 0.0\nfor k in range(3):\n    for k in range(3):\n        x = x + 1\nx',
            'line 3, column 9: `k` counts the passes of the loop at line 2, column 5: bind another name',
        ),
        (  # bound in the outer body, then given a value in the inner one: its first place is the one to move
            'x = 0.0\nfor k in range(3):\n    part = 0.0\n    for j in range(3):\n        part = part + f\n    x = x + part\npart',
            'line 7, column 1: `part` is bound in a loop, at line 3, column 5, and holds its value from there to the end '
            'of the pass: bind it before the loop to read it in the next pass or after the loop',
        ),
        (  # each `$` and `#` is read as `_`
            '_pos = v2\nfor k in range(3):\n    $pos = v2\n_pos',
            "line 3, column 5: `$pos` is Designer's variable: it can't be bound",
        ),
        (
            'for k in range(3):\n    d = f\n    d = d + 1\nd',
            'line 3, column 5: `d` is bound already, at line 2, column 5: ' + ONCE,
        ),
        (
            'x = 0.0\nfor k in range(3):\n    d = f\n    d = d + 1\n    x = x + d\nx',
            'line 4, column 5: `d` is bound already, at line 3, column 5: ' + ONCE,
        ),
        (
            'x = 0.0\nfor k in range(3):\n    x = x + 1\nx = x * 2\nx',
            'line 4, column 1: `x` is bound already, at line 1, column 1: a name is bound once',
        ),
        (
            'x = 0.0\nfor f in range(3):\n    x = x + 1\nx',
            'line 2, column 5: `f` is a graph input: bind another name',
        ),
        (
            'x = 0.0\nfor $pos in range(3):\n    x = x + 1\nx',
            "line 2, column 5: `$pos` is Designer's variable: it can't be bound",
        ),
        # a comment written without its space, in a loop's body
        (
            'x = 0.0\nfor k in range(3):\n    #done\n    x = x + y\nx',
            "line 3, column 5: `#done` starts its statement and reads as an input value's name, which the node lacks: "
            'a comment starts with `# `',
        ),
        # types
        (
            'x = f\nfor k in range(3):\n    x = v2\nx',
            'line 3, column 9: `v2` gives `x` a float2, and it is a float from line 1, column 1 on: write v2.x',
        ),
        # never int(...), which drops what a float adds in each pass (REVIEW.md SRV-398)
        (
            'x = m\nfor k in range(3):\n    x = float(x) + 0.5\nx',
            'line 3, column 9: `float(x) + 0.5` gives `x` a float, and it is an int from line 1, column 1 on: bind it '
            'there to a float',
        ),
        (
            'x = int2(m, 1)\nfor k in range(3):\n    x = v2\nx',
            'line 3, column 9: `v2` gives `x` a float2, and it is an int2 from line 1, column 1 on: bind it there to a '
            'float2',
        ),
        # one a number starts: the number says the type
        (
            'x = 0\nfor k in range(3):\n    x = float(x) + f\nx',
            'line 3, column 9: `float(x) + f` gives `x` a float, and it is an int from line 1, column 1 on: write it '
            'there as 0.0',
        ),
        (
            'x = 2\nfor k in range(3):\n    x = v2\nx',
            'line 3, column 9: `v2` gives `x` a float2, and it is an int from line 1, column 1 on: write it there as '
            'float2(2.0, 2.0)',
        ),
        (
            'x = 0\nfor k in range(3):\n    x = x + f\nx',
            'line 3, column 9: `x + f` mixes an int (`x`) and a float (`f`): write float(x), or start `x` as 0.0 at '
            'line 1, column 1',
        ),
        (
            't = m / 8\nx = 0\nfor k in range(3):\n    x = x + f\nx + t',
            'line 4, column 9: `x + f` mixes an int (`x`) and a float (`f`): write float(x), or start `x` as 0.0 at '
            'line 2, column 1; a / b of two ints truncates, and float(a) / float(b) keeps the fraction',
        ),
        (
            'x = 0\nfor k in range(3):\n    x = 0.5\nx',
            'line 3, column 9: `0.5` gives `x` a float, and it is an int from line 1, column 1 on: write it there as '
            '0.0',
        ),
        (
            'x = m\nfor k in range(3):\n    x = 0.5\nx',
            'line 3, column 9: `0.5` gives `x` a float, and it is an int from line 1, column 1 on: bind it there to a '
            'float',
        ),
        (
            'x = 0\nfor k in range(3):\n    x = x + 0.5\nx',
            'line 3, column 13: `0.5` must be an int here, as `x` is: write float(x), or start `x` as 0.0 at line 1, '
            'column 1',
        ),
        (
            'x = -1\nfor k in range(3):\n    x = k\nx',
            'line 1, column 5: `-1` is a negative int, which Designer computes wrongly: compute it in floats',
        ),
    ],
)
def test_each_mistake_in_a_loop_is_refused(expression: str, message: str) -> None:
    assert refused(expression, INPUTS) == message
