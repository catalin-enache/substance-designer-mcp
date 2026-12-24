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


def test_a_name_several_graphs_have_is_refused_with_the_address_and_the_package_of_each(
    helpers: types.ModuleType,
) -> None:
    # with none in the editor. Closing the others can't tell apart two of one package (REVIEW.md HLP-433)
    a, b = fake_package('/p/A.sbs', 'wall'), fake_package('/p/B.sbs', 'wall')
    both = fake_package('/p/C.sbs', 'wall')
    both.getChildrenResources.return_value.append(FakeGraph('wall', both, 'v2/'))
    vars(helpers).update(
        SDSBSCompGraph=FakeGraph, _PM=mock.MagicMock(), _is_library_package=lambda p: False, _current_graph=lambda: None
    )
    for packages, said in (
        (
            [a, b],
            "2 open graphs are named 'wall': pkg:///wall in /p/A.sbs, pkg:///wall in /p/B.sbs. Open the one you mean in "
            'Designer or close the others.',
        ),
        (
            [both],
            "2 open graphs are named 'wall': pkg:///wall in /p/C.sbs, pkg:///v2/wall in /p/C.sbs. Open the one you mean "
            'in Designer.',
        ),
    ):
        helpers._PM.getUserPackages.return_value = packages
        with pytest.raises(RuntimeError) as raised:
            helpers.find_graph('wall')
        assert str(raised.value) == said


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
