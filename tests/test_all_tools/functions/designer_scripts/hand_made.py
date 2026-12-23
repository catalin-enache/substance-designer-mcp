"""Runs inside Designer (run_designer_script), for functions' check of describe_graph showing a function made by hand
(checks.py): a Pixel Processor's function set_function can't build. ARGS: the graph's identifier `graph`, the Pixel
Processor's `node`, and the function made on its perpixel, by `mode`:

- `sequence`: a sequence node, the output, of a const_float1 0.25 and a const_float4 (0.5, 0.5, 0.5, 1), which the
  grammar has no form for;
- `duplicates`: float4($pos + $pos, float2(0, 1)), each $pos read by a get_float2 node of its own, and a const_float1
  0.5 that feeds nothing;
- `shared`: a while node of 4 passes, each adding a const_float1 0.1 to the variable `n`, then `n` and that same
  const_float1 added, which feeds the loop and the rest.

Prints `built`."""

from typing import Literal, TypedDict, cast

import sd
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sdbasetypes import float2, float4
from sd.api.sdgraph import SDGraph
from sd.api.sdnode import SDNode
from sd.api.sdpackagemgr import SDPackageMgr
from sd.api.sdproperty import SDProperty, SDPropertyCategory
from sd.api.sdvalue import SDValue
from sd.api.sdvaluefloat import SDValueFloat
from sd.api.sdvaluefloat2 import SDValueFloat2
from sd.api.sdvaluefloat4 import SDValueFloat4
from sd.api.sdvaluestring import SDValueString


class Args(TypedDict):
    graph: str
    node: str
    mode: Literal['sequence', 'duplicates', 'shared']


ARGS: Args = globals()['ARGS']
pm: SDPackageMgr = sd.getContext().getSDApplication().getPackageMgr()
g = cast(
    SDSBSCompGraph,
    next(r for p in pm.getUserPackages() for r in p.getChildrenResources(False) if r.getIdentifier() == ARGS['graph']),
)
pp = cast(SDNode, g.getNodeFromId(ARGS['node']))
fg = cast(
    SDGraph,
    pp.newPropertyGraph(
        cast(SDProperty, pp.getPropertyFromId('perpixel', SDPropertyCategory.Input)), 'SDSBSFunctionGraph'
    ),
)


def node(definition: str, value: SDValue | None = None, /, **inputs: SDNode) -> SDNode:
    """A new sbs::function node, its __constant__ set to `value` if given, fed on each of `inputs`."""
    n: SDNode = fg.newNode('sbs::function::' + definition)
    if value is not None:
        n.setInputPropertyValueFromId('__constant__', value)
    for input_id, source in inputs.items():
        source.newPropertyConnectionFromId('unique_filter_output', n, input_id)
    return n


if ARGS['mode'] == 'sequence':
    first = node('const_float1', SDValueFloat.sNew(0.25))
    last = node('const_float4', SDValueFloat4.sNew(float4(0.5, 0.5, 0.5, 1.0)))
    fg.setOutputNode(node('sequence', seqin=first, seqlast=last), True)
elif ARGS['mode'] == 'shared':
    n = SDValueString.sNew('n')
    step = node('const_float1', SDValueFloat.sNew(0.1))
    start = node('set', n, value=node('const_float1', SDValueFloat.sNew(0.0)))
    done = node('gteq', a=node('get_float1', n), b=node('const_float1', SDValueFloat.sNew(0.35)))
    body = node('set', n, value=node('add', a=node('get_float1', n), b=step))
    loop = node('while', init=start, cond=done, loop=body)
    fg.setOutputNode(node('sequence', seqin=loop, seqlast=node('add', a=node('get_float1', n), b=step)), True)
else:
    pos = [node('get_float2', SDValueString.sNew('$pos')) for _ in range(2)]
    added = node('add', a=pos[0], b=pos[1])
    fg.setOutputNode(
        node('vector4', componentsin=added, componentslast=node('const_float2', SDValueFloat2.sNew(float2(0, 1)))), True
    )
    node('const_float1', SDValueFloat.sNew(0.5))
print('built')
