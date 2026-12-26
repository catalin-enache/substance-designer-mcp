"""Runs inside Designer (run_designer_script), for node_copies' checks: adds to the graph ARGS['graph'] the nodes the
copy op is given, beside those of ARGS['nodes'], which the check added:

- one node of each atomic definition the graph lists, but those of ARGS['nodes'] and those a copy op refuses;
- a bitmap and an SVG node, of the images of ARGS['folder'], where the script writes them;
- an instance of a graph of the same package, with an input of each type, and one of that graph from a .sbsar, which
  the script exports into ARGS['folder'];
- `by_hand`: a node with functions made by hand (functions_by_hand);
- a driven instance, a Value Processor with a function, input values of several types, links from both outputs of an
  instance, and a size held while inherited (nodes_by_hand).

It changes the parameters of the nodes of ARGS['nodes'] and of the first three kinds, but for those `change` leaves. The
nodes of the last two keep the values that the function named there gives them.

Prints NODES=, each node's id by a name; KINDS=, the types of the parameters changed, and 'an array' for the arrays,
which it leaves; LISTED=, the nodes of a function of `by_hand`, as it lists them; FEEDERS=, how many image inputs of
the others a node made for that feeds."""

import json
import os
from typing import TypedDict, cast

import sd
from sd.api.sbs.sdsbsarexporter import SDSBSARExporter
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sbs.sdsbscompnode import SDSBSCompNode
from sd.api.sbs.sdsbsfunctiongraph import SDSBSFunctionGraph
from sd.api.sdbasetypes import ColorRGBA, float2, float3, float4, int2
from sd.api.sddefinition import SDDefinition
from sd.api.sdgraph import SDGraph
from sd.api.sdgraphobjectcomment import SDGraphObjectComment
from sd.api.sdgraphobjectframe import SDGraphObjectFrame
from sd.api.sdgraphobjectpin import SDGraphObjectPin
from sd.api.sdnode import SDNode
from sd.api.sdpackage import SDPackage
from sd.api.sdproperty import SDProperty, SDPropertyCategory, SDPropertyInheritanceMethod
from sd.api.sdresource import EmbedMethod, SDResource
from sd.api.sdresourcebitmap import SDResourceBitmap
from sd.api.sdresourcesvg import SDResourceSVG
from sd.api.sdtype import SDType
from sd.api.sdtypearray import SDTypeArray
from sd.api.sdtypebool import SDTypeBool
from sd.api.sdtypecolorrgba import SDTypeColorRGBA
from sd.api.sdtypeenum import SDTypeEnum
from sd.api.sdtypefloat import SDTypeFloat
from sd.api.sdtypefloat2 import SDTypeFloat2
from sd.api.sdtypefloat3 import SDTypeFloat3
from sd.api.sdtypefloat4 import SDTypeFloat4
from sd.api.sdtypeint import SDTypeInt
from sd.api.sdtypestring import SDTypeString
from sd.api.sdvalue import SDValue
from sd.api.sdvaluebool import SDValueBool
from sd.api.sdvaluecolorrgba import SDValueColorRGBA
from sd.api.sdvalueenum import SDValueEnum
from sd.api.sdvaluefloat import SDValueFloat
from sd.api.sdvaluefloat2 import SDValueFloat2
from sd.api.sdvaluefloat3 import SDValueFloat3
from sd.api.sdvaluefloat4 import SDValueFloat4
from sd.api.sdvalueint import SDValueInt
from sd.api.sdvalueint2 import SDValueInt2
from sd.api.sdvaluestring import SDValueString


class Args(TypedDict):
    graph: str
    folder: str
    nodes: dict[str, str]


ARGS: Args = globals()['ARGS']
IN, OUT = SDPropertyCategory.Input, SDPropertyCategory.Output
OUTPUT = 'unique_filter_output'  # the output of every atomic node and of every function node
COMPOSITING, FUNCTION = 'sbs::compositing::', 'sbs::function::'
REFUSED = {'output', 'input_color', 'input_grayscale', 'input_value'}
INNER = 'mcp_selftest_inner'  # the package's own graph, instanced
CALLED = 'mcp_selftest_called'  # the package's function graph, called
SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16"><rect width="9" height="9" fill="red"/></svg>'
pm = sd.getContext().getSDApplication().getPackageMgr()


def graph_named(name: str) -> SDSBSCompGraph:
    found = [r for p in pm.getUserPackages() if (r := p.findResourceFromUrl(name)) is not None]
    return cast(SDSBSCompGraph, found[0])


def parameter(node: SDNode | SDGraph, pid: str) -> SDProperty:
    return cast(SDProperty, node.getPropertyFromId(pid, IN))


def kind_of(prop: SDProperty) -> SDType:
    return cast(SDType, prop.getType())


def changed(kind: SDType, value: SDValue | None) -> SDValue | None:
    """Another value of the type `kind` than `value`; None for a type this script changes nothing of."""
    if isinstance(kind, SDTypeEnum):
        now = cast(SDValueEnum, value).get() if value is not None else None
        every = [cast(SDValueEnum, e.getDefaultValue()) for e in kind.getEnumerators()]
        return next((e for e in reversed(every) if e.get() != now), None)
    if isinstance(value, SDValueBool):
        return SDValueBool.sNew(not value.get())
    if isinstance(value, SDValueInt):
        return SDValueInt.sNew(value.get() + 1)
    if isinstance(value, SDValueFloat):
        return SDValueFloat.sNew(value.get() + 0.25)
    if isinstance(value, SDValueString):
        return SDValueString.sNew(value.get() + 'x')
    if isinstance(value, SDValueColorRGBA):
        return SDValueColorRGBA.sNew(ColorRGBA(0.1, 0.2, 0.3, 0.9))
    if isinstance(value, SDValueInt2):
        i2 = value.get()
        return SDValueInt2.sNew(int2(i2.x + 1, i2.y + 1))
    if isinstance(value, SDValueFloat2):
        f2 = value.get()
        return SDValueFloat2.sNew(float2(f2.x + 0.25, f2.y + 0.5))
    if isinstance(value, SDValueFloat3):
        return SDValueFloat3.sNew(float3(0.1, 0.2, 0.3))
    if isinstance(value, SDValueFloat4):
        return SDValueFloat4.sNew(float4(0.1, 0.2, 0.3, 0.4))
    return None


def change(node: SDNode, kinds: set[str]) -> None:
    """Gives every parameter of `node` another value, an inherited one made Absolute first. An image's and a font's
    stay: another text there names none. The arrays count in `kinds`, and this changes nothing of them."""
    held = cast(SDSBSCompNode, node)
    for prop in node.getProperties(IN):
        pid, kind = prop.getId(), kind_of(prop)
        if prop.isConnectable() or pid.endswith('resourcepath') or pid == 'fontdata':
            continue
        value = node.getPropertyValue(prop)
        if isinstance(kind, SDTypeArray):
            kinds.add('an array')
            continue
        if pid.startswith('$'):
            held.setPropertyInheritanceMethod(prop, SDPropertyInheritanceMethod.Absolute)
        other = changed(kind, value)
        if other is not None:
            node.setPropertyValue(prop, other)
            kinds.add('an enum' if isinstance(kind, SDTypeEnum) else kind.getId())


def inner_graph(package: SDPackage) -> SDSBSCompGraph:
    """A graph with an image input and an input of each of several types, most of them read by a node that feeds one of
    its two outputs: a .sbsar holds only those."""
    inner = SDSBSCompGraph.sNew(package)
    inner.setIdentifier(INNER)
    image, blend, uniform, text, output, second = (
        inner.newNode(COMPOSITING + d) for d in ('input_grayscale', 'blend', 'uniform', 'text', 'output', 'output')
    )
    for name, kind in (
        ('k', SDTypeFloat.sNew()),
        ('mode', SDTypeInt.sNew()),
        ('flag', SDTypeBool.sNew()),
        ('words', SDTypeString.sNew()),
        ('place', SDTypeFloat2.sNew()),
        ('span', SDTypeFloat3.sNew()),
        ('tint', SDTypeColorRGBA.sNew()),
    ):
        inner.newProperty(name, kind, IN)
    uniform.setPropertyValue(parameter(uniform, 'colorswitch'), SDValueBool.sNew(False))
    text.setPropertyValue(parameter(text, 'colorswitch'), SDValueBool.sNew(False))
    for node, pid, getter, name in (
        (blend, 'opacitymult', 'get_float1', 'k'),
        (blend, 'blendingmode', 'get_integer1', 'mode'),
        (blend, 'alphablending', 'get_integer1', 'mode'),
        (uniform, 'outputcolor', 'get_float4', 'tint'),
        (text, 'text', 'get_string', 'words'),
        (text, 'position', 'get_float2', 'place'),
    ):
        of = node.getPropertyFromId(pid, IN)
        if of is not None and not of.isConnectable():
            read = driving(node, pid)
            get = function_node(read, getter, (0, 0), SDValueString.sNew(name))
            read.setOutputNode(get, True)
    image.newPropertyConnectionFromId(OUTPUT, blend, 'opacity')
    uniform.newPropertyConnectionFromId(OUTPUT, blend, 'source')
    text.newPropertyConnectionFromId(OUTPUT, blend, 'destination')
    blend.newPropertyConnectionFromId(OUTPUT, output, 'inputNodeOutput')
    uniform.newPropertyConnectionFromId(OUTPUT, second, 'inputNodeOutput')
    return inner


def driving(node: SDNode, pid: str) -> SDGraph:
    """A new function graph on the parameter `pid` of `node`."""
    return cast(SDGraph, node.newPropertyGraph(parameter(node, pid), 'SDSBSFunctionGraph'))


def function_node(fg: SDGraph, definition: str, at: tuple[float, float], constant: SDValue | None = None) -> SDNode:
    node: SDNode = fg.newNode(FUNCTION + definition)
    node.setPosition(float2(*at))
    if constant is not None:
        node.setInputPropertyValueFromId('__constant__', constant)
    return node


def called_function(package: SDPackage) -> SDSBSFunctionGraph:
    called = SDSBSFunctionGraph.sNew(package)
    called.setIdentifier(CALLED)
    called.setOutputNode(function_node(called, 'const_float1', (0, 0), SDValueFloat.sNew(0.5)), True)
    return called


def functions_by_hand(node: SDNode, called: SDResource) -> None:
    """Functions a tool doesn't make, on parameters of a new Transformation 2D `node`:
    - matrix22: its nodes made from the output back to what feeds it, so each listed before its feeders, with a call, a
      frame, a pin, a free comment and one on a node;
    - offset: nodes, and none of them the output;
    - mipmapmode: no node, a comment;
    - $outputsize: a call feeding it, on a parameter Relative to the parent."""
    fg = driving(node, 'matrix22')
    whole = function_node(fg, 'vector4', (600, 0))
    scaled = function_node(fg, 'mulscalar', (450, 0))
    total = function_node(fg, 'add', (300, 0))
    call = cast(SDNode, fg.newInstanceNode(called))
    call.setPosition(float2(300, 150))
    first = function_node(fg, 'const_float2', (150, 0), SDValueFloat2.sNew(float2(1, 2)))
    second = function_node(fg, 'const_float2', (150, 100), SDValueFloat2.sNew(float2(3, 4)))
    for feeder, output, fed, connector in (
        (first, OUTPUT, total, 'a'),
        (second, OUTPUT, total, 'b'),
        (total, OUTPUT, scaled, 'a'),
        (call, call.getProperties(OUT)[0].getId(), scaled, 'scalar'),
        (scaled, OUTPUT, whole, 'componentsin'),
        (scaled, OUTPUT, whole, 'componentslast'),
    ):
        feeder.newPropertyConnectionFromId(output, fed, connector)
    fg.setOutputNode(whole, True)
    listed = [cast(SDDefinition, n.getDefinition()).getId().removeprefix(FUNCTION) for n in fg.getNodes()]
    print('LISTED=' + ', '.join(listed))
    frame = SDGraphObjectFrame.sNew(fg)
    frame.setTitle('the sum')
    frame.setSize(float2(300, 200))
    frame.setColor(ColorRGBA(0.2, 0.4, 0.6, 0.5))
    pin, free, on = SDGraphObjectPin.sNew(fg), SDGraphObjectComment.sNew(fg), SDGraphObjectComment.sNewAsChild(total)
    for k, (made, words) in enumerate(((frame, 'two pairs'), (pin, 'here'), (free, 'by hand'), (on, 'a sum'))):
        made.setPosition(float2(10 * k, 20 * k + 5))
        made.setDescription(words)
    function_node(driving(node, 'offset'), 'const_float2', (0, 0), SDValueFloat2.sNew(float2(5, 6)))
    alone = SDGraphObjectComment.sNew(driving(node, 'mipmapmode'))
    alone.setDescription('no node here')
    size = driving(node, '$outputsize')
    cast(SDSBSCompNode, node).setPropertyInheritanceMethod(
        parameter(node, '$outputsize'), SDPropertyInheritanceMethod.RelativeToParent
    )
    pair, whole_size = function_node(size, 'vector2', (150, 0)), function_node(size, 'toint2', (300, 0))
    half = cast(SDNode, size.newInstanceNode(called))
    for connector in ('componentsin', 'componentslast'):
        half.newPropertyConnectionFromId(half.getProperties(OUT)[0].getId(), pair, connector)
    pair.newPropertyConnectionFromId(OUTPUT, whole_size, 'value')
    size.setOutputNode(whole_size, True)


def nodes_by_hand(graph: SDSBSCompGraph, inner: SDResource, called: SDResource) -> dict[str, SDNode]:
    """By a name:
    - driven: an instance of `inner` with a call on one of its parameters;
    - fed_twice: a blend fed by the second output of `driven`, then by its first;
    - value: a Value Processor whose function gives a float3;
    - typed: a Pixel Processor with an input value of each of five types, the float3 one fed by `value`;
    - half_size: a uniform whose $outputsize holds an offset, half its parent's size, while still inherited."""
    driven = cast(SDNode, graph.newInstanceNode(inner))
    on_k = driving(driven, 'k')
    on_k.setOutputNode(cast(SDNode, on_k.newInstanceNode(called)), True)
    fed_twice, value, typed = (graph.newNode(COMPOSITING + d) for d in ('blend', 'valueprocessor', 'pixelprocessor'))
    first, second = (p.getId() for p in driven.getProperties(OUT))
    driven.newPropertyConnectionFromId(second, fed_twice, 'source')
    driven.newPropertyConnectionFromId(first, fed_twice, 'destination')
    span = driving(value, 'function')
    span.setOutputNode(function_node(span, 'const_float3', (0, 0), SDValueFloat3.sNew(float3(1, 2, 3))), True)
    for name, kind in (
        ('#count', SDTypeInt.sNew()),
        ('#flag', SDTypeBool.sNew()),
        ('#place', SDTypeFloat2.sNew()),
        ('#span', SDTypeFloat3.sNew()),
        ('#tint', SDTypeFloat4.sNew()),
    ):
        typed.newProperty(name, kind, IN)
    value.newPropertyConnectionFromId(OUTPUT, typed, '#span')
    half_size = cast(SDSBSCompNode, graph.newNode(COMPOSITING + 'uniform'))
    size = parameter(half_size, '$outputsize')
    half_size.setPropertyInheritanceMethod(size, SDPropertyInheritanceMethod.RelativeToParent)
    half_size.setPropertyValue(size, SDValueInt2.sNew(int2(-1, -1)))
    return {'driven': driven, 'fed_twice': fed_twice, 'value': value, 'typed': typed, 'half_size': half_size}


def feed(graph: SDGraph, nodes: list[SDNode]) -> int:
    """Feeds each image input of `nodes` that nothing feeds from a node of its own, but every second one of a node with
    several. How many nodes feed them."""
    made = 0
    for node in nodes:
        images = [p for p in node.getProperties(IN) if p.isConnectable() and not p.getId().startswith('#')]
        empty = [p for p in images if not node.getPropertyConnections(p)]
        for prop in empty[::2]:
            feeder: SDNode = graph.newNode(COMPOSITING + 'uniform')
            feeder.newPropertyConnectionFromId(OUTPUT, node, prop.getId())
            made += 1
    return made


def build() -> None:
    graph = graph_named(ARGS['graph'])
    package, folder = graph.getPackage(), ARGS['folder']
    nodes: dict[str, SDNode] = {name: cast(SDNode, graph.getNodeFromId(i)) for name, i in ARGS['nodes'].items()}
    for definition in graph.getNodeDefinitions():
        name = definition.getId().removeprefix(COMPOSITING)
        if name not in REFUSED and name not in nodes:
            nodes[name] = graph.newNode(definition.getId())
    drawing = os.path.join(folder, 'mcp_drawing.svg')
    with open(drawing, 'w', encoding='utf-8') as f:
        f.write(SVG)
    svg = cast(SDResource, SDResourceSVG.sNewFromFile(package, drawing, EmbedMethod.Linked))
    nodes['svg_image'] = cast(SDNode, graph.newInstanceNode(svg))
    picture = os.path.join(folder, 'mcp_picture.png')
    bitmap = cast(SDResource, SDResourceBitmap.sNewFromFile(package, picture, EmbedMethod.Linked))
    nodes['bitmap_image'] = cast(SDNode, graph.newInstanceNode(bitmap))
    inner = inner_graph(package)
    nodes['same_package'] = cast(SDNode, graph.newInstanceNode(inner))
    cooked = os.path.join(folder, 'mcp_inner.sbsar')
    pm.savePackage(package)  # an export reads the file
    SDSBSARExporter.sNew().exportPackageToSBSAR(package, cooked)
    archive = cast(SDPackage, pm.loadUserPackage(cooked))
    nodes['from_sbsar'] = cast(SDNode, graph.newInstanceNode(cast(SDResource, archive.findResourceFromUrl(INNER))))
    kinds: set[str] = set()
    for node in nodes.values():
        change(node, kinds)
    by_hand: SDNode = graph.newNode(COMPOSITING + 'transformation')
    called = called_function(package)
    functions_by_hand(by_hand, called)
    nodes['by_hand'] = by_hand
    nodes.update(nodes_by_hand(graph, inner, called))
    print('FEEDERS=%d' % feed(graph, list(nodes.values())))
    print('KINDS=' + ', '.join(sorted(kinds)))
    print('NODES=' + json.dumps({name: node.getIdentifier() for name, node in nodes.items()}))


build()
