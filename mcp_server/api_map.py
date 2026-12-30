"""What Designer does that no tool here does: needs in a material artist's words, each with the names in Designer's Python
API that do it. search_api searches these lines, as Adobe's text often lacks the word: it never says `variant`. The
signatures aren't here: search_api reads them from the user's own Designer.

When a line goes in or out: .claude/rules/docs.md, the table. A line names no node, and gives no setting as advice for a
material.
The discovery category checks that Designer has every name (check_designer_has_every_name_of_the_api_map). It also does
what each line says (check_the_api_maps_lines_do_what_they_say): a new line gets its own there."""

from typing import NamedTuple


class Need(NamedTuple):
    """A need; the classes, methods and enum values that do it, each under the class that defines it (`SDGraph.newNode`);
    and a short hint, or ''."""

    need: str
    names: tuple[str, ...]
    hint: str = ''


NEEDS = (
    Need(
        "presets, named variants of a graph's inputs: made, read, changed, deleted",
        (
            'SDSBSCompGraph.newPreset',
            'SDSBSCompGraph.getPresets',
            'SDSBSCompGraph.deletePreset',
            'SDSBSCompGraphPreset.addInput',
            'SDSBSCompGraphPreset.getInputs',
            'SDGraphPresetInput.setValue',
        ),
        'no method applies a preset: set its values on the inputs of one instance node, or on those of the graph, which '
        'are the defaults of every instance; addInput adds a second input when the preset has it already; neither '
        'addInput nor setValue refuses a value of the wrong type',
    ),
    Need(
        "an exposed input's widget (a colour picker), range, clamp or label, changed in place",
        ('SDResource.setPropertyAnnotationValueFromId', 'SDResource.getPropertyAnnotations'),
        "the annotations 'editor' ('color'), 'min', 'max', 'clamp', 'label'",
    ),
    Need(
        'a copy of the open package saved beside it, the package staying on its own file',
        ('SDPackageMgr.saveCopyOfPackageAs',),
        'the call waits on a dialog when the package uses one never saved',
    ),
    Need(
        "any node's image saved to a file",
        ('SDSBSCompGraph.compute', 'SDNode.getPropertyValue', 'SDValueTexture.get', 'SDTexture.save'),
        'only a node that feeds an output node is sure to have an image',
    ),
    Need(
        'a leftover resource of the package deleted, such as an image',
        ('SDPackage.getChildrenResources', 'SDResource.delete'),
        'a node that uses it stays, without it',
    ),
)
