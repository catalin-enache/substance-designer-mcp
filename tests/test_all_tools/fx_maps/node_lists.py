"""The node lists fx_maps' checks of set_fx_map send (checks.py), and describe_graph's list read back: an FX-Map built
from new names, and one for each place the variables are read at, its leaf drawing there as the script's `placed` and
`leaf` put theirs (fx_maps/designer_scripts/fx_map_graphs.py); and the FX-Maps
check_set_fx_map_builds_functions_reading_each_variable reads (cells).

The lists are dict[str, Json], not fx_map_list.FxMap: a TypedDict is no Mapping[str, JsonSent] to mypy, which a tool
call's arguments are (REVIEW.md TST-1179)."""

import json
import re
from typing import NamedTuple

from project_constants import Json
from test_all_tools.fx_maps.readings import COPIES, DEPTH_1, QUARTERS, READS, ROOT, SAMPLED_AT, Kind, Place

type Node = dict[str, Json]  # a node of a list: its type, parameters, children and functions
AS_LIST = "its graph as set_fx_map's node list:"  # describe_graph's line before an FX-Map's node list
LISTED = 'Its nodes, as Designer holds them:'  # its line before the nodes, with list_nodes
# an FX-Map of new names, in the form describe_graph writes it back: an Iterate's 4 copies of a Switch, which picks a
# Quadrant or a Dot by $number; the Quadrant has the leaf under its four inputs, the Dot under its one, and the leaf, a
# disc in the blending mode max, is turned by $depth
SCRATCH: dict[str, Json] = {
    'root': 'copies',
    'nodes': {
        'copies': {'type': 'iterate', 'numberadded': 4, 'repeated': 'pick'},
        'pick': {'type': 'switch', 'if_false': 'level', 'if_true': 'via', 'functions': {'switch': '$number > 1'}},
        'level': {
            'type': 'quadrant',
            'top_left': 'leaf',
            'top_right': 'leaf',
            'bottom_left': 'leaf',
            'bottom_right': 'leaf',
        },
        'via': {'type': 'dot', 'child': 'leaf'},
        'leaf': {
            'type': 'quadrant',
            'patterntype': 'disc',
            'blendingmode': 'max',
            'functions': {'patternrotation': '$depth * 0.25'},
        },
    },
}
# where set_fx_map lays SCRATCH's nodes out: a row for each depth below the root, 160 apart (fx_map_list.SPACING)
SCRATCH_PLACES = {'copies': (0, 0), 'pick': (0, 160), 'level': (0, 320), 'via': (160, 320), 'leaf': (0, 480)}
STRIP = 'float2(($number + 0.5) / 4 - 0.5, 0)'  # the strip leaf's frameoffset: its copy's quarter, from 0.25 * $number


def four(child: str) -> Node:
    """`child` under all four inputs of a Quadrant."""
    return {'type': 'quadrant', 'top_left': child, 'top_right': child, 'bottom_left': child, 'bottom_right': child}


def at(place: Place, opacity: str) -> dict[str, Json]:
    """The list of an FX-Map whose leaf, a square of the opacity function `opacity`, draws at `place`: at the root;
    under all four inputs of a Quadrant drawing nothing; under all four of a Quadrant there; or, a quarter-wide strip
    placed by $number, in an Iterate's 4 copies."""
    functions: dict[str, Json] = {'opacity': opacity}
    leaf: Node = {'type': 'quadrant', 'patterntype': 'square', 'functions': functions}
    if place == COPIES:
        leaf['patternsize'] = [0.25, 1]
        functions['frameoffset'] = STRIP
    nodes: dict[str, Json] = {'leaf': leaf}
    if place == ROOT:
        return {'root': 'leaf', 'nodes': nodes}
    if place == COPIES:
        nodes['top'] = {'type': 'iterate', 'numberadded': 4, 'repeated': 'leaf'}
    elif place == DEPTH_1:
        nodes['top'] = four('leaf')
    else:  # DEPTH_2, the last Place
        nodes['top'], nodes['middle'] = four('middle'), four('leaf')
    return {'root': 'top', 'nodes': nodes}


def node_list(t: str) -> dict[str, Json]:
    """The node list describe_graph's result `t` gives after AS_LIST, its nodes after LISTED left out; {} when it gives
    none that reads."""
    listed = t.partition(AS_LIST + '\n')[2].partition('\n' + LISTED)[0]
    try:
        read: Json = json.loads(listed)
    except ValueError:
        return {}
    return read if isinstance(read, dict) else {}


def printed_ids(line: str) -> dict[str, str] | None:
    """The nodes' ids a part of fx_map_graphs.py printed on its line `ids`, `line` as said() gives it, by name; None
    when it gives none that reads."""
    try:
        read: Json = json.loads(line)
    except ValueError:
        return None
    return {name: i for name, i in read.items() if isinstance(i, str)} if isinstance(read, dict) else None


def nodes_of(fx_map: dict[str, Json]) -> dict[str, Node]:
    """The nodes of the list `fx_map`, by name; {} when it has none."""
    nodes = fx_map.get('nodes')
    return {name: node for name, node in nodes.items() if isinstance(node, dict)} if isinstance(nodes, dict) else {}


def positions(t: str) -> list[str]:
    """Each node describe_graph's result `t` lists after LISTED, by its id, its kind and its position, sorted."""
    return sorted(re.findall(r'^\S+ \S+ @\(-?\d+,-?\d+\)', t.partition('\n%s\n' % LISTED)[2], re.M))


def made_ids(t: str) -> dict[str, str]:
    """set_fx_map's result `t` -> {new name: the id of the node made under it}."""
    line = re.search(r'^made: (.*)$', t, re.M)
    return dict(pair.split(' ') for pair in line.group(1).split(', ')) if line else {}


def renamed(value: Json, ids: dict[str, str]) -> Json:
    """`value`, a list or part of one, each string naming a node by its name in `ids` named by its id instead. A name
    is none of the types' names (quadrant, switch, iterate, dot), which a type's value would take for it."""
    if isinstance(value, dict):
        return {ids.get(k, k): renamed(v, ids) for k, v in value.items()}
    if isinstance(value, list):
        return [renamed(v, ids) for v in value]
    return ids.get(value, value) if isinstance(value, str) else value


def differing(shown: dict[str, Json], expected: Json) -> str:
    """What describe_graph's list `shown` holds that differs from `expected`: its root, and each node either side gives
    otherwise, as JSON; '' when they are the same."""
    if not isinstance(expected, dict):
        return 'expected no list: %s' % json.dumps(expected)
    lists = nodes_of(shown), nodes_of(expected)
    names = sorted({*lists[0], *lists[1]})
    found = [
        '%s: %s, expected %s' % (n, json.dumps(lists[0].get(n)), json.dumps(lists[1].get(n)))
        for n in names
        if lists[0].get(n) != lists[1].get(n)
    ]
    if shown.get('root') != expected.get('root'):
        found.insert(0, 'root %s, expected %s' % (shown.get('root'), expected.get('root')))
    return ' / '.join(found)


# each FX-Map variable as the `variables` part's raw functions show it in a Quadrant's opacity (fx_map_graphs.py,
# shown_read): a float v as the grey (v + 1) / 8, a float2 as red and green
SHOWN = {
    variable: 'float4(%s, 0, 1)' % variable if variable == '$pos' else 'v = (%s + 1) / 8; float4(v, v, v, 1)' % variable
    for variable in READS
}
# the package's function graphs the cells call: one reading $pos, and one sampling at uv
# (check_set_fx_map_builds_functions_reading_each_variable makes them with set_function)
AT_POS, SAMPLED = 'mcp_selftest_fx_at_pos', 'mcp_selftest_fx_sampled'


class Cell(NamedTuple):
    """An FX-Map check_set_fx_map_builds_functions_reading_each_variable reads: its line's label, where its leaf
    draws, its opacity's function, the kind of what that shows (fx_map_graphs.py, shown_read), and what the line must
    say."""

    label: str
    place: Place
    opacity: str
    kind: Kind
    value: str


def cells() -> list[Cell]:
    """The FX-Maps check_set_fx_map_builds_functions_reading_each_variable builds with set_fx_map and reads: each
    variable at each place (READS), $pos read through AT_POS, sample and sample_lum of the FX-Map node's input image,
    and sample in SAMPLED, all at depth 1."""
    return [
        *(
            Cell(
                "%s built by set_fx_map on a Quadrant's opacity %s" % (v, place),
                place,
                SHOWN[v],
                'float2' if v == '$pos' else 'float1',
                ', '.join(values),
            )
            for v, by_place in READS.items()
            for place, values in by_place.items()
        ),
        Cell(
            '$pos read through a function graph, built by set_fx_map at depth 1',
            DEPTH_1,
            'float4(%s(), 0, 1)' % AT_POS,
            'float2',
            ', '.join(QUARTERS),
        ),
        Cell(
            'sample(0, $pos), built by set_fx_map at depth 1',
            DEPTH_1,
            'sample(0, $pos)',
            'float2',
            SAMPLED_AT['sample'],
        ),
        Cell(
            'sample_lum(0, $pos), built by set_fx_map at depth 1',
            DEPTH_1,
            'v = (sample_lum(0, $pos) + 1) / 8; float4(v, v, v, 1)',
            'float1',
            SAMPLED_AT['sample_lum'],
        ),
        Cell(
            'sample(0, uv) in a function graph the opacity calls at $pos, built by set_fx_map at depth 1',
            DEPTH_1,
            '%s($pos)' % SAMPLED,
            'float2',
            SAMPLED_AT['sample'],
        ),
    ]
