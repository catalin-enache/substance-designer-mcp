"""Which graph of Designer's library a definition names, as describe_node, apply_edits' add op, describe_graph and
list_graph_inputs take it (server_tools/discovery.py's search_nodes gives it), and which of its functions, which makes no
node. No package is loaded to find it: the .sbs files are read."""

from .core import (
    _FUNCTION_FILES,
    _PM,
    ElementTree,
    Iterator,
    SDPackage,
    SDResource,
    SDResourceFolder,
    SDSBSCompGraph,
    SDSBSFunctionGraph,
    _function_definitions,
    _library_definition,
    _library_folder,
    _library_names,
    _users_names,
    functools,
    os,
)


def _graphs_of(
    element: ElementTree.Element, groups: str = '', tag: str = 'graph'
) -> Iterator[tuple[str, ElementTree.Element]]:
    """(its path through its groups, itself) for every graph under `element` of a package's file, as search_nodes' index
    reads them (sbs_xml.py, graphs_in), or with `tag` 'function' for every function graph."""
    for child in element:
        ident = child.find('identifier')
        name = ident.get('v', '') if ident is not None else ''
        if child.tag == tag:
            yield groups + name, child
        else:
            yield from _graphs_of(child, '%s%s/' % (groups, name) if child.tag == 'group' and name else groups, tag)


def _library_graphs_named(name: str) -> list[tuple[str, str, bool]]:
    """(package file, its path through its groups, whether Designer hides it from its library) for each graph of the
    library named `name`. Only the files that hold one are parsed (_library_names)."""
    return [
        (file, path, graph.find('attributes/hideInLibrary[@v="1"]') is not None)
        for file in dict.fromkeys(_library_names().get(name, ()))
        for path, graph in _graphs_of(ElementTree.parse(file).getroot())
        if path.rpartition('/')[2] == name
    ]


def _definitions(found: list[tuple[str, str, bool]]) -> str:
    """The definitions of the graphs _library_graphs_named gives, for a refusal to offer: "'a.sbs/a' or 'b.sbs/a'"."""
    named = [
        repr(_library_definition(file, path)) + (' (hidden in the library)' if hidden else '')
        for file, path, hidden in found
    ]
    return '%s or %s' % (', '.join(named[:-1]), named[-1]) if len(named) > 1 else named[0]


@functools.cache  # for one job, as each runs the helpers anew: a batch may add one node many times
def _library_path(name: str) -> tuple[str, str]:
    """(package file, graph) of a library definition, as describe_node and apply_edits' add op take it. It is one of:

    - the package's file and the graph in it (_library_file);
    - the graph's name;
    - either as describe_graph gives it, after `instance:` (_instanced_name).

    A name alone is a package's file first, if that file holds a graph of that name, in no group: search_nodes gives
    such a definition, so it names the library's whatever graphs the user has. A function node's kind, such as `add`, is
    no graph's name: describe_node gives the function node, though blend.sbs holds a graph named add. A name that no
    library graph has gives the file it would be, for the refusal. Raises, giving the definitions to choose from, for
    any other name that several library graphs have, or one of them and a graph of the user's: a listing gives the
    user's own so (REVIEW.md HLP-469)."""
    graph = name.removeprefix('instance:')
    path, graph_id = _library_file(graph)
    if graph_id != graph:  # 'hbao.sbs/hbao', 'materials/pbr/bricks_001'
        return path, graph_id
    found = _library_graphs_named(graph)
    if not found or (
        name == graph
        and ('sbs::function::' + name in _function_definitions() or (path, name) in [f[:2] for f in found])
    ):
        return path, graph_id
    if users := _users_names().get(graph):
        raise RuntimeError(
            "%r may mean the user's own %s: for a graph of Designer's library, give its definition, %s"
            % (name, ', '.join(users), _definitions(found))
        )
    if len(found) > 1:
        raise RuntimeError(
            "%d graphs of Designer's library are named %r: give the definition of one, %s"
            % (len(found), graph, _definitions(found))
        )
    return found[0][:2]


def _library_file(name: str) -> tuple[str, str]:
    """(package file, graph) of the definition '<file>[/<graph>]', in Designer's packages folder or a
    subfolder, the file with or without its .sbs, the graph with its groups ('hbao', 'hbao.sbs/hbao',
    'materials/pbr/bricks_001', 'constant_values/float/constant_float'). A definition comes from an agent, so
    a file outside that folder is refused; the graph is looked up inside the package, which can't leave it
    (measured: '../bevel', 'sbs://bevel.sbs', an absolute path all find nothing; REVIEW.md HLP-61)."""
    pkg_dir = _library_folder()
    graph_id = ''
    if '.sbs/' in name:
        file_name, graph_id = name.split('.sbs/', 1)
        file_name += '.sbs'
    elif name.endswith('.sbs'):
        file_name = name
    else:  # the longest part naming a package (REVIEW.md HLP-60); none: what was looked for, for the refusal
        file_name = name + '.sbs'
        parts = name.split('/')
        for i in range(len(parts), 0, -1):
            candidate = '/'.join(parts[:i]) + '.sbs'
            if os.path.exists(os.path.join(pkg_dir, candidate)):
                file_name, graph_id = candidate, '/'.join(parts[i:])
                break
    path = os.path.normpath(os.path.join(pkg_dir, file_name))
    root = os.path.realpath(pkg_dir)
    try:
        inside = os.path.commonpath([root, os.path.realpath(path)]) == root
    except ValueError:  # another drive on Windows
        inside = False
    if not inside:
        raise RuntimeError('%r is neither an atomic node nor a library package (outside %s)' % (name, pkg_dir))
    return path, graph_id or os.path.splitext(os.path.basename(file_name))[0]


def _load_library(path: str) -> SDPackage:
    for p in _PM.getPackages():
        if os.path.normpath(p.getFilePath() or '') == os.path.normpath(path):
            return p
    return _PM.loadUserPackage(path)


def _library_graph(definition: str) -> SDResource:
    """The library graph a definition names, for newInstanceNode. findResourceFromUrl finds a group too, and
    newInstanceNode then says only NotSupported (measured; REVIEW.md HLP-63)."""
    path, graph_id = _library_path(definition)
    if not os.path.exists(path):
        raise RuntimeError('%r is neither an atomic node nor a library package (%s)' % (definition, path))
    res = _load_library(path).findResourceFromUrl(graph_id)
    if res is None:
        raise RuntimeError('graph %r not found in %s' % (graph_id, path))
    if isinstance(res, SDResourceFolder):
        raise RuntimeError('%r names a group of its package, not a graph' % definition)
    return res


@functools.cache  # for one job: 0.07 s over Designer 16.1's three files (measured 2026-12-28)
def _library_functions() -> list[str]:
    """The definitions of the function graphs of _FUNCTION_FILES, hidden ones too: each file and the function's path in
    it. A file that can't be read, as a later Designer's may be, gives none: search_nodes names it."""
    found: list[str] = []
    for file in _FUNCTION_FILES:
        try:
            root = ElementTree.parse(os.path.join(_library_folder(), file)).getroot()
        except (OSError, ElementTree.ParseError):
            continue
        found += ['%s/%s' % (file, path) for path, _ in _graphs_of(root, tag='function')]
    return found


def _library_function(name: str) -> str | None:
    """The definition of the function of Designer's library that `name` names: its definition, the file with or without
    its .sbs, or its identifier, either after `instance:` or not, as a listing gives a call of it (_instanced_name). No
    two of the 278 of Designer 16.1 share an identifier. Three share a library graph's, `clamp` among them."""
    name = name.removeprefix('instance:')
    if '/' in name:
        name = _library_definition(*_library_file(name))
        if name.partition('/')[0] not in _FUNCTION_FILES:
            return None  # the files not parsed for it
    return next((d for d in _library_functions() if name in (d, d.rpartition('/')[2])), None)


def _function_alone(definition: str) -> str | None:
    """The library function that `definition` names (_library_function), None when a library graph has that name too."""
    name = definition.removeprefix('instance:')
    return None if '/' not in name and name in _library_names() else _library_function(name)


def _library_graph_to_read(name: str) -> SDSBSCompGraph | None:
    """The compositing graph of Designer's library that `name` names (_library_path), for find_graph's `library`: its
    package is loaded, unless Designer holds it already. None when no package of the library is so named. Raises for a
    package without that graph, for a group and for a function graph.

    A load leaves the package unmodified, and one Undo step of Designer's own, 'Open Package(s)', whatever other packages
    it uses. Inside a tool's own undo step, it leaves that step alone, whose Undo unloads the package (measured
    2026-12-28; the lookup and batch checks)."""
    if os.path.isabs(name):  # a file of the user's, say: _library_file would refuse it as no library package
        return None
    if _function_alone(name) is None:
        if not os.path.exists(_library_path(name)[0]):
            return None
        if isinstance(graph := _library_graph(name), SDSBSCompGraph):
            return graph
    raise RuntimeError(
        "%r is no compositing graph of Designer's library, the kind read here. describe_node describes a function that a "
        "formula calls, and a script can read any function's nodes" % name
    )


def _library_node(definition: str) -> SDResource:
    """The library graph a definition names (_library_graph), for a node of a compositing graph. Raises for a function
    graph: newInstanceNode of one there makes no node and says only InvalidArgument ("designer facts", the discovery
    check of a library function)."""
    if function := _function_alone(definition):
        raise RuntimeError(
            "%r is a function of Designer's library, which makes no node: call it in a formula of set_function or "
            'set_fx_map, as library("%s", ...). describe_node(%r) gives its inputs'
            % (definition, function.rpartition('/')[2], function)
        )
    res = _library_graph(definition)
    if isinstance(res, SDSBSFunctionGraph):
        raise RuntimeError(
            "%r names a function graph, which makes no node. Of Designer's library, a formula calls only those of %s and "
            '%s' % (definition, ', '.join(_FUNCTION_FILES[:-1]), _FUNCTION_FILES[-1])
        )
    return res
