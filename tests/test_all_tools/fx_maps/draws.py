"""What rand(max) draws in an Iterate's copies, what a seed's function gives, with the warnings on it, and the unit of
patternrotation (GUIDE.md, FX-Map node lists): "designer facts" on FX-Maps that set_fx_map builds, their pixels read with node_stats.
The squares of one FX-Map are drawn in a chain of Iterates, each in a cell of its own, 8 px wide."""

import re
import struct
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations
from typing import Literal, NamedTuple, Self

from project_constants import Json
from test_all_tools.common import Ctx, check, near, pixel_values, refs, refused, text
from test_all_tools.fx_maps.preparations import DRAWS_GRAPH

F = 'designer facts'
GREY: dict[str, Json] = {'colorswitch': False, '$format': 'hdr_high_precision'}
type Nodes = dict[str, dict[str, Json]]
type Draws = list[float]  # what the squares of a row draw, from left to right
type On = Literal['quadrant', 'switch', 'iterate']  # the node whose parameters are given


def bits(number: float) -> int:
    """The int whose bits are those of the 32-bit float `number`."""
    whole: int = struct.unpack('<i', struct.pack('<f', number))[0]
    return whole


def seeded(seed: Json) -> dict[str, Json]:
    """A node's own seed alone: `seed`, or the function of that text."""
    return {'randominherited': False, 'randomseed': seed}


def drawn(given: Mapping[str, Json], cell: int, copies: int = 1, on: On = 'quadrant') -> Nodes:
    """An Iterate of `copies` squares of opacity rand(1), side by side from `cell` on, the cells counted from 0 at the
    top left, 8 in a row. The node `on`, the square, the Iterate, or a Switch between them, takes the parameters `given`,
    a text with a bracket being a function."""
    row, column = divmod(cell, 8)
    nodes: Nodes = {
        'iterate': {'type': 'iterate', 'numberadded': copies, 'repeated': 'quadrant'},
        'quadrant': {'type': 'quadrant', 'patterntype': 'square', 'patternsize': [1 / 8, 1 / 8]},
    }
    if on == 'switch':
        nodes['iterate']['repeated'] = 'switch'
        nodes['switch'] = {'type': 'switch', 'if_false': 'quadrant'}
    functions: dict[str, dict[str, Json]] = {name: {} for name in nodes}
    functions['quadrant'] = {
        'opacity': 'r = rand(1); float4(r, r, r, r)',
        'frameoffset': 'float2(($number + %g) / 8 - 0.5, %g)' % (column + 0.5, (row + 0.5) / 8 - 0.5),
    }
    for pid, value in given.items():
        if isinstance(value, str) and '(' in value:
            functions[on][pid] = value
            nodes[on].pop(pid, None)
        else:
            nodes[on][pid] = value
    return {name: {**node, 'functions': functions[name]} for name, node in nodes.items()}


def chained(parts: Sequence[Nodes]) -> dict[str, Json]:
    """The node list of an FX-Map drawing every part, each Iterate the background of the one before."""
    nodes: dict[str, Json] = {}
    for i, part in enumerate(parts):
        for name, node in part.items():
            named = {
                pid: '%s%d' % (value, i) if pid in ('repeated', 'if_false') else value for pid, value in node.items()
            }
            if name == 'iterate' and i + 1 < len(parts):
                named['background'] = 'iterate%d' % (i + 1)
            nodes['%s%d' % (name, i)] = named
    return {'root': 'iterate0', 'nodes': nodes}


@dataclass
class Picture:
    """What a node of DRAWS_GRAPH draws, and what the tool that built it said."""

    ctx: Ctx
    node: str
    said: str = ''

    @classmethod
    async def of(cls, ctx: Ctx, parts: Sequence[Nodes], images: Sequence[str] = ()) -> Self | None:
        """A new FX-Map node's, drawing `parts`, or None when a call was refused, which is recorded. It is grey, or in
        colour when it takes the nodes `images` as its input images."""
        ops: list[dict[str, Json]] = [
            {'op': 'add', 'definition': 'fxmaps', 'ref': 'fx', 'params': {**GREY, 'colorswitch': bool(images)}}
        ]
        for i, image in enumerate(images):
            ops.append(
                {'op': 'connect', 'from': image, 'to': 'fx', 'input': 'inputpattern:%d' % i if i else 'inputpattern'}
            )
        added = await ctx.c('apply_edits', {'graph': DRAWS_GRAPH, 'ops': ops})
        if refused(added):
            return None
        fx = refs(text(added))['fx']
        built = await ctx.c('set_fx_map', {'graph': DRAWS_GRAPH, 'node_id': fx, 'fx_map': chained(parts)})
        return None if refused(built) else cls(ctx, fx, text(built))

    async def at(self, points: list[list[int]]) -> Draws:
        """Its values at `points`, or [] when one couldn't be read."""
        said = await self.ctx.c('node_stats', {'graph': DRAWS_GRAPH, 'node_id': self.node, 'points': points})
        values = pixel_values(text(said))
        return [values[x, y][0] for x, y in points] if all((x, y) in values for x, y in points) else []

    async def cells(self) -> Draws:
        """The value of each of the 64 cells, read left of its middle, where a gradation shows its rotation."""
        return await self.at([[8 * column + 2, 8 * row + 4] for row in range(8) for column in range(8)])


def alike(one: Draws, other: Draws) -> bool:
    return bool(one) and near(one, other, 1e-4)


def apart(draws: Draws) -> bool:
    """Whether each differs from every other."""
    return bool(draws) and all(abs(a - b) > 1e-3 for i, a in enumerate(draws) for b in draws[:i])


class Seed(NamedTuple):
    """A seed's function, the seed that each copy gets, or a node, and the operation its warning names, '' for none. k
    is a float input of 3.0, and n an int input of 3."""

    function: str
    seeds: tuple[int, ...]
    warned: str = ''


BY_INT, BY_FLOAT, BY_SUM = 'int() of a float', 'float() of an int', '+ of two floats'
BY_PRODUCT, BY_DIVISION, BY_REST = '* of an int', '/ of an int', '% of an int'
# on a Quadrant's randomseed, in an Iterate's 4 copies
OF_COPIES: dict[str, Seed] = {
    'int() of a float gives its bits': Seed('int($number)', (bits(0), bits(1), bits(2), bits(3)), BY_INT),
    'int($number) is past the end of a list': Seed(
        'seeds = [10, 20, 30, 40]; seeds[int($number)]', (10, 40, 40, 40), BY_INT
    ),
    'int($number) == 2 is never true': Seed('int(20) if int($number) == 2 else int(10)', (10,) * 4, BY_INT),
    'float() of 3 is nearly 0': Seed('int(20) if float(n) < 0.001 else int(10)', (20,) * 4, BY_FLOAT),
    '+ of two floats is wrong, so 1 + 1 < 2.5 is false': Seed(
        'int(10) if $number + 1 < 2.5 else int(20)', (10, 20, 20, 20), BY_SUM
    ),
    '*, /, % and - of floats are right': Seed(
        'int(10) if (float2($number * 3, 1) * 1).x / 2 % 4 - 1 < 1 else int(20)', (10, 10, 20, 10)
    ),
    '+ and - of two ints are right': Seed('n + int(2) - int(1)', (4,) * 4),
    '* of an int is wrong, 3 by 3 being 0': Seed('n * int(3)', (0,) * 4, BY_PRODUCT),
    '/ of an int is wrong, 3 by 3 being the bits of 1.0': Seed('n / int(3)', (bits(1),) * 4, BY_DIVISION),
    '% of an int is wrong, 3 by 2 being 0': Seed('n % int(2)', (0,) * 4, BY_REST),
    'of numbers written out, all are right': Seed(
        'int(3) * int(4) + int(9) / int(3) + int(5) % int(3) - int(5) if 1.0 + 2 < 3.5 and float(int(2)) == 2 else int(10)',
        (12,) * 4,
    ),
}
OF_K = (3, bits(3), 'int(k)')  # a Switch's and an Iterate's seeds, one square each
# on a Pixel Processor's $randomseed
OF_A_NODE = (
    Seed('int(k)', (bits(3),), BY_INT),
    Seed('int(20) if float(n) < 0.001 else int(3)', (20,), BY_FLOAT),
    Seed('int(20) if k + 1 < 4.5 else int(3)', (3,), BY_SUM),
    Seed('n * int(3)', (0,), BY_PRODUCT),
    Seed('n / int(3)', (bits(1),), BY_DIVISION),
    Seed('n % int(2)', (0,), BY_REST),
    # the numbers and their bits would give different seeds, but in the comparisons, min and max of ints: IN_BITS' comment
    # in server_tools/functions.py says where those differ
    Seed(
        'int(float(3)) if k - 5 < k - 4 and min(k - 4, k - 5) == -2 and max(k - 4, k - 5) == -1 and abs(k - 4) == 1 and '
        'floor(k / 2) == 1 and dot(float2(k, 4), float2(k, 4)) == 25 and length(float2(k, 4)) == 5 and '
        'lerp(k, 1, 0.25) == 2.5 and -k == -3 and n < 4 and n == int(3) and min(n, int(4)) == int(3) and '
        'max(n, int(2)) == int(3) else int(20)',
        (3,),
    ),
)
# the seeds given as values: those above, and those that the functions would give if every operation were right
HELD = (0, 1, 2, 3, 4, 9, 10, 12, 20, 30, 40, bits(1), bits(2), bits(3))


def warnings(said: str) -> dict[str, str]:
    """The operation named by each warning on a seed's function, by the parameter it names."""
    return dict(re.findall(r"^Warning: (\S+): in a seed, Designer computes (.+?) with the numbers' bits", said, re.M))


async def check_what_a_seeds_function_gives(ctx: Ctx) -> None:
    """The seed that a randomseed function gives, by the draw of rand(1) against those of seeds given as values, with
    randominherited off: OF_COPIES on a Quadrant and OF_K on a Switch and an Iterate. set_fx_map's result warns of each
    function that gives a wrong seed, and of no other."""
    ops: list[dict[str, Json]] = [
        {'op': 'add_input', 'input_id': 'k', 'type': 'float', 'default': 3},
        {'op': 'add_input', 'input_id': 'n', 'type': 'int', 'default': 3},
    ]
    if refused(await ctx.c('apply_edits', {'graph': DRAWS_GRAPH, 'ops': ops})):
        return
    # 4 cells for each function of OF_COPIES, then one for each other seed
    others: tuple[On, On] = ('switch', 'iterate')
    alone: list[tuple[On, Json]] = [('quadrant', seed) for seed in HELD]
    alone += [(on, seed) for on in others for seed in OF_K]
    first = 4 * len(OF_COPIES)
    parts = [drawn(seeded(row.function), 4 * i, copies=4) for i, row in enumerate(OF_COPIES.values())]
    parts += [drawn(seeded(seed), first + i, on=on) for i, (on, seed) in enumerate(alone)]
    fx = await Picture.of(ctx, parts)
    if fx is None:
        return
    cells = await fx.cells()
    held = {seed: cells[first + i :][:1] for i, seed in enumerate(HELD)}
    distinct = [seed for seed in HELD if seed != bits(2)]
    told = apart([draw for seed in distinct for draw in held[seed]])
    check(F, 'the seeds %s draw apart' % ', '.join(map(str, distinct)), told, str(held))
    check(F, 'the seeds 0 and %d, the bits of 2.0, draw alike' % bits(2), alike(held[0], held[bits(2)]), str(held))
    for i, (what, row) in enumerate(OF_COPIES.items()):
        got = cells[4 * i :][:4]
        want = [draw for seed in row.seeds for draw in held[seed]]
        name = "in an FX-Map quadrant's randomseed function %s (%s): seeds %s" % (what, row.function, row.seeds)
        check(F, name, told and alike(got, want), '%s, %s' % (got, want))
    for i, on in enumerate(others):
        whole, its_bits, by_int = [[cell] for cell in cells[first + len(HELD) + 3 * i :][:3]]
        name = "in an FX-Map %s's randomseed function int(k), k 3.0, gives the bits of 3.0" % on
        ok = alike(by_int, its_bits) and not alike(by_int, whole)
        check(F, name, ok, '%s, %s, not %s' % (by_int, its_bits, whole))
    warned = {'quadrant%d.randomseed' % i: row.warned for i, row in enumerate(OF_COPIES.values()) if row.warned}
    warned |= {
        '%s%d.randomseed' % (on, len(OF_COPIES) + i): BY_INT for i, (on, seed) in enumerate(alone) if seed == 'int(k)'
    }
    name = 'warns of each randomseed function that computes with bits, and of no other'
    check('set_fx_map', name, warnings(fx.said) == warned, '%s, %s' % (warnings(fx.said), warned))


async def check_what_a_function_on_a_nodes_seed_gives(ctx: Ctx) -> None:
    """OF_A_NODE on a Pixel Processor's $randomseed, by what its rand(1) draws, against seeds given as values. The result
    of set_function warns of each that gives a wrong seed. The graph's inputs k and n are those of the check above."""
    c, graph = ctx.c, {'graph': DRAWS_GRAPH}
    added = await c(
        'apply_edits', {**graph, 'ops': [{'op': 'add', 'definition': 'pixelprocessor', 'ref': 'p', 'params': GREY}]}
    )
    if refused(added):
        return
    node = refs(text(added))['p']
    if refused(await c('set_function', {**graph, 'node_id': node, 'expression': 'rand(1)'})):
        return
    held: dict[int, Draws] = {}
    for seed in (0, 1, 3, 9, 20, bits(1), bits(3)):
        op: dict[str, Json] = {'op': 'set', 'node': node, 'params': {'$randomseed': seed}}
        if refused(await c('apply_edits', {**graph, 'ops': [op]})):
            return
        held[seed] = await Picture(ctx, node).cells()
    told = all(held.values()) and not any(alike(a, b) for a, b in combinations(held.values(), 2))
    check(F, "a Pixel Processor's seeds %s draw apart" % ', '.join(map(str, held)), told, str(held))
    for row in OF_A_NODE:
        given: dict[str, Json] = {'node_id': node, 'parameter': '$randomseed', 'expression': row.function}
        built = await c('set_function', {**graph, **given})
        if refused(built):
            return
        got = await Picture(ctx, node).cells()
        name = "a Pixel Processor's $randomseed function %s gives the seed %d" % (row.function, row.seeds[0])
        check(F, name, told and alike(got, held[row.seeds[0]]), str(got[:4]))
        said = warnings(text(built))
        name = 'warns of the $randomseed function %s: %s' % (row.function, row.warned or 'nothing')
        check('set_function', name, ', '.join(said.values()) == row.warned, str(said))


# what shows a rand(1) in a parameter's function: the parameters of the square it is on
SHOWN: dict[str, dict[str, Json]] = {
    'opacity': {},
    'patternrotation': {
        'opacity': 'float4(0, 0, 0, 1)',
        'patterntype': 'gradation',
        'patternrotation': 'rand(1)',
    },
}


async def check_rand_in_an_fx_maps_copies(ctx: Ctx) -> None:
    """rand(1) in a Quadrant's opacity and in its patternrotation, with no randomseed, in an Iterate's 4 copies: with
    randominherited on, as made, each copy has a draw of its own, and another seed of the graph gives others. With it
    off, the copies draw alike, whatever the graph's seed."""
    c, graph = ctx.c, {'graph': DRAWS_GRAPH}
    kinds = [(pid, off) for pid in SHOWN for off in (False, True)]
    parts = [
        drawn({**SHOWN[pid], 'randominherited': not off}, 8 * row, copies=4) for row, (pid, off) in enumerate(kinds)
    ]
    fx = await Picture.of(ctx, parts)
    if fx is None:
        return
    by_seed: list[dict[tuple[str, bool], Draws]] = []
    for seed in (0, 1):
        op: dict[str, Json] = {'op': 'set', 'node': 'graph', 'params': {'$randomseed': seed}}
        if refused(await c('apply_edits', {**graph, 'ops': [op]})):
            return
        cells = await fx.cells()
        by_seed.append({kind: cells[8 * row :][:4] for row, kind in enumerate(kinds)})
    first, second = by_seed
    for pid in SHOWN:
        one, other = first[pid, False], second[pid, False]
        name = "rand(1) in an FX-Map quadrant's %s, no randomseed set: a draw for each copy, and others by the graph's seed"
        ok = apart(one) and apart(other) and not any(alike([a], [b]) for a, b in zip(one, other, strict=True))
        check(F, name % pid, ok, '%s, %s' % (one, other))
        one, other = first[pid, True], second[pid, True]
        name = (
            "rand(1) in an FX-Map quadrant's %s, randominherited off: one draw in every copy, whatever the graph's seed"
        )
        ok = bool(one) and alike(one, one[:1] * 4) and alike(one, other)
        check(F, name % pid, ok, '%s, %s' % (one, other))


# a bar through the middle of its quarter, by its patternrotation: which of these pixels from there it covers
AROUND = {'right': (10, 0), 'lower right': (7, 7), 'below': (0, 10), 'lower left': (-7, 7)}
TURNED = {0.0: 'right', 0.125: 'lower right', 0.25: 'below', 0.375: 'lower left'}


async def check_the_unit_of_patternrotation(ctx: Ctx) -> None:
    """A bar turned by patternrotation points where its angle in turns does, clockwise: 0.125 is 45 degrees."""
    bars: list[Nodes] = [
        {
            'iterate': {'type': 'iterate', 'numberadded': 1, 'repeated': 'bar'},
            'bar': {
                'type': 'quadrant',
                'patterntype': 'square',
                'patternsize': [0.4, 0.05],
                'frameoffset': [i % 2 / 2 - 0.25, i // 2 / 2 - 0.25],
                'patternrotation': turns,
            },
        }
        for i, turns in enumerate(TURNED)
    ]
    fx = await Picture.of(ctx, bars)
    if fx is None:
        return
    for i, (turns, where) in enumerate(TURNED.items()):
        middle = 16 + i % 2 * 32, 16 + i // 2 * 32
        covered = await fx.at([[middle[0] + x, middle[1] + y] for x, y in AROUND.values()])
        got = ', '.join(name for name, value in zip(AROUND, covered, strict=False) if value > 0.5)
        name = 'a bar whose patternrotation is %g points to the %s, of %s' % (turns, where, ', '.join(AROUND))
        check(F, name, got == where, got)


class Zero(NamedTuple):
    """A parameter whose function gives one value where its rand(1) is 0, and another elsewhere: the function, the two
    values, what the square needs to show them, and the parameter's node."""

    pid: str
    function: str
    at_0: Json
    elsewhere: Json
    shown: dict[str, Json]
    on: On = 'quadrant'


PLAIN: dict[str, Json] = {'opacity': 'float4(0.25, 0.25, 0.25, 1)'}
# imagepremul shows on an image of alpha 0.5, and imagefiltering on one of 2 px. An Iterate that inherits no seed gives
# its own to those below it, so its row is the last
ZEROS = (
    Zero('patterntype', 'int(2) if rand(1) == 0 else int(0)', 'square', 'null', PLAIN),
    Zero('blendingmode', 'int(1) if rand(1) == 0 else int(0)', 'max', 'addsub', PLAIN),
    Zero('imagepremul', 'rand(1) == 0', True, False, {**PLAIN, 'patterntype': 'image_entry'}),
    Zero(
        'imagefiltering',
        'int(2) if rand(1) == 0 else int(1)',
        'nearest',
        'bilinear',
        {**PLAIN, 'patterntype': 'image_entry', 'imageindex': 1},
    ),
    Zero('randominherited', 'rand(1) != 0', False, True, {}),
    Zero('randominherited', 'rand(1) != 0', False, True, {}, 'switch'),
    Zero('randominherited', 'rand(1) != 0', False, True, {}, 'iterate'),
)


async def check_where_rand_gives_0_in_an_fx_map(ctx: Ctx) -> None:
    """rand(1) in a function on each parameter where a function gives every copy the same value (readings.py,
    SAME_EVERYWHERE), in an Iterate's 2 copies: it is 0 there, and set_fx_map's result warns of it. The squares are drawn
    over a grey one, which blendingmode needs."""
    c, graph = ctx.c, {'graph': DRAWS_GRAPH}
    ramp: dict[str, Json] = {**GREY, 'colorswitch': True, '$outputsize': [1, 1]}
    colour: dict[str, Json] = {'outputcolor': [0.8, 0.8, 0.8, 0.5]}
    ops: list[dict[str, Json]] = [
        {'op': 'add', 'definition': 'uniform', 'ref': 'alpha', 'params': colour},
        {'op': 'add', 'definition': 'pixelprocessor', 'ref': 'ramp', 'params': ramp},
        # an Iterate that inherits no seed has the seed 0, so at 0 its row would show nothing
        {'op': 'set', 'node': 'graph', 'params': {'$randomseed': 1}},
    ]
    added = await c('apply_edits', {**graph, 'ops': ops})
    if refused(added):
        return
    images = refs(text(added))
    given = {'node_id': images['ramp'], 'expression': 'float4($pos.x, $pos.x, $pos.x, 1)'}
    if refused(await c('set_function', {**graph, **given})):
        return
    parts: list[Nodes] = []
    for i, z in enumerate(ZEROS):
        for k, value in enumerate((z.elsewhere, z.function, z.at_0)):
            parts.append(drawn({**z.shown, z.pid: value}, 8 * i + 2 * k, copies=2, on=z.on))
    under: dict[str, Json] = {'type': 'quadrant', 'patterntype': 'square', 'opacity': [0.5, 0.5, 0.5, 1]}
    parts.append({'iterate': {'type': 'iterate', 'numberadded': 1, 'repeated': 'quadrant'}, 'quadrant': under})
    fx = await Picture.of(ctx, parts, (images['alpha'], images['ramp']))
    if fx is None:
        return
    cells = await fx.cells()
    for i, z in enumerate(ZEROS):
        elsewhere, got, at_0 = [cells[8 * i + 2 * k :][:2] for k in range(3)]
        ok = alike(got, at_0) and not any(near([a], [b], 1e-3) for a, b in zip(at_0, elsewhere, strict=True))
        name = "rand(1) in the function of an FX-Map %s's %s is 0 in 2 copies" % (z.on, z.pid)
        check(F, name, ok, '%s, %s, not %s' % (got, at_0, elsewhere))
    # the squares are numbered as the parts: each parameter's function is the second of its three
    names = {'%s%d.%s' % (z.on, 3 * i + 1, z.pid) for i, z in enumerate(ZEROS)}
    warned = set(re.findall(r'^Warning: (\S+) reads `rand\(max\)`', fx.said, re.M))
    check('set_fx_map', 'warns of rand(max) where it is 0, and nowhere else', warned == names, str(warned))
