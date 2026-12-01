"""Runs inside Designer, for functions' check of set_function on a $ parameter (checks.py): makes a node's $outputsize
and $format RelativeToParent. ARGS: graph, node."""

from typing import TypedDict, cast

import sd
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sdpackagemgr import SDPackageMgr
from sd.api.sdproperty import SDProperty, SDPropertyCategory, SDPropertyInheritanceMethod


class Args(TypedDict):
    graph: str
    node: str


ARGS: Args = globals()['ARGS']
pm: SDPackageMgr = sd.getContext().getSDApplication().getPackageMgr()
g = cast(
    SDSBSCompGraph,
    next(r for p in pm.getUserPackages() for r in p.getChildrenResources(False) if r.getIdentifier() == ARGS['graph']),
)
n = g.getNodeFromId(ARGS['node'])
if n is None:  # a failed check (common.designer_script)
    raise RuntimeError('no node %s in %s' % (ARGS['node'], ARGS['graph']))
for pid in ('$outputsize', '$format'):
    p = cast(SDProperty, n.getPropertyFromId(pid, SDPropertyCategory.Input))
    n.setPropertyInheritanceMethod(p, SDPropertyInheritanceMethod.RelativeToParent)
