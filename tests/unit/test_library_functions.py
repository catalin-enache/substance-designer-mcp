"""Designer's library functions as the server knows them (library_functions.py): read from the files of a small library
(small_library.py), and what a formula calling them is told. The compiler's side of a call is test_library_calls.py's.
The functions category compares the inputs, the output, the loops, the `rand` and Designer's variables of every function
of Designer's own library with what Designer gives (check_the_library_functions_read). It measures the order of a
function's events on a few of them only (check_a_library_function_computes_its_argument_after_it_writes)."""

import os
import xml.etree.ElementTree as ET

import pytest
import small_library
import test_set_function
import test_set_fx_map
from test_function_compiler import refused

from conftest import BY_A_SCRIPT, server
from function_compiler import Event, Resource, compile_expression, compile_steps
from library_functions import library_functions, shared_variables
from server_tools.functions import _callable, _Resource, _Typed


@pytest.fixture(scope='module')
def folder(tmp_path_factory: pytest.TempPathFactory) -> str:
    return str(small_library.written_in(tmp_path_factory.mktemp('packages')))


def test_a_library_function_is_read_with_its_inputs_and_its_output_by_its_definition(folder: str) -> None:
    library = library_functions(folder)
    assert list(library) == [
        *('functions.sbs/Math/oneminus', 'functions.sbs/Random/noisy', 'functions.sbs/time'),
        'functions_hash.sbs/hashed',
        *('3d_functions.sbs/%s' % path for path, _ in small_library.SHAPES),
    ]
    oneminus = library['functions.sbs/Math/oneminus']
    assert oneminus == Resource({'x': 'float'}, 'float', (), trace=(Event('input', 'x'),))
    assert library['3d_functions.sbs/colour'].output == 'float4'


def test_the_files_are_read_once(folder: str, monkeypatch: pytest.MonkeyPatch) -> None:
    library = library_functions(folder)
    monkeypatch.setattr(ET, 'parse', None)
    assert library_functions(folder) is library


def test_what_a_library_function_does_is_joined_across_its_calls_and_its_files(folder: str) -> None:
    far = library_functions(folder)['3d_functions.sbs/far']
    assert (far.loops, far.rand, far.variables) == (True, True, ('$time',))
    ball = library_functions(folder)['3d_functions.sbs/shapes/ball']
    assert (ball.loops, ball.rand, ball.variables) == (False, False, ())


@pytest.mark.parametrize(
    ('path', 'optional', 'trace'),
    [
        ('coloured', (), [Event('input', 'shape'), Event('write', 'v_color')]),
        (
            'shapes/ball',
            ('radius', 'p_input'),
            [
                Event('input', 'p_input'),
                Event('read', 'p', 'p_input'),
                Event('input', 'radius'),
                Event('write', 'v_color'),
            ],
        ),
        ('shapes/cone', (), [Event('read', 'p'), Event('write', 'v_color')]),
        (
            'moves/twist',
            ('p_input',),
            [Event('input', 'p_input'), Event('read', 'p', 'p_input'), Event('write', 'p'), Event('input', 'sdf')],
        ),
        ('moves/scale', (), [Event('read', 'p'), Event('write', 'p'), Event('input', 'sdf')]),
        ('moves/placed', (), [Event('input', 'p_input'), Event('write', 'p'), Event('write', 'v_color')]),
        ('colour', (), [Event('read', 'v_color')]),
        ('tinted', (), []),
    ],
)
def test_what_a_library_function_shares_with_its_caller_is_read_in_the_order_designer_computes_it(
    folder: str, path: str, optional: tuple[str, ...], trace: list[Event]
) -> None:
    read = library_functions(folder)['3d_functions.sbs/' + path]
    assert (read.optional, list(read.trace)) == (optional, trace)


@pytest.fixture(scope='module')
def broken(tmp_path_factory: pytest.TempPathFactory) -> str:
    """A folder without functions.sbs, whose functions_hash.sbs holds no XML, and some of whose 3D functions can't be
    read."""
    folder = tmp_path_factory.mktemp('broken')
    small_library.write(
        folder, '3d_functions.sbs', small_library.SOME_UNREAD, {'1': '3d_functions.sbs', '9': 'gone.sbs'}
    )
    (folder / 'functions_hash.sbs').write_text('no XML')
    return str(folder)


ODD = "it names '4096', which this server doesn't know"
NO_FILE = '%s: No such file or directory'


@pytest.mark.parametrize(
    ('formula', 'reason'),
    [
        ('odd()', ODD),
        ('odd_input()', ODD),
        # whatever arguments it is given, as its inputs aren't known
        ('library("odd_input", 1, x=2)', ODD),
        ('headless()', 'it has no output node'),
        ('calls_odd()', "it calls 3d_functions.sbs/odd, which can't be read: " + ODD),
        (
            'calls_gone()',
            "it calls gone.sbs/deep/looped, which can't be read: " + NO_FILE % os.path.join('{folder}', 'gone.sbs'),
        ),
    ],
)
def test_a_call_of_a_function_that_cant_be_read_is_told_why(broken: str, formula: str, reason: str) -> None:
    name = formula.partition('"')[2].partition('"')[0] or formula[:-2]
    assert refused(formula, {}, library_functions(broken)) == (
        "column 1: `%s` calls %s, a function of Designer's library that can't be read: %s"
        % (formula, name, reason.format(folder=broken))
    )


def test_the_functions_that_can_be_read_are_called_whatever_others_and_files_cant(broken: str) -> None:
    functions = library_functions(broken)
    assert compile_expression('fine() + 1', {}, functions)['type'] == 'float'
    assert refused('library("nope")', {}, functions) == (
        "column 1: unknown function `nope` of Designer's library; the nearest of the 2 functions of Designer's library are "
        "fine and good; files of Designer's library that can't be read: %s, %s: syntax error: line 1, column 0"
        % (NO_FILE % os.path.join(broken, 'functions.sbs'), os.path.join(broken, 'functions_hash.sbs'))
        + BY_A_SCRIPT % 'call a function graph of another .sbs file'
    )


INPUTS = {'f': 'float', 'v3': 'float3'}
ELSEWHERE = 'it reads what another function of this node or FX-Map wrote, or '
NOTHING_BEFORE = ', and nothing in this function writes p before it: %s0.' % ELSEWHERE
# what a node of the function sets later is no 0 before
ONLY_AFTER = ', and nothing in this function writes p before it, only after it: %sany value.' % ELSEWHERE
READS_P = 'ball reads the variable p, as its call leaves out p_input'
LEFT_OUT = READS_P + NOTHING_BEFORE


def written(*what: str) -> str:
    return 'Variables written, which a library function computed later can read: %s.' % '; '.join(what)


# by formula, the lines that tell what its library functions share
SHARED = {
    'oneminus(f)': [],
    'ball(f, v3)': [written('ball writes v_color')],
    'ball(f)': [LEFT_OUT, written('ball writes v_color')],
    # the twist writes p, then computes the ball
    'twist(ball(f), v3)': [written('twist writes p', 'ball writes v_color')],
    'b = ball(f); twist(b, v3)': [written('twist writes p', 'ball writes v_color')],
    # computed once, before the twist
    'b = ball(f); b + twist(b, v3)': [READS_P + ONLY_AFTER, written('ball writes v_color', 'twist writes p')],
    # a loop's function computes each name where it is bound
    'b = ball(f)\nx = 0.0\nfor i in range(2):\n    x = x + b\ntwist(x, v3)': [
        READS_P + ONLY_AFTER,
        written('ball writes v_color', 'twist writes p'),
    ],
    'scale(ball(f))': [
        'scale reads the variable p, whatever its call gives it' + ONLY_AFTER,
        written('scale writes p', 'ball writes v_color'),
    ],
    'twist(scale(f), v3)': [written('twist and scale write p')],
    'c = colour(); ball(f, v3) + c.x': [written('ball writes v_color')],
    'c = colour(); c.x + ball(f, v3)': [
        'colour reads the variable v_color, whatever its call gives it, and nothing in this function writes v_color '
        'before it, only after it: %sany value.' % ELSEWHERE,
        written('ball writes v_color'),
    ],
    # one of its variables is set later, the other never
    'c = both(); c.x + ball(f, v3)': [
        'both reads the variable v_color, whatever its call gives it, and nothing in this function writes v_color before '
        'it, only after it: %sany value.' % ELSEWHERE,
        'both reads the variable v_id, whatever its call gives it, and nothing in this function writes v_id before it: '
        '%s0.' % ELSEWHERE,
        written('ball writes v_color'),
    ],
    # it reads two variables, in one line
    'both()': [
        'both reads the variables v_color and v_id, whatever its call gives it, and nothing in this function writes them '
        'before it: %s0.' % ELSEWHERE
    ],
    # one line for two calls of a function
    'ball(f) + ball(1)': [LEFT_OUT, written('ball writes v_color')],
    # through a function graph of the package
    'moved(ball(f), v3)': [written('moved writes p', 'ball writes v_color')],
}


@pytest.mark.parametrize(('formula', 'lines'), SHARED.items(), ids=list(SHARED))
def test_what_the_library_functions_of_a_formula_share_is_said(folder: str, formula: str, lines: list[str]) -> None:
    moved = Resource({'sdf': 'float', 'at': 'float3'}, 'float', ('3d_functions.sbs/moves/twist',))
    functions = {**library_functions(folder), 'moved': moved}
    compiled = compile_expression(formula, INPUTS, functions, kind='perpixel')
    assert shared_variables(compiled, INPUTS, functions, None) == lines


@pytest.mark.parametrize(
    ('formula', 'inputs', 'lines'),
    [
        # the graph input p is no variable that the ball reads
        ('ball(p.x)', {'p': 'float3'}, [LEFT_OUT, written('ball writes v_color')]),
        (
            'twist(ball(f), p)',
            {'p': 'float3', 'v_color': 'float4'},
            [
                written('twist writes p', 'ball writes v_color'),
                'Another function of this node or FX-Map that reads the graph input p or v_color can get the value written.',
            ],
        ),
    ],
)
def test_a_graph_input_of_a_name_written_is_said_to_change_in_the_nodes_other_functions(
    folder: str, formula: str, inputs: dict[str, str], lines: list[str]
) -> None:
    inputs, functions = {**INPUTS, **inputs}, library_functions(folder)
    compiled = compile_expression(formula, inputs, functions, kind='parameter')
    assert shared_variables(compiled, inputs, functions, None) == lines


@pytest.mark.parametrize(
    ('formula', 'before', 'otherwise', 'writers'),
    [
        ('ball(p)', 'before it', '0', ['ball writes v_color']),
        (
            'b = ball(p); b + twist(b, float3(p, p, p))',
            'before it, only after it',
            'any value',
            ['ball writes v_color', 'twist writes p'],
        ),
    ],
    ids=['never set', 'set later'],
)
def test_a_function_graph_may_be_called_where_its_caller_wrote_the_variable(
    folder: str, formula: str, before: str, otherwise: str, writers: list[str]
) -> None:
    functions = library_functions(folder)
    # its own input p keeps its value, so no line is on it
    compiled = compile_expression(formula, {'p': 'float'}, functions, 'mine')
    assert shared_variables(compiled, {'p': 'float'}, functions, 'mine') == [
        'ball reads the variable p, as its call leaves out p_input, and nothing in mine writes p %s: it reads what a '
        "library function wrote before mine's caller called it, or %s." % (before, otherwise),
        written(*writers),
    ]


# The tools: the folder their read gives, and the lines of their results


def test_a_nodes_function_calls_the_library_in_the_folder_read(monkeypatch: pytest.MonkeyPatch, folder: str) -> None:
    fake = test_set_function.faked(monkeypatch, {**test_set_function.PIXEL, 'library': folder})
    said = server.set_function('ball(tint.x)', '7').splitlines()
    [(call, _)] = fake.edits
    compiled = test_set_function.arguments(call)[2]
    types = test_set_function.TYPES
    assert compiled == compile_expression('ball(tint.x)', types, library_functions(folder), kind='perpixel')
    assert said[-2:] == [LEFT_OUT, written('ball writes v_color')]


def test_a_function_graph_calls_the_library_too(monkeypatch: pytest.MonkeyPatch, folder: str) -> None:
    read = test_set_function.resource_target({})
    test_set_function.faked_resource(monkeypatch, {**read, 'library': folder})
    said = server.set_function('twist(k, uv)', function='paint', inputs={'k': 'float', 'uv': 'float3'}).splitlines()
    assert said[-1] == written('twist writes p')


TWIST, BALL = '3d_functions.sbs/moves/twist', '3d_functions.sbs/shapes/ball'
READ_THERE = ' Read there, the graph input %s can give the value written.'


@pytest.mark.parametrize(
    ('calls', 'reached_by', 'lines'),
    [
        # v_color, which the ball writes, it wrote before
        (
            [BALL],
            {'7': ['p', 'v_color'], '8/3': ['p']},
            ['paint now writes p, and 7.opacity and 8/3.opacity call it.' + READ_THERE % 'p'],
        ),
        # not 9, whose graph has no input of a name written
        (
            [],
            {'7': ['p'], '8': ['v_color'], '9': ['k']},
            ['paint now writes v_color and p, and 7.opacity and 8.opacity call it.' + READ_THERE % 'v_color or p'],
        ),
        ([], {'7': ['k', 'p']}, ['paint now writes p, and 7.opacity calls it.' + READ_THERE % 'p']),
        ([], {'7': ['k'], '8': []}, []),
        (['wrap'], {'7': ['p']}, []),  # through another function graph
        ([], {}, []),
    ],
    ids=['one variable more', 'two graphs', 'one graph input', 'no graph input', 'none more', 'no caller'],
)
def test_the_callers_of_a_function_graph_that_now_writes_a_variable_are_named(
    monkeypatch: pytest.MonkeyPatch, folder: str, calls: list[str], reached_by: dict[str, list[str]], lines: list[str]
) -> None:
    given: dict[str, _Typed] = {'k': test_set_function.FLOAT1, 'uv': {'type': 'float3', 'getter': 'get_float3'}}
    paint: _Resource = {**test_set_function.PAINT, 'inputs': given, 'output': 'float', 'calls': calls}
    functions: dict[str, _Resource] = {'paint': paint, 'wrap': {**paint, 'calls': [TWIST, BALL]}}
    reaching = [
        test_set_function.reach(where, 'opacity', 'parameter', None, inputs=inputs)
        for where, inputs in reached_by.items()
    ]
    read = test_set_function.resource_target(functions, reaching=reaching)
    test_set_function.faked_resource(monkeypatch, {**read, 'library': folder})
    said = server.set_function('twist(ball(k, uv), uv)', function='paint').splitlines()
    assert said[1:] == [*lines, written('twist writes p', 'ball writes v_color')]


def test_an_fx_maps_function_calls_the_library_too(monkeypatch: pytest.MonkeyPatch, folder: str) -> None:
    test_set_fx_map.faked(monkeypatch, {**test_set_fx_map.TARGET, 'library': folder})
    said = server.set_fx_map('9', test_set_fx_map.leaf(patternrotation='ball(k)')).splitlines()
    where = '%s.patternrotation: ' % test_set_fx_map.LEAF_ID
    assert said[-2:] == [where + LEFT_OUT, where + written('ball writes v_color')]


@pytest.mark.parametrize(
    ('calls', 'may_draw'),
    [('3d_functions.sbs/fine', False), ('3d_functions.sbs/odd', True), ('blend.sbs/unread', True)],
    ids=['read', "that can't be read", 'of a file not read'],
)
def test_a_function_graph_calling_a_library_function_the_server_doesnt_know_may_draw(
    broken: str, calls: str, may_draw: bool
) -> None:
    own: _Resource = {**test_set_function.PAINT, 'inputs': {}, 'calls': [calls]}
    functions = _callable({'functions': {'own': own}, 'library': broken})
    text = 'a = own()\nb = a.x * 2\na.x if b > 1 else b'
    [step] = compile_steps(text, ['a'], {}, functions)['steps']
    assert any(part.apart for part in step.parts) == may_draw
