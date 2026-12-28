"""An FX-Map's graph as a node list (ROADMAP item 115): pure Python, run on the server. describe_graph writes the graph
read from Designer as the list (written, listed), with the lines it gives before the list and the kept functions' nodes
it gives with list_nodes.

The list is JSON, `{"root": <id>, "nodes": {<id>: <node>}}`, each node named by its Designer id, `root` null when the
graph has none. A node holds:
- `type`: quadrant, switch, iterate or dot, by its definition (TYPES);
- its parameters away from their defaults, by Designer's ids, as constants. A float is written with the fewest digits
  giving back its 32 bits, a vector as a list. An enum's value is its id, `"patterntype": "disc"`. A Quadrant's
  `blendingmode` is the FX-Map's own name (BLENDING_MODES): Designer reads it with the compositing blend's enum, whose
  ids name other modes (the fx_maps checks, check_what_an_fx_maps_graph_holds). An int no id or name has stays the int;
- its children, each by the input it is under, by what that input does (CHILDREN), naming a node of the list. A child
  under several inputs, or under several parents, is named at each;
- `functions`: `{parameter: expression}`, each function as the text it was built from, kept in it, or else written as
  set_function's expression of the kind fxmap. Either is listed when it compiles back to the same nodes, and a line says
  so of a kept text that no longer does (function_shown.py). A kept text that the compiler refuses is listed all the
  same, to be corrected: the line gives the refusal, and list_nodes its nodes. Given back as listed, it is a function
  given unchanged, so it stays as Designer holds it (REVIEW.md SRV-411). A parameter with a function lists no value: the
  function computes it. A function no expression writes is KEPT, kept as Designer holds it: a line says why, and its
  nodes are listed with list_nodes (REVIEW.md SRV-304). So is one with a lost call (function_shown.LOST_CALL), whose
  line gives the text to give instead: the list given back as it is still builds nothing (SRV-447). A function
  with no output node drives nothing, so its parameter lists its value too. A function whose nodes would change, built
  again from its expression, gets a line saying how, as describe_graph says it of a node's function (REVIEW.md SRV-303,
  SRV-319).

The nodes are listed from the root down, each child after the node above it in its inputs' order, then the nodes the
root doesn't reach, in Designer's order.

set_fx_map reads such a list back (planned): it checks it, then works out what differs from the graph as the helpers
read it, before any change, so that the build only applies those differences:
- a node named by an existing node's id is kept; a new name, starting with a letter so that it is never one of
  Designer's ids, makes a node; a node the list leaves out is deleted;
- a parameter is set only where its value differs from the one listed, a parameter left out going back to its
  default unless the list gives it a function. Two nodes sharing one parameter set are listed with the same value: an
  agent changing one leaves the other's old value in the list, which, set too, would undo the change;
- a function given as listed is kept, as is one given KEPT, and only a changed or new one is compiled (by the tool,
  server_tools/fx_maps.py). One given `{"changes": [{"old": ..., "new": ...}]}` is its text with these changes made
  (function_changes.py). A function the list leaves out is deleted, and its parameter then set. Setting a
  parameter's value deletes its function in Designer (GUIDE.md, Functions: Exposing a parameter), so a parameter keeping
  its function takes no other value;
- each input whose child differs is set, and so is the root."""

import json
import math
import re
from collections.abc import Mapping
from typing import NamedTuple, TypedDict

from pydantic import TypeAdapter, ValidationError

from function_changes import Change, ChangeError, changed
from function_compiler import Resource, joined_with
from function_shown import LOST_CALL, Held, Shown, outdated_clause, shown
from function_text import float_text

# each node's type in the list, by its definition (the fx_maps checks: Designer 16 lists these four)
TYPES = {
    'sbs::fxmap::paramset': 'quadrant',
    'sbs::fxmap::markov2': 'switch',
    'sbs::fxmap::addnode': 'iterate',
    'sbs::fxmap::passthrough': 'dot',
}
# each type's children, by its inputs' ids: the names the user chose, 2026-12-02, and the Dot's one input
CHILDREN = {
    'quadrant': {'output0': 'top_left', 'output1': 'top_right', 'output2': 'bottom_left', 'output3': 'bottom_right'},
    'switch': {'output0': 'if_false', 'output1': 'if_true'},
    'iterate': {'output0': 'background', 'output1': 'repeated'},
    'dot': {'output': 'child'},
}
# a Quadrant's blendingmode, by the int Designer reads: the ids of sbs::fxmap::blendingmode, which set those ints (the
# fx_maps checks, check_what_an_fx_maps_graph_holds)
BLENDING_MODES = ('addsub', 'max', 'alphablend')
KEPT = {'kept': True}  # a function kept as Designer holds it, which set_function's expression can't write
# the lines on a node's parameter's function: why it is kept, what building it from its expression changes, and
# before its nodes
KEPT_LINE = '%s.%s: the nodes of its function are kept as Designer holds them, as %s.'
OUTDATED_LINE = '%s.%s: the text its function was built from %s'  # and function_shown.outdated_clause
LEFT = ' Given back as listed, the function is left as it is.'  # after it, for a text listed to be corrected
LOST_LINE = (  # after it, for a lost call, %s its text as the list would hold it
    ' The list below keeps the function as Designer holds it. Give it this text instead of {"kept": true}: %s'
)
CHANGED_LINE = '%s.%s: built from its expression, as set_fx_map builds a changed one, it %s.'
KEPT_NODES = "The nodes of %s.%s's function, as Designer holds them:"

type Value = bool | int | float | str | list[Value]  # a parameter's value, as the read and the list hold it
type Entry = Value | dict[str, str | dict[str, bool]]  # a node's type, a parameter, a child, or its functions


class FunctionRead(Held):
    """A function on a node's parameter, as the helpers read it, and each of its nodes' line, as describe_graph lists a
    function's."""

    lines: list[str]


class NodeRead(TypedDict):
    """A node of the FX-Map's graph, as the helpers read it: its definition; its parameters away from their defaults, as
    Designer holds them, an enum's as its int; the child under each input, by the input's id, in Designer's order; the
    functions on its parameters."""

    definition: str
    parameters: dict[str, Value]
    children: dict[str, str]
    functions: dict[str, FunctionRead]


class Read(TypedDict):
    """An FX-Map's graph, as the helpers read it: its root's id, None for none; its nodes by id, in Designer's order;
    the ids of each enum parameter the nodes list, by the int each sets, as its type gives them. blendingmode's type is
    the compositing blend's, whose ids _constant leaves for BLENDING_MODES."""

    root: str | None
    nodes: dict[str, NodeRead]
    enums: dict[str, dict[str, int]]


class FxMap(TypedDict):
    """The node list."""

    root: str | None
    nodes: dict[str, dict[str, Entry]]


class ParameterRead(TypedDict):
    """A parameter of one of the FX-Map's node types, as the helpers read it from the type's definition: Designer's
    type id; the get_* a function reads it with, None for none; its default, as Designer holds it; and its enum's ids
    by the int each sets, None for a parameter of no enum."""

    type: str
    getter: str | None
    default: Value
    enum: dict[str, int] | None


class Made(TypedDict):
    """A node the list makes: its name in the list, its definition, and its position in the FX-Map's graph."""

    name: str
    definition: str
    position: tuple[float, float]


class ValueSet(TypedDict):
    """A parameter set: its node, by its id or its new name; the value as the build sets it, an enum's by its int; None
    for its default."""

    node: str
    parameter: str
    value: Value | None


class FunctionSet(TypedDict):
    """A function made, replaced or deleted: its node, the node's definition, the parameter, set_function's expression
    of it, None to delete it, and the result's lines on what `changes` changed in its text, [] when none were given."""

    node: str
    definition: str
    parameter: str
    expression: str | None
    changed: list[str]


class LinkSet(TypedDict):
    """An input set: its node, the input's id, and the child put under it, None for none."""

    node: str
    input: str
    child: str | None


class Plan(TypedDict):
    """What set_fx_map changes (planned): the existing nodes the list keeps, the nodes it makes and those it deletes;
    the values, functions and inputs set, in the list's order; and the new root, None when it stays."""

    kept: list[str]
    made: list[Made]
    deleted: list[str]
    values: list[ValueSet]
    functions: list[FunctionSet]
    links: list[LinkSet]
    root: str | None


class ListError(ValueError):
    """A node list refused: the message says what is wrong, and where."""


# each type's definition, by its name in the list
DEFINITIONS = {name: definition for definition, name in TYPES.items()}
SHAPE = 'fx_map is {"root": <node name>, "nodes": {<name>: <node>}}'
COMPONENTS = {'float': 1, 'float2': 2, 'float3': 3, 'float4': 4}  # the float types' numbers of components
NEW_NAME = re.compile('[A-Za-z]')  # how a new node's name starts: Designer's ids are digits
SPACING = 160.0  # between two nodes the list makes, in graph units: a node is 96 wide


class Written(NamedTuple):
    """The node list written; the lines before it, one for each function it keeps, saying why, one for each whose nodes
    would change, built again from its expression, and one for each whose own text no longer compiles to its nodes; the
    nodes of each function kept, or listed as a text to be corrected, after a line naming it; and how each function is
    shown, by `<node>.<parameter>`."""

    fx_map: FxMap
    lines: list[str]
    kept_nodes: list[str]
    functions: dict[str, Shown]


def written(read: Read, inputs: Mapping[str, str], functions: Mapping[str, Resource]) -> Written:
    """The node list of the FX-Map's graph `read`, its functions written as set_function's expressions reading
    `inputs`, the graph's and the FX-Map node's input values ({id or #name: type}, as the compiler reads them), and
    calling the function graphs `functions`, the package's and the library's. A function of the kind fxmap samples the
    FX-Map node's input images (the fx_maps checks, check_what_an_fx_map_draws)."""
    lines: list[str] = []
    kept_nodes: list[str] = []
    found: dict[str, Shown] = {}
    nodes: dict[str, dict[str, Entry]] = {}
    for node_id in _walked(read):
        node = read['nodes'][node_id]
        type_ = TYPES.get(node['definition'], node['definition'])
        entry: dict[str, Entry] = {'type': type_}
        for pid, value in node['parameters'].items():
            entry[pid] = _constant(pid, value, read['enums'])
        names = CHILDREN.get(type_, {})
        for input_id, child in node['children'].items():
            entry[names.get(input_id, input_id)] = child
        texts: dict[str, str | dict[str, bool]] = {}
        for pid, fn in node['functions'].items():
            text, line, outdated = found['%s.%s' % (node_id, pid)] = shown(fn, inputs, functions, 'fxmap')
            if outdated is not None:
                left = LOST_LINE % json.dumps(text) if outdated == LOST_CALL else LEFT if outdated else ''
                lines.append(OUTDATED_LINE % (node_id, pid, outdated_clause(outdated, 'its nodes')) + left)
            texts[pid] = KEPT if text is None or outdated == LOST_CALL else text
            if text is None:
                lines.append(KEPT_LINE % (node_id, pid, line))
            elif line:
                lines.append(CHANGED_LINE % (node_id, pid, line))
            if text is None or outdated:  # the list doesn't say what its nodes compute
                kept_nodes.append('\n'.join([KEPT_NODES % (node_id, pid), *fn['lines']]) + '\n')
        if texts:
            entry['functions'] = texts
        nodes[node_id] = entry
    return Written({'root': read['root'], 'nodes': nodes}, lines, kept_nodes, found)


def listed(fx_map: FxMap) -> str:
    """The node list as JSON, each node on a line of its own."""
    nodes = ',\n'.join(
        '  %s: %s' % (json.dumps(node_id), json.dumps(entry)) for node_id, entry in fx_map['nodes'].items()
    )
    return '{"root": %s,\n "nodes": {\n%s\n }}' % (json.dumps(fx_map['root']), nodes)


def planned(given: object, listing: Written, types: Mapping[str, Mapping[str, ParameterRead]]) -> Plan:
    """What set_fx_map changes to make the FX-Map's graph match the node list `given`: the differences from the list
    written of the graph as read, `listing`, each type's parameters `types` by its definition (the module docstring).
    Raises ListError, naming what is wrong, on a list that isn't one, an unknown type, parameter or child, a child
    naming no node, a cycle, no root, or a value or function of another form, or one whose changes can't be made."""
    root, nodes = _shaped(given)
    current = listing.fx_map
    children = {
        name: _children_checked(name, entry, current['nodes'].get(name), nodes, types) for name, entry in nodes.items()
    }
    cycle = _cycle({name: list(under.values()) for name, under in children.items()})
    if cycle:
        raise ListError("the list holds a cycle, which an FX-Map can't draw: %s" % ' -> '.join(cycle))
    places = _placed(root, {name: list(under.values()) for name, under in children.items()})
    plan: Plan = {
        'kept': [name for name in nodes if name in current['nodes']],
        'made': [],
        'deleted': [name for name in current['nodes'] if name not in nodes],
        'values': [],
        'functions': [],
        'links': [],
        'root': None if root == current['root'] else root,
    }
    for name, entry in nodes.items():
        now = current['nodes'].get(name)
        before = now or {}
        type_ = str(entry['type'])
        definition = DEFINITIONS[type_]
        if now is None:
            plan['made'].append({'name': name, 'definition': definition, 'position': places[name]})
        _parameters_planned(plan, name, entry, before, definition, types[definition], listing.functions)
        for input_id, child_name in CHILDREN[type_].items():
            child = children[name].get(input_id)
            if child != before.get(child_name):
                plan['links'].append({'node': name, 'input': input_id, 'child': child})
    return plan


def _shaped(given: object) -> tuple[str, dict[str, Mapping[str, object]]]:
    """The root and the nodes of the list `given`, each node a dict with a type of TYPES. Raises ListError otherwise."""
    if not isinstance(given, dict) or set(given) != {'root', 'nodes'} or not isinstance(given['nodes'], dict):
        raise ListError(SHAPE)
    root: object = given['root']
    # its values as object, not the Any isinstance gives, so that the checks below narrow each one
    given_nodes: Mapping[str, object] = given['nodes']
    nodes: dict[str, Mapping[str, object]] = {}
    for name, entry in given_nodes.items():
        if not isinstance(entry, dict):
            raise ListError('%s: a node is an object, such as {"type": "quadrant"}, not %r' % (name, entry))
        type_: object = entry.get('type')
        if not isinstance(type_, str) or type_ not in DEFINITIONS:
            raise ListError('%s: its type, %r, is none of %s' % (name, type_, joined_with(list(DEFINITIONS), 'and')))
        nodes[name] = entry
    if root is None:
        raise ListError('fx_map has no root: name the node at the top of the FX-Map in "root"')
    return _named('the root', root, nodes), nodes


def _named(where: str, name: object, nodes: Mapping[str, object]) -> str:
    """`name`, which the list gives `where` for a node of the list `nodes`. Raises ListError when it names none: a
    number, as an id written unquoted, is told to be written as a string (REVIEW.md SRV-308)."""
    if isinstance(name, str) and name in nodes:
        return name
    if isinstance(name, (int, float)) and not isinstance(name, bool):
        raise ListError('%s is %s, a number: write a node\'s name as a string, "%s"' % (where, name, name))
    raise ListError('%s names %s, which is no node of the list' % (where, name))


def _children_checked(
    name: str,
    entry: Mapping[str, object],
    now: Mapping[str, Entry] | None,
    nodes: Mapping[str, object],
    types: Mapping[str, Mapping[str, ParameterRead]],
) -> dict[str, str]:
    """The children of the list's node `name`, its `entry`, by the inputs they are under. Raises ListError on a
    name that is neither an existing node's id (`now` its entry as listed) nor a new name, a type changed, a key that is
    no parameter or child of its type, or a child naming no node of the list `nodes`."""
    type_ = str(entry['type'])
    if now is None and not NEW_NAME.match(name):
        raise ListError(
            '%s is no node of this FX-Map: name an existing node by its id, and a new one by a name starting with a '
            'letter' % name
        )
    if now is not None and now['type'] != type_:
        raise ListError(
            '%s is a %s, and a node keeps its type: give a node of another type a new name' % (name, now['type'])
        )
    params, names = types[DEFINITIONS[type_]], list(CHILDREN[type_].values())
    for key in entry:
        if key not in ('type', 'functions', *params, *names):
            raise ListError(
                '%s: a %s has no parameter or child %s. Its parameters: %s. Its children: %s'
                % (name, type_, key, ', '.join(params) or 'none', ', '.join(names))
            )
    found = {}
    for input_id, child_name in CHILDREN[type_].items():
        child = entry.get(child_name)
        if child is not None:
            found[input_id] = _named('%s.%s' % (name, child_name), child, nodes)
    return found


def _cycle(children: Mapping[str, list[str]]) -> list[str] | None:
    """A cycle of the nodes `children` holds ({node: its children}), as the names along it, the first again at its end;
    None when there is none."""
    done: set[str] = set()

    def visit(name: str, path: list[str]) -> list[str] | None:
        if name in path:
            return [*path[path.index(name) :], name]
        if name in done:
            return None
        for child in children[name]:
            found = visit(child, [*path, name])
            if found:
                return found
        done.add(name)
        return None

    return next((found for name in children if (found := visit(name, []))), None)


def _placed(root: str, children: Mapping[str, list[str]]) -> dict[str, tuple[float, float]]:
    """A position for each node of the list: a row for each depth below the root, each child in a row below its parent;
    the nodes the root doesn't reach in the root's row."""
    order, depths = [root], {root: 0}
    for name in order:  # grows as it goes
        for child in children[name]:
            if child not in depths:
                order.append(child)
                depths[child] = depths[name] + 1
    rows: dict[int, int] = {}
    places = {}
    for name in [*order, *(n for n in children if n not in depths)]:
        depth = depths.get(name, 0)
        rows[depth] = rows.get(depth, -1) + 1
        places[name] = (SPACING * rows[depth], SPACING * depth)
    return places


def _parameters_planned(
    plan: Plan,
    name: str,
    entry: Mapping[str, object],
    now: Mapping[str, Entry],
    definition: str,
    params: Mapping[str, ParameterRead],
    found: Mapping[str, Shown],
) -> None:
    """Adds to `plan` the values and functions to set on the list's node `name`, its `entry`, to match it: `now` is its
    entry as listed, {} for a node it makes, `params` its type's parameters (the module docstring), and `found` how each
    function of the FX-Map is shown (Written.functions)."""
    given_functions = entry.get('functions', {})
    if not isinstance(given_functions, dict):
        raise ListError('%s: functions is {parameter: expression}, not %r' % (name, given_functions))
    functions: Mapping[str, object] = given_functions  # its values as object, as in _shaped
    held = now.get('functions', {})
    assert isinstance(held, dict)  # the list written gives a node's functions as a dict
    for pid, fn in functions.items():
        if pid not in params:
            raise ListError(
                '%s.%s: a %s has no such parameter. Its parameters: %s'
                % (name, pid, entry['type'], ', '.join(params) or 'none')
            )
        if not isinstance(fn, str) and fn != KEPT and not (isinstance(fn, dict) and set(fn) == {'changes'}):
            raise ListError(
                '%s.%s: a function is set_function\'s expression, a string, {"changes": [...]} or {"kept": true}, not %r'
                % (name, pid, fn)
            )
    for pid, param in params.items():
        where = '%s.%s' % (name, pid)
        fn, had = functions.get(pid), held.get(pid)
        lines: list[str] = []
        if isinstance(fn, dict) and fn != KEPT:
            fn, lines = _changed(where, found.get(where), fn['changes'])
        if fn == KEPT and had is None:
            raise ListError(
                '{"kept": true} keeps a function Designer holds, and %s has none: give an expression' % where
            )
        if (isinstance(fn, str) and fn != had) or (fn is None and had is not None):
            plan['functions'].append(
                {'node': name, 'definition': definition, 'parameter': pid, 'expression': fn, 'changed': lines}
            )
        enums = {pid: param['enum'] or {}}
        default = _constant(pid, param['default'], enums)
        listed_now = now.get(pid, default)
        given = _constant(pid, _value(where, pid, param, entry[pid]), enums) if pid in entry else default
        if isinstance(fn, str) and pid in entry:
            raise ListError('%s: its function computes it, so the list gives it no value' % where)
        if fn is not None:  # a function kept, made or replaced: its parameter's value isn't set
            if given != listed_now and pid in entry:
                raise ListError(
                    '%s keeps its function, and setting its value would delete it: give no value, or the one '
                    'describe_graph lists, or leave the function out to delete it' % where
                )
            continue
        if had is not None or given != listed_now:  # a function deleted leaves its parameter to be set
            value = None if pid not in entry else _set(where, pid, param, given)
            plan['values'].append({'node': name, 'parameter': pid, 'value': value})


def _changed(where: str, found: Shown | None, given: object) -> tuple[str, list[str]]:
    """The text of the function on `where`, shown as `found`, with the changes `given` made, and the result's lines on
    them (function_changes.changed). Raises ListError on changes of another form, or that can't be made."""
    try:
        return changed(where, found, TypeAdapter(list[Change]).validate_python(given))
    except ValidationError as e:
        raise ListError('%s: changes is a list of {"old": <text>, "new": <text>}, not %r' % (where, given)) from e
    except ChangeError as e:
        raise ListError(str(e)) from e


def _value(where: str, pid: str, param: ParameterRead, value: object) -> Value:
    """`value`, a value a JSON list holds: a number, a bool, a string, or a list of them. Raises ListError naming what
    the parameter takes otherwise."""
    if isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, list):
        items: list[Value] = [v for v in value if isinstance(v, (bool, int, float, str))]
        if len(items) == len(value):
            return items
    raise ListError(_wrong(where, pid, param, value))


def _set(where: str, pid: str, param: ParameterRead, value: Value) -> Value:
    """The value `value`, as the list holds it, as the build sets it (_converted). Raises ListError if it isn't of the
    parameter's type."""
    converted = _converted(pid, param, value)
    if converted is None:
        raise ListError(_wrong(where, pid, param, value))
    return converted


def _converted(pid: str, param: ParameterRead, value: Value) -> Value | None:
    """`value` as the build sets it: an enum's by its int, blendingmode's by the int its FX-Map name sets, a float's as
    a float. None when it isn't of the parameter's type."""
    if pid == 'blendingmode':
        return BLENDING_MODES.index(value) if isinstance(value, str) and value in BLENDING_MODES else None
    if param['enum'] is not None:
        return param['enum'].get(value) if isinstance(value, str) else None
    n = COMPONENTS.get(param['type'])
    if n:
        numbers = value if isinstance(value, list) else [value]
        floats: list[Value] = [float(v) for v in numbers if isinstance(v, (int, float)) and not isinstance(v, bool)]
        if (n > 1) == isinstance(value, list) and len(floats) == len(numbers) == n:
            return floats if n > 1 else floats[0]
        return None
    if param['type'] == 'int':
        return value if isinstance(value, int) and not isinstance(value, bool) else None
    return value if param['type'] == 'bool' and isinstance(value, bool) else None


def _wrong(where: str, pid: str, param: ParameterRead, value: object) -> str:
    """The refusal of `value` for the parameter `pid`, written `where`, saying what it takes."""
    n = COMPONENTS.get(param['type'])
    if pid == 'blendingmode':
        takes = 'one of %s' % joined_with(BLENDING_MODES, 'and')
    elif param['enum'] is not None:
        takes = 'one of %s' % joined_with(list(param['enum']), 'and')
    elif n:
        takes = 'a number' if n == 1 else 'a list of %d numbers' % n
    else:
        takes = {'int': 'a whole number', 'bool': 'true or false'}.get(
            param['type'], 'a value of type ' + param['type']
        )
    return '%s takes %s, not %r' % (where, takes, value)


def _walked(read: Read) -> list[str]:
    """The ids of `read`'s nodes, from the root down: each child after the node above it, in its inputs' order; then
    the nodes the root doesn't reach, in Designer's order."""
    order = [read['root']] if read['root'] is not None else []
    for node_id in order:  # grows as it goes
        for child in read['nodes'][node_id]['children'].values():
            if child not in order:  # once, also under several inputs of one parent
                order.append(child)
    return order + [node_id for node_id in read['nodes'] if node_id not in order]


def _constant(pid: str, value: Value, enums: Mapping[str, Mapping[str, int]]) -> Value:
    """Parameter `pid`'s value as the list holds it: an enum's by its id, blendingmode's by its FX-Map name, a float by
    the fewest digits giving back its 32 bits, in a vector too."""
    if isinstance(value, list):
        return [_constant(pid, v, enums) for v in value]
    if isinstance(value, float):
        return float(float_text(value)) if math.isfinite(value) else value
    if isinstance(value, int) and not isinstance(value, bool):
        if pid == 'blendingmode':
            return BLENDING_MODES[value] if 0 <= value < len(BLENDING_MODES) else value
        ids = {v: i for i, v in enums.get(pid, {}).items()}
        return ids.get(value, value)
    return value
