"""Runs inside Designer (run_designer_script), for node_copies' checks: compares each node of ARGS['pairs'], by a name,
with its copy, in the graph ARGS['graph'], reading all that the sd API gives of a node but its place, its comments, its
outputs and what they feed: its definition, the graph or image it refers to, its inputs with their types, each
parameter's inheritance, value and function, its annotations, what feeds each input, and an FX-Map's own graph.

A function, or an FX-Map's graph, is compared by its nodes, each named by its place in it; the order it lists them in;
what feeds them; the functions on the parameters of an FX-Map's nodes; its output nodes; its comments, frames and pins.

Prints a line per pair: `<name>: same`, then what was compared; or `<name>: differs in` what differs, then both."""

from typing import TypedDict, cast

import sd
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sbs.sdsbscompnode import SDSBSCompNode
from sd.api.sbs.sdsbsfxmapnode import SDSBSFxMapNode
from sd.api.sdgraph import SDGraph
from sd.api.sdgraphobject import SDGraphObject
from sd.api.sdgraphobjectcomment import SDGraphObjectComment
from sd.api.sdgraphobjectframe import SDGraphObjectFrame
from sd.api.sdnode import SDNode
from sd.api.sdproperty import SDProperty, SDPropertyCategory
from sd.api.sdtypearray import SDTypeArray
from sd.api.sdtypestruct import SDTypeStruct
from sd.api.sdvalue import SDValue
from sd.api.sdvaluearray import SDValueArray
from sd.api.sdvaluestruct import SDValueStruct


class Args(TypedDict):
    graph: str
    pairs: dict[str, tuple[str, str]]


ARGS: Args = globals()['ARGS']
IN, OUT, ANNOTATION = SDPropertyCategory.Input, SDPropertyCategory.Output, SDPropertyCategory.Annotation
type Read = dict[str, object]


def shown(value: SDValue | None) -> object:
    """A value as text and numbers that compare, a keys' array and its structs included."""
    if value is None:
        return None
    if isinstance(value, SDValueArray):
        return [shown(value.getItem(i)) for i in range(value.getSize())]
    if isinstance(value, SDValueStruct):
        members = cast(SDTypeStruct, value.getType()).getMembers()
        return {m.getId(): shown(value.getPropertyValueFromId(m.getId())) for m in members}
    held: object = value.get()  # type: ignore[attr-defined]  # every other concrete SDValue has get()
    parts = [getattr(held, a) for a in 'xyzwrgba' if hasattr(held, a)]
    return type(value).__name__, parts or held


def place(node: SDNode) -> str:
    at = node.getPosition()
    return '%g, %g' % (at.x, at.y)


def refers_to(node: SDNode) -> str | None:
    """The address of the graph or image a node refers to. None for none, and for a graph with no identifier, as an
    FX-Map's own."""
    resource = node.getReferencedResource()
    return resource.getUrl() if resource is not None and resource.getIdentifier() else None


def feeders(node: SDNode, prop: SDProperty) -> list[tuple[SDNode, str]]:
    return [
        (cast(SDNode, c.getInputPropertyNode()), cast(SDProperty, c.getInputProperty()).getId())
        for c in node.getPropertyConnections(prop)
    ]


def object_read(o: SDGraphObject) -> list[str | float | None]:
    """A comment, a frame or a pin of a function."""
    at = o.getPosition()
    read: list[str | float | None] = [type(o).__name__, at.x, at.y, o.getDescription()]
    if isinstance(o, SDGraphObjectComment):
        on = o.getParent()
        read.append(None if on is None else place(on))
    if isinstance(o, SDGraphObjectFrame):
        size, colour = o.getSize(), o.getColor()
        read += [o.getTitle(), size.x, size.y, colour.r, colour.g, colour.b, colour.a]
    return read


def graph_read(fg: SDGraph, counts: dict[str, int]) -> Read:
    """The nodes of a function graph, or of an FX-Map's, by their places; the places in the order of the nodes; its output
    nodes'; its objects. `counts` how much there was, as in node_read."""
    nodes = list(fg.getNodes())
    read: Read = {}
    for node in nodes:
        values = {p.getId(): shown(node.getPropertyValue(p)) for p in node.getProperties(IN) if not p.isConnectable()}
        links = {
            p.getId(): [(place(n), connector) for n, connector in feeders(node, p)]
            for p in node.getProperties(IN)
            if p.isConnectable()
        }
        types = [t.getId() for p in node.getProperties(OUT) for t in p.getTypes()]
        definition = cast(object, node.getDefinition().getId() if node.getDefinition() else None)
        functions = functions_on(node, counts) if isinstance(node, SDSBSFxMapNode) else {}
        read[place(node)] = (definition, refers_to(node), values, links, types, functions)
    if len(read) != len(nodes):
        raise RuntimeError('two function nodes at one place: they would be compared as one')
    read['listed'] = [place(n) for n in nodes]
    read['output'] = [place(n) for n in fg.getOutputNodes()]
    read['objects'] = sorted(repr(object_read(o)) for o in fg.getGraphObjects())
    return read


def functions_on(node: SDNode, counts: dict[str, int]) -> Read:
    """The functions on a node's parameters, by the parameter."""
    read: Read = {}
    for prop in node.getProperties(IN):
        fg = None if prop.isConnectable() else node.getPropertyGraph(prop)
        if fg is not None:
            read[prop.getId()] = graph_read(fg, counts)
            counts['functions'] += 1
            counts['function nodes'] += len(fg.getNodes())
    return read


def node_read(node: SDNode, counts: dict[str, int]) -> Read:
    """All that is compared of `node`, by what a difference is named by; `counts` how much of each there was."""
    definition = node.getDefinition()
    read: Read = {'definition': definition.getId() if definition else None, 'refers to': refers_to(node)}
    held = cast(SDSBSCompNode, node)
    for prop in node.getProperties(IN):
        pid, kind = prop.getId(), prop.getType()
        read['type of ' + pid] = (kind.getId() if kind else None, prop.isConnectable())
        if prop.isConnectable():
            read['links into ' + pid] = links = [(n.getIdentifier(), i) for n, i in feeders(node, prop)]
            counts['links'] += len(links)
            continue
        counts['parameters'] += 1
        if not isinstance(kind, SDTypeArray):  # an array has no inheritance
            read['inheritance of ' + pid] = held.getPropertyInheritanceMethod(prop).name
        read['value of ' + pid] = shown(node.getPropertyValue(prop))
    read.update({'function on ' + pid: fg for pid, fg in functions_on(node, counts).items()})
    for prop in node.getProperties(ANNOTATION):
        read['annotation ' + prop.getId()] = shown(node.getPropertyValue(prop))
    if read['definition'] == 'sbs::compositing::fxmaps':
        own = cast(SDGraph, node.getReferencedResource())
        read.update({'its graph: ' + what: held for what, held in graph_read(own, counts).items()})
        counts['inner nodes'] += len(own.getNodes())
    return read


def compare() -> None:
    packages = sd.getContext().getSDApplication().getPackageMgr().getUserPackages()
    found = [r for p in packages if (r := p.findResourceFromUrl(ARGS['graph'])) is not None]
    graph = cast(SDSBSCompGraph, found[0])
    for name, ids in ARGS['pairs'].items():
        counts = dict.fromkeys(('parameters', 'links', 'functions', 'function nodes', 'inner nodes'), 0)
        node, copy = (cast(SDNode, graph.getNodeFromId(i)) for i in ids)
        read, again = node_read(node, counts), node_read(copy, dict(counts))
        differing = [k for k in {**read, **again} if read.get(k) != again.get(k)]
        if differing:
            differences = ('differs in %s: %.300r / %.300r' % (k, read.get(k), again.get(k)) for k in differing)
            print('%s: %s' % (name, ' / '.join(differences)))
        else:
            print('%s: same, %s' % (name, ', '.join('%d %s' % (n, what) for what, n in counts.items())))


compare()
