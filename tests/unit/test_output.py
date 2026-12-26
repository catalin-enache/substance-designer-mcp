"""Output (server_tools/output.py): cooking, sbsrender calls and their errors, render_sbs size notes,
sbsar_info, preview_maps."""

import os
import subprocess
import tempfile
import types
from pathlib import Path
from typing import Literal, TypedDict, Unpack

import numpy as np
import pytest
from mcp.server.mcpserver import Image as MCPImage
from mcp.server.mcpserver.exceptions import ToolError
from PIL import Image

from conftest import patch_server, server, two_graphs
from server_tools.output import _Value


class _RenderOptions(TypedDict, total=False):
    """render_sbs's parameters after its two paths."""

    size_log2: int | None
    graph: str | None
    outputs: list[str] | None
    params: dict[str, _Value] | None
    output_format: str


def test_cooking_never_writes_next_to_the_users_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    sbs = tmp_path / 'mine.sbs'
    sbs.write_text('<package/>')
    (tmp_path / 'mine.sbsar').write_text('MY OWN SBSAR')
    calls: list[str] = []

    def fake_cooker(cmd: list[str], timeout: float) -> subprocess.CompletedProcess[str]:
        out = cmd[cmd.index('--output-path') + 1]
        calls.append(out)
        Path(out, 'mine.sbsar').write_text('cooked')
        return subprocess.CompletedProcess(cmd, 0, '', '')

    patch_server(monkeypatch, '_run_tool', fake_cooker)
    with server._cooked(str(sbs)) as sbsar:
        assert Path(sbsar).read_text() == 'cooked' and os.path.dirname(sbsar) != str(tmp_path)
    assert not os.path.exists(calls[0])  # temporary folder removed
    assert (tmp_path / 'mine.sbsar').read_text() == 'MY OWN SBSAR'


def test_cooker_failure_is_reported(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    patch_server(
        monkeypatch,
        '_run_tool',
        lambda cmd, timeout: type('R', (), {'returncode': 1, 'stdout': 'boom', 'stderr': ''})(),
    )
    with pytest.raises(server.ToolError, match='sbscooker failed'), server._cooked(str(tmp_path / 'x.sbs')):
        pass


def test_tool_timeout_becomes_a_tool_error() -> None:
    with pytest.raises(server.ToolError, match='did not finish within 1s'):
        server._run_tool(['sleep', '5'], 1)


def test_dark_16bit_map_is_not_brightened(tmp_path: Path) -> None:
    path = tmp_path / 'dark.png'
    Image.fromarray(np.full((4, 4), 200, np.uint16)).save(path)  # 200/65535: nearly black
    assert np.array(server._load_8bit(str(path))).max() <= 1


def _render_with(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    exposed: set[str],
    sbs_name: str = 'two_graphs.sbs',
    **kw: Unpack[_RenderOptions],
) -> tuple[str, list[str]]:
    import shutil

    from conftest import FIXTURES

    sbs = tmp_path / os.path.basename(sbs_name)
    shutil.copy(os.path.join(FIXTURES, sbs_name), sbs)
    seen: dict[str, list[str]] = {}
    patch_server(monkeypatch, 'SBSCOOKER', 'sbscooker')
    patch_server(monkeypatch, 'SBSRENDER', 'sbsrender')
    patch_server(monkeypatch, '_sbsar_contents', lambda sbsar: (exposed, ['pkg://one']))  # one graph

    class _Cooked:
        def __init__(self, path: str) -> None:
            self.path = path

        def __enter__(self) -> str:
            return str(self.path) + 'ar' if str(self.path).endswith('.sbs') else str(self.path)

        def __exit__(
            self, exc_type: type[BaseException] | None, exc: BaseException | None, tb: types.TracebackType | None
        ) -> Literal[False]:
            return False

    patch_server(monkeypatch, '_cooked', _Cooked)

    def fake_render(cmd: list[str], timeout: float) -> subprocess.CompletedProcess[str]:
        seen['cmd'] = cmd
        out = cmd[cmd.index('--output-path') + 1]
        Image.new('L', (8, 8)).save(os.path.join(out, 'height.png'))
        return subprocess.CompletedProcess(cmd, 0, '', '')

    patch_server(monkeypatch, '_run_tool', fake_render)
    # a folder of its own: a file rendered again counts as written only once its time or size changed
    text = server.render_sbs(str(sbs), tempfile.mkdtemp(dir=tmp_path), **kw)
    return text, seen['cmd']


@pytest.mark.parametrize('kind', ['sbs', 'SBSAR', 'gif', '', '.png'])
def test_a_format_sbsrender_doesnt_write_is_refused(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, kind: str) -> None:
    # sbsrender empties a file there of the output's name before it refuses one (REVIEW.md HLP-455, SRV-465)
    for tool in ('SBSCOOKER', 'SBSRENDER'):
        patch_server(monkeypatch, tool, tool.lower())
    ran: list[list[str]] = []
    patch_server(monkeypatch, '_run_tool', lambda cmd, timeout: ran.append(cmd))
    out = tmp_path / 'out'
    with pytest.raises(ToolError) as raised:
        server.render_sbs('/p/wall.sbs', str(out), output_format=kind)
    assert str(raised.value) == (
        "render_sbs doesn't write the format '%s', so nothing was rendered. It writes surface, dds, bmp, jpg, jif, jpeg, "
        'jpe, png, tga, targa, tif, tiff, wap, wbmp, wbm, psd, psb, hdr, exr, webp.' % kind
    )
    assert ran == [] and not out.exists()


@pytest.mark.parametrize('kind', ['surface', 'webp', 'PNG', 'Tif'])
def test_a_format_sbsrender_writes_reaches_it_as_given(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, kind: str
) -> None:
    cmd = _render_with(monkeypatch, tmp_path, set(), output_format=kind)[1]
    assert cmd[cmd.index('--output-format') + 1] == kind


def test_render_uses_the_graphs_default_size(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    text, cmd = _render_with(monkeypatch, tmp_path, {'$outputsize'}, graph='alpha')
    assert '$outputsize@9,9' in cmd and '--input-graph' in cmd and 'pkg://alpha' in cmd
    assert 'default parent size, 512 px' in text


@pytest.mark.parametrize('start', ['', 'pkg://', 'pkg:///'])
def test_a_graph_is_rendered_by_its_address(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, start: str) -> None:
    # sbsar_info prints pkg://, Designer and the other tools pkg:///, and sbsrender takes pkg:// alone
    size = '<options><option><name v="defaultParentSize"/><value v="%s"/></option></options>'
    (tmp_path / 'made').mkdir()
    walls = two_graphs(tmp_path / 'made', size % '9x9', size % '11x11')
    for path, log2 in (('v2/wall', 9), ('wall', 11)):
        text, cmd = _render_with(monkeypatch, tmp_path, {'$outputsize'}, walls, graph=start + path)
        assert cmd[cmd.index('--input-graph') + 1] == 'pkg://' + path
        assert '$outputsize@%d,%d' % (log2, log2) in cmd and 'default parent size, %d px' % 2**log2 in text
    text, cmd = _render_with(
        monkeypatch, tmp_path, {'$outputsize'}, 'overridable_512.sbsar', graph=start + 'probe_size'
    )
    assert cmd[cmd.index('--input-graph') + 1] == 'pkg://probe_size'
    assert "the .sbsar's own default, 256 px" in text


def test_render_with_disagreeing_graphs_says_so(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    text, cmd = _render_with(monkeypatch, tmp_path, {'$outputsize'})
    assert not any(a.startswith('$outputsize@') for a in cmd)
    assert 'different default sizes' in text


def test_render_warns_about_unexposed_inputs(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    text, _cmd = _render_with(monkeypatch, tmp_path, set(), graph='alpha', params={'wear': 0.5}, size_log2=10)
    assert "input 'wear' is not exposed" in text and "input '$outputsize' is not exposed" in text
    assert 'graph output size is fixed' in text


def test_sbsar_info_reports_a_failed_sbsrender(monkeypatch: pytest.MonkeyPatch) -> None:
    # REVIEW.md SRV-6: a failing `sbsrender info` came back as a normal result
    import contextlib
    import subprocess

    patch_server(monkeypatch, 'SBSCOOKER', 'sbscooker')
    patch_server(monkeypatch, 'SBSRENDER', 'sbsrender')
    patch_server(monkeypatch, '_cooked', lambda path: contextlib.nullcontext('/tmp/x.sbsar'))
    patch_server(
        monkeypatch,
        '_run_tool',
        lambda cmd, timeout: subprocess.CompletedProcess(cmd, 1, '', '[ERROR] Unable to open /tmp/x.sbsar'),
    )
    with pytest.raises(server.ToolError) as error:
        server.sbsar_info('/tmp/x.sbs')
    assert 'Unable to open' in str(error.value)


@pytest.mark.parametrize('case', ['no pngs', 'unknown name', 'missing folder'])
def test_preview_maps_explains_what_is_missing(tmp_path: Path, case: str) -> None:
    # REVIEW.md SRV-12: these raised ValueError / FileNotFoundError from PIL or os
    if case != 'no pngs':
        Image.new('L', (4, 4)).save(tmp_path / 'height.png')
    folder = tmp_path / 'nowhere' if case == 'missing folder' else tmp_path
    with pytest.raises(server.ToolError) as error:
        server.preview_maps(str(folder), names=['roughness'] if case == 'unknown name' else None)
    assert {'no pngs': 'no .png files', 'unknown name': "'roughness'", 'missing folder': 'not a folder'}[case] in str(
        error.value
    )


def test_preview_maps_names_a_map_pillow_refuses(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # REVIEW.md SRV-229: a map over Pillow's size limit raised its DecompressionBombError, shown with no reason
    Image.new('L', (32, 16)).save(tmp_path / 'height.png')
    monkeypatch.setattr(Image, 'MAX_IMAGE_PIXELS', 100)  # refused over twice this many: the map has 512
    with pytest.raises(server.ToolError, match=r'cannot read .*height\.png: .*decompression bomb'):
        server.preview_maps(str(tmp_path))


@pytest.mark.parametrize(
    'crop, message', [([30, 0, 10, 8], 'empty'), ([100, 100, 120, 120], 'empty')]
)  # [0, 0, 4]: its schema refuses it (test_server.py, REVIEW.md SRV-177)
def test_preview_maps_checks_the_crop(tmp_path: Path, crop: list[int], message: str) -> None:
    # REVIEW.md SRV-23: an inverted box raised PIL's ValueError; one outside the image gave a black tile
    Image.new('L', (32, 16), 200).save(tmp_path / 'height.png')
    with pytest.raises(server.ToolError, match=message):
        server.preview_maps(str(tmp_path), crop=crop)


def test_without_compare_to_the_result_is_the_image_alone(tmp_path: Path) -> None:
    # a tolerance that would fail every compared map changes nothing without compare_to (REVIEW.md TST-1325, TST-1332)
    Image.new('L', (2, 2), 200).save(tmp_path / 'height.png')
    result = server.preview_maps(str(tmp_path), tolerance=0)
    assert len(result) == 1 and isinstance(result[0], MCPImage)
