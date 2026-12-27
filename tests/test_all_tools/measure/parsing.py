"""Reading node_stats' comparison lines, sweep_param's scores, fit_to_reference's best values and preview_node's images,
in measure's checks."""

import base64
import io
import re

import numpy as np
import numpy.typing as npt
from mcp.types import CallToolResult
from PIL import Image

from test_all_tools.common import own_step, picture

# node_stats(against=...)'s line for one channel: its name, the largest difference, the mean, the pixels over the
# tolerance
DIFF = re.compile(r'^(\w+) diff: max ([\d.]+) at \(\d+,\d+\)  mean ([\d.]+)  over [^:]+: (\d+) px', re.M)
REFUSED = 'Error executing tool node_stats: '  # how a node_stats error's text starts, as the client gives it


def diffs(t: str) -> dict[str, tuple[float, float, int]]:
    """node_stats(against=...)'s 'R diff: max 0.2 at (0,0)  mean 0.2  over 0.002: 262144 px (100.00%)' lines ->
    {'R': (0.2, 0.2, 262144)}: per channel the largest difference, the mean, and how many pixels differ by more than
    the tolerance."""
    return {name: (float(top), float(mean), int(over)) for name, top, mean, over in DIFF.findall(t)}


def scores(t: str) -> list[float]:
    """The tone differences of sweep_param's values from its reference, in the order tried: the ends of its
    'saturation = 0.4 (512x512): R ...; tone difference 0.000' lines."""
    return [float(score) for score in re.findall(r'; tone difference ([\d.]+)$', t, re.M)]


def best_values(t: str) -> dict[str, float]:
    """Each parameter's best value, from the '12.saturation: 0.3 now, 0.743 best' lines of fit_to_reference's result."""
    return {param: float(best) for param, best in re.findall(r'^\w+\.(\w+): [\d.]+ now, ([\d.]+) best', t, re.M)}


def read_and_edit_undone(t: str, edit: str) -> bool:
    """Whether undo_edits' result `t` says that it took back two steps, newest first: one read of node_stats, which it
    doesn't count, then the edit, its step labelled `edit`."""
    read = own_step('Claude: node stats') + r"' \(a read of this session's: it changed nothing\)"
    return re.match("Undid 2 steps, newest first: '%s, '%s'" % (read, own_step(edit)), t) is not None


def holding(param: str, value: float) -> str:
    """The pattern of describe_graph's or list_graph_inputs' line for a parameter that holds `value`."""
    return r'(?m)^\s*%s( \(\w+\))? = %s\b' % (re.escape(param), re.escape(str(value)))


def compared(t: str) -> str:
    """node_stats' result from its `against` line on, or all of it without one. A check's detail is this part, as
    common.check cuts a detail, and the stats lines before it would fill it (REVIEW.md TST-839)."""
    found = re.search(r'^against .*', t, re.M | re.S)
    return found.group(0) if found else t


def refusal(t: str) -> str:
    """A node_stats error's text without the client's prefix, so that the part of a detail common.check prints
    holds both nodes and their sizes or formats (REVIEW.md TST-839)."""
    return t.removeprefix(REFUSED)


def pixels(r: CallToolResult) -> npt.NDArray[np.int16]:
    """A tool result's image as an array of its RGB values, signed so that two can be subtracted."""
    return np.asarray(Image.open(io.BytesIO(base64.b64decode(picture(r)))).convert('RGB'), np.int16)


def largest(difference: npt.NDArray[np.int16]) -> int:
    """The largest absolute value of a difference of two images' pixels."""
    return int(np.abs(difference).max())
