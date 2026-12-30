"""An expression compiled into the function nodes Designer builds (ROADMAP item 9): pure Python, run on the server.

compile_expression(expression, inputs, functions, defining, images, kind) returns a Compiled function: the result's
type, the nodes to build, each fed only by earlier ones, the input images it samples, and the names its result doesn't
use. Every name, and the type of every connection, is checked against DEFINITIONS first, as Designer connects a wrong
type silently and computes a wrong value (GUIDE.md, Functions: Types). A mistake raises ExpressionError, naming its
place in the expression and what was expected there.

The grammar is Python's expressions, parsed with `ast`, each `$` and each `#` of a name read as `_` so that the
columns stay the text's:
- statements `name = value`, on lines of their own or after `;`, then the result. The indent they all hold is left
  out. A name is bound once, and every use reads its one node. A name bound to a number is a number at each use. One
  the result doesn't use, directly or through others, is checked, then left out: no node is built for it, nor for a
  loop giving only such names (_needed), and Compiled.unused names them;
- `for name in range(N):` and its body, statements too, N a whole number written in the expression. `name` is an int
  counting the passes from 0. The body may give a name bound before the loop a new value of its type, which the next
  pass and what follows the loop read. A name first bound in the body holds its value to the end of the pass, and is
  read nowhere else (Loops, below);
- lists, `name = [a, b, ...]`, their items of one type, read by an index, `name[i]`, and counted, `len(name)`, a number
  (Lists, below). In an index and in a range's N, `+`, `-`, `*`, `//` and `%` of whole numbers and lengths give a number
  too, such as `len(name) - 1` (_whole);
- constants, on the text's first lines, one on each: `k: const = float(0.5)` or `#x: const = float4(1, 0, 0, 1)`. Each
  read of the name is then a constant in the nodes, and the rest compiles as without the line (Constants, below);
- comments: a `#` followed by a letter starts an input value's name, and any other `#` starts a comment, to the end
  of its line. A refusal names such a name where a comment written without its space may have been meant: one
  starting a statement of several (LEADING), or one before a syntax error on its line (_value_before);
- numbers, which take the type their context needs, int or float, in each component; alone, a float. `true`, `false`;
- graph inputs by their id, the node's input values by their `#name`, and Designer's variables (VARIABLES), each read
  by one get_* node. A variable is refused where it doesn't give its value (REFUSED, by the kind of function): an
  FX-Map's (FX_MAP) everywhere but in an FX-Map's functions, those reading 0 (READS_ZERO) everywhere, `$pos` in a
  Value Processor's or a parameter's function, and `$physicalsize` in a function graph's. So is a call of a function
  graph reading one, directly or through its calls, where the caller or a function graph can't read it;
- float() to int4(): a cast of one value of that size, or a vector of components that add up to it;
- swizzles, `.x` to `.wzyx` and `.r` to `.abgr`;
- `+ - * / %`, unary `-`, comparisons, `and`, `or`, `not` and `a if condition else b`. A float or a number times a
  float vector multiplies it (mulscalar). In `+ - /`, a float with a float vector is made a vector. Any other mix is
  refused, naming the cast or the swizzle to write;
- Designer's functions, and atan2(y, x), clamp, length and normalize, built from Designer's nodes (ARITY);
- the package's function graphs, called by their identifier with their inputs in order, each built as an instance
  node (Resource). A function graph's own expression reads its inputs by id, and can't call itself, directly or
  through others;
- the functions of Designer's library (library_functions.py), by a name that is neither of the grammar's nor of the
  package's, or as `library("3d_sdf_sphere", 0.5)`, which takes any (_named_function). Their arguments are given in order,
  then by their inputs' names, and an input that the function tests with an isdefined node may be left out (_given). The
  variables they write are the caller's too: a graph input of such a name is read before them (_save_the_overwritten);
- sample(index, pos) and sample_lum(index, pos), with filter= and wrap= by name (SAMPLE_MODES): a samplecol or
  samplelum node reading a Pixel or Value Processor's input image `index` at pos, or, in an FX-Map's function, the
  FX-Map node's (the fx_maps category, check_what_an_fx_map_draws). Only those functions have input images, and a
  function graph samples its caller's (GUIDE.md, Sampling an image). So a processor's function, an FX-Map's and a
  function graph's (`images`) sample any index an int holds, and a parameter's function none, its calls included. Which input sampled has nothing connected is set_function's to say: the function reads (0, 0, 0, 0)
  there until an image is connected, and Designer lists each input once the one before it is connected (GUIDE.md, A
  processor's input images).

Designer computes negative ints wrongly (GUIDE.md, What nodes compute: measured on macOS arm64), so a negative int
number and unary minus on an int are refused, naming the float form. An int that goes negative as the function runs,
such as `i - j`, isn't seen.

Loops: a function without one is built of nodes each name shares. One holding a loop is built of steps instead, which
sequence nodes run in order, as a while node needs (GUIDE.md, Functions: The while node):
- each name bound to a value built is a variable of the function's own: a set node writes it, and each step reads it
  with a get node of its own. So no step shares a node with another, and no node feeds both a loop and the rest of the
  function, which would compute a wrong value in Designer, and which sbscooker refuses;
- a loop is one step, a while node. Its `init` is the steps before it, then its counter set to 0. Its `cond` is the
  counter at N, its `loop` the body's steps, then the counter raised by 1, and its cap N;
- a variable is named `x.1.3fa9c1b2` for the name `x`, `x.2.3fa9c1b2` for the next name `x` of the function. The name
  before the number is the one written, and what follows it a hash of the variable's type and the text (_kept says why).

Lists: a list is no value of its own. Reading an item builds a balanced tree of ifelse nodes, each asking whether the
index is below k, so an index past an end gives the item at that end. A number written as the index picks the item
itself, and one out of range is refused:
- each item is built once, where the list is bound, and every read shares it;
- in a function holding a loop no step may share a node. So a constant is built again at each read, and an item computed
  is a variable, set where the list is bound: `points.1.0.3fa9c1b2` for the first item of `points`, then
  `points.1.1.3fa9c1b2`;
- in a function holding no loop, an item no read reaches is left out of the nodes (_used).

Constants: apply_edits' copy puts one in place of each node that reads a graph input or an input value, and writes its
line above the text the function keeps (designer_helpers/copied_constants.py). So the text must compile to the nodes of
the function copied, those reads aside:
- the lines below compile as if each name were an input of its line's type, and then each get node of the name is made
  a constant. A number written for the name would build a node at each use, where one get node feeds them all;
- the hash that ends a variable's name comes from the text below the constants (_kept), as the copy's nodes hold the
  names of the function copied;
- the line says the type, so the text compiles without that input too, or with one of another type.

Steps: node_stats reads the names a Pixel Processor's function binds, on a copy of the node (compile_steps). Each read is
one float4 that a step gives once the whole function has run: `sequence(whole, s if whole < 1e30 else s)`, `s` being up to
four numbers of the names' values. Designer leaves out what an output doesn't need, and a `rand` left out changes the
values that the others draw. So the condition needs the whole result, every component of a float4 too (its `dot`), and
its two branches give the same value (measured on macOS arm64: the measure category's checks of the steps):
- the name's value is the function's own node, or its variable in a function holding a loop, where the result is a
  variable too, as no step shares a node with another;
- a name that no node of the result needs is refused: the function read has no nodes for it, and a `rand` built for it
  would change the others;
- in a loop, a name has a value at the end of each pass, asked for as `t@2`, or `t@1,2` in nested loops, the outer loop's
  pass first (asked). A variable of its own keeps it, set to zero as the function starts, then by the last step of the
  loop's body: `kept = t if i == 2 else kept`. So the function's own steps stay as they are.

With a loop, each name is set, so computed, at every pixel. Without one, Designer computes component by component what
the result needs, and draws no `rand` for the rest (measured with the same checks):
- a side of a condition, and so an argument of a function graph, which may read it on one side of its own, is computed
  only at the pixels that take it;
- a component the result doesn't read, such as `n.y` when it reads only `n.x`, isn't computed.

Read with others at every pixel, a `rand` left out there was drawn before theirs, which then gave other values. So each
number of a step that may need one (_draws_apart) is in a read of its own, after the others (Part.apart). Its values may
not be the function's own, at any pixel: a `rand` named in the read can move where the function draws its others, and one
was wrong where the function does compute it (REVIEW.md SRV-474). No number of the other reads was wrong, in 935 functions
made at random.

A last digit can differ from the function's own in any read: Designer's changes with what else is computed (GUIDE.md,
Processors; REVIEW.md SRV-476).
"""

import ast
import contextlib
import dataclasses
import difflib
import hashlib
import keyword
import math
import operator
import re
import textwrap
from collections import defaultdict
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence, Set as AbstractSet
from typing import Literal, NamedTuple, ReadOnly, TypedDict, get_args


class Definition(NamedTuple):
    """A `sbs::function::` definition: its inputs' ids, each with the types it takes, and its output's types."""

    inputs: dict[str, tuple[str, ...]]
    output: tuple[str, ...]


# the types Designer lists for inputs and outputs, in its order
NUMBERS = ('int', 'int2', 'int3', 'int4', 'float', 'float2', 'float3', 'float4')
INTS, FLOATS = NUMBERS[:4], NUMBERS[4:]
READABLE = ('bool', *NUMBERS, 'string')  # the types a get_* node reads
ANY = (*READABLE, 'void')
SCALAR, BOOL = ('float',), ('bool',)

# Designer's 85 definitions, as `getDefinitions()` gives them: the functions category compares them
# (check_the_function_definitions). Each has one output, `unique_filter_output`, and every input but `__constant__`
# connects
DEFINITIONS: dict[str, Definition] = {
    **{d: Definition({'a': NUMBERS, 'b': NUMBERS}, NUMBERS) for d in ('add', 'sub', 'mul', 'min', 'max')},
    **{d: Definition({'a': ('int', *FLOATS), 'b': ('int', *FLOATS)}, ('int', *FLOATS)) for d in ('div', 'mod')},
    **{d: Definition({'a': ('int', *FLOATS)}, ('int', *FLOATS)) for d in ('abs', 'neg')},
    **{
        d: Definition({'a': FLOATS}, FLOATS)
        for d in ('ceil', 'cos', 'exp', 'floor', 'log', 'log2', 'pow2', 'sin', 'sqrt', 'tan')
    },
    'pow': Definition({'a': FLOATS, 'b': FLOATS}, FLOATS),
    'lerp': Definition({'a': FLOATS, 'b': FLOATS, 'x': SCALAR}, FLOATS),
    'dot': Definition({'a': FLOATS[1:], 'b': FLOATS[1:]}, SCALAR),
    'mulscalar': Definition({'a': FLOATS[1:], 'scalar': SCALAR}, FLOATS[1:]),
    **{
        d: Definition({'a': ('int', 'float'), 'b': ('int', 'float')}, BOOL)
        for d in ('eq', 'noteq', 'gt', 'gteq', 'lr', 'lreq')
    },
    **{d: Definition({'a': BOOL, 'b': BOOL}, BOOL) for d in ('and', 'or')},
    'not': Definition({'a': BOOL}, BOOL),
    'atan2': Definition({'a': ('float2',)}, SCALAR),
    'cartesian': Definition({'rho': SCALAR, 'theta': SCALAR}, ('float2',)),
    'rand': Definition({'a': SCALAR}, SCALAR),
    'ifelse': Definition({'condition': BOOL, 'ifpath': ANY, 'elsepath': ANY}, ANY),
    'passthrough': Definition({'input': ANY}, ANY),
    'sequence': Definition({'seqin': ANY, 'seqlast': ANY}, ANY),
    'while': Definition({'init': ANY, 'cond': BOOL, 'loop': ANY, '__constant__': ('int',)}, ANY),
    'set': Definition({'value': READABLE, '__constant__': ('string',)}, READABLE),
    'isdefined': Definition({'__constant__': ('string',)}, BOOL),
    # __constant__: the input image's index, and the mode (SAMPLE_MODES)
    'samplecol': Definition({'pos': ('float2',), '__constant__': ('int2',)}, ('float4',)),
    'samplelum': Definition({'pos': ('float2',), '__constant__': ('int2',)}, SCALAR),
    # by size n: vectors of components, swizzles of a vector by index, casts, constants and reads of a variable
    **{
        '%svector%d' % (i, n): Definition(
            {'componentsin': kind[: n - 1], 'componentslast': kind[: n - 1]}, (kind[n - 1],)
        )
        for i, kind in (('', FLOATS), ('i', INTS))
        for n in (2, 3, 4)
    },
    **{
        '%sswizzle%d' % (i, n): Definition({'vector': kind, '__constant__': (INTS[n - 1],)}, (kind[n - 1],))
        for i, kind in (('', FLOATS), ('i', INTS))
        for n in (1, 2, 3, 4)
    },
    **{
        'tofloat%s' % ('' if n == 1 else n): Definition({'value': (INTS[n - 1],)}, (FLOATS[n - 1],))
        for n in (1, 2, 3, 4)
    },
    **{'toint%d' % n: Definition({'value': (FLOATS[n - 1],)}, (INTS[n - 1],)) for n in (1, 2, 3, 4)},
    **{
        'const_%s%d' % (name, n): Definition({'__constant__': (kind[n - 1],)}, (kind[n - 1],))
        for name, kind in (('float', FLOATS), ('int', INTS))
        for n in (1, 2, 3, 4)
    },
    **{'const_%s' % t: Definition({'__constant__': (t,)}, (t,)) for t in ('bool', 'string')},
    **{
        'get_%s%d' % (name, n): Definition({'__constant__': ('string',)}, (kind[n - 1],))
        for name, kind in (('float', FLOATS), ('integer', INTS))
        for n in (1, 2, 3, 4)
    },
    **{'get_%s' % t: Definition({'__constant__': ('string',)}, (t,)) for t in ('bool', 'string')},
}

# Designer's variables a function reads, by their type (Adobe's system-variables page). The functions category measures
# all but $time and FX_MAP's. FX_MAP's are an FX-Map's: Adobe's page lists them there, and Designer's own packages read
# them only in FX-Maps, with get_float1, as the fx_maps category does (check_what_an_fx_maps_variables_read).
# READS_ZERO's read 0, as a name Designer doesn't have does, and Adobe's page says they have no effect in Designer
# (GUIDE.md, Variables)
FX_MAP = ('$depth', '$depthpow2', '$number')
VARIABLES = {
    '$pos': 'float2',
    '$size': 'float2',
    '$sizelog2': 'float2',
    '$tiling': 'int',
    '$time': 'float',
    '$physicalsize': 'float3',
    '$pixelratio': 'int',
    **dict.fromkeys(FX_MAP, 'float'),
}
READS_ZERO = ('$normalformat',)
# a node's function: a Pixel Processor's perpixel, a Value Processor's function, a parameter's, or one on a parameter of
# a node inside an FX-Map (fxmap)
type Kind = Literal['perpixel', 'function', 'parameter', 'fxmap']
# every function this tool builds: a node's, by its kind, and a function graph's own expression (None). Taken from
# Kind, so that a kind added there is in every row built from it (REVIEW.md SRV-292)
EVERY_KIND: tuple[Kind | None, ...] = (*get_args(Kind.__value__), None)
PIXELS = "`$pos` isn't the pixel's position in %s: use it in a Pixel Processor's function"
# FX_MAP's refusals name the nodes inside an FX-Map apart from the FX-Map node, whose own functions are a parameter's
# (REVIEW.md SRV-301)
FX_MAP_ONLY = (
    "`%s` is an FX-Map's variable, which only set_fx_map's functions read: those of an FX-Map's Quadrants, Switches "
    "and Iterates, not the FX-Map node's own"
)
FX_MAP_GRAPH = (
    "`%s` is an FX-Map's variable, which no function graph may read, even one set_fx_map's functions call: read it "
    'in that function, and give it to the function graph through an input'
)
# Where each variable is refused, by the kind of function reading it, and the message of that read. A call is refused
# when its function graph reads, directly or through its calls, a variable refused in a function graph's expression or
# in the caller's kind (_called). Each row's basis (GUIDE.md, Variables):
# - `$pos` isn't the pixel's in a Value Processor's function or a parameter's, nor in a function graph either calls:
#   measured (the functions category, check_system_variables). An FX-Map's function reads it as its frame's centre
#   (the fx_maps category, check_what_an_fx_maps_variables_read), and so does a function graph a Quadrant's calls,
#   measured at depth 1 (check_what_the_other_variables_read_in_an_fx_map): neither is refused it;
# - `$physicalsize` reads (0, 0, 0) in a function graph, whoever calls it: measured (check_function_resources;
#   REVIEW.md SRV-291);
# - FX_MAP's are read only in an FX-Map's function, as Adobe's page lists them under the FX-Map. There they read what
#   the fx_maps category measured (check_what_an_fx_maps_variables_read). A function graph is refused them, even one an
#   FX-Map's function calls: none of the 954 function graphs of Designer 16.0.7's library reads one (a scan of
#   2026-12-02, run outside the repository), so that case isn't measured. The user kept it a refusal, not a warning, on
#   2026-12-29. On the parameters server_tools/fx_maps.py's WARNED lists, a function doesn't give each copy and each
#   node its own. The kind doesn't tell the parameter, so it isn't refused them: set_fx_map warns of a changed or new
#   one reading one there;
# - READS_ZERO's are refused in every kind, as they were measured reading 0 in a node's function
#   (check_system_variables). The user kept this a refusal, not a warning, on 2026-12-29;
# - the kind fxmap is refused nothing more: `$size`, `$sizelog2`, `$tiling`, `$time`, `$physicalsize` and
#   `$pixelratio` read in a Quadrant's function at depth 1 what they read in a Pixel Processor's of the graph
#   (check_what_the_other_variables_read_in_an_fx_map; REVIEW.md SRV-300)
REFUSED: dict[str, dict[Kind | None, str]] = {
    '$pos': {
        'function': PIXELS % "a Value Processor's function, where it reads (0, 0)",
        'parameter': PIXELS % "a parameter's function, where it reads another value",
    },
    '$physicalsize': {
        None: "`$physicalsize` isn't the graph's physical size in a function graph, where it reads (0, 0, 0) whoever "
        "calls it: read it in the node's function, and give it to the function graph through an input"
    },
    **{
        name: {kind: (FX_MAP_GRAPH if kind is None else FX_MAP_ONLY) % name for kind in EVERY_KIND if kind != 'fxmap'}
        for name in FX_MAP
    },
    **{
        name: dict.fromkeys(
            EVERY_KIND,
            "`%s` is Designer's variable, but it reads 0 in Designer, where Adobe says it has no effect: give its value "
            'through a graph input' % name,
        )
        for name in READS_ZERO
    },
}

# sample() and sample_lum(), and the definition each builds; the mode their __constant__ adds up, by each argument and
# word (the functions category, check_sampling_an_image). Neither given, 0: nearest and repeat, as a new node starts
SAMPLES = {'sample': 'samplecol', 'sample_lum': 'samplelum'}
SAMPLE_MODES = {'filter': {'nearest': 0, 'bilinear': 1}, 'wrap': {'repeat': 0, 'clamp': 2}}

type Constant = bool | int | float | str | tuple[int, ...] | tuple[float, ...]


class Node(TypedDict):
    """A node to build: its definition (without `sbs::function::`), its output's type, its `__constant__` (None when
    the definition has none) and, for each of its other inputs, the index of the node feeding it. An instance node of a
    function graph has the definition `instance`, and as its constant the graph's name in compile_expression's
    `functions`."""

    definition: str
    type: str
    constant: Constant | None
    inputs: dict[str, int]


class Function(TypedDict):
    """The nodes of a compiled expression, each fed only by earlier ones, which of them is the output, the indices of
    the input images it samples and Designer's variables it reads, through the function graphs it calls too; and `text`,
    the expression as given, which the build keeps in Designer. Of a function read from Designer, `text` is the one kept
    in it, None for none."""

    type: str
    nodes: list[Node]
    output: int
    samples: list[int]
    variables: list[str]
    text: ReadOnly[str | None]


class Compiled(Function):
    """A function as compile_expression gives it, which always has its text. `loops` is whether it holds a loop, or
    calls a function graph that does, directly or through others. `unused` is what the text holds and the result doesn't
    use, which has no nodes: each name, where it is bound, and each loop giving only such names, in the text's order, as
    a message names them."""

    text: str
    loops: bool
    unused: list[str]


class Event(NamedTuple):
    """One thing a function of Designer's library does with what it shares with its caller: it reads its input `name`,
    which computes the argument given there ('input'); it reads the variable `name` ('read'), only in a call that leaves
    out its input `unless`, if one is named; or it writes the variable `name` ('write')."""

    kind: Literal['input', 'read', 'write']
    name: str
    unless: str | None = None


class Resource(NamedTuple):
    """A function graph as an expression calls it, the package's or one of Designer's library: its inputs' ids and types,
    in the order a call gives them; its output's type, None when it has no output node of one type; the function graphs
    it calls; the indices of its caller's input images its own nodes sample; Designer's variables its own nodes read;
    whether they hold a loop; whether a call may draw a `rand`, its own or of another package's function graph that it
    calls. A library function's hold for those it calls too, so its `calls` are empty (library_functions.py). It alone has:
    - `optional`, the inputs a call may leave out;
    - `trace`, its events in the order Designer computes them, the first of each: a variable read after the function
      wrote it isn't read from the caller;
    - `unread`, why the server can't read it in Designer's files, None when it can. A call of one that can't be read is
      refused with that reason."""

    inputs: dict[str, str]
    output: str | None
    calls: tuple[str, ...]
    samples: tuple[int, ...] = ()
    variables: tuple[str, ...] = ()
    loops: bool = False
    rand: bool = False
    optional: tuple[str, ...] = ()
    trace: tuple[Event, ...] = ()
    unread: str | None = None


class Part(NamedTuple):
    """One number of a step: which of Steps' reads holds it, and which of that read's four numbers it is. `apart` says
    that its values may not be the function's own: it needs a `rand` that the function may not compute at every pixel
    (Steps, above)."""

    read: int
    channel: int
    apart: bool


class Step(NamedTuple):
    """A step of a function, as compile_steps gives it: its name, its type and its numbers, in order."""

    name: str
    type: str
    parts: tuple[Part, ...]


class Steps(TypedDict):
    """A function's nodes with those that read some of its steps, each fed only by earlier ones. Each of `reads` is the
    index of a float4 node, which gives four numbers of the steps once made the function's output."""

    nodes: list[Node]
    reads: list[int]
    steps: list[Step]


class ExpressionError(ValueError):
    """An expression refused: the message names the place, and what was expected there."""


def compile_expression(
    expression: str,
    inputs: Mapping[str, str],
    functions: Mapping[str, Resource] | None = None,
    defining: str | None = None,
    images: bool = False,
    kind: Kind | None = None,
) -> Compiled:
    """The nodes `expression` compiles to, reading the graph inputs and the node's input values `inputs` ({id: type},
    such as 'float2' or 'int'; an input value's id is its `#name`) and calling the function graphs `functions`, every
    name and type checked: the package's by identifier, or by its address for one that shares its identifier
    (shared_refusal), and those of Designer's library by definition (is_library). `defining` is the function graph whose
    expression this is: then `inputs` are its own, and a call reaching it again is refused. `images` says the function
    has input images to sample: a Pixel or Value Processor's, an FX-Map's, which samples the FX-Map node's, or a
    function graph's, which samples its caller's. A parameter's function has none. `kind` is a node's function's, or
    None for a function graph's own expression: a variable is refused where REFUSED lists it for `kind`, read directly,
    and read through a call where it lists it for `kind` or for None.
    What the result doesn't use is named (Compiled) and gets no nodes. Raises ExpressionError on the first mistake, in
    such a name's value too, naming its place."""
    constants, below = _constants(expression)
    given = below, inputs, functions or {}, defining, images, kind, constants
    whole = _Compiler(*given)
    compiled = whole.compiled()
    if unused := compiled['unused']:
        # again, without those statements: in a function holding a loop, each was a step, built among the others
        compiled = {**_Compiler(*given, whole.unneeded()).compiled(), 'unused': unused}
    return _with_constants(compiled, constants, expression) if constants else compiled


def compile_steps(
    expression: str,
    names: Sequence[str],
    inputs: Mapping[str, str],
    functions: Mapping[str, Resource],
) -> Steps:
    """The nodes that give the steps `names` of a Pixel Processor's function, whose text is `expression` (`inputs` and
    `functions` as compile_expression takes them). A step is a name the function binds, with its pass inside a loop, or a
    constant its first lines declare. Each has the value it has in the function, but for a last digit and for the numbers
    in Part.apart (Steps, above).
    Raises ExpressionError for a name that is no such step."""
    constants, below = _constants(expression)
    kind: Kind = 'perpixel'
    given = below, inputs, functions, None, True, kind, constants
    whole = _Compiler(*given)
    whole.compiled()
    asked = dict(whole.asked(name) for name in names)
    # without what the result doesn't use, as the function is built (compile_expression)
    steps = _Compiler(*given, whole.unneeded()).stepped(asked)
    return {**steps, 'nodes': _with_constants_in(steps['nodes'], constants)[0]}


def _constants(text: str) -> tuple[dict[str, Node], str]:
    """The constants that the first lines of `text` declare, by name, each as the node holding it; and the text below
    them."""
    lines = text.split('\n')
    constants: dict[str, Node] = {}
    while lines and (found := CONSTANT.fullmatch(lines[0])):
        name, written = found.groups()
        try:
            if name in constants:
                raise ExpressionError('column %d: `%s` is a constant already' % (found.start(1) + 1, name))
            constants[name] = _constant(written, found.start(2))
        except ExpressionError as e:
            raise ExpressionError('line %d, %s' % (len(constants) + 1, e)) from None
        del lines[0]
    return constants, '\n'.join(lines)


def _constant(written: str, column: int) -> Node:
    """The node holding the constant `written`, which `column` characters come before on its line: a text in quotes,
    which only this line of the grammar takes, or the one node that true, false or a cast of numbers compiles to. One
    naming anything else is no constant, whatever it reads."""
    with contextlib.suppress(ValueError, SyntaxError):
        if isinstance(value := ast.literal_eval(written), str):
            return {'definition': 'const_string', 'type': 'string', 'constant': value, 'inputs': {}}
    code = _code(written)
    left = IN_A_CONSTANT.sub(' ', code)
    if left != code and not re.search(r'(?<![\w.])[A-Za-z_]', left):  # not the e of 1e-07
        nodes = _Compiler(' ' * column + written, {}, {}, None, False, None, {}).compiled()['nodes']
        if len(nodes) == 1:
            return nodes[0]
    hint = '; ' + COMMENT if VALUE_NAME.search(code) else ''  # `#half` reads as a name (REVIEW.md SRV-462)
    raise ExpressionError('column %d: %s%s' % (column + 1, NO_CONSTANT % written, hint))


def _with_constants(compiled: Compiled, constants: Mapping[str, Node], text: str) -> Compiled:
    """`compiled`, from the text below the lines declaring `constants`, as `text`, the whole one, gives it."""
    nodes, read = _with_constants_in(compiled['nodes'], constants)
    lines = zip(constants, text.split('\n'), strict=False)
    unused = [
        '`%s` (line %d, column %d)' % (name, k, line.index(name) + 1)
        for k, (name, line) in enumerate(lines, 1)
        if name not in read
    ]
    return {**compiled, 'nodes': nodes, 'text': text, 'unused': [*unused, *compiled['unused']]}


def _with_constants_in(nodes: list[Node], constants: Mapping[str, Node]) -> tuple[list[Node], set[str]]:
    """`nodes` with each get node that reads one of `constants` made that constant, and the names of those read."""
    read: set[str] = set()
    made = []
    for n in nodes:
        name = n['constant'] if n['definition'].startswith('get_') else None
        if isinstance(name, str) and name in constants:
            read.add(name)
            made.append(constants[name])
        else:
            made.append(n)
    return made, read


OWN_HASH = 8  # the characters of the hash that ends the name of a function's own variable


def is_own_variable(name: str) -> bool:
    """Whether `name`, read by a function, is a variable of its own, which a loop's names are, and no input: Designer
    makes a `.` in an input's id a `_`."""
    return '.' in name


def without_own_hash(name: str) -> str:
    """The name of a function's own variable without the hash that ends it (_Compiler._kept), which a change of any
    letter of the function's text changes. Any other name as it is."""
    return re.sub(r'\.[0-9a-f]{%d}$' % OWN_HASH, '', name)


def variable_refusal(name: str, kind: Kind | None) -> str | None:
    """Why a function of `kind` can't read the variable `name` (REFUSED), or None when it can, or `name` isn't one."""
    return REFUSED.get(name, {}).get(kind)


def image_input(index: int) -> str:
    """A Pixel or Value Processor's input image `index`, as Designer names its connector: input, input:1, input:2..."""
    return 'input:%d' % index if index else 'input'


LIBRARY = 'library'  # library("3d_sdf_sphere", 0.5) calls a function of Designer's library by any name


def is_library(name: str) -> bool:
    """Whether `name`, one the reads give a function graph, is the definition of a function of Designer's library, such as
    functions.sbs/Functions/Math/oneminus, or a library file alone, functions.sbs, one that can't be read
    (library_functions.py). The package's are identifiers, or addresses starting with pkg:///."""
    return '.sbs' in name and not name.startswith('pkg:///')


def called_by(name: str, functions: Mapping[str, Resource]) -> Collection[Resource]:
    """The function graph `name` of `functions`, and those it calls, directly or through others."""
    seen: dict[str, Resource] = {}
    waiting = [name]
    while waiting:
        f = waiting.pop()
        if f in seen or f not in functions:
            continue
        seen[f] = functions[f]
        waiting.extend(seen[f].calls)
    return seen.values()


def written_by(name: str, functions: Mapping[str, Resource]) -> list[str]:
    """The variables that a call of `name` writes, through those it calls too, in order."""
    traces = (r.trace for r in called_by(name, functions))
    return list(dict.fromkeys(e.name for trace in traces for e in trace if e.kind == 'write'))


# how a refusal ends where Designer can do the thing and only set_function can't. The self-test's functions checks do
# each by a script (by_script.py, and same_identifier.py for two function graphs of one name)
BY_A_SCRIPT = '; a script can %s (search_api finds the calls)'
NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')  # a name an expression writes: a function graph's, an input's
VALUE_NAME = re.compile(r'#[A-Za-z][A-Za-z0-9_]*')  # an input value's name, `#` and a letter first
# a line declaring a constant: its name, then the constant. A copy's come above a text that may be indented as a whole
CONSTANT = re.compile(r'\s*(%s|%s)\s*:\s*const\s*=\s*(\S|\S.*\S)\s*' % (NAME.pattern, VALUE_NAME.pattern))
NO_CONSTANT = '`%s` is no constant: write float(0.5), int(3), float4(1, 0, 0, 1), true, or a text in quotes'


def name_refusal(name: str, called: bool) -> str | None:
    """Why an expression can't write `name` as the identifier of a function graph it calls (`called`) or of an input it
    reads; None when it can. A function graph named like one of the grammar's functions or casts would never be called:
    the call builds the grammar's."""
    if not NAME.fullmatch(name):
        return (
            '`%s` is not a name an expression can write: write letters, digits and _, not starting with a digit' % name
        )
    if keyword.iskeyword(name):
        return "`%s` is one of Python's keywords, which an expression can't write as a name" % name
    if name in BOOLS:
        return '`%s` is a constant of the grammar' % name
    if called and name in FUNCTIONS:
        what = 'a cast' if name in NUMBERS else 'a function'
        return '`%s` is %s of the grammar, which a call by that name would build' % (name, what)
    return None


def existing_name_refusal(name: str, called: bool) -> str | None:
    """name_refusal, of a function graph or an input that is there already: a script can call or read it."""
    refusal = name_refusal(name, called)
    return refusal and refusal + BY_A_SCRIPT % ('call it' if called else 'read it')


def shared_refusal(name: str, functions: Iterable[str]) -> str | None:
    """Why a call can't name the function graph `name`, its identifier or its address, when several of the package's
    share that identifier, in different folders; None when one has it. `functions` are the names the read gives the
    package's: the address of each that shares its identifier (designer_helpers/function_nodes.py, _package_functions).
    A tool given that identifier says to pass an address, which an expression can't write (_function_named,
    designer_helpers/functions.py)."""
    identifier = name.rpartition('/')[2]
    same = [f for f in functions if f.endswith('/' + identifier) and not is_library(f)]
    if not same:
        return None
    said = 'the package has %d function graphs named %s: %s. Ask the user to delete or rename one in Designer'
    return said % (len(same), identifier, ', '.join(same)) + BY_A_SCRIPT % 'call any of them'


def called_bare(name: str, functions: Iterable[str], defining: str | None) -> bool:
    """Whether a formula calls the function `name` of Designer's library as `name(...)`, not only as
    library("name", ...): an expression can write the name, and none of the package's function graphs `functions`, nor
    the one being defined, has it."""
    return not (name_refusal(name, True) or shared_refusal(name, functions) or name in (*functions, defining))


def library_call(name: str, arguments: Iterable[str], bare: bool) -> str:
    """The text of a call of the function `name` of Designer's library: `name(...)` if `bare` (called_bare), else
    library("name", ...)."""
    if bare:
        return '%s(%s)' % (name, ', '.join(arguments))
    return '%s(%s)' % (LIBRARY, ', '.join(['"%s"' % name, *arguments]))


def unread_files(functions: Mapping[str, Resource]) -> list[str]:
    """Why each of the library's files among `functions`, kept there under its name alone, can't be read
    (library_functions.py)."""
    return [r.unread for name, r in functions.items() if r.unread and '/' not in name]


def getter_of(type_: str) -> str:
    """The get_* definition that reads a graph input or a variable of type `type_`, such as get_float2 for 'float2'."""
    return _named('get_', type_)


# the grammar's functions, by their number of arguments: Designer's own, taking their definition's inputs in order;
# those built from Designer's nodes; float() and int(). float2() to int4() take components that add up (_vector)
ARITY = {
    **{
        d: len(DEFINITIONS[d].inputs)
        for d in (
            *('abs', 'cartesian', 'ceil', 'cos', 'dot', 'exp', 'floor', 'lerp', 'log', 'log2', 'max', 'min', 'pow'),
            *('pow2', 'rand', 'sin', 'sqrt', 'tan'),  # pow2: 2 to the power of its input (check_what_nodes_compute)
        )
    },
    'atan2': 2,
    'clamp': 3,
    **dict.fromkeys(SAMPLES, 2),  # then filter= and wrap= by name
    'len': 1,  # of a list
    'length': 1,
    'normalize': 1,
    'float': 1,
    'int': 1,
}
FUNCTIONS = sorted({*ARITY, *NUMBERS, LIBRARY})
BOOLS = {'true': True, 'false': False}
CALL_OF = r'(?<![\w.])(%s)\s*\('  # a name a call starts with, whole
UNQUOTED = r'\blibrary\s*\(\s*(%s)\s*[,)]'  # one given to library() without its quotes
DIGIT_FIRST = r'\d+[A-Za-z_]\w*'  # a name starting with a digit, which Python reads as a number
IN_A_CONSTANT = re.compile(r'\b(?:(?:%s)\s*\(|(?:%s)\b)' % ('|'.join(NUMBERS), '|'.join(BOOLS)))  # all it can name
ARITHMETIC: dict[type[ast.operator], tuple[str, str]] = {
    ast.Add: ('add', '+'),
    ast.Sub: ('sub', '-'),
    ast.Mult: ('mul', '*'),
    ast.Div: ('div', '/'),
    ast.Mod: ('mod', '%'),
}
FOLDED: dict[type[ast.operator], Callable[[int, int], int]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
}
HINTS: dict[type[ast.operator], str] = {
    ast.Pow: ': write pow({0}, {1})',
    ast.FloorDiv: ': write floor({0} / {1}), or {0} / {1} of two ints, which truncates',
}
VALUE_HINTS: dict[type[ast.expr], str] = {
    ast.ListComp: ': write each item',
    ast.Tuple: ': write a vector with float2() to float4()',
}
NAMED_FIRST = ': name it in a first line, `a: const = %s`, and read that name'  # a text in quotes
COMPARISONS: dict[type[ast.cmpop], tuple[str, str]] = {
    ast.Eq: ('eq', '=='),
    ast.NotEq: ('noteq', '!='),
    ast.Lt: ('lr', '<'),
    ast.LtE: ('lreq', '<='),
    ast.Gt: ('gt', '>'),
    ast.GtE: ('gteq', '>='),
}
WRONGLY = ', which Designer computes wrongly'  # negative ints (GUIDE.md, What nodes compute)
COMMENT = 'a comment starts with `# `'
# what a misplaced `$` or `#` is told
SIGILS = {
    '$': "`$` starts a variable's name, such as $pos",
    '#': "`#` and a letter start an input value's name, such as #x, which can't follow a name, a number or a `.`; "
    + COMMENT,
}
# a misplaced `#` in a function graph's expression, which reads no input values (REVIEW.md SRV-197)
NO_VALUES = "`#` and a letter start an input value's name, and a function graph has none; " + COMMENT
# a statement of several that starts with a `#` and a letter naming no input value: a comment written without its
# space, or a mistake (REVIEW.md SRV-210, SRV-215)
LEADING = "`%s` starts its statement and reads as an input value's name, %s: " + COMMENT
# an input value read in a function graph's expression (one bound is refused first: LEADING)
NONE_HERE = '`%s` is an input value, and a function graph has none: it reads its inputs by id'
STATEMENT = (
    ' is not part of the grammar: a statement binds one name (`name = value`), and the last one gives the result'
)
# what to write instead of a loop the grammar doesn't have
A_LOOP = 'write `for i in range(N):`, N the %s'
AS_IT_IS = 'leave a name as it is %s, as in `name = %s`'
LOOP_BY_A_SCRIPT = BY_A_SCRIPT % 'build a loop that ends on a test'
ONCE_DONE = AS_IT_IS % ('once done', 'name if done else value') + LOOP_BY_A_SCRIPT
STATEMENT_HINTS: dict[type[ast.stmt], str] = {
    ast.For: A_LOOP % 'number of passes',
    ast.While: A_LOOP % 'most passes, and ' + ONCE_DONE,
    ast.Break: 'a loop makes all its passes, so ' + ONCE_DONE,
    ast.AnnAssign: 'a constant, `name: const = float(0.5)`, is declared on the first lines, one on each',
    ast.Continue: 'a pass runs whole, so ' + AS_IT_IS % ('in a pass to skip', 'name if skipped else value'),
}
PASSES = '`%s` must be the number of passes: write a whole number, 0 or more'
COMPUTED_PASSES = (
    '`%s` is %s computed as the function runs, and range takes a number written in the expression: write the most '
    'passes there, and ' + AS_IT_IS % ('in the passes past `%s`', 'name if done else value') + LOOP_BY_A_SCRIPT
)
# a name read outside the pass that binds it, and a loop's counter after the loop
PER_PASS = (
    '`%s` is bound in a loop, at %s, and holds its value from there to the end of the pass: bind it before the loop to '
    'read it in the next pass or after the loop'
)
COUNTER = (
    '`%s` counts the passes of the loop at %s, which only its body reads: bind another name before the loop, and give '
    'it `%s` in the body'
)
# a list used as a value, changed, or read by a number that is no index of it
LIST = 'a list is only read or measured: bind it to a name, `name = [...]`, then write `name[i]` or `len(name)`'
LIST_NAMED = '`%s` is a list of %s, which is only read, as in `%s[i]`, or measured, `len(%s)`'
LIST_GIVEN = '`%s` gives `%s` a list, and it is %s from %s on: bind the list to a name of its own'
LIST_KEPT = 'a list keeps the items it is bound with, and is only read, as in `%s[i]`, or measured, `len(%s)`'
# a step asked for inside a loop without its pass, or at one it doesn't have, each followed by the passes there are; in one
# of several loops; or at a pass of what no loop changes
IN_A_LOOP = '`%s` asks for a value inside a loop, which changes with the pass: '
NO_PASS = '`%s` names no pass that gives `%s` a value: '
SEVERAL_LOOPS = '`%s` is given a value in %d loops, one after the other, at %s, so a pass does not tell which: '
OWN_NAME = 'give it a name of its own in each'
FIRST_NAMED = 'in the loop you want, name the value first, as in `a = %s + 1` then `%s = a`, and ask for `a` at a pass'
NO_LOOP = 'no loop gives `%s` a value: write `%s`'
UNUSED = "the function doesn't compute `%s`, as its result doesn't use it"
LIST_LOOPED = 'loop over `range(len(%s))`, and read each item by the counter, as in `%s[i]`'
NO_INDEX = '`%s` is no index of `%s`: write a whole number from 0, the first item, to %d, the last'
IN_A_LIST = (
    '`%s` is in a list, whose items are single values: write a vector, such as float2(x, y), or bind each list to a '
    'name of its own'
)
# a sample anywhere else
ONLY_PROCESSORS = "only a Pixel or Value Processor's function, or an FX-Map's (set_fx_map), has input images"
INDEX = "an input image's index"
INT_MAX = 2**31 - 1  # the largest int __constant__ holds (GUIDE.md, Sampling an image; REVIEW.md SRV-201)
WHOLE = ': write a whole number, 0 for input, 1 for input:1...'


@dataclasses.dataclass(frozen=True)
class _Built:
    """A node built: its type, its index, and the expression it stands for, for messages."""

    type: str
    node: int
    at: ast.expr


@dataclasses.dataclass(frozen=True)
class _Literal:
    """A number not built yet: it takes the type its context needs."""

    value: int | float
    at: ast.expr


type _Value = _Built | _Literal
# what a statement gives: values to a name, by where it is bound, or the passes of a loop
type _Given = ast.Name | ast.For
type _Reader = _Given | None  # what reads a name: one of those, or the result, None
type _Place = tuple[int, int]  # a statement's line and column, as ast gives them
type _Piece = tuple[str, list[int]]  # numbers of a step, by its name, that one read holds side by side


@dataclasses.dataclass(frozen=True)
class _Variable:
    """A name's value in a function holding a loop: one of Designer's variables, `name`, which a `set` node writes and
    get_* nodes read."""

    type: str
    name: str


@dataclasses.dataclass(frozen=True)
class _List:
    """A list's items, all of one type: nodes built, and in a function holding a loop a variable for each item
    computed."""

    items: tuple[_Built | _Variable, ...]


@dataclasses.dataclass
class _Bound:
    """A name bound: its value, where it is bound, whether it counts a loop's passes, and the number its variable starts
    with, if one, for messages."""

    value: _Value | _Variable | _List
    target: ast.Name
    counts: bool = False
    start: _Literal | None = None


class _Loop(NamedTuple):
    """A loop being compiled, or compiled: its statement, the name that counts its passes, and their number."""

    node: ast.For
    counter: str
    passes: int


class _End(NamedTuple):
    """Where a name that a loop gives a value is read by pass: the end of the body of the last of `loops`, inside those
    before it, and what the name is bound to there."""

    loops: tuple[_Loop, ...]
    bound: _Bound


class _AtPass(NamedTuple):
    """A step inside a loop: the value, of type `type`, that the name bound at `target` has at the end of one pass of the
    loop at `loop`. `passes` is that pass of each loop around it, the outer one's first, then its own."""

    target: ast.Name
    type: str
    loop: _Place
    passes: tuple[int, ...]


def _at(name: str, passes: Sequence[int]) -> str:
    """The step `name` at `passes`, as node_stats takes it: `t@1,2`."""
    return '%s@%s' % (name, ','.join(map(str, passes)))


def _described(v: _Value) -> str:
    """What `v` is, as a message says it: 'a number', 'a float2'."""
    return 'a number' if isinstance(v, _Literal) else with_article(v.type)


def _kind(t: str) -> str:
    """'int' or 'float' for a number type, else the type itself ('bool', 'string')."""
    return t.rstrip('234') if t in NUMBERS else t


def _size(t: str) -> int:
    return int(t[-1]) if t[-1] in '234' else 1


def _sized(kind: str, n: int) -> str:
    return kind if n == 1 else '%s%d' % (kind, n)


def with_article(t: str) -> str:
    """A type as a message names it: 'a float', 'an int2'."""
    return ('an ' if t.startswith('int') else 'a ') + t


def joined_with(items: Sequence[str], word: str) -> str:
    """'a', 'a and b', 'a, b and c' (or `word`)."""
    return items[0] if len(items) == 1 else '%s %s %s' % (', '.join(items[:-1]), word, items[-1])


def _listed(types: tuple[str, ...]) -> str:
    """'a float', 'an int or float', 'a float, float2, float3 or float4'."""
    return with_article(joined_with(types, 'or'))


def _scalar_and_vector(a: _Value, b: _Value) -> tuple[_Value, _Built] | None:
    """A float or a number, and a float vector, in that order, when `a` and `b` are one of each."""
    for scalar, vector in ((a, b), (b, a)):
        if (
            isinstance(vector, _Built)
            and vector.type in FLOATS[1:]
            and (isinstance(scalar, _Literal) or scalar.type == 'float')
        ):
            return scalar, vector
    return None


def _named(prefix: str, type_: str) -> str:
    """The definition starting with `prefix` whose output is `type_`: ('const_', 'float2') gives const_float2."""
    return next(d for d, definition in DEFINITIONS.items() if d.startswith(prefix) and definition.output == (type_,))


def _listed_inputs(resource: Resource) -> str:
    """A function graph's inputs as a message lists them: 'uv float2, k float; k may be left out'."""
    listed = ', '.join('%s %s' % i for i in resource.inputs.items())
    if not resource.optional:
        return listed
    every = 1 < len(resource.inputs) == len(resource.optional)
    return '%s; %s may be left out' % (listed, 'all' if every else joined_with(resource.optional, 'and'))


def _takes(name: str, count: int, inputs: str) -> str:
    """How many arguments `name` takes, and which `inputs`, a function graph's: 'paint takes 2 arguments (uv float2, k
    float)'."""
    takes = 'no arguments' if not count else '%d argument%s' % (count, '' if count == 1 else 's')
    listed = ', then filter= and wrap= by name' if name in SAMPLES else ' (%s)' % inputs if inputs else ''
    return '%s takes %s%s' % (name, takes, listed)


def _nearest(types: tuple[str, ...], have: str) -> str | None:
    """The number type of `types` closest to `have`, by size, then kind: what a hint converts `have` to. It is no
    larger than `have`: a float made a vector would compute another value in dot, length and normalize."""
    if have not in NUMBERS:
        return None
    fits = [t for t in types if t in NUMBERS and _size(t) <= _size(have)]
    return min(fits, key=lambda t: (_size(have) - _size(t), _kind(t) != _kind(have)), default=None)


def converted(text: str, have: str, need: str) -> str:
    """`text`, of type `have`, written as a `need`: a swizzle, then a cast, then a vector of a float. '' unless both are
    numbers, and for a vector to a larger one, which takes components only the writer knows."""
    if have not in NUMBERS or need not in NUMBERS or 1 < _size(have) < _size(need):
        return ''
    kind, n = _kind(need), _size(need)
    if _size(have) > n:
        text = '%s.%s' % (text if re.fullmatch(r'[\w$.]+', text) else '(%s)' % text, 'xyzw'[:n])
        have = _sized(_kind(have), n)
    if _kind(have) != kind:
        have = _sized(kind, _size(have))
        text = '%s(%s)' % (have, text)
    if _size(have) < n:
        text = '%s(%s)' % (need, ', '.join([text] * n))
    return text


def truncated(have: str, need: str, nodes: Sequence[Node]) -> str:
    """What a hint writing a `have` as a `need` ends with, once `nodes` divide two ints: how to keep the fraction, which
    the cast of an int to a float has lost already. '' for another cast. Any of `nodes` counts, behind the value or not:
    a sentence too many does no harm. The hint itself casts the whole, as only the writer knows whether a row number or
    a fraction was meant (REVIEW.md SRV-409, SRV-414)."""
    if (_kind(have), _kind(need)) != ('int', 'float'):
        return ''
    divided = any(n['definition'] == 'div' and n['type'] == 'int' for n in nodes)
    return '; a / b of two ints truncates, and float(a) / float(b) keeps the fraction' if divided else ''


def _code(line: str) -> str:
    """The part of an expression's line before its comment, which a `#` not followed by a letter starts."""
    comment = re.search(r'#(?![A-Za-z])', line)
    return line[: comment.start()] if comment else line


class _Compiler:
    """One expression's compilation: the nodes built so far, and the names they are known by."""

    def __init__(
        self,
        text: str,
        inputs: Mapping[str, str],
        functions: Mapping[str, Resource],
        defining: str | None,
        images: bool,
        kind: Kind | None,
        constants: Mapping[str, Node],
        left_out: Collection[_Place] = (),
    ) -> None:
        self.given = text
        self.constants = constants  # those that the lines above `text` declare, in the text the messages place
        # the indent every line holds is left out before parsing, and added back to the columns of the messages
        self.text = textwrap.dedent(text)
        self.lines = self.text.split('\n')
        pairs = zip(text.split('\n'), self.lines, strict=True)
        self.indent = next((len(given) - len(read) for given, read in pairs if read.strip()), 0)
        self.multiline = bool(constants) or '\n' in text.strip()
        self.inputs = inputs  # what a refusal lists, one of a constant's name too (REVIEW.md SRV-461)
        # the type each name reads: an input's, or a constant's, which wins over the input of its name
        self.types = {**inputs, **{name: node['type'] for name, node in constants.items()}}
        self.functions = functions
        self.library = {f.rpartition('/')[2]: f for f in functions if is_library(f)}  # definitions, by name
        self.defining = defining
        self.images = images
        self.kind = kind
        # the node whose input values it reads, as the messages say it
        self.owner = 'the FX-Map node' if kind == 'fxmap' else 'the node'
        self.nodes: list[Node] = []
        self.fed: set[int] = set()  # those the function is built of, once compiled
        self.saved: dict[str, _Variable] = {}  # the graph inputs a called function overwrites (_save_the_overwritten)
        self.gets: dict[str, _Built] = {}  # one get node per name read, in one step when the function holds a loop
        self.bound: dict[str, _Bound] = {}  # the names a statement can read
        # what the result uses (_needed). A loop's counter is read, and is no reader: nothing says it isn't used, as a
        # loop may only repeat
        self.reader: _Reader = None  # the one whose names are being compiled
        self.reads: dict[_Reader, set[_Given]] = {None: set()}  # what each reads, and the loops giving it a value
        self.gives: dict[_Place, _Given] = {}  # the name each statement gives a value to, or the loop it is
        self.left_out = left_out  # the statements passed over, as the result uses nothing they give
        # a function holding a loop (_loop):
        self.loops = False
        self.steps: list[_Built] = []  # what the function, or the body of the loop being compiled, runs in order
        self.before: dict[str, _Bound] = {}  # the names bound before that loop; {} outside loops
        self.passing: dict[str, str] = {}  # each name bound in a loop, and why it can't be read outside its pass
        self.numbered: dict[str, int] = {}  # how many variables each name has had
        self.within: list[_Loop] = []  # the loops being compiled, the outer one first
        self.ends: defaultdict[str, list[_End]] = defaultdict(list)  # where each name a loop gives a value is read
        self.at_passes: list[tuple[_AtPass, _Variable]] = []  # the steps asked for inside loops, and what keeps each

    def compiled(self) -> Compiled:
        last = self._result()
        result = self._in_order([*self.steps, last])
        self.fed = self._feeding([result])
        nodes, [output] = self._used([result])
        samples, variables, loops = self._sampled_and_read(nodes)
        needed = self._needed()
        return {
            'type': result.type,
            'nodes': nodes,
            'output': output,
            'samples': sorted(samples),
            'variables': sorted(variables),
            'loops': loops,
            'text': self.given,
            'unused': [
                '`%s` (%s)' % (r.id if isinstance(r, ast.Name) else self._header(r), self._where(r))
                for r in self.reads
                if r is not None and r not in needed
            ],
        }

    def _result(self) -> _Built:
        """The function's result, its statements compiled: in a function holding a loop, `steps` are to run before it."""
        statements = self._statements()
        if not statements:
            raise ExpressionError('the expression is empty')
        if len(statements) > 1:
            self._refuse_a_leading_value(statements)
        *bindings, last = statements
        bindings = self._kept_in(bindings)
        self.loops = any(isinstance(statement, ast.For) for statement in bindings)
        self._save_the_overwritten([*bindings, last])
        for statement in bindings:
            self._statement(statement, 'gives a value before the last statement')
        if self._list_changed(last):
            raise self._not_a_statement(last)
        if isinstance(last, ast.Assign):
            raise self._error(last, '`%s` binds a name: the last statement gives the result' % self._text(last))
        if isinstance(last, ast.For):
            message = '`%s` is a loop: the last statement gives the result, so end with a name the loop gave a value'
            raise self._error(last, message % self._header(last))
        if not isinstance(last, ast.Expr):
            raise self._not_a_statement(last)
        self.reader = None
        value = self._value(last.value)
        return self._typed(value, 'float') if isinstance(value, _Literal) else value  # a number alone is a float

    def asked(self, name: str) -> tuple[str, _AtPass | None]:
        """The step `name` of the function, once compiled, as node_stats takes it: its name in the result, and, for one
        inside a loop, where its value is. Raises ExpressionError unless the function computes it, or its text declares
        the constant `name`."""
        written, at, _ = name.partition('@')
        outside, inside = self._computed()
        if written in inside and (at or written not in outside):
            return self._asked_at_a_pass(name, inside[written])
        if written not in (*self.constants, *self.bound, *self.ends):
            raise ExpressionError('the function has no step `%s`; %s' % (written, self._steps_listed()))
        if written not in outside or (at and written in self.ends):
            raise ExpressionError(UNUSED % name)
        self._step(written, ast.Name(written))  # refuses a list or a text
        if at:
            raise ExpressionError(NO_LOOP % (written, written))
        return name, None

    def _steps_listed(self) -> str:
        """The steps that `asked` takes, for a refusal: 'its steps are h and x; at a pass of its loops, t@0'. Of a name
        with a value inside loops alone, it gives a first pass, and it leaves the counters out."""

        def taken(names: Iterable[str]) -> list[str]:
            steps = []
            for name in names:
                with contextlib.suppress(ExpressionError):
                    self.asked(name)
                    steps.append(name)
            return steps

        outside, inside = self._computed()
        steps = taken(outside)
        at_a_pass = taken(
            _at(name, [0] * min(len(end.loops) for end in ends))
            for name, ends in inside.items()
            if name not in outside and not ends[0].bound.counts
        )
        if not steps:
            return 'its result uses no name that can be read'
        listed = 'its step%s %s' % (' is' if len(steps) == 1 else 's are', joined_with(steps, 'and'))
        return listed + ('; at a pass of its loops, ' + joined_with(at_a_pass, 'and') if at_a_pass else '')

    def _computed(self) -> tuple[list[str], dict[str, list[_End]]]:
        """The names whose value the function, once compiled, has nodes for: those outside loops, and those that loops
        give one, each with where. Its result uses that value, and without a loop, not only by a list's item that no
        read reaches (REVIEW.md SRV-472, SRV-480 and SRV-482). The constants, used or not, are among the first."""
        needed = self._needed()
        outside = [
            name
            for name, b in self.bound.items()
            if b.target in needed and (self.loops or not isinstance(b.value, _Built) or b.value.node in self.fed)
        ]
        inside = {name: [end for end in ends if end.bound.target in needed] for name, ends in self.ends.items()}
        return [*self.constants, *outside], {name: ends for name, ends in inside.items() if ends}

    def _asked_at_a_pass(self, name: str, ends: list[_End]) -> tuple[str, _AtPass]:
        """asked, of a name that loops give a value, at `ends`: with as many passes as there are loops around it, or around
        the outer of two nested loops that both change it."""
        written, at, passes = name.partition('@')
        try:
            given = [int(n) for n in passes.split(',')]
        except ValueError:
            given = []
        depths = [len(end.loops) for end in ends]
        depth = len(given) if len(given) in depths else min(depths)
        there = [end for end in ends if len(end.loops) == depth]
        loops, bound = there[0]
        type_ = self._shown(name, bound.value, bound.target).type
        # each form advised below can be read, as a name that no pass reads is refused by now (REVIEW.md SRV-477)
        if len(there) > 1:
            places = joined_with([self._where(end.loops[-1].node) for end in there], 'and')
            handed_on = bound.target is there[-1].bound.target  # from one loop to the next
            advice = FIRST_NAMED % (written, written) if handed_on else OWN_NAME
            raise ExpressionError(SEVERAL_LOOPS % (written, len(there), places) + advice)
        if len(given) != depth or any(not 0 <= n < loop.passes for n, loop in zip(given, loops, strict=True)):
            made = ', '.join(
                '`%s` makes %d pass%s' % (self._header(loop.node), loop.passes, '' if loop.passes == 1 else 'es')
                for loop in loops
            )
            first, last = _at(written, [0] * depth), _at(written, [loop.passes - 1 for loop in loops])
            write = ', so write `%s`' % first + (' to `%s`' % last if last != first else '')
            raise ExpressionError((NO_PASS % (name, written) if at else IN_A_LOOP % name) + made + write)
        node = loops[-1].node
        return _at(written, given), _AtPass(bound.target, type_, (node.lineno, node.col_offset), tuple(given))

    def stepped(self, asked: Mapping[str, _AtPass | None]) -> Steps:
        """The function's nodes, and the reads of its steps `asked`, by name (Steps, above): first the numbers that need no
        `rand` that the function may leave out, up to four in each read, then each of the others in its own."""
        for name, at_pass in asked.items():
            if at_pass:
                at = at_pass.target
                if at_pass.type == 'bool':
                    zero = self._node('const_bool', {}, at, False)
                else:
                    zero = self._typed(_Literal(0, at), at_pass.type)
                kept = self._kept(self._unique(name), zero)
                self.bound[name] = _Bound(kept, at)
                self.at_passes.append((at_pass, kept))
        result = self._result()
        if self.loops:
            kept = self._kept(self._unique('result'), result)
            whole = self._in_order(self.steps)
            result = self._get(kept.name, kept.type, result.at)
        else:
            whole = self._in_order([*self.steps, result])
        computed = self._components(result, range(_size(result.type)), everywhere=True, but={})
        types: dict[str, str] = {}
        together: list[_Piece] = []
        apart: list[tuple[str, int]] = []
        for name in asked:
            step = self._step(name, result.at)
            types[name] = step.type
            everything = range(_size(step.type))
            drawn = [] if self.loops else [i for i in everything if self._draws_apart(step, i, computed)]
            if len(drawn) < len(everything):
                together.append((name, [i for i in everything if i not in drawn]))
            apart += [(name, i) for i in drawn]
        reads: list[list[_Piece]] = []
        parts: dict[tuple[str, int], Part] = {}
        channel = 4
        for name, numbers in together:
            if channel + len(numbers) > 4:
                reads.append([])
                channel = 0
            reads[-1].append((name, numbers))
            for i in numbers:
                parts[name, i] = Part(len(reads) - 1, channel, False)
                channel += 1
        for name, i in apart:
            parts[name, i] = Part(len(reads), 0, True)
            reads.append([(name, [i])])
        nodes, outputs = self._used([self._read(whole, result, pieces) for pieces in reads])
        steps = [Step(name, type_, tuple(parts[name, i] for i in range(_size(type_)))) for name, type_ in types.items()]
        return {'nodes': nodes, 'reads': outputs, 'steps': steps}

    def _draws_apart(self, step: _Built, number: int, computed: Mapping[int, AbstractSet[int]]) -> bool:
        """Whether `number` of `step` may need a `rand`, a called function graph's too, that isn't among what the function
        has `computed` at every pixel."""
        return any(
            parts and self._draws(self.nodes[k])
            for k, parts in self._components(step, [number], everywhere=False, but=computed).items()
        )

    def _draws(self, node: Node) -> bool:
        called = called_by(str(node['constant']), self.functions) if node['definition'] == 'instance' else ()
        return node['definition'] == 'rand' or any(f.rand for f in called)

    def _components(
        self, of: _Built, numbers: Iterable[int], everywhere: bool, but: Mapping[int, AbstractSet[int]]
    ) -> dict[int, set[int]]:
        """For each node that `numbers` of the value `of` need, the components they need of it, as Designer computes no
        other (Steps, above). `everywhere` leaves out what may not be computed at every pixel: the sides of a condition,
        and the arguments of a function graph, which may read them on one side of its own. `but` is left out, with what
        only it needs."""
        needed: defaultdict[int, set[int]] = defaultdict(set)
        needed[of.node].update(numbers)
        for k in range(of.node, -1, -1):  # each is fed by earlier ones
            needed[k] -= but.get(k, set())
            node = self.nodes[k]
            if needed[k] and not (everywhere and node['definition'] == 'instance'):
                for i, source in node['inputs'].items():
                    if not (everywhere and i in ('ifpath', 'elsepath')):
                        needed[source] |= self._read_of(source, i, node, needed[k])
        return needed

    def _read_of(self, source: int, input_: str, node: Node, needed: AbstractSet[int]) -> AbstractSet[int]:
        """The components that `node` reads of its input `input_`, which `source` feeds, to give its own `needed`: those
        a swizzle names, those a vector takes from there, the same ones of a value of its own size, as `add` does each
        apart, and all of any other, as `dot` does. A function graph may mix them, so all of an argument."""
        size = _size(self.nodes[source]['type'])
        constant = node['constant']
        if 'swizzle' in node['definition']:
            letters = constant if isinstance(constant, tuple) else (constant,)
            return {n for i, n in enumerate(letters) if i in needed and isinstance(n, int)}
        if 'vector' in node['definition']:
            before = 0 if input_ == 'componentsin' else _size(node['type']) - size
            return {i - before for i in needed if 0 <= i - before < size}
        alike = size == _size(node['type']) and node['definition'] != 'instance'
        return needed if alike else set(range(size))

    def _read(self, whole: _Built, result: _Built, pieces: Sequence[_Piece]) -> _Built:
        """The numbers `pieces` of steps as one float4, once the function `whole` has run, whose result is `result`
        (Steps, above)."""
        at = result.at
        size = result if result.type == 'float' else self._apply('dot', {'a': result, 'b': result}, at)
        paths = []
        for _ in range(2):
            values = [self._numbers(name, numbers, at) for name, numbers in pieces]
            zeros = [_Literal(0.0, at)] * (4 - sum(_size(v.type) for v in values))
            paths.append(self._vector('float4', [*values, *zeros], at))
        condition = self._apply('lr', {'a': size, 'b': _Literal(1e30, at)}, at)
        read = self._apply('ifelse', {'condition': condition, 'ifpath': paths[0], 'elsepath': paths[1]}, at)
        return self._in_order([whole, read])

    def _numbers(self, name: str, numbers: Sequence[int], at: ast.expr) -> _Built:
        """`numbers` of the step `name`, in order, as floats."""
        step = self._as_floats(self._step(name, at))
        if len(numbers) == _size(step.type):
            return step
        return self._swizzled(step, numbers, at)

    def _step(self, name: str, at: ast.expr) -> _Built:
        """The value of the step `name`, which the function computes (asked), once all of it has run, or of any name bound
        where a loop's body ends."""
        held = self._get(name, self.types[name], at) if name in self.constants else self.bound[name].value
        return self._shown(name, held, at)

    def _shown(self, name: str, held: _Value | _Variable | _List, at: ast.expr) -> _Built:
        """What the step `name`, bound to `held`, gives. Refuses what holds no number."""
        if isinstance(held, _List):
            message = '`%s` is a list of %d items, not one value: name a step that reads the item'
            raise ExpressionError(message % (name, len(held.items)))
        if isinstance(held, _Literal):  # a number, which took the type of each use
            whole = isinstance(held.value, int) and 0 <= held.value <= INT_MAX
            return self._typed(held, 'int' if whole else 'float')
        value = self._item(held, at)
        if value.type == 'string':
            raise ExpressionError('`%s` is a text, not a number' % name)
        return value

    def _as_floats(self, v: _Built) -> _Built:
        """`v` in the float type of its size, a bool as 1 or 0."""
        if v.type == 'bool':
            one, zero = (self._typed(_Literal(n, v.at), 'float') for n in (1.0, 0.0))
            return self._apply('ifelse', {'condition': v, 'ifpath': one, 'elsepath': zero}, v.at)
        return self._cast(v, _sized('float', _size(v.type)), v.at)

    def _needed(self) -> set[_Reader]:
        """The names and the loops that the result uses, directly or through others, and the result itself. A name used
        needs every value given to it, and so each loop giving it one. A name read only for its own next value, as in
        `total = total + x`, isn't used."""
        needed: set[_Reader] = set()
        waiting: list[_Reader] = [None]
        while waiting:
            reader = waiting.pop()
            if reader not in needed:
                needed.add(reader)
                waiting += self.reads.get(reader, ())
        return needed

    def unneeded(self) -> set[_Place]:
        """The statements giving a value only to what the result doesn't use, once compiled."""
        needed = self._needed()
        return {place for place, given in self.gives.items() if given not in needed}

    def _kept_in(self, statements: Sequence[ast.stmt]) -> list[ast.stmt]:
        """`statements` without those left out."""
        return [s for s in statements if (s.lineno, s.col_offset) not in self.left_out]

    def _giving(self, given: _Given, statement: ast.stmt) -> None:
        """Starts `statement`, which gives a value to the name bound at `given`, or is the loop `given`: the names
        compiled next are read for it."""
        self.reader = given
        self.reads.setdefault(given, set())
        self.gives[statement.lineno, statement.col_offset] = given

    def _feeding(self, results: Sequence[_Built]) -> set[int]:
        """The nodes `results` read, themselves included."""
        feeding = {result.node for result in results}
        for k in range(max(feeding), -1, -1):  # each is fed by earlier ones
            if k in feeding:
                feeding.update(self.nodes[k]['inputs'].values())
        return feeding

    def _used(self, results: Sequence[_Built]) -> tuple[list[Node], list[int]]:
        """The nodes `results` read, themselves included, and the index of each result there. Without a loop, a list's
        item that no read reaches leaves nodes unused."""
        places = {k: place for place, k in enumerate(sorted(self._feeding(results)))}
        kept: list[Node] = [
            {**self.nodes[k], 'inputs': {i: places[source] for i, source in self.nodes[k]['inputs'].items()}}
            for k in places
        ]
        return kept, [places[r.node] for r in results]

    def _sampled_and_read(self, nodes: list[Node]) -> tuple[set[int], set[str], bool]:
        """The input images `nodes` sample, by index, Designer's variables they read, and whether they hold a loop, a
        `while` node, through the function graphs they call too. Taken from the nodes kept, as an item left out samples
        and reads nothing (REVIEW.md SRV-400)."""
        samples: set[int] = set()
        variables: set[str] = set()
        loops = False
        for n in nodes:
            constant = n['constant']
            if n['definition'] in SAMPLES.values() and isinstance(constant, tuple):
                samples.add(int(constant[0]))
            elif n['definition'] == 'instance':
                sampled, read, looping = self._reached(str(constant))
                samples |= sampled
                variables |= read
                loops |= looping
            elif n['definition'] == 'while':
                loops = True
            elif isinstance(constant, str) and constant in VARIABLES:
                variables.add(constant)
        return samples, variables, loops

    def _statement(self, statement: ast.stmt, unread: str) -> None:
        """Compiles a statement that doesn't give the result: a loop, or a name bound. `unread` says what is wrong with
        one that gives a value."""
        if isinstance(statement, ast.For):
            self._loop(statement)
        elif isinstance(statement, ast.Expr) and not self._list_changed(statement):
            raise self._error(
                statement, '`%s` %s: bind it to a name (`name = value`)' % (self._text(statement), unread)
            )
        elif (
            isinstance(statement, ast.Assign)
            and len(statement.targets) == 1
            and isinstance(target := statement.targets[0], ast.Name)
        ):
            self._bind(statement, target)
        else:
            raise self._not_a_statement(statement)

    def _not_a_statement(self, statement: ast.stmt) -> ExpressionError:
        """`statement`, which the grammar doesn't have, naming what to write instead."""
        hint = STATEMENT_HINTS.get(type(statement))
        if changed := self._list_changed(statement):
            hint = LIST_KEPT % (changed, changed)
        elif isinstance(statement, ast.For) and self._list_named(statement.iter):
            named = self._text(statement.iter)
            hint = LIST_LOOPED % (named, named)
        elif isinstance(statement, ast.If):
            hint = 'write `name = value if %s else other`' % self._text(statement.test)
        elif (
            isinstance(statement, ast.AugAssign)
            and isinstance(statement.target, ast.Name)
            and type(statement.op) in ARITHMETIC
        ):
            name, value = self._text(statement.target), self._operand(statement.value)
            # only a name bound before the loop takes a new value: another needs a name of its own (REVIEW.md SRV-395)
            bound = self.before.get(name)
            given = name if bound and not bound.counts else 'name'
            hint = 'write `%s = %s %s %s`' % (given, name, ARITHMETIC[type(statement.op)][1], value)
        said = ' is not part of the grammar: ' + hint if hint else STATEMENT
        return self._error(statement, '`%s`%s' % (self._header(statement), said))

    def _list_changed(self, statement: ast.stmt) -> str | None:
        """The list `statement` would change, as `a[0] = x`, `a += [x]` and `a.append(x)` would `a`, or None."""
        changed: ast.expr | None = None
        if isinstance(statement, ast.Assign) and isinstance(statement.targets[0], ast.Subscript):
            changed = statement.targets[0].value
        elif isinstance(statement, ast.AugAssign):
            changed = statement.target.value if isinstance(statement.target, ast.Subscript) else statement.target
        elif isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call):
            called = statement.value.func
            changed = called.value if isinstance(called, ast.Attribute) else None
        return self._text(changed) if changed and self._list_named(changed) else None

    def _header(self, statement: ast.stmt) -> str:
        """`statement` as a message names it: its first line, and without its body."""
        if isinstance(statement, ast.For):
            return 'for %s in %s:' % (self._text(statement.target), self._text(statement.iter))
        if isinstance(statement, ast.If | ast.While):
            return '%s %s:' % ('if' if isinstance(statement, ast.If) else 'while', self._text(statement.test))
        return self._text(statement).split('\n')[0]

    def _statements(self) -> list[ast.stmt]:
        """The statements, parsed with each `$` and each `#` of a name read as `_`, so that columns stay those of the
        text. A `$` must start a variable's name, and a `#` followed by a letter starts an input value's name. Any
        other `#` starts a comment, left as it is."""
        read = []
        for number, line in enumerate(self.lines, 1):
            code = _code(line)
            for m in re.finditer(r'[$#]', code):  # each `#` here is followed by a letter
                if re.search(r'[\w$.]$', code[: m.start()]) or not re.match(r'[A-Za-z]', code[m.end() :]):
                    said = NO_VALUES if m.group() == '#' and self.defining is not None else SIGILS[m.group()]
                    raise ExpressionError('%s: %s' % (self._place(number, m.end()), said))
            read.append(re.sub(r'[$#]', '_', code) + line[len(code) :])
        try:
            return ast.parse('\n'.join(read)).body
        except SyntaxError as e:
            where = self._place(e.lineno or 1, e.offset or 1)
            hints = self._in_full(_code(e.text or '')), self._for_after(e), self._value_before(e, where)
            raise ExpressionError('%s: %s%s' % (where, e.msg, ''.join(hints))) from None

    def _in_full(self, text: str) -> str:
        """What the refusal of `text` adds when it calls a function by a name no expression can write: one starting with
        a digit, such as `3d_sdf_sphere(` or `library(3d_sdf_sphere,`, or one that holds brackets, the package's or the
        library's. The package's function graph comes first, which no expression can call, but in library(), which calls
        the library's. '' without one."""
        own = [f.rpartition('/')[2] for f in self.functions if not is_library(f)]
        odd = [re.escape(f) for f in (*own, *self.library) if not NAME.fullmatch(f)]
        names = '|'.join((*odd, DIGIT_FIRST))
        called = re.search(CALL_OF % names, text)
        found = called or re.search(UNQUOTED % names, text)
        if not found:
            return ''
        name = found[1]
        if called and name in own:
            return '; the package has a function graph %s, but %s' % (name, existing_name_refusal(name, True))
        return '; no expression can write the name `%s`: call it as library("%s", ...)' % (name, name)

    def _for_after(self, e: SyntaxError) -> str:
        """What the syntax error `e` adds when it is at a `for` that follows something on its line, such as `x = 0; for`,
        which Python doesn't take. '' elsewhere."""
        column = e.offset or 1
        at = (e.text or '')[column - 1 :]
        return ': a `for` starts a line of its own' if column > 1 and at.startswith('for ') else ''

    def _value_before(self, e: SyntaxError, where: str) -> str:
        """What the syntax error `e`, at `where`, adds for the first `#` and a letter on its line before its end, such
        as `#twice` in `f * 2  #twice`, with its place unless it is `where`: a comment written without its space,
        which parses as a name (REVIEW.md SRV-210). '' without one. The node's own input values, read on purpose, are
        passed over, as _refuse_a_leading_value passes them, and so is the line's comment (SRV-213)."""
        number = e.lineno or 1
        line = self.lines[number - 1] if number <= len(self.lines) else ''
        end = len(line) if (e.end_lineno or number) > number else (e.end_offset or e.offset or 1) - 1
        names = VALUE_NAME.finditer(_code(line))
        found = next((m for m in names if m.start() < end and m.group() not in self.types), None)
        if found is None:
            return ''
        at = self._place(number, found.start() + 1)
        return "; `%s`%s reads as an input value's name: %s" % (
            found.group(),
            '' if at == where else ', at %s,' % at,
            COMMENT,
        )

    def _refuse_a_leading_value(self, statements: list[ast.stmt]) -> None:
        """Refuses a statement of `statements` that starts with a `#` and a letter naming no input value of the node,
        such as `#done` or `#half-res` (LEADING). Before the others compile, so that no refusal of another line comes
        first (REVIEW.md SRV-210, SRV-215). A binding, `#x = 1`, is one too: _bind refuses only the node's own."""
        for s in statements:
            leading = VALUE_NAME.match(self._text(s))
            if leading and leading.group() not in self.types:
                lacking = 'which %s lacks' % self.owner if self.defining is None else 'and a function graph has none'
                raise self._error(s, LEADING % (leading.group(), lacking))
            if isinstance(s, ast.For):
                self._refuse_a_leading_value(s.body)

    def _bind(self, statement: ast.Assign, target: ast.Name) -> None:
        """`name = value`: a name bound, in a function holding a loop to a variable set to the value, unless it is a
        number or a list. Or, in a loop's body, a new value given to a name bound before the loop."""
        value = statement.value
        given = self.before.get(self._text(target))  # its text: `$pos` is read as `_pos`, a name of its own
        if given and not given.counts and isinstance(given.value, _Variable):  # _loop made a number's name one
            if isinstance(value, ast.List):
                now = with_article(given.value.type), self._where(given.target)
                raise self._error(value, LIST_GIVEN % (self._text(value), target.id, *now))
            self._giving(given.target, statement)
            self._set(given.value, self._kept_type(given, given.value.type, self._value(value)))
        else:
            self._refuse_a_name(target)
            self._giving(target, statement)
            held = self._items(value, target.id) if isinstance(value, ast.List) else self._value(value)
            self.bound[target.id] = bound = _Bound(held, target)
            if self.loops and isinstance(held, _Built):
                self._start(bound, held)

    def _refuse_a_name(self, target: ast.Name) -> None:
        """Refuses to bind `target` when it is bound already, or names something else."""
        name = target.id
        if self._is_variable(target):
            raise self._error(target, "`%s` is Designer's variable: it can't be bound" % self._text(target))
        if name in BOOLS or self._text(target) in self.constants:
            raise self._error(target, '`%s` is a constant: bind another name' % self._text(target))
        if self._is_value(target):  # the node's own: one it lacks is refused first (_refuse_a_leading_value)
            message = "`%s` is an input value of %s: it can't be bound"
            raise self._error(target, message % (self._text(target), self.owner))
        if name in self.bound:
            where = self._where(self.bound[name].target)
            if self.bound[name].counts:
                message = '`%s` counts the passes of the loop at %s: bind another name'
                raise self._error(target, message % (name, where))
            once = ''
            if isinstance(self.bound[name].value, _List):
                once = ', and a list takes no new value'
            elif name in self.passing:
                once = ', and a loop gives a new value only to one bound before it'
            raise self._error(target, '`%s` is bound already, at %s: a name is bound once%s' % (name, where, once))
        if name in self.types:
            what = 'an input' if self.defining else 'a graph input'
            raise self._error(target, '`%s` is %s: bind another name' % (name, what))

    def _start(self, bound: _Bound, value: _Built) -> _Variable:
        """Makes `bound` a variable, set to `value`."""
        bound.value = variable = self._kept(self._unique(bound.target.id), value)
        return variable

    def _unique(self, name: str) -> str:
        """The next name `name` of the function, numbered. The number tells it from the others, whose types may differ.
        The `.` tells it from every input: Designer makes one in an input's id a `_`."""
        self.numbered[name] = self.numbered.get(name, 0) + 1
        return '%s.%d' % (name, self.numbered[name])

    def _kept(self, name: str, value: _Built) -> _Variable:
        """The new variable `name`, set to `value`. A hash of its type and of the function's text ends its name, as
        Designer shares variables between the functions that run together: a function and the function graphs it calls,
        the functions of one node's parameters, and in an FX-Map those of a node and of the nodes below it. One name of
        two types there computed wrong values, or made sbscooker refuse the package (REVIEW.md SRV-405, SRV-408).
        - A function graph's identifier wouldn't do: the nodes keep the names when it is renamed (REVIEW.md SRV-404).
        - The type is there for one text built with inputs of other types.
        - Functions of one text and one type do share a name. It is harmless: each sets it before it reads it, and none
          runs in the middle of another, as a function graph the text calls would then run itself, which is refused,
          unless it was renamed between the two builds."""
        whose = hashlib.sha256(('%s %s' % (value.type, self.given)).encode()).hexdigest()[:OWN_HASH]
        variable = _Variable(value.type, '%s.%s' % (name, whose))
        self._set(variable, value)
        return variable

    def _set(self, variable: _Variable, value: _Built) -> None:
        """The next step: `variable` set to `value`. The steps after it read with get nodes of their own, as one keeps
        the value it read first, and no step shares a node with another. So a loop, whose nodes may feed nothing outside
        it, never does."""
        self.steps.append(self._added('set', value.type, {'value': value}, value.at, variable.name))
        self.gets = {}

    def _in_order(self, steps: Sequence[_Built]) -> _Built:
        """`steps` run in order, giving the last one's value."""
        whole = steps[0]
        for step in steps[1:]:
            whole = self._added('sequence', step.type, {'seqin': whole, 'seqlast': step}, step.at, None)
        return whole

    def _loop(self, node: ast.For) -> None:
        """`for i in range(N):` and its body: a while node, its `init` every step before it, its `cond` true once `i`
        is N, its cap N too. A name it gives a new value is a variable from before it, so a number there takes its type:
        int, or float when written with a decimal point."""
        self._giving(node, node)
        target, passes = self._passes(node)
        self._refuse_a_name(target)
        given = [n for s in ast.walk(node) if isinstance(s, ast.Assign) for n in s.targets if isinstance(n, ast.Name)]
        given.sort(key=lambda n: (n.lineno, n.col_offset))
        # a name's first place binds it, and the later ones give it new values (REVIEW.md SRV-396)
        self.passing |= {n.id: PER_PASS % (n.id, self._where(n)) for n in reversed(given) if n.id not in self.bound}
        for name in given:
            bound = self.bound.get(name.id)
            if bound and isinstance(number := bound.value, _Literal):
                bound.start = number
                self._start(bound, self._typed(number, 'int' if isinstance(number.value, int) else 'float'))
        self.passing[target.id] = COUNTER % (target.id, self._where(target), target.id)
        self.within.append(_Loop(node, target.id, passes))
        outside = self.before, self.bound
        self.before, self.bound = self.bound, dict(self.bound)
        zero, one, last = (_Literal(n, target) for n in (0, 1, passes))
        self.bound[target.id] = counter = _Bound(zero, target, counts=True)
        count = self._start(counter, self._typed(zero, 'int'))
        init, self.steps = self._in_order(self.steps), []
        for statement in self._kept_in(node.body):
            self._statement(statement, 'gives a value nothing reads')
            self.reads[self.gives[statement.lineno, statement.col_offset]].add(node)  # what it gives needs the loop
        if all(loop.passes for loop in self.within):  # else no pass gives a value
            for name_ in dict.fromkeys(n.id for n in (target, *given)):
                if name_ in self.bound:
                    self.ends[name_].append(_End(tuple(self.within), self.bound[name_]))
        self._keep_what_is_asked(node)
        self._set(count, self._apply('add', {'a': self._name(target), 'b': one}, target))
        body = self._in_order(self.steps)
        end = self._apply('gteq', {'a': self._name(target), 'b': last}, target)
        inputs = {'init': init, 'cond': end, 'loop': body}
        self.steps, self.gets = [self._added('while', body.type, inputs, target, passes)], {}
        self.before, self.bound = outside
        self.within.pop()

    def _keep_what_is_asked(self, node: ast.For) -> None:
        """The last steps of the body of the loop `node`, one for each value asked for at a pass of it: its variable takes
        the value when every counter is at that pass, and keeps what it holds at the others."""
        for (target, _, loop, passes), kept in self.at_passes:
            if loop == (node.lineno, node.col_offset):
                there = [
                    self._apply('eq', {'a': self._step(around.counter, target), 'b': _Literal(n, target)}, target)
                    for around, n in zip(self.within, passes, strict=True)
                ]
                paths = {'ifpath': self._step(target.id, target), 'elsepath': self._get(kept.name, kept.type, target)}
                condition = self._joined_by('and', there, target)
                self._set(kept, self._apply('ifelse', {'condition': condition, **paths}, target))

    def _passes(self, node: ast.For) -> tuple[ast.Name, int]:
        """The name counting the passes of the loop `node`, and their number."""
        target, call = node.target, node.iter
        if not (
            isinstance(target, ast.Name)
            and isinstance(call, ast.Call)
            and isinstance(call.func, ast.Name)
            and call.func.id == 'range'
        ):
            raise self._not_a_statement(node)
        if node.orelse:
            message = '`%s` has an `else`, which is not part of the grammar: write its lines after the loop'
            raise self._error(node, message % self._header(node))
        if len(call.args) != 1 or call.keywords:
            message = (
                '`%s`: range takes one number, the passes, and `%s` counts them from 0: compute another start or step '
                'from `%s` in the loop'
            )
            raise self._error(call, message % (self._text(call), target.id, target.id))
        count = self._whole(call.args[0])
        text = self._text(count.at)
        if isinstance(count, _Built):
            raise self._error(count.at, COMPUTED_PASSES % (text, with_article(count.type), text))
        if not isinstance(count.value, int) or count.value < 0:
            raise self._error(count.at, PASSES % text)
        if count.value > INT_MAX:
            message = "`%s` is above %d, the most passes Designer's `while` node holds"
            raise self._error(count.at, message % (text, INT_MAX))
        return target, count.value

    def _kept_type(self, bound: _Bound, type_: str, value: _Value) -> _Built:
        """`value`, given in a loop to the name `bound`, of the type `type_`: a number takes it, and another type is
        refused, a number with a decimal point given to an int included. The hint for a float given to an int is to
        start the name as a float: made an int, it would lose what each pass adds (REVIEW.md SRV-398)."""
        if isinstance(value, _Built):
            if value.type == type_:
                return value
            given, fix = value.type, self._hint(value, type_)
        elif _kind(type_) == 'int' and isinstance(value.value, float):
            given, fix = 'float', ''
        else:
            return self._typed(value, type_)
        if bound.start and given in FLOATS:
            fix = ': write it there as ' + self._start_as(bound.start, given)
        elif _kind(type_) == 'int' and given in FLOATS:
            fix = ': bind it there to ' + with_article(given)
        raise self._error(
            value.at,
            '`%s` gives `%s` %s, and it is %s from %s on%s'
            % (
                self._text(value.at),
                bound.target.id,
                with_article(given),
                with_article(type_),
                self._where(bound.target),
                fix,
            ),
        )

    def _start_as(self, number: _Literal, type_: str) -> str:
        """The number a name starts with, written as a `type_`, float to float4: 0 as 0.0, or float2(0.0, 0.0)."""
        return converted(repr(float(number.value)), 'float', type_)

    def _value(self, node: ast.expr) -> _Value:
        """What `node` gives: a node built, or a number that takes its type where it is used."""
        if isinstance(node, ast.Constant) and isinstance(node.value, bool):
            return self._node('const_bool', {}, node, node.value)
        if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
            return _Literal(node.value, node)
        if isinstance(node, ast.Name):
            return self._name(node)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return self._negated(node)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            return self._apply('not', {'a': self._value(node.operand)}, node)
        if isinstance(node, ast.BinOp) and type(node.op) in ARITHMETIC:
            return self._arithmetic(ARITHMETIC[type(node.op)][0], self._value(node.left), self._value(node.right), node)
        if isinstance(node, ast.Compare) and all(type(op) in COMPARISONS for op in node.ops):
            return self._compared(node)
        if isinstance(node, ast.BoolOp):
            definition = 'and' if isinstance(node.op, ast.And) else 'or'
            return self._joined_by(definition, [self._value(v) for v in node.values], node)
        if isinstance(node, ast.IfExp):
            path, condition, other = self._value(node.body), self._value(node.test), self._value(node.orelse)
            return self._apply('ifelse', {'condition': condition, 'ifpath': path, 'elsepath': other}, node)
        if isinstance(node, ast.Call):
            return self._call(node)
        if isinstance(node, ast.Attribute):
            return self._swizzle(node)
        if isinstance(node, ast.Subscript):
            return self._indexed(node)
        if isinstance(node, ast.List):
            raise self._error(node, LIST)
        hint = VALUE_HINTS.get(type(node), '')
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            hint = NAMED_FIRST % self._text(node)
        if isinstance(node, ast.BinOp) and type(node.op) in HINTS:
            # pow() takes its operands as arguments, and `/` binds them: `i + j / n` divides j alone (REVIEW.md SRV-419)
            written = self._operand if isinstance(node.op, ast.FloorDiv) else self._text
            hint = HINTS[type(node.op)].format(written(node.left), written(node.right))
        raise self._error(node, '`%s` is not part of the grammar%s' % (self._text(node), hint))

    def _joined_by(self, definition: str, values: Sequence[_Value], at: ast.expr) -> _Value:
        """`values`, bools, joined two by two from the left by `definition`, `and` or `or`."""
        whole = values[0]
        for v in values[1:]:
            whole = self._apply(definition, {'a': whole, 'b': v}, at)
        return whole

    def _name(self, node: ast.Name) -> _Value:
        """A variable, an input value of the node, true or false, a name bound before, or a graph input."""
        if self._is_variable(node):
            name = self._text(node)
            refusal = variable_refusal(name, self.kind)
            if refusal:
                raise self._error(node, refusal)
            if name not in VARIABLES:
                raise self._error(
                    node, 'unknown variable `%s`; the variables are %s' % (name, ', '.join(sorted(VARIABLES)))
                )
            return self._get(name, VARIABLES[name], node)
        if self._is_value(node):
            name = self._text(node)
            if self.defining is not None and name not in self.constants:
                raise self._error(node, NONE_HERE % name)
            if name not in self.types:
                values = self._inputs_listed('#')
                listed = (
                    '; its input values are %s' % ', '.join(values)
                    if values
                    else ", nor any other: connect a value into it first (apply_edits' connect to input %r)" % name
                )
                raise self._error(
                    node, '%s has no input value `%s`%s%s' % (self.owner, name, listed, self._constants_listed())
                )
            return self._input(node, name)
        if node.id in BOOLS:
            return self._node('const_bool', {}, node, BOOLS[node.id])
        if node.id in self.bound:
            bound = self.bound[node.id]
            self.reads[self.reader].add(bound.target)
            if isinstance(bound.value, _Variable):
                return self._get(bound.value.name, bound.value.type, node)
            if isinstance(bound.value, _List):
                count = len(bound.value.items)
                held = '%d item%s' % (count, '' if count == 1 else 's')
                raise self._error(node, LIST_NAMED % (node.id, held, node.id, node.id))
            return dataclasses.replace(bound.value, at=node)
        if node.id in self.types:
            return self._input(node, node.id)
        if node.id in self.passing:
            raise self._error(node, self.passing[node.id])
        graph_inputs = self._inputs_listed('')
        whose = (
            ('its inputs are', 'it has no inputs')
            if self.defining
            else ('the graph inputs are', 'the graph has no inputs')
        )
        listed = '; %s %s' % (whose[0], ', '.join(graph_inputs)) if graph_inputs else '; ' + whose[1]
        raise self._error(node, 'unknown name `%s`%s%s' % (node.id, listed, self._constants_listed()))

    def _inputs_listed(self, mark: str) -> list[str]:
        """The input values (`mark` '#') or the graph inputs ('') that a refusal lists, not the constants declared."""
        return sorted(i for i in self.inputs if i.startswith('#') == bool(mark))

    def _constants_listed(self) -> str:
        """What a refusal listing the inputs adds: the constants declared, which are none (REVIEW.md SRV-460)."""
        return '; the constants are ' + ', '.join(sorted(self.constants)) if self.constants else ''

    def _items(self, node: ast.List, name: str | None = None) -> _List:
        """`[a, b, ...]`: its items, each built, of one type. A number takes the type of the items that aren't. When all
        are numbers, they are ints if all are whole, and floats otherwise. `name` is the one the list is bound to: in a
        function holding a loop, each of its items computed is then a variable."""
        if not node.elts:
            raise self._error(node, '`[]` is empty: a list holds one item or more')
        variable = self._unique(name) if name and self.loops else None
        items: list[_Literal | _Built | _Variable] = []
        first: _Built | None = None  # the first that isn't a number
        for k, element in enumerate(node.elts):
            if isinstance(element, ast.List | ast.Tuple):
                raise self._error(element, IN_A_LIST % self._text(element))
            item = self._value(element)
            if isinstance(item, _Built):
                first = first or item
                if item.type != first.type:
                    said = '`%s` is %s, and `%s` %s, where the items of a list are of one type%s'
                    whats = self._text(item.at), with_article(item.type), self._text(first.at), with_article(first.type)
                    raise self._error(item.at, said % (*whats, self._mixed(first, item)))
            if variable and isinstance(item, _Built) and not self._is_constant(item):
                items.append(self._kept('%s.%d' % (variable, k), item))
            else:
                items.append(item)
        numbers = [item for item in items if isinstance(item, _Literal)]
        type_ = first.type if first else 'int' if all(isinstance(n.value, int) for n in numbers) else 'float'
        for n in numbers:
            if first is None and type_ == 'int' and n.value < 0:
                message = '`%s` is a negative int%s: write %s, and the items are floats'
                raise self._error(n.at, message % (self._text(n.at), WRONGLY, float(n.value)))
        built = [self._typed(item, type_, first) if isinstance(item, _Literal) else item for item in items]
        return _List(tuple(built))

    def _is_constant(self, v: _Built) -> bool:
        return self.nodes[v.node]['definition'].startswith('const_')

    def _list_named(self, node: ast.expr) -> _List | None:
        """The list the name `node` is bound to, or None."""
        bound = self.bound.get(self._text(node))  # its text: `$a` is read as `_a`, a name of its own
        return bound.value if bound and isinstance(bound.value, _List) else None

    def _list(self, node: ast.expr) -> _List | _Value:
        """The list `node` names or writes, or the value of anything else, which the caller refuses."""
        if isinstance(node, ast.List):
            return self._items(node)
        named = self._list_named(node)
        if named is None:
            return self._value(node)
        self.reads[self.reader].add(self.bound[self._text(node)].target)
        return named

    def _counted(self, node: ast.Call) -> _Literal:
        """`len(a_list)`: a number, known as the expression compiles."""
        [argument] = node.args
        held = self._list(argument)
        if isinstance(held, _List):
            return _Literal(len(held.items), node)
        text = self._text(argument)
        vector = isinstance(held, _Built) and held.type in FLOATS[1:]
        fix = ": a vector's length is length(%s)" % text if vector else ''
        raise self._error(argument, '`%s` is %s, and len counts the items of a list%s' % (text, _described(held), fix))

    def _indexed(self, node: ast.Subscript) -> _Built:
        """`points[i]`: the item a tree of ifelse nodes picks (_picked), or the item itself when the index is a number,
        which must be one of the list's."""
        held, text = self._list(node.value), self._text(node.value)
        if not isinstance(held, _List):
            fix = ''
            if isinstance(held, _Built) and held.type in NUMBERS and _size(held.type) > 1:
                fix = ': a swizzle reads a component, `%s` the first' % converted(text, held.type, _kind(held.type))
            message = '`%s` is %s, and `%s` reads an item of a list%s'
            raise self._error(node.value, message % (text, _described(held), self._text(node), fix))
        if isinstance(node.slice, ast.Slice | ast.Tuple):
            raise self._error(
                node.slice, '`%s` is not part of the grammar: an index is one int' % self._text(node.slice)
            )
        items = held.items
        index = self._whole(node.slice)
        if isinstance(index, _Built):
            self._accepts(index, ('int',), node)
            return self._picked(index, items, 0, node)
        if not isinstance(index.value, int) or not 0 <= index.value < len(items):
            raise self._error(index.at, NO_INDEX % (self._text(index.at), text, len(items) - 1))
        return self._item(items[index.value], node)

    def _picked(self, index: _Built, items: Sequence[_Built | _Variable], first: int, at: ast.expr) -> _Built:
        """The item of `items` at `index`, or the nearest one: `items` are those of a list from its item `first` on."""
        if len(items) == 1:
            return self._item(items[0], at)
        half = len(items) // 2
        below = self._apply('lr', {'a': index, 'b': _Literal(first + half, at)}, at)
        low, high = self._picked(index, items[:half], first, at), self._picked(index, items[half:], first + half, at)
        return self._apply('ifelse', {'condition': below, 'ifpath': low, 'elsepath': high}, at)

    def _item(self, item: _Built | _Variable, at: ast.expr) -> _Built:
        """`item`, read once: a variable's get node, a constant built again in a function holding a loop, where no step
        shares a node with another, or its one node."""
        if isinstance(item, _Variable):
            return self._get(item.name, item.type, at)
        if self.loops and self._is_constant(item):
            node = self.nodes[item.node]
            return self._added(node['definition'], node['type'], {}, at, node['constant'])
        return dataclasses.replace(item, at=at)

    def _input(self, node: ast.Name, name: str) -> _Built:
        """The graph input or input value (`#name`) `name` of `inputs`, read with the get_* node of its type."""
        type_ = self.types[name]
        if type_ not in READABLE:
            what = 'input value' if name.startswith('#') else 'input' if self.defining else 'graph input'
            raise self._error(node, "%s `%s` has type %s, which a function can't read" % (what, name, type_))
        if name in self.saved:
            return self._get(self.saved[name].name, type_, node)
        return self._get(name, type_, node)

    def _get(self, name: str, type_: str, at: ast.expr) -> _Built:
        if name not in self.gets:
            self.gets[name] = self._node(getter_of(type_), {}, at, name)
        return dataclasses.replace(self.gets[name], at=at)

    def _negated(self, node: ast.UnaryOp) -> _Value:
        """`-x`: a number negated, or a neg node of a float to float4. An int is refused, as Designer computes negative
        ints wrongly."""
        v = self._value(node.operand)
        if isinstance(v, _Literal):
            return _Literal(-v.value, node)
        if _kind(v.type) == 'int':
            message = '`%s` makes negative ints%s: write -%s' % (self._text(node), WRONGLY, self._as_float(v))
            raise self._error(node, message + truncated('int', 'float', self.nodes))
        self._accepts(v, FLOATS, node)
        return self._apply('neg', {'a': v}, node)

    def _arithmetic(self, definition: str, a: _Value, b: _Value, at: ast.expr) -> _Built:
        """`a` and `b` added, subtracted, multiplied, divided or taken modulo. A float or a number times a float vector
        multiplies it (mulscalar). In + - /, a float with a float vector is made a vector of its own, and a number
        takes the vector's type."""
        pair = _scalar_and_vector(a, b)
        if pair:
            scalar, vector = pair
            if definition == 'mul':
                return self._apply('mulscalar', {'a': vector, 'scalar': scalar}, at)
            if isinstance(scalar, _Built) and definition != 'mod':
                wide = self._broadcast(scalar, _size(vector.type))
                a, b = (wide, b) if scalar is a else (a, wide)
        return self._apply(definition, {'a': a, 'b': b}, at)

    def _whole(self, node: ast.expr) -> _Value:
        """The value of `node`, a range's number or an index, where FOLDED's operations of whole numbers and lengths give
        a number known as the expression compiles. Anywhere else `2 * 8` is a float (REVIEW.md SRV-399, SRV-402)."""
        if not (isinstance(node, ast.BinOp) and type(node.op) in {*ARITHMETIC, *FOLDED}):
            return self._value(node)
        a, b = self._whole(node.left), self._whole(node.right)
        whole = [v.value for v in (a, b) if isinstance(v, _Literal) and isinstance(v.value, int)]
        if type(node.op) in FOLDED and len(whole) == 2:
            try:
                return _Literal(FOLDED[type(node.op)](*whole), node)
            except ZeroDivisionError:
                raise self._error(node, '`%s` divides by 0' % self._text(node)) from None
        if type(node.op) not in ARITHMETIC:
            return self._value(node)  # `//` of anything else, which it refuses
        return self._arithmetic(ARITHMETIC[type(node.op)][0], a, b, node)

    def _compared(self, node: ast.Compare) -> _Built:
        operands = [node.left, *node.comparators]
        if len(node.ops) > 1:
            pairs = [
                '(%s %s %s)' % (self._text(operands[k]), COMPARISONS[type(op)][1], self._text(operands[k + 1]))
                for k, op in enumerate(node.ops)
            ]
            raise self._error(node, '`%s` chains comparisons: write %s' % (self._text(node), ' and '.join(pairs)))
        a, b = self._value(node.left), self._value(node.comparators[0])
        return self._apply(COMPARISONS[type(node.ops[0])][0], {'a': a, 'b': b}, node)

    def _call(self, node: ast.Call) -> _Value:
        if not isinstance(node.func, ast.Name) or self._is_variable(node.func) or self._is_value(node.func):
            text = self._text(node)
            raise self._error(node, '`%s` is not part of the grammar%s' % (text, self._in_full(text)))
        name = node.func.id
        for argument in node.args:
            if isinstance(argument, ast.Starred):
                raise self._error(argument, '`%s` is not part of the grammar' % self._text(argument))
        called = self._named_function(node)
        if called and is_library(called):
            return self._called(called, node, self._given(called, node))
        if name == LIBRARY:
            raise self._not_in_the_library(node)
        if not called and name not in FUNCTIONS:
            if refusal := shared_refusal(name, self.functions):
                raise self._error(node, refusal)
            # not the one being defined
            callable_ = sorted(f for f in self.functions if f != self.defining and not is_library(f))
            package = '; the package has %s' % ', '.join(callable_) if callable_ else ''
            said = 'unknown function `%s`; the functions are %s%s%s'
            raise self._error(node, said % (name, ', '.join(FUNCTIONS), package, self._for_unknown(name)))
        if node.keywords and name not in SAMPLES:
            raise self._error(node, '`%s` names an argument: arguments are given by position' % self._text(node))
        if called:
            return self._called(called, node, node.args)
        count = ARITY.get(name)
        if count is not None and len(node.args) != count:
            raise self._arity(name, node, count)
        if name in SAMPLES:
            return self._sample(name, node)
        if name == 'len':
            return self._counted(node)
        args = [self._value(a) for a in node.args]
        if name in NUMBERS:
            return self._vector(name, args, node)
        if name == 'atan2':  # atan2(y, x): Designer's atan2 reads y from its float2's second component
            for v in args:
                if isinstance(v, _Built):
                    self._accepts(v, SCALAR, node)
            y, x = args
            return self._apply('atan2', {'a': self._vector('float2', [x, y], node)}, node)
        if name == 'clamp':
            x, low, high = args
            return self._apply('min', {'a': self._apply('max', {'a': x, 'b': low}, node), 'b': high}, node)
        if name == 'length':
            return self._length(args[0], node)
        if name == 'normalize':
            return self._arithmetic('div', args[0], self._length(args[0], node), node)
        return self._apply(name, dict(zip(DEFINITIONS[name].inputs, args, strict=True)), node)

    def _named_function(self, node: ast.Call) -> str | None:
        """The function graph that the call `node` names, as `functions` has it: the package's, or else the library's,
        which library("name", ...) names whatever the package has, by its name or its definition. None for the grammar's
        own functions, and for a name that no function graph has, or several of the package's."""
        name = self._text(node.func)
        if name == LIBRARY:
            quoted = self._quoted_name(node) or ''
            return quoted if quoted in self.library.values() else self.library.get(quoted)
        if name in FUNCTIONS or shared_refusal(name, self.functions):
            return None
        return name if name in self.functions or name == self.defining else self.library.get(name)

    def _quoted_name(self, node: ast.Call) -> str | None:
        """The name in quotes that `node`, a call of library(), gives first; None without one."""
        first = node.args[0] if node.args else None
        return first.value if isinstance(first, ast.Constant) and isinstance(first.value, str) else None

    def _by_position(self, node: ast.Call) -> list[ast.expr]:
        """The arguments that `node` gives by position, the name that library() calls left out."""
        return node.args[self._text(node.func) == LIBRARY :]

    def _not_in_the_library(self, node: ast.Call) -> ExpressionError:
        """The refusal of `node`, a call of library() that names none of the library's functions."""
        name = self._quoted_name(node)
        if name is not None:
            unknown = "unknown function `%s` of Designer's library%s"
            return self._error(node, unknown % (name, self._for_unknown(name)))
        example = '`%s` names no function: write library("oneminus", ...), its name in quotes'
        return self._error(node, example % self._text(node))

    def _for_unknown(self, name: str) -> str:
        """What the refusal of a call of `name`, an unknown function, adds: the library's three functions of the nearest
        names, as a call writes each; the files that can't be read, which may hold it; and a script, which calls a function
        graph of another .sbs file."""
        cased = {f.lower(): f for f, definition in self.library.items() if not self.functions[definition].unread}
        nearest = [cased[f] for f in difflib.get_close_matches(name.lower(), cased, cutoff=0)]
        written = [f if called_bare(f, self.functions, self.defining) else 'library("%s", ...)' % f for f in nearest]
        said = ''
        if nearest:
            near = "; the nearest of the %d functions of Designer's library are %s"
            said = near % (len(cased), joined_with(written, 'and'))
        if files := unread_files(self.functions):
            said += "; files of Designer's library that can't be read: %s" % ', '.join(files)
        return said + BY_A_SCRIPT % 'call a function graph of another .sbs file'

    def _given(self, name: str, node: ast.Call) -> list[ast.expr | None]:
        """The arguments that `node`, a call of the library's function `name`, gives its inputs, in their order: by
        position, then by name. None for one left out, which only an optional one may be (Resource)."""
        resource, said = self.functions[name], name.rpartition('/')[2]
        if resource.unread:
            why = "`%s` calls %s, a function of Designer's library that can't be read: %s"
            raise self._error(node, why % (self._text(node), said, resource.unread))
        ids = list(resource.inputs)
        takes = _listed_inputs(resource)
        by_position = self._by_position(node)
        if len(by_position) > len(ids):
            raise self._arity(said, node, len(ids), takes)
        given: dict[str, ast.expr] = dict(zip(ids, by_position, strict=False))
        for k in node.keywords:
            if k.arg is None:
                raise self._error(node, '`%s` is not part of the grammar' % self._text(node))
            if k.arg not in ids:
                none = '%s, and `%s` names none of them, `%s`'
                raise self._error(node, none % (_takes(said, len(ids), takes), self._text(node), k.arg))
            if k.arg in given:
                raise self._error(node, '`%s` gives %s twice' % (self._text(node), k.arg))
            given[k.arg] = k.value
        missing = [i for i in ids if i not in given and i not in resource.optional]
        if missing:
            whats = _takes(said, len(ids), takes), self._text(node), joined_with(missing, 'and')
            raise self._error(node, '%s, and `%s` leaves out %s' % whats)
        return [given.get(i) for i in ids]

    def _save_the_overwritten(self, statements: Sequence[ast.stmt]) -> None:
        """Reads each graph input that `statements` name, and that a function they call writes a variable of its name,
        before anything else runs, into a variable of the function's own, which every use then reads. Read by the call's
        arguments or after it, the input would give another value, or none (the functions category,
        check_a_library_function_writes_a_graph_inputs_name). A function graph's own inputs keep theirs (the same check)."""
        if self.defining is not None:
            return
        nodes = [n for statement in statements for n in ast.walk(statement)]
        called = [f for n in nodes if isinstance(n, ast.Call) and (f := self._named_function(n))]
        written = {variable for f in called for variable in written_by(f, self.functions)}
        for n in nodes:
            if isinstance(n, ast.Name) and n.id in written and n.id in self.types and n.id not in self.saved:
                self.saved[n.id] = self._kept(self._unique(n.id), self._input(n, n.id))

    def _called(self, name: str, node: ast.Call, arguments: Sequence[ast.expr | None]) -> _Built:
        """A call of the function graph `name`, the package's or the library's: an instance node, fed on each input by
        the argument in its place, of that input's type, or by none for a None. Refused when it reaches the function
        graph being defined, when the graph has no output of one type, when the arguments don't match its inputs, or
        when it samples or reads, through the function graphs it calls too, what this function can't (REFUSED)."""
        said = name.rpartition('/')[2]
        through = self._through(name)
        if through:
            chain = 'calls %s itself' % said if len(through) == 1 else 'calls ' + ', which calls '.join(through)
            others = '' if len(through) == 1 else ', through others either'
            raise self._error(node, "`%s` %s: a function can't call itself%s" % (self._text(node), chain, others))
        resource = self.functions[name]
        if resource.output is None:
            raise self._error(
                node,
                '`%s` calls %s, which has no output node of one type: give it its function with set_function first'
                % (self._text(node), said),
            )
        if len(arguments) != len(resource.inputs):
            raise self._arity(name, node, len(resource.inputs), _listed_inputs(resource))
        samples, variables, _ = self._reached(name)
        if samples and not self.images:
            raise self._error(
                node,
                '`%s` calls %s, which samples input image %d, and %s'
                % (self._text(node), said, max(samples), ONLY_PROCESSORS),
            )
        for variable in sorted(variables):
            refusal = variable_refusal(variable, None) or variable_refusal(variable, self.kind)
            if refusal:
                raise self._error(
                    node, '`%s` calls %s, which reads `%s`, and %s' % (self._text(node), said, variable, refusal)
                )
        built: dict[str, _Built] = {}
        for (input_id, type_), argument in zip(resource.inputs.items(), arguments, strict=True):
            if argument is None:
                continue
            v = self._value(argument)
            if isinstance(v, _Literal):
                v = self._typed(v, type_)
            else:
                self._accepts(v, (type_,), node)
            built[input_id] = v
        return self._added('instance', resource.output, built, node, name)

    def _arity(self, name: str, node: ast.Call, count: int, inputs: str = '') -> ExpressionError:
        """`node`, a call of `name`, given another number of arguments than its `count`; `inputs` are a function
        graph's, which the message lists."""
        gives = '%s, and `%s` gives %d'
        return self._error(node, gives % (_takes(name, count, inputs), self._text(node), len(self._by_position(node))))

    def _through(self, name: str) -> list[str] | None:
        """The function graphs from `name` to the one being defined, each calling the next: [name] when it is that one;
        None when `name` doesn't reach it. A loop of calls that doesn't reach it ends the search."""
        seen: set[str] = set()

        def path(f: str) -> list[str] | None:
            if f == self.defining:
                return [f]
            if f in seen or f not in self.functions:
                return None
            seen.add(f)
            for callee in self.functions[f].calls:
                rest = path(callee)
                if rest:
                    return [f, *rest]
            return None

        return path(name) if self.defining is not None else None

    def _reached(self, name: str) -> tuple[set[int], set[str], bool]:
        """What a call of the function graph `name` samples, the input images' indices, the variables it reads, and
        whether it holds a loop: its own, and those of the function graphs it calls, directly or through others."""
        reached = called_by(name, self.functions)
        samples, variables = {i for r in reached for i in r.samples}, {v for r in reached for v in r.variables}
        return samples, variables, any(r.loops for r in reached)

    def _sample(self, name: str, node: ast.Call) -> _Built:
        """sample(index, pos) or sample_lum(index, pos), with filter= and wrap= by name: a samplecol or samplelum node,
        its __constant__ the input image's index and the mode. Refused in a parameter's function, which has no input
        images."""
        if not self.images:
            raise self._error(
                node,
                '`%s` samples an input image, and %s, or a function graph it calls'
                % (self._text(node), ONLY_PROCESSORS),
            )
        chosen: dict[str, int] = {}  # each argument's part of the mode
        for k in node.keywords:
            arg = k.arg or ''
            words = SAMPLE_MODES.get(arg)
            if words is None:
                raise self._error(
                    node,
                    '`%s` names the argument %s: %s takes filter= and wrap= by name'
                    % (self._text(node), k.arg or self._text(k), name),
                )
            value = k.value.value if isinstance(k.value, ast.Constant) else None
            if not isinstance(value, str) or value not in words:
                said = ' or '.join(repr(w) for w in words)
                raise self._error(k, '`%s`: %s is %s, written as such' % (self._text(k), k.arg, said))
            if arg in chosen:  # Python's parser takes one given twice (REVIEW.md SRV-200)
                raise self._error(
                    k, '`%s` gives %s a second time: give filter= and wrap= once each' % (self._text(k), arg)
                )
            chosen[arg] = words[value]
        index, pos = (self._value(a) for a in node.args)
        if isinstance(index, _Built):
            raise self._error(
                index.at,
                '`%s` is %s, where `%s` takes %s%s'
                % (self._text(index.at), with_article(index.type), self._text(node), INDEX, WHOLE),
            )
        if not isinstance(index.value, int) or index.value < 0:
            raise self._error(index.at, '`%s` must be %s here%s' % (self._text(index.at), INDEX, WHOLE))
        if index.value > INT_MAX:
            raise self._error(
                index.at,
                '`%s` is above %d, the largest index Designer holds: a larger one wraps around to a negative index'
                % (self._text(index.at), INT_MAX),
            )
        return self._apply(SAMPLES[name], {'pos': pos}, node, (index.value, sum(chosen.values())))

    def _length(self, v: _Value, at: ast.expr) -> _Built:
        return self._apply('sqrt', {'a': self._apply('dot', {'a': v, 'b': v}, at)}, at)

    def _vector(self, name: str, args: list[_Value], at: ast.expr) -> _Built:
        """float() to int4(): a cast of one value of that size, else a vector of components that add up to it."""
        kind, n = _kind(name), _size(name)
        if n == 1:
            [v] = args
            if isinstance(v, _Literal):
                return self._typed(v, name)
            self._accepts(v, ('int', 'float'), at)
            return self._cast(v, name, at)
        if len(args) == 1 and isinstance(v := args[0], _Built) and v.type in NUMBERS and _size(v.type) == n:
            return self._cast(v, name, at)
        for v in args:
            if isinstance(v, _Built) and _kind(v.type) != kind:
                fix = self._hint(v, _sized(kind, _size(v.type)))
                text = self._text(v.at)
                raise self._error(
                    v.at,
                    '`%s` is %s, where `%s` takes %s components%s'
                    % (text, with_article(v.type), self._text(at), kind, fix),
                )
        total = sum(_size(v.type) if isinstance(v, _Built) else 1 for v in args)
        if total != n:
            raise self._error(
                at, '%s takes components that add up to %d, and `%s` gives %d' % (name, n, self._text(at), total)
            )
        if all(isinstance(v, _Literal) for v in args):
            values = tuple(self._number(v, kind) for v in args if isinstance(v, _Literal))
            return self._node(_named('const_', name), {}, at, values)
        return self._joined([self._typed(v, kind) if isinstance(v, _Literal) else v for v in args], at)

    def _cast(self, v: _Built, name: str, at: ast.expr) -> _Built:
        """`v` as a `name` of its size: itself, or a tofloat* or toint* node."""
        return v if v.type == name else self._node(_named('to', name), {'value': v}, at)

    def _swizzle(self, node: ast.Attribute) -> _Built:
        letters = node.attr
        sets = [s for s in ('xyzw', 'rgba') if set(letters) <= set(s)]
        if not sets or len(letters) > 4:
            raise self._error(
                node, '`%s` is not a swizzle: write up to four of x, y, z, w, or of r, g, b, a' % self._text(node)
            )
        indices = tuple(sets[0].index(c) for c in letters)
        v = self._value(node.value)
        if isinstance(v, _Literal) or v.type not in NUMBERS or _size(v.type) == 1:
            raise self._error(
                node,
                "`%s`: `%s` is %s; a swizzle reads a vector's components"
                % (self._text(node), self._text(v.at), _described(v)),
            )
        if max(indices) >= _size(v.type):
            beyond = letters[indices.index(max(indices))]
            raise self._error(
                node,
                '`%s`: `%s` is %s, which has no %s'
                % (self._text(node), self._text(v.at), with_article(v.type), beyond),
            )
        return self._swizzled(v, indices, node)

    def _swizzled(self, v: _Built, indices: Sequence[int], at: ast.expr) -> _Built:
        """The components `indices` of the vector `v`."""
        kind = _kind(v.type)
        definition = _named('iswizzle' if kind == 'int' else 'swizzle', _sized(kind, len(indices)))
        return self._node(definition, {'vector': v}, at, indices[0] if len(indices) == 1 else tuple(indices))

    def _apply(
        self, definition: str, args: dict[str, _Value], at: ast.expr, constant: Constant | None = None
    ) -> _Built:
        """A node of `definition` fed by `args` ({input id: value}), holding `constant` if given. Its inputs listing
        several types take one type, as Designer settles them from the first connection (the functions category): the
        type of its values, or a float when all of them are numbers. Each number then takes the type its input needs."""
        d = DEFINITIONS[definition]
        for i, v in args.items():
            if isinstance(v, _Built):
                self._accepts(v, d.inputs[i], at)
        group = [i for i in args if len(d.inputs[i]) > 1]
        typed = [v for i in group if isinstance(v := args[i], _Built)]
        for v in typed[1:]:
            if v.type != typed[0].type:
                raise self._mix(at, typed[0], v)
        shared = typed[0].type if typed else 'float'
        built: dict[str, _Built] = {}
        for i, v in args.items():
            if isinstance(v, _Literal):
                need = shared if i in group else d.inputs[i][0]
                if need not in d.inputs[i]:
                    raise self._error(
                        v.at,
                        '`%s` is a number, where `%s` takes %s'
                        % (self._text(v.at), self._text(at), _listed(d.inputs[i])),
                    )
                v = self._typed(v, need, typed[0] if typed and i in group else None)
            built[i] = v
        return self._node(definition, built, at, constant)

    def _accepts(self, v: _Built, types: tuple[str, ...], at: ast.expr) -> None:
        """Refuses `v` unless its type is one of `types`, the hint a cast or a swizzle (_nearest)."""
        if v.type not in types:
            fix = self._hint(v, _nearest(types, v.type))
            raise self._error(
                v.at,
                '`%s` is %s, where `%s` takes %s%s'
                % (self._text(v.at), with_article(v.type), self._text(at), _listed(types), fix),
            )

    def _mix(self, at: ast.expr, a: _Built, b: _Built) -> ExpressionError:
        """`a` and `b` of two types where `at` needs one."""
        given = with_article(a.type), self._text(a.at), with_article(b.type), self._text(b.at)
        return self._error(at, '`%s` mixes %s (`%s`) and %s (`%s`)%s' % (self._text(at), *given, self._mixed(a, b)))

    def _mixed(self, a: _Built, b: _Built) -> str:
        """The hint for `a` and `b` of two types where one is needed. Whatever their order, it converts both to one
        type: a float if either is, the vector's size if the other is a scalar, else the smaller size. '' unless both
        are numbers."""
        if a.type not in NUMBERS or b.type not in NUMBERS:
            return ''
        sizes = (_size(a.type), _size(b.type))
        kind = 'float' if 'float' in (_kind(a.type), _kind(b.type)) else 'int'
        target = _sized(kind, max(sizes) if 1 in sizes else min(sizes))
        others = [v for v in (a, b) if v.type != target]
        fixes = ' and '.join(self._converted(v, target) for v in others)
        starts = ''.join(self._or_start(v, target) for v in others) if kind == 'float' else ''
        lost = ''.join(truncated(v.type, target, self.nodes) for v in others)  # one of them an int at most
        return ': write ' + fixes + starts + lost

    def _or_start(self, v: _Built, type_: str) -> str:
        """What else to write when `v` is a name a whole number started as an int, and `type_`, a float to float4, was
        meant: that number, there. '' when it isn't."""
        bound = self.bound.get(v.at.id) if isinstance(v.at, ast.Name) else None
        if bound is None or bound.start is None or v.type != 'int':
            return ''
        return ', or start `%s` as %s at %s' % (
            bound.target.id,
            self._start_as(bound.start, type_),
            self._where(bound.target),
        )

    def _hint(self, v: _Built, need: str | None) -> str:
        if need is None:
            return ''
        fix = self._converted(v, need)
        return ': write ' + fix + truncated(v.type, need, self.nodes) if fix else ''

    def _converted(self, v: _Built, need: str) -> str:
        """The expression of `v` written as a `need` (converted)."""
        return converted(self._text(v.at), v.type, need)

    def _typed(self, v: _Literal, need: str, like: _Built | None = None) -> _Built:
        """A constant node of `need` holding the number `v`, in each component."""
        value = self._number(v, _kind(need), like)
        return self._node(_named('const_', need), {}, v.at, value if _size(need) == 1 else (value,) * _size(need))

    def _number(self, v: _Literal, kind: str, like: _Built | None = None) -> int | float:
        """`v` as a number of `kind`; `like` is the value it takes its type from, for the message."""
        if kind == 'float':
            return float(v.value)
        if kind == 'int' and isinstance(v.value, int):
            if v.value > INT_MAX:  # as an index's and a range's: 4294967296 was stored as 0 (REVIEW.md SRV-422)
                message = '`%s` is above %d, the largest int Designer holds: a larger one wraps around to another int'
                raise self._error(v.at, message % (self._text(v.at), INT_MAX))
            if v.value >= 0:
                return v.value
            lost = truncated('int', 'float', self.nodes)
            fix = 'write ' + self._as_float(like) + lost if like else 'compute it in floats'
            raise self._error(v.at, '`%s` is a negative int%s: %s' % (self._text(v.at), WRONGLY, fix))
        hint = ''
        if kind == 'bool':
            hint = ': write true or false'
        elif kind == 'int' and like:
            hint = ', as `%s` is: write %s' % (self._text(like.at), self._as_float(like))
            hint += self._or_start(like, 'float') + truncated('int', 'float', self.nodes)
        elif kind == 'int':
            # a negative whole number is refused in turn, and any whole number changes a fraction's value (SRV-397)
            if v.value < 0 or not math.isfinite(v.value):
                hint = ': compute it in floats'
            elif v.value == int(v.value):
                hint = ': write it without a decimal point, such as `%d`' % v.value
        raise self._error(v.at, '`%s` must be %s here%s' % (self._text(v.at), with_article(kind), hint))

    def _as_float(self, v: _Built) -> str:
        """The int `v` written as a float of its size, such as float2(i2)."""
        return self._converted(v, _sized('float', _size(v.type)))

    def _broadcast(self, scalar: _Built, n: int) -> _Built:
        """A float2 to float4 of `scalar` in each component, sharing one vector2."""
        pair = self._joined([scalar, scalar], scalar.at)
        return pair if n == 2 else self._joined([pair, scalar] if n == 3 else [pair, pair], scalar.at)

    def _joined(self, parts: list[_Built], at: ast.expr) -> _Built:
        """A vector of `parts`, joined from the left: vector3(vector2(a, b), c)."""
        prefix = 'ivector' if _kind(parts[0].type) == 'int' else 'vector'
        whole = parts[0]
        for part in parts[1:]:
            size = _size(whole.type) + _size(part.type)
            inputs = {'componentsin': whole, 'componentslast': part}
            whole = self._node(_named(prefix, _sized(_kind(whole.type), size)), inputs, at)
        return whole

    def _node(
        self, definition: str, inputs: Mapping[str, _Built], at: ast.expr, constant: Constant | None = None
    ) -> _Built:
        """A node added: its type is its output's, or else that of its inputs listing several types."""
        d = DEFINITIONS[definition]
        type_ = d.output[0] if len(d.output) == 1 else next(v.type for i, v in inputs.items() if len(d.inputs[i]) > 1)
        return self._added(definition, type_, inputs, at, constant)

    def _added(
        self, definition: str, type_: str, inputs: Mapping[str, _Built], at: ast.expr, constant: Constant | None
    ) -> _Built:
        """A node of `definition` and of type `type_` added, fed by `inputs`."""
        self.nodes.append(
            {
                'definition': definition,
                'type': type_,
                'constant': constant,
                'inputs': {i: v.node for i, v in inputs.items()},
            }
        )
        return _Built(type_, len(self.nodes) - 1, at)

    def _is_variable(self, node: ast.Name) -> bool:
        """Whether the user wrote `node` with a `$`, read as `_` by the parser."""
        return self._text(node).startswith('$')

    def _is_value(self, node: ast.Name) -> bool:
        """Whether the user wrote `node` with a `#`, read as `_` by the parser: an input value of the node."""
        return self._text(node).startswith('#')

    def _text(self, node: ast.stmt | ast.expr | ast.keyword) -> str:
        return ast.get_source_segment(self.text, node) or ''

    def _operand(self, node: ast.expr) -> str:
        """`node` as a hint writes it beside an operator: in parentheses when it is itself computed by one."""
        text = self._text(node)
        return '(%s)' % text if isinstance(node, ast.BinOp | ast.IfExp | ast.BoolOp | ast.Compare) else text

    def _where(self, node: ast.stmt | ast.expr | ast.keyword) -> str:
        # col_offset counts bytes
        line = self.lines[node.lineno - 1]
        return self._place(node.lineno, len(line.encode()[: node.col_offset].decode(errors='replace')) + 1)

    def _place(self, line: int, column: int) -> str:
        """Where line `line`, column `column` of the text read is in the text given, its indent back."""
        line += len(self.constants)
        column += self.indent
        return 'line %d, column %d' % (line, column) if self.multiline else 'column %d' % column

    def _error(self, node: ast.stmt | ast.expr | ast.keyword, message: str) -> ExpressionError:
        return ExpressionError('%s: %s' % (self._where(node), message))
