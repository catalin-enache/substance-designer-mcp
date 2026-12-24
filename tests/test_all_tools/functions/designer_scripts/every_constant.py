"""Runs inside Designer (run_designer_script), for functions' check of diff_graph (functions/diffs.py): the constant of
one function node of each kind. ARGS:
- `graph`: a compositing graph of the package;
- `function`: a function graph, by its identifier;
- `step`: `make` makes the function graph, with a node of each definition; `away` sets each constant to another value
  than its default; `back` sets it to its default, as a new node of the kind gives it.

Prints CONSTANTS=<how many nodes hold a constant>."""

from typing import Literal, TypedDict, cast

import sd
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sbs.sdsbsfunctiongraph import SDSBSFunctionGraph
from sd.api.sdbasetypes import float2, float3, float4, int2, int3, int4
from sd.api.sddefinition import SDDefinition
from sd.api.sdnode import SDNode
from sd.api.sdpackagemgr import SDPackageMgr
from sd.api.sdproperty import SDProperty, SDPropertyCategory
from sd.api.sdvalue import SDValue
from sd.api.sdvaluebool import SDValueBool
from sd.api.sdvaluefloat import SDValueFloat
from sd.api.sdvaluefloat2 import SDValueFloat2
from sd.api.sdvaluefloat3 import SDValueFloat3
from sd.api.sdvaluefloat4 import SDValueFloat4
from sd.api.sdvalueint import SDValueInt
from sd.api.sdvalueint2 import SDValueInt2
from sd.api.sdvalueint3 import SDValueInt3
from sd.api.sdvalueint4 import SDValueInt4
from sd.api.sdvaluestring import SDValueString


class Args(TypedDict):
    graph: str
    function: str
    step: Literal['make', 'away', 'back']


ARGS: Args = globals()['ARGS']
AWAY: list[SDValue] = [
    SDValueBool.sNew(True),
    SDValueString.sNew('x'),
    SDValueInt.sNew(1),
    SDValueInt2.sNew(int2(1, 1)),
    SDValueInt3.sNew(int3(1, 1, 1)),
    SDValueInt4.sNew(int4(1, 1, 1, 1)),
    SDValueFloat.sNew(1),
    SDValueFloat2.sNew(float2(1, 1)),
    SDValueFloat3.sNew(float3(1, 1, 1)),
    SDValueFloat4.sNew(float4(1, 1, 1, 1)),
]
pm: SDPackageMgr = sd.getContext().getSDApplication().getPackageMgr()
g = cast(
    SDSBSCompGraph,
    next(r for p in pm.getUserPackages() for r in p.getChildrenResources(False) if r.getIdentifier() == ARGS['graph']),
)


def constant_of(node: SDNode) -> SDProperty | None:
    return node.getPropertyFromId('__constant__', SDPropertyCategory.Input)


if ARGS['step'] == 'make':
    fg = SDSBSFunctionGraph.sNew(g.getPackage())
    fg.setIdentifier(ARGS['function'])
    for definition in fg.getNodeDefinitions():
        fg.newNode(definition.getId())
else:
    resources = g.getPackage().getChildrenResources(False)
    fg = cast(SDSBSFunctionGraph, next(r for r in resources if r.getIdentifier() == ARGS['function']))
holding = [(node, held) for node in fg.getNodes() if (held := constant_of(node)) is not None]
if ARGS['step'] != 'make':
    for node, held in holding:
        new = fg.newNode(cast(SDDefinition, node.getDefinition()).getId())
        default = cast(SDValue, new.getPropertyValue(cast(SDProperty, constant_of(new))))
        away = next(value for value in AWAY if type(value) is type(default))
        node.setPropertyValue(held, away if ARGS['step'] == 'away' else default)
        fg.deleteNode(new)
print('CONSTANTS=%d' % len(holding))
