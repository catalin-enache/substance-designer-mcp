"""apply_edits' add_input, a graph input that drives nothing (designer_helpers/graph_inputs.py), and what it shares with
expose, with sd faked; and how list_graph_inputs gives an overridable graph's default size. What Designer does with such an input: tests/test_all_tools/inputs/added_inputs.py."""

import sys
import types
from types import SimpleNamespace
from unittest import mock

import pytest

from project_constants import Json

# each type of input, a default, and the value it is set to: its class, and what that is made from
DEFAULTS: dict[str, tuple[Json, str, object]] = {
    'bool': (True, 'SDValueBool', True),
    'int': (3, 'SDValueInt', 3),
    'int2': ([1, 2], 'SDValueInt2', (1, 2)),
    'int3': ([1, 2, 3], 'SDValueInt3', (1, 2, 3)),
    'int4': ([1, 2, 3, 4], 'SDValueInt4', (1, 2, 3, 4)),
    'float': (0.25, 'SDValueFloat', 0.25),
    'float2': ([0.25, 0.5], 'SDValueFloat2', (0.25, 0.5)),
    'float3': ([0.25, 0.5, 1], 'SDValueFloat3', (0.25, 0.5, 1.0)),
    'float4': ([0.25, 0.5, 1, 0], 'SDValueFloat4', (0.25, 0.5, 1.0, 0.0)),
    'ColorRGBA': ([0.25, 0.5, 1], 'SDValueColorRGBA', (0.25, 0.5, 1.0, 1.0)),
    'string': ('oak', 'SDValueString', 'oak'),
}
RANGE: dict[str, Json] = {'min': 0, 'max': 8, 'step': 2}


class Held:
    """Stands for an SDValue: its class's name, and what it was made from."""

    def __init__(self, kind: str, held: object) -> None:
        self.kind, self.held = kind, held

    def get(self) -> object:
        return self.held


class Graph:
    """Stands for a graph: its inputs by the ids it gave them, each one's value and settings, and the ids of those
    deleted. `renames` holds the ids Designer changes."""

    def __init__(self) -> None:
        self.inputs: dict[str, mock.MagicMock] = {}
        self.values: dict[str, Held] = {}
        self.settings: dict[str, dict[str, tuple[str, object]]] = {}
        self.deleted: list[str] = []
        self.renames: dict[str, str] = {}
        self.getNodes = mock.MagicMock()

    def getPropertyFromId(self, pid: str, category: object) -> mock.MagicMock | None:
        return self.inputs.get(pid)

    def newProperty(self, pid: str, of: mock.MagicMock, category: object) -> mock.MagicMock:
        made = self.renames.get(pid, pid)
        self.inputs[made] = mock.MagicMock(**{'getId.return_value': made, 'getType.return_value': of})
        return self.inputs[made]

    def setPropertyValue(self, prop: mock.MagicMock, value: Held) -> None:
        self.values[prop.getId()] = value

    def getPropertyValue(self, prop: mock.MagicMock) -> Held:
        return self.values[prop.getId()]

    def setPropertyAnnotationValueFromId(self, prop: mock.MagicMock, key: str, value: Held) -> None:
        self.settings.setdefault(prop.getId(), {})[key] = value.kind, value.held

    def deleteProperty(self, prop: mock.MagicMock) -> None:
        self.deleted.append(prop.getId())
        del self.inputs[prop.getId()]


@pytest.fixture
def helpers(faked_helpers: types.ModuleType) -> types.ModuleType:
    """The shared faked helpers (conftest), with sd's types and values telling what they are."""
    fake = sys.modules['sd.api.sdtypefloat']
    for type_id, (_, value_class, _) in DEFAULTS.items():
        type_class = 'SDTypeColorRGBA' if type_id == 'ColorRGBA' else 'SDType' + type_id[0].upper() + type_id[1:]
        getattr(fake, type_class).sNew.side_effect = lambda t=type_id: mock.MagicMock(**{'getId.return_value': t})
        getattr(fake, value_class).sNew.side_effect = lambda held, kind=value_class: Held(kind, held)
        if type_id[-1].isdigit() or type_id == 'ColorRGBA':
            getattr(fake, type_id).side_effect = lambda *held: held
    vars(faked_helpers)['_graph_to_edit'] = lambda g: g
    return faked_helpers


def add(helpers: types.ModuleType, g: Graph, input_id: str, type_id: str, **fields: Json) -> None:
    helpers.apply_edits(g, [{'op': 'add_input', 'input_id': input_id, 'type': type_id, **fields}])


def test_it_takes_every_type_expose_does(helpers: types.ModuleType) -> None:
    assert set(DEFAULTS) == set(helpers._GETTERS)


@pytest.mark.parametrize('type_id', DEFAULTS)
def test_an_input_holds_its_default(helpers: types.ModuleType, type_id: str) -> None:
    default, value_class, held = DEFAULTS[type_id]
    g = Graph()
    add(helpers, g, 'base_tint', type_id, default=default)
    assert list(g.inputs) == ['base_tint'] and g.inputs['base_tint'].getType().getId() == type_id
    assert (g.values['base_tint'].kind, g.values['base_tint'].held) == (value_class, held)
    assert g.settings == {'base_tint': {'label': ('SDValueString', 'Base tint')}}


@pytest.mark.parametrize('type_id', DEFAULTS)
def test_without_a_default_it_starts_at_zero(helpers: types.ModuleType, type_id: str) -> None:
    # an input Designer just made holds no value at all, for each type (measured), and list_graph_inputs shows None
    value_class, held = DEFAULTS[type_id][1:]
    g = Graph()
    add(helpers, g, 'k', type_id)
    zero = (0,) * len(held) if isinstance(held, tuple) else '' if type_id == 'string' else 0
    assert (g.values['k'].kind, g.values['k'].held) == (value_class, zero)


@pytest.mark.parametrize(('type_id', 'number'), [('int2', 'SDValueInt'), ('float', 'SDValueFloat')])
def test_its_settings_are_set_as_exposes_are(helpers: types.ModuleType, type_id: str, number: str) -> None:
    g = Graph()
    add(helpers, g, 'k', type_id, label='Amount', group='Wear', **RANGE)
    assert g.settings['k'] == {
        'label': ('SDValueString', 'Amount'),
        'group': ('SDValueString', 'Wear'),
        'min': (number, 0),
        'max': (number, 8),
        'step': (number, 2),
    }


@pytest.mark.parametrize(
    ('asked', 'made', 'changed'),
    [('amount', 'amount', ''), ('a b', 'a_b', "; Designer changed the id asked, 'a b'")],
    ids=['kept', 'changed'],
)
def test_the_result_names_the_input_designer_made(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], asked: str, made: str, changed: str
) -> None:
    g = Graph()
    g.renames = {'a b': 'a_b'}
    add(helpers, g, asked, 'float', default=0.25)
    line = (
        'added graph input %r (float, default 0.25)%s; a .sbsar leaves it out until a node feeding an output reads it'
        % (
            made,
            changed,
        )
    )
    assert capsys.readouterr().out.splitlines()[0] == line


TYPES = 'float, float2, float3, float4, ColorRGBA, int, int2, int3, int4, bool, string'
NO_RANGE = 'a %s input takes no min, max or step'
REFUSED: dict[str, tuple[str, str, dict[str, Json], str]] = {
    'an id taken': ('taken', 'float', {}, "graph already has an input 'taken'; pick another input_id"),
    'no such type': ('k', 'colour', {}, "no graph input is of type 'colour': give one of " + TYPES),
    'three numbers for four': ('k', 'float4', {'default': [1, 2, 3]}, 'k expects 4 values'),
    'a default not whole': ('k', 'int', {'default': 1.5}, 'k is an integer parameter; 1.5 is not a whole number'),
    **{
        '%s on a %s' % (key, type_id): ('k', type_id, {key: RANGE[key]}, NO_RANGE % type_id)
        for type_id in ('bool', 'string')
        for key in RANGE
    },
}


@pytest.mark.parametrize(('input_id', 'type_id', 'fields', 'why'), REFUSED.values(), ids=REFUSED)
def test_a_refusal_comes_before_any_input_is_made(
    helpers: types.ModuleType, input_id: str, type_id: str, fields: dict[str, Json], why: str
) -> None:
    g = Graph()
    g.inputs['taken'] = mock.MagicMock()
    with pytest.raises(RuntimeError) as raised:
        add(helpers, g, input_id, type_id, **fields)
    assert str(raised.value) == 'op 0 (add_input) failed: ' + why
    assert list(g.inputs) == ['taken'] and not g.deleted


@pytest.mark.parametrize('type_id', ['bool', 'string'])
@pytest.mark.parametrize('setting', ['minimum', 'maximum', 'step'])
def test_expose_refuses_that_range_too(helpers: types.ModuleType, type_id: str, setting: str) -> None:
    # Designer's own words were SDApiError.InvalidValue
    g, node, prop = Graph(), mock.MagicMock(), mock.MagicMock()
    prop.getId.return_value, prop.getLabel.return_value = 'p', ''
    prop.getType.return_value.getId.return_value = type_id
    node.getPropertyGraph.return_value = None
    vars(helpers).update(_node=lambda g, node_id: node, _parameter=lambda n, node_id, pid: prop)
    with pytest.raises(RuntimeError, match='^%s$' % (NO_RANGE % type_id)):
        helpers.expose_param(g, '7', 'p', **{setting: 1})
    assert not g.inputs and not g.deleted and not node.newPropertyGraph.called


def test_a_failure_once_the_input_is_made_deletes_it_and_no_other(helpers: types.ModuleType) -> None:
    # deleting an input empties its name in every function reading it (REVIEW.md HLP-425)
    g = Graph()
    g.renames = {'a b': 'a_b_1'}
    g.inputs['a_b'] = mock.MagicMock()
    with pytest.raises(RuntimeError, match=r'takes whole numbers, not step 0\.5$'):
        add(helpers, g, 'a b', 'int', step=0.5)
    assert list(g.inputs) == ['a_b'] and g.deleted == ['a_b_1']


@pytest.mark.parametrize(
    ('width', 'said'), [(512, 'default 512 px'), (1, 'default 1 px'), (-(2**31), 'no default size set')]
)
def test_an_overridable_graph_with_no_default_size_is_said_to_have_none(
    faked_helpers: types.ModuleType, width: int, said: str
) -> None:
    # list_graph_inputs said "default -2147483648 px" of slope_blur, as Designer gives for most graphs of its library
    graph = SimpleNamespace(getDefaultParentSize=lambda: SimpleNamespace(x=width, y=width))
    assert faked_helpers._default_size(graph) == said
