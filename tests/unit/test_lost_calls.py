"""The calls of function graphs that a package's saved file loses once it is opened again (_lost_calls, save_package):
their address names a dependency the file doesn't hold (REVIEW.md HLP-439). The file's elements are those Designer 16.1.2
wrote for each kind of function."""

import types
from pathlib import Path

import pytest
from describe_fakes import Graph, Package

from conftest import FakeGraph

CALL = (
    '<paramValue><dynamicValue><rootnode v="1"/><paramNodes><paramNode><uid v="1"/><function v="instance"/><funcDatas>'
    '<funcData><name v="instance"/><constantValue><constantValueString v="pkg:///%s?dependency=%d"/></constantValue>'
    '</funcData></funcDatas></paramNode></paramNodes></dynamicValue></paramValue>'
)
OWN, OTHERS = 7, 9  # the package's number in the file, and another package's
PARAMETER = '<parameter><name v="%s"/><relativeTo v="0"/>' + CALL + '</parameter>'
BITMAP = (
    '<parameter><name v="bitmapresourcepath"/><paramValue><constantValueString v="pkg:///image?dependency=7"/></paramValue>'
    '</parameter>'
)
NODE = '<compNode><uid v="%d"/><compImplementation>%s</compImplementation></compNode>'
FILTER = '<compFilter><parameters>%s</parameters></compFilter>'
FX_MAP = (  # its node 30 holds its parameters in the set 29, its node 32 in the set 31
    '<compFilter><paramsGraphs><paramsGraph><paramsGraphDatas><paramsGraphData><uid v="29"/><parameters>%s'
    '</parameters></paramsGraphData><paramsGraphData><uid v="31"/></paramsGraphData></paramsGraphDatas><paramsGraphNodes>'
    '<paramsGraphNode><uid v="30"/><data v="29"/></paramsGraphNode><paramsGraphNode><uid v="32"/><data v="31"/>'
    '</paramsGraphNode></paramsGraphNodes></paramsGraph></paramsGraphs></compFilter>'
)


def saved(tmp_path: Path, content: str, own: bool) -> types.SimpleNamespace:
    """A package whose file holds `content`, and another package among its dependencies; itself too with `own`."""
    dependency = '<dependency><filename v="%s"/><uid v="%d"/></dependency>'
    held = dependency % ('sbs://lib.sbs', OTHERS) + (dependency % ('?himself', OWN) if own else '')
    path = tmp_path / 'saved.sbs'
    path.write_text('<package><dependencies>%s</dependencies><content>%s</content></package>' % (held, content))
    return types.SimpleNamespace(getFilePath=lambda: str(path), getChildrenResources=lambda recursive: [])


def in_folder(content: str) -> str:
    return (
        '<group><identifier v="mats"/><content><group><identifier v="v2"/><content>%s</content></group></content></group>'
        % content
    )


def wall(nodes: str, own: str = '') -> str:
    return '<graph><identifier v="wall"/><compNodes>%s</compNodes><baseParameters>%s</baseParameters></graph>' % (
        nodes,
        own,
    )


CASES = [
    ("a graph's own parameter", wall('', PARAMETER % ('outputsize', 'size', OWN)), ['wall.$outputsize calls size']),
    ("a node's", wall(NODE % (11, FILTER % PARAMETER % ('opacitymult', 'half', OWN))), ['wall/11.opacitymult calls half']),
    ("a node's $ parameter", wall(NODE % (12, FILTER % PARAMETER % ('format', 'v2/given', OWN))), ['wall/12.$format calls v2/given']),
    ("one inside an FX-Map", wall(NODE % (13, FX_MAP % PARAMETER % ('opacity', 'half', OWN))), ['wall/13/30.opacity calls half']),
    ("an inner node's seed", wall(NODE % (13, FX_MAP % PARAMETER % ('randomseed', 'seed', OWN))), ['wall/13/30.randomseed calls seed']),
    ("a function graph's", '<function><identifier v="half"/>%s</function>' % (CALL % ('leaf', OWN)), ['half calls leaf']),
    ("one named as a $ parameter", '<function><identifier v="tiling"/>%s</function>' % (CALL % ('leaf', OWN)), ['tiling calls leaf']),
    ("a node's, of a graph in a folder", in_folder(wall(NODE % (11, FILTER % PARAMETER % ('opacitymult', 'half', OWN)))), ['mats/v2/wall/11.opacitymult calls half']),
    ("a function graph's in a folder", in_folder('<function><identifier v="half"/>%s</function>' % (CALL % ('leaf', OWN))), ['mats/v2/half calls leaf']),
    ("a bitmap's address", wall(NODE % (14, FILTER % BITMAP)), []),
    ("another package's function graph", wall('', PARAMETER % ('outputsize', 'size', OTHERS)), []),
]  # fmt: skip


@pytest.mark.parametrize(('content', 'lost'), [c[1:] for c in CASES], ids=[c[0] for c in CASES])
def test_a_call_whose_dependency_the_file_lacks_is_named(
    faked_helpers: types.ModuleType, tmp_path: Path, content: str, lost: list[str]
) -> None:
    assert faked_helpers._lost_calls(saved(tmp_path, content, own=False)) == lost
    assert faked_helpers._lost_calls(saved(tmp_path, content, own=True)) == []


def test_the_open_packages_are_walked_once_for_all_the_calls_lost(
    faked_helpers: types.ModuleType, tmp_path: Path
) -> None:
    # REVIEW.md HLP-447: once per call, the walks grew with the calls, each with the graphs open
    content = ''.join(
        '<graph><identifier v="%s"/><compNodes>%s</compNodes></graph>'
        % (name, NODE % (11, FILTER % PARAMETER % ('opacitymult', 'half', OWN)))
        for name in ('wall', 'floor')
    )
    vars(faked_helpers)['SDSBSCompGraph'] = Graph
    listed = faked_helpers._PM.getUserPackages
    for own, lost in ((True, []), (False, ['wall/11.opacitymult calls half', 'floor/11.opacitymult calls half'])):
        pkg = Package(saved(tmp_path, content, own).getFilePath())
        for name in ('wall', 'floor'):
            Graph([], identifier=name, package=pkg)
        listed.reset_mock()
        assert faked_helpers._lost_calls(pkg) == lost
        assert listed.call_count == len(lost[:1])


# one line for every call it can name, so no cause in it (REVIEW.md HLP-442, SRV-446)
LOSES = (
    'WARNING: opened again, this file loses these calls of function graphs: %s. Give each caller its function again then: '
    "its expression with set_function, or with set_fx_map in an FX-Map, and in Designer for a graph's own parameter. Both "
    "tools call the package's own function graphs and those of functions.sbs, functions_hash.sbs and 3d_functions.sbs in "
    "Designer's library, and no others."
)


def test_a_save_says_which_calls_are_lost_and_what_gives_them_back(
    faked_helpers: types.ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    nodes = ''.join(NODE % (n, FILTER % PARAMETER % ('opacitymult', 'half', OWN)) for n in range(11, 13))
    pkg = saved(tmp_path, wall(nodes, PARAMETER % ('outputsize', 'size', OWN)), own=False)
    vars(faked_helpers).update(_package_of=lambda identifier: (pkg, None), _refuse_unsaved_dependencies=lambda p: None)
    faked_helpers.save_package('wall')
    first, warning = capsys.readouterr().out.splitlines()
    assert first == 'saved ' + pkg.getFilePath()
    lost = 'wall/11.opacitymult calls half, wall/12.opacitymult calls half, wall.$outputsize calls size'
    assert warning == LOSES % lost + (
        " The guide's section Input values and function graphs says how to keep, before the package is closed, a call made "
        'or brought back by an Undo since it was opened.'
    )
    pkg = saved(tmp_path, wall(nodes), own=True)
    faked_helpers.save_package('wall')
    assert capsys.readouterr().out.splitlines() == ['saved ' + pkg.getFilePath()]


def test_the_save_of_set_link_display_gives_the_same_line(
    faked_helpers: types.ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    pkg = saved(tmp_path, wall('', PARAMETER % ('outputsize', 'size', OWN)), own=False)
    g = types.SimpleNamespace(getPackage=lambda: pkg, getIdentifier=lambda: 'wall', getUrl=lambda: 'pkg:///wall')
    vars(faked_helpers).update(
        find_graph=lambda identifier: g,
        _is_library_package=lambda p: False,
        _refuse_unsaved_dependencies=lambda p: None,
        SDSBSCompGraph=FakeGraph,
    )
    for save, lost in ((False, []), (True, ['LOST=' + LOSES % 'wall.$outputsize calls size'])):
        faked_helpers.package_file_of('wall', save=save)
        assert [line for line in capsys.readouterr().out.splitlines() if line.startswith('LOST=')] == lost
