"""apply_edits' copy op (copy_node; ROADMAP item 161): a node made again in its graph, piece by piece, as neither the sd
API nor a menu a script may use copies one. _copy_graph walks a function graph, or an FX-Map's own graph, node by node,
not through its text: it keeps the nodes no text can write, their places and order, and the comments, the kept text among
them (kept_text.py). The op's constants go in as a function's nodes are made (_copy_function; copied_constants.py).

What the order of the pieces relies on, measured in Designer 16.1.2 (the node_copies checks and their facts, but where
another place is named):
- **A parameter's function comes first,** made on a parameter still as a new node has it (_new_function_graph; REVIEW.md
  HLP-416). Its inheritance, set next, keeps the function. Its value isn't set: that would delete the function.
- **A parameter's inheritance comes before its value:** changing it puts the default value back. An array has none, and
  neither has a node inside an FX-Map.
- **A processor lists input:2 only once input:1 is linked,** and refuses to make it. So the copy of one with a gap gets
  a link there for a moment (_copy_inputs). So does an FX-Map's, with inputpattern:2.
- **A graph's node is linked as soon as the nodes at both ends are made:** linking them all at the end took a function of
  802 nodes and 1,000 links 1.25 s to build, not 0.76 (probes, not checks). The nodes are made in the order the graph
  lists them, which can be a node before those feeding it. Designer took the links in any order: a function of 93 nodes
  copied as listed, backwards and shuffled computed the same (a probe).

The copy of the function of 802 nodes took 1.1 s (a probe, 2026-12-26). With a plugin before version 10 it took 5.5 to
6.2 s in a hidden Designer that macOS slowed (the plugin's app_nap.py).

What a copy leaves out:
- **The comments on the node,** which are about that node. The op's line counts them.
- **A function where Designer takes none** (_takes_no_function): the copy gets the value, and the line says so.
- **Whether the node is docked, and its links shown as portals:** the sd API gives neither.
- **That nodes inside an FX-Map share one parameter set:** the sd API doesn't tell (fx_maps.py). Each gets one of its own
  in the copy, holding the same (a probe).
- **That a parameter of an instance was set, when its graph's default is now the same value:** the sd API doesn't tell.
  The copy's follows the default if that changes again, and the node's doesn't (GUIDE.md, Values).
- **Its annotations:** only input and output nodes have any that can be written, and refuse_a_copy refuses those."""

from .copied_constants import _Constant, _Constants, _said_of, constant_in_place_of, constants_for
from .core import (
    Callable,
    Collection,
    Json,
    SDGraph,
    SDGraphObject,
    SDGraphObjectComment,
    SDNode,
    SDProperty,
    SDPropertyCategory,
    SDResource,
    SDSBSCompGraph,
    SDSBSCompNode,
    SDTypeArray,
    SDValue,
    Sequence,
    _definition_id,
    _new_instance,
    _new_node,
    _nodes,
    _other_end,
    _output_nodes,
    _position,
    _type,
    cast,
    node_kind,
)
from .edits import _node, _place
from .function_nodes import _INSTANCE
from .functions import _counted
from .graph_inputs import (
    _GRAPH_INSTANCE,
    _functions_of,
    _fx_map_graph,
    _named_functions,
    _new_function_graph,
    _takes_no_function,
)
from .kept_text import _declare_above
from .layout import _comments_on, _node_of

_ITS_OWN = 'and each needs an identifier of its own: make another with an add op'
_AN_INPUT = 'is an input node, %s, or a graph input for functions to read with an add_input op' % _ITS_OWN
# the atomic nodes no copy is made of, each with how the refusal goes on after naming the node
_NOT_COPIED = {
    'output': 'is an output node, %s' % _ITS_OWN,
    'input_color': _AN_INPUT,
    'input_grayscale': _AN_INPUT,
    'input_value': _AN_INPUT,
}


def refuse_a_copy(named: str, node: SDNode | None, added: str) -> None:
    """Raise where a copy op makes no copy of the node it names `named`. `node` is None for one that an earlier op of the
    call makes: `added` is then the definition its add op gives, '' for another op. Nothing more could refuse that one: an
    add op finds the graph it makes an instance of, and a copy op's node has been through here."""
    definition = added if node is None else _definition_id(node)
    why = _NOT_COPIED.get(definition.removeprefix('sbs::compositing::'))
    if why is None and node is not None:
        if definition == _GRAPH_INSTANCE and node.getReferencedResource() is None:
            why = 'is an instance of a graph that Designer no longer finds, so no other can be made'
        elif lost := _with_a_lost_call(node):
            why = (
                'has a function on %s calling a function graph that Designer no longer finds, a call no copy can make: '
                'set that function again first' % ' and one on '.join(lost)
            )
    if why is not None:
        raise RuntimeError('node %r %s' % (named, why))


def _with_a_lost_call(node: SDNode) -> list[str]:
    """The parameters of `node`, and of the nodes inside an FX-Map, whose function calls a function graph that Designer no
    longer finds."""
    return [
        name
        for name, fg in _named_functions(node)
        if any(_definition_id(n) == _INSTANCE and n.getReferencedResource() is None for n in _nodes(fg))
    ]


def copy_node(
    g: SDSBSCompGraph,
    node_id: str,
    position: Sequence[float] | None = None,
    links: bool = True,
    given: dict[str, Json] | None = None,
) -> str:
    """Copies a node of `g` that refuse_a_copy lets through: a new one of the same definition, or of the same graph or
    image, with its parameters, their functions, an FX-Map's graph, its input values and, if `links`, links from what
    feeds it. `given` are the constants its functions get, by the name of what they replace. Placed as add_node places
    one. Prints what the copy got and what it didn't; returns its id."""
    if position is not None:
        position = _position(position)
    node, existing = _node(g, node_id), _nodes(g)
    constants = constants_for(node_id, node, given) if given else {}
    copy = _new_like(g, node)
    x, y = _place(copy, position, existing)
    functions, undone = _copy_parameters(node, copy, constants)
    said = ['copied %s as %s %s @(%d,%d)' % (node.getIdentifier(), copy.getIdentifier(), node_kind(copy, ()), x, y)]
    if functions:
        said.append('functions: ' + ', '.join('%s (%s)' % (p, _counted(n, 'node')) for p, n in functions.items()))
    source, new = _fx_map_graph(node), _fx_map_graph(copy)
    if source is not None and new is not None:
        said.append(_copy_fx_map(source, new, constants))
    if constants:
        said.append(_said_of(constants))
    said.append(_copy_inputs(node, copy, links))
    if comments := len(_comments_on(g, [node])):
        undone.append('%s on its node (add_comment makes one)' % _counted(comments, 'comment'))
    if undone:
        said.append('not copied: ' + ', '.join(undone))
    print('; '.join(said))
    print('outputs:', [p.getId() for p in copy.getProperties(SDPropertyCategory.Output)])
    return copy.getIdentifier()


def _new_like(g: SDGraph, node: SDNode) -> SDNode:
    """A new node of `g`, of the definition of `node`; for an instance of a graph or a function graph, of that one."""
    definition = _definition_id(node)
    if definition in (_GRAPH_INSTANCE, _INSTANCE):
        return _new_instance(g, cast(SDResource, node.getReferencedResource()))  # refuse_a_copy saw to it
    return _new_node(g, definition)


def _same(copy: SDNode, pid: str) -> SDProperty:
    """The input `pid` of `copy`, which has those of the node it copies."""
    return cast(SDProperty, copy.getPropertyFromId(pid, SDPropertyCategory.Input))


def _copy_parameters(
    node: SDNode, copy: SDNode, constants: _Constants, without: Collection[str] = ()
) -> tuple[dict[str, int], list[str]]:
    """Gives `copy`, as new, the functions of `node`'s parameters, `constants` in them, then the inheritance and the value
    of each: the module docstring says why in that order. The parameters `without` are left as new. Returns the functions
    made, each with its count of nodes, and what isn't copied."""
    functions: dict[str, int] = {}
    undone: list[str] = []
    for prop, fg in _functions_of(node, strict=True):
        pid = prop.getId()
        if pid in without:
            continue
        held = _same(copy, pid)
        if _takes_no_function(copy, held):
            undone.append('the function on %s, where Designer takes none: the copy has its value' % pid)
        else:
            where = '%s.%s' % (copy.getIdentifier(), pid)
            functions[pid] = _copy_function(fg, _new_function_graph(copy, held, where), constants)
    for prop in node.getProperties(SDPropertyCategory.Input):
        if prop.isConnectable() or prop.getId() in without:
            continue
        held = _same(copy, prop.getId())
        if isinstance(node, SDSBSCompNode) and not isinstance(_type(prop), SDTypeArray):
            method = node.getPropertyInheritanceMethod(prop)
            cast(SDSBSCompNode, copy).setPropertyInheritanceMethod(held, method)
        value = None if prop.getId() in functions else node.getPropertyValue(prop)
        if value is not None:  # a processor's own function, which it may lack, holds none
            copy.setPropertyValue(held, value)
    return functions, undone


def _copy_fx_map(source: SDGraph, new: SDGraph, constants: _Constants) -> str:
    """Copies the graph `source` of an FX-Map into `new`, a new FX-Map's, whose own quadrant goes first, `constants` in its
    nodes' functions. Returns what the op's line says of it."""
    for node in _nodes(new):
        new.deleteNode(node)
    counts: list[int] = []  # the nodes of each function

    def make(node: SDNode) -> SDNode:
        copy = _new_like(new, node)
        # none is left out: these nodes take a function on every parameter
        functions, _ = _copy_parameters(node, copy, constants)
        counts.extend(functions.values())
        return copy

    said = 'its graph: %s' % _counted(_copy_graph(source, new, make), 'node')
    if counts:
        said += ', %s (%s)' % (_counted(len(counts), 'function'), _counted(sum(counts), 'node'))
    return said


def _copy_function(source: SDGraph, new: SDGraph, constants: _Constants) -> int:
    """Copies the function `source` into `new`, an empty one, each of `constants` in place of the get nodes it replaces, and
    declared in the text kept in `new`, if any. Returns how many nodes."""
    put_in: set[_Constant] = set()  # those in this function

    def make(node: SDNode) -> SDNode:
        constant = constant_in_place_of(node, constants)
        value: SDValue | None = None
        if constant is not None:
            constant.reads += 1
            put_in.add(constant)
            copy, value = _new_node(new, constant.definition), constant.value
        else:
            copy = _new_like(new, node)
            own = node.getPropertyFromId('__constant__', SDPropertyCategory.Input)  # the only value one holds
            if own is not None:
                value = node.getPropertyValue(own)
        if value is not None:
            copy.setPropertyValue(_same(copy, '__constant__'), value)
        return copy

    count = _copy_graph(source, new, make)
    if put_in:
        _declare_above(new, [c.line for c in constants.values() if c in put_in])
    return count


def _copy_graph(source: SDGraph, new: SDGraph, make: Callable[[SDNode], SDNode]) -> int:
    """Copies the graph `source`, a function's or an FX-Map's, into `new`, an empty one: its nodes, in their order and at
    their places, each made in `new` by `make(node)`, with what it holds; their links; its output node if it has one; and
    its comments, frames and pins. Returns how many nodes."""
    nodes = _nodes(source)
    order = {n.getIdentifier(): k for k, n in enumerate(nodes)}
    links: list[list[tuple[str, str, str, str]]] = [[] for _ in nodes]  # by the later node of the two each one links
    for i, node in zip(order, nodes, strict=True):
        for prop in node.getProperties(SDPropertyCategory.Input):
            if prop.isConnectable():
                for feeder, output in map(_other_end, node.getPropertyConnections(prop)):
                    end = feeder.getIdentifier()
                    links[max(order[end], order[i])].append((end, output.getId(), i, prop.getId()))
    made: dict[str, SDNode] = {}
    for i, node, ready in zip(order, nodes, links, strict=True):
        made[i] = make(node)
        made[i].setPosition(node.getPosition())
        for feeding, output_id, fed, pid in ready:
            made[feeding].newPropertyConnectionFromId(output_id, made[fed], pid)
    for n in _output_nodes(source):
        new.setOutputNode(made[n.getIdentifier()], True)
    _copy_objects(source, new, made)
    return len(made)


def _copy_objects(fg: SDGraph, new: SDGraph, made: dict[str, SDNode]) -> None:
    """Copies the comments, frames and pins of `fg` into `new`, a node's comment onto its copy in `made`, by the node's
    id."""
    from sd.api.sdgraphobjectframe import SDGraphObjectFrame
    from sd.api.sdgraphobjectpin import SDGraphObjectPin

    for o in fg.getGraphObjects():
        if isinstance(o, SDGraphObjectFrame):
            frame = SDGraphObjectFrame.sNew(new)
            frame.setTitle(o.getTitle())
            frame.setSize(o.getSize())
            frame.setColor(o.getColor())
            copy: SDGraphObject = frame
        elif isinstance(o, SDGraphObjectPin):
            copy = SDGraphObjectPin.sNew(new)
        else:
            on = _node_of(o)
            copy = (
                SDGraphObjectComment.sNew(new)
                if on is None
                else SDGraphObjectComment.sNewAsChild(made[on.getIdentifier()])
            )
        copy.setPosition(o.getPosition())
        copy.setDescription(o.getDescription())


def _copy_inputs(node: SDNode, copy: SDNode, links: bool) -> str:
    """Gives `copy` the input values (#name) of `node` and, if `links`, links each input of `copy` to what feeds that of
    `node`. Returns what the op's line says of the links."""
    connectors = [p for p in node.getProperties(SDPropertyCategory.Input) if p.isConnectable()]
    for prop in connectors:
        if prop.getId().startswith('#'):
            copy.newProperty(prop.getId(), _type(prop), SDPropertyCategory.Input)
    fed = {p.getId(): _other_end(c) for p in connectors for c in node.getPropertyConnections(p)}
    if not fed:
        return 'no link to copy'
    if not links:
        return '%s into its node not copied, as links is false' % _counted(len(fed), 'link')
    gaps: list[str] = []
    for pid, (feeder, output) in fed.items():
        if copy.getPropertyFromId(pid, SDPropertyCategory.Input) is None:  # an image past a gap: input:2, not input:1
            first, _, number = pid.partition(':')
            before = [first, *('%s:%d' % (first, k) for k in range(1, int(number)))]
            for gap in (i for i in before if i not in fed and i not in gaps):
                feeder.newPropertyConnectionFromId(output.getId(), copy, gap)
                gaps.append(gap)
        feeder.newPropertyConnectionFromId(output.getId(), copy, pid)
    for gap in gaps:
        copy.deletePropertyConnections(_same(copy, gap))
    return 'linked ' + ', '.join(fed)
