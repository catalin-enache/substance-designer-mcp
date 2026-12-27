"""Which image Designer's 2D view shows, read from a shot of the view, whose zoom isn't known: a Designer just started
fits the image in the view, and one that had run other checks showed it at 100 %, larger than the view."""

import cv2
import numpy as np

_Pixels = np.ndarray[tuple[int, ...], np.dtype[np.uint8]]


def shown(shot: bytes, image: _Pixels) -> float:
    """How well the 2D view in `shot`, a PNG of the panel, shows the square grey `image`, up to its own size: the best
    correlation, at any place and any zoom, of the image with a square of the panel's middle, clear of its bars and its
    text. 1 for the same image."""
    panel = cv2.imdecode(np.frombuffer(shot, np.uint8), cv2.IMREAD_GRAYSCALE)
    assert panel is not None, 'the shot is no image'
    side = min(panel.shape) // 2
    top, left = ((length - side) // 2 for length in panel.shape)
    middle = panel[top : top + side, left : left + side]
    best = -1.0
    for width in range(side, len(image) + 1):
        zoomed = cv2.resize(image, (width, width), interpolation=cv2.INTER_AREA)
        best = max(best, float(cv2.matchTemplate(zoomed, middle, cv2.TM_CCOEFF_NORMED).max()))
    return best
