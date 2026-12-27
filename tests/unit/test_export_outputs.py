"""export_outputs' second compute (REVIEW.md HLP-101), and its output nodes holding a value, with sd and PySide6 faked.
The live self-test reaches the first in measure/checks.py, the second in measure/values.py."""

import types
from pathlib import Path
from unittest import mock

import pytest

OUT = object()


@pytest.fixture
def helpers(faked_helpers: types.ModuleType) -> types.ModuleType:
    module = faked_helpers
    vars(module)['SDPropertyCategory'] = types.SimpleNamespace(Output=OUT, Input=object())
    return module


def _graph(helpers: types.ModuleType, computes_with_no_image: float) -> mock.MagicMock:
    """A graph of one output node, 'out', whose texture appears after that many computes."""
    graph = mock.MagicMock()
    computed = [0]
    graph.compute.side_effect = lambda: computed.__setitem__(0, computed[0] + 1)
    texture = mock.MagicMock()
    texture.getSize.return_value = types.SimpleNamespace(x=4, y=4)
    node = mock.MagicMock()
    node.getAnnotationPropertyValueFromId.return_value.get.return_value = 'out'
    node.getProperties.return_value = [mock.MagicMock()]
    node.getPropertyValue.side_effect = lambda prop: mock.MagicMock(
        **{'get.return_value': texture if computed[0] > computes_with_no_image else None}
    )
    graph.getOutputNodes.return_value = [node]
    vars(helpers)['find_graph'] = lambda identifier: graph
    return graph


def test_an_output_with_no_image_after_the_first_compute_gets_a_second(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    graph = _graph(helpers, computes_with_no_image=1)
    helpers.export_outputs('G', str(tmp_path))
    out = capsys.readouterr().out
    assert graph.compute.call_count == 2
    assert 'out.png' in out and 'computed no image' not in out, out


def test_outputs_with_an_image_are_computed_once(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    graph = _graph(helpers, computes_with_no_image=0)
    helpers.export_outputs('G', str(tmp_path))
    assert graph.compute.call_count == 1 and 'out.png' in capsys.readouterr().out


def test_an_output_still_with_no_image_is_said_after_the_second_compute(
    helpers: types.ModuleType, tmp_path: Path
) -> None:
    graph = _graph(helpers, computes_with_no_image=float('inf'))
    with pytest.raises(RuntimeError, match='computed no image: out'):
        helpers.export_outputs('G', str(tmp_path))
    assert graph.compute.call_count == 2


def _holding_a_value(name: str) -> mock.MagicMock:
    """An output node named `name` fed by a Value Processor: its output is a float, which has no save()."""
    prop = mock.MagicMock(**{'getType.return_value.getId.return_value': 'float'})
    node = mock.MagicMock(**{'getProperties.return_value': [prop]})
    node.getAnnotationPropertyValueFromId.return_value.get.return_value = name
    node.getPropertyValue.return_value.get.return_value = 0.5
    return node


def test_an_output_holding_a_value_is_named_and_the_images_are_exported(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    graph = _graph(helpers, computes_with_no_image=0)
    graph.getOutputNodes.return_value.append(_holding_a_value('scale'))
    helpers.export_outputs('G', str(tmp_path))
    out = capsys.readouterr().out
    assert out.startswith('exported 1 file(s)') and 'out.png' in out and graph.compute.call_count == 1
    assert out.splitlines()[-1] == 'one value, not an image, not exported (node_stats gives it): scale'


def test_only_outputs_holding_a_value_is_refused_naming_them(helpers: types.ModuleType, tmp_path: Path) -> None:
    graph = _graph(helpers, computes_with_no_image=0)
    graph.getOutputNodes.return_value.append(_holding_a_value('scale'))
    said = r"no outputs exported \(names \['scale'\]; the outputs: out, scale; one value, not an image: scale\)"
    with pytest.raises(RuntimeError, match=said):
        helpers.export_outputs('G', str(tmp_path), ['scale'])
