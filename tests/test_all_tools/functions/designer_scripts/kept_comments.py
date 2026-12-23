"""Runs inside Designer (run_designer_script), for functions' check of the text kept in a function's own graph
(functions/kept_texts.py): the comments of some functions of a graph and of its package, changed by hand first when
asked.

ARGS:
- `graph`: the graph's identifier;
- `functions`: each function by the name the output gives it: `{"function": <a function graph's identifier>}`, or
  `{"node_id": <id>, "parameter": <id>}`, with `"inner"` for a node inside that FX-Map node;
- `note`: a comment added to each function's graph, as a person adds one; '' for none;
- `on_node`: one added to its output node, the same way; '' for none;
- `constant`: what each function's first const_float1 node is set to; null for none.

Prints COMMENTS=<json>: `{<name>: {"lowest": <the lowest node's centre, down>, "comments": [[<the text>, <the left>,
<the top>, <whether it is a node's>], ...]}}`, each corner in the graph's coordinates."""

import json
from typing import NotRequired, TypedDict, cast

import sd
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sdbasetypes import float2
from sd.api.sdgraph import SDGraph
from sd.api.sdgraphobjectcomment import SDGraphObjectComment
from sd.api.sdnode import SDNode
from sd.api.sdpackagemgr import SDPackageMgr
from sd.api.sdproperty import SDProperty, SDPropertyCategory
from sd.api.sdvaluefloat import SDValueFloat


class Place(TypedDict):
    function: NotRequired[str]
    node_id: NotRequired[str]
    inner: NotRequired[str]
    parameter: NotRequired[str]


class Args(TypedDict):
    graph: str
    functions: dict[str, Place]
    note: str
    on_node: str
    constant: float | None


ARGS: Args = globals()['ARGS']
pm: SDPackageMgr = sd.getContext().getSDApplication().getPackageMgr()
g = cast(
    SDSBSCompGraph,
    next(r for p in pm.getUserPackages() for r in p.getChildrenResources(False) if r.getIdentifier() == ARGS['graph']),
)


def graph_of(place: Place) -> SDGraph:
    """The function's own graph."""
    if 'function' in place:
        resources = g.getPackage().getChildrenResources(False)
        return cast(SDGraph, next(r for r in resources if r.getIdentifier() == place['function']))
    node = cast(SDNode, g.getNodeFromId(place['node_id']))
    if 'inner' in place:
        node = cast(SDNode, cast(SDGraph, node.getReferencedResource()).getNodeFromId(place['inner']))
    held = cast(SDProperty, node.getPropertyFromId(place['parameter'], SDPropertyCategory.Input))
    return cast(SDGraph, node.getPropertyGraph(held))


def definition_of(node: SDNode) -> str:
    definition = node.getDefinition()
    return definition.getId() if definition is not None else ''


def listed(comment: SDGraphObjectComment) -> tuple[str, float, float, bool]:
    """A comment as COMMENTS= holds it. A node's gives its corner as an offset from the node's centre."""
    at, node = comment.getPosition(), comment.getParent()
    centre = node.getPosition() if node is not None else float2(0, 0)
    return comment.getDescription(), at.x + centre.x, at.y + centre.y, node is not None


class Held(TypedDict):
    lowest: float
    comments: list[tuple[str, float, float, bool]]


found: dict[str, Held] = {}
for name, place in ARGS['functions'].items():
    fg = graph_of(place)
    nodes: list[SDNode] = list(fg.getNodes())
    if ARGS['constant'] is not None:
        constant = next(n for n in nodes if definition_of(n) == 'sbs::function::const_float1')
        constant.setInputPropertyValueFromId('__constant__', SDValueFloat.sNew(ARGS['constant']))
    if ARGS['note']:
        SDGraphObjectComment.sNew(fg).setDescription(ARGS['note'])
    if ARGS['on_node']:
        noted = SDGraphObjectComment.sNewAsChild(next(iter(fg.getOutputNodes())))
        noted.setDescription(ARGS['on_node'])
        noted.setPosition(float2(60, -40))
    found[name] = {
        'lowest': max(n.getPosition().y for n in nodes),
        'comments': [listed(o) for o in fg.getGraphObjects() if isinstance(o, SDGraphObjectComment)],
    }
print('COMMENTS=' + json.dumps(found))
