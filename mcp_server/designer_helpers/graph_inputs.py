"""Graph inputs: expose_param, add_input, list_graph_inputs, remove_graph_input, set_graph_size."""

from .core import (
    APIException,
    Callable,
    ElementTree,
    Iterator,
    Json,
    SDGraph,
    SDNode,
    SDPackage,
    SDProperty,
    SDPropertyCategory,
    SDSBSCompGraph,
    SDSBSCompNode,
    SDType,
    SDTypeEnum,
    SDValue,
    Sequence,
    _address,
    _changed,
    _definition_id,
    _feeding,
    _graph_to_edit,
    _is_library_package,
    _names_at,
    _new_node,
    _nodes,
    _output_nodes,
    _read_name,
    _refuse_bad_size,
    _size_property,
    _type,
    _value,
    cast,
    find_graph,
    fmt,
)
from .edits import _make_value, _node, _parameter, _plain_value
from .labels import _input_label_text, _input_setting, _parameter_at

_GETTERS = {
    'float': 'get_float1',
    'float2': 'get_float2',
    'float3': 'get_float3',
    'float4': 'get_float4',
    'ColorRGBA': 'get_float4',
    'int': 'get_integer1',
    'int2': 'get_integer2',
    'int3': 'get_integer3',
    'int4': 'get_integer4',
    'bool': 'get_bool',
    'string': 'get_string',
}


def _new_type(type_id: str) -> SDType:
    """A new SDType for a graph input, by id: a type of _GETTERS. A function graph's input takes all but ColorRGBA."""
    from sd.api.sdtypebool import SDTypeBool
    from sd.api.sdtypecolorrgba import SDTypeColorRGBA
    from sd.api.sdtypefloat import SDTypeFloat
    from sd.api.sdtypefloat2 import SDTypeFloat2
    from sd.api.sdtypefloat3 import SDTypeFloat3
    from sd.api.sdtypefloat4 import SDTypeFloat4
    from sd.api.sdtypeint import SDTypeInt
    from sd.api.sdtypeint2 import SDTypeInt2
    from sd.api.sdtypeint3 import SDTypeInt3
    from sd.api.sdtypeint4 import SDTypeInt4
    from sd.api.sdtypestring import SDTypeString

    types: dict[str, Callable[[], SDType]] = {
        'bool': SDTypeBool.sNew,
        'int': SDTypeInt.sNew,
        'int2': SDTypeInt2.sNew,
        'int3': SDTypeInt3.sNew,
        'int4': SDTypeInt4.sNew,
        'float': SDTypeFloat.sNew,
        'float2': SDTypeFloat2.sNew,
        'float3': SDTypeFloat3.sNew,
        'float4': SDTypeFloat4.sNew,
        'ColorRGBA': SDTypeColorRGBA.sNew,
        'string': SDTypeString.sNew,
    }
    return types[type_id]()


def _function_type_id(prop: SDProperty) -> str:
    """The type id _GETTERS reads a parameter or graph input with: its type's own, or int for an enum."""
    ptype = _type(prop)
    return 'int' if isinstance(ptype, SDTypeEnum) else ptype.getId()


def _graph_inputs(g: SDGraph) -> list[SDProperty]:
    """A graph's inputs, but its `$` parameters: a function graph's in the order Designer lists them, which is the order
    a call gives them."""
    return [p for p in g.getProperties(SDPropertyCategory.Input) if not p.getId().startswith('$')]


def _set_annotation(g: SDSBSCompGraph, prop: SDProperty, key: str, value: bool | float | str) -> None:
    """Set the annotation `key` of the graph input `prop`. A number goes in as an int on an int input (int to int4, an
    enum's too) and as a float on any other. Designer refused a float with SDApiError.InvalidValue on an int and an int2
    input (the inputs' check of an int input's range). Raises on a number that isn't whole for an int input, rather
    than cut it."""
    from sd.api.sdvaluebool import SDValueBool
    from sd.api.sdvaluefloat import SDValueFloat
    from sd.api.sdvalueint import SDValueInt
    from sd.api.sdvaluestring import SDValueString

    v: SDValue
    if isinstance(value, bool):
        v = SDValueBool.sNew(value)
    elif isinstance(value, (int, float)) and _function_type_id(prop).startswith('int'):
        if value != int(value):
            raise RuntimeError('the int input %s takes whole numbers, not %s %r' % (prop.getId(), key, value))
        v = SDValueInt.sNew(int(value))
    elif isinstance(value, (int, float)):
        v = SDValueFloat.sNew(float(value))
    else:
        v = SDValueString.sNew(str(value))
    g.setPropertyAnnotationValueFromId(prop, key, v)


def _refuse_a_taken_id(g: SDSBSCompGraph, input_id: str) -> None:
    if g.getPropertyFromId(input_id, SDPropertyCategory.Input) is not None:
        raise RuntimeError('graph already has an input %r; pick another input_id' % input_id)


def _new_input(
    g: SDSBSCompGraph,
    input_id: str,
    of: SDType,
    value: SDValue,
    label: str | None,
    minimum: float | None,
    maximum: float | None,
    step: float | None,
    group: str | None,
) -> SDProperty:
    """A new graph input of the type `of`, holding `value`, with its label and the settings given. Designer may give it
    another id: it makes total.1 total_1, or total_2 where total_1 is taken (REVIEW.md HLP-412). When a setting is
    refused, no input is left. A bool and a string input take no range: Designer refused each of min, max and step on
    them with SDApiError.InvalidValue."""
    if of.getId() in ('bool', 'string') and (minimum, maximum, step) != (None, None, None):
        raise RuntimeError('a %s input takes no min, max or step' % of.getId())
    inp = cast(SDProperty, g.newProperty(input_id, of, SDPropertyCategory.Input))
    try:
        g.setPropertyValue(inp, value)
        _set_annotation(g, inp, 'label', label or input_id.replace('_', ' ').capitalize())
        for key, val in (('min', minimum), ('max', maximum), ('step', step), ('group', group)):
            if val is not None:
                _set_annotation(g, inp, key, val)
    except (Exception, APIException):
        g.deleteProperty(inp)
        raise
    return inp


def expose_param(
    identifier: str | SDSBSCompGraph | None,
    node_id: str | None,
    param: str,
    input_id: str | None = None,
    label: str | None = None,
    default: Json = None,
    minimum: float | None = None,
    maximum: float | None = None,
    step: float | None = None,
    group: str | None = None,
) -> None:
    """Create a graph input with the parameter's own type and drive the parameter from it."""
    from sd.api.sdvaluestring import SDValueString

    g = _graph_to_edit(identifier)
    node = _node(g, node_id)
    prop = _parameter(node, node_id, param)
    where = _parameter_at(node_id, prop)
    _refuse_a_function(node, prop, where)
    ptype = _type(prop)
    is_enum = isinstance(ptype, SDTypeEnum)
    type_id = _function_type_id(prop)
    getter = _GETTERS.get(type_id)
    if getter is None:
        raise RuntimeError('parameters of type %s cannot be exposed by this tool' % type_id)
    input_id = input_id or param
    _refuse_a_taken_id(g, input_id)
    try:
        existing = node.getPropertyGraph(prop)  # an empty one is reused below
    except (Exception, APIException):
        existing = None
    driven = _driving_graph(node, prop)
    if driven is not None:
        _refuse_no_output(driven, where)
        _refuse_no_input(g, driven, where)
        raise RuntimeError(
            '%s is already driven by a function; replacing it would lose that logic. Edit the function by hand, or %s.'
            % (where, 'remove its graph input first' if _plain_binding(driven) is not None else _REPLACE)
        )
    from sd.api.sdvalueenum import SDValueEnum
    from sd.api.sdvalueint import SDValueInt

    # validate first; a parameter always has a value
    inherited = prop.getId() == '$outputsize' and _inherits_size(node, prop)
    if default is not None:
        _refuse_bad_size_on_input(node, prop, [default])
    value = _make_value(prop, default, inherited) if default is not None else _value(node, prop)
    if is_enum:
        value = SDValueInt.sNew(int(cast(SDValueEnum, value).get()))
    of = _new_type('int') if is_enum else ptype
    inp = _new_input(g, input_id, of, value, label, minimum, maximum, step, group)
    made = inp.getId()
    get: SDNode | None = None
    old_value = _value(node, prop)  # adding a function graph resets it to the default
    try:
        fg = existing or _new_function_graph(node, prop, where)
        get = _new_node(fg, 'sbs::function::' + getter)
        get.setInputPropertyValueFromId('__constant__', SDValueString.sNew(made))
        fg.setOutputNode(get, True)
    except (Exception, APIException):
        # leave nothing half-made: a function graph left on the parameter would count as "driven";
        # a reused empty one loses the node added to it (REVIEW.md HLP-15)
        _take_back_function(node, prop, existing, old_value, [get] if get is not None else [])
        g.deleteProperty(inp)  # don't leave an input that drives nothing
        raise
    print(
        'exposed %s as graph input %r (%s, default %r)%s'
        % (where, made, type_id, fmt(g.getPropertyValue(inp)), _changed('id', input_id, made))
    )


def add_input(
    identifier: str | SDSBSCompGraph | None,
    input_id: str,
    type_id: str,
    label: str | None = None,
    default: Json = None,
    minimum: float | None = None,
    maximum: float | None = None,
    step: float | None = None,
    group: str | None = None,
) -> None:
    """Create a graph input of a type of _GETTERS that drives nothing, for a function to read by its id. With no default
    it holds zero, false or an empty text: Designer gives a new input no value at all (measured for each type)."""
    g = _graph_to_edit(identifier)
    if type_id not in _GETTERS:
        raise RuntimeError('no graph input is of type %r: give one of %s' % (type_id, ', '.join(_GETTERS)))
    _refuse_a_taken_id(g, input_id)
    if default is None:
        size = 4 if type_id == 'ColorRGBA' else int(type_id[-1]) if type_id[-1].isdigit() else 0
        default = [0] * size if size else '' if type_id == 'string' else 0
    value = _plain_value(input_id, type_id, default)
    inp = _new_input(g, input_id, _new_type(type_id), value, label, minimum, maximum, step, group)
    made = inp.getId()
    print(
        'added graph input %r (%s, default %r)%s; a .sbsar leaves it out until a node feeding an output reads it'
        % (made, type_id, fmt(g.getPropertyValue(inp)), _changed('id', input_id, made))
    )


# the parameter whose newPropertyGraph crashed Designer 16.1, on a new curve node with nothing connected. Its value can
# be set, and a function on the curve's other bool, addressingrepeat, works
_CRASHING = ('sbs::compositing::curve', 'exposecurve')


_GRAPH_INSTANCE = 'sbs::compositing::sbscompgraph_instance'


def _takes_no_function(node: SDNode, prop: SDProperty) -> str | None:
    """Why no function works on `node`'s parameter `prop`, what Designer does there, or None where one does: Designer
    crashes as one is made (_CRASHING), or ignored one on an atomic node's `colorswitch` and put the default back (the
    user, 2026-12-23). A function on an instance's own input of that name works (a probe, not a check)."""
    definition, pid = _definition_id(node), prop.getId()
    if (definition, pid) == _CRASHING:
        return 'crashes as one is made there'
    if pid == 'colorswitch' and definition != _GRAPH_INSTANCE:
        return 'ignores one there and puts the default back'
    return None


def _refuse_a_function(node: SDNode, prop: SDProperty, where: str) -> None:
    """Raise where no function works on `node`'s parameter `prop` (_takes_no_function), which messages name `where`."""
    why = _takes_no_function(node, prop)
    if why is None:
        return
    # `set` refuses a parameter that has one
    first = 'delete the function it has (deletePropertyGraph in code), then ' if _driving_graph(node, prop) else ''
    raise RuntimeError('%s takes no function: Designer %s; %sset its value' % (where, why, first))


def _new_function_graph(node: SDNode, prop: SDProperty, where: str) -> SDGraph:
    """A new function graph on `node`'s parameter `prop`, which messages name `where`. Every function a tool makes on
    a parameter is made here. Refuses, before the call, where none works (_refuse_a_function), and where Designer makes
    none: sd types newPropertyGraph's result as optional, and a curve's or a gradient's parameters gave
    None (REVIEW.md HLP-244, HLP-249).

    It is made, deleted and made again, as deleting it puts the parameter back as a new node has it, its value and its
    inheritance. Made on any other, a function calling a function graph of the package computed in Designer, but the
    saved file didn't say which package holds that function graph: cooked, or opened again, the call was lost (REVIEW.md
    HLP-416). Writing the default back doesn't do: a $outputsize's is (8, 8), and a new node's holds (0, 0), inherited. A
    $ parameter then gets the inheritance it had, which keeps the call. A processor's own function holds no value, and
    keeps its calls as first made, so an empty one there stays, with the comments in it (REVIEW.md HLP-441)."""
    _refuse_a_function(node, prop, where)
    method = None
    if prop.getId().startswith('$'):  # which only a compositing node has
        method = cast(SDSBSCompNode, node).getPropertyInheritanceMethod(prop)
    fg = node.newPropertyGraph(prop, 'SDSBSFunctionGraph')
    if fg is None:
        raise RuntimeError("%s takes no function: Designer's newPropertyGraph made none" % where)
    if _is_processor_program(node, prop):
        return fg
    node.deletePropertyGraph(prop)
    fg = cast(SDGraph, node.newPropertyGraph(prop, 'SDSBSFunctionGraph'))
    if method is not None:
        cast(SDSBSCompNode, node).setPropertyInheritanceMethod(prop, method)
    return fg


def _driving_graph(node: SDNode, prop: SDProperty, strict: bool = False) -> SDGraph | None:
    """The function graph on a parameter that the tools must not overwrite, or None. An empty one
    (no nodes) drives nothing and holds nothing, so the stored value counts ($outputsize differs: GUIDE.md). One with nodes but no
    output node drives nothing either (_has_output), but setting the value would delete its nodes,
    so it is returned too. The states are measured: GUIDE.md, Functions: Exposing a parameter. One that can't be read is
    None too, or raises when `strict`, for a caller that would take None for no function (REVIEW.md HLP-424)."""
    try:
        fg: SDGraph | None = node.getPropertyGraph(prop)
    except (Exception, APIException):
        if strict:
            raise
        return None
    if fg is None or not len(fg.getNodes()):
        return None
    return fg


def _has_output(fg: SDGraph) -> bool:
    """Whether this function graph has an output node; without one it drives nothing."""
    return len(fg.getOutputNodes()) > 0


def _refuse_no_output(fg: SDGraph, where: str) -> None:
    """Raise if this function graph, on the parameter that messages name `where` (labels.py, _parameter_at), has no output
    node, instead of calling it what drives the value."""
    if not _has_output(fg):
        raise RuntimeError(
            '%s has a function with no output node: it drives nothing, and this would replace it. Give it an output '
            'node in Designer, %s, or delete it first (deletePropertyGraph in code).' % (where, _REPLACE)
        )


def _reads_no_input(g: SDSBSCompGraph, fg: SDGraph) -> bool:
    """Whether this function is one get node of a name that isn't an input of the graph. $ and # names are Designer's
    own, some of them properties of the graph, so they don't count."""
    source = _plain_binding(fg)
    return (
        source is not None
        and not str(source).startswith(('$', '#'))
        and g.getPropertyFromId(str(source), SDPropertyCategory.Input) is None
    )


def _driver_text(g: SDSBSCompGraph, fg: SDGraph) -> str:
    """What drives a parameter with this function, as a tool says it: a graph's input with its label and its group."""
    source = _plain_binding(fg)
    if source is None:
        return 'a function'
    if _reads_no_input(g, fg):
        return 'a function reading %r, which is not an input of this graph' % source
    if str(source).startswith(('$', '#')):
        return 'a function reading %r' % source
    return 'graph input %r%s' % (source, _input_label_text(g, str(source)))


# how a refusal offers set_function, in one wording, for a node's parameter (REVIEW.md HLP-231)
_REPLACE = 'replace the function with set_function'


def _replacing(*refs: str) -> str:
    """_REPLACE when set_function reaches the function of each of `refs` ('<node>.<param>', as _input_users gives
    them), else '': it doesn't reach an FX-Map's inner function ('<node> (FX-Map) <inner>.<param>') or one on the
    graph's own parameter ('graph.$<param>'), and refuses one on the parameters of _refuse_a_function (REVIEW.md
    HLP-422)."""
    refused = ('.colorswitch', '.' + _CRASHING[1])
    unreached = any(' (FX-Map) ' in ref or ref.startswith('graph.') or ref.endswith(refused) for ref in refs)
    return _REPLACE if refs and not unreached else ''


def _refuse_no_input(g: SDSBSCompGraph, fg: SDGraph, where: str) -> None:
    """Raise if this function reads a name that is no graph input, or one of Designer's own: there is nothing to set
    instead."""
    source = _plain_binding(fg)
    if source is None:
        return
    if _reads_no_input(g, fg):
        raise RuntimeError(
            '%s is driven by %s. Edit the function in Designer, %s, or delete it first (deletePropertyGraph in code).'
            % (where, _driver_text(g, fg), _REPLACE)
        )
    if str(source).startswith(('$', '#')):
        raise RuntimeError(
            '%s is driven by %s. Edit the function in Designer, or %s.' % (where, _driver_text(g, fg), _REPLACE)
        )


def _input_read(get: SDNode) -> str | None:
    """The input id a get node reads: its __constant__, a string, as fmt() shows it (its text, or '<...>' when it can't
    be read), or None when it has none (REVIEW.md HLP-184)."""
    shown = fmt(get.getInputPropertyValueFromId('__constant__'))
    return shown if isinstance(shown, str) else None


def _names_read(fg: SDGraph) -> set[str]:
    """The names the get_* nodes of the function graph `fg` read (_input_read), each once: inputs, input values (#name),
    Designer's variables ($name) and those of the function's own."""
    names = {_input_read(n) for n in _nodes(fg) if '::get_' in _definition_id(n)}
    return {name for name in names if name is not None}


def _plain_binding(fg: SDGraph) -> str | None:
    """The input id if this function graph is exactly what expose_param builds (one get_* node, its
    output), else None: a hand-written expression, a Pixel Processor function, an unfinished one."""
    nodes = _nodes(fg)
    if _has_output(fg) and len(nodes) == 1 and '::get_' in _definition_id(nodes[0]):
        return _input_read(nodes[0])
    return None


def _connected_nodes(fg: SDGraph) -> list[SDNode]:
    """The nodes of this function graph that feed its output node (none without one)."""
    seen: dict[str, SDNode] = {}
    todo = _output_nodes(fg)
    while todo:
        node = todo.pop()
        if node.getIdentifier() in seen:
            continue
        seen[node.getIdentifier()] = node
        todo.extend(_feeding(node))
    return list(seen.values())


def _delete_function(node: SDSBSCompNode, prop: SDProperty) -> None:
    """Delete a parameter's function graph. On a $ parameter that also switches its inheritance
    back to the node's default (measured on all six on a levels node and `$outputsize` on an instance node, tests/test_all_tools/facts/designer_scripts/function_states.py), so the inheritance is put back; the caller sets the value after it.
    Neither inheritance call raised in any of those cases, so neither has a guard (REVIEW.md HLP-207)."""
    method = node.getPropertyInheritanceMethod(prop) if prop.getId().startswith('$') else None
    node.deletePropertyGraph(prop)
    if method is not None:
        node.setPropertyInheritanceMethod(prop, method)


def _take_back_function(
    node: SDSBSCompNode, prop: SDProperty, existing: SDGraph | None, old_value: SDValue, added: list[SDNode]
) -> None:
    """After a failed build on a parameter's function, leave it as it was: the nodes `added` to the function graph
    `existing` are deleted, or with `existing` None the parameter's function graph is deleted and the value it reset
    put back. Raises nothing, so that the caller raises the failure. Each caller says what `existing` is (REVIEW.md
    HLP-227): expose_param passes getPropertyGraph's graph, an empty one it reused included, so only its added node
    goes; set_function passes _driving_graph's, None for an empty one too, so that one is deleted."""
    try:
        if existing is None:
            _delete_function(node, prop)
            node.setPropertyValue(prop, old_value)  # as it was (REVIEW.md HLP-21)
        else:
            for n in added:
                existing.deleteNode(n)
    except (Exception, APIException):
        pass


def _fx_map_graph(node: SDNode) -> SDGraph | None:
    """An FX-Map node's own graph, an SDSBSFxMapGraph; None for another node."""
    if _definition_id(node) != 'sbs::compositing::fxmaps':
        return None
    return cast(SDGraph | None, node.getReferencedResource())


def _fx_map_functions(node: SDNode, strict: bool = False) -> list[tuple[SDNode, SDProperty, SDGraph]]:
    """An FX-Map node's inner functions, which read its graph's inputs: (the inner node, parameter, function). `strict` as
    in _functions_of."""
    fx_graph = _fx_map_graph(node)
    inner_nodes = _nodes(fx_graph) if fx_graph is not None else []
    return [(inner, prop, fg) for inner in inner_nodes for prop, fg in _functions_of(inner, strict=strict)]


# a processor's own function, what the node computes, by the processor's definition
_PROGRAMS = {'sbs::compositing::pixelprocessor': 'perpixel', 'sbs::compositing::valueprocessor': 'function'}


def _is_processor_program(node: SDNode, prop: SDProperty) -> bool:
    """A Value or Pixel Processor's function, which is what the node computes: never a plain binding, whatever its size."""
    return _PROGRAMS.get(_definition_id(node)) == prop.getId()


def _saved_package(pkg: SDPackage) -> ElementTree.Element:
    """The package's file, as last saved. An empty element for a package never saved, or a file that can't be read."""
    try:
        return ElementTree.parse(pkg.getFilePath()).getroot()
    except (OSError, ElementTree.ParseError):
        return ElementTree.Element('package')


def _graph_parameter_functions(
    saved: ElementTree.Element, folder: str = 'pkg:///'
) -> Iterator[tuple[str, str, ElementTree.Element]]:
    """(graph's _address, parameter, function) of each function on a compositing graph's own parameters, in a package's
    file (`saved`, or the part of it that holds `folder`). SDGraph has no getPropertyGraph, so only the file has them,
    each parameter named without its $, which this puts back."""
    for child in saved:
        identifier = child.find('identifier')
        address = folder + (identifier.get('v', '') if identifier is not None else '')
        if child.tag == 'graph':
            for prm in child.iterfind('baseParameters/*'):
                name, function = prm.find('name'), prm.find('paramValue/dynamicValue')
                if name is not None and function is not None:
                    yield address, '$' + name.get('v', ''), function
        elif child.tag in ('content', 'group'):
            yield from _graph_parameter_functions(child, address + '/' if child.tag == 'group' else folder)


# What a value set on a graph's own parameter does to its function, measured on $outputsize, $randomseed and $format, at
# each inheritance: the value the parameter shows leaves it there, whatever the function computes, and any other replaces
# it. An Undo brings it back, but the next save can lose its call of a function graph (_lost_calls).

# what a refusal over such functions adds, its %s naming them
_READ_FROM_THE_FILE = (
    " The %s is read from the package's file, as last saved: save the package once it is gone. A value other than the one "
    'shown replaces such a function: apply_edits\' set op on "graph", in a call naming that graph. set_graph_size '
    "replaces one on the graph's size, which that op refuses while the size follows the graph's parent."
)
# what ends the line of a value set there
_REPLACED = '; this replaces the function last saved there, if it is still there'
_NOT_REPLACED = '; this value, the one shown, leaves the function last saved there, if it is still there'


def _own_functions(g: SDSBSCompGraph) -> dict[str, ElementTree.Element]:
    """The functions on the graph's own parameters in its package's file, as last saved, by the parameter. A file with
    none, on any graph, isn't parsed: describe_graph asks each time, and in Designer the parse of 3.8 MB took 70 to 410
    ms, and this look at its text 2 to 10 (a probe, not a check)."""
    pkg, address = g.getPackage(), _address(g)
    try:
        with open(pkg.getFilePath(), 'rb') as f:
            parts = f.read().split(b'<baseParameters>')[1:]
    except OSError:  # never saved, or gone
        return {}
    if not any(b'<dynamicValue' in part.partition(b'</baseParameters>')[0] for part in parts):
        return {}
    functions = _graph_parameter_functions(_saved_package(pkg))
    return {name: function for graph, name, function in functions if graph == address}


def _saved_function_on(g: SDSBSCompGraph, parameter: str) -> bool:
    """Whether the graph's own `parameter` holds a function, in the package's file as last saved. Only a $ parameter can,
    not a graph input."""
    return parameter.startswith('$') and parameter in _own_functions(g)


def _print_own_parameters(g: SDSBSCompGraph, size: str) -> None:
    """Print `size`, a tool's line of the graph's size, saying when a function computes it, then a line naming the
    graph's other own parameters that one computes: the values the graph shows of them aren't those computed. From the
    package's file, as last saved, so a function made or replaced since doesn't show as such. One with no output node
    has no <rootnode> there, and computes nothing (measured on $outputsize, a probe, not a check)."""
    computed = {name for name, function in _own_functions(g).items() if function.find('rootnode') is not None}
    print(size + ('; a function computes it, as last saved' if '$outputsize' in computed else ''))
    others = sorted(computed - {'$outputsize'})
    if others:
        print("the graph's own parameters that a function computes, as last saved: " + ', '.join(others))


def _graph_parameter_callers(pkg: SDPackage, address: str) -> list[str]:
    """'<graph>.$<parameter>' of each function on a compositing graph's own parameter that calls the function graph at
    `address` (_address) in this package, from its file as last saved. The file names a called function graph by its
    address and the package's number there, the one of the dependency '?himself'."""
    saved = _saved_package(pkg)
    own = saved.find('dependencies/dependency/filename[@v="?himself"]/../uid')
    if own is None:
        return []
    called = '%s?dependency=%s' % (address, own.get('v'))
    callers = [
        (graph, parameter)
        for graph, parameter, function in _graph_parameter_functions(saved)
        if any(text.get('v') == called for text in function.iter('constantValueString'))
    ]
    names = _names_at(pkg, {graph for graph, _ in callers})
    return ['%s.%s' % (names[graph], parameter) for graph, parameter in callers]


def _graph_parameter_reads(g: SDSBSCompGraph, connected_only: bool, plain_only: bool = False) -> dict[str, list[str]]:
    """input id -> ['graph.$<parameter>'] for functions on the graph's own parameters, read from the package's file, as
    last saved: a package never saved has none to read. plain_only, with connected_only: only functions that are nothing
    but that read."""
    reads: dict[str, list[str]] = {}
    for name, function in _own_functions(g).items():
        nodes = {cast(ElementTree.Element, n.find('uid')).get('v'): n for n in function.iter('paramNode')}
        if connected_only:
            wired: dict[str | None, ElementTree.Element] = {}
            rootnode = function.find('rootnode')
            todo = [rootnode.get('v')] if rootnode is not None else []
            while todo:
                uid = todo.pop()
                if uid in nodes and uid not in wired:
                    wired[uid] = nodes[uid]
                    todo.extend(c.get('v') for c in nodes[uid].findall('connections/connection/connRef'))
            nodes = wired
        if plain_only and len(nodes) != 1:
            continue
        for node in nodes.values():
            kind = node.find('function')
            if kind is not None and kind.get('v', '').startswith('get_'):
                for read in node.iter('constantValueString'):
                    reads.setdefault(read.get('v', ''), []).append('graph.%s' % name)
    return reads


def _functions_of(
    node: SDNode, inputs: list[SDProperty] | None = None, strict: bool = False
) -> list[tuple[SDProperty, SDGraph]]:
    """A node's parameters that have a function graph, with it. `inputs`: the node's input properties, when the caller
    has read them already. A graph that can't be read is left out, or raises when `strict`, as in _driving_graph."""
    found = []
    for prop in node.getProperties(SDPropertyCategory.Input) if inputs is None else inputs:
        if prop.isConnectable():
            continue
        try:
            fg = node.getPropertyGraph(prop)
        except (Exception, APIException):
            if strict:
                raise
            fg = None
        if fg is not None:
            found.append((prop, fg))
    return found


def _named_functions(node: SDNode) -> list[tuple[str, SDGraph]]:
    """A node's functions, and those of the nodes inside an FX-Map, each with its parameter as a message names it. One
    that can't be read raises."""
    named = [(prop.getId(), fg) for prop, fg in _functions_of(node, strict=True)]
    for inner, prop, fg in _fx_map_functions(node, strict=True):
        named.append(('%s of its node %s' % (prop.getId(), inner.getIdentifier()), fg))
    return named


def _input_users(
    g: SDSBSCompGraph, plain_only: bool = False, connected_only: bool = False
) -> dict[str | None, list[str]]:
    """input id -> ['node.param', ...] for parameters whose function has a get node naming it. With
    plain_only, only those that are nothing but that read; with connected_only, only get nodes that
    feed the function's output, which are the ones that affect the value. An FX-Map's functions count,
    as refs with its node's id and "(FX-Map)", never plain."""
    users: dict[str | None, list[str]] = {}

    def read(fg: SDGraph, ref: str) -> None:
        for fnode in _connected_nodes(fg) if connected_only else _nodes(fg):
            if '::get_' in _definition_id(fnode):
                refs = users.setdefault(_input_read(fnode), [])
                if ref not in refs:  # one function can read an input twice
                    refs.append(ref)

    for node in _nodes(g):
        for prop, fg in _functions_of(node):
            ref = '%s.%s' % (node.getIdentifier(), prop.getId())
            if plain_only:
                name = _plain_binding(fg)
                if name is not None and not _is_processor_program(node, prop):
                    users.setdefault(name, []).append(ref)
            else:
                read(fg, ref)
        if not plain_only:  # never plain, so never unbound
            for inner, prop, fg in _fx_map_functions(node):
                read(fg, '%s (FX-Map) %s.%s' % (node.getIdentifier(), inner.getIdentifier(), prop.getId()))
    if not plain_only:  # never plain: nothing can unbind them through the API
        for input_id, refs in _graph_parameter_reads(g, connected_only).items():
            users.setdefault(input_id, []).extend(refs)
    return users


def _inherits_size(owner: SDSBSCompNode | SDSBSCompGraph, prop: SDProperty) -> bool:
    """Whether a node's or the graph's $outputsize isn't Absolute, so that its value is an offset."""
    from sd.api.sdproperty import SDPropertyInheritanceMethod

    return bool(owner.getPropertyInheritanceMethod(prop) != SDPropertyInheritanceMethod.Absolute)


def _offset_note(node: SDSBSCompNode | SDSBSCompGraph, prop: SDProperty) -> str:
    """For a refusal sending the agent to the graph input that drives a node's $outputsize."""
    if prop.getId() == '$outputsize' and _inherits_size(node, prop):
        return '; while this node inherits its size, a graph input bound to it is a log2 offset (0 keeps the size, 1 doubles it)'
    return ''


def _refuse_bad_size_on_input(target: SDSBSCompNode | SDSBSCompGraph, prop: SDProperty, values: Sequence[Json]) -> None:
    """Values for what only binds a $outputsize: an input of the graph `target`, or a parameter of the instance node
    `target`, which is an input of the graph it references (that one level). What it binds is a node's size or the
    graph's own, read as last saved since the API can't. An input read through other function nodes isn't a size, so it
    isn't checked; nor is an input of `target` bound to an instance's parameter, which only that instance's graph
    shows to be a size."""
    input_id = prop.getId()
    if input_id.startswith('$') or _type(prop).getId() != 'int2':
        return
    graph = target if isinstance(target, SDSBSCompGraph) else target.getReferencedResource()
    if not isinstance(graph, SDSBSCompGraph):
        return
    owners: list[tuple[SDSBSCompNode | SDSBSCompGraph, str]] = [
        (_node(graph, ref.split('.', 1)[0]), 'it drives $outputsize')
        for ref in _input_users(graph, plain_only=True).get(input_id, [])
        if ref.endswith('.$outputsize')
    ]
    if 'graph.$outputsize' in _graph_parameter_reads(graph, True, plain_only=True).get(input_id, []):
        owners.append(
            (
                graph,
                'as last saved it drives $outputsize of the graph it belongs to; '
                "save that graph's package if that has changed",
            )
        )
    for owner, how in owners:
        inherited = _inherits_size(owner, _size_property(owner))
        for value in values:
            _make_value(prop, value)  # the length and the numbers are checked here
            # the cast: an int2's two numbers, as _make_value took them
            _refuse_bad_size(
                '%s (%s)' % (input_id, how), [int(v) for v in cast(Sequence[str | float], value)], value, inherited
            )


def _default_size(g: SDSBSCompGraph) -> str:
    """The end of an overridable graph's size line. Designer gives -2147483648 for a graph with no default size set, as
    most graphs of its library (10 of 13 looked at, 2026-12-28)."""
    x = g.getDefaultParentSize().x
    return 'default %d px' % x if x > 0 else 'no default size set'


def list_graph_inputs(identifier: str | SDSBSCompGraph | None = None) -> None:
    g = find_graph(identifier, library=True)
    size_prop = _size_property(g)
    method = g.getPropertyInheritanceMethod(size_prop)
    if method == method.__class__.RelativeToParent:
        size = 'overridable, ' + _default_size(g)
    else:
        size = 'fixed, log2 %s' % (fmt(g.getPropertyValue(size_prop)),)
    if _is_library_package(g.getPackage()):
        print('graph ' + _read_name(g))
    _print_own_parameters(g, 'size: ' + size)
    users = _input_users(g, connected_only=True)
    inputs = _graph_inputs(g)
    if not inputs:
        print('no graph inputs')
    for inp in inputs:
        notes = []
        for key in ('label', 'min', 'max', 'step', 'group'):
            v = _input_setting(g, inp, key)
            if v not in (None, ''):
                notes.append('%s=%r' % (key, v))
        print(
            '%s (%s) = %r  %s  drives: %s'
            % (
                inp.getId(),
                _type(inp).getId(),
                fmt(g.getPropertyValue(inp)),
                ' '.join(notes),
                ', '.join(users.get(inp.getId(), [])) or '-',
            )
        )


def remove_graph_input(identifier: str | SDSBSCompGraph | None, input_id: str) -> None:
    """Delete a graph input; parameters bound to it (as expose_param does) keep its current
    value as a constant. Refuses while another function (an expression, a Pixel Processor, one with
    no output node yet) still reads it, since removing the input would break that function."""
    g = _graph_to_edit(identifier)
    inp = g.getPropertyFromId(input_id, SDPropertyCategory.Input)
    if inp is None or input_id.startswith('$'):
        raise RuntimeError('graph has no input %r' % input_id)
    plain = _input_users(g, plain_only=True).get(input_id, [])
    other = [ref for ref in _input_users(g).get(input_id, []) if ref not in plain]
    if other:
        reading = _input_users(g, connected_only=True).get(input_id, [])
        idle = [ref for ref in other if ref not in reading]
        offer = _replacing(*other)
        own = ', '.join(ref for ref in other if ref.startswith('graph.'))
        raise RuntimeError(
            'input %r is read inside the functions of %s; edit those by hand first%s (nothing was changed)%s%s'
            % (
                input_id,
                ', '.join(other),
                ', or %s' % offer if offer else '',
                '. %s: no effect on the output today, but a later edit could connect it' % ', '.join(idle)
                if idle
                else '',
                '.' + _READ_FROM_THE_FILE % ('function of ' + own) if own else '',
            )
        )
    value = _value(g, inp)
    # every value built before anything is deleted: an int set on an enum parameter is accepted whatever it is, and
    # leaves a value that can't be read back
    kept = []
    for ref in plain:
        nid, pid = ref.split('.', 1)
        node = _node(g, nid)  # found by _input_users just above
        prop = cast(SDProperty, node.getPropertyFromId(pid, SDPropertyCategory.Input))  # found there too
        same_type = _type(prop).getId() == _type(inp).getId()
        try:
            kept.append((ref, node, prop, value if same_type else _make_value(prop, fmt(value))))
        except (Exception, APIException) as e:
            raise RuntimeError(
                "%s can't keep input %r's value %r (%s); set a value it can hold first (nothing was changed)"
                % (ref, input_id, fmt(value), e)
            ) from e
    for ref, node, prop, new_value in kept:
        _delete_function(node, prop)
        try:
            node.setPropertyValue(prop, new_value)
        except (Exception, APIException) as e:
            print('WARNING: %s is at its default; could not set %r (%s)' % (ref, fmt(new_value), e))
        print('unbound %s (kept value %r)' % (ref, fmt(node.getPropertyValue(prop))))
    g.deleteProperty(inp)
    print('removed graph input', input_id)


def set_graph_size(identifier: str | SDSBSCompGraph | None, size_log2: int, overridable: bool = True) -> None:
    """overridable: size follows the parent (render_sbs size_log2 / $outputsize can change it),
    with 2^size_log2 as default. Otherwise the size is fixed. Either way a function on the size is replaced."""
    from sd.api.sdbasetypes import int2
    from sd.api.sdproperty import SDPropertyInheritanceMethod
    from sd.api.sdvalueint2 import SDValueInt2

    _refuse_bad_size('size_log2', [size_log2], size_log2)
    g = _graph_to_edit(identifier)
    prop = _size_property(g)
    replaced = _REPLACED if _saved_function_on(g, '$outputsize') else ''
    g.setPropertyInheritanceMethod(prop, SDPropertyInheritanceMethod.Absolute)
    for log2 in (0, 1, size_log2):  # one of 0 and 1 isn't the value shown, which leaves a function there
        g.setPropertyValue(prop, SDValueInt2.sNew(int2(log2, log2)))
    if overridable:
        g.setPropertyInheritanceMethod(prop, SDPropertyInheritanceMethod.RelativeToParent)
        g.setDefaultParentSize(int2(2**size_log2, 2**size_log2))
        g.setPropertyValue(prop, SDValueInt2.sNew(int2(0, 0)))
        print('size: overridable, default %d px%s' % (g.getDefaultParentSize().x, replaced))
    else:
        print('size: fixed %d px%s' % (2**size_log2, replaced))
