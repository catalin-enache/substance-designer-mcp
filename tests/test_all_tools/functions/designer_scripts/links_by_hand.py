"""Runs inside Designer (run_designer_script), for functions' check of diff_graph (functions/diffs.py): links of two
functions moved, as a person moves them. ARGS:
- `graph`: a compositing graph of the package;
- `function`: a function graph, by its identifier. The two inputs of its one `sub` are swapped;
- `node_id`: a Pixel Processor, whose function ends by reading a variable a loop set. Its output takes the get node
  that reads the variable inside the loop in place of the one that reads it after."""

from typing import TypedDict, cast

import sd
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sddefinition import SDDefinition
from sd.api.sdgraph import SDGraph
from sd.api.sdnode import SDNode
from sd.api.sdpackagemgr import SDPackageMgr
from sd.api.sdproperty import SDProperty, SDPropertyCategory
from sd.api.sdvaluestring import SDValueString


class Args(TypedDict):
    graph: str
    function: str
    node_id: str


ARGS: Args = globals()['ARGS']
pm: SDPackageMgr = sd.getContext().getSDApplication().getPackageMgr()
g = cast(
    SDSBSCompGraph,
    next(r for p in pm.getUserPackages() for r in p.getChildrenResources(False) if r.getIdentifier() == ARGS['graph']),
)


def feeding(node: SDNode, name: str) -> SDNode:
    held = cast(SDProperty, node.getPropertyFromId(name, SDPropertyCategory.Input))
    return cast(SDNode, node.getPropertyConnections(held)[0].getInputPropertyNode())


def connect(source: SDNode, node: SDNode, name: str) -> None:
    source.newPropertyConnectionFromId('unique_filter_output', node, name)


def reads(node: SDNode) -> str | None:
    """The name a get_float1 node reads, None for another node."""
    if cast(SDDefinition, node.getDefinition()).getId() != 'sbs::function::get_float1':
        return None
    held = cast(SDValueString, node.getInputPropertyValueFromId('__constant__'))
    return held.get()


resources = g.getPackage().getChildrenResources(False)
shade = cast(SDGraph, next(r for r in resources if r.getIdentifier() == ARGS['function']))
[sub] = [n for n in shade.getNodes() if cast(SDDefinition, n.getDefinition()).getId() == 'sbs::function::sub']
a, b = feeding(sub, 'a'), feeding(sub, 'b')
connect(a, sub, 'b')
connect(b, sub, 'a')

calling = cast(SDNode, g.getNodeFromId(ARGS['node_id']))
perpixel = cast(SDProperty, calling.getPropertyFromId('perpixel', SDPropertyCategory.Input))
function = cast(SDGraph, calling.getPropertyGraph(perpixel))
[output] = function.getOutputNodes()
after = feeding(output, 'seqlast')
[inside] = [n for n in function.getNodes() if reads(n) == reads(after) and n.getIdentifier() != after.getIdentifier()]
connect(inside, output, 'seqlast')
