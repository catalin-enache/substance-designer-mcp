"""describe_graph of a function shown as set_function's expression (ROADMAP item 117): function_shown.py, which
normalizes the function read, writes it, compiles the text back and compares; and describe_graph's function branch
(server_tools/discovery.py), the helper's answer faked."""

import json

import pytest
from test_function_text import V2, F, G, function, node

from conftest import fake_bridge, server
from function_compiler import ONLY_PROCESSORS, Function, Kind, Resource, compile_expression
from function_shown import LOST_CALL, Held, Shown, normalized, shown
from function_text import NO_FORM
from server_tools.discovery import _FunctionRead
from server_tools.functions import _Resource, _Typed

# the graph's inputs as the read gives them, and as the compiler reads them
READ_INPUTS: dict[str, _Typed] = {
    'f': {'type': 'float', 'getter': 'get_float1'},
    'g': {'type': 'float', 'getter': 'get_float1'},
    'v2': {'type': 'float2', 'getter': 'get_float2'},
}
INPUTS = {'f': 'float', 'g': 'float', 'v2': 'float2'}

F_AGAIN = node('get_float1', 'float', 'f')  # another get node reading f, with F's getter
TWICE = function(2, F, F_AGAIN, node('add', 'float', a=0, b=1))  # f + f, f read by two get nodes
SAMPLED = function(1, V2, node('samplecol', 'float4', (0, 0), pos=0))  # sample(0, v2)


# an author's text with what no expression written from its nodes gives back: names, a comment, a blank line, a list and
# a loop (ROADMAP item 154)
AUTHORED = """# the marks' weights
weights = [0.25, f, g]
total = 0.0

for i in range(len(weights)):
    total = total + weights[i]  # each in turn
total / 3
"""


IDS = [str(10 + k) for k in range(100)]  # the nodes' Designer ids


def kept(function: Function, text: str) -> Function:
    """`function` read from Designer with `text` kept in it."""
    return {**function, 'text': text}


def held(function: Function, ids: list[str] = IDS) -> Held:
    """`function` as the read gives it, its nodes' Designer ids `ids`."""
    return {'function': function, 'ids': ids, 'why': None}


def test_a_function_shows_the_text_it_was_built_from() -> None:
    # as given, whole: function_text writes neither its loop (LOOP_NODES) nor its names
    read = compile_expression(AUTHORED, INPUTS)
    assert read['text'] == AUTHORED
    assert shown(held(read, []), INPUTS, {}, 'perpixel') == Shown(AUTHORED, '', None)


def test_a_kept_text_that_gives_other_nodes_isnt_shown() -> None:
    # f * 2, where the nodes give f + g: a node changed by hand
    read = kept(function(2, F, G, node('add', 'float', a=0, b=1)), 'twice = f * 2\ntwice')
    assert shown(held(read), INPUTS, {}, 'perpixel') == Shown('f + g', '', '')


@pytest.mark.parametrize(
    ('text', 'refusal'),
    [
        ('twice = old + g\ntwice', 'line 1, column 9: unknown name `old`; the graph inputs are '),
        ('gone(f, g)', 'column 1: unknown function `gone`; '),
        # what a caller of a function graph that got an input since holds, its loop in no text written from the nodes
        (
            'x = f\nfor i in range(2):\n    x = paint(x)\nx',
            'paint takes 2 arguments (x float, k float), and `paint(x)` gives 1',
        ),
        ('g = f * 2\ng', 'line 1, column 1: `g` is a graph input: bind another name'),
        ('f + ', 'invalid syntax'),
    ],
    ids=[
        'an input renamed',
        'a function graph deleted',
        'a function graph given an input',
        'an input added',
        'the comment changed by hand',
    ],
)
def test_a_kept_text_the_compiler_refuses_is_shown_with_its_refusal(text: str, refusal: str) -> None:
    # to be corrected, though the nodes would write another text (the user, 2026-12-23; REVIEW.md SRV-403, SRV-411)
    read = kept(function(2, F, G, node('add', 'float', a=0, b=1)), text)
    paint = Resource({'x': 'float', 'k': 'float'}, 'float', ())
    given, line, outdated = shown(held(read), INPUTS, {'paint': paint}, 'perpixel')
    assert (given, line) == (text, '') and outdated is not None and refusal in outdated


HALF = {'half': Resource({}, 'float', ())}


def lost(text: str, kind: Kind | None = None) -> Function:
    """The function `text` gives, read from a file that lost its calls: each instance points at no function graph."""
    read = compile_expression(text, INPUTS, HALF, kind=kind)
    for n in read['nodes']:
        if n['definition'] == 'instance':
            n['constant'] = None
    return read


def test_a_kept_text_whose_call_was_lost_is_shown_with_the_reason() -> None:
    # it compiles, to nodes that differ at least by that call: no other tool gives the text back (REVIEW.md SRV-447)
    text = 'part = half()\npart * f'
    assert shown(held(lost(text)), INPUTS, HALF, 'parameter') == Shown(text, '', LOST_CALL)
    # with a node changed by hand as well, which can't be told
    by_hand = kept(lost('half() + f'), text)
    assert shown(held(by_hand), INPUTS, HALF, 'parameter') == Shown(text, '', LOST_CALL)
    # its function graph gone too, the text can't be given back as it is
    assert 'unknown function `half`' in (shown(held(lost(text)), INPUTS, {}, 'parameter').outdated or '')


def test_the_text_of_a_function_graph_holding_a_loop_shows_under_another_identifier() -> None:
    # renamed, or an Explorer copy, one that calls another function graph too (REVIEW.md SRV-404)
    calling = 'total = 0.0\nfor i in range(2):\n    total = total + paint(f)\ntotal'
    functions = {'paint': Resource({'k': 'float'}, 'float', ())}
    read = compile_expression(calling, INPUTS, functions, 'blend', True)
    assert shown(held(read), INPUTS, functions, None, 'fade') == Shown(calling, '', None)


def test_a_kept_text_isnt_shown_beside_a_node_added_by_hand() -> None:
    # raw nodes: G feeds nothing, which the text doesn't build
    read = kept(function(1, F, node('neg', 'float', a=0), G), 'minus = -f\nminus')
    given = shown(held(read), INPUTS, {}, 'perpixel')
    assert given == Shown('-f', 'drops 1 node that feeds nothing the output reads', '')


def test_get_nodes_reading_one_name_with_one_getter_are_merged() -> None:
    normal = normalized(TWICE)
    assert normal.function == function(1, F, node('add', 'float', a=0, b=0))
    assert (normal.places, normal.merged, normal.dropped) == ([0, 2], 1, 0)


def test_nodes_the_output_doesnt_reach_are_dropped() -> None:
    # G feeds nothing; the second neg is fed by F, which the output reads, and feeds nothing itself
    read = function(2, G, F, node('neg', 'float', a=1), node('neg', 'float', a=1))
    normal = normalized(read)
    assert normal.function == function(1, F, node('neg', 'float', a=0))
    assert (normal.places, normal.merged, normal.dropped) == ([1, 2], 0, 2)


def test_a_get_node_the_output_doesnt_reach_is_dropped_not_merged() -> None:
    normal = normalized(function(1, F, node('neg', 'float', a=0), F_AGAIN))
    assert (normal.places, normal.merged, normal.dropped) == ([0, 1], 0, 1)


def test_get_nodes_reading_one_name_with_different_getters_stay() -> None:
    other = node('get_float2', 'float2', 'f')
    read = function(3, F, other, node('swizzle1', 'float', 0, vector=1), node('add', 'float', a=0, b=2))
    normal = normalized(read)
    assert normal.function == read and (normal.places, normal.merged, normal.dropped) == ([0, 1, 2, 3], 0, 0)


def test_a_function_compiled_is_its_own_normal_form() -> None:
    read = function(2, F, V2, node('mulscalar', 'float2', a=1, scalar=0))
    assert normalized(read) == (read, [0, 1, 2], 0, 0)


def shown_of(read: Function, ids: list[str] = IDS, kind: Kind | None = 'perpixel') -> tuple[str | None, str]:
    """shown()'s text and line of `read`, which keeps no text, its nodes' Designer ids 10, 11... unless given, reading
    INPUTS."""
    text, line, outdated = shown(held(read, ids), INPUTS, {}, kind)
    assert outdated is None
    return text, line


def test_a_function_whose_text_compiles_back_to_it_is_shown_as_its_text() -> None:
    assert shown_of(function(2, F, G, node('add', 'float', a=0, b=1))) == ('f + g', '')


def test_the_text_says_what_setting_it_back_changes() -> None:
    read = function(2, F, F_AGAIN, node('add', 'float', a=0, b=1), node('const_float1', 'float', 0.5))
    # what setting it back does, a clause the caller's sentence ends with (REVIEW.md SRV-303)
    assert shown_of(read) == (
        'f + f',
        'makes one get node of each name (1 fewer) and drops 1 node that feeds nothing the output reads',
    )
    stray = function(1, F, node('neg', 'float', a=0), node('neg', 'float', a=0), G)
    assert shown_of(stray)[1] == 'drops 2 nodes that feed nothing the output reads'


def test_a_node_the_grammar_cant_write_is_named_by_its_designer_id() -> None:
    # node 3 of the normal form is node 4 of the read, Designer's 32: the merged get node is gone
    read = function(
        4,
        F,
        F_AGAIN,
        node('add', 'float', a=0, b=1),
        node('const_float1', 'float', 0.5),
        node('sequence', 'float', seqin=2, seqlast=3),
    )
    assert shown_of(read, ['30', '41', '31', '33', '32']) == (
        None,
        "set_function's expression can't write node 32 (sequence): %s" % NO_FORM,
    )


def test_get_nodes_with_different_getters_are_named_with_the_reason() -> None:
    other = node('get_float2', 'float2', 'f')
    read = function(3, F, other, node('swizzle1', 'float', 0, vector=1), node('add', 'float', a=0, b=2))
    assert shown_of(read) == (
        None,
        "set_function's expression can't write node 11 (get_float2): it reads `f` with get_float2, where another get "
        'node reads it with get_float1, and an expression reads a name with one node',
    )


def test_a_text_compiling_to_other_nodes_shows_the_nodes() -> None:
    # an add of two floats read as a float2: f + g compiles to a float
    assert shown_of(function(2, F, G, node('add', 'float2', a=0, b=1))) == (
        None,
        'the expression written for them compiles back to other nodes',
    )


def test_a_text_that_doesnt_compile_back_shows_the_nodes_with_the_error() -> None:
    # a parameter's function has no input image to sample, which function_text doesn't know
    text, why = shown_of(SAMPLED, kind='parameter')
    assert text is None
    assert why.startswith("the expression written for them doesn't compile back: ")
    assert ONLY_PROCESSORS in why and not why.endswith('.')


# describe_function's answer, its first lines and its nodes as the helper prints them
HEAD = "7.perpixel, a Pixel Processor's function, in graph G: 3 nodes, output node 12 add -> float\n"
LISTING = (
    "10 get_float1 @(0,0) = 'f' -> float\n"
    "11 get_float1 @(0,0) = 'f' -> float\n"
    '12 add @(0,0) -> float  in: a<-10.unique_filter_output, b<-11.unique_filter_output\n'
)


def described(
    monkeypatch: pytest.MonkeyPatch,
    read: Function | None,
    why: str | None = None,
    functions: dict[str, _Resource] | None = None,
    defining: str | None = None,
    printed: bool = True,
    kind: Kind | None = 'perpixel',
    list_nodes: bool = False,
    listing: str = LISTING,
    given: str | None = None,
) -> str:
    """describe_graph's result of node 7's function of `kind`, or of the function graph `defining`, given as `given` or
    by that name, with `list_nodes`, the helper answering HEAD, the FUNCTION_READ line of `read` (or none, unless
    printed) and `listing`."""
    answer: _FunctionRead = {
        'function': read,
        'ids': [str(10 + k) for k in range(len(read['nodes']) if read else 0)],
        'why': why,
        'inputs': READ_INPUTS,
        'functions': functions or {},
        'library': '/none',
        'kind': kind,
        'defining': defining,
    }
    line = 'FUNCTION_READ=%s\n' % json.dumps(answer) if printed else ''
    fake_bridge(monkeypatch, lambda code: HEAD + line + listing)
    result: str = server.describe_graph(
        'G', node_id=None if defining else '7', function=given or defining, list_nodes=list_nodes
    )
    return result


def test_describe_graph_shows_a_function_as_its_expression(monkeypatch: pytest.MonkeyPatch) -> None:
    assert described(monkeypatch, TWICE) == HEAD + (
        'Setting the expression below back with set_function makes one get node of each name (1 fewer).\n'
        "as set_function's expression:\n"
        'f + f'
    )


def test_describe_graph_shows_the_text_kept_in_a_function(monkeypatch: pytest.MonkeyPatch) -> None:
    read = compile_expression(AUTHORED, INPUTS)
    assert described(monkeypatch, read) == HEAD + "as set_function's expression:\n" + AUTHORED
    # and in a function graph of the package, compiled as one
    read = compile_expression(AUTHORED, INPUTS, {}, 'blend', True)
    assert described(monkeypatch, read, defining='blend', kind=None).endswith('expression:\n' + AUTHORED)


def test_describe_graph_says_that_a_kept_text_no_longer_gives_the_nodes(monkeypatch: pytest.MonkeyPatch) -> None:
    # beside the line on the text shown, or on the nodes listed when none is
    kept_in_it = 'The text it was built from is kept in it, but no longer compiles'
    outdated = kept_in_it + " to these nodes, so it isn't shown.\n"
    assert described(monkeypatch, kept(TWICE, AUTHORED)) == HEAD + outdated + (
        'Setting the expression below back with set_function makes one get node of each name (1 fewer).\n'
        "as set_function's expression:\n"
        'f + f'
    )
    changed = compile_expression(AUTHORED.replace('0.25', '0.5'), INPUTS)
    listed = described(monkeypatch, kept(changed, AUTHORED))
    assert listed.startswith(HEAD + outdated + 'Its nodes follow, as ') and listed.endswith(LISTING)


def test_describe_graph_shows_a_kept_text_the_compiler_refuses_to_be_corrected(monkeypatch: pytest.MonkeyPatch) -> None:
    # under the compiler's reason, and with no word that the text matches the nodes, which list_nodes gives (REVIEW.md
    # SRV-403, SRV-411)
    text = 'g = f * 2\ng'
    refused = HEAD + (
        'The text it was built from is kept in it, but no longer compiles: line 1, column 1: `g` is a graph input: bind '
        "another name. Correct the text shown before giving it back. Whether the nodes were changed by hand since can't "
        "be told until it compiles.\nas set_function's expression:\n"
    )
    assert described(monkeypatch, kept(TWICE, text)) == refused + text
    listed = described(monkeypatch, kept(TWICE, text), list_nodes=True)
    assert listed == refused + text + '\nIts nodes, as Designer holds them:\n' + LISTING


def test_describe_graph_shows_the_text_of_a_lost_call_and_what_it_calls_now(monkeypatch: pytest.MonkeyPatch) -> None:
    half: _Resource = {
        'inputs': {},
        'output': 'float',
        'calls': [],
        'samples': [],
        'variables': [],
        'loops': False,
        'rand': False,
    }
    text = 'part = half()\npart * f'
    assert described(monkeypatch, lost(text), functions={'half': half}) == HEAD + (
        'The text it was built from is kept in it, but no longer gives these nodes: a call in them finds no function '
        'graph, as after a save that lost it. Given back, the text calls what it names now, in the package or in '
        "Designer's library. A change made to the nodes by hand since, which can't be told, is then lost.\n"
        "as set_function's expression:\n" + text
    )


def test_describe_graph_shows_the_statements_on_lines_of_their_own(monkeypatch: pytest.MonkeyPatch) -> None:
    shared = node('add', 'float', a=0, b=0)
    read = function(2, F, shared, node('mul', 'float', a=1, b=1))
    assert described(monkeypatch, read).endswith("as set_function's expression:\nn1 = f + f\nn1 * n1")


def test_describe_graph_shows_a_function_graph_as_its_expression(monkeypatch: pytest.MonkeyPatch) -> None:
    # READ_INPUTS are its own inputs, and it calls paint, another function graph of the package
    read = function(2, V2, F, node('instance', 'float4', 'paint', uv=0, k=1))
    paint: _Resource = {
        'inputs': {'uv': READ_INPUTS['v2'], 'k': READ_INPUTS['f']},
        'output': 'float4',
        'calls': [],
        'samples': [],
        'variables': [],
        'loops': False,
        'rand': False,
    }
    shown_graph: _Resource = {**paint, 'inputs': READ_INPUTS, 'calls': ['paint']}
    t = described(monkeypatch, read, functions={'paint': paint, 'shown': shown_graph}, defining='shown', kind=None)
    assert t == HEAD + "as set_function's expression:\npaint(v2, f)"


def test_describe_graph_lists_the_nodes_under_the_reason(monkeypatch: pytest.MonkeyPatch) -> None:
    read = function(2, F, G, node('sequence', 'float', seqin=0, seqlast=1))
    assert (
        described(monkeypatch, read)
        == HEAD
        + ("Its nodes follow, as set_function's expression can't write node 12 (sequence): %s.\n" % NO_FORM)
        + LISTING
    )


def test_describe_graph_compiles_a_parameters_function_with_no_input_image(monkeypatch: pytest.MonkeyPatch) -> None:
    # a parameter's function has none to sample, as set_function compiles it: the kind tells
    read = SAMPLED
    assert ONLY_PROCESSORS in described(monkeypatch, read, kind='parameter')
    assert described(monkeypatch, read).endswith("as set_function's expression:\nsample(0, v2)")


def test_describe_graph_lists_the_nodes_of_a_function_it_cant_set_back(monkeypatch: pytest.MonkeyPatch) -> None:
    t = described(monkeypatch, None, why='parameters of type SDTypeCurve cannot take a function from this tool')
    assert (
        t
        == HEAD
        + ('Its nodes follow, as parameters of type SDTypeCurve cannot take a function from this tool.\n')
        + LISTING
    )


# the line between a function's text and its nodes, with list_nodes; and the helper's line for the nodes past `limit`
LISTED = 'Its nodes, as Designer holds them:\n'
MORE = '... 2 more nodes (raise limit or filter node_ids)\n'


def test_list_nodes_lists_the_nodes_after_the_text(monkeypatch: pytest.MonkeyPatch) -> None:
    # the nodes as the helper prints them, the line for those past limit included
    assert (
        described(monkeypatch, TWICE, list_nodes=True, listing=LISTING + MORE)
        == HEAD
        + (
            'Setting the expression below back with set_function makes one get node of each name (1 fewer).\n'
            "as set_function's expression:\n"
            'f + f\n'
        )
        + LISTED
        + LISTING
        + MORE
    )


def test_list_nodes_changes_nothing_where_no_text_is_shown(monkeypatch: pytest.MonkeyPatch) -> None:
    # the nodes are listed already, under the line saying why
    read = function(2, F, G, node('sequence', 'float', seqin=0, seqlast=1))
    assert described(monkeypatch, read, list_nodes=True) == described(monkeypatch, read)


def test_describe_graph_passes_an_answer_with_no_read_through(monkeypatch: pytest.MonkeyPatch) -> None:
    # node_ids: the helper prints no FUNCTION_READ line, and the nodes asked for are listed as before
    assert described(monkeypatch, TWICE, printed=False) == HEAD + LISTING


POS = function(0, node('get_float2', 'float2', '$pos'))  # $pos read alone


def test_describe_graph_shows_pos_in_a_pixel_processors_function(monkeypatch: pytest.MonkeyPatch) -> None:
    assert described(monkeypatch, POS).endswith("as set_function's expression:\n$pos")


def test_describe_graph_shows_an_fx_maps_variables_in_an_fx_maps_function(monkeypatch: pytest.MonkeyPatch) -> None:
    # the kind the read gives reaches the writer and the compiler, as for $pos (REVIEW.md TST-1143). describe_graph's
    # node is never one inside an FX-Map: fx_map_list.written writes an FX-Map's functions (test_fx_map_list.py;
    # TST-1188)
    read = function(
        2, node('get_float1', 'float', '$number'), node('get_float1', 'float', '$depth'), node('add', 'float', a=0, b=1)
    )
    assert described(monkeypatch, read, kind='fxmap').endswith("as set_function's expression:\n$number + $depth")


@pytest.mark.parametrize(
    ('kind', 'reads'),
    [
        ('function', "a Value Processor's function, where it reads (0, 0)"),
        ('parameter', "a parameter's function, where it reads another value"),
    ],
)
def test_describe_graph_lists_pos_where_it_isnt_the_pixels(
    monkeypatch: pytest.MonkeyPatch, kind: Kind, reads: str
) -> None:
    # the kind the read gives reaches the writer and the compiler (REVIEW.md TST-1143)
    assert (
        described(monkeypatch, POS, kind=kind)
        == HEAD
        + (
            "Its nodes follow, as set_function's expression can't write node 10 (get_float2): `$pos` isn't the pixel's "
            "position in %s: use it in a Pixel Processor's function.\n" % reads
        )
        + LISTING
    )


@pytest.mark.parametrize(
    ('kind', 'defining'),
    [('function', None), ('fxmap', None), (None, 'sampled')],
    ids=['a Value Processor', 'an FX-Map', 'a function graph'],
)
def test_describe_graph_shows_a_sample_where_input_images_are(
    monkeypatch: pytest.MonkeyPatch, kind: Kind | None, defining: str | None
) -> None:
    # a Value Processor's function samples its own input images, and a function graph its callers' (REVIEW.md
    # TST-1143). The fxmap row is a kind describe_graph's node never has: test_fx_map_list.py tests written's (TST-1188)
    t = described(monkeypatch, SAMPLED, defining=defining, kind=kind)
    assert t.endswith("as set_function's expression:\nsample(0, v2)")


@pytest.mark.parametrize('given', ['loop', 'lib/loop'])
def test_describe_graph_lists_a_function_graph_calling_itself(monkeypatch: pytest.MonkeyPatch, given: str) -> None:
    # its name, as the read gives it, reaches the compiler, which refuses the call (REVIEW.md TST-1143)
    loop: _Resource = {
        'inputs': {'f': READ_INPUTS['f']},
        'output': 'float',
        'calls': ['loop'],
        'samples': [],
        'variables': [],
        'loops': False,
        'rand': False,
    }
    read = function(1, F, node('instance', 'float', 'loop', f=0))
    assert (
        described(monkeypatch, read, functions={'loop': loop}, defining='loop', kind=None, given=given)
        == HEAD
        + (
            "Its nodes follow, as the expression written for them doesn't compile back: column 1: `loop(f)` calls loop "
            "itself: a function can't call itself.\n"
        )
        + LISTING
    )


def test_describe_graph_lists_a_call_reading_pos_where_it_isnt_the_pixels(monkeypatch: pytest.MonkeyPatch) -> None:
    # only the compiler refuses a variable read through a call: the kind reaches it too (REVIEW.md TST-1151)
    at_pos: _Resource = {
        'inputs': {},
        'output': 'float2',
        'calls': [],
        'samples': [],
        'variables': ['$pos'],
        'loops': False,
        'rand': False,
    }
    read = function(0, node('instance', 'float2', 'at_pos'))
    assert (
        described(monkeypatch, read, functions={'at_pos': at_pos}, kind='function')
        == HEAD
        + (
            "Its nodes follow, as the expression written for them doesn't compile back: column 1: `at_pos()` calls at_pos, "
            "which reads `$pos`, and `$pos` isn't the pixel's position in a Value Processor's function, where it reads "
            "(0, 0): use it in a Pixel Processor's function.\n"
        )
        + LISTING
    )
