"""function_text: a function calling the functions of Designer's library, written back as the text that compiles to it.
The calls themselves are test_library_calls.py's. The functions category reads back functions made by hand in Designer
(check_a_function_made_by_hand_reads_as_text)."""

import os

import pytest
import test_function_text
from test_function_text import function, node
from test_library_calls import FUNCTIONS_READ, INPUTS, SPHERE, TWIST
from test_types import designer_packages

from conftest import BY_A_SCRIPT
from function_compiler import Function, Node, Resource, called_bare, compile_expression
from function_shown import shown
from function_text import FunctionTextError, function_text, same_function
from library_functions import library_functions


def written(expression: str, defining: str | None = None) -> str:
    """The text written from the nodes of `expression`, which compiles back to them."""
    return test_function_text.written(expression, INPUTS, FUNCTIONS_READ, defining=defining, kind='perpixel')


@pytest.mark.parametrize(
    ('expression', 'text'),
    [
        # by its bare name where that calls it, else in full
        ('library("oneminus", f)', 'oneminus(f)'),
        ('oneminus(oneminus(f) + 1)', 'oneminus(oneminus(f) + 1)'),
        ('library("3d_sphere", f, v3, v3 * 2)', 'library("3d_sphere", f, v3, v3 * 2)'),
        ('library("Uniform_[A,B[", f)', 'library("Uniform_[A,B[", f)'),
        # a name of the grammar's, of the package's function graph, and of two of them
        ('library("clamp", v3)', 'library("clamp", v3)'),
        ('library("oneplus", f)', 'library("oneplus", f)'),
        ('library("near")', 'library("near")'),
        # a number takes its input's type, and a constant of other components is a vector
        ('library("3d_sphere", 1, 0.5, float3(1, 2, 3))', 'library("3d_sphere", 1, 0.5, float3(1, 2, 3))'),
        # inputs left out: the last, all, the first, and one between two. Those after one are given by their names
        ('library("3d_sphere", f)', 'library("3d_sphere", f)'),
        ('library("3d_sphere")', 'library("3d_sphere")'),
        ('library("3d_sphere", center=v3, at=v3 * 2)', 'library("3d_sphere", center=v3, at=v3 * 2)'),
        ('library("3d_twist", f, at=v3)', 'library("3d_twist", f, at=v3)'),
        # a node that two calls share is bound once
        ('a = f * g; oneminus(a) + oneminus(a)', 'n1 = f * g\noneminus(n1) + oneminus(n1)'),
    ],
)
def test_a_call_of_a_library_function_is_written_as_a_formula_makes_it(expression: str, text: str) -> None:
    assert written(expression) == text


def test_the_function_graph_being_defined_has_its_name_before_the_librarys() -> None:
    assert written('library("oneminus", f)', defining='oneminus') == 'library("oneminus", f)'


F, V3 = node('get_float1', 'float', 'f'), node('get_float3', 'float3', 'v3')


def _calling(name: str | None, **inputs: Node) -> Function:
    """A function of a call of `name`, fed by `inputs`, as a read gives it."""
    call = node('instance', 'float', name, **{i: n for n, i in enumerate(inputs)})
    return function(len(inputs), *inputs.values(), call)


UNREAD = {
    '3d.sbs/odd': Resource({}, None, (), unread='it has no output node'),
    'gone.sbs': Resource({}, None, (), unread='/packages/gone.sbs: No such file or directory'),
}
NOT_CALLED = (
    "it calls `%s`, which isn't one of the package's function graphs, nor of the functions of functions.sbs, "
    "functions_hash.sbs and 3d_functions.sbs in Designer's library" + BY_A_SCRIPT % 'call it'
)


@pytest.mark.parametrize(
    ('made', 'reason'),
    [
        # an input that its function doesn't test: the compiler refuses a call without it
        (_calling('maths.sbs/Math/oneminus'), 'its input `x` has nothing connected'),
        (_calling(TWIST, at=V3), 'its input `sdf` has nothing connected'),
        # what can't be read says why, in a file or a file whole
        (_calling('3d.sbs/odd'), "it calls 3d.sbs/odd, which can't be read: it has no output node"),
        (
            _calling('gone.sbs/deep/looped', a=F),
            "it calls gone.sbs/deep/looped, which can't be read: /packages/gone.sbs: No such file or directory",
        ),
        # another file of the library, another package's, and a call that lost its function graph
        (_calling('viewer.sbs/light'), NOT_CALLED % 'viewer.sbs/light'),
        (_calling('pkg:///light?dependency=7'), NOT_CALLED % 'pkg:///light?dependency=7'),
        (_calling(None), 'it calls a function graph that is gone'),
    ],
)
def test_a_call_that_no_formula_makes_says_why(made: Function, reason: str) -> None:
    with pytest.raises(FunctionTextError) as refused:
        function_text(made, INPUTS, {**FUNCTIONS_READ, **UNREAD}, 'perpixel', None)
    assert refused.value.reason == reason


def test_a_function_without_its_text_is_shown_by_the_calls_it_makes() -> None:
    # as describe_graph shows one made by hand: its get node read twice is one in the text
    made = _calling(SPHERE, radius=F, at=V3)
    made['nodes'] += [F, node('mul', 'float', a=2, b=3)]
    made['output'] = 4
    held = shown({'function': made, 'ids': list('abcde'), 'why': None}, INPUTS, FUNCTIONS_READ, 'perpixel')
    assert held.text == 'library("3d_sphere", f, at=v3) * f'
    assert held.line == 'makes one get node of each name (1 fewer)'


def test_every_function_of_designers_library_is_called_by_the_text_its_call_reads_as() -> None:
    """Each function of the three files of the Designer installed here, called with its inputs given graph inputs, then
    numbers, and without each input that may be left out, and all of them."""
    sd = designer_packages().get('sd')
    if sd is None:
        pytest.skip('Designer is not installed here')
    library = library_functions(os.path.join(os.path.dirname(os.path.dirname(sd)), 'packages'))
    assert len(library) > 200 and not [name for name, f in library.items() if f.unread]
    differ, bare = [], 0
    for definition, f in library.items():
        name = definition.rpartition('/')[2]
        named = 'library("%s"' % name
        types = {'g_' + i: t for i, t in f.inputs.items()}
        left_out: list[tuple[str, ...]] = [(), *((i,) for i in f.optional), f.optional]
        for missing in left_out:
            given = [i for i in f.inputs if i not in missing]
            for value in ('g_%s', '1'):
                if value == '1' and 'bool' in f.inputs.values():
                    continue  # no bool is written as a number
                call = ', '.join([named, *('%s=%s' % (i, value % i if '%' in value else value) for i in given)]) + ')'
                built = compile_expression(call, types, library, kind='perpixel')
                text = function_text(built, types, library, 'perpixel', None)
                if not same_function(compile_expression(text, types, library, kind='perpixel'), built):
                    differ.append((call, text))
                alone = called_bare(name, library, None)
                assert text.startswith(name + '(' if alone else named), text
                bare += alone
    assert not differ and bare
