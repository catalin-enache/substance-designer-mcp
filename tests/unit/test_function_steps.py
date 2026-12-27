"""function_compiler: compile_steps, a function followed by some of its named steps, for node_stats' `steps` (ROADMAP item
146). What the nodes compute, bit for bit, is the measure category's to check, in Designer (measure/steps.py), and what
node_stats does with them test_node_steps's."""

import re
from textwrap import dedent

import pytest
from test_function_compiler import INPUTS, keeps_the_rules_of_loops, tree, upstream

from function_compiler import ExpressionError, Function, Resource, Steps, compile_expression, compile_steps

FUNCTIONS = {
    'noisy': Resource({'x': 'float'}, 'float', (), rand=True),
    'noisy2': Resource({'x': 'float'}, 'float2', (), rand=True),
    'calling2': Resource({'x': 'float'}, 'float2', ('noisy',)),
    'plain': Resource({'x': 'float'}, 'float', ()),
    'plain2': Resource({'x': 'float'}, 'float2', ()),
    'mixing': Resource({'v': 'float2'}, 'float2', ()),
}


def stepped(text: str, *names: str) -> Steps:
    """compile_steps' result, checked whole: every node feeds one of its reads, each by earlier ones, and each read keeps
    the rules of loops."""
    steps = compile_steps(dedent(text).strip(), names, INPUTS, FUNCTIONS)
    nodes = steps['nodes']
    assert all(source < k for k, n in enumerate(nodes) for source in n['inputs'].values())
    assert upstream(read(steps, 0), steps['reads']) == set(range(len(nodes)))
    for k in range(len(steps['reads'])):
        keeps_the_rules_of_loops(alone(read(steps, k)))
    assert [s.name for s in steps['steps']] == list(dict.fromkeys(names))
    return steps


def placed(steps: Steps) -> str:
    """Each step with where its numbers are, `read.channel`, one after the other, `*` after one read apart."""
    return ' '.join(
        '%s:%s' % (s.name, ','.join('%d.%d%s' % (p.read, p.channel, '*' if p.apart else '') for p in s.parts))
        for s in steps['steps']
    )


def read(steps: Steps, k: int) -> Function:
    """The function that read `k` computes."""
    nodes, output = steps['nodes'], steps['reads'][k]
    return {
        'type': nodes[output]['type'],
        'nodes': nodes,
        'output': output,
        'samples': [],
        'variables': [],
        'text': None,
    }


def alone(f: Function) -> Function:
    """`f` without the nodes that don't feed its output, those of the other reads."""
    kept = sorted(upstream(f, [f['output']]))
    nodes = [f['nodes'][k] for k in kept]
    return {
        **f,
        'nodes': [{**n, 'inputs': {i: kept.index(source) for i, source in n['inputs'].items()}} for n in nodes],
        'output': kept.index(f['output']),
    }


def given(steps: Steps, k: int = 0) -> str:
    """What read `k` gives once the function has run, both arms of its condition alike."""
    f = read(steps, k)
    last = f['nodes'][f['nodes'][f['output']]['inputs']['seqlast']]
    one, other = tree(f, last['inputs']['ifpath']), tree(f, last['inputs']['elsepath'])
    assert last['definition'] == 'ifelse' and one == other
    return one


def test_a_step_is_given_once_the_whole_function_has_run() -> None:
    # the condition reads the whole result, and changes nothing but that (function_compiler's docstring, Steps: read apart,
    # a rand of the function drew another value)
    text = 'a = f * 2; d = a + rand(1); d * a'
    whole = tree(compile_expression(text, INPUTS))
    steps = stepped(text, 'a')
    four = 'vector4(vector3(vector2(%s, const_float1[0.0]), const_float1[0.0]), const_float1[0.0])' % (
        'mul(get_float1[f], const_float1[2.0])'
    )
    assert tree(read(steps, 0)) == 'sequence(%s, ifelse(lr(%s, const_float1[1e+30]), %s, %s))' % (
        whole,
        whole,
        four,
        four,
    )
    assert placed(steps) == 'a:0.0'


def test_a_colour_result_is_read_whole() -> None:
    # every component: a rand in one left out drew another value
    whole = 'get_float4[c]'
    steps = stepped('a = f * 2; c + float4(a, a, a, 1) * 0', 'a')
    f = read(steps, 0)
    [condition] = [n for n in f['nodes'] if n['definition'] == 'lr']
    size = f['nodes'][condition['inputs']['a']]
    assert size['definition'] == 'dot' and size['inputs']['a'] == size['inputs']['b']
    assert whole in tree(f, size['inputs']['a'])


def test_a_functions_loops_run_before_its_steps() -> None:
    # the result is a variable of the function's own too, as no step shares a node with another
    text = """
        k = f * 3
        total = 0.0
        for j in range(4):
            t = rand(1) * k
            total = total + t
        total + k
    """
    function = compile_expression(dedent(text).strip(), INPUTS)
    whole = tree(function)
    steps = stepped(text, 'total', 'k')
    f = read(steps, 0)
    before, last = whole.removeprefix('sequence(').removesuffix(')').rsplit(', add(', 1)
    result = 'get_float1[result.1]'
    assert tree(f).startswith('sequence(sequence(%s, set[result.1](add(%s)), ifelse(lr(%s, ' % (before, last, result))
    assert given(steps) == (
        'vector4(vector3(vector2(get_float1[total.1], get_float1[k.1]), const_float1[0.0]), const_float1[0.0])'
    )
    # the variables keep the names that the function's nodes hold, the hash of its text included
    theirs = {n['constant'] for n in function['nodes'] if n['definition'] == 'set'}
    assert theirs < {n['constant'] for n in f['nodes'] if n['definition'] == 'set'}


def test_a_loop_function_with_a_name_result_keeps_the_two_apart() -> None:
    steps = stepped('result = f; x = 0.0\nfor j in range(2):\n    x = x + result\nx * 2', 'result')
    f = read(steps, 0)
    assert given(steps).count('get_float1[result.1]') == 1
    assert 'lr(get_float1[result.2]' in tree(f)


ZERO = 'const_float1[0.0]'
# by the step's type: the text binding `h`, and what a read gives of it
TYPES = {
    'float': ('h = f * g', 'vector4(vector3(vector2(mul(get_float1[f], get_float1[g]), Z), Z), Z)'),
    'float2': ('h = v2 + v2', 'vector4(vector3(add(get_float2[v2], get_float2[v2]), Z), Z)'),
    'float3': ('h = v3', 'vector4(get_float3[v3], Z)'),
    'float4': ('h = c', 'get_float4[c]'),
    'int': ('h = i + i', 'vector4(vector3(vector2(tofloat(add(get_integer1[i], get_integer1[i])), Z), Z), Z)'),
    'int2': ('h = i2', 'vector4(vector3(tofloat2(get_integer2[i2]), Z), Z)'),
    'int3': ('h = i3', 'vector4(tofloat3(get_integer3[i3]), Z)'),
    'int4': ('h = int4(i3, i)', 'tofloat4(ivector4(get_integer3[i3], get_integer1[i]))'),
    'bool': ('h = b', 'vector4(vector3(vector2(ifelse(get_bool[b], const_float1[1.0], Z), Z), Z), Z)'),
}
# a float that needs each `h`, for the result
USED = {
    'float': 'h',
    'int': 'float(h)',
    'float2': 'h.x',
    'float3': 'h.x',
    'float4': 'h.x',
    'int2': 'float(h.x)',
    'int3': 'float(h.x)',
    'int4': 'float(h.x)',
    'bool': 'f if h else g',
}


@pytest.mark.parametrize('type_', TYPES)
def test_each_type_is_read_as_floats(type_: str) -> None:
    text, expected = TYPES[type_]
    steps = stepped('%s\n%s' % (text, USED[type_]), 'h')
    assert given(steps) == expected.replace('Z', ZERO)
    [step] = steps['steps']
    assert step.type == type_ and placed(steps) == 'h:' + ','.join('0.%d' % i for i in range(len(step.parts)))
    assert len(step.parts) == (int(type_[-1]) if type_[-1] in '234' else 1)


def test_a_number_is_an_int_when_an_int_can_hold_it() -> None:
    text = 'a = 3; h = 2.5; d = -1; e = 4294967296; f * a * h * d * e'
    steps = stepped(text, 'a', 'h', 'd', 'e')
    assert [(s.name, s.type) for s in steps['steps']] == [('a', 'int'), ('h', 'float'), ('d', 'float'), ('e', 'float')]
    assert given(steps) == (
        'vector4(vector3(vector2(tofloat(const_int1[3]), const_float1[2.5]), const_float1[-1.0]), '
        'const_float1[4294967296.0])'
    )


def test_a_constant_declared_above_the_text_is_a_step() -> None:
    text = 'k: const = float2(0.5, 2)\n#v: const = float(3)\na = k.x * #v\na'
    steps = stepped(text, 'k', 'a', '#v')
    assert given(steps) == (
        'vector4(vector3(const_float2[0.5, 2.0], mul(swizzle1[0](const_float2[0.5, 2.0]), const_float1[3.0])), '
        'const_float1[3.0])'
    )


def test_four_numbers_go_in_each_read_a_step_never_split() -> None:
    steps = stepped('a = f; p = v2; q = v3; r = c; z = a + p.x + q.x + r.x; z', *('a', 'p', 'q', 'r', 'z', 'a'))
    # a step named twice is read once
    assert placed(steps) == 'a:0.0 p:0.1,0.2 q:1.0,1.1,1.2 r:2.0,2.1,2.2,2.3 z:3.0'
    assert len(steps['reads']) == 4
    assert given(steps, 0) == 'vector4(vector3(get_float1[f], get_float2[v2]), const_float1[0.0])'
    assert given(steps, 2) == 'get_float4[c]'


PAIR = 'n = float2(rand(1), rand(1)); '


@pytest.mark.parametrize(
    ('text', 'names', 'expected'),
    [
        # `d` on one side of a condition: read with the others, it changed the draws of `k` (measure/steps.py). What is
        # read apart comes after the rest
        ('d = rand(1); m = d if f > 0.5 else g; k = rand(1); m + k', 'm d k', 'm:0.0 d:1.0* k:0.1'),
        ('d = rand(1); m = g if f > 0.5 else d * 2; k = rand(1); m + k', 'd m k', 'd:1.0* m:0.0 k:0.1'),
        # through a step of its own, or in a condition inside another's arm
        ('d = rand(1) + f; e = d * 2; m = e if f > 0.5 else g; m', 'd e m', 'd:1.0* e:2.0* m:0.0'),
        # an argument, which the function graph called may read on one side; and a call's own rand, also in one it calls
        ('d = rand(1); m = plain(d); m', 'm d', 'm:0.0 d:1.0*'),
        ('d = noisy(f); m = d if f > 0.5 else g; m', 'm d', 'm:0.0 d:1.0*'),
        ('p = calling2(f); p.x', 'p', 'p:0.0,1.0*'),
        # any component of an argument may give any of the call's
        ('u = float2(rand(1), f); p = mixing(u); p.x', 'p', 'p:0.0,1.0*'),
        # a component the result doesn't use (REVIEW.md SRV-470), through what computes each component apart too
        (PAIR + 'k = rand(1); float4(n.x, k, 0, 1)', 'n k', 'n:0.0,1.0* k:0.1'),
        (PAIR + 'm = (n * 2 + sqrt(n)).yx.y; m', 'n m', 'n:0.0,1.0* m:0.1'),
        (PAIR + 'm = float4(f, n, 1); m.z', 'n m', 'n:1.0*,0.0 m:0.1,2.0*,0.2,0.3'),
        ('p = noisy2(f); p.y', 'p', 'p:1.0*,0.0'),
        # one component on one side of a condition, the other computed at every pixel, which it would have changed
        ('d = rand(1); e = rand(1); v = float2(d, e); float4(v.x if f > 0.5 else g, v.y, 0, 1)', 'v', 'v:1.0*,0.0'),
        # computed at every pixel, as a condition is, or with no rand to draw
        ('d = rand(1); m = d if d > 0.5 else g; m', 'd m', 'd:0.0 m:0.1'),
        ('d = sin(f); m = d if f > 0.5 else g; k = rand(1); m + k', 'd m k', 'd:0.0 m:0.1 k:0.2'),
        ('d = plain(f); p = plain2(f); d * p.x if f > 0.5 else g', 'd p', 'd:0.0 p:0.1,0.2'),
        # `h` is the function's own at every pixel, and so what one side computes of it (REVIEW.md SRV-471)
        ('h = rand(1); a = h * 2; a if h > 0.5 else 0.0', 'a h', 'a:0.0 h:0.1'),
        # each component used, by itself or by what needs them all
        (PAIR + 'n.x + n.y', 'n', 'n:0.0,0.1'),
        (PAIR + 'length(n)', 'n', 'n:0.0,0.1'),
        (PAIR + 'sample(0, n).x', 'n', 'n:0.0,0.1'),
        # each name of a function holding a loop is set, so computed at every pixel
        ('d = rand(1); m = d if f > 0.5 else g; x = 0.0\nfor j in range(2):\n    x = x + m\nx', 'd m', 'd:0.0 m:0.1'),
        (PAIR + 'x = 0.0\nfor j in range(2):\n    x = x + n.x\nx', 'n', 'n:0.0,0.1'),
        ('a = rand(1); points = [a, 0.5]; x = 0.0\nfor j in range(2):\n    x = x + points[1]\nx', 'a', 'a:0.0'),
    ],
)
def test_a_step_whose_rand_the_function_may_not_draw_is_read_apart(text: str, names: str, expected: str) -> None:
    assert placed(stepped(text, *names.split())) == expected


def test_a_component_read_apart_is_the_only_one_of_its_read() -> None:
    steps = stepped('d = rand(1); v = float2(d, rand(2)); float4(v.x if f > 0.5 else g, v.y, 0, 1)', 'v')
    pair = 'vector2(rand(const_float1[1.0]), rand(const_float1[2.0]))'
    four = 'vector4(vector3(vector2(swizzle1[%%d](%s), Z), Z), Z)'.replace('Z', ZERO) % pair
    assert [given(steps, 0), given(steps, 1)] == [four % 1, four % 0]


def test_what_the_result_doesnt_use_gets_no_nodes() -> None:
    # as in the function read: a rand built for it would change the draws of the others
    text = """
        x = 0.0
        stray = rand(1)
        for j in range(3):
            stray = stray + rand(1)
            x = x + f
        x
    """
    assert 'stray' not in tree(read(stepped(text, 'x'), 0)) and 'rand' not in tree(read(stepped(text, 'x'), 0))


LOOPED = """
    n = 4
    points = [v2, v2 * 2]
    h = f * n
    stray = h + 1
    x = points[1].x
    for j in range(4):
        half = 0.5
        near = [x, h]
        lost = x + 1
        t = x * h * half * near[1]
        x = x + t
    x
"""
NESTED = """
    x = f
    for q in range(3):
        u = x * 2
        for j in range(2):
            t = u + float(j)
            u = u * t
            x = x + t
        x = x + u
    x
"""


def names_set(f: Function) -> list[str]:
    """The variables that `f` sets, in the order it runs them, each without its hash."""
    return re.findall(r'set\[([^\]]+)\]', tree(f))


def test_a_step_at_a_pass_is_kept_as_the_pass_ends() -> None:
    text = """
        x = f
        for j in range(4):
            t = x * g
            x = x + t
        x
    """
    steps = stepped(text, 't@2')
    f = read(steps, 0)
    assert given(steps) == 'vector4(vector3(vector2(get_float1[t@2.1], Z), Z), Z)'.replace('Z', ZERO)
    # the last thing the body does, but for its counter; what it holds before is set as the function starts
    assert (
        'set[x.1](add(get_float1[x.1], get_float1[t.1]))), '
        'set[t@2.1](ifelse(eq(get_integer1[j.1], const_int1[2]), get_float1[t.1], get_float1[t@2.1]))), '
        'set[j.1](add(get_integer1[j.1], const_int1[1]))'
    ) in tree(f)
    assert names_set(f)[0] == 't@2.1' and 'set[t@2.1](const_float1[0.0])' in tree(f)
    assert [(s.name, s.type) for s in steps['steps']] == [('t@2', 'float')] and placed(steps) == 't@2:0.0'


@pytest.mark.parametrize('text', [LOOPED, NESTED])
def test_the_steps_at_passes_leave_the_functions_own_as_they_are(text: str) -> None:
    names = ['t@0', 'x@1', 'x', 't@3'] if text is LOOPED else ['t@0,0', 'x@1', 'x', 't@2,1', 'u@0', 'u@0,1']
    own = names_set(compile_expression(dedent(text).strip(), INPUTS))
    theirs = names_set(read(stepped(text, *names), 0))
    assert [n for n in theirs if '@' not in n] == [*own, 'result.1']


def test_a_step_at_a_pass_of_nested_loops_asks_for_each_counter() -> None:
    steps = stepped(NESTED, 't@2,1', 'u@1', 'u@1,0')
    whole = tree(read(steps, 0))
    q, j = 'eq(get_integer1[q.1], const_int1[%d])', 'eq(get_integer1[j.1], const_int1[%d])'
    kept = 'set[%s.1](ifelse(%s, get_float1[%s.1], get_float1[%s.1]))'
    of_t = kept % ('t@2,1', 'and(%s, %s)' % (q % 2, j % 1), 't', 't@2,1')
    of_u = kept % ('u@1,0', 'and(%s, %s)' % (q % 1, j % 0), 'u', 'u@1,0')
    outer = kept % ('u@1', q % 1, 'u', 'u@1')
    # the inner loop's before its counter is raised, the outer loop's before its own
    assert whole.index(of_t) < whole.index(of_u) < whole.index('set[j.1](add(')
    assert whole.index('set[j.1](add(') < whole.index(outer) < whole.index('set[q.1](add(')


def test_steps_at_passes_go_with_the_others_in_their_order() -> None:
    steps = stepped(LOOPED, 'h', 't@0', 'x', 'n', 't@3', 'x@1', 't@0')
    assert placed(steps) == 'h:0.0 t@0:0.1 x:0.2 n:0.3 t@3:1.0 x@1:1.1'
    # with a space too, as one writes a list, and read once
    assert placed(compile_steps(dedent(NESTED).strip(), ['t@1, 0', 't@1,0'], INPUTS, {})) == 't@1,0:0.0'


# what the variable of a step of each type holds until its pass, which nothing reads
ZEROS = {
    'float': 'const_float1[0.0]',
    'float2': 'const_float2[0.0, 0.0]',
    'float3': 'const_float3[0.0, 0.0, 0.0]',
    'float4': 'const_float4[0.0, 0.0, 0.0, 0.0]',
    'int': 'const_int1[0]',
    'int2': 'const_int2[0, 0]',
    'int3': 'const_int3[0, 0, 0]',
    'int4': 'const_int4[0, 0, 0, 0]',
    'bool': 'const_bool[False]',
}


@pytest.mark.parametrize('type_', TYPES)
def test_each_type_is_kept_at_a_pass(type_: str) -> None:
    steps = stepped('x = 0.0\nfor q in range(3):\n    %s\n    x = x + (%s)\nx' % (TYPES[type_][0], USED[type_]), 'h@1')
    assert [(s.name, s.type) for s in steps['steps']] == [('h@1', type_)]
    assert 'set[h@1.1](%s)' % ZEROS[type_] in tree(read(steps, 0))


# --- the refusals

GIVEN = '; its steps are n, h and x; at a pass of its loops, half@0 and t@0'
NONE_READ = '; its result uses no name that can be read'
PASSES = '`for j in range(4):` makes 4 passes, so write `%s@0` to `%s@3`'
EACH = '`for q in range(3):` makes 3 passes, `for j in range(2):` makes 2 passes, so write `%s@0,0` to `%s@2,1`'
CHANGES = '`%s` asks for a value inside a loop, which changes with the pass: '
NO_PASS = '`%s` names no pass that gives `%s` a value: '
TWICE = """
    x = f
    for q in range(2):
        t = x * 2
        x = x + t
    for j in range(3):
        t = x * 3
        x = x + t
    x
"""
# `t` is of the loop inside the last one alone: nothing uses the first (REVIEW.md SRV-480)
DEEPER = """
    x = f
    for q in range(3):
        t = x
        x = x + 1
    for q in range(3):
        for j in range(2):
            t = x * 2
            x = x + t
    x
"""
AGAIN = 'x = f\nfor j in range(4):\n    t = x * 0.5\n    x = x + t\nt = x + 1\nx'
IN_TWO = (
    '`%s` is given a value in 2 loops, one after the other, at line 2, column 1 and line 5, column 1, so a pass does not '
    'tell which: '
)
OWN_NAME = IN_TWO + 'give it a name of its own in each'
# renamed, `x` would no longer go from one loop to the next (REVIEW.md SRV-478)
FIRST_NAMED = (
    IN_TWO + 'in the loop you want, name the value first, as in `a = %s + 1` then `%s = a`, and ask for `a` at a pass'
)
UNUSED = "the function doesn't compute `%s`, as its result doesn't use it"
A_LIST = '`%s` is a list of 2 items, not one value: name a step that reads the item'
A_TEXT = '`%s` is a text, not a number'
TEXT_IN_A_LOOP = 'x = f\nfor j in range(2):\n    k = s\n    x = x + noise(k)\nx'


@pytest.mark.parametrize(
    ('text', 'name', 'message'),
    [
        (LOOPED, 'nope', 'the function has no step `nope`' + GIVEN),
        ('a = f; a * a', 'nope', 'the function has no step `nope`; its step is a'),
        (LOOPED, '$pos', 'the function has no step `$pos`' + GIVEN),
        (LOOPED, 'f', 'the function has no step `f`' + GIVEN),  # an input
        (LOOPED, '', 'the function has no step ``' + GIVEN),
        (LOOPED, 'nope@2', 'the function has no step `nope`' + GIVEN),
        ('for j in range(2):\n    t = f\nf', 'x', 'the function has no step `x`' + NONE_READ),
        # inside a loop, without its pass
        (LOOPED, 't', CHANGES % 't' + PASSES % ('t', 't')),
        (LOOPED, 'j', CHANGES % 'j' + PASSES % ('j', 'j')),
        (NESTED, 't', CHANGES % 't' + EACH % ('t', 't')),
        (
            'x = f\nfor j in range(1):\n    t = x\n    x = t\nx',
            't',
            CHANGES % 't' + '`for j in range(1):` makes 1 pass, so write `t@0`',
        ),
        # a pass its loops don't make, or as many as there are loops
        (LOOPED, 't@4', NO_PASS % ('t@4', 't') + PASSES % ('t', 't')),
        (LOOPED, 't@-1', NO_PASS % ('t@-1', 't') + PASSES % ('t', 't')),
        (LOOPED, 't@', NO_PASS % ('t@', 't') + PASSES % ('t', 't')),
        (LOOPED, 't@last', NO_PASS % ('t@last', 't') + PASSES % ('t', 't')),
        (LOOPED, 'x@1,2', NO_PASS % ('x@1,2', 'x') + PASSES % ('x', 'x')),
        (NESTED, 't@1', NO_PASS % ('t@1', 't') + EACH % ('t', 't')),
        (NESTED, 't@1,2', NO_PASS % ('t@1,2', 't') + EACH % ('t', 't')),
        (NESTED, 't@3,1', NO_PASS % ('t@3,1', 't') + EACH % ('t', 't')),
        (DEEPER, 't', CHANGES % 't' + EACH % ('t', 't')),
        (DEEPER, 't@1', NO_PASS % ('t@1', 't') + EACH % ('t', 't')),
        (DEEPER, 'nope', 'the function has no step `nope`; its step is x; at a pass of its loops, t@0,0'),
        (
            NESTED,
            'x@0,1,2',
            NO_PASS % ('x@0,1,2', 'x') + '`for q in range(3):` makes 3 passes, so write `x@0` to `x@2`',
        ),
        # a pass of what no loop gives a value, one making no pass included
        (LOOPED, 'h@2', 'no loop gives `h` a value: write `h`'),
        ('k: const = float(2)\nf * k', 'k@2', 'no loop gives `k` a value: write `k`'),
        ('x = f\nfor j in range(0):\n    x = x + 1\nx', 'x@0', 'no loop gives `x` a value: write `x`'),
        # two loops one after the other
        (TWICE, 't@1', OWN_NAME % 't'),
        (TWICE, 't', OWN_NAME % 't'),
        (TWICE, 'x@1', FIRST_NAMED % ('x', 'x', 'x')),
        # what no form of the name reads: said before a form is advised (REVIEW.md SRV-477)
        *((LOOPED, name, A_LIST % name) for name in ('points', 'near', 'near@1')),
        (LOOPED, 'points@1', A_LIST % 'points'),
        *((LOOPED, name, UNUSED % name) for name in ('stray', 'stray@1', 'lost', 'lost@1', 'lost@9')),
        (
            'x = f\nfor q in range(2):\n    t = x\n    x = x + 1\nfor j in range(3):\n    t = x\n    x = x + 1\nx',
            't@1',
            UNUSED % 't@1',
        ),
        # so the names listed are those a pass reads: not one of two loops, and `t` where it is used, not where first bound
        (TWICE, 'nope', 'the function has no step `nope`; its step is x'),
        (
            'x = f\nfor q in range(2):\n    for j in range(3):\n        t = x\nfor j in range(3):\n    t = x * 2\n'
            '    x = x + t\nx',
            'nope',
            'the function has no step `nope`; its step is x; at a pass of its loops, t@0',
        ),
        # bound again outside, where the function computes the loop's alone, or the one outside (REVIEW.md SRV-482)
        (AGAIN, 't', CHANGES % 't' + PASSES % ('t', 't')),
        (AGAIN, 'nope', 'the function has no step `nope`; its step is x; at a pass of its loops, t@0'),
        (AGAIN.replace('x = x + t', 'x = x + 1') + ' * t', 't@1', UNUSED % 't@1'),
        (
            AGAIN.replace('x = x + t', 'x = x + 1') + ' * t',
            'nope',
            'the function has no step `nope`; its steps are x and t',
        ),
        (AGAIN.replace('x = x + t', 'x = x + 1'), 't', UNUSED % 't'),
        # only a list's item that nothing reads: the function has no nodes for it (REVIEW.md SRV-472)
        ('a = rand(1); points = [a, 0.5]; points[1]', 'a', UNUSED % 'a'),
        ('a = rand(1); h = f; points = [a, h]; points[1]', 'x', 'the function has no step `x`; its step is h'),
        # one text of a function with no step, whatever it names (REVIEW.md SRV-483)
        ('f * 2', 'x', 'the function has no step `x`' + NONE_READ),
        ('mask = f\nuv = f * 2\n0.5', 'maks', 'the function has no step `maks`' + NONE_READ),
        ('points = [0.25, 0.5]; points[1]', 'x', 'the function has no step `x`' + NONE_READ),
        ('k = s; noise(k)', 'x', 'the function has no step `x`' + NONE_READ),
        ('k = s\nh = f\nnoise(k) * h', 'x', 'the function has no step `x`; its step is h'),  # `k` is a text
        *(
            (text, name, A_TEXT % 'k')
            for text in ("k: const = 'wood'\nnoise(k)", 'k = s\nnoise(k)')
            for name in ('k', 'k@1')
        ),
        *((TEXT_IN_A_LOOP, name, A_TEXT % name) for name in ('k', 'k@1')),
    ],
)
def test_a_name_that_is_no_step_is_refused(text: str, name: str, message: str) -> None:
    functions = {'noise': Resource({'kind': 'string'}, 'float', ())}
    with pytest.raises(ExpressionError) as e:
        compile_steps(dedent(text).strip(), [name], INPUTS, functions)
    assert str(e.value) == message


@pytest.mark.parametrize(
    ('text', 'step'),
    [
        (DEEPER, 't@1,1'),
        # of two loops one after the other: the one `t` that the function has, though the first loop makes no pass 2
        (
            'x = f\nfor q in range(2):\n    t = x\n    x = x + 1\nfor j in range(3):\n    t = x * 2\n    x = x + t\nx',
            't@2',
        ),
        # of a loop and a line after it, which nothing uses (REVIEW.md SRV-482)
        (AGAIN.replace('0.5', '2'), 't@2'),
    ],
    ids=['deeper', 'one after the other', 'bound again outside'],
)
def test_a_pass_is_of_the_one_loop_whose_value_the_function_computes(text: str, step: str) -> None:
    steps = stepped(text, step)
    assert placed(steps) == step + ':0.0'
    # the loop's own `t`, set to twice `x`, is what its body's end keeps
    assert re.search(r'set\[t\.\d+\]\(mul\(get_float1\[x\.1\], const_float1\[2\.0\]\)\)', tree(read(steps, 0)))


def test_a_value_named_first_in_each_loop_is_read_where_one_name_adds_up_through_both() -> None:
    # as FIRST_NAMED says; `a = x` alone would be refused, as nothing would use `a`
    text = 'x = f\nfor q in range(2):\n    a = x + g\n    x = a\nfor j in range(3):\n    d = x * 0.5\n    x = d\nx'
    assert placed(stepped(text, 'a@1', 'd@2')) == 'a@1:0.0 d@2:0.1'


def test_a_name_first_bound_outside_after_a_loop_binding_it_is_read_both_ways() -> None:
    text = 'x = f\nfor j in range(2):\n    t = x * 2\n    x = x + t\nt = x + g\nt'
    steps = stepped(text, 't', 't@1')
    assert given(steps) == 'vector4(vector3(vector2(get_float1[t.2], get_float1[t@1.1]), Z), Z)'.replace('Z', ZERO)
