"""Finding and understanding nodes and graphs: describe_graph, describe_node, search_nodes."""

import json
import os
import re
import xml.etree.ElementTree as ET
from typing import Annotated, TypedDict

from fx_map_list import Read, listed, written
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from function_compiler import Kind, unread_files
from function_shown import Held, outdated_clause, shown
from library_functions import library_functions, library_texts
from library_listing import HIDDEN, FunctionNamed, described, signature
from sbs_xml import flat, graphs_in, text_at

from .core import Graph, _bridge, _checked, _helpers_call, _tool, _with_undo
from .functions import NO_PARAMETER, NODE_OR_FUNCTION, _Callable, _callable, _Typed, _types

NAMED_NODES = ('node_ids', 'node_id', 'parameter', 'function')  # describe_graph's ways of naming the nodes to list
# its ways of choosing what to list that each refuse those and the others, checked in this order, and what each does
WAYS_ALONE = {
    'frame': 'lists the nodes in one frame',
    'upstream_of': 'lists one node and the nodes feeding it',
    'selected': "lists the nodes selected in Designer's editor",
    'summary': 'gives an overview of the graph instead of its nodes',
}


@_tool(read_only=True, destructive=False, idempotent=True, open_world=False)
def describe_graph(
    graph: Graph = None,
    node_ids: Annotated[
        list[str] | None,
        Field(
            description="A few nodes to focus on, the graph's, or with node_id or function the function's or the "
            "FX-Map's, listed as nodes instead of its expression or node list (ids that name no node are listed as not "
            'found).'
        ),
    ] = None,
    include_params: Annotated[
        bool,
        Field(
            description="Adds, for a graph's nodes, every parameter that differs from its default, and each one driven "
            "by a graph input or a function (`param <- graph input 'x'`, `param <- a function`); a function with no "
            "output node drives nothing and is noted beside the parameter's value; an FX-Map's inner functions are "
            "listed too. In parentheses after an identifier come the label, and an input's group, that the user sees "
            "in Designer: tell the user those. A parameter whose identifier reads as its label has none. A function's "
            "nodes always show their constant. A Gradient Map's keys or a Curve's points "
            'past 16 show as their count, unless node_ids focuses on the node.'
        ),
    ] = False,
    limit: Annotated[
        int,
        Field(
            description="Caps how many nodes are listed (the rest are counted). An FX-Map's node list holds every "
            "node: limit cuts only the graph's nodes that list_nodes adds after it."
        ),
    ] = 400,
    node_id: Annotated[
        str | None,
        Field(
            description="Shows this node's function instead of the graph: a Pixel or Value Processor's own, or with "
            "parameter any parameter's. An FX-Map node with no parameter shows its graph as set_fx_map's node list."
        ),
    ] = None,
    parameter: Annotated[
        str | None,
        Field(
            description="With node_id, the parameter whose function is shown (default: a Pixel Processor's "
            "perpixel, a Value Processor's function)."
        ),
    ] = None,
    function: Annotated[
        str | None,
        Field(
            description="Shows a function graph of the graph's package instead, by identifier or address, after its "
            'inputs. Not with node_id.'
        ),
    ] = None,
    list_nodes: Annotated[
        bool,
        Field(
            description="With node_id or function: after the function's text, or an FX-Map's node list, lists its "
            "nodes as Designer holds them, each with its id, position and links, and after an FX-Map's, the nodes of "
            "each function its list keeps, or gives as a text to be corrected. A node's function or a function graph shown with no text lists them "
            'anyway. Not with node_ids, which lists only the nodes asked for.'
        ),
    ] = False,
    selected: Annotated[
        bool,
        Field(
            description="Lists only the nodes selected in Designer's editor, as node_ids lists them. Then it counts the "
            "frames, comments and pins selected too, and gives each frame and comment the line a whole graph's listing "
            "gives it; a selected link isn't read. A graph given must be the one in the editor. Not with node_ids, "
            'node_id, parameter, function, frame, upstream_of or summary. Opening another graph in the editor drops the '
            'selection.'
        ),
    ] = False,
    frame: Annotated[
        str | None,
        Field(
            description='Lists only the nodes whose centre lies in the frame with this title (exactly, else in any '
            'case), as Designer moves them with the frame. A node in two overlapping frames is in each. A docked node '
            "counts by its own centre: the API doesn't say which nodes are docked. Not with node_ids, node_id, "
            'parameter, function, upstream_of, selected or summary.'
        ),
    ] = None,
    upstream_of: Annotated[
        str | None,
        Field(
            description='Lists only this node, then the nodes feeding it, directly or through others, nearest first, '
            'so that limit keeps the nearest. Not with node_ids, node_id, parameter, function, frame, selected or '
            'summary.'
        ),
    ] = None,
    depth: Annotated[
        int | None,
        Field(ge=1, description='With upstream_of, how many steps back it goes (default: every step).'),
    ] = None,
    summary: Annotated[
        bool,
        Field(
            description="Gives an overview instead of the nodes, a line each: the graph's inputs by group, each with "
            "its label, 50 at most; each output's identifier, node and usages, "
            "and the node feeding it; the count of each node type; each frame's node count, as frame lists them, and "
            "the nodes in none; the graphs instanced and their package; the functions of Designer's library that the "
            "nodes' functions call, directly or through the package's function graphs, each with its file; the "
            "package's function graphs, naming those "
            "no node's function calls, directly or through others; and the nodes feeding nothing, output nodes left "
            "out, up to limit. A function graph named so may still be used by a function on the graph's own "
            "parameter, whose calls aren't looked at. Not with node_ids, node_id, parameter, function, include_params, "
            'frame, upstream_of or selected.'
        ),
    ] = False,
) -> str:
    """List a graph's nodes: id, type (atomic name, instance:<graph>, bitmap:<image> or svg:<image>; a graph sharing
    its name goes by its address if theirs differ, a library one by its definition), position, an output node's
    identifier, label and usage, and incoming connections (`input<-sourceNodeId.output`). In a listing of some of the
    graph's nodes, one cut by limit too, a line ends with the nodes outside it that the node feeds, through Dots (`feeds
    outside: 1590417 blend (frame 'Base colour')`): 4 at most, but every one with node_ids. For a whole
    graph, it also gives a line per frame, then per comment, and its package's function graphs, each with its inputs and
    its output's type. A frame's line gives its title, top-left corner, size and colour (r, g, b, a). A comment's line
    gives its top-left corner, the node it is attached to, if any, and its text. Titles and texts are JSON strings.
    Frames' and comments' positions are in the graph's coordinates, rounded to whole units. Pins
    aren't listed. It says when a function computes the graph's size, shown as stored, or another of the graph's own
    parameters, as last saved. With node_id or function, it shows a function instead: its node count and output node,
    then the text set_function or set_fx_map built it from, whole, kept in the function's own graph. A text that no
    longer compiles is
    shown too, after a line giving the compiler's reason: correct it before giving it back. So is one whose call lost
    its function graph, as a save can do: given back, it calls what has that name now. Another that compiles to other
    nodes, as after a change by hand, isn't shown, and a line says so. Then, or with none kept, a text is written from
    the nodes as set_function's expression, when that text compiles back to the same nodes. Set back, it builds one get
    node of each name and leaves out the nodes feeding nothing the output reads, and a line says so when that changes
    the nodes. Otherwise a line says why, then the function's nodes follow in the graph's form, each with its constant
    and its output's types. With list_nodes, they follow the text too. A line gives the labels and groups of the
    graph's inputs that the function reads. Each input value (#name) read by a node's
    function, or by an FX-Map's functions, has a line saying what feeds it, so that one left reading another type, or
    nothing, shows. A function on a $ parameter, but $randomseed, says when the parameter isn't Absolute: set_function
    makes it Absolute, which changes what a function on $outputsize or $format computes. With node_id an FX-Map node and
    no parameter, it shows the FX-Map's graph instead: its node count and root, then the graph as set_fx_map's node list
    (its fx_map), each node by its Designer id, a child under several inputs named at each: edit it and give it back to
    set_fx_map. A function no text gives back is {"kept": true}, kept as Designer holds it, and a line before the list
    says why. A line there also says what building a function from its expression changes in its nodes, which set_fx_map
    does only for a changed expression. Two nodes may share one parameter set, which the list can't show: a change of
    one changes the other. With selected, it lists the nodes the user selected in the editor, then counts the frames,
    comments and pins selected and gives each frame and comment its line; or it says nothing is selected.
    With frame, it lists the nodes in that frame, and its first line names the frame and their count.
    With upstream_of, it lists that node and what feeds it, and its first line says their count and how many steps
    back the walk went. With summary, it gives the graph's overview instead of its nodes."""
    given: dict[str, object] = {
        'node_ids': node_ids,
        'node_id': node_id,
        'parameter': parameter,
        'function': function,
        'include_params': include_params,
        'frame': frame,
        'upstream_of': upstream_of,
        'selected': selected,
        'summary': summary,
    }
    for way, does in WAYS_ALONE.items():
        also = ['include_params'] if way == 'summary' else []  # the summary lists no node's parameters
        refused = [*NAMED_NODES, *also, *(other for other in WAYS_ALONE if other != way)]
        if given[way] and any(given[name] for name in refused):
            raise ToolError('%s %s, so it takes no %s or %s.' % (way, does, ', '.join(refused[:-1]), refused[-1]))
    if depth is not None and not upstream_of:
        # upstream_of is refused with another way, so the message also offers leaving depth out (REVIEW.md SRV-289)
        raise ToolError('depth counts the steps back from upstream_of: give upstream_of, or leave depth out.')
    if list_nodes and not (node_id or function):
        # as depth's refusal: another way refuses node_id and function, so the message also offers leaving list_nodes out
        raise ToolError(
            "list_nodes lists a function's nodes after its text: give node_id or function, or leave list_nodes out."
        )
    if list_nodes and node_ids:
        raise ToolError(
            "Give list_nodes, for every node after the function's text, or node_ids, for only the nodes asked for, not "
            'both.'
        )
    if node_id and function:
        raise ToolError(NODE_OR_FUNCTION + ', not both.')
    if parameter and function:
        raise ToolError(NO_PARAMETER)
    if parameter and not node_id:
        raise ToolError("parameter is a node's: give node_id too.")
    if summary:
        call = 'describe_summary(%r, %d)' % (graph, limit)
    elif selected:
        call = 'describe_selected(%r, %r, %d)' % (graph, include_params, limit)
    elif frame:
        call = 'describe_frame(%r, %r, %r, %d)' % (graph, frame, include_params, limit)
    elif upstream_of:
        call = 'describe_upstream(%r, %r, %r, %r, %d)' % (graph, upstream_of, depth, include_params, limit)
    elif node_id or function:
        call = 'describe_function(%r, %r, %r, %r, %r, %d)' % (
            graph,
            node_id or None,
            parameter or None,
            function or None,
            node_ids,
            limit,
        )
        return _function_described(_checked(_bridge(_helpers_call(call), timeout=60)), list_nodes)
    else:
        call = 'describe_graph(%r, %r, %r, %d)' % (graph, node_ids, include_params, limit)
    return _checked(_bridge(_helpers_call(call), timeout=60))


class _FunctionRead(Held, _Callable):
    """What describe_function prints after FUNCTION_READ= (designer_helpers/describe_functions.py, which prints the
    same keys): the function, None when set_function can't set it back; and the inputs, the package's function graphs
    and the kind compile_expression takes, as set_function's own read gives them."""

    inputs: dict[str, _Typed]
    kind: Kind | None  # None for a function graph's
    defining: str | None  # the function graph's name, as `functions` has it; None for a node's function


class _FxMapRead(Read, _Callable):
    """What describe_function prints after FX_MAP_READ= for an FX-Map node (designer_helpers/describe_functions.py,
    which prints the same keys): its graph (fx_map_list.Read), and what its functions read and call: the graph's inputs,
    the FX-Map node's input values, by #name, and the package's function graphs."""

    inputs: dict[str, _Typed]


# the line before what a function shows when the text kept in it no longer compiles to its nodes, ended by
# function_shown.outdated_clause
OUTDATED = 'The text it was built from is kept in it, but %s'
# the line between a function's text, or an FX-Map's node list, and its nodes, with list_nodes
LISTED = 'Its nodes, as Designer holds them:'
NODES = 'Its nodes follow, as %s.'  # the line before a function's nodes, saying why no text is shown (function_shown)
SET_BACK = 'Setting the expression below back with set_function %s.'  # what that changes, when it changes the nodes
AS_LIST = "its graph as set_fx_map's node list:"  # the line before an FX-Map's node list


def _function_described(answer: str, list_nodes: bool) -> str:
    """describe_function's answer as describe_graph gives it, for a function graph or a node's function: its first
    lines, then the function as set_function's expression (function_shown.shown), and its nodes after LISTED if
    `list_nodes`; else the line saying why and its nodes. OUTDATED comes before either when the text kept in the
    function no longer compiles to its nodes. For an FX-Map node, its graph as a node list (_fx_map_described). An answer
    with no FUNCTION_READ or FX_MAP_READ line, such as one for node_ids, is given as it is."""
    fx_map = re.search(r'^FX_MAP_READ=(\{.*\})$\n?', answer, re.M)
    if fx_map:
        return _fx_map_described(answer, fx_map, list_nodes)
    found = re.search(r'^FUNCTION_READ=(\{.*\})$\n?', answer, re.M)
    if not found:
        return answer
    read: _FunctionRead = json.loads(found.group(1))
    head, listing = answer[: found.start()], answer[found.end() :]
    inputs, functions = _types(read['inputs']), _callable(read)
    text, line, outdated = shown(read, inputs, functions, read['kind'], read['defining'])
    if outdated is not None:
        head += OUTDATED % outdated_clause(outdated, 'these nodes') + '\n'
    if text is None:
        return head + NODES % line + '\n' + listing
    nodes = '\n%s\n%s' % (LISTED, listing) if list_nodes else ''
    return head + (SET_BACK % line + '\n' if line else '') + "as set_function's expression:\n" + text + nodes


def _fx_map_described(answer: str, found: re.Match[str], list_nodes: bool) -> str:
    """describe_function's answer for an FX-Map node, its FX_MAP_READ line `found`, as describe_graph gives it: its
    first line; the lines on the input values its functions read; those on its functions, why each kept one is kept,
    what building each from its expression changes, and which text needs a correction; then its graph as a node list
    (fx_map_list.py). With `list_nodes`, its nodes follow after LISTED, then those of each function kept, or listed as a
    text to be corrected."""
    read: _FxMapRead = json.loads(found.group(1))
    head, listing = answer[: found.start()], answer[found.end() :]
    fx_map, lines, kept_nodes, _ = written(read, _types(read['inputs']), _callable(read))
    nodes = '\n%s\n%s%s' % (LISTED, listing, ''.join(kept_nodes)) if list_nodes else ''
    return head + ''.join(line + '\n' for line in lines) + AS_LIST + '\n' + listed(fx_map) + nodes


@_tool(read_only=True, destructive=False, idempotent=True, open_world=False)
def describe_node(
    definition: Annotated[
        str,
        Field(
            description="Looked for in this order: an atomic node ('levels', 'sbs::compositing::normal'); a library "
            "package's '<file>[/<graph id>]' in Designer's packages folder or a subfolder ('tile_generator', "
            "'hbao.sbs/hbao', 'materials/pbr/bricks_001'); a function node ('sbs::function::add', or 'add' as a "
            "function's listing gives it); a library graph's name ('arc_pavement'), refused when several have it, or a "
            "graph of the user's too; a function of Designer's library, by its name ('ease_in_quad') or its definition "
            "('functions.sbs/Functions/Math/oneminus'). After describe_graph's 'instance:', never an atomic or function "
            'node.'
        ),
    ],
) -> str:
    """Show a node type's connectors and parameters (ids, types, labels, defaults, enum values), and for a library
    node, their slider ranges and descriptions. For a function node, every type each input and its output take. For a
    function of Designer's library, which is no node, how a formula calls it, its inputs, which of them a call may leave
    out, its output, the variables it writes, and those it reads without testing them first."""
    # one undo step of its own, a read's: its temporary package and node, and the library package it opens, made 8 or 9
    # steps of Designer's own, which undo_edits took for someone else's (REVIEW.md SRV-265; core.py, SessionStep)
    code = _with_undo(_helpers_call('describe_node(%r)' % definition), 'Claude: describe node', edit=False, apart=True)
    answer = _checked(_bridge(code, '<describe_node>', 60))
    found = re.search(r'^LIBRARY_FUNCTION=(\{.*\})$', answer, re.M)
    if not found:
        return answer
    read: FunctionNamed = json.loads(found.group(1))
    return described(read)


class _LibraryEntry(TypedDict):
    file: str
    graph: str
    label: str
    category: str
    description: str
    hidden: bool
    url: str  # the graph with its groups: what findResourceFromUrl needs (measured; REVIEW.md SRV-56)


class _FunctionEntry(TypedDict):
    """One of Designer's function nodes (sbs::function::*), as its module describes it."""

    definition: str  # 'sbs::function::add'
    label: str
    description: str


class _LibraryIndex(TypedDict, total=False):
    entries: list[_LibraryEntry]
    atomic: list[str]
    functions: list[_FunctionEntry]
    pkg_dir: str


_LIBRARY_CACHE: _LibraryIndex = {}
# the line before the functions of Designer's library that search_nodes lists
LIBRARY_FUNCTIONS = (
    "Functions of Designer's library, no nodes: a formula of set_function or set_fx_map calls them as below, where ? marks "
    'an input that a call may leave out. describe_node says more of one.'
)


def _raise(error: OSError) -> None:
    raise error


def _library_index() -> _LibraryIndex:
    """Scan Designer's library packages once: graph id, label, category, description."""
    if 'entries' in _LIBRARY_CACHE:
        return _LIBRARY_CACHE
    # one undo step of its own, a read's: with no compositing graph in the editor, list_atomic's temporary package made
    # 7 steps of Designer's own (REVIEW.md SRV-265's pattern; core.py, SessionStep)
    code = _with_undo(_helpers_call('list_atomic()'), 'Claude: search nodes', edit=False, apart=True)
    lines = _checked(_bridge(code, '<search_nodes>', 60)).splitlines()
    resources = next(l.split('=', 1)[1] for l in lines if l.startswith('RESOURCES_DIR='))
    atomic = [l.split('=', 1)[1] for l in lines if l.startswith('ATOMIC=')]
    functions: list[_FunctionEntry] = [
        {'definition': d, 'label': label, 'description': description}
        for d, label, description in (l.split('=', 1)[1].split('\t', 2) for l in lines if l.startswith('FUNCTION='))
    ]
    pkg_dir = os.path.join(resources, 'packages')
    entries: list[_LibraryEntry] = []
    # with its subfolders: 30 of Designer 16's packages are ready-made materials in materials/pbr
    files = sorted(
        os.path.relpath(os.path.join(folder, name), pkg_dir).replace(os.sep, '/')
        for folder, _, names in os.walk(pkg_dir, onerror=_raise)  # os.walk would swallow it (REVIEW.md SRV-57)
        for name in names
        if name.endswith('.sbs')
    )
    for file_name in files:
        try:
            root = ET.parse(os.path.join(pkg_dir, file_name)).getroot()
        except ET.ParseError:
            continue
        for url, g in graphs_in(root):
            entries.append(
                {
                    'file': file_name,
                    'graph': url.rsplit('/', 1)[-1],
                    'url': url,
                    'label': text_at(g, 'attributes/label'),
                    'category': text_at(g, 'attributes/category'),
                    'description': text_at(g, 'attributes/description'),
                    'hidden': text_at(g, 'attributes/hideInLibrary') == '1',
                }
            )
    _LIBRARY_CACHE.update({'entries': entries, 'atomic': atomic, 'functions': functions, 'pkg_dir': pkg_dir})
    return _LIBRARY_CACHE


@_tool(read_only=True, destructive=False, idempotent=True, open_world=False)
def search_nodes(
    query: Annotated[str, Field(description='Words in the query must all match.')],
    limit: Annotated[
        int,
        Field(description='Caps how many nodes, and how many library functions, are listed (the rest are counted).'),
    ] = 30,
    include_hidden: Annotated[
        bool,
        Field(description='Also the graphs and functions Designer hides from its library (helpers, some materials).'),
    ] = False,
) -> str:
    """Find node types by name, label, category or description, across atomic nodes,
    Designer's whole library of compositing graphs (not just loaded packages),
    its ready-made materials included, and Designer's function nodes (sbs::function::*). When no node matches, the
    result says how many hidden graphs do. Results show the `definition` to pass to describe_node and, but a function
    node's, to apply_edits' add op. Then, apart, the functions of Designer's library that match by name, group, label or
    description, such as easings, random numbers, colour conversions and 3D shapes (SDFs), each as a formula of
    set_function or set_fx_map calls it, with its inputs' and its output's types:
    `ease_in_quad(input: float) -> float`. The result says how many hidden ones match too."""
    index = _library_index()
    query = query.removeprefix('instance:')  # a graph's name as describe_graph gives it, `instance:arc_pavement`
    words = [w.lower() for w in query.split()]

    def matches(text: str) -> bool:
        text = text.lower()
        return all(w in text for w in words)

    q = query.lower().strip()

    def rank(name: str) -> int:
        # exact name, then name prefix, then all words in the name, then description-only hits
        name = name.lower()
        return 0 if name == q else 1 if name.startswith(q) else 2 if matches(name) else 3

    out: list[tuple[int, str]] = []
    for a in index['atomic']:
        short = a.replace('sbs::compositing::', '')
        if matches(short + ' ' + a):
            out.append((rank(short), 'atomic   %-28s definition=%r' % (short, short)))
    hidden = 0
    for e in index['entries']:
        haystack = ' '.join((e['file'] + '/' + e['url'], e['label'], e['category'], e['description']))
        if e['hidden'] and not include_hidden:
            hidden += matches(haystack)
            continue
        if matches(haystack):
            base = e['file'][:-4]
            definition = base if e['url'] == base.rsplit('/', 1)[-1] else '%s/%s' % (e['file'], e['url'])
            desc = flat(e['description'])
            name = e['label'] or e['graph']
            out.append(
                (
                    min(rank(name), rank(e['graph'])),
                    'library  %-28s definition=%r  [%s]%s'
                    % (name, definition, e['category'], ('  ' + desc[:90]) if desc else ''),
                )
            )
    for f in index['functions']:
        short = f['definition'].removeprefix('sbs::function::')
        if matches(' '.join((short, f['definition'], f['label'], f['description']))):
            desc = flat(f['description'])
            out.append(
                (
                    min(rank(short), rank(f['label'])),
                    'function %-28s definition=%r  [%s]%s'
                    % (short, f['definition'], f['label'], ('  ' + desc[:90]) if desc else ''),
                )
            )
    library, texts = library_functions(index['pkg_dir']), library_texts(index['pkg_dir'])
    called: list[tuple[int, str]] = []
    hidden_functions = 0
    for definition, text in texts.items():
        if not matches(' '.join((definition, text.label, text.description, text.group))):
            continue
        if text.hidden and not include_hidden:
            hidden_functions += 1
            continue
        line = signature(definition, library[definition]) + ('  ' + HIDDEN if text.hidden else '')
        line += '  ' + text.description[:90] if text.description else ''
        called.append((min(rank(definition.rpartition('/')[2]), rank(text.label)), line))
    # not "no match" for what Designer ships, only hides from its library (REVIEW.md SRV-55). Only with no node: half its
    # graphs are hidden, so next to results this came on 24 of 25 queries (SRV-58)
    also = ' %d hidden graph(s) match too: include_hidden=True' % hidden if hidden else ''
    neither = '' if called else ", nor do functions %s Designer's library" % ('of' if include_hidden else 'shown in')
    parts = [_best(out, limit) if out else 'No node types match %r%s.%s' % (query, neither, also)]
    if called:
        parts.append(LIBRARY_FUNCTIONS + '\n' + _best(called, limit))
    if hidden_functions:  # next to results too: a fifth of the functions are hidden, not half (REVIEW.md SRV-499)
        parts.append("%d hidden function(s) of Designer's library match too: include_hidden=True" % hidden_functions)
    if unread := unread_files(library):
        parts.append("Files of Designer's library that can't be read: " + ', '.join(unread))
    return '\n\n'.join(parts)


def _best(found: list[tuple[int, str]], limit: int) -> str:
    """The lines of `found`, each with its rank, by rank: the first `limit`, then how many more there are."""
    lines = [line for _, line in sorted(found, key=lambda item: item[0])]
    more = '' if len(lines) <= limit else '\n... %d more (refine the query or raise limit)' % (len(lines) - limit)
    return '\n'.join(lines[:limit]) + more
