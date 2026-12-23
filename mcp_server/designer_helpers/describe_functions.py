"""describe_graph of a function (describe_function): a node's, found as set_function finds it (_function_parameter),
with what feeds each input value it reads (_input_values); or a function graph of the package (_function_graph, which
open_graph opens too). And the line naming the package's function graphs in describe_graph of a graph
(_function_graphs_line).

A node's function on a $ parameter that isn't Absolute, which set_function would make Absolute, gets a line after the
first saying so (_inherited_read). On $outputsize and $format, the line also says what that changes: the function's
text, given back to set_function, computes something else.

For a function with nodes, unless node_ids picks some of them, describe_function prints FUNCTION_READ=<json>
(_function_read) between its first lines and its nodes: the nodes in the compiler's shape, and what compiling them back
needs, the text kept in the function included. A function graph with no nodes is described by its first two lines alone
(REVIEW.md HLP-364). The server shows the kept text when it compiles to the nodes, and under a line giving the reason
when the compiler refuses it. Else it writes the nodes as set_function's expression, and shows that text when it
compiles back to them. The nodes follow either text only when list_nodes asks for them, and stand alone when neither is
shown (server_tools/discovery.py, function_shown.py).

An FX-Map node named with no parameter is described by its own graph instead (_describe_fx_map, ROADMAP item 115):
FX_MAP_READ=<json> (_fx_map_read) between its first lines and the graph's nodes, which the server writes as a node list
(fx_map_list.py). The graph's nodes are read as describe_graph reads a graph's: their parameters, the nodes connected
into their inputs and the functions on their parameters, through the generic SDNode calls. SDSBSFxMapGraph and
SDSBSFxMapNode add no method of their own: sd's `sd/api/sbs/sdsbsfxmapgraph.py` and `sdsbsfxmapnode.py` define
`__init__` only. Each function's nodes come with their lines, as _function_node_line lists them, which the server shows
for the functions its list keeps, with list_nodes (REVIEW.md SRV-304)."""

from .core import (
    APIException,
    SDGraph,
    SDNode,
    SDPackage,
    SDProperty,
    SDPropertyCategory,
    SDSBSCompGraph,
    SDSBSCompNode,
    SDType,
    SDTypeEnum,
    Shown,
    TypedDict,
    _definition_id,
    _focused,
    _links_text,
    _more,
    _node_head,
    _nodes,
    _other_end,
    _output_nodes,
    _package_name,
    _type,
    cast,
    find_graph,
    fmt,
    node_kind,
)
from .edits import _absolute_on_set, _node
from .functions import (
    _INSTANCE,
    _called,
    _counted,
    _function_graph,
    _function_parameter,
    _functions_read,
    _input_values,
    _Kind,
    _output_types,
    _Resource,
    _resource,
    _shown,
    _target_of,
    _Typed,
    _typed,
)
from .graph_inputs import _driving_graph, _functions_of, _fx_map_graph, _graph_inputs, _has_output, _names_read
from .kept_text import _kept_text


class _NodeRead(TypedDict):
    """A function's node as the server reads it (function_compiler.Node): its definition without `sbs::function::`;
    its output's types, joined by commas; its __constant__ as Designer holds it (fmt's raw), an instance's the function
    graph it calls (_constant_read); the index of the node feeding each connected input."""

    definition: str
    type: str
    constant: Shown
    inputs: dict[str, int]


class _NodesRead(TypedDict):
    """A function's nodes as the server reads them (function_compiler.Function): the output node's type, the nodes in
    getNodes()' order, the output node's index, and the text it was built from when one is kept in it (kept_text.py).
    samples and variables are left empty: same_function compares the nodes alone."""

    type: str
    nodes: list[_NodeRead]
    output: int
    samples: list[int]
    variables: list[str]
    text: str | None


class _FunctionRead(TypedDict):
    """What describe_function prints after FUNCTION_READ= (server_tools/discovery.py reads the same keys)."""

    function: _NodesRead | None  # None when set_function can't set it back, `why` then saying why
    ids: list[str]  # each node's identifier
    why: str | None
    # what compile_expression takes, as set_function's own read gives it (_target_of, _resource_target)
    inputs: dict[str, _Typed]
    functions: dict[str, _Resource]
    kind: _Kind | None  # None for a function graph's


class _FxFunctionRead(TypedDict):
    """A function on a parameter of a node inside an FX-Map, as the server reads it (fx_map_list.FunctionRead)."""

    function: _NodesRead | None  # None when the server can't write it back, `why` then saying why
    ids: list[str]  # each node's identifier
    why: str | None
    lines: list[str]  # each node, as describe_graph lists a function's (_function_node_line)


class _FxNodeRead(TypedDict):
    """A node inside an FX-Map, as the server reads it (fx_map_list.NodeRead): its definition, its parameters away from
    their defaults, the node connected into each input, by the input's id, and the functions on its parameters."""

    definition: str
    parameters: dict[str, Shown]
    children: dict[str, str]
    functions: dict[str, _FxFunctionRead]


class _FxMapRead(TypedDict):
    """What describe_function prints after FX_MAP_READ= for an FX-Map node (server_tools/discovery.py reads the same
    keys): its graph's root, None for none, its nodes and the ids of each enum they list, by the int each sets; and what
    set_fx_map compiles its functions with: the graph's inputs, by id, the FX-Map node's input values, by #name, and the
    package's function graphs."""

    root: str | None
    nodes: dict[str, _FxNodeRead]
    enums: dict[str, dict[str, int]]
    inputs: dict[str, _Typed]
    functions: dict[str, _Resource]


# what a node's function is, by its _Kind
_FUNCTION_OF: dict[_Kind, str] = {
    'perpixel': "a Pixel Processor's function",
    'function': "a Value Processor's function",
    'parameter': "a parameter's function",
    'fxmap': 'a function of a node inside an FX-Map',
}
# what Designer does with a function on these $ parameters while they inherit, then once Absolute: measured on a
# uniform, RelativeToParent, and on a levels node, RelativeToInput ("designer facts",
# check_a_function_on_a_dollar_parameter)
_WHILE_INHERITED: dict[str, tuple[str, str]] = {
    '$outputsize': (
        'Designer reads this function as a log2 offset from the size it inherits',
        'gives log2 of the size',
    ),
    '$format': ('Designer ignores this function', 'takes effect'),
}


def describe_function(
    identifier: str | SDSBSCompGraph | None,
    node_id: str | None,
    parameter: str | None,
    function: str | None,
    node_ids: list[str] | None = None,
    limit: int = 400,
) -> None:
    """describe_graph of a function: the function graph `function` of the graph's package, or else the function of
    node node_id on `parameter` (default: a processor's own). Then its nodes (_function_node_line), only `node_ids`'
    when given, `limit` at most. An FX-Map node with no `parameter`: its graph (_describe_fx_map)."""
    g = find_graph(identifier)
    fx_graph = _fx_map_graph(_node(g, node_id)) if node_id and not (parameter or function) else None
    if fx_graph is not None:
        _describe_fx_map(g, str(node_id), fx_graph, node_ids, limit)
        return
    fg = _function_graph_read(g, function) if function else _node_function_read(g, node_id, parameter)
    if fg is None:
        return
    every = _nodes(fg)
    # no text with node_ids, which lists the nodes asked for, nor of a function with no nodes (REVIEW.md HLP-364)
    if not node_ids and every:
        import json

        print('FUNCTION_READ=' + json.dumps(_function_read(g, fg, node_id, parameter, function)))
    nodes = _focused(every, node_ids)
    for n in nodes[:limit]:
        print(_function_node_line(n))
    _more(nodes, limit)


def _describe_fx_map(
    g: SDSBSCompGraph, node_id: str, fx_graph: SDGraph, node_ids: list[str] | None, limit: int
) -> None:
    """describe_function of the FX-Map node node_id, its graph fx_graph: a line with its graph's node count and root;
    a line for each of the node's input values that its functions read, and what feeds it (_input_values_read); unless
    node_ids picks some of the nodes, FX_MAP_READ=<json> (_fx_map_read); then the nodes, only `node_ids`' when given,
    `limit` at most, as describe_graph lists a graph's."""
    inner, root = _nodes(fx_graph), _fx_map_root(fx_graph)
    held = 'root %s' % root if root else 'no root'
    node = _node(g, node_id)
    print('%s, an FX-Map, in graph %s: %s, %s' % (node_id, g.getIdentifier(), _counted(len(inner), 'node'), held))
    for line in sorted({line for n in inner for _, fg in _functions_of(n) for line in _input_values_read(fg, node)}):
        print(line)
    if not node_ids:
        import json

        print('FX_MAP_READ=' + json.dumps(_fx_map_read(g, node, inner, root)))
    nodes = _focused(inner, node_ids)
    for n in nodes[:limit]:
        print(_node_head(n) + _links_text(n))
    _more(nodes, limit)


def _fx_map_root(fx_graph: SDGraph) -> str | None:
    """The id of the root of an FX-Map's graph `fx_graph`, None for none."""
    roots = _output_nodes(fx_graph)
    return roots[0].getIdentifier() if roots else None


def _fx_map_read(g: SDSBSCompGraph, node: SDNode, inner: list[SDNode], root: str | None) -> _FxMapRead:
    """The graph of g's FX-Map `node`, its nodes `inner` and its root's id `root`, as the server writes it as a node
    list (_fx_node_read), with what its functions compile back with: g's inputs, `node`'s input values and the package's
    function graphs, as set_function's read gives them (_target_of). When the function graphs can't be read, no
    function's nodes are, and each says why."""
    pkg = g.getPackage()
    why = None
    try:
        functions = _functions_read(pkg)
    except (Exception, APIException) as e:  # as _function_read says it (REVIEW.md HLP-362)
        functions, why = {}, "what set_function compiles it with couldn't be read (%s)" % e
    enums: dict[str, dict[str, int]] = {}
    return {
        'root': root,
        'nodes': {n.getIdentifier(): _fx_node_read(n, pkg, enums, why) for n in inner},
        'enums': enums,
        'inputs': {p.getId(): _typed(p) for p in [*_graph_inputs(g), *_input_values(node)[0]]},
        'functions': functions,
    }


def _fx_node_read(n: SDNode, pkg: SDPackage, enums: dict[str, dict[str, int]], why: str | None) -> _FxNodeRead:
    """A node inside an FX-Map as the server reads it: the node connected into each of its inputs; each function on a
    parameter (_fx_function_read); and each parameter whose value counts, away from its default, as Designer holds
    it, an enum's ids added to `enums`. A parameter's value counts unless a function with an output node computes it."""
    read: _FxNodeRead = {'definition': _definition_id(n), 'parameters': {}, 'children': {}, 'functions': {}}
    for prop in n.getProperties(SDPropertyCategory.Input):
        pid = prop.getId()
        if prop.isConnectable():
            for c in n.getPropertyConnections(prop):
                read['children'][pid] = _other_end(c)[0].getIdentifier()
            continue
        driven = _driving_graph(n, prop)
        if driven is not None:
            read['functions'][pid] = _fx_function_read(driven, pkg, why)
            if _has_output(driven):
                continue
        value = fmt(n.getPropertyValue(prop), raw=True)
        if value == fmt(prop.getDefaultValue(), raw=True):
            continue
        read['parameters'][pid] = value
        if pid not in enums and (ids := _enum_ids(_type(prop))) is not None:
            enums[pid] = ids
    return read


def _enum_ids(ptype: SDType) -> dict[str, int] | None:
    """The ids of the enum type `ptype`, by the int each sets; None for a type of no enum."""
    from sd.api.sdvalueenum import SDValueEnum

    if not isinstance(ptype, SDTypeEnum):
        return None
    return {e.getId(): cast(SDValueEnum, e.getDefaultValue()).get() for e in ptype.getEnumerators()}


def _fx_function_read(fg: SDGraph, pkg: SDPackage, why: str | None) -> _FxFunctionRead:
    """The function fg on a parameter of a node inside an FX-Map, as the server writes it back: its nodes in the
    compiler's shape (_nodes_read), their identifiers and their lines (_function_node_line); with `why`, or without an
    output node, no nodes in the compiler's shape, and why."""
    nodes = _nodes(fg)
    function = None if why else _nodes_read(fg, nodes, pkg)
    return {
        'function': function,
        'ids': [k.getIdentifier() for k in nodes],
        'why': why or (None if function else 'it has no output node'),
        'lines': [_function_node_line(k) for k in nodes],
    }


def _function_graph_read(g: SDSBSCompGraph, function: str) -> SDGraph:
    """Prints the first lines of describe_function of the function graph `function` of g's package: its nodes and its
    output node, then its inputs. Returns it."""
    pkg = g.getPackage()
    fg: SDGraph = _function_graph(g, function)
    print('function graph %s of %s: %s' % (function, _package_name(pkg), _contents(fg)))
    print('inputs: %s' % (_inputs_shown(_resource(fg, pkg)['inputs']) or 'none'))
    return fg


def _node_function_read(g: SDSBSCompGraph, node_id: str | None, parameter: str | None) -> SDGraph | None:
    """Prints the first lines of describe_function of node node_id's function on `parameter`: its nodes and its output
    node, then the input values it reads. Returns it; None, saying so, when the parameter has none or an empty one, or
    when it can't be read. Any parameter's, also of a type set_function refuses to build (REVIEW.md HLP-244)."""
    # a node with none of its own may be one to describe in its graph, a call without node_id (REVIEW.md SRV-218)
    node, prop, kind = _function_parameter(
        g,
        node_id,
        parameter,
        ', or describe the node in its graph: describe_graph(node_ids=[%r]), with no node_id' % node_id,
    )
    where = '%s.%s' % (node_id, prop.getId())
    try:
        fg: SDGraph | None = node.getPropertyGraph(prop)
    except (Exception, APIException) as e:  # not "no function": one may be there (REVIEW.md HLP-245)
        print("%s: its function couldn't be read (%s)" % (where, e))
        return None
    if fg is None or not _nodes(fg):
        print('%s has %s' % (where, 'no function' if fg is None else 'an empty function'))
        return None
    print('%s, %s, in graph %s: %s' % (where, _FUNCTION_OF[kind], g.getIdentifier(), _contents(fg)))
    for line in [*_inherited_read(node, prop), *_input_values_read(fg, node)]:
        print(line)
    return fg


def _inherited_read(node: SDSBSCompNode, prop: SDProperty) -> list[str]:
    """The line on the inheritance of node's parameter `prop`, which holds the function described, when set_function
    makes it Absolute (_absolute_on_set) and it isn't yet: how it inherits, and that set_function makes it Absolute. On
    $outputsize and $format, the line also says what Designer does with the function meanwhile, then once Absolute
    (_WHILE_INHERITED). [] otherwise."""
    from sd.api.sdproperty import SDPropertyInheritanceMethod

    pid = prop.getId()
    if not _absolute_on_set(pid):
        return []
    method = node.getPropertyInheritanceMethod(prop)
    if method == SDPropertyInheritanceMethod.Absolute:
        return []
    effect = _WHILE_INHERITED.get(pid)
    if effect is None:
        return ['%s is %s, not Absolute. set_function makes %s Absolute.' % (pid, method.name, pid)]
    meanwhile, then = effect
    return [
        '%s is %s, not Absolute, so %s. set_function makes %s Absolute, and the same function then %s.'
        % (pid, method.name, meanwhile, pid, then)
    ]


def _function_read(
    g: SDSBSCompGraph, fg: SDGraph, node_id: str | None, parameter: str | None, function: str | None
) -> _FunctionRead:
    """The function `fg` as the server writes it as set_function's expression and compiles it back: its nodes
    (_nodes_read) and their identifiers; and the inputs, the package's function graphs and the kind set_function
    compiles with, for the function graph `function` of g's package, or node node_id's function on `parameter`.
    Without an output node, on a parameter set_function refuses, or when what it compiles with can't be read, no nodes,
    and why."""
    pkg = g.getPackage()
    nodes = _nodes(fg)
    read: _FunctionRead = {
        'function': _nodes_read(fg, nodes, pkg),
        'ids': [n.getIdentifier() for n in nodes],
        'why': None,
        'inputs': {},
        'functions': {},
        'kind': None,
    }
    if read['function'] is None:
        read['why'] = 'it has no output node'
        return read
    try:
        if function:
            read['functions'] = _functions_read(pkg)
            read['inputs'] = read['functions'][function]['inputs']
        else:
            target = _target_of(g, node_id, parameter)[2]
            read['inputs'], read['functions'], read['kind'] = target['inputs'], target['functions'], target['kind']
    except RuntimeError as e:  # a parameter of a type no function gives (REVIEW.md HLP-244)
        read['function'], read['why'] = None, str(e)
    except (Exception, APIException) as e:  # a function graph of the package that can't be read (REVIEW.md HLP-362)
        read['function'], read['why'] = None, "what set_function compiles it with couldn't be read (%s)" % e
    return read


def _nodes_read(fg: SDGraph, nodes: list[SDNode], pkg: SDPackage) -> _NodesRead | None:
    """`fg`'s `nodes` in the compiler's shape, its first output node the output, and the text kept in `fg`
    (kept_text.py); None without an output node."""
    outputs = _output_nodes(fg)
    if not outputs:
        return None
    place = {n.getIdentifier(): k for k, n in enumerate(nodes)}
    read: list[_NodeRead] = [
        {
            'definition': _definition_id(n).removeprefix('sbs::function::'),
            'type': ','.join(_output_types(n)),
            'constant': _constant_read(n, pkg),
            'inputs': {
                p.getId(): place[other.getIdentifier()]
                for p in n.getProperties(SDPropertyCategory.Input)
                if p.isConnectable()
                for other, _ in map(_other_end, n.getPropertyConnections(p))
            },
        }
        for n in nodes
    ]
    output = place[outputs[0].getIdentifier()]
    return {
        'type': read[output]['type'],
        'nodes': read,
        'output': output,
        'samples': [],
        'variables': [],
        'text': _kept_text(fg),
    }


def _constant_read(n: SDNode, pkg: SDPackage) -> Shown:
    """Node n's __constant__, its floats as Designer holds them in 32 bits (GUIDE.md, Functions: Reading one
    back); an instance's, which has none, the identifier of the function graph of `pkg` it calls, or the
    URL of another package's, which names none of `pkg`'s; None for a node with neither."""
    if _definition_id(n) == _INSTANCE:
        ref = n.getReferencedResource()
        return _called(n, pkg) or (ref.getUrl() if ref is not None else None)
    held = n.getPropertyFromId('__constant__', SDPropertyCategory.Input)
    return fmt(n.getPropertyValue(held), raw=True) if held is not None else None


def _contents(fg: SDGraph) -> str:
    """A function's nodes and its output node, as describe_function's first line says them: '3 nodes, output node 7
    mul -> float', or that it has no output node."""
    outputs = _output_nodes(fg)
    nodes = _counted(len(_nodes(fg)), 'node')
    if not outputs:
        return nodes + ', no output node'
    return '%s, output node %s %s -> %s' % (
        nodes,
        outputs[0].getIdentifier(),
        node_kind(outputs[0]),
        _types(outputs[0]),
    )


def _types(n: SDNode) -> str:
    """A function node's output types, as a line says them: 'float', 'int,float', or 'none'."""
    return ','.join(_output_types(n)) or 'none'


def _function_node_line(n: SDNode) -> str:
    """A function's node as describe_function lists it: its id, kind and position, as a graph's node; its constant
    when it has one; its output's types; its incoming connections."""
    line = _node_head(n)
    held = n.getPropertyFromId('__constant__', SDPropertyCategory.Input)
    if held is not None:
        line += ' = %r' % (fmt(n.getPropertyValue(held)),)
    return '%s -> %s%s' % (line, _types(n), _links_text(n))


def _input_values_read(fg: SDGraph, node: SDNode) -> list[str]:
    """A line for each input value (#name) the get_* nodes of `fg` read, a function of `node` or of a node inside the
    FX-Map `node`, and what feeds it (_input_values): so a function left reading a value of another type, or nothing,
    shows. Designer reads one fed another type wrongly, raising nothing (GUIDE.md, Input values)."""
    names = {name for name in _names_read(fg) if name.startswith('#')}
    if not names:
        return []
    values, fed = _input_values(node)
    types = {p.getId(): _type(p).getId() for p in values}
    lines = []
    for name in sorted(names):
        if name not in fed:
            lines.append('reads %s: node %s has no input value of that name' % (name, node.getIdentifier()))
            continue
        own, source = types[name], fed[name]
        if source is None:
            feeds = 'with nothing connected'
        else:
            wrong = '' if source['type'] == own else ', which Designer reads wrongly'
            feeds = 'fed by %s, of type %s%s' % (source['end'], source['type'], wrong)
        lines.append('reads %s: an input value of type %s, %s' % (name, own, feeds))
    return lines


def _inputs_shown(inputs: dict[str, _Typed]) -> str:
    """A function graph's inputs, as _resource gives them, as a line says them: 'uv float2, k float' (_shown)."""
    return _shown([(i, typed['type']) for i, typed in inputs.items()])


def _function_graphs_line(pkg: SDPackage) -> str:
    """describe_graph's line naming a package's function graphs, each with its inputs and its output's type, as a call
    gives them; '' when it has none."""
    called = [
        '%s(%s) -> %s' % (name, _inputs_shown(r['inputs']), r['output'] or 'no output of one type')
        for name, r in _functions_read(pkg).items()
    ]
    return 'function graphs of the package: %s' % ', '.join(called) if called else ''
