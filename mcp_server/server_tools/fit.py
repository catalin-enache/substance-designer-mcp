"""fit_to_reference: a search for the values of 1 to 4 parameters whose output comes closest to a reference image.

tone_search.py chooses the values to try, BATCH at a time. Each batch is one job in Designer (the helpers' try_values),
which puts every parameter back before it ends: whatever stops the search between two jobs, the graph is as it was. The
outputs are scored here, as sweep_param scores its values, since Designer's Python has no numpy. A batch's files are
deleted once scored: an output can take tens of MB."""

import contextlib
import json
import math
import re
import shutil
import tempfile
from typing import Annotated, Literal, NamedTuple, TypedDict

import anyio.from_thread
import numpy as np
from mcp.server.mcpserver import Image
from mcp.server.mcpserver.exceptions import ToolError
from PIL import Image as PILImage
from pydantic import Field, with_config

from function_text import float_text

from .compare import (
    OutputRegion,
    ReferenceRegion,
    _colourfulness,
    _compared_tones,
    _distance,
    _read_reference,
    _Reference,
    _verdict,
)
from .core import (
    CONTROLS,
    Box,
    Graph,
    TileSize,
    ViewOutput,
    _bridge,
    _checked,
    _helpers_call,
    _output_note_in,
    _tool,
    _with_undo,
)
from .image_reading import _finite, _non_finite
from .measure import _sheet, _tile, _to_display
from .sweep import _error_in, _output_of, _set_any, _SweepTile, _tries_in
from .tone_search import MOST_PARAMETERS, Point, Quantiles, first_points, next_points

BATCH = 10  # the tries of one job
FINE_STEPS = 1000  # the even steps a float's range is tried at, so that its values are short to read and to set
LOST_COLOUR = 0.05  # how much less colourful than the reference an output is that has lost its colour, at least
# an HSL node's hue goes round once over this much of its values (GUIDE.md, What goes wrong without an error)
HUE_TURN = 0.5
Kind = Literal['float', 'int', 'hue']  # what the helpers say a parameter is: 'hue', a float, is that of an HSL node


# A parameter to search, as the call gives it. Another key, or a number given as text, is refused by its name. A comment,
# as pydantic would send a docstring to the agent with the schema
@with_config(extra='forbid', strict=True)
class ToFit(TypedDict):
    node_id: str
    param: str
    min: float
    max: float


class _Current(TypedDict):
    """The helpers' CURRENT= line: the graph's address, and each parameter's kind and value."""

    graph: str
    parameters: list[tuple[Kind, float]]


class _Parameter(NamedTuple):
    """A parameter to fit, as Designer holds it: its name, '<node>.<param>', its range, its kind and its value now."""

    name: str
    least: float
    most: float
    kind: Kind
    now: float

    @property
    def steps(self) -> int:
        """The even steps its range is tried at: an int's are its values."""
        return round(self.most - self.least) if self.kind == 'int' else FINE_STEPS

    @property
    def turns(self) -> float:
        """How many times its values go round over its range: 0 but for a hue. Rounded, as in floats 0.7 - 0.2 is just
        under 0.5 (REVIEW.md SRV-375)."""
        return round((self.most - self.least) / HUE_TURN, 9) if self.kind == 'hue' else 0.0

    @property
    def now_at(self) -> float:
        """Where its value now lies, 0 to 1 over the range, or outside it."""
        return (self.now - self.least) / (self.most - self.least)

    def value(self, at: float) -> float:
        """The value at one of the steps, from 0 to 1: an int for an int parameter, else a float of few digits."""
        if self.kind == 'int':
            return round(self.least) + round(at * self.steps)
        if at in (0, 1):  # as given: rounded, it could lie outside the range
            return float(self.most if at else self.least)
        span = self.most - self.least
        return round(self.least + at * span, math.ceil(math.log10(FINE_STEPS / span)))


class _Search(NamedTuple):
    """What every job of a search is given: the graph, by its address, as the user may open another one meanwhile, the
    parameters as the helpers take them, the output to look at, the part of it to score, and the reference to score it
    against."""

    graph: str
    parameters: list[tuple[str, str]]
    view_node: str
    output: str | None
    region: Box | None
    reference: _Reference
    tile_size: int


class _ToTry(NamedTuple):
    """The parameters' values for one try, and where they lie in the ranges."""

    values: list[float]
    at: Point


class _Try(NamedTuple):
    """A try made: what it tried, the output's tones beside the reference's (_compared_tones) and their difference, or,
    when there are none, how many pixels aren't finite. Whether its output has one channel. Its output's size, and the
    region's of it, as _output_of says them. The output's tile is kept for the first try, and for each one closer than
    all before it."""

    tried: _ToTry
    compared: tuple[Quantiles, Quantiles] | None
    difference: float | None
    not_finite: int
    grey: bool
    size: str
    tile: PILImage.Image | None


def _name(asked: ToFit) -> str:
    return '%s.%s' % (asked['node_id'], asked['param'])


def _ids(parameters: list[ToFit]) -> list[tuple[str, str]]:
    """The parameters as the helpers take them."""
    return [(asked['node_id'], asked['param']) for asked in parameters]


def _refuse_wrong(parameters: list[ToFit]) -> None:
    """Raises for what is wrong in the call's parameters, as far as it can be told without Designer."""
    if not 1 <= len(parameters) <= MOST_PARAMETERS:
        raise ToolError('parameters: give 1 to %d of them, not %d' % (MOST_PARAMETERS, len(parameters)))
    for i, asked in enumerate(parameters):
        if asked['min'] >= asked['max']:
            raise ToolError('parameters[%d]: min %r is not less than max %r' % (i, asked['min'], asked['max']))
        if _name(asked) in map(_name, parameters[:i]):
            raise ToolError('parameters[%d]: %s is there already' % (i, _name(asked)))


def _as_designer_holds_them(
    parameters: list[ToFit], graph: str | None, view_node: str, output: str | None
) -> tuple[str, list[_Parameter]]:
    """The graph's address, and the parameters with their type and current value, from a job that changes nothing. It
    refuses what can't be fitted, so that no try is made then. Designer holds a float in 32 bits: one is given here as
    0.3, not as 0.30000001192092896."""
    call = 'parameters_to_fit(%r, %r, %r, %r)' % (graph, _ids(parameters), view_node, output)
    text = _checked(_bridge(_helpers_call(call), '<fit_to_reference>', 60))
    said = re.search(r'^CURRENT=(.*)$', text, re.M)
    if said is None:
        raise ToolError(text.strip().splitlines()[-1] if text.strip() else 'Designer said no current values')
    current: _Current = json.loads(said.group(1))
    held: list[_Parameter] = []
    for asked, (kind, now) in zip(parameters, current['parameters'], strict=True):
        least, most = asked['min'], asked['max']
        if kind == 'int' and not (float(least).is_integer() and float(most).is_integer()):
            raise ToolError('%s is an integer parameter: its min and max are whole numbers' % _name(asked))
        now = now if kind == 'int' else float(float_text(now))
        held.append(_Parameter(_name(asked), least, most, kind, now))
    return current['graph'], held


def _next(parameters: list[_Parameter], made: list[_Try], batch: int, count: int) -> list[_ToTry]:
    """The `count` tries of batch number `batch`, from 0: fewer, or none, when the ranges hold nothing new."""
    steps = [parameter.steps for parameter in parameters]
    turns = [parameter.turns for parameter in parameters]
    if made:
        reference = next(each.compared[1] for each in made if each.compared)
        tones = [each.compared[0] if each.compared else None for each in made]
        points = next_points([each.tried.at for each in made], tones, reference, steps, batch, count, turns)
    else:
        points = first_points(np.array([parameter.now_at for parameter in parameters]), steps, count, turns)
    tries = [
        _ToTry([parameter.value(float(at)) for parameter, at in zip(parameters, point, strict=True)], point)
        for point in points
    ]
    if not made:  # the current values as they are, not the nearest step of each range
        tries[0] = tries[0]._replace(values=[parameter.now for parameter in parameters])
    return tries


def _scored(search: _Search, tried: _ToTry, meta: _SweepTile, folder: str, made: list[_Try]) -> _Try:
    """One try, from the output its job dumped in `folder`, after those `made` before it."""
    data, layout, size = _output_of(meta, folder, search.region)
    compared = _compared_tones(data, layout, search.reference.tones)
    difference = _distance(*compared) if compared else None
    tile = None
    if not made or (difference is not None and difference < min(_differences(made), default=math.inf)):
        tile = _tile(_to_display(data, layout), search.tile_size, 'best' if made else 'now')
    return _Try(tried, compared, difference, 0 if compared else _finite(data)[1], layout == 'L', size, tile)


def _run(search: _Search, tries: list[_ToTry], made: list[_Try]) -> str:
    """Runs one job, and adds to `made` each of its `tries` it made before any error. Returns the job's text. When
    Designer gives no reply, that is the error, and the text doesn't say that any parameter is back, as none is known to
    be."""
    folder = tempfile.mkdtemp(prefix='sd_fit_')
    try:
        values = [each.values for each in tries]
        call = 'try_values(%r, %r, %r, %r, %r, %r)' % (
            search.graph,
            search.parameters,
            values,
            folder,
            search.view_node,
            search.output,
        )
        # edit=False: its step, the values set and the first put back, changes nothing (core.py, SessionStep)
        code = _with_undo(_helpers_call(call), 'Claude: fit to reference', edit=False)
        try:
            text = _bridge(code, '<fit_to_reference>', 600)
        except ToolError as e:
            text = 'TRYING\n--- ERROR ---\n%s' % e
        try:
            for meta in _tries_in(text):
                made.append(_scored(search, tries[meta['index']], meta, folder, made))
        except ToolError as e:  # such as a region outside the output, whose size is known only now
            text += '\n--- ERROR ---\n%s' % e
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    return text


def _stop_if_the_client_cancelled() -> None:
    """Raises the cancellation of this call, if the client has cancelled it (Esc in Claude Code). The server runs a tool
    in a worker thread, which a cancellation doesn't stop: the jobs left would freeze Designer for a result nobody reads
    (REVIEW.md SRV-373). Called from Python, outside such a thread, there is none."""
    with contextlib.suppress(RuntimeError):
        anyio.from_thread.check_cancelled()


def _differences(made: list[_Try]) -> list[float]:
    return [each.difference for each in made if each.difference is not None]


def _not_back(parameters: list[_Parameter], text: str) -> list[str]:
    """The parameters that the last job's text doesn't say are back, with their value before the search. The helper
    prints a line of its own for each one put back."""
    if not _set_any(text):
        return []
    said = text.splitlines()
    return [
        '%s, %r before the search' % (parameter.name, parameter.now)
        for parameter in parameters
        if not any(line.startswith('restored %s to ' % parameter.name) for line in said)
    ]


def _ops(parameters: list[tuple[str, str]], values: list[float]) -> str:
    """The apply_edits ops that set the parameters to `values`, one per node, as JSON."""
    params: dict[str, dict[str, float]] = {}
    for (node_id, param), value in zip(parameters, values, strict=True):
        params.setdefault(node_id, {})[param] = value
    return json.dumps([{'op': 'set', 'node': node_id, 'params': its} for node_id, its in params.items()])


def _beyond(parameter: _Parameter, best: float) -> str:
    """What to say after a best value at an end of its range, which a hue's has none of once it holds them all."""
    if parameter.turns >= 1 or best not in (parameter.least, parameter.most):
        return ''
    end, further = ('min', 'lower') if best == parameter.least else ('max', 'higher')
    return ', the %s of its range: a %s one may come closer' % (end, further)


def _luma_alone(grey_output: bool, grey_reference: bool) -> str | None:
    """The line for a grey image against a colour one, whose score says nothing of the colour (REVIEW.md SRV-383)."""
    if grey_output == grey_reference:
        return None
    return 'only their luma is compared: the %s is grey (one channel)' % ('output' if grey_output else 'reference')


def _lost_colour(ours: Quantiles, theirs: Quantiles) -> str | None:
    """The line for a closest output that lost the reference's colour, from the tones of both (_compared_tones): it is
    less than half as colourful, and by LOST_COLOUR at least, so that a nearly grey reference has none to lose. In
    Designer, two searches for a purple picture (0.156) ended on grey stones, at 0.30 and 0.37 of it. The other ten, for
    this and six other pictures, ended at 0.71 or more (2026-12-15). None for any other output, and for tones of
    luma."""
    our_colour, their_colour = _colourfulness(ours), _colourfulness(theirs)
    if our_colour is None or their_colour is None:
        return None
    if our_colour >= their_colour / 2 or their_colour - our_colour < LOST_COLOUR:
        return None
    return (
        "WARNING: the closest output has lost the reference's colour: it is %.3f colourful, the reference %.3f. If a "
        'saturation is searched, search higher ones: the lowest are plain grey' % (our_colour, their_colour)
    )


def _outcome(parameters: list[_Parameter], made: list[_Try], complete: bool) -> tuple[list[str], _Try | None]:
    """What the search found, in lines, and its best try, None when no values come closer than the current ones.
    Differences are compared as printed. `complete`: no try was left out by an error or a cancel."""
    now, differences = made[0], _differences(made)
    unscored = len(made) - len(differences)
    without_score = '%d of the %d tries have no tone difference: their outputs hold NaN or infinite pixels' % (
        unscored,
        len(made),
    )
    if not differences:  # once a job is complete, the search ends on it and says so (REVIEW.md SRV-382)
        return [] if complete else [without_score], None
    closest = min(differences)
    least = '%.3f' % closest
    closest_try = next(each for each in made if each.difference == closest)
    verdict = _verdict(closest, complete and not unscored)
    lines = []
    best = None
    if len(differences) > 1 and all('%.3f' % difference == least for difference in differences):
        lines.append(
            "these parameters don't change the tone difference, %s for each of the %d tries scored: %s"
            % (least, len(differences), verdict)
        )
    elif now.difference is not None and '%.3f' % now.difference == least:
        lines.append('no value tried comes closer than the current ones: tone difference %s now: %s' % (least, verdict))
    else:
        best = closest_try
        before = (
            '%.3f now' % now.difference
            if now.difference is not None
            else 'none now, as the output holds ' + _non_finite(now.not_finite)
        )
        lines.append('tone difference %s, %s at the best values: %s' % (before, least, verdict))
        for parameter, value in zip(parameters, best.tried.values, strict=True):
            lines.append('%s: %r now, %r best%s' % (parameter.name, parameter.now, value, _beyond(parameter, value)))
    if closest_try.compared and (lost := _lost_colour(*closest_try.compared)):
        lines.append(lost)
    if unscored:
        lines.append(without_score)
    return lines, best


@_tool(read_only=False, destructive=False, idempotent=True, open_world=False)
def fit_to_reference(
    parameters: Annotated[
        list[ToFit],
        Field(
            description='The 1 to 4 parameters to search, each a float or an int, over its range from min to max. '
            'node_id "graph" names an input of the graph.'
        ),
    ],
    reference_path: Annotated[str, Field(description='The reference image file.')],
    view_node: Annotated[
        str, Field(description='The node whose output is compared with the reference, e.g. the final colour.')
    ],
    graph: Graph = None,
    output: ViewOutput = None,
    region: OutputRegion = None,
    reference_region: ReferenceRegion = None,
    tries: Annotated[
        int, Field(ge=BATCH, le=60, description='How many combinations of values to try, each a compute.')
    ] = 40,
    tile_size: TileSize = 256,
) -> list[str | Image]:
    """Search for the values of 1 to 4 parameters whose output comes closest to a reference image. It tries the current
    values first, then combinations spread over the ranges, then those it predicts to be closer, and puts every
    parameter back. A function put on the graph's own parameter since the last save is replaced, unseen. The result gives
    the best values, the apply_edits ops that set them, and an image: reference | now | best. When nothing tried is
    closer than the current values, it says so, with no ops and no best image.
    A try takes over a second: 40 take about a minute. Narrower ranges usually come closer in as many tries, while they
    hold the values wanted. For a coloured reference, start the saturation of an hsl node at about 0.4: its lowest
    values are plain grey, where a search can end.
    The score is sweep_param's tone difference. It sees tones and colours only, not the size, shape or layout of
    features, so give it parameters that change the colours or how much each covers. A lit picture matches a flat colour
    less closely. It finds a look, not the settings behind the picture: other values can give the same tones.
    cancel_designer_job ends the search, which then gives the best values so far. The package is marked as modified.
    Each 10 tries add an undo step that changes nothing, and undo_edits reaches only the newest 25 steps: a few searches
    can put an earlier edit out of its reach."""
    cancels = CONTROLS['cancel']
    _refuse_wrong(parameters)
    # before anything is sent to Designer, so that a refused reference costs it nothing (REVIEW.md SRV-236)
    reference = _read_reference(reference_path, reference_region, tile_size)
    address, fitted = _as_designer_holds_them(parameters, graph, view_node, output)
    ids = _ids(parameters)
    search = _Search(address, ids, view_node, output, region, reference, tile_size)
    made: list[_Try] = []
    stopped = ended = ''  # why the search ended before its last try
    batch, text, note = 0, '', None
    while len(made) < tries and not (stopped or ended):
        _stop_if_the_client_cancelled()  # between two jobs, every parameter is back
        to_try = _next(fitted, made, batch, min(BATCH, tries - len(made)))
        batch += 1
        if CONTROLS['cancel'] != cancels:
            stopped = 'cancel_designer_job was called'
        elif not to_try:
            ended = 'nothing new is left to try in these ranges'
        else:
            text = _run(search, to_try, made)
            note = note or _output_note_in(text)  # a job refused before its first try says none (REVIEW.md SRV-372)
            stopped = _error_in(text) or ''
            if not stopped and not _differences(made):
                ended = 'every output computed holds NaN or infinite pixels, so none has a tone difference'
    not_back = _not_back(fitted, text)
    back = (
        'WARNING: may not be back as before: ' + '; '.join(not_back)
        if not_back
        else 'every parameter is back as it was'
    )
    if not made:
        raise ToolError('%s\n%s' % (stopped, back))
    outcome, best = _outcome(fitted, made, complete=not stopped)
    how_many = '%d tries' % tries
    if stopped or ended:
        how = 'stopped' if stopped else 'ended'
        how_many = '%s after %d of %d tries: %s' % (how, len(made), tries, stopped or ended)
    lines = [
        'fit to %s, %s' % (reference.name, how_many),
        note,
        'region ' + made[0].size if region else None,
        _luma_alone(made[0].grey, 'R' not in reference.tones),
        reference.left_out,
        *outcome,
        'apply_edits ops for the best values: ' + _ops(ids, best.tried.values) if best else None,
        back,
    ]
    tiles = [reference.tile, made[0].tile, best.tile if best else None]
    return ['\n'.join(line for line in lines if line), _sheet([tile for tile in tiles if tile])]
