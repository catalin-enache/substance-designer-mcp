"""fit_to_reference (server_tools/fit.py), against a stand-in for Designer that holds the parameters and computes an
output from them: what each job sets, the search stopped partway, and what the result says in each case. The search
itself is test_tone_search.py's, and the helpers' put-back test_put_backs.py's."""

import ast
import asyncio
import inspect
import json
import os
import re
import types
from collections.abc import Callable, Sequence
from pathlib import Path

import anyio.from_thread
import anyio.to_thread
import numpy as np
import pytest
from docs_text import flat
from history_fakes import LISTED
from image_files import drawn_labels, png, swatch_strip, tiff_float
from mcp.server.mcpserver import Image
from test_sweep import GUIDE, NO_MATCH, NONE_SCORED_MATCHES, Output, dumped, strip_of, text_of

from conftest import call_tool, fake_bridge, patch_server, server, undone
from project_constants import Json
from server_tools.fit import Kind
from server_tools.tone_search import Point, Quantiles, next_points

BACK = 'every parameter is back as it was'
CANCELLED = 'ScriptAborted: cancelled by client'


class Designer:
    """The parameters fit_to_reference sets, by '<node>.<param>': each one's type and value. `output` gives the view
    node's pixels from the values tried, in the parameters' order. `jobs` holds the tries each job was given. A job runs as
    the helpers' does: each try set, computed and written, then every parameter put back and said to be."""

    def __init__(self, output: Callable[[Sequence[float]], Output], **parameters: tuple[Kind, float]) -> None:
        self.output = output
        self.parameters = {name.replace('_', '.', 1): its for name, its in parameters.items()}
        self.jobs: list[list[list[float]]] = []
        self.graphs: list[str | None] = []  # the graph each job was given
        self.looked_at: list[tuple[str, str | None]] = []  # the view node and the output each job was given
        self.in_editor = 'the open graph'
        self.folders: list[str] = []
        self.fails_at: tuple[int, int, str] | None = None  # (job, try, error): the try that fails, from 0
        self.after_job: Callable[[int], None] = lambda job: None  # called with each job's number as it ends
        self.stuck: list[str] = []  # the parameters whose put-back fails in the job that fails

    def __call__(self, code: str) -> str:
        code = undone(code) if '\n_step = ' in code else code
        call = ast.parse(code.removeprefix(server.HELPERS_START).strip()).body[0]
        assert isinstance(call, ast.Expr) and isinstance(call.value, ast.Call)
        assert isinstance(call.value.func, ast.Name)
        arguments = [ast.literal_eval(argument) for argument in call.value.args]
        if call.value.func.id == 'parameters_to_fit':
            graph, parameters, view_node, output = arguments
            self.looked_at.append((view_node, output))
            current = [self.parameters['%s.%s' % tuple(each)] for each in parameters]
            return 'CURRENT=' + json.dumps({'graph': graph or self.in_editor, 'parameters': current})
        assert call.value.func.id == 'try_values'
        graph, parameters, tries, folder, view_node, output = arguments
        self.graphs.append(graph)
        self.looked_at.append((view_node, output))
        return self.tried(['%s.%s' % tuple(each) for each in parameters], tries, folder)

    def tried(self, names: list[str], tries: list[list[float]], folder: str) -> str:
        job = len(self.jobs)
        self.jobs.append(tries)
        assert not any(os.path.exists(earlier) for earlier in self.folders), "an earlier batch's files are still there"
        self.folders.append(folder)
        lines, error = ['TRYING'], ''
        for i, values in enumerate(tries):
            if self.fails_at is not None and self.fails_at[:2] == (job, i):
                error = '\n--- ERROR ---\nTraceback ...\n' + self.fails_at[2]
                break
            lines.append(dumped(folder, i, values, self.output(values)))
        stuck = self.stuck if error else []
        lines += ['restored %s to %r' % (name, self.parameters[name][1]) for name in names if name not in stuck]
        self.after_job(job)
        return '\n'.join(lines) + error


def _ramp(grey: float, gain: float = 0.2) -> Output:
    """A grey output: a ramp of 8x2 pixels from `grey` to `grey` + `gain`."""
    return np.tile(np.linspace(grey, grey + gain, 8, dtype=np.float32), (2, 1))[:, :, None]


def _ramps(values: Sequence[float]) -> Output:
    """_ramp of a try's values: its grey, and its gain when there are two."""
    return _ramp(*values)


def _asked(*names: str, least: float = 0.0, most: float = 1.0) -> list[dict[str, Json]]:
    """The call's parameters, each '<node>.<param>', over one range."""
    return [
        {'node_id': node, 'param': param, 'min': least, 'max': most}
        for node, param in (name.split('.') for name in names)
    ]


@pytest.fixture
def reference(tmp_path: Path) -> str:
    """The ramp that a grey of 0.6 and a gain of 0.35 give, as ref.tif."""
    return tiff_float(tmp_path / 'ref.tif', _ramp(0.6, 0.35)[:, :, 0])


def _fit(
    monkeypatch: pytest.MonkeyPatch,
    designer: Callable[[str], str],
    parameters: Sequence[dict[str, Json]],
    path: str,
    tries: int = 20,
) -> list[str | Image]:
    fake_bridge(monkeypatch, designer)
    result: list[str | Image] = server.fit_to_reference(
        [*parameters], reference_path=path, view_node='v', graph='g', tries=tries, tile_size=8
    )
    return result


def _lines(result: list[str | Image]) -> list[str]:
    return text_of(result).splitlines()


def _shown(result: list[str | Image]) -> int:
    """How many images the result's sheet holds side by side: 8 px wide each, 6 px apart."""
    return (strip_of(result).width + 6) // (8 + 6)


def test_the_values_that_give_the_reference_are_found_and_the_result_says_how_to_set_them(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    designer = Designer(_ramps, n1_grey=('float', 0.1), graph_gain=('float', 0.85))
    drawn = drawn_labels(monkeypatch)
    result = _fit(monkeypatch, designer, _asked('n1.grey', 'graph.gain'), reference, 40)
    lines = _lines(result)
    assert lines[0] == 'fit to ref.tif, 40 tries'
    found = re.fullmatch(r'tone difference (\S+) now, (\S+) at the best values: close ' + re.escape(GUIDE), lines[1])
    # now: the reference runs from 0.6 to 0.95, the output from 0.1 to 0.95
    assert found is not None and found.group(1) == '0.250' and float(found.group(2)) <= 0.005, lines[1]
    best = [float(value) for value in re.findall(r' now, (\S+) best$', '\n'.join(lines), re.M)]
    assert lines[2:4] == ['n1.grey: 0.1 now, %s best' % best[0], 'graph.gain: 0.85 now, %s best' % best[1]]
    assert np.allclose(best, [0.6, 0.35], atol=0.02)
    assert lines[4] == (
        'apply_edits ops for the best values: [{"op": "set", "node": "n1", "params": {"grey": %s}}, '
        '{"op": "set", "node": "graph", "params": {"gain": %s}}]' % tuple(best)
    )
    assert lines[5:] == [BACK]
    assert best in [values for job in designer.jobs for values in job], 'the values given are ones that were tried'
    assert [*dict.fromkeys(drawn)] == ['reference', 'now', 'best'] and _shown(result) == 3


def test_a_search_runs_in_jobs_of_10_tries_the_current_values_first(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    """Each job's files are gone before the next one (Designer.tried), and after the last."""
    designer = Designer(_ramps, n_grey=('float', np.float32(0.123456).item()), n_gain=('hue', 1.7))
    batches: list[int] = []
    gone_round: list[list[float]] = []

    def counted(
        tried: list[Point],
        tones: list[Quantiles | None],
        target: Quantiles,
        steps: list[int],
        batch: int,
        count: int,
        turns: list[float],
    ) -> list[Point]:
        batches.append(batch)
        gone_round.append(turns)
        return next_points(tried, tones, target, steps, batch, count, turns)

    patch_server(monkeypatch, 'next_points', counted)
    lines = _lines(_fit(monkeypatch, designer, _asked('n.grey', 'n.gain'), reference, 25))
    assert [len(job) for job in designer.jobs] == [10, 10, 5]
    assert batches == [1, 2], 'each later batch looks nearer to the best'
    assert gone_round == [[0.0, 2.0]] * 2, 'a hue goes round once every 0.5'
    # as Designer holds it, in 32 bits, and as a person writes it; on no step of the range, and 1.7 outside its own
    assert designer.jobs[0][0] == [0.123456, 1.7]
    tried = [tuple(values) for job in designer.jobs for values in job]
    assert len(set(tried)) == 25
    assert all(0 <= value <= 1 for values in tried[1:] for value in values)
    assert not any(os.path.exists(folder) for folder in temp_folders)
    assert lines[2].startswith('n.grey: 0.123456 now, ')
    assert lines[4].startswith('apply_edits ops for the best values: [{"op": "set", "node": "n", "params": {"grey": ')
    assert lines[4].count('"op"') == 1, 'one op for the two parameters of a node'


def test_the_values_tried_are_short_and_within_the_range(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    """A float's range is tried at a thousand even steps, so that the best values are short to read and to set. Its ends
    are as given, not rounded past."""
    least, most = 0.123456, 0.4987654
    designer = Designer(lambda values: _ramp(0.1 + values[0], 0.35), n_grey=('float', 0.2))
    lines = _lines(_fit(monkeypatch, designer, _asked('n.grey', least=least, most=most), reference))
    tried = [value for job in designer.jobs for [value] in job]
    assert min(tried) >= least and max(tried) == most
    assert all(len(repr(value)) <= len('0.1234') for value in tried if value not in (least, most))
    assert lines[2] == 'n.grey: 0.2 now, 0.4987654 best, the max of its range: a higher one may come closer'


def test_every_job_works_on_the_graph_that_was_open_as_the_search_began(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    """A search takes a minute, and the user may open another graph meanwhile."""
    designer = Designer(_ramps, n_grey=('float', 0.1))
    fake_bridge(monkeypatch, designer)
    designer.after_job = lambda job: setattr(designer, 'in_editor', 'another graph')
    server.fit_to_reference(_asked('n.grey'), reference_path=reference, view_node='v', tries=20)
    assert designer.graphs == ['the open graph'] * 2


def test_every_job_looks_at_the_output_asked_for(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    # REVIEW.md TST-1373
    designer = Designer(_ramps, n_grey=('float', 0.1))
    fake_bridge(monkeypatch, designer)
    server.fit_to_reference(_asked('n.grey'), reference_path=reference, view_node='v', output='normal', tries=20)
    assert designer.looked_at == [('v', 'normal')] * 3, 'the job that reads the parameters, then two of tries'


def test_its_jobs_are_reads_to_undo_edits(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    _fit(monkeypatch, Designer(_ramps, n_grey=('float', 0.1)), _asked('n.grey'), reference)
    assert len(server.STEPS) == 2
    for step in server.STEPS:
        assert step.name.startswith('Claude: fit to reference' + server.TAG_PREFIX) and not step.edit


def test_a_whole_parameter_is_tried_at_whole_values_until_none_is_left(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    designer = Designer(lambda values: _ramp(0.1 * values[0], 0.35), n_count=('int', 2))
    # 1.0 and 8.0: what a client's 1 and 8 arrive as
    lines = _lines(_fit(monkeypatch, designer, _asked('n.count', least=1.0, most=8.0), reference))
    tried = [value for job in designer.jobs for [value] in job]
    assert tried[0] == 2 and sorted(tried) == [*range(1, 9)] and all(isinstance(value, int) for value in tried)
    assert lines[0] == 'fit to ref.tif, ended after 8 of 20 tries: nothing new is left to try in these ranges'
    assert lines[2] == 'n.count: 2 now, 6 best'
    assert lines[3].endswith('[{"op": "set", "node": "n", "params": {"count": 6}}]')


def test_a_whole_parameters_range_is_whole(monkeypatch: pytest.MonkeyPatch, reference: str) -> None:
    designer = Designer(_ramps, n_count=('int', 2))
    with pytest.raises(server.ToolError, match=r'n\.count is an integer parameter: its min and max are whole numbers'):
        _fit(monkeypatch, designer, _asked('n.count', least=0.5, most=4), reference)
    assert designer.jobs == []


@pytest.mark.parametrize(
    ('output', 'now', 'lines', 'images'),
    [
        (
            lambda grey: _ramp(abs(grey - 0.5) + 0.6, 0.35),
            0.5,
            ['no value tried comes closer than the current ones: tone difference 0.000 now: close ' + GUIDE],
            2,
        ),
        (
            # 0.0103 now, and 0.0101 below 0.5: no closer as printed
            lambda grey: _ramp(0.7 if grey > 0.5 else 0.6103 if grey == 0.5 else 0.6101, 0.35),
            0.5,
            ['no value tried comes closer than the current ones: tone difference 0.010 now: close ' + GUIDE],
            2,
        ),
        (
            lambda grey: _ramp(0.1, 0.35),
            0.5,
            ["these parameters don't change the tone difference, 0.500 for each of the 20 tries scored: " + NO_MATCH],
            2,
        ),
        (
            lambda grey: _ramp(0.4 * grey, 0.35),
            0.5,
            [
                'tone difference 0.400 now, 0.200 at the best values: ' + NO_MATCH,
                'n.grey: 0.5 now, 1.0 best, the max of its range: a higher one may come closer',
                'apply_edits ops for the best values: [{"op": "set", "node": "n", "params": {"grey": 1.0}}]',
            ],
            3,
        ),
        (
            lambda grey: _ramp(0.7 + 0.4 * grey, 0.35),
            0.5,
            [
                'tone difference 0.300 now, 0.100 at the best values: ' + NO_MATCH,
                'n.grey: 0.5 now, 0.0 best, the min of its range: a lower one may come closer',
                'apply_edits ops for the best values: [{"op": "set", "node": "n", "params": {"grey": 0.0}}]',
            ],
            3,
        ),
    ],
    ids=['the current values are the best', 'a closer one that prints the same', 'no change', 'the max', 'the min'],
)
def test_each_outcome_has_a_line_of_its_own(
    monkeypatch: pytest.MonkeyPatch,
    temp_folders: list[str],
    reference: str,
    output: Callable[[float], Output],
    now: float,
    lines: list[str],
    images: int,
) -> None:
    result = _fit(
        monkeypatch, Designer(lambda values: output(values[0]), n_grey=('float', now)), _asked('n.grey'), reference
    )
    assert _lines(result) == ['fit to ref.tif, 20 tries', *lines, BACK]
    assert _shown(result) == images, 'the reference, the current output, and the best one when there is one'


def _holed(grey: float, over: float) -> Output:
    """_ramp(grey, 0.35), two of its pixels NaN when `grey` is over `over`."""
    pixels = _ramp(grey, 0.35)
    if grey > over:
        pixels[:, 0] = np.nan
    return pixels


def test_a_range_that_holds_every_hue_has_no_closer_one_beyond_its_ends() -> None:
    """A hue's values go round once every 0.5, which 0.7 - 0.2 is just under in floats (REVIEW.md SRV-375)."""
    for least, most, said in (
        (0.0, 1.0, ''),
        (0.2, 0.7, ''),
        (0.0, 0.4, ', the max of its range: a higher one may come closer'),
    ):
        assert server._beyond(server._Parameter('n.hue', least, most, 'hue', 0.2), most) == said


def test_the_first_tries_of_a_hue_are_each_another_hue(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    # REVIEW.md SRV-376: of 10 tries over 0 to 1, 4 were a hue already tried, half a range further
    designer = Designer(_ramps, n_hue=('hue', 0.5))
    _fit(monkeypatch, designer, _asked('n.hue'), reference, 10)
    assert len({round(hue % 0.5, 6) for [hue] in designer.jobs[0]}) == 10


def test_current_values_with_no_score_are_said_so_and_a_best_still_found(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    designer = Designer(lambda values: _holed(values[0], 0.62), n_grey=('float', 0.9))
    lines = _lines(_fit(monkeypatch, designer, _asked('n.grey'), reference))
    unscored = sum(value > 0.62 for job in designer.jobs for [value] in job)
    assert lines[1].startswith(
        'tone difference none now, as the output holds 2 non-finite pixels (NaN or infinite), 0.00'
    ) and lines[1].endswith(' at the best values: close ' + GUIDE)
    assert unscored > 1
    assert '%d of the 20 tries have no tone difference: their outputs hold NaN or infinite pixels' % unscored in lines


def test_with_a_try_unscored_a_best_that_is_different_says_no_value_scored_matches(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    # REVIEW.md SRV-367: whether the values with no score match isn't known
    designer = Designer(lambda values: _holed(0.4 * values[0], 0.3), n_grey=('float', 0.1))
    lines = _lines(_fit(monkeypatch, designer, _asked('n.grey'), reference))
    assert lines[1].endswith(NONE_SCORED_MATCHES)


def test_a_search_with_no_score_at_all_ends_after_its_first_job(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    designer = Designer(lambda values: _holed(values[0], -1), n_grey=('float', 0.5))
    lines = _lines(_fit(monkeypatch, designer, _asked('n.grey'), reference))
    assert len(designer.jobs) == 1
    assert lines == [
        'fit to ref.tif, ended after 10 of 20 tries: every output computed holds NaN or infinite pixels, so none has a '
        'tone difference',
        BACK,
    ]


@pytest.mark.parametrize('error', [CANCELLED, 'RuntimeError: no texture'])
def test_a_job_stopped_partway_ends_the_search_with_the_best_so_far(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str, error: str
) -> None:
    designer = Designer(_ramps, n_grey=('float', 0.1), n_gain=('float', 0.35))
    designer.fails_at = (1, 3, error)
    lines = _lines(_fit(monkeypatch, designer, _asked('n.grey', 'n.gain'), reference, 40))
    assert len(designer.jobs) == 2
    assert lines[0] == 'fit to ref.tif, stopped after 13 of 40 tries: ' + error
    assert lines[1].startswith('tone difference 0.500 now, 0.0') and lines[-1] == BACK
    # REVIEW.md TST-1372: the best of the 13 tries made, whose ramp is the nearest to the reference's on average
    made = [*designer.jobs[0], *designer.jobs[1][:3]]
    grey, gain = min(made, key=lambda values: float(np.abs(_ramps(values) - _ramp(0.6, 0.35)).mean()))
    assert lines[2:5] == [
        'n.grey: 0.1 now, %r best' % grey,
        'n.gain: 0.35 now, %r best' % gain,
        'apply_edits ops for the best values: [{"op": "set", "node": "n", "params": {"grey": %r, "gain": %r}}]'
        % (grey, gain),
    ]


def test_a_search_stopped_before_any_score_says_why_there_is_none(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    # REVIEW.md SRV-382
    designer = Designer(lambda values: _holed(values[0], -1), n_grey=('float', 0.5))
    designer.fails_at = (0, 3, CANCELLED)
    assert _lines(_fit(monkeypatch, designer, _asked('n.grey'), reference, 40)) == [
        'fit to ref.tif, stopped after 3 of 40 tries: ' + CANCELLED,
        '3 of the 3 tries have no tone difference: their outputs hold NaN or infinite pixels',
        BACK,
    ]


def test_a_search_stopped_after_one_try_says_nothing_of_the_parameters(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    """One score is the same as itself: whether the parameters change it isn't known."""
    designer = Designer(_ramps, n_grey=('float', 0.1), n_gain=('float', 0.35))
    designer.fails_at = (0, 1, CANCELLED)
    assert _lines(_fit(monkeypatch, designer, _asked('n.grey', 'n.gain'), reference)) == [
        'fit to ref.tif, stopped after 1 of 20 tries: ' + CANCELLED,
        'no value tried comes closer than the current ones: tone difference 0.500 now: ' + NONE_SCORED_MATCHES,
        BACK,
    ]


def test_a_stopped_search_whose_best_is_different_says_no_value_scored_matches(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    designer = Designer(lambda values: _ramp(0.4 * values[0], 0.35), n_grey=('float', 0.1))
    designer.fails_at = (1, 0, CANCELLED)
    assert _lines(_fit(monkeypatch, designer, _asked('n.grey'), reference))[1].endswith(NONE_SCORED_MATCHES)


def test_a_cancel_between_two_jobs_stops_the_search(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    """Designer runs nothing then, so the plugin has nothing to cancel, and the next job would run (measured,
    2026-12-15). One sent before the search doesn't count."""
    patch_server(monkeypatch, '_send', lambda request, wait, port=None: {'ok': True, 'output': 'running: False'})
    server.cancel_designer_job()
    designer = Designer(_ramps, n_grey=('float', 0.1), n_gain=('float', 0.35))
    designer.after_job = lambda job: server.cancel_designer_job() if job == 1 else None
    lines = _lines(_fit(monkeypatch, designer, _asked('n.grey', 'n.gain'), reference, 40))
    assert len(designer.jobs) == 2
    assert lines[0] == 'fit to ref.tif, stopped after 20 of 40 tries: cancel_designer_job was called'
    assert lines[-1] == BACK


def test_a_search_whose_first_try_fails_gives_the_error(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    designer = Designer(_ramps, n_grey=('float', 0.1))
    designer.fails_at = (0, 0, "RuntimeError: output 'nope' not on node v")
    with pytest.raises(server.ToolError) as raised:
        _fit(monkeypatch, designer, _asked('n.grey'), reference)
    assert str(raised.value) == "RuntimeError: output 'nope' not on node v\n" + BACK


def test_a_first_try_that_fails_says_a_parameter_not_known_to_be_back(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    designer = Designer(_ramps, n_grey=('float', 0.1))
    designer.fails_at, designer.stuck = (0, 0, 'RuntimeError: the value stays'), ['n.grey']
    with pytest.raises(server.ToolError) as raised:
        _fit(monkeypatch, designer, _asked('n.grey'), reference)
    assert str(raised.value) == (
        'RuntimeError: the value stays\nWARNING: may not be back as before: n.grey, 0.1 before the search'
    )


def test_a_parameter_not_said_to_be_back_is_named(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    designer = Designer(_ramps, n_grey=('float', 0.1), n_gain=('float', 0.35))
    designer.fails_at, designer.stuck = (1, 3, 'RuntimeError: the value stays'), ['n.gain']
    lines = _lines(_fit(monkeypatch, designer, _asked('n.grey', 'n.gain'), reference))
    assert BACK not in lines
    assert lines[-1] == 'WARNING: may not be back as before: n.gain, 0.35 before the search'


def test_a_designer_that_stops_answering_ends_the_search_with_the_best_so_far(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    """Whether the last job put the parameters back isn't known."""
    designer = Designer(_ramps, n_grey=('float', 0.1), n_gain=('float', 0.35))

    def bridge(code: str) -> str:
        if len(designer.jobs) == 1:
            raise server.ToolError('No reply from Designer after 1560s.')
        return designer(code)

    lines = _lines(_fit(monkeypatch, bridge, _asked('n.grey', 'n.gain'), reference, 40))
    assert lines[0] == 'fit to ref.tif, stopped after 10 of 40 tries: No reply from Designer after 1560s.'
    assert lines[-1] == (
        'WARNING: may not be back as before: n.grey, 0.1 before the search; n.gain, 0.35 before the search'
    )


GONE = "RuntimeError: node 'n' not found in graph g"


def _with_its_second_job_refused(designer: Designer) -> Callable[[str], str]:
    """`designer`, whose second job is refused before it sets anything, as when a node is deleted between two jobs."""
    return lambda code: '\n--- ERROR ---\nTraceback ...\n' + GONE if len(designer.jobs) == 1 else designer(code)


def test_a_job_refused_before_it_sets_anything_gives_no_warning(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    """The job says no parameter is back, as it set none."""
    designer = _with_its_second_job_refused(Designer(_ramps, n_grey=('float', 0.1)))
    lines = _lines(_fit(monkeypatch, designer, _asked('n.grey'), reference, 40))
    assert lines[0] == 'fit to ref.tif, stopped after 10 of 40 tries: ' + GONE
    assert lines[-1] == BACK


def test_a_call_the_client_cancelled_sends_no_other_job(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    """The server runs a tool in a worker thread, which a cancelled call doesn't stop: the jobs left froze Designer for a
    result nobody read (REVIEW.md SRV-373). Here the call is cancelled, as Esc in Claude Code does, during its first
    job."""
    designer = Designer(_ramps, n_grey=('float', 0.1))

    async def call() -> bool:
        with anyio.CancelScope() as scope:
            designer.after_job = lambda job: anyio.from_thread.run_sync(scope.cancel)
            await anyio.to_thread.run_sync(lambda: _fit(monkeypatch, designer, _asked('n.grey'), reference, 40))
        return scope.cancelled_caught

    caught = anyio.run(call)
    assert len(designer.jobs) == 1
    assert caught, 'the cancellation goes up, not a result'
    assert not any(os.path.exists(folder) for folder in temp_folders)


def test_a_colour_output_is_scored_over_its_channels_and_the_references_alpha_left_out(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], tmp_path: Path
) -> None:
    path = png(tmp_path / 'ref.png', swatch_strip((102, 51, 153, 255), (255, 255, 255, 0)))

    def output(values: Sequence[float]) -> Output:
        red, blue = values
        return np.full((2, 4, 4), (red, 0.2, blue, 1), np.float32)

    designer = Designer(output, n_red=('float', 1.0), n_blue=('float', 0.0))
    lines = _lines(_fit(monkeypatch, designer, _asked('n.red', 'n.blue'), path, 40))
    assert lines[1] == 'ignoring 50.0% transparent reference pixels'
    assert re.fullmatch(r'tone difference 0\.600 now, 0\.00\d at the best values: close .*', lines[2]), lines[2]


@pytest.mark.parametrize('refused', [False, True], ids=['complete', 'its last job refused'])
def test_the_line_saying_which_output_was_taken_is_kept(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str, refused: bool
) -> None:
    """Also when the job that ends the search is refused before its first try, and so says none (REVIEW.md SRV-372)."""
    designer = Designer(_ramps, n_grey=('float', 0.1))
    note = "no output given: 'height', the first of 2 (height, normal); pass output to pick another"

    def noting(code: str) -> str:
        return note + '\n' + designer(code)

    ending = _with_its_second_job_refused(designer)
    bridge = (lambda code: noting(code) if not designer.jobs else ending(code)) if refused else noting
    lines = _lines(_fit(monkeypatch, bridge, _asked('n.grey'), reference))
    assert lines[1] == note and lines.count(note) == 1


def test_a_region_is_the_part_of_the_output_scored_and_shown(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    """The left half is the ramp searched. The right one is black but for a NaN pixel, which doesn't count."""

    def output(values: Sequence[float]) -> Output:
        other = np.zeros((2, 24, 1), np.float32)
        other[0, 0] = np.nan
        return np.hstack([_ramp(values[0], 0.35), other])

    designer = Designer(output, n_grey=('float', 0.1))
    fake_bridge(monkeypatch, designer)
    result = server.fit_to_reference(
        _asked('n.grey'), reference_path=reference, view_node='v', region=(0, 0, 8, 2), tries=20, tile_size=100
    )
    lines = _lines(result)
    assert lines[1] == 'region 8x2 of 32x2'
    assert re.fullmatch(r'tone difference 0\.500 now, 0\.00\d at the best values: close .*', lines[2])
    assert _shown(result) == 3, 'each tile 8 px wide, not 32'


def test_a_region_partly_outside_the_output_is_cut_to_it_and_said(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    # REVIEW.md SRV-378: nothing in the result showed that all of the output was scored
    fake_bridge(monkeypatch, Designer(_ramps, n_grey=('float', 0.1)))
    result = server.fit_to_reference(
        _asked('n.grey'), reference_path=reference, view_node='v', region=(0, 0, 5000, 5000), tries=10
    )
    assert _lines(result)[1] == 'region 8x2 of 8x2'


def test_a_region_outside_the_output_is_refused_after_one_job_every_parameter_back(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    designer = Designer(_ramps, n_grey=('float', 0.1))
    fake_bridge(monkeypatch, designer)
    with pytest.raises(server.ToolError) as raised:
        server.fit_to_reference(_asked('n.grey'), reference_path=reference, view_node='v', region=(8, 0, 16, 2))
    assert str(raised.value) == 'region [8, 0, 16, 2] is empty for the 8x2 image\n' + BACK
    assert len(designer.jobs) == 1 and not any(os.path.exists(folder) for folder in temp_folders)


def _tinted(saturation: float) -> Output:
    """A purple of one strength: its R, G and B `saturation` apart from each other at most."""
    return np.full((2, 4, 4), (0.5, 0.5 - saturation / 2, 0.5 + saturation / 2, 1), np.float32)


@pytest.mark.parametrize(
    ('now', 'most', 'colour', 'greyer'),
    [
        (0.0, 0.2, (102, 51, 153), 0.2),
        (0.2, 0.2, (102, 51, 153), 0.2),
        (0.0, 1.0, (102, 51, 153), None),
        (0.0, 0.2, (128, 128, 128), None),
        (0.0, 0.01, (128, 123, 133), None),
        (0.0, 0.25, (102, 51, 153), None),
    ],
    ids=[
        'only grey ones',
        'the current values the closest',
        'the colour in the range',
        'a grey reference',
        'a nearly grey one',
        'more than half of the colour left',
    ],
)
def test_a_closest_output_that_lost_the_references_colour_is_said(
    monkeypatch: pytest.MonkeyPatch,
    temp_folders: list[str],
    tmp_path: Path,
    now: float,
    most: float,
    colour: tuple[int, int, int],
    greyer: float | None,
) -> None:
    """Less than half as colourful, and at least 0.05 less: 0.2 against the purple's 0.4, the spread of its R, G and B.
    A nearly grey reference has no colour to lose, 0.039 here (REVIEW.md SRV-377)."""
    path = png(tmp_path / 'ref.png', swatch_strip(colour))
    designer = Designer(lambda values: _tinted(0.95 * values[0]), n_saturation=('float', now))
    lines = _lines(_fit(monkeypatch, designer, _asked('n.saturation', most=most), path))
    said = [line for line in lines if 'colourful' in line]
    if greyer is None:
        assert said == []
    else:
        assert said == [
            "WARNING: the closest output has lost the reference's colour: it is %.3f colourful, the reference 0.400. If a "
            'saturation is searched, search higher ones: the lowest are plain grey' % (0.95 * greyer)
        ]


def test_a_grey_output_is_not_said_to_have_lost_the_references_colour(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], tmp_path: Path
) -> None:
    """Its tones are compared by luma alone: no saturation would give a one-channel output a colour. A line says so, as
    "close" then says nothing of the colour (REVIEW.md SRV-383)."""
    path = png(tmp_path / 'ref.png', swatch_strip((102, 51, 153)))
    lines = _lines(_fit(monkeypatch, Designer(_ramps, n_grey=('float', 0.1)), _asked('n.grey'), path))
    assert not any('colourful' in line for line in lines)
    assert lines[1] == 'only their luma is compared: the output is grey (one channel)'


def test_a_grey_reference_is_said_to_leave_a_colour_outputs_luma_alone_to_compare(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], reference: str
) -> None:
    """Of two grey images, luma is all there is: the other tests' results have no such line."""
    designer = Designer(lambda values: _tinted(values[0]), n_grey=('float', 0.1))
    lines = _lines(_fit(monkeypatch, designer, _asked('n.grey'), reference))
    assert lines[1] == 'only their luma is compared: the reference is grey (one channel)'


def _faked_graph(helpers: types.ModuleType, target: types.SimpleNamespace) -> None:
    """The helpers with `target` for the graph and for each of its nodes, the view node among them."""
    vars(helpers).update({'_graph_to_edit': lambda name: target, '_node': lambda g, name: target})


def test_an_output_the_view_node_lacks_is_refused_before_anything_is_set(
    faked_helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    """Refused with the first job of tries, it was once the parameters were set (REVIEW.md SRV-384)."""
    outputs = [types.SimpleNamespace(getId=lambda: 'height')]
    _faked_graph(
        faked_helpers, types.SimpleNamespace(getIdentifier=lambda: '7', getProperties=lambda category: outputs)
    )
    with pytest.raises(RuntimeError, match=r"^output 'hieght' not on node 7; outputs: \['height'\]$"):
        faked_helpers.parameters_to_fit('g', [('12', 'hue')], '7', 'hieght')
    assert 'CURRENT=' not in capsys.readouterr().out


@pytest.mark.parametrize(
    ('definition', 'param', 'node', 'kind'),
    [
        ('sbs::compositing::hsl', 'hue', '12', 'hue'),
        ('sbs::compositing::hsl', 'saturation', '12', 'float'),
        ('sbs::compositing::sbscompgraph_instance', 'hue', '12', 'float'),
        ('sbs::compositing::hsl', 'hue', 'graph', 'float'),
    ],
    ids=["an HSL's hue", 'another of its parameters', "a library node's", 'a graph input'],
)
def test_the_helper_says_which_parameter_is_an_hsl_nodes_hue(
    faked_helpers: types.ModuleType,
    capsys: pytest.CaptureFixture[str],
    definition: str,
    param: str,
    node: str,
    kind: str,
) -> None:
    prop = types.SimpleNamespace(
        getId=lambda: param,
        isConnectable=lambda: False,
        getType=lambda: types.SimpleNamespace(getId=lambda: 'float'),
    )
    image = types.SimpleNamespace(
        getId=lambda: 'output', getType=lambda: types.SimpleNamespace(getId=lambda: 'SDTypeTexture')
    )
    target = types.SimpleNamespace(
        # each batch finds the graph again: by its address, which no other graph of the package has
        getUrl=lambda: 'pkg:///mats/g?dependency=1',
        getProperties=lambda category: [image],  # the view's output
        getPropertyFromId=lambda name, category: prop,
        getPropertyGraph=lambda its: None,
        getPropertyValue=lambda its: types.SimpleNamespace(get=lambda: 0.25),
        getDefinition=lambda: types.SimpleNamespace(getId=lambda: definition),
    )
    _faked_graph(faked_helpers, target)
    faked_helpers.parameters_to_fit('g', [(node, param)], '7', None)
    assert capsys.readouterr().out == 'CURRENT={"graph": "pkg:///mats/g", "parameters": [["%s", 0.25]]}\n' % kind


def test_a_parameter_of_another_type_says_which_a_fit_takes(faked_helpers: types.ModuleType) -> None:
    """The way through set_function leaves out a colorswitch, where it refuses a function (REVIEW.md HLP-422)."""
    prop = types.SimpleNamespace(
        getId=lambda: 'colorswitch',
        getLabel=lambda: 'Color mode',
        isConnectable=lambda: False,
        getType=lambda: types.SimpleNamespace(getId=lambda: 'bool'),
    )
    target = types.SimpleNamespace(getPropertyFromId=lambda name, category: prop, getPropertyGraph=lambda its: None)
    vars(faked_helpers)['_target'] = lambda g, node_id: target
    with pytest.raises(RuntimeError) as e:
        faked_helpers._parameter_to_fit(None, '7', 'colorswitch')
    assert str(e.value) == (
        '7.colorswitch (label "Color mode") is of type bool, and fit_to_reference takes a parameter of one number, a '
        "float or an int. An hsl node's hue, saturation and luminosity are such ones. Or drive this parameter, if not a colorswitch, from a "
        'float graph input with set_function, and fit that input'
    )


ONE = _asked('n.grey')[0]


@pytest.mark.parametrize(
    ('parameters', 'refusal'),
    [
        ([], 'parameters: give 1 to 4 of them, not 0'),
        (_asked('n.a', 'n.b', 'n.c', 'n.d', 'n.e'), 'parameters: give 1 to 4 of them, not 5'),
        ([{**ONE, 'min': 1, 'max': 1}], r'parameters\[0\]: min 1.0 is not less than max 1.0'),
        ([{**ONE, 'min': 2}], r'parameters\[0\]: min 2.0 is not less than max 1.0'),
        ([ONE, {**ONE, 'max': 3}], r'parameters\[1\]: n\.grey is there already'),
    ],
    ids=['none', 'five', 'equal', 'reversed', 'twice'],
)
def test_wrong_parameters_are_refused_before_designer(
    sent: list[str], reference: str, parameters: list[dict[str, Json]], refusal: str
) -> None:
    with pytest.raises(server.ToolError, match=refusal):
        call_tool('fit_to_reference', {'parameters': [*parameters], 'reference_path': reference, 'view_node': 'v'})
    assert sent == []


@pytest.mark.parametrize(
    ('given', 'named'),
    [
        ({'node_id': 'n', 'param': 'x', 'min': 0}, ['parameters.0.max\n  Field required']),
        (
            {'node_id': 'n', 'param': 'x', 'mim': 0, 'max': 1},
            ['parameters.0.min\n  Field required', 'parameters.0.mim\n  Extra inputs are not permitted'],
        ),
        ({**ONE, 'node_id': 12}, ['parameters.0.node_id\n  Input should be a valid string', 'input_value=12']),
        ({**ONE, 'min': '0'}, ['parameters.0.min\n  Input should be a valid number', "input_value='0'"]),
        ({**ONE, 'max': True}, ['parameters.0.max\n  Input should be a valid number', 'input_value=True']),
    ],
    ids=['no max', 'misspelled', 'a number as node', 'a number as text', 'a bool'],
)
def test_a_parameter_of_another_shape_is_refused_by_the_key_that_is_wrong(
    sent: list[str], reference: str, given: dict[str, Json], named: list[str]
) -> None:
    """The schema shows an agent the four keys, and refuses any other: left to pydantic's defaults, a misspelled key
    would be dropped, and text or a bool taken for a number (REVIEW.md SRV-371)."""
    with pytest.raises(server.ToolError) as raised:
        call_tool('fit_to_reference', {'parameters': [given], 'reference_path': reference, 'view_node': 'v'})
    assert [name for name in named if name not in str(raised.value)] == [], raised.value
    assert sent == []


def test_the_schema_shows_the_four_keys_of_a_parameter() -> None:
    [tool] = [tool for tool in asyncio.run(server.server.list_tools()) if tool.name == 'fit_to_reference']
    assert tool.input_schema['properties']['parameters']['items'] == {'$ref': '#/$defs/ToFit'}
    shown = tool.input_schema['$defs']['ToFit']
    assert list(shown['properties']) == ['node_id', 'param', 'min', 'max'] and 'description' not in shown


def test_the_description_says_how_far_undo_edits_reaches_past_a_search() -> None:
    # REVIEW.md SRV-370: after seven searches, the agent's last edit lay under 28 steps, and undo_edits refused it
    described = flat(inspect.getdoc(server.fit_to_reference) or '')
    assert 'Narrower ranges usually come closer in as many tries, while they hold the values wanted' in described
    steps = re.search(r'Each (\d+) tries add an undo step .* undo_edits reaches only the newest (\d+) steps', described)
    assert steps is not None and [int(n) for n in steps.groups()] == [server.BATCH, LISTED], described


def test_a_refused_reference_sends_nothing_to_designer(tmp_path: Path, sent: list[str]) -> None:
    with pytest.raises(server.ToolError, match='cannot read'):
        server.fit_to_reference([ONE], reference_path=str(tmp_path / 'missing.png'), view_node='v')
    assert sent == []


@pytest.mark.parametrize('tries', [9, 61])
def test_the_number_of_tries_has_limits(sent: list[str], reference: str, tries: int) -> None:
    arguments: dict[str, Json] = {'parameters': [ONE], 'reference_path': reference, 'view_node': 'v', 'tries': tries}
    with pytest.raises(server.ToolError, match=r'validation error(.|\n)*tries'):
        call_tool('fit_to_reference', arguments)
    assert sent == []
