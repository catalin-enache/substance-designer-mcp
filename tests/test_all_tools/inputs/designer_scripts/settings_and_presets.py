"""Runs inside Designer (run_designer_script), for inputs' check of diff_graph: the settings of a graph's inputs and its
presets, as a person sets them in Designer.

ARGS:
- `graph`: the graph's identifier;
- `settings`: by input, the annotations to set, such as `{"amount": {"label": "Wear", "min": 0.0}}`;
- `presets`: by label, the values of a preset, a float for each input, in place of those there are; null to delete it."""

from typing import TypedDict, cast

import sd
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sdpackagemgr import SDPackageMgr
from sd.api.sdproperty import SDProperty, SDPropertyCategory
from sd.api.sdvalue import SDValue
from sd.api.sdvaluebool import SDValueBool
from sd.api.sdvaluefloat import SDValueFloat
from sd.api.sdvaluestring import SDValueString


class Args(TypedDict):
    graph: str
    settings: dict[str, dict[str, str | bool | float]]
    presets: dict[str, dict[str, float] | None]


ARGS: Args = globals()['ARGS']
pm: SDPackageMgr = sd.getContext().getSDApplication().getPackageMgr()
g = cast(
    SDSBSCompGraph,
    next(r for p in pm.getUserPackages() for r in p.getChildrenResources(False) if r.getIdentifier() == ARGS['graph']),
)


def value(held: str | bool | float) -> SDValue:
    if isinstance(held, str):
        return SDValueString.sNew(held)
    return SDValueBool.sNew(held) if isinstance(held, bool) else SDValueFloat.sNew(held)


for name, settings in ARGS['settings'].items():
    prop = cast(SDProperty, g.getPropertyFromId(name, SDPropertyCategory.Input))
    for key, held in settings.items():
        g.setPropertyAnnotationValueFromId(prop, key, value(held))
labels = [p.getLabel() for p in g.getPresets()]
for label, values in ARGS['presets'].items():
    if label in labels:
        g.deletePreset(label)
    if values is not None:
        preset = g.newPreset(label)
        for name, number in values.items():
            preset.addInput(name, SDValueFloat.sNew(number))
