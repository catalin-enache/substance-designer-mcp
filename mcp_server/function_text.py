"""A function written back as set_function's expression (ROADMAP item 117): pure Python, run on the server.

function_text(function, inputs, functions, kind, defining) writes a Function as text in the grammar that
compile_expression compiles (function_compiler.py). The Function is one compile_expression gave, or one read from
Designer's nodes. Compiled with the same inputs, function graphs, kind, function graph defined and input images, the
text builds the same nodes when compile_expression could have built them. A function a person built otherwise, such as with a node of
a type its inputs don't give, may compile to other nodes, or not at all: same_function(a, b), which compares two
Functions up to the order of their nodes, tells. A node the text can't write raises FunctionTextError, naming it: the
first node that no path from the output reaches, else the first met from the output.

The text is written from the output node:
- a node feeding several inputs is bound once to a name, `n1 = ...` on a line of its own, and the last line gives the
  result. A get node isn't bound, as the compiler reads each name with one node. The name, `n` and a number, is none
  of the inputs or the function graphs, and no name of the grammar is;
- a constant node used once is written as a bare number only where the compiler gives that number the node's type in
  each component (_bare_inputs, _parts). Elsewhere it is written `float(2)`, `int(2)` or `float2(1, 2)`, which build a
  constant node of that type wherever they are. So `-float(2)` is a neg node of a constant, where `-2` is a number, and
  `v2 * float2(2, 2)` a mul node, where `v2 * 2` builds a mulscalar node;
- a float is written with the fewest digits giving back its 32 bits, as Designer stores floats in 32 bits (GUIDE.md,
  Functions: Reading one back). A whole one is written as an int where that is shorter: 100, not
  1e+02;
- parentheses go where Python's precedence needs them.

The compiler builds several nodes for some of the grammar's functions, and the text writes those nodes: clamp(x, 0, 1)
is written min(max(x, 0), 1), length(v) sqrt(dot(v, v)), a float in `+ - /` with a float vector its vector,
`v2 + float2(f, f)`, and an item read from a list the conditionals that pick it, `0.2 if i < 1 else 0.7`.

What the text can't write (FunctionTextError):
- a sequence, set or while node in a function with a while (LOOP_NODES): `for` builds a loop of them, and no text is
  written back from them;
- a node of a definition the grammar has no form for: passthrough, isdefined, const_string, and a sequence or a set in
  a function with no while;
- a node with an input that has nothing connected, but for one that a function of Designer's library lets a call leave
  out (function_compiler.Resource);
- a node no path reaches from the output, which the text would drop;
- a get node of a variable the function can't read (REFUSED) or the grammar doesn't know, of a name that isn't one of
  the inputs or that an expression can't write, or of a name another get node reads;
- an instance of a function graph that isn't one of `functions`, or of the package's that is named like one of the
  grammar's functions. One of Designer's library is written by its name where that calls it, else as library("name", ...);
- a call of a function of Designer's library that this server can't read in Designer's files;
- a negative int, a neg node of an int (the grammar refuses both, as Designer computes them wrongly), and a float that
  isn't finite;
- an atan2 node not fed by a vector2 or a const_float2 of its own, which atan2(y, x) builds;
- a constant, swizzle or sample node holding a value the grammar doesn't write;
- a function nested deeper than Python's recursion allows, named by its output node.

describe_graph normalizes a function read from Designer before writing it (function_shown.py). It merges the get nodes
reading one name with one definition, and drops the nodes no path from the output reaches. Its functions then meet the
refusal of a name another get node reads only for two get nodes reading one name with two definitions, and never the
refusal of a node no path reaches.
"""

import ctypes
import itertools
import math
from collections.abc import Callable, Collection, Iterable, Mapping

from function_compiler import (
    ARITY,
    BY_A_SCRIPT,
    COMPARISONS,
    DEFINITIONS,
    FLOATS,
    LOOP_BY_A_SCRIPT,
    SAMPLE_MODES,
    SAMPLES,
    VALUE_NAME,
    VARIABLES,
    Function,
    Kind,
    Node,
    Resource,
    called_bare,
    existing_name_refusal,
    is_library,
    joined_with,
    library_call,
    shared_refusal,
    variable_refusal,
)
from library_functions import FILES

# Python's precedence, lowest first, as the text's parentheses follow it: a conditional, or, and, not, a comparison,
# + and -, * / and %, unary -, then a name, a number, a call or a swizzle
CONDITIONAL, OR, AND, NOT, COMPARISON, SUM, PRODUCT, UNARY, ATOM = range(9)
type _Written = tuple[str, int]  # an expression's text and its precedence

# the binary nodes written with an operator: the operator, and its precedence
OPERATORS = {
    'add': ('+', SUM),
    'sub': ('-', SUM),
    'mul': ('*', PRODUCT),
    'div': ('/', PRODUCT),
    'mod': ('%', PRODUCT),
    'mulscalar': ('*', PRODUCT),  # a float vector times a float
    'and': ('and', AND),
    'or': ('or', OR),
    **{definition: (symbol, COMPARISON) for definition, symbol in COMPARISONS.values()},
}
CALLED = [d for d in ARITY if d in DEFINITIONS and d != 'atan2']  # Designer's functions the grammar calls by name
SAMPLED = {definition: name for name, definition in SAMPLES.items()}
# what sample() and sample_lum() write after their index and pos, by the mode their __constant__ holds: filter= and
# wrap=, each left out at its default (0)
MODES = {
    sum(bit for _, _, bit in choice): ''.join(", %s='%s'" % (arg, word) for arg, word, bit in choice if bit)
    for choice in itertools.product(
        *[[(arg, word, bit) for word, bit in words.items()] for arg, words in SAMPLE_MODES.items()]
    )
}

NO_FORM = "set_function's grammar has no form for this node" + BY_A_SCRIPT % 'build one'
LOOP_NODES = (
    "sequence, set and while nodes, which a loop is built of, aren't written back: write a new loop with `for`"
    + LOOP_BY_A_SCRIPT
)
NEGATIVE = 'which the grammar refuses, as Designer computes negative ints wrongly'
NOT_CALLED = (
    "it calls `%%s`, which isn't one of the package's function graphs, nor of the functions of %s in Designer's library"
    % joined_with(FILES, 'and')
) + BY_A_SCRIPT % 'call it'
ATAN2 = 'its input is fed by %s, and atan2(y, x) builds a vector2 or a const_float2 of its own there'


class FunctionTextError(ValueError):
    """A node the text can't write: its index in the Function's nodes, its definition, and why."""

    def __init__(self, index: int, definition: str, reason: str) -> None:
        super().__init__('node %d (%s): %s' % (index, definition, reason))
        self.index = index
        self.definition = definition
        self.reason = reason


def function_text(
    function: Function,
    inputs: Mapping[str, str],
    functions: Mapping[str, Resource],
    kind: Kind | None,
    defining: str | None,
) -> str:
    """`function` written as set_function's expression. Given the same `inputs`, `functions`, `kind` and `defining`,
    and the input images the function has (compile_expression's arguments), compile_expression compiles the text back
    to the same nodes (same_function), when they are nodes compile_expression could have built.
    Raises FunctionTextError naming a node the text can't write, and why: the first node that no path from the output
    reaches, else the first met from the output. A function nested deeper than Python's recursion allows names its
    output node, as the writer recurses once per level of nesting."""
    try:
        return _Writer(function, inputs, functions, kind, defining).text()
    except RecursionError:
        output = function['output']
        raise FunctionTextError(
            output,
            function['nodes'][output]['definition'],
            "the nodes feeding it nest deeper than Python's recursion lets the text be written",
        ) from None


def same_function(a: Function, b: Function) -> bool:
    """Whether `a` and `b` have the same nodes, up to their order. Walked from their output nodes together, each pair of
    nodes has the same definition, type, constant and input ids, and is fed by nodes paired with each other. Each node
    of `a` pairs with one of `b`, and back, so that a node shared in one is shared in the other, and every node of both
    is reached. Floats compare in 32 bits, as Designer stores them, and a list as the tuple of its items."""
    if len(a['nodes']) != len(b['nodes']):
        return False
    pairs: dict[int, int] = {}
    waiting = [(a['output'], b['output'])]
    while waiting:
        i, j = waiting.pop()
        if pairs.get(i, j) != j:
            return False
        if i in pairs:
            continue
        pairs[i] = j
        x, y = a['nodes'][i], b['nodes'][j]
        if _shape(x) != _shape(y):
            return False
        waiting += [(source, y['inputs'][input_id]) for input_id, source in x['inputs'].items()]
    return len(pairs) == len(set(pairs.values())) == len(a['nodes'])


def _shape(n: Node) -> tuple[str, str, object, list[str]]:
    """What same_function compares of a node: its definition, type, constant as Designer keeps it, and input ids."""
    return n['definition'], n['type'], _kept(n['constant']), sorted(n['inputs'])


def _kept(constant: object) -> object:
    """A constant as Designer keeps it: each float in 32 bits, and a list as a tuple."""
    if isinstance(constant, float):
        return _float32(constant)
    if isinstance(constant, tuple | list):
        return tuple(_kept(c) for c in constant)
    return constant


def _float32(value: float) -> float:
    return ctypes.c_float(value).value


def float_text(value: float) -> str:
    """The finite float `value` with the fewest digits giving back its 32 bits, as Designer stores floats in 32 bits.
    A whole one is written as an int where that is shorter: 100, not 1e+02 (REVIEW.md SRV-297)."""
    kept = _float32(value)
    texts = ('%.*g' % (digits, kept) for digits in range(1, 10))
    text = next(t for t in texts if _float32(float(t)) == kept)  # 9 digits give back any float32
    return min(text, '%d' % kept, key=len) if kept.is_integer() else text


def _within(written: _Written, lowest: int) -> str:
    """The text of `written`, in parentheses if its precedence is below `lowest`."""
    text, precedence = written
    return text if precedence >= lowest else '(%s)' % text


class _Writer:
    """One function's text: the nodes written so far, the names they are bound to and the get nodes read."""

    def __init__(
        self,
        function: Function,
        inputs: Mapping[str, str],
        functions: Mapping[str, Resource],
        kind: Kind | None,
        defining: str | None,
    ) -> None:
        self.nodes = function['nodes']
        # each node's constant as same_function keeps it, a list made a tuple: a helper's JSON gives a vector, a
        # swizzle's indices and a sample's index and mode as lists (REVIEW.md SRV-295)
        self.constants = [_kept(n['constant']) for n in self.nodes]
        self.output = function['output']
        self.inputs = inputs
        self.functions = functions
        self.kind = kind
        self.defining = defining
        self.taken = {*inputs, *functions, defining}  # the names a binding can't take
        self.uses = [0] * len(self.nodes)  # how many inputs each node feeds, of the nodes the output reads
        self.names: dict[int, str] = {}  # each node bound, and its name
        self.numbers = itertools.count(1)  # the numbers of the names n1, n2...
        self.bindings: list[str] = []
        self.gets: dict[str, int] = {}  # the get node reading each name

    def text(self) -> str:
        waiting = [self.output]
        while waiting:
            for source in self.nodes[waiting.pop()]['inputs'].values():
                self.uses[source] += 1
                if self.uses[source] == 1:  # reached the first time
                    waiting.append(source)
        stray = next((k for k, used in enumerate(self.uses) if not used and k != self.output), None)
        if stray is not None:
            raise self._refused(stray, 'it feeds nothing the output reads')
        # a number alone is a float
        alone = self.nodes[self.output]['definition'] == 'const_float1'
        result = self._number(self.output) if alone else self._operand(self.output)
        return '\n'.join([*self.bindings, result[0]])

    def _operand(self, k: int) -> _Written:
        """Node `k` where it is used: the name it is bound to when it feeds several inputs, else its expression."""
        if k in self.names:
            return self.names[k], ATOM
        written = self._expression(k)
        if self.uses[k] < 2 or self.nodes[k]['definition'].startswith('get_'):
            return written
        name = next(n for n in ('n%d' % i for i in self.numbers) if n not in self.taken)
        self.names[k] = name
        self.bindings.append('%s = %s' % (name, written[0]))
        return name, ATOM

    def _expression(self, k: int) -> _Written:
        definition = self.nodes[k]['definition']
        if definition == 'instance':
            return self._call(k)
        form = FORMS.get(definition)
        if form is None:
            loops = any(n['definition'] == 'while' for n in self.nodes)
            raise self._refused(k, LOOP_NODES if loops and definition in ('sequence', 'set', 'while') else NO_FORM)
        self._connected(k, DEFINITIONS[definition].inputs)
        return form(self, k)

    def _connected(self, k: int, ids: Collection[str]) -> None:
        """Refuses node `k` unless each of `ids` but `__constant__` has a node connected."""
        missing = next((i for i in ids if i != '__constant__' and i not in self.nodes[k]['inputs']), None)
        if missing is not None:
            raise self._refused(k, 'its input `%s` has nothing connected' % missing)

    def _input(self, k: int, input_id: str) -> _Written:
        """The node feeding node `k`'s input `input_id`, as _operand writes it."""
        return self._operand(self.nodes[k]['inputs'][input_id])

    def _inputs(self, k: int, ids: Iterable[str], bare: set[str] | None = None) -> list[_Written]:
        """The nodes feeding node `k`'s inputs `ids`, in that order: a bare number on each input of `bare`
        (_bare_inputs' by default), else as _operand writes it."""
        bare = self._bare_inputs(k) if bare is None else bare
        sources = self.nodes[k]['inputs']
        return [self._number(sources[i]) if i in bare else self._operand(sources[i]) for i in ids]

    def _bare_inputs(self, k: int) -> set[str]:
        """The inputs of node `k` whose constant node is written as a bare number, as function_compiler's _apply types
        a number: an input listing one type gives it that type. The inputs listing several take the type of the first
        of them not written as a number, or a float when all are."""
        sources = self.nodes[k]['inputs']
        types = DEFINITIONS[self.nodes[k]['definition']].inputs
        ids = [i for i in types if i in sources]
        group = [i for i in ids if len(types[i]) > 1]
        built = [self.nodes[sources[i]]['type'] for i in group if not self._number_alone(sources[i])]
        shared = built[0] if built else 'float'
        return {i for i in ids if self._number_alone(sources[i], shared if i in group else types[i][0])}

    def _number_alone(self, k: int, type_: str | None = None) -> bool:
        """Whether node `k` is a number constant used once, the same in each component, and of `type_` if given: what
        a bare number can build."""
        n = self.nodes[k]
        return (
            self.uses[k] == 1
            and n['definition'].startswith(('const_float', 'const_int'))
            and len(set(self._components(k))) == 1
            and type_ in (None, n['type'])
        )

    def _parts(self, k: int) -> tuple[str, str]:
        """The two parts of the vector node `k`. Of two numbers the compiler builds a constant vector, so a part is a
        bare number only where the other part isn't one. Such a number builds a constant of the vector's kind."""
        sources = self.nodes[k]['inputs']
        scalar = 'int' if self.nodes[k]['definition'].startswith('i') else 'float'
        ids = ('componentsin', 'componentslast')
        numbers = {i for i in ids if self._number_alone(sources[i], scalar)}
        a, b = self._inputs(k, ids, numbers if len(numbers) == 1 else set())
        return a[0], b[0]

    def _components(self, k: int) -> tuple[int | float, ...]:
        """The numbers a constant node holds, one per component."""
        constant = self.constants[k]
        values = constant if isinstance(constant, tuple) else (constant,)
        numbers = tuple(v for v in values if isinstance(v, int | float))
        if len(numbers) != len(values):
            raise self._refused(k, 'it holds %r, where a constant node holds numbers' % (constant,))
        return numbers

    def _number(self, k: int, value: int | float | None = None) -> _Written:
        """The constant node `k`'s first component, or its `value`, as a number: an int, or a float with the fewest
        digits giving back its 32 bits, written as an int when it is whole and that is shorter."""
        number = self._components(k)[0] if value is None else value
        if DEFINITIONS[self.nodes[k]['definition']].output[0].startswith('int'):
            if number < 0:
                raise self._refused(k, 'it holds %d, a negative int, %s' % (number, NEGATIVE))
            text = '%d' % number
        else:
            if not math.isfinite(_float32(number)):
                raise self._refused(k, 'it holds %r, which no number of the grammar writes' % number)
            text = float_text(number)
        return text, UNARY if text.startswith('-') else ATOM

    def _get(self, k: int) -> _Written:
        name = self.constants[k]
        if not isinstance(name, str):
            raise self._refused(k, 'it holds %r, where a get node holds the name it reads' % (name,))
        refusal = None
        if name.startswith('$'):
            refusal = variable_refusal(name, self.kind)
            if refusal is None and name not in VARIABLES:
                refusal = "it reads `%s`, which is none of the grammar's variables" % name
        elif name not in self.inputs:
            refusal = "it reads `%s`, which isn't one of the inputs" % name
        elif not name.startswith('#'):
            refusal = existing_name_refusal(name, False)
        elif not VALUE_NAME.fullmatch(name):  # REVIEW.md SRV-298
            refusal = (
                "`%s` is not an input value's name an expression can write: write # and a letter, then letters, "
                'digits and _' % name
            )
        if refusal:
            raise self._refused(k, refusal)
        first = self.gets.setdefault(name, k)
        if first != k:
            # of one definition, describe_graph merges them first (function_shown.normalized), which two can't be
            mine, other = self.nodes[k]['definition'], self.nodes[first]['definition']
            how = ', as another get node does'
            if mine != other:
                how = ' with %s, where another get node reads it with %s' % (mine, other)
            raise self._refused(k, 'it reads `%s`%s, and an expression reads a name with one node' % (name, how))
        return name, ATOM

    def _constant(self, k: int) -> _Written:
        """A constant node as a cast or a vector of numbers, `float(2)` or `int2(1, 2)`, or true or false: each builds
        a constant node of its type wherever it is."""
        n = self.nodes[k]
        if n['definition'] == 'const_bool':
            return 'true' if self.constants[k] else 'false', ATOM
        numbers = ', '.join(self._number(k, v)[0] for v in self._components(k))
        return '%s(%s)' % (DEFINITIONS[n['definition']].output[0], numbers), ATOM

    def _vector(self, k: int) -> _Written:
        return '%s(%s, %s)' % (DEFINITIONS[self.nodes[k]['definition']].output[0], *self._parts(k)), ATOM

    def _swizzle(self, k: int) -> _Written:
        constant = self.constants[k]
        indices = constant if isinstance(constant, tuple) else (constant,)
        letters = ''.join('xyzw'[i] for i in indices if isinstance(i, int) and 0 <= i < 4)
        if not letters or len(letters) != len(indices):
            raise self._refused(k, 'it holds %r, which no swizzle writes' % (constant,))
        return '%s.%s' % (_within(self._input(k, 'vector'), ATOM), letters), ATOM

    def _cast(self, k: int) -> _Written:
        return '%s(%s)' % (DEFINITIONS[self.nodes[k]['definition']].output[0], self._input(k, 'value')[0]), ATOM

    def _binary(self, k: int) -> _Written:
        """`a op b`. A number with a float vector in mul builds a mulscalar node, so a mul node of float vectors is
        written without bare numbers."""
        n = self.nodes[k]
        symbol, precedence = OPERATORS[n['definition']]
        bare = set() if n['definition'] == 'mul' and n['type'] in FLOATS[1:] else self._bare_inputs(k)
        a, b = self._inputs(k, DEFINITIONS[n['definition']].inputs, bare)
        # joined from the left. A comparison takes no bool, so none feeds another
        return '%s %s %s' % (_within(a, precedence), symbol, _within(b, precedence + 1)), precedence

    def _not(self, k: int) -> _Written:
        return 'not %s' % _within(self._input(k, 'a'), NOT), NOT

    def _negated(self, k: int) -> _Written:
        """`-x`, x never a bare number, which the compiler negates into another number."""
        if self.nodes[k]['type'].startswith('int'):
            raise self._refused(k, 'it negates an int, ' + NEGATIVE)
        return '-%s' % _within(self._input(k, 'a'), ATOM), UNARY

    def _ifelse(self, k: int) -> _Written:
        path, condition, other = self._inputs(k, ('ifpath', 'condition', 'elsepath'))
        return '%s if %s else %s' % (
            _within(path, OR),
            _within(condition, OR),
            _within(other, CONDITIONAL),
        ), CONDITIONAL

    def _atan2(self, k: int) -> _Written:
        """atan2(y, x), of the vector2 of (x, y) it builds, or of the const_float2 two numbers build."""
        source = self.nodes[k]['inputs']['a']
        definition = self.nodes[source]['definition']
        if self.uses[source] == 1 and definition == 'const_float2':
            x, y = self._components(source)
            return 'atan2(%s, %s)' % (self._number(source, y)[0], self._number(source, x)[0]), ATOM
        if self.uses[source] == 1 and definition == 'vector2':
            self._connected(source, DEFINITIONS[definition].inputs)
            x_text, y_text = self._parts(source)
            return 'atan2(%s, %s)' % (y_text, x_text), ATOM
        shared = definition in ('vector2', 'const_float2')
        raise self._refused(k, ATAN2 % ('a %s that feeds other nodes too' % definition if shared else definition))

    def _sample(self, k: int) -> _Written:
        constant = self.constants[k]
        index, mode = constant if isinstance(constant, tuple) and len(constant) == 2 else (-1, -1)
        if not (isinstance(index, int) and index >= 0 and isinstance(mode, int) and mode in MODES):
            raise self._refused(
                k, "it holds %r, which sample()'s index and filter= and wrap= can't write" % (constant,)
            )
        [(pos, _)] = self._inputs(k, ['pos'])
        return '%s(%d, %s%s)' % (SAMPLED[self.nodes[k]['definition']], index, pos, MODES[mode]), ATOM

    def _function(self, k: int) -> _Written:
        """One of Designer's functions the grammar calls by its name, its arguments in its definition's order."""
        definition = self.nodes[k]['definition']
        arguments = [text for text, _ in self._inputs(k, DEFINITIONS[definition].inputs)]
        return '%s(%s)' % (definition, ', '.join(arguments)), ATOM

    def _call(self, k: int) -> _Written:
        """A call of a function graph, its arguments in its inputs' order: the package's by its name, one of Designer's
        library by its name where that calls it, else as library("name", ...). Of the library's, an input left out isn't
        written, and those after it are given by their names. A bare number takes the type of its input."""
        name = self.constants[k]
        if name is None:
            raise self._refused(k, 'it calls a function graph that is gone')
        name = str(name)
        resource = self._resource(k, name)
        types, sources = resource.inputs, self.nodes[k]['inputs']
        self._connected(k, [i for i in types if i not in resource.optional])
        given = [i for i in types if i in sources]
        bare = {i for i in given if self._number_alone(sources[i], types[i])}
        arguments = [
            text if i == in_place else '%s=%s' % (i, text)
            for i, in_place, (text, _) in zip(given, types, self._inputs(k, given, bare), strict=False)
        ]
        if is_library(name):
            name = name.rpartition('/')[2]
            return library_call(name, arguments, called_bare(name, self.functions, self.defining)), ATOM
        return '%s(%s)' % (name, ', '.join(arguments)), ATOM

    def _resource(self, k: int, name: str) -> Resource:
        """The function graph `name` that node `k` calls. Refused when no expression can call it."""
        file = name.partition('.sbs/')[0] + '.sbs'  # alone in `functions` when it can't be read (library_functions.py)
        resource = self.functions.get(name) or (self.functions.get(file) if is_library(name) else None)
        if resource is None:
            raise self._refused(k, NOT_CALLED % name)
        if resource.unread:
            raise self._refused(k, "it calls %s, which can't be read: %s" % (name, resource.unread))
        refusal = (
            None if is_library(name) else shared_refusal(name, self.functions) or existing_name_refusal(name, True)
        )
        if refusal:
            raise self._refused(k, refusal)
        return resource

    def _refused(self, k: int, reason: str) -> FunctionTextError:
        return FunctionTextError(k, self.nodes[k]['definition'], reason)


# how each definition is written, by the _Writer method writing it; a definition with none isn't written (_expression)
FORMS: dict[str, Callable[[_Writer, int], _Written]] = {
    **dict.fromkeys((d for d in DEFINITIONS if d.startswith('get_')), _Writer._get),
    **dict.fromkeys((d for d in DEFINITIONS if d.startswith('const_') and d != 'const_string'), _Writer._constant),
    **dict.fromkeys((d for d in DEFINITIONS if 'vector' in d), _Writer._vector),
    **dict.fromkeys((d for d in DEFINITIONS if 'swizzle' in d), _Writer._swizzle),
    **dict.fromkeys((d for d in DEFINITIONS if d.startswith('to')), _Writer._cast),
    **dict.fromkeys(OPERATORS, _Writer._binary),
    'not': _Writer._not,
    'neg': _Writer._negated,
    'ifelse': _Writer._ifelse,
    'atan2': _Writer._atan2,
    **dict.fromkeys(SAMPLED, _Writer._sample),
    **dict.fromkeys(CALLED, _Writer._function),
}
