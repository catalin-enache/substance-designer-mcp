"""The constants a copy op puts in its copy (`constants`; ROADMAP item 161). In every function of the copy, each get node
that reads one of the names given, a graph input's id or an input value's #name, is made a const node instead
(node_copies._copy_function). The nodes copied, and so their functions, stay as they are.

The text a copy's function keeps declares its constants on lines of its own, above the text of the node's
(kept_text._declare_above), which stays as it is, letter for letter: `k: const = float(0.5)`. function_compiler.py
compiles it to the copy's nodes, and says why numbers in place of the names wouldn't do (Constants).

What a function reads by a name, measured in Designer 16.1.2 (the node_copies checks of functions made by hand):
- **After a set node of that name, what was set,** not the graph input. So it is after a call of a function graph that
  holds the set node. The nodes don't tell which one a get node reads, so the constant is refused.
- **In a function graph that the function calls, never the calling graph's input:** the function graph's own input of that
  name, or 0 where no set node has set one. So the function graphs a copy calls, which it shares with its node, need no
  constant."""

from .core import (
    Json,
    SDGraph,
    SDNode,
    SDSBSCompNode,
    SDValue,
    Sequence,
    Shown,
    _definition_id,
    _nodes,
    _output_nodes,
    _refuse_bad_size,
    _size_property,
    cast,
    fmt,
    re,
)
from .edits import _plain_value
from .function_nodes import _INSTANCE
from .functions import _counted
from .graph_inputs import _GETTERS, _driving_graph, _inherits_size, _input_read, _named_functions, _names_read
from .state3d import _float32

_SET = 'sbs::function::set'
# the type each get_* node reads, by its definition: a colour as the float4 it is there
_READS = {'sbs::function::' + getter: type_id for type_id, getter in _GETTERS.items() if type_id != 'ColorRGBA'}


class _Constant:
    """What a copy's functions hold in place of each get node of one definition that reads `name`: a node of
    `definition` holding `value`, which a text writes as `written`, declared on `line`. `reads` counts the get nodes
    replaced."""

    def __init__(self, name: str, definition: str, value: SDValue, written: str) -> None:
        self.name, self.definition, self.value, self.written = name, definition, value, written
        self.line = '%s: const = %s' % (name, written)
        self.reads = 0


# a copy's constants, by the definition of the get nodes each replaces and the name they read
type _Constants = dict[tuple[str, str], _Constant]


def refuse_bad_constants(given: Json) -> None:
    """Raise when no node could take `given`, a copy op's constants: no object, a name that no graph input and no input
    value can have, or a value that no type takes."""
    if not isinstance(given, dict):
        raise RuntimeError('constants must be an object, such as {"k": 0.5, "#x": [1, 0, 0, 1]}, not %r' % (given,))
    for name, value in given.items():
        if not re.fullmatch(r'#?[\w-]+', name):
            raise RuntimeError("constants takes a graph input's id or an input value's #name, not %r" % name)
        items = value if isinstance(value, list) else [value]
        if (isinstance(value, list) and len(value) not in (2, 3, 4)) or any(
            v is None or isinstance(v, (dict, list)) for v in items
        ):
            raise RuntimeError(
                'constants: %r is no value for %s: give a number, true or false, a text, or a list of 2 to 4 numbers'
                % (value, name)
            )


def constants_for(named: str, node: SDNode | None, given: dict[str, Json]) -> _Constants:
    """The constants for a copy of `node`, which the op names `named`, from `given`, which
    refuse_bad_constants lets through. `node` is None for one that an add op of the call makes, with no function yet.
    Raises when it has none, for a name that none of its functions reads, or that a set node gives a value to, for a
    value that isn't of the type read, and for one that $outputsize takes for a size in pixels."""
    functions = [('the function on ' + where, fg) for where, fg in _named_functions(node)] if node is not None else []
    if node is None or not functions:
        raise RuntimeError('constants: node %r has no function to put them in' % named)
    called = _function_graphs_called([fg for _, fg in functions])
    setting: dict[str | None, str] = {}  # by name, the first that sets it, as a message names it
    getters: dict[str | None, set[str]] = {}  # by name, the definitions of the node's get nodes that read it
    for k, (where, fg) in enumerate(functions + called):
        for n in _nodes(fg):
            definition = _definition_id(n)
            if definition == _SET:
                setting.setdefault(_input_read(n), where)
            elif definition in _READS and k < len(functions):
                getters.setdefault(_input_read(n), set()).add(definition)
    constants: _Constants = {}
    for name, value in given.items():
        if name in setting:
            raise RuntimeError(
                "constants: %s sets %s itself, and the nodes don't tell its reads from those of the input"
                % (setting[name], name)
            )
        if name not in getters:
            raise RuntimeError('constants: ' + _unread(named, name, functions, called))
        for getter in sorted(getters[name]):
            constants[getter, name] = _constant_for(getter, name, value)
    _refuse_a_size_in_pixels(node, constants, given)
    return constants


def _refuse_a_size_in_pixels(node: SDNode, constants: _Constants, given: dict[str, Json]) -> None:
    """Raise when the function on the $outputsize of `node`, if any, gives one of `constants` as it is, and that is no
    size in log2, as set_function does: Designer computes 8192 px from 512 (REVIEW.md HLP-450)."""
    prop = _size_property(node)
    fg = _driving_graph(node, prop)
    for n in _output_nodes(fg) if fg is not None else []:
        constant = constant_in_place_of(n, constants)
        size = fmt(constant.value, raw=True) if constant is not None else None
        if constant is not None and isinstance(size, tuple):
            name = 'constants: the $outputsize that %s gives' % constant.name
            inherited = _inherits_size(cast(SDSBSCompNode, node), prop)
            # the cast: an int2's two numbers
            _refuse_bad_size(name, cast(tuple[int, ...], size), given[constant.name], inherited)


def _function_graphs_called(functions: Sequence[SDGraph]) -> list[tuple[str, SDGraph]]:
    """The function graphs that `functions` call, directly or through others, each with how a message names it."""
    found: dict[str, SDGraph] = {}
    waiting = list(functions)
    while waiting:
        for n in _nodes(waiting.pop()):
            fn = n.getReferencedResource() if _definition_id(n) == _INSTANCE else None
            if fn is not None and fn.getUrl() not in found:
                found[fn.getUrl()] = cast(SDGraph, fn)
                waiting.append(found[fn.getUrl()])
    return [('the function graph %s' % fg.getIdentifier(), fg) for fg in found.values()]


def _unread(named: str, name: str, functions: list[tuple[str, SDGraph]], called: list[tuple[str, SDGraph]]) -> str:
    """Why `name` is no name to give a constant for: no function reads it. Says what they read, but Designer's variables
    and a loop's (function_compiler.is_own_variable), and the function graphs called that do read `name`."""
    read = {i for _, fg in functions for i in _names_read(fg) if not i.startswith('$') and '.' not in i}
    said = 'no function of node %r reads %s, ' % (named, name)
    said += 'only ' + ', '.join(sorted(read)) if read else 'nor any other graph input or input value'
    for where, fg in called:
        if name in _names_read(fg):
            said += '; %s, which they call, reads a %s of its own, not the input' % (where, name)
    return said


def _constant_for(getter: str, name: str, given: Json) -> _Constant:
    """The constant `given` in place of the get nodes of definition `getter` that read `name`: converted, or refused, as
    a set op's value of that type is."""
    read = _READS[getter]
    try:
        value = _plain_value(name, read, given)
    except (RuntimeError, TypeError, ValueError) as e:
        raise RuntimeError('constants: %s takes a value of type %s, not %r: %s' % (name, read, given, e)) from e
    shown = fmt(value, raw=True)
    if read.startswith('int') and any(cast(int, v) < 0 for v in (shown if isinstance(shown, tuple) else [shown])):
        raise RuntimeError(
            'constants: %s takes no negative int, as in %r: Designer computes a constant one wrongly' % (name, given)
        )
    definition = getter.replace('get_integer', 'const_int').replace('get_', 'const_')
    return _Constant(name, definition, value, _written(read, shown))


def _written(type_id: str, value: Shown) -> str:
    """The constant `value` of type `type_id` as a function's text declares it: function_compiler._constant reads it
    back, to the very value."""
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, str):
        return repr(value)
    numbers = cast(tuple[int | float, ...], value if isinstance(value, tuple) else (value,))
    return '%s(%s)' % (type_id, ', '.join(map(_number_text, numbers)))


def _number_text(v: int | float) -> str:
    """The number `v`, a float with the fewest digits that give back the 32 bits Designer holds (as
    function_text.float_text, on the server, writes one)."""
    if isinstance(v, int) or v.is_integer():
        return '%d' % v
    texts = ('%.*g' % (digits, v) for digits in range(1, 10))
    return next(t for t in texts if _float32(float(t)) == v)


def constant_in_place_of(node: SDNode, constants: _Constants) -> _Constant | None:
    """The one of `constants` that a copy holds in place of `node`, a function's; None for a node it copies."""
    if not constants or (definition := _definition_id(node)) not in _READS:
        return None
    return constants.get((definition, _input_read(node) or ''))


def _said_of(constants: _Constants) -> str:
    """What the copy op's line says of its constants, once they are in the copy."""
    said = ('%s = %s in place of %s' % (c.name, c.written, _counted(c.reads, 'read')) for c in constants.values())
    return 'constants: ' + ', '.join(said)
