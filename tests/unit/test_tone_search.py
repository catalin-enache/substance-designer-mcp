"""The search fit_to_reference makes (server_tools/tone_search.py), on made-up tones whose best values are known. A
point holds one value per parameter, each scaled to 0..1 over its range."""

import itertools
import math
from collections.abc import Callable, Sequence

import numpy as np
import pytest

from server_tools.tone_search import Point, Quantiles, first_points, next_points

FINE = 1000  # the steps of a parameter that isn't whole
STRAIGHT = [0.0] * 3  # the turns of three parameters whose values don't go round
LEVELS = np.linspace(0, 1, 33)


def _tones(point: Point) -> Quantiles:
    """The tones of a made-up material, as its quantiles: its spread, its gamma and its offset, one parameter each,
    the gamma not in a straight line. A fourth parameter lifts its brightest."""
    contrast, gamma, offset, *lift = point
    tones: Quantiles = 0.4 * offset + (0.2 + 0.4 * contrast) * LEVELS ** (0.4 + 2 * gamma)
    return tones + 0.3 * lift[0] * LEVELS**12 if lift else tones


def _difference(point: Point, reference: Quantiles) -> float:
    return float(np.abs(_tones(point) - reference).mean())


def _searched(
    start: Point,
    steps: list[int],
    reference: Quantiles,
    tries: int,
    tones: Callable[[Point], Quantiles] = _tones,
    turns: Sequence[float] | None = None,
) -> list[Point]:
    """The points a search of `tries` tries makes, in batches of 10, `tones` giving those of a point. None of its
    parameters' values go round without `turns`."""
    turns = turns or [0.0] * len(steps)
    tried = first_points(start, steps, 10, turns)
    batch = 1
    while len(tried) < tries:
        tried += next_points(tried, [tones(point) for point in tried], reference, steps, batch, 10, turns)
        batch += 1
    return tried


def _rows(points: list[Point]) -> list[tuple[float, ...]]:
    return [tuple(round(float(value), 9) for value in point) for point in points]


def test_the_first_points_are_the_current_values_then_points_spread_over_the_ranges() -> None:
    start = np.array([0.3, 0.9, 1.7])  # the last outside its range: tried as it is
    points = first_points(start, [FINE, FINE, 4], 10, STRAIGHT)
    assert _rows(points[:1]) == [(0.3, 0.9, 1.7)]
    spread = np.array(points[1:])
    assert spread.shape == (9, 3) and spread.min() >= 0 and spread.max() <= 1
    # spread evenly: each half of each range has at least 3 of the 9
    assert (np.count_nonzero(spread < 0.5, axis=0) >= 3).all() and (np.count_nonzero(spread >= 0.5, axis=0) >= 3).all()
    assert np.allclose(spread * [FINE, FINE, 4], np.round(spread * [FINE, FINE, 4])), 'each a whole step of its range'


def test_the_first_points_hold_none_twice() -> None:
    # over 3 steps, nine points fall on the 4 values several times, and on the current one
    points = _rows(first_points(np.array([1 / 3]), [3], 10, [0.0]))
    assert points[0] == (round(1 / 3, 9),) and len(set(points)) == len(points) <= 4


@pytest.mark.parametrize(
    ('start', 'best'),
    [
        ((0.05, 0.95, 0.9), (0.8, 0.2, 0.3)),
        ((0.9, 0.1, 0.05), (0.25, 0.7, 0.6)),
        ((0.5, 0.5, 6.0), (0.1, 0.1, 1.0)),
        ((0.05, 0.95, 0.9, 0.1), (0.8, 0.2, 0.3, 0.6)),
    ],
    ids=['far', 'far the other way', 'from out of range', 'four parameters'],
)
def test_the_search_comes_close_to_the_known_best_values(start: tuple[float, ...], best: tuple[float, ...]) -> None:
    """Closer by its predicted batches than by its spread one. Each parameter changes these tones in a way of its own,
    so the values come out close too."""
    reference = _tones(np.array(best))
    tried = _searched(np.array(start), [FINE] * len(start), reference, 40)
    differences = [_difference(point, reference) for point in tried]
    assert len(tried) == 40
    assert min(differences[10:]) < min(differences[:10]) / 3
    assert min(differences) < 0.004, differences
    assert np.abs(tried[int(np.argmin(differences))] - best).max() < 0.1


@pytest.mark.parametrize(('batch', 'apart'), [(1, 0.07), (3, 0.025)])
def test_the_points_of_a_batch_are_kept_apart_less_in_a_later_one(batch: int, apart: float) -> None:
    """From each other and from those tried: left to the prediction alone, they crowd around one point (REVIEW.md
    TST-1375)."""
    tried = first_points(np.array([0.9, 0.9, 0.9]), [FINE] * 3, 10, STRAIGHT)
    new = next_points(
        tried, [_tones(p) for p in tried], _tones(np.array([0.8, 0.2, 0.3])), [FINE] * 3, batch, 10, STRAIGHT
    )
    nearest = [min(float(np.linalg.norm(point - other)) for other in [*tried, *new[:i]]) for i, point in enumerate(new)]
    assert len(new) == 10 and apart < min(nearest) < 2 * apart, nearest


def test_the_same_search_makes_the_same_tries() -> None:
    reference = _tones(np.array([0.8, 0.2, 0.3]))
    start = np.array([0.05, 0.95, 0.9])
    one, other = (_rows(_searched(start, [FINE] * 3, reference, 30)) for _ in range(2))
    assert one == other


@pytest.mark.parametrize(
    ('current', 'steps', 'values'),
    [
        ((1.5, 0.5), [2, 3], 13),  # the current values lie outside the 12 combinations
        ((1.0,), [15], 16),  # after the first batch, every value left is nearer to one tried than points are kept apart
    ],
    ids=['two of few steps', 'one of many'],
)
def test_no_point_is_tried_twice_and_a_search_with_nothing_new_left_ends(
    current: tuple[float, ...], steps: list[int], values: int
) -> None:
    turns = [0.0] * len(steps)
    tried = first_points(np.array(current), steps, 10, turns)
    batch = 1
    while new := next_points(tried, [point.sum() * LEVELS for point in tried], LEVELS, steps, batch, 10, turns):
        tried += new
        batch += 1
        assert batch < 6, 'a point was given again'
    rows = _rows(tried)
    assert len(rows) == len(set(rows)) == values
    assert all(
        abs(value * n - round(value * n)) < 1e-6 for row in rows[1:] for value, n in zip(row, steps, strict=True)
    )


def test_a_try_with_no_tones_is_left_out_of_the_prediction_and_not_tried_again() -> None:
    """Where the output holds NaN, above 0.6 of the first parameter, no tones are known: the search finds the best of
    the rest."""
    best = np.array([0.5, 0.2, 0.3])
    reference = _tones(best)
    tried = first_points(np.array([0.9, 0.9, 0.9]), [FINE] * 3, 10, STRAIGHT)
    for batch in range(1, 4):
        tones = [None if point[0] > 0.6 else _tones(point) for point in tried]
        tried += next_points(tried, tones, reference, [FINE] * 3, batch, 10, STRAIGHT)
    assert len(set(_rows(tried))) == 40
    assert min(_difference(point, reference) for point in tried if point[0] <= 0.6) < 0.006


def test_a_late_batch_lies_close_around_the_best_try() -> None:
    """Here the eighth of the points tried, the first three with no tones."""
    tried = first_points(np.array([0.9, 0.9, 0.9]), [FINE] * 3, 10, STRAIGHT)
    tones = [None if i < 3 else _tones(point) for i, point in enumerate(tried)]
    new = next_points(tried, tones, _tones(tried[7]), [FINE] * 3, 8, 10, STRAIGHT)
    assert len(new) == 10 and np.abs(np.array(new) - tried[7]).max() < 0.05


def test_narrower_ranges_usually_come_closer_in_as_many_tries() -> None:
    """20 tries over ranges half as wide, each holding the best value, against 20 over the whole ranges. The tool's
    description says so (REVIEW.md SRV-370)."""
    closer = 0
    for best in itertools.product((0.2, 0.45, 0.7), repeat=3):
        reference = _tones(np.array(best))
        left = []
        for width in (1.0, 0.5):
            low = np.clip(np.array(best) - 0.6 * width, 0, 1 - width)

            def within(point: Point, low: Point = low, width: float = width) -> Quantiles:
                return _tones(low + width * point)

            tried = _searched((np.array([0.05, 0.95, 0.9]) - low) / width, [FINE] * 3, reference, 20, within)
            left.append(min(float(np.abs(within(point) - reference).mean()) for point in tried))
        closer += left[1] < left[0]
    assert closer >= 20, '%d of 27' % closer


def _coloured(point: Point) -> Quantiles:
    """The tones of a made-up colour, as its quantiles of R, G and B: its hue goes round twice over 0 to 1, as an HSL
    node's does, and its saturation under 0.3 is plain grey."""
    hue, saturation = point
    channels = 0.5 + 0.4 * max(saturation - 0.3, 0) * np.cos(2 * np.pi * (2 * hue - np.array([0, 1 / 3, 2 / 3])))
    tones: Quantiles = (channels[:, None] * (0.6 + 0.4 * LEVELS)).ravel()
    return tones


def _fitted_colour(best: tuple[float, float], turns: list[float]) -> tuple[list[Point], float]:
    """The points of a search of 20 tries for the colour at `best`, and the least difference."""
    reference = _coloured(np.array(best))
    tried = _searched(np.array([0.5, 0.0]), [FINE] * 2, reference, 20, _coloured, turns)
    return tried, min(float(np.abs(_coloured(point) - reference).mean()) for point in tried)


def test_a_hue_is_searched_as_a_place_on_a_circle() -> None:
    """Taken for a line, as any other parameter is, the search doesn't know that 0.3 and 0.8 are one hue: it comes
    closer by the circle for most colours, and keeps the points of a batch apart on it, so that it doesn't try one hue
    and saturation again half a range further."""
    closer = 0
    for best in itertools.product((0.05, 0.2, 0.3, 0.45, 0.6, 0.7, 0.85, 0.95), (0.5, 0.75, 1.0)):
        on_a_circle, left = _fitted_colour(best, [2.0, 0.0])
        _, on_a_line = _fitted_colour(best, [])
        closer += left < on_a_line
        placed = [(np.cos(a) / 4, np.sin(a) / 4, s) for a, s in (point * [4 * np.pi, 1] for point in on_a_circle[10:])]
        assert min(math.dist(one, other) for one, other in itertools.combinations(placed, 2)) > 0.07
    assert closer >= 18, '%d of 24' % closer
