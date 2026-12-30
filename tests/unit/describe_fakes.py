"""A compositing graph as describe_graph, describe_frame, describe_upstream, describe_summary and describe_selected read
it, for test_describe_parts.py, test_describe_summary.py, test_describe_objects.py and test_describe_selected.py: its
nodes, their kinds, centres, connections and functions, its frames, comments and pins, and its package with its graphs
and function graphs. test_delete_function.py and test_same_identifier.py read its function graphs by name."""

import sys
from collections.abc import Sequence
from types import SimpleNamespace

import pytest

from conftest import FakeOutput


class Input:
    """Stands for a node's connectable input."""

    def __init__(self, identifier: str) -> None:
        self.identifier = identifier

    def getId(self) -> str:
        return self.identifier

    def isConnectable(self) -> bool:
        return True


class Parameter(Input):
    """Stands for a node's parameter, which no connection reaches: its label, as Designer's Properties panel shows it,
    its value, and its default, 0."""

    def __init__(self, identifier: str, label: str = '', value: float = 0) -> None:
        super().__init__(identifier)
        self.label, self.value = label, value

    def isConnectable(self) -> bool:
        return False

    def getLabel(self) -> str:
        return self.label

    def getDefaultValue(self) -> SimpleNamespace:
        return SimpleNamespace(get=lambda: 0)


class GraphInput(Parameter):
    """Stands for a graph's input, with the group its Properties panel shows it in, '' for none."""

    def __init__(self, identifier: str, label: str = '', group: str = '') -> None:
        super().__init__(identifier, label)
        self.group = group


class Output(Input):
    """Stands for a node's output."""


class Connection:
    """Stands for a connection of a node, read from that node's side: the other end is the node feeding it, for one into
    an input, or the node it feeds, for one of an output (GUIDE.md, the scripting part)."""

    def __init__(self, other: 'Node') -> None:
        self.other = other

    def getInputPropertyNode(self) -> 'Node':
        return self.other

    def getInputProperty(self) -> Input:
        return Input('unique_filter_output')


class Package:
    """Stands for SDPackage: its file ('' for one never saved), its UID, its resources, the graphs and function graphs it
    holds, and how often they were listed."""

    def __init__(self, path: str = '/work/wall.sbs', uid: str = '1') -> None:
        self.path, self.uid, self.resources = path, uid, list[object]()
        self.listed = 0

    def getFilePath(self) -> str:
        return self.path

    def getUID(self) -> str:
        return self.uid

    def getChildrenResources(self, recursive: bool) -> list[object]:
        self.listed += 1
        return self.resources


class Body:
    """Stands for a function's own graph, which no package lists: a node's parameter's, or an FX-Map's graph, which has
    no identifier."""

    def __init__(self, nodes: list['Node']) -> None:
        self.nodes = nodes

    def getIdentifier(self) -> str:
        return ''

    def getNodes(self) -> list['Node']:
        return self.nodes

    def getPackage(self) -> Package:
        return Package()


class Function(Body):
    """Stands for SDSBSFunctionGraph, a function graph of a package, calling `calls`. The summary's fixture sets the
    helpers' SDSBSFunctionGraph to this class."""

    def __init__(self, identifier: str, package: Package, calls: list['Function'] | None = None) -> None:
        super().__init__(calling(*(calls or [])))
        self.identifier, self.package = identifier, package
        package.resources.append(self)

    def getIdentifier(self) -> str:
        return self.identifier

    def getPackage(self) -> Package:
        return self.package


def calling(*functions: Function) -> list['Node']:
    """A function's nodes calling `functions`: an instance node of each."""
    return [Node('call_%s' % f.getIdentifier(), kind='function::instance', resource=f) for f in functions]


class InFolder(Function):
    """Stands for a function graph of a package, in its folder `folder` ('fold/') or in none (''), with no input and no
    output node. delete() takes it out of the package."""

    def __init__(
        self, identifier: str, package: Package, calls: list[Function] | None = None, folder: str = ''
    ) -> None:
        super().__init__(identifier, package, calls)
        self.folder = folder

    def getUrl(self) -> str:
        return 'pkg:///%s%s?dependency=1' % (self.folder, self.identifier)

    def getProperties(self, category: object) -> list[Input]:
        return []

    def getOutputNodes(self) -> list['Node']:
        return []

    def delete(self) -> None:
        self.package.resources.remove(self)


class Resource:
    """Stands for a resource a node refers to that is no graph: a bitmap's, an SVG's or a text's font."""

    def __init__(self, identifier: str) -> None:
        self.identifier = identifier

    def getIdentifier(self) -> str:
        return self.identifier


class Node:
    """Stands for a node: its id, its definition (`kind`, under sbs::compositing unless it names its module), its
    centre, the node connected into each of its inputs, its parameters' functions, the resource it refers to, for an
    output node its identifier and usages, and its parameters without a function, or with a label. `fed`: the nodes made
    since that it is connected into, one for each connection."""

    def __init__(
        self,
        identifier: str,
        inputs: dict[str, 'Node'] | None = None,
        x: float = 0,
        y: float = 0,
        kind: str = 'blend',
        resource: object = None,
        functions: dict[str, Body] | None = None,
        output: tuple[str, tuple[str, ...]] | None = None,
        parameters: Sequence[Parameter] = (),
    ) -> None:
        self.identifier, self.inputs, self.x, self.y = identifier, inputs or {}, x, y
        self.kind, self.resource, self.functions, self.output = kind, resource, functions or {}, output
        self.parameters = parameters
        self.properties_read = self.functions_read = self.outputs_read = 0
        self.fed: list[Node] = []
        for feeding in self.inputs.values():
            feeding.fed.append(self)

    def getIdentifier(self) -> str:
        return self.identifier

    def getPosition(self) -> SimpleNamespace:
        return SimpleNamespace(x=self.x, y=self.y)

    def getReferencedResource(self) -> object:
        return self.resource

    def getDefinition(self) -> SimpleNamespace:
        definition = 'sbs::' + self.kind if '::' in self.kind else 'sbs::compositing::' + self.kind
        return SimpleNamespace(getId=lambda: definition)

    def getProperties(self, category: object) -> list[Input]:
        if (
            category is sys.modules['sd'].SDPropertyCategory.Output
        ):  # the one faked sd module (conftest's faked_helpers)
            self.outputs_read += 1
            return [Output('unique_filter_output')]
        self.properties_read += 1
        labelled = {p.getId() for p in self.parameters}
        driven = (Parameter(p) for p in self.functions if p not in labelled)
        return [*(Input(i) for i in self.inputs), *driven, *self.parameters]

    def getPropertyConnections(self, prop: Input) -> list[Connection]:
        if isinstance(prop, Output):
            return [Connection(n) for n in self.fed]
        return [Connection(self.inputs[prop.getId()])]

    def getPropertyValue(self, prop: Parameter) -> SimpleNamespace:
        return SimpleNamespace(get=lambda: prop.value)

    def getPropertyFromId(self, identifier: str, category: object) -> None:
        """A call has no constant, the one property read so."""

    def getPropertyGraph(self, prop: Parameter) -> Body | None:
        self.functions_read += 1
        return self.functions.get(prop.getId())

    def getAnnotationPropertyValueFromId(self, key: str) -> SimpleNamespace | None:
        if self.output is None:
            return None
        identifier, usages = self.output
        return (
            SimpleNamespace(get=lambda: identifier)
            if key == 'identifier'
            else FakeOutput(*usages).getAnnotationPropertyValueFromId(key)
        )


class Frame:
    """Stands for SDGraphObjectFrame: its title, its top-left corner, its size, its colour, the one add_frame gives a
    frame without one unless given (_FRAME_COLOR, designer_helpers/layout.py), and its description."""

    def __init__(
        self,
        title: str,
        position: tuple[float, float],
        size: tuple[float, float],
        color: tuple[float, float, float, float] = (0.1, 0.55, 1.0, 0.25),
        description: str = '',
    ) -> None:
        self.title, self.position, self.size, self.color = title, position, size, color
        self.description = description

    def getTitle(self) -> str:
        return self.title

    def getDescription(self) -> str:
        return self.description

    def getPosition(self) -> SimpleNamespace:
        return SimpleNamespace(x=self.position[0], y=self.position[1])

    def getSize(self) -> SimpleNamespace:
        return SimpleNamespace(x=self.size[0], y=self.size[1])

    def getColor(self) -> SimpleNamespace:
        r, g, b, a = self.color
        return SimpleNamespace(r=r, g=g, b=b, a=a)


class Comment:
    """Stands for SDGraphObjectComment: its text, its top-left corner, and the node it is attached to, if any. A
    node's comment gives its corner from the node's centre, as Designer does (GUIDE.md, Nodes and graphs)."""

    def __init__(self, text: str, position: tuple[float, float], node: Node | None = None) -> None:
        self.text, self.position, self.node = text, position, node

    def getDescription(self) -> str:
        return self.text

    def getPosition(self) -> SimpleNamespace:
        return SimpleNamespace(x=self.position[0], y=self.position[1])

    def getParent(self) -> Node | None:
        return self.node


class Pin:
    """Stands for SDGraphObjectPin, which the helpers never read: a read of one raises AttributeError."""


def fake_graph_objects(monkeypatch: pytest.MonkeyPatch) -> None:
    """sd's frame, comment and pin classes the fakes above, in the one faked sd module of conftest's faked_helpers."""
    sd = sys.modules['sd']
    for name, fake in (('SDGraphObjectFrame', Frame), ('SDGraphObjectComment', Comment), ('SDGraphObjectPin', Pin)):
        monkeypatch.setitem(vars(sd), name, fake)


class Graph:
    """Stands for a compositing graph: its nodes, in the graph's order, its frames, comments and pins in theirs, its
    package, which lists it (a package of its own unless given), its $outputsize, log2 of each side, and its folder in
    the package ('fold/') or none (''), and its inputs. Without a size, describe_graph and the summary skip its line.
    The summary's fixture sets the helpers' SDSBSCompGraph to this class."""

    def __init__(
        self,
        nodes: list[Node],
        objects: Sequence[Frame | Comment | Pin] = (),
        identifier: str = 'G',
        package: Package | None = None,
        size: tuple[int, int] | None = None,
        folder: str = '',
        inputs: Sequence[GraphInput] = (),
    ) -> None:
        self.nodes, self.objects, self.identifier, self.size = nodes, list(objects), identifier, size
        self.folder, self.inputs = folder, inputs
        self.package = package or Package()
        self.package.resources.append(self)

    def getUrl(self) -> str:
        return 'pkg:///%s%s?dependency=1' % (self.folder, self.identifier)

    def getInputPropertyValueFromId(self, identifier: str) -> SimpleNamespace | None:
        if self.size is None:  # $outputsize, the one describe_graph and the summary read
            return None
        x, y = self.size
        return SimpleNamespace(get=lambda: SimpleNamespace(x=x, y=y))

    def getProperties(self, category: object) -> list[Parameter]:
        return [Parameter('$outputsize'), *self.inputs]

    def getPropertyFromId(self, identifier: str, category: object) -> GraphInput | None:
        return next((i for i in self.inputs if i.getId() == identifier), None)

    def getPropertyAnnotationValueFromId(self, prop: GraphInput, key: str) -> SimpleNamespace | None:
        """An input's group, the one annotation read so in the tests."""
        assert key == 'group'
        return SimpleNamespace(get=lambda: prop.group) if prop.group else None

    def getIdentifier(self) -> str:
        return self.identifier

    def getPackage(self) -> Package:
        return self.package

    def getNodes(self) -> list[Node]:
        return self.nodes

    def getOutputNodes(self) -> list[Node]:
        return [n for n in self.nodes if n.kind == 'output']

    def getNodeFromId(self, identifier: str) -> Node | None:
        return next((n for n in self.nodes if n.identifier == identifier), None)

    def getGraphObjects(self) -> list[Frame | Comment | Pin]:
        return self.objects
