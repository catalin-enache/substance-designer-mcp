"""Runs inside Designer (run_designer_script), for node_copies' checks of a copy op's constants, which read what no tool
makes. In the graph ARGS['graph'], whose float input ARGS['k'] gives 0.25:
- changes by hand the function of the Pixel Processor ARGS['changed']: its first constant becomes 0.9;
- makes a Pixel Processor for each of `functions` below, which its name says, and the function graphs they call. None
  keeps a text.

Prints `<NAME>=` and the node's id for each."""

from collections.abc import Callable
from typing import TypedDict, cast

import sd
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sbs.sdsbsfunctiongraph import SDSBSFunctionGraph
from sd.api.sdgraph import SDGraph
from sd.api.sdnode import SDNode
from sd.api.sdproperty import SDProperty, SDPropertyCategory
from sd.api.sdtypefloat import SDTypeFloat
from sd.api.sdvaluebool import SDValueBool
from sd.api.sdvaluefloat import SDValueFloat
from sd.api.sdvaluestring import SDValueString


class Args(TypedDict):
    graph: str
    k: str
    changed: str


ARGS: Args = globals()['ARGS']
IN, OUTPUT = SDPropertyCategory.Input, 'unique_filter_output'
K = ARGS['k']
packages = sd.getContext().getSDApplication().getPackageMgr().getUserPackages()
graph = cast(SDSBSCompGraph, next(r for p in packages if (r := p.findResourceFromUrl(ARGS['graph'])) is not None))


def made(fg: SDGraph, definition: str, constant: float | str | None = None, **links: SDNode) -> SDNode:
    """A new node of `fg` holding `constant`, each input of `links` fed by a node."""
    node: SDNode = fg.newNode('sbs::function::' + definition)
    if constant is not None:
        value = SDValueString.sNew(constant) if isinstance(constant, str) else SDValueFloat.sNew(constant)
        node.setInputPropertyValueFromId('__constant__', value)
    for pid, feeding in links.items():
        feeding.newPropertyConnectionFromId(OUTPUT, node, pid)
    return node


def called(name: str, body: Callable[[SDGraph], SDNode], *inputs: str) -> SDSBSFunctionGraph:
    """A new function graph of the package, giving what `body` makes, with float inputs."""
    fn = SDSBSFunctionGraph.sNew(graph.getPackage())
    fn.setIdentifier(name)
    for i in inputs:
        fn.newProperty(i, SDTypeFloat.sNew(), IN)
    fn.setOutputNode(body(fn), True)
    return fn


def set_first(fg: SDGraph, value: float, then: SDNode) -> SDNode:
    """K set to `value`, then the node `then`."""
    return made(fg, 'sequence', seqin=made(fg, 'set', K, value=made(fg, 'const_float1', value)), seqlast=then)


def call(fg: SDGraph, fn: SDSBSFunctionGraph, **links: SDNode) -> SDNode:
    node = cast(SDNode, fg.newInstanceNode(fn))
    for pid, feeding in links.items():
        feeding.newPropertyConnectionFromId(OUTPUT, node, pid)
    return node


def squared(fg: SDGraph) -> SDNode:
    """One get node feeding both inputs of a node, and another that feeds nothing."""
    made(fg, 'get_float1', K)
    k = made(fg, 'get_float1', K)
    return made(fg, 'mul', a=k, b=k)


reads = called('mcp_selftest_reads', lambda fg: made(fg, 'get_float1', K))
own = called('mcp_selftest_own', lambda fg: made(fg, 'get_float1', K), K)
sets = called('mcp_selftest_sets', lambda fg: set_first(fg, 0.6, made(fg, 'const_float1', 0.0)))
functions: dict[str, Callable[[SDGraph], SDNode]] = {
    'SQUARED': squared,
    'SET': lambda fg: set_first(fg, 0.7, made(fg, 'get_float1', K)),
    'CALLED': lambda fg: call(fg, reads),
    'GIVEN': lambda fg: call(fg, own, **{K: made(fg, 'const_float1', 0.9)}),
    'BOTH': lambda fg: made(fg, 'add', a=call(fg, reads), b=made(fg, 'get_float1', K)),
    'SET_IN_A_CALL': lambda fg: made(fg, 'sequence', seqin=call(fg, sets), seqlast=made(fg, 'get_float1', K)),
}
for name, function in functions.items():
    node = graph.newNode('sbs::compositing::pixelprocessor')
    node.setInputPropertyValueFromId('colorswitch', SDValueBool.sNew(False))
    fg = cast(
        SDGraph, node.newPropertyGraph(cast(SDProperty, node.getPropertyFromId('perpixel', IN)), 'SDSBSFunctionGraph')
    )
    fg.setOutputNode(function(fg), True)
    print('%s=%s' % (name, node.getIdentifier()))
changed = cast(SDNode, graph.getNodeFromId(ARGS['changed']))
fg = cast(SDGraph, changed.getPropertyGraph(cast(SDProperty, changed.getPropertyFromId('perpixel', IN))))
first = next(n for n in fg.getNodes() if cast(object, n.getDefinition().getId()) == 'sbs::function::const_float1')
first.setInputPropertyValueFromId('__constant__', SDValueFloat.sNew(0.9))
print('CHANGED=' + changed.getIdentifier())
