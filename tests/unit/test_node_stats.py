"""node_stats' numbers as text: points, min and max with every digit a 32-bit float holds, and the value of an output that
gives one instead of an image, such as a Value Processor's. The server's part runs through a fake bridge, and the
helpers' with sd and PySide6 faked. The live self-test reads real nodes (measure/values.py)."""

import json
import types
from collections.abc import Callable
from types import SimpleNamespace
from unittest import mock

import numpy as np
import numpy.typing as npt
import pytest
from test_default_output import _pixels_bridge, dump_arguments

from conftest import fake_bridge, server
from server_tools import measure

OUT = object()
VALUE_PROCESSOR = '1 valueprocessor.unique_filter_output'


def test_two_values_one_last_bit_apart_print_differently(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str]
) -> None:
    # ROADMAP item 146: both printed 0.5000
    pixels = np.array([[[0.5], [np.nextafter(np.float32(0.5), np.float32(0))]]], np.float32)
    _pixels_bridge(monkeypatch, '', temp_folders, {'1': ('LUM32F', pixels)})
    assert server.node_stats('1', points=[[0, 0], [1, 0]]).splitlines() == [
        '1 m.basecolor: 2x1 LUM32F',
        'L: min 0.49999997  max 0.5  mean 0.5000  std 0.0000',
        'pixel (0,0): L=0.5',
        'pixel (1,0): L=0.49999997',
    ]


@pytest.mark.parametrize(
    ('fmt', 'stored', 'shown'),
    [
        ('LUM8', np.uint8(200), '0.78431374'),
        ('LUM8', np.uint8(255), '1.0'),
        ('LUM16', np.uint16(1), '1.5259022e-05'),
        ('LUM16', np.uint16(32768), '0.5000076'),
        ('LUM16F', np.float16(0.1), '0.099975586'),  # what the half float holds, not the 0.1 it was made from
        ('LUM32F', np.float32(0.1), '0.1'),  # a float64's digits would read 0.10000000149011612
        ('LUM32F', np.float32(-0.0), '-0.0'),
        ('LUM32F', np.float32(1234567), '1234567.0'),  # numpy 2.5 writes 1.234567e+06
        ('LUM32F', np.float32(16777216), '16777216.0'),
        ('LUM32F', np.float32(3e20), '3e+20'),
        ('LUM32F', np.float32(1e-7), '1e-07'),
        ('LUM32F', np.float32('inf'), 'inf'),
        ('LUM32F', np.float32('-inf'), '-inf'),
        ('LUM32F', np.float32('nan'), 'nan'),
    ],
)
@pytest.mark.filterwarnings('ignore:invalid value encountered:RuntimeWarning')  # the std of an infinite pixel
def test_a_point_min_and_max_print_every_digit(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], fmt: str, stored: measure.PixelDtype, shown: str
) -> None:
    pixels: npt.NDArray[measure.PixelDtype] = np.array([[[stored]]])
    _pixels_bridge(monkeypatch, '', temp_folders, {'1': (fmt, pixels)})
    lines = server.node_stats('1', points=[[0, 0]]).splitlines()
    assert lines[1].startswith('L: min %s  max %s  mean ' % (shown, shown)) and lines[2] == 'pixel (0,0): L=%s' % shown


def test_every_value_of_a_16_bit_image_prints_apart() -> None:
    # and with it an 8-bit one's: each v / 255 is a 16-bit value too, 257 * v / 65535
    assert len({measure._every_digit(v / 65535) for v in range(65536)}) == 65536


def _value_bridge(monkeypatch: pytest.MonkeyPatch, kind: str, value: object, note: str = '') -> list[bool]:
    """dump_node_pixels faked for an output giving a value: it prints `note`, then the VALUE= line, and refuses a call
    that doesn't ask for a value, as the helpers do. Returns whether each call asked (its last argument), as they
    come."""
    asked: list[bool] = []

    def bridge(code: str) -> str:
        asked.append(dump_arguments(code)[-1])
        if not asked[-1]:
            raise server.ToolError('gives one value')
        return '%s\nVALUE=%s\n' % (note, json.dumps({'node': VALUE_PROCESSOR, 'type': kind, 'value': value}))

    fake_bridge(monkeypatch, bridge)
    return asked


@pytest.mark.parametrize(
    ('kind', 'value', 'first', 'shown'),
    [
        ('bool', True, 'one value, a bool', 'true'),
        ('bool', False, 'one value, a bool', 'false'),
        ('int', -5, 'one value, an int', '-5'),
        ('int2', [1, 0], 'one value, an int2', '1, 0'),
        ('int3', [1, 2, 2147483647], 'one value, an int3', '1, 2, 2147483647'),
        ('int4', [1, 2, 3, 4], 'one value, an int4', '1, 2, 3, 4'),
        ('float', float(np.float32(0.1)), 'one value, a float', '0.1'),
        ('float', 1.0, 'one value, a float', '1.0'),
        ('float2', [0.4999999701976776, 0.5], 'one value, a float2', '0.49999997, 0.5'),
        ('float3', [float(np.float32(1 / 3)), 0.0, -0.0], 'one value, a float3', '0.33333334, 0.0, -0.0'),
        ('float4', [1e20, 0.5, 0.25, 1.0], 'one value, a float4', '1e+20, 0.5, 0.25, 1.0'),
        ('string', 0.0, 'one value, a string, for which Designer holds 0', '0.0'),  # REVIEW.md HLP-487
    ],
)
def test_an_output_giving_a_value_prints_it_by_its_type(
    monkeypatch: pytest.MonkeyPatch, kind: str, value: object, first: str, shown: str
) -> None:
    _value_bridge(monkeypatch, kind, value)
    assert server.node_stats('1').splitlines() == ['%s: %s' % (VALUE_PROCESSOR, first), 'value: %s' % shown]


def test_a_value_carries_the_note_of_the_output_taken(monkeypatch: pytest.MonkeyPatch) -> None:
    note = "no output given: 'a', the first of 2 (a, b); pass output to pick another"
    _value_bridge(monkeypatch, 'int', 3, note)
    assert server.node_stats('1').splitlines() == ['%s: one value, an int' % VALUE_PROCESSOR, note, 'value: 3']


@pytest.mark.parametrize(
    ('call', 'asked'),
    [
        (lambda: server.node_stats('1'), True),
        (lambda: server.node_stats('1', points=[], against_output='x', tolerance=0.5), True),
        (lambda: server.node_stats('1', region=[0, 0, 1, 1]), False),
        (lambda: server.node_stats('1', points=[[0, 0]]), False),
        (lambda: server.node_stats('1', against='2'), False),
        (lambda: server.check_tiling('1'), False),
    ],
    ids=['alone', 'what asks for no pixel', 'region', 'points', 'against', 'check_tiling'],
)
def test_a_value_is_asked_for_only_where_no_pixels_are(
    monkeypatch: pytest.MonkeyPatch, call: Callable[[], str], asked: bool
) -> None:
    calls = _value_bridge(monkeypatch, 'int', 3)
    if asked:
        call()
    else:
        with pytest.raises(server.ToolError, match='gives one value'):
            call()
    assert calls == [asked]


type Held = bool | int | float | SimpleNamespace  # a value as sd gives it, a vector as a struct
VALUES: dict[str, Held] = {
    'bool': True,
    'int': 7,
    'float': 0.5,
    'int2': SimpleNamespace(x=1, y=2),
    'float3': SimpleNamespace(x=0.10000000149011612, y=0.5, z=1.0),
    'string': 0.0,  # a Value Processor's whose function gives one, as Designer holds it (REVIEW.md HLP-487)
}


def _giving(helpers: types.ModuleType, kind: str, value: Held) -> mock.MagicMock:
    """A graph holding a node '7' whose one output is of type `kind` and gives `value` once computed, for find_graph."""
    vars(helpers)['SDPropertyCategory'] = SimpleNamespace(Output=OUT, Input=object())
    prop = mock.MagicMock(**{'getId.return_value': 'result', 'getType.return_value.getId.return_value': kind})
    node = mock.MagicMock(**{'getIdentifier.return_value': '7', 'getProperties.return_value': [prop]})
    node.getPropertyValue.return_value.get.return_value = value
    graph = mock.MagicMock()
    vars(helpers).update(find_graph=lambda identifier: graph, _node=lambda g, ident: node)
    vars(helpers)['node_kind'] = lambda n: 'instance:constant'
    return graph


@pytest.mark.parametrize('kind', VALUES)
def test_the_helpers_print_a_value_with_its_type_unrounded(
    faked_helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], kind: str
) -> None:
    value = VALUES[kind]
    _giving(faked_helpers, kind, value)
    faked_helpers.dump_node_pixels('7', 'nowhere.raw', 'G', None, True)
    held = list(vars(value).values()) if isinstance(value, SimpleNamespace) else value
    printed: object = json.loads(capsys.readouterr().out.removeprefix('VALUE='))
    assert printed == {'node': '7 instance:constant.result', 'type': kind, 'value': held}


REFUSED = (
    r'^7 instance:constant\.result gives one value \(float\), not an image, so it has no pixels\. '
    r'node_stats gives the value, without region, points and against$'
)


@pytest.mark.parametrize(
    'read',
    [
        lambda helpers: helpers.dump_node_pixels('7', 'nowhere.raw', 'G', None, False),
        lambda helpers: helpers.save_node_output('7', 'nowhere.png', 'G', None),
        lambda helpers: helpers._output_to_read(helpers._node(None, '7'), 'result'),
    ],
    ids=['pixels', 'preview', "a fit's view"],
)
def test_the_helpers_refuse_a_value_where_an_image_is_read(
    faked_helpers: types.ModuleType, read: Callable[[types.ModuleType], None]
) -> None:
    graph = _giving(faked_helpers, 'float', 0.5)
    with pytest.raises(RuntimeError, match=REFUSED):
        read(faked_helpers)
    graph.compute.assert_not_called()


@pytest.mark.parametrize(('kind', 'what'), [('SDTypeTexture', 'texture'), ('float', 'value')])
def test_an_output_computing_nothing_is_said_to_give_what_it_should_hold(
    faked_helpers: types.ModuleType, kind: str, what: str
) -> None:
    # REVIEW.md HLP-460: one line for both, "produced no texture or value"
    graph = _giving(faked_helpers, kind, 0.5)
    faked_helpers._node(graph, '7').getPropertyValue.return_value = None
    with pytest.raises(RuntimeError, match=r'^node 7 produced no %s \(are its inputs connected\?\)$' % what):
        faked_helpers.dump_node_pixels('7', 'nowhere.raw', 'G', None, True)
