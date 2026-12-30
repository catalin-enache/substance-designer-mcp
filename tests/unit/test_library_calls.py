"""function_compiler: a formula calling the functions of Designer's library, by a bare name or by library("name", ...).
How they are read from Designer's files is test_library_functions.py's, and what Designer computes the functions
category's (check_a_formula_calls_library_functions)."""

import pytest
from test_function_compiler import ELSEWHERE, FUNCTIONS, compiled, refused, tree

from conftest import BY_A_SCRIPT
from function_compiler import (
    Event,
    ExpressionError,
    Kind,
    Resource,
    compile_expression,
    compile_steps,
    name_refusal,
)

INPUTS = {'f': 'float', 'g': 'float', 'v3': 'float3', 'i': 'int', 'p': 'float3'}
SPHERE, TWIST = '3d.sbs/shapes/3d_sphere', '3d.sbs/moves/3d_twist'
WRITES_P = (Event('input', 'at'), Event('read', 'p', 'at'), Event('write', 'p'), Event('input', 'sdf'))
# by definition, as library_functions gives them
LIBRARY = {
    'maths.sbs/Math/oneminus': Resource({'x': 'float'}, 'float', ()),
    'maths.sbs/Math/oneplus': Resource({'x': 'float'}, 'float', ()),
    'maths.sbs/Math/clamp': Resource({'x': 'float3'}, 'float3', ()),
    'maths.sbs/Math/near': Resource({}, 'float', ()),
    'maths.sbs/Random/Uniform_[A,B[': Resource({'a': 'float'}, 'float', (), rand=True),
    'maths.sbs/Cycles/pixel': Resource({}, 'float2', (), variables=('$pos',)),
    SPHERE: Resource(
        {'radius': 'float', 'center': 'float3', 'at': 'float3'},
        'float',
        (),
        optional=('radius', 'center', 'at'),
        trace=(Event('read', 'p', 'at'),),
    ),
    TWIST: Resource(
        {'sdf': 'float', 'angle': 'float', 'at': 'float3'}, 'float', (), optional=('angle', 'at'), trace=WRITES_P
    ),
    '3d.sbs/shapes/rock': Resource({'n': 'int'}, 'float', (), loops=True),
}
# with the package's: a function graph of a library function's name, two of another's, and one calling the library's
FUNCTIONS_READ = {
    **LIBRARY,
    'oneplus': Resource({'x': 'float'}, 'float2', ()),
    'pkg:///a/near': Resource({}, 'float', ()),
    'pkg:///b/near': Resource({}, 'float', ()),
    'moved': Resource({'sdf': 'float', 'at': 'float3'}, 'float', (TWIST,)),
    'rocky': Resource({}, 'float', ('3d.sbs/shapes/rock',)),
    'located': Resource({}, 'float2', ('maths.sbs/Cycles/pixel',)),
}
F, V3 = 'get_float1[f]', 'get_float3[v3]'
PLAIN = Resource({}, 'float', ())


@pytest.mark.parametrize(
    ('expression', 'built', 'type_'),
    [
        # by its bare name, and in full; a number takes its input's type
        ('oneminus(f)', 'instance[maths.sbs/Math/oneminus](%s)' % F, 'float'),
        ('library("oneminus", 1)', 'instance[maths.sbs/Math/oneminus](const_float1[1.0])', 'float'),
        # a name no formula can write
        ('library("3d_sphere", f, v3, v3)', 'instance[%s](%s, %s, %s)' % (SPHERE, F, V3, V3), 'float'),
        ("library('Uniform_[A,B[', f)", 'instance[maths.sbs/Random/Uniform_[A,B[](%s)' % F, 'float'),
        # the grammar's own first, then the package's, then the library's
        ('clamp(f, 0, 1)', 'min(max(%s, const_float1[0.0]), const_float1[1.0])' % F, 'float'),
        ('library("clamp", v3)', 'instance[maths.sbs/Math/clamp](%s)' % V3, 'float3'),
        ('oneplus(f)', 'instance[oneplus](%s)' % F, 'float2'),
        ('library("oneplus", f)', 'instance[maths.sbs/Math/oneplus](%s)' % F, 'float'),
        # an input by its name, in any order
        ('oneminus(x=f)', 'instance[maths.sbs/Math/oneminus](%s)' % F, 'float'),
        # by its definition, as describe_graph's summary gives it
        ('library("maths.sbs/Math/oneminus", f)', 'instance[maths.sbs/Math/oneminus](%s)' % F, 'float'),
        ('library("3d_sphere", at=v3, radius=f)', 'instance[%s](%s, %s)' % (SPHERE, F, V3), 'float'),
        # those that may be left out, the last, all, and one between two
        ('library("3d_sphere", f)', 'instance[%s](%s)' % (SPHERE, F), 'float'),
        ('library("3d_sphere")', 'instance[%s]()' % SPHERE, 'float'),
        ('library("3d_twist", f, at=v3)', 'instance[%s](%s, %s)' % (TWIST, F, V3), 'float'),
    ],
)
def test_a_library_function_is_called_by_its_name(expression: str, built: str, type_: str) -> None:
    f = compiled(expression, INPUTS, FUNCTIONS_READ, kind='perpixel')
    assert (tree(f), f['type']) == (built, type_)


TAKES = '(radius float, center float3, at float3; all may be left out)'
NEAREST = "; the nearest of the 9 functions of Designer's library are "
# of a call of `oneminu`, whatever its arguments
UNKNOWN = (
    'column 1: unknown function `oneminu`; the functions are %s; the package has located, moved, oneplus, '
    'pkg:///a/near, pkg:///b/near, rocky%soneminus, library("oneplus", ...) and library("near", ...)%s'
    % (FUNCTIONS, NEAREST, ELSEWHERE)
)
NO_NAME = 'column 1: `%s` names no function: write library("oneminus", ...), its name in quotes'


@pytest.mark.parametrize(
    ('expression', 'message'),
    [
        ('oneminu(f)', UNKNOWN),
        ('oneminu(x=f)', UNKNOWN),
        *(
            (
                'library("Sphere"%s)' % given,
                'column 1: unknown function `Sphere` of Designer\'s library%slibrary("3d_sphere", ...), '
                'library("near", ...) and pixel%s' % (NEAREST, ELSEWHERE),
            )
            for given in ('', ', at=v3')
        ),
        ('library()', NO_NAME % 'library()'),
        ('library(oneminus, f)', NO_NAME % 'library(oneminus, f)'),
        ('library(oneminus, x=f)', NO_NAME % 'library(oneminus, x=f)'),
        ('clamp(x=f)', 'column 1: `clamp(x=f)` names an argument: arguments are given by position'),
        ('oneminus()', 'column 1: oneminus takes 1 argument (x float), and `oneminus()` leaves out x'),
        ('oneminus(f, f)', 'column 1: oneminus takes 1 argument (x float), and `oneminus(f, f)` gives 2'),
        (
            'library("3d_twist", at=v3)',
            'column 1: 3d_twist takes 3 arguments (sdf float, angle float, at float3; angle and at may be left out), and '
            '`library("3d_twist", at=v3)` leaves out sdf',
        ),
        (
            'library("3d_sphere", f, v3, v3, f)',
            'column 1: 3d_sphere takes 3 arguments %s, and `library("3d_sphere", f, v3, v3, f)` gives 4' % TAKES,
        ),
        (
            'library("3d_sphere", size=f)',
            'column 1: 3d_sphere takes 3 arguments %s, and `library("3d_sphere", size=f)` names none of them, `size`'
            % TAKES,
        ),
        ('oneminus(f, x=f)', 'column 1: `oneminus(f, x=f)` gives x twice'),
        ('oneminus(**f)', 'column 1: `oneminus(**f)` is not part of the grammar'),
        ('oneminus(*f)', 'column 10: `*f` is not part of the grammar'),
        ('oneminus(i)', 'column 10: `i` is an int, where `oneminus(i)` takes a float: write float(i)'),
        (
            'library("3d_sphere", at=f)',
            'column 25: `f` is a float, where `library("3d_sphere", at=f)` takes a float3',
        ),
        # the package's own keep taking all their inputs, in order
        ('moved(sdf=f, at=v3)', 'column 1: `moved(sdf=f, at=v3)` names an argument: arguments are given by position'),
        ('moved(f)', 'column 1: moved takes 2 arguments (sdf float, at float3), and `moved(f)` gives 1'),
        *(
            (
                call,
                'column 1: the package has 2 function graphs named near: pkg:///a/near, pkg:///b/near. Ask the user to '
                'delete or rename one in Designer' + BY_A_SCRIPT % 'call any of them',
            )
            for call in ('near()', 'near(x=f)')
        ),
    ],
)
def test_a_wrong_call_of_a_library_function_is_refused(expression: str, message: str) -> None:
    assert refused(expression, INPUTS, FUNCTIONS_READ, kind='perpixel') == message


IN_FULL = '; no expression can write the name `%s`: call it as library("%s", ...)'


@pytest.mark.parametrize(
    ('expression', 'where', 'name'),
    [
        ('3d_sphere(f)', 'column 1: invalid decimal literal', '3d_sphere'),
        ('x = f * 2\nx + 3d_sphere (0.3, at=v3)', 'line 2, column 5: invalid decimal literal', '3d_sphere'),
        # one that the library hasn't: the call in full then names the nearest
        ('2d_circle(f)', 'column 1: invalid decimal literal', '2d_circle'),
        ('Uniform_[A,B[(f)', "column 13: '[' was never closed", 'Uniform_[A,B['),
        ('Uniform_[A,B[ (f)', "column 13: '[' was never closed", 'Uniform_[A,B['),
        ('Pick_[A,B](f)', 'column 1: `Pick_[A,B](f)` is not part of the grammar', 'Pick_[A,B]'),
        # given to library() without its quotes (REVIEW.md SRV-509)
        ('library(3d_sphere, 0.3)', 'column 9: invalid decimal literal', '3d_sphere'),
        ('library( 3d_sphere )', 'column 10: invalid decimal literal', '3d_sphere'),
        (
            'library(Uniform_[A,B[, f)',
            "column 25: closing parenthesis ')' does not match opening parenthesis '['",
            'Uniform_[A,B[',
        ),
    ],
)
def test_a_name_no_expression_can_write_is_refused_with_the_form_that_calls_it(
    expression: str, where: str, name: str
) -> None:
    functions = {**FUNCTIONS_READ, 'maths.sbs/Random/Pick_[A,B]': PLAIN}
    assert refused(expression, INPUTS, functions, kind='perpixel') == where + IN_FULL % (name, name)


NOT_A_NAME = 'is not a name an expression can write: write letters, digits and _, not starting with a digit'


@pytest.mark.parametrize(
    ('own', 'expression', 'where'),
    [
        # the library's name, kept by the package's copy, one or several
        (['3d_sphere'], '3d_sphere(f)', 'column 1: invalid decimal literal'),
        (['pkg:///a/3d_sphere', 'pkg:///b/3d_sphere'], '3d_sphere (f)', 'column 1: invalid decimal literal'),
        (['Uniform_[A,B['], 'Uniform_[A,B[(f)', "column 13: '[' was never closed"),
        (['2d_mine'], '2d_mine(f)', 'column 1: invalid decimal literal'),  # a name of the package's alone
    ],
)
def test_a_name_no_expression_can_write_is_the_packages_function_graph_first(
    own: list[str], expression: str, where: str
) -> None:
    name = own[0].rpartition('/')[2]
    functions = {**FUNCTIONS_READ, **dict.fromkeys(own, PLAIN)}
    assert refused(expression, INPUTS, functions, kind='perpixel') == (
        '%s; the package has a function graph %s, but `%s` %s' % (where, name, name, NOT_A_NAME)
        + BY_A_SCRIPT % 'call it'
    )


def test_library_without_the_names_quotes_means_the_librarys_function_whatever_the_package_has() -> None:
    functions = {**FUNCTIONS_READ, '3d_sphere': PLAIN}
    assert refused('library(3d_sphere, f)', INPUTS, functions, kind='perpixel') == (
        'column 9: invalid decimal literal' + IN_FULL % ('3d_sphere', '3d_sphere')
    )


@pytest.mark.parametrize(
    'expression',
    [
        'f + 2 2',
        '3d_sphere + f',
        'oneminus(f) + 2 f',
        'v3[0](f)',
        'x = f 2\nlibrary("3d_sphere", f)',
        'my_3d_sphere(f) + 2 f',  # a name that only ends with a function's (REVIEW.md SRV-503)
        'My_Uniform_[A,B[(f)',
        'my_library(3d_sphere, f)',
    ],
)
def test_another_syntax_error_names_no_function(expression: str) -> None:
    assert 'no expression can write' not in refused(expression, INPUTS, FUNCTIONS_READ, kind='perpixel')


def test_a_near_name_is_written_as_the_formula_can_call_it() -> None:
    # by a bare name, `near` would be the package's two, and `rock` the function graph being defined
    functions = {'pkg:///a/near': PLAIN, 'pkg:///b/near': PLAIN, 'x.sbs/near': PLAIN, 'x.sbs/rock': PLAIN}
    assert refused('nearr()', {}, functions, 'rock').endswith(
        'the nearest of the 2 functions of Designer\'s library are library("near", ...) and library("rock", ...)'
        + ELSEWHERE
    )
    assert refused('nearr()', {}, functions).endswith(' are library("near", ...) and rock' + ELSEWHERE)


def test_a_function_graph_calls_the_library_function_of_its_own_name_in_full() -> None:
    assert refused('oneminus(x)', {'x': 'float'}, FUNCTIONS_READ, 'oneminus') == (
        "column 1: `oneminus(x)` calls oneminus itself: a function can't call itself"
    )
    built = compiled('library("oneminus", x)', {'x': 'float'}, FUNCTIONS_READ, defining='oneminus')
    assert tree(built) == 'instance[maths.sbs/Math/oneminus](get_float1[x])'


def test_a_definition_that_no_library_function_has_is_refused_as_a_name_is() -> None:
    assert refused('library("maths.sbs/oneminus", f)', INPUTS, FUNCTIONS_READ).startswith(
        "column 1: unknown function `maths.sbs/oneminus` of Designer's library; the nearest of "
    )


def test_no_function_graph_is_named_library() -> None:
    assert (
        name_refusal('library', True) == '`library` is a function of the grammar, which a call by that name would build'
    )


@pytest.mark.parametrize('expression', ['pixel()', 'located()'])
@pytest.mark.parametrize(('kind', 'read'), [('perpixel', True), ('parameter', False)])
def test_a_variable_a_library_function_reads_counts_where_the_formula_is(
    expression: str, kind: Kind, read: bool
) -> None:
    if read:
        assert compile_expression(expression, {}, FUNCTIONS_READ, kind=kind)['variables'] == ['$pos']
    else:
        assert 'which reads `$pos`, and' in refused(expression, {}, FUNCTIONS_READ, kind=kind)


def test_a_loop_of_a_library_function_is_a_loop_of_the_formula() -> None:
    loops = {
        e: compile_expression(e, {}, FUNCTIONS_READ, kind='parameter')['loops']
        for e in ('rock(3)', 'rocky()', 'oneminus(1)')
    }
    assert loops == {'rock(3)': True, 'rocky()': True, 'oneminus(1)': False}


@pytest.mark.parametrize(
    'call', ['library("Uniform_[A,B[", f)', 'scattered(f)'], ids=['directly', "the package's does"]
)
def test_a_step_that_may_draw_a_library_functions_rand_is_read_apart(call: str) -> None:
    text = 'a = %s\nb = f * 2\na if b > 1 else b' % call
    scattered = Resource({'a': 'float'}, 'float', ('maths.sbs/Random/Uniform_[A,B[',))
    steps = compile_steps(text, ['a', 'b'], INPUTS, {**FUNCTIONS_READ, 'scattered': scattered})
    assert [[part.apart for part in step.parts] for step in steps['steps']] == [[True], [False]]


# p, a graph input, read before a library function writes a variable of its name
# (check_a_library_function_writes_a_graph_inputs_name)
KEPT = 'sequence(set[p.1](get_float3[p]), %s)'
OWN_P = 'get_float3[p.1]'


@pytest.mark.parametrize(
    ('expression', 'built'),
    [
        ('library("3d_twist", f, at=p)', KEPT % ('instance[%s](%s, %s)' % (TWIST, F, OWN_P))),
        (
            'library("3d_twist", f, at=v3) + p.x',
            KEPT % ('add(instance[%s](%s, %s), swizzle1[0](%s))' % (TWIST, F, V3, OWN_P)),
        ),
        # by a function graph of the package that calls one
        ('moved(p.x, v3)', KEPT % ('instance[moved](swizzle1[0](%s), %s)' % (OWN_P, V3))),
        # read by nothing, or written by nothing: read as it is
        ('library("3d_twist", f, at=v3)', 'instance[%s](%s, %s)' % (TWIST, F, V3)),
        ('library("3d_sphere", f, at=p)', 'instance[%s](%s, get_float3[p])' % (SPHERE, F)),
        ('x = library("3d_twist", f, at=p); p.x', 'swizzle1[0](get_float3[p])'),
    ],
)
def test_a_graph_input_that_a_library_function_overwrites_is_read_before_it(expression: str, built: str) -> None:
    assert tree(compiled(expression, INPUTS, FUNCTIONS_READ, kind='perpixel')) == built


def test_a_call_in_a_loop_reads_a_graph_input_overwritten_as_it_was_before_the_loop() -> None:
    text = 'x = f\nfor k in range(2):\n    x = library("3d_twist", x, at=p)\nx'
    nodes = compiled(text, INPUTS, FUNCTIONS_READ, kind='perpixel')['nodes']
    [kept] = [
        n['constant'] for n in nodes if n['definition'] == 'set' and nodes[n['inputs']['value']]['constant'] == 'p'
    ]
    [call] = [n for n in nodes if n['definition'] == 'instance']
    assert nodes[call['inputs']['at']]['constant'] == kept


def test_a_function_graphs_own_input_is_not_overwritten() -> None:
    built = compiled('library("3d_twist", f, at=p)', INPUTS, FUNCTIONS_READ, defining='mine')
    assert tree(built) == 'instance[%s](%s, get_float3[p])' % (TWIST, F)


def test_a_step_reads_a_graph_input_kept_for_it() -> None:
    steps = compile_steps('a = p.x * 2\na + library("3d_twist", f, at=p)', ['a'], INPUTS, FUNCTIONS_READ)
    names = [n['constant'] for n in steps['nodes'] if n['definition'] in ('get_float3', 'set')]
    assert names[0] == 'p' and names.count('p') == 1 and len(set(names)) == 2


def test_a_constant_of_an_overwritten_name_is_read_as_the_constant() -> None:
    text = 'p: const = float3(1, 2, 3)\nlibrary("3d_twist", f, at=p)'
    f = compile_expression(text, INPUTS, FUNCTIONS_READ, kind='perpixel')
    assert 'const_float3[1.0, 2.0, 3.0]' in tree(f) and 'get_float3[p]' not in tree(f)


def test_a_formula_without_the_library_names_no_function_of_it() -> None:
    with pytest.raises(
        ExpressionError, match=r'column 1: unknown function `nope`; the functions are [^;]*; a script [^;]*$'
    ):
        compile_expression('nope(1)', {})
