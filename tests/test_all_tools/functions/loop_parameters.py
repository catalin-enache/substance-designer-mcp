"""Where a loop's value and an input value's are lost (REVIEW.md SRV-416, SRV-420):
- check_where_a_loop_gives_no_value measures each enum, int and bool parameter of the atomic nodes, and the FLOATS, in
  Designer and rendered, and set_function refuses both on those that lose them. Each is shown by a scene of SCENES,
  whose two values must give two pictures. The others are NOT_MEASURED;
- check_a_function_graph_given_a_loop_names_where_it_is_lost;
- check_a_loop_made_by_hand_is_known, by its while node, as its variables may have any name (REVIEW.md SRV-417);
- check_a_text_loses_a_loops_value, a text node's `text`, a string."""

import json
import os
import re
from collections.abc import Sequence
from itertools import batched
from textwrap import dedent
from typing import NamedTuple

from function_compiler import Kind, Resource, compile_expression
from project_constants import Json
from test_all_tools.common import (
    Ctx,
    Ops,
    ToolArgs,
    call_failed,
    check,
    designer_script,
    exported_and_rendered,
    refs,
    refused,
    shown_by_output,
    text,
)
from test_all_tools.functions.cases import GREY
from test_all_tools.functions.results import OPACITY

A_GRAPH = 6  # the parameters measured in one graph: adding nodes got slower with those it held
NO_VALUE = "a loop's value is lost there"  # in set_function's refusal
NO_INPUT_VALUE = 'reads #m, and an input value is lost there'
type Given = bool | int | float | tuple[int, int] | tuple[float, float, float, float]
BOTH: Sequence[Given] = (True, False)
PRECISE: dict[str, Json] = {'$format': 'hdr_high_precision'}
PRECISE_GREY: dict[str, Json] = {**GREY, **PRECISE}
NOTHING: dict[str, str] = {}


class Scene(NamedTuple):
    """What shows a parameter: a node of `definition` with the parameters `held`, its inputs fed by those of INPUTS, and
    two values of the parameter, which give two pictures. A Pixel Processor's is the function `perpixel`."""

    definition: str
    values: Sequence[Given]
    fed: dict[str, str] = NOTHING
    held: dict[str, Json] = PRECISE
    perpixel: str = ''


# the images fed, each by a Pixel Processor's function: a grey one's gives a float
INPUTS = {
    'noise': 'rand(1)',
    'ramp': '$pos.x * 0.7 + $pos.y * 0.2',
    'across': '$pos.x',
    'wide': '$pos.x * 2 - 0.5',
    'dot': '1.0 if length($pos - float2(0.5, 0.5)) < 0.1 else 0.0',
    'fore': 'float4($pos.x, 0.25, 0.75, 0.5)',
    'back': 'float4(0.1, $pos.y, 0.3, 0.8)',
    'speckled': 'float4(rand(1), rand(1), rand(1), rand(1))',
}
BLENDED = {'source': 'fore', 'destination': 'back'}
SHUFFLED = {'input1': 'fore', 'input2': 'back'}
STEPS: dict[str, Json] = {**PRECISE, 'gradientrgba': [[0, [0, 0, 0]], [0.6, [1, 0.5, 0]], [1, [0.2, 1, 1]]]}
BENT: dict[str, Json] = {**PRECISE, 'curveluminance': [[0, 0.1], [0.4, 0.9], [1, 0.3]]}
FAR: dict[str, Json] = {**PRECISE, 'distance': 16}
NARROWED: dict[str, Json] = {
    **PRECISE,
    'levelinlow': [0.25] * 4,
    'levelinhigh': [0.75] * 4,
    'levelouthigh': [0.5] * 4,
}
RESIZED: dict[str, Json] = {**PRECISE, 'resizemode': 1}
LINES: dict[str, Json] = {**PRECISE, 'text': 'A\nBBB', 'fontsize': 0.3}
RED, BLUE = (0.9, 0.2, 0.1, 1.0), (0.1, 0.4, 0.8, 0.5)
SCENES = {
    '$format': Scene('uniform', (0, 1), held={}),
    '$outputsize': Scene('pixelprocessor', ((3, 3), (4, 4)), held=PRECISE_GREY, perpixel='$pos.x'),
    '$tiling': Scene(
        'transformation', (1, 2), {'input1': 'ramp'}, {**PRECISE, 'offset': [0.25, 0.25], 'matrix22': [2, 0, 0, 2]}
    ),
    '$pixelratio': Scene('pixelprocessor', (1, 0), held=PRECISE_GREY, perpixel='float($pixelratio) * 0.5 + 0.1'),
    '$randomseed': Scene('pixelprocessor', (2, 5), held=PRECISE_GREY, perpixel='rand(1)'),
    'bitmap.paddingcolor': Scene('bitmap', (RED, BLUE), held=RESIZED),
    'bitmap.resizealignment': Scene('bitmap', (1, 0), held=RESIZED),
    'bitmap.resizemethod': Scene('bitmap', (1, 0), held=RESIZED),
    'bitmap.resizemode': Scene('bitmap', (1, 2)),
    'blend.alphablending': Scene('blend', BOTH, BLENDED),
    'blend.blendingmode': Scene('blend', (2, 5), BLENDED),
    'blend.colorblending': Scene('blend', (1, 2), BLENDED),
    'blend.maskrectangle': Scene('blend', ((0.25, 0.75, 0.0, 1.0), (0.0, 1.0, 0.25, 0.5)), BLENDED),
    'curve.addressingrepeat': Scene('curve', BOTH, {'input1': 'wide'}, BENT),
    'directionalwarp.warpfilter': Scene('directionalwarp', BOTH, {'input1': 'noise', 'inputintensity': 'ramp'}),
    'distance.combinedistance': Scene('distance', BOTH, {'mask': 'dot', 'source': 'fore'}, FAR),
    'distance.distancemode': Scene('distance', (1, 2), {'mask': 'dot'}, FAR),
    'dyngradient.addressingrepeat': Scene('dyngradient', BOTH, {'input1': 'wide', 'input2': 'fore'}),
    'dyngradient.uvselector': Scene('dyngradient', (1, 0), {'input1': 'ramp', 'input2': 'ramp'}),
    'gradient.addressingrepeat': Scene('gradient', BOTH, {'input1': 'wide'}, STEPS),
    'gradient.interpmode': Scene('gradient', (1, 3), {'input1': 'ramp'}, STEPS),
    'gradient.smoothness': Scene('gradient', (0.1, 0.9), {'input1': 'ramp'}, {**STEPS, 'interpmode': 2}),
    'grayscaleconversion.alphamult': Scene(
        'grayscaleconversion', BOTH, {'input1': 'fore'}, {**PRECISE, 'mattelevel': 0.2}
    ),
    'levels.clampinterm': Scene('levels', BOTH, {'input1': 'across'}, NARROWED),
    'normal.input2alpha': Scene('normal', BOTH, {'input1': 'ramp'}),
    'normal.inversedy': Scene('normal', BOTH, {'input1': 'ramp'}),
    'sharpen.punchthrough': Scene('sharpen', BOTH, {'input1': 'speckled'}),
    'shuffle.channelalpha': Scene('shuffle', (2, 5), SHUFFLED),
    'shuffle.channelblue': Scene('shuffle', (3, 5), SHUFFLED),
    'shuffle.channelgreen': Scene('shuffle', (2, 5), SHUFFLED),
    'shuffle.channelred': Scene('shuffle', (2, 5), SHUFFLED),
    'text.alignment': Scene('text', (2, 0), held=LINES),
    'transformation.filtering': Scene(
        'transformation', (1, 0), {'input1': 'noise'}, {**PRECISE, 'offset': [0.015625, 0]}
    ),
    'transformation.manualmiplevel': Scene('transformation', (1, 2), {'input1': 'noise'}, {**PRECISE, 'mipmapmode': 1}),
    'transformation.mipmapmode': Scene('transformation', (1, 0), {'input1': 'noise'}, {**PRECISE, 'manualmiplevel': 2}),
    'warp.warpfilter': Scene('warp', BOTH, {'input1': 'noise', 'inputgradient': 'ramp'}),
    # Designer ignores a function on colorswitch, and the tools refuse one there. The first value is the default
    'bitmap.colorswitch': Scene('bitmap', BOTH),
    'distance.colorswitch': Scene('distance', (False, True), {'mask': 'dot'}, FAR),
    'fxmaps.colorswitch': Scene('fxmaps', BOTH),
    'gradient.colorswitch': Scene('gradient', BOTH, {'input1': 'ramp'}, STEPS),
    'pixelprocessor.colorswitch': Scene('pixelprocessor', BOTH, perpixel='$pos.x'),
    'svg.colorswitch': Scene('svg', BOTH),
    'text.colorswitch': Scene('text', (False, True), held=LINES),
    'uniform.colorswitch': Scene('uniform', BOTH),
}
NOT_MEASURED = {
    'curve.exposecurve': 'making a function on it crashed Designer 16.1, so the tools refuse to (graph_inputs.py)',
    'fxmaps.culling': 'no scene tried gave two pictures',
    'valueprocessor.function': "the Value Processor's own function, where a loop computes (loops.py)",
}
# the float parameters that lose them, of 42 float and colour ones (a probe, not a check)
FLOATS = {'bitmap.paddingcolor', 'blend.maskrectangle', 'gradient.smoothness'}
# how a function gives the value: a sum, a loop, a function graph's loop, an input value a Value Processor's sum feeds
KINDS = ('plain', 'loop', 'called', 'value')
# what set_function refuses on a parameter where each is lost: how messages name it, the refusal, and the KINDS that show
# it. Where a loop's value is lost, the right picture came in some runs, in Designer and rendered: it arrives only if
# each of its KINDS does in both, and never on LUCKY, where 0 to 3 of these four did in each of 10 runs
LOSABLE = {
    'loop': ('a loop', NO_VALUE, {'loop', 'called'}),
    'value': ('an input value', NO_INPUT_VALUE, {'value'}),
}
LUCKY = 'dyngradient.uvselector'
# the functions, each on a node by its id, built with the helpers' own set_function: the tool refuses some of them. The
# helpers refuse one on colorswitch: it is made as they make the others. The package's function graphs, which no build
# changes, are read once: each build reads them all, most of its time
BUILD = dedent("""
    g = find_graph(%r)
    read = _functions_read(g.getPackage())
    _functions_read = lambda pkg: read
    for node_id, pid, function in %r:
        node, prop, target = _target_of(g, node_id, pid)
        if pid == 'colorswitch':
            made = partial(node.newPropertyGraph, prop, 'SDSBSFunctionGraph')
            _built_beside(made, function, _package_functions(g.getPackage()), lambda added: None)
        else:
            set_function(g, target, function)
""")
# a text draws nothing without a font: one of Designer's own, linked, on the nodes given
FONT = dedent("""
    import os
    from sd.api.sdapplication import SDApplicationPath
    from sd.api.sdresource import EmbedMethod
    from sd.api.sdresourcefont import SDResourceFont
    from sd.api.sdvaluestring import SDValueString
    g = find_graph(%r)
    app = sd.getContext().getSDApplication()
    path = os.path.join(app.getPath(SDApplicationPath.DefaultResourcesDir), 'packages', 'resources', 'cour.ttf')
    font = SDResourceFont.sNewFromFile(g.getPackage(), path, EmbedMethod.Linked)
    for node_id in %r:
        _node(g, node_id).setInputPropertyValueFromId('fontdata', SDValueString.sNew(font.getUrl()))
""")
# gives plain names to the variables of a function graph's loop, `n` for `n.1.<hash>`, as a loop made by hand may have
RENAME = dedent("""
    from sd.api.sdvaluestring import SDValueString
    for n in _nodes(_package_functions(find_graph(%r).getPackage())[%r]):
        if _definition_id(n) == 'sbs::function::set' or _definition_id(n).startswith('sbs::function::get_'):
            name = n.getInputPropertyValueFromId('__constant__').get()
            plain = name.split('.')[0]
            n.setInputPropertyValueFromId('__constant__', SDValueString.sNew(plain))
            print('RENAMED %%s to %%s' %% (name, plain))
""")
# a loop that starts a name `n` and adds to it, then the function's result
LOOP = dedent("""\
    n = %s
    for i in range(%d):
        n = n + %s
    %s""")
# a loop that carries a value picked before it, and gives it the one it returns
CARRIED = dedent("""\
    s = %s
    for i in range(2):
        s = %s
    s""")
# a text node's two texts, the graph inputs `one` and `two`, and the functions giving the first, then the second: a sum
# picks it, a list's item, a loop carries it, a loop's count picks it, and an input value of 2
TEXTS = ('A', 'BBB')
ON_TEXT = {
    'plain': ('one if int(1) + int(1) > 1 else two', 'one if int(1) + int(1) > 2 else two'),
    'item': tuple('texts = [one, two]\ntexts[int($time) + %d]' % i for i in (0, 1)),
    'called': ('pick(one, two, int(2))', 'pick(one, two, int(1))'),
    'loop': (CARRIED % ('two', 'one'), CARRIED % ('one', 'two')),
    'picked': tuple(LOOP % (0, 2, 1, 'one if n > %d else two' % count) for count in (1, 2)),
    'value': ('one if #m > 1 else two', 'one if #m > 2 else two'),
}
# the function graph that `called` calls, and its expression
PICK = Resource({'a': 'string', 'b': 'string', 'k': 'int'}, 'string', ())
PICKS = 'a if k > 1 else b'


async def check_where_a_loop_gives_no_value(ctx: Ctx) -> None:
    """Each parameter of SCENES, given its two values by a function: a sum, a loop, a call to a function graph holding
    that loop, and an input value. A value arrives when the picture is that of the value held, for both, in Designer and
    rendered from the saved file. The sum's arrives everywhere but on colorswitch, where the default comes back whatever
    the function gives. set_function builds a loop where its value arrives, the call's too, and refuses it elsewhere,
    and so with an input value. Every enum, int and bool parameter Designer lists is in SCENES or NOT_MEASURED."""
    c = ctx.c
    t = text(await designer_script(c, 'functions/whole_parameters'))
    found = re.search(r'^PARAMETERS=(.*)$', t, re.M)
    listed = set(json.loads(found.group(1))) if found else set()
    known = {*SCENES, *NOT_MEASURED} - FLOATS
    whole = 'every enum, int and bool parameter of the atomic nodes is measured, or listed as not'
    check('designer facts', whole, listed == known, 'not known: %s; gone: %s' % (listed - known, known - listed))
    for n, names in enumerate(batched(SCENES, A_GRAPH, strict=False)):
        await check_a_loop_on_each_parameter(
            ctx, 'mcp_selftest_loop_parameters_%d' % n, {name: SCENES[name] for name in names}
        )


async def check_a_function_graph_given_a_loop_names_where_it_is_lost(ctx: Ctx) -> None:
    """A blend's blendingmode and opacitymult each call a function graph, which is then given a loop: set_function names
    the blendingmode, where the loop's value is lost, and not the opacitymult. The same call is refused on the first,
    then, and built on the second. A quadrant's blendingmode in an FX-Map, whose function calls the first function graph
    through another, is named too."""
    c, graph = ctx.c, {'graph': 'mcp_selftest_loop_callers'}
    if refused(await c('create_graph', {'name': graph['graph'], 'size_log2': 4})):
        return
    ops: Ops = [{'op': 'add', 'definition': d, 'ref': d} for d in ('blend', 'fxmaps')]
    added = await c('apply_edits', {'ops': ops, **graph})
    if refused(added):
        return
    blend, fx_map = (refs(text(added))[d] for d in ('blend', 'fxmaps'))
    for function, expression in (('mode', 'int(2)'), ('through', 'mode()')):
        if refused(await c('set_function', {'expression': expression, 'function': function, **graph})):
            return
    quadrant: ToolArgs = {'type': 'quadrant', 'functions': {'blendingmode': 'through()'}}
    given: ToolArgs = {'node_id': fx_map, 'fx_map': {'root': 'square', 'nodes': {'square': quadrant}}, **graph}
    if refused(await c('set_fx_map', given)):
        return
    # `shown`: the parameter as a line names it, with the label Designer shows (REVIEW.md TST-1530)
    for parameter, shown, function, before, loop, lost in (
        ('blendingmode', 'blendingmode', 'mode', 'int(2)', LOOP % (0, 2, 1, 'n'), True),
        ('opacitymult', OPACITY, 'opacity', '0.5', LOOP % (0.0, 2, 0.25, 'n'), False),
    ):
        call: ToolArgs = {'expression': function + '()', 'node_id': blend, 'parameter': parameter, **graph}
        if refused(await c('set_function', {'expression': before, 'function': function, **graph})):
            return
        if refused(await c('set_function', call)):
            return
        t = text(await c('set_function', {'expression': loop, 'function': function, **graph}))
        named = '%s.%s calls %s: ' % (blend, shown, function) in t and NO_VALUE in t
        said = "a function graph given a loop %s a blend's %s calling it" % (
            'names' if lost else "doesn't name",
            parameter,
        )
        check('set_function', said, 'built' in t and named == lost, t)
        if lost:
            in_fx_map = re.search(r'/%s/\w+\.blendingmode calls mode: .*%s' % (fx_map, NO_VALUE), t) is not None
            check('set_function', "it names an FX-Map's quadrant calling it through another", in_fx_map, t)
        r = await c('set_function', call)
        ok = call_failed(r) and NO_VALUE in text(r) if lost else not call_failed(r)
        check('set_function', 'a call to it is %s there' % ('refused' if lost else 'built'), ok, text(r))


async def check_a_loop_made_by_hand_is_known(ctx: Ctx) -> None:
    """The function graph `steps` holds a loop whose variables have plain names (RENAME). set_function and set_fx_map
    refuse a call of it on a blendingmode, a blend's and a quadrant's. Another function graph given a call of it names
    the blendingmode calling that one."""
    c, name = ctx.c, 'mcp_selftest_loop_by_hand'
    graph = {'graph': name}
    if refused(await c('create_graph', {'name': name, 'size_log2': 4})):
        return
    ops: Ops = [{'op': 'add', 'definition': d, 'ref': d} for d in ('blend', 'fxmaps')]
    added = await c('apply_edits', {'ops': ops, **graph})
    if refused(added):
        return
    nodes = refs(text(added))
    on_blend: ToolArgs = {'node_id': nodes['blend'], 'parameter': 'blendingmode', **graph}
    for function, expression in (('steps', LOOP % (0, 2, 1, 'n')), ('mode', 'int(2)')):
        if refused(await c('set_function', {'expression': expression, 'function': function, **graph})):
            return
    if refused(await c('set_function', {'expression': 'mode()', **on_blend})):
        return
    renamed = text(await c('execute_designer_code', {'code': ctx.helper_source + RENAME % (name, 'steps')}))
    check('designer facts', "a loop's variables take plain names", 'to n\n' in renamed and 'to i\n' in renamed, renamed)
    t = text(await c('set_function', {'expression': 'steps()', 'function': 'mode', **graph}))
    named = '%s.blendingmode calls mode: ' % nodes['blend'] in t and NO_VALUE in t
    check('set_function', 'a function graph given a call of such a loop names a blendingmode calling it', named, t)
    r = await c('set_function', {'expression': 'steps()', **on_blend})
    check('set_function', "a call of it is refused on a blend's", call_failed(r) and NO_VALUE in text(r), text(r))
    quadrant: ToolArgs = {'type': 'quadrant', 'functions': {'blendingmode': 'steps()'}}
    given: ToolArgs = {'node_id': nodes['fxmaps'], 'fx_map': {'root': 'square', 'nodes': {'square': quadrant}}}
    r = await c('set_fx_map', {**given, **graph})
    check('set_fx_map', "a call of it is refused on a quadrant's", call_failed(r) and NO_VALUE in text(r), text(r))


async def check_a_text_loses_a_loops_value(ctx: Ctx) -> None:
    """A text node's `text` given each of its two texts by the functions of ON_TEXT, against one bound to each graph
    input. A sum's choice, a list's item and what a function graph gives arrive, in Designer and rendered from the saved
    file. A loop that carries the text or picks it loses it, and so does an input value: set_function refuses both, and
    builds the others."""
    c, name, parameter = ctx.c, 'mcp_selftest_loop_text', 'text.text'
    graph = {'graph': name}
    if refused(await c('create_graph', {'name': name, 'size_log2': 5})):
        return
    ops: Ops = [{'op': 'add', 'definition': 'valueprocessor', 'ref': 'two'}]
    for kind in ('held', *ON_TEXT):
        for i, input_id in enumerate(('one', 'two')):
            ref = _output(parameter, kind, i)
            ops.append({'op': 'add', 'definition': 'text', 'ref': ref, 'params': {**LINES, 'text': TEXTS[i]}})
            if kind == 'held':
                ops.append({'op': 'expose', 'node': ref, 'param': 'text', 'input_id': input_id})
            ops += shown_by_output(ref)
    added = await c('apply_edits', {'ops': ops, **graph})
    if refused(added):
        return
    nodes = refs(text(added))
    if refused(await c('set_function', {'expression': 'int(1) + int(1)', 'node_id': nodes['two'], **graph})):
        return
    pick: ToolArgs = {'function': 'pick', 'inputs': PICK.inputs, 'expression': PICKS, **graph}
    if refused(await c('set_function', pick)):
        return
    values = [nodes[_output(parameter, 'value', i)] for i in (0, 1)]
    into: Ops = [{'op': 'connect', 'from': nodes['two'], 'to': node, 'input': '#m'} for node in values]
    if refused(await c('apply_edits', {'ops': into, **graph})):
        return
    inputs = {'one': 'string', 'two': 'string', '#m': 'int'}
    given = [
        (nodes[_output(parameter, kind, i)], 'text', compile_expression(e, inputs, {'pick': PICK}, kind='parameter'))
        for kind, expressions in ON_TEXT.items()
        for i, e in enumerate(expressions)
    ]
    texts = [node for ref, node in nodes.items() if ref.startswith('text_')]
    if refused(
        await c('execute_designer_code', {'code': ctx.helper_source + FONT % (name, texts) + BUILD % (name, given)})
    ):
        return
    folders = await exported_and_rendered(ctx, name)
    if folders is None:
        return
    arriving = [_arriving(folder, parameter, False, tuple(ON_TEXT)) for folder in folders]
    said = 'in Designer: %s; rendered: %s' % tuple(arriving)
    only = arriving == [{'plain', 'item', 'called'}] * 2
    check(
        'designer facts',
        "text.text: a sum's choice, a list's item and a call's string arrive, a loop's and an input value's don't",
        only,
        said,
    )
    for kind, (expression, _) in ON_TEXT.items():
        call: ToolArgs = {'expression': expression, 'node_id': values[0], 'parameter': 'text', **graph}
        r = await c('set_function', call)
        why = {'loop': NO_VALUE, 'picked': NO_VALUE, 'value': NO_INPUT_VALUE}.get(kind)
        ok = call_failed(r) and why in text(r) if why else not call_failed(r)
        check('set_function', '%s: %s is %s' % (parameter, kind, 'refused' if why else 'built'), ok, text(r))


async def check_a_loop_on_each_parameter(ctx: Ctx, name: str, scenes: dict[str, Scene]) -> None:
    """check_where_a_loop_gives_no_value, on the parameters of `scenes`, in a graph of their own, `name`."""
    c, graph = ctx.c, {'graph': name}
    if refused(await c('create_graph', {'name': name, 'size_log2': 5})):
        return
    values = {_name(v): v for scene in scenes.values() for v in scene.values}
    sources: Ops = [{'op': 'add', 'definition': 'valueprocessor', 'ref': name} for name in values]
    added = await c('apply_edits', {'ops': sources, **graph})
    if refused(added):
        return
    fed, called, types = refs(text(added)), dict[str, Resource](), dict[str, str]()
    for value_name, value in values.items():
        loop = _expression('loop', value)
        if refused(await c('set_function', {'expression': loop, 'function': value_name, **graph})):
            return
        types[value_name] = compile_expression(loop, {})['type']
        called[value_name] = Resource({}, types[value_name], ())
    # in one call, not one of set_function each
    sums = [(fed[n], None, compile_expression(_expression('plain', v), {}, kind='function')) for n, v in values.items()]
    if refused(await c('execute_designer_code', {'code': ctx.helper_source + BUILD % (name, sums)})):
        return
    ops, functions = _shown(scenes, _picture(os.path.join(ctx.scratch, 'loop_parameters.png')), fed)
    added = await c('apply_edits', {'ops': ops, **graph})
    if refused(added):
        return
    nodes = refs(text(added))
    texts = [nodes[ref] for ref in nodes if ref.startswith('text_')]
    given = [
        (nodes[ref], pid, compile_expression(e, {'#m': types[value_name]} if value_name else {}, called, kind=kind))
        for ref, pid, kind, e, value_name in functions
    ]
    code = ctx.helper_source + (FONT % (name, texts) if texts else '') + BUILD % (name, given)
    if refused(await c('execute_designer_code', {'code': code, 'timeout_s': 600})):
        return
    folders = await exported_and_rendered(ctx, name)
    if folders is None:
        return
    for parameter, scene in scenes.items():
        ignored = parameter.endswith('.colorswitch')  # the default then shows for both values
        shown, cooked = (_arriving(folder, parameter, ignored) for folder in folders)
        said = 'in Designer: %s; rendered: %s' % (shown, cooked)
        if isinstance(shown, str) or isinstance(cooked, str):
            check('designer facts', parameter + ": a function's value is told", False, said)
            continue
        if ignored:
            comes_back = shown == cooked == set(KINDS)
            check('designer facts', parameter + ': a function is ignored, and the default comes back', comes_back, said)
            continue
        lost = {kind: what for kind, (what, _, shown_by) in LOSABLE.items() if not shown_by <= shown & cooked}
        if parameter == LUCKY:
            lost = {'loop': LOSABLE['loop'][0], **lost}
        outcome = 'arrives, but %s' % ' and '.join(what + "'s is lost" for what in lost.values()) if lost else 'arrives'
        check('designer facts', "%s: a sum's value %s" % (parameter, outcome), 'plain' in shown & cooked, said)
        on: ToolArgs = {'node_id': nodes[_output(parameter, 'value', 0)], 'parameter': _id(parameter)}
        for kind, (what, why, _) in LOSABLE.items():
            r = await c('set_function', {'expression': _expression(kind, scene.values[0]), **on, **graph})
            ok = call_failed(r) and why in text(r) if kind in lost else not call_failed(r)
            done = 'refused' if kind in lost else 'built'
            check('set_function', '%s: %s is %s' % (parameter, what, done), ok, text(r))


def _shown(
    scenes: dict[str, Scene], picture: str, fed: dict[str, str]
) -> tuple[Ops, list[tuple[str, str, Kind, str, str]]]:
    """The ops that make each scene's node, at each value, held and given by each of KINDS, each shown by an output
    (_output) whose name is the node's ref, a bitmap's image being `picture`. `fed` gives the Value Processors, by the
    name of the value each gives (_name). Then the functions to build: each one's node's ref, its parameter, its kind,
    its expression, and the name of the value its `#m` holds, '' without one."""
    used = {fed for scene in scenes.values() for fed in scene.fed.values()}
    inputs = {i: e for i, e in INPUTS.items() if i in used}
    ops: Ops = [
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': i, 'params': PRECISE if 'float4' in e else PRECISE_GREY}
        for i, e in inputs.items()
    ]
    functions: list[tuple[str, str, Kind, str, str]] = [(i, 'perpixel', 'perpixel', e, '') for i, e in inputs.items()]
    for shown, scene in scenes.items():
        for i, value in enumerate(scene.values):
            for kind in ('held', *KINDS):
                ref, held = _output(shown, kind, i), dict(scene.held)
                if kind == 'held':
                    held[_id(shown)] = [*value] if isinstance(value, tuple) else value
                else:
                    source = _name(value) if kind == 'value' else ''
                    functions.append((ref, _id(shown), 'parameter', _expression(kind, value), source))
                if scene.perpixel:
                    functions.append((ref, 'perpixel', 'perpixel', scene.perpixel, ''))
                if scene.definition == 'bitmap':  # which has a size of its own
                    ops.append({'op': 'bitmap', 'path': picture, 'ref': ref})
                    ops.append({'op': 'set', 'node': ref, 'params': {**held, '$outputsize': [5, 5]}})
                else:
                    ops.append({'op': 'add', 'definition': scene.definition, 'ref': ref, 'params': held})
                ops += [{'op': 'connect', 'from': s, 'to': ref, 'input': into} for into, s in scene.fed.items()]
                if kind == 'value':
                    ops.append({'op': 'connect', 'from': fed[_name(value)], 'to': ref, 'input': '#m'})
                ops += shown_by_output(ref)
    return ops, functions


def _id(name: str) -> str:
    """Designer's id of the parameter `name`, a key of SCENES."""
    return name.split('.')[-1]


def _output(name: str, kind: str, i: int) -> str:
    """The identifier of the output showing the parameter `name` given its value `i` by `kind`."""
    return '%s_%s_%d' % (name.strip('$').replace('.', '_'), kind, i)


def _name(value: Given) -> str:
    """The identifier of the function graph whose loop gives `value`, and the ref of the Value Processor giving it."""
    return 'gives_' + re.sub(r'\W', '', str(value).lower())


def _expression(kind: str, value: Given) -> str:
    """The function giving `value` by `kind`, one of KINDS."""
    if kind == 'called':
        return _name(value) + '()'
    if kind == 'value':
        return '#m'
    if isinstance(value, bool):
        count = 1 if value else 5
        return 'int(2) > %d' % count if kind == 'plain' else LOOP % (0, 2, 1, 'n > %d' % count)
    if isinstance(value, float):
        return '%r + 0.0' % value if kind == 'plain' else LOOP % (0.0, 2, '%r * 0.5' % value, 'n')
    if isinstance(value, tuple) and len(value) == 4:
        color = 'float4%r' % (value,)
        return color + ' * 1.0' if kind == 'plain' else LOOP % (color + ' * 0.0', 2, color + ' * 0.5', 'n')
    if isinstance(value, tuple):
        size = 'int2(%d, %d) + int2(0, 0)' % (value[0], value[1])
        return size if kind == 'plain' else LOOP % ('int2(0, 0)', value[0], 'int2(1, 1)', 'n')
    return 'int(%d) + int(0)' % value if kind == 'plain' else LOOP % (0, value, 1, 'n')


def _picture(path: str) -> str:
    """A picture written to `path`, twice as wide as high, for the bitmap nodes to fit in a square."""
    from PIL import Image

    image = Image.new('RGB', (16, 8))
    image.putdata([(x * 16, y * 30, 255 * ((x + y) % 2)) for y in range(8) for x in range(16)])
    image.save(path)
    return path


def _arriving(folder: str, name: str, ignored: bool, kinds: Sequence[str] = KINDS) -> set[str] | str:
    """The `kinds` whose function gives the parameter `name` both its values, by its maps in `folder`; or why that can't
    be told. With `ignored`, those whose function leaves it at the first of them, whichever it gives."""
    import cv2
    import numpy as np

    maps = {
        (kind, i): cv2.imread(os.path.join(folder, _output(name, kind, i) + '.png'), cv2.IMREAD_UNCHANGED)
        for kind in ('held', *kinds)
        for i in (0, 1)
    }

    def same(a: tuple[str, int], b: tuple[str, int]) -> bool:
        x, y = maps[a], maps[b]
        if x is None or y is None or x.shape != y.shape or x.dtype != y.dtype:
            return False
        return bool(np.abs(x.astype(float) - y.astype(float)).max() <= 1e-4 * (255 if x.dtype == np.uint8 else 65535))

    if any(m is None for m in maps.values()):
        return 'a map is missing'
    if same(('held', 0), ('held', 1)):
        return 'its two values give one picture'
    return {kind for kind in kinds if all(same((kind, i), ('held', 0 if ignored else i)) for i in (0, 1))}
