"""A number that isn't finite (JSON's 1e999, Infinity, NaN, which the server's validation turns into inf and nan) is
refused by every tool before anything reaches Designer: written into a helper call with %r, it came out as `inf` or
`nan`, names the helpers don't define, and failed there as a NameError (REVIEW.md SRV-119). run_designer_script's args
go to Designer as JSON, which keeps them, so they pass."""

import json
from pathlib import Path

import pydantic
import pytest
from mcp.server.mcpserver.exceptions import ToolError

from conftest import call_tool
from project_constants import Json

INF, NAN = float('inf'), float('nan')

REFUSED = [
    ('open_graph', {'graph': 'g', 'rect': [0, 0, INF, 100]}, 'rect[2]'),
    ('arrange_graph', {'spacing': [NAN, 150]}, 'spacing[0]'),
    ('set_link_display', {'longer_than': INF}, 'longer_than'),
    ('sweep_param', {'node_id': 'n', 'param': 'p', 'values': [0.5, NAN]}, 'values[1]'),
    (
        'fit_to_reference',
        {
            'parameters': [{'node_id': 'n', 'param': 'p', 'min': 0, 'max': INF}],
            'reference_path': 'r.png',
            'view_node': 'v',
        },
        "parameters[0]['max']",
    ),
    (
        'apply_edits',
        {'ops': [{'op': 'move', 'node': 'n', 'position': [INF, 0]}]},
        "ops[0]['position'][0]",
    ),
    ('render_sbs', {'sbs_path': 'x.sbs', 'output_dir': 'out', 'params': {'roughness': NAN}}, "params['roughness']"),
    ('screenshot_designer', {'panel': '3d', 'tiling': INF}, 'tiling'),
    ('screenshot_designer', {'panel': '3d', 'orbit': [INF, 0]}, 'orbit[0]'),
    ('screenshot_designer', {'panel': '3d', 'pan': [0, NAN]}, 'pan[1]'),
    ('screenshot_designer', {'panel': '3d', 'environment_rotation': INF}, 'environment_rotation'),
    ('screenshot_designer', {'panel': '3d', 'environment_exposure': NAN}, 'environment_exposure'),
    ('screenshot_designer', {'panel': '3d', 'height_scale': INF}, 'height_scale'),
]


@pytest.mark.parametrize('tool, arguments, where', REFUSED, ids=[t for t, _, _ in REFUSED])
def test_a_number_that_isnt_finite_is_refused_by_name(
    sent: list[str], tool: str, arguments: dict[str, Json], where: str
) -> None:
    with pytest.raises(ToolError) as raised:  # the client gets it as an error result
        call_tool(tool, arguments)
    said = str(raised.value)
    assert where + ' is ' in said and "isn't a finite number" in said, said
    assert sent == []


@pytest.mark.parametrize('written', ['1e999', 'Infinity', 'NaN'])
def test_json_gives_numbers_that_arent_finite(written: str) -> None:
    # what an agent can write: the reason for the refusal
    value = pydantic.TypeAdapter(list[float]).validate_python(json.loads('[%s]' % written))[0]
    assert value != value or abs(value) == INF


def test_the_args_of_a_designer_script_keep_them(sent: list[str], tmp_path: Path) -> None:
    script = tmp_path / 's.py'
    script.write_text('print(ARGS)\n')
    call_tool('run_designer_script', {'path': str(script), 'args': {'x': INF}})
    assert len(sent) == 1 and 'Infinity' in sent[0]
