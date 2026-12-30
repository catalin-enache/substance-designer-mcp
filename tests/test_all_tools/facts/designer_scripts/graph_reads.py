"""Runs inside Designer: what one pass over a graph's nodes reads (checks.py, the designer facts of a graph's reads),
in a package of its own, closed again.

The graph: A into a Dot into an output; B into a Dot that feeds nothing; C alone; a Value Processor into a blend's input
value #v, the blend into an output; a bitmap node, an SVG node, a text node with a font of Designer's own, a Pixel
Processor and an FX-Map. Prints:
- `nodes | <names>`: the nodes getNodes() lists, by name;
- `reads | <node.input<-source, ...>`: for each node's connectable inputs, the node getPropertyConnections reports at
  the other end;
- `<bitmap, svg, text, pixel processor, value processor or fx-map> | <definition>, <class>, identifier=<bool>`: the
  node's definition, the class of its getReferencedResource(), and whether that resource has an identifier.

ARGS: png, an image file for the bitmap node, linked.

Measured by probes, not checked here (macOS, Designer 16.0.7, 2026-11-30, in Designers an agent started): querying
each node's output connectors instead (getPropertyConnections on its outputs) named the same nodes as feeding nothing.
"""

import os
from typing import TypedDict, cast

import sd
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sdapplication import SDApplicationPath
from sd.api.sdbasetypes import int2
from sd.api.sddefinition import SDDefinition
from sd.api.sdgraph import SDGraph
from sd.api.sdnode import SDNode
from sd.api.sdpackagemgr import SDPackageMgr
from sd.api.sdproperty import SDProperty, SDPropertyCategory
from sd.api.sdresource import EmbedMethod
from sd.api.sdresourcebitmap import SDResourceBitmap
from sd.api.sdresourcefont import SDResourceFont
from sd.api.sdresourcesvg import SDResourceSVG
from sd.api.sdtypefloat import SDTypeFloat
from sd.api.sdvaluestring import SDValueString


class Args(TypedDict):
    png: str


ARGS: Args = globals()['ARGS']
app = sd.getContext().getSDApplication()
pm: SDPackageMgr = app.getPackageMgr()
COURIER = os.path.join(app.getPath(SDApplicationPath.DefaultResourcesDir), 'packages', 'resources', 'cour.ttf')
NODES = {
    'A': 'uniform',
    'B': 'uniform',
    'C': 'uniform',
    'dot1': 'passthrough',
    'dot2': 'passthrough',
    'out1': 'output',
    'value processor': 'valueprocessor',
    'blend': 'blend',
    'out2': 'output',
    'pixel processor': 'pixelprocessor',
    'fx-map': 'fxmaps',
    'text': 'text',
}
LINKS = [
    ('A', 'dot1', 'input'),
    ('dot1', 'out1', 'inputNodeOutput'),
    ('B', 'dot2', 'input'),
    ('blend', 'out2', 'inputNodeOutput'),
    ('value processor', 'blend', '#v'),
]

pkg = pm.newUserPackage()
try:
    g = SDSBSCompGraph.sNew(pkg)
    g.setIdentifier('mcp_selftest_graph_reads')
    nodes: dict[str, SDNode] = {name: g.newNode('sbs::compositing::' + kind) for name, kind in NODES.items()}
    bitmap = SDResourceBitmap.sNewFromFile(pkg, ARGS['png'], EmbedMethod.Linked)
    nodes['bitmap'] = cast(SDNode, g.newInstanceNode(bitmap))  # sd types it optional; a resource gives a node
    nodes['svg'] = cast(SDNode, g.newInstanceNode(SDResourceSVG.sNew(pkg, int2(64, 64))))
    font = SDResourceFont.sNewFromFile(pkg, COURIER, EmbedMethod.Linked)
    nodes['text'].setInputPropertyValueFromId('fontdata', SDValueString.sNew(font.getUrl()))
    nodes['blend'].newProperty('#v', SDTypeFloat.sNew(), SDPropertyCategory.Input)
    # a processor refers to its function graph only once it has one (GUIDE.md, Processors: A processor's function), each
    # given an output node here, as in a real graph
    for name, program in (('value processor', 'function'), ('pixel processor', 'perpixel')):
        node = nodes[name]
        prop = cast(SDProperty, node.getPropertyFromId(program, SDPropertyCategory.Input))
        function = cast(SDGraph, node.newPropertyGraph(prop, 'SDSBSFunctionGraph'))
        function.setOutputNode(function.newNode('sbs::function::const_float1'), True)
    for source, target, input_id in LINKS:
        nodes[source].newPropertyConnectionFromId('unique_filter_output', nodes[target], input_id)
    names = {node.getIdentifier(): name for name, node in nodes.items()}
    print('nodes | %s' % ', '.join(sorted(names.get(n.getIdentifier(), '?') for n in g.getNodes())))
    reads = [
        '%s.%s<-%s' % (name, prop.getId(), names.get(cast(SDNode, c.getInputPropertyNode()).getIdentifier(), '?'))
        for name, node in nodes.items()
        for prop in node.getProperties(SDPropertyCategory.Input)
        if prop.isConnectable()
        for c in node.getPropertyConnections(prop)
    ]
    print('reads | %s' % ', '.join(sorted(reads)))
    for name in ('bitmap', 'svg', 'text', 'pixel processor', 'value processor', 'fx-map'):
        node = nodes[name]
        ref = node.getReferencedResource()
        shown = '%s, identifier=%s' % (type(ref).__name__, bool(ref.getIdentifier())) if ref is not None else 'None'
        print('%s | %s, %s' % (name, cast(SDDefinition, node.getDefinition()).getId(), shown))
finally:
    pm.unloadUserPackage(pkg)
