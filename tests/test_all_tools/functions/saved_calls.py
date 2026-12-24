"""A call to a function graph of the package, saved: the file must say which function graph it calls (REVIEW.md
HLP-416). These checks of checks.py build and compare the cases with these helpers:
- check_a_call_on_a_parameter_that_held_a_value_is_saved, with set_function and set_fx_map;
- check_a_call_on_an_inheritable_parameter_is_saved, on a `$` parameter, whose inheritance counts too;
- check_a_processors_empty_function_keeps_its_comment, whose call must be saved too;
- check_what_a_call_made_on_a_stored_value_computes_once_opened_again, the Designer fact behind them;
- check_the_text_of_a_lost_call_makes_it_again, in a file that lost its calls.

Each case has a package of its own, as one call saved right brings its package's others right."""

import os
import xml.etree.ElementTree as ET
from typing import cast

from project_constants import Json
from test_all_tools.common import Ctx, Ops, ToolArgs, opened_again, refs, refused, shown_by_output, text
from test_all_tools.functions.cases import GREY, Case, wrong_maps
from test_all_tools.functions.kept_texts import node_list

HALF: ToolArgs = {'expression': '0.5', 'function': 'half'}  # the function graph called
STORED = 0.2  # what the parameter holds before its function
ON_A_BLEND = Case(
    'blend', "a call on a blend's opacitymult, which held a value", 'half()', lambda x, y: 0.5
)  # of white over black
IN_AN_FX_MAP = Case(
    'fx_map', "a call on a quadrant's opacity, which held a value", 'float4(0, 0, 0, half())', lambda x, y: 0.5
)


# ON_A_BLEND's graph: white over black, the blend's opacitymult STORED
BLEND: Ops = [
    {'op': 'add', 'definition': 'uniform', 'ref': 'white', 'params': {**GREY, 'outputcolor': [1, 1, 1, 1]}},
    {'op': 'add', 'definition': 'uniform', 'ref': 'black', 'params': {**GREY, 'outputcolor': [0, 0, 0, 1]}},
    {'op': 'add', 'definition': 'blend', 'ref': ON_A_BLEND.name, 'params': {'opacitymult': STORED}},
    {'op': 'connect', 'from': 'white', 'to': ON_A_BLEND.name, 'input': 'source'},
    {'op': 'connect', 'from': 'black', 'to': ON_A_BLEND.name, 'input': 'destination'},
    *shown_by_output(ON_A_BLEND.name),
]
# IN_AN_FX_MAP's graph, its FX-Map still empty
FX_MAP: Ops = [
    {'op': 'add', 'definition': 'fxmaps', 'ref': IN_AN_FX_MAP.name, 'params': GREY},
    *shown_by_output(IN_AN_FX_MAP.name),
]


async def package_with(ctx: Ctx, graph: str, ops: Ops, called: ToolArgs = HALF) -> dict[str, str] | None:
    """A new package: its graph `graph` holding `ops`, and the function graph `called`, set_function's arguments. The
    nodes' ids by ref, or None once a call is refused."""
    c = ctx.c
    if refused(await c('create_graph', {'name': graph, 'size_log2': 4})):
        return None
    added = await c('apply_edits', {'ops': ops, 'graph': graph})
    if refused(added) or refused(await c('set_function', {**called, 'graph': graph})):
        return None
    return refs(text(added))


async def a_call_in_an_fx_map(ctx: Ctx, where: ToolArgs) -> bool:
    """Gives the FX-Map `where`, set_fx_map's node_id and graph, one square of an opacity STORED, then IN_AN_FX_MAP's
    function on that quadrant. Whether no call was refused."""
    c = ctx.c
    square: dict[str, Json] = {'type': 'quadrant', 'patterntype': 'square', 'patternsize': [1, 1]}
    stored: Json = {**square, 'opacity': [STORED, STORED, STORED, STORED]}
    if refused(await c('set_fx_map', {**where, 'fx_map': {'root': 'square', 'nodes': {'square': stored}}})):
        return False
    root = node_list(text(await c('describe_graph', where)))['root']  # the quadrant kept, by its id
    called: Json = {**square, 'functions': {'opacity': IN_AN_FX_MAP.source}}
    return not refused(await c('set_fx_map', {**where, 'fx_map': {'root': root, 'nodes': {str(root): called}}}))


async def saved_and_opened_again(ctx: Ctx, graph: str, lost: bool = False) -> str:
    """Saves the package of `graph`, closes it and opens it again: '', or a refused call's text. With `lost`, the file
    opened has lost its calls of the package's function graphs."""
    sbs = os.path.join(ctx.scratch, graph + '.sbs')
    if refused(r := await ctx.c('save_package', {'graph_or_path': graph, 'save_as': sbs})):
        return text(r)
    if lost:
        lose_calls(sbs)
    return await opened_again(ctx.c, sbs)


def lose_calls(sbs: str) -> None:
    """Takes the package saved in `sbs` out of its own dependencies there, as Designer leaves it out of a file whose
    calls it loses (REVIEW.md HLP-439)."""
    tree = ET.parse(sbs)
    dependencies = cast(ET.Element, tree.find('dependencies'))
    for own in dependencies.findall('dependency/filename[@v="?himself"]/..'):
        dependencies.remove(own)
    tree.write(sbs, encoding='UTF-8', xml_declaration=True)


async def map_computed(ctx: Ctx, graph: str, folder: str, case: Case, again: bool = False) -> str:
    """How the map of `case` that Designer computes differs from Python's, '' for not at all (wrong_maps). With `again`,
    once the package is saved, closed and opened again."""
    if again and (said := await saved_and_opened_again(ctx, graph)):
        return said
    maps = os.path.join(ctx.scratch, graph, folder)
    r = await ctx.c('export_outputs', {'output_dir': maps, 'graph': graph})
    return text(r) if refused(r) else wrong_maps(maps, [case])[case.name]
