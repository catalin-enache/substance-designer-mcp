"""Finding nodes: search_nodes and describe_node. Finding what Designer's Python API does: search_api."""

import os
import re
from textwrap import dedent

from api_map import NEEDS
from mcp.types import CallToolResult

from server_tools.api_lookup import CLASSES, IN_MAP
from test_all_tools.common import (
    ABORT_AT,
    IN_A_FOLDER,
    INSTANCE,
    Ctx,
    Ops,
    check,
    designer_script,
    expect,
    helper_lines,
    line_starting,
    refs,
    refused,
    text,
)

# a package made and unloaded: what was listed before it, the one new, then as before (designer facts, the helpers'
# _unload_new_packages relies on them: describe.py)
NEW_PACKAGE = dedent("""
    def listed():
        return [(p.getUID(), p.getFilePath() or '') for p in _PM.getUserPackages()]
    before = listed()
    new = _PM.newUserPackage()
    made = new.getUID()
    after = listed()
    _PM.unloadUserPackage(new)
    print('NEW=%r BACK=%r' % ([entry for entry in after if entry not in before] == [(made, '')], listed() == before))
""")


async def check_a_package_made_has_a_uid_of_its_own_and_no_file_and_goes_once_unloaded(ctx: Ctx) -> None:
    """A user package made by the API is listed with a UID none of the packages listed before has, and no file;
    unloaded, the list is as before (designer facts: describe.py's _unload_new_packages finds the packages a call made
    by them, unloading none twice, which crashed Designer: REVIEW.md HLP-177)."""
    t = text(await ctx.c('execute_designer_code', {'code': ctx.helper_source + NEW_PACKAGE}))
    check(
        'designer facts',
        'a package made has a UID of its own and no file, and the list is as before once it is unloaded',
        'NEW=True BACK=True' in t,
        t.strip()[-150:],
    )


# a new node of each atomic definition, in a graph of a package made and unloaded: how many definitions, and the class of
# the resource each node refers to, of those that refer to one (GUIDE.md, Node facts)
ATOMIC_REFERENCES = dedent("""
    from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
    package = _PM.newUserPackage()
    try:
        g = SDSBSCompGraph.sNew(package)
        held = {}
        for d in g.getNodeDefinitions():
            r = g.newNode(d.getId()).getReferencedResource()
            held[d.getId()] = None if r is None else type(r).__name__
        print('DEFINITIONS=%d' % len(held))
        print('REFERENCED=%r' % {k: v for k, v in held.items() if v is not None})
    finally:
        _PM.unloadUserPackage(package)
""")


async def check_an_atomic_node_has_no_graph_behind_it(ctx: Ctx) -> None:
    """A new node of each of Designer's atomic definitions refers to no graph, but the FX-Map's, which refers to its
    own graph from the start: most atomic nodes have no graph of their own to open (GUIDE.md, Node facts). A
    Pixel or Value Processor given a function refers to that function: facts' check of what a pass over a graph's nodes
    reads."""
    t = text(await ctx.c('execute_designer_code', {'code': ctx.helper_source + ATOMIC_REFERENCES}))
    count = re.search(r'DEFINITIONS=(\d+)', t)
    check(
        'designer facts',
        "a new atomic node refers to no graph, but an FX-Map's, which refers to its own",
        count is not None
        and int(count.group(1)) > 1
        and "REFERENCED={'sbs::compositing::fxmaps': 'SDSBSFxMapGraph'}" in t,
        t.strip()[-200:],
    )


# describe_node, aborted at the first of __LINES__ it reaches (common.ABORT_AT); the packages it left, then unloaded for
# the checks after it
DESCRIBE_ABORTED = dedent("""
    before = {p.getUID() for p in _PM.getUserPackages()}
    _aborted_at(__LINES__, lambda: describe_node('levels'))
    left = [p for p in _PM.getUserPackages() if p.getUID() not in before]
    print('LEFT=%d' % len(left))
    for p in left:
        _PM.unloadUserPackage(p)
""")


async def check_an_abort_unloading_describe_nodes_package_still_unloads_it(ctx: Ctx) -> None:
    """An abort landing on describe_node's unload of the package it makes still unloads it (REVIEW.md HLP-177: it was
    left in the user's Explorer). The abort is the plugin's, raised by a tracer of the check's at that line."""
    lines = helper_lines(ctx.helper_source, r'_PM\.unloadUserPackage\(')
    code = ctx.helper_source + ABORT_AT + DESCRIBE_ABORTED.replace('__LINES__', repr(lines))
    t = text(await ctx.c('execute_designer_code', {'code': code}))
    left = re.search(r'LEFT=(\d+)', t)
    check(
        'describe_node',
        "an abort unloading describe_node's package still unloads it",
        'ABORTED' in t and left is not None and left.group(1) == '0',
        t.strip()[-150:],
    )


async def check_a_parameters_description_shows_the_characters_its_entities_stand_for(ctx: Ctx) -> None:
    """describe_node of paths_tools' mask_to_paths gives its threshold's description with the < its library file holds
    as an entity, not the entity (REVIEW.md HLP-246)."""
    t = text(await ctx.c('describe_node', {'definition': 'paths_tools.sbs/mask_to_paths'}))
    line = next((line.strip() for line in t.splitlines() if 'Mask Threshold Value' in line), t.splitlines()[0])
    check(
        'describe_node',
        "a parameter's description shows the characters its entities stand for",
        '(values < Mask Threshold Value)' in line and '&' not in line,
        line,
    )


async def check_a_library_graph_is_found_by_its_name(ctx: Ctx) -> None:
    """describe_node and apply_edits' add op take the name of a graph of Designer's library, alone or as describe_graph
    gives it (`instance:arc_pavement`), whatever its package is called. A name that several have is refused, each named,
    and one that none has as before. The refusal of describe_node, which works in a package of its own, says nothing of
    the user's package. search_nodes finds the name as describe_graph gives it. The names are Designer 16's."""
    c = ctx.c
    graph = {'graph': 'mcp_selftest_library_names'}
    if refused(await c('create_graph', {'name': graph['graph'], 'size_log2': 4})):
        return
    try:
        head = 'library node arc_pavement (pattern_arc_pavement.sbs)'
        for name in ('arc_pavement', 'instance:arc_pavement'):
            t = text(await c('describe_node', {'definition': name}))
            check('describe_node', "a library graph's name: " + name, t.startswith(head), t.splitlines()[0])
            r = await c('apply_edits', {'ops': [{'op': 'add', 'definition': name, 'ref': 'n'}], **graph})
            added = not r.is_error and ' instance:arc_pavement @' in text(r)
            check('apply_edits', "add: a library graph's name: " + name, added, text(r).splitlines()[0])
        t = text(await c('search_nodes', {'query': 'instance:arc_pavement'}))
        found = "definition='pattern_arc_pavement.sbs/arc_pavement'" in t
        check('search_nodes', 'a name as describe_graph gives it', found, t.splitlines()[0])

        # clouds_2 is also a package's file, which the name alone still gives, as search_nodes' definition of it does
        t = text(await c('describe_node', {'definition': 'clouds_2'}))
        package = t.startswith('library node clouds_2 (clouds_2.sbs)')
        check('describe_node', "a name that is a package's: that package's graph", package, t.splitlines()[0])
        three = re.escape(
            "3 graphs of Designer's library are named 'clouds_2': give the definition of one, 'clouds_2.sbs/clouds_2' "
            "(hidden in the library), 'noise_clouds_2.sbs/clouds_2' (hidden in the library) or "
            "'noise_clouds_2_v2.sbs/clouds_2'"
        )
        none = r"'%s' is neither an atomic node nor a library package \(\S.*[/\\]no_such_graph\.sbs\)"
        alone, given = 'no_such_graph', 'instance:no_such_graph'
        for name, why, refusal in (
            ('instance:clouds_2', 'a name that three library graphs have: names each', three),
            (alone, 'a name that nothing has: refused as before', none % alone),
            (given, 'a name that nothing has, as describe_graph would give it: refused as before', none % given),
        ):
            read = await c('describe_node', {'definition': name})
            added_too = await c('apply_edits', {'ops': [{'op': 'add', 'definition': name}], **graph})
            for tool, r in (('describe_node', read), ('apply_edits', added_too)):
                check(tool, why, r.is_error and re.search(refusal, text(r)) is not None, text(r))
            check(
                'describe_node',
                'its refusal says nothing of a package: ' + name,
                'modified' not in text(read),
                text(read),
            )
    finally:
        await c('close_package', {'graph_or_path': graph['graph']})


async def check_a_name_that_the_users_graph_has_too_is_refused(ctx: Ctx) -> None:
    """A library graph's name that a graph or a function graph of the user's has too is refused by describe_node and
    apply_edits' add op, alone and as describe_graph gives an instance of either. The refusal names the user's and gives
    the library's definition, which both tools take. A package's name alone, as search_nodes gives it, is taken too. The
    names are Designer 16's (REVIEW.md HLP-469)."""
    c, name = ctx.c, 'mcp_selftest_own_names'
    graph = {'graph': name}
    if refused(await c('create_graph', {'name': name, 'size_log2': 4})):
        return
    try:
        code = ctx.helper_source + dedent("""
            g = find_graph(%r)
            own = SDSBSCompGraph.sNew(g.getPackage())
            own.setIdentifier(%r)
            g.newInstanceNode(own)
        """) % (name, 'arc_pavement')
        made = await c('execute_designer_code', {'code': code})
        if refused(made) or refused(await c('set_function', {'function': 'bevel', 'expression': '0.5', **graph})):
            return
        listed = text(await c('describe_graph', graph))
        check(
            'describe_graph',
            "an instance of the user's graph, by its name",
            ' instance:arc_pavement @' in listed,
            listed,
        )

        async def both(definition: str) -> list[tuple[str, CallToolResult]]:
            add: Ops = [{'op': 'add', 'definition': definition}]
            return [
                ('describe_node', await c('describe_node', {'definition': definition})),
                ('apply_edits', await c('apply_edits', {'ops': add, **graph})),
            ]

        # `taken`: the definitions that name the library's all the same, `bevel` as its package's file
        for own, path, names, taken in (
            ('arc_pavement', 'pattern_arc_pavement.sbs/arc_pavement', ('arc_pavement', 'instance:arc_pavement'), ()),
            ('bevel', 'bevel.sbs/bevel', ('instance:bevel',), ('bevel',)),
        ):
            for given in names:
                for tool, r in await both(given):
                    mine = "%r may mean the user's own pkg:///%s in " % (given, own) in text(r)
                    ok = r.is_error and mine and text(r).endswith('give its definition, %r' % path)
                    check(tool, "a name that the user's has too: refused, giving the library's: " + given, ok, text(r))
            for definition in (path, *taken):
                for tool, r in await both(definition):
                    check(tool, "the library's all the same: " + definition, not r.is_error, text(r).splitlines()[0])
    finally:  # its graphs' names would change what the other checks' names give
        await c('close_package', {'graph_or_path': name})


# the library graph that each node of the graph %r instances, as describe_node's first line names it. No API of a tool's
# is asked: it is what the names in a listing are held against
INSTANCED = dedent("""
    for n in find_graph(%r).getNodes():
        used = n.getReferencedResource()
        file, path = used.getPackage().getFilePath(), used.getUrl().partition('?')[0][len('pkg:///'):]
        if file:
            print(n.getIdentifier(), path, '(%%s)' %% os.path.basename(file))
""")


async def check_a_library_graphs_name_in_a_listing_gives_that_graph_again(ctx: Ctx) -> None:
    """What describe_graph calls each instance of a library graph, given to describe_node, is that graph, and in an add
    op makes another node of its kind. A name that no other graph has stays as it is, in a subfolder of the library or in
    a group of its package. One that another library graph has, or a graph or a function graph of the user's, comes with
    its package's file. The user's own graph is named as before. The names are Designer 16's (REVIEW.md HLP-474)."""
    c, name = ctx.c, 'mcp_selftest_listed_names'
    graph = {'graph': name}
    if refused(await c('create_graph', {'name': name, 'size_log2': 4})):
        return
    try:
        # the user's: a graph at the root, one in a folder, and a function graph
        code = ctx.helper_source + IN_A_FOLDER % (name, 'mine', 'arc_pavement')
        at_the_root = '\nSDSBSCompGraph.sNew(find_graph(%r).getPackage()).setIdentifier(%r)\n'
        code += at_the_root % (name, 'swirl_grayscale')
        code += INSTANCE % (name, 'mine/arc_pavement')
        made = await c('execute_designer_code', {'code': code})
        if refused(made) or refused(await c('set_function', {'function': 'bevel', 'expression': '0.5', **graph})):
            return
        names = {
            'materials/pbr/bricks_001.sbs/bricks_001': 'bricks_001',
            'constant_values.sbs/float/constant_float': 'constant_float',
            'noise_clouds_2.sbs/clouds_2': None,  # three library graphs have it
            'noise_clouds_2_v2.sbs/clouds_2': None,
            'pattern_arc_pavement.sbs/arc_pavement': None,
            'swirl.sbs/swirl_grayscale': None,
            'bevel.sbs/bevel': None,
        }
        adds: Ops = [{'op': 'add', 'definition': definition} for definition in names]
        kinds = ['instance:' + (short or definition) for definition, short in names.items()]
        t = text(await c('apply_edits', {'ops': adds, **graph}))
        added: list[str] = re.findall(r'(?m)^added \d+ (\S+) @', t)
        check('apply_edits', "add: each library graph's name, with its file unless no other has it", added == kinds, t)

        t = text(await c('describe_graph', graph))
        listed: dict[str, str] = dict(re.findall(r'(?m)^(\d+) (instance:\S+) @', t))
        own = 'instance:pkg:///mine/arc_pavement'
        ok = sorted(listed.values()) == sorted([*kinds, own])
        check('describe_graph', "each library graph's name, with its file unless no other has it", ok, t)
        real = text(await c('execute_designer_code', {'code': ctx.helper_source + INSTANCED % name}))
        instanced = {
            node: used for node, _, used in (line.partition(' ') for line in real.splitlines() if ' (' in line)
        }
        for node, kind in listed.items():
            if kind == own:
                continue
            t, used = text(await c('describe_node', {'definition': kind})), instanced.get(node)
            check(
                'describe_node',
                'the name of a listing is its graph: ' + kind,
                t.startswith('library node %s\n' % used),
                t,
            )
        again: Ops = [{'op': 'add', 'definition': kind} for kind in kinds]
        t = text(await c('apply_edits', {'ops': again, **graph}))
        added = re.findall(r'(?m)^added \d+ (\S+) @', t)
        check('apply_edits', 'add: the names of a listing give nodes of the same kinds', added == kinds, t)

        t = text(await c('search_nodes', {'query': 'instance:pattern_arc_pavement.sbs/arc_pavement'}))
        ok = "definition='pattern_arc_pavement.sbs/arc_pavement'" in t and len(t.strip().splitlines()) == 1
        check('search_nodes', 'the name of a listing, with its file', ok, t)
        t = line_starting(text(await c('describe_graph', {'summary': True, **graph})), 'dependency graphs')
        ok = "noise_clouds_2_v2.sbs/clouds_2 x2 (Designer's library)" in t and "bricks_001 x2 (Designer's library)" in t
        check('describe_graph', "summary: the dependency graphs by the listing's names", ok, t)
        r = await c('describe_node', {'definition': own})
        ok = r.is_error and 'is neither an atomic node nor a library package' in text(r)
        check('describe_node', "the address of the user's own graph: not the library's of its name", ok, text(r))
    finally:  # its graphs' names would change what the other checks' names give
        await c('close_package', {'graph_or_path': name})


ONEMINUS = 'functions.sbs/Functions/Math/oneminus'
CLAMP = 'functions.sbs/Functions/Math/clamp'
CIRCLE = '3d_functions.sbs/2d_sdf_primitives/2d_sdf_circle'
# newInstanceNode of the library's function oneminus on the graph %r: what it raises, and how many nodes it made
AS_A_NODE = dedent("""
    g = find_graph(%r)
    function = _load_library(os.path.join(_library_folder(), 'functions.sbs')).findResourceFromUrl('Functions/Math/oneminus')
    before = len(_nodes(g))
    try:
        g.newInstanceNode(function)
        raised = 'nothing'
    except APIException as e:
        raised = str(e)
    print('RAISED=%%s MADE=%%d' %% (raised, len(_nodes(g)) - before))
""")


async def check_a_library_function_is_found_described_and_refused_as_a_node(ctx: Ctx) -> None:
    """search_nodes lists the functions of Designer's library after the nodes, as a formula calls them, `limit` counting
    each list on its own. It counts those the library hides, and lists them on request. describe_node describes one by
    its name, as a listing gives it or by its definition: how it is called, its inputs, what it does with variables, a
    loop in it. Of clamp, a library graph's name too, it describes the graph and names the function. An add op refuses a
    function, as Designer makes no node of one on a compositing graph. The names are Designer 16.1's."""
    c = ctx.c
    graph = {'graph': 'mcp_selftest_library_functions'}
    if refused(await c('create_graph', {'name': graph['graph'], 'size_log2': 4})):
        return
    try:
        for query, found in (
            ('ease', '\nease_in_quad(input: float) -> float  '),
            ('hsl', '\nhsl_offset(rgb: float3, hue: float, saturation: float, lightness: float) -> float3  '),
            ('random', '\nlibrary("Uniform_[A,B[", '),
            # the group the library shows it in, which its path hasn't (REVIEW.md SRV-510)
            ('comparison', '\nEquality_Float2('),
            (
                'sphere sdf',
                '\nlibrary("3d_sdf_sphere", radius?: float, center_position?: float3, p_input?: float3) -> ',
            ),
        ):
            t = text(await c('search_nodes', {'query': query}))
            _, header, functions = t.partition("\n\nFunctions of Designer's library, no nodes: ")
            check(
                'search_nodes', "the library's functions for %r, apart" % query, bool(header) and found in functions, t
            )
        t = text(await c('search_nodes', {'query': 'color', 'limit': 3}))
        lists = t.split('\n\n')
        counts = [len(part.splitlines()) for part in lists]  # the last part says how many hidden functions match
        ends = all(part.endswith('raise limit)') for part in lists[:2])
        check('search_nodes', 'limit counts the nodes and the functions apart', counts == [4, 5, 1] and ends, t)
        circle = '\nlibrary("2d_sdf_circle", position: float3, radius?: float) -> float  (hidden in the library)'
        for hidden in (False, True):  # nodes and functions shown match too
            t = text(await c('search_nodes', {'query': 'circle', 'limit': 100, 'include_hidden': hidden}))
            counted = "\n\n1 hidden function(s) of Designer's library match too: include_hidden=True" in t
            what = 'lists the hidden functions' if hidden else 'counts the hidden functions'
            check('search_nodes', what, ('2d_sdf_circle' in t, circle in t, counted) == (hidden, hidden, not hidden), t)

        described = (
            (
                'oneminus',
                'one by its name',
                ('function of Designer\'s library %s "One minus": ' % ONEMINUS, 'as oneminus(x), or', '  x '),
            ),
            ('instance:oneminus', 'one as a listing gives it', ("function of Designer's library " + ONEMINUS,)),
            (ONEMINUS, 'one by its definition', ("function of Designer's library " + ONEMINUS,)),
            (
                '3d_sdf_rock',
                'its inputs left out, its variables and its loop',
                (
                    'function of Designer\'s library 3d_functions.sbs/3d_sdf_primitives/3d_sdf_rock "Rock": ',
                    'as library("3d_sdf_rock", ',
                    ', may be left out\n',
                    '\nwhen the call leaves out p_input, reads the variable p, which another library function may write',
                    '\nwrites the variables v_rock_max_iterations, ',
                    '\nholds a loop',
                ),
            ),
            (
                'clamp',
                "the library graph of that name, and the function's definition",
                (
                    'library node clamp (clamp.sbs)',
                    "clamp is a function of Designer's library too: describe_node(%r) describes that one" % CLAMP,
                ),
            ),
            (CLAMP, 'the function of that name', ("function of Designer's library " + CLAMP, 'as library("clamp", ')),
            (
                '2d_sdf_circle',
                'one that the library hides',
                ("function of Designer's library %s (hidden in the library)" % CIRCLE, 'as library("2d_sdf_circle", '),
            ),
        )
        for definition, what, parts in described:
            t = text(await c('describe_node', {'definition': definition}))
            says = t.startswith(parts[0]) and all(part in t for part in parts)
            check('describe_node', "of the library's functions, %s: %s" % (what, definition), says, t)

        for definition in ('oneminus', 'instance:oneminus', ONEMINUS):
            r = await c('apply_edits', {'ops': [{'op': 'add', 'definition': definition}], **graph})
            why = "%r is a function of Designer's library, which makes no node: call it in a formula of " % definition
            check(
                'apply_edits', 'add: refuses a library function: ' + definition, r.is_error and why in text(r), text(r)
            )
        t = text(await c('execute_designer_code', {'code': ctx.helper_source + AS_A_NODE % graph['graph']}))
        none = 'RAISED=SDApiError.InvalidArgument MADE=0' in t
        check('designer facts', 'newInstanceNode of a library function on a compositing graph: no node', none, t)
    finally:
        await c('close_package', {'graph_or_path': graph['graph']})


# the names of search_api's map that the running Designer's API lacks, and the folder of the `sd` package it runs
MAP_NAMES = dedent("""
    import os, sys
    import sd.api
    modules = [m for name, m in list(sys.modules.items()) if name.startswith('sd.api')]
    def has(name):
        owner, _, member = name.partition('.')
        found = next((getattr(m, owner) for m in modules if hasattr(m, owner)), None)
        return found is not None and hasattr(found, member or '__name__')
    print('MISSING=%%r API=%%s' %% ([n for n in %r if not has(n)], os.path.dirname(sd.__file__)))
""")


async def check_designer_has_every_name_of_the_api_map(ctx: Ctx) -> None:
    """The running Designer's API has every class, method and value that search_api's map names, so that a new version
    can't make the map wrong unseen. search_api reads the files of that same API. It finds a method by its name,
    or by a class that inherits it; what is in `sd` outside `sd.api`; what the map names by the need's words, each with its
    signature; and what a page of Adobe's says. `limit` caps the matches in the API. A word said nowhere, and no word, give
    the classes and the functions, but for what Adobe keeps for itself."""

    async def said(query: str, limit: int = 30) -> str:
        return text(await ctx.c('search_api', {'query': query, 'limit': limit}))

    names = sorted({name for need in NEEDS for name in need.names})
    t = text(await ctx.c('execute_designer_code', {'code': MAP_NAMES % names}))
    missing, _, folder = t.strip().partition(' API=')
    check('designer facts', "search_api's map names only what Designer's API has", missing == 'MISSING=[]', t)

    t = await said('newPreset')
    first = t.splitlines()[0]
    check('search_api', "reads the running Designer's API", bool(folder) and first.endswith(' %s:' % folder), first)
    method = r'(?m)^class SDSBSCompGraph\(SDGraph\), in sd\.api\.sbs\.sdsbscompgraph  .+\n  newPreset\(.+\) -> \w+  '
    check('search_api', 'a method by its name, under its class', bool(re.search(method, t)), t)
    module = 'sd.api.sbs.sdsbscompgraph.'
    for query in (
        'SDSBSCompGraph newNode',
        'SDSBSCompGraph.newNode(sdDefinitionId)',
        module + 'SDSBSCompGraph.newNode',
    ):
        t = await said(query)
        inherited = re.search(r'(?m)^class SDGraph\(.+\n(  .+\n)*  newNode\(', t)
        check('search_api', 'a method by a class that inherits it: ' + query, bool(inherited), t)
    for query, line in (
        ('sd.getContext()', 'def sd.getContext()'),
        ('getSDApplication', '  getSDApplication()'),
        ('exportSDGraphOutputs', 'def sd.tools.export.exportSDGraphOutputs('),
        ('alignSDNodes', 'def sd.tools.graphlayout.alignSDNodes('),
    ):
        t = await said(query)
        check('search_api', 'what is outside sd.api: ' + query, bool(line_starting(t, line)), t)
    t = await said('SDNode', limit=2)
    counted = re.match(r'.+:\nclass SDNode\(.+\n  .+\n\.\.\. \d+ more \(', t)
    check('search_api', 'limit caps the matches in the API and counts the rest', bool(counted), t)
    for need in NEEDS:
        t = await said(need.need)
        parted = [name.partition('.') for name in need.names]
        listed = [
            'class %s' % owner in t and bool(re.search(r'(?m)^  (@staticmethod )?%s\b' % member, t))
            for owner, _, member in parted
        ]
        check('search_api', 'the map by the words of a need, with its signatures: ' + need.need, all(listed), t)
    t = await said('preset changed')
    named = 'SDGraphPresetInput.setValue' in t and '\n  setValue(sdValue: SDValue) -> None  ' in t
    check('search_api', 'the map names what changes a preset, setValue', named, t)
    t = await said('sbs::compositing::blend')
    page = '\n%s:' % os.path.join('pythonapi', 'modules', 'sbs_compositing.rst.txt')
    check('search_api', "a page of Adobe's by what it says", page in t, t)
    for query, start in (('zzzz', "'zzzz' is said nowhere "), ('', IN_MAP)):
        t = await said(query)
        classes = t.partition(CLASSES + '\n')[2].split('\n')[0].split(', ')
        every = t.startswith(start) and len(classes) > 100 and {'SDNode', 'sd.getContext'} <= set(classes)
        check('search_api', 'the classes and functions, for %r' % query, every, t)
        internal = {'sd.setRuntimeBinary', 'sd.capi.getCAPI', 'CAPI', 'SDRuntimeLogHandler'} & set(classes)
        check('search_api', 'nothing that Adobe keeps for itself, for %r' % query, not internal, repr(internal))


# what doing each line of search_api's map gives (designer_scripts/api_map_lines.py)
MAP_LINES = {
    'a preset changed with setValue': "[('blue', [('tint', 'x: 0.000000, y: 1.000000, z: 0.000000, w: 1.000000')])]",
    'addInput on an input the preset has': "['tint', 'tint']",
    'a float set on a float4 input of the preset': '0.5',
    'a float added for a float4 input that the preset lacks': "['tint']",
    'the presets deleted': '0 left',
    'methods that apply a preset': '[]',
    'annotations': "{'editor': 'color', 'min': 0.25, 'max': 0.75, 'clamp': True, 'label': 'Its tint'}",
    'copy': 'written True, the package on its own file True',
    'image': 'written True',
    'deleted': ('1 added and gone True, its node kept True, referring to it True then False, the image file kept True'),
}


async def check_the_api_maps_lines_do_what_they_say(ctx: Ctx) -> None:
    """What each line of search_api's map says, done with the names it gives, in a graph of a package saved to a file."""
    c, graph = ctx.c, 'mcp_selftest_api_map'
    folder = os.path.join(ctx.scratch, 'api_map')
    os.makedirs(folder, exist_ok=True)
    file = os.path.join(folder, graph + '.sbs')
    if refused(await c('create_graph', {'name': graph, 'size_log2': 4, 'save_path': file})):
        return
    try:
        ops: Ops = [
            {'op': 'add', 'definition': 'uniform', 'ref': 'u'},
            {'op': 'add', 'definition': 'output', 'ref': 'o'},
            {'op': 'connect', 'from': 'u', 'to': 'o', 'input': 'inputNodeOutput'},
        ]
        r = await c('apply_edits', {'graph': graph, 'ops': ops})
        if refused(r):
            return
        files = {'copy': os.path.join(folder, 'copy.sbs'), 'image': os.path.join(folder, 'image.png')}
        node = refs(text(r))['u']
        t = text(await designer_script(c, 'discovery/api_map_lines', graph=graph, node=node, **files))
        expect(t, "search_api's map", MAP_LINES)
    finally:
        await c('close_package', {'graph_or_path': graph})


async def run(ctx: Ctx) -> None:
    c = ctx.c
    # --- discovery
    t = text(await c('search_nodes', {'query': 'slope blur'}))
    check('search_nodes', 'library hit', 'slope_blur.sbs/slope_blur_grayscale_2' in t, t.splitlines()[0])
    t = text(await c('search_nodes', {'query': 'levels', 'limit': 2}))
    check('search_nodes', 'atomic ranked first', t.startswith('atomic   levels'), t.splitlines()[0])
    hidden = "definition='3d_texture_jump_flood'"  # hideInLibrary=1 in Designer 16
    shown = text(await c('search_nodes', {'query': 'jump flood'}))
    all_ = text(await c('search_nodes', {'query': 'jump flood', 'include_hidden': True}))
    check('search_nodes', 'include_hidden adds hidden graphs', hidden not in shown and hidden in all_, all_)
    # a ready-made material in a subfolder of the library (ROADMAP item 41). Its name is Designer 16's
    t = text(await c('search_nodes', {'query': 'bricks 001'}))
    check(
        'search_nodes',
        'finds a material in a subfolder',
        "definition='materials/pbr/bricks_001'" in t,
        t.splitlines()[0],
    )
    t = text(await c('describe_node', {'definition': 'materials/pbr/bricks_001'}))
    check(
        'describe_node',
        'a material in a subfolder',
        "'basecolor'" in t and 'library node bricks_001' in t,
        t.splitlines()[0],
    )
    # a real .sbs outside the library is refused for being outside, not for being missing (TST-113)
    outside = os.path.join(ctx.scratch, 'outside_library.sbs')
    with open(outside, 'w', encoding='utf-8') as f:
        f.write('<package/>')
    r_ = await c('describe_node', {'definition': outside})
    check(
        'describe_node',
        'a definition stays in the library folder',
        r_.is_error and '(outside ' in text(r_),
        text(r_)[-150:],
    )
    # the graph part is looked up inside the package, so it can't leave it either (REVIEW.md HLP-61)
    r_ = await c('describe_node', {'definition': 'hbao.sbs/../bevel'})
    check(
        'describe_node',
        "a definition's graph stays in its package",
        r_.is_error and 'not found in' in text(r_),
        text(r_)[-150:],
    )
    # a graph in a group is named with its group, and that name works (REVIEW.md SRV-56)
    t = text(await c('search_nodes', {'query': 'constant float', 'limit': 3}))
    check(
        'search_nodes',
        'names a grouped graph with its group',
        "definition='constant_values.sbs/float/constant_float'" in t,
        t.splitlines()[0],
    )
    t = text(await c('describe_node', {'definition': 'constant_values.sbs/float/constant_float'}))
    check('describe_node', 'a grouped graph', 'library node float/constant_float' in t, t.splitlines()[0])
    t = text(await c('describe_node', {'definition': 'materials/pbr/fabric_002.sbs/Resources/stains'}))
    check('describe_node', 'a grouped graph in a subfolder', 'library node Resources/stains' in t, t.splitlines()[0])
    # a group is told apart from a graph: Designer only says NotSupported (REVIEW.md HLP-63)
    r_ = await c('describe_node', {'definition': 'constant_values.sbs/float'})
    check(
        'describe_node',
        'a definition naming a group says so',
        r_.is_error and 'names a group' in text(r_),
        text(r_)[-150:],
    )
    # a material Designer hides isn't reported as absent (REVIEW.md SRV-55)
    t = text(await c('search_nodes', {'query': 'concrete pavement'}))
    check('search_nodes', 'says when hidden graphs match', 'hidden graph(s) match too: include_hidden=True' in t, t)
    t = text(await c('describe_node', {'definition': 'blend'}))
    check('describe_node', 'atomic enum', 'max=5' in t, '')
    t = text(await c('describe_node', {'definition': 'slope_blur.sbs/slope_blur_grayscale_2'}))
    check('describe_node', 'library', "output connector ids: ['Slope_Blur']" in t, t.splitlines()[0])
    await check_a_package_made_has_a_uid_of_its_own_and_no_file_and_goes_once_unloaded(ctx)
    await check_an_abort_unloading_describe_nodes_package_still_unloads_it(ctx)
    await check_a_parameters_description_shows_the_characters_its_entities_stand_for(ctx)
    await check_an_atomic_node_has_no_graph_behind_it(ctx)
    await check_a_library_graph_is_found_by_its_name(ctx)
    await check_a_name_that_the_users_graph_has_too_is_refused(ctx)
    await check_a_library_graphs_name_in_a_listing_gives_that_graph_again(ctx)
    await check_a_library_function_is_found_described_and_refused_as_a_node(ctx)
    await check_designer_has_every_name_of_the_api_map(ctx)
    await check_the_api_maps_lines_do_what_they_say(ctx)
