"""The judgement that decides whether the self-test's engine fact sees one restart of the 3D view, before the engine's
run ends (editor_panels_and_fit/engine_runs.py, checks.py), on recorded readings: those measured, which pass, and
readings that must fail, so that a comparison any reading satisfies would be seen."""

from types import ModuleType

import pytest
from selftest_fakes import fresh

# measured in a scratch run (2026-11-28): the 3D view's counts through an edit's run, on screen (engine_runs._EDIT_RUN's
# COUNTS), and how many it had read as the progress label emptied (END)
EDIT_RUN = [8, 8, 8, 1, 2, 3, 4, 5, 6, 7, 8, 8]
EDIT_RUN_END = 10


@pytest.fixture
def engine_runs() -> ModuleType:
    module: ModuleType = fresh('editor_panels_and_fit.engine_runs')
    return module


@pytest.mark.parametrize(
    'counts, end, found',
    [
        (EDIT_RUN, EDIT_RUN_END, (1, 0)),
        ([8, 8, 8, 1, 2, 8], 2, (0, 1)),  # the restart after the run's end
        ([8, 1, 8, 1, 8], 5, (2, 0)),  # two restarts
        ([8, 1, 2, 3, 4, 1, 8], 4, (1, 1)),  # one before, one after: a drop from the count before it
        ([None, 1, 2, 8], 3, (1, 0)),  # no count before the first: its drop isn't needed
        ([8, 8, 8], 4, None),  # an end past the counts
        ([8, 8, 8], None, None),  # no end printed
        (None, 0, None),  # no counts printed
    ],
    ids=['measured', 'after the end', 'twice', 'before and after', 'none before', 'end past', 'no end', 'none read'],
)
def test_the_views_restarts_are_counted_before_and_after_the_runs_end(
    engine_runs: ModuleType, counts: list[int | None] | None, end: int | None, found: tuple[int, int] | None
) -> None:
    assert engine_runs.restarts(counts, end) == found
