"""Runs inside Designer (run_designer_script), for functions' check of describe_graph's summary (checks.py): the calls
set_function can't make. With ARGS mode 'build':
- on the first inner node of the FX-Map fx_node of the graph `graph`, a function on its `opacity` calling the function
  graph fx_function of the graph's package;
- a compositing graph other_graph in that package, with a blend whose `opacitymult` function calls other_function.

With mode 'remove', the compositing graph other_graph is deleted, if the build made it. Prints `built` or `removed`."""

from typing import Literal, TypedDict, cast

import sd
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sdgraph import SDGraph
from sd.api.sdnode import SDNode
from sd.api.sdpackagemgr import SDPackageMgr
from sd.api.sdproperty import SDProperty, SDPropertyCategory


class Build(TypedDict):
    mode: Literal['build']
    graph: str
    fx_node: str
    fx_function: str
    other_graph: str
    other_function: str


class Remove(TypedDict):
    mode: Literal['remove']
    graph: str
    other_graph: str


ARGS: Build | Remove = globals()['ARGS']
pm: SDPackageMgr = sd.getContext().getSDApplication().getPackageMgr()
g = cast(
    SDSBSCompGraph,
    next(r for p in pm.getUserPackages() for r in p.getChildrenResources(False) if r.getIdentifier() == ARGS['graph']),
)
pkg = g.getPackage()
resources = {r.getIdentifier(): r for r in pkg.getChildrenResources(True)}


def call(node: SDNode, parameter: str, function: str) -> None:
    """A function on node's `parameter` whose output node calls the package's function graph `function`."""
    prop = cast(SDProperty, node.getPropertyFromId(parameter, SDPropertyCategory.Input))
    fg = cast(SDGraph, node.newPropertyGraph(prop, 'SDSBSFunctionGraph'))
    fg.setOutputNode(cast(SDNode, fg.newInstanceNode(resources[function])), True)


if ARGS['mode'] == 'build':
    fx = cast(SDNode, g.getNodeFromId(ARGS['fx_node']))
    call(cast(SDGraph, fx.getReferencedResource()).getNodes()[0], 'opacity', ARGS['fx_function'])
    other = SDSBSCompGraph.sNew(pkg)
    other.setIdentifier(ARGS['other_graph'])
    call(cast(SDNode, other.newNode('sbs::compositing::blend')), 'opacitymult', ARGS['other_function'])
    print('built')
elif ARGS['other_graph'] in resources:
    resources[ARGS['other_graph']].delete()
    print('removed')
