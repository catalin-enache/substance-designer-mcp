"""The refusal for Designer's library packages (designer_helpers): one message on every path, with fake
graphs and packages (ROADMAP item 27; REVIEW.md HLP-10, HLP-14, HLP-18, HLP-20). The live self-test runs
what the message suggests (tests/test_all_tools/safeguards/checks.py)."""

import ast
import os
import types
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import cast
from unittest import mock

import pytest

import designer_helpers  # conftest puts mcp_server on sys.path
from conftest import FakeGraph, fake_package

LIBRARY = '/app/packages/bevel.sbs'
WAY = (
    'describe_graph and list_graph_inputs read a library graph, by the definition search_nodes gives. To change one, copy '
    "its .sbs file out of Designer's library folder and open the copy with open_package. While the graph is open in "
    "Designer's editor (the user opens it, open_graph can't), the other read tools take its name, and snapshot_graph "
    'keeps a copy'
)
BY_NAME = "No user graph is named 'bevel', only a graph of Designer's library. "


def package(file: str, *graphs: str) -> mock.MagicMock:
    p = mock.MagicMock()
    p.getFilePath.return_value = file
    p.getChildrenResources.return_value = [FakeGraph(g, p) for g in graphs]
    return p


@pytest.fixture
def helpers(faked_helpers: types.ModuleType) -> types.ModuleType:
    """The helpers as sent to Designer, a library package and a user's one open, the library graph bevel in the editor."""
    module = faked_helpers
    library, mine = package(LIBRARY, 'bevel', 'shared'), package('/p/mine.sbs', 'G', 'shared')
    vars(module)['_PM'] = mock.MagicMock()
    module._PM.getUserPackages.return_value = [library, mine]
    vars(module)['SDSBSCompGraph'] = FakeGraph
    vars(module)['_is_library_file'] = lambda file: file == LIBRARY
    vars(module)['_current_graph'] = lambda: library.getChildrenResources()[0]
    return module


def real_check(helpers: types.ModuleType) -> Callable[[mock.MagicMock], bool]:
    """_is_library_package as sent to Designer (the fixture replaces the check of a file it makes, for the
    other tests)."""
    namespace: dict[str, object] = {'os': os, '_APP': helpers._APP, 'SDApplicationPath': mock.MagicMock()}
    tree = ast.parse(designer_helpers.source())
    names = ('_is_library_package', '_library_folder', '_is_library_file')
    found = [f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name in names]
    for function in found:
        function.returns = None
        for arg in function.args.args:
            arg.annotation = None
    exec(compile(ast.Module([*found], []), 'designer_helpers', 'exec'), namespace)
    return cast(Callable[[mock.MagicMock], bool], namespace['_is_library_package'])


def closed(helpers: types.ModuleType) -> types.ModuleType:
    """With no graph in the editor."""
    vars(helpers)['_current_graph'] = lambda: None
    return helpers


REFUSALS = [
    ('a library graph by name', lambda h: closed(h).find_graph('bevel'), BY_NAME),
    (
        'a library graph by address',
        lambda h: closed(h).find_graph('pkg:///bevel'),
        "No user graph has the address 'pkg:///bevel', only a graph of Designer's library. ",
    ),
    *(
        (  # REVIEW.md HLP-476
            'a library graph as a listing names it: ' + name,
            lambda h, name=name: closed(h).find_graph(name),
            "No user graph has the address %r: '<file>.sbs/<graph>' names a graph of Designer's library. " % name,
        )
        for name in ('materials/pbr/bevel.sbs/bevel', 'instance:bevel.sbs/bevel')
    ),
    (
        # its address in its package is no definition: a tool that reads library graphs refuses it so too
        "a library graph by its address, for a tool that reads the library's",
        lambda h: closed(h).find_graph('pkg:///bevel', library=True),
        "No user graph has the address 'pkg:///bevel', only a graph of Designer's library. ",
    ),
    ('saving by name', lambda h: closed(h)._package_of('bevel'), BY_NAME),
    ('saving the open one by name', lambda h: h._package_of('bevel'), LIBRARY + " belongs to Designer's library; not "),
    ('saving by file', lambda h: h._package_of(LIBRARY), LIBRARY + " belongs to Designer's library; not saving it"),
    (
        'saving the editor graph',
        lambda h: h._package_of(None),
        LIBRARY + " belongs to Designer's library; not saving it",
    ),
    ('closing by name', lambda h: closed(h).close_package('bevel'), BY_NAME),
    (
        'closing by file',
        lambda h: h.close_package(LIBRARY),
        LIBRARY + " belongs to Designer's library; not closing it. ",
    ),
    (
        'closing the editor graph',
        lambda h: h.close_package(None),
        LIBRARY + " belongs to Designer's library; not closing it. ",
    ),
    (
        'opening',
        lambda h: h.open_package(LIBRARY),
        LIBRARY + " belongs to Designer's library; not opening it. ",
    ),
    ('the file edit by name', lambda h: closed(h).package_file_of('bevel'), BY_NAME),
    (
        'the file edit of the open one by name',
        lambda h: h.package_file_of('bevel'),
        "Graph 'bevel' belongs to Designer's library; its file is not edited. ",
    ),
    (
        'the file edit, editor graph',
        lambda h: h.package_file_of(None),
        "Graph 'bevel' belongs to Designer's library; its file is not edited. ",
    ),
]


@pytest.mark.parametrize(('why', 'refused', 'start'), REFUSALS, ids=[r[0] for r in REFUSALS])
def test_every_path_refuses_with_one_way_to_keep_a_copy(
    helpers: types.ModuleType, why: str, refused: Callable[[types.ModuleType], object], start: str
) -> None:
    with pytest.raises(RuntimeError) as raised:
        refused(helpers)
    message = str(raised.value)
    assert message.startswith(start), why
    assert message.endswith(WAY), why
    assert 'save_as' not in message and '\n' not in message, why  # set_link_display reports the last line
    helpers._PM.savePackage.assert_not_called()
    helpers._PM.unloadUserPackage.assert_not_called()
    helpers._PM.loadUserPackage.assert_not_called()


def test_a_save_with_the_refused_graph_saves_nothing(helpers: types.ModuleType) -> None:
    with pytest.raises(RuntimeError):
        helpers.package_file_of(None, save=True)
    helpers._PM.savePackage.assert_not_called()


def test_a_name_in_no_package_is_still_just_not_found(helpers: types.ModuleType) -> None:
    with pytest.raises(RuntimeError, match=r"^Graph 'nope' not found in open user packages\.$"):
        helpers.find_graph('nope')


def test_the_open_library_graph_is_found_by_its_name_as_by_none(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-371: once several agents work, a call names its graph, and no tool could read this one any more
    assert helpers.find_graph('bevel') is helpers.find_graph(None) is helpers._current_graph()
    assert helpers.find_graph('pkg:///bevel') is helpers._current_graph()


def test_a_graph_of_a_node_in_the_editor_says_what_it_is(helpers: types.ModuleType) -> None:
    # REVIEW.md SRV-337: Designer gives a Pixel Processor's own function no identifier
    vars(helpers)['_current_graph'] = lambda: mock.MagicMock(**{'getIdentifier.return_value': ''})
    with pytest.raises(RuntimeError, match=r"The graph open in the UI \(a node's own\) is not a compositing graph"):
        helpers.find_graph(None)


def test_the_users_graph_wins_over_a_library_graph_of_the_same_name(helpers: types.ModuleType) -> None:
    assert helpers.find_graph('shared').getPackage().getFilePath() == '/p/mine.sbs'


# REVIEW.md HLP-55: with no graph given, the editor's graph can be a library one. Designer takes the edit (the
# package counts as modified, and another package's instance of the graph sees it at once; measured)
EDITS = [
    ('apply_edits', lambda h, g: h.apply_edits(g, [])),
    ('move_nodes', lambda h, g: h.move_nodes(g, {})),
    ('set_params', lambda h, g: h.set_params(g, '1', {})),
    ('add_node', lambda h, g: h.add_node(g, 'levels')),
    ('connect', lambda h, g: h.connect(g, '1', '2', 'input1')),
    ('disconnect', lambda h, g: h.disconnect(g, '1', 'input1')),
    ('delete_nodes', lambda h, g: h.delete_nodes(g, ['1'])),
    ('import_bitmap', lambda h, g: h.import_bitmap(g, __file__)),
    ('expose_param', lambda h, g: h.expose_param(g, '1', 'p')),
    ('add_input', lambda h, g: h.add_input(g, 'i', 'float')),
    ('delete_function', lambda h, g: h.delete_function(g, 'f')),
    ('remove_graph_input', lambda h, g: h.remove_graph_input(g, 'i')),
    ('set_graph_size', lambda h, g: h.set_graph_size(g, 10)),
    ('arrange_graph', lambda h, g: h.arrange_graph(g)),
    ('sweep_param', lambda h, g: h.sweep_param(g, '1', 'p', [1], '/tmp')),
    ('parameters_to_fit', lambda h, g: h.parameters_to_fit(g, [('1', 'p')], '2', None)),
    ('try_values', lambda h, g: h.try_values(g, [('1', 'p')], [[1]], '/tmp', '2')),
    ('function_target', lambda h, g: h.function_target(g, '1', None, False)),
    ('set_function', lambda h, g: h.set_function(g, {}, {})),
    ('function_resource_target', lambda h, g: h.function_resource_target(g, 'f', False)),
    ('set_function_resource', lambda h, g: h.set_function_resource(g, {}, [], {})),
]


@pytest.mark.parametrize(('name', 'edit'), EDITS, ids=[e[0] for e in EDITS])
def test_no_edit_reaches_a_library_graph_in_the_editor(
    helpers: types.ModuleType, name: str, edit: Callable[[types.ModuleType, str | None], object]
) -> None:
    for graph in (None, 'bevel'):
        with pytest.raises(RuntimeError) as raised:
            edit(helpers, graph)
        refusal = "Graph 'bevel' belongs to Designer's library, and tools don't edit it. " + WAY
        assert str(raised.value) == refusal, (name, graph)


@pytest.mark.parametrize('read', ['steps_target', 'dump_steps'])
def test_the_steps_of_a_library_graph_say_why_reading_them_edits_it(helpers: types.ModuleType, read: str) -> None:
    calls: dict[str, Callable[[str | None], object]] = {
        'steps_target': lambda g: helpers.steps_target(g, '1'),
        'dump_steps': lambda g: helpers.dump_steps(g, {}, [], [], '/tmp'),
    }
    for graph in (None, 'bevel'):
        with pytest.raises(RuntimeError) as raised:
            calls[read](graph)
        assert str(raised.value) == (
            "Graph 'bevel' belongs to Designer's library, and tools don't edit it: node_stats reads a step on a copy of "
            'the node, made in its graph and deleted. Copy the graph into a package of your own first. ' + WAY
        ), graph


def test_every_helper_either_edits_through_the_check_or_only_reads(helpers: types.ModuleType) -> None:
    # a new helper using find_graph has to be put in one group or the other
    reads = {
        '_found_by_name',
        '_graph_to_edit',
        '_package_of',
        'describe_frame',
        'describe_function',
        'describe_graph',
        'describe_summary',
        'describe_upstream',
        'dump_node_pixels',
        'export_outputs',
        'list_graph_inputs',
        'open_graph',
        'package_file_of',
        'save_node_output',
        'save_package_copy',
        '_set_up_checked',  # the 3D set-up's: counts the graph's outputs, which the set-up computes and puts on the mesh
    }
    tree = ast.parse(designer_helpers.source())
    uses = {
        f.name
        for f in tree.body
        if isinstance(f, ast.FunctionDef)
        for n in ast.walk(f)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'find_graph'
    }
    assert uses == reads
    # those that take a graph of Designer's library that isn't in the editor, loading its package: the helpers of
    # describe_graph and list_graph_inputs, and no other
    takes = {
        f.name
        for f in tree.body
        if isinstance(f, ast.FunctionDef)
        for n in ast.walk(f)
        if isinstance(n, ast.Call) and ast.unparse(n.func) == 'find_graph' and (len(n.args) > 1 or n.keywords)
    }
    assert takes == {
        'describe_frame',
        'describe_function',
        'describe_graph',
        'describe_summary',
        'describe_upstream',
        'list_graph_inputs',
    }


def test_a_library_graph_object_is_refused_too(helpers: types.ModuleType) -> None:
    library = helpers._PM.getUserPackages()[0].getChildrenResources()[0]
    with pytest.raises(RuntimeError, match="tools don't edit it"):
        helpers._graph_to_edit(library)


def test_the_users_graph_passes_the_check(helpers: types.ModuleType) -> None:
    assert helpers._graph_to_edit('G').getIdentifier() == 'G'


# REVIEW.md HLP-57: 30 of Designer 16's packages are in subfolders of `packages` (materials/pbr/...)
LOCATIONS = [
    ('directly in the folder', 'app/packages/bevel.sbs', True),
    ('in a subfolder', 'app/packages/materials/pbr/concrete_070.sbs', True),
    ('a parent folder spelled with ..', 'app/packages/materials/../bevel.sbs', True),
    ('a doubled separator', 'app//packages/bevel.sbs', True),
    ('a folder whose name only starts the same', 'app/packages_extra/bevel.sbs', False),
    ('beside the folder', 'app/bevel.sbs', False),
    ("a project's own packages folder", 'project/packages/bevel.sbs', False),
]


@pytest.mark.parametrize(('why', 'file', 'library'), LOCATIONS, ids=[c[0] for c in LOCATIONS])
def test_a_library_package_is_any_file_under_the_folder(
    helpers: types.ModuleType, tmp_path: Path, why: str, file: str, library: bool
) -> None:
    (tmp_path / 'app/packages/materials/pbr').mkdir(parents=True)
    vars(helpers)['_APP'] = mock.MagicMock()
    helpers._APP.getPath.return_value = str(tmp_path / 'app')
    assert real_check(helpers)(package(str(tmp_path) + '/' + file)) is library, why


def test_a_library_folder_reached_through_a_link_is_the_same_folder(helpers: types.ModuleType, tmp_path: Path) -> None:
    (tmp_path / 'app/packages').mkdir(parents=True)
    (tmp_path / 'link').symlink_to(tmp_path / 'app')
    vars(helpers)['_APP'] = mock.MagicMock()
    helpers._APP.getPath.return_value = str(tmp_path / 'link')
    assert real_check(helpers)(package(str(tmp_path / 'app/packages/bevel.sbs'))) is True
    helpers._APP.getPath.return_value = str(tmp_path / 'app')
    assert real_check(helpers)(package(str(tmp_path / 'link/packages/bevel.sbs'))) is True


def test_a_library_file_in_another_letter_case_is_a_library_file(helpers: types.ModuleType, tmp_path: Path) -> None:
    # REVIEW.md HLP-451: macOS finds the file, and neither realpath nor normcase gives its letters back there
    (tmp_path / 'packages' / 'sub').mkdir(parents=True)
    (tmp_path / 'packages' / 'sub' / 'bevel.sbs').touch()
    if not (tmp_path / 'PACKAGES').exists():
        pytest.skip('this file system tells letter cases apart')
    vars(helpers)['_APP'] = mock.MagicMock()
    helpers._APP.getPath.return_value = str(tmp_path)
    assert real_check(helpers)(package(str(tmp_path / 'PACKAGES' / 'sub' / 'BEVEL.sbs'))) is True
    assert real_check(helpers)(package(str(tmp_path / 'PACKAGES' / 'sub' / 'none.sbs'))) is True  # not there
    assert real_check(helpers)(package(str(tmp_path / 'mine' / 'bevel.sbs'))) is False


def test_an_unsaved_package_or_another_drive_isnt_a_library_package(
    helpers: types.ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    vars(helpers)['_APP'] = mock.MagicMock()
    helpers._APP.getPath.return_value = str(tmp_path)
    assert real_check(helpers)(package('')) is False

    def other_drive(paths: Iterable[str]) -> str:  # what Windows does for two drives
        raise ValueError('Paths do not have the same drive')

    monkeypatch.setattr(os.path, 'commonpath', other_drive)
    assert real_check(helpers)(package(str(tmp_path / 'packages/bevel.sbs'))) is False


@pytest.mark.parametrize('file', ['bevel.sbs', 'new.sbs', 'a folder of mine/new.sbs'])
@pytest.mark.parametrize(
    ('call', 'refused'),
    [
        (lambda h, path: h.save_package('/p/mine.sbs', path), "the package wasn't saved"),
        (lambda h, path: h.create_graph('wall', path, 4), 'no graph was created'),
    ],
    ids=['save_package', 'create_graph'],
)
def test_nothing_is_saved_into_the_library_folder(
    faked_helpers: types.ModuleType,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    call: Callable[[types.ModuleType, str], None],
    refused: str,
    file: str,
) -> None:
    # REVIEW.md HLP-455: Designer's own file would be replaced, for every later project
    (tmp_path / 'packages').mkdir()
    (tmp_path / 'packages' / 'bevel.sbs').touch()
    manager = mock.MagicMock()
    manager.getUserPackages.return_value = [fake_package('/p/mine.sbs', 'mine')]
    vars(faked_helpers).update(_PM=manager, _APP=mock.MagicMock(), _lost_calls_line=lambda p: '')
    faked_helpers._APP.getPath.return_value = str(tmp_path)
    path = tmp_path / 'packages' / file
    with pytest.raises(RuntimeError) as raised:
        call(faked_helpers, str(path))
    assert str(raised.value) == (
        "%s is in the folder of Designer's library, so %s. Give a path outside it." % (path, refused)
    )
    assert os.listdir(tmp_path / 'packages') == ['bevel.sbs']
    manager.savePackageAs.assert_not_called()
    manager.newUserPackage.assert_not_called()
    assert capsys.readouterr().out == ''
    elsewhere = str(tmp_path / 'mine' / 'new.sbs')
    call(faked_helpers, elsewhere)
    assert manager.savePackageAs.call_args.args[1] == elsewhere
