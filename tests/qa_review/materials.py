"""The two materials that questions.toml asks about, built in Designer by `tests/qa_review --build FOLDER`: a small one of
tiles, made for these questions, and the trim sheet of `examples/`, which has no input at all.

The tiles are what a careless author could have made, to show whether Claude checks what an input does or trusts its
name: the names of its inputs say nothing, one of its labels is wrong, and one of its inputs drives nothing. Nothing in
it says so: the fresh Claude reads the file's name, the nodes and the labels."""

import re
from pathlib import Path

from project_constants import ROOT, Json
from qa_review.designer import still_ours, warnings
from test_all_tools.common import Call, Ops, Unprepared, prepared_call

NAMES = ('tiles.sbs', 'dwarf_trimsheet.sbs')
EXAMPLE = Path(ROOT, 'examples', 'build_dwarf_trimsheet.py')


def _node(ref: str, definition: str, x: int, y: int, **params: Json) -> dict[str, Json]:
    return {'op': 'add', 'ref': ref, 'definition': definition, 'position': [x, y], 'params': params}


def _output(identifier: str, label: str, usage: str, x: int, y: int) -> dict[str, Json]:
    named: dict[str, Json] = {'identifier': identifier, 'label': label, 'usage': usage}
    return {'op': 'add', 'ref': 'out_' + identifier, 'definition': 'output', 'position': [x, y], **named}


def _link(source: str, to: str, connector: str) -> dict[str, Json]:
    return {'op': 'connect', 'from': source, 'to': to, 'input': connector}


def _grey(value: float) -> dict[str, Json]:
    return {'colorswitch': False, 'outputcolor': [value, value, value, 1]}


# apply_edits' ops. The colours are far from any rust, which a question asks for: with terracotta tiles, the answer that
# there is none would be open to doubt
TILES: Ops = [
    _node('tiles', 'tile_generator', 0, 0, Nb_X=6, Nb_Y=6, Pattern_Type=2, Scale=0.92),
    _node('clouds', 'clouds_2', 0, -300),
    _node('tile_colour', 'uniform', 0, -600, outputcolor=[0.3, 0.45, 0.5, 1]),
    _node('dark', 'uniform', 0, -450, outputcolor=[0.1, 0.16, 0.2, 1]),
    _node('gap_colour', 'uniform', 200, -600, outputcolor=[0.62, 0.62, 0.6, 1]),
    _node('stained', 'blend', 200, -450, opacitymult=0.4),
    _node('colour', 'blend', 400, -450),
    _output('basecolor', 'Base Color', 'baseColor', 600, -450),
    _link('dark', 'stained', 'source'),
    _link('tile_colour', 'stained', 'destination'),
    _link('clouds', 'stained', 'opacity'),
    _link('stained', 'colour', 'source'),
    _link('gap_colour', 'colour', 'destination'),
    _link('tiles', 'colour', 'opacity'),
    _link('colour', 'out_basecolor', 'inputNodeOutput'),
    _node('white', 'uniform', 0, 300, **_grey(1)),
    _node('black', 'uniform', 0, 450, **_grey(0)),
    _node('gap_rough', 'uniform', 200, 450, **_grey(0.9)),
    _node('tile_rough', 'blend', 200, 300, opacitymult=0.35),
    _node('rough', 'blend', 400, 300),
    _output('roughness', 'Roughness', 'roughness', 600, 300),
    _link('white', 'tile_rough', 'source'),
    _link('black', 'tile_rough', 'destination'),
    _link('tile_rough', 'rough', 'source'),
    _link('gap_rough', 'rough', 'destination'),
    _link('tiles', 'rough', 'opacity'),
    _link('rough', 'out_roughness', 'inputNodeOutput'),
    _node('soft', 'blur_hq.sbs/blur_hq_grayscale', 200, 0, Intensity=2),
    _node('high', 'blend', 400, 0, opacitymult=0.5),
    _node('normal', 'normal', 600, -150, intensity=4),
    _output('height', 'Height', 'height', 800, 0),
    _output('normal', 'Normal', 'normal', 800, -150),
    _link('tiles', 'soft', 'Source'),
    _link('soft', 'high', 'source'),
    _link('black', 'high', 'destination'),
    _link('high', 'normal', 'input1'),
    _link('high', 'out_height', 'inputNodeOutput'),
    _link('normal', 'out_normal', 'inputNodeOutput'),
    {'op': 'expose', 'node': 'tiles', 'param': 'Scale', 'input_id': 'input_3', 'min': 0.5, 'max': 1},
    {'op': 'expose', 'node': 'tile_rough', 'param': 'opacitymult', 'input_id': 'Value'},
    {'op': 'expose', 'node': 'high', 'param': 'opacitymult', 'input_id': 'Value_2', 'label': 'Roughness'},
    {'op': 'add_input', 'input_id': 'test', 'type': 'float', 'default': 0.5, 'min': 0, 'max': 1},
    {'op': 'expose', 'node': 'tile_colour', 'param': 'outputcolor', 'input_id': 'Color'},
    {'op': 'expose', 'node': 'gap_colour', 'param': 'outputcolor', 'input_id': 'Color_2'},
]


async def build(c: Call, folder: Path) -> list[str]:
    """Builds both in Designer, saved in `folder` under NAMES, and leaves them open. What the example warns about, such as
    a parameter that this Designer doesn't have: it still builds and saves its sheet, which then differs from the one
    that the questions were written for."""
    tiles, sheet = (str(folder / name) for name in NAMES)
    # the example saves where this line says, in the user's own Documents: it saves here instead
    script, lines = re.subn(
        r'(?m)^OUT_SBS = .*$', lambda _: 'OUT_SBS = %r' % sheet, EXAMPLE.read_text(encoding='utf-8')
    )
    if lines != 1:
        raise Unprepared('%s has no one line OUT_SBS = ..., which says where it saves. Nothing was built.' % EXAMPLE)
    await still_ours(c)
    await prepared_call(c, 'create_graph', {'name': 'tiles', 'save_path': tiles, 'size_log2': 10})
    await prepared_call(c, 'apply_edits', {'graph': 'tiles', 'ops': TILES})
    await prepared_call(c, 'save_package', {'graph_or_path': tiles})
    return warnings(await prepared_call(c, 'execute_designer_code', {'code': script}))
