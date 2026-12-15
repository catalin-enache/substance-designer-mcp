"""What measure's checks of a reference share: a reference made from a node's own image, a colour with parameters to fit,
the parameters as Designer holds them, and the batches a search runs."""

import asyncio
import glob
import os
import re
import tempfile
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import numpy as np
from PIL import Image

from test_all_tools import common
from test_all_tools.common import POLL_S, Ctx, Json, described, own_step, refs, text
from test_all_tools.measure.parsing import pixels


async def as_reference(ctx: Ctx, node: str, name: str) -> tuple[str, list[Json]]:
    """A reference made from a node's own image: its file, `name` in the category's folder, and the region of the file
    that holds it. The file's right half is white."""
    wanted = pixels(await ctx.c('preview_node', {'node_id': node, 'max_size': 512, **ctx.G}))
    h, w, _ = wanted.shape
    path = os.path.join(ctx.scratch, name)
    Image.fromarray(np.hstack([wanted, np.full_like(wanted, 255)]).astype(np.uint8)).save(path)
    return path, [0, 0, w, h]


ORANGE_AND_BLUE: Json = [[0, [0.9, 0.5, 0.2, 1]], [1, [0.1, 0.3, 0.6, 1]]]  # a Gradient Map's keys
STONES: Json = [[0, [0.3, 0.28, 0.25, 1]], [1, [0.62, 0.6, 0.56, 1]]]  # almost grey


@asynccontextmanager
async def a_colour_to_fit(
    ctx: Ctx, saturation: float, light: float, keys: Json = ORANGE_AND_BLUE
) -> AsyncIterator[str]:
    """The clouds in two colours, through an HSL: its id. Its luminosity is the graph's input `fit_light`. Deleted
    after, with the input."""
    c, G = ctx.c, ctx.G
    params: Json = {'saturation': saturation, 'luminosity': light}
    ops: list[Json] = [
        {'op': 'add', 'definition': 'gradient', 'ref': 'map', 'params': {'gradientrgba': keys}},
        {'op': 'add', 'definition': 'hsl', 'ref': 'hsl', 'params': params},
        {'op': 'connect', 'from': ctx.clouds, 'to': 'map', 'input': 'input1'},
        {'op': 'connect', 'from': 'map', 'to': 'hsl', 'input': 'input1'},
        {'op': 'expose', 'node': 'hsl', 'param': 'luminosity', 'input_id': 'fit_light', 'min': 0, 'max': 1},
    ]
    added = refs(text(await c('apply_edits', {'ops': ops, **G})))
    try:
        yield added['hsl']
    finally:
        await c('apply_edits', {'ops': [{'op': 'delete', 'node': node} for node in added.values()], **G})
        await c('remove_graph_input', {'input_id': 'fit_light', **G})


async def as_held(ctx: Ctx, *nodes: str) -> str:
    """The parameters of `nodes`, and the graph's inputs, as Designer holds them."""
    return await described(ctx, [*nodes]) + '\n' + text(await ctx.c('list_graph_inputs', ctx.G))


async def first_tries_written(limit: float) -> bool:
    """Whether the server's search wrote two tries of a batch, `limit` s at most: their files, looked at every POLL_S in
    the server's temp folder, as nothing says that a try was made."""
    deadline = time.monotonic() + limit
    while not _in_batches('1.raw'):
        if time.monotonic() > deadline:
            return False
        await asyncio.sleep(POLL_S)
    return True


def fit_steps(undone: str) -> int:
    """How many of a search's batches undo_edits' reply `undone` names, each a step marked as a read."""
    return len(re.findall(own_step('Claude: fit to reference') + r"' \(a read", undone))


async def batches_scored(limit: float) -> None:
    """Returns at the first look that finds no folder of a batch, `limit` s at most. The server deletes a batch's folder
    once the batch is scored, and nothing says so: the folders are looked at every POLL_S. A search that goes on has none
    either for a moment between two batches (REVIEW.md TST-1378)."""
    deadline = time.monotonic() + limit
    while _in_batches('') and time.monotonic() < deadline:
        await asyncio.sleep(POLL_S)


def _in_batches(name: str) -> set[str]:
    """The files `name` in the folders of the batches the server's search runs now, or the folders themselves."""
    folder = (common.PARAMS.env or {}).get('TMPDIR') or tempfile.gettempdir()
    return set(glob.glob(os.path.join(folder, 'sd_fit_*', name)))
