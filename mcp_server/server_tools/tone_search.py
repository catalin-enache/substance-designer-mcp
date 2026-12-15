"""The search fit_to_reference makes: which values to try next, from the tones of those tried so far. It is plain numpy,
and knows no tool and no Designer.

A point holds one value per parameter, each scaled to 0..1 over its range. A range has a number of even steps, and the
points chosen here fall on them: a whole parameter's steps are its values. The first batch is the current values, then
points spread over the ranges. Before each later batch, the tones of the points tried are interpolated over the
parameters (radial basis functions, cubic, with a linear part), the tones of many untried points are predicted, and
those predicted the closest to the reference's are tried. This way of searching left a smaller tone difference than
sweeping one parameter after another on 10 references of 10, with 40 tries each (measured in Designer, 2026-12-15).

A parameter whose values go round, such as a hue, is searched as a place on a circle (_placed). Taken for a line, its
two ends, which are one hue, would be the furthest apart."""

from collections.abc import Sequence

import numpy as np
import numpy.typing as npt

Point = npt.NDArray[np.float64]  # one value per parameter, scaled to 0..1 over its range
Points = npt.NDArray[np.float64]  # several, one per row
Quantiles = npt.NDArray[
    np.float64
]  # an image's tones in one flat vector, the same quantiles in the same order each time

_PRIMES = (2, 3, 5, 7)  # the bases of Halton's sequence, one per parameter
MOST_PARAMETERS = len(_PRIMES)
_CANDIDATES = 1500  # the untried points whose tones are predicted, anywhere in the ranges, and as many near the best
_SAME = 1e-9  # two points nearer than this are one
_RADIUS = 0.25  # of the circle that stands for a parameter whose values go round


def _halton(index: int, base: int) -> float:
    """Number `index` of Halton's sequence in `base`: the index's digits in that base, mirrored after the point. Its
    first numbers lie evenly over 0..1, however many are taken."""
    value, digit = 0.0, 1.0
    while index:
        digit /= base
        value += digit * (index % base)
        index //= base
    return value


def _distances(some: Points, others: Points) -> npt.NDArray[np.float64]:
    """The distance of each of `some` points from each of the `others`, one row per point of `some`."""
    distances: npt.NDArray[np.float64] = np.sqrt(((some[:, None] - others[None]) ** 2).sum(axis=2))
    return distances


def _placed(points: Points, turns: Sequence[float]) -> Points:
    """The points as the search sees them, to predict their tones and to keep them apart. A parameter whose values go
    round `turns` times over its range is a place on a circle, two numbers, where the same value is the same place. The
    others, their turns 0, stay as they are."""
    columns: list[npt.NDArray[np.float64]] = []
    for values, turn in zip(points.T, turns, strict=True):
        angles = 2 * np.pi * turn * values
        columns += [_RADIUS * np.cos(angles), _RADIUS * np.sin(angles)] if turn else [values]
    return np.column_stack(columns)


def first_points(current: Point, steps: list[int], count: int, turns: Sequence[float]) -> list[Point]:
    """The first batch, of `count` points: the `current` values as they are, even outside their ranges, then points
    spread evenly over the ranges, each on a step. None is there twice, so there are fewer when the ranges hold fewer.
    `turns`: how many times each parameter's values go round over its range (_placed)."""
    points = [current]
    for index in range(1, 10 * count):  # ten times as many as needed, as in a range of few steps most repeat
        if len(points) == count:
            break
        spread = np.array([round(_halton(index, base) * n) / n for base, n in zip(_PRIMES, steps, strict=False)])
        if _distances(_placed(spread[None], turns), _placed(np.array(points), turns)).min() > _SAME:
            points.append(spread)
    return points


def _predicted(points: Points, tones: npt.NDArray[np.float64], at: Points) -> npt.NDArray[np.float64]:
    """The tones predicted `at` each of some points, from the `tones` of the `points` tried, one row per point."""
    n, d = points.shape
    linear = np.hstack([np.ones((n, 1)), points])
    # the cubic distances between the points, their diagonal raised a little so that a solution exists
    system = np.block(
        [[_distances(points, points) ** 3 + 1e-8 * np.eye(n), linear], [linear.T, np.zeros((d + 1,) * 2)]]
    )
    weights = np.linalg.lstsq(system, np.vstack([tones, np.zeros((d + 1, tones.shape[1]))]), rcond=None)[0]
    predicted: npt.NDArray[np.float64] = np.hstack([_distances(at, points) ** 3, np.ones((len(at), 1)), at]) @ weights
    return predicted


def next_points(
    tried: list[Point],
    tones: list[Quantiles | None],
    reference: Quantiles,
    steps: list[int],
    batch: int,
    count: int,
    turns: Sequence[float],
) -> list[Point]:
    """Batch number `batch`, the first after first_points being 1: the `count` untried points whose predicted tones are
    the closest to the `reference`'s. `tones` are those of the points `tried`, None for one with none, which is left out
    of the prediction; at least one has some. The points are kept a little apart from each other and from those tried,
    less in each batch, and nearer than that only when no others are left. There are fewer of them, or none, when the
    ranges hold nothing new. `turns` as in first_points. The same arguments give the same points."""
    every = np.array(tried)
    scored = [i for i, its_tones in enumerate(tones) if its_tones is not None]
    known = np.array([tones[i] for i in scored], np.float64)
    best = every[scored[np.abs(known - reference).mean(axis=1).argmin()]]
    near = 0.25 * 0.6 ** (batch - 1)  # how far around the best point half of the candidates lie
    random = np.random.default_rng([0, batch])
    shape = (_CANDIDATES, len(steps))
    candidates = np.vstack([random.uniform(size=shape), best + near * random.normal(size=shape)]).clip(0, 1)
    candidates = np.round(candidates * steps) / steps
    places, tried_places = _placed(candidates, turns), _placed(every, turns)
    off = np.abs(_predicted(tried_places[scored], known, places) - reference).mean(axis=1)
    gaps = _distances(places, tried_places).min(axis=1)
    chosen: list[Point] = []
    while len(chosen) < count and (gaps > _SAME).any():
        apart = near * 0.3 if (gaps > near * 0.3).any() else _SAME
        pick = np.where(gaps > apart, off, np.inf).argmin()
        chosen.append(candidates[pick])
        gaps = np.minimum(gaps, _distances(places, places[pick][None])[:, 0])
    return chosen
