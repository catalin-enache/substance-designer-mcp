"""node_stats' `steps` (ROADMAP item 146): the values of a Pixel Processor's named steps, read on a copy of the node that a
call makes in its graph and deletes, so that the node, its function and the text it keeps stay as they are. The server
compiles the copy's function from that text (function_compiler.compile_steps) between the two jobs: steps_target, which
gives the text, then dump_steps. The copy's own `$format` and colorswitch let its output hold four numbers of the steps
as computed."""

from .core import (
    SDNode,
    SDProperty,
    SDSBSCompGraph,
    SDSBSCompNode,
    SDTexture,
    _as_sent,
    _definition_id,
    _graph_to_edit,
    cast,
    json,
    node_kind,
    os,
)
from .describe import (
    _leaving_no_node,
    _with_node_texture,
    _write_pixels,
)
from .edits import _made_absolute, _make_value, _node
from .function_nodes import _package_functions
from .functions import (
    _build_nodes,
    _FunctionNode,
    _laid_out,
    _Target,
    _target_of,
)
from .graph_inputs import _new_function_graph
from .node_copies import _copy_inputs, _copy_parameters, _new_like, _same, refuse_a_copy

_TO_COPY_FIRST = (
    ': node_stats reads a step on a copy of the node, made in its graph and deleted. Copy the graph into a package of '
    'your own first'
)
# the nodes whose functions give no pixel, each with how the refusal goes on after naming the node
_NO_PIXELS = {
    'sbs::compositing::valueprocessor': 'is a Value Processor, whose function gives one value, not one at each pixel',
    'sbs::compositing::fxmaps': "is an FX-Map, whose functions aren't computed at each pixel",
}
# what the copy doesn't take from the node: four numbers a pixel, each a 32-bit float
_AS_READ: dict[str, bool | str] = {'colorswitch': True, '$format': 'hdr_high_precision'}


def steps_target(identifier: str | SDSBSCompGraph | None, node_id: str) -> None:
    """Prints FUNCTION_TARGET=<json>, the target of a Pixel Processor's function with the text it keeps (_target_of).
    Refuses any other node."""
    g = _graph_to_edit(identifier, _TO_COPY_FIRST)
    node = _node(g, node_id)
    definition = _definition_id(node)
    if definition != 'sbs::compositing::pixelprocessor':
        why = _NO_PIXELS.get(definition, 'is %s, which has no function computed at each pixel' % node_kind(node))
        raise RuntimeError("node %s %s: steps reads those of a Pixel Processor's function" % (node_id, why))
    print('FUNCTION_TARGET=' + json.dumps(_target_of(g, node_id, None, held=True)[2]))


def dump_steps(
    identifier: str | SDSBSCompGraph | None,
    target: _Target,
    nodes: list[_FunctionNode],
    reads: list[int],
    out_dir: str,
) -> None:
    """Computes a copy of the node of `target` with a function of `nodes`, giving in turn each of `reads`, indices of
    nodes (function_compiler.Steps). Writes the pixels of read k as <k>.raw in `out_dir`, and prints a STEPS= line for
    each, their layout. `target` must be as steps_target gave it: nothing is made otherwise. The copy is deleted, also
    after an error or an abort."""
    g = _graph_to_edit(identifier, _TO_COPY_FIRST)
    node, _, now = _target_of(g, target['node'], None, held=True)
    if _as_sent(now) != target:
        raise RuntimeError('node %s changed as node_stats read its function: call it again' % target['node'])
    refuse_a_copy(target['node'], node, '')

    def read() -> None:
        copy = cast(SDSBSCompNode, _new_like(g, node))
        _copy_parameters(node, copy, {}, without=('perpixel', *_AS_READ))
        for pid, value in _AS_READ.items():
            prop = _same(copy, pid)
            _made_absolute(copy, prop)
            copy.setPropertyValue(prop, _make_value(prop, value))
        _copy_inputs(node, copy, links=True)
        named = 'the copy of node %s' % target['node']
        fg = _new_function_graph(copy, _same(copy, 'perpixel'), named)
        built: list[SDNode] = []
        _build_nodes(fg, nodes, _laid_out(nodes), _package_functions(g.getPackage()), built)
        for k, output in enumerate(reads):

            def write(texture: SDTexture, _: SDProperty, k: int = k) -> None:
                print('STEPS=' + json.dumps(_write_pixels(texture, os.path.join(out_dir, '%d.raw' % k))))

            fg.setOutputNode(built[output], True)
            _with_node_texture(g, copy, None, write, named, feeds_nothing=True)

    _leaving_no_node(g, read)
