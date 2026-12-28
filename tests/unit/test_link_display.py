"""set_link_display (server_tools/layout.py): the file-level edit, the copy of the saved file, the
reload in separate calls, with no pause between them."""

import functools
import os
import time
import types
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import cast
from unittest import mock

import pytest

from conftest import FakeGraph, fake_bridge, fake_package, full_disk, patch_server, server, two_graphs
from sbs_xml import graphs_in
from server_tools import snapshots


def test_each_of_two_graphs_of_a_name_is_given_by_its_address_and_found_by_it_in_its_file(
    faked_helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # by the name alone, the reopen took the first of the two (REVIEW.md SRV-440), and by the address alone it could
    # take another package's
    pkg, other = fake_package('/p/walls.sbs', 'wall'), fake_package('/p/other.sbs', 'wall')
    graphs = {'v2/': FakeGraph('wall', pkg, 'v2/'), '': FakeGraph('wall', pkg)}
    pkg.getChildrenResources.return_value = list(graphs.values())
    vars(faked_helpers).update(SDSBSCompGraph=FakeGraph, _PM=mock.MagicMock(), _is_library_package=lambda p: False)
    faked_helpers._PM.getUserPackages.return_value = [other, pkg]
    for folder, graph in graphs.items():
        faked_helpers.package_file_of(graph)
        address = 'pkg:///%swall' % folder
        said = 'FILE=/p/walls.sbs\nGRAPH=%s\nADDRESS=%s\nOPEN=\nOPEN_FUNCTION=\nOPEN_OWN=\n' % (address, address)
        assert capsys.readouterr().out == said
        assert faked_helpers.graph_in_file('/p/walls.sbs', address) is graph
    with pytest.raises(RuntimeError, match=r"graph 'pkg:///old/wall' not found in the package /p/walls\.sbs"):
        faked_helpers.graph_in_file('/p/walls.sbs', 'pkg:///old/wall')


def test_the_graph_in_the_editor_is_told_when_the_package_holds_it(
    faked_helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # the reload closes the view of any graph or function graph of the package, not only of the graph edited
    pkg, other = fake_package('/p/walls.sbs', 'wall'), fake_package('/p/other.sbs', 'wall')
    edited, beside = FakeGraph('wall', pkg), FakeGraph('floor', pkg, 'v2/')
    vars(faked_helpers).update(SDSBSCompGraph=FakeGraph, _PM=mock.MagicMock(), _is_library_package=lambda p: False)
    faked_helpers._PM.getUserPackages.return_value = [pkg]

    def function(package: mock.MagicMock, url: str) -> mock.MagicMock:
        return mock.MagicMock(**{'getPackage.return_value': package, 'getUrl.return_value': url})

    for current, graph, function_graph, own in (
        (edited, 'pkg:///wall', '', ''),
        (beside, 'pkg:///v2/floor', '', ''),
        (FakeGraph('wall', other), '', '', ''),
        (function(pkg, 'pkg:///lib/wall?dependency=1'), '', 'pkg:///lib/wall', ''),
        (function(other, 'pkg:///lib/wall?dependency=1'), '', '', ''),
        # a node's own function has no address: it isn't opened again, and the result says so (REVIEW.md SRV-453)
        (function(pkg, ''), '', '', 'yes'),
        (function(other, ''), '', '', ''),
        (None, '', '', ''),
    ):
        faked_helpers._ui().getCurrentGraph.return_value = current
        faked_helpers.package_file_of(edited)
        said = ['OPEN=' + graph, 'OPEN_FUNCTION=' + function_graph, 'OPEN_OWN=' + own]
        assert capsys.readouterr().out.splitlines()[-3:] == said


@pytest.mark.parametrize('save', [False, True], ids=['looking first', 'saving'])
@pytest.mark.parametrize('through', [False, True], ids=['used by an open one', 'used through one that is only loaded'])
def test_a_package_in_use_is_refused_with_nothing_saved(
    faked_helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], save: bool, through: bool
) -> None:
    # REVIEW.md SRV-463: Designer keeps such a package loaded, so the reload didn't read the edited file, and the next
    # save lost the edit
    dep = fake_package('/p/dep.sbs', 'dep')
    host = fake_package('/p/host.sbs', 'host', fake_package('/p/mid.sbs', 'mid', dep) if through else dep)
    vars(faked_helpers).update(SDSBSCompGraph=FakeGraph, _PM=mock.MagicMock(), _is_library_package=lambda p: False)
    faked_helpers._PM.getUserPackages.return_value = [dep, host]
    with pytest.raises(RuntimeError) as raised:
        faked_helpers.package_file_of('dep', save=save)
    assert str(raised.value) == (
        "/p/dep.sbs is used by /p/host.sbs, so its file wasn't edited. Designer keeps a package in use loaded, so it "
        "wouldn't read the edited file. Close /p/host.sbs first."
    )
    assert capsys.readouterr().out == ''
    faked_helpers._PM.savePackage.assert_not_called()
    faked_helpers._PM.getUserPackages.return_value = [dep]
    faked_helpers.package_file_of('dep', save=save)
    assert faked_helpers._PM.savePackage.called is save


def test_reload_is_split_in_separate_calls_with_no_pause(monkeypatch: pytest.MonkeyPatch) -> None:
    # separate calls, so Designer's event loop tears down the old graph views before new ones are created (a
    # back-to-back reload once crashed it). The bridge runs Designer's event loop between two calls (the plugin's
    # _drain), and an unload's widgets were all gone as the next call started (measured; link_display's designer
    # fact): the 0.5 s pauses after the unload and the load waited for nothing (REVIEW.md SRV-150)
    events: list[str] = []

    def bridge(code: str) -> str:
        events.append(code.rsplit('\n', 2)[-2].split('(')[0])
        return 'ok'

    fake_bridge(monkeypatch, bridge)
    monkeypatch.setattr(time, 'sleep', lambda s: events.append('sleep %.1f' % s))
    server._reload_package_file('/x/pkg.sbs')
    assert events == ['unload_package_file', 'load_package_file']


def _sbs(tmp_path: Path, graph_body: str) -> Path:
    path = tmp_path / 'p.sbs'
    path.write_text(
        '<?xml version="1.0" encoding="UTF-8"?><package><content><graph>'
        '<identifier v="g"/>%s</graph></content></package>' % graph_body
    )
    return path


@pytest.mark.parametrize('stop', ['.', '?'])
@pytest.mark.parametrize(
    'editor, named',
    [('OPEN=pkg:///g', 'pkg:///g'), ('OPEN=\nOPEN_FUNCTION=pkg:///lib/shade', 'pkg:///lib/shade')],
    ids=['a graph', 'a function graph'],
)
def test_set_link_display_reports_success_when_the_reopen_fails(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, editor: str, named: str, stop: str
) -> None:
    # REVIEW.md SRV-12: after the edit and reload, an ambiguous reopen was reported as a failure
    sbs = _sbs(
        tmp_path,
        '<compNodes><compNode><uid v="1"/></compNode><compNode><uid v="2"/><connections>'
        '<connection><identifier v="input1"/><connRef v="1"/></connection>'
        '</connections></compNode></compNodes>',
    )
    live = tmp_path / 'live.sbs'
    live.write_bytes(sbs.read_bytes())
    patch_server(monkeypatch, 'SNAPSHOT_DIR', str(tmp_path / 'snaps'))

    def bridge(code: str) -> str:
        if 'open_graph(graph_in_file(' in code:  # the reopen, through the package file (REVIEW.md SRV-34)
            return "--- ERROR ---\nRuntimeError: graph 'g' not found in the package %s%s" % (sbs, stop)
        return 'FILE=%s\nGRAPH=g\nADDRESS=pkg:///g\n%s' % (sbs, editor)

    fake_bridge(monkeypatch, bridge)
    patch_server(monkeypatch, 'snapshot_graph', lambda gid, label: 'saved: %s' % live)
    patch_server(monkeypatch, '_reload_package_file', lambda path, snapshot=None: None)
    os.chmod(sbs, 0o644)
    text = server.set_link_display('g', from_nodes=['1'])
    assert '1 of 1 selected link(s) changed to portal' in text
    assert "WARNING: could not reopen %s: RuntimeError: graph 'g' not found in the package" % named in text
    # the message's own stop, no period after it (REVIEW.md TST-313, SRV-117)
    assert sbs.name + stop in text and sbs.name + stop + '.' not in text
    assert '<displayType v="1"' in sbs.read_text()
    # the edited file replaced the user's with its permissions, and no temporary file is left (SRV-46)
    assert os.stat(sbs).st_mode & 0o777 == 0o644
    assert not [p.name for p in tmp_path.iterdir() if p.name.endswith('.tmp')]


def test_set_link_displays_copy_of_the_saved_file_keeps_relative_paths_working(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # REVIEW.md SRV-14: the "file on disk" snapshot was a plain copy into the snapshot folder, but
    # Designer writes bitmap and dependency paths relative to the .sbs, so they pointed nowhere
    project = tmp_path / 'project'
    (project / 'p.resources').mkdir(parents=True)
    (project / 'p.resources' / 'XXXXXX-img.png').write_bytes(b'png')
    (project / 'other.sbs').write_text('<package/>')
    sbs = project / 'p.sbs'
    sbs.write_text(
        '<?xml version="1.0" encoding="UTF-8"?><package><fileUID v="{5f3c0a6e-1111-2222-3333-444455556666}"/>'
        '<dependencies><dependency><filename v="other.sbs"/></dependency>'
        '<dependency><filename v="sbs://pattern_shape.sbs"/></dependency>'
        '<dependency><filename v="?himself"/></dependency></dependencies>'
        '<content><resource><identifier v="img"/><filepath v="p.resources/XXXXXX-img.png"/></resource>'
        '<graph><identifier v="g"/><compNodes><compNode><uid v="1"/></compNode><compNode><uid v="2"/>'
        '<connections><connection><identifier v="input1"/><connRef v="1"/></connection></connections>'
        '</compNode></compNodes></graph></content></package>'
    )
    os.utime(sbs, (1000, 1000))  # saved long ago
    live = tmp_path / 'live.sbs'
    live.write_bytes(sbs.read_bytes())
    patch_server(monkeypatch, 'SNAPSHOT_DIR', str(tmp_path / 'snaps'))
    fake_bridge(monkeypatch, lambda code: 'FILE=%s\nGRAPH=g\nADDRESS=pkg:///g\nOPEN=' % sbs)
    patch_server(monkeypatch, 'snapshot_graph', lambda gid, label: 'saved: %s' % live)
    patch_server(monkeypatch, '_reload_package_file', lambda path, snapshot=None: None)
    server.set_link_display('g', from_nodes=['1'])
    copy = next(p for p in (tmp_path / 'snaps' / 'g').rglob('*.sbs') if 'file_on_disk' in p.name)
    root = ET.parse(copy).getroot()
    paths = cast(list[str], [e.get('v') for e in root.iter('filepath')] + [e.get('v') for e in root.iter('filename')])
    local = [p for p in paths if '://' not in p and not p.startswith('?')]
    missing = [p for p in local if not os.path.isfile(os.path.join(os.path.dirname(copy), p))]
    assert len(local) == 2 and not missing, 'paths %s, missing %s' % (paths, missing)
    assert 'sbs://pattern_shape.sbs' in paths  # library references left alone
    assert '?himself' in paths  # the package's own graphs (REVIEW.md SRV-17)
    assert os.path.getmtime(copy) == 1000  # still older than the live snapshot (SRV-1)
    # a saved file's copy keeps its UID: the notes tell it apart by file (REVIEW.md SRV-42, Option 1b)
    assert server._v(root, 'fileUID') == '{5f3c0a6e-1111-2222-3333-444455556666}'


def test_set_link_displays_copy_of_the_saved_file_leaves_nothing_when_its_note_fails(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # REVIEW.md SRV-43: a copy whose note failed to write (a full disk) stayed without a note, counted for
    # every package; now it is removed, and nothing is changed (the error comes before the save)
    sbs = tmp_path / 'p.sbs'
    content = (
        '<?xml version="1.0" encoding="UTF-8"?><package><fileUID v="{5f3c0a6e-1111-2222-3333-444455556666}"/>'
        '<dependencies/><content><graph><identifier v="g"/><compNodes><compNode><uid v="1"/></compNode>'
        '<compNode><uid v="2"/><connections><connection><identifier v="input1"/><connRef v="1"/></connection>'
        '</connections></compNode></compNodes></graph></content></package>'
    )
    sbs.write_text(content)
    live = tmp_path / 'live.sbs'
    live.write_text(content)
    patch_server(monkeypatch, 'SNAPSHOT_DIR', str(tmp_path / 'snaps'))
    fake_bridge(monkeypatch, lambda code: 'FILE=%s\nGRAPH=g\nADDRESS=pkg:///g\nOPEN=' % sbs)
    patch_server(monkeypatch, 'snapshot_graph', lambda gid, label: 'saved: %s' % live)
    reloaded: list[str] = []
    patch_server(monkeypatch, '_reload_package_file', lambda path, snapshot=None: reloaded.append(path))
    full_disk(monkeypatch, lambda file, mode: file.endswith('.sbs.json') and 'w' in mode)
    with pytest.raises(OSError):
        server.set_link_display('g', from_nodes=['1'])
    assert not [p for p in (tmp_path / 'snaps').rglob('*') if p.is_file()]
    assert sbs.read_text() == content and not reloaded


def test_a_failed_write_of_the_temporary_file_leaves_the_users_file_as_saved(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # REVIEW.md SRV-46: the edited .sbs was written over the user's file in place, so a write that
    # failed partway (a full disk) left it truncated, right after a save, so nothing warned the user.
    # This covers that write failing: the file stays as saved, and the error names the snapshot (the rename
    # after it isn't reached here)
    import builtins

    from mcp.server.mcpserver.exceptions import ToolError

    project = tmp_path / 'project'
    project.mkdir()
    sbs = project / 'p.sbs'
    content = (
        '<?xml version="1.0" encoding="UTF-8"?><package><fileUID v="{5f3c0a6e-1111-2222-3333-444455556666}"/>'
        '<dependencies/><content><graph><identifier v="g"/><compNodes><compNode><uid v="1"/></compNode>'
        '<compNode><uid v="2"/><connections><connection><identifier v="input1"/><connRef v="1"/></connection>'
        '</connections></compNode></compNodes></graph></content></package>'
    )
    sbs.write_text(content)
    live = tmp_path / 'live.sbs'
    live.write_text(content)
    patch_server(monkeypatch, 'SNAPSHOT_DIR', str(tmp_path / 'snaps'))
    fake_bridge(monkeypatch, lambda code: 'FILE=%s\nGRAPH=g\nADDRESS=pkg:///g\nOPEN=' % sbs)
    patch_server(monkeypatch, 'snapshot_graph', lambda gid, label: 'saved: %s' % live)
    reloaded: list[str] = []
    patch_server(monkeypatch, '_reload_package_file', lambda path, snapshot=None: reloaded.append(path))
    real_open = builtins.open
    # a full disk in the project folder: the file is opened (and emptied), then the write fails
    full_disk(
        monkeypatch,
        lambda file, mode: file.startswith(str(project)) and ('w' in mode or 'a' in mode),
        opened_first=True,
    )
    with pytest.raises(ToolError) as raised:
        server.set_link_display('g', from_nodes=['1'])
    monkeypatch.setattr(builtins, 'open', real_open)
    assert sbs.read_text() == content  # the saved file, untouched
    assert sorted(p.name for p in project.iterdir()) == ['p.sbs']  # no temporary file left
    assert str(live) in str(raised.value) and not reloaded


def _link_display_setup(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, sbs: Path) -> list[str]:
    """set_link_display on the package file sbs, with Designer faked; returns the reloaded paths."""
    live = tmp_path / 'live.sbs'
    live.write_text(sbs.read_text())
    patch_server(monkeypatch, 'SNAPSHOT_DIR', str(tmp_path / 'snaps'))
    fake_bridge(monkeypatch, lambda code: 'FILE=%s\nGRAPH=g\nADDRESS=pkg:///g\nOPEN=' % sbs)
    patch_server(monkeypatch, 'snapshot_graph', lambda gid, label: 'saved: %s' % live)
    reloaded: list[str] = []
    patch_server(monkeypatch, '_reload_package_file', lambda path, snapshot=None: reloaded.append(path))
    return reloaded


_LINKED = (
    '<compNodes><compNode><uid v="1"/></compNode><compNode><uid v="2"/><connections><connection>'
    '<identifier v="input1"/><connRef v="1"/></connection></connections></compNode></compNodes>'
)
_ONE_LINK = (
    '<?xml version="1.0" encoding="UTF-8"?><package><dependencies/><content><graph><identifier v="g"/>%s</graph>'
    '</content></package>' % _LINKED
)


def test_set_link_display_edits_the_file_a_symlinked_sbs_points_to(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # REVIEW.md SRV-48: the edited file was renamed over the path, so a symlinked .sbs became a plain file
    # and its target (the user's real file) kept the old content
    real = tmp_path / 'real'
    real.mkdir()
    target = real / 'p.sbs'
    target.write_text(_ONE_LINK)
    project = tmp_path / 'project'
    project.mkdir()
    link = project / 'p.sbs'
    link.symlink_to(target)
    _link_display_setup(monkeypatch, tmp_path, link)
    server.set_link_display('g', from_nodes=['1'])
    assert link.is_symlink() and os.readlink(link) == str(target)
    assert '<displayType v="1"' in target.read_text()
    assert sorted(p.name for p in real.iterdir()) == ['p.sbs'] and sorted(p.name for p in project.iterdir()) == [
        'p.sbs'
    ]


def _faked_walls(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, address: str, shown: str = '', function: str = '', own: str = ''
) -> tuple[str, list[str]]:
    """A package file holding `wall` at its root and in v2, each with one link, the graph at `address` the one Designer
    finds, and the one at `shown`, the function graph at `function`, or with `own` a node's own function, if any, in the
    editor. Returns the file, and the list the calls made go into: the code sent to Designer, and the graph a snapshot is
    asked for."""
    sbs = two_graphs(tmp_path, _LINKED, _LINKED)
    sent: list[str] = []
    live = tmp_path / 'live.sbs'
    live.write_text(Path(sbs).read_text())
    patch_server(monkeypatch, 'SNAPSHOT_DIR', str(tmp_path / 'snaps'))

    def bridge(code: str) -> str:
        sent.append(code.rstrip().rsplit('\n', 1)[-1])
        opened = 'OPEN=%s\nOPEN_FUNCTION=%s\nOPEN_OWN=%s' % (shown, function, own)
        return 'FILE=%s\nGRAPH=%s\nADDRESS=%s\n%s' % (sbs, address, address, opened)

    def snapshot(graph: str, label: str) -> str:
        sent.append(graph)
        return 'saved: %s' % live

    fake_bridge(monkeypatch, bridge)
    patch_server(monkeypatch, 'snapshot_graph', snapshot)
    return sbs, sent


@pytest.mark.parametrize('path', ['wall', 'v2/wall'])
@pytest.mark.parametrize(
    'given, shown', [('wall', 'wall'), (None, 'v2/wall'), ('wall', '')], ids=['its name', 'none', 'none in the editor']
)
def test_set_link_display_goes_by_the_address_of_the_graph_found_first(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, path: str, given: str | None, shown: str
) -> None:
    # by its name alone, a later step could reach its namesake, or another package's graph (REVIEW.md SRV-440). The
    # editor gets back the graph of the package that it showed, the one edited or not
    address = 'pkg:///' + path
    sbs, sent = _faked_walls(monkeypatch, tmp_path, address, shown and 'pkg:///' + shown)
    said = server.set_link_display(given, from_nodes=['1'])
    in_file = 'graph_in_file(%r, %r)' % (sbs, address)
    assert sent == [
        'package_file_of(%r)' % given,
        address,
        'package_file_of(%s, save=True)' % in_file,
        'unload_package_file(%r)' % sbs,
        'load_package_file(%r)' % sbs,
        *(['open_graph(graph_in_file(%r, %r), function=None)' % (sbs, 'pkg:///' + shown)] if shown else []),
    ]
    assert said.startswith('1 of 1 selected link(s) changed to portal in %s (of 1 links in the graph)' % address)
    graphs = graphs_in(ET.parse(sbs).getroot())
    assert [at for at, graph in graphs if graph.find('.//displayType') is not None] == [path]
    [copy] = (tmp_path / 'snaps' / 'wall').glob('*.sbs')  # the file as it was on disk
    assert snapshots._read_note(str(copy))['graph'] == address


def test_set_link_display_opens_again_the_function_graph_the_editor_showed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    sbs, sent = _faked_walls(monkeypatch, tmp_path, 'pkg:///v2/wall', function='pkg:///lib/shade')
    said = server.set_link_display('v2/wall', from_nodes=['1'])
    reopened = "open_graph(graph_in_file(%r, 'pkg:///v2/wall'), function='pkg:///lib/shade')" % sbs
    assert sent[-2:] == ['load_package_file(%r)' % sbs, reopened] and 'WARNING' not in said
    assert 'reloaded. saved: ' in said


def test_set_link_display_says_that_its_reload_closed_a_nodes_own_function(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # REVIEW.md SRV-453: the user's view was gone, and only the tool's docstring said that it isn't opened again
    sbs, sent = _faked_walls(monkeypatch, tmp_path, 'pkg:///v2/wall', own='yes')
    said = server.set_link_display('v2/wall', from_nodes=['1'])
    assert sent[-1] == 'load_package_file(%r)' % sbs
    assert (
        "reloaded. The reload closed the node's own function, or FX-Map graph, that Designer's editor showed, and no tool "
        'opens it again. saved: '
    ) in said
    # nothing reloaded, nothing closed
    assert 'closed' not in server.set_link_display('v2/wall', mode='wire', from_nodes=['9'])


def test_set_link_display_takes_no_other_graph_of_the_name_than_the_one_at_the_address(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # it writes the user's file: a graph moved since is diff_graph's to find, not its
    sbs, sent = _faked_walls(monkeypatch, tmp_path, 'pkg:///old/wall')
    before = Path(sbs).read_bytes()
    with pytest.raises(server.ToolError, match="graph 'pkg:///old/wall' not found in "):
        server.set_link_display('old/wall', from_nodes=['1'])
    assert Path(sbs).read_bytes() == before and not [code for code in sent if 'save=True' in code]


def _answered(answers: dict[bool, str], code: str) -> str:
    """The bridge's answer to `code`, by whether it saves the package."""
    return answers['save=True' in code]


def test_set_link_display_says_which_calls_its_reload_lost(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # the helpers' line, as save_package prints it (REVIEW.md SRV-446)
    sbs = tmp_path / 'p.sbs'
    line = 'WARNING: opened again, this file loses these calls: g.$outputsize calls size, g/7.opacitymult calls half.'
    for lost, said in (('', []), ('\nLOST=' + line, [line])):
        sbs.write_text(_ONE_LINK)
        _link_display_setup(monkeypatch, tmp_path, sbs)
        answer = 'FILE=%s\nGRAPH=g\nADDRESS=pkg:///g\nOPEN=' % sbs
        answers = {False: answer, True: answer + lost}
        fake_bridge(monkeypatch, functools.partial(_answered, answers))
        assert server.set_link_display('g', from_nodes=['1']).splitlines()[1:] == said


def test_set_link_display_in_a_folder_it_cant_write_reports_the_file_unchanged(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # REVIEW.md SRV-49: the temporary file was created outside the try, so a folder it can't write to gave a
    # bare OSError, not the error saying the file is unchanged
    from mcp.server.mcpserver.exceptions import ToolError

    project = tmp_path / 'project'
    project.mkdir()
    sbs = project / 'p.sbs'
    sbs.write_text(_ONE_LINK)
    reloaded = _link_display_setup(monkeypatch, tmp_path, sbs)
    os.chmod(project, 0o555)  # the file stays writable, the folder doesn't
    try:
        with pytest.raises(ToolError) as raised:
            server.set_link_display('g', from_nodes=['1'])
    finally:
        os.chmod(project, 0o755)
    assert 'unchanged' in str(raised.value) and sbs.read_text() == _ONE_LINK and not reloaded


def test_set_link_display_edits_every_name_of_a_hard_linked_sbs(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # REVIEW.md SRV-51: the rename gave the path a new file, so another hard-linked name of the .sbs kept the
    # saved content; the edit now reaches the file itself, under every name
    project = tmp_path / 'project'
    project.mkdir()
    sbs = project / 'p.sbs'
    sbs.write_text(_ONE_LINK)
    other = tmp_path / 'backup.sbs'
    os.link(sbs, other)
    _link_display_setup(monkeypatch, tmp_path, sbs)
    server.set_link_display('g', from_nodes=['1'])
    assert '<displayType v="1"' in sbs.read_text() and other.read_text() == sbs.read_text()
    assert os.stat(sbs).st_ino == os.stat(other).st_ino
    assert sorted(p.name for p in project.iterdir()) == ['p.sbs']


def test_a_hard_linked_sbs_that_cant_be_written_keeps_the_edit_and_says_where(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # SRV-51: written in place for its other names, a failed write must not lose the edit: the temporary
    # file stays, and the error names it and the snapshot
    import builtins

    from mcp.server.mcpserver.exceptions import ToolError

    project = tmp_path / 'project'
    project.mkdir()
    sbs = project / 'p.sbs'
    sbs.write_text(_ONE_LINK)
    os.link(sbs, tmp_path / 'backup.sbs')
    _link_display_setup(monkeypatch, tmp_path, sbs)
    real_open = builtins.open

    full_disk(monkeypatch, lambda file, mode: file == str(sbs) and ('w' in mode or 'a' in mode))
    with pytest.raises(ToolError) as raised:
        server.set_link_display('g', from_nodes=['1'])
    monkeypatch.setattr(builtins, 'open', real_open)
    kept = [p for p in project.iterdir() if p.name.endswith('.tmp')]
    assert len(kept) == 1 and '<displayType v="1"' in kept[0].read_text()
    assert str(kept[0]) in str(raised.value) and 'live.sbs' in str(raised.value)


def test_a_hard_linked_sbs_whose_temporary_file_cant_be_removed_still_counts_as_edited(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # REVIEW.md SRV-52: with the edit already in the file, a failed removal of the temporary file reported
    # the file as unchanged and skipped the reload, leaving Designer's old graph over the edited file
    import errno

    project = tmp_path / 'project'
    project.mkdir()
    sbs = project / 'p.sbs'
    sbs.write_text(_ONE_LINK)
    other = tmp_path / 'backup.sbs'
    os.link(sbs, other)
    reloaded = _link_display_setup(monkeypatch, tmp_path, sbs)
    real_remove = os.remove

    def fake_remove(path: str | bytes | os.PathLike[str] | os.PathLike[bytes], *, dir_fd: int | None = None) -> None:
        if str(path).startswith(str(project)) and str(path).endswith('.tmp'):
            raise OSError(errno.EACCES, 'Permission denied')
        real_remove(path, dir_fd=dir_fd)

    monkeypatch.setattr(os, 'remove', fake_remove)
    result = server.set_link_display('g', from_nodes=['1'])
    assert '1 of 1 selected link(s) changed to portal' in result and reloaded == [str(sbs)]
    assert '<displayType v="1"' in sbs.read_text() and other.read_text() == sbs.read_text()
    assert len([p for p in project.iterdir() if p.name.endswith('.tmp')]) == 1  # it just stays


def test_the_unload_fact_leaves_nothing_connected_and_loads_the_package_only_if_gone() -> None:
    # REVIEW.md TST-424: its destroyed slots and sys.mcp_selftest_gone stayed for the rest of the category; its first
    # call was outside the try; a refused unload was loaded again, a second copy
    import inspect

    from selftest_fakes import fresh

    checks = fresh('link_display.checks')
    body = inspect.getsource(checks.check_an_unloads_widgets_are_gone_once_the_next_call_starts)
    assert body.index('try:') < body.index('UNLOAD_WATCHED'), 'the first call inside the try'
    assert 'none later' not in body and 'none in the call after' not in body
    assert 'GONE_DONE' in body and 'GONE_DONE' in vars(checks)
    done = checks.GONE_DONE
    assert 'disconnect' in done and 'del sys.mcp_selftest_gone' in done
    assert 'LOAD_IF_GONE' in body and 'getUserPackages' in checks.LOAD_IF_GONE
