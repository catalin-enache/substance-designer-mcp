"""designer_status' listing of the open packages, their graphs and the graph in the editor: the script it sends to
Designer, run on a faked sd. In Designer: tests/test_all_tools/lookup/addresses.py and bridge/checks.py."""

import contextlib
import io
import sys
from types import SimpleNamespace

import pytest
from describe_fakes import Package

from conftest import fake_bridge, patch_server, server


class Resource:
    """Stands for a resource of a package at `path`, its folders and its identifier, or for a node's own function, which
    has neither and which no package lists. Its class's name is the kind the listing gives."""

    def __init__(self, path: str, package: Package) -> None:
        self.path, self.package = path, package
        self.identifiers_read = 0
        if path:
            package.resources.append(self)

    def getIdentifier(self) -> str:
        self.identifiers_read += 1
        return self.path.rpartition('/')[2]

    def getUrl(self) -> str:
        return 'pkg:///%s?dependency=1' % self.path if self.path else ''

    def getPackage(self) -> Package:
        return self.package


class SDSBSCompGraph(Resource):
    """A compositing graph."""


class SDSBSFunctionGraph(Resource):
    """A function graph, or a node's own function."""


class SDResourceBitmap(Resource):
    """An image, which no tool takes by its address."""


def listed(monkeypatch: pytest.MonkeyPatch, packages: list[Package], current: Resource | None) -> list[str]:
    """The listing's lines, from the first package's, with `packages` the user packages and `current` in the editor."""
    app = SimpleNamespace(
        getVersion=lambda: '16.0.7',
        getPackageMgr=lambda: SimpleNamespace(getUserPackages=lambda: packages),
        getQtForPythonUIMgr=lambda: SimpleNamespace(getCurrentGraph=lambda: current),
    )
    sd = SimpleNamespace(getContext=lambda: SimpleNamespace(getSDApplication=lambda: app))
    monkeypatch.setitem(sys.modules, 'sd', sd)

    def run(code: str) -> str:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            exec(code, {})
        return out.getvalue()

    idle = '%s v3: idle, 0 queued' % server.PLUGIN
    patch_server(monkeypatch, '_send', lambda request, wait, port=None: {'ok': True, 'output': idle})
    fake_bridge(monkeypatch, run)
    lines: list[str] = server.designer_status().splitlines()
    return lines[next(k for k, line in enumerate(lines) if line.startswith(('package:', 'open graph:'))) :]


def test_a_name_that_several_have_is_listed_as_their_addresses(monkeypatch: pytest.MonkeyPatch) -> None:
    # two function graphs share a name within one package only, as a tool looks for one in its graph's package
    walls, tiles = Package('/p/walls.sbs'), Package('', '{2}')
    for path in ('wall', 'v2/wall', 'floor'):
        SDSBSCompGraph(path, walls)
    for path in ('wall', 'shade', 'fold/shade'):
        SDSBSFunctionGraph(path, walls)
    for path in ('floor', 'mats/floor'):
        SDResourceBitmap(path, walls)
    SDSBSCompGraph('wall', tiles)
    SDSBSFunctionGraph('shade', tiles)
    assert listed(monkeypatch, [walls, tiles], None) == [
        'package: /p/walls.sbs',
        '    SDSBSCompGraph pkg:///wall',
        '    SDSBSCompGraph pkg:///v2/wall',
        '    SDSBSCompGraph floor',
        '    SDSBSFunctionGraph wall',
        '    SDSBSFunctionGraph pkg:///shade',
        '    SDSBSFunctionGraph pkg:///fold/shade',
        '    SDResourceBitmap floor',
        '    SDResourceBitmap floor',
        'package: (an unsaved package, UID {2})',
        '    SDSBSCompGraph pkg:///wall',
        '    SDSBSFunctionGraph shade',
        'open graph: none',
    ]


def test_graphs_at_one_address_keep_their_name(monkeypatch: pytest.MonkeyPatch) -> None:
    # REVIEW.md SRV-455: their address tells them apart no more than their name does. Designer's library has a node and
    # its versions so, and two packages made in Designer can each have a New_Graph
    versions = [Package('/library/%s.sbs' % name) for name in ('clouds', 'clouds_v2')]
    shown, _ = [SDSBSCompGraph('clouds', package) for package in versions]
    for package in versions:
        SDSBSFunctionGraph('shade', package)
    kept = ['    SDSBSCompGraph clouds', '    SDSBSFunctionGraph shade']
    said = ['package: /library/clouds.sbs', *kept, 'package: /library/clouds_v2.sbs', *kept]
    assert listed(monkeypatch, versions, shown) == [
        *said,
        'open graph: SDSBSCompGraph clouds in /library/clouds.sbs',
    ]
    # one more at another address: each by its address, which reaches that one
    users = Package('/p/users.sbs')
    SDSBSCompGraph('mats/clouds', users)
    lines = listed(monkeypatch, [*versions, users], None)
    assert [line.split()[1] for line in lines if 'CompGraph' in line] == ['pkg:///clouds'] * 2 + ['pkg:///mats/clouds']


def test_the_open_graph_of_a_package_not_listed_is_told_from_its_listed_namesake(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # REVIEW.md SRV-451: a graph opened from its instance, its package loaded only as a dependency. Its name reaches the
    # listed one
    host, dependency = Package('/p/host.sbs'), Package('/p/walls.sbs')
    SDSBSCompGraph('wall', host)
    in_mats, floor = (SDSBSCompGraph(path, dependency) for path in ('mats/wall', 'floor'))
    for current, name in ((in_mats, 'pkg:///mats/wall'), (floor, 'floor')):
        shown = listed(monkeypatch, [host], current)[-1]
        assert shown == 'open graph: SDSBSCompGraph %s in /p/walls.sbs' % name


def test_the_open_function_graph_comes_with_what_takes_it(monkeypatch: pytest.MonkeyPatch) -> None:
    walls = Package('/p/walls.sbs')
    SDSBSFunctionGraph('shade', walls)
    in_fold = SDSBSFunctionGraph('fold/shade', walls)
    said = '`graph` takes no function graph: name a compositing graph of that package, and give `function` this one'
    assert listed(monkeypatch, [walls], in_fold)[-1] == (
        'open graph: SDSBSFunctionGraph pkg:///fold/shade in /p/walls.sbs. ' + said
    )
    # no tool takes a node's own function
    assert listed(monkeypatch, [walls], SDSBSFunctionGraph('', walls))[-1] == (
        "open graph: a node's own SDSBSFunctionGraph in /p/walls.sbs. The tools take no graph of that kind: name a "
        'compositing graph of that package'
    )


def test_the_names_are_read_once_whatever_the_number_of_graphs(monkeypatch: pytest.MonkeyPatch) -> None:
    # REVIEW.md SRV-451: each graph read every graph's name, and each function graph listed its package again
    def reads(graphs: int) -> tuple[int, int]:
        """How often the package was listed, and the most often one resource's identifier was read."""
        package = Package('/p/walls.sbs')
        kinds = (SDSBSCompGraph, SDSBSFunctionGraph)
        held = [kind('%s%d' % (kind.__name__, n), package) for n in range(graphs) for kind in kinds]
        listed(monkeypatch, [package], held[0])
        return package.listed, max(r.identifiers_read for r in held)

    assert reads(2) == reads(20)
