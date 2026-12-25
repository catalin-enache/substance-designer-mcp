"""Trying values of parameters on the user's graph, each put back after: sweep_param's values of one parameter, and
fit_to_reference's of several at once. One loop sets, computes and puts back for both (_try_values)."""

from .core import (
    APIException,
    Json,
    NamedTuple,
    SDNode,
    SDProperty,
    SDPropertyCategory,
    SDPropertyInheritanceMethod,
    SDSBSCompGraph,
    SDSBSCompNode,
    SDTexture,
    SDValue,
    Sequence,
    _address,
    _definition_id,
    _graph_to_edit,
    _type,
    _value,
    cast,
    fmt,
    json,
    os,
)
from .describe import _output_to_read, _with_node_texture
from .edits import _absolute_on_set, _make_value, _node, _target
from .graph_inputs import (
    _READ_FROM_THE_FILE,
    _REPLACE,
    _driving_graph,
    _offset_note,
    _plain_binding,
    _refuse_a_function,
    _refuse_bad_size_on_input,
    _refuse_no_input,
    _refuse_no_output,
    _saved_function_on,
)


class _Tried(NamedTuple):
    """A parameter whose values are tried, as it was before: its name ('<node>.<param>'), the node or graph it belongs
    to, itself, its value, and its inheritance when the tries need another, else None."""

    name: str
    target: SDSBSCompNode | SDSBSCompGraph
    prop: SDProperty
    original: SDValue
    inherit: SDPropertyInheritanceMethod | None


def _parameter_to_try(
    g: SDSBSCompGraph, node_id: str | None, param: str, verb: str
) -> tuple[SDSBSCompNode | SDSBSCompGraph, SDProperty]:
    """The parameter `param` of a node, or of the graph itself when node_id == 'graph' (a graph input), and what it
    belongs to. Refused when there is none, or when something drives it: `verb` says what to do with that instead."""
    target = _target(g, node_id)
    prop = target.getPropertyFromId(param, SDPropertyCategory.Input)
    if prop is None or prop.isConnectable():
        raise RuntimeError('%r is not a parameter of %s; see describe_node / list_graph_inputs' % (param, node_id))
    if node_id == 'graph' and _saved_function_on(g, param):  # which _put_back couldn't bring back (REVIEW.md HLP-435)
        raise RuntimeError(
            'graph.%s holds a function, which a value tried would replace for good.%s'
            % (param, _READ_FROM_THE_FILE % 'function')
        )
    driven = _driving_graph(cast(SDNode, target), prop) if node_id != 'graph' else None
    if driven is not None:
        _refuse_a_function(cast(SDNode, target), prop, '%s.%s' % (node_id, param))
        _refuse_no_output(driven, node_id, param)
        _refuse_no_input(g, driven, node_id, param)
        raise RuntimeError(
            '%s.%s is driven by a graph input or function; %s the graph input '
            'instead (node_id="graph", param=<input id>, see list_graph_inputs)%s%s'
            % (
                node_id,
                param,
                verb,
                _offset_note(target, prop),
                # a function, which set_function replaces (REVIEW.md HLP-230)
                '; or ' + _REPLACE if _plain_binding(driven) is None else '',
            )
        )
    return target, prop


def _before(name: str, target: SDSBSCompNode | SDSBSCompGraph, prop: SDProperty, absolute: bool) -> _Tried:
    """The parameter as it is, before its tries. `absolute`: they need it Absolute, as $outputsize and $format only take
    effect when not inherited."""
    kept = absolute and hasattr(target, 'getPropertyInheritanceMethod')
    return _Tried(name, target, prop, _value(target, prop), target.getPropertyInheritanceMethod(prop) if kept else None)


def _put_back(tried: _Tried) -> None:
    """The parameter as it was: its inheritance first, as changing it resets the value to the default (REVIEW.md
    HLP-26), then its value, even if putting the inheritance back fails. Then says so: the server warns that the
    parameter may not be back without that line, which tries stopped by an error say too (REVIEW.md SRV-2, HLP-179).
    Run twice, it sets the same again, and says it again."""
    name, target, prop, original, inherit = tried
    try:
        if inherit is not None:
            target.setPropertyInheritanceMethod(prop, inherit)
    finally:
        target.setPropertyValue(prop, original)
    print('restored %s to %r' % (name, fmt(original)))


def _try_values(
    g: SDSBSCompGraph,
    parameters: Sequence[_Tried],
    tries: Sequence[Sequence[SDValue]],
    view: SDNode,
    output: str | None,
    out_dir: str,
) -> None:
    """For each of `tries`, its values one per parameter: sets them, then dumps the raw pixels of `view`'s output as
    <index>.raw in `out_dir` and prints a SWEEP= line, its layout and the values as the parameters hold them. A
    parameter with an `inherit` is Absolute meanwhile. Then puts every parameter back, also after an error or an abort.
    One that can't be put back leaves the others put back, and its error is raised. Prints TRYING before the first
    change: without that line, a job that failed set nothing (server_tools/sweep.py, _set_any)."""
    import ctypes

    waiting = dict(enumerate(parameters))  # the parameters not put back yet

    def put_back() -> None:
        failed: BaseException | None = None
        for i, parameter in list(waiting.items()):
            try:
                _put_back(parameter)
                del waiting[i]
            except (Exception, APIException) as e:
                failed = failed or e
        if failed is not None:
            raise failed

    print('TRYING')
    try:  # from the first change on: an abort landing on a `try:` line isn't caught by its `finally`
        try:
            for parameter in parameters:
                if parameter.inherit is not None:
                    parameter.target.setPropertyInheritanceMethod(parameter.prop, SDPropertyInheritanceMethod.Absolute)
            for i, values in enumerate(tries):
                for parameter, value in zip(parameters, values, strict=True):
                    parameter.target.setPropertyValue(parameter.prop, value)

                def use(texture: SDTexture, out_prop: SDProperty, i: int = i) -> None:
                    size = texture.getSize()
                    pitch = texture.getRowPitch()
                    with open(os.path.join(out_dir, '%d.raw' % i), 'wb') as f:
                        f.write(ctypes.string_at(texture.getPixelBufferAddress(), pitch * size.y))
                    print(
                        'SWEEP='
                        + json.dumps(
                            {
                                'index': i,
                                'values': [fmt(p.target.getPropertyValue(p.prop)) for p in parameters],
                                'width': size.x,
                                'height': size.y,
                                'pitch': pitch,
                                'bpp': texture.getBytesPerPixel(),
                                'format': str(texture.getPixelFormat()).split('.')[-1],
                            }
                        )
                    )

                _with_node_texture(g, view, output, use)
        finally:
            put_back()
    except BaseException:
        # the plugin raises an abort at a traced line, then stops tracing: landed in the put-back, it skipped the rest
        # of it. Here, untraced, it is done again for the parameters it wasn't (REVIEW.md HLP-177)
        if waiting:
            put_back()
        raise


def sweep_param(
    identifier: str | SDSBSCompGraph | None,
    node_id: str | None,
    param: str,
    values: list[Json],  # checked by _make_value
    out_dir: str,
    view_node: str | None = None,
    output: str | None = None,
) -> None:
    """Set `param` on `node_id` (or graph input when node_id == 'graph') to each value, dump the
    raw pixels of `view_node` (default: the same node) per value, then restore the original."""
    g = _graph_to_edit(identifier)
    target, prop = _parameter_to_try(g, node_id, param, 'sweep')
    _refuse_bad_size_on_input(target, prop, values)  # before any value is set
    view = _node(g, view_node or node_id) if (view_node or node_id != 'graph') else None
    if view is None:
        raise RuntimeError('sweeping a graph input needs view_node (the node to look at)')
    made = [[_make_value(prop, value)] for value in values]  # all of them before anything changes
    tried = _before('%s.%s' % (node_id or 'graph', param), target, prop, param.startswith('$'))
    _try_values(g, [tried], made, view, output, out_dir)


def _parameter_to_fit(g: SDSBSCompGraph, node_id: str, param: str) -> _Tried:
    """A parameter fit_to_reference tries values of, a float or an int: any other is refused. A $ parameter's inheritance
    follows apply_edits' set op, so that a value tried gives what the same one set gives: a seed keeps its own."""
    target, prop = _parameter_to_try(g, node_id, param, 'fit')
    kind = _type(prop).getId()
    if kind not in ('float', 'int'):
        raise RuntimeError(
            '%s.%s is of type %s, and fit_to_reference takes a parameter of one number, a float or an int. An hsl '
            "node's hue, saturation and luminosity are such ones. Or drive this parameter, if not a colorswitch, from a "
            'float graph input with set_function, and fit that input' % (node_id, param, kind)
        )
    return _before('%s.%s' % (node_id, param), target, prop, _absolute_on_set(param))


HSL = 'sbs::compositing::hsl'


def parameters_to_fit(
    identifier: str | None, parameters: list[tuple[str, str]], view_node: str, output: str | None
) -> None:
    """Prints CURRENT=, the graph's address, by which each batch of tries finds it again, and the kind and value of each
    of fit_to_reference's parameters, given as (node_id, param), a float as Designer holds it. The kind is its type, but
    'hue' for the hue of an HSL node, whose values go round (GUIDE.md, Library node facts). A graph input that drives one
    isn't told apart. Changes nothing, and refuses what try_values would."""
    g = _graph_to_edit(identifier)
    _output_to_read(_node(g, view_node), output)
    shown = []
    for node_id, param in parameters:
        tried = _parameter_to_fit(g, node_id, param)
        kind = _type(tried.prop).getId()
        if node_id != 'graph' and param == 'hue' and _definition_id(cast(SDNode, tried.target)) == HSL:
            kind = 'hue'
        shown.append([kind, fmt(tried.original, raw=True)])
    print('CURRENT=' + json.dumps({'graph': _address(g), 'parameters': shown}))


def try_values(
    identifier: str | None,
    parameters: list[tuple[str, str]],
    tries: list[list[float]],
    out_dir: str,
    view_node: str,
    output: str | None = None,
) -> None:
    """One batch of fit_to_reference's tries (_try_values), each the values of the parameters given as (node_id, param),
    in their order."""
    g = _graph_to_edit(identifier)
    view = _node(g, view_node)
    tried = [_parameter_to_fit(g, node_id, param) for node_id, param in parameters]
    made = [[_make_value(p.prop, value) for p, value in zip(tried, values, strict=True)] for values in tries]
    _try_values(g, tried, made, view, output, out_dir)
