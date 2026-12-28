"""How a definition names a graph of Designer's library: by its package's path, in subfolders of `packages` too (ROADMAP
item 41), or by the graph's name, as describe_graph gives it. And search_nodes, which finds them. Real files in a
temporary folder; the live self-test uses Designer's own."""

import json
import os
import sys
import types
from pathlib import Path
from unittest import mock

import pytest
from describe_fakes import Function, Graph, InFolder, Node, Package
from test_set_function import fields

from conftest import fake_bridge, patch_server, server
from library_functions import FILES
from library_listing import FunctionNamed


def _graph(ident: str, label: str, hidden: bool = False) -> str:
    return (
        '<graph><identifier v="%s"/><attributes><label v="%s"/><category v="PBR Materials/Bricks"/>%s</attributes></graph>'
        % (
            ident,
            label,
            '<hideInLibrary v="1"/>' if hidden else '',
        )
    )


def _group(ident: str, *inside: str) -> str:
    return '<group><identifier v="%s"/><content>%s</content></group>' % (ident, ''.join(inside))


def _function(ident: str) -> str:
    return '<function><identifier v="%s"/></function>' % ident


def _sbs(*inside: str) -> str:
    return '<?xml version="1.0"?><package><content>%s</content></package>' % ''.join(inside)


@pytest.fixture
def resources(tmp_path: Path) -> Path:
    """A resources folder like Designer's: packages at the top, ready-made materials below, and other files."""
    pbr = tmp_path / 'packages/materials/pbr'
    pbr.mkdir(parents=True)
    (tmp_path / 'packages/resources').mkdir()
    (tmp_path / 'packages/resources/notes.txt').write_text('not a package')
    (tmp_path / 'packages/hbao.sbs').write_text(_sbs(_graph('hbao', 'HBAO')))
    (tmp_path / 'packages/constant_values.sbs').write_text(
        _sbs(_group('float', _graph('constant_float', 'Constant Float'), _group('deep', _graph('deeper', 'Deeper'))))
    )
    (pbr / 'bricks_001.sbs').write_text(_sbs(_graph('bricks_001', 'Bricks 001')))
    (pbr / 'fabric_002.sbs').write_text(
        _sbs(_graph('fabric_002', 'Fabric 002'), _group('Resources', _graph('stains', 'Stains')))
    )
    (pbr / 'old_concrete.sbs').write_text(_sbs(_graph('old_concrete', 'Old concrete', True)))
    (tmp_path / 'secret.sbs').write_text(_sbs(_graph('secret', 'Secret')))
    (tmp_path / 'packages/both').mkdir()
    (tmp_path / 'packages/both.sbs').write_text(_sbs(_graph('both', 'Both')))
    (tmp_path / 'packages/both/inner.sbs').write_text(_sbs(_graph('inner', 'Inner')))
    return tmp_path


# list_atomic's lines for two of Designer's function nodes, one with no description
FUNCTIONS = (
    'FUNCTION=sbs::function::lr\tLower\tThe <b>Lower</b> function\nFUNCTION=sbs::function::passthrough\tPass\t\n'
)


@pytest.fixture
def index(monkeypatch: pytest.MonkeyPatch, resources: Path) -> None:
    for file in FILES:  # which a search names when it can't read them
        (resources / 'packages' / file).write_text(_sbs())
    patch_server(monkeypatch, '_LIBRARY_CACHE', {})
    fake_bridge(
        monkeypatch, lambda code: 'RESOURCES_DIR=%s\nATOMIC=sbs::compositing::levels\n%s' % (resources, FUNCTIONS)
    )


@pytest.mark.usefixtures('index')
def test_search_finds_a_material_in_a_subfolder_by_its_path() -> None:
    out = server.search_nodes('bricks')
    assert "definition='materials/pbr/bricks_001'" in out and 'Bricks 001' in out and 'PBR Materials/Bricks' in out


@pytest.mark.usefixtures('index')
def test_a_graph_in_a_group_is_named_with_its_group() -> None:
    # REVIEW.md SRV-56: findResourceFromUrl finds a grouped graph only by its whole path (measured: 'stains' no,
    # 'Resources/stains' yes), for 146 graphs of Designer 16, 8 of them visible
    assert "definition='materials/pbr/fabric_002.sbs/Resources/stains'" in server.search_nodes('stains')
    assert "definition='constant_values.sbs/float/constant_float'" in server.search_nodes('constant float')
    assert "definition='constant_values.sbs/float/deep/deeper'" in server.search_nodes('deeper')


@pytest.mark.usefixtures('index')
def test_search_takes_a_name_as_describe_graph_gives_it() -> None:
    # copied from a listing, `instance:stains` found nothing, as if Designer's library had no such graph
    assert server.search_nodes('instance:stains') == server.search_nodes('stains')
    # as a listing gives it while another graph has its name (REVIEW.md HLP-474)
    found = server.search_nodes('instance:materials/pbr/fabric_002.sbs/Resources/stains')
    assert "definition='materials/pbr/fabric_002.sbs/Resources/stains'" in found and len(found.splitlines()) == 1


@pytest.mark.usefixtures('index')
def test_search_finds_the_function_nodes_list_atomic_reads() -> None:
    # REVIEW.md TST-749: the cache read straight from list_atomic's lines, one with no description
    assert server.search_nodes('lower') == (
        "function lr                           definition='sbs::function::lr'  [Lower]  The Lower function"
    )
    assert server.search_nodes('pass') == (
        "function passthrough                  definition='sbs::function::passthrough'  [Pass]"
    )


@pytest.mark.usefixtures('index')
def test_a_top_level_package_keeps_its_short_definition() -> None:
    assert "definition='hbao'" in server.search_nodes('hbao')


@pytest.mark.usefixtures('index')
def test_a_hidden_material_stays_hidden_but_the_result_says_so() -> None:
    # REVIEW.md SRV-55: "No node types match" for a material Designer ships, hidden from its library
    out = server.search_nodes('old concrete')
    assert 'definition=' not in out
    assert out.startswith('No node types match') and '1 hidden graph(s) match too: include_hidden=True' in out
    assert "definition='materials/pbr/old_concrete'" in server.search_nodes('old concrete', include_hidden=True)
    assert 'hidden graph(s)' not in server.search_nodes('old concrete', include_hidden=True)


@pytest.mark.usefixtures('index')
def test_the_hidden_count_only_comes_with_an_empty_result() -> None:
    # REVIEW.md SRV-58: half of Designer's graphs are hidden, so next to results it came on 24 of 25 queries
    both = server.search_nodes('PBR Materials')  # the category of the fixture's visible and hidden ones alike
    assert 'bricks_001' in both and 'hidden' not in both


def _index_with(monkeypatch: pytest.MonkeyPatch, resources: Path) -> None:
    patch_server(monkeypatch, '_LIBRARY_CACHE', {})
    fake_bridge(monkeypatch, lambda code: 'RESOURCES_DIR=%s\nATOMIC=sbs::compositing::levels\n' % resources)


def test_a_missing_library_folder_is_an_error_and_not_remembered(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # REVIEW.md SRV-57: os.walk swallows it, so this read as "no matches" for the server's life. As on main
    _index_with(monkeypatch, tmp_path)
    with pytest.raises(OSError):
        server.search_nodes('bricks')
    (tmp_path / 'packages').mkdir()
    (tmp_path / 'packages/hbao.sbs').write_text(_sbs(_graph('hbao', 'HBAO')))
    assert "definition='hbao'" in server.search_nodes('hbao')


@pytest.mark.skipif(
    sys.platform == 'win32',
    reason="its folder is made unreadable by POSIX permissions, which Windows' chmod doesn't set",
)
def test_an_unreadable_library_subfolder_is_an_error(monkeypatch: pytest.MonkeyPatch, resources: Path) -> None:
    if os.geteuid() == 0:
        pytest.skip('root reads everything')
    _index_with(monkeypatch, resources)
    locked = resources / 'packages/materials/pbr'
    locked.chmod(0o000)
    try:
        with pytest.raises(OSError):
            server.search_nodes('bricks')
    finally:
        locked.chmod(0o755)


@pytest.fixture
def helpers(faked_helpers: types.ModuleType, resources: Path) -> types.ModuleType:
    """The helpers as sent to Designer, with sd and PySide6 faked and the library folder real."""
    module = faked_helpers
    vars(module)['_APP'] = mock.MagicMock()
    module._APP.getPath.return_value = str(resources)
    return module


DEFINITIONS = [
    # (definition, file under packages, graph, why)
    ('hbao', 'hbao.sbs', 'hbao', 'a top-level package'),
    ('hbao.sbs', 'hbao.sbs', 'hbao', 'with its extension'),
    ('hbao.sbs/hbao', 'hbao.sbs', 'hbao', 'file and graph'),
    ('hbao/other', 'hbao.sbs', 'other', 'file without the extension, and graph, as before'),
    ('materials/pbr/bricks_001', 'materials/pbr/bricks_001.sbs', 'bricks_001', 'a package in a subfolder'),
    ('materials/pbr/bricks_001.sbs', 'materials/pbr/bricks_001.sbs', 'bricks_001', 'with its extension'),
    (
        'materials/pbr/fabric_002.sbs/Resources/stains',
        'materials/pbr/fabric_002.sbs',
        'Resources/stains',
        'file and group',
    ),
    # REVIEW.md HLP-60: without the extension too, as at the top level
    (
        'materials/pbr/fabric_002/Resources/stains',
        'materials/pbr/fabric_002.sbs',
        'Resources/stains',
        'no extension, group',
    ),
    ('materials/pbr/bricks_001/bricks_001', 'materials/pbr/bricks_001.sbs', 'bricks_001', 'no extension, graph'),
    (
        'constant_values/float/constant_float',
        'constant_values.sbs',
        'float/constant_float',
        'top level, no extension, group',
    ),
    ('both/inner', 'both/inner.sbs', 'inner', 'a package and a folder of one name: the longest part wins'),
    ('both/other', 'both.sbs', 'other', 'a package and a folder of one name: the package, with a graph'),
    # nothing there: the refusal names what was looked for, not a materials.sbs
    ('materials/pbr/nope', 'materials/pbr/nope.sbs', 'nope', 'no such package'),
]


@pytest.mark.parametrize(('name', 'file', 'graph', 'why'), DEFINITIONS, ids=[d[3] + ': ' + d[0] for d in DEFINITIONS])
def test_definition_names_a_package_and_a_graph(
    helpers: types.ModuleType, resources: Path, name: str, file: str, graph: str, why: str
) -> None:
    assert helpers._library_path(name) == (os.path.join(str(resources), 'packages', *file.split('/')), graph), why


@pytest.mark.parametrize(
    'name',
    ['../secret', '../secret.sbs', '../secret.sbs/secret', 'materials/../../secret', '{root}/secret.sbs'],
    ids=['up', 'up with extension', 'up with graph', 'up from a subfolder', 'absolute'],
)
def test_a_definition_never_leaves_the_library_folder(helpers: types.ModuleType, resources: Path, name: str) -> None:
    assert (resources / 'secret.sbs').exists()  # it would be found
    with pytest.raises(RuntimeError, match='neither an atomic node nor a library package'):
        path, _ = helpers._library_path(name.replace('{root}', str(resources)))
        # as both callers do: a missing file is refused the same way
        if not os.path.exists(path):
            raise RuntimeError('neither an atomic node nor a library package')


@pytest.fixture
def twice(resources: Path) -> None:
    """Three graphs named clouds, one in a package's file of that name and one hidden, and a package whose file has the
    name of another's graph, moss, as Designer 16's moss_weathering."""
    packages = resources / 'packages'
    (packages / 'clouds.sbs').write_text(_sbs(_graph('clouds', 'Clouds', hidden=True)))
    (packages / 'noise_clouds.sbs').write_text(_sbs(_graph('clouds', 'Clouds'), _graph('stars', 'Stars')))
    (packages / 'sky.sbs').write_text(_sbs(_graph('sky', 'Sky'), _group('Inside', _graph('clouds', 'Clouds'))))
    (packages / 'night.sbs').write_text(_sbs(_graph('stars', 'Stars')))
    (packages / 'moss.sbs').write_text(_sbs(_graph('moss_filter', 'Moss')))
    (packages / 'moss_material.sbs').write_text(_sbs(_graph('moss', 'Moss')))


STAINS = ('materials/pbr/fabric_002.sbs', 'Resources/stains')
# (definition, package file, graph, why): a graph's name, which describe_graph gives as instance:<name>
NAMES = [
    ('stains', *STAINS, "its package's file has another name"),
    ('instance:stains', *STAINS, 'as describe_graph gives it'),
    ('deeper', 'constant_values.sbs', 'float/deep/deeper', 'in a group of a group'),
    ('instance:hbao', 'hbao.sbs', 'hbao', "its package's own name, as describe_graph gives it"),
    ('clouds', 'clouds.sbs', 'clouds', 'three have it: a package of that name is still what it names'),
    ('moss', 'moss_material.sbs', 'moss', 'the package of that name has no such graph'),
    ('nope', 'nope.sbs', 'nope', 'none has it: what was looked for, as before'),
    ('instance:nope', 'nope.sbs', 'nope', 'none has it, as describe_graph would give it'),
    ('stain', 'stain.sbs', 'stain', 'only the start of a name'),
    ('st.ins', 'st.ins.sbs', 'st.ins', 'no pattern'),
]


@pytest.mark.usefixtures('twice')
@pytest.mark.parametrize(('name', 'file', 'graph', 'why'), NAMES, ids=[d[3] + ': ' + d[0] for d in NAMES])
def test_a_definition_is_a_graphs_name_when_one_library_graph_has_it(
    helpers: types.ModuleType, resources: Path, name: str, file: str, graph: str, why: str
) -> None:
    # describe_node refused `arc_pavement`, which is in pattern_arc_pavement.sbs, and a fresh Claude told the user that
    # Designer's library has no such node (2026-12-27)
    assert helpers._library_path(name) == (os.path.join(str(resources), 'packages', *file.split('/')), graph), why


@pytest.mark.usefixtures('twice')
@pytest.mark.parametrize('call', ['describe_node', '_resolve_definition'])
@pytest.mark.parametrize(
    ('name', 'said'),
    [
        (
            'instance:clouds',
            "3 graphs of Designer's library are named 'clouds': give the definition of one, 'clouds.sbs/clouds' "
            "(hidden in the library), 'noise_clouds.sbs/clouds' or 'sky.sbs/Inside/clouds'",
        ),
        (
            'stars',
            "2 graphs of Designer's library are named 'stars': give the definition of one, 'night.sbs/stars' or "
            "'noise_clouds.sbs/stars'",
        ),
    ],
)
def test_a_name_that_several_library_graphs_have_is_refused_naming_each(
    helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch, call: str, name: str, said: str
) -> None:
    _lookup_finding(helpers, object(), monkeypatch)
    args = (mock.MagicMock(), name) if call == '_resolve_definition' else (name,)
    with pytest.raises(RuntimeError) as raised:
        getattr(helpers, call)(*args)
    assert str(raised.value) == said


@pytest.fixture
def users(helpers: types.ModuleType, resources: Path) -> None:
    """The packages that Designer holds: the user's, which holds graphs and a function graph of library graphs' names
    and is not open itself (another uses it), and a package of the library, loaded for one of its graphs."""
    own = Package('/work/mine.sbs')
    library = Package(os.path.join(str(resources), 'packages', *STAINS[0].split('/')))
    for name in ('stains', 'hbao', 'clouds', 'nope', 'lr'):
        Graph([], identifier=name, package=own)
    InFolder('deeper', own, folder='maths/')
    Graph([], identifier='fabric_002', package=library)
    held = mock.MagicMock(**{'getPackages.return_value': [own, library], 'getUserPackages.return_value': [library]})
    vars(helpers).update(
        _PM=held,
        SDSBSCompGraph=Graph,
        SDSBSFunctionGraph=Function,
        _function_definitions=lambda: {'sbs::function::lr': object()},
    )


# (name, the user's graph or function graph of that name, the definitions of the library's)
OWN = [
    ('stains', 'pkg:///stains', "'materials/pbr/fabric_002.sbs/Resources/stains'"),
    ('instance:stains', 'pkg:///stains', "'materials/pbr/fabric_002.sbs/Resources/stains'"),
    ('instance:hbao', 'pkg:///hbao', "'hbao.sbs/hbao'"),  # alone, it is the package's file
    ('deeper', 'pkg:///maths/deeper', "'constant_values.sbs/float/deep/deeper'"),  # a function graph
    ('instance:deeper', 'pkg:///maths/deeper', "'constant_values.sbs/float/deep/deeper'"),
]


@pytest.mark.usefixtures('users')
@pytest.mark.parametrize(('name', 'own', 'librarys'), OWN, ids=[d[0] for d in OWN])
def test_a_name_that_a_graph_of_the_users_has_too_is_refused_giving_the_librarys(
    helpers: types.ModuleType, name: str, own: str, librarys: str
) -> None:
    # REVIEW.md HLP-469: describe_graph gives an instance of either as instance:<name>, and the library's was taken
    with pytest.raises(RuntimeError) as raised:
        helpers._library_path(name)
    assert str(raised.value) == (
        "%r may mean the user's own %s in /work/mine.sbs: for a graph of Designer's library, give its definition, %s"
        % (name, own, librarys)
    )


# (the library graph a node instances: its package file and its path there, how a listing names it, why). `users` holds
# graphs named stains, hbao and clouds, and a function graph named deeper
LISTED = [
    ('materials/pbr/bricks_001.sbs', 'bricks_001', 'bricks_001', 'no other graph has its name'),
    ('constant_values.sbs', 'float/constant_float', 'constant_float', 'no other has it, in a group'),
    ('night.sbs', 'stars', 'night.sbs/stars', 'two library graphs have it'),
    ('hbao.sbs', 'hbao', 'hbao.sbs/hbao', "one of the user's has it"),
    ('materials/pbr/fabric_002.sbs', 'Resources/stains', 'materials/pbr/fabric_002.sbs/Resources/stains', 'both paths'),
    (
        'constant_values.sbs',
        'float/deep/deeper',
        'constant_values.sbs/float/deep/deeper',
        "the user's is a function graph",
    ),
    ('sky.sbs', 'Inside/clouds', 'sky.sbs/Inside/clouds', "three library graphs and the user's have it"),
]


@pytest.mark.usefixtures('users', 'twice')
@pytest.mark.parametrize(('file', 'graph', 'listed', 'why'), LISTED, ids=[d[3] for d in LISTED])
def test_a_library_graphs_name_in_a_listing_gives_that_graph_again(
    helpers: types.ModuleType, resources: Path, file: str, graph: str, listed: str, why: str
) -> None:
    # REVIEW.md HLP-474: `instance:pkg:///arc_pavement`, for the library's while the user had one, was refused as no
    # library package, and `instance:clouds_2` didn't say which of three it was
    path = os.path.join(str(resources), 'packages', *file.split('/'))
    folder, _, name = graph.rpartition('/')
    node = Node('1', resource=Graph([], identifier=name, package=Package(path), folder=folder and folder + '/'))
    for shared in (None, (), {name}):  # what the user's graphs are named by changes nothing here
        assert helpers.node_kind(node, shared) == 'instance:' + listed, why
    assert helpers._library_path('instance:' + listed) == (path, graph)


# the same for a function graph of the library, which a function's node calls. `users` holds a graph named hbao
CALLED = [
    ('functions.sbs', 'Functions/Math/oneminus', 'oneminus', 'no graph has its name'),
    ('functions.sbs', 'Functions/bricks_001', 'functions.sbs/Functions/bricks_001', 'a library graph has it'),
    ('functions.sbs', 'hbao', 'functions.sbs/hbao', "one of the user's has it"),
    ('pbr_render.sbs', 'vec3_rotation', 'pbr_render.sbs/vec3_rotation', "a formula can't call it by its name"),
]


@pytest.mark.usefixtures('users')
@pytest.mark.parametrize(('file', 'function', 'listed', 'why'), CALLED, ids=[c[3] for c in CALLED])
def test_a_library_functions_name_in_a_listing_is_its_own_or_its_definition(
    helpers: types.ModuleType, resources: Path, file: str, function: str, listed: str, why: str
) -> None:
    # never the address that _graph_name gives a graph of the user's, `pkg:///Functions/Math/oneminus`
    folder, _, name = function.rpartition('/')
    package = Package(os.path.join(str(resources), 'packages', file))
    node = Node('1', kind='function::instance', resource=InFolder(name, package, folder=folder and folder + '/'))
    for shared in (None, (), {name}):
        assert helpers.node_kind(node, shared) == 'instance:' + listed, why


@pytest.mark.usefixtures('users')
def test_the_users_own_graph_is_listed_by_its_name_or_its_address(helpers: types.ModuleType) -> None:
    # whatever the library has, and a function graph's call by its name too
    own = Package('/work/mine.sbs')
    stains, in_mats = (Graph([], identifier='stains', package=own, folder=folder) for folder in ('', 'mats/'))
    assert helpers.node_kind(Node('1', resource=stains), ()) == 'instance:stains'
    assert helpers.node_kind(Node('1', resource=in_mats), {'stains'}) == 'instance:pkg:///mats/stains'
    assert helpers.node_kind(Node('1', resource=InFolder('deeper', own)), ()) == 'instance:deeper'


@pytest.mark.usefixtures('users', 'twice')
def test_a_listing_reads_the_librarys_names_once_and_only_for_an_instance_of_its_graphs(
    helpers: types.ModuleType, resources: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # a pass over the 549 packages of Designer 16 takes 0.07 s, and a graph may hold hundreds of nodes
    walk = mock.Mock(wraps=os.walk)
    monkeypatch.setattr(os, 'walk', walk)
    own = Graph([], identifier='wall', package=Package('/work/mine.sbs'))
    for resource in (None, own):
        helpers.node_kind(Node('1', resource=resource), ())
    walk.assert_not_called()
    library = Package(str(resources / 'packages/noise_clouds.sbs'))
    for name in ('clouds', 'stars', 'clouds'):
        helpers.node_kind(Node('1', resource=Graph([], identifier=name, package=library)), ())
    walk.assert_called_once()


def test_an_address_names_no_library_graph(helpers: types.ModuleType) -> None:
    # REVIEW.md HLP-474: a listing gives only the user's own graphs so, and this one may be closed since
    with pytest.raises(RuntimeError, match='is neither an atomic node nor a library package'):
        helpers._library_graph('instance:pkg:///stains')


@pytest.mark.usefixtures('users', 'twice')
def test_a_name_of_the_users_and_of_several_library_graphs_gives_each_of_these(helpers: types.ModuleType) -> None:
    with pytest.raises(RuntimeError, match='may mean the user') as raised:
        helpers._library_path('instance:clouds')
    assert str(raised.value).endswith(
        "definition, 'clouds.sbs/clouds' (hidden in the library), 'noise_clouds.sbs/clouds' or 'sky.sbs/Inside/clouds'"
    )


@pytest.mark.usefixtures('users')
@pytest.mark.parametrize(
    ('name', 'file', 'graph', 'why'),
    [
        ('hbao', 'hbao.sbs', 'hbao', "a package's file, as search_nodes gives it, always names the library's"),
        ('hbao.sbs/hbao', 'hbao.sbs', 'hbao', 'a path names the library'),
        ('materials/pbr/fabric_002.sbs/Resources/stains', *STAINS, 'a path to a graph in a group'),
        ('fabric_002', STAINS[0], 'fabric_002', "the library's own package, loaded, is not the user's"),
        ('instance:nope', 'nope.sbs', 'nope', 'no library graph has it: refused as a name that nothing has'),
        ('lr', 'lr.sbs', 'lr', "a function node's kind: no graph's name"),
    ],
)
def test_the_users_graphs_change_no_other_definition(
    helpers: types.ModuleType, resources: Path, name: str, file: str, graph: str, why: str
) -> None:
    assert helpers._library_path(name) == (os.path.join(str(resources), 'packages', *file.split('/')), graph), why


def test_a_package_holding_its_name_only_in_a_group_is_found_by_the_graphs_name(
    helpers: types.ModuleType, resources: Path
) -> None:
    # REVIEW.md HLP-470: 'rust' gave rust.sbs/rust, which nothing has. Designer 16 has no such package, of 549
    packages = resources / 'packages'
    (packages / 'rust.sbs').write_text(_sbs(_group('Old', _graph('rust', 'Rust'))))
    assert helpers._library_path('rust') == (str(packages / 'rust.sbs'), 'Old/rust')
    helpers._library_path.cache_clear()
    helpers._library_names.cache_clear()
    (packages / 'metal.sbs').write_text(_sbs(_graph('rust', 'Rust')))
    with pytest.raises(RuntimeError, match=r"are named 'rust': .*'metal\.sbs/rust' or 'rust\.sbs/Old/rust'$"):
        helpers._library_path('rust')


def test_a_function_nodes_kind_is_no_graphs_name(helpers: types.ModuleType, resources: Path) -> None:
    # describe_node('add') is the function node, though blend.sbs holds a graph named add: an add op agrees with it
    vars(helpers)['_function_definitions'] = lambda: {'sbs::function::stains': object()}
    at = os.path.join(str(resources), 'packages')
    assert helpers._library_path('stains') == (os.path.join(at, 'stains.sbs'), 'stains')
    assert helpers._library_path('instance:stains') == (os.path.join(at, *STAINS[0].split('/')), STAINS[1])


def test_a_name_is_looked_for_once_in_a_call(helpers: types.ModuleType, resources: Path) -> None:
    # a batch may add one node many times, and each look reads the 549 packages of Designer 16, 0.1 s
    found = helpers._library_path('stains')
    (resources / 'packages' / STAINS[0]).unlink()
    assert helpers._library_path('stains') == found and found[1] == STAINS[1]


@pytest.fixture
def functions(resources: Path) -> None:
    """The library's functions, one of them named as its graph hbao, and those of a file no formula calls. The library
    has no functions_hash.sbs, and its 3d_functions.sbs is broken, as a later Designer's may be."""
    packages = resources / 'packages'
    (packages / 'functions.sbs').write_text(
        _sbs(_group('Functions', _group('Math', _function('oneminus')), _function('hbao')), _function('Uniform_[A,B['))
    )
    (packages / '3d_functions.sbs').write_text('no XML')
    (packages / 'pbr_render.sbs').write_text(_sbs(_function('vec3_rotation')))


ONEMINUS = 'functions.sbs/Functions/Math/oneminus'
# (definition, the library function it names or None, why)
FUNCTION_NAMES = [
    ('oneminus', ONEMINUS, 'its identifier'),
    ('instance:oneminus', ONEMINUS, 'as a listing gives it'),
    (ONEMINUS, ONEMINUS, 'its definition'),
    ('instance:' + ONEMINUS, ONEMINUS, 'its definition, as a listing gives it'),
    ('functions/Functions/Math/oneminus', ONEMINUS, 'its definition without the extension, as a graph may have'),
    ('Uniform_[A,B[', 'functions.sbs/Uniform_[A,B[', 'in no group'),
    ('hbao', 'functions.sbs/Functions/hbao', "a graph's too"),
    ('Oneminus', None, 'another case'),
    ('Math/oneminus', None, 'part of its definition'),
    ('functions.sbs/Functions/Math', None, 'its group'),
    ('vec3_rotation', None, 'in a file no formula calls'),
    ('pbr_render.sbs/vec3_rotation', None, "that file's, by its definition"),
    ('3d_sdf_sphere', None, "in a file that can't be read"),
]


@pytest.mark.usefixtures('functions')
@pytest.mark.parametrize(('name', 'definition', 'why'), FUNCTION_NAMES, ids=[n[2] for n in FUNCTION_NAMES])
def test_a_name_or_a_definition_names_a_library_function(
    helpers: types.ModuleType, name: str, definition: str | None, why: str
) -> None:
    assert helpers._library_function(name) == definition, why


def test_the_helpers_look_for_functions_in_the_files_the_server_reads(helpers: types.ModuleType) -> None:
    assert helpers._FUNCTION_FILES == FILES


@pytest.mark.usefixtures('functions', 'users')
@pytest.mark.parametrize('definition', ['oneminus', ONEMINUS, 'instance:oneminus'])
def test_describe_node_names_the_library_function_to_the_server(
    helpers: types.ModuleType,
    resources: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    definition: str,
) -> None:
    # which describes it from its file (library_listing.py): no package of the library is loaded
    _lookup_finding(helpers, object(), monkeypatch)
    vars(helpers)['_load_library'] = None
    helpers.describe_node(definition)
    said = capsys.readouterr().out
    assert said.startswith('LIBRARY_FUNCTION=')
    library = os.path.join(str(resources), 'packages')
    assert json.loads(said.partition('=')[2]) == {'library': library, 'definition': ONEMINUS, 'users': []}


def test_the_library_function_is_printed_as_the_server_reads_it(helpers: types.ModuleType) -> None:
    # the helpers can't import the server's type, so they hold their own (REVIEW.md HLP-478)
    assert fields(helpers._FunctionNamed) == fields(FunctionNamed)


@pytest.mark.usefixtures('users')
def test_the_users_own_of_a_library_functions_name_are_named_with_it(
    helpers: types.ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    helpers._name_library_function('functions.sbs/Functions/hbao')
    assert json.loads(capsys.readouterr().out.partition('=')[2])['users'] == ['pkg:///hbao in /work/mine.sbs']


@pytest.mark.usefixtures('functions')
def test_describe_node_of_a_name_that_a_graph_and_a_function_have_tells_both(
    helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _lookup_finding(helpers, object(), monkeypatch)
    helpers.describe_node('hbao')
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == 'library node hbao (hbao.sbs)'
    assert lines[-1] == (
        "hbao is a function of Designer's library too: describe_node('functions.sbs/Functions/hbao') describes that one"
    )


@pytest.mark.usefixtures('functions')
@pytest.mark.parametrize(
    ('definition', 'call'),
    [('oneminus', ONEMINUS), (ONEMINUS, ONEMINUS), ('functions.sbs/Functions/hbao', 'functions.sbs/Functions/hbao')],
)
def test_adding_a_library_function_as_a_node_is_refused_saying_how_it_is_called(
    helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch, definition: str, call: str
) -> None:
    # newInstanceNode of one raises InvalidArgument on a compositing graph and makes no node (the discovery category).
    # No package of the library is loaded for it
    _lookup_finding(helpers, object(), monkeypatch)
    vars(helpers)['_load_library'] = None
    with pytest.raises(RuntimeError) as raised:
        helpers._resolve_definition(mock.MagicMock(), definition)
    assert str(raised.value) == (
        "%r is a function of Designer's library, which makes no node: call it in a formula of set_function or set_fx_map, "
        'as library("%s", ...). describe_node(%r) gives its inputs' % (definition, call.rpartition('/')[2], call)
    )


@pytest.mark.usefixtures('functions')
def test_a_name_that_a_graph_and_a_function_have_adds_the_graph(
    helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    found = object()
    _lookup_finding(helpers, found, monkeypatch)
    g = mock.MagicMock()
    helpers._resolve_definition(g, 'hbao')
    g.newInstanceNode.assert_called_once_with(found)


@pytest.mark.parametrize('call', ['describe_node', '_resolve_definition'])
def test_a_function_of_a_file_no_formula_calls_is_refused_as_a_node(
    helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch, call: str
) -> None:
    _lookup_finding(helpers, InFolder('vec3_rotation', Package()), monkeypatch)
    vars(helpers)['SDSBSFunctionGraph'] = Function
    args = (mock.MagicMock(),) if call == '_resolve_definition' else ()
    (Path(helpers._library_folder()) / 'pbr_render.sbs').write_text(_sbs(_function('vec3_rotation')))
    with pytest.raises(RuntimeError) as raised:
        getattr(helpers, call)(*args, 'pbr_render.sbs/vec3_rotation')
    assert str(raised.value) == (
        "'pbr_render.sbs/vec3_rotation' names a function graph, which makes no node. Of Designer's library, a formula "
        'calls only those of functions.sbs, functions_hash.sbs and 3d_functions.sbs'
    )


class FakeFolder:
    pass


def _lookup_finding(helpers: types.ModuleType, found: object, monkeypatch: pytest.MonkeyPatch) -> None:
    vars(helpers)['SDResourceFolder'] = FakeFolder
    vars(helpers)['atomic_definition_ids'] = lambda g: set()
    vars(helpers)['_load_library'] = lambda path: types.SimpleNamespace(findResourceFromUrl=lambda url: found)
    vars(helpers).update(_PM=mock.MagicMock(), SDSBSCompGraph=mock.MagicMock())  # describe_node makes a graph


@pytest.mark.parametrize('call', ['describe_node', '_resolve_definition'])
def test_a_definition_naming_a_group_says_so(
    helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch, call: str
) -> None:
    # REVIEW.md HLP-63: findResourceFromUrl finds a group too, and newInstanceNode then raises NotSupported
    _lookup_finding(helpers, FakeFolder(), monkeypatch)
    args = (
        (mock.MagicMock(), 'constant_values.sbs/float')
        if call == '_resolve_definition'
        else ('constant_values.sbs/float',)
    )
    with pytest.raises(RuntimeError, match=r"'constant_values\.sbs/float' names a group of its package, not a graph"):
        getattr(helpers, call)(*args)


def test_a_definition_naming_a_graph_passes(helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    found = object()
    _lookup_finding(helpers, found, monkeypatch)
    g = mock.MagicMock()
    helpers._resolve_definition(g, 'hbao')
    g.newInstanceNode.assert_called_once_with(found)
