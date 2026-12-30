"""Runs inside Designer (run_designer_script), for script_runner's checks of the guide's page before a first script
(short_page.py): what plain calls of Designer's API do, one function a claim, each in packages of its own that it
unloads. Prints a line per case, `label | what it measured`. ARGS: folder, where the packages are saved; page, the
code in the page's text, in its order. A call that the page gives there is run as it gives it (`words`).

A pixel is read after graph.compute(), which computes what feeds an output node."""

import array
import ctypes
import os
import re
from collections.abc import Callable
from typing import TypedDict, cast

import sd
from sd.api.sbs.sdsbsarexporter import SDSBSARExporter
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sbs.sdsbsfunctiongraph import SDSBSFunctionGraph
from sd.api.sdbasetypes import ColorRGBA, float2, int2
from sd.api.sdgraph import SDGraph
from sd.api.sdnode import SDNode
from sd.api.sdpackage import SDPackage
from sd.api.sdpackagemgr import SDPackageMgr
from sd.api.sdproperty import SDProperty, SDPropertyCategory, SDPropertyInheritanceMethod
from sd.api.sdresource import SDResource
from sd.api.sdresourcefolder import SDResourceFolder
from sd.api.sdtexture import SDTexture
from sd.api.sdvaluebool import SDValueBool
from sd.api.sdvaluecolorrgba import SDValueColorRGBA
from sd.api.sdvalueenum import SDValueEnum
from sd.api.sdvaluefloat import SDValueFloat
from sd.api.sdvaluefloat2 import SDValueFloat2
from sd.api.sdvalueint import SDValueInt
from sd.api.sdvalueint2 import SDValueInt2
from sd.api.sdvaluestring import SDValueString
from sd.api.sdvaluetexture import SDValueTexture


class Args(TypedDict):
    folder: str
    page: list[str]


ARGS: Args = globals()['ARGS']
IN, OUT = SDPropertyCategory.Input, SDPropertyCategory.Output
RESULT = 'unique_filter_output'
FUNCTION, COMPOSITING = 'sbs::function::', 'sbs::compositing::'
app = sd.getContext().getSDApplication()
pm: SDPackageMgr = app.getPackageMgr()
type Image = tuple[str, list[float]]  # the texture's pixel format, and its values


def words(start: str, name: str = '') -> str:
    """The one call of the page that starts so, `name` put where it leaves one to the reader (`'<...>'`)."""
    found = [code for code in ARGS['page'] if code.startswith(start)]
    assert len(found) == 1, "the page's calls that start %r: %s" % (start, found)
    return re.sub("'<[^>]+>'", repr(name), found[0])


def new_graph(name: str, parent: SDPackage | SDResourceFolder | None = None) -> SDSBSCompGraph:
    """A graph of 16 px in 32-bit float, in a package of its own unless `parent` is given."""
    graph = SDSBSCompGraph.sNew(parent or pm.newUserPackage())
    graph.setIdentifier('mcp_selftest_' + name)
    for pid, value in (
        ('$outputsize', SDValueInt2.sNew(int2(4, 4))),
        ('$format', SDValueEnum.sFromValueId('sbs::compositing::format', 'hdr_high_precision')),
    ):
        p = cast(SDProperty, graph.getPropertyFromId(pid, IN))
        graph.setPropertyInheritanceMethod(p, SDPropertyInheritanceMethod.Absolute)
        graph.setPropertyValue(p, value)
    return graph


def shown(graph: SDGraph, node: SDNode) -> SDNode:
    """`node`, feeding an output node of its own."""
    output: SDNode = graph.newNode(COMPOSITING + 'output')
    node.newPropertyConnectionFromId(node.getProperties(OUT)[0].getId(), output, 'inputNodeOutput')
    return node


def image(node: SDNode) -> Image:
    """What `node` computed: 32-bit floats, in a graph of new_graph's."""
    texture = cast(SDTexture, cast(SDValueTexture, node.getPropertyValue(node.getProperties(OUT)[0])).get())
    size, row = texture.getSize(), array.array('f')
    for y in range(size.y):
        row.frombytes(
            ctypes.string_at(
                texture.getPixelBufferAddress() + y * texture.getRowPitch(), size.x * texture.getBytesPerPixel()
            )
        )
    return str(texture.getPixelFormat()).split('.')[-1], row.tolist()


def alike(one: Image, other: Image) -> bool:
    """Whether two images are the same, within what two computes of one node differ by (GUIDE.md, Graph size)."""
    return one[0] == other[0] and max(abs(a - b) for a, b in zip(one[1], other[1], strict=True)) < 0.001


def first_value(node: SDNode) -> str:
    return '%.2f' % image(node)[1][0]


def uniform(graph: SDGraph, value: float) -> SDNode:
    """A grey uniform of that value."""
    node: SDNode = graph.newNode(COMPOSITING + 'uniform')
    node.setInputPropertyValueFromId('colorswitch', SDValueBool.sNew(False))
    node.setInputPropertyValueFromId('outputcolor', SDValueColorRGBA.sNew(ColorRGBA(value, value, value, 1)))
    return node


def ramp(graph: SDGraph, colour: bool) -> SDNode:
    """A Pixel Processor giving $pos.x as a grey image, or ($pos.x, $pos.y, 0.3, 1) as a colour one."""
    node: SDNode = graph.newNode(COMPOSITING + 'pixelprocessor')
    node.setInputPropertyValueFromId('colorswitch', SDValueBool.sNew(colour))
    function = cast(
        SDGraph, node.newPropertyGraph(cast(SDProperty, node.getPropertyFromId('perpixel', IN)), 'SDSBSFunctionGraph')
    )
    pos: SDNode = function.newNode(FUNCTION + 'get_float2')
    pos.setInputPropertyValueFromId('__constant__', SDValueString.sNew('$pos'))
    if colour:
        rest: SDNode = function.newNode(FUNCTION + 'const_float2')
        rest.setInputPropertyValueFromId('__constant__', SDValueFloat2.sNew(float2(0.3, 1)))
        result: SDNode = function.newNode(FUNCTION + 'vector4')
        pos.newPropertyConnectionFromId(RESULT, result, 'componentsin')
        rest.newPropertyConnectionFromId(RESULT, result, 'componentslast')
    else:
        result = function.newNode(FUNCTION + 'swizzle1')
        result.setInputPropertyValueFromId('__constant__', SDValueInt.sNew(0))
        pos.newPropertyConnectionFromId(RESULT, result, 'vector')
    function.setOutputNode(result, True)
    return node


# each input that takes one type alone: its node, the type it takes, and what feeds the node's other inputs
ONE_TYPE: tuple[tuple[str, str, str, dict[str, str]], ...] = (
    ('normal', 'input1', 'grey', {}),
    ('gradient', 'input1', 'grey', {}),
    ('warp', 'inputgradient', 'grey', {'input1': 'colour'}),
    ('directionalwarp', 'inputintensity', 'grey', {'input1': 'colour'}),
    ('emboss', 'inputgradient', 'grey', {'input1': 'colour'}),
    ('dyngradient', 'input1', 'grey', {'input2': 'colour'}),
    ('distance', 'mask', 'grey', {'source': 'colour'}),
    ('hsl', 'input1', 'colour', {}),
    ('grayscaleconversion', 'input1', 'colour', {}),
    # an instance of a graph whose input node has the type's name
    ('input_grayscale', 'fed', 'grey', {}),
    ('input_color', 'fed', 'colour', {}),
)


def taking(package: SDPackage, input_node: str) -> SDSBSCompGraph:
    """A graph that gives its one input image, `fed`, as it is."""
    inner = SDSBSCompGraph.sNew(package)
    inner.setIdentifier('mcp_selftest_' + input_node)
    fed: SDNode = inner.newNode(COMPOSITING + input_node)
    identifier = cast(SDProperty, fed.getPropertyFromId('identifier', SDPropertyCategory.Annotation))
    fed.setPropertyValue(identifier, SDValueString.sNew('fed'))
    shown(inner, fed)
    return inner


def wrong_links() -> None:
    graph = new_graph('wrong_links')
    package = graph.getPackage()
    inner = {name: taking(package, name) for name in ('input_grayscale', 'input_color')}
    feeds = {'grey': shown(graph, ramp(graph, False)), 'colour': shown(graph, ramp(graph, True))}

    def made(name: str, links: dict[str, str]) -> tuple[SDNode, bool]:
        """A node with these feeds linked, and whether every link was made."""
        node = cast(SDNode, graph.newInstanceNode(inner[name]) if name in inner else graph.newNode(COMPOSITING + name))
        for pid, feed in links.items():
            feeds[feed].newPropertyConnectionFromId(RESULT, node, pid)
        linked = all(len(node.getPropertyConnections(cast(SDProperty, node.getPropertyFromId(p, IN)))) for p in links)
        return shown(graph, node), linked

    cases = [
        (
            '%s, a %s image into %s' % (name, 'colour' if takes == 'grey' else 'grey', pid),
            made(name, others),
            made(name, {**others, pid: 'colour' if takes == 'grey' else 'grey'}),
            made(name, {**others, pid: takes}),
        )
        for name, pid, takes, others in ONE_TYPE
    ]
    graph.compute()
    for label, (without, _), (wrong, linked), (right, _) in cases:
        got = image(without)
        print(
            '%s | linked %s, as with nothing connected %s; the right type %s'
            % (label, linked, alike(image(wrong), got), alike(image(right), got))
        )
    pm.unloadUserPackage(package)


def in_a_folder(package: SDPackage, name: str) -> SDSBSCompGraph:
    folder = SDResourceFolder.sNew(package)
    folder.setIdentifier('mcp_selftest_folder')
    return new_graph(name, folder)


def other_files() -> None:
    """A graph in a folder of a .sbs file, and of the .sbsar made from it, as a node, by the page's calls. The .sbs file
    is open already, a node added since it was saved."""
    package = pm.newUserPackage()
    made = in_a_folder(package, 'theirs')
    shown(made, uniform(made, 0.25))
    files = {end: os.path.join(ARGS['folder'], 'their_file' + end) for end in ('.sbs', '.sbsar')}
    pm.savePackageAs(package, files['.sbs'])
    SDSBSARExporter.sNew().exportPackageToSBSAR(package, files['.sbsar'])
    made.newNode(COMPOSITING + 'blur')
    for end, path in files.items():
        graph = new_graph('uses_theirs')
        names: dict[str, object] = {'app': app, 'graph': graph, 'path': path}
        exec(words('pkg = '), names)
        pkg = cast(SDPackage, names['pkg'])
        kept = pkg.isModified()
        urls: list[str] = eval(words('[r.get'), names)
        node = shown(graph, eval(words('graph.newInstanceNode(', urls[-1]), names))
        graph.compute()
        listed = ', '.join(url.partition('?')[0] for url in urls)
        print('a graph of their_file%s | %s, computes %s, unsaved changes %s' % (end, listed, first_value(node), kept))
        pm.unloadUserPackage(graph.getPackage())
        pm.unloadUserPackage(pkg)


def graphs_of_a_name() -> None:
    """Two graphs of one name, one of them in a folder, found by the page's call."""
    first = new_graph('named')
    in_a_folder(first.getPackage(), 'named')
    found: list[SDResource] = eval(words('[r for p in app', first.getIdentifier()), {'app': app})
    print('graphs found by their name | %s' % ', '.join(r.getUrl().partition('?')[0] for r in found))
    pm.unloadUserPackage(first.getPackage())


def a_size_of_its_own() -> None:
    """A node of a 16 px graph, made Absolute by the page's call, then given 8 px."""
    graph = new_graph('own_size')
    node = shown(graph, uniform(graph, 0.5))
    exec(
        words('node.setInputPropertyInheritance'),
        {'node': node, 'SDPropertyInheritanceMethod': SDPropertyInheritanceMethod},
    )
    node.setInputPropertyValueFromId('$outputsize', SDValueInt2.sNew(int2(3, 3)))
    graph.compute()
    print("a node's size, set once it is Absolute | %d pixels" % len(image(node)[1]))
    pm.unloadUserPackage(graph.getPackage())


def two_ways_to_save() -> None:
    graph = new_graph('saved_as')
    package = graph.getPackage()
    first, copy, moved = (os.path.join(ARGS['folder'], name + '.sbs') for name in ('first', 'copy', 'moved'))

    def nodes(path: str) -> int:
        with open(path, encoding='utf-8') as f:
            return f.read().count('<compNode>')

    def now() -> str:
        return '%s, unsaved changes %s' % (os.path.basename(package.getFilePath()), package.isModified())

    def saved(call: str, path: str) -> None:
        exec('pm.' + words(call), {'pm': pm, 'pkg': package, 'path': path})

    pm.savePackageAs(package, first)
    graph.newNode(COMPOSITING + 'blur')
    print('open, a node added | %s' % now())
    saved('saveCopyOfPackageAs(', copy)
    print('after saveCopyOfPackageAs | %s; nodes in the copy %d, in the file %d' % (now(), nodes(copy), nodes(first)))
    saved('savePackageAs(', moved)
    print('after savePackageAs | %s; nodes in the new file %d, in the old %d' % (now(), nodes(moved), nodes(first)))
    pm.unloadUserPackage(package)


def deleted_function() -> None:
    """A Pixel Processor whose function calls a function graph of the package, which is then deleted."""
    graph = new_graph('calls_a_function')
    called = SDSBSFunctionGraph.sNew(graph.getPackage())
    called.setIdentifier('mcp_selftest_half')
    half: SDNode = called.newNode(FUNCTION + 'const_float1')
    half.setInputPropertyValueFromId('__constant__', SDValueFloat.sNew(0.5))
    called.setOutputNode(half, True)
    node: SDNode = graph.newNode(COMPOSITING + 'pixelprocessor')
    function = cast(
        SDGraph, node.newPropertyGraph(cast(SDProperty, node.getPropertyFromId('perpixel', IN)), 'SDSBSFunctionGraph')
    )
    call = cast(SDNode, function.newInstanceNode(called))
    function.setOutputNode(call, True)
    shown(graph, node)

    def now() -> str:
        return 'the caller %s, its call refers to %s' % (first_value(node), refers(call))

    graph.compute()
    print('a function graph called | %s' % now())
    called.delete()
    print('it is deleted | %s' % now())
    # a change of the caller's own, so that Designer computes it again
    node.setInputPropertyValueFromId('$randomseed', SDValueInt.sNew(1))
    graph.compute()
    print('the caller is computed again | %s' % now())
    pm.unloadUserPackage(graph.getPackage())


def refers(call: SDNode) -> str | None:
    resource = call.getReferencedResource()
    return resource.getIdentifier() if resource else None


CLAIMS: tuple[Callable[[], None], ...] = (
    wrong_links,
    other_files,
    graphs_of_a_name,
    a_size_of_its_own,
    two_ways_to_save,
    deleted_function,
)
for claim in CLAIMS:
    claim()
