"""describe_graph's node list of an FX-Map, read back for the checks of fx_maps and node_copies."""

import json

from project_constants import Json

type Node = dict[str, Json]  # a node of a list: its type, parameters, children and functions
AS_LIST = "its graph as set_fx_map's node list:"  # describe_graph's line before an FX-Map's node list
LISTED = 'Its nodes, as Designer holds them:'  # its line before the nodes, with list_nodes


def node_list(t: str) -> dict[str, Json]:
    """The node list describe_graph's result `t` gives after AS_LIST, its nodes after LISTED left out; {} when it gives
    none that reads."""
    listed = t.partition(AS_LIST + '\n')[2].partition('\n' + LISTED)[0]
    try:
        read: Json = json.loads(listed)
    except ValueError:
        return {}
    return read if isinstance(read, dict) else {}


def nodes_of(fx_map: dict[str, Json]) -> dict[str, Node]:
    """The nodes of the list `fx_map`, by name; {} when it has none."""
    nodes = fx_map.get('nodes')
    return {name: node for name, node in nodes.items() if isinstance(node, dict)} if isinstance(nodes, dict) else {}
