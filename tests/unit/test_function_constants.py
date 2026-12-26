"""function_compiler: the constants a text declares on its first lines, `k: const = float(0.5)`, as apply_edits' copy
writes them above the text a copy keeps (designer_helpers/copied_constants.py). A read of `k` is then a constant in the
nodes, and the lines below are the text of the function copied, letter for letter. What Designer makes of them: the
node_copies category."""

from textwrap import dedent

import pytest
from test_function_compiler import refused

from function_changes import changed
from function_compiler import Constant, Function, Node, compile_expression
from function_shown import Held, shown
from function_text import same_function

READS = 'k2 = f * 2  # f, twice\nf + k2 * #x.x + f'
GIVEN = {'f': 'float', '#x': 'float4', 'm': 'int'}
FIRST = 'f: const = float(0.5)\n#x: const = float4(1, 0, 0.25, 1)\n'
LOOP = dedent("""\
    # f is read in every step
    points = [float2(0.1, 0.2), float2(f, 0.4)]
    total = 0.0
    for i in range(len(points)):
        total = total + points[i].x * f
    total + f
""")


def put_in(function: Function, name: str, definition: str, constant: Constant) -> Function:
    """`function` with a constant in place of each node that reads `name`."""
    nodes: list[Node] = [
        {**n, 'definition': definition, 'constant': constant}
        if n['definition'].startswith('get_') and n['constant'] == name
        else n
        for n in function['nodes']
    ]
    assert nodes != function['nodes'], 'nothing reads %s' % name
    return {**function, 'nodes': nodes}


def test_a_constant_stands_where_its_name_was_read() -> None:
    plain = compile_expression(READS, GIVEN)
    copied = put_in(plain, 'f', 'const_float1', 0.5)
    copied = put_in(copied, '#x', 'const_float4', (1.0, 0.0, 0.25, 1.0))
    text = FIRST + READS
    assert compile_expression(text, GIVEN) == {**copied, 'text': text}


def test_a_function_holding_a_loop_keeps_the_names_of_its_variables() -> None:
    """They end with a hash of the text, and the copy's nodes hold those of the function copied."""
    copied = put_in(compile_expression(LOOP, GIVEN), 'f', 'const_float1', 0.5)
    text = 'f: const = float(0.5)\n' + LOOP
    assert compile_expression(text, GIVEN) == {**copied, 'text': text}


@pytest.mark.parametrize(
    ('written', 'definition', 'constant'),
    [
        ('float(0.1)', 'const_float1', 0.1),
        ('float(-1e-07)', 'const_float1', -1e-07),
        ('float2(1, -2.5)', 'const_float2', (1.0, -2.5)),
        ('float3(1, 2, 3)', 'const_float3', (1.0, 2.0, 3.0)),
        ('int(3)', 'const_int1', 3),
        ('int2(3, 4)', 'const_int2', (3, 4)),
        ('int3(3, 4, 5)', 'const_int3', (3, 4, 5)),
        ('int4(3, 4, 5, 6)', 'const_int4', (3, 4, 5, 6)),
        ('true', 'const_bool', True),
        ('false', 'const_bool', False),
        ("'a # b\\n'", 'const_string', 'a # b\n'),
    ],
)
def test_a_constant_of_each_type(written: str, definition: str, constant: Constant) -> None:
    # no graph input is needed: the line says the type
    function = compile_expression('k: const = %s\nk' % written, {})
    assert [(n['definition'], n['constant']) for n in function['nodes']] == [(definition, constant)]
    assert type(function['nodes'][0]['constant']) is type(constant)


def test_the_line_wins_over_the_input_of_that_name() -> None:
    assert compile_expression('f: const = float2(1, 2)\nf', GIVEN)['type'] == 'float2'


def test_a_constant_nothing_reads_is_named_as_unused() -> None:
    text = 'f: const = float(0.5)\nm: const = int(2)\na = m\nf'
    function = compile_expression(text, GIVEN)
    assert function['unused'] == ['`m` (line 2, column 1)', '`a` (line 3, column 1)']
    assert [n['constant'] for n in function['nodes']] == [0.5]
    indented = compile_expression('f: const = float(0.5)\n  m: const = int(2)\nf', GIVEN)
    assert indented['unused'] == ['`m` (line 2, column 3)']


def test_a_mistake_below_the_constants_is_placed_in_the_whole_text() -> None:
    assert refused('f: const = float(0.5)\nf + nope', GIVEN).startswith('line 2, column 5: unknown name `nope`')
    assert refused(FIRST + 'a = f\na + nope', GIVEN).startswith('line 4, column 5: unknown name `nope`')
    assert refused(FIRST, GIVEN) == 'the expression is empty'


@pytest.mark.parametrize(
    'written',
    # one that names anything too: an input, another constant, a variable of Designer's (REVIEW.md SRV-458, SRV-460)
    [
        *('0.5', '3', '[1, 2]', 'float(1) + 2', 'float(int(3))'),
        *('k', 'float(m)', 'float(f)', '$pos', '($pos)', 'float2($pos)', 'float2($pos.x, 1)', 'float'),
    ],
)
def test_a_line_that_gives_no_constant_is_refused(written: str) -> None:
    assert refused('f: const = float(1)\nm: const = %s\nf' % written, GIVEN) == (
        'line 2, column 12: `%s` is no constant: write float(0.5), int(3), float4(1, 0, 0, 1), true, or a text in quotes'
        % written
    )


@pytest.mark.parametrize('written', ['float(0.5) #half', 'true #on', 'float(#x)'])
def test_a_refused_line_with_a_hash_and_a_letter_says_how_a_comment_starts(written: str) -> None:
    # REVIEW.md SRV-462: as the lines below the constants do. An input value's name reads the same
    assert refused('m: const = %s\nm' % written, GIVEN) == (
        'line 1, column 12: `%s` is no constant: write float(0.5), int(3), float4(1, 0, 0, 1), true, or a text in '
        'quotes; a comment starts with `# `' % written
    )


@pytest.mark.parametrize(
    ('written', 'column', 'why'),
    [
        ('float2(1)', 12, 'float2 takes components that add up to 2, and `float2(1)` gives 1'),
        ('float(true)', 18, '`true` is a bool, where `float(true)` takes an int or float'),
        ('float(0.5', 17, "'(' was never closed"),
        ('int(1.5)', 16, '`1.5` must be an int here'),
        ('int2(3, -1)', 20, '`-1` is a negative int, which Designer computes wrongly'),
        ('int(4294967296)', 16, '`4294967296` is above 2147483647, the largest int Designer holds'),
    ],
)
def test_a_cast_is_refused_as_in_the_rest_of_the_grammar(written: str, column: int, why: str) -> None:
    assert refused('m: const = %s\nm' % written, GIVEN).startswith('line 1, column %d: %s' % (column, why))
    assert refused('f: const = float(1)\nm: const = %s\nm' % written, GIVEN).startswith('line 2, column %d: ' % column)


@pytest.mark.parametrize(
    'line',
    [
        'f: const=float(0.5)',
        'f :const =  float( 0.5 )  ',
        'f: const = float(0.5)  # half, not float(1)',
        '  f: const = float(0.5)',
    ],
)
def test_a_line_is_spaced_and_commented_as_the_rest_of_a_text(line: str) -> None:
    # REVIEW.md SRV-459
    plain = compile_expression('f: const = float(0.5)\n' + READS, GIVEN)
    assert compile_expression(line + '\n' + READS, GIVEN) == {**plain, 'text': line + '\n' + READS}


@pytest.mark.parametrize(('written', 'value'), [('true  # on', True), ("'a # b'  # not c", 'a # b')])
def test_a_constant_that_is_no_cast_takes_a_comment_too(written: str, value: bool | str) -> None:
    [node] = compile_expression('k: const = %s\nk' % written, {})['nodes']
    assert node['constant'] == value


def test_a_text_indented_as_a_whole_declares_constants() -> None:
    # as set_function takes one with none, and as a copy's lines above such a text
    below = '    a = f * 2\n    a + f'
    whole = '    f: const = float(0.5)\n' + below
    nodes = compile_expression('f: const = float(0.5)\na = f * 2\na + f', GIVEN)['nodes']
    assert compile_expression(whole, GIVEN)['nodes'] == nodes
    assert compile_expression('f: const = float(0.5)\n' + below, GIVEN)['nodes'] == nodes
    assert refused(whole + ' + nope', GIVEN).startswith('line 3, column 13: unknown name `nope`')


@pytest.mark.parametrize(
    ('text', 'inputs', 'defining', 'said'),
    [
        (
            'nope',
            {'k': 'int', 'm': 'int'},
            None,
            'unknown name `nope`; the graph inputs are k, m; the constants are #x, k',
        ),
        ('nope', {'k': 'int'}, 'half', 'unknown name `nope`; its inputs are k; the constants are #x, k'),
        ('nope', {}, None, 'unknown name `nope`; the graph has no inputs; the constants are #x, k'),
        ('nope', {}, 'half', 'unknown name `nope`; it has no inputs; the constants are #x, k'),
        (
            '#y',
            {'#x': 'int', '#z': 'int'},
            None,
            'the node has no input value `#y`; its input values are #x, #z; the constants are #x, k',
        ),
        (
            '#y',
            {'k': 'int'},
            None,
            "the node has no input value `#y`, nor any other: connect a value into it first (apply_edits' connect to "
            "input '#y'); the constants are #x, k",
        ),
        ('k = 2.0\nk', {'k': 'int'}, None, '`k` is a constant: bind another name'),
        ('#x = 2.0\n#x', {}, None, '`#x` is a constant: bind another name'),
    ],
)
def test_below_the_lines_a_constant_is_called_one(
    text: str, inputs: dict[str, str], defining: str | None, said: str
) -> None:
    # REVIEW.md SRV-460, SRV-461: and the inputs listed are all there are, one of a constant's name too
    lines = 'k: const = float(1)\n#x: const = float(2)\n'
    assert refused(lines + text, inputs, defining=defining) == 'line 3, column 1: ' + said


def test_a_function_graph_reads_a_constant_named_as_an_input_value() -> None:
    [node] = compile_expression('#x: const = float(2)\n#x', {}, defining='half')['nodes']
    assert node['constant'] == 2


def test_a_constant_declared_twice_is_refused() -> None:
    twice = 'f: const = float(1)\nf: const = float(2)\nf'
    assert refused(twice, GIVEN) == 'line 2, column 1: `f` is a constant already'
    assert refused(twice.replace('\nf:', '\n  f:'), GIVEN) == 'line 2, column 3: `f` is a constant already'


def test_a_constant_is_declared_on_the_first_lines_only() -> None:
    assert 'the first lines' in refused('a = f\nk: const = float(1)\na + k', GIVEN)


@pytest.mark.parametrize('text', [READS, LOOP], ids=['no loop', 'loop'])
def test_describe_graph_shows_the_text_and_changes_edits_it(text: str) -> None:
    source = compile_expression(text, GIVEN)
    kept = 'f: const = float(0.5)\n' + text
    held: Function = {**put_in(source, 'f', 'const_float1', 0.5), 'text': kept}
    # with the input there, of another type, or gone
    for inputs in (GIVEN, {**GIVEN, 'f': 'int'}, {'#x': 'float4'}):
        found = shown(Held(function=held, ids=[], why=None), inputs, {}, 'parameter')
        assert (found.text, found.line, found.outdated) == (kept, '', None)
    now, _ = changed('n.p', found, [{'old': 'f: const = float(0.5)', 'new': 'f: const = float(0.75)'}])
    assert same_function(compile_expression(now, GIVEN), put_in(source, 'f', 'const_float1', 0.75))
    # a text that isn't true, as after a change by hand, isn't claimed
    by_hand: Function = {**put_in(source, 'f', 'const_float1', 0.25), 'text': kept}
    assert shown(Held(function=by_hand, ids=['1'] * 99, why=None), GIVEN, {}, 'parameter').outdated == ''
