"""describe_summary (designer_helpers), what describe_graph(summary=True) runs, on a faked graph: each of its lines, the
one pass over the graph's nodes they read, and node_kind's names for a node with an image or a font. Designer's own reads, and
the tool in Designer: the layout and functions checks."""

import sys
import types

import pytest
from describe_fakes import Body, Frame, Function, Graph, GraphInput, InFolder, Node, Package, Resource, calling


@pytest.fixture
def helpers(faked_helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch) -> types.ModuleType:
    """The helpers, sd's frame, compositing graph and function graph classes the fake ones, and the packages under
    /Designer/ taken for Designer's library."""
    sd = sys.modules['sd']  # every sd module is this one fake (conftest's faked_helpers)
    monkeypatch.setitem(vars(sd), 'SDGraphObjectFrame', Frame)
    vars(faked_helpers).update(
        SDSBSCompGraph=Graph,
        SDSBSFunctionGraph=Function,
        _is_library_package=lambda pkg: pkg.getFilePath().startswith('/Designer/'),
        _library_folder=lambda: '/Designer/resources/packages',
        _library_names=dict,
    )
    return faked_helpers


def test_a_node_with_an_image_or_a_font_is_named_by_it_not_as_an_instance(helpers: types.ModuleType) -> None:
    # each refers to its image or font resource, which has an identifier ("designer facts", the facts check of a pass over a
    # graph's nodes); "instance:" says a graph's instance
    pkg = Package()
    nodes = [
        (Node('1', kind='bitmap', resource=Resource('ramp')), 'bitmap:ramp'),
        (Node('2', kind='svg', resource=Resource('shape')), 'svg:shape'),
        (Node('3', kind='bitmap'), 'bitmap'),  # no image yet
        (
            Node('4', kind='sbscompgraph_instance', resource=Graph([], identifier='tile_generator', package=pkg)),
            'instance:tile_generator',
        ),
        (Node('5', kind='function::instance', resource=InFolder('paint', pkg)), 'instance:paint'),
        (Node('6', kind='fxmaps', resource=Body([])), 'fxmaps'),  # its own graph has no identifier
        (Node('7', kind='text', resource=Resource('cour')), 'text:cour'),  # REVIEW.md HLP-485
        (Node('8', kind='text'), 'text'),  # a font of the system's, or none
    ]
    assert [helpers.node_kind(n) for n, _ in nodes] == [kind for _, kind in nodes]


def test_the_outputs_line_gives_each_outputs_identifier_node_usages_and_the_node_feeding_it(
    helpers: types.ModuleType,
) -> None:
    # the output's own node, so that describe_graph(node_ids=...) can reach it (the user, 2026-11-30)
    lv = Node('12', kind='levels')
    outputs = [
        Node('20', {'inputNodeOutput': lv}, kind='output', output=('basecolor', ('baseColor',))),
        Node('21', kind='output', output=('mask', ())),
        Node('22', {'inputNodeOutput': lv}, kind='output', output=('packed', ('roughness', 'metallic'))),
    ]
    assert helpers._outputs_line(outputs) == (
        'outputs (3): basecolor (node 20, usage baseColor) <- 12; mask (node 21, usage none) <- nothing; packed (node 22, '
        'usage roughness,metallic) <- 12'
    )
    assert helpers._outputs_line([]) == 'outputs: none'


def test_the_node_types_line_counts_each_kind_most_first(helpers: types.ModuleType) -> None:
    # a tie goes by name. The nodes come in no sorted order, so a dropped sort fails
    nodes = [
        Node('1', kind='output'),
        Node('2', kind='levels'),
        Node('3', kind='bitmap', resource=Resource('ramp')),
        Node('4'),
        Node('5'),
        Node('6', kind='levels'),
    ]
    assert helpers._kinds_line(nodes, ()) == 'node types (4): 2 blend, 2 levels, 1 bitmap:ramp, 1 output'
    assert helpers._kinds_line([], ()) == 'node types: none'


def test_the_frames_line_counts_the_nodes_each_frame_holds_and_those_in_none(helpers: types.ModuleType) -> None:
    # Adobe's rule, as describe_graph(frame=) lists them: edges included, a node in two overlapping frames in each. Two
    # frames of one title are each counted, where frame= refuses the title
    nodes = [
        Node('top_left', x=0, y=0),
        Node('inside', x=10, y=10),
        Node('outside_right', x=400.5, y=10),
        Node('outside_top', x=10, y=-0.5),
        Node('both', x=350, y=250),
        Node('bottom_right', x=400, y=300),
        Node('pillars_only', x=600, y=450),
        Node('east', x=1010, y=10),
        Node('far', x=900, y=900),
    ]
    frames = [
        Frame('Arches', (0, 0), (400, 300)),
        Frame('Pillars', (300, 200), (400, 300)),
        Frame('Arches', (1000, 0), (400, 300)),
    ]
    g = Graph(nodes, frames)
    assert helpers._frames_line(g, nodes) == (
        "frames (3): 'Arches' 4 nodes, 'Pillars' 3 nodes, 'Arches' 1 node; in no frame: 3 nodes"
    )
    assert helpers._frames_line(Graph(nodes), nodes) == 'frames: none'


def test_the_dependency_graphs_line_counts_the_instances_of_each_graph_with_its_package(
    helpers: types.ModuleType,
) -> None:
    # the most instanced first, a tie by name. The nodes come in no sorted order, so a dropped sort fails (REVIEW.md
    # TST-1117). A bitmap's, an SVG's and an FX-Map's resources are no graph instanced
    tiles = Graph([], identifier='tile_generator', package=Package('/Designer/resources/packages/tile_generator.sbs'))
    noise = Graph([], identifier='my_noise', package=Package('/work/noises.sbs'))
    scratch = Graph([], identifier='scratch', package=Package('', uid='7'))
    nodes = [
        Node('1', kind='sbscompgraph_instance', resource=scratch),
        Node('2', kind='sbscompgraph_instance', resource=noise),
        Node('3', kind='sbscompgraph_instance', resource=tiles),
        Node('4', kind='sbscompgraph_instance', resource=tiles),
        Node('5', kind='bitmap', resource=Resource('ramp')),
        Node('6', kind='svg', resource=Resource('shape')),
        Node('7', kind='fxmaps', resource=Body([])),
        Node('8'),
    ]
    assert helpers._dependencies_line(nodes, ()) == (
        "dependency graphs (3): tile_generator x2 (Designer's library), my_noise x1 (/work/noises.sbs), scratch x1 (an "
        'unsaved package, UID 7)'
    )
    assert helpers._dependencies_line(nodes[4:], ()) == 'dependency graphs: none'
    # while another library graph has its name, the definition that tells them apart (REVIEW.md HLP-474)
    vars(helpers)['_library_names'] = lambda: {'tile_generator': ['tile_generator.sbs', 'tiles_2.sbs']}
    assert helpers._dependencies_line(nodes[2:4], ()) == (
        "dependency graphs (1): tile_generator.sbs/tile_generator x2 (Designer's library)"
    )


def test_two_graphs_of_a_name_instanced_are_told_apart_by_their_addresses(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # each line that names an instance's graph. A name one graph has alone stays as it is, in a folder or not, as in
    # Designer's library, where 146 of 1,025 graphs are in folders
    walls = Package('/work/walls.sbs')
    grunge = Graph([], identifier='grunge', package=Package('/Designer/resources/packages/grunge.sbs'), folder='maps/')
    root, in_v2 = (Graph([], identifier='wall', package=walls, folder=folder) for folder in ('', 'v2/'))
    nodes = [
        Node(uid, kind='sbscompgraph_instance', resource=graph)
        for uid, graph in (('1', in_v2), ('2', grunge), ('3', root), ('4', in_v2), ('5', grunge))
    ]

    def said(nodes: list[Node], *packages: Package) -> list[str]:
        """The three lines, `packages` the user packages."""
        vars(helpers)['find_graph'] = lambda identifier, library: Graph(nodes, identifier='host')
        helpers._PM.getUserPackages.return_value = packages
        helpers.describe_summary('host')
        kept = ('node types', 'dependency graphs', 'nodes feeding nothing')
        return [line for line in capsys.readouterr().out.splitlines() if line.startswith(kept)]

    assert said(nodes) == [
        'node types (3): 2 instance:grunge, 2 instance:pkg:///v2/wall, 1 instance:pkg:///wall',
        "dependency graphs (3): grunge x2 (Designer's library), pkg:///v2/wall x2 (/work/walls.sbs), pkg:///wall x1 "
        '(/work/walls.sbs)',
        'nodes feeding nothing (5): 1 instance:pkg:///v2/wall, 2 instance:grunge, 3 instance:pkg:///wall, 4 '
        'instance:pkg:///v2/wall, 5 instance:grunge',
    ]
    # one of the two alone reads as any other, unless the other is open (REVIEW.md HLP-444)
    for packages, name in (([], 'wall'), ([walls], 'pkg:///v2/wall')):
        assert said(nodes[:1], *packages) == [
            'node types (1): 1 instance:%s' % name,
            'dependency graphs (1): %s x1 (/work/walls.sbs)' % name,
            'nodes feeding nothing (1): 1 instance:%s' % name,
        ]


def test_the_function_graphs_line_names_those_no_nodes_function_reaches(helpers: types.ModuleType) -> None:
    # reached through another function graph counts; called only by one nothing reaches doesn't
    pkg = Package()
    via = Function('f_via', pkg)
    Function('f_outer', pkg, [via])
    orphan = Function('f_orphan', pkg)
    Function('f_dead', pkg, [orphan])
    Function('f_none', pkg)
    Function('f_pp', pkg)
    assert helpers._uncalled_line(pkg, {'f_outer', 'f_pp'}) == (
        "function graphs (6), called by no node's function: f_dead, f_none, f_orphan"
    )
    assert helpers._uncalled_line(pkg, {'f_outer', 'f_pp', 'f_dead', 'f_none'}) == (
        "function graphs (6), called by no node's function: none"
    )
    assert helpers._uncalled_line(Package(), set()) == 'function graphs: none'


def test_the_feeding_nothing_line_leaves_the_outputs_out_and_keeps_to_the_limit(helpers: types.ModuleType) -> None:
    nodes = [Node('1'), Node('2', kind='levels'), Node('3', kind='uniform'), Node('4', kind='output')]
    assert helpers._feeding_nothing_line(nodes, (), {'2'}, 400) == 'nodes feeding nothing (2): 1 blend, 3 uniform'
    assert helpers._feeding_nothing_line(nodes, (), set(), 2) == (
        'nodes feeding nothing (3): 1 blend, 2 levels, ... 1 more (raise limit)'
    )
    assert helpers._feeding_nothing_line(nodes, (), {'1', '2', '3'}, 400) == 'nodes feeding nothing: none'


def test_one_pass_reads_each_nodes_inputs_once_and_the_calls_of_every_graph_of_the_package(
    helpers: types.ModuleType,
) -> None:
    # the calls of a parameter's function, a processor's, an FX-Map inner node's, and a node's of the package's other
    # compositing graphs, one with g's identifier in a folder (REVIEW.md SRV-440). A node's inputs are the pass's
    # costliest read (describe_summary.py's docstring)
    pkg = Package()
    names = ('f_param', 'f_pp', 'f_fx', 'f_other', 'f_namesake')
    f_param, f_pp, f_fx, f_other, f_namesake = (Function(name, pkg) for name in names)
    Function('f_never', pkg)
    a = Node('a', kind='uniform')
    b = Node('b', {'input1': a}, kind='levels', functions={'leveloutlow': Body(calling(f_param))})
    pp = Node('pp', {'input': b}, kind='pixelprocessor', functions={'perpixel': Body(calling(f_pp))})
    inner = Node('inner', kind='fxmap::paramset', functions={'opacity': Body(calling(f_fx))})
    fx = Node('fx', kind='fxmaps', resource=Body([inner]))
    out = Node('out', {'inputNodeOutput': pp}, kind='output', output=('o', ()))
    g = Graph([a, b, pp, fx, out], package=pkg)
    Graph([Node('x', functions={'opacitymult': Body(calling(f_other))})], identifier='other', package=pkg)
    Graph([Node('y', functions={'opacitymult': Body(calling(f_namesake))})], package=pkg, folder='v2/')
    read, called, elsewhere = helpers._summary_reads(g, g.getNodes())
    assert read == {'a', 'b', 'pp'}
    assert (called, elsewhere) == ({'f_param', 'f_pp', 'f_fx'}, {'f_other', 'f_namesake'})
    assert [n.properties_read for n in g.getNodes()] == [1, 1, 1, 1, 1]


ONEMINUS = 'functions.sbs/Functions/Math/oneminus'
SPHERE = '3d_functions.sbs/3d_sdf_sphere'


@pytest.fixture
def library() -> dict[str, Function]:
    """Two functions of Designer's library, by definition."""
    found: dict[str, Function] = {}
    for definition in (ONEMINUS, SPHERE):
        file, _, path = definition.partition('/')
        folder, _, name = path.rpartition('/')
        package = Package('/Designer/resources/packages/' + file)
        found[definition] = InFolder(name, package, folder=folder and folder + '/')
    return found


def test_a_pass_reads_only_the_graphs_own_functions_in_a_package_with_no_function_graph(
    helpers: types.ModuleType, library: dict[str, Function]
) -> None:
    # they may call the library's. The function graphs line says none, whatever another graph's call: none is read
    pkg = Package()
    a = Node('a', kind='uniform')
    b = Node('b', {'input1': a}, kind='levels', functions={'leveloutlow': Body(calling(library[ONEMINUS]))})
    elsewhere = Node('x', functions={'opacitymult': Body(calling(library[SPHERE]))})
    g = Graph([a, b], package=pkg)
    Graph([elsewhere], identifier='other', package=pkg)
    assert helpers._summary_reads(g, g.getNodes()) == ({'a'}, {ONEMINUS}, set())
    assert (elsewhere.properties_read, elsewhere.functions_read) == (0, 0)


def test_the_library_functions_line_names_those_the_graphs_functions_reach(
    helpers: types.ModuleType, library: dict[str, Function]
) -> None:
    # directly, or through the package's function graphs. Those that a function graph nothing here calls uses aren't
    pkg = Package()
    sphere = Function('f_sphere', pkg, [library[SPHERE]])
    Function('f_outer', pkg, [sphere])
    assert helpers._library_functions_line(pkg, {ONEMINUS, 'f_outer'}) == (
        "library functions called by its nodes' functions (2): %s, %s" % (SPHERE, ONEMINUS)
    )
    assert helpers._library_functions_line(pkg, {ONEMINUS}) == (
        "library functions called by its nodes' functions (1): " + ONEMINUS
    )
    assert helpers._library_functions_line(pkg, set()) == "library functions called by its nodes' functions: none"


def test_a_summary_gives_its_lines_in_order(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], library: dict[str, Function]
) -> None:
    # the graph's size, and the limit cutting the nodes feeding nothing (REVIEW.md HLP-359). A function graph that only
    # another graph's node calls isn't uncalled (TST-1539)
    tiles = Graph([], identifier='tile_generator', package=Package('/Designer/resources/packages/tile_generator.sbs'))
    pkg_of_g = Package()
    f_used = Function('f_used', pkg_of_g, [library[ONEMINUS]])
    Function('f_unused', pkg_of_g)
    f_elsewhere = Function('f_elsewhere', pkg_of_g)
    t = Node('1', kind='sbscompgraph_instance', resource=tiles, x=10, y=10)
    lv = Node('2', {'input1': t}, kind='levels', x=600, y=10, functions={'levelinlow': Body(calling(f_used))})
    out = Node('3', {'inputNodeOutput': lv}, kind='output', output=('basecolor', ('baseColor',)), x=900, y=10)
    lone = Node('4', kind='bitmap', resource=Resource('ramp'), x=10, y=600)
    blur = Node('5', kind='blur', x=300, y=600)
    frames = [Frame('Shape', (0, 0), (400, 300))]
    inputs = [GraphInput('wear_1', 'Wear', 'Edges')]
    g = Graph([t, lv, out, lone, blur], frames, identifier='wall', package=pkg_of_g, size=(11, 10), inputs=inputs)
    calls_of_other = {'x': Body(calling(library[SPHERE])), 'y': Body(calling(f_elsewhere))}
    Graph([Node('6', functions=calls_of_other)], identifier='other', package=pkg_of_g)
    vars(helpers)['find_graph'] = lambda identifier, library: g
    helpers.describe_summary('wall', 1)
    assert capsys.readouterr().out == (
        'graph wall: 5 nodes\n'
        '$outputsize (log2): 11 x 10\n'
        'graph inputs (1), each as \'identifier\' "label": in group "Edges": \'wear_1\' "Wear"\n'
        'outputs (1): basecolor (node 3, usage baseColor) <- 2\n'
        'node types (5): 1 bitmap:ramp, 1 blur, 1 instance:tile_generator, 1 levels, 1 output\n'
        "frames (1): 'Shape' 1 node; in no frame: 4 nodes\n"
        "dependency graphs (1): tile_generator x1 (Designer's library)\n"
        "library functions called by its nodes' functions (1): functions.sbs/Functions/Math/oneminus\n"
        "function graphs (3), called by no node's function: f_unused\n"
        'nodes feeding nothing (2): 4 bitmap:ramp, ... 1 more (raise limit)\n'
    )
