"""Runs inside Designer (run_designer_script), for node_copies' checks of a copy op's constants: the largest difference
of the images of each pair of nodes of ARGS['pairs'], by a name, over their pixels and channels, in the graph
ARGS['graph'], of 8 bits a channel.

One compute gives every image, each node feeding an output node made for it and deleted after. node_stats computes for
each image, which takes over 0.5 s however small the graph (GUIDE.md, Images).

Prints `<name>: <difference>` for each pair, from 0 to 1, or -1 for images of two sizes or formats."""

import ctypes
from typing import TypedDict, cast

import sd
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sdnode import SDNode
from sd.api.sdproperty import SDPropertyCategory
from sd.api.sdtexture import SDTexture
from sd.api.sdvaluetexture import SDValueTexture


class Args(TypedDict):
    graph: str
    pairs: dict[str, tuple[str, str]]


ARGS: Args = globals()['ARGS']
OUTPUT = 'unique_filter_output'
packages = sd.getContext().getSDApplication().getPackageMgr().getUserPackages()
graph = cast(SDSBSCompGraph, next(r for p in packages if (r := p.findResourceFromUrl(ARGS['graph'])) is not None))


def image(node: SDNode) -> tuple[str, bytes]:
    """The size and format of the image `node` computed, and its pixels."""
    value = cast(SDValueTexture, node.getPropertyValueFromId(OUTPUT, SDPropertyCategory.Output))
    texture = cast(SDTexture, value.get())
    size, start = texture.getSize(), texture.getPixelBufferAddress()
    row = size.x * texture.getBytesPerPixel()
    rows = [ctypes.string_at(start + y * texture.getRowPitch(), row) for y in range(size.y)]
    return '%s %dx%d' % (texture.getPixelFormat(), size.x, size.y), b''.join(rows)


pairs = {name: [cast(SDNode, graph.getNodeFromId(i)) for i in pair] for name, pair in ARGS['pairs'].items()}
outputs = []
for node in (n for pair in pairs.values() for n in pair):
    outputs.append(graph.newNode('sbs::compositing::output'))
    node.newPropertyConnectionFromId(OUTPUT, outputs[-1], 'inputNodeOutput')
graph.compute()
for name, (node, other) in pairs.items():
    (kind, pixels), (other_kind, other_pixels) = image(node), image(other)
    same_kind = kind == other_kind
    apart = max(abs(a - b) for a, b in zip(pixels, other_pixels, strict=True)) / 255 if same_kind else -1
    print('%s: %.4f' % (name, apart))
for output in outputs:
    graph.deleteNode(output)
