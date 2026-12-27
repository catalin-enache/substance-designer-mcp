"""describe_graph (a graph; a function: describe_functions.py; a graph's overview: describe_summary.py),
describe_node (library graphs, slider ranges, function nodes) and node textures (previews, pixels).

describe_graph(frame=) follows Adobe's rule for what a frame holds: a node is inside when its centre lies in the
frame's rectangle (Adobe's Frame page,
https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/workspace/graph-view/graph-items/frame). The API
gives no frame's nodes and no node's frame. Designer's own drag of a frame moves those nodes, a node in its title bar
and a Dot too. A node in two overlapping frames moves with each, so it is listed in each. The drag follows the rule 2
graph units inside and outside each edge ("designer facts",
editor_open_and_zoom.check_a_frames_drag_moves_the_nodes_whose_centre_it_holds). Probes found it differing from the
rule only within one graph unit of the right and top edges (frame_drag_facts.py's docstring). Adobe's page counts a
chain of docked nodes by the host of the last docked node. The API doesn't say which nodes are docked, so a docked node
counts by its own centre."""

from .core import (
    _APP,
    _MORE_HINT,
    _PM,
    _RAISE_LIMIT,
    APIException,
    Callable,
    SDApplicationPath,
    SDNode,
    SDPackage,
    SDProperty,
    SDPropertyCategory,
    SDResource,
    SDResourceFolder,
    SDSBSCompGraph,
    SDTexture,
    SDTypeEnum,
    SDValue,
    SDValueArray,
    Shown,
    TypedDict,
    _address,
    _annotation_text,
    _current_graph,
    _default_output,
    _feeding,
    _focused,
    _function_definitions,
    _FunctionDefinition,
    _graph_name,
    _is_named,
    _links_text,
    _more,
    _new_instance,
    _new_node,
    _node_head,
    _nodes,
    _output_note,
    _shared_by_instances,
    _shown_as,
    _texture,
    _type,
    _type_ids,
    _ui,
    _usage_names,
    _xy,
    cast,
    find_graph,
    fmt,
    html,
    node_kind,
    os,
    re,
)
from .describe_functions import _function_graphs_line
from .edits import _VALUE_TYPES, _atomic_id, _node, atomic_definition_ids
from .functions import _counted
from .graph_inputs import _driver_text, _driving_graph, _fx_map_functions, _has_output, _print_own_parameters
from .layout import _frame_area, _inside, graph_objects_summary, object_lines


def _output_tags_text(node: SDNode) -> str:
    """What names an output node and what it is for, as the add and set ops set them."""
    try:
        identifier = _annotation_text(node, 'identifier')
        label = _annotation_text(node, 'label')
        # a usage that reads as None fails into the except below
        names = _usage_names(node.getAnnotationPropertyValueFromId('usages'))
        text = ' identifier=%r' % (identifier or '')
        if label:
            text += ' label=%r' % label
        return text + ' usage=%s' % (','.join(names) or 'none')
    except (Exception, APIException):  # one node's annotations mustn't cost the whole description
        return ''


KEYS_SHOWN = 16  # the most keys a whole graph's listing shows of a parameter; node_ids, set's result and fmt give all


def _print_size(g: SDSBSCompGraph) -> None:
    """The line of describe_graph and its summary giving the graph's $outputsize, unless it can't be read, with what
    _print_own_parameters says of the functions on the graph's own parameters."""
    from sd.api.sdvalueint2 import SDValueInt2

    try:
        # a None fails into the except below
        size = cast(SDValueInt2 | None, g.getInputPropertyValueFromId('$outputsize')).get()  # type: ignore[union-attr]
    except (Exception, APIException):
        return
    _print_own_parameters(g, '$outputsize (log2): %d x %d' % (size.x, size.y))


def describe_graph(
    identifier: str | SDSBSCompGraph | None = None,
    node_ids: list[str] | None = None,
    include_params: bool = False,
    limit: int = 400,
    hint: str = _MORE_HINT,
    part: tuple[str, list[SDNode]] | None = None,
) -> None:
    """Lists a graph's nodes, and its frames, comments and package's function graphs (a function: describe_function).
    `hint` is what the line past `limit` says to do. `part`, what describe_frame and describe_upstream chose, lists those
    nodes instead, in its order, its text closing the first line ("frame 'Arches': 40 nodes"). With `node_ids` or
    `part`, the frames, comments and function graphs aren't listed."""
    g = find_graph(identifier)
    nodes = _nodes(g)
    print('graph %s: %d nodes' % (_graph_name(g), len(nodes)) + ('; ' + part[0] if part else ''))
    _print_size(g)
    try:
        frames, comments = graph_objects_summary(g)
        if frames or comments:
            print('frames: %s | comments: %d' % (', '.join(repr(f) for f in frames) or '-', comments))
    except (Exception, APIException):
        pass
    if not (node_ids or part):  # focused on some nodes, a description leaves them out (REVIEW.md HLP-242)
        try:
            lines = object_lines(list(g.getGraphObjects()))
        except (Exception, APIException) as e:  # said, as a graph with none says nothing
            lines = ['frames and comments: not read (%s)' % e]
        for line in lines:
            print(line)
        try:
            listed = _function_graphs_line(g.getPackage())
        except (Exception, APIException) as e:  # said, as a package with none says nothing
            listed = 'function graphs of the package: not read (%s)' % e
        if listed:
            print(listed)
    shared = _shared_by_instances(nodes)
    nodes = part[1] if part else _focused(nodes, node_ids)
    for n in nodes[:limit]:
        line = _node_head(n, shared)
        if node_kind(n, shared) == 'output':
            line += _output_tags_text(n)
        print(line + _links_text(n))
        if include_params:
            for inner, prop, fg in _fx_map_functions(n):
                if _has_output(fg):
                    print('    FX-Map %s %s <- %s' % (inner.getIdentifier(), prop.getId(), _driver_text(g, fg)))
                else:
                    print(
                        '    FX-Map %s %s: a function with no output node, which drives nothing'
                        % (inner.getIdentifier(), prop.getId())
                    )
            for prop in n.getProperties(SDPropertyCategory.Input):
                if prop.isConnectable():
                    continue
                driven = _driving_graph(n, prop)
                if driven is not None and not _has_output(driven):
                    print(
                        '    %s = %r (its function has no output node and drives nothing)'
                        % (prop.getId(), fmt(n.getPropertyValue(prop)))
                    )
                    continue
                if driven is not None:
                    # the stored constant is hidden and unused while a function drives the value
                    print('    %s <- %s' % (prop.getId(), _driver_text(g, driven)))
                    continue
                value = n.getPropertyValue(prop)
                default: Shown
                if isinstance(value, SDValueArray):
                    # keys have no default (None, measured): a new node has none. A long list shows as its count in a
                    # listing of the graph, a frame or a walk; focused on its node by node_ids, every key
                    count = value.getSize()
                    cur, default = fmt(value) if count <= KEYS_SHOWN or node_ids else '<%d keys>' % count, ()
                else:
                    cur, default = fmt(value), fmt(prop.getDefaultValue())
                if cur != default and not (
                    prop.getId() in ('$outputsize', '$pixelsize') and cur in ((0, 0), (1.0, 1.0))
                ):
                    print('    %s = %r' % (prop.getId(), cur))
    _more(nodes, limit, hint)


def describe_selected(identifier: str | None = None, include_params: bool = False, limit: int = 400) -> None:
    """describe_graph(selected=True): the graph in the editor, only its nodes selected there (describe_graph's
    node_ids), then a line counting the frames, comments and pins selected too, then each frame and comment on
    describe_graph's line (object_lines). A graph given must be the one in the editor. The getters read the graph in the
    editor, and raise once no graph view is left there, so the graph is checked first. The objects they give read as
    getGraphObjects()'s do (GUIDE.md, Designer UI)."""
    from sd.api.sdgraphobjectcomment import SDGraphObjectComment
    from sd.api.sdgraphobjectframe import SDGraphObjectFrame
    from sd.api.sdgraphobjectpin import SDGraphObjectPin

    g = _current_graph()
    if g is None:
        raise RuntimeError("No graph is open in Designer's editor, so nothing is selected there.")
    if not isinstance(g, SDSBSCompGraph):
        raise RuntimeError(
            "The graph open in Designer's editor (%s) is not a compositing graph: selected reads a compositing graph's "
            'selection only.' % _shown_as(g)
        )
    if identifier and not _is_named(g, identifier):
        raise RuntimeError(
            "selected reads the selection of the graph in Designer's editor, which is %r, not %r. To read one in %r, "
            'open it there with open_graph and have the user select in it.'
            % (_address(g) if '/' in identifier else g.getIdentifier(), identifier, identifier)
        )
    ui = _ui()
    node_ids = [n.getIdentifier() for n in ui.getCurrentGraphSelectedNodes() or []]
    objects = list(ui.getCurrentGraphSelectedObjects() or [])
    counts = []
    for label, kind in (('frame', SDGraphObjectFrame), ('comment', SDGraphObjectComment), ('pin', SDGraphObjectPin)):
        count = sum(isinstance(o, kind) for o in objects)
        if count:
            counts.append(_counted(count, label))
    if not node_ids:  # describe_graph lists every node for no node_ids
        if not counts:
            print('graph %s: nothing selected in the editor' % _graph_name(g))
            return
        print('graph %s: no node selected in the editor, only %s' % (_graph_name(g), ', '.join(counts)))
    else:
        describe_graph(g, node_ids, include_params, limit, hint=_RAISE_LIMIT)
        if counts:
            print('also selected: ' + ', '.join(counts))
    for line in object_lines(objects):
        print(line)


def describe_frame(identifier: str | None, title: str, include_params: bool = False, limit: int = 400) -> None:
    """describe_graph(frame=...): the nodes whose centre lies in the frame titled `title`, edges included, in the
    graph's order. The frame is found as _frame_area finds it. Why the centre: the module's docstring."""
    g = find_graph(identifier)
    x, y, w, h, found = _frame_area(g, title)
    inside = [n for n in _nodes(g) if _inside(_xy(n.getPosition()), (x, y, w, h))]
    part = 'frame %r: %s' % (found, _counted(len(inside), 'node'))
    describe_graph(g, None, include_params, limit, hint=_RAISE_LIMIT, part=(part, inside))


def _upstream(start: SDNode, depth: int | None) -> tuple[list[SDNode], int]:
    """`start`, then the nodes feeding it, directly or through others, nearest first: a breadth-first walk of the input
    connections, `depth` steps back at most (None: every step). A node reached by several paths comes once, at its
    nearest step. Also gives how many steps back the walk went."""
    steps = {start.getIdentifier(): 0}
    walked = [start]
    for n in walked:  # walked grows as the walk finds nodes: it is the walk's queue
        back = steps[n.getIdentifier()]
        if depth is not None and back >= depth:
            break  # nearest first: every node left is at least as far back
        for other in _feeding(n):
            other_id = other.getIdentifier()
            if other_id not in steps:
                steps[other_id] = back + 1
                walked.append(other)
    return walked, steps[walked[-1].getIdentifier()]


def describe_upstream(
    identifier: str | None, node_id: str, depth: int | None = None, include_params: bool = False, limit: int = 400
) -> None:
    """describe_graph(upstream_of=...): the node `node_id`, then the nodes feeding it (_upstream), so that `limit`
    keeps the nearest. A node the graph lacks is refused."""
    g = find_graph(identifier)
    nodes, steps = _upstream(_node(g, node_id), depth)
    part = 'upstream of %s: %s, %s back' % (
        nodes[0].getIdentifier(),
        _counted(len(nodes), 'node'),
        _counted(steps, 'step'),
    )
    describe_graph(g, None, include_params, limit, hint=_RAISE_LIMIT, part=(part, nodes))


def _library_path(name: str) -> tuple[str, str]:
    """(package file, graph) of a library definition: '<file>[/<graph>]', in Designer's packages folder or a
    subfolder, the file with or without its .sbs, the graph with its groups ('hbao', 'hbao.sbs/hbao',
    'materials/pbr/bricks_001', 'constant_values/float/constant_float'). A definition comes from an agent, so
    a file outside that folder is refused; the graph is looked up inside the package, which can't leave it
    (measured: '../bevel', 'sbs://bevel.sbs', an absolute path all find nothing; REVIEW.md HLP-61)."""
    pkg_dir = os.path.join(_APP.getPath(SDApplicationPath.DefaultResourcesDir), 'packages')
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


def _slider_range(node: SDNode, prop_id: str) -> str:
    """'range a..b step c' from a library graph's input annotations ('' for atomic nodes,
    whose ranges the API doesn't expose)."""
    ref = node.getReferencedResource()
    if ref is None or prop_id.startswith('$'):
        return ''
    try:
        rprop = ref.getPropertyFromId(prop_id, SDPropertyCategory.Input)
        if rprop is None:
            return ''
        values: dict[str, Shown] = {}
        for key in ('min', 'max', 'step', 'clamp'):
            v = ref.getPropertyAnnotationValueFromId(rprop, key)
            values[key] = fmt(v) if v is not None else None
    except (Exception, APIException):
        return ''
    if values['min'] is None and values['max'] is None:
        return ''
    text = 'range %s..%s' % (values['min'], values['max'])
    if values['step'] not in (None, 0):
        text += ' step %s' % (round(values['step'], 4) if isinstance(values['step'], float) else values['step'])
    if values['clamp']:
        text += ' (clamped)'
    return text


def _short_description(prop: SDProperty) -> str:
    try:
        desc = prop.getDescription() or ''
    except (Exception, APIException):
        return ''
    desc = html.unescape(re.sub(r'<[^>]+>', '', desc)).strip()  # its entities after its tags (REVIEW.md HLP-246)
    return (desc[:157] + '...') if len(desc) > 160 else desc


def describe_node(definition: str) -> None:
    """definition: atomic name ('levels' or 'sbs::compositing::levels'), library
    '<package file>[/<graph id>]' (e.g. 'tile_generator', 'hbao.sbs/hbao', 'materials/pbr/bricks_001') or a function
    node's definition ('sbs::function::add': _describe_function_node). A name that is neither an atomic node nor a
    library package, but a function node's kind as a function's listing gives it ('add'), is that function node. One
    that is both ('pow', 'passthrough') is the other node, and a last line names the function node."""
    if definition.startswith('sbs::function::'):
        found = _function_definitions().get(definition)
        if found is None:
            raise RuntimeError('%r is no function node; search_nodes lists them' % definition)
        _describe_function_node(found)
        return
    before = _package_uids()
    try:
        try:
            tmp = _PM.newUserPackage()
            g = SDSBSCompGraph.sNew(tmp)
            atomic_id = _atomic_id(definition)
            node = _new_node(g, atomic_id) if atomic_id in atomic_definition_ids(g) else None
            # a kind as a function's listing gives it (REVIEW.md SRV-204); an id of another module is no key
            function = 'sbs::function::' + definition
            twin = _function_definitions().get(function)
            if node is None:
                path, graph_id = _library_path(definition)
                if twin is not None and not os.path.exists(path):
                    _describe_function_node(twin)
                    return
                node = _new_instance(g, _library_graph(definition))  # _library_graph raises if it finds none
                print('library node %s (%s)' % (graph_id, os.path.basename(path)))
            else:
                print('atomic node %s' % atomic_id)
            print('output connector ids:', [p.getId() for p in node.getProperties(SDPropertyCategory.Output)])
            print('inputs:')
            for prop in node.getProperties(SDPropertyCategory.Input):
                ptype = _type(prop)
                kind = 'CONNECTOR' if prop.isConnectable() else ptype.getId()
                line = '  %-28s %-26s' % (prop.getId(), kind)
                label = prop.getLabel()
                if label and label != prop.getId():
                    line += ' "%s"' % label
                if not prop.isConnectable():
                    line += ' default=%r' % (fmt(node.getPropertyValue(prop)),)
                    slider = _slider_range(node, prop.getId())
                    if slider:
                        line += ' ' + slider
                print(line)
                desc = _short_description(prop)
                if desc:
                    print('      ' + desc)
                if isinstance(ptype, SDTypeEnum):
                    print(
                        '      enum: '
                        + ', '.join('%s=%s' % (e.getId(), fmt(e.getDefaultValue())) for e in ptype.getEnumerators())
                    )
            if twin is not None:  # pow, a library graph, passthrough, an atomic node (REVIEW.md SRV-205)
                print("%s is a function node's kind too: describe_node(%r) describes that one" % (definition, function))
        finally:
            _unload_new_packages(before)
    except BaseException:
        # the plugin raises an abort at a traced line, then stops tracing: landed on the unload, it skipped it, and one
        # landing as the package was made left no name for it. Here, untraced, they are unloaded unless they were
        # (REVIEW.md HLP-177)
        _unload_new_packages(before)
        raise


def _describe_function_node(found: _FunctionDefinition) -> None:
    """describe_node of a function node, read from its definition in Designer's sbs::function module: its label and
    description, then its output and its inputs, each with every type it takes (getTypes(): getType() gives only the
    first; GUIDE.md, Functions: The definitions), an input's label, and a constant's default."""
    description = ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', found.description)).split())  # REVIEW.md HLP-246
    shown = ': ' + description if description else ''
    print('function node %s "%s"%s' % (found.sd_definition.getId(), found.label, shown))
    print('outputs:')  # an output's label is the node's
    for prop in found.sd_definition.getProperties(SDPropertyCategory.Output) or []:
        print('  %-28s %s' % (prop.getId(), ','.join(_type_ids(prop)) or 'none'))
    print('inputs:')
    for prop in found.sd_definition.getProperties(SDPropertyCategory.Input) or []:
        types = ','.join(_type_ids(prop)) or 'none'
        line = '  %-28s %s' % (prop.getId(), ('CONNECTOR ' if prop.isConnectable() else '') + types)
        if prop.getLabel():
            line += ' "%s"' % prop.getLabel()
        if not prop.isConnectable():
            line += ' default=%r' % (fmt(prop.getDefaultValue()),)
        print(line)


def _gives_a_value(prop: SDProperty) -> bool:
    """Whether an output gives one value instead of an image: a Value Processor's, a library graph's such as
    constant_float's, or an output node's that a value feeds."""
    return _type(prop).getId() in _VALUE_TYPES


def _output_shown(node: SDNode, prop: SDProperty) -> str:
    """How the tools name the output they read: '<id> <kind>.<output>'."""
    return '%s %s.%s' % (node.getIdentifier(), node_kind(node), prop.getId())


def _output_to_read(node: SDNode, output: str | None, values: bool = False) -> SDProperty:
    """A node's output named `output`, or without a name the one taken by default, said when the node has others. A name
    the node lacks is refused, and so is an output giving a value instead of an image, unless `values`."""
    outs = {p.getId(): p for p in node.getProperties(SDPropertyCategory.Output)}
    if (output and output not in outs) or not outs:
        raise RuntimeError(  # its node named, as node_stats(against=...) reads two (REVIEW.md HLP-255)
            'output %r not on node %s; outputs: %s' % (output, node.getIdentifier(), list(outs))
        )
    if not output and len(outs) > 1:
        output, how = _default_output(node, list(outs))
        print(_output_note(how))
    read = outs[output or next(iter(outs))]
    if _gives_a_value(read) and not values:
        raise RuntimeError(
            '%s gives one value (%s), not an image, so it has no pixels. node_stats gives the value, without region, '
            'points and against' % (_output_shown(node, read), _type(read).getId())
        )
    return read


def _with_computed_output[T](
    g: SDSBSCompGraph,
    node: SDNode,
    read: SDProperty,
    held: Callable[[], T | None],
    use: Callable[[T], None],
    named: str | None = None,
    feeds_nothing: bool = False,
) -> None:
    """Compute the graph and call use() with what the node's output `read` holds, as held() gives it: None while it
    holds nothing. Designer computes the nodes that feed an output node and may skip others (GUIDE.md), so a temporary
    output node is attached when needed and removed afterwards. With the graph open in the editor and an output node
    in it, the first compute after attaching sometimes gave no texture right after another node was measured this way,
    and the next compute gave it (9 times in 9): so a second compute, only then (REVIEW.md HLP-100). That came from the
    plugin starting the job at once after the one before; it now waits first (REVIEW.md PLG-38), and the second compute
    stays as a defence. With `feeds_nothing`, for a node the caller made, the output node is attached at once: a compute
    without it may not give the node's image, and took about 1.1 s in a graph with an output node (REVIEW.md HLP-463).
    An error calls the node `named`, or `node <id>`."""
    if not feeds_nothing:
        g.compute()
        found = held()
        if found is not None:
            use(found)
            return

    def attached() -> None:
        temp_output = _new_node(g, 'sbs::compositing::output')
        node.newPropertyConnectionFromId(read.getId(), temp_output, 'inputNodeOutput')
        for _ in range(2):  # the second only when the first gave none (the docstring)
            g.compute()
            found = held()
            if found is not None:
                break
        if found is None:
            raise RuntimeError(
                '%s produced no %s (are its inputs connected?)'
                % (named or 'node %s' % node.getIdentifier(), 'value' if _gives_a_value(read) else 'texture')
            )
        use(found)

    _leaving_no_node(g, attached)


def _leaving_no_node(g: SDSBSCompGraph, work: Callable[[], None]) -> None:
    """Runs `work`, then deletes the nodes it added to `g`, also after an error or an abort."""
    before = {n.getIdentifier() for n in _nodes(g)}
    try:
        try:
            work()
        finally:
            _delete_new_nodes(g, before)
    except BaseException:
        # the plugin raises an abort at a traced line, then stops tracing: landed on the deletion, it skipped it, and
        # one landing as the node was added left no name for it. Here, untraced, it is deleted unless it was (REVIEW.md
        # HLP-177)
        _delete_new_nodes(g, before)
        raise


def _with_node_texture(
    g: SDSBSCompGraph,
    node: SDNode,
    output: str | None,
    use: Callable[[SDTexture, SDProperty], None],
    named: str | None = None,
    feeds_nothing: bool = False,
) -> None:
    """Call use(texture, output_property) for one node output, computed (_with_computed_output, `named` and
    `feeds_nothing` too). An output giving a value is refused (_output_to_read)."""
    read = _output_to_read(node, output)
    _with_computed_output(
        g, node, read, lambda: _texture(node, read), lambda texture: use(texture, read), named, feeds_nothing
    )


def _delete_new_nodes(g: SDSBSCompGraph, before: set[str]) -> None:
    """Deletes the nodes of `g` whose identifier isn't in `before`: the ones a call added. Listed again each time, so a
    second run deletes none twice."""
    for n in _nodes(g):
        if n.getIdentifier() not in before:
            g.deleteNode(n)


def _package_uids() -> set[str]:
    """The UIDs of the user packages loaded now, for _unload_new_packages."""
    return {p.getUID() for p in _PM.getUserPackages()}


def _unload_new_packages(before: set[str]) -> None:
    """Unloads the user packages with no file whose UID isn't in `before` (_package_uids): the ones a call made. A
    package made through the API has a UID of its own and no file, and a library package loaded meanwhile has its file
    (designer facts: discovery's checks). Listed again each time, so a second run unloads none twice: unloading a
    package twice crashed Designer (measured 2026-11-16, SIGSEGV in its UnreferencePackageCommand; not checked again,
    as the check would crash its Designer)."""
    for package in list(_PM.getUserPackages()):
        if package.getUID() not in before and not package.getFilePath():
            _PM.unloadUserPackage(package)


def save_node_output(
    node_id: str, out_path: str, identifier: str | SDSBSCompGraph | None = None, output: str | None = None
) -> None:
    g = find_graph(identifier)
    node = _node(g, node_id)

    def use(texture: SDTexture, prop: SDProperty) -> None:
        texture.save(out_path)
        size = texture.getSize()
        print('%s %dx%d %s' % (_output_shown(node, prop), size.x, size.y, texture.getPixelFormat()))

    _with_node_texture(g, node, output, use)


class _Layout(TypedDict):
    """A raw pixel buffer's layout, as the server decodes it (server_tools/measure.py, _Layout)."""

    width: int
    height: int
    pitch: int
    bpp: int
    format: str


def _write_pixels(texture: SDTexture, path: str) -> _Layout:
    """Writes the texture's raw pixel buffer to `path`, and returns its layout."""
    import ctypes

    size = texture.getSize()
    pitch = texture.getRowPitch()
    with open(path, 'wb') as f:
        f.write(ctypes.string_at(texture.getPixelBufferAddress(), pitch * size.y))
    return {
        'width': size.x,
        'height': size.y,
        'pitch': pitch,
        'bpp': texture.getBytesPerPixel(),
        'format': str(texture.getPixelFormat()).split('.')[-1],
    }


def dump_node_pixels(
    node_id: str,
    out_path: str,
    identifier: str | SDSBSCompGraph | None = None,
    output: str | None = None,
    values: bool = False,
) -> None:
    """Write the node's raw pixel buffer to out_path and print its layout as JSON (for node_stats). For an output giving
    a value, print its type and the value, unrounded, as JSON when `values` is given. Without `values` it is refused."""
    import json

    g = find_graph(identifier)
    node = _node(g, node_id)
    read = _output_to_read(node, output, values)
    shown = _output_shown(node, read)

    def print_value(value: SDValue) -> None:
        print('VALUE=' + json.dumps({'node': shown, 'type': _type(read).getId(), 'value': fmt(value, raw=True)}))

    if _gives_a_value(read):
        _with_computed_output(g, node, read, lambda: node.getPropertyValue(read), print_value)
        return

    def write_pixels(texture: SDTexture) -> None:
        print('PIXELS=' + json.dumps({**_write_pixels(texture, out_path), 'node': shown}))

    _with_computed_output(g, node, read, lambda: _texture(node, read), write_pixels)
