"""How a definition names a graph of Designer's library: by its package's path, in subfolders of `packages` too (ROADMAP
item 41), or by the graph's name, as describe_graph gives it. And search_nodes, which finds them, and the two tools that
read them. Real files in a temporary folder; the live self-test uses Designer's own."""

import enum
import json
import os
import sys
import types
from pathlib import Path
from unittest import mock
from xml.etree import ElementTree

import pytest
from describe_fakes import Function, Graph, InFolder, Node, Package, Pin, fake_graph_objects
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


def instance(of: Graph | InFolder | None) -> Node:
    """An instance node of the function graph `of`, or of the graph `of`, None for one that is gone."""
    return Node('1', kind='function::instance' if isinstance(of, InFolder) else 'sbscompgraph_instance', resource=of)


@pytest.mark.usefixtures('users', 'twice')
@pytest.mark.parametrize(('file', 'graph', 'listed', 'why'), LISTED, ids=[d[3] for d in LISTED])
def test_a_library_graphs_name_in_a_listing_gives_that_graph_again(
    helpers: types.ModuleType, resources: Path, file: str, graph: str, listed: str, why: str
) -> None:
    # REVIEW.md HLP-474: `instance:pkg:///arc_pavement`, for the library's while the user had one, was refused as no
    # library package, and `instance:clouds_2` didn't say which of three it was
    path = os.path.join(str(resources), 'packages', *file.split('/'))
    folder, _, name = graph.rpartition('/')
    node = instance(Graph([], identifier=name, package=Package(path), folder=folder and folder + '/'))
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
    node = instance(InFolder(name, package, folder=folder and folder + '/'))
    for shared in (None, (), {name}):
        assert helpers.node_kind(node, shared) == 'instance:' + listed, why


@pytest.mark.usefixtures('users')
def test_the_users_own_graph_is_listed_by_its_name_or_its_address(helpers: types.ModuleType) -> None:
    # whatever the library has, and a function graph's call by its name too
    own = Package('/work/mine.sbs')
    stains, in_mats = (Graph([], identifier='stains', package=own, folder=folder) for folder in ('', 'mats/'))
    assert helpers.node_kind(instance(stains), ()) == 'instance:stains'
    assert helpers.node_kind(instance(in_mats), {'stains'}) == 'instance:pkg:///mats/stains'
    assert helpers.node_kind(instance(InFolder('deeper', own)), ()) == 'instance:deeper'


@pytest.mark.usefixtures('users', 'twice')
def test_a_listing_reads_the_librarys_names_once_and_only_for_an_instance_of_its_graphs(
    helpers: types.ModuleType, resources: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # a pass over the 549 packages of Designer 16 takes 0.07 s, and a graph may hold hundreds of nodes
    walk = mock.Mock(wraps=os.walk)
    monkeypatch.setattr(os, 'walk', walk)
    own = Graph([], identifier='wall', package=Package('/work/mine.sbs'))
    for resource in (None, own):
        helpers.node_kind(instance(resource), ())
    walk.assert_not_called()
    library = Package(str(resources / 'packages/noise_clouds.sbs'))
    for name in ('clouds', 'stars', 'clouds'):
        helpers.node_kind(instance(Graph([], identifier=name, package=library)), ())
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


class Loaded(Package):
    """Stands for a package of the library as Designer loads it: the graphs, the function graphs and the groups of its
    file, each found by its path there."""

    def __init__(self, helpers: types.ModuleType, file: str) -> None:
        super().__init__(file)
        root = ElementTree.parse(file).getroot()
        self.found: dict[str, Graph | InFolder | FakeFolder] = {}
        for tag in ('graph', 'function'):
            for path, _ in helpers._graphs_of(root, tag=tag):
                folder, _, name = path.rpartition('/')
                folder += '/' if folder else ''
                self.found[path] = (
                    Graph([], identifier=name, package=self, folder=folder)
                    if tag == 'graph'
                    else InFolder(name, self, folder=folder)
                )
                self.found.setdefault(path.rpartition('/')[0], FakeFolder())

    def findResourceFromUrl(self, url: str) -> Graph | InFolder | FakeFolder | None:
        return self.found.get(url)


@pytest.fixture
def loaded(helpers: types.ModuleType, resources: Path) -> list[str]:
    """The files of the library's packages that a call loads. Designer holds none before it, only a package of the
    user's, open, with a graph named stains. No graph is in the editor."""
    files: list[str] = []
    open_packages: list[Package] = [Package('/work/mine.sbs')]
    Graph([], identifier='stains', package=open_packages[0])

    def load(file: str) -> Package:
        files.append(os.path.relpath(file, resources / 'packages').replace(os.sep, '/'))
        open_packages.append(Loaded(helpers, file))
        return open_packages[-1]

    held = {'getPackages': lambda: [*open_packages], 'getUserPackages': lambda: [*open_packages]}
    vars(helpers).update(
        _PM=types.SimpleNamespace(**held, loadUserPackage=load),
        _current_graph=lambda: None,
        _function_definitions=dict,
        SDSBSCompGraph=Graph,
        SDSBSFunctionGraph=Function,
        SDResourceFolder=FakeFolder,
    )
    return files


# (what describe_graph and list_graph_inputs are given, its package's file, its path there, why)
READ = [
    ('hbao', 'hbao.sbs', 'hbao', 'its definition, as search_nodes gives it'),
    ('hbao.sbs/hbao', 'hbao.sbs', 'hbao', 'its definition, whole'),
    ('instance:hbao', 'hbao.sbs', 'hbao', 'an instance, as describe_graph lists it'),
    ('constant_values.sbs/float/deep/deeper', 'constant_values.sbs', 'float/deep/deeper', 'in a group'),
    ('deeper', 'constant_values.sbs', 'float/deep/deeper', 'by its name alone, in a group'),
    ('materials/pbr/bricks_001', 'materials/pbr/bricks_001.sbs', 'bricks_001', 'in a subfolder'),
    ('materials/pbr/fabric_002.sbs/Resources/stains', *STAINS, "the user's has its name, not its definition"),
]


@pytest.mark.parametrize(('name', 'file', 'path', 'why'), READ, ids=[r[3] for r in READ])
def test_a_tool_that_only_reads_takes_a_library_graph_and_loads_its_package_once(
    helpers: types.ModuleType, loaded: list[str], name: str, file: str, path: str, why: str
) -> None:
    # an agent told to see how Adobe built a node was refused: only a graph open in the editor could be read
    found = helpers.find_graph(name, library=True)
    assert (helpers._address(found), loaded) == ('pkg:///' + path, [file]), why
    assert found.getPackage().getFilePath() == os.path.join(helpers._library_folder(), *file.split('/')), why
    assert helpers.find_graph(name, library=True) is found and loaded == [file], why


DEFINED = '/'.join(STAINS)  # what names the library's stains, as the user's graph has that name


def _read(helpers: types.ModuleType, monkeypatch: pytest.MonkeyPatch, view: str, name: str) -> None:
    """The answer that a call of describe_graph, whatever it lists, or of list_graph_inputs prints of the graph `name`:
    the graph is in the editor for a selection, and a node of it, 7, is an FX-Map or has a function on intensity."""
    if view in ('describe_graph', 'describe_summary'):
        getattr(helpers, view)(name)
        return
    g = helpers.find_graph(name, library=True)

    def nothing(*_: object) -> list[object]:
        return []

    vars(helpers).update(_graph_inputs_read=nothing, _input_values_read=nothing, _inherited_read=nothing)
    if view.startswith('selected'):
        fake_graph_objects(monkeypatch)
        ui = types.SimpleNamespace(
            getCurrentGraphSelectedNodes=list,
            getCurrentGraphSelectedObjects=lambda: [Pin()] if view == 'selected, a pin' else [],
        )
        vars(helpers).update(_ui=lambda: ui, _current_graph=lambda: g)
        helpers.describe_selected(name)
    elif view == 'a function':
        prop = mock.MagicMock(**{'getId.return_value': 'intensity', 'getLabel.return_value': 'intensity'})
        vars(helpers).update(
            _function_parameter=lambda *_: (mock.MagicMock(), prop, 'parameter'),
            _nodes=lambda fg: [mock.MagicMock()],
            _contents=lambda fg, package: '1 node',
            _names_read=nothing,
        )
        helpers._node_function_read(g, '7', 'intensity')
    elif view == 'an FX-Map':
        vars(helpers).update(_nodes=nothing, _node=lambda g, node_id: None, _fx_map_root=lambda fx_graph: None)
        vars(helpers)['_focused'] = nothing
        helpers._describe_fx_map(g, '7', mock.MagicMock(), ['8'], 400)
    else:
        method = enum.Enum('method', ['RelativeToParent'])
        monkeypatch.setattr(Graph, 'getPropertyInheritanceMethod', lambda g, p: method.RelativeToParent, raising=False)
        vars(helpers).update(
            _size_property=lambda g: None,
            _default_size=lambda g: 'default 512 px',
            _print_own_parameters=lambda g, size: print(size),
            _input_users=lambda g, connected_only: {},
            _graph_inputs=nothing,
        )
        helpers.list_graph_inputs(name)


@pytest.mark.parametrize(
    ('name', 'named'),
    [('hbao', "hbao (Designer's library)"), (DEFINED, DEFINED + " (Designer's library)"), ('stains', 'stains')],
    ids=['the library alone has the name', "the library's, the user has the name", "the user's"],
)
@pytest.mark.parametrize(
    ('view', 'line'),
    [
        ('describe_graph', 'graph %s: 0 nodes'),
        ('describe_summary', 'graph %s: 0 nodes'),
        ('selected, nothing', 'graph %s: nothing selected in the editor'),
        ('selected, a pin', 'graph %s: no node selected in the editor, only 1 pin'),
        ('a function', "7.intensity, a parameter's function, in graph %s: 1 node"),
        ('an FX-Map', '7, an FX-Map, in graph %s: 0 nodes, no root'),
        ('list_graph_inputs', 'graph %s'),
    ],
)
def test_the_first_line_of_a_read_names_the_graph_as_the_tools_take_it_and_says_whose_it_is(
    helpers: types.ModuleType,
    loaded: list[str],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    view: str,
    line: str,
    name: str,
    named: str,
) -> None:
    # REVIEW.md HLP-480, TST-1557: Adobe's graph was taken for the user's, of whom one had that name before
    _read(helpers, monkeypatch, view, name)
    first = capsys.readouterr().out.splitlines()[0]
    users = view == 'list_graph_inputs' and name == 'stains'  # no line names the user's there, as before
    assert first == ('size: overridable, default 512 px' if users else line % named)
    assert len(loaded) == (name != 'stains')


@pytest.mark.parametrize(
    ('file', 'names'),
    [
        ('noise_clouds.sbs', ['clouds', 'pkg:///clouds', 'noise_clouds.sbs/clouds']),
        ('hbao.sbs', ['hbao', 'pkg:///hbao', 'hbao.sbs/hbao']),
    ],
    ids=['listed by its definition, as others have its name', 'listed by its name, which it alone has'],
)
@pytest.mark.usefixtures('twice')
def test_the_library_graph_in_the_editor_is_found_by_each_of_its_names(
    helpers: types.ModuleType, resources: Path, loaded: list[str], file: str, names: list[str]
) -> None:
    # REVIEW.md HLP-479: each tool of the open graph refused the definition that describe_graph gave
    shown = Graph([], identifier=names[0], package=Package(str(resources / 'packages' / file)))
    ui = types.SimpleNamespace(getCurrentGraphSelectedNodes=list, getCurrentGraphSelectedObjects=list)
    vars(helpers).update(_current_graph=lambda: shown, _ui=lambda: ui)
    for name in names:
        assert helpers.find_graph(name) is helpers.find_graph(name, library=True) is shown, name
        helpers.describe_selected(name)
    assert loaded == []
    for other in ('sky.sbs/Inside/clouds', 'nope'):
        with pytest.raises(RuntimeError, match=r'^selected reads the selection of the graph in Designer'):
            helpers.describe_selected(other)


@pytest.mark.parametrize('name', [r[0] for r in READ])
@pytest.mark.parametrize('call', ['find_graph', '_graph_to_edit'])
def test_no_other_tool_finds_or_loads_a_library_graph(
    helpers: types.ModuleType, loaded: list[str], call: str, name: str
) -> None:
    with pytest.raises(RuntimeError, match=r'^(Graph .* not found|No graph of|No user graph)'):
        getattr(helpers, call)(name)
    assert loaded == []


@pytest.mark.usefixtures('twice')
def test_the_users_graph_then_the_one_in_the_editor_come_before_the_librarys(
    helpers: types.ModuleType, resources: Path, loaded: list[str]
) -> None:
    # an instance of the user's graph, as describe_graph lists it, was "not found", or ambiguous (REVIEW.md HLP-481)
    for name in ('stains', 'pkg:///stains', 'instance:stains', 'instance:pkg:///stains'):
        found = helpers.find_graph(name, library=True)
        assert found.getPackage().getFilePath() == '/work/mine.sbs'
        vars(helpers).update(_current_graph=lambda found=found: found, _ui=mock.MagicMock)
        helpers.describe_selected(name)
        vars(helpers)['_current_graph'] = lambda: None
    shown = Graph([], identifier='clouds', package=Package(str(resources / 'packages/noise_clouds.sbs')))
    vars(helpers)['_current_graph'] = lambda: shown
    assert helpers.find_graph('clouds', library=True) is shown  # 'clouds' alone is clouds.sbs/clouds
    assert loaded == []


@pytest.mark.usefixtures('functions')
@pytest.mark.parametrize(
    ('name', 'said'),
    [
        ('nope', "Graph 'nope' not found in open user packages or Designer's library."),
        ('instance:nope', "Graph 'instance:nope' not found in open user packages or Designer's library."),
        *(
            (name, "No graph of the open user packages or Designer's library has the address %r." % name)
            for name in ('nope.sbs/nope', 'mats/nope', 'pkg:///nope', '{root}/secret.sbs')
        ),
        ('hbao.sbs/nope', "graph 'nope' not found in {root}/packages/hbao.sbs"),
        ('constant_values.sbs/float', "'constant_values.sbs/float' names a group of its package, not a graph"),
        *(
            (
                name,
                "%r is no compositing graph of Designer's library, the kind read here. describe_node describes a function "
                "that a formula calls, and a script can read any function's nodes" % name,
            )
            for name in ('oneminus', ONEMINUS, 'instance:oneminus', 'pbr_render.sbs/vec3_rotation')
        ),
    ],
)
def test_what_names_no_library_graph_is_refused_saying_what_it_is(
    helpers: types.ModuleType, resources: Path, loaded: list[str], name: str, said: str
) -> None:
    root = str(resources).replace(os.sep, '/')
    with pytest.raises(RuntimeError) as raised:
        helpers.find_graph(name.replace('{root}', root), library=True)
    assert str(raised.value).replace(os.sep, '/') == said.replace('{root}', root)
