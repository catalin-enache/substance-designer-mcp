"""Runs inside Designer (run_designer_script), for node_copies' check of a copied FX-Map: in the graph ARGS['graph'],
- deletes every node of the FX-Map ARGS['empty'];
- adds to the FX-Map ARGS['fx'] what no tool makes, on its last node: a function with a node and no output node on
  patternsuppl, one with no node, but a comment, on patternrotation, and two comments and a frame in the function on its
  opacity; and to its own graph a frame, a pin, a free comment and one on its first node.

Prints OBJECTS=, how many objects the FX-Map's graph then holds."""

from typing import TypedDict, cast

import sd
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sdbasetypes import ColorRGBA, float2
from sd.api.sdgraph import SDGraph
from sd.api.sdgraphobjectcomment import SDGraphObjectComment
from sd.api.sdgraphobjectframe import SDGraphObjectFrame
from sd.api.sdgraphobjectpin import SDGraphObjectPin
from sd.api.sdnode import SDNode
from sd.api.sdproperty import SDProperty, SDPropertyCategory


class Args(TypedDict):
    graph: str
    fx: str
    empty: str


ARGS: Args = globals()['ARGS']
packages = sd.getContext().getSDApplication().getPackageMgr().getUserPackages()
graph = cast(SDSBSCompGraph, next(r for p in packages if (r := p.findResourceFromUrl(ARGS['graph'])) is not None))


def own_graph(node_id: str) -> SDGraph:
    return cast(SDGraph, cast(SDNode, graph.getNodeFromId(node_id)).getReferencedResource())


def parameter(node: SDNode, pid: str) -> SDProperty:
    return cast(SDProperty, node.getPropertyFromId(pid, SDPropertyCategory.Input))


def driving(node: SDNode, pid: str) -> SDGraph:
    return cast(SDGraph, node.newPropertyGraph(parameter(node, pid), 'SDSBSFunctionGraph'))


def annotate(fg: SDGraph, on: SDNode) -> None:
    """A frame, a pin, a free comment and one on the node `on`, each at a place of its own."""
    frame = SDGraphObjectFrame.sNew(fg)
    frame.setTitle('a part')
    frame.setSize(float2(300, 200))
    frame.setColor(ColorRGBA(0.2, 0.4, 0.6, 0.5))
    pin, free, about = SDGraphObjectPin.sNew(fg), SDGraphObjectComment.sNew(fg), SDGraphObjectComment.sNewAsChild(on)
    for k, (made, words) in enumerate(((frame, 'framed'), (pin, 'here'), (free, 'by hand'), (about, 'a node'))):
        made.setPosition(float2(10 * k, 20 * k + 5))
        made.setDescription(words)


empty = own_graph(ARGS['empty'])
for node in list(empty.getNodes()):
    empty.deleteNode(node)
inner = own_graph(ARGS['fx'])
nodes = list(inner.getNodes())
annotate(inner, nodes[0])
of_opacity = cast(SDGraph, nodes[-1].getPropertyGraph(parameter(nodes[-1], 'opacity')))
annotate(of_opacity, of_opacity.getNodes()[0])
driving(nodes[-1], 'patternsuppl').newNode('sbs::function::const_float1')
SDGraphObjectComment.sNew(driving(nodes[-1], 'patternrotation')).setDescription('no node here')
print('OBJECTS=%d' % len(inner.getGraphObjects()))
