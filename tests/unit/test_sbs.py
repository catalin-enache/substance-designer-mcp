import copy
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import cast

import pytest
from function_diff import SavedFunction

from conftest import server, two_graphs
from server_tools import snapshots
from server_tools.snapshots import _GraphModel


def test_graph_model(sbs_path: str) -> None:
    m = server._graph_model(sbs_path, 'alpha')
    n = m['nodes']
    assert n['200']['kind'] == 'instance:gradient_linear_1'
    assert n['200']['params'] == {'rotation': '0.25'}
    assert n['201']['kind'] == 'blend'
    assert {name: str(value) for name, value in n['201']['params'].items()} == {
        'blendingmode': '6',
        'opacitymult': 'function',
    }
    assert n['201']['links'] == {('source', '200')}
    assert n['201']['display'] == {('source', '200'): 'wire'}
    assert n['202']['kind'] == 'output'
    assert n['202']['display'] == {('inputNodeOutput', '201'): 'portal'}
    assert n['202']['pos'] == '200 0 0'
    assert m['inputs'] == {'roughness': {'type': 'float', 'default': '0.5'}}
    assert m['presets'] == {} and m['functions'] == {}
    assert m['size'] == {'$outputsize': '0 0 (relative to parent)', 'defaultParentSize': '9x9'}


def test_each_of_two_graphs_of_a_name_is_read_at_its_address(tmp_path: Path) -> None:
    # REVIEW.md SRV-440: the first was taken, whichever was meant
    nodes = '<compNodes><compNode><uid v="%d"/></compNode></compNodes>'
    path = two_graphs(tmp_path, nodes % 1, nodes % 2)
    for address, uid in (('pkg:///v2/wall', '1'), ('pkg:///wall', '2')):
        assert list(server._graph_model(path, address)['nodes']) == [uid]
    for where, named in ((None, path), ('the open package', 'the open package')):
        with pytest.raises(server.ToolError) as raised:
            server._graph_model(path, 'pkg:///v3/wall', where)
        assert str(raised.value) == "graph 'pkg:///v3/wall' not found in %s" % named


def test_a_graph_is_rendered_at_its_own_default_size_not_its_namesakes(tmp_path: Path) -> None:
    # sbsrender takes a graph by its address, folder included (SRV-440)
    size = '<options><option><name v="defaultParentSize"/><value v="%dx%d"/></option></options>'
    path = two_graphs(tmp_path, size % (9, 9), size % (11, 11))
    assert [server._default_parent_log2(path, g) for g in ('wall', 'v2/wall')] == [11, 9]


def test_graph_model_unknown_graph(sbs_path: str) -> None:
    with pytest.raises(server.ToolError, match="graph 'nope' not found"):
        server._graph_model(sbs_path, 'nope')


def test_diff_identical(sbs_path: str) -> None:
    m = server._graph_model(sbs_path, 'alpha')
    summary, lines = server._diff_models(m, copy.deepcopy(m), show_positions=True)
    assert lines == [] and summary == '0 added, 0 removed, 0 changed line(s), 0 node(s) moved'


def test_diff_every_kind_of_change(sbs_path: str) -> None:
    old = server._graph_model(sbs_path, 'alpha')
    new = copy.deepcopy(old)
    n = new['nodes']
    n['201']['params']['blendingmode'] = '3'  # changed
    n['201']['params']['opacity'] = '0.5'  # set from default
    del n['200']['params']['rotation']  # back to default
    n['201']['links'] = {('destination', '200')}  # one link removed, one added
    n['202']['display'][('inputNodeOutput', '201')] = 'wire'  # portal -> wire
    n['202']['pos'] = '300 0 0'  # moved
    n['999'] = {'kind': 'levels', 'params': {}, 'links': set(), 'display': {}, 'pos': ''}
    new['inputs'] = {'roughness': {'type': 'float', 'default': '0.7'}, 'metal': {'type': 'int', 'default': '1'}}
    new['size']['defaultParentSize'] = '11x11'
    del n['200']
    summary, lines = server._diff_models(old, new, show_positions=False)
    assert summary == '2 added, 1 removed, 7 changed line(s), 1 node(s) moved'
    assert lines == [
        '+ node 999 levels',
        '- node 200 instance:gradient_linear_1',
        '~ node 201 blend: blendingmode 6 -> 3',
        '~ node 201 blend: opacity (default) -> 0.5',
        '~ node 201 blend: link destination <- 200 added',
        '~ node 201 blend: link source <- 200 removed',
        '~ node 202 output: link inputNodeOutput <- 201 shown as wire (was portal)',
        '+ graph input metal: type int, default 1',
        '~ graph input roughness: default 0.5 -> 0.7',
        '~ graph defaultParentSize: 9x9 -> 11x11',
    ]
    _, with_pos = server._diff_models(old, new, show_positions=True)
    assert '~ node 202 output: moved 200 0 0 -> 300 0 0' in with_pos


def test_diff_param_back_to_default(sbs_path: str) -> None:
    old = server._graph_model(sbs_path, 'alpha')
    new = copy.deepcopy(old)
    del new['nodes']['200']['params']['rotation']
    del new['inputs']['roughness']
    _, lines = server._diff_models(old, new, False)
    assert lines == [
        '~ node 200 instance:gradient_linear_1: rotation 0.25 -> (default)',
        '- graph input roughness: type float, default 0.5',
    ]


@pytest.mark.parametrize(
    'graph, expected',
    [
        ('alpha', 9),
        ('beta', 11),
        (None, None),  # the two graphs disagree: no single size
        ('missing', None),
    ],
)
def test_default_parent_log2(sbs_path: str, graph: str | None, expected: int | None) -> None:
    assert server._default_parent_log2(sbs_path, graph) == expected


def test_default_parent_log2_not_an_sbs(tmp_path: Path, sbs_path: str) -> None:
    assert server._default_parent_log2(str(tmp_path / 'nope.sbs')) is None
    broken = tmp_path / 'broken.sbs'
    broken.write_text('<package><unclosed>')
    assert server._default_parent_log2(str(broken)) is None
    assert server._default_parent_log2(sbs_path.replace('.sbs', '.sbsar')) is None


def test_fixture_is_well_formed(sbs_path: str) -> None:
    assert [cast(ET.Element, g.find('identifier')).get('v') for g in ET.parse(sbs_path).getroot().iter('graph')] == [
        'alpha',
        'beta',
    ]


def test_sbsar_default_size(sbs_path: str) -> None:
    # cooked by sbscooker from a graph with an overridable size and a 512 px (9x9) default parent
    # size: the .sbsar keeps 256 px (8), not 512
    sbsar = sbs_path.replace('two_graphs.sbs', 'overridable_512.sbsar')
    assert server._sbsar_default_log2(sbsar) == 8
    assert server._sbsar_default_log2(sbsar, 'probe_size') == 8
    assert server._sbsar_default_log2(sbsar, 'other') is None
    assert server._sbsar_default_log2(sbs_path) is None  # not an archive


# ---- fixes from the review
def test_size_inheritance_labels(tmp_path: Path, sbs_path: str) -> None:
    # measured in Designer 16: 0 absolute, 1 relative to parent, 2 relative to input; a graph's
    # default (relative to parent) isn't stored
    assert server._graph_model(sbs_path, 'beta')['size']['$outputsize'] == '(default: relative to parent)'
    for code, label in (('0', 'absolute'), ('2', 'relative to input')):
        tree = ET.parse(sbs_path)
        g = server._xml_graph(tree.getroot(), 'alpha', sbs_path)
        g.find('baseParameters/parameter/relativeTo').set('v', code)
        path = tmp_path / ('size_%s.sbs' % code)
        tree.write(path)
        assert server._graph_model(str(path), 'alpha')['size']['$outputsize'] == '0 0 (%s)' % label


def test_diff_sees_a_link_moving_to_another_output(tmp_path: Path, sbs_path: str) -> None:
    tree = ET.parse(sbs_path)
    node = next(
        n
        for n in server._xml_graph(tree.getroot(), 'alpha', sbs_path).find('compNodes')
        if n.find('uid').get('v') == '201'
    )
    c = next(x for x in node.findall('connections/connection') if x.find('identifier').get('v') == 'source')
    ET.SubElement(c, 'connRefOutput').set('v', '777')
    path = tmp_path / 'other_output.sbs'
    tree.write(path)
    _summary, lines = server._diff_models(
        server._graph_model(sbs_path, 'alpha'), server._graph_model(str(path), 'alpha'), False
    )
    assert '~ node 201 blend: link source <- 200.777 added' in lines
    assert '~ node 201 blend: link source <- 200 removed' in lines


def test_select_links_ignores_function_graph_links(sbs_path: str) -> None:
    g = server._xml_graph(ET.parse(sbs_path).getroot(), 'alpha', sbs_path)
    chosen, _, total = server._select_links(g, 'portal', longer_than=1)
    assert total == 2  # source<-200 and inputNodeOutput<-201, not a<-1
    assert [c.find('identifier').get('v') for c in chosen] == ['source']  # the other is a portal already
    chosen, _, _ = server._select_links(g, 'wire', fanout_at_least=1)
    assert [c.find('identifier').get('v') for c in chosen] == ['inputNodeOutput']
    chosen, _, _ = server._select_links(g, 'portal', links=[('202', 'inputNodeOutput')])
    assert chosen == []  # already a portal: nothing to change
    chosen, _, _ = server._select_links(g, 'portal', from_nodes=['200'])
    assert [c.find('connRef').get('v') for c in chosen] == ['200']


def test_default_parent_sizes(sbs_path: str) -> None:
    assert server._default_parent_sizes(sbs_path) == {'alpha': 9, 'beta': 11}


def test_select_links_counts_selected_and_changed_apart(sbs_path: str) -> None:
    # REVIEW.md SRV-7: the messages said "N of N selected" (or "0 of 0"): the selection count
    # was lost once links already in the wanted mode were filtered out
    g = server._xml_graph(ET.parse(sbs_path).getroot(), 'alpha', sbs_path)
    chosen, selected, total = server._select_links(g, 'portal', longer_than=1)
    assert (len(chosen), selected, total) == (1, 2, 2)  # both selected, one is a portal already
    chosen, selected, total = server._select_links(g, 'portal', links=[('202', 'inputNodeOutput')])
    assert (len(chosen), selected) == (0, 1)


def test_links_of_a_graph_without_nodes() -> None:
    # REVIEW.md SRV-12: a graph without <compNodes> raised TypeError instead of counting 0 links
    import xml.etree.ElementTree as ET

    g = ET.fromstring('<graph><identifier v="g"/></graph>')
    assert server._select_links(g, 'portal', fanout_at_least=1) == ([], 0, 0)


def test_a_diff_names_the_output_of_a_link(tmp_path: Path) -> None:
    # REVIEW.md SRV-59: connRefOutput is a uid, so a rewired map read "<- 11.1102 added"; the name is in the source
    # node's outputBridging
    def model(output_uid: str) -> _GraphModel:
        path = tmp_path / (output_uid + '.sbs')
        path.write_text(
            '<package><content><graph><identifier v="g"/><compNodes>'
            '<compNode><uid v="11"/><compImplementation><compInstance><path v="pkg:///m"/><outputBridgings>'
            '<outputBridging><uid v="1101"/><identifier v="diffuse"/></outputBridging>'
            '<outputBridging><uid v="1102"/><identifier v="basecolor"/></outputBridging>'
            '</outputBridgings></compInstance></compImplementation></compNode>'
            '<compNode><uid v="21"/><connections><connection><identifier v="inputNodeOutput"/><connRef v="11"/>'
            '<connRefOutput v="%s"/></connection></connections>'
            '<compImplementation><compOutputBridge/></compImplementation></compNode>'
            '</compNodes></graph></content></package>' % output_uid
        )
        return snapshots._graph_model(str(path), 'g')

    _, lines = server._diff_models(model('1101'), model('1102'), False)
    assert any('<- 11.basecolor added' in line for line in lines), lines
    assert any('<- 11.diffuse removed' in line for line in lines), lines
    # an output with no name stays its uid: an atomic node's
    _, lines = server._diff_models(model('1101'), model('777'), False)
    assert any('<- 11.777 added' in line for line in lines), lines


def _levels_with(tmp_path: Path, name: str, value_xml: str) -> str | SavedFunction:
    """What _graph_model reads as a levels node's levelinlow, stored as this XML."""
    sbs = tmp_path / name
    sbs.write_text(
        '<package><content><graph><identifier v="g"/><compNodes><compNode><uid v="1"/><compImplementation><compFilter>'
        '<filter v="levels"/><parameters><parameter><name v="levelinlow"/><paramValue>%s</paramValue></parameter>'
        '</parameters></compFilter></compImplementation></compNode></compNodes></graph></content></package>' % value_xml
    )
    return snapshots._graph_model(str(sbs), 'g')['nodes']['1']['params']['levelinlow']


def _function(root: str = '<rootnode v="7"/>', get: str = 'a', x: str = '0') -> str:
    return (
        '<dynamicValue>%s<paramNodes><paramNode><uid v="7"/><GUILayout><gpos v="%s 0 0"/></GUILayout>'
        '<function v="get_float4"/><funcDatas><funcData><constantValue><constantValueString v="%s"/></constantValue>'
        '</funcData></funcDatas>'
        '</paramNode></paramNodes></dynamicValue>'
    ) % (root, x, get)


def test_diff_values_tell_functions_apart(tmp_path: Path) -> None:
    """REVIEW.md SRV-63: every function used to read 'function', so no change inside one showed."""
    base = _levels_with(tmp_path, 'a.sbs', _function())
    assert str(base).startswith('function')
    assert _levels_with(tmp_path, 'b.sbs', _function(get='b')) != base  # retargeted
    no_output = _levels_with(tmp_path, 'c.sbs', _function(root=''))
    assert no_output != base and 'no output' in str(no_output)


def test_moving_a_function_node_is_no_change(tmp_path: Path) -> None:
    assert _levels_with(tmp_path, 'a.sbs', _function()) == _levels_with(tmp_path, 'b.sbs', _function(x='500'))


def test_a_diff_value_says_what_a_function_reads(tmp_path: Path) -> None:
    assert "reads 'a'" in str(_levels_with(tmp_path, 'a.sbs', _function()))
    assert "reads 'b'" in str(_levels_with(tmp_path, 'b.sbs', _function(get='b')))


def test_a_diff_value_leaves_out_a_functions_own_variables(tmp_path: Path) -> None:
    # a loop's names, which the change of any letter of the text renames (REVIEW.md SRV-412): no change by itself
    own = _levels_with(tmp_path, 'a.sbs', _function(get='total.1.3fa9c1b2'))
    assert 'reads' not in str(own)
    assert _levels_with(tmp_path, 'b.sbs', _function(get='total.1.0b2c4d6e')) == own
    assert _levels_with(tmp_path, 'c.sbs', _function(get='total.2.3fa9c1b2')) != own  # another variable


def test_each_paramset_of_an_fx_map_keeps_its_own_parameters(tmp_path: Path) -> None:
    """Same-named parameters of two paramsets used to overwrite each other, hiding a change in the first."""

    def paramset(uid: str, value: str) -> str:
        return (
            '<paramsGraphData><uid v="%s"/><type v="paramset"/><parameters><parameter><name v="opacity"/>'
            '<paramValue><constantValueFloat1 v="%s"/></paramValue></parameter></parameters></paramsGraphData>'
        ) % (uid, value)

    sbs = tmp_path / 'fx.sbs'
    sbs.write_text(
        '<package><content><graph><identifier v="g"/><compNodes><compNode><uid v="1"/><compImplementation><compFilter>'
        '<filter v="fxmaps"/><parameters><parameter><name v="colorswitch"/><paramValue><constantValueBool v="1"/>'
        '</paramValue></parameter></parameters><paramsGraphs><paramsGraph><paramsGraphDatas>%s%s</paramsGraphDatas>'
        '</paramsGraph></paramsGraphs></compFilter></compImplementation></compNode></compNodes></graph></content>'
        '</package>' % (paramset('7', '0.25'), paramset('8', '0.75'))
    )
    params = server._graph_model(str(sbs), 'g')['nodes']['1']['params']
    assert params['colorswitch'] == '1'
    assert params['paramset 7 opacity'] == '0.25' and params['paramset 8 opacity'] == '0.75'


def _filter_node(tmp_path: Path, name: str, body: str) -> dict[str, str | SavedFunction]:
    sbs = tmp_path / name
    sbs.write_text(
        '<package><content><graph><identifier v="g"/><compNodes><compNode><uid v="1"/><compImplementation><compFilter>'
        '<filter v="f"/>%s</compFilter></compImplementation></compNode></compNodes></graph></content></package>' % body
    )
    return snapshots._graph_model(str(sbs), 'g')['nodes']['1']['params']


def _gradient(*positions: str) -> str:
    cells = ''.join(
        '<paramsArrayCell><uid v="%d"/><parameters><parameter><name v="position"/><paramValue>'
        '<constantValueFloat1 v="%s"/></paramValue></parameter></parameters></paramsArrayCell>' % (i, position)
        for i, position in enumerate(positions)
    )
    return (
        '<paramsArrays><paramsArray><name v="gradientrgba"/><uid v="9"/><paramsArrayCells>%s</paramsArrayCells>'
        '</paramsArray></paramsArrays>' % cells
    )


def test_each_gradient_key_counts(tmp_path: Path) -> None:
    """REVIEW.md SRV-66: same-named keys overwrote each other, so only the last one was compared."""
    base = _filter_node(tmp_path, 'a.sbs', _gradient('0.1', '0.9'))
    assert base == {'gradientrgba cells': '2', 'gradientrgba[0] position': '0.1', 'gradientrgba[1] position': '0.9'}
    assert _filter_node(tmp_path, 'b.sbs', _gradient('0.2', '0.9')) != base  # the first key moved
    assert _filter_node(tmp_path, 'c.sbs', _gradient('0.9'))['gradientrgba cells'] == '1'  # one deleted


def _fx_graph(link: str = '', root: str = '<rootnode v="10"/>') -> str:
    return (
        '<paramsGraphs><paramsGraph><uid v="5"/>%s<paramsGraphDatas><paramsGraphData><uid v="11"/><type v="paramset"/>'
        '<parameters><parameter><name v="opacity"/><paramValue><constantValueFloat1 v="0.5"/></paramValue></parameter>'
        '</parameters></paramsGraphData></paramsGraphDatas><paramsGraphNodes><paramsGraphNode><uid v="10"/>'
        '<GUILayout><gpos v="0 0 0"/></GUILayout><type v="paramset"/><data v="11"/>%s</paramsGraphNode>'
        '</paramsGraphNodes></paramsGraph></paramsGraphs>'
    ) % (root, link)


def test_an_fx_map_parameter_uses_the_id_describe_graph_prints(tmp_path: Path) -> None:
    """REVIEW.md SRV-68: measured, an inner node's getIdentifier() is the file's node uid, not its data's."""
    assert _filter_node(tmp_path, 'a.sbs', _fx_graph())['paramset 10 opacity'] == '0.5'


def test_an_fx_map_wiring_change_shows(tmp_path: Path) -> None:
    """REVIEW.md SRV-67."""
    base = _filter_node(tmp_path, 'a.sbs', _fx_graph())
    assert _filter_node(tmp_path, 'b.sbs', _fx_graph(link='<connections><connection/></connections>')) != base
    assert _filter_node(tmp_path, 'c.sbs', _fx_graph(root='<rootnode v="11"/>')) != base
    moved = _fx_graph().replace('0 0 0', '5 5 0')
    assert _filter_node(tmp_path, 'd.sbs', moved) == base


def test_a_node_size_parameters_inheritance_shows(tmp_path: Path) -> None:
    """REVIEW.md SRV-69, HLP-74: the same value at another inheritance is another size."""

    def size(relative: str) -> str:
        return (
            '<parameters><parameter><name v="outputsize"/>%s<paramValue><constantValueInt2 v="3 3"/></paramValue>'
            '</parameter></parameters>' % relative
        )

    absolute = _filter_node(tmp_path, 'a.sbs', size('<relativeTo v="0"/>'))['$outputsize']
    relative = _filter_node(tmp_path, 'b.sbs', size(''))['$outputsize']
    assert absolute != relative and 'absolute' in str(absolute)


def test_designers_own_parameters_have_their_dollar_and_an_fx_maps_inner_seed_none(tmp_path: Path) -> None:
    # as describe_graph shows them and apply_edits takes them: copied from a diff without it, a name was refused
    names = ('outputsize', 'format', 'pixelsize', 'pixelratio', 'tiling', 'randomseed')
    seed = '<parameter><name v="randomseed"/><relativeTo v="0"/><paramValue><constantValueInt32 v="7"/></paramValue></parameter>'
    own = ''.join(seed.replace('randomseed', name) for name in (*names, 'intensity'))
    inner = _fx_graph().replace('<parameters>', '<parameters>' + seed)
    params = _filter_node(tmp_path, 'a.sbs', '<parameters>%s</parameters>%s' % (own, inner))
    assert params.pop('FX-Map wiring')
    assert params == {
        **{'$' + name: '7 (absolute)' for name in names},
        'intensity': '7',
        'paramset 10 randomseed': '7 (absolute)',
        'paramset 10 opacity': '0.5',
    }


def test_a_float_parameters_relative_to_is_no_noise(tmp_path: Path) -> None:
    body = '<parameters><parameter><name v="luminance"/><relativeTo v="0"/><paramValue><constantValueFloat1 v="0.5"/></paramValue></parameter></parameters>'
    assert _filter_node(tmp_path, 'a.sbs', body)['luminance'] == '0.5'


def test_a_resource_paths_package_id_is_no_change(tmp_path: Path) -> None:
    """REVIEW.md SRV-70: the id differs after a reload, so a diff reported a bitmap as changed with no edit."""
    value = '<constantValueString v="pkg:///bitmap?dependency=%s"/>'
    assert (
        _levels_with(tmp_path, 'a.sbs', value % '1') == _levels_with(tmp_path, 'b.sbs', value % '2') == 'pkg:///bitmap'
    )


_OUTPUT_GRAPH = """<package><content><graph><identifier v="g"/><graphOutputs><graphoutput><identifier v="%s"/>
<uid v="7"/>%s%s</graphoutput></graphOutputs><compNodes><compNode><uid v="5"/><compImplementation><compOutputBridge>
<output v="7"/></compOutputBridge></compImplementation></compNode></compNodes></graph></content></package>"""


def _label(text: str) -> str:
    return '<attributes><label v="%s"/></attributes>' % text


def _usage(name: str, components: str = 'RGBA', space: str = '') -> str:
    colour = '<colorspace v="%s"/>' % space if space else ''
    return '<usages><usage><components v="%s"/><name v="%s"/>%s</usage></usages>' % (components, name, colour)


@pytest.mark.parametrize(
    ('before', 'after', 'said'),
    [
        (('a', _label('L'), _usage('normal')), ('b', _label('L'), _usage('normal')), 'identifier a -> b'),
        (('a', _label('L'), _usage('normal')), ('a', _label('M'), _usage('normal')), 'label L -> M'),
        (('a', '', _usage('normal')), ('a', '', _usage('height')), 'usage normal (RGBA) -> height (RGBA)'),
        # the common flow: an output with no label or tag gets them
        (('a', '', ''), ('a', _label('L'), ''), 'label (default) -> L'),
        (('a', '', ''), ('a', '', _usage('normal', space='Linear')), 'usage (default) -> normal (RGBA, Linear)'),
        # one name, another format: the set op's usage rewrites these too (REVIEW.md SRV-72)
        (
            ('a', '', _usage('roughness', 'R', 'Linear')),
            ('a', '', _usage('roughness', 'RGBA', 'Linear')),
            'usage roughness (R, Linear) -> roughness (RGBA, Linear)',
        ),
    ],
)
def test_a_diff_shows_an_output_renamed_or_retagged(
    tmp_path: Path, before: tuple[str, str, str], after: tuple[str, str, str], said: str
) -> None:
    # the set op can change these, so a diff of the graph has to say so (ROADMAP item 47)
    models = []
    for name, values in (('old.sbs', before), ('new.sbs', after)):
        path = tmp_path / name
        path.write_text(_OUTPUT_GRAPH % values)
        models.append(server._graph_model(str(path), 'g'))
    _, lines = server._diff_models(models[0], models[1], False)
    assert lines == ['~ node 5 output: ' + said]


def _without_origin_gpos(sbs_path: str, tmp_path: Path) -> str:
    """The fixture as Designer saves it: no <gpos> for node 201, which is at (0, 0) (ROADMAP item 63, measured: a
    node at the origin has none; one at x 300 or 600 has its own)."""
    tree = ET.parse(sbs_path)
    for node in tree.getroot().iter('compNode'):
        if node.find('uid').get('v') == '201':  # type: ignore[union-attr]
            layout = node.find('GUILayout')
            assert layout is not None and layout.find('gpos') is not None
            layout.remove(cast(ET.Element, layout.find('gpos')))
    path = tmp_path / 'origin.sbs'
    tree.write(path)
    return str(path)


def test_longer_than_measures_a_link_of_a_node_at_the_origin(sbs_path: str, tmp_path: Path) -> None:
    # ROADMAP item 63: such a node had no position, so its links were never picked: "1 of 1 selected (of 2 links)"
    path = _without_origin_gpos(sbs_path, tmp_path)
    g = server._xml_graph(ET.parse(path).getroot(), 'alpha', path)
    assert server._select_links(g, 'portal', longer_than=1)[1:] == (2, 2), 'both links, 200 units long'
    assert server._select_links(g, 'portal', longer_than=250)[1:] == (0, 2), 'neither is longer'


def test_a_node_at_the_origin_has_that_position_in_a_diff(sbs_path: str, tmp_path: Path) -> None:
    # ROADMAP item 63, the same pattern: diff_graph read no position for it, and a move there showed as "-> "
    path = _without_origin_gpos(sbs_path, tmp_path)
    assert server._graph_model(path, 'alpha')['nodes']['201']['pos'] == '0 0 0'
    _summary, lines = server._diff_models(
        server._graph_model(sbs_path, 'alpha'), server._graph_model(path, 'alpha'), True
    )
    assert not [line for line in lines if 'moved' in line]
