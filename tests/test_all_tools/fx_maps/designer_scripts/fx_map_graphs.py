"""Runs inside Designer (run_designer_script), for fx_maps' "designer facts" checks (checks.py): what an FX-Map's own
graph holds and does. The `kind` part runs from a snippet sent after the helpers instead, which gives it their
_function_kind as KIND (checks.py, WITH_HELPERS). ARGS: part, the facts it measures:

- `graph`: the classes of an FX-Map node, its graph and its nodes; the definitions the graph lists; a new FX-Map's
  node and root; each definition made with newNode, its connectors, its parameters and the ids of the Quadrant's enums;
- `links`: connections between its nodes, read on both ends; one child under two parents and under all four inputs of
  one; inputs that don't exist; a connected node deleted; the root moved, unset and deleted;
- `shared`: two Quadrants made to share one parameter set by editing the saved file, as Designer's own packages store
  some, and loaded again;
- `variables`: what $depth, $depthpow2, $number and $pos read in a Quadrant's, a Switch's and an Iterate's function, by
  where the node sits, and $number in nested Iterates;
- `others`: what the variables of ARGS['getters'], each read with its getter there, read in a Quadrant's function at
  depth 1 and in a Pixel Processor's, and $pos read through a function graph the Quadrant's function calls;
- `kind`: the helpers' kind of a Quadrant's, a Switch's and an Iterate's function;
- `set_and_get`: a variable of the function's own, set in one node's function and read in a Quadrant below it;
- `patterntype`: what a function on a Quadrant's patterntype is given, and what it reads;
- `drawing`: a pattern's opacity at each depth, by the depths below it and the FX-Map's hurst, a Quadrant's four inputs,
  one Quadrant under two parents, the pixels a square covers by its patternsize and frameoffset, a Switch's two
  children, an opacity stored and from a function, the blending modes by their int in a colour and a grey FX-Map, the
  FX-Maps' hurst, and sampling the FX-Map's input image;
- `undo_state` and `undo_edit`: the state of the FX-Map ARGS['node'] of the graph ARGS['graph'], before and after an
  edit inside its graph, which the check then undoes;
- `listed`: an FX-Map, which describe_graph's check of the node list reads, added to the graph ARGS['graph'], with the
  graph input `listed_k` it adds there and the function graph `mcp_selftest_twice` it adds to its package;
- `linked`: a package of its own, its graph ARGS['graph'], left loaded for set_fx_map's check, saved in the folder
  ARGS['folder'], its FX-Map holding two Quadrants that share one parameter set, as the `shared` part makes them;
- `returns`: what the function of each parameter of the readers ARGS['readers'] returns, by each FX-Map variable it
  reads, each value seen in what the FX-Map draws against the values held, and whether it gives a loop's value and an
  input value's; and, with a Quadrant, what a patterntype function reading a graph input draws;
- `built_reads`: the pixels of the FX-Maps set_fx_map built in the 64 px graph ARGS['graph'], read as the `variables`
  part reads its own: ARGS['cells'] read at their places;
- `reload`: an FX-Map's graph, shared children among its nodes, read before and after a save and a reload, and the
  file's nodes;
- `opening`: what openResourceInEditor does with the graph of an FX-Map in its package's second graph, and the graph
  views after it.

Each part but the undo ones, `listed`, `linked` and `built_reads` builds in a package of its own, closed again. The
drawing parts read pixels of FX-Maps in a 64 px graph, computed once, each FX-Map in 32-bit float. A Quadrant's
function shows a float v read as the grey (v + 1) / 8, so that 0 isn't black, and a float2 as red and green. At depth d below Quadrants that draw nothing, a
pattern of opacity 1 drew 1 / (d + 1) (part `drawing`): each value is divided by what that pattern drew at the same
point before it is decoded. A Switch's or an Iterate's own function shows what it reads through a variable of its own,
`probe`, set there and read with a get_float1 or get_float2 in the Quadrant below it (part `set_and_get`). The `others`
part shows each component c as (c + 1) / 256, which keeps the graph's size below 1.

What the checks measure: GUIDE.md, FX-Maps, and the docstring of mcp_server/designer_helpers/fx_maps.py."""

import array
import ctypes
import json
import os
import shutil
import tempfile
import xml.etree.ElementTree as ET
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from functools import partial
from itertools import pairwise, product
from typing import Literal, NamedTuple, NotRequired, TypedDict, cast

import sd
from PySide6.QtWidgets import QApplication, QDockWidget
from sd.api.apiexception import APIException
from sd.api.qtforpythonuimgrwrapper import QtForPythonUIMgrWrapper
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sbs.sdsbscompnode import SDSBSCompNode
from sd.api.sbs.sdsbsfunctiongraph import SDSBSFunctionGraph
from sd.api.sbs.sdsbsfxmapgraph import SDSBSFxMapGraph
from sd.api.sdbasetypes import ColorRGBA, float2, float3, float4, int2
from sd.api.sddefinition import SDDefinition
from sd.api.sdgraph import SDGraph
from sd.api.sdnode import SDNode
from sd.api.sdpackage import SDPackage
from sd.api.sdpackagemgr import SDPackageMgr
from sd.api.sdproperty import SDProperty, SDPropertyCategory, SDPropertyInheritanceMethod
from sd.api.sdtexture import SDTexture
from sd.api.sdtype import SDType
from sd.api.sdtypeenum import SDTypeEnum
from sd.api.sdtypefloat import SDTypeFloat
from sd.api.sdtypeint import SDTypeInt
from sd.api.sduimgr import SDUIMgr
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
from sd.api.sdvaluetexture import SDValueTexture

type Part = Literal[
    'graph',
    'links',
    'shared',
    'variables',
    'others',
    'kind',
    'set_and_get',
    'patterntype',
    'drawing',
    'reload',
    'opening',
    'undo_state',
    'undo_edit',
    'listed',
    'linked',
    'returns',
    'built_reads',
]


class Args(TypedDict):
    part: Part
    graph: NotRequired[str]  # the undo parts and `listed`: the self-test graph; `linked` and `built_reads`: theirs
    node: NotRequired[str]  # the undo parts: its FX-Map node
    # the `others` part: each variable it reads, and the compiler's getter of it
    getters: NotRequired[dict[str, str]]
    folder: NotRequired[str]  # the `linked` part: where it saves its package
    readers: NotRequired[list['Reader']]  # the `returns` part: the readers whose parameters it reads
    # the `built_reads` part: each line's label, its FX-Map node, where it reads and its kind of read
    cells: NotRequired[list[tuple[str, str, 'Place', 'Kind']]]


ARGS: Args = globals()['ARGS']
IN, OUT = SDPropertyCategory.Input, SDPropertyCategory.Output
pm: SDPackageMgr = sd.getContext().getSDApplication().getPackageMgr()
FX_MAP = 'sbs::compositing::fxmaps'
QUADRANT, SWITCH, ITERATE, DOT = ('sbs::fxmap::' + d for d in ('paramset', 'markov2', 'addnode', 'passthrough'))
# where a node read sits, the kind of get a variable is read with, and the node whose function reads it
type Place = Literal['at the root', 'at depth 1', 'at depth 2', "in an Iterate's 4 copies"]
type Kind = Literal['float1', 'float2']
type FxEnum = Literal['patterntype', 'blendingmode', 'imagefiltering']  # the FX-Map's enums (REVIEW.md TST-1175)
type Reader = Literal['a Quadrant', 'a Switch', 'an Iterate']
type FxVariable = Literal['$number', '$depth', '$depthpow2', '$pos']
# what a function returns, as the `returns` part reads it (verdict)
type Verdict = Literal["each copy's own", "each node's own", 'the same value everywhere', 'neither', 'nothing told']
ROOT: Place = 'at the root'
DEPTH_1: Place = 'at depth 1'
DEPTH_2: Place = 'at depth 2'
COPIES: Place = "in an Iterate's 4 copies"
READERS: tuple[Reader, ...] = ('a Quadrant', 'a Switch', 'an Iterate')
# the pixels each place is read at, in the 64 px graph: the whole image, its quarters, five of its sixteenths, and the
# strips the copies are placed on (strip_leaf)
POINTS: dict[Place, list[tuple[int, int]]] = {
    ROOT: [(32, 32)],
    DEPTH_1: [(16, 16), (48, 16), (16, 48), (48, 48)],
    DEPTH_2: [(8, 8), (24, 8), (40, 8), (8, 24), (56, 56)],
    COPIES: [(8, 32), (24, 32), (40, 32), (56, 32)],
}
VARIABLES: dict[FxVariable, Kind] = {'$depth': 'float1', '$depthpow2': 'float1', '$number': 'float1', '$pos': 'float2'}
type Rgba = tuple[float, float, float, float]
type Cell = tuple[str, SDNode, Place, Kind]  # a line's label, its FX-Map, where it reads, its kind of read
type Build = Callable[[SDGraph], SDNode]  # builds a function's nodes in a function graph, giving its output node
type Aspect = Literal['nodes', 'links', 'root', 'parameters', 'functions']
ASPECTS: tuple[Aspect, ...] = ('nodes', 'links', 'root', 'parameters', 'functions')


class State(TypedDict):
    """What state() reads of an FX-Map's graph, each aspect a list of items."""

    nodes: list[str]
    links: list[str]
    root: list[str]
    parameters: list[str]
    functions: list[str]


def prop(owner: SDNode | SDGraph, pid: str, category: SDPropertyCategory = IN) -> SDProperty:
    return cast(SDProperty, owner.getPropertyFromId(pid, category))


def definition_of(n: SDNode) -> str:
    definition_id: str = cast(SDDefinition, n.getDefinition()).getId()
    return definition_id


def short_definition(n: SDNode) -> str:
    """`n`'s definition without its module: `paramset`, `const_float1`."""
    return definition_of(n).split('::')[-1]


def name_of(n: SDNode, names: dict[str, str]) -> str:
    """`n`'s name in `names` ({id: name}), else its id."""
    identifier: str = n.getIdentifier()
    return names.get(identifier, identifier)


def shown(value: SDValue | None) -> str:
    """A parameter's value as the lines give it: a vector's components joined by commas, an enum's int."""
    if value is None:
        return 'None'
    got = cast(
        SDValueFloat | SDValueFloat2 | SDValueFloat4 | SDValueInt | SDValueBool | SDValueEnum | SDValueString, value
    ).get()
    if isinstance(got, (float2, float4)):
        parts = [got.x, got.y] + ([got.z, got.w] if isinstance(got, float4) else [])
        return ','.join('%g' % v for v in parts)
    return '%g' % got if isinstance(got, float) else str(got)


def new_graph(identifier: str) -> tuple[SDPackage, SDSBSCompGraph]:
    """A package of its own, with a graph of 64 px (Absolute: a new graph's size follows its parent)."""
    pkg = pm.newUserPackage()
    g = SDSBSCompGraph.sNew(pkg)
    g.setIdentifier(identifier)
    size = prop(g, '$outputsize')
    g.setPropertyInheritanceMethod(size, SDPropertyInheritanceMethod.Absolute)
    g.setPropertyValue(size, SDValueInt2.sNew(int2(6, 6)))
    return pkg, g


def link(source: SDNode, target: SDNode, input_id: str) -> None:
    source.newPropertyConnectionFromId('unique_filter_output', target, input_id)


def in_float(g: SDGraph, n: SDSBSCompNode) -> None:
    """`n` computing 32-bit float, feeding an output node of its own: graph.compute() computes only what feeds one."""
    fmt = prop(n, '$format')
    n.setPropertyInheritanceMethod(fmt, SDPropertyInheritanceMethod.Absolute)
    n.setPropertyValue(fmt, SDValueEnum.sFromValueId('sbs::compositing::format', 'hdr_high_precision'))
    link(n, g.newNode('sbs::compositing::output'), 'inputNodeOutput')


def fx_map(g: SDGraph) -> tuple[SDNode, SDGraph, SDNode]:
    """A new FX-Map node of `g`, computing float: the node, its graph and the one Quadrant a new one holds."""
    fx = cast(SDSBSCompNode, g.newNode(FX_MAP))
    in_float(g, fx)
    fg = cast(SDGraph, fx.getReferencedResource())
    return fx, fg, fg.getNodes()[0]


def set_value(n: SDNode, pid: str, value: SDValue) -> None:
    n.setPropertyValue(prop(n, pid), value)


def new_node(fg: SDGraph, definition: str, **values: SDValue) -> SDNode:
    """A new node of the FX-Map's graph `fg`, its parameters set to `values`."""
    n: SDNode = fg.newNode(definition)
    for pid, value in values.items():
        set_value(n, pid, value)
    return n


def fx_enum(enum: FxEnum, value_id: str) -> SDValueEnum:
    """The value `value_id` of the FX-Map's enum sbs::fxmap::<enum>."""
    return SDValueEnum.sFromValueId('sbs::fxmap::' + enum, value_id)


def pattern(value_id: str) -> SDValueEnum:
    """The value `value_id` of a Quadrant's patterntype: `null`, `square`, `disc`..."""
    return fx_enum('patterntype', value_id)


def square(fg: SDGraph, size: tuple[float, float] = (1.0, 1.0), **values: SDValue) -> SDNode:
    """A Quadrant drawing a square of `size`."""
    return new_node(
        fg, QUADRANT, patterntype=pattern('square'), patternsize=SDValueFloat2.sNew(float2(*size)), **values
    )


def grey(v: float) -> SDValueFloat4:
    return SDValueFloat4.sNew(float4(v, v, v, 1))


def function_on(n: SDNode, pid: str, build: Build) -> None:
    """A function on `n`'s parameter `pid`, its output node the one `build` gives."""
    fg = cast(SDGraph, n.newPropertyGraph(prop(n, pid), 'SDSBSFunctionGraph'))
    fg.setOutputNode(build(fg), True)


def fnode(fg: SDGraph, definition: str, constant: SDValue | None = None, /, **inputs: SDNode) -> SDNode:
    """A function node of `definition`, its __constant__ set if given, fed on each of `inputs` ({input id: node})."""
    n: SDNode = fg.newNode('sbs::function::' + definition)
    if constant is not None:
        n.setInputPropertyValueFromId('__constant__', constant)
    for input_id, source in inputs.items():
        link(source, n, input_id)
    return n


def called(f: SDGraph, function: SDSBSFunctionGraph, **inputs: SDNode) -> SDNode:
    """A call of the package's function graph `function` in the function graph f, fed on each of `inputs`."""
    n = cast(SDNode, f.newInstanceNode(function))
    for input_id, source in inputs.items():
        link(source, n, input_id)
    return n


def const(fg: SDGraph, *xs: float) -> SDNode:
    """A const_float1 to const_float4 node of these components."""
    if len(xs) == 1:
        return fnode(fg, 'const_float1', SDValueFloat.sNew(xs[0]))
    if len(xs) == 2:
        return fnode(fg, 'const_float2', SDValueFloat2.sNew(float2(*xs)))
    if len(xs) == 3:
        return fnode(fg, 'const_float3', SDValueFloat3.sNew(float3(*xs)))
    return fnode(fg, 'const_float4', SDValueFloat4.sNew(float4(*xs)))


def const_bool(fg: SDGraph, b: bool) -> SDNode:
    return fnode(fg, 'const_bool', SDValueBool.sNew(b))


def const_int(fg: SDGraph, i: int) -> SDNode:
    return fnode(fg, 'const_int1', SDValueInt.sNew(i))


def get(fg: SDGraph, kind: Kind, name: str) -> SDNode:
    """A get_float1 or get_float2 node reading the variable `name`."""
    return fnode(fg, 'get_' + kind, SDValueString.sNew(name))


def op(fg: SDGraph, definition: str, a: SDNode, b: SDNode) -> SDNode:
    return fnode(fg, definition, a=a, b=b)


def set_then(fg: SDGraph, name: str, value: SDNode, then: SDNode) -> SDNode:
    """set(name, value), then `then`, which the sequence gives."""
    return fnode(fg, 'sequence', seqin=fnode(fg, 'set', SDValueString.sNew(name), value=value), seqlast=then)


def grey4(fg: SDGraph, v: SDNode) -> SDNode:
    """float4(v, v, v, 1) of a float v."""
    return fnode(
        fg,
        'vector4',
        componentsin=fnode(fg, 'vector2', componentsin=v, componentslast=v),
        componentslast=fnode(fg, 'vector2', componentsin=v, componentslast=const(fg, 1)),
    )


def shown_read(fg: SDGraph, kind: Kind, v: SDNode) -> SDNode:
    """A read as a Quadrant's opacity: a float v as the grey (v + 1) / 8, a float2 as red and green."""
    if kind == 'float2':
        return fnode(fg, 'vector4', componentsin=v, componentslast=const(fg, 0, 1))
    return grey4(fg, op(fg, 'div', op(fg, 'add', v, const(fg, 1)), const(fg, 8)))


def strip_leaf(fg: SDGraph, by: str = '$number') -> SDNode:
    """A Quadrant drawing a quarter-wide strip, placed by $number, or the variable `by`, on the strip of its copy: x
    from 0.25 * $number."""
    q = square(fg, (0.25, 1.0))
    function_on(
        q,
        'frameoffset',
        lambda f: fnode(
            f,
            'vector2',
            componentsin=op(
                f,
                'sub',
                op(f, 'div', op(f, 'add', get(f, 'float1', by), const(f, 0.5)), const(f, 4)),
                const(f, 0.5),
            ),
            componentslast=const(f, 0),
        ),
    )
    return q


def leaf(fg: SDGraph, place: Place) -> SDNode:
    """The Quadrant whose drawing is read at `place`: a strip in the copies, else a square filling its frame."""
    return strip_leaf(fg) if place == COPIES else square(fg)


def placed(fg: SDGraph, root: SDNode, top: SDNode, place: Place) -> None:
    """`top` put at `place`: the root itself; under all four inputs of the new FX-Map's Quadrant, which draws nothing;
    under all four of a Quadrant there, which draws nothing either; or in the copies of an Iterate, the root."""
    if place == ROOT:
        fg.setOutputNode(top, True)
    elif place == COPIES:
        copies = new_node(fg, ITERATE, numberadded=SDValueInt.sNew(4))
        link(top, copies, 'output1')
        fg.setOutputNode(copies, True)
    else:
        parent = root
        if place == DEPTH_2:
            parent = new_node(fg, QUADRANT)
            for i in range(4):
                link(parent, root, 'output%d' % i)
        for i in range(4):
            link(top, parent, 'output%d' % i)


class Pixels:
    """The pixels of the FX-Maps of one compute, each texture read once."""

    def __init__(self, g: SDSBSCompGraph) -> None:
        g.compute()
        self.textures: dict[str, SDTexture] = {}

    def at(self, fx: SDNode, x: int, y: int) -> list[float]:
        """The values of `fx`'s pixel (x, y), RGBA or a grey's one, computed in 32-bit float as in_float makes it."""
        key = fx.getIdentifier()
        if key not in self.textures:
            value = cast(SDValueTexture, fx.getPropertyValue(prop(fx, 'unique_filter_output', OUT)))
            texture = cast(SDTexture, value.get())
            kind = str(texture.getPixelFormat()).split('.')[-1]
            if kind not in ('RGBA32F', 'LUM32F'):
                raise RuntimeError('%s computed %s, not RGBA32F or LUM32F' % (key, kind))
            self.textures[key] = texture
        t = self.textures[key]
        where = t.getPixelBufferAddress() + y * t.getRowPitch() + x * t.getBytesPerPixel()
        return list(array.array('f', ctypes.string_at(where, t.getBytesPerPixel())))


def calibrated(g: SDGraph, place: Place) -> SDNode:
    """An FX-Map whose leaf at `place` draws opacity 1: what the others' leaves there are divided by."""
    fx, fg, root = fx_map(g)
    q = leaf(fg, place)
    set_value(q, 'opacity', grey(1))
    placed(fg, root, q, place)
    return fx


def read_on(pixels: Pixels, fx: SDNode, scale: SDNode, place: Place) -> list[list[float]]:
    """The RGB of `fx` at each point of `place`, divided by what `scale` drew there."""
    read = []
    for x, y in POINTS[place]:
        drew = pixels.at(scale, x, y)[0]
        read.append([v / drew for v in pixels.at(fx, x, y)[:3]])
    return read


def decoded(kind: Kind, rgb: list[float]) -> str:
    """A read shown_read drew: a float from its grey, a float2 from red and green."""
    if kind == 'float2':
        return '(%.3f, %.3f)' % (rgb[0], rgb[1])
    return '%.3f' % (rgb[0] * 8 - 1)


def print_reads(pixels: Pixels, scales: dict[Place, SDNode], cells: list[Cell]) -> None:
    """A line per cell (its label, its FX-Map, its place, the kind of its read): the reads decoded at each point."""
    for label, fx, place, kind in cells:
        print('%s | %s' % (label, ', '.join(decoded(kind, rgb) for rgb in read_on(pixels, fx, scales[place], place))))


def drew_at(pixels: Pixels, fx: SDNode, x: int, y: int) -> bool:
    return pixels.at(fx, x, y)[0] > 0.01


def drawn(pixels: Pixels, fx: SDNode, place: Place) -> str:
    """Whether `fx` drew at each point of `place`: square or none."""
    return ', '.join('square' if drew_at(pixels, fx, x, y) else 'none' for x, y in POINTS[place])


def covered(pixels: Pixels, fx: SDNode) -> str:
    """The first and last column and row of the pixels `fx` drew in, of the 64 px graph's. Raises if it drew in none."""
    drew = [(x, y) for x, y in product(range(64), repeat=2) if drew_at(pixels, fx, x, y)]
    xs, ys = zip(*drew, strict=True)
    return 'x %d to %d, y %d to %d' % (min(xs), max(xs), min(ys), max(ys))


def links_of(n: SDNode, names: dict[str, str], category: SDPropertyCategory) -> list[str]:
    """`n`'s connections on its inputs (IN) or its output (OUT), as the lines give them: `n.input<-other`, or
    `n->other.input`."""
    found = []
    for p in n.getProperties(category):
        if not p.isConnectable():
            continue
        for c in n.getPropertyConnections(p):
            other = name_of(cast(SDNode, c.getInputPropertyNode()), names)
            if category == IN:
                found.append('%s.%s<-%s' % (name_of(n, names), p.getId(), other))
            else:
                found.append('%s->%s.%s' % (name_of(n, names), other, cast(SDProperty, c.getInputProperty()).getId()))
    return found


def listed(links: list[str]) -> str:
    return ', '.join(links) or 'nothing'


def tries(action: Callable[[], object]) -> str:
    try:
        action()
    except (Exception, APIException) as e:
        return 'raised %s %s' % (type(e).__name__, e)
    return 'raised nothing'


def root_of(fg: SDGraph, names: dict[str, str]) -> str:
    return ', '.join(name_of(n, names) for n in fg.getOutputNodes()) or 'none'


def measure_graph(g: SDSBSCompGraph) -> None:
    fx, fg, first = fx_map(g)
    print('the FX-Map node | %s %s' % (type(fx).__name__, definition_of(fx)))
    print('its graph | %s, identifier %r' % (type(fg).__name__, fg.getIdentifier()))
    print("its graph's inputs | %s" % (', '.join(p.getId() for p in fg.getProperties(IN)) or 'none'))
    print('the definitions its graph lists | %s' % ', '.join(d.getId() for d in fg.getNodeDefinitions()))
    print(
        "a new FX-Map's nodes | %s" % ', '.join('%s %s' % (type(n).__name__, definition_of(n)) for n in fg.getNodes())
    )
    roots = [n.getIdentifier() for n in fg.getOutputNodes()]
    print("a new FX-Map's root | %s" % ('its one node' if roots == [first.getIdentifier()] else roots))
    print('sbs::compositing::blur made with newNode | %s' % tries(lambda: fg.newNode('sbs::compositing::blur')))
    definitions = {d.getId(): d for d in fg.getNodeDefinitions()}
    for definition in (QUADRANT, SWITCH, ITERATE, DOT):
        n: SDNode = fg.newNode(definition)
        print('%s made with newNode | %s' % (definition, type(n).__name__))
        held = {'the definition': typed_defaults(definitions[definition]), 'the node': typed_defaults(n)}
        differ = [
            '%s: %s' % (pid, ', '.join('%s on %s' % (by.get(pid, 'none'), whose) for whose, by in held.items()))
            for pid in sorted({*held['the definition'], *held['the node']})
            if held['the definition'].get(pid) != held['the node'].get(pid)
        ]
        print(
            "%s's parameters, its definition's against a new node's | %s"
            % (definition, '; '.join(differ) or 'the same')
        )
        inputs = [p for p in n.getProperties(IN) if p.isConnectable()]
        output = n.getProperties(OUT)[0]
        typed = ', '.join(t.getId() for t in output.getTypes())
        untyped = all(p.getType() is None and not p.getTypes() for p in inputs)
        print(
            '%s connectors | %s %s -> %s (%s)'
            % (
                definition,
                ' '.join(p.getId() for p in inputs),
                '(no type)' if untyped else '(typed)',
                output.getId(),
                typed,
            )
        )
        params = [
            '%s %s %s' % (p.getId(), cast(SDType, p.getType()).getId(), shown(n.getPropertyValue(p)))
            for p in n.getProperties(IN)
            if not p.isConnectable()
        ]
        print('%s parameters | %s' % (definition, '; '.join(params) or 'none'))
    for pid in ('patterntype', 'blendingmode', 'imagefiltering'):
        enum = cast(SDTypeEnum, prop(first, pid).getType())
        ids = ', '.join('%s %s' % (e.getId(), shown(e.getDefaultValue())) for e in enum.getEnumerators())
        print("the Quadrant's %s ids | %s" % (pid, ids))
    fx_ids = []
    for value_id in ('addsub', 'max', 'alphablend'):
        set_value(first, 'blendingmode', fx_enum('blendingmode', value_id))
        fx_ids.append('%s %s' % (value_id, shown(first.getPropertyValue(prop(first, 'blendingmode')))))
    print("sbs::fxmap::blendingmode's ids, each set and read back | %s" % ', '.join(fx_ids))
    read = []
    for enum_id in ('sbs::fxmap::blendingmode', 'sbs::compositing::blendingmode'):
        set_value(first, 'blendingmode', SDValueEnum.sFromValueId(enum_id, 'max'))
        got = cast(SDValue, first.getPropertyValue(prop(first, 'blendingmode')))
        read.append('%s %s' % (cast(SDType, got.getType()).getId(), shown(got)))
    print(
        'blendingmode set to the id max of sbs::fxmap::blendingmode, then of sbs::compositing::blendingmode | %s'
        % ', '.join(read)
    )


def typed_defaults(owner: SDNode | SDDefinition) -> dict[str, str]:
    """{parameter: its type's id and its default} of a node or a definition, its connectors left out."""
    return {
        p.getId(): '%s %s' % (cast(SDType, p.getType()).getId(), shown(p.getDefaultValue()))
        for p in owner.getProperties(IN) or []
        if not p.isConnectable()
    }


def measure_links(g: SDSBSCompGraph) -> None:
    _, fg, root = fx_map(g)
    it, sw, q, dot, p, c = (fg.newNode(d) for d in (ITERATE, SWITCH, QUADRANT, DOT, QUADRANT, QUADRANT))
    nodes = {'root': root, 'it': it, 'sw': sw, 'q': q, 'dot': dot, 'p': p, 'c': c}
    names = {n.getIdentifier(): name for name, n in nodes.items()}
    print('the root before | %s' % root_of(fg, names))
    link(q, it, 'output1')
    print("q into it's output1, read on that input | %s" % listed(links_of(it, names, IN)))
    print("read on q's output | %s" % listed(links_of(q, names, OUT)))
    print("q into sw's output0 too | %s" % tries(lambda: link(q, sw, 'output0')))
    print("read on q's output then | %s" % listed(links_of(q, names, OUT)))
    print("read on it's output1 and sw's output0 then | %s" % listed(links_of(it, names, IN) + links_of(sw, names, IN)))
    for i in range(4):
        link(c, p, 'output%d' % i)
    print("c into all four of p's inputs, read on them | %s" % listed(links_of(p, names, IN)))
    print("read on c's output | %s" % listed(links_of(c, names, OUT)))
    link(dot, it, 'output1')
    print(
        "dot into it's output1, which q feeds: it's output1, q's output | %s; %s"
        % (listed(links_of(it, names, IN)), listed(links_of(q, names, OUT)))
    )
    print("q into root's output7 | %s" % tries(lambda: link(q, root, 'output7')))
    print("q into dot's output0 | %s" % tries(lambda: link(q, dot, 'output0')))
    link(q, dot, 'output')
    print("q into dot's output | %s" % listed(links_of(dot, names, IN)))
    link(it, root, 'output0')
    fg.deleteNode(it)
    left = ', '.join(sorted(names[n.getIdentifier()] for n in fg.getNodes()))
    print(
        "it into root's output0, then it deleted: root's output0, dot's output, the nodes left | %s; %s; %s"
        % (listed(links_of(root, names, IN)), listed(links_of(dot, names, OUT)), left)
    )
    q.deletePropertyConnections(prop(q, 'unique_filter_output', OUT))
    print(
        "deletePropertyConnections on q's output: q's output, sw's output0, dot's output | %s; %s; %s"
        % (listed(links_of(q, names, OUT)), listed(links_of(sw, names, IN)), listed(links_of(dot, names, IN)))
    )
    fg.setOutputNode(sw, True)
    print('setOutputNode(sw, True) | %s' % root_of(fg, names))
    fg.setOutputNode(sw, False)
    print('setOutputNode(sw, False) | %s' % root_of(fg, names))
    fg.setOutputNode(root, True)
    fg.deleteNode(root)
    print('setOutputNode(root, True), then root deleted | %s' % root_of(fg, names))


def fx_graph_of(pkg: SDPackage) -> SDGraph:
    """The graph of the first FX-Map in `pkg`'s compositing graph."""
    g = next(r for r in pkg.getChildrenResources(False) if isinstance(r, SDSBSCompGraph))
    fx = next(n for n in g.getNodes() if definition_of(n) == FX_MAP)
    return cast(SDGraph, fx.getReferencedResource())


def sub(element: ET.Element, tag: str) -> ET.Element:
    """`element`'s first child named `tag`, there in every file these parts write."""
    return cast(ET.Element, element.find(tag))


def params_graph(root: ET.Element) -> ET.Element:
    """A .sbs file's first FX-Map graph (paramsGraph): its nodes (paramsGraphNodes), each naming its parameter set
    (data, a paramsGraphData's uid) in paramsGraphDatas."""
    return next(root.iter('paramsGraph'))


def data_of(graph: ET.Element) -> dict[str, str]:
    """{node uid: the uid of its parameter set} of a paramsGraph."""
    return {sub(n, 'uid').get('v', ''): sub(n, 'data').get('v', '') for n in sub(graph, 'paramsGraphNodes')}


def reloaded(package: SDPackage, path: str, before_load: Callable[[str], None] | None) -> SDPackage:
    """`package` saved to `path` with savePackageAs and unloaded, `before_load` run on the file, then loaded again: the
    package loaded."""
    pm.savePackageAs(package, path)
    pm.unloadUserPackage(package)
    if before_load is not None:
        before_load(path)
    return pm.loadUserPackage(path)


@contextmanager
def saved_and_loaded(
    g: SDSBSCompGraph, before_load: Callable[[str], None] | None = None
) -> Iterator[tuple[str, SDPackage]]:
    """g's package saved to a file of its own with savePackageAs and unloaded, `before_load` run on the file, then
    loaded again: the file and the package loaded, which is unloaded and the folder removed after it."""
    folder = tempfile.mkdtemp(prefix='mcp_selftest_fx_')
    try:
        path = os.path.join(folder, 'fx_map.sbs')
        loaded = reloaded(g.getPackage(), path, before_load)
        try:
            yield path, loaded
        finally:
            pm.unloadUserPackage(loaded)
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def shared_with(a_id: str, b_id: str) -> Callable[[str], None]:
    """An edit of a saved file: b's node made to name a's parameter set, and b's own set removed."""

    def edit(path: str) -> None:
        tree = ET.parse(path)
        graph = params_graph(tree.getroot())
        uses = data_of(graph)
        for n in sub(graph, 'paramsGraphNodes'):
            if sub(n, 'uid').get('v') == b_id:
                sub(n, 'data').set('v', uses[a_id])
        datas = sub(graph, 'paramsGraphDatas')
        for d in list(datas):
            if sub(d, 'uid').get('v') == uses[b_id]:
                datas.remove(d)
        tree.write(path, encoding='UTF-8', xml_declaration=True)

    return edit


def measure_shared(g: SDSBSCompGraph) -> None:
    """a and b under the root, saved, the file edited so that b's node refers to a's parameter set (b's own removed),
    and loaded again."""
    _, fg, root = fx_map(g)
    a, b = new_node(fg, QUADRANT, opacity=grey(0.25)), new_node(fg, QUADRANT, opacity=grey(0.5))
    link(a, root, 'output0')
    link(b, root, 'output3')
    a_id, b_id = a.getIdentifier(), b.getIdentifier()
    names = {root.getIdentifier(): 'root', a_id: 'a', b_id: 'b'}
    with saved_and_loaded(g, shared_with(a_id, b_id)) as (path, loaded):
        again = fx_graph_of(loaded)
        print('after the reload, the nodes | %s' % ', '.join(sorted(name_of(n, names) for n in again.getNodes())))
        a2, b2 = cast(SDNode, again.getNodeFromId(a_id)), cast(SDNode, again.getNodeFromId(b_id))

        def opacities() -> str:
            return ', '.join(
                '%.2f' % cast(SDValueFloat4, n.getPropertyValue(prop(n, 'opacity'))).get().x for n in (a2, b2)
            )

        print("a's opacity and b's | %s" % opacities())
        set_value(b2, 'opacity', grey(0.75))
        print("b's opacity set to 0.75: a's and b's | %s" % opacities())
        function_on(a2, 'patternsize', lambda f: const(f, 0.5, 0.5))
        made = b2.getPropertyGraph(prop(b2, 'patternsize')) is not None
        print("a function made on a's patternsize: on b's too | %s" % ('yes' if made else 'no'))
        copy = os.path.join(os.path.dirname(path), 'copy.sbs')
        pm.saveCopyOfPackageAs(loaded, copy)
        sets: dict[str, list[str]] = {}
        for node_id, data in data_of(params_graph(ET.parse(copy).getroot())).items():
            sets.setdefault(data, []).append(names.get(node_id, node_id))
        print(
            'saved again: the nodes of each parameter set in the file | %s'
            % '; '.join(sorted(' '.join(sorted(group)) for group in sets.values()))
        )
        again.deleteNode(a2)
        kept = 'kept' if b2.getPropertyGraph(prop(b2, 'patternsize')) is not None else 'gone'
        print(
            "a deleted: b's opacity and its patternsize function | %.2f, %s"
            % (cast(SDValueFloat4, b2.getPropertyValue(prop(b2, 'opacity'))).get().x, kept)
        )


def read_through(fg: SDGraph, reader: Reader, kind: Kind, variable: str, place: Place) -> SDNode:
    """The node that reads `variable` (its kind of get) where `reader` says, with the Quadrant showing it below: the
    node at the top, which `placed` puts in its place."""
    q = leaf(fg, place)
    if reader == 'a Quadrant':
        function_on(q, 'opacity', lambda f: shown_read(f, kind, get(f, kind, variable)))
        return q
    function_on(q, 'opacity', lambda f: shown_read(f, kind, get(f, kind, 'probe')))
    if reader == 'a Switch':
        top = new_node(fg, SWITCH)
        function_on(
            top,
            'switch',
            lambda f: set_then(f, 'probe', get(f, kind, variable), const_bool(f, True)),
        )
    else:
        top = new_node(fg, ITERATE)
        function_on(top, 'numberadded', lambda f: set_then(f, 'probe', get(f, kind, variable), const_int(f, 1)))
    link(q, top, 'output1')
    return top


def sixteenths(f: SDGraph) -> SDNode:
    """An opacity of ($number + 1) / 16, grey."""
    return grey4(f, op(f, 'div', op(f, 'add', get(f, 'float1', '$number'), const(f, 1)), const(f, 16)))


def under_a_quadrant_in_copies(g: SDGraph, opacity: Build) -> SDNode:
    """An FX-Map whose square, its opacity `opacity`, is under the output0 of a Quadrant drawing nothing, in an
    Iterate's 4 copies: the square draws in the top-left quarter."""
    fx, fg, parent = fx_map(g)
    q = square(fg)
    function_on(q, 'opacity', opacity)
    link(q, parent, 'output0')
    placed(fg, parent, parent, COPIES)
    return fx


def measure_variables(g: SDSBSCompGraph) -> None:
    scales = {place: calibrated(g, place) for place in POINTS}
    cells: list[Cell] = []
    for variable, kind in VARIABLES.items():
        for place in POINTS:
            for reader in READERS:
                if place == COPIES and reader == 'an Iterate':
                    continue  # its copies would be placed by its own $number: NESTED reads it instead
                fx, fg, root = fx_map(g)
                placed(fg, root, read_through(fg, reader, kind, variable, place), place)
                cells.append(('%s read in %s %s' % (variable, reader, place), fx, place, kind))
    # an Iterate in each of an outer Iterate's 4 copies, numberadded int($number) + 1, of a square of opacity 1/16
    fx_copies, fg, _ = fx_map(g)
    outer, inner = new_node(fg, ITERATE, numberadded=SDValueInt.sNew(4)), new_node(fg, ITERATE)
    function_on(
        inner,
        'numberadded',
        lambda f: fnode(f, 'add', a=fnode(f, 'toint1', value=get(f, 'float1', '$number')), b=const_int(f, 1)),
    )
    link(square(fg, opacity=grey(1 / 16)), inner, 'output1')
    link(inner, outer, 'output1')
    fg.setOutputNode(outer, True)
    # a square of opacity ($number + 1) / 16 under an Iterate of 3 copies, itself in an Iterate's 2 copies
    fx_sum, fg, _ = fx_map(g)
    outer, inner = (
        new_node(fg, ITERATE, numberadded=SDValueInt.sNew(2)),
        new_node(fg, ITERATE, numberadded=SDValueInt.sNew(3)),
    )
    q = square(fg)
    function_on(q, 'opacity', sixteenths)
    link(q, inner, 'output1')
    link(inner, outer, 'output1')
    fg.setOutputNode(outer, True)
    # that square under a Quadrant drawing nothing, in an Iterate's 4 copies, and one of opacity 1/16 there to divide by
    fx_under = under_a_quadrant_in_copies(g, sixteenths)
    fx_sixteenth = under_a_quadrant_in_copies(g, lambda f: const(f, 1 / 16, 1 / 16, 1 / 16, 1))
    pixels = Pixels(g)
    print_reads(pixels, scales, cells)
    print(
        "$number read in an Iterate's numberadded, int($number) + 1, in an outer Iterate's 4 copies: the copies drawn | %d"
        % round(pixels.at(fx_copies, 32, 32)[0] * 16)
    )
    print(
        "$number + 1 read in a Quadrant under an Iterate of 3 copies, itself in an Iterate's 2 copies: the sum | %.3f"
        % (pixels.at(fx_sum, 32, 32)[0] * 16)
    )
    print(
        "$number + 1 read in a Quadrant under a Quadrant in an Iterate's 4 copies: the sum | %.3f"
        % (pixels.at(fx_under, 16, 16)[0] / pixels.at(fx_sixteenth, 16, 16)[0] * 4)
    )


SCALE = 256  # the `others` part shows a component c as (c + 1) / SCALE, which keeps the graph's 64 px below 1


def components(name: str) -> int:
    """How many components the variable `name` gives, read with its getter of ARGS['getters'] (get_float1 to
    get_float4, get_integer1)."""
    return int(ARGS['getters'][name][-1])


def scaled(f: SDGraph, name: str) -> SDNode:
    """The variable `name`, read with its getter of ARGS['getters'], as a float4: each component c as (c + 1) / SCALE,
    a float in R, G and B; alpha 1."""
    getter, n = ARGS['getters'][name], components(name)
    v = fnode(f, getter, SDValueString.sNew(name))
    if getter == 'get_integer1':
        v = fnode(f, 'tofloat', value=v)
    x = op(f, 'div', op(f, 'add', v, const(f, *(1.0,) * n)), const(f, *(float(SCALE),) * n))
    if n == 1:
        return grey4(f, x)
    return fnode(f, 'vector4', componentsin=x, componentslast=const(f, 0, 1) if n == 2 else const(f, 1))


def unscaled(name: str, rgb: list[float]) -> str:
    """A read `scaled` drew, as its components: a float, or a vector in brackets."""
    read = ['%.3f' % (c * SCALE - 1) for c in rgb[: components(name)]]
    return read[0] if len(read) == 1 else '(%s)' % ', '.join(read)


def at_stretch(n: SDNode) -> None:
    """`n`'s $pixelratio made Absolute at stretch."""
    p = prop(n, '$pixelratio')
    cast(SDSBSCompNode, n).setPropertyInheritanceMethod(p, SDPropertyInheritanceMethod.Absolute)
    n.setPropertyValue(p, SDValueEnum.sFromValueId(cast(SDType, p.getType()).getId(), 'stretch'))


def measure_others(g: SDSBSCompGraph) -> None:
    """Each variable of ARGS['getters'] read in a square Quadrant's opacity at depth 1, and in a Pixel Processor's
    function, in a graph whose physical_size is (40, 80, 120); $pixelratio also with the FX-Map and the Pixel Processor
    made Absolute at stretch. Then $pos read through a function graph of the package, mcp_selftest_at_pos, that a
    Quadrant's opacity calls."""
    g.setAnnotationPropertyValueFromId('physical_size', SDValueFloat3.sNew(float3(40.0, 80.0, 120.0)))
    scale = calibrated(g, DEPTH_1)
    # each read's label, its variable, its FX-Map and its Pixel Processor
    probes: list[tuple[str, str, SDNode, SDSBSCompNode]] = []
    settings = [(name, name, False) for name in ARGS['getters'] if name != '$pixelratio']
    settings += [
        ('$pixelratio, its node at its default', '$pixelratio', False),
        ('$pixelratio, its node Absolute at stretch', '$pixelratio', True),
    ]
    for label, name, stretched in settings:
        fx, fg, root = fx_map(g)
        q = square(fg)
        function_on(q, 'opacity', partial(scaled, name=name))
        placed(fg, root, q, DEPTH_1)
        pp = cast(SDSBSCompNode, g.newNode('sbs::compositing::pixelprocessor'))
        in_float(g, pp)
        function_on(pp, 'perpixel', partial(scaled, name=name))
        if stretched:
            at_stretch(fx)
            at_stretch(pp)
        probes.append((label, name, fx, pp))
    at_pos = SDSBSFunctionGraph.sNew(g.getPackage())
    at_pos.setIdentifier('mcp_selftest_at_pos')
    at_pos.setOutputNode(get(at_pos, 'float2', '$pos'), True)
    through, fg, root = fx_map(g)
    q = square(fg)
    function_on(q, 'opacity', lambda f: shown_read(f, 'float2', called(f, at_pos)))
    placed(fg, root, q, DEPTH_1)
    pixels = Pixels(g)
    for label, name, fx, pp in probes:
        on = read_on(pixels, fx, scale, DEPTH_1)
        print('%s read in a Quadrant at depth 1 | %s' % (label, ', '.join(unscaled(name, rgb) for rgb in on)))
        print('%s read in a Pixel Processor | %s' % (label, unscaled(name, pixels.at(pp, 16, 16))))
    label = '$pos read through a function graph a Quadrant at depth 1 calls'
    print_reads(pixels, {DEPTH_1: scale}, [(label, through, DEPTH_1, 'float2')])


def measure_kind(g: SDSBSCompGraph) -> None:
    """The helpers' kind of a Quadrant's, a Switch's and an Iterate's function: _function_kind, which the part's
    check sends in after the helpers as KIND (checks.py, WITH_HELPERS)."""
    kind: Callable[[SDNode, SDProperty], str] = globals()['KIND']
    _, fg, _ = fx_map(g)
    for reader, definition, pid in (
        ('a Quadrant', QUADRANT, 'opacity'),
        ('a Switch', SWITCH, 'switch'),
        ('an Iterate', ITERATE, 'numberadded'),
    ):
        n = new_node(fg, definition)
        print("_function_kind of %s's %s | %s" % (reader, pid, kind(n, prop(n, pid))))


def ones(f: SDGraph) -> SDNode:
    return const(f, 1, 1, 1, 1)


def measure_set_and_get(g: SDSBSCompGraph) -> None:
    scales = {place: calibrated(g, place) for place in (ROOT, DEPTH_1)}
    cells: list[Cell] = []

    def probed(f: SDGraph) -> SDNode:
        return shown_read(f, 'float1', get(f, 'float1', 'probe'))

    def setting(then: Build) -> Build:
        return lambda f: set_then(f, 'probe', const(f, 0.75), then(f))

    for label, definition, pid, then in (
        (
            "0.75 set in a Switch's switch, read in its child",
            SWITCH,
            'switch',
            lambda f: const_bool(f, True),
        ),
        ("0.75 set in an Iterate's numberadded, read in its child", ITERATE, 'numberadded', lambda f: const_int(f, 1)),
    ):
        fx, fg, _ = fx_map(g)
        top, q = new_node(fg, definition), square(fg)
        function_on(top, pid, setting(then))
        function_on(q, 'opacity', probed)
        link(q, top, 'output1')
        fg.setOutputNode(top, True)
        cells.append((label, fx, ROOT, 'float1'))
    fx, fg, _ = fx_map(g)
    first, second, q = new_node(fg, ITERATE), new_node(fg, ITERATE), square(fg)
    function_on(first, 'numberadded', setting(lambda f: const_int(f, 1)))
    function_on(q, 'opacity', probed)
    link(q, second, 'output1')
    link(second, first, 'output1')
    fg.setOutputNode(first, True)
    cells.append(("0.75 set in an Iterate's numberadded, read below a second Iterate", fx, ROOT, 'float1'))
    # the root drawing a square too small to cover any point read
    fx, fg, root = fx_map(g)
    set_value(root, 'patterntype', pattern('square'))
    set_value(root, 'patternsize', SDValueFloat2.sNew(float2(0.01, 0.01)))
    set_value(root, 'frameoffset', SDValueFloat2.sNew(float2(0.4, 0.4)))
    function_on(root, 'opacity', setting(ones))
    q = square(fg)
    function_on(q, 'opacity', probed)
    placed(fg, root, q, DEPTH_1)
    cells.append(("0.75 set in a square Quadrant's opacity, read in its children", fx, DEPTH_1, 'float1'))
    for pid, then in (
        ('opacity', ones),
        ('patternsize', lambda f: const(f, 1, 1)),
        ('branchoffset', lambda f: const(f, 0, 0)),
        ('patterntype', lambda f: const_int(f, 0)),
    ):
        fx, fg, root = fx_map(g)
        function_on(root, pid, setting(then))
        q = square(fg)
        function_on(q, 'opacity', probed)
        placed(fg, root, q, DEPTH_1)
        label = '0.75 set in the %s of a Quadrant with no pattern, read in its children' % pid
        cells.append((label, fx, DEPTH_1, 'float1'))
    fx, fg, root = fx_map(g)
    q = square(fg)
    function_on(q, 'opacity', lambda f: shown_read(f, 'float1', get(f, 'float1', 'neverset')))
    placed(fg, root, q, ROOT)
    cells.append(('a name set nowhere', fx, ROOT, 'float1'))
    print_reads(Pixels(g), scales, cells)


def square_where(test: Build) -> Build:
    """A patterntype function: square (2) where `test` gives true, else null (0)."""
    return lambda f: fnode(f, 'ifelse', condition=test(f), ifpath=const_int(f, 2), elsepath=const_int(f, 0))


def x_of(f: SDGraph, vector: SDNode) -> SDNode:
    """The x of the float2 `vector`."""
    return fnode(f, 'swizzle1', SDValueInt.sNew(0), vector=vector)


def reads(kind: Kind, name: str, value: float) -> Build:
    """A test that the variable `name` reads `value` (a float2's x for a float2)."""

    def test(f: SDGraph) -> SDNode:
        v = get(f, kind, name)
        if kind == 'float2':
            v = x_of(f, v)
        return op(f, 'eq', v, const(f, value))

    return test


def measure_patterntype(g: SDSBSCompGraph) -> None:
    cells: list[tuple[str, SDNode, Place]] = []
    # each case: its label, its place, the patterntype function, and whether the Iterate above sets `probe` to 1
    for label, place, build, sets in (
        ("patterntype's function giving 2, at the root", ROOT, lambda f: const_int(f, 2), False),
        (
            "square where $number == 0, in an Iterate's 4 copies",
            COPIES,
            square_where(reads('float1', '$number', 0)),
            False,
        ),
        (
            "square where $number == 1, in an Iterate's 4 copies",
            COPIES,
            square_where(reads('float1', '$number', 1)),
            False,
        ),
        ('square where $depth == 0, at depth 1', DEPTH_1, square_where(reads('float1', '$depth', 0)), False),
        ('square where $pos.x == 0, at depth 1', DEPTH_1, square_where(reads('float2', '$pos', 0)), False),
        ('square where $depthpow2 == 0, at the root', ROOT, square_where(reads('float1', '$depthpow2', 0)), False),
        (
            "square where a variable its Iterate sets to 1 == 0, in the Iterate's 4 copies",
            COPIES,
            square_where(reads('float1', 'probe', 0)),
            True,
        ),
    ):
        fx, fg, root = fx_map(g)
        q = leaf(fg, place)
        set_value(q, 'opacity', grey(1))
        set_value(q, 'patterntype', pattern('null'))
        function_on(q, 'patterntype', build)
        placed(fg, root, q, place)
        if sets:
            function_on(
                fg.getOutputNodes()[0], 'numberadded', lambda f: set_then(f, 'probe', const(f, 1), const_int(f, 4))
            )
        cells.append((label, fx, place))
    pixels = Pixels(g)
    for label, fx, place in cells:
        print('%s | %s' % (label, drawn(pixels, fx, place)))


def two_copies(g: SDGraph, colour: bool, mode: int, first: Rgba, second: Rgba) -> SDNode:
    """An FX-Map, colour or grey, of an Iterate's 2 copies of one square in blendingmode `mode`: of opacity `first` in
    the copy whose $number is 0, and `second` in the other."""
    fx, fg, _ = fx_map(g)
    set_value(fx, 'colorswitch', SDValueBool.sNew(colour))
    q = square(fg, blendingmode=SDValueInt.sNew(mode))

    def by_copy(f: SDGraph) -> SDNode:
        """first + $number * (second - first)."""
        step = const(f, *(b - a for a, b in zip(first, second, strict=True)))
        return op(f, 'add', const(f, *first), fnode(f, 'mulscalar', a=step, scalar=get(f, 'float1', '$number')))

    function_on(q, 'opacity', by_copy)
    copied = new_node(fg, ITERATE, numberadded=SDValueInt.sNew(2))
    link(q, copied, 'output1')
    fg.setOutputNode(copied, True)
    return fx


def measure_drawing(g: SDSBSCompGraph) -> None:
    scales = {place: calibrated(g, place) for place in POINTS}
    # a Quadrant under each of the root's four inputs, of opacity 0.25, 0.5, 0.75 and 1
    fx_quarters, fg, root = fx_map(g)
    for i in range(4):
        link(square(fg, opacity=grey((i + 1) / 4)), root, 'output%d' % i)
    # one Quadrant under an Iterate of one copy, on the root's output0, and under a Switch, on its output3
    fx_shared, fg, root = fx_map(g)
    copies, switch, q = new_node(fg, ITERATE), new_node(fg, SWITCH), square(fg, opacity=grey(1))
    link(q, copies, 'output1')
    link(q, switch, 'output0')
    link(copies, root, 'output0')
    link(switch, root, 'output3')
    # one square, smaller than its frame and off its centre, by the nodes above it, the nearest first, each with the
    # input its child is under
    quarter, copied = (QUADRANT, 'output2'), (ITERATE, 'output1')
    chains: dict[str, list[tuple[str, str]]] = {
        'a square of patternsize (0.25, 0.5) and frameoffset (0.25, -0.25), the pixels it covers at the root': [],
        "that square under the root's output2": [quarter],
        'that square under the output2 of a Quadrant there': [quarter, quarter],
        'that square under an Iterate at the root': [copied],
        "that square under an Iterate under the root's output2": [copied, quarter],
    }
    offsets: dict[str, SDNode] = {}
    for label, chain in chains.items():
        fx, fg, _ = fx_map(g)
        top = square(fg, (0.25, 0.5), frameoffset=SDValueFloat2.sNew(float2(0.25, -0.25)))
        for definition, input_id in chain:
            above = new_node(fg, definition)
            link(top, above, input_id)
            top = above
        fg.setOutputNode(top, True)
        offsets[label] = fx
    blends: list[tuple[str, SDNode, bool]] = []
    light, dark = (0.2, 0.2, 0.2, 0.6), (0.1, 0.1, 0.1, 0.3)
    for colour, mode, (first, second) in product((True, False), (0, 1, 2), ((light, dark), (dark, light))):
        label = 'two copies in a %s FX-Map, blendingmode %d, opacity %s in copy 0 and %s in copy 1' % (
            'colour' if colour else 'grey',
            mode,
            first,
            second,
        )
        blends.append((label, two_copies(g, colour, mode, first, second), colour))
    # one square of an opacity, stored or from a function, in a colour and in a grey FX-Map
    opacity: Rgba = (0.1, 0.2, 0.9, 0.5)
    opacities: list[tuple[str, SDNode]] = []
    for stored, colour in product((True, False), (False, True)):
        fx, fg, root = fx_map(g)
        set_value(fx, 'colorswitch', SDValueBool.sNew(colour))
        set_value(root, 'patterntype', pattern('square'))
        if stored:
            set_value(root, 'opacity', SDValueFloat4.sNew(float4(*opacity)))
        else:
            function_on(root, 'opacity', lambda f: const(f, *opacity))
        label = 'one square of opacity %s, %s, in a %s FX-Map' % (
            opacity,
            'stored' if stored else 'from a function',
            'colour' if colour else 'grey',
        )
        opacities.append((label, fx))
    # a Switch at the root, a square of opacity 0.25 under its output0 and one of 0.75 under its output1
    switches: list[tuple[bool, SDNode]] = []
    for on in (False, True):
        fx, fg, _ = fx_map(g)
        switch = new_node(fg, SWITCH, switch=SDValueBool.sNew(on))
        link(square(fg, opacity=grey(0.25)), switch, 'output0')
        link(square(fg, opacity=grey(0.75)), switch, 'output1')
        fg.setOutputNode(switch, True)
        switches.append((on, fx))
    # the input image: a Pixel Processor whose pixels are ($pos.x, $pos.y, 0, 1)
    image = cast(SDSBSCompNode, g.newNode('sbs::compositing::pixelprocessor'))
    in_float(g, image)
    function_on(
        image,
        'perpixel',
        lambda f: fnode(f, 'vector4', componentsin=get(f, 'float2', '$pos'), componentslast=const(f, 0, 1)),
    )
    samples: dict[str, SDNode] = {}
    for sampler in ('samplecol', 'samplelum'):
        fx, fg, root = fx_map(g)
        link(image, fx, 'inputpattern')
        q = square(fg)

        def sampled(f: SDGraph, s: str = sampler) -> SDNode:
            v = fnode(f, s, SDValueInt2.sNew(int2(0, 0)), pos=get(f, 'float2', '$pos'))
            return v if s == 'samplecol' else grey4(f, v)

        function_on(q, 'opacity', sampled)
        placed(fg, root, q, DEPTH_1)
        samples[sampler] = fx
    hurst = {shown(n.getPropertyValue(prop(n, 'hurst'))) for n in g.getNodes() if definition_of(n) == FX_MAP}
    # three Quadrants of opacity 1, each under the one before it: each draws in the bottom-right quarter of its frame,
    # its child in the top-left one. One more, under the root's output1, holds none. No two overlap
    weighed: list[tuple[str, SDNode]] = []
    for roughness, last in ((1.0, 'square'), (0.5, 'square'), (0.0, 'square'), (1.0, 'null')):
        fx, fg, _ = fx_map(g)
        set_value(fx, 'hurst', SDValueFloat.sNew(roughness))
        nested = [
            square(fg, (0.5, 0.5), frameoffset=SDValueFloat2.sNew(float2(off, off)), opacity=grey(1))
            for off in (1 / 4, 1 / 8, 1 / 16)
        ]
        set_value(nested[2], 'patterntype', pattern(last))
        for above, below in pairwise(nested):
            link(below, above, 'output0')
        link(square(fg, opacity=grey(1)), nested[0], 'output1')
        fg.setOutputNode(nested[0], True)
        weighed.append(('hurst %g, the deepest a %s' % (roughness, last), fx))
    pixels = Pixels(g)
    for place, label in (
        (ROOT, 'a pattern of opacity 1 at the root'),
        (DEPTH_1, 'a pattern of opacity 1 at depth 1, the root drawing none'),
        (DEPTH_2, 'a pattern of opacity 1 at depth 2, the two above drawing none'),
        (COPIES, "a pattern of opacity 1 in an Iterate's 4 copies"),
    ):
        print('%s | %s' % (label, ', '.join('%.3f' % pixels.at(scales[place], x, y)[0] for x, y in POINTS[place])))
    quarters = read_on(pixels, fx_quarters, scales[DEPTH_1], DEPTH_1)
    print(
        "Quadrants of opacity 0.25, 0.5, 0.75 and 1 under the root's output0 to output3 | %s"
        % ', '.join('%.3f' % rgb[0] for rgb in quarters)
    )
    print(
        "one Quadrant under an Iterate on the root's output0 and a Switch on its output3 | %s"
        % drawn(pixels, fx_shared, DEPTH_1)
    )
    for label, fx in offsets.items():
        print('%s | %s' % (label, covered(pixels, fx)))
    for label, fx in opacities:  # a colour FX-Map's four values, a grey one's one
        print('%s | %s' % (label, ', '.join('%.3f' % v for v in pixels.at(fx, 32, 32))))
    for on, fx in switches:
        print(
            'a Switch, a square of opacity 0.25 under its output0 and one of 0.75 under its output1, switch %s | %.3f'
            % ('true' if on else 'false', pixels.at(fx, 32, 32)[0])
        )
    for label, fx, colour in blends:
        drew = pixels.at(fx, 32, 32)
        print('%s | %s' % (label, '%.3f, %.3f' % (drew[0], drew[3]) if colour else '%.3f' % drew[0]))
    for label, fx in weighed:
        drew = [pixels.at(fx, x, y)[0] for x, y in ((48, 48), (24, 24), (12, 12), (48, 16))]
        print('patterns at depths 0, 1, 2 and 1, %s | %s' % (label, ', '.join('%.3f' % v for v in drew)))
    print("the FX-Maps' hurst, as made | %s" % ', '.join(sorted(hurst)))
    col = read_on(pixels, samples['samplecol'], scales[DEPTH_1], DEPTH_1)
    print(
        'samplecol(0, $pos) at depth 1, of an input image of pixels ($pos.x, $pos.y, 0, 1) | %s'
        % ', '.join('(%.3f, %.3f)' % (rgb[0], rgb[1]) for rgb in col)
    )
    lum = read_on(pixels, samples['samplelum'], scales[DEPTH_1], DEPTH_1)
    print('samplelum(0, $pos) at depth 1, of that image | %s' % ', '.join('%.3f' % rgb[0] for rgb in lum))


def function_read(function: SDGraph) -> str:
    """A function's nodes, each by its definition, its constant and the definitions feeding its inputs, sorted; then
    its output node's definition."""
    nodes = []
    for x in function.getNodes():
        constant = x.getPropertyFromId('__constant__', IN)
        feeds = sorted(
            '%s<-%s' % (p.getId(), short_definition(cast(SDNode, c.getInputPropertyNode())))
            for p in x.getProperties(IN)
            if p.isConnectable()
            for c in x.getPropertyConnections(p)
        )
        parts = [short_definition(x)]
        if constant is not None:
            parts.append(shown(x.getPropertyValue(constant)))
        nodes.append(' '.join(parts + feeds))
    return '%s -> %s' % ('; '.join(sorted(nodes)), ' '.join(short_definition(x) for x in function.getOutputNodes()))


def state(fg: SDGraph) -> State:
    """The FX-Map's graph `fg`: its nodes, links, root, the parameters away from their defaults and the functions, each
    node by its definition and id, each function with its nodes' constants and links."""
    nodes = sorted(fg.getNodes(), key=lambda n: n.getIdentifier())
    changed = [
        '%s.%s %s' % (n.getIdentifier(), p.getId(), shown(n.getPropertyValue(p)))
        for n in nodes
        for p in n.getProperties(IN)
        if not p.isConnectable() and shown(n.getPropertyValue(p)) != shown(p.getDefaultValue())
    ]
    functions = []
    for n in nodes:
        for p in n.getProperties(IN):
            function = None if p.isConnectable() else n.getPropertyGraph(p)
            if function is not None:
                functions.append('%s.%s %s' % (n.getIdentifier(), p.getId(), function_read(function)))
    return {
        'nodes': ['%s %s' % (short_definition(n), n.getIdentifier()) for n in nodes],
        'links': sorted(x for n in nodes for x in links_of(n, {}, IN)),
        'root': [n.getIdentifier() for n in fg.getOutputNodes()],
        'parameters': changed,
        'functions': functions,
    }


def print_state(fg: SDGraph) -> None:
    held = state(fg)
    for aspect in ASPECTS:
        print('%s | %s' % (aspect, ', '.join(held[aspect]) or 'none'))


def self_test_graph() -> SDGraph:
    """The graph ARGS['graph'], the self-test graph."""
    return cast(
        SDGraph,
        next(
            r for p in pm.getUserPackages() for r in p.getChildrenResources(False) if r.getIdentifier() == ARGS['graph']
        ),
    )


def prepared_fx_map() -> SDGraph:
    """The graph of the FX-Map ARGS['node'] of the graph ARGS['graph']."""
    fx = cast(SDNode, self_test_graph().getNodeFromId(ARGS['node']))
    return cast(SDGraph, fx.getReferencedResource())


def undo_edit() -> None:
    """An Iterate added, the FX-Map's Quadrant under it and the root moved to it, the Quadrant's patterntype set and a
    function made on its opacity; then the state."""
    fg = prepared_fx_map()
    q = fg.getNodes()[0]
    copies = new_node(fg, ITERATE, numberadded=SDValueInt.sNew(3))
    link(q, copies, 'output1')
    fg.setOutputNode(copies, True)
    set_value(q, 'patterntype', pattern('square'))
    function_on(q, 'opacity', lambda f: const(f, 0.5, 0.5, 0.5, 1))
    print_state(fg)


LISTED_INPUT, TWICE = 'listed_k', 'mcp_selftest_twice'  # build_listed's graph input and function graph


def twice_read(f: SDGraph) -> SDNode:
    """float2($depth, $depth), each $depth read by a get node of its own, and a const_float1 feeding nothing beside."""
    const(f, 0.5)
    return fnode(f, 'vector2', componentsin=get(f, 'float1', '$depth'), componentslast=get(f, 'float1', '$depth'))


def build_listed() -> None:
    """A new FX-Map of the graph ARGS['graph'], for describe_graph's node list (checks.py, listed): an Iterate root `it`
    over a Dot `dot` (output0) and a Switch `sw` (output1); the Dot over a Quadrant `q`; the Switch over q (output0)
    and a Quadrant `p` (output1); a Quadrant `c` under all four of p's inputs and under q's output0; and the new
    FX-Map's own Quadrant, `first`, under no node. Their parameters and functions set:
    - q's opacity a sequence, which set_function's expression can't write;
    - q's patternrotation reading the graph's input LISTED_INPUT, made here;
    - p's patternsuppl calling TWICE, a function graph of the package made here, with $depth;
    - p's frameoffset float2($depth, $depth), its $depth read by two get nodes, a const_float1 beside feeding nothing;
    - first's patternrotation a node and no output node.

    Then the line `ids`, each node's id by its name, the FX-Map node's as `fx` and the sequence's as `sequence`."""
    g = self_test_graph()
    g.newProperty(LISTED_INPUT, SDTypeFloat.sNew(), IN)
    twice = SDSBSFunctionGraph.sNew(g.getPackage())
    twice.setIdentifier(TWICE)
    twice.newProperty('k', SDTypeFloat.sNew(), IN)
    twice.setOutputNode(op(twice, 'mul', get(twice, 'float1', 'k'), const(twice, 2)), True)
    fx = g.newNode(FX_MAP)
    fg = cast(SDGraph, fx.getReferencedResource())
    first = fg.getNodes()[0]
    it = new_node(fg, ITERATE, numberadded=SDValueInt.sNew(3))
    dot = new_node(fg, DOT)
    sw = new_node(fg, SWITCH, randomseed=SDValueInt.sNew(7))
    q = new_node(fg, QUADRANT, patterntype=pattern('square'), blendingmode=fx_enum('blendingmode', 'alphablend'))
    p = new_node(
        fg,
        QUADRANT,
        patterntype=pattern('disc'),
        patternsize=SDValueFloat2.sNew(float2(0.5, 0.25)),
        patternrotation=SDValueFloat.sNew(0.3),
        blendingmode=fx_enum('blendingmode', 'max'),
    )
    c = new_node(fg, QUADRANT, imagefiltering=fx_enum('imagefiltering', 'nearest'))
    for child, parent, input_id in [(dot, it, 'output0'), (sw, it, 'output1'), (q, dot, 'output'), (q, sw, 'output0')]:
        link(child, parent, input_id)
    link(p, sw, 'output1')
    for i in range(4):
        link(c, p, 'output%d' % i)
    link(c, q, 'output0')
    fg.setOutputNode(it, True)
    function_on(sw, 'switch', lambda f: op(f, 'gt', get(f, 'float1', '$number'), const(f, 1)))
    function_on(c, 'patternsize', lambda f: get(f, 'float2', '$pos'))
    function_on(c, 'patternrotation', lambda f: op(f, 'mul', get(f, 'float1', '$depth'), const(f, 0.25)))
    function_on(c, 'patternsuppl', lambda f: get(f, 'float1', '$depthpow2'))
    function_on(q, 'opacity', lambda f: set_then(f, 'probe', const(f, 0.5), const(f, 1, 1, 1, 1)))
    function_on(q, 'patternrotation', lambda f: get(f, 'float1', LISTED_INPUT))
    function_on(p, 'patternsuppl', lambda f: called(f, twice, k=get(f, 'float1', '$depth')))
    function_on(p, 'frameoffset', twice_read)
    const(cast(SDGraph, first.newPropertyGraph(prop(first, 'patternrotation'), 'SDSBSFunctionGraph')), 0.5)
    sequence = cast(SDGraph, q.getPropertyGraph(prop(q, 'opacity'))).getOutputNodes()[0]
    named = {'fx': fx, 'it': it, 'dot': dot, 'sw': sw, 'q': q, 'p': p, 'c': c, 'first': first, 'sequence': sequence}
    print('ids | %s' % json.dumps({name: n.getIdentifier() for name, n in named.items()}))


def build_linked() -> None:
    """A package of its own, its graph ARGS['graph'], saved as linked.sbs in ARGS['folder'] and loaded again, left
    loaded: an FX-Map whose root, the new FX-Map's Quadrant `r`, has the Quadrants a, b, c and d under its output0 to
    output3. a and b share one parameter set, of opacity 0.25, the saved file edited as the `shared` part edits it.
    Then c, loaded, draws a disc, its opacity a sequence, which set_function's expression can't write, and its
    patternrotation $depth * 0.25; and r's patternrotation is $depthpow2. Then the line `ids`, each node's id by its
    name, the FX-Map node's as `fx`."""
    package, g = new_graph(ARGS['graph'])
    fx, fg, r = fx_map(g)
    a, b = new_node(fg, QUADRANT, opacity=grey(0.25)), new_node(fg, QUADRANT, opacity=grey(0.25))
    c, d = new_node(fg, QUADRANT), new_node(fg, QUADRANT)
    for i, child in enumerate((a, b, c, d)):
        link(child, r, 'output%d' % i)
    named = {'fx': fx, 'r': r, 'a': a, 'b': b, 'c': c, 'd': d}
    ids = {name: n.getIdentifier() for name, n in named.items()}
    loaded = reloaded(package, os.path.join(ARGS['folder'], 'linked.sbs'), shared_with(ids['a'], ids['b']))
    again = fx_graph_of(loaded)
    c = cast(SDNode, again.getNodeFromId(ids['c']))
    set_value(c, 'patterntype', pattern('disc'))
    function_on(
        cast(SDNode, again.getNodeFromId(ids['r'])), 'patternrotation', lambda f: get(f, 'float1', '$depthpow2')
    )
    function_on(c, 'opacity', lambda f: set_then(f, 'probe', const(f, 0.5), const(f, 1, 1, 1, 1)))
    function_on(c, 'patternrotation', lambda f: op(f, 'mul', get(f, 'float1', '$depth'), const(f, 0.25)))
    print('ids | %s' % json.dumps(ids))


def read_built() -> None:
    """The FX-Maps ARGS['cells'] names of the 64 px graph ARGS['graph'], which set_fx_map built, made to compute float,
    then read: a line for each cell, its reads at its place divided by what an FX-Map of the script's own, its leaf
    there of opacity 1 (calibrated), draws, as the `variables` part prints its own (print_reads)."""
    g = cast(SDSBSCompGraph, self_test_graph())
    cells: list[Cell] = []
    for label, node_id, place, kind in ARGS['cells']:
        fx = cast(SDSBSCompNode, g.getNodeFromId(node_id))
        in_float(g, fx)
        cells.append((label, fx, place, kind))
    scales = {place: calibrated(g, place) for place in {cell[2] for cell in cells}}
    print_reads(Pixels(g), scales, cells)


def number_of(f: SDGraph) -> SDNode:
    return get(f, 'float1', '$number')


type Held = bool | int | float | float2 | float4  # a parameter's value of an FX-Map's node, as get() gives it


def held_value(f: SDGraph, held: Held) -> SDNode:
    """A constant node of the value `held`, of the type a function gives it."""
    if isinstance(held, bool):
        return const_bool(f, held)
    if isinstance(held, int):
        return const_int(f, held)
    if isinstance(held, float):
        return const(f, held)
    return const(f, held.x, held.y) if isinstance(held, float2) else const(f, held.x, held.y, held.z, held.w)


def uniform(g: SDGraph, colour: tuple[float, float, float, float]) -> SDNode:
    """A uniform colour of `colour`, in 32-bit float."""
    u = cast(SDSBSCompNode, g.newNode('sbs::compositing::uniform'))
    set_value(u, 'outputcolor', SDValueColorRGBA.sNew(ColorRGBA(*colour)))
    in_float(g, u)
    return u


class Images:
    """The input images the image parameters' leaves draw: two greys, 0.25 and 0.75; one of colour 0.8 and alpha 0.5;
    and a 2 px ramp, its texels the greys 0.25 and 0.75 from left to right."""

    def __init__(self, g: SDGraph) -> None:
        self.dark, self.light = uniform(g, (0.25, 0.25, 0.25, 1)), uniform(g, (0.75, 0.75, 0.75, 1))
        self.alpha = uniform(g, (0.8, 0.8, 0.8, 0.5))
        ramp = cast(SDSBSCompNode, g.newNode('sbs::compositing::pixelprocessor'))
        size = prop(ramp, '$outputsize')
        ramp.setPropertyInheritanceMethod(size, SDPropertyInheritanceMethod.Absolute)
        ramp.setPropertyValue(size, SDValueInt2.sNew(int2(1, 1)))
        function_on(
            ramp,
            'perpixel',
            lambda f: grey4(f, x_of(f, get(f, 'float2', '$pos'))),
        )
        in_float(g, ramp)
        self.ramp = ramp


# what a probe's node draws: it makes the node, of the probe's reader, in the FX-Map's graph, its leaves those `make`
# makes
type Draw = Callable[[SDGraph, Callable[[], SDNode]], SDNode]
FX_VARIABLES: tuple[FxVariable, ...] = ('$number', '$depth', '$depthpow2', '$pos')
# the test putting a place in class 1, by the variable a function reads: the variable (a float2's x), an operator and
# a threshold. $number 2 or more; $depth 2; $depthpow2 0.25; $pos.x 0.5 or more
CLASS_1: dict[FxVariable, tuple[str, float]] = {
    '$number': ('gteq', 2),
    '$depth': ('gteq', 1.5),
    '$depthpow2': ('lr', 0.375),
    '$pos': ('gteq', 0.5),
}
# the places of the tree layout, each a frame (left, top, size in px): two depth-1 quarters, the top-left and top-right,
# and a depth-2 sixteenth, the top-left of the bottom-left quarter; and the class of each place by CLASS_1
TREE_FRAMES = ((0, 0, 32), (32, 0, 32), (0, 32, 16))
TREE_CLASSES: dict[FxVariable, tuple[int, ...]] = {'$depth': (0, 0, 1), '$depthpow2': (0, 0, 1), '$pos': (0, 1, 0)}
COPY_CLASSES = (0, 0, 1, 1)  # the class of each of an Iterate's 4 copies by CLASS_1: 2 and 3 apart from 0 and 1


class Probe(NamedTuple):
    """A parameter whose function's returned value is read (measure_returns): its node's reader and its id; the two
    values its functions return, one per class of places; what its node draws (Draw); where in a place's frame the
    draw is read, as fractions, a strip read at its centre; how the copies of an Iterate are told apart: overlapping
    and added (`overlap`), each on a strip of its own (`strips`, for draws that don't add, such as rand), or blended in
    a grey FX-Map (`blend`, blendingmode, measure_returns); and the images connected into the FX-Map node's
    inputpattern, inputpattern:1... in order."""

    reader: Reader
    pid: str
    values: tuple[Held, Held]
    draw: Draw
    at: tuple[float, float]
    copies: Literal['overlap', 'strips', 'blend'] = 'overlap'
    images: tuple[SDNode, ...] = ()


def plain(fg: SDGraph, make: Callable[[], SDNode]) -> SDNode:
    return make()


def with_set(**values: SDValue) -> Draw:
    """A leaf whose parameters `values` are set."""

    def draw(fg: SDGraph, make: Callable[[], SDNode]) -> SDNode:
        leaf = make()
        for pid, value in values.items():
            set_value(leaf, pid, value)
        return leaf

    return draw


def over_a_child(fg: SDGraph, make: Callable[[], SDNode]) -> SDNode:
    """A Quadrant drawing nothing, a square of half its frame under its output0, its top-left quarter."""
    holder = make()
    set_value(holder, 'patterntype', pattern('null'))
    link(square(fg, (0.5, 0.5)), holder, 'output0')
    return holder


def rand_leaf(fg: SDGraph, make: Callable[[], SDNode]) -> SDNode:
    """A leaf whose opacity is the grey rand(1)."""
    leaf = make()
    function_on(leaf, 'opacity', lambda f: grey4(f, fnode(f, 'rand', a=const(f, 1))))
    return leaf


def blending(fg: SDGraph, make: Callable[[], SDNode]) -> SDNode:
    """A leaf whose opacity is a function of fourth 0.3, which a grey FX-Map draws."""
    leaf = make()
    function_on(leaf, 'opacity', lambda f: const(f, 1, 1, 1, 0.3))
    return leaf


def switching(fg: SDGraph, make: Callable[[], SDNode]) -> SDNode:
    """A Switch over a leaf of opacity 0.25 (output0) and one of 0.75 (output1)."""
    switch = new_node(fg, SWITCH)
    for i, grey_value in enumerate((0.25, 0.75)):
        leaf = make()
        set_value(leaf, 'opacity', grey(grey_value))
        link(leaf, switch, 'output%d' % i)
    return switch


def switching_rand(fg: SDGraph, make: Callable[[], SDNode]) -> SDNode:
    """A Switch over one rand leaf, under both its inputs."""
    switch, leaf = new_node(fg, SWITCH), rand_leaf(fg, make)
    link(leaf, switch, 'output0')
    link(leaf, switch, 'output1')
    return switch


def iterating(fg: SDGraph, make: Callable[[], SDNode]) -> SDNode:
    """An Iterate repeating a leaf of opacity 0.25."""
    copies, leaf = new_node(fg, ITERATE), make()
    set_value(leaf, 'opacity', grey(0.25))
    link(leaf, copies, 'output1')
    return copies


def iterating_rand(fg: SDGraph, make: Callable[[], SDNode]) -> SDNode:
    """An Iterate repeating a rand leaf."""
    copies = new_node(fg, ITERATE)
    link(rand_leaf(fg, make), copies, 'output1')
    return copies


# what most probes share: the point read, at the centre of each place, and the two values held of a seed and a flag
CENTRE = (0.5, 0.5)
SEEDS: tuple[Held, Held] = (0, 3)
FLAGS: tuple[Held, Held] = (False, True)


def quadrant_probes(images: Images) -> list[Probe]:
    """Every parameter of a Quadrant, with what shows its value: a draw read at a point of each place. The settings
    were chosen in a scratch run before the check: a hemisphere's centre drew 1 + patternsuppl, 0.25 turns a bar
    upright, and branchoffset (0.5, 0) moved a child at the root half the image. branchoffset's 0.125 keeps each child
    in its own place, where 0.5 moved one into another's."""
    image = with_set(patterntype=pattern('image_entry'))
    return [
        Probe('a Quadrant', 'opacity', (float4(0.25, 0.25, 0.25, 1), float4(0.75, 0.75, 0.75, 1)), plain, CENTRE),
        Probe('a Quadrant', 'branchoffset', (float2(0, 0), float2(0.125, 0)), over_a_child, (0.15, 0.25)),
        Probe('a Quadrant', 'patterntype', (2, 0), plain, CENTRE),
        Probe(
            'a Quadrant',
            'frameoffset',
            (float2(0, 0), float2(0.25, 0)),
            with_set(patternsize=SDValueFloat2.sNew(float2(0.25, 0.25))),
            CENTRE,
        ),
        Probe('a Quadrant', 'patternsize', (float2(1, 1), float2(0.25, 0.25)), plain, (0.8, 0.5)),
        Probe(
            'a Quadrant',
            'patternrotation',
            (0.0, 0.25),
            with_set(patternsize=SDValueFloat2.sNew(float2(1.0, 0.2))),
            (0.5, 0.3125),
        ),
        Probe('a Quadrant', 'patternsuppl', (0.0, 1.0), with_set(patterntype=pattern('hemisphere')), CENTRE),
        Probe('a Quadrant', 'blendingmode', (1, 0), blending, CENTRE, 'blend'),
        Probe('a Quadrant', 'randomseed', SEEDS, rand_leaf, CENTRE, 'strips'),
        Probe('a Quadrant', 'randominherited', FLAGS, rand_leaf, CENTRE, 'strips'),
        Probe('a Quadrant', 'imageindex', (0, 1), image, CENTRE, images=(images.dark, images.light)),
        Probe('a Quadrant', 'imagepremul', FLAGS, image, CENTRE, images=(images.alpha,)),
        Probe('a Quadrant', 'imagefiltering', (1, 2), image, (0.40625, 0.5), images=(images.ramp,)),
    ]


def switch_and_iterate_probes() -> list[Probe]:
    """Every parameter of a Switch and an Iterate, with what shows its value, as quadrant_probes."""
    return [
        Probe('a Switch', 'switch', FLAGS, switching, CENTRE),
        Probe('a Switch', 'randomseed', SEEDS, switching_rand, CENTRE, 'strips'),
        Probe('a Switch', 'randominherited', FLAGS, switching_rand, CENTRE, 'strips'),
        Probe('an Iterate', 'numberadded', (1, 2), iterating, CENTRE),
        Probe('an Iterate', 'randomseed', SEEDS, iterating_rand, CENTRE, 'strips'),
        Probe('an Iterate', 'randominherited', FLAGS, iterating_rand, CENTRE, 'strips'),
    ]


def by_variable(variable: FxVariable, values: tuple[Held, Held]) -> Build:
    """A function returning values[1] where `variable` puts a place in class 1 (CLASS_1), else values[0]."""

    def build(f: SDGraph) -> SDNode:
        read = get(f, VARIABLES[variable], variable)
        if VARIABLES[variable] == 'float2':
            read = x_of(f, read)
        operator, threshold = CLASS_1[variable]
        a, b = values
        return fnode(
            f,
            'ifelse',
            condition=op(f, operator, read, const(f, threshold)),
            ifpath=held_value(f, b),
            elsepath=held_value(f, a),
        )

    return build


def by_loop(values: tuple[Held, Held]) -> Build:
    """A function returning values[1] where the variable its loop counts to 2 reads so after it, else values[0]."""

    def build(f: SDGraph) -> SDNode:
        def set_to(value: SDNode) -> SDNode:
            return fnode(f, 'set', SDValueString.sNew('count'), value=value)

        def count() -> SDNode:
            return get(f, 'float1', 'count')

        loop = fnode(
            f,
            'while',
            SDValueInt.sNew(2),
            init=set_to(const(f, 0)),
            cond=op(f, 'gteq', count(), const(f, 2)),
            loop=set_to(op(f, 'add', count(), const(f, 1))),
        )
        return fnode(f, 'sequence', seqin=loop, seqlast=by_two(f, count(), values))

    return build


def by_input_value(values: tuple[Held, Held]) -> Build:
    """A function returning values[1] where the FX-Map node's input value `#k`, which feed() gives 2, reads so, else
    values[0]."""
    return lambda f: by_two(f, get(f, 'float1', '#k'), values)


def by_two(f: SDGraph, read: SDNode, values: tuple[Held, Held]) -> SDNode:
    """values[1] where the float `read`, 2 or 0, is 2, else values[0]."""
    a, b = values
    return fnode(
        f,
        'ifelse',
        condition=op(f, 'gt', read, const(f, 1.5)),
        ifpath=held_value(f, b),
        elsepath=held_value(f, a),
    )


def feed(two: SDNode, fx: SDNode) -> SDNode:
    """The FX-Map node `fx`, its new input value `#k` fed by the Value Processor `two`."""
    fx.newProperty('#k', SDTypeFloat.sNew(), IN)
    link(two, fx, '#k')
    return fx


# the functions that compute which of two values to return, by what the lines printed say of them
COMPUTED: dict[str, Callable[[tuple[Held, Held]], Build]] = {
    'holding a loop': by_loop,
    'reading an input value': by_input_value,
}


def built(g: SDGraph, p: Probe, tree: bool, function: Build) -> SDNode:
    """An FX-Map of p's node, its parameter given `function`: in the tree layout (`tree`), the node under the
    top-left and top-right inputs of the new FX-Map's Quadrant, which draws nothing, and under the output0 of a
    Quadrant at its bottom-left; else in an Iterate's 4 copies. On strips, below an Iterate, a Switch above it sets the
    variable `copy` to the outer copy, which places the strips: the leaf's $number there is the inner Iterate's, 0. A
    blend probe's FX-Map is grey, and its tree draws a square of opacity 0.4 at the root, under its nodes."""
    fx, fg, root = fx_map(g)
    for i, image in enumerate(p.images):
        link(image, fx, 'inputpattern:%d' % i if i else 'inputpattern')
    grey_map = p.copies == 'blend'
    if grey_map:
        set_value(fx, 'colorswitch', SDValueBool.sNew(False))
    strips = not tree and p.copies == 'strips'
    by = 'copy' if strips and p.reader == 'an Iterate' else '$number'

    def make() -> SDNode:
        return strip_leaf(fg, by) if strips else square(fg)

    node = p.draw(fg, make)
    function_on(node, p.pid, function)
    if tree:
        if grey_map:
            set_value(root, 'patterntype', pattern('square'))
            function_on(root, 'opacity', lambda f: const(f, 1, 1, 1, 0.4))
        middle = new_node(fg, QUADRANT)
        for parent, input_id in ((root, 'output0'), (root, 'output1'), (middle, 'output0')):
            link(node, parent, input_id)
        link(middle, root, 'output2')
        return fx
    top = node
    if by == 'copy':
        top = new_node(fg, SWITCH)
        function_on(top, 'switch', lambda f: set_then(f, 'copy', number_of(f), const_bool(f, False)))
        link(node, top, 'output0')
        link(node, top, 'output1')
    placed(fg, root, top, COPIES)
    return fx


def blended(g: SDGraph, mode: Build) -> SDNode:
    """An FX-Map of an Iterate's 3 copies of a full square, copy n's opacity of fourth 0.5 / (1 + 1.5 n): 0.5, 0.2 and
    0.125, in a grey FX-Map, its blendingmode by `mode`'s function."""
    fx, fg, _ = fx_map(g)
    set_value(fx, 'colorswitch', SDValueBool.sNew(False))
    copies = new_node(fg, ITERATE, numberadded=SDValueInt.sNew(3))
    fg.setOutputNode(copies, True)
    q = square(fg)
    function_on(
        q,
        'opacity',
        lambda f: fnode(
            f,
            'vector4',
            componentsin=const(f, 1, 1, 1),
            componentslast=op(
                f, 'div', const(f, 0.5), op(f, 'add', const(f, 1), op(f, 'mul', const(f, 1.5), number_of(f)))
            ),
        ),
    )
    function_on(q, 'blendingmode', mode)
    link(q, copies, 'output1')
    return fx


# what blended() draws by what its blendingmode function returns, max (1) in copies 0 and 1 and addsub (0) in copy 2:
# each copy's own gives max, max, addsub; the same value everywhere gives max three times, or addsub three times
BLENDS_BY_COPY: dict[float, Verdict] = {
    0.625: "each copy's own",
    0.5: 'the same value everywhere',
    0.825: 'the same value everywhere',
}


def alike(one: list[float], other: list[float]) -> bool:
    """Whether two draws, read at the same points, are the same."""
    return all(abs(a - b) < 0.002 for a, b in zip(one, other, strict=True))


def verdict(drawn: list[float], refs: tuple[list[float], list[float]], own: list[float], whose: Verdict) -> Verdict:
    """What the function drew, `drawn` at each point read, against the references, its two values held (`refs`), and
    what each place's own value draws (`own`): `whose` own, the same value everywhere, neither, or, the two values
    held drawing alike, nothing told. A function Designer ignored, or one drawing nothing, also gives the same value
    everywhere: it draws as one of the two values held."""

    def like(other: list[float]) -> bool:
        return alike(drawn, other)

    if alike(*refs):
        return 'nothing told'
    each, same = like(own), like(refs[0]) or like(refs[1])
    if each and not same:
        return whose
    if same and not each:
        return 'the same value everywhere'
    return 'neither'


class Run(NamedTuple):
    """A probe's FX-Maps for one variable: its function's, and those of its two values held."""

    probe: Probe
    variable: FxVariable
    function: SDNode
    held: tuple[SDNode, SDNode]


def points_of(run: Run) -> tuple[list[tuple[int, int]], tuple[int, ...]]:
    """The pixels where run's FX-Maps are read, and the class of each (CLASS_1): each strip's centre, by its copy; one
    point of the whole image, where the copies overlap, none's class; or one point of each place of the tree layout."""
    p = run.probe
    if run.variable != '$number':
        return [(x + int(p.at[0] * s), y + int(p.at[1] * s)) for x, y, s in TREE_FRAMES], TREE_CLASSES[run.variable]
    if p.copies == 'strips':
        return POINTS[COPIES], COPY_CLASSES
    return [(int(p.at[0] * 64), int(p.at[1] * 64))], ()


def measure_returns(g: SDSBSCompGraph) -> None:
    """What the function of each parameter of the readers ARGS['readers'] returns, by each FX-Map variable it reads
    (Probe, by_variable, built): the draw at each place against the two values held, built once for $number and once
    for the tree layout. $number in an Iterate's 4 copies, overlapping and added, on strips, or, for blendingmode, 3
    copies blended (blended); $depth, $depthpow2 and $pos at the tree layout's three places. There too, whether a
    function gives the value its loop computes, or the one it chooses by an input value of the FX-Map node (COMPUTED),
    of each of the two held: one value alone could be what the parameter takes without it, as blendingmode's 1. With
    'a Quadrant', also a patterntype function reading a graph input of 2."""
    quadrant = 'a Quadrant' in ARGS['readers']
    every = [*(quadrant_probes(Images(g)) if quadrant else []), *switch_and_iterate_probes()]
    chosen = [p for p in every if p.reader in ARGS['readers']]
    runs: list[Run] = []
    # by each of COMPUTED, each of the two values held; read where a function reading $pos is, in the tree layout
    computed: list[tuple[str, Run, Run]] = []
    two = new_node(g, 'sbs::compositing::valueprocessor')
    function_on(two, 'function', lambda f: const(f, 2))
    mode = None
    for p in chosen:
        held: dict[bool, tuple[SDNode, SDNode]] = {}  # the FX-Maps of the two values held, by layout: tree or not
        for variable in FX_VARIABLES:
            tree = variable != '$number'
            if not tree and p.copies == 'blend':
                mode = blended(g, by_variable(variable, p.values))
                continue
            if tree not in held:
                held_a, held_b = (built(g, p, tree, partial(held_value, held=v)) for v in p.values)
                held[tree] = held_a, held_b
            runs.append(Run(p, variable, built(g, p, tree, by_variable(variable, p.values)), held[tree]))
        for how, by in COMPUTED.items():
            second, first = (
                Run(p, '$pos', feed(two, built(g, p, True, by(values))), held[True])
                for values in (p.values, p.values[::-1])
            )
            computed.append((how, first, second))
    graph_input = None
    if quadrant:
        g.newProperty('pt', SDTypeInt.sNew(), IN)
        g.setPropertyValue(prop(g, 'pt'), SDValueInt.sNew(2))
        graph_input, _, root = fx_map(g)
        function_on(root, 'patterntype', lambda f: fnode(f, 'get_integer1', SDValueString.sNew('pt')))
    pixels = Pixels(g)
    for run in runs:
        p, variable = run.probe, run.variable
        points, classes = points_of(run)
        drew = [pixels.at(run.function, x, y)[0] for x, y in points]
        refs = (
            [pixels.at(run.held[0], x, y)[0] for x, y in points],
            [pixels.at(run.held[1], x, y)[0] for x, y in points],
        )
        if classes:
            own = [refs[c][k] for k, c in enumerate(classes)]
        else:  # each class two of the 4 copies, which add
            own = [(a + b) / 2 for a, b in zip(*refs, strict=True)]
        whose: Verdict = "each copy's own" if variable == '$number' else "each node's own"
        print(
            "%s's %s function by %s: what it returned | %s"
            % (p.reader, p.pid, variable, verdict(drew, refs, own, whose))
        )
        print(
            "%s's %s by %s, its two values held, then its function: drew | %s"
            % (p.reader, p.pid, variable, '; '.join(' '.join('%.3f' % v for v in vs) for vs in (*refs, drew)))
        )
    for how, first, second in computed:
        points, _ = points_of(second)
        drew_second, drew_first, first_held, second_held = (
            [pixels.at(n, x, y)[0] for x, y in points] for n in (second.function, first.function, *second.held)
        )
        gives = alike(drew_first, first_held) and alike(drew_second, second_held)
        gave = 'nothing told' if alike(first_held, second_held) else 'yes' if gives else 'no'
        print(
            "%s's %s function %s: whether it gave its value | %s" % (second.probe.reader, second.probe.pid, how, gave)
        )
    if mode is not None:
        drew_blend = pixels.at(mode, 32, 32)[0]
        read = next((v for k, v in BLENDS_BY_COPY.items() if abs(drew_blend - k) < 0.002), 'neither')
        print("a Quadrant's blendingmode function by $number: what it returned | %s" % read)
        print(
            "a Quadrant's blendingmode by $number, in 3 copies of opacities 0.5, 0.2 and 0.125: drew | %.3f"
            % drew_blend
        )
    if graph_input is not None:
        print(
            "a Quadrant's patterntype function reading a graph input of 2, at the root | %s"
            % drawn(pixels, graph_input, ROOT)
        )


def measure_reload(g: SDSBSCompGraph) -> None:
    """An Iterate root over a Switch over the new FX-Map's Quadrant and another, q, with functions and parameters set,
    read before a save with savePackageAs and after a reload; then the Iterate's, the Switch's and q's functions as read
    after it, and the file's nodes. q is under the Iterate too, and a square is under all four of the first Quadrant's
    inputs."""
    _, fg, root = fx_map(g)
    copies, switch, q, under = new_node(fg, ITERATE), new_node(fg, SWITCH), square(fg), square(fg)
    function_on(copies, 'numberadded', lambda f: set_then(f, 'probe', const(f, 0.1), const_int(f, 3)))
    function_on(switch, 'switch', lambda f: op(f, 'gt', get(f, 'float1', '$number'), const(f, 0.5)))
    function_on(q, 'opacity', lambda f: grey4(f, get(f, 'float1', 'probe')))
    set_value(root, 'patterntype', pattern('disc'))
    set_value(root, 'patternsize', SDValueFloat2.sNew(float2(0.5, 0.25)))
    link(root, switch, 'output0')
    link(q, switch, 'output1')
    link(switch, copies, 'output1')
    link(q, copies, 'output0')
    for i in range(4):
        link(under, root, 'output%d' % i)
    fg.setOutputNode(copies, True)
    ids = sorted(n.getIdentifier() for n in fg.getNodes())
    functions = [
        ("the Iterate's numberadded", copies.getIdentifier(), 'numberadded'),
        ("the Switch's switch", switch.getIdentifier(), 'switch'),
        ("q's opacity", q.getIdentifier(), 'opacity'),
    ]
    before = state(fg)
    with saved_and_loaded(g) as (path, loaded):
        again = fx_graph_of(loaded)
        after = state(again)
        for aspect in ASPECTS:
            print(
                '%s after the reload | %s'
                % (
                    aspect,
                    'the same, %d' % len(before[aspect])
                    if after[aspect] == before[aspect]
                    else 'differs: %s' % after[aspect],
                )
            )
        for label, node_id, pid in functions:
            n = cast(SDNode, again.getNodeFromId(node_id))
            read = function_read(cast(SDGraph, n.getPropertyGraph(prop(n, pid))))
            print('%s function, as read after the reload | %s' % (label, read))
        uses = data_of(params_graph(ET.parse(path).getroot()))
        own = sorted(uses) == ids and len(set(uses.values())) == len(uses)
        print("the file's nodes | %s" % ("the API's node ids, each with a parameter set of its own" if own else uses))


def in_the_editor() -> str:
    """The graph Designer's editor has current, its class and identifier, and the title of the graph panel (areaB_),
    once the events an open queued have run."""
    app = cast(QApplication, QApplication.instance())
    for _ in range(10):
        app.processEvents()
    # sd's getQtForPythonUIMgr() has no annotations. It gives None only without Designer's UI
    ui: QtForPythonUIMgrWrapper = sd.getContext().getSDApplication().getQtForPythonUIMgr()
    current = ui.getCurrentGraph()
    panels = [w for w in app.allWidgets() if isinstance(w, QDockWidget) and w.objectName().startswith('areaB_')]
    shown_graph = '%s %s' % (type(current).__name__, current.getIdentifier()) if current is not None else 'none'
    return '%s | panel %s' % (shown_graph, ', '.join(repr(p.windowTitle()) for p in panels) or 'none')


def measure_opening(g: SDSBSCompGraph) -> None:
    """openResourceInEditor of the package's first graph, `g`, then of the graph of an FX-Map in its second graph, then
    of another package's graph, then of the FX-Map's graph again; the graphs the views hold then; focusGraphNode of a
    node of the FX-Map's graph."""
    ui = cast(SDUIMgr, sd.getContext().getSDApplication().getUIMgr())  # there while Designer runs with its UI
    holder = SDSBSCompGraph.sNew(g.getPackage())
    holder.setIdentifier('mcp_selftest_fx_open')
    _, fg, q = fx_map(holder)
    other_pkg, other = new_graph('mcp_selftest_fx_other')
    try:
        for label, opened in (
            ("the package's first graph", g),
            ("then the FX-Map's graph, which the package's second graph holds", fg),
            ("another package's graph", other),
            ("then the FX-Map's graph", fg),
        ):
            ui.openResourceInEditor(opened)
            print('opened %s | %s' % (label, in_the_editor()))
        views = {
            ui.getGraphViewIDAt(i): ui.getGraphFromGraphViewID(ui.getGraphViewIDAt(i))
            for i in range(ui.getGraphViewIDCount())
        }
        named = {
            '%s %s' % (type(h).__name__, h.getIdentifier())
            for h in views.values()
            if h is not None and (isinstance(h, SDSBSFxMapGraph) or h.getIdentifier().startswith('mcp_selftest_fx'))
        }
        print("the graphs the editor's views hold | %s" % ', '.join(sorted(named)))
        mine = [v for v, h in views.items() if h is not None and h.getIdentifier() == 'mcp_selftest_fx_open']
        print("focusGraphNode of a node of the FX-Map's graph | %s" % tries(lambda: ui.focusGraphNode(mine[-1], q)))
    finally:
        pm.unloadUserPackage(other_pkg)


def in_own_package(measure: Callable[[SDSBSCompGraph], None]) -> Callable[[], None]:
    """`measure` run on the graph of a package of its own, unloaded after it by its UID, which a reload keeps."""

    def run() -> None:
        package, graph = new_graph('mcp_selftest_fx_maps')
        uid = package.getUID()
        try:
            measure(graph)
        finally:
            for loaded in pm.getUserPackages():
                if loaded.getUID() == uid:
                    pm.unloadUserPackage(loaded)

    return run


PARTS: dict[Part, Callable[[], None]] = {
    'graph': in_own_package(measure_graph),
    'links': in_own_package(measure_links),
    'shared': in_own_package(measure_shared),
    'variables': in_own_package(measure_variables),
    'others': in_own_package(measure_others),
    'kind': in_own_package(measure_kind),
    'set_and_get': in_own_package(measure_set_and_get),
    'patterntype': in_own_package(measure_patterntype),
    'drawing': in_own_package(measure_drawing),
    'reload': in_own_package(measure_reload),
    'opening': in_own_package(measure_opening),
    'undo_state': lambda: print_state(prepared_fx_map()),
    'undo_edit': undo_edit,
    'listed': build_listed,
    'linked': build_linked,
    'returns': in_own_package(measure_returns),
    'built_reads': read_built,
}
PARTS[ARGS['part']]()
