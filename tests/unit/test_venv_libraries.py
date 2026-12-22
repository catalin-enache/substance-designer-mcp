"""The libraries requirements.txt installs for agents' scripts import with the venv's numpy: scipy, scikit-image,
opencv and matplotlib (REVIEW.md TST-1411). No server code imports them, so without this test a later install that picks
one built for another numpy would fail only in an agent's script. designer_status lists their versions
(test_lifecycle_env.py), which shows them installed, not importable. Each is imported by its name as a string, as scipy
has no type information for mypy."""

import importlib


def test_the_libraries_for_agents_scripts_import_with_the_venvs_numpy() -> None:
    importlib.import_module('scipy.ndimage')
    importlib.import_module('cv2')
    importlib.import_module('matplotlib').use('Agg')  # before pyplot: Agg draws to files and opens no window
    importlib.import_module('matplotlib.pyplot')
    # scikit-image loads its modules on the first read of a name, not on import: reading label loads
    # skimage.measure._ccomp, compiled against numpy
    assert callable(importlib.import_module('skimage.measure').label)
