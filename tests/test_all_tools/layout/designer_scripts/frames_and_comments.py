"""Runs inside Designer: the frames, comments and pin of layout's check of describe_graph's lines
(checks.check_describe_graph_lists_frames_and_comments), made or removed in the self-test's graph. Made at positions
a part of a graph unit off whole ones, so that the listing's rounding shows:

- frame 'Listed A' at (100.4, -2000.6), 300 x 200, in (0.104, 0.553, 1, 0.25), which the listing rounds;
- frame 'Listed B' at (500, -2000), 240 x 150, in (0.2, 0.4, 0.6, 0.5);
- a free comment at (-400.7, -1800.2), its text TEXT below;
- a comment on the node `node`, its top-left at (-48, 70) from the node's centre;
- a pin at (0, -1700), its text 'pin text'.

ARGS: graph, node, and remove: true deletes the frames, the free comment and the pin. Deleting the node deletes its
comment (GUIDE.md, Nodes and graphs)."""

from typing import TypedDict, cast

import sd
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sdbasetypes import ColorRGBA, float2
from sd.api.sdgraphobjectcomment import SDGraphObjectComment
from sd.api.sdgraphobjectframe import SDGraphObjectFrame
from sd.api.sdgraphobjectpin import SDGraphObjectPin
from sd.api.sdpackagemgr import SDPackageMgr

TEXT = 'a "quoted" line\nand a second, caf\u00e9'  # checks.py reads it as describe_graph prints it


class Args(TypedDict):
    graph: str
    node: str
    remove: bool


ARGS: Args = globals()['ARGS']
pm: SDPackageMgr = sd.getContext().getSDApplication().getPackageMgr()
g = cast(
    SDSBSCompGraph,
    next(r for p in pm.getUserPackages() for r in p.getChildrenResources(False) if r.getIdentifier() == ARGS['graph']),
)
if ARGS['remove']:
    for o in g.getGraphObjects():
        if (
            (isinstance(o, SDGraphObjectFrame) and o.getTitle() in ('Listed A', 'Listed B'))
            or (isinstance(o, SDGraphObjectComment) and o.getDescription() == TEXT)
            or (isinstance(o, SDGraphObjectPin) and o.getDescription() == 'pin text')
        ):
            g.deleteGraphObject(o)
else:
    for title, (x, y), (w, h), color in (
        ('Listed A', (100.4, -2000.6), (300, 200), (0.104, 0.553, 1, 0.25)),
        ('Listed B', (500, -2000), (240, 150), (0.2, 0.4, 0.6, 0.5)),
    ):
        frame = SDGraphObjectFrame.sNew(g)
        frame.setTitle(title)
        frame.setPosition(float2(x, y))
        frame.setSize(float2(w, h))
        frame.setColor(ColorRGBA(*color))
    free = SDGraphObjectComment.sNew(g)
    free.setPosition(float2(-400.7, -1800.2))
    free.setDescription(TEXT)
    node = g.getNodeFromId(ARGS['node'])
    assert node is not None, 'no node %s' % ARGS['node']
    on_node = SDGraphObjectComment.sNewAsChild(node)
    on_node.setPosition(float2(-48, 70))
    on_node.setDescription('on the blur')
    pin = SDGraphObjectPin.sNew(g)
    pin.setPosition(float2(0, -1700))
    pin.setDescription('pin text')
