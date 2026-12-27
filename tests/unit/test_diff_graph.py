"""diff_graph's lines on functions, function graphs, inputs' settings and presets, on a package saved by Designer 16.1.2
(fixtures/functions.sbs) and changed here in its file, as Designer or a person would. It holds a Pixel Processor's
function, whose loop calls the function graph `shade`, a blend's `opacitymult`, a node inside an FX-Map, the function
graphs `shade` and `lift`, and `unused` in a folder, two graph inputs and two presets."""

import copy
import re
import xml.etree.ElementTree as ET
from collections.abc import Callable
from pathlib import Path

import pytest
from function_diff import LISTED

from conftest import FIXTURES, server

FIXTURE = Path(FIXTURES) / 'functions.sbs'
GRAPH = 'mcp_selftest_functions'
PIXELS = '~ node 1590087390 pixelprocessor: perpixel'
OPACITY = '~ node 1590087394 fxmaps: paramset 1590087398 opacity'
SHADE = '~ function graph shade'
SAME_TEXT = ": its nodes changed, its text didn't"


def package() -> ET.Element:
    return ET.parse(FIXTURE).getroot()


def function_graphs(root: ET.Element, name: str) -> list[ET.Element]:
    return [f for f in root.iter('function') if f.find('identifier') is not None and value(f, 'identifier') == name]


def function(root: ET.Element, name: str) -> ET.Element:
    """The function on the parameter `name`, or the function graph of that name: its <dynamicValue>."""
    named = [p for p in root.iter('parameter') if one(p, 'name').get('v') == name] + function_graphs(root, name)
    return next(found for found in (n.find('paramValue/dynamicValue') for n in named) if found is not None)


def one(el: ET.Element, path: str) -> ET.Element:
    found = el.find(path)
    assert found is not None, path
    return found


def value(el: ET.Element, path: str) -> str:
    return one(el, path).get('v', '')


def node(fn: ET.Element, kind: str, constant: str | None = None) -> ET.Element:
    """The one node of the function `fn` of this kind, holding this constant if given."""
    [found] = [
        n
        for n in fn.iter('paramNode')
        if value(n, 'function') == kind
        and (constant is None or constant in [c.get('v') for held in n.iter('constantValue') for c in held])
    ]
    return found


def set_constant(fn: ET.Element, kind: str, old: str, new: str) -> None:
    one(node(fn, kind, old), 'funcDatas/funcData/constantValue')[0].set('v', new)


def set_text(fn: ET.Element, old: str, new: str) -> None:
    text = one(fn, 'GUIObjects/GUIObject/GUIName')
    before = text.get('v', '')
    assert before.count(old) == 1, before
    text.set('v', before.replace(old, new))


def store(bare: ET.Element, tag: str, held: str) -> None:
    """Gives a node that stores no constant the constant `held`, as Designer stores one of this tag."""
    data = ET.SubElement(ET.SubElement(bare, 'funcDatas'), 'funcData')
    ET.SubElement(ET.SubElement(data, 'constantValue'), 'constantValue' + tag).set('v', held)


def with_constant(fn: ET.Element, kind: str, text: str | None) -> None:
    """Adds a node of this kind, feeding nothing, that holds `text`, or no constant for None."""
    added = ET.SubElement(one(fn, 'paramNodes'), 'paramNode')
    ET.SubElement(added, 'uid').set('v', '7')
    ET.SubElement(added, 'function').set('v', kind)
    if text is not None:
        store(added, 'String', text)


def opacity_as_value(root: ET.Element) -> None:
    """The blend's opacitymult given a value in place of its function."""
    parameter = next(p for p in root.iter('parameter') if value(p, 'name') == 'opacitymult')
    one(parameter, 'paramValue')[:] = [ET.Element('constantValueFloat1', v='0.5')]


def drop_text(fn: ET.Element) -> None:
    fn.remove(one(fn, 'GUIObjects'))


def built_again(root: ET.Element) -> ET.Element:
    """The package with every function built again from its text: other ids, the nodes stored and drawn in another
    order, other names of the loop's variables, and another id of the package in the calls."""
    text = ET.tostring(root, encoding='unicode')
    for uid in {value(n, 'uid') for n in root.iter('paramNode')}:
        text = text.replace('"%s"' % uid, '"9%s"' % uid)
    text = re.sub(r'\?dependency=\d+', '?dependency=77', text).replace('.56508f62"', '.0b2c4d6e"')
    again = ET.fromstring(text)
    for nodes in again.iter('paramNodes'):
        nodes[:] = reversed(nodes)
        for n in nodes:
            layout = n.find('GUILayout')
            if layout is not None:
                n.remove(layout)
    return again


def diff(tmp_path: Path, old: ET.Element, new: ET.Element) -> tuple[str, list[str]]:
    """What diff_graph says between two packages: its counts, and its lines."""
    models = []
    for name, root in (('old.sbs', old), ('new.sbs', new)):
        ET.ElementTree(root).write(tmp_path / name)
        models.append(server._graph_model(str(tmp_path / name), GRAPH))
    found: tuple[str, list[str]] = server._diff_models(models[0], models[1], False)
    return found


def lines(tmp_path: Path, old: ET.Element, new: ET.Element) -> list[str]:
    return diff(tmp_path, old, new)[1]


def changed(tmp_path: Path, change: Callable[[ET.Element], object], base: ET.Element | None = None) -> list[str]:
    """What diff_graph says once `change` is made in the package `base`, the fixture when None."""
    old = package() if base is None else base
    new = copy.deepcopy(old)
    change(new)
    return lines(tmp_path, old, new)


# ---- a function that computes the same the same way is no change
def test_the_same_texts_built_again_are_no_change(tmp_path: Path) -> None:
    again = built_again(package())
    assert value(function(again, 'perpixel'), 'rootnode') == '91590087454'
    assert lines(tmp_path, package(), again) == []


def test_a_constant_stored_at_its_default_is_no_change(tmp_path: Path) -> None:
    # measured in Designer 16.1.2: a constant never set isn't stored, one set back to its default is
    def set_back(root: ET.Element) -> None:
        fn = function(root, 'perpixel')
        for kind, tag, default in (('const_float1', 'Float1', '0'), ('swizzle1', 'Int1', '0')):
            [bare] = [n for n in fn.iter('paramNode') if value(n, 'function') == kind and n.find('funcDatas') is None]
            store(bare, tag, default)

    assert changed(tmp_path, set_back) == []


def test_a_swizzle_set_to_another_order_is_a_change(tmp_path: Path) -> None:
    # a swizzle2 never set gives x and y: (0, 0) isn't its default
    def swizzle(stored: str) -> Callable[[ET.Element], None]:
        def change(root: ET.Element) -> None:
            bare = node(function(root, 'perpixel'), 'swizzle1')
            one(bare, 'function').set('v', 'swizzle2')
            if stored:
                store(bare, 'Int2', stored)

        return change

    base = package()
    swizzle('')(base)
    default, other = package(), package()
    swizzle('0 1')(default)
    swizzle('0 0')(other)
    assert lines(tmp_path, base, default) == []
    assert "    -swizzle2 0 1(vector=get_float2 '$pos')" in lines(tmp_path, base, other)


def test_a_link_shown_as_a_portal_is_no_change_of_a_function(tmp_path: Path) -> None:
    def portal(root: ET.Element) -> None:
        ET.SubElement(one(node(function(root, 'perpixel'), 'sub'), 'connections/connection'), 'displayType').set(
            'v', '1'
        )

    assert changed(tmp_path, portal) == []


def test_a_comment_made_by_hand_in_a_function_is_no_change(tmp_path: Path) -> None:
    def note(root: ET.Element) -> None:
        mine = ET.Element('GUIObject')
        ET.SubElement(mine, 'type').set('v', 'COMMENT')
        ET.SubElement(mine, 'GUIName').set('v', 'mine')
        one(function(root, 'shade'), 'GUIObjects').insert(0, mine)

    assert changed(tmp_path, note) == []


# ---- a text changed shows its lines
def test_a_changed_text_shows_its_lines_before_and_after(tmp_path: Path) -> None:
    def change(root: ET.Element) -> None:
        pixels, opacity = function(root, 'perpixel'), function(root, 'opacity')
        set_constant(pixels, 'const_float1', '0.25', '0.35')
        set_text(pixels, '($pos.x, 0.25)', '($pos.x, 0.35)')
        set_constant(opacity, 'const_float4', '0.625 0.625 0.625 1', '0.5 0.5 0.5 1')
        set_text(opacity, 'c = 0.625', 'c = 0.5')

    assert changed(tmp_path, change) == [
        PIXELS + ': its text changed:',
        '    @@ -4 +4 @@',
        '    -    total = total + shade($pos.x, 0.25)',
        '    +    total = total + shade($pos.x, 0.35)',
        OPACITY + ': its text changed:',
        '    @@ -1 +1 @@',
        '    -c = 0.625',
        '    +c = 0.5',
    ]


def test_a_changed_function_graph_shows_and_its_caller_does_not(tmp_path: Path) -> None:
    def change(root: ET.Element) -> None:
        shade = function(root, 'shade')
        set_constant(shade, 'const_float1', '0.5', '0.4')
        set_text(shade, 'share = 0.5', 'share = 0.4')

    assert changed(tmp_path, change) == [
        SHADE + ': its text changed:',
        '    @@ -2 +2 @@',
        '    -share = 0.5',
        '    +share = 0.4',
    ]


def test_a_text_changed_alone_says_that_the_nodes_are_the_same(tmp_path: Path) -> None:
    def comment(root: ET.Element) -> None:
        set_text(function(root, 'shade'), '# darker', '# darker, as the photo')

    assert changed(tmp_path, comment) == [
        SHADE + ": its text changed, its nodes didn't:",
        '    @@ -1 +1 @@',
        '    -# darker',
        '    +# darker, as the photo',
    ]


def test_a_text_kept_or_lost_alone_says_so(tmp_path: Path) -> None:
    bare = package()
    drop_text(function(bare, 'shade'))
    assert lines(tmp_path, bare, package()) == [SHADE + ': it now keeps the text it was built from, its nodes the same']
    assert lines(tmp_path, package(), bare) == [
        SHADE + ': it no longer keeps the text it was built from, its nodes the same'
    ]


# ---- nodes changed with no text to show for it
def test_a_constant_changed_by_hand_shows_the_node_and_what_reads_it(tmp_path: Path) -> None:
    def by_hand(root: ET.Element) -> None:
        set_constant(function(root, 'shade'), 'const_float1', '0.5', '0.4')

    assert changed(tmp_path, by_hand) == [
        SHADE + SAME_TEXT + ':',
        '    -const_float1 0.5',
        "    -mul(a=get_float1 'k', b=const_float1 0.5)",
        '    +const_float1 0.4',
        "    +mul(a=get_float1 'k', b=const_float1 0.4)",
    ]


def swap(fn: ET.Element, kind: str) -> None:
    """The two inputs of the function's one node of this kind, swapped."""
    a, b = (one(c, 'connRef') for c in node(fn, kind).iter('connection'))
    first, second = a.get('v', ''), b.get('v', '')
    a.set('v', second)
    b.set('v', first)


def test_swapped_inputs_of_a_node_are_told(tmp_path: Path) -> None:
    assert changed(tmp_path, lambda root: swap(function(root, 'shade'), 'sub')) == [
        SHADE + SAME_TEXT + ':',
        "    -output: sub(a=get_float1 'x', b=mul)",
        "    +output: sub(a=mul, b=get_float1 'x')",
    ]


def test_a_change_no_nodes_line_shows_is_still_told(tmp_path: Path) -> None:
    # `sub` takes two `mul`s, which only what feeds them tells apart
    base = package()
    shade = function(base, 'shade')
    second = copy.deepcopy(node(shade, 'mul'))
    one(second, 'uid').set('v', '5')
    one(second, 'connections/connection/connRef').set('v', value(node(shade, 'get_float1', 'x'), 'uid'))
    one(shade, 'paramNodes').append(second)
    one(node(shade, 'sub'), 'connections/connection/connRef').set('v', '5')
    assert changed(tmp_path, lambda root: swap(function(root, 'shade'), 'sub'), base) == [
        SHADE + SAME_TEXT + ': the same nodes, connected otherwise'
    ]


def reads_of_total(root: ET.Element) -> list[ET.Element]:
    """The two get nodes reading the loop's variable `total` in the Pixel Processor's function: in the loop, and after."""
    fn = function(root, 'perpixel')
    held = [n for n in fn.iter('paramNode') if value(n, 'function') == 'get_float1']
    assert [one(n, 'funcDatas/funcData/constantValue')[0].get('v') for n in held] == ['total.1.56508f62'] * 2
    return held


def read_in_the_loop(root: ET.Element) -> None:
    """What reads `total` after the loop given the node that reads it in the loop."""
    inside, after = reads_of_total(root)
    [link] = [c for c in node(function(root, 'perpixel'), 'sub').iter('connection') if value(c, 'identifier') == 'a']
    assert value(link, 'connRef') == value(after, 'uid')
    one(link, 'connRef').set('v', value(inside, 'uid'))


def test_a_link_moved_between_two_nodes_alike_is_told(tmp_path: Path) -> None:
    # REVIEW.md SRV-428: it computes something else, as each node reads the variable once, where it is met
    assert changed(tmp_path, read_in_the_loop) == [PIXELS + SAME_TEXT + ': the same nodes, connected otherwise']


def test_two_nodes_alike_in_each_others_place_are_no_change(tmp_path: Path) -> None:
    def exchange(root: ET.Element) -> None:
        inside, after = (value(n, 'uid') for n in reads_of_total(root))
        for link in function(root, 'perpixel').iter('connRef'):
            link.set('v', {inside: after, after: inside}.get(link.get('v', ''), link.get('v', '')))

    assert changed(tmp_path, exchange) == []


def test_a_link_moved_between_two_nodes_alike_shows_beside_the_nodes_changed(tmp_path: Path) -> None:
    def constant(root: ET.Element) -> None:
        set_constant(function(root, 'perpixel'), 'const_float1', '0.25', '0.35')

    def both(root: ET.Element) -> None:
        constant(root)
        read_in_the_loop(root)

    alone, beside = changed(tmp_path, constant), changed(tmp_path, both)
    assert alone[0] == PIXELS + SAME_TEXT + ':' and alone[1:] == beside[1:]
    assert beside[0] == PIXELS + SAME_TEXT + ', and other nodes are connected otherwise:'


def test_a_text_constant_ending_like_a_variables_hash_is_compared_whole(tmp_path: Path) -> None:
    # REVIEW.md SRV-429
    def note(text: str) -> ET.Element:
        root = package()
        with_constant(function(root, 'shade'), 'const_string', text)
        return root

    assert lines(tmp_path, note('Rev.20261223'), note('Rev.20261224')) == [
        SHADE + SAME_TEXT + ':',
        "    -const_string 'Rev.20261223'",
        "    +const_string 'Rev.20261224'",
    ]


@pytest.mark.parametrize('kind', ['const_string', 'set', 'isdefined', 'get_float1'])
def test_a_text_or_a_name_emptied_again_is_no_change(tmp_path: Path, kind: str) -> None:
    # REVIEW.md SRV-431: never set, it isn't stored; emptied, it is
    untouched, emptied, held = package(), package(), package()
    for root, text in ((untouched, None), (emptied, ''), (held, 'x')):
        with_constant(function(root, 'shade'), kind, text)
    assert lines(tmp_path, untouched, emptied) == []
    assert lines(tmp_path, untouched, held)[1:] == ["    -%s ''" % kind, "    +%s 'x'" % kind]


def test_an_empty_name_is_no_input_the_function_reads(tmp_path: Path) -> None:
    old, new = package(), package()
    opacity_as_value(old)
    with_constant(function(new, 'opacitymult'), 'get_float1', '')
    assert lines(tmp_path, old, new) == ["~ node 1590087392 blend: opacitymult 0.5 -> function (reads 'amount')"]


def test_another_output_node_is_told(tmp_path: Path) -> None:
    def output(root: ET.Element) -> None:
        shade = function(root, 'shade')
        one(shade, 'rootnode').set('v', value(node(shade, 'mul'), 'uid'))

    def none(root: ET.Element) -> None:
        shade = function(root, 'shade')
        shade.remove(one(shade, 'rootnode'))

    sub, mul = "sub(a=get_float1 'x', b=mul)", "mul(a=get_float1 'k', b=const_float1 0.5)"
    head = SHADE + SAME_TEXT + ':'
    told = ['    -' + mul, '    -output: ' + sub, '    +output: ' + mul, '    +' + sub]
    assert changed(tmp_path, output) == [head, *told]
    assert changed(tmp_path, none) == [head, '    -output: ' + sub, '    +' + sub, '    +no output node']


def test_another_output_node_of_the_same_kind_is_told(tmp_path: Path) -> None:
    # REVIEW.md SRV-439: a second `sub`, its inputs swapped, becomes the output
    base = package()
    shade = function(base, 'shade')
    swap(shade, 'sub')
    second = copy.deepcopy(node(shade, 'sub'))
    swap(shade, 'sub')
    one(second, 'uid').set('v', '5')
    one(shade, 'paramNodes').append(second)

    def output(root: ET.Element) -> None:
        one(function(root, 'shade'), 'rootnode').set('v', '5')

    def output_and_a_number(root: ET.Element) -> None:
        output(root)
        set_constant(function(root, 'shade'), 'const_float1', '0.5', '0.25')

    first, last = "sub(a=get_float1 'x', b=mul)", "sub(a=mul, b=get_float1 'x')"
    told = ['    -output: ' + first, '    -' + last, '    +' + first, '    +output: ' + last]
    assert changed(tmp_path, output, base) == [SHADE + SAME_TEXT + ':', *told]
    # beside other nodes' changes too
    assert {*told, '    -const_float1 0.5'} <= {*changed(tmp_path, output_and_a_number, base)}


def test_a_node_feeding_nothing_is_told(tmp_path: Path) -> None:
    def stray(root: ET.Element) -> None:
        shade = function(root, 'shade')
        added = copy.deepcopy(node(shade, 'const_float1'))
        one(added, 'uid').set('v', '5')
        one(shade, 'paramNodes').append(added)

    assert changed(tmp_path, stray) == [SHADE + SAME_TEXT + ':', '    +const_float1 0.5']


@pytest.mark.parametrize(
    ('bare', 'said'), [('old', 'before'), ('new', 'now'), ('both', 'before or now')], ids=['before', 'now', 'both']
)
def test_nodes_changed_with_no_text_say_which_side_has_none(tmp_path: Path, bare: str, said: str) -> None:
    old, new = package(), package()
    set_constant(function(new, 'shade'), 'const_float1', '0.5', '0.4')
    for name, root in (('old', old), ('new', new)):
        if bare in (name, 'both'):
            drop_text(function(root, 'shade'))
    found = lines(tmp_path, old, new)
    assert found[0] == SHADE + ': its nodes changed, with no text kept %s:' % said
    assert '    -const_float1 0.5' in found and '    +const_float1 0.4' in found


def test_two_nodes_feeding_nothing_given_a_source_each_are_told(tmp_path: Path) -> None:
    def strays(shared: bool) -> ET.Element:
        root = package()
        shade = function(root, 'shade')
        stray, held = node(shade, 'sub'), node(shade, 'const_float1')
        sources = ['s0', 's0' if shared else 's1']
        for uid, pattern in [*(('n0', stray), ('n1', stray)), *((source, held) for source in {*sources})]:
            added = copy.deepcopy(pattern)
            one(added, 'uid').set('v', uid)
            if pattern is stray:
                one(added, 'connections').remove(one(added, 'connections')[1])
                one(added, 'connections/connection/connRef').set('v', sources.pop())
            one(shade, 'paramNodes').append(added)
        return root

    assert lines(tmp_path, strays(True), strays(False)) == [SHADE + SAME_TEXT + ':', '    +const_float1 0.5']


def test_a_call_of_another_function_graph_is_told(tmp_path: Path) -> None:
    def call(root: ET.Element) -> None:
        set_constant(
            function(root, 'perpixel'), 'instance', 'pkg:///lift?dependency=1590087367', 'pkg:///unused?dependency=77'
        )

    found = changed(tmp_path, call)
    assert '    -instance lift(x=const_float1 0.125)' in found and '    +instance unused(x=const_float1 0.125)' in found


# ---- long lists, long functions
def test_a_long_list_of_nodes_is_cut_too(tmp_path: Path) -> None:
    def by_hand(root: ET.Element) -> None:
        shade = function(root, 'shade')
        for k in range(100):
            added = copy.deepcopy(node(shade, 'const_float1', '0.5'))
            one(added, 'uid').set('v', 'n%d' % k)
            one(added, 'funcDatas/funcData/constantValue')[0].set('v', '%d' % (k + 1))
            one(shade, 'paramNodes').append(added)

    found = changed(tmp_path, by_hand)
    assert found[:2] == [SHADE + SAME_TEXT + ':', '    +const_float1 1'] and len(found) == LISTED + 2
    assert found[-1] == '    ... %d more lines: describe_graph shows the function as it is now' % (100 - LISTED)


def test_a_long_list_is_cut_and_says_how_much_it_leaves_out(tmp_path: Path) -> None:
    def rewrite(root: ET.Element) -> None:
        shade = function(root, 'shade')
        set_constant(shade, 'const_float1', '0.5', '0.4')
        set_text(shade, 'share = 0.5', '\n'.join('v%d = %d' % (k, k) for k in range(100)))

    found = changed(tmp_path, rewrite)
    assert len(found) == LISTED + 2
    # its 102 lines: the place, the one line gone, the 100 added
    assert found[-1] == '    ... %d more lines: describe_graph shows the function as it is now' % (102 - LISTED)


def test_a_function_of_thousands_of_nodes_in_a_row_compares(tmp_path: Path) -> None:
    # deeper than Python's recursion goes
    def grow(root: ET.Element, last: str) -> None:
        shade = function(root, 'shade')
        nodes, source = one(shade, 'paramNodes'), value(shade, 'rootnode')
        pattern = node(shade, 'mul')
        for k in range(3000):
            added = copy.deepcopy(pattern)
            one(added, 'uid').set('v', 'n%d' % k)
            one(added, 'connections/connection/connRef').set('v', source)
            nodes.append(added)
            source = 'n%d' % k
        one(shade, 'rootnode').set('v', source)
        set_constant(shade, 'const_float1', '0.5', last)

    old, new = package(), package()
    grow(old, '0.5')
    grow(new, '0.4')
    said = lines(tmp_path, old, new)
    assert '    -mul(a=mul, b=const_float1 0.5) (2998 nodes)' in said
    assert '    -output: mul(a=mul, b=const_float1 0.5)' in said


# ---- where a function stands
def test_a_function_in_place_of_a_value_says_what_it_reads(tmp_path: Path) -> None:
    old = package()
    opacity_as_value(old)
    blend = '~ node 1590087392 blend: opacitymult '
    assert lines(tmp_path, old, package()) == [blend + "0.5 -> function (reads 'amount')"]
    assert lines(tmp_path, package(), old) == [blend + "function (reads 'amount') -> 0.5"]


def test_a_function_on_a_size_shows_its_change_and_its_inheritance(tmp_path: Path) -> None:
    """A graph's own $outputsize and a node's, each driven by a function."""

    def drive(root: ET.Element, constant: str, relative: str) -> ET.Element:
        graph = one(root, 'content/graph')
        blend = next(n for n in graph.iter('compNode') if value(n, 'uid') == '1590087392')
        for parameters in (one(graph, 'baseParameters'), one(blend, 'compImplementation/compFilter/parameters')):
            for held in [p for p in parameters if value(p, 'name') == 'outputsize']:
                parameters.remove(held)
            size = ET.SubElement(parameters, 'parameter')
            ET.SubElement(size, 'name').set('v', 'outputsize')
            ET.SubElement(size, 'relativeTo').set('v', relative)
            fn = copy.deepcopy(function(package(), 'shade'))
            set_constant(fn, 'const_float1', '0.5', constant)
            ET.SubElement(size, 'paramValue').append(fn)
        return root

    places = ('node 1590087392 blend: $outputsize', 'graph $outputsize')
    found = lines(tmp_path, drive(package(), '0.5', '0'), drive(package(), '0.4', '0'))
    assert [line for line in found if line.startswith('~')] == ['~ ' + place + SAME_TEXT + ':' for place in places]
    said = "function (reads 'k', 'x') (%s)"
    assert lines(tmp_path, drive(package(), '0.5', '0'), drive(package(), '0.5', '1')) == [
        '~ %s %s -> %s' % (place, said % 'absolute', said % 'relative to parent')
        for place in ('node 1590087392 blend: $outputsize', 'graph $outputsize:')
    ]


# ---- the package's function graphs
def test_function_graphs_added_and_gone_are_told(tmp_path: Path) -> None:
    def without(root: ET.Element) -> None:
        content = one(root, 'content')
        content.remove(function_graphs(root, 'shade')[0])
        content.remove(one(content, 'group'))

    fewer = package()
    without(fewer)
    said = [
        'function graph helpers/unused: inputs (), output float',
        'function graph shade: inputs (x float, k float), output float',
    ]
    assert sorted(lines(tmp_path, fewer, package())) == ['+ ' + line for line in said]
    assert sorted(lines(tmp_path, package(), fewer)) == ['- ' + line for line in said]


def test_a_function_graphs_inputs_and_output_are_compared(tmp_path: Path) -> None:
    def change(root: ET.Element) -> None:
        [shade] = function_graphs(root, 'shade')
        inputs = one(shade, 'paraminputs')
        inputs[:] = reversed(inputs)
        one(inputs[0], 'type').set('v', '512')
        ET.SubElement(ET.SubElement(inputs[1], 'attributes'), 'label').set('v', 'Across')
        one(shade, 'type').set('v', '1024')

    assert changed(tmp_path, change) == [
        SHADE + ': inputs (x float, k float) -> (k float2, x float)',
        SHADE + ': output float -> float3',
        SHADE + ": input x: label (not set) -> 'Across'",
    ]


def test_the_summary_counts_a_changed_function_once(tmp_path: Path) -> None:
    old, new = package(), package()
    set_constant(function(new, 'shade'), 'const_float1', '0.5', '0.4')
    content = one(new, 'content')
    content.remove(one(content, 'group'))
    assert diff(tmp_path, old, new)[0] == '0 added, 1 removed, 1 changed line(s), 0 node(s) moved'


# ---- graph inputs and presets
def graph_input(root: ET.Element, name: str) -> ET.Element:
    inputs = one(root, 'content/graph/paraminputs')
    return next(i for i in inputs if value(i, 'identifier') == name)


def option(root: ET.Element, name: str) -> ET.Element:
    """An option of the widget of the input `amount`, as min."""
    options = one(graph_input(root, 'amount'), 'defaultWidget/options')
    return one(next(o for o in options if value(o, 'name') == name), 'value')


SETTINGS: dict[str, tuple[Callable[[ET.Element], object], str]] = {
    'label': (lambda r: one(graph_input(r, 'amount'), 'attributes/label').set('v', 'Wear'), "label 'Amount' -> 'Wear'"),
    'description': (
        lambda r: one(graph_input(r, 'amount'), 'attributes/description').set('v', 'x'),
        "description 'How much\\nof it' -> 'x'",
    ),
    'group': (lambda r: one(graph_input(r, 'amount'), 'group').set('v', 'Edges'), "group 'Wear' -> 'Edges'"),
    'widget': (
        lambda r: one(graph_input(r, 'amount'), 'defaultWidget/name').set('v', ''),
        'widget slider -> (not set)',
    ),
    'min': (lambda r: option(r, 'min').set('v', '-1'), 'min 0 -> -1'),
    'max': (lambda r: option(r, 'max').set('v', '2'), 'max 1 -> 2'),
    'step': (lambda r: option(r, 'step').set('v', '0.25'), 'step 0.0500000007 -> 0.25'),
    'clamp': (lambda r: option(r, 'clamp').set('v', 'False'), 'clamp True -> False'),
    'visibleIf': (
        lambda r: one(graph_input(r, 'amount'), 'visibleIf').set('v', 'true'),
        "visibleIf 'input[\"mode\"] == 1' -> 'true'",
    ),
    'type': (lambda r: one(graph_input(r, 'amount'), 'type').set('v', '512'), 'type float -> float2'),
    'type_colour': (lambda r: one(graph_input(r, 'amount'), 'type').set('v', '1'), 'type float -> colour image'),
    'type_grey': (lambda r: one(graph_input(r, 'amount'), 'type').set('v', '2'), 'type float -> grey image'),
    'type_bool': (lambda r: one(graph_input(r, 'amount'), 'type').set('v', '4'), 'type float -> bool'),
    'default': (lambda r: one(graph_input(r, 'amount'), 'defaultValue')[0].set('v', '0.5'), 'default 0.25 -> 0.5'),
}


NAMED = {  # where the setting changed is one of the two
    "label 'Amount' -> 'Wear'": "label 'Wear', group 'Wear'",
    "group 'Wear' -> 'Edges'": "label 'Amount', group 'Edges'",
}


@pytest.mark.parametrize(('change', 'said'), SETTINGS.values(), ids=SETTINGS)
def test_each_setting_of_an_input_shows(tmp_path: Path, change: Callable[[ET.Element], object], said: str) -> None:
    # with the label and the group the user sees, as they are now
    assert changed(tmp_path, change) == [
        '~ graph input amount (%s): %s' % (NAMED.get(said, "label 'Amount', group 'Wear'"), said)
    ]


def test_a_changed_input_labelled_as_its_identifier_and_in_no_group_goes_by_its_identifier(tmp_path: Path) -> None:
    first, second = package(), package()
    for root in (first, second):
        one(graph_input(root, 'amount'), 'attributes/label').set('v', 'amount')
        one(graph_input(root, 'amount'), 'group').set('v', '')
    one(graph_input(second, 'amount'), 'defaultValue')[0].set('v', '0.5')
    assert lines(tmp_path, first, second) == ['~ graph input amount: default 0.25 -> 0.5']


def test_a_dropdowns_choices_show_and_its_copies_of_the_default_do_not(tmp_path: Path) -> None:
    # as Designer's own library stores them: `parameters` starts with the default, and `default` is a copy of it, of
    # another spelling for a vector's (1;1;1 where the default value is 1 1 1)
    def dropdown(default: str, choices: str) -> Callable[[ET.Element], None]:
        def change(root: ET.Element) -> None:
            mode = graph_input(root, 'mode')
            one(mode, 'defaultValue')[0].set('v', default)
            one(mode, 'defaultWidget/name').set('v', 'dropdownlist')
            for name, held in (('default', '%s;%s' % (default, default)), ('parameters', '%s;%s' % (default, choices))):
                stored = ET.SubElement(one(mode, 'defaultWidget/options'), 'option')
                ET.SubElement(stored, 'name').set('v', name)
                ET.SubElement(stored, 'value').set('v', held)

        return change

    first, second = package(), package()
    dropdown('0', '0;DirectX;1;OpenGL')(first)
    dropdown('1', '0;DirectX;1;Blender')(second)
    assert lines(tmp_path, first, second) == [
        '~ graph input mode: default 0 -> 1',
        '~ graph input mode: choices 0;DirectX;1;OpenGL -> 0;DirectX;1;Blender',
    ]


def test_an_input_added_or_gone_shows_with_its_settings(tmp_path: Path) -> None:
    fewer = package()
    inputs = one(fewer, 'content/graph/paraminputs')
    inputs.remove(graph_input(fewer, 'amount'))
    said = (
        "graph input amount: type float, default 0.25, label 'Amount', description 'How much\\nof it', group 'Wear', "
        'visibleIf \'input["mode"] == 1\', widget slider, clamp True, max 1, min 0, step 0.0500000007'
    )
    assert lines(tmp_path, fewer, package()) == ['+ ' + said]
    assert lines(tmp_path, package(), fewer) == ['- ' + said]


def preset(root: ET.Element, label: str) -> ET.Element:
    presets = one(root, 'content/graph/sbspresets')
    return next(p for p in presets if value(p, 'label') == label)


def test_presets_added_gone_and_changed_are_told(tmp_path: Path) -> None:
    def fewer(root: ET.Element) -> None:
        one(root, 'content/graph/sbspresets').remove(preset(root, 'New'))

    def change(root: ET.Element) -> None:
        held = one(preset(root, 'Old "stone"'), 'presetinputs')
        one(held[0], 'paramValue')[0].set('v', '0.5')
        held.remove(held[1])

    without = package()
    fewer(without)
    assert lines(tmp_path, without, package()) == ["+ preset 'New': amount 0.100000001"]
    assert lines(tmp_path, package(), without) == ["- preset 'New': amount 0.100000001"]
    assert changed(tmp_path, change) == [
        """~ preset 'Old "stone"': amount 0.75 -> 0.5""",
        """~ preset 'Old "stone"': mode 0 -> (not set)""",
    ]
