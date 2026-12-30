"""function_text: a function written back as set_function's expression (ROADMAP item 117), and same_function, which
compares two functions up to node order. Each text is checked by compiling it back (`written`): the compiler builds
the nodes it was written from, as same_function compares them. A function read from Designer holds its floats in 32
bits (GUIDE.md, Functions: Reading one back), which `read` gives a compiled one."""

import ctypes
import json

import pytest
from test_function_compiler import CALLS, CONSTRUCTS, FX_MAP_GRAPH, INPUTS, PACKAGE, SAMPLED, compiled, tree

from conftest import BY_A_SCRIPT
from function_compiler import DEFINITIONS, Constant, Function, Kind, Node, Resource
from function_text import FORMS, FunctionTextError, function_text, same_function


def written(
    expression: str,
    inputs: dict[str, str] = INPUTS,
    functions: dict[str, Resource] | None = None,
    images: bool = False,
    defining: str | None = None,
    kind: Kind | None = None,
) -> str:
    """The text function_text writes of `expression` compiled, after checking that it compiles back, with the same
    arguments, to the same nodes. A float read from Designer is a float32, so it is written as one too."""
    f = compiled(expression, inputs, functions, images, defining, kind)
    text = function_text(read(f), inputs, functions or {}, kind, defining)
    again = compiled(text, inputs, functions, images, defining, kind)
    assert same_function(f, again), '%s: %s, not %s' % (text, tree(again), tree(f))
    return text


def read(f: Function) -> Function:
    """`f` as a read of Designer's nodes gives it: each float in 32 bits, and a vector a tuple."""
    return {**f, 'nodes': [{**n, 'constant': kept(n['constant'])} for n in f['nodes']]}


def kept(constant: Constant | None) -> Constant | None:
    if isinstance(constant, float):
        return ctypes.c_float(constant).value
    if isinstance(constant, tuple) and all(isinstance(v, float) for v in constant):
        return tuple(ctypes.c_float(v).value for v in constant)
    return constant


def node(definition: str, type_: str, constant: Constant | None = None, **inputs: int) -> Node:
    return {'definition': definition, 'type': type_, 'constant': constant, 'inputs': inputs}


def function(output: int, *nodes: Node) -> Function:
    """A function made by hand, as a person can build one in Designer."""
    return {
        'type': nodes[output]['type'],
        'nodes': list(nodes),
        'output': output,
        'samples': [],
        'variables': [],
        'text': None,
    }


F, G, V2, I = (
    node('get_float1', 'float', 'f'),
    node('get_float1', 'float', 'g'),
    node('get_float2', 'float2', 'v2'),
    node('get_integer1', 'int', 'i'),
)


# The round trip over every construct of the compiler's tables


@pytest.mark.parametrize('expression', [row[0] for row in CONSTRUCTS])
def test_each_construct_is_written_as_text_that_compiles_back_to_its_nodes(expression: str) -> None:
    written(expression)


@pytest.mark.parametrize('expression', [row[0] for row in CALLS])
def test_each_call_is_written_as_text_that_compiles_back_to_its_nodes(expression: str) -> None:
    written(expression, functions=PACKAGE)


@pytest.mark.parametrize('expression', [row[0] for row in SAMPLED])
def test_each_sample_is_written_as_text_that_compiles_back_to_its_nodes(expression: str) -> None:
    written(expression, images=True)


@pytest.mark.parametrize(
    ('expression', 'text'),
    [
        ('xy = $pos * 2 - 1; sqrt(max(0, 1 - dot(xy, xy)))', 'n1 = $pos * 2 - 1\nsqrt(max(0, 1 - dot(n1, n1)))'),
        ('clamp(v2, 0, 1)', 'min(max(v2, 0), 1)'),
        ('length(v2)', 'sqrt(dot(v2, v2))'),
        ('float(f)', 'f'),
        ('k = 2; $pos + k', '$pos + 2'),
        ('2 * v3', 'v3 * 2'),
        ('True', 'true'),
        ("sample_lum(2, v2, wrap='clamp', filter='bilinear')", "sample_lum(2, v2, filter='bilinear', wrap='clamp')"),
        ("sample(1, v2, filter='nearest', wrap='repeat')", 'sample(1, v2)'),
        ('#v.x * 2', '#v.x * 2'),
        ('$size.x / float($tiling)', '$size.x / float($tiling)'),
    ],
)
def test_a_construct_is_written_in_one_form_of_those_building_its_nodes(expression: str, text: str) -> None:
    # several texts build the same nodes: the writer reads the nodes, not the text
    assert written(expression, {**INPUTS, '#v': 'float2'}, images=True, kind='perpixel') == text


# The traps: a bare number takes its type from its context, so a constant node is written as a bare number only where
# the compiler gives that number its node's type


@pytest.mark.parametrize(
    ('expression', 'text'),
    [
        # a bare number takes a float vector's type in + - / %, and a float's times a vector
        ('v2 + 2', 'v2 + 2'),
        ('v2 % 2', 'v2 % 2'),
        ('v2 * 2', 'v2 * 2'),
        ('2 - i2', '2 - i2'),
        ('pow(v2, 2)', 'pow(v2, 2)'),
        ('v2 if f > 0 else 1', 'v2 if f > 0 else 1'),
        ('paint(0.5, 1)', 'paint(0.5, 1)'),
        # a float vector times a constant vector: a bare number would build mulscalar
        ('v2 * float2(2, 2)', 'v2 * float2(2, 2)'),
        # an int constant where a bare number is a float: alone, a cast's value, both paths of an ifelse
        ('int(3)', 'int(3)'),
        ('float(int(2))', 'float(int(2))'),
        ('int(1) if b else int(0)', 'int(1) if b else int(0)'),
        # a constant vector where a bare number is a float
        ('sqrt(float2(4, 4))', 'sqrt(float2(4, 4))'),
        ('dot(float2(1, 1), float2(1, 1))', 'dot(float2(1, 1), float2(1, 1))'),
        # a constant vector of different components
        ('v2 + float2(1, 2)', 'v2 + float2(1, 2)'),
        ('float2(0.2, 1)', 'float2(0.2, 1)'),
        # neg of a constant: -2 is a number
        ('-float(2)', '-float(2)'),
        ('-(-f)', '-(-f)'),
        # a float, not a number, in + - / with a float vector builds a vector of it in each component
        ('v2 + f', 'v2 + float2(f, f)'),
        ('v2 + float(2)', 'n1 = float(2)\nv2 + float2(n1, n1)'),
        ('c / f', 'n1 = float2(f, f)\nc / float4(n1, n1)'),
        # a vector of two numbers is a constant one, so its numbers are written as casts
        ('float2(float(1), float(2))', 'float2(float(1), float(2))'),
        ('float4(v3, 1)', 'float4(v3, 1)'),
        # atan2(y, x) builds a vector2 of (x, y), or a constant float2 of two numbers
        ('atan2(f, g)', 'atan2(f, g)'),
        ('atan2(1, 0)', 'atan2(1, 0)'),
        ('atan2(f, 0.5)', 'atan2(f, 0.5)'),
        ('atan2(float(1), float(0))', 'atan2(float(1), float(0))'),
    ],
)
def test_a_constant_is_written_as_what_compiles_back_to_its_node(expression: str, text: str) -> None:
    assert written(expression, functions=PACKAGE) == text


@pytest.mark.parametrize(
    ('nodes', 'text'),
    [
        # mul of a float vector and a constant one, as Designer holds it: `v2 * 2` would build mulscalar
        ((V2, node('const_float2', 'float2', (2.0, 2.0)), node('mul', 'float2', a=0, b=1)), 'v2 * float2(2, 2)'),
        # an int constant beside an int, a bare number there
        ((I, node('const_int1', 'int', 2), node('add', 'int', a=0, b=1)), 'i + 2'),
        # a float constant fed into a cast to an int: a bare number would be the int itself
        ((node('const_float1', 'float', 2.5), node('toint1', 'int', value=0)), 'int(float(2.5))'),
    ],
)
def test_a_constant_of_a_function_made_by_hand_is_written_as_what_compiles_back_to_it(
    nodes: tuple[Node, ...], text: str
) -> None:
    f = function(len(nodes) - 1, *nodes)
    assert function_text(f, INPUTS, {}, None, None) == text
    assert same_function(f, compiled(text))


# Floats: Designer holds them in 32 bits, and the text holds the fewest digits giving back that float


@pytest.mark.parametrize(
    ('value', 'text'),
    [
        (0.1234567891, '0.12345679'),
        (0.1, '0.1'),
        (2.0, '2'),
        (-0.5, '-0.5'),
        (1e-8, '1e-08'),
        (3e38, '3e+38'),
        (16777217.0, '16777216'),
        # a whole float whose int text is shorter (REVIEW.md SRV-297); 3e+38 and 1e+06 are shorter as they are
        (100.0, '100'),
        (10.0, '10'),
        (-1000.0, '-1000'),
        (1e6, '1e+06'),
    ],
)
def test_a_float_is_written_with_the_fewest_digits_giving_back_its_32_bits(value: float, text: str) -> None:
    f = read(compiled('f * %r' % value))
    assert function_text(f, INPUTS, {}, None, None) == 'f * %s' % text
    assert same_function(f, compiled('f * %s' % text))


def test_a_float_as_the_sd_api_reads_it_is_written_with_its_fewest_digits() -> None:
    f = read(compiled('f * 0.1234567891'))
    assert f['nodes'][1]['constant'] == 0.12345679104328156  # as the sd API reads it (GUIDE.md, Reading one back)
    assert function_text(f, INPUTS, {}, None, None) == 'f * 0.12345679'


# Precedence: parentheses only where the text would otherwise compile to other nodes


@pytest.mark.parametrize(
    'expression',
    [
        '(f + g) * (f - g)',
        'f - (g - f)',
        'f - g - f',
        'f / (g * f)',
        '-(f + g)',
        '-f * g',
        'f * -2',
        '(v2 + v2).x',
        '(b or b) and b',
        'b and (b and b)',
        'b and b and b',
        'not (b and b)',
        'f < g and b',
        '(f if b else g) if b else f',
        'f if b else g if b else f',
        'f if (b if b else b) else g',
        'max(f if b else g, 1)',
    ],
)
def test_parentheses_are_written_where_precedence_needs_them(expression: str) -> None:
    assert written(expression) == expression


# Shared nodes: each node feeding several inputs, but a get node, is bound once to a name the expression can't mistake


@pytest.mark.parametrize(
    ('expression', 'inputs', 'functions', 'defining', 'text'),
    [
        # a get node is read by its name wherever it is used
        ('f * f', INPUTS, None, None, 'f * f'),
        ('k = float(2); f * k + g * k', INPUTS, None, None, 'n1 = float(2)\nf * n1 + g * n1'),
        ('k = true; k and k', INPUTS, None, None, 'n1 = true\nn1 and n1'),
        # bound before the binding using it
        ('x = f + g; y = x * x; y - y', INPUTS, None, None, 'n1 = f + g\nn2 = n1 * n1\nn2 - n2'),
        # n1 is an input, a function graph of the package, the one being defined
        ('k = n1 * 2; k + k', {'n1': 'float'}, None, None, 'n2 = n1 * 2\nn2 + n2'),
        ('k = n1(); k + k', {}, {'n1': Resource({}, 'float', ())}, None, 'n2 = n1()\nn2 + n2'),
        ('k = f * 2; k + k', {'f': 'float'}, None, 'n1', 'n2 = f * 2\nn2 + n2'),
    ],
)
def test_a_node_feeding_several_inputs_is_bound_once(
    expression: str, inputs: dict[str, str], functions: dict[str, Resource] | None, defining: str | None, text: str
) -> None:
    assert written(expression, inputs, functions, defining=defining) == text


# What the grammar can't write: the first such node met from the output, by its index and definition, and why


def refusal(
    f: Function,
    inputs: dict[str, str] = INPUTS,
    functions: dict[str, Resource] | None = None,
    kind: Kind | None = None,
    defining: str | None = None,
) -> str:
    with pytest.raises(FunctionTextError) as e:
        function_text(f, inputs, functions or {}, kind, defining)
    assert str(e.value) == 'node %d (%s): %s' % (e.value.index, e.value.definition, e.value.reason)
    return str(e.value)


NO_FORM = "set_function's grammar has no form for this node" + BY_A_SCRIPT % 'build one'
# `for` builds these, with a while (REVIEW.md SRV-424, SRV-425)
LOOP_NODES = (
    "sequence, set and while nodes, which a loop is built of, aren't written back: write a new loop with `for`"
    + BY_A_SCRIPT % 'build a loop that ends on a test'
)
NEGATIVE = 'which the grammar refuses, as Designer computes negative ints wrongly'


@pytest.mark.parametrize(
    ('f', 'message'),
    [
        (function(2, F, G, node('sequence', 'float', seqin=0, seqlast=1)), 'node 2 (sequence): ' + NO_FORM),
        (function(1, F, node('passthrough', 'float', input=0)), 'node 1 (passthrough): ' + NO_FORM),
        (function(1, F, node('set', 'float', 'x', value=0)), 'node 1 (set): ' + NO_FORM),
        (
            function(3, F, node('const_bool', 'bool', True), G, node('while', 'float', 2, init=0, cond=1, loop=2)),
            'node 3 (while): ' + LOOP_NODES,
        ),
        # as `for` builds one, the sequence is met first
        (
            function(
                4,
                F,
                node('const_bool', 'bool', True),
                G,
                node('while', 'float', 2, init=0, cond=1, loop=2),
                node('sequence', 'float', seqin=3, seqlast=0),
            ),
            'node 4 (sequence): ' + LOOP_NODES,
        ),
        (function(0, node('isdefined', 'bool', 'x')), 'node 0 (isdefined): ' + NO_FORM),
        (function(0, node('const_string', 'string', 'x')), 'node 0 (const_string): ' + NO_FORM),
        (function(0, node('unknown', 'float')), 'node 0 (unknown): ' + NO_FORM),
        # get nodes
        (
            function(0, node('get_float1', 'float', '$depth')),
            'node 0 (get_float1): ' + FX_MAP_GRAPH % '$depth',
        ),
        (
            function(0, node('get_float1', 'float', '$nope')),
            "node 0 (get_float1): it reads `$nope`, which is none of the grammar's variables",
        ),
        (
            function(0, node('get_float1', 'float', 'x')),
            "node 0 (get_float1): it reads `x`, which isn't one of the inputs",
        ),
        (
            function(2, F, node('get_float1', 'float', 'f'), node('add', 'float', a=0, b=1)),
            'node 1 (get_float1): it reads `f`, as another get node does, and an expression reads a name with one node',
        ),
        (
            function(
                3,
                F,
                node('get_float2', 'float2', 'f'),
                node('swizzle1', 'float', 0, vector=1),
                node('add', 'float', a=0, b=2),
            ),
            'node 1 (get_float2): it reads `f` with get_float2, where another get node reads it with get_float1, and an '
            'expression reads a name with one node',
        ),
        # instances
        (
            function(0, node('instance', 'float', 'other')),
            "node 0 (instance): it calls `other`, which isn't one of the package's function graphs, nor of the functions of "
            "functions.sbs, functions_hash.sbs and 3d_functions.sbs in Designer's library" + BY_A_SCRIPT % 'call it',
        ),
        (
            function(1, V2, node('instance', 'float4', 'paint', uv=0)),
            'node 1 (instance): its input `k` has nothing connected',
        ),
        # constants
        (
            function(2, I, node('const_int1', 'int', -1), node('add', 'int', a=0, b=1)),
            'node 1 (const_int1): it holds -1, a negative int, ' + NEGATIVE,
        ),
        (
            function(0, node('const_int2', 'int2', (1, -1))),
            'node 0 (const_int2): it holds -1, a negative int, ' + NEGATIVE,
        ),
        (
            function(0, node('const_float1', 'float', float('inf'))),
            'node 0 (const_float1): it holds inf, which no number of the grammar writes',
        ),
        (
            function(1, V2, node('samplecol', 'float4', (0, 4), pos=0)),
            "node 1 (samplecol): it holds (0, 4), which sample()'s index and filter= and wrap= can't write",
        ),
        (
            function(1, V2, node('swizzle1', 'float', 4, vector=0)),
            'node 1 (swizzle1): it holds 4, which no swizzle writes',
        ),
        # inputs
        (function(1, F, node('add', 'float', a=0)), 'node 1 (add): its input `b` has nothing connected'),
        (function(1, I, node('neg', 'int', a=0)), 'node 1 (neg): it negates an int, ' + NEGATIVE),
        (
            function(1, V2, node('atan2', 'float', a=0)),
            'node 1 (atan2): its input is fed by get_float2, and atan2(y, x) builds a vector2 or a const_float2 of '
            'its own there',
        ),
        # a node no path reaches from the output
        (function(2, F, G, node('add', 'float', a=0, b=0)), 'node 1 (get_float1): it feeds nothing the output reads'),
    ],
)
def test_a_node_the_grammar_cant_write_is_named_with_the_reason(f: Function, message: str) -> None:
    assert refusal(f, functions=PACKAGE) == message


def test_a_variable_is_refused_where_the_function_reading_it_cant() -> None:
    f = function(0, node('get_float2', 'float2', '$pos'))
    assert refusal(f, kind='parameter') == (
        "node 0 (get_float2): `$pos` isn't the pixel's position in a parameter's function, where it reads another "
        "value: use it in a Pixel Processor's function"
    )
    assert function_text(f, {}, {}, 'perpixel', None) == '$pos'


def test_an_fx_maps_variables_are_written_in_an_fx_maps_function() -> None:
    # the kind lets the writer, and the compiler it checks the text with, read them
    text = '$depth * $depthpow2 + $number + $pos.x'
    assert written(text, {}, kind='fxmap') == text


def test_a_name_an_expression_cant_write_is_refused() -> None:
    # an input value's name, `#` and a letter first (REVIEW.md SRV-298): `#a-b` reads as `#a - b`
    assert refusal(function(0, node('get_float1', 'float', '#a-b')), {'#a-b': 'float'}) == (
        "node 0 (get_float1): `#a-b` is not an input value's name an expression can write: write # and a letter, then "
        'letters, digits and _'
    )
    assert refusal(function(0, node('get_float1', 'float', 'a-b')), {'a-b': 'float'}) == (
        'node 0 (get_float1): `a-b` is not a name an expression can write: write letters, digits and _, not starting '
        'with a digit' + BY_A_SCRIPT % 'read it'
    )
    assert refusal(function(0, node('instance', 'float', 'abs')), functions={'abs': Resource({}, 'float', ())}) == (
        'node 0 (instance): `abs` is a function of the grammar, which a call by that name would build'
        + BY_A_SCRIPT % 'call it'
    )


def test_atan2_of_a_vector2_feeding_other_nodes_too_is_refused() -> None:
    # atan2(y, x) builds its vector2 of its own
    f = function(
        4,
        F,
        G,
        node('vector2', 'float2', componentsin=0, componentslast=1),
        node('atan2', 'float', a=2),
        node('add', 'float', a=3, b=5),
        node('swizzle1', 'float', 0, vector=2),
    )
    assert refusal(f) == (
        'node 3 (atan2): its input is fed by a vector2 that feeds other nodes too, and atan2(y, x) builds a vector2 or '
        'a const_float2 of its own there'
    )


# same_function: the same nodes up to their order


def test_two_functions_of_the_same_nodes_in_another_order_are_the_same() -> None:
    f = compiled('f * 2 + g')
    shuffled = function(
        2, G, node('const_float1', 'float', 2.0), node('add', 'float', a=4, b=0), F, node('mul', 'float', a=3, b=1)
    )
    assert same_function(f, shuffled) and same_function(shuffled, f)


@pytest.mark.parametrize('expression', ['v2 + float2(1, 2)', '$pos.yx', "sample(1, $pos, wrap='clamp')"])
def test_a_function_whose_constants_came_through_json_is_written(expression: str) -> None:
    # a helper's JSON gives each vector, swizzle's indices and sample's pair as a list (REVIEW.md SRV-295)
    f = compiled(expression, images=True, kind='perpixel')
    as_json: Function = json.loads(json.dumps(read(f)))
    assert function_text(as_json, INPUTS, {}, 'perpixel', None) == expression


def test_floats_compare_in_32_bits_and_a_list_as_a_tuple() -> None:
    f = compiled('v2 + float2(0.1234567891, 1)')
    as_json: Function = json.loads(json.dumps(read(f)))  # as a helper's JSON gives it: each tuple a list
    assert same_function(f, as_json) and same_function(as_json, f)


@pytest.mark.parametrize(
    ('expression', 'other'),
    [
        ('f + g', 'f - g'),  # definition
        ('f + g', 'f + 1'),  # definition of a node fed
        ('f * 2', 'f * 3'),  # constant
        ('v2 * 2', 'v2 * 2.5'),  # constant
        ('sample(0, $pos)', "sample(0, $pos, wrap='clamp')"),  # constant
        ('f - g', 'g - f'),  # connection
        ('f + g', 'g'),  # output and node count
    ],
)
def test_functions_differing_in_one_field_are_not_the_same(expression: str, other: str) -> None:
    a, b = compiled(expression, images=True), compiled(other, images=True)
    assert not same_function(a, b) and not same_function(b, a)


def test_a_node_reading_other_input_ids_is_not_the_same() -> None:
    # the same definitions and constants: one add reads b, the other x (REVIEW.md TST-1138)
    a = function(2, F, G, node('add', 'float', a=0, b=1))
    b = function(2, F, G, node('add', 'float', a=0, x=1))
    assert not same_function(a, b) and not same_function(b, a)


def test_every_definition_has_a_form_but_the_six_the_grammar_cant_write() -> None:
    # FORMS is built from name patterns: a definition they miss would be refused as having no form (REVIEW.md TST-1138)
    assert set(FORMS) <= set(DEFINITIONS)
    assert set(DEFINITIONS) - set(FORMS) == {'sequence', 'set', 'while', 'passthrough', 'isdefined', 'const_string'}


def test_a_node_of_another_type_is_not_the_same() -> None:
    f = compiled('f + g')
    other: Function = {**f, 'nodes': [*f['nodes'][:-1], {**f['nodes'][-1], 'type': 'float2'}]}
    assert not same_function(f, other) and not same_function(other, f)


def test_a_node_no_path_reaches_makes_another_function() -> None:
    f = compiled('f + g')
    other: Function = {**f, 'nodes': [*f['nodes'], node('const_float1', 'float', 1.0)]}
    assert not same_function(f, other) and not same_function(other, f)


def test_a_node_no_path_reaches_makes_another_function_of_as_many_nodes() -> None:
    # as many nodes in both, those the output reaches the same: only the count of nodes reached tells them apart, as the
    # walk from the output visits in the other function the nodes paired with those it visits (REVIEW.md TST-1150)
    f = compiled('-f')
    a: Function = {**f, 'nodes': [*f['nodes'], node('const_float1', 'float', 1.0)]}
    b: Function = {**f, 'nodes': [*f['nodes'], G]}
    assert not same_function(a, b) and not same_function(b, a)


def test_a_node_shared_in_one_function_and_not_in_the_other_is_not_the_same() -> None:
    # the same definitions: one of the two nodes the unshared function adds stands apart in the shared one
    unshared = compiled('dot(v2 + 1, v2 + 1)')
    shared = compiled('n = v2 + 1; dot(n, n)')
    shared['nodes'] += [node('const_float2', 'float2', (1.0, 1.0)), node('add', 'float2', a=0, b=4)]
    assert sorted(n['definition'] for n in shared['nodes']) == sorted(n['definition'] for n in unshared['nodes'])
    assert not same_function(unshared, shared) and not same_function(shared, unshared)


def test_a_function_nested_deeper_than_python_recurses_is_refused() -> None:
    # Designer has no such limit: 500 adds in a chain, each fed by the one before
    nodes = [F, *(node('add', 'float', a=k, b=0) for k in range(500))]
    assert refusal(function(500, *nodes)) == (
        "node 500 (add): the nodes feeding it nest deeper than Python's recursion lets the text be written"
    )
