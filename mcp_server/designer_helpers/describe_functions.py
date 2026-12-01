"""describe_graph of a function (describe_function): a node's, found as set_function finds it (_function_parameter),
with what feeds each input value it reads (_input_values); or a function graph of the package (_function_graph, which
open_graph opens too). And the line naming the package's function graphs in describe_graph of a graph
(_function_graphs_line).

A node's function on a $ parameter that isn't Absolute, which set_function would make Absolute, gets a line after the
first saying so (_inherited_read). On $outputsize and $format, the line also says what that changes: the function's
text, given back to set_function, computes something else.

For a function with nodes, unless node_ids picks some of them, describe_function prints FUNCTION_READ=<json>
(_function_read) between its first lines and its nodes: the nodes in the compiler's shape, and what compiling them back
needs. A function graph with no nodes is described by its first two lines alone (REVIEW.md HLP-364). The server writes
the nodes as set_function's expression. When that text compiles back to them, it shows the text, and the nodes after it
only when list_nodes asks for them (server_tools/discovery.py, function_shown.py)."""

from .core import (
    APIException,
    SDGraph,
    SDNode,
    SDPackage,
    SDProperty,
    SDPropertyCategory,
    SDSBSCompGraph,
    SDSBSCompNode,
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
    find_graph,
    fmt,
    node_kind,
)
from .edits import _absolute_on_set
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
)
from .graph_inputs import _names_read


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
    getNodes()' order and the output node's index. samples and variables are left empty: same_function compares the
    nodes alone."""

    type: str
    nodes: list[_NodeRead]
    output: int
    samples: list[int]
    variables: list[str]


class _FunctionRead(TypedDict):
    """What describe_function prints after FUNCTION_READ= (server_tools/discovery.py reads the same keys)."""

    function: _NodesRead | None  # None when set_function can't set it back, `why` then saying why
    ids: list[str]  # each node's identifier
    why: str | None
    # what compile_expression takes, as set_function's own read gives it (_target_of, _resource_target)
    inputs: dict[str, _Typed]
    functions: dict[str, _Resource]
    kind: _Kind | None  # None for a function graph's


# what a node's function is, by its _Kind
_FUNCTION_OF: dict[_Kind, str] = {
    'perpixel': "a Pixel Processor's function",
    'function': "a Value Processor's function",
    'parameter': "a parameter's function",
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
    when given, `limit` at most."""
    g = find_graph(identifier)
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
    """`fg`'s `nodes` in the compiler's shape, its first output node the output; None without one."""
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
    return {'type': read[output]['type'], 'nodes': read, 'output': output, 'samples': [], 'variables': []}


def _constant_read(n: SDNode, pkg: SDPackage) -> Shown:
    """Node n's __constant__, its floats as Designer holds them in 32 bits (GUIDE.md, Building a function graph,
    Reading one back); an instance's, which has none, the identifier of the function graph of `pkg` it calls, or the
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
    """A line for each input value (#name) the get_* nodes of `node`'s function `fg` read, and what feeds it
    (_input_values): so a function left reading a value of another type, or nothing, shows. Designer reads one fed
    another type wrongly, raising nothing (GUIDE.md, Input values)."""
    names = {name for name in _names_read(fg) if name.startswith('#')}
    if not names:
        return []
    values, fed = _input_values(node)
    types = {p.getId(): _type(p).getId() for p in values}
    lines = []
    for name in sorted(names):
        if name not in fed:
            lines.append('reads %s: the node has no input value of that name' % name)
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
