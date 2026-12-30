"""open_package: opening a .sbs file and naming its graphs, with sd faked (designer_helpers/save_export.py), and the tool
sending it in an undo step. The live self-test opens real files (tests/test_all_tools/save/opening.py)."""

import os
import types
from pathlib import Path
from unittest import mock

import pytest

from conftest import BY_A_SCRIPT, FakeGraph, fake_package, server, undone

READ_AGAIN = "Its file wasn't read again: to go back to what the file holds, close_package it, then open it again."
UPDATED = ', with unsaved changes already, as when Designer updates a file of an older format'
SAME_NAMES = (
    'WARNING: other open packages have graphs of these names too: %s. A call naming one takes the graph in '
    "Designer's editor, else is refused. Give the graph's address, or, where two have one address too, close_package "
    'one of the two by its file.'
)
MISSING = "WARNING: Designer can't find or read these files, which the package, or one it uses, needs: %s"


@pytest.fixture
def helpers(faked_helpers: types.ModuleType) -> types.ModuleType:
    """The helpers as sent to Designer, with no package open. _loads and _opened set what Designer has."""
    module = faked_helpers
    vars(module)['_PM'] = mock.MagicMock()
    module._PM.getUserPackages.return_value = []
    module._PM.getUserPackageFromFilePath.return_value = None
    vars(module)['SDSBSCompGraph'] = FakeGraph
    vars(module)['_is_library_file'] = lambda file: '/library/' in file
    module._APP.getVersion.return_value = '16.1.2'
    return module


@pytest.fixture
def sbs(tmp_path: Path) -> str:
    path = tmp_path / 'wall.sbs'
    path.write_text('<package/>')
    return str(path)


def _loads(helpers: types.ModuleType, package: mock.MagicMock | None) -> None:
    """A load gives `package`, then one of the user's packages, or None, as Designer does for a file it can't read."""

    def load(path: str, **options: bool) -> mock.MagicMock | None:
        if package is not None:
            helpers._PM.getUserPackages.return_value.append(package)
        return package

    helpers._PM.loadUserPackage.side_effect = load


def _said(helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], path: str) -> list[str]:
    helpers.open_package(path)
    return capsys.readouterr().out.splitlines()


def _refused(helpers: types.ModuleType, path: str) -> str:
    with pytest.raises(RuntimeError) as raised:
        helpers.open_package(path)
    return str(raised.value)


@pytest.mark.parametrize(('modified', 'mark'), [(False, ''), (True, UPDATED)], ids=['as saved', 'of an older format'])
def test_a_file_is_opened_and_its_graphs_named_with_their_addresses(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], sbs: str, modified: bool, mark: str
) -> None:
    package = fake_package(sbs, 'wall', modified=modified)
    folder = mock.MagicMock()  # any other resource, as a folder or a function graph, isn't listed
    folder.getFilePath.return_value = ''
    package.getChildrenResources.return_value += [folder, FakeGraph('brick', package, 'mats/')]
    _loads(helpers, package)
    assert _said(helpers, capsys, sbs) == [
        'opened %s%s' % (sbs, mark),
        'graph wall: pkg:///wall',
        'graph brick: pkg:///mats/brick',
    ]
    # Designer's default reloads an open package that has unsaved changes, dropping them ("designer facts", save)
    assert helpers._PM.loadUserPackage.call_args == mock.call(sbs, reloadIfModified=False)


def test_a_package_without_a_graph_says_so(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], sbs: str
) -> None:
    package = fake_package(sbs, 'wall')
    package.getChildrenResources.return_value = []
    _loads(helpers, package)
    assert _said(helpers, capsys, sbs) == ['opened ' + sbs, 'it holds no compositing graph']


@pytest.mark.parametrize(('modified', 'mark'), [(False, ''), (True, ', with unsaved changes')])
def test_a_file_open_already_is_left_as_it_is(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], sbs: str, modified: bool, mark: str
) -> None:
    # Designer finds it by any spelling of its path; it is named as Designer holds it, which close_package takes
    package = fake_package('/p/WALL.sbs', 'wall', modified=modified)
    helpers._PM.getUserPackages.return_value = [package]
    helpers._PM.getUserPackageFromFilePath.return_value = package
    graph = 'graph wall: pkg:///wall'
    assert _said(helpers, capsys, sbs) == ['/p/WALL.sbs is open already%s. %s' % (mark, READ_AGAIN), graph]
    assert helpers._PM.getUserPackageFromFilePath.call_args == mock.call(sbs)
    # its file gone, the advice to close it would lose what Designer holds (REVIEW.md HLP-453)
    os.remove(sbs)
    package.getFilePath.return_value = sbs
    assert _said(helpers, capsys, sbs) == [
        '%s is open already%s. There is no file there any more.' % (sbs, mark),
        graph,
    ]
    # for any other path without a file, Designer gives that package too
    assert _refused(helpers, sbs + '.sbs') == 'There is no file %s.sbs, so nothing was opened.' % sbs
    helpers._PM.loadUserPackage.assert_not_called()


@pytest.mark.parametrize(('modified', 'mark'), [(False, ''), (True, ', with unsaved changes')])
def test_a_package_loaded_only_as_a_dependency_is_opened(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], sbs: str, modified: bool, mark: str
) -> None:
    # Designer finds it by its file too, but it isn't one of the user packages, whose graphs the tools take. Its load
    # doesn't read the file, which may have changed since (REVIEW.md HLP-452)
    package = fake_package(sbs, 'wall', modified=modified)
    helpers._PM.getUserPackages.return_value = [fake_package('/p/host.sbs', 'host', package)]
    helpers._PM.getUserPackageFromFilePath.return_value = package
    _loads(helpers, package)
    assert _said(helpers, capsys, sbs) == [
        "%s is open now%s. Designer had loaded it already for another package, so its file wasn't read again."
        % (sbs, mark),
        'graph wall: pkg:///wall',
    ]


def test_graphs_of_other_packages_with_its_names_are_named(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], sbs: str
) -> None:
    package = fake_package(sbs, 'wall')
    package.getChildrenResources.return_value.append(FakeGraph('wall', package, 'old/'))  # its own: listed, no other's
    copied, unsaved, other = fake_package('/p/a.sbs', 'wall'), fake_package('', 'wall'), fake_package('/p/b.sbs', 'b')
    unsaved.getChildrenResources.return_value = [FakeGraph('wall', unsaved, 'mats/')]
    helpers._PM.getUserPackages.return_value = [copied, unsaved, other]
    _loads(helpers, package)
    others = 'pkg:///wall in /p/a.sbs, pkg:///mats/wall in (an unsaved package, UID {wall})'
    assert _said(helpers, capsys, sbs) == [
        'opened ' + sbs,
        'graph wall: pkg:///wall',
        'graph wall: pkg:///old/wall',
        SAME_NAMES % others,
    ]


def _resource(file: str) -> mock.MagicMock:
    r = mock.MagicMock()
    r.getFilePath.return_value = file
    return r


def test_the_files_it_needs_and_designer_cant_find_are_named_once(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], sbs: str, tmp_path: Path
) -> None:
    there, gone = str(tmp_path / 'there.png'), str(tmp_path / 'gone.png')
    Path(there).touch()
    used, library = fake_package('/p/used.sbs', 'used'), fake_package('/library/bevel.sbs', 'bevel')
    package = fake_package(sbs, 'wall', used, library)
    package.getChildrenResources.return_value += [_resource(there), _resource(gone)]
    used.getChildrenResources.return_value += [_resource(gone)]
    library.getChildrenResources.return_value += [_resource('/library/none.png')]  # Designer's own aren't looked at
    lost = types.SimpleNamespace(getFilePath=lambda: '/p/lost.sbs', getPackage=lambda: None)
    back = types.SimpleNamespace(getFilePath=lambda: sbs, getPackage=lambda: package)  # two that use each other
    taken = fake_package(str(tmp_path / 'open.sbs'), 'taken')  # its file gone too: Designer takes one for the other
    mistaken = types.SimpleNamespace(getFilePath=lambda: '/p/lost_too.sbs', getPackage=lambda: taken)
    unsaved = types.SimpleNamespace(getFilePath=lambda: '', getPackage=lambda: fake_package('', 'unsaved'))
    used.getDependencies.return_value = [lost, back, mistaken, unsaved]
    package.getDependencies.return_value.append(lost)
    _loads(helpers, package)
    assert _said(helpers, capsys, sbs) == [
        'opened ' + sbs,
        'graph wall: pkg:///wall',
        MISSING % ', '.join([gone, '/p/lost.sbs', '/p/lost_too.sbs']),
    ]


def test_what_isnt_a_package_file_is_refused(helpers: types.ModuleType, tmp_path: Path) -> None:
    image = str(tmp_path / 'wall.png')
    folder, gone, archive = (str(tmp_path / name) for name in ('folder.sbs', 'gone.sbs', 'wall.SBSAR'))
    os.mkdir(folder)
    Path(archive).touch()
    said = "%s isn't a .sbs file, so nothing was opened"
    assert _refused(helpers, archive) == said % archive + BY_A_SCRIPT % 'open a .sbsar' + '.'
    assert _refused(helpers, image) == said % image + '.'
    for path in (folder, gone):
        assert _refused(helpers, path) == 'There is no file %s, so nothing was opened.' % path
    helpers._PM.loadUserPackage.assert_not_called()


def test_a_file_named_in_capitals_is_a_package_file_too(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    path = str(tmp_path / 'WALL.SBS')
    Path(path).touch()
    _loads(helpers, fake_package(path, 'wall'))
    assert _said(helpers, capsys, path)[0] == 'opened ' + path


NOT_READ = (
    "Designer couldn't read %s, so nothing was opened: the file may be broken, closed to it, or saved by a newer "
    'Designer than this one (16.1.2).'
)


@pytest.mark.parametrize('load', ['open_package', 'load_package_file'])
def test_a_file_designer_cant_read_is_refused(helpers: types.ModuleType, sbs: str, load: str) -> None:
    # Designer raises nothing and gives None. load_package_file, set_link_display's reload, said it had loaded it
    _loads(helpers, None)
    with pytest.raises(RuntimeError) as raised:
        getattr(helpers, load)(sbs)
    assert str(raised.value) == NOT_READ % sbs


def test_the_tool_sends_an_absolute_path_in_an_undo_step(
    sent: list[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # Designer would resolve a relative path against its own folder (REVIEW.md SRV-27)
    monkeypatch.chdir(tmp_path)
    server.open_package('pkg.sbs')
    [code] = sent
    path = str(tmp_path / 'pkg.sbs')
    assert undone(code).rstrip().splitlines()[-1] == 'open_package(%r)' % path
    assert server.STEPS[-1].name.startswith('Claude: open package ' + path)
