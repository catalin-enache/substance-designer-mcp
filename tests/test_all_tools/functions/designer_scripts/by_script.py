"""Runs inside Designer (run_designer_script), for functions' check of what a script builds where set_function and
describe_graph refuse (by_script.py). ARGS: the graph's identifier `graph`, its Pixel Processors `loop`, `passthrough`,
`variable`, `untested`, `elsewhere` and `named`, its text nodes `text` and `lost`, and `path`, a .sbs file to write. It
makes these functions on them:

- loop: a while node of as many passes as the graph input `k` says, each adding 0.1 to a variable from 0;
- passthrough: a passthrough node fed 0.4;
- variable: a sequence of a set node, 0.6, and the get node that reads it, with no loop;
- untested: a call of `tested`, a function graph made here, with its input `v` not connected: 0.9, as an isdefined node
  in it finds no `v`;
- elsewhere: a call of `halved`, a function graph of another package, saved to `path` and loaded from it: half of 0.8;
- named: a call of `not`, a function graph made here, which halves its input, of the graph input `a-b`, made here: 0.7;
- text's `text`: a call of `echo`, a function graph made here with an input of text, which it gives back, of `AB`;
- lost's `text`: a call of `after`, one that gives its input back from a sequence node, of `AB`.

Prints `built`."""

from typing import TypedDict, cast

import sd
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sbs.sdsbsfunctiongraph import SDSBSFunctionGraph
from sd.api.sdgraph import SDGraph
from sd.api.sdnode import SDNode
from sd.api.sdpackage import SDPackage
from sd.api.sdpackagemgr import SDPackageMgr
from sd.api.sdproperty import SDProperty, SDPropertyCategory
from sd.api.sdresource import SDResource
from sd.api.sdtype import SDType
from sd.api.sdtypefloat import SDTypeFloat
from sd.api.sdtypestring import SDTypeString
from sd.api.sdvalue import SDValue
from sd.api.sdvaluefloat import SDValueFloat
from sd.api.sdvalueint import SDValueInt
from sd.api.sdvaluestring import SDValueString


class Args(TypedDict):
    graph: str
    loop: str
    passthrough: str
    variable: str
    untested: str
    elsewhere: str
    named: str
    text: str
    lost: str
    path: str


ARGS: Args = globals()['ARGS']
IN = SDPropertyCategory.Input
pm: SDPackageMgr = sd.getContext().getSDApplication().getPackageMgr()
g = cast(
    SDSBSCompGraph,
    next(r for p in pm.getUserPackages() for r in p.getChildrenResources(False) if r.getIdentifier() == ARGS['graph']),
)
package = g.getPackage()
FLOAT, TEXT = cast(SDType, SDTypeFloat.sNew()), cast(SDType, SDTypeString.sNew())


def fed(n: SDNode, inputs: dict[str, SDNode]) -> SDNode:
    for input_id, source in inputs.items():
        source.newPropertyConnectionFromId('unique_filter_output', n, input_id)
    return n


def node(fg: SDGraph, definition: str, value: SDValue | None = None, /, **inputs: SDNode) -> SDNode:
    """A new sbs::function node, its __constant__ set to `value` if given, fed on each of `inputs`."""
    n: SDNode = fg.newNode('sbs::function::' + definition)
    if value is not None:
        n.setInputPropertyValueFromId('__constant__', value)
    return fed(n, inputs)


def number(fg: SDGraph, value: float) -> SDNode:
    return node(fg, 'const_float1', SDValueFloat.sNew(value))


def read(fg: SDGraph, name: str, kind: str = 'float1') -> SDNode:
    return node(fg, 'get_' + kind, SDValueString.sNew(name))


def kept(fg: SDGraph, name: str, value: SDNode) -> SDNode:
    return node(fg, 'set', SDValueString.sNew(name), value=value)


def call(fg: SDGraph, fn: SDResource, **inputs: SDNode) -> SDNode:
    return fed(cast(SDNode, fg.newInstanceNode(fn)), inputs)


def function_on(node_id: str, parameter: str = 'perpixel') -> SDGraph:
    n = cast(SDNode, g.getNodeFromId(node_id))
    return cast(SDGraph, n.newPropertyGraph(cast(SDProperty, n.getPropertyFromId(parameter, IN)), 'SDSBSFunctionGraph'))


def function_graph(owner: SDPackage, name: str, input_id: str, of: SDType) -> SDSBSFunctionGraph:
    fn = SDSBSFunctionGraph.sNew(owner)
    fn.setIdentifier(name)
    fn.newProperty(input_id, of, IN)
    return fn


def halving(owner: SDPackage, name: str) -> SDSBSFunctionGraph:
    fn = function_graph(owner, name, 'v', FLOAT)
    fn.setOutputNode(node(fn, 'mul', a=read(fn, 'v'), b=number(fn, 0.5)), True)
    return fn


fg = function_on(ARGS['loop'])
one = node(fg, 'const_int1', SDValueInt.sNew(1))
start = node(
    fg,
    'sequence',
    seqin=kept(fg, 'n', number(fg, 0.0)),
    seqlast=kept(fg, 'i', node(fg, 'const_int1', SDValueInt.sNew(0))),
)
done = node(fg, 'gteq', a=read(fg, 'i', 'integer1'), b=read(fg, 'k', 'integer1'))
added = kept(fg, 'n', node(fg, 'add', a=read(fg, 'n'), b=number(fg, 0.1)))
counted = kept(fg, 'i', node(fg, 'add', a=read(fg, 'i', 'integer1'), b=one))
body = node(fg, 'sequence', seqin=added, seqlast=counted)
loop = node(fg, 'while', SDValueInt.sNew(-1), init=start, cond=done, loop=body)
fg.setOutputNode(node(fg, 'sequence', seqin=loop, seqlast=read(fg, 'n')), True)

fg = function_on(ARGS['passthrough'])
fg.setOutputNode(node(fg, 'passthrough', input=number(fg, 0.4)), True)

fg = function_on(ARGS['variable'])
fg.setOutputNode(node(fg, 'sequence', seqin=kept(fg, 'x', number(fg, 0.6)), seqlast=read(fg, 'x')), True)

tested = function_graph(package, 'tested', 'v', FLOAT)
given = node(tested, 'isdefined', SDValueString.sNew('v'))
tested.setOutputNode(
    node(tested, 'ifelse', condition=given, ifpath=read(tested, 'v'), elsepath=number(tested, 0.9)), True
)
fg = function_on(ARGS['untested'])
fg.setOutputNode(call(fg, tested), True)

other = pm.newUserPackage()
SDSBSCompGraph.sNew(other).setIdentifier('mcp_selftest_by_script_other')  # the clean-up unloads its package by it
halving(other, 'halved')
pm.savePackageAs(other, ARGS['path'])
pm.unloadUserPackage(other)
loaded = pm.loadUserPackage(ARGS['path'], reloadIfModified=False)
halved = next(r for r in loaded.getChildrenResources(True) if r.getIdentifier() == 'halved')
fg = function_on(ARGS['elsewhere'])
fg.setOutputNode(call(fg, halved, v=number(fg, 0.8)), True)

g.setPropertyValue(cast(SDProperty, g.newProperty('a-b', FLOAT, IN)), SDValueFloat.sNew(0.7))
fg = function_on(ARGS['named'])
fg.setOutputNode(call(fg, halving(package, 'not'), v=read(fg, 'a-b')), True)

echo, after = (function_graph(package, name, 's', TEXT) for name in ('echo', 'after'))
echo.setOutputNode(read(echo, 's', 'string'), True)
after.setOutputNode(node(after, 'sequence', seqin=number(after, 0.5), seqlast=read(after, 's', 'string')), True)
for node_id, fn in ((ARGS['text'], echo), (ARGS['lost'], after)):
    fg = function_on(node_id, 'text')
    fg.setOutputNode(call(fg, fn, s=node(fg, 'const_string', SDValueString.sNew('AB'))), True)
print('built')
