"""Runs inside Designer (run_designer_script), for node_copies' "designer facts" checks: what the copy op relies on
(mcp_server/designer_helpers/node_copies.py), on nodes it adds to the graph ARGS['graph'], and on a graph and a function
graph of its package. Prints `label | what was measured` lines."""

from collections.abc import Callable
from typing import TypedDict, cast

import sd
from sd.api.apiexception import APIException
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sbs.sdsbscompnode import SDSBSCompNode
from sd.api.sdbasetypes import int2
from sd.api.sdgraph import SDGraph
from sd.api.sdnode import SDNode
from sd.api.sdproperty import SDProperty, SDPropertyCategory, SDPropertyInheritanceMethod
from sd.api.sdtype import SDType
from sd.api.sdtypearray import SDTypeArray
from sd.api.sdtypefloat import SDTypeFloat
from sd.api.sdvaluefloat import SDValueFloat
from sd.api.sdvalueint import SDValueInt
from sd.api.sdvalueint2 import SDValueInt2


class Args(TypedDict):
    graph: str


ARGS: Args = globals()['ARGS']
IN, ANNOTATION = SDPropertyCategory.Input, SDPropertyCategory.Annotation
OUTPUT, COMPOSITING = 'unique_filter_output', 'sbs::compositing::'
INSTANCED = 'mcp_selftest_facts_inner'
packages = sd.getContext().getSDApplication().getPackageMgr().getUserPackages()
graph = cast(SDSBSCompGraph, next(r for p in packages if (r := p.findResourceFromUrl(ARGS['graph'])) is not None))


def new(definition: str) -> SDNode:
    node: SDNode = graph.newNode(COMPOSITING + definition)
    return node


def parameter(node: SDNode, pid: str) -> SDProperty:
    return cast(SDProperty, node.getPropertyFromId(pid, IN))


def raised[**P](call: Callable[P, object], *args: P.args, **kwargs: P.kwargs) -> str:
    """What `call` raises on `args`, or 'nothing'."""
    try:
        call(*args, **kwargs)
    except (Exception, APIException) as e:
        return str(e)
    return 'nothing'


def inheritance() -> None:
    node = cast(SDSBSCompNode, new('levels'))
    seed = parameter(node, '$randomseed')
    node.setPropertyInheritanceMethod(seed, SDPropertyInheritanceMethod.Absolute)
    node.setPropertyValue(seed, SDValueInt.sNew(7))
    before = cast(SDValueInt, node.getPropertyValue(seed)).get()
    node.setPropertyInheritanceMethod(seed, SDPropertyInheritanceMethod.RelativeToParent)
    after = cast(SDValueInt, node.getPropertyValue(seed)).get()
    print('a seed set to 7, its inheritance changed after | %d, then %d' % (before, after))


def definitions() -> None:
    """Over a node of each atomic definition: which parameters have no inheritance to read; which nodes have an
    annotation that can be written; whether a parameter's function graph can be asked for."""
    without, unread, writable, unasked, count = set(), 0, set(), set(), 0
    for definition in graph.getNodeDefinitions():
        node = cast(SDSBSCompNode, graph.newNode(definition.getId()))
        name = definition.getId().removeprefix(COMPOSITING)
        for prop in node.getProperties(IN):
            count += 1
            if raised(node.getPropertyInheritanceMethod, prop) != 'nothing':
                without.add('a connector' if prop.isConnectable() else 'an array')
                unread += not prop.isConnectable() and not isinstance(prop.getType(), SDTypeArray)
            if raised(node.getPropertyGraph, prop) != 'nothing':
                unasked.add('%s.%s' % (name, prop.getId()))
        if any(not p.isReadOnly() for p in node.getProperties(ANNOTATION)):
            writable.add(name)
    print('inputs with no inheritance to read | %s, %d other' % (', '.join(sorted(without)), unread))
    print('nodes with an annotation to write | %s' % ', '.join(sorted(writable)))
    print('inputs whose function graph cannot be asked for | %d of %s' % (len(unasked), count > 200 and 'over 200'))


def instances() -> None:
    package = graph.getPackage()
    inner = SDSBSCompGraph.sNew(package)
    inner.setIdentifier(INSTANCED)
    defaults(inner)
    node = cast(SDNode, graph.newInstanceNode(inner))
    definition = node.getDefinition()
    kind = definition.getId() if definition else ''
    listed = kind in {d.getId() for d in graph.getNodeDefinitions()}
    print("an instance's definition | %s, %s" % (kind, 'listed' if listed else 'not one the graph lists'))
    print("an instance's annotations to write | %d" % sum(not p.isReadOnly() for p in node.getProperties(ANNOTATION)))
    inner.delete()
    print('an instance whose graph was deleted refers to | %s' % node.getReferencedResource())
    graph.deleteNode(node)


def defaults(inner: SDSBSCompGraph) -> None:
    """Two instances of `inner`, a float input of theirs set while its default is 0.5: to 0.5 on one, to 0.7 on the
    other. What each reads as the default changes to 0.7, then to 0.9."""
    given = cast(SDProperty, inner.newProperty('k', SDTypeFloat.sNew(), IN))
    inner.setPropertyValue(given, SDValueFloat.sNew(0.5))
    nodes = [cast(SDNode, graph.newInstanceNode(inner)) for _ in range(2)]
    for node, value in zip(nodes, (0.5, 0.7), strict=True):
        node.setInputPropertyValueFromId('k', SDValueFloat.sNew(value))
    for default in (0.7, 0.9):
        inner.setPropertyValue(given, SDValueFloat.sNew(default))
        read = [cast(SDValueFloat, node.getInputPropertyValueFromId('k')).get() for node in nodes]
        print('instances set to 0.5, the default, and to 0.7, once the default is %s | %.1f, %.1f' % (default, *read))
    for node in nodes:
        graph.deleteNode(node)


def linked(node: SDNode) -> str:
    """A node's image inputs, as listed, each linked one with a *."""
    return ', '.join(
        p.getId() + '*' * bool(node.getPropertyConnections(p)) for p in node.getProperties(IN) if p.isConnectable()
    )


def images() -> None:
    feeder, node = new('uniform'), new('pixelprocessor')

    def link(pid: str) -> None:
        feeder.newPropertyConnectionFromId(OUTPUT, node, pid)

    first = parameter(node, 'input')
    print('a new processor linked at input:2 | %s' % raised(link, 'input:2'))
    made = raised(node.newProperty, 'input:1', cast(SDType, first.getType()), IN)
    print("a new processor's input:1 made as an input value is | %s" % made)
    for pid in ('input', 'input:1', 'input:2'):
        link(pid)
    node.deletePropertyConnections(parameter(node, 'input:1'))
    print('linked at three, the middle one unlinked | %s' % linked(node))
    for k in range(3, 12):
        link('input:%d' % k)
    print('linked at nine more | %s' % linked(node))


def function_values() -> None:
    """The inputs of every function node that hold a value."""
    node = new('blend')
    fg = cast(SDGraph, node.newPropertyGraph(parameter(node, 'opacitymult'), 'SDSBSFunctionGraph'))
    held = {p.getId() for d in fg.getNodeDefinitions() for p in d.getProperties(IN) or [] if not p.isConnectable()}
    print('the inputs of function nodes that hold a value | %s' % ', '.join(sorted(held)))


def driven() -> None:
    node = cast(SDSBSCompNode, new('blend'))
    size = parameter(node, '$outputsize')
    fg = cast(SDGraph, node.newPropertyGraph(size, 'SDSBSFunctionGraph'))
    fg.setOutputNode(fg.newNode('sbs::function::const_int2'), True)

    def there() -> str:
        held = node.getPropertyGraph(size)
        return 'gone' if held is None else '%d node' % len(held.getNodes())

    before = node.getPropertyInheritanceMethod(size).name
    node.setPropertyInheritanceMethod(size, SDPropertyInheritanceMethod.Absolute)
    after, kept = node.getPropertyInheritanceMethod(size).name, there()
    node.setPropertyValue(size, SDValueInt2.sNew(int2(5, 5)))
    print('a function on a $outputsize, %s made %s, then its value set | %s, then %s' % (before, after, kept, there()))


for part in (inheritance, definitions, instances, images, function_values, driven):
    part()
