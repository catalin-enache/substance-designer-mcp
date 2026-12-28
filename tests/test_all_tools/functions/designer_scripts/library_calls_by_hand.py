"""Runs inside Designer (run_designer_script), for functions' check of a function made by hand that calls Designer's
library (library_calls.py). ARGS: the graph's identifier `graph`, a Pixel Processor `pp` and an FX-Map `fx` of it. The
packages functions.sbs and 3d_functions.sbs are loaded. It makes, as a user does in Designer:

- on pp's perpixel, the clamp from 0 to 1 of oneminus($pos.x) * (3d_sdf_sphere * 0.5 + 0.25), where the sphere's radius
  is 0.25, its p_input is float3($pos, 0) and its center_position has nothing connected;
- on the patternrotation of the FX-Map's one inner node, oneminus(0.25).

Prints `built`."""

import os
from typing import TypedDict, cast

import sd
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sdgraph import SDGraph
from sd.api.sdnode import SDNode
from sd.api.sdpackagemgr import SDPackageMgr
from sd.api.sdproperty import SDProperty, SDPropertyCategory
from sd.api.sdresource import SDResource
from sd.api.sdvalue import SDValue
from sd.api.sdvaluefloat import SDValueFloat
from sd.api.sdvalueint import SDValueInt
from sd.api.sdvaluestring import SDValueString


class Args(TypedDict):
    graph: str
    pp: str
    fx: str


ARGS: Args = globals()['ARGS']
pm: SDPackageMgr = sd.getContext().getSDApplication().getPackageMgr()
g = cast(
    SDSBSCompGraph,
    next(r for p in pm.getUserPackages() for r in p.getChildrenResources(False) if r.getIdentifier() == ARGS['graph']),
)


def function_on(node: SDNode, parameter: str) -> SDGraph:
    prop = cast(SDProperty, node.getPropertyFromId(parameter, SDPropertyCategory.Input))
    return cast(SDGraph, node.newPropertyGraph(prop, 'SDSBSFunctionGraph'))


def fed(n: SDNode, inputs: dict[str, SDNode]) -> SDNode:
    """`n`, each of its `inputs` connected to the node given."""
    for input_id, source in inputs.items():
        source.newPropertyConnectionFromId('unique_filter_output', n, input_id)
    return n


def node(fg: SDGraph, definition: str, value: SDValue | None = None, /, **inputs: SDNode) -> SDNode:
    """A new sbs::function node of fg, its __constant__ set to `value` if given."""
    n: SDNode = fg.newNode('sbs::function::' + definition)
    if value is not None:
        n.setInputPropertyValueFromId('__constant__', value)
    return fed(n, inputs)


def number(fg: SDGraph, value: float) -> SDNode:
    return node(fg, 'const_float1', SDValueFloat.sNew(value))


def call(fg: SDGraph, file: str, path: str, **inputs: SDNode) -> SDNode:
    """A new call of the function at `path` of the library's package `file`."""
    pkg = next(p for p in pm.getPackages() if os.path.basename(p.getFilePath() or '') == file)
    return fed(cast(SDNode, fg.newInstanceNode(cast(SDResource, pkg.findResourceFromUrl(path)))), inputs)


fg = function_on(cast(SDNode, g.getNodeFromId(ARGS['pp'])), 'perpixel')
pos = node(fg, 'get_float2', SDValueString.sNew('$pos'))
sphere = call(
    fg,
    '3d_functions.sbs',
    '3d_sdf_primitives/3d_sdf_sphere',
    radius=number(fg, 0.25),
    p_input=node(fg, 'vector3', componentsin=pos, componentslast=number(fg, 0)),
)
seen = node(fg, 'add', a=node(fg, 'mul', a=sphere, b=number(fg, 0.5)), b=number(fg, 0.25))
across = call(fg, 'functions.sbs', 'Functions/Math/oneminus', x=node(fg, 'swizzle1', SDValueInt.sNew(0), vector=pos))
product = node(fg, 'mul', a=across, b=seen)
clamped = {'input': product, 'min': number(fg, 0), 'max': number(fg, 1)}
fg.setOutputNode(call(fg, 'functions.sbs', 'Functions/Math/clamp', **clamped), True)

inner = cast(SDGraph, cast(SDNode, g.getNodeFromId(ARGS['fx'])).getReferencedResource()).getNodes()[0]
fg = function_on(inner, 'patternrotation')
fg.setOutputNode(call(fg, 'functions.sbs', 'Functions/Math/oneminus', x=number(fg, 0.25)), True)
print('built')
