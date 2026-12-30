"""describe_graph(summary=True): a graph's overview instead of its nodes, a line each (describe_summary). One pass over
the graph's nodes (_summary_reads) reads each node's inputs once, the pass's costliest read. On a graph of 400 nodes,
one getProperties(Input) of every node took 0.55 to 0.73 s, and one getPropertyGraph of each of its 4,585
non-connectable inputs 0.17 to 0.19 s in all (measured by probes, not checked; macOS, Designer 16.0.7, 2026-11-30).

- **Graph inputs:** by group, each with its label, as the user sees them in Designer (labels.py's docstring).
- **Frames:** a frame holds the nodes whose centre lies in its rectangle, as describe_graph(frame=) lists them
  (describe.py's docstring). Two frames of one title are each counted, where frame= refuses the title.
- **Dependency graphs:** the compositing graphs the nodes instance, with their package. A bitmap's or an SVG's image
  is no graph, nor is an FX-Map's or a processor's own graph.
- **Library functions:** the function graphs of Designer's library that the functions of the graph's nodes call,
  directly or through the package's function graphs, by definition. Those that a library function calls itself aren't
  named, nor are those that a function of the graph's own parameter calls (below).
- **Function graphs:** the package's, then those no node's function calls, directly or through other function graphs.
  A node's function is a parameter's, a Pixel or Value Processor's own, or an FX-Map inner node's, on any compositing
  graph of the package. A function graph that only uncalled ones call is uncalled too (the functions check of
  describe_graph's summary). The line says "called by no node's function", not "unused", as the calls of two callers
  aren't looked at:
  - a function on the graph's own parameter. The summary says when there is one (_print_own_parameters), not what it
    calls: SDGraph has no getPropertyGraph, and the package's file, which graph_inputs.py reads for them, is as last
    saved, or missing for a package never saved;
  - a function of another package, which may call a function graph of this one.
- **Nodes feeding nothing:** no input of another node reads them, output nodes left out. A node feeding only a Dot
  that feeds nothing isn't listed, as the Dot's input reads it: the Dot is listed ("designer facts", the facts check of
  what a pass over a graph's nodes reads)."""

from .core import (
    _RAISE_LIMIT,
    Collection,
    SDNode,
    SDPackage,
    SDProperty,
    SDPropertyCategory,
    SDSBSCompGraph,
    SDSBSFunctionGraph,
    _annotation_text,
    _feeding,
    _instanced_name,
    _is_library_package,
    _nodes,
    _output_nodes,
    _package_name,
    _read_name,
    _same_graph,
    _shared_by_instances,
    _usage_names,
    _xy,
    find_graph,
    node_kind,
)
from .describe import _print_size
from .function_nodes import _package_functions
from .functions import _calls, _counted
from .graph_inputs import _functions_of, _fx_map_functions, _graph_inputs
from .labels import _label_and_group, _quoted
from .layout import _frame_rects, _inside

INPUTS_SHOWN = 50  # the most graph inputs the summary names; list_graph_inputs lists every one, with its value


def describe_summary(identifier: str | None, limit: int = 400) -> None:
    """describe_graph(summary=True): the graph's overview, a line each (the module's docstring). `limit` caps the nodes
    feeding nothing that are listed."""
    g = find_graph(identifier, library=True)
    nodes = _nodes(g)
    pkg = g.getPackage()
    read, called, elsewhere = _summary_reads(g, nodes)
    print('graph %s: %d nodes' % (_read_name(g), len(nodes)))
    _print_size(g)
    shared = _shared_by_instances(nodes)
    for line in (
        _graph_inputs_line(g),
        _outputs_line(_output_nodes(g)),
        _kinds_line(nodes, shared),
        _frames_line(g, nodes),
        _dependencies_line(nodes, shared),
        _library_functions_line(pkg, called),
        _uncalled_line(pkg, called | elsewhere),
        _feeding_nothing_line(nodes, shared, read, limit),
    ):
        print(line)


def _summary_reads(g: SDSBSCompGraph, nodes: list[SDNode]) -> tuple[set[str], set[str], set[str]]:
    """One pass over `nodes`, those of `g`, each node's inputs read once: the ids of the nodes another node's input
    reads, and the function graphs that a node's function calls directly (_called_by); then those called so on the other
    compositing graphs of g's package. A package with no function graph has none of these others read."""
    pkg = g.getPackage()
    functions = _package_functions(pkg)
    read: set[str] = set()
    called: set[str] = set()
    elsewhere: set[str] = set()
    for n in nodes:
        inputs = list(n.getProperties(SDPropertyCategory.Input))
        read.update(other.getIdentifier() for other in _feeding(n, inputs))
        called |= _called_by(n, pkg, functions, inputs)
    for other in pkg.getChildrenResources(True) if functions else []:
        if isinstance(other, SDSBSCompGraph) and not _same_graph(other, g):
            for n in _nodes(other):
                elsewhere |= _called_by(n, pkg, functions)
    return read, called, elsewhere


def _called_by(
    node: SDNode, pkg: SDPackage, functions: Collection[str], inputs: list[SDProperty] | None = None
) -> set[str]:
    """The function graphs that `node`'s functions call directly, of `pkg` and of Designer's library (_calls): its
    parameters', a processor's own, and an FX-Map's inner nodes'. `functions`: the names of the package's
    (_package_functions). `inputs`: the node's input properties, when the caller has read them already."""
    own = [fg for _, fg in _functions_of(node, inputs)] + [fg for _, _, fg in _fx_map_functions(node)]
    return {name for fg in own for name in _calls(fg, pkg, functions)}


def _listed(name: str, items: list[str], separator: str = ', ', limit: int | None = None) -> str:
    """A line of the summary: '<name> (<count>): <items>', those past `limit` counted, or '<name>: none'."""
    count = len(items)
    if limit is not None and count > limit:
        items = [*items[:limit], '... %d more (%s)' % (count - limit, _RAISE_LIMIT)]
    return '%s (%d): %s' % (name, count, separator.join(items)) if items else '%s: none' % name


def _graph_inputs_line(g: SDSBSCompGraph) -> str:
    """The first INPUTS_SHOWN inputs of `g`, the others counted, by group, in the order each group first comes: each
    one's identifier, then its label unless it is the same."""
    inputs = _graph_inputs(g)
    if not inputs:
        return 'graph inputs: none'
    groups: dict[str, list[str]] = {}
    for inp in inputs[:INPUTS_SHOWN]:
        label, group = _label_and_group(g, inp)
        groups.setdefault(group, []).append(repr(inp.getId()) + (' ' + _quoted(label) if label else ''))
    shown = ['in %s: %s' % ('group ' + _quoted(k) if k else 'no group', ', '.join(v)) for k, v in groups.items()]
    if len(inputs) > INPUTS_SHOWN:
        shown.append('... %d more (list_graph_inputs)' % (len(inputs) - INPUTS_SHOWN))
    return 'graph inputs (%d), each as \'identifier\' "label": %s' % (len(inputs), '; '.join(shown))


def _outputs_line(outputs: list[SDNode]) -> str:
    """Each output node's identifier, its own id, its usages, and the node feeding it."""
    shown = []
    for n in outputs:
        name = _annotation_text(n, 'identifier') or ''
        usages = ','.join(_usage_names(n.getAnnotationPropertyValueFromId('usages'))) or 'none'
        feeding = _feeding(n)
        fed = feeding[0].getIdentifier() if feeding else 'nothing'
        shown.append('%s (node %s, usage %s) <- %s' % (name, n.getIdentifier(), usages, fed))
    return _listed('outputs', shown, '; ')


def _kinds_line(nodes: list[SDNode], shared: Collection[str]) -> str:
    """How many nodes of each kind (node_kind, given `shared`), the most first, a tie by name."""
    counts: dict[str, int] = {}
    for n in nodes:
        kind = node_kind(n, shared)
        counts[kind] = counts.get(kind, 0) + 1
    return _listed('node types', ['%d %s' % (c, k) for k, c in sorted(counts.items(), key=lambda kc: (-kc[1], kc[0]))])


def _frames_line(g: SDSBSCompGraph, nodes: list[SDNode]) -> str:
    """How many nodes each frame of `g` holds, in the graph's order, then how many no frame holds."""
    frames = _frame_rects(g)
    if not frames:
        return 'frames: none'
    centres = [_xy(n.getPosition()) for n in nodes]
    held = ['%r %s' % (title, _counted(sum(_inside(c, rect) for c in centres), 'node')) for title, rect in frames]
    in_none = sum(not any(_inside(c, rect) for _, rect in frames) for c in centres)
    return '%s; in no frame: %s' % (_listed('frames', held), _counted(in_none, 'node'))


def _dependencies_line(nodes: list[SDNode], shared: Collection[str]) -> str:
    """Each compositing graph the nodes instance (_instanced_name, given `shared`), how many times, and its package:
    Designer's library or its file. The most instanced first, a tie by name."""
    counts: dict[tuple[str, str], int] = {}
    for n in nodes:
        graph = n.getReferencedResource()
        if isinstance(graph, SDSBSCompGraph):
            pkg = graph.getPackage()
            where = "Designer's library" if _is_library_package(pkg) else _package_name(pkg)
            key = (_instanced_name(graph, shared), where)
            counts[key] = counts.get(key, 0) + 1
    return _listed(
        'dependency graphs',
        [
            # _package_name puts an unsaved package in parentheses already
            '%s x%d %s' % (name, c, where if where.startswith('(') else '(%s)' % where)
            for (name, where), c in sorted(counts.items(), key=lambda kc: (-kc[1], kc[0]))
        ],
    )


def _reached(called: set[str], pkg: SDPackage, functions: dict[str, SDSBSFunctionGraph]) -> set[str]:
    """`called`, with what those of `pkg`'s function graphs among them, `functions` (_package_functions), call, directly
    or through others: other function graphs of the package, and library functions, by definition."""
    reached: set[str] = set()
    waiting = list(called)
    while waiting:
        name = waiting.pop()
        if name not in reached:
            reached.add(name)
            waiting += _calls(functions[name], pkg, functions) if name in functions else []
    return reached


def _library_functions_line(pkg: SDPackage, called: set[str]) -> str:
    """The functions of Designer's library among `called` and what the function graphs of `pkg` there call (_reached)."""
    functions = _package_functions(pkg)
    return _listed(
        "library functions called by its nodes' functions", sorted(_reached(called, pkg, functions) - set(functions))
    )


def _uncalled_line(pkg: SDPackage, called: set[str]) -> str:
    """How many function graphs `pkg` has, and those that neither `called` nor the function graphs they call, directly
    or through others, include."""
    functions = _package_functions(pkg)
    if not functions:
        return 'function graphs: none'
    uncalled = ', '.join(sorted(set(functions) - _reached(called, pkg, functions))) or 'none'
    return "function graphs (%d), called by no node's function: %s" % (len(functions), uncalled)


def _feeding_nothing_line(nodes: list[SDNode], shared: Collection[str], read: set[str], limit: int) -> str:
    """The nodes no input of another reads, output nodes left out, as '<id> <kind>' (node_kind, given `shared`), `limit` of
    them at most."""
    idle = []
    for n in nodes:
        if n.getIdentifier() not in read:
            kind = node_kind(n, shared)
            if kind != 'output':
                idle.append('%s %s' % (n.getIdentifier(), kind))
    return _listed('nodes feeding nothing', idle, limit=limit)
