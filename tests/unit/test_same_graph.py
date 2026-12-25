"""_same_graph (designer_helpers): when two graphs are the same graph, run with fake graphs and
packages. Packages are told apart by file; only two never saved by UID (REVIEW.md HLP-53, HLP-54). Graphs of one
package are told apart by their addresses, as two in different folders can share an identifier: two compositing graphs
(SRV-440), or one and a function graph (HLP-429)."""

import types
from pathlib import Path
from unittest import mock

import pytest

from conftest import FakeGraph, fake_package, two_graphs


@pytest.fixture
def helpers(faked_helpers: types.ModuleType) -> types.ModuleType:
    """The shared faked helpers (conftest), as they are."""
    return faked_helpers


def graph(path: str, file: str, uid: str) -> types.SimpleNamespace:
    """A graph at `path` in its package, its folder and identifier. The number Designer gives a package in its resources'
    URLs changes when it is loaded again."""
    package = types.SimpleNamespace(getFilePath=lambda: file, getUID=lambda: uid)
    url = 'pkg:///%s?dependency=%d' % (path, id(package))
    identifier = path.rpartition('/')[2]
    return types.SimpleNamespace(getIdentifier=lambda: identifier, getUrl=lambda: url, getPackage=lambda: package)


U, V = '{7118f88c-fa69-44e8-a0de-9d25423b6019}', '{e4330d13-6031-4aa6-a58f-72fa9601ee0b}'

CASES = [
    # (graph a, graph b, the same graph?, why)
    (('G', '/p/A.sbs', U), ('G', '/p/A.sbs', U), True, 'one package'),
    (('G', '/p/A.sbs', U), ('G', '/p/sub/../A.sbs', U), True, 'one file under two spellings'),
    (('G', '/p/A.sbs', U), ('G', '/p/copy.sbs', U), False, 'a copy of the file: its UID, another file'),
    (('G', '/p/A.sbs', U), ('G', '', U), False, 'saved and never saved, one UID (an old snapshot opened)'),
    (('G', '', U), ('G', '/p/A.sbs', U), False, 'never saved and saved, one UID, the other way round'),
    (('G', '', U), ('G', '', U), True, 'never saved, one UID: one package'),
    (('G', '', U), ('G', '', V), False, 'two packages never saved'),
    (('G', '/p/A.sbs', U), ('H', '/p/A.sbs', U), False, 'two graphs of one package'),
    (('G', '/p/A.sbs', U), ('v2/G', '/p/A.sbs', U), False, 'one identifier in two folders of one package'),
]


@pytest.mark.parametrize(('a', 'b', 'same', 'why'), CASES, ids=[c[3] for c in CASES])
def test_same_graph(
    helpers: types.ModuleType, a: tuple[str, str, str], b: tuple[str, str, str], same: bool, why: str
) -> None:
    assert helpers._same_graph(graph(*a), graph(*b)) is same, why


def test_no_graph_is_never_the_same(helpers: types.ModuleType) -> None:
    g = graph('G', '/p/A.sbs', U)
    assert helpers._same_graph(None, g) is False and helpers._same_graph(g, None) is False


def opened(helpers: types.ModuleType, *packages: mock.MagicMock, editor: FakeGraph | None = None) -> None:
    """The user's open packages, and the graph in the editor."""
    vars(helpers).update(
        SDSBSCompGraph=FakeGraph,
        _PM=mock.MagicMock(),
        _is_library_package=lambda p: False,
        _current_graph=lambda: editor,
    )
    helpers._PM.getUserPackages.return_value = packages


def walls(file: str, *folders: str) -> mock.MagicMock:
    """A package holding a graph `wall` in each of `folders`, '' for its root."""
    package = fake_package(file, 'wall')
    package.getChildrenResources.return_value = [FakeGraph('wall', package, folder) for folder in folders]
    return package


@pytest.mark.parametrize(
    ('packages', 'given', 'said'),
    [
        (
            [('/p/A.sbs', ''), ('/p/B.sbs', '')],
            'wall',
            "2 open graphs are named 'wall': pkg:///wall in /p/A.sbs, pkg:///wall in /p/B.sbs. Open the one you mean in "
            'Designer or close the others.',
        ),
        (
            [('/p/A.sbs', ''), ('/p/B.sbs', '')],
            'pkg:///wall',
            "2 open graphs have the address 'pkg:///wall': pkg:///wall in /p/A.sbs, pkg:///wall in /p/B.sbs. Open the "
            'one you mean in Designer or close the others.',
        ),
        (
            [('/p/C.sbs', '', 'v2/')],
            'wall',
            "2 open graphs are named 'wall': pkg:///wall in /p/C.sbs, pkg:///v2/wall in /p/C.sbs. Pass the address of "
            'the one you mean instead of the name.',
        ),
        (
            [('/p/A.sbs', ''), ('/p/A.sbs', '')],
            'wall',
            "2 open graphs are named 'wall': pkg:///wall in /p/A.sbs, pkg:///wall in /p/A.sbs. Open the one you mean in "
            'Designer.',
        ),
    ],
    ids=['one address in two packages', 'that address given', 'two addresses in one package', 'one file open twice'],
)
def test_a_name_or_an_address_several_graphs_have_is_refused_with_the_address_and_the_package_of_each(
    helpers: types.ModuleType, packages: list[tuple[str, ...]], given: str, said: str
) -> None:
    # with none in the editor. Of one file open twice, closing the other copy closes both (REVIEW.md HLP-433)
    opened(helpers, *(walls(*package) for package in packages))
    with pytest.raises(RuntimeError) as raised:
        helpers.find_graph(given)
    assert str(raised.value) == said


@pytest.mark.parametrize(
    ('given', 'folder'),
    [
        ('pkg:///wall', ''),
        ('pkg:///mats/wall', 'mats/'),
        ('pkg://mats/wall', 'mats/'),
        ('mats/wall', 'mats/'),
        ('pkg:///old/mats/wall', 'old/mats/'),
    ],
)
def test_an_address_finds_its_graph_whichever_is_in_the_editor(
    helpers: types.ModuleType, given: str, folder: str
) -> None:
    package = walls('/p/A.sbs', '', 'mats/', 'old/mats/')
    for editor in (None, *package.getChildrenResources()):
        opened(helpers, package, editor=editor)
        assert helpers.find_graph(given).folder == folder


def test_an_address_two_packages_have_finds_the_graph_in_the_editor(helpers: types.ModuleType) -> None:
    packages = walls('/p/A.sbs', 'mats/'), walls('/p/B.sbs', 'mats/')
    for package in packages:
        [graph_shown] = package.getChildrenResources()
        opened(helpers, *packages, editor=graph_shown)
        assert helpers.find_graph('mats/wall') is graph_shown


@pytest.mark.parametrize('given', ['pkg:///wall', 'mats/WALL', 'wall/', '/p/A.sbs'])
def test_an_address_no_open_graph_has_is_said_to_be_one(helpers: types.ModuleType, given: str) -> None:
    opened(helpers, walls('/p/A.sbs', 'mats/'))
    with pytest.raises(RuntimeError) as raised:
        helpers.find_graph(given)
    assert str(raised.value) == 'No graph of the open user packages has the address %r.' % given


def test_a_graph_is_named_by_its_address_only_while_another_open_graph_has_its_name(
    helpers: types.ModuleType,
) -> None:
    alone, two = walls('/p/A.sbs', 'mats/'), walls('/p/B.sbs', '', 'v2/')
    for packages, names in (
        ([alone], ['wall']),
        ([two], ['pkg:///wall', 'pkg:///v2/wall']),
        ([alone, two], ['pkg:///mats/wall', 'pkg:///wall', 'pkg:///v2/wall']),
    ):
        opened(helpers, *packages)
        graphs = [g for p in packages for g in p.getChildrenResources()]
        assert [helpers._graph_name(g) for g in graphs] == names


def test_graphs_at_one_address_in_two_packages_go_by_their_name(helpers: types.ModuleType) -> None:
    # as designer_status lists them: their address tells them apart no more than their name does (REVIEW.md HLP-449)
    two, in_mats = [walls('/p/A.sbs', ''), walls('/p/B.sbs', '')], walls('/p/C.sbs', 'mats/')
    # one more at another address: each by its address, which reaches that one
    for packages, names in ((two, ['wall'] * 2), ([*two, in_mats], ['pkg:///wall'] * 2 + ['pkg:///mats/wall'])):
        opened(helpers, *packages)
        assert [helpers._graph_name(g) for p in packages for g in p.getChildrenResources()] == names


def test_what_a_tool_says_of_one_of_two_graphs_of_a_name_gives_its_address(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    # the graph a call by the name reached, and the call to read an FX-Map with
    package = walls('/p/A.sbs', '', 'v2/')
    opened(helpers, package)
    v2 = package.getChildrenResources()[1]
    assert helpers._no_such_node(v2, '9') == "node '9' not found in graph pkg:///v2/wall"
    vars(helpers)['_fx_map_graph'] = lambda node: node
    helpers._say_fx_maps_not_opened(v2, [mock.Mock(**{'getIdentifier.return_value': '7'})])
    assert "describe_graph(graph='pkg:///v2/wall', node_id='7')" in capsys.readouterr().out
    vars(helpers)['SDSBSFunctionGraph'] = types.FunctionType  # the package has none
    with pytest.raises(RuntimeError, match='the package of graph pkg:///v2/wall has no function graph'):
        helpers._function_graph(v2, 'shade')
    # a graph its package's file gives, by its address there: its path there when the package has none at it now
    named = {'pkg:///wall': 'pkg:///wall', 'pkg:///v2/wall': 'pkg:///v2/wall', 'pkg:///old/wall': 'old/wall'}
    assert helpers._names_at(package, named) == named
    alone = walls('/p/B.sbs', 'mats/')
    opened(helpers, alone)
    assert helpers._names_at(alone, ['pkg:///mats/wall']) == {'pkg:///mats/wall': 'wall'}


# a graph's own $outputsize in the file, a function reading an input
SIZE_READING = (
    '<baseParameters><parameter><name v="outputsize"/><paramValue><dynamicValue>'
    '<rootnode v="1"/><paramNodes><paramNode><uid v="1"/><function v="get_integer2"/><funcDatas><funcData>'
    '<constantValue><constantValueString v="%s"/></constantValue></funcData></funcDatas></paramNode></paramNodes>'
    '</dynamicValue></paramValue></parameter></baseParameters>'
)


def test_a_function_on_a_namesakes_own_parameter_isnt_the_graphs(helpers: types.ModuleType, tmp_path: Path) -> None:
    # read from the file, where list_graph_inputs named the input of the one as read by the other, and
    # remove_graph_input refused to remove it (REVIEW.md SRV-440)
    file = two_graphs(tmp_path, SIZE_READING % 'size_v2', SIZE_READING % 'size')
    for path, read in (('wall', 'size'), ('v2/wall', 'size_v2')):
        assert helpers._graph_parameter_reads(graph(path, file, U), True) == {read: ['graph.$outputsize']}


def own_functions(*names: str, output: str = '<rootnode v="1"/>') -> str:
    """Functions on a graph's own parameters in the file. One with no output node has no <rootnode>, as Designer 16.1.2
    writes it."""
    function = (
        '<parameter><name v="%s"/><paramValue><dynamicValue>%s<paramNodes/></dynamicValue></paramValue></parameter>'
    )
    return '<baseParameters>%s</baseParameters>' % ''.join(function % (name, output) for name in names)


OTHERS = "the graph's own parameters that a function computes, as last saved: "


@pytest.mark.parametrize(
    ('path', 'own', 'said'),
    [
        ('v2/wall', own_functions('outputsize'), 'SIZE; a function computes it, as last saved\n'),
        (
            'v2/wall',
            own_functions('randomseed', 'outputsize', 'format'),
            'SIZE; a function computes it, as last saved\n' + OTHERS + '$format, $randomseed\n',
        ),
        ('v2/wall', own_functions('tiling'), 'SIZE\n' + OTHERS + '$tiling\n'),
        ('v2/wall', own_functions('outputsize', 'tiling', output=''), 'SIZE\n'),
        ('wall', own_functions('outputsize', 'tiling'), 'SIZE\n'),
    ],
    ids=['the size', 'the size and others', 'another', 'functions with no output node', "a namesake's"],
)
def test_the_line_of_a_graphs_size_says_when_a_function_computes_it(
    helpers: types.ModuleType,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    path: str,
    own: str,
    said: str,
) -> None:
    # list_graph_inputs and describe_graph showed the stored value, while the function gave another
    helpers._print_own_parameters(graph(path, two_graphs(tmp_path, own, ''), U), 'SIZE')
    assert capsys.readouterr().out == said


def test_a_file_with_no_function_on_a_graphs_own_parameter_isnt_parsed(
    helpers: types.ModuleType, tmp_path: Path
) -> None:
    # describe_graph looks for one each time, and the parse of a large package takes up to 0.4 s in Designer
    vars(helpers)['_saved_package'] = mock.Mock(side_effect=AssertionError('parsed'))
    held = '<baseParameters><parameter><name v="outputsize"/><paramValue/></parameter></baseParameters>'
    on_a_node = '<compNodes><compNode>%s</compNode></compNodes>' % own_functions('tiling').replace('baseP', 'p')
    for own in ('<baseParameters/>' + on_a_node, held + on_a_node, on_a_node + held):
        assert helpers._own_functions(graph('wall', two_graphs(tmp_path, own, own), U)) == {}
    with pytest.raises(AssertionError, match='parsed'):
        helpers._own_functions(graph('wall', two_graphs(tmp_path, own_functions('tiling'), on_a_node), U))


def test_a_function_on_the_graphs_own_parameter_isnt_tried_values(helpers: types.ModuleType, tmp_path: Path) -> None:
    # sweep_param replaced it, and said that it restored the parameter (REVIEW.md HLP-435)
    prop = mock.MagicMock()
    prop.isConnectable.return_value = False
    file = two_graphs(tmp_path, SIZE_READING % 'size', '')

    def tried(path: str, file: str, parameter: str) -> object:
        g = graph(path, file, U)
        g.getPropertyFromId = lambda pid, category: prop
        return helpers._parameter_to_try(g, 'graph', parameter, 'sweep')[1]

    with pytest.raises(RuntimeError) as raised:
        tried('v2/wall', file, '$outputsize')
    assert str(raised.value) == (
        'graph.$outputsize holds a function, which a value tried would replace for good.'
        + helpers._READ_FROM_THE_FILE % 'function'
    )
    # another parameter, the namesake, whose size holds a value, and a package never saved
    for given in (('v2/wall', file, '$format'), ('wall', file, '$outputsize'), ('v2/wall', '', '$outputsize')):
        assert tried(*given) is prop
