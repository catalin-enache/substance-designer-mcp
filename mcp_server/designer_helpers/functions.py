"""A function built from a compiled expression (ROADMAP item 9): a node parameter's, or a function graph stored in the
package. function_target and function_resource_target are what set_function reads first; set_function and
set_function_resource build (server_tools/functions.py compiles the expression between the read and the build).
delete_function deletes a function graph that nothing calls.

Both builds go through _built_beside: the new nodes are put beside the old ones, the output node moved to them, then
the old ones deleted. That way keeps a node's connections and other parameters (GUIDE.md, Processors: Replacing a Pixel
Processor's function), and a function graph of the package stays the one its callers' instance nodes reference. A
failure before the output node moves leaves the old function as it was. One while the old nodes are deleted leaves the
new function working, and some of the old nodes unused beside it: a function graph of the package has its inputs as they
were then, which the new function may not read. The expression is then kept in the function's graph (kept_text.py).

On a node, a $ parameter but $randomseed is then made Absolute, as apply_edits' set makes it: inherited, a function on
$format is ignored, and one on $outputsize is an offset (measured for these two).

A function graph of the package gets its inputs once the output node has moved: its body's get_* nodes name them by
id, and need none to be there. So a failure before it leaves the inputs as they were, and with them the connections
calls make into them. An input is kept when it is the next one wanted, so that those connections stay. The others are
deleted, and the rest made in the order given: Designer drops a call's connection into an input deleted, keeps the
connections into the others, and lists an input made again last (GUIDE.md, Function graphs of the package). It also
empties the name in each get_* node that reads an input deleted, the new function's among them. Each is given its name
back before the rest are made, and so reads the input made again (REVIEW.md HLP-425).

A failure while the inputs are set leaves an existing function graph with the new function and the inputs set so far. It
reads 0, or no text, for an input not set, and so does a call of it for an input it lost (measured in Designer 16.1.2).
Its error says so unless the call's rollback takes its step back (server_tools/core.py, _failure). A new function graph
is deleted."""

from .core import (
    _SIZE_UNIT,
    APIException,
    Callable,
    Collection,
    Literal,
    NamedTuple,
    SDGraph,
    SDNode,
    SDPackage,
    SDProperty,
    SDPropertyCategory,
    SDSBSCompGraph,
    SDSBSCompNode,
    SDSBSFunctionGraph,
    TypedDict,
    _address,
    _as_sent,
    _definition_id,
    _graph_name,
    _graph_to_edit,
    _graph_view_id,
    _is_named,
    _library_folder,
    _new_instance,
    _new_node,
    _nodes,
    _other_end,
    _output_nodes,
    _package_name,
    _refuse_bad_size,
    _shared_names,
    _type,
    _value,
    cast,
    fmt,
    json,
)
from .edits import _image_inputs, _made_absolute, _make_value, _node, _parameter
from .function_nodes import (
    _INSTANCE,
    _called,
    _Held,
    _held,
    _output_types,
    _package_functions,
)
from .graph_inputs import (
    _GETTERS,
    _PROGRAMS,
    _READ_FROM_THE_FILE,
    _driving_graph,
    _function_type_id,
    _functions_of,
    _fx_map_functions,
    _graph_inputs,
    _graph_parameter_callers,
    _input_read,
    _is_processor_program,
    _names_read,
    _new_function_graph,
    _new_type,
    _refuse_a_function,
    _take_back_function,
)
from .kept_text import _keep_text
from .labels import _parameter_at
from .layout import _free_comments
from .library import _library_graph


class _Typed(TypedDict):
    """A parameter or graph input: its type id, and the get_* that reads it in a function (_GETTERS), None if none does."""

    type: str
    getter: str | None


class _FunctionNode(TypedDict):
    """A node of a compiled expression (function_compiler.Node): its definition without `sbs::function::`, its output's
    type, its `__constant__` (None when it has none) and the index of the earlier node feeding each other input."""

    definition: str
    type: str
    constant: bool | int | float | str | tuple[int, ...] | tuple[float, ...] | None
    inputs: dict[str, int]


class _Function(TypedDict):
    """A compiled expression (function_compiler.Function): its type, its nodes, the index of its output node, the input
    images it samples, Designer's variables it reads, and the expression."""

    type: str
    nodes: list[_FunctionNode]
    output: int
    samples: list[int]
    variables: list[str]
    text: str


# what a function is built for: a Pixel or Value Processor's own function, a parameter's, or one on a parameter of a
# node inside an FX-Map (function_compiler.Kind)
_Kind = Literal['perpixel', 'function', 'parameter', 'fxmap']


class _End(TypedDict):
    """The other end of a value connection: its node and connector, as `node.connector`, and that connector's type."""

    end: str
    type: str


class _Resource(TypedDict):
    """A function graph of the package, as an expression calls it (function_compiler.Resource): its inputs by id, in
    order; its output node's type, None without an output node of one type; the package's function graphs it calls, and
    those of Designer's library, by definition;
    the indices of its caller's input images it samples; Designer's variables it reads; whether it holds a loop,
    and whether it may draw a `rand`."""

    inputs: dict[str, _Typed]
    output: str | None
    calls: list[str]
    samples: list[int]
    variables: list[str]
    loops: bool
    rand: bool


class _Target(TypedDict):
    """What a function is built for, as function_target prints it and set_function gets it back (server_tools/
    functions.py reads the same keys)."""

    graph: str  # the graph's address
    package: str  # its package, as _package_name says it
    node: str
    definition: str  # the node's, such as sbs::compositing::blend
    parameter: str
    named: str  # the parameter as a line names it, on its node and with its label (_parameter_at)
    kind: _Kind
    value: _Typed  # the parameter's
    colorswitch: bool | None  # a Pixel Processor's
    # the graph's inputs, by id, and the node's input values, by #name: what a value connected into it gives
    # (apply_edits' connect)
    inputs: dict[str, _Typed]
    fed: dict[str, _End | None]  # what is connected into each input value, None for nothing
    drives: list[_End]  # the input values a Value Processor's output feeds, for its own function
    functions: dict[str, _Resource]  # the package's function graphs, by name (_package_functions)
    library: str  # the folder of Designer's library packages, whose function graphs the server reads there itself
    # a processor's input images, input, input:1... up to the last one connected: whether each is; None for a parameter
    images: list[bool] | None
    held: _Held | None  # the function it has: None for none, and when the read isn't for `changes`


class _Reach(TypedDict):
    """A node's function calling a function graph, directly or through others: the node as graph/node, or
    graph/node/inner inside an FX-Map, the parameter, the function's kind, the node's definition, and its input images as
    _Target gives a processor's, None for any other's; and the ids of its graph's inputs."""

    where: str
    parameter: str
    caller: str  # the parameter as a line names it, after `where` and with its label (_parameter_at)
    kind: _Kind
    definition: str
    images: list[bool] | None
    inputs: list[str]


class _ResourceTarget(TypedDict):
    """A function graph of the package as set_function builds it, as function_resource_target prints it and
    set_function_resource gets it back (server_tools/functions.py reads the same keys)."""

    graph: str  # the address of the graph whose package holds it
    package: str  # that package, as _package_name says it
    function: str  # its name in `functions`: its identifier, or its address while another shares that
    functions: dict[str, _Resource]  # the package's function graphs, by name, this one too once it exists
    library: str  # as _Target's
    callers: list[str]  # what calls it: function graphs by name, a node's function as graph/ then _parameter_at's text
    fx_map_callers: list[str]  # an FX-Map's inner node's functions calling it, as graph/node/ then the same
    graph_callers: list[str]  # functions on graphs' own parameters calling it, in the file (_graph_parameter_callers)
    reaching: list[_Reach]  # each node's function calling it, directly or through others: what it samples reaches it
    held: _Held | None  # as _Target's


_SAMPLERS = ('sbs::function::samplecol', 'sbs::function::samplelum')


def _typed(prop: SDProperty) -> _Typed:
    return {'type': _type(prop).getId(), 'getter': _GETTERS.get(_function_type_id(prop))}


def _end(other: SDNode, connector: SDProperty) -> _End:
    """A connection's other end (_other_end), with its connector's type."""
    return {'end': '%s.%s' % (other.getIdentifier(), connector.getId()), 'type': _type(connector).getId()}


def _target_of(
    g: SDSBSCompGraph, node_id: str | None, parameter: str | None, held: bool = False
) -> tuple[SDSBSCompNode, SDProperty, _Target]:
    """The node, its parameter (a processor's own function when none is named) and what set_function needs of them, with
    the function it has if `held`. Raises if the parameter is missing, a connector (_function_parameter), or of a type
    no function gives."""
    node, prop, kind = _function_parameter(g, node_id, parameter)
    value = _typed(prop)
    # a parameter's: set_function's node is never one inside an FX-Map, whose kind, fxmap, is set_fx_map's (REVIEW.md
    # TST-1188)
    if kind not in ('perpixel', 'function') and value['getter'] is None:
        raise RuntimeError('parameters of type %s cannot take a function from this tool' % value['type'])
    values, fed = _input_values(node)
    outputs = node.getProperties(SDPropertyCategory.Output) if kind == 'function' else []  # what it may drive
    fg = _driving_graph(node, prop, strict=True) if held else None
    colorswitch = None
    if kind == 'perpixel':
        shown = fmt(node.getInputPropertyValueFromId('colorswitch'))
        colorswitch = shown if isinstance(shown, bool) else None
    target: _Target = {
        'graph': _address(g),
        'package': _package_name(g.getPackage()),
        'node': str(node_id),
        'definition': _definition_id(node),
        'parameter': prop.getId(),
        'named': _parameter_at(node_id, prop),
        'kind': kind,
        'value': value,
        'colorswitch': colorswitch,
        'inputs': {p.getId(): _typed(p) for p in [*_graph_inputs(g), *values]},
        'fed': fed,
        'drives': [
            _end(other, connector)
            for out in outputs
            for other, connector in map(_other_end, node.getPropertyConnections(out))
            if connector.getId().startswith('#')
        ],
        'functions': _functions_read(g.getPackage()),
        'library': _library_folder(),
        'images': _images(node, prop),
        'held': _held(fg, g.getPackage()) if fg else None,
    }
    return node, prop, target


def _function_parameter(
    g: SDSBSCompGraph, node_id: str | None, parameter: str | None, other_way: str = ''
) -> tuple[SDSBSCompNode, SDProperty, _Kind]:
    """The node, its parameter holding a function (a processor's own when none is named) and the kind of that function:
    what set_function builds on, and describe_graph reads. Raises if the node has no function of its own and no
    parameter is named, adding `other_way` to the message, or if the parameter is missing or a connector."""
    node = _node(g, node_id)
    pid = parameter or _PROGRAMS.get(_definition_id(node))
    if not pid:
        raise RuntimeError(
            'node %s is %s, which has no function of its own: name the parameter; see describe_node%s'
            % (node_id, _definition_id(node), other_way)
        )
    prop = _parameter(node, node_id, pid)
    return node, prop, _function_kind(node, prop)


def _function_kind(node: SDNode, prop: SDProperty) -> _Kind:
    """The kind of the function on `node`'s parameter `prop`: a Pixel or Value Processor's own, a parameter's, or one on
    a parameter of a node inside an FX-Map, whose definition starts with sbs::fxmap:: (the fx_maps category,
    check_what_an_fx_maps_graph_holds). set_function's target is never a node inside an FX-Map, and set_fx_map gives its
    functions the kind fxmap itself (REVIEW.md TST-1188): only _callers gives it one."""
    if _is_processor_program(node, prop):
        return 'perpixel' if prop.getId() == 'perpixel' else 'function'
    return 'fxmap' if _definition_id(node).startswith('sbs::fxmap::') else 'parameter'


def _input_values(node: SDNode) -> tuple[list[SDProperty], dict[str, _End | None]]:
    """A node's input values (#name), and what is connected into each, None for nothing. A connection replaces the one
    before, so an input value has one at most."""
    values = [p for p in node.getProperties(SDPropertyCategory.Input) if p.getId().startswith('#')]
    fed = {p.getId(): next((_end(*_other_end(c)) for c in node.getPropertyConnections(p)), None) for p in values}
    return values, fed


def _images(node: SDNode, prop: SDProperty) -> list[bool] | None:
    """For a processor's own function `prop`, whether each of its input images has a connection, up to the last one
    that has; None for a parameter's function, which has none to sample."""
    if not _is_processor_program(node, prop):
        return None
    connected = [len(node.getPropertyConnections(p)) > 0 for p in _image_inputs(node)]
    while connected and not connected[-1]:
        connected.pop()
    return connected


def function_target(
    identifier: str | SDSBSCompGraph | None, node_id: str | None, parameter: str | None, held: bool
) -> None:
    """Prints FUNCTION_TARGET=<json>, the target of a function as set_function builds it (_target_of). Refuses a
    parameter where no function works, one it has already included (_refuse_a_function)."""
    node, prop, target = _target_of(_graph_to_edit(identifier), node_id, parameter, held)
    _refuse_a_function(node, prop, target['named'])
    print('FUNCTION_TARGET=' + json.dumps(target))


def _function_named(g: SDSBSCompGraph, name: str) -> tuple[str, SDSBSFunctionGraph] | None:
    """The function graph of g's package that `name`, an identifier or an address as a tool is given it (_is_named),
    names, after the name every read and build gives it (_package_functions). None when none has it. Raises when several
    share that identifier. The server refuses a call to one of them itself, as an expression can't write an address
    (function_compiler.shared_refusal)."""
    found = [(key, fg) for key, fg in _package_functions(g.getPackage()).items() if _is_named(fg, name)]
    if len(found) > 1:
        raise RuntimeError(
            'the package has %d function graphs named %s: %s. Pass the address of the one you mean instead of the name'
            % (len(found), name, ', '.join(key for key, _ in found))
        )
    return found[0] if found else None


def _function_graph(g: SDSBSCompGraph, name: str) -> tuple[str, SDSBSFunctionGraph]:
    """_function_named, raising too when g's package has none so named, with the ones it has."""
    found = _function_named(g, name)
    if found is None:
        raise RuntimeError(
            'the package of graph %s has no function graph %r; its function graphs: %s'
            % (_graph_name(g), name, ', '.join(sorted(_package_functions(g.getPackage()))) or 'none')
        )
    return found


def _calls(fg: SDGraph, pkg: SDPackage, functions: Collection[str]) -> list[str]:
    """The function graphs that `fg`'s instance nodes call, those of `pkg` by name, `functions` the names of them all,
    and those of Designer's library by definition (_called)."""
    return sorted({name for n in _nodes(fg) if _definition_id(n) == _INSTANCE and (name := _called(n, pkg, functions))})


def _resource(fn: SDGraph, pkg: SDPackage, functions: Collection[str]) -> _Resource:
    """What a call of the function graph `fn` needs: its inputs, its output's type, what it calls, the input images it
    samples, Designer's variables it reads, whether it holds a loop, which is a while node, whoever made it, and whether
    it may draw a `rand`: it holds one, or calls a function graph of another package than Designer's library, whose
    nodes aren't read (REVIEW.md SRV-475). A function graph has no output of its own: a call gives its output node's
    type (GUIDE.md, Function graphs of the package)."""
    outputs = _output_nodes(fn)
    listed = _output_types(outputs[0]) if len(outputs) == 1 else []  # unread, it is no output of one type
    held = {_definition_id(n) for n in _nodes(fn)}
    borrowed = any(_definition_id(n) == _INSTANCE and not _called(n, pkg, functions) for n in _nodes(fn))
    return {
        'inputs': {p.getId(): _typed(p) for p in _graph_inputs(fn)},
        'output': listed[0] if len(listed) == 1 else None,
        'calls': _calls(fn, pkg, functions),
        'samples': _sampled(fn),
        'variables': _variables_read(fn),
        'loops': 'sbs::function::while' in held,
        'rand': 'sbs::function::rand' in held or borrowed,
    }


def _sampled(fn: SDGraph) -> list[int]:
    """The input images `fn`'s own samplecol and samplelum nodes sample: the first component of each __constant__
    (GUIDE.md, Sampling an image). A negative one, made in Designer, is no input image: it reads (0, 0, 0, 0), and is
    left out (REVIEW.md SRV-201)."""
    indices = set()
    for n in _nodes(fn):
        if _definition_id(n) in _SAMPLERS:
            held = fmt(n.getPropertyValueFromId('__constant__', SDPropertyCategory.Input))
            if isinstance(held, tuple) and isinstance(held[0], int) and held[0] >= 0:
                indices.add(held[0])
    return sorted(indices)


def _variables_read(fn: SDGraph) -> list[str]:
    """Designer's variables `fn`'s own get_* nodes read: each name starting with `$`. Its inputs are read by id, which
    never starts with `$`: Designer makes an input named `$x` as `_x` (GUIDE.md, Function graphs of the package)."""
    return sorted(name for name in _names_read(fn) if name.startswith('$'))


def _functions_read(pkg: SDPackage) -> dict[str, _Resource]:
    functions = _package_functions(pkg)
    return {name: _resource(fn, pkg, functions) for name, fn in functions.items()}


def _callers(pkg: SDPackage, name: str, functions: dict[str, _Resource]) -> tuple[list[str], list[str], list[_Reach]]:
    """What calls the function graph `name`: the package's function graphs, by name, then each function on a
    node of its compositing graphs, as graph/ then _parameter_at's text, with the label; and apart, each on an
    FX-Map's inner node, as graph/node/ then the same, which set_function can't reach (REVIEW.md HLP-239).
    Then both kinds of function, calling it directly or through others, each with its node's definition, and with a
    processor's input images, which what it samples reads (REVIEW.md SRV-199). Nothing calls one the package doesn't
    have yet, so its graphs aren't searched then."""
    if name not in functions:
        return [], [], []
    found = [f for f, r in functions.items() if name in r['calls']]
    inner: list[str] = []
    reaching: list[_Reach] = []
    graphs = [g for g in pkg.getChildrenResources(True) if isinstance(g, SDSBSCompGraph)]
    shared: set[str] | None = None
    for g in graphs:
        for node in _nodes(g):
            where = node.getIdentifier()
            held = [(where, node, p, fg, found) for p, fg in _functions_of(node)]
            held += [('%s/%s' % (where, n.getIdentifier()), n, p, fg, inner) for n, p, fg in _fx_map_functions(node)]
            for within, n, p, fg, direct in held:
                calls = _calls(fg, pkg, functions)
                if not _reaches(calls, name, functions):
                    continue
                if shared is None:  # read at the first caller, as it walks every open package
                    shared = _shared_names(graphs)
                at = '%s/%s' % (_graph_name(g, shared), within)
                caller = _parameter_at(at, p)
                if name in calls:
                    direct.append(caller)
                reaching.append(
                    {
                        'where': at,
                        'parameter': p.getId(),
                        'caller': caller,
                        'kind': _function_kind(n, p),
                        'definition': _definition_id(n),
                        'images': _images(n, p),
                        'inputs': [i.getId() for i in _graph_inputs(g)],
                    }
                )
    return found, inner, reaching


def _reaches(calls: list[str], name: str, functions: dict[str, _Resource]) -> bool:
    """Whether the function graphs `calls`, or those they call, include `name`."""
    seen: set[str] = set()
    waiting = list(calls)
    while waiting:
        f = waiting.pop()
        if f == name:
            return True
        if f not in seen and f in functions:
            seen.add(f)
            waiting += functions[f]['calls']
    return False


def _resource_target(g: SDSBSCompGraph, name: str, held: bool = False) -> _ResourceTarget:
    """What set_function_resource needs of the function graph `name` of g's package, with the function it has if `held`:
    `function` is the name the reads give it. Raises if several share that identifier (_function_named), or if none has
    that address, which never makes one. Raises too, for one the package doesn't have yet, if a graph or a folder at the
    package's root has its identifier: made there, the function graph would get another, such as shade_1 for shade
    (GUIDE.md, Function graphs of the package)."""
    pkg = g.getPackage()
    name, fg = (_function_graph(g, name) if '/' in name else _function_named(g, name)) or (name, None)
    functions = _functions_read(pkg)
    for r in pkg.getChildrenResources(False) if fg is None else ():
        if r.getIdentifier() == name:
            kind = 'graph' if isinstance(r, SDSBSCompGraph) else 'resource'
            raise RuntimeError(
                'the package holds a %s named %r already: give the function graph an identifier of its own'
                % (kind, name)
            )
    callers, fx_map_callers, reaching = _callers(pkg, name, functions)
    return {
        'graph': _address(g),
        'package': _package_name(pkg),
        'function': name,
        'functions': functions,
        'library': _library_folder(),
        'callers': callers,
        'fx_map_callers': fx_map_callers,
        'graph_callers': _graph_parameter_callers(pkg, _address(fg)) if fg else [],
        'reaching': reaching,
        'held': _held(fg, pkg) if fg and held else None,
    }


def function_resource_target(identifier: str | SDSBSCompGraph | None, name: str, held: bool) -> None:
    """Prints FUNCTION_RESOURCE=<json>, the function graph `name` of the graph's package as set_function_resource
    builds it (_resource_target)."""
    print('FUNCTION_RESOURCE=' + json.dumps(_resource_target(_graph_to_edit(identifier), name, held)))


_COLUMN, _ROW = 150.0, 100.0  # how far apart _laid_out puts the nodes' centres


def _laid_out(nodes: list[_FunctionNode]) -> list[tuple[float, float]]:
    """A position for each node: in columns, each node to the right of the nodes feeding it."""
    columns: list[int] = []
    rows: dict[int, int] = {}
    places = []
    for n in nodes:
        column = 1 + max((columns[i] for i in n['inputs'].values()), default=-1)
        columns.append(column)
        rows[column] = rows.get(column, -1) + 1
        places.append((_COLUMN * column, _ROW * rows[column]))
    return places


class _BuildCounts(NamedTuple):
    """What a build did, counted: the nodes it built, those it deleted, and the comments on these that it freed."""

    built: int
    deleted: int
    freed: int


def _build_nodes(
    fg: SDGraph,
    nodes: list[_FunctionNode],
    places: list[tuple[float, float]],
    functions: dict[str, SDSBSFunctionGraph],
    built: list[SDNode],
) -> None:
    """Builds `nodes` in `fg`, each fed by earlier ones, at `places`, an instance node of its function graph in
    `functions`, the package's, or of one of Designer's library, whose file is loaded for it (_library_graph). Adds each
    to `built` as it is made, so that a failure leaves those made so far there."""
    from sd.api.sdbasetypes import float2

    for n, (x, y) in zip(nodes, places, strict=True):
        instance = n['definition'] == 'instance'  # its constant is the function graph's name, or its library definition
        if instance:
            name = str(n['constant'])
            fnode = _new_instance(fg, functions[name] if name in functions else _library_graph(name))
        else:
            fnode = _new_node(fg, 'sbs::function::%s' % n['definition'])
        built.append(fnode)
        fnode.setPosition(float2(x, y))
        if n['constant'] is not None and not instance:
            # a node given a constant has the input: its definition lists one (function_compiler.DEFINITIONS)
            held = cast(SDProperty, fnode.getPropertyFromId('__constant__', SDPropertyCategory.Input))
            fnode.setPropertyValue(held, _make_value(held, n['constant']))
        for input_id, source in n['inputs'].items():
            built[source].newPropertyConnectionFromId('unique_filter_output', fnode, input_id)


def _built_beside(
    function_graph: Callable[[], SDGraph],
    function: _Function,
    functions: dict[str, SDSBSFunctionGraph],
    take_back: Callable[[list[SDNode]], None],
) -> _BuildCounts:
    """Builds `function` (function_compiler.Function: its nodes, each fed by earlier ones, and its output) in the function
    graph `function_graph()` makes or gives, beside its nodes, makes its output node the graph's, deletes the old nodes,
    their comments made free ones first, then keeps its text (the module docstring). An instance node is made of its
    function graph in `functions`. A failure before the output node moves calls `take_back` with the nodes built so far,
    then raises."""
    # before anything changes (REVIEW.md HLP-226)
    nodes, output, expression = function['nodes'], function['output'], function['text']
    places = _laid_out(nodes)
    built: list[SDNode] = []
    try:
        fg = function_graph()
        old = _nodes(fg)
        _build_nodes(fg, nodes, places, functions, built)
        fg.setOutputNode(built[output], True)
    except (Exception, APIException):
        take_back(built)
        raise
    freed = _free_comments(fg, old)
    for replaced in old:
        fg.deleteNode(replaced)
    _keep_text(fg, expression, max(y for _, y in places) + _ROW)
    return _BuildCounts(len(built), len(old), freed)


def _built_line(where: str, function: _Function, counts: _BuildCounts) -> str:
    """The build's line: what it built where, the output's type, and what it replaced."""
    replaced = '; deleted the %s it replaced' % _counted(counts.deleted, 'node') if counts.deleted else ''
    return '%s: built %s, its output a %s%s%s' % (
        where,
        _counted(counts.built, 'function node'),
        function['type'],
        replaced,
        _freed_part(counts.freed),
    )


def _freed_part(freed: int) -> str:
    """What a build's line says of the `freed` comments, the user's, that its deleted nodes held: '' for none."""
    return '; kept %s of nodes it replaced, on no node now' % _counted(freed, 'comment') if freed else ''


def set_function(identifier: str | SDSBSCompGraph | None, target: _Target, function: _Function) -> None:
    """Build `function` (function_compiler.Function) as the function of `target`, which must be as function_target gave
    it: nothing is built otherwise."""
    g = _graph_to_edit(identifier)
    where = target['named']
    node, prop, now = _target_of(g, target['node'], target['parameter'], target['held'] is not None)
    if _as_sent(now) != target:
        raise RuntimeError('%s changed since set_function read it; nothing was built: call set_function again' % where)
    # a tuple for a constant int2, None for a size computed from other nodes
    constant = function['nodes'][function['output']]['constant']
    if target['parameter'] == '$outputsize' and isinstance(constant, tuple):
        # Designer computes 8192 px from 15, refusing nothing
        _refuse_bad_size('$outputsize', [int(v) for v in constant], constant)
    existing = _driving_graph(node, prop)  # None for an empty one too: _new_function_graph sees to it
    old_value = _value(node, prop)  # a new function graph resets it
    counts = _built_beside(
        lambda: existing or _new_function_graph(node, prop, where),
        function,
        _package_functions(g.getPackage()),
        lambda added: _take_back_function(node, prop, existing, old_value, added),
    )
    print(_built_line(where, function, counts))
    if _made_absolute(node, prop):
        size = ': the function gives %s' % _SIZE_UNIT if target['parameter'] == '$outputsize' else ''
        print("%s is Absolute now, as apply_edits' set makes it%s" % (where, size))


def _input_of(p: SDProperty) -> tuple[str, str]:
    """A function graph's input as set_function_resource gives it: its id and its type's id."""
    return p.getId(), _type(p).getId()


def _set_inputs(fn: SDGraph, inputs: list[tuple[str, str]]) -> None:
    """Gives the function graph `fn` the inputs `inputs` ([(id, type id)]), in that order: each it has is kept when it
    is the next one wanted, and with it the connections calls make into it, and deleted otherwise. The get_* nodes that
    read one deleted are given its name back, then the rest are made (the module docstring). Raises if Designer then
    lists other inputs, as a renamed id would make (REVIEW.md HLP-235)."""
    from sd.api.sdvaluestring import SDValueString

    reads = [(n, _input_read(n)) for n in _nodes(fn) if '::get_' in _definition_id(n)]
    kept, deleted = 0, set()
    for p in _graph_inputs(fn):
        if kept < len(inputs) and _input_of(p) == inputs[kept]:
            kept += 1
        else:
            deleted.add(p.getId())
            fn.deleteProperty(p)
    for n, name in reads:
        if name in deleted:
            n.setInputPropertyValueFromId('__constant__', SDValueString.sNew(name))
    for pid, type_id in inputs[kept:]:
        fn.newProperty(pid, _new_type(type_id), SDPropertyCategory.Input)
    made = [_input_of(p) for p in _graph_inputs(fn)]
    if made != inputs:
        raise RuntimeError(
            'Designer gave the function graph %s the inputs %s, not %s'
            % (fn.getIdentifier(), _shown(made), _shown(inputs))
        )


def _shown(inputs: list[tuple[str, str]]) -> str:
    """Inputs as a line says them: 'uv float2, k float'."""
    return ', '.join('%s %s' % pair for pair in inputs)


def set_function_resource(
    identifier: str | SDSBSCompGraph | None,
    target: _ResourceTarget,
    inputs: list[tuple[str, str]] | None,
    function: _Function,
) -> None:
    """Build `function` (function_compiler.Function) as the function graph target['function'] of the graph's package,
    with `inputs` ([(id, type id)], in a call's order; None keeps the ones it has): made if the package has none, else
    its nodes replaced and its inputs set (_set_inputs) once the output node has moved, the graph kept, so that the
    functions calling it still find it. `target` must be as function_resource_target gave it: nothing is built
    otherwise. A failure deletes a function graph it made. On an existing one, a failure before the output node moves
    deletes the nodes it built and leaves the inputs as they were; one after leaves the new function, with the inputs
    set so far, said on a KEPT= line with what then reads 0 (the module docstring)."""
    g = _graph_to_edit(identifier)
    name = target['function']
    if _as_sent(_resource_target(g, name, target['held'] is not None)) != target:
        raise RuntimeError(
            'the function graph %s changed since set_function read it; nothing was built: call set_function again'
            % name
        )
    pkg = g.getPackage()
    functions = _package_functions(pkg)
    fn: SDSBSFunctionGraph | None = functions.get(name)
    new = fn is None

    def function_graph() -> SDGraph:
        nonlocal fn
        if fn is None:
            fn = SDSBSFunctionGraph.sNew(pkg)
            fn.setIdentifier(name)
            if fn.getIdentifier() != name:  # Designer renames a taken identifier, which the read refuses
                raise RuntimeError('Designer named the function graph %s, not %s' % (fn.getIdentifier(), name))
        return fn

    def take_back(added: list[SDNode]) -> None:
        # raises nothing, so that the build raises its failure
        try:
            if fn is not None and new:
                fn.delete()
            elif fn is not None:
                for n in added:
                    fn.deleteNode(n)
        except (Exception, APIException):
            pass

    counts = _built_beside(function_graph, function, functions, take_back)
    made = cast(SDSBSFunctionGraph, fn)  # function_graph() gave it
    try:
        if inputs is not None:
            _set_inputs(made, inputs)
    except (Exception, APIException):
        if new:
            take_back([])
        else:  # the output node has moved: say what is left (REVIEW.md HLP-238), on a line of its own, which the server
            # shows only if the call's rollback didn't take it back (server_tools/core.py, _failure; REVIEW.md HLP-256)
            print(
                'KEPT=%s keeps its new function, and the inputs set so far: it reads 0, or no text, for an input not '
                'set, and so does a call of it for an input it lost' % name
            )
        raise
    where = '%s(%s)' % (name, _shown([_input_of(p) for p in _graph_inputs(made)] if inputs is None else inputs))
    if new:
        where += ', a new function graph of %s' % target['package']
    print(_built_line(where, function, counts))


def delete_function(identifier: str | SDSBSCompGraph | None, name: str) -> None:
    """Delete the function graph `name`, an identifier or an address, of the package of the graph `identifier`. Raises,
    naming the callers, while something calls it: _callers says where it looks, and _graph_parameter_callers reads the
    functions on the graphs' own parameters. GUIDE.md says what a caller computes once it is gone (Input values and
    function graphs). Designer closes the view of one shown in its editor, which Undo doesn't open again (measured in
    Designer 16.1.2)."""
    g = _graph_to_edit(identifier)
    pkg = g.getPackage()
    name, fg = _function_graph(g, name)
    direct, inside_fx_maps, _ = _callers(pkg, name, _functions_read(pkg))
    callers = direct + inside_fx_maps
    if name in callers:
        raise RuntimeError(
            'the function graph %s calls itself: deleting it, set_function on it and closing its package each crash '
            'Designer. Leave it, and tell the user.' % name
        )
    saved = _graph_parameter_callers(pkg, _address(fg))
    if callers or saved:
        raise RuntimeError(
            "the function graph %s isn't deleted, as it is still called by %s. set_function(function=%r) changes what "
            'it does and keeps its callers. To use another function graph, change these callers first, then delete it.%s'
            % (
                name,
                ', '.join(callers + saved),
                name,
                _READ_FROM_THE_FILE % ('call by ' + ', '.join(saved)) if saved else '',
            )
        )
    shown = _graph_view_id(fg) is not None
    fg.delete()
    closed = "; Designer's editor showed it, so its view was closed: the editor shows no graph now" if shown else ''
    print('deleted the function graph %s%s' % (name, closed))


def _counted(n: int, what: str) -> str:
    """'1 node', '3 nodes'."""
    return '%d %s%s' % (n, what, '' if n == 1 else 's')
