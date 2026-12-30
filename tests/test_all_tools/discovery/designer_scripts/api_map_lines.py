"""Runs inside Designer (run_designer_script), for discovery's check of search_api's map: does what each of its lines says,
with the names the line gives, in the graph's package, and prints a line for each, `label | what it measured`.

ARGS:
- `graph`: the identifier of a graph whose package is saved to a file;
- `node`: the id of a node of it that feeds an output node;
- `copy`: where the package's copy goes;
- `image`: a .png to write the node's image to, then to bring in as a resource linked to it."""

import os
from typing import TypedDict, cast

import sd
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
from sd.api.sbs.sdsbscompgraphpreset import SDSBSCompGraphPreset
from sd.api.sdbasetypes import float4
from sd.api.sdnode import SDNode
from sd.api.sdpackagemgr import SDPackageMgr
from sd.api.sdproperty import SDProperty, SDPropertyCategory
from sd.api.sdresource import EmbedMethod
from sd.api.sdresourcebitmap import SDResourceBitmap
from sd.api.sdtypefloat4 import SDTypeFloat4
from sd.api.sdvalue import SDValue
from sd.api.sdvaluebool import SDValueBool
from sd.api.sdvaluefloat import SDValueFloat
from sd.api.sdvaluefloat4 import SDValueFloat4
from sd.api.sdvaluestring import SDValueString
from sd.api.sdvaluetexture import SDValueTexture


class Args(TypedDict):
    graph: str
    node: str
    copy: str
    image: str


ARGS: Args = globals()['ARGS']
pm: SDPackageMgr = sd.getContext().getSDApplication().getPackageMgr()
g = cast(
    SDSBSCompGraph,
    next(r for p in pm.getUserPackages() for r in p.getChildrenResources(False) if r.getIdentifier() == ARGS['graph']),
)
package = g.getPackage()


def held(value: SDValue | None) -> bool | float | str | None:
    """What `value` holds, as Python prints it; None for no value."""
    if isinstance(value, SDValueFloat4):
        return str(value.get())
    return value.get() if isinstance(value, (SDValueBool, SDValueFloat, SDValueString)) else None


tint = cast(SDProperty, g.newProperty('tint', SDTypeFloat4.sNew(), SDPropertyCategory.Input))
blue = g.newPreset('blue')
blue.addInput('tint', SDValueFloat4.sNew(float4(0.0, 0.0, 1.0, 1.0)))
blues = next(iter(blue.getInputs()))
blues.setValue(SDValueFloat4.sNew(float4(0.0, 1.0, 0.0, 1.0)))
presets = [(p.getLabel(), [(i.getIdentifier(), held(i.getValue())) for i in p.getInputs()]) for p in g.getPresets()]
print('a preset changed with setValue | %r' % presets)
blues.setValue(SDValueFloat.sNew(0.5))
print('a float set on a float4 input of the preset | %r' % held(next(iter(blue.getInputs())).getValue()))
blue.addInput('tint', SDValueFloat4.sNew(float4(1.0, 0.0, 0.0, 1.0)))
print('addInput on an input the preset has | %r' % [i.getIdentifier() for i in blue.getInputs()])
grey = g.newPreset('grey')
grey.addInput('tint', SDValueFloat.sNew(0.5))
print('a float added for a float4 input that the preset lacks | %r' % [i.getIdentifier() for i in grey.getInputs()])
g.deletePreset('blue')
g.deletePreset('grey')
print('the presets deleted | %d left' % len(g.getPresets()))
owners = (SDSBSCompGraph, SDSBSCompGraphPreset)
print('methods that apply a preset | %r' % [name for owner in owners for name in dir(owner) if 'apply' in name.lower()])

annotations: dict[str, SDValue] = {
    'editor': SDValueString.sNew('color'),
    'min': SDValueFloat.sNew(0.25),
    'max': SDValueFloat.sNew(0.75),
    'clamp': SDValueBool.sNew(True),
    'label': SDValueString.sNew('Its tint'),
}
for name, value in annotations.items():
    g.setPropertyAnnotationValueFromId(tint, name, value)
listed = {a.getId() for a in g.getPropertyAnnotations(tint)}
read = {name: g.getPropertyAnnotationValueFromId(tint, name) for name in annotations}
print('annotations | %r' % {name: held(value) for name, value in read.items() if name in listed})

file = package.getFilePath()
pm.saveCopyOfPackageAs(package, ARGS['copy'])
print(
    'copy | written %r, the package on its own file %r' % (os.path.isfile(ARGS['copy']), package.getFilePath() == file)
)

g.compute()
node = cast(SDNode, g.getNodeFromId(ARGS['node']))
output = next(iter(node.getProperties(SDPropertyCategory.Output)))
image = node.getPropertyValue(output)
texture = image.get() if isinstance(image, SDValueTexture) else None
if texture is not None:
    texture.save(ARGS['image'])
print('image | written %r' % os.path.isfile(ARGS['image']))

before = {r.getUrl() for r in package.getChildrenResources(True)}
bitmap = SDResourceBitmap.sNewFromFile(package, ARGS['image'], EmbedMethod.Linked)
shown = cast(SDNode, g.newInstanceNode(bitmap))
referred = shown.getReferencedResource() is not None
added = {r.getUrl() for r in package.getChildrenResources(True)} - before
bitmap.delete()
gone = {r.getUrl() for r in package.getChildrenResources(True)} == before
kept: SDNode | None = g.getNodeFromId(shown.getIdentifier())
print(
    'deleted | %d added and gone %r, its node kept %r, referring to it %r then %r, the image file kept %r'
    % (
        len(added),
        gone,
        bool(kept),
        referred,
        bool(kept and kept.getReferencedResource()),
        os.path.isfile(ARGS['image']),
    )
)
