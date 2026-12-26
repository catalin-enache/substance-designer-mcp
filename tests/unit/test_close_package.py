"""close_package: closing a package as it is, saved or not, with sd faked (designer_helpers/save_export.py), and the
tool sending it in an undo step. The live self-test closes real packages (tests/test_all_tools/save/checks.py)."""

import os
import types
from pathlib import Path
from unittest import mock

import pytest

from conftest import FakeGraph, fake_package, server, undone


@pytest.fixture
def helpers(faked_helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch) -> types.ModuleType:
    """The helpers as sent to Designer, the packages open set by _open. Each file under /p counts as there."""
    exists = os.path.exists
    monkeypatch.setattr(os.path, 'exists', lambda path: path.startswith('/p/') or exists(path))
    module = faked_helpers
    vars(module)['_PM'] = mock.MagicMock()
    vars(module)['SDSBSCompGraph'] = FakeGraph
    vars(module)['_is_library_package'] = lambda p: False
    return module


def _open(helpers: types.ModuleType, *packages: mock.MagicMock, editor: mock.MagicMock | None = None) -> None:
    """`packages` open, in this order, and the graph of `editor` in Designer's editor."""
    helpers._PM.getUserPackages.return_value = list(packages)
    in_editor = editor.getChildrenResources()[0] if editor is not None else None
    vars(helpers)['_current_graph'] = lambda: in_editor


def _closed(helpers: types.ModuleType) -> list[mock.MagicMock]:
    return [call.args[0] for call in helpers._PM.unloadUserPackage.call_args_list]


def _refused(helpers: types.ModuleType, identifier: str | None) -> str:
    with pytest.raises(RuntimeError) as raised:
        helpers.close_package(identifier)
    assert not _closed(helpers)
    return str(raised.value)


@pytest.mark.parametrize(
    ('modified', 'line'),
    [(False, 'closed /p/a.sbs, which had no unsaved changes'), (True, 'closed /p/a.sbs, dropping its unsaved changes')],
    ids=['no unsaved changes', 'unsaved changes'],
)
def test_a_saved_package_is_closed_as_it_is(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], modified: bool, line: str
) -> None:
    a = fake_package('/p/a.sbs', 'a', modified=modified)
    _open(helpers, fake_package('/p/b.sbs', 'b'), a)
    helpers.close_package('a')
    assert _closed(helpers) == [a]
    assert capsys.readouterr().out.splitlines() == [line]
    for save in (helpers._PM.savePackage, helpers._PM.savePackageAs, helpers._PM.saveCopyOfPackageAs):
        save.assert_not_called()


def test_an_address_is_its_graphs_once_no_open_file_has_that_path(
    helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    a, b = fake_package('/p/a.sbs', 'wall'), fake_package('/p/b.sbs', 'wall')
    b.getChildrenResources.return_value = [FakeGraph('wall', b, 'mats/')]
    _open(helpers, a, b, editor=a)
    helpers.save_package('pkg:///mats/wall')
    assert helpers._PM.savePackage.call_args.args == (b,)
    helpers.close_package('mats/wall')
    assert _closed(helpers) == [b]


def test_a_never_saved_package_is_closed_and_all_of_it_dropped(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    n = fake_package('', 'n', modified=True)
    _open(helpers, n)
    helpers.close_package('n')
    assert _closed(helpers) == [n]
    said = "closed a never-saved package holding 'n' (UID {n}), dropping all of it, as it had no file"
    assert capsys.readouterr().out.splitlines() == [said]
    helpers._PM.savePackageAs.assert_not_called()


@pytest.mark.parametrize('modified', [False, True], ids=['no unsaved changes', 'unsaved changes'])
def test_a_package_whose_file_is_gone_is_closed_and_all_of_it_dropped(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], tmp_path: Path, modified: bool
) -> None:
    # REVIEW.md HLP-456: Designer held the only copy
    gone = str(tmp_path / 'gone.sbs')
    package = fake_package(gone, 'gone', modified=modified)
    _open(helpers, package)
    helpers.close_package('gone')
    assert _closed(helpers) == [package]
    assert capsys.readouterr().out.splitlines() == ['closed %s, dropping all of it, as its file is gone' % gone]


def test_a_file_closes_every_open_copy_once(helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]) -> None:
    # unloading a package twice crashed Designer (designer_helpers/describe.py, _unload_new_packages)
    first, second = fake_package('/p/a.sbs', 'a'), fake_package('/p/a.sbs', 'a', modified=True)
    _open(helpers, first, fake_package('/p/b.sbs', 'b'), second)
    helpers.close_package(os.path.join('/p', 'x', '..', 'a.sbs'))
    assert _closed(helpers) == [first, second]
    assert capsys.readouterr().out.splitlines() == [
        'closed one of the 2 open copies of /p/a.sbs, which had no unsaved changes',
        'closed one of the 2 open copies of /p/a.sbs, dropping its unsaved changes',
    ]


def test_a_graph_closes_every_open_copy_of_its_file_too(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # the tools take copies of one file for one package (core._same_package), find_graph too
    first, second = fake_package('/p/a.sbs', 'a'), fake_package('/p/a.sbs', 'a')
    _open(helpers, first, second, editor=second)
    helpers.close_package('a')
    assert _closed(helpers) == [first, second]
    assert (
        capsys.readouterr().out.splitlines()[:2]
        == ['closed one of the 2 open copies of /p/a.sbs, which had no unsaved changes'] * 2
    )


def test_the_editors_graph_closed_is_said(helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]) -> None:
    a = fake_package('/p/a.sbs', 'a')
    _open(helpers, fake_package('/p/b.sbs', 'b'), a, editor=a)
    helpers.close_package(None)
    assert _closed(helpers) == [a]
    assert capsys.readouterr().out.splitlines() == [
        'closed /p/a.sbs, which had no unsaved changes',
        "the graph in Designer's editor, a, was closed: the editor shows no graph now",
    ]


def test_another_graph_in_the_editor_is_not_said(helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]) -> None:
    a, b = fake_package('/p/a.sbs', 'a'), fake_package('/p/b.sbs', 'b')
    _open(helpers, a, b, editor=b)
    helpers.close_package('/p/a.sbs')
    assert capsys.readouterr().out.splitlines() == ['closed /p/a.sbs, which had no unsaved changes']


IN_USE = (
    "%s is used by %s, so it wasn't closed. Closed, it would stay loaded as their dependency, outside the user "
    'packages. Close %s first.'
)


@pytest.mark.parametrize(
    ('dep_file', 'modified', 'dep_named'),
    [
        ('/p/dep.sbs', False, '/p/dep.sbs'),
        ('/p/dep.sbs', True, '/p/dep.sbs'),
        ('', True, "a never-saved package holding 'dep' (UID {dep})"),
    ],
    ids=['saved', 'saved, with unsaved changes', 'never saved'],
)
@pytest.mark.parametrize(
    ('host_file', 'host_named'),
    [('/p/host.sbs', '/p/host.sbs'), ('', "a never-saved package holding 'host' (UID {host})")],
    ids=['by a saved package', 'by a never-saved package'],
)
def test_a_package_another_uses_is_refused_naming_it(
    helpers: types.ModuleType, dep_file: str, modified: bool, dep_named: str, host_file: str, host_named: str
) -> None:
    # REVIEW.md HLP-391, the user's decision (2026-12-11): unloaded while in use, a package leaves the user packages but
    # stays loaded as the user's dependency (REVIEW.md HLP-394, HLP-395)
    dep = fake_package(dep_file, 'dep', modified=modified)
    _open(helpers, dep, fake_package(host_file, 'host', dep))
    assert _refused(helpers, 'dep') == IN_USE % (dep_named, host_named, host_named)


def test_a_package_used_through_another_is_refused_naming_the_one_open(helpers: types.ModuleType) -> None:
    # REVIEW.md SRV-463: host uses mid, which uses dep. mid is loaded only for host, so host is the one to close
    dep = fake_package('/p/dep.sbs', 'dep')
    mid = fake_package('/p/mid.sbs', 'mid', dep)
    host = fake_package('/p/host.sbs', 'host', mid)
    _open(helpers, dep, host)
    assert _refused(helpers, 'dep') == IN_USE % ('/p/dep.sbs', '/p/host.sbs', '/p/host.sbs')
    _open(helpers, dep, mid, host)
    both = '/p/mid.sbs and /p/host.sbs'
    assert _refused(helpers, 'dep') == IN_USE % ('/p/dep.sbs', both, both)


def test_every_package_using_it_is_named(helpers: types.ModuleType) -> None:
    dep = fake_package('', 'dep')
    _open(
        helpers,
        dep,
        fake_package('/p/one.sbs', 'one', dep),
        fake_package('/p/other.sbs', 'other'),
        fake_package('/p/two.sbs', 'two', dep),
    )
    message = _refused(helpers, 'dep')
    assert 'is used by /p/one.sbs and /p/two.sbs, so' in message and 'other' not in message


@pytest.mark.parametrize('identifier', [None, 'dep'], ids=['the editor', 'by its name'])
def test_a_package_that_isnt_a_user_package_is_refused(helpers: types.ModuleType, identifier: str | None) -> None:
    # REVIEW.md HLP-392: its graph opened from an instance shows in the editor, while the package is loaded only as the
    # user's dependency, and nothing could be closed
    dep = fake_package('/p/dep.sbs', 'dep')
    _open(helpers, fake_package('/p/host.sbs', 'host', dep), editor=dep)
    assert _refused(helpers, identifier) == (
        "/p/dep.sbs isn't one of the open user packages, so nothing was closed. Designer has it loaded only as another "
        "package's dependency."
    )


def test_what_the_package_uses_doesnt_count(helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]) -> None:
    used = fake_package('', 'used')
    host = fake_package('', 'host', used)
    _open(helpers, used, host)
    helpers.close_package('host')
    assert _closed(helpers) == [host]
    assert len(capsys.readouterr().out.splitlines()) == 1


@pytest.mark.parametrize(
    ('identifier', 'message'),
    [
        ('nope', "Graph 'nope' not found in open user packages."),
        ('/p/gone.sbs', 'No open user package has the file /p/gone.sbs.'),
        ('mats/a', "No graph of the open user packages has the address 'mats/a'."),
        (None, 'No graph identifier given and no graph is open in the UI.'),
    ],
    ids=['a graph', 'a file', 'an address', 'the editor with none'],
)
def test_what_isnt_open_is_refused(helpers: types.ModuleType, identifier: str | None, message: str) -> None:
    _open(helpers, fake_package('/p/a.sbs', 'a'))
    assert _refused(helpers, identifier) == message


def test_a_file_not_open_isnt_saved_either(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-393: save_package takes its package as close_package does (_package_of)
    _open(helpers, fake_package('/p/a.sbs', 'a'))
    with pytest.raises(RuntimeError, match=r'^No open user package has the file /p/gone\.sbs\.$'):
        helpers.save_package('/p/gone.sbs')
    helpers._PM.savePackage.assert_not_called()


@pytest.mark.parametrize(
    ('given', 'sent_as'),
    [('g', "close_package('g')"), (None, 'close_package(None)'), ('pkg.sbs', None)],
    ids=['a graph', 'the editor', 'a relative file'],
)
def test_the_tool_sends_what_it_is_given_in_an_undo_step(
    sent: list[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path, given: str | None, sent_as: str | None
) -> None:
    # a relative file is made absolute here, as Designer would resolve it against its own folder (REVIEW.md SRV-27)
    monkeypatch.chdir(tmp_path)
    server.close_package(given)
    [code] = sent
    expected = sent_as or 'close_package(%r)' % str(tmp_path / 'pkg.sbs')
    assert undone(code).rstrip().splitlines()[-1] == expected
    assert server.STEPS[-1].name.startswith('Claude: close package')
