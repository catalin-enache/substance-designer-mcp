"""Function graphs: set_function, on a node's function or on a function graph stored in the package. A read in Designer
gives the target, the graph's inputs and the package's function graphs; the server compiles the expression
(function_compiler.py) and checks its type against the target; then one undo step builds it
(designer_helpers/functions.py). With `changes`, the read gives the function the target has too, and the expression is
its text with the changes made (function_changes.py)."""

import json
import re
from typing import Annotated, TypedDict

from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from function_changes import Change, ChangeError, changed
from function_compiler import (
    DEFINITIONS,
    NUMBERS,
    ONLY_PROCESSORS,
    READABLE,
    Compiled,
    ExpressionError,
    Function,
    Kind,
    Resource,
    compile_expression,
    converted,
    image_input,
    joined_with,
    name_refusal,
    truncated,
    variable_refusal,
    with_article,
)
from function_shown import Held, Shown, shown
from library_functions import library_functions, overwritten_by_callers, shared_variables

from .core import Graph, _bridge, _checked, _edit, _helpers_call, _sentence, _tool

# What goes in set_function's expression: the grammar function_compiler.py compiles, in short. A session loads the tool
# whole, so the whole grammar is in GUIDE.md, Expressions
EXPRESSION = """\
The function, in Python's expression syntax: statements `name = value`, each on a line of its own or after `;`, then \
the result. Example: `xy = $pos * 2 - 1; sqrt(max(0, 1 - dot(xy, xy)))`. A # not followed by a letter starts a \
comment.
Names: the graph's inputs by id; the node's input values as #name; in a function graph's own expression, only that \
function graph's inputs, by id. $pos is the pixel's centre, 0 to 1, y from the top row, in a Pixel Processor's \
function and the function graphs it calls. $size is the size in pixels, $sizelog2 its log2.
Loops: `for i in range(N):`, then indented statements, N a whole number known in advance. A pass can give a name bound \
before the loop a new value of its type. Start a float sum at 0.0.
Lists: `points = [float2(0.1, 0.2), float2(0.7, 0.4)]`, items of one type (numbers all whole are ints), read as \
points[i], counted as len(points). An index out of range, below 0 too, gives the item at the nearest end, but for an \
int graph input below 0 in a Pixel Processor.
Types: float() to float4() and int() to int4() cast or put together, such as float4(xy, 0, 1). Swizzles: .x, .xy, \
.rgba.
Operators: + - * / %, == != < <= > >=, and, or, not, `a if condition else b`. In * + - /, a float works with a float \
vector. Other mixes of types are refused. / of two ints truncates. Designer computes negative ints wrongly, an int \
input's too: use floats for signed values.
Functions: abs, ceil, floor, sqrt, exp, log, log2, sin, cos, tan (radians), min, max, pow, pow2(x) (2 to the power x), \
lerp(a, b, x), dot, rand(max) (from 0 to max, another at each pixel of a Pixel Processor), cartesian(rho, theta), \
atan2(y, x), clamp(x, low, high), length, normalize; the package's function graphs, by name; and those of Designer's \
library, such as oneminus(x), which search_nodes finds.
Sampling: sample(index, pos) reads input image index, 0 the first, at pos, 0 to 1 from the top-left, as a float4; \
sample_lum(index, pos) reads its grey. filter='bilinear' smooths, wrap='clamp' stops the image repeating."""


# What goes in set_function's changes, and in those of a function in set_fx_map's list. The rest: GUIDE.md, Expressions
CHANGES = """\
Pieces of the function's text to replace, instead of expression: [{"old": "k = 0.4", "new": "k = 0.5"}], made in \
order. Each old must be in the text exactly once. describe_graph shows the text."""


class _Typed(TypedDict):
    """A parameter or a graph input as the read gives it: Designer's type id, and the get_* reading it in a function
    (designer_helpers' _GETTERS), None where none does."""

    type: str
    getter: str | None


class _End(TypedDict):
    """The other end of a value connection: its node and connector, as `node.connector`, and that connector's type."""

    end: str
    type: str


class _Resource(TypedDict):
    """A function graph of the package, as the read gives it: its inputs by id, in a call's order; its output's type,
    None without an output node of one type; the package's function graphs it calls, and those of Designer's library, by
    definition; the indices of its caller's input
    images it samples; Designer's variables it reads; whether it holds a loop, and whether it may
    draw a `rand`."""

    inputs: dict[str, _Typed]
    output: str | None
    calls: list[str]
    samples: list[int]
    variables: list[str]
    loops: bool
    rand: bool


class _Callable(TypedDict):
    """What a read says of the function graphs that a function can call: the package's, by name (the helpers'
    _package_functions), and the folder that holds Designer's library packages."""

    functions: dict[str, _Resource]
    library: str


class _Target(_Callable):
    """What the read gives (function_target, designer_helpers/functions.py, which prints the same keys)."""

    graph: str  # the graph's address
    package: str  # its package's file, or for one never saved its UID
    node: str
    definition: str  # the node's, such as sbs::compositing::blend
    parameter: str
    named: str  # the parameter as a line names it: '7.opacitymult (label "Opacity")'
    # a Pixel or Value Processor's own function, or a parameter's: set_function's node is never one inside an FX-Map,
    # whose kind, fxmap, is set_fx_map's (REVIEW.md TST-1188)
    kind: Kind
    value: _Typed  # the parameter's
    colorswitch: bool | None  # a Pixel Processor's
    inputs: dict[str, _Typed]  # the graph's, by id, and the node's input values, by #name
    fed: dict[str, _End | None]  # what is connected into each input value, None for nothing
    drives: list[_End]  # the input values a Value Processor's output feeds, for its own function
    # a processor's input images, input, input:1... up to the last one connected: whether each is; None for a parameter
    images: list[bool] | None
    held: Held | None  # the function it has: None for none, and when the read isn't for `changes`


class _Reach(TypedDict):
    """A node's function calling a function graph, directly or through others: the node as graph/node, or
    graph/node/inner inside an FX-Map, the parameter, the function's kind, the node's definition, and its input images as
    the read gives a processor's (_Target's images), None for any other's; and the ids of its graph's inputs."""

    where: str
    parameter: str
    caller: str  # the parameter as a line names it, after `where` and with its label
    kind: Kind
    definition: str
    images: list[bool] | None
    inputs: list[str]


class _ResourceTarget(_Callable):
    """What the read gives of a function graph of the package (function_resource_target, designer_helpers/
    functions.py, which prints the same keys). `functions` holds this one too once it exists."""

    graph: str  # the address of the graph whose package holds it
    package: str
    function: str  # its name in `functions`: its identifier, or its address while another shares that
    callers: list[str]  # what calls it: function graphs by name, a node's function as graph/ then _parameter_at's text
    fx_map_callers: list[str]  # an FX-Map's inner node's functions calling it, as graph/node/ then the same
    graph_callers: list[str]  # functions on graphs' own parameters calling it, in the file, as graph.$parameter
    reaching: list[_Reach]  # each node's function calling it, directly or through others: what it samples reaches it
    held: Held | None  # as _Target's


NOTHING = ' Nothing was built.'
# how set_function and describe_graph refuse a function named both ways, and a parameter given for a function graph
NODE_OR_FUNCTION = "Give node_id, for a node's function, or function, for a function graph of the package"
NO_PARAMETER = "parameter is a node's: a function graph has none."
EXPRESSION_OR_CHANGES = 'Give expression, for the whole function, or changes, for pieces of the text it has'

# what a call of a function graph does once its inputs or its output's type changed
CALL_READS = 'a call reads 0, or no text, for an input it lost, and gives the new output'
# what CALL_READS adds of an output of another type. A blend's opacitymult that gets a string draws as 1, and sbscooker
# refuses the file, "Root node type mismatch" (the self-test's functions/texts.py; REVIEW.md SRV-537)
RETYPED = ', of another type: its caller may then compute a wrong value, and the saved file may not render'
# the results a Pixel Processor computes a value of: any other type computes black (GUIDE.md, Processors: perpixel)
PIXEL = ('float', 'float4')
# the results a Value Processor's function takes
VALUE = ('bool', *NUMBERS)
# how a Pixel Processor shows its result, by colorswitch and the result's type (GUIDE.md, Processors: perpixel;
# a colour image into a blend's opacity: What goes wrong without an error)
SHOWN = {
    (True, 'float'): 'colorswitch is on: the output is a colour image, the float in R, G and B. '
    "A blend's opacity reads a colour image as 0, so a mask needs colorswitch off.",
    (True, 'float4'): 'colorswitch is on: the float4 is the colour.',
    (False, 'float'): 'colorswitch is off: the float is the grayscale value.',
    (False, 'float4'): 'colorswitch is off: the float4 is averaged to grey (the mean of R, G and B, alpha left out).',
}
# the parameters where a loop's value, the function's own or a called function graph's, is lost, and an input value's
# (#name) too: those of every node, then the others by the node's definition. No type tells them from the rest
# (REVIEW.md SRV-416, SRV-420, SRV-421). On the atomic nodes' an input value's never came, and a loop's came in some
# runs only, in Designer and rendered (check_where_a_loop_gives_no_value,
# tests/test_all_tools/functions/loop_parameters.py; a text's `text`, a string: check_a_text_loses_a_loops_value there).
# The fx_maps checks measure those of the nodes inside an FX-Map
# (check_what_each_parameters_function_returns; REVIEW.md SRV-410)
EVERY_NODE = ''
LOST_ON: dict[str, tuple[str, ...]] = {
    EVERY_NODE: ('$format', '$pixelratio', '$tiling'),
    'sbs::compositing::bitmap': ('paddingcolor', 'resizealignment', 'resizemode'),
    'sbs::compositing::blend': ('alphablending', 'blendingmode', 'colorblending', 'maskrectangle'),
    'sbs::compositing::curve': ('addressingrepeat',),
    'sbs::compositing::distance': ('combinedistance',),
    'sbs::compositing::dyngradient': ('addressingrepeat', 'uvselector'),
    'sbs::compositing::gradient': ('addressingrepeat', 'interpmode', 'smoothness'),
    'sbs::compositing::grayscaleconversion': ('alphamult',),
    'sbs::compositing::levels': ('clampinterm',),
    'sbs::compositing::shuffle': ('channelalpha', 'channelblue', 'channelgreen', 'channelred'),
    'sbs::compositing::text': ('text',),
    'sbs::compositing::transformation': ('mipmapmode',),
    'sbs::fxmap::paramset': ('blendingmode', 'imagefiltering', 'imagepremul', 'patterntype', 'randominherited'),
    'sbs::fxmap::markov2': ('randominherited',),
    'sbs::fxmap::addnode': ('randominherited',),
}
# those where an input value alone is lost
INPUT_VALUE_LOST_ON: dict[str, tuple[str, ...]] = {
    EVERY_NODE: ('$randomseed',),
    'sbs::compositing::bitmap': ('resizemethod',),
    'sbs::compositing::transformation': ('filtering',),
}
LOST = '%s: its function %s, and %s is lost there: give it a value, or a function without %s.'
# the operations measured to be computed in a seed's function with the numbers' bits, by their nodes' definition and
# type, a vector's size left out. Of numbers written out, such as int(3) * int(4), they are right
# (check_what_a_seeds_function_gives, tests/test_all_tools/fx_maps/draws.py; GUIDE.md, FX-Map node lists). Ints are
# compared by their bits too, min and max included: right from 0 to 2139095040, and wrong above and below (a probe)
IN_BITS = {
    ('toint', 'int'): 'int() of a float',
    ('tofloat', 'float'): 'float() of an int',
    ('add', 'float'): '+ of two floats',
    ('mul', 'int'): '* of an int',
    ('div', 'int'): '/ of an int',
    ('mod', 'int'): '% of an int',
}
SEED = (
    "in a seed, Designer computes %s with the numbers' bits, not the numbers. Leave that out, in a condition too, and "
    'choose between ints, such as int(1) if c < 2 else int(2), c being $number or a graph input'
)


def _function_type(typed: _Typed) -> str:
    """The type a function gives or reads for a parameter or graph input: its getter's output, or else Designer's type
    id, which the compiler refuses to read."""
    getter = typed['getter']
    return DEFINITIONS[getter].output[0] if getter else typed['type']


def _read(call: str, key: str) -> str:
    """The JSON a read helper prints after `key=`."""
    text = _checked(_bridge(_helpers_call(call), timeout=60))
    found = re.search(r'^%s=(\{.*\})$' % key, text, re.M)
    if not found:
        raise ToolError(text.strip().splitlines()[-1] if text.strip() else 'no answer from Designer')
    return found.group(1)


def _read_target(graph: str | None, node_id: str | None, parameter: str | None, held: bool) -> _Target:
    call = 'function_target(%r, %r, %r, %r)' % (graph, node_id, parameter, held)
    target: _Target = json.loads(_read(call, 'FUNCTION_TARGET'))
    return target


def _types(inputs: dict[str, _Typed]) -> dict[str, str]:
    """Inputs as the compiler reads them: each by its function type (_function_type)."""
    return {name: _function_type(typed) for name, typed in inputs.items()}


def _callable(read: _Callable) -> dict[str, Resource]:
    """The function graphs as the compiler calls them: Designer's library's, by definition, then the package's. One of
    the package's that calls a library file's this server doesn't read may draw a `rand`, as nothing says it doesn't."""
    library = library_functions(read['library'])
    known = {*library, *read['functions']}
    package = {
        name: Resource(
            _types(r['inputs']),
            r['output'],
            tuple(r['calls']),
            tuple(r['samples']),
            tuple(r['variables']),
            r['loops'],
            r['rand'] or not known.issuperset(r['calls']),
        )
        for name, r in read['functions'].items()
    }
    return {**library, **package}


def _given(
    expression: str | None, changes: list[Change] | None, where: str, found: Shown | None
) -> tuple[str, list[str]]:
    """The expression to compile for the function on `where`, and the result's lines on what changed in its text:
    `expression` and no line, or the text of the function it has, `found`, with `changes` made. Raises ToolError when
    they can't be made."""
    if expression is not None:
        return expression, []
    try:
        return changed(where, found, changes or [])
    except ChangeError as e:
        raise ToolError(_sentence(str(e)) + NOTHING) from e


def _refusal(target: _Target, function: Compiled) -> str | None:
    """Why the target can't take what `function` gives, or None when it can (a parameter's: _parameter_refusal)."""
    where, result = target['named'], function['type']
    if target['kind'] == 'perpixel':
        if result in PIXEL:
            return None
        fix = ': write float4(c, 1) for a colour c' if result == 'float3' else ''
        black = 'which a Pixel Processor computes as black. It takes a float or a float4'
        return '%s: the expression gives %s, %s%s.' % (where, with_article(result), black, fix)
    if target['kind'] == 'function':
        if result in VALUE:
            return None
        return (
            "%s: the expression gives %s, and a Value Processor's function takes a bool, an int to int4 or a float to "
            'float4.' % (where, with_article(result))
        )
    return _parameter_refusal(where, target['definition'], target['parameter'], target['value'], function)


def _parameter_refusal(where: str, definition: str, parameter: str, value: _Typed, function: Compiled) -> str | None:
    """Why the parameter `where`, `parameter` of a node of `definition`, of the type `value`, can't take what `function`
    gives, or None when it can."""
    need, result = _function_type(value), function['type']
    if result == need:
        return _lost(where, definition, parameter, function)
    designer = ' (its type, %s, as a function gives it)' % value['type'] if value['type'] != need else ''
    # a colour's alpha only the writer knows, as for a Pixel Processor (REVIEW.md SRV-193)
    fix = 'float4(c, 1)' if (result, need) == ('float3', 'float4') else converted('c', result, need)
    hint = ': write %s for its result c%s' % (fix, truncated(result, need, function['nodes'])) if fix else ''
    if result.startswith('float') and _seeds(definition, parameter):
        hint = ': ' + SEED % IN_BITS['toint', 'int']
    return '%s takes %s%s, and the expression gives %s%s.' % (
        where,
        with_article(need),
        designer,
        with_article(result),
        hint,
    )


def _seeds(definition: str, parameter: str) -> bool:
    """Whether `parameter`, of a node of `definition`, is the node's seed. A library node's input of that name isn't."""
    return parameter == ('randomseed' if definition.startswith('sbs::fxmap::') else '$randomseed')


def _in_bits(where: str, definition: str, parameter: str, function: Compiled) -> list[str]:
    """A line warning of what `function`, on `where`, `parameter` of a node of `definition`, computes with the numbers'
    bits (IN_BITS), or none: the user, 2026-12-29, warn, not refuse. What a function graph it calls computes isn't
    looked at."""
    if not _seeds(definition, parameter):
        return []
    nodes = function['nodes']
    found = dict.fromkeys(  # each once
        IN_BITS[operation]
        for n in nodes
        if (operation := (n['definition'].rstrip('1234'), n['type'].rstrip('1234'))) in IN_BITS
        and not all(nodes[i]['definition'].startswith('const_') for i in n['inputs'].values())
    )
    if not found:
        return []
    computed = SEED % joined_with(list(found), 'and')
    return ["Warning: %s: %s. What works: get_guide('FX-Map node lists')." % (where, computed)]


def _lost(where: str, definition: str, parameter: str, function: Compiled) -> str | None:
    """Why what `function` gives is lost on `where`, `parameter` of a node of `definition`, or None where it arrives. It
    holds a loop, or calls a function graph that does, directly or through others; or it reads an input value, which no
    function graph does (the compiler refuses one there)."""

    def on(table: dict[str, tuple[str, ...]]) -> bool:
        return parameter in (*table[EVERY_NODE], *table.get(definition, ()))

    if function['loops'] and on(LOST_ON):
        return LOST % (where, 'holds a loop, or calls a function graph holding one', "a loop's value", 'a loop')
    read = _values_read(function)
    if read and (on(LOST_ON) or on(INPUT_VALUE_LOST_ON)):
        return LOST % (where, 'reads ' + joined_with(read, 'and'), 'an input value', 'an input value')
    return None


def _values_read(function: Function) -> list[str]:
    """The node's input values `function` reads: the #names its get_* nodes read."""
    gets = [n['constant'] for n in function['nodes'] if n['definition'].startswith('get_')]
    return sorted({c for c in gets if isinstance(c, str) and c.startswith('#')})


# what a refusal or a result line says to do about an input value with nothing connected
CONNECT = "connect a value into it first (apply_edits' connect to input %r)"


class _Fed(TypedDict):
    """What a read says of a node's input values (_Target, and set_fx_map's read of an FX-Map node): the node, its
    inputs and input values, and what is connected into each input value."""

    node: str
    inputs: dict[str, _Typed]
    fed: dict[str, _End | None]


def _fed_refusal(target: _Fed, function: Function, processor: bool) -> str | None:
    """Why Designer would read an input value of the node wrongly, raising nothing (GUIDE.md, Input values): one that
    `function` reads is fed another type, or has nothing connected, unless `function` is a `processor`'s own. None when
    none would be."""
    node = target['node']
    for name in _values_read(function):
        source, own = target['fed'][name], target['inputs'][name]['type']
        if source is None and not processor:
            return '%s.%s has nothing connected: %s.' % (node, name, CONNECT % name)
        if source is not None and source['type'] != own:
            return (
                '%s.%s is an input value of type %s, and %s, connected into it, gives %s, which Designer reads wrongly: '
                'connect that output into another #name.' % (node, name, own, source['end'], source['type'])
            )
    return None


def _value_refusal(target: _Target, function: Function) -> str | None:
    """Why Designer would read an input value wrongly, raising nothing (GUIDE.md, Input values): one the function reads
    (_fed_refusal), or one the Value Processor drives, its result having another type. None when none would be."""
    refusal = _fed_refusal(target, function, processor=target['kind'] in ('perpixel', 'function'))
    if refusal:
        return refusal
    for driven in target['drives']:
        if driven['type'] != function['type']:
            other, value = driven['end'].split('.', 1)
            return (
                "%s's output drives %s, an input value of type %s, and the expression gives %s, which Designer would "
                'read wrongly there: give %s, or disconnect %s first (an apply_edits disconnect op on node %r, input %r).'
                % (
                    target['node'],
                    driven['end'],
                    driven['type'],
                    with_article(function['type']),
                    with_article(driven['type']),
                    driven['end'],
                    other,
                    value,
                )
            )
    return None


def _unconnected(target: _Target, function: Function) -> list[str]:
    """A line for each input value a Pixel or Value Processor's function reads with nothing connected: a float one
    reads 0 there, the only type measured (GUIDE.md, Input values). A parameter's is refused (_fed_refusal)."""
    return [
        '%s.%s has nothing connected: %s.'
        % (target['node'], name, 'it reads 0' if target['inputs'][name]['type'] == 'float' else CONNECT % name)
        for name in _values_read(function)
        if target['fed'][name] is None
    ]


def _unsampled(node: str, images: list[bool], samples: list[int]) -> list[str]:
    """A line for each input image of `node` sampled (`samples`) with nothing connected (`images`, as the read gives
    them): it reads (0, 0, 0, 0) until an image is connected into it, and into the inputs before it, as Designer lists
    each once the one before it is connected (GUIDE.md, Sampling an image, and A processor's input images)."""
    lines = []
    for index in samples:
        if index < len(images) and images[index]:
            continue
        order = ''
        if index > len(images):  # the inputs from the first not listed to the one before it
            first, last = image_input(len(images)), image_input(index - 1)
            order = ', and into %s before it, in order' % (first if first == last else '%s to %s' % (first, last))
        lines.append(
            '%s.%s has nothing connected: sampling it reads (0, 0, 0, 0) until an image is connected into it%s '
            "(apply_edits' connect)." % (node, image_input(index), order)
        )
    return lines


def _unsampled_by_callers(function: str, reaching: list[_Reach], samples: list[int]) -> list[str]:
    """The lines _unsampled gives for each node calling the function graph `function`, which samples `samples`, and one
    for each parameter's function calling it, which has no input images (REVIEW.md SRV-199). An FX-Map's inner node
    samples the FX-Map's, and gets none."""
    if not samples:
        return []
    lines = []
    for r in reaching:
        if r['kind'] == 'fxmap':
            continue
        caller = r['caller']
        if r['images'] is None:
            lines.append(
                '%s calls %s, which samples an input image, and %s: give %s another function with set_function.'
                % (caller, function, ONLY_PROCESSORS, caller)
            )
            continue
        called = '%s is called from %s, and ' % (function, caller)
        lines += [called + line for line in _unsampled(r['where'], r['images'], samples)]
    return lines


def _misread_by_callers(function: str, reaching: list[_Reach], variables: list[str]) -> list[str]:
    """A line for each node's function calling the function graph `function`, directly or through others, whose kind
    refuses a variable `function` reads (`variables`; variable_refusal): `$pos` in a Value Processor's function or a
    parameter's, as a function graph's own expression refuses the others. An FX-Map's inner node gets no line: its kind,
    fxmap, refuses no variable that a function graph's own expression reads."""
    lines = []
    for r in reaching:
        refused = next(((v, why) for v in variables if (why := variable_refusal(v, r['kind']))), None)
        if refused:
            (variable, why), caller = refused, r['caller']
            lines.append(
                '%s calls %s, which reads `%s`, and %s. Give %s another function with set_function.'
                % (caller, function, variable, why, caller)
            )
    return lines


def _lost_by_callers(function: str, reaching: list[_Reach], compiled: Compiled) -> list[str]:
    """A line for each function calling the function graph `function`, directly or through others, on a parameter where
    the loop `compiled` holds gives no value."""
    lines = []
    for r in reaching:
        called = '%s calls %s' % (r['caller'], function)
        lines.append(_lost(called, r['definition'], r['parameter'], compiled))
    return [line for line in lines if line]


def _unused(where: str, function: Compiled) -> list[str]:
    """A line naming what the result of `where`'s function doesn't use, or none: the user, 2026-12-22, warn, not refuse,
    as an agent building a function bit by bit binds names before it uses them (ROADMAP item 155)."""
    if not function['unused']:
        return []
    names = joined_with(function['unused'], 'or')
    return ["Warning: %s's result doesn't use %s, left out of the nodes but kept in the text." % (where, names)]


def _resource_refusal(function: str, inputs: dict[str, str]) -> str | None:
    """Why no expression could call the function graph `function` with `inputs`, or None. An address names one that is
    there, so its identifier isn't looked at."""
    refusal = None if '/' in function else name_refusal(function, True)
    if refusal:
        return refusal
    for input_id, type_ in inputs.items():
        why = name_refusal(input_id, False)
        if why is None and type_ not in READABLE:
            why = "%s is no type a function graph's input takes: give %s" % (type_, joined_with(READABLE, 'or'))
        if why:
            return 'input `%s`: %s' % (input_id, why)
    return None


def _set_resource(
    expression: str | None,
    changes: list[Change] | None,
    function: str,
    inputs: dict[str, str] | None,
    graph: str | None,
) -> str:
    """set_function's `function`: the function graph `function` of the graph's package, an identifier or an address, made
    or replaced. From the read on it goes by the name the read gives it: the compiler tells by that name a function graph
    that would call itself, which crashes Designer."""
    inputs = inputs or {}  # as a client may send {} for a field left out
    refusal = _resource_refusal(function, inputs)
    if refusal:
        raise ToolError(_sentence(refusal) + NOTHING)
    call = 'function_resource_target(%r, %r, %r)' % (graph, function, changes is not None)
    target: _ResourceTarget = json.loads(_read(call, 'FUNCTION_RESOURCE'))
    function = target['function']
    resources = _callable(target)
    before = resources.get(function)
    kept = before.inputs if before else {}
    given = inputs or kept  # none given: the ones it has
    held = target['held']  # its text reads the inputs it has
    found = None if held is None else shown(held, kept, resources, None, function)
    expression, lines = _given(expression, changes, function, found)
    try:
        compiled = compile_expression(expression, given, resources, function, images=True)
    except ExpressionError as e:
        raise ToolError(_sentence(str(e)) + NOTHING) from e
    # left out, None: the build leaves them as Designer has them, a colour read as a float4 too (REVIEW.md HLP-233)
    call = 'set_function_resource(%r, %r, %r, %r)' % (graph, target, list(inputs.items()) if inputs else None, compiled)
    lines = [_edit(call, 'Claude: set function graph ' + function).rstrip(), *lines]
    retyped = before is not None and compiled['type'] != before.output
    differs = retyped or (before is not None and list(given.items()) != list(kept.items()))
    reads = CALL_READS + (RETYPED if retyped else '')
    callers, fx_map_callers, graph_callers = target['callers'], target['fx_map_callers'], target['graph_callers']
    if differs and callers:
        lines.append(
            "%s's inputs or output changed, and %s call%s it: give each its function again with set_function, as %s."
            % (function, joined_with(callers, 'and'), 's' if len(callers) == 1 else '', reads)
        )
    # an FX-Map's inner node, which set_fx_map reaches, building only a changed expression (REVIEW.md HLP-239, SRV-315)
    if differs and fx_map_callers:
        lines.append(
            "%s's inputs or output changed, and %s, in an FX-Map, call%s it: %s. Read each FX-Map with describe_graph, "
            "its node_id the id after the graph's, and give set_fx_map each call as a changed expression, as one given "
            "back unchanged isn't built again."
            % (function, joined_with(fx_map_callers, 'and'), 's' if len(fx_map_callers) == 1 else '', reads)
        )
    if differs and graph_callers:  # REVIEW.md SRV-441
        lines.append(
            "%s's inputs or output changed, and %s call%s it, in the package's file as last saved: %s. No tool can give a "
            "graph's own parameter its function again, so ask the user to look at it in Designer."
            % (function, joined_with(graph_callers, 'and'), 's' if len(graph_callers) == 1 else '', reads)
        )
    lines += _unsampled_by_callers(function, target['reaching'], compiled['samples'])
    lines += _misread_by_callers(function, target['reaching'], compiled['variables'])
    lines += _lost_by_callers(function, target['reaching'], compiled)
    lines += overwritten_by_callers(
        function, compiled, resources, {r['caller']: r['inputs'] for r in target['reaching']}
    )
    lines += shared_variables(compiled, given, resources, function)
    return '\n'.join(lines + _unused(function, compiled))


# not idempotent: a change whose new holds its old is made again by the same call
@_tool(read_only=False, destructive=True, idempotent=False, open_world=False)
def set_function(
    expression: Annotated[str | None, Field(description=EXPRESSION)] = None,
    node_id: Annotated[
        str | None, Field(description='The node whose function is replaced. Give node_id or function.')
    ] = None,
    parameter: Annotated[
        str | None,
        Field(
            description="The parameter whose function is replaced (default: the Pixel or Value Processor's own "
            'function).'
        ),
    ] = None,
    function: Annotated[
        str | None,
        Field(
            description='The name of a function graph of the package, made or replaced; the functions that call it '
            'still find it.'
        ),
    ] = None,
    inputs: Annotated[
        dict[str, str] | None,
        Field(
            description="The function graph's inputs in a call's order, {id: type}, such as {'uv': 'float2', 'k': "
            "'float'}: bool, int to int4, float to float4 or string. Left out or {}, it keeps those it has."
        ),
    ] = None,
    changes: Annotated[list[Change] | None, Field(description=CHANGES)] = None,
    graph: Graph = None,
) -> str:
    """Replace a node's function with an expression, in one undo step: a Pixel Processor's perpixel, a Value Processor's
    function, or any parameter's. With `function` instead of `node_id`, it makes or replaces a function graph of the
    package, which the package's expressions call by name. With `changes` instead of `expression`, it replaces pieces of
    the text the function has. Nothing is built when a name, a type, a change, the node or the parameter is wrong, and
    the message says what. The result must be a float or a float4 for a Pixel Processor, any number or bool for a Value
    Processor, and the parameter's own type for a parameter. On $outputsize it is log2 of the size. Read the lines of
    the result: they say what reads wrongly, what isn't used and what to give again. The whole grammar and the rare
    cases: get_guide('Expressions')."""
    if bool(node_id) == bool(function):
        raise ToolError('%s%s.%s' % (NODE_OR_FUNCTION, ', not both' if node_id else '', NOTHING))
    if (expression is None) == (changes is None):
        raise ToolError('%s%s.%s' % (EXPRESSION_OR_CHANGES, ', not both' if changes is not None else '', NOTHING))
    if function:
        if parameter:
            raise ToolError(NO_PARAMETER + NOTHING)
        return _set_resource(expression, changes, function, inputs, graph)
    if inputs:
        raise ToolError("inputs are a function graph's: a node's function reads its graph's inputs." + NOTHING)
    target = _read_target(graph, node_id, parameter, changes is not None)
    where, kind, images = target['named'], target['kind'], target['images']
    types, functions, held = _types(target['inputs']), _callable(target), target['held']
    found = None if held is None else shown(held, types, functions, kind)
    expression, lines = _given(expression, changes, where, found)
    try:
        compiled = compile_expression(expression, types, functions, images=images is not None, kind=kind)
    except ExpressionError as e:
        raise ToolError(_sentence(str(e)) + NOTHING) from e
    refusal = _refusal(target, compiled) or _value_refusal(target, compiled)
    if refusal:
        raise ToolError(refusal + NOTHING)
    call = 'set_function(%r, %r, %r)' % (graph, target, compiled)
    label = 'Claude: set function of %s.%s' % (target['node'], target['parameter'])
    lines = [_edit(call, label).rstrip(), *lines]
    if kind == 'perpixel':
        lines.append(SHOWN[(bool(target['colorswitch']), compiled['type'])])
    elif kind == 'function':
        lines.append("The Value Processor's output is %s now." % with_article(compiled['type']))
    sampled = _unsampled(target['node'], images or [], compiled['samples'])
    shared = shared_variables(compiled, types, functions, None)
    in_bits = _in_bits(where, target['definition'], target['parameter'], compiled)
    return '\n'.join(lines + _unconnected(target, compiled) + sampled + shared + in_bits + _unused(where, compiled))
