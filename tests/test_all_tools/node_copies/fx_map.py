"""The FX-Map that node_copies' check of a copied FX-Map gives set_fx_map (checks.py), and what it reads of the FX-Map and
of its copy."""

from typing import cast

import fx_map_list

from project_constants import Json
from test_all_tools.node_lists import Node, nodes_of

HALF = 'mcp_selftest_fx_half'  # the package's function graph that two of its functions call
K = 'mcp_selftest_fx_k'  # the graph input that one of its functions reads
GREY = 'half of the image'  # a comment in a function's text
# every type of node; a child under two inputs of one parent (`leaf`, of `top`) and under several parents; quadrants at
# three depths; over the nodes of each type, each of its parameters away from its default or computed by a function
# a node is made before the root, `top`, so that a copy rooted at the first node made differs (REVIEW.md TST-1472);
# in_fx_maps.py gives functions to the last one
NODES: dict[str, Node] = {
    'through': {'type': 'dot', 'child': 'leaf'},
    'top': {
        'type': 'quadrant',
        'top_left': 'pick',
        'top_right': 'leaf',
        'bottom_right': 'leaf',
        'patterntype': 'square',
        'opacity': [0.2, 0.4, 0.3, 0.5],
        'patternsize': [0.9, 0.8],
        'frameoffset': [0.05, -0.03],
        'branchoffset': [0.02, 0.04],
        'patternrotation': 0.1,
        'patternsuppl': 0.3,
        'blendingmode': 'max',
        'randomseed': 3,
        'randominherited': False,
    },
    'pick': {
        'type': 'switch',
        'if_false': 'leaf',
        'if_true': 'many',
        'randomseed': 4,
        'randominherited': False,
        'functions': {'switch': '$pos.x < 0.5'},
    },
    'many': {
        'type': 'iterate',
        'background': 'through',
        'repeated': 'moved',
        'randomseed': 5,
        'randominherited': False,
        'functions': {'numberadded': 'int(%s() * 8)' % HALF},
    },
    'moved': {
        'type': 'quadrant',
        'top_left': 'leaf',
        'patterntype': 'image_entry',
        'imageindex': 1,
        'imagepremul': True,
        'imagefiltering': 'nearest',
        'blendingmode': 'alphablend',
        'functions': {
            'frameoffset': 'x = 0.0\nfor i in range(3):\n    x = x + $number * 0.05\nfloat2(x, 0.1 - #k * 0.1)',
            'patternsize': 'float2(0.3, 0.2 + %s)' % K,
        },
    },
    'leaf': {
        'type': 'quadrant',
        'patterntype': 'bell',
        'functions': {'opacity': '# %s\ngrey = sample(0, $pos) * %s()\nfloat4(grey.rgb + 0.1, 1)' % (GREY, HALF)},
    },
}
FX_MAP: dict[str, Json] = {'root': 'top', 'nodes': cast(Json, NODES)}
# each type's parameters, as set_fx_map's description lists them
PARAMETERS = {
    'quadrant': {
        *('opacity', 'patterntype', 'patternsize', 'frameoffset', 'branchoffset', 'patternrotation', 'patternsuppl'),
        *('blendingmode', 'imageindex', 'imagepremul', 'imagefiltering', 'randomseed', 'randominherited'),
    },
    'switch': {'switch', 'randomseed', 'randominherited'},
    'iterate': {'numberadded', 'randomseed', 'randominherited'},
    'dot': set[str](),
}
CHILDREN = {name for names in fx_map_list.CHILDREN.values() for name in names.values()}  # a node's, in a list


def held(fx_map: dict[str, Json]) -> dict[str, set[str]]:
    """The parameters that the nodes of a list give a value or a function, by the nodes' type."""
    found: dict[str, set[str]] = {}
    for node in nodes_of(fx_map).values():
        functions = cast(Node, node.get('functions', {}))
        found.setdefault(str(node['type']), set()).update(
            (set(node) | set(functions)) - CHILDREN - {'type', 'functions'}
        )
    return found
