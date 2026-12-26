"""Runs inside Designer (run_designer_script), for node_copies' check of what is not copied. In the graph ARGS['graph']:
- adds an instance of a graph of its package, and gives its blend ARGS['blend'] a function calling a function graph of
  the package, and the only node of its FX-Map ARGS['fx'] another, then deletes both graphs;
- adds a uniform color with a function on its colorswitch, which no tool makes, as Designer ignores one there.

Prints INSTANCE= and SWITCH=, the ids of the nodes added, and `colorswitch |`, what the function there left."""

from typing import TypedDict, cast

import sd
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sbs.sdsbsfunctiongraph import SDSBSFunctionGraph
from sd.api.sdgraph import SDGraph
from sd.api.sdnode import SDNode
from sd.api.sdproperty import SDProperty, SDPropertyCategory
from sd.api.sdvaluebool import SDValueBool


class Args(TypedDict):
    graph: str
    blend: str
    fx: str


ARGS: Args = globals()['ARGS']
packages = sd.getContext().getSDApplication().getPackageMgr().getUserPackages()
graph = cast(SDSBSCompGraph, next(r for p in packages if (r := p.findResourceFromUrl(ARGS['graph'])) is not None))
inner, called = SDSBSCompGraph.sNew(graph.getPackage()), SDSBSFunctionGraph.sNew(graph.getPackage())
inner.setIdentifier('mcp_selftest_gone_inner')
called.setIdentifier('mcp_selftest_gone_called')
instance = cast(SDNode, graph.newInstanceNode(inner))
blend, uniform = cast(SDNode, graph.getNodeFromId(ARGS['blend'])), graph.newNode('sbs::compositing::uniform')


def driving(node: SDNode, pid: str) -> SDGraph:
    prop = cast(SDProperty, node.getPropertyFromId(pid, SDPropertyCategory.Input))
    return cast(SDGraph, node.newPropertyGraph(prop, 'SDSBSFunctionGraph'))


driving(blend, 'opacitymult').newInstanceNode(called)
fx_graph = cast(SDGraph, cast(SDNode, graph.getNodeFromId(ARGS['fx'])).getReferencedResource())
driving(fx_graph.getNodes()[0], 'patternsuppl').newInstanceNode(called)
switch = driving(uniform, 'colorswitch')
switch.setOutputNode(switch.newNode('sbs::function::const_bool'), True)  # false
inner.delete()
called.delete()
colour = cast(SDValueBool, uniform.getInputPropertyValueFromId('colorswitch')).get()
print('INSTANCE=' + instance.getIdentifier())
print('SWITCH=' + uniform.getIdentifier())
print('colorswitch | a function giving false: it reads %s' % str(colour).lower())
