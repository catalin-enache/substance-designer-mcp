"""What the shots of the panels showing Designer's engine's work need (checks.py): VIEW3D_SLOW's colour edited
(slow_colour); the graph opened in the editor, whose base colour output the 2D view then shows and whose nodes the
graph view shows, Designer waited for at rest, and the graph the editor showed before opened again after
(slow_in_editor); and the shots of a panel around an edit (shots_around_an_edit)."""

import contextlib
from collections.abc import AsyncIterator, Sequence

from mcp.types import CallToolResult

from test_all_tools.common import Ctx, ToolArgs, graph_in_editor
from test_all_tools.editor_panels_and_fit import engine_runs
from test_all_tools.editor_panels_and_fit.preparations import VIEW3D_SLOW


def slow_colour(ctx: Ctx, colour: Sequence[float]) -> ToolArgs:
    """apply_edits' arguments making VIEW3D_SLOW's colour `colour`."""
    return {'graph': VIEW3D_SLOW, 'ops': [{'op': 'set', 'node': ctx.slow_colour, 'params': {'outputcolor': colour}}]}


@contextlib.asynccontextmanager
async def slow_in_editor(ctx: Ctx) -> AsyncIterator[None]:
    """VIEW3D_SLOW opened in the editor, and the run the open starts waited for when it is still going as the open
    returns, as VIEW3D_SLOW's re-opens returned (REVIEW.md TST-1087), with the tool's own wait (engine_runs.at_rest_2d,
    _computed_shown, which waits for nothing when the label is empty): an edit made during that run left the 2D view
    black through the next runs, and the 2D view's image came after the run's end (designer_helpers/screenshots.py;
    REVIEW.md TST-1062). After the block, the graph the editor showed before is opened again: the checks after these
    ones run on it."""
    editor = await graph_in_editor(ctx.c)
    await ctx.c('open_graph', {'graph': VIEW3D_SLOW})
    try:
        await ctx.c('execute_designer_code', {'code': ctx.helper_source + engine_runs.at_rest_2d()})
        yield
    finally:
        if editor:
            await ctx.c('open_graph', {'graph': editor})


async def shots_around_an_edit(
    ctx: Ctx, shot: ToolArgs, start: Sequence[float], edit: Sequence[float]
) -> tuple[CallToolResult, CallToolResult, CallToolResult]:
    """screenshot_designer(**shot) of VIEW3D_SLOW open in the editor (slow_in_editor): at rest with its colour `start`,
    right after an edit of it to `edit`, and at rest after (the oracle, Designer waited for by engine_runs.at_rest_2d).
    A `start` it has already starts no run."""
    c = ctx.c
    async with slow_in_editor(ctx):
        await c('apply_edits', slow_colour(ctx, start))
        await c('execute_designer_code', {'code': ctx.helper_source + engine_runs.at_rest_2d()})
        before = await c('screenshot_designer', shot)
        await c('apply_edits', slow_colour(ctx, edit))
        right_after = await c('screenshot_designer', shot)  # right after the edit's reply
        await c('execute_designer_code', {'code': ctx.helper_source + engine_runs.at_rest_2d()})
        oracle = await c('screenshot_designer', shot)
    return before, right_after, oracle
