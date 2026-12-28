"""An FX-Map's graph: set_fx_map (ROADMAP item 115). A read in Designer gives the FX-Map's graph, each node type's
parameters, the graph's inputs, the FX-Map node's input values and the package's function graphs; the server checks the
node list against it and works out what differs (fx_map_list.planned), compiles each changed or new function
(function_compiler.py), then one undo step applies the differences (designer_helpers/fx_maps.py). What Designer does in
an FX-Map's graph: GUIDE.md, FX-Maps, and the docstring of designer_helpers/fx_maps.py."""

import json
from collections.abc import Mapping
from typing import Annotated, Literal, NamedTuple, TypedDict

from fx_map_list import (
    DEFINITIONS,
    FunctionSet,
    LinkSet,
    ListError,
    Made,
    ParameterRead,
    Plan,
    ValueSet,
    planned,
    written,
)
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from function_compiler import (
    FX_MAP as FX_MAP_ONLY_VARIABLES,
    Compiled,
    ExpressionError,
    Resource,
    compile_expression,
)
from library_functions import shared_variables

from .core import Graph, JsonObject, _edit, _sentence, _tool
from .discovery import _FxMapRead
from .functions import _callable, _End, _fed_refusal, _parameter_refusal, _read, _types, _unused

NOTHING = ' Nothing was changed.'


# the fx_maps checks that measured what WARNED says (tests/test_all_tools/fx_maps/checks.py): the code's link to the
# evidence, which the warnings leave out, as an agent can't see a check
type Check = Literal['check_what_each_parameters_function_returns', 'check_a_function_on_patterntype']


class Measured(NamedTuple):
    """What the fx_maps checks measured where a function on a parameter reads an FX-Map variable, the check that
    measured it, and what to give the parameter instead."""

    said: str
    check: Check
    instead: str = 'give it a value'


SAME = Measured('every copy and every node gets the same value', 'check_what_each_parameters_function_returns')
RANDOMINHERITED = {'randominherited': SAME}  # each type's
# the parameters where a function reading an FX-Map variable doesn't give each copy and each node its own value, by
# definition: what was measured there (designer_helpers/fx_maps.py, What each function returns; REVIEW.md SRV-311). The
# result warns of a changed or new function reading one of FX_MAP_VARIABLES there; the user, 2026-12-02: warn, not
# refuse. A loop's value and an input value's are lost on the same ones, and refused (functions.py's LOST_ON)
WARNED: dict[str, dict[str, Measured]] = {
    DEFINITIONS['quadrant']: {
        **RANDOMINHERITED,
        'patterntype': Measured(
            'it reads 0',
            'check_a_function_on_patterntype',
            'give it a value, or a function of graph inputs and numbers',
        ),
        'blendingmode': SAME,
        'imagepremul': SAME,
        'imagefiltering': SAME,
    },
    DEFINITIONS['switch']: RANDOMINHERITED,
    DEFINITIONS['iterate']: RANDOMINHERITED,
}
FX_MAP_VARIABLES = (*FX_MAP_ONLY_VARIABLES, '$pos')  # the variables measured on each parameter
WARNING = 'Warning: %s.%s reads `%s`, but there %s: %s.'


# What goes in set_fx_map's fx_map: the node list's form, then what its nodes do and what their functions read
FX_MAP = """\
The FX-Map's graph as a node list: {"root": <name>, "nodes": {<name>: <node>}}, each node named by its Designer id, as \
describe_graph lists it, or, for a new one, by a name starting with a letter. A node is an object:
- "type": quadrant, switch, iterate or dot;
- its children, each naming a node of the list, by the input it is under: a quadrant's top_left, top_right, \
bottom_left and bottom_right, each drawing in that quarter of its frame; a switch's if_false and if_true, drawn while \
its switch parameter is false, then true; an iterate's background and repeated, the node under repeated drawn \
numberadded times; a dot's child. A node under several inputs or parents is drawn under each;
- its parameters away from their defaults, by Designer's ids, as constants: a number, a list for a vector, true or \
false, an enum by its id. A quadrant's: opacity (float4), patterntype (null, image_entry, square, disc, paraboloid, \
bell, gaussian, thorn, pyramid, brick, gradation, waves, halfbell, ridgebell, crescent, capsule, cone, gradoffset, \
hemisphere), patternsize, frameoffset, branchoffset (float2), patternrotation, patternsuppl (float), blendingmode \
(addsub, max, alphablend), imageindex, imagepremul, imagefiltering (bilinearmipmaps, bilinear, nearest), randomseed, \
randominherited. A switch's: switch, randomseed, randominherited. An iterate's: numberadded, randomseed, \
randominherited;
- "functions": {parameter: set_function's expression, its loops and lists too}, computing that parameter, whose value \
is then left out; or {"changes": [{"old": ..., "new": ...}]}, set_function's changes; or \
{"kept": true} for one describe_graph lists so, kept as Designer holds it. One that lost a call takes the text its line \
gives instead, which calls what has that name now.
A function reads, as measured on a quadrant's opacity, a switch's switch and an iterate's numberadded:
- $depth: the quadrants above its node, 0 at the root; a switch and an iterate add none. $depthpow2: 1 / 2^$depth;
- $number: the copy of the nearest iterate above, 0 to numberadded - 1, and 0 below none. An iterate's own function \
reads the copy of the iterate above it;
- $pos: the centre of its node's frame, 0 to 1, y from the top: (0.5, 0.5) at the root and in each copy, a quarter's \
centre at depth 1;
- the graph's inputs, the FX-Map node's input values by #name, and, on a quadrant's opacity, the other variables as a \
Pixel Processor's function reads them. sample(0, pos) reads the FX-Map node's inputpattern, also in a function graph \
the function calls.
A function choosing between two values gives each copy its own $number, and each node its own $depth, $depthpow2 and \
$pos, as measured on every parameter of the three types, but on two sets of parameters. On a quadrant's patterntype, \
those four read 0; the other variables weren't measured there. On its blendingmode, imagepremul, imagefiltering and \
randominherited, and a switch's and an iterate's randominherited, every copy and every node gets the same value. A \
changed or new function reading one of the four there is built, and the result warns of it. On both sets a loop, its \
own or a called function graph's, or an input value gives no value, and is refused. A randomseed function choosing \
between seeds by $number gave each copy its own seed; int($number), a seed per copy, is unsettled. patternsize is \
the pattern's width and height, as fractions of its frame (the whole image, its \
width and height halved by each quadrant above), and frameoffset moves it from the frame's centre, by fractions of \
the whole image at any depth, y down. In a colour FX-Map (the FX-Map node's colorswitch on), a pattern \
draws each channel of its opacity times its fourth, its alpha. In a grey one, a stored opacity draws the mean of its \
first three components, and one from a function its fourth. blendingmode: addsub adds each pattern's colour times \
its alpha (in grey, the value it draws) to what is drawn below it, and in colour its alpha goes over what is drawn; \
max and alphablend drew alike in every case measured: in colour, the pattern over what is drawn, by its alpha; in \
grey, the larger. The FX-Map node's hurst h, 1 as made, weights each pattern: one at $depth d draws h^d / (1 + h + \
... + h^D) of what its opacity gives, D being the greatest $depth of any quadrant reached from the root, drawn or not. \
So at 1 every pattern draws 1 / (D + 1). At 0 this doesn't hold: each drew in full."""


class _FxMapTarget(_FxMapRead):
    """What the read gives (fx_map_target, designer_helpers/fx_maps.py, which prints the same keys): the FX-Map's graph
    as describe_graph reads it, the address of the graph holding the FX-Map node, that node, what is connected into each
    of its input values, None for nothing, and each node type's parameters, by its definition."""

    graph: str
    node: str
    fed: dict[str, _End | None]
    types: dict[str, dict[str, ParameterRead]]


class _FunctionBuilt(TypedDict):
    """A function the build makes, replaces or deletes (designer_helpers/fx_maps.py): its node, by its id or its new
    name, the parameter, and its nodes compiled, None to delete it."""

    node: str
    parameter: str
    function: Compiled | None


class _FxPlan(TypedDict):
    """What the build applies (designer_helpers/fx_maps.py, which reads the same keys): the plan (fx_map_list.Plan),
    its functions compiled."""

    kept: list[str]
    made: list[Made]
    deleted: list[str]
    values: list[ValueSet]
    functions: list[_FunctionBuilt]
    links: list[LinkSet]
    root: str | None


def _refused(why: str) -> ToolError:
    """set_fx_map's refusal saying `why`, then that nothing was changed."""
    return ToolError(_sentence(why) + NOTHING)


def _compiled(
    change: FunctionSet, target: _FxMapTarget, inputs: Mapping[str, str], functions: Mapping[str, Resource]
) -> Compiled | None:
    """The function `change` sets, None when it deletes one, compiled with the kind fxmap: it reads `inputs`, the
    graph's and the FX-Map node's input values, and calls the function graphs `functions`, the package's and the
    library's, as the compiler takes them, and samples the FX-Map node's input images, as describe_graph compiles it
    back (fx_map_list.written). Raises ToolError when the compiler refuses it, when it gives another type than its
    parameter takes, when it holds a loop or reads an input value where that gives no value, or when an input value it
    reads has nothing connected, or another type."""
    pid, expression = change['parameter'], change['expression']
    if expression is None:
        return None
    where = '%s.%s' % (change['node'], pid)
    try:
        function = compile_expression(expression, inputs, functions, images=True, kind='fxmap')
    except ExpressionError as e:
        raise _refused('%s: %s' % (where, e)) from e
    definition = change['definition']
    if refusal := _parameter_refusal(where, definition, pid, target['types'][definition][pid], function):
        raise _refused(refusal)
    if refusal := _fed_refusal(target, function, processor=False):
        raise _refused('%s: %s' % (where, refusal))
    return function


def _warnings(change: FunctionSet, function: Compiled) -> list[str]:
    """The warnings on the changed or new function `function`: one for each variable of FX_MAP_VARIABLES it reads where
    WARNED says it doesn't give each copy and each node its own value, then the one naming what its result doesn't
    use."""
    node, pid = change['node'], change['parameter']
    lines = []
    if measured := WARNED.get(change['definition'], {}).get(pid):
        lines = [
            WARNING % (node, pid, variable, measured.said, measured.instead)
            for variable in function['variables']
            if variable in FX_MAP_VARIABLES
        ]
    return lines + _unused('%s.%s' % (node, pid), function)


@_tool(read_only=False, destructive=True, idempotent=False, open_world=False)
def set_fx_map(
    node_id: Annotated[str, Field(description='The FX-Map node, in the graph.')],
    fx_map: Annotated[JsonObject, Field(description=FX_MAP)],
    graph: Graph = None,
) -> str:
    """Make an FX-Map node's own graph match a node list, in place, in one undo step: the quadrants, switches and
    iterates that place and repeat its patterns. A node named by its Designer id is kept, and only what differs from
    the list is set: its parameters, its functions, its children, and the root. A new name makes a node, and a node the
    list leaves out is deleted. A parameter left out goes back to its default, unless the list gives it a function. A
    function given as describe_graph lists it is kept, and so is one given {"kept": true}. A changed or new one is
    compiled from its set_function expression, which is kept in the file as set_function keeps it, and a function left
    out is deleted. The nodes' positions are kept, and new nodes are laid out in a row for each depth below the root.
    Two nodes may share one parameter set, which no tool tells: a change of one may change the other, and the same list
    given again may undo the change, so start each change from describe_graph.

    To change an FX-Map, start from describe_graph(node_id=<the FX-Map node>), which lists its graph in this form: edit
    that list and give it back. A new FX-Map (apply_edits' add of fxmaps) holds one quadrant, its root, which a list of
    new names deletes unless it names its id.

    Nothing is changed when anything is wrong:
    - an unknown type, parameter or child, or a child naming no node of the list;
    - a cycle, or no root;
    - a value of another type;
    - a changed or new function the compiler refuses, one giving another type than its parameter takes, one reading an
      input value with nothing or another type connected, or a loop or an input value where it gives no value (fx_map
      lists those parameters);
    - {"kept": true} or {"changes": [...]} where no function is held, or a change set_function would refuse.

    The result counts the nodes kept, made and deleted, gives each new node's id, and says how many functions were
    built and how many deleted from the nodes that stay, with the comments made by hand in those and on the nodes
    deleted. A deleted node's functions aren't counted, as a node that stays may share them. It warns of each changed or
    new function reading $number, $depth, $depthpow2 or $pos on a parameter where that doesn't give each copy or node
    its own (fx_map lists them), naming the node, the parameter, the variable, what was measured and what to give
    instead. It gives the lines that `changes` changed in a function's text. It warns too of the names a function's
    result doesn't use, which get no nodes, as set_function does. A list of new names given to an existing FX-Map
    rebuilds it: its result keeps none."""
    target: _FxMapTarget = json.loads(_read('fx_map_target(%r, %r)' % (graph, node_id), 'FX_MAP_TARGET'))
    inputs, functions = _types(target['inputs']), _callable(target)
    try:
        plan: Plan = planned(fx_map, written(target, inputs, functions), target['types'])
    except ListError as e:
        raise _refused(str(e)) from e
    compiled: list[_FunctionBuilt] = []
    lines: list[str] = []
    for change in plan['functions']:
        function = _compiled(change, target, inputs, functions)
        compiled.append({'node': change['node'], 'parameter': change['parameter'], 'function': function})
        lines += change['changed']
        if function is not None:
            shared = shared_variables(function, inputs, functions, None)
            lines += ['%s.%s: %s' % (change['node'], change['parameter'], line) for line in shared]
            lines += _warnings(change, function)
    built: _FxPlan = {**plan, 'functions': compiled}
    done = _edit('set_fx_map(%r, %r, %r)' % (graph, target, built), 'Claude: set FX-Map %s' % node_id).rstrip()
    return '\n'.join([done, *lines])
