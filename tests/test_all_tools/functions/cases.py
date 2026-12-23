"""Functions given to set_function and set_fx_map, each with what it must give at a pixel, computed by Python in another
form: the loops (loops.py), the lists (lists.py), the texts kept with them (kept_texts.py) and the names two functions
share (shared_names.py). compute_what_python_does builds and renders those of one graph, and maps_are_pythons compares
the maps of any graph with Python's values. Each value is from 0 to 1, as the maps hold it in 16 bits."""

import os
from collections.abc import Callable, Mapping, Sequence
from textwrap import dedent
from typing import NamedTuple

from project_constants import Json
from test_all_tools.common import Ctx, Ops, ToolArgs, check, refs, refused, shown_by_output, text
from test_all_tools.functions.results import at

SIZE = 16  # the pixels a side of a graph of such functions
TINT = (0.4, 0.6, 0.8, 1.0)  # its graph input `tint`
COLUMNS = 4  # those of its FX-Map
GREY: dict[str, Json] = {'colorswitch': False, '$format': '16_bits_per_channel'}  # the nodes shown by an output


class Case(NamedTuple):
    """A function: `name` is the identifier of the output showing it, and `value` what it gives at $pos (x, y)."""

    name: str
    label: str
    source: str
    value: Callable[[float, float], float]


class Cases(NamedTuple):
    """The functions of one graph, `graph`: the function graphs the others call, by identifier, each its inputs and its
    source; those of Pixel Processors, whose input image holds x * y; one of a Value Processor and one of a uniform
    colour's outputcolor, where there is no $pos; and that of the opacity of an FX-Map's columns (columns)."""

    graph: str
    functions: Mapping[str, tuple[dict[str, Json], str]]
    pixels: Sequence[Case]
    value: Case
    parameter: Case
    in_fx_map: Case

    def every(self) -> list[Case]:
        return [*self.pixels, self.value, self.parameter, self.in_fx_map]


EACH_ITS_PLACE = 'float2(($number + 0.5) / %d - 0.5, 0)' % COLUMNS


def columns(opacity: str, frameoffset: str = EACH_ITS_PLACE, numberadded: str = '') -> dict[str, Json]:
    """An FX-Map of COLUMNS columns, left to right, the copies of an iterate. `opacity` is a copy's, whose alpha a grey
    FX-Map draws. `frameoffset` is another function giving a copy its place, and `numberadded` one giving COLUMNS."""
    held: dict[str, Json] = {'functions': {'numberadded': numberadded}} if numberadded else {'numberadded': COLUMNS}
    return {
        'root': 'copies',
        'nodes': {
            'copies': {'type': 'iterate', 'repeated': 'column', **held},
            'column': {
                'type': 'quadrant',
                'patterntype': 'square',
                'patternsize': [1 / COLUMNS, 1],
                'functions': {'opacity': opacity, 'frameoffset': frameoffset},
            },
        },
    }


def wrong_maps(folder: str, cases: Sequence[Case]) -> dict[str, str]:
    """Each case's map in `folder`, against what Python computes at every pixel: {output: ''}, or how many pixels differ
    by more than 1e-4 and the first one, or that the map is missing."""
    import numpy as np
    from PIL import Image

    wrong: dict[str, str] = {}
    for name, _, _, value in cases:
        path = os.path.join(folder, name + '.png')
        if not os.path.isfile(path):
            wrong[name] = 'no map'
            continue
        got = np.asarray(Image.open(path)).astype(float) / 65535
        want = np.array([[value(*at(x, y, SIZE)) for x in range(SIZE)] for y in range(SIZE)])
        if got.shape != want.shape:
            wrong[name] = 'its pixels are %s' % (got.shape,)
            continue
        off = np.argwhere(np.abs(got - want) > 1e-4)
        wrong[name] = ''
        if len(off):
            y, x = off[0]
            wrong[name] = '%d pixels differ: at (%d, %d) %.5f, not %.5f' % (len(off), x, y, got[y, x], want[y, x])
    return wrong


def shown_by_outputs(cases: Sequence[Case]) -> Ops:
    """The ops that show each case, its node's ref its name, by an output, as maps_are_pythons reads it."""
    return [op for case in cases for op in shown_by_output(case.name)]


async def maps_are_pythons(ctx: Ctx, graph: str, cases: Sequence[tuple[str, Case]]) -> bool:
    """Checks each case, of the tool that built it, by its map: every pixel is what Python computes, in Designer's own
    maps (export_outputs) and, the package saved and cooked, in sbsrender's (render_sbs). Whether no call was
    refused."""
    c = ctx.c
    exported, rendered = (os.path.join(ctx.scratch, graph, folder) for folder in ('exported', 'rendered'))
    if refused(await c('export_outputs', {'output_dir': exported, 'graph': graph})):
        return False
    wrong = wrong_maps(exported, [case for _, case in cases])
    for tool, case in cases:
        check(tool, '%s: every pixel as Python computes it' % case.label, not wrong[case.name], wrong[case.name])
    sbs = os.path.join(ctx.scratch, graph + '.sbs')
    if refused(await c('save_package', {'graph_or_path': graph, 'save_as': sbs})):
        return False
    if refused(await c('render_sbs', {'sbs_path': sbs, 'output_dir': rendered})):
        return False
    wrong = wrong_maps(rendered, [case for _, case in cases])
    for tool, case in cases:
        check(tool, '%s: cooked and rendered, the same' % case.label, not wrong[case.name], wrong[case.name])
    return True


async def compute_what_python_does(ctx: Ctx, cases: Cases) -> dict[str, str] | None:
    """set_function builds each function of `cases` in a graph of its own: in Pixel Processors, in a Value Processor
    whose value another one shows, and on a uniform colour's outputcolor. set_fx_map builds the one in an FX-Map's
    opacity. Every pixel is what Python computes (maps_are_pythons). The nodes' ids, by case, or None once a call is
    refused."""
    c, graph = ctx.c, {'graph': cases.graph}
    if refused(await c('create_graph', {'name': cases.graph, 'size_log2': 4})):
        return None
    precise: dict[str, Json] = {**GREY, '$format': 'hdr_high_precision'}
    ops: Ops = [
        {'op': 'add', 'definition': 'uniform', 'ref': 'colour'},
        {'op': 'expose', 'node': 'colour', 'param': 'outputcolor', 'input_id': 'tint', 'default': list(TINT)},
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': 'image', 'params': precise},
        {'op': 'add', 'definition': 'fxmaps', 'ref': cases.in_fx_map.name, 'params': GREY},
        {'op': 'add', 'definition': 'uniform', 'ref': cases.parameter.name, 'params': GREY},
        {'op': 'add', 'definition': 'valueprocessor', 'ref': 'vp'},
    ]
    for case in [*cases.pixels, cases.value]:
        ops.append({'op': 'add', 'definition': 'pixelprocessor', 'ref': case.name, 'params': GREY})
        ops.append({'op': 'connect', 'from': 'image', 'to': case.name, 'input': 'input'})
    ops += shown_by_outputs(cases.every())
    added = await c('apply_edits', {'ops': ops, **graph})
    if refused(added):
        return None
    nodes = refs(text(added))
    functions: list[ToolArgs] = [{'expression': '$pos.x * $pos.y', 'node_id': nodes['image']}]
    for name, (inputs, source) in cases.functions.items():
        functions.append({'expression': source, 'function': name, 'inputs': inputs})
    for case in cases.pixels:
        functions.append({'expression': dedent(case.source), 'node_id': nodes[case.name]})
    functions.append({'expression': dedent(cases.value.source), 'node_id': nodes['vp']})
    parameter: ToolArgs = {'node_id': nodes[cases.parameter.name], 'parameter': 'outputcolor'}
    functions.append({'expression': dedent(cases.parameter.source), **parameter})
    for function in functions:
        if refused(await c('set_function', {**function, **graph})):
            return None
    into: Ops = [{'op': 'connect', 'from': nodes['vp'], 'to': nodes[cases.value.name], 'input': '#v'}]
    if refused(await c('apply_edits', {'ops': into, **graph})):
        return None
    if refused(await c('set_function', {'expression': '#v', 'node_id': nodes[cases.value.name], **graph})):
        return None
    fx_map: ToolArgs = {'node_id': nodes[cases.in_fx_map.name], 'fx_map': columns(cases.in_fx_map.source)}
    if refused(await c('set_fx_map', {**fx_map, **graph})):
        return None
    built = [('set_fx_map' if case is cases.in_fx_map else 'set_function', case) for case in cases.every()]
    return nodes if await maps_are_pythons(ctx, cases.graph, built) else None
