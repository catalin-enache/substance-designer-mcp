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
from .functions import _callable, _End, _fed_refusal, _in_bits, _parameter_refusal, _read, _types, _unused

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
# result warns of a changed or new function reading one of FX_MAP_VARIABLES or rand(max) there; the user, 2026-12-02:
# warn, not refuse. A loop's value and an input value's are lost on the same ones, and refused (functions.py's LOST_ON)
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


# What goes in set_fx_map's fx_map: the node list's form, then what its nodes do and what their functions read. A session
# loads the tool whole, so what only a rarer list needs is in GUIDE.md, FX-Map node lists
FX_MAP = """\
{"root": <name>, "nodes": {<name>: <node>}}. A node there already is named by its Designer id. Give a new one a name \
starting with a letter. A node is an object:
- "type": quadrant, switch, iterate or dot;
- its children, each naming a node of the list, by the input it is under: a quadrant's top_left, top_right, \
bottom_left and bottom_right, each drawing in that quarter of its frame; a switch's if_false and if_true; an iterate's \
background and repeated, the one under repeated drawn numberadded times; a dot's child;
- its parameters away from their defaults: a number, a list, true or false, an enum by its id. A quadrant's: opacity \
(float4), patterntype (null, its default, which draws nothing, image_entry, square, disc, paraboloid, bell, gaussian, \
thorn, pyramid, brick, gradation, waves, halfbell, ridgebell, crescent, capsule, cone, gradoffset, hemisphere), \
patternsize, frameoffset, branchoffset (float2), patternrotation (float, in turns: 0.125 is 45 degrees), patternsuppl \
(float), blendingmode (addsub, max, alphablend), imageindex, imagepremul, imagefiltering (bilinearmipmaps, bilinear, \
nearest), randomseed, randominherited. A switch's: switch, randomseed, randominherited. An iterate's: numberadded, \
randomseed, randominherited;
- "functions": {parameter: f}, for parameters given no value above. f is set_function's expression, {"changes": [...]} \
as set_function takes them, or {"kept": true} for one that describe_graph lists so.
A node's frame is the whole image, its width and height halved by each quadrant above. patternsize is a fraction of \
the frame. frameoffset moves the pattern from the frame's centre, by fractions of the whole image, y down.
A function can read $number (the copy of the nearest iterate above, from 0), $depth (the quadrants above its node), \
$pos (the centre of its node's frame, 0 to 1, the same in every copy), the graph's inputs, and the FX-Map node's input \
values as #name. The first three don't vary on patterntype, where they read 0, nor on blendingmode, imagepremul, \
imagefiltering and randominherited. rand(max) draws anew in each copy, but gives 0 on those five, and follows the \
graph's random seed, with randominherited on, as made. It needs no randomseed. sample(0, pos) reads the FX-Map node's \
inputpattern, not its background.
In a colour FX-Map, opacity's fourth component, its alpha, multiplies the other three. In a grey one, an opacity given \
as a value draws the mean of its first three, one from a function its fourth. blendingmode: addsub adds the patterns \
up. max and alphablend drew alike: in grey the larger, in colour one over the other by its alpha.
With the FX-Map node's hurst at 1, as made, patterns get fainter the deeper the graph: each draws 1 / (D + 1) of its \
opacity, D being the most quadrants above any quadrant. At hurst 0 each draws in full."""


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
    """The warnings on the changed or new function `function`: one for each variable of FX_MAP_VARIABLES it reads, and
    one for a rand(max) it calls, where WARNED says that they don't give each copy and each node its own value. Then the
    one on what a seed's computes with the numbers' bits, and the one naming what its result doesn't use. A rand(max) of
    a function graph it calls isn't looked for."""
    node, pid = change['node'], change['parameter']
    where = '%s.%s' % (node, pid)
    lines = []
    if measured := WARNED.get(change['definition'], {}).get(pid):
        read = [variable for variable in function['variables'] if variable in FX_MAP_VARIABLES]
        if any(n['definition'] == 'rand' for n in function['nodes']):
            read.append('rand(max)')  # it is 0 there (check_where_rand_gives_0_in_an_fx_map)
        lines = [WARNING % (node, pid, name, measured.said, measured.instead) for name in read]
    return lines + _in_bits(where, change['definition'], pid, function) + _unused(where, function)


@_tool(read_only=False, destructive=True, idempotent=False, open_world=False)
def set_fx_map(
    node_id: Annotated[str, Field(description='The FX-Map node, in the graph.')],
    fx_map: Annotated[JsonObject, Field(description=FX_MAP)],
    graph: Graph = None,
) -> str:
    """Make an FX-Map node's own graph match a node list, in one undo step: the quadrants, switches and iterates that
    place and repeat its patterns. To change one, take the list that describe_graph(node_id=<the FX-Map node>) gives,
    edit it and give it back whole: a node the list leaves out is deleted, a function left out is deleted, and a
    parameter left out goes back to its default, unless the list gives it a function. Start each change from
    describe_graph again: two nodes may share their parameters, so that changing one changes the other. A new FX-Map
    holds one quadrant, its root. Nothing is changed when anything in the list is wrong, and the message says what. Read
    the warnings in the result: they name what a function reads where it doesn't give each copy its own value, what a
    seed's function gets wrong, and what its result doesn't use. What each parameter does, how patterns add up and the
    rare cases: get_guide('FX-Map node lists')."""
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
