"""Runs inside Designer: a saved package whose graph's own $outputsize is a function reading an input, which the API
can't make, so the .sbs is edited (GUIDE.md, the file-level edit pattern), then loaded and left open. With `called`, the
function calls a function graph of that identifier instead, which gives 3,3. With `follows`, the size follows the
graph's parent, and the function gives its offset. With `seeded`, the graph's own $randomseed is a function too, giving
7. Prints the size it gives at two values of the input, which ends at 3,3. ARGS: identifier, path, and called, follows
and seeded (optional)."""

import xml.etree.ElementTree as ET
from typing import NotRequired, TypedDict, cast

import sd
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sbs.sdsbsfunctiongraph import SDSBSFunctionGraph
from sd.api.sdbasetypes import int2
from sd.api.sddefinition import SDDefinition
from sd.api.sdgraph import SDGraph
from sd.api.sdnode import SDNode
from sd.api.sdpackagemgr import SDPackageMgr
from sd.api.sdproperty import SDProperty, SDPropertyCategory as C
from sd.api.sdresource import SDResource
from sd.api.sdtexture import SDTexture
from sd.api.sdtypeint2 import SDTypeInt2
from sd.api.sdvalueint import SDValueInt
from sd.api.sdvalueint2 import SDValueInt2
from sd.api.sdvaluestring import SDValueString
from sd.api.sdvaluetexture import SDValueTexture


class Args(TypedDict):
    identifier: str
    path: str
    called: NotRequired[str]
    follows: NotRequired[bool]
    seeded: NotRequired[bool]


ARGS: Args = globals()['ARGS']
pm: SDPackageMgr = sd.getContext().getSDApplication().getPackageMgr()


def property_of(owner: SDNode | SDResource, pid: str, category: C) -> SDProperty:
    return cast(SDProperty, owner.getPropertyFromId(pid, category))


def child(element: ET.Element, tag: str) -> ET.Element:
    """The first `tag` element under `element`."""
    return cast(ET.Element, element.find(tag))


pkg = pm.newUserPackage()
g = SDSBSCompGraph.sNew(pkg)
g.setIdentifier(ARGS['identifier'])
g.setPropertyValue(cast(SDProperty, g.newProperty('size_in', SDTypeInt2.sNew(), C.Input)), SDValueInt2.sNew(int2(3, 3)))
uniform = g.newNode('sbs::compositing::uniform')
uniform.newPropertyConnectionFromId('unique_filter_output', g.newNode('sbs::compositing::output'), 'inputNodeOutput')


def function_on(pid: str) -> SDGraph:
    """A function on the node's parameter, which the file's edit moves to the graph's own."""
    return cast(SDGraph, uniform.newPropertyGraph(property_of(uniform, pid, C.Input), 'SDSBSFunctionGraph'))


function = function_on('$outputsize')
if ARGS.get('seeded'):
    seed = function_on('$randomseed')
    seven = seed.newNode('sbs::function::const_int1')
    seven.setInputPropertyValueFromId('__constant__', SDValueInt.sNew(7))
    seed.setOutputNode(seven, True)
if 'called' in ARGS:
    size = SDSBSFunctionGraph.sNew(pkg)
    size.setIdentifier(ARGS['called'])
    given = size.newNode('sbs::function::const_int2')
    given.setInputPropertyValueFromId('__constant__', SDValueInt2.sNew(int2(3, 3)))
    size.setOutputNode(given, True)
    result = function.newInstanceNode(size)
else:
    result = function.newNode('sbs::function::get_integer2')
    result.setInputPropertyValueFromId('__constant__', SDValueString.sNew('size_in'))
function.setOutputNode(result, True)
pm.savePackageAs(pkg, ARGS['path'])
pm.unloadUserPackage(pkg)

# The elements looked for are in the file this script has just saved. A missing one raises, which fails the script.
tree = ET.parse(ARGS['path'])
graph = next(tree.getroot().iter('graph'))
parameters = next(p for p in child(graph, 'compNodes').iter('parameters') if p.find('parameter') is not None)
base = child(graph, 'baseParameters')
for name in ('outputsize', 'randomseed') if ARGS.get('seeded') else ('outputsize',):
    moved = next(p for p in parameters if child(p, 'name').get('v') == name)
    parameters.remove(moved)
    for old in list(base):
        if child(old, 'name').get('v') == name:
            base.remove(old)
    new = ET.SubElement(base, 'parameter')
    ET.SubElement(new, 'name').set('v', name)
    ET.SubElement(new, 'relativeTo').set('v', '1' if ARGS.get('follows') else '0')
    ET.SubElement(new, 'paramValue').append(child(moved, 'paramValue')[0])
tree.write(ARGS['path'])

loaded = pm.loadUserPackage(ARGS['path'])
g = cast(SDSBSCompGraph, loaded.findResourceFromUrl(ARGS['identifier']))
source: SDNode = next(
    n for n in g.getNodes() if cast(SDDefinition, n.getDefinition()).getId() == 'sbs::compositing::uniform'
)
size_in = property_of(g, 'size_in', C.Input)


def pixels() -> int:
    g.compute()
    value = cast(
        SDValueTexture,
        source.getPropertyValue(property_of(source, 'unique_filter_output', C.Output)),
    )
    return int(cast(SDTexture, value.get()).getSize().x)


low = pixels()
g.setPropertyValue(size_in, SDValueInt2.sNew(int2(5, 5)))
high = pixels()
g.setPropertyValue(size_in, SDValueInt2.sNew(int2(3, 3)))
print('GRAPH_SIZE input 3,3 %d px, input 5,5 %d px' % (low, high))
