"""What a 3D render shows of a mesh, for facts' checks: its pixels against the background, their mean grey, how far its
lower edge rises and falls, its difference from another render, and the two materials' colours of a mesh file (ROADMAP
item 84)."""

import os

import numpy as np
from PIL import Image as PILImage

BACKGROUND = 25  # grey levels a mesh's pixel differs from the background by, at least
COLOURED = 60  # levels a red pixel's red is above its blue, or a blue pixel's blue above its red, at least


def _rgb(path: str) -> 'np.ndarray[tuple[int, int, int], np.dtype[np.float64]]':
    """The render saved at `path`, its R, G and B 0-255, rows by columns."""
    with PILImage.open(path) as im:
        return np.asarray(im.convert('RGB'), dtype=float)


def _covered(path: str) -> 'np.ndarray[tuple[int, int], np.dtype[np.bool_]]':
    """Which of the render's pixels a mesh covers, rows by columns: those whose grey differs from the top-left pixel's,
    the background's, by BACKGROUND levels or more."""
    grey = _rgb(path).mean(axis=2)
    covered: np.ndarray[tuple[int, int], np.dtype[np.bool_]] = np.abs(grey - grey[0, 0]) >= BACKGROUND
    return covered


def shown(path: str) -> float:
    """The share of the render's pixels a mesh covers (_covered)."""
    return float(_covered(path).mean())


def mesh_grey(path: str) -> float:
    """The mean grey, 0 to 255, of the render's pixels a mesh covers (_covered). NaN, so that no comparison holds, for a
    render missing or one showing no mesh."""
    if not os.path.isfile(path):
        return float('nan')
    covered = _covered(path)
    return float(_rgb(path).mean(axis=2)[covered].mean()) if covered.any() else float('nan')


def edge_rise(path: str) -> float:
    """How many rows the mesh's lower edge rises and falls by, over the middle half of the render's columns: 0 for a
    level, straight edge. NaN, so that no comparison holds, for a render missing, or when one of those columns shows no
    mesh, or shows it down to the last row."""
    if not os.path.isfile(path):
        return float('nan')
    covered = _covered(path)
    quarter = covered.shape[1] // 4
    # the rows below the edge in each column: 0 both for a column with no mesh and for one with mesh in the last row
    below = covered[::-1, quarter:-quarter].argmax(axis=0)
    return float(np.ptp(below)) if below.all() else float('nan')


def coloured(path: str) -> tuple[float, float]:
    """The share of the render's pixels that are red, and of those that are blue (COLOURED): the project's OBJ's two
    materials, `first` and `second` (assets/meshes/two_materials_box.mtl)."""
    rgb = _rgb(path)
    red, blue = rgb[..., 0], rgb[..., 2]
    return float((red - blue >= COLOURED).mean()), float((blue - red >= COLOURED).mean())


def apart(a: str, b: str) -> float:
    """The mean difference in grey levels of two renders; NaN for two sizes, or a render missing, so that no
    comparison holds (REVIEW.md TST-1044: one case's missing render fails only the comparisons that read it)."""
    if not (os.path.isfile(a) and os.path.isfile(b)):
        return float('nan')
    one, two = _rgb(a).mean(axis=2), _rgb(b).mean(axis=2)
    return float(np.abs(one - two).mean()) if one.shape == two.shape else float('nan')
