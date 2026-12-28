"""A small library of functions written as Designer's files hold them, for the tests of what reads those files
(test_library_functions.py): the functions, each made of nodes, and what writes them as a package's XML."""

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

from sbs_xml import TYPES, text_at

CODES = {name: code for code, name in TYPES.items()}


@dataclass(eq=False)
class Made:
    """A function's node to write: its definition, its constant, a text, and the node feeding each input."""

    definition: str
    constant: str | None = None
    inputs: dict[str, 'Made'] = field(default_factory=dict)


def node(definition: str, constant: str | None = None, **inputs: Made) -> Made:
    return Made(definition, constant, inputs)


def given_or(name: str, otherwise: Made, getter: str = 'get_float1') -> Made:
    """The input `name`, or `otherwise` when the call leaves it out, as Designer's library writes it."""
    return node('ifelse', condition=node('isdefined', name), ifpath=node(getter, name), elsepath=otherwise)


def _add(parent: ET.Element, path: str, v: str | None = None) -> ET.Element:
    """The new element at the end of `path` in `parent`, with the `v` given; those before it are made when missing."""
    *groups, last = path.split('/')
    for tag in groups:
        found = parent.find(tag)
        parent = found if found is not None else ET.SubElement(parent, tag)
    return ET.SubElement(parent, last, {} if v is None else {'v': v})


def function(path: str, inputs: dict[str, str], type_: str, result: Made | None) -> tuple[str, ET.Element]:
    """The function at `path` in its file, its groups first, as a .sbs holds it. A type is its name, or a .sbs' number for
    one that TYPES lacks. Without a `result`, it has no output node."""
    element = ET.Element('function')
    _add(element, 'identifier', path.rpartition('/')[2])
    _add(element, 'type', CODES.get(type_, type_))
    for name, input_type in inputs.items():
        given = _add(element, 'paraminputs/paraminput')
        _add(given, 'identifier', name)
        _add(given, 'type', CODES.get(input_type, input_type))
    ids: dict[Made, str] = {}

    def add(made: Made) -> str:
        if made not in ids:
            ids[made] = str(100 + len(ids))
            held = _add(element, 'paramValue/dynamicValue/paramNodes/paramNode')
            _add(held, 'uid', ids[made])
            _add(held, 'function', made.definition)
            if made.constant is not None:
                _add(held, 'funcDatas/funcData/constantValue/constantValueString', made.constant)
            for name, source in made.inputs.items():
                link = _add(held, 'connections/connection')
                _add(link, 'identifier', name)
                _add(link, 'connRef', add(source))
        return ids[made]

    if result:
        _add(element, 'paramValue/dynamicValue/rootnode', add(result))
    return path, element


def with_texts(
    made: tuple[str, ET.Element],
    label: str,
    description: str,
    group: str = '',
    hidden: bool = False,
    **inputs: tuple[str, str],
) -> tuple[str, ET.Element]:
    """The function `made` with its label, its description and its group, and the label and the description of some of its
    `inputs`, as a .sbs holds them."""
    _, element = made
    given = {text_at(i, 'identifier'): i for i in element.iterfind('paraminputs/paraminput')}
    for of, texts in ((element, (label, description)), *((given[name], texts) for name, texts in inputs.items())):
        _add(of, 'attributes/label', texts[0])
        _add(of, 'attributes/description', texts[1])
    if group:
        _add(element, 'attributes/tags', group)
    if hidden:
        _add(element, 'attributes/hideInLibrary', '1')
    return made


def write(folder: Path, file: str, functions: list[tuple[str, ET.Element]], uses: dict[str, str]) -> None:
    """Writes the package `file` with `functions`, using the packages `uses`, by the number each call gives."""
    package = ET.Element('package')
    for uid, name in uses.items():
        used = _add(package, 'dependencies/dependency')
        _add(used, 'filename', '?himself' if name == file else 'sbs://' + name)
        _add(used, 'uid', uid)
    content = _add(package, 'content')
    for path, element in functions:
        parent = content
        for name in path.split('/')[:-1]:
            group = _add(parent, 'group')
            _add(group, 'identifier', name)
            parent = _add(group, 'content')
        parent.append(element)
    ET.ElementTree(package).write(folder / file)


def p_or() -> Made:
    return given_or('p_input', node('get_float3', 'p'), 'get_float3')


GET_SDF = node('get_float1', 'sdf')
MATHS = [
    with_texts(
        function(
            'Math/oneminus', {'x': 'float'}, 'float', node('sub', a=node('const_float1'), b=node('get_float1', 'x'))
        ),
        'One minus',
        'Gives 1 minus the input',
        'Reversal',
        x=('X', ''),
    ),
    function('Random/noisy', {}, 'float', node('rand', a=node('const_float1'))),
    function('time', {}, 'float', node('get_float1', '$time')),
]
HASHES = [with_texts(function('hashed', {}, 'float', node('const_float1')), 'Hashed minus', '', hidden=True)]
SHAPES = [
    # it writes v_color once it has read its shape
    function(
        'coloured',
        {'shape': 'float'},
        'float',
        node(
            'sequence',
            seqin=(shape := node('get_float1', 'shape')),
            seqlast=node('sequence', seqin=node('set', 'v_color', value=node('const_float4')), seqlast=shape),
        ),
    ),
    with_texts(
        function(
            'shapes/ball',
            {'radius': 'float', 'p_input': 'float3'},
            'float',
            node(
                'instance',
                'pkg:///coloured?dependency=1',
                shape=node('sub', a=node('dot', a=p_or(), b=p_or()), b=given_or('radius', node('const_float1'))),
            ),
        ),
        'Ball',
        'A <b>ball</b>\n of radius &lt; 1',
        radius=('Radius', 'Its radius.<br><br><i>Default: 1</i>'),
        p_input=('P', ''),
    ),
    # it reads the variable whatever p_input is, as the ball it calls is given none
    function('shapes/cone', {'p_input': 'float3'}, 'float', node('instance', 'pkg:///shapes/ball?dependency=1')),
    function(
        'moves/twist',
        {'sdf': 'float', 'p_input': 'float3'},
        'float',
        node(
            'sequence',
            seqin=node('set', 'p', value=p_or()),
            seqlast=node(
                'sequence',
                seqin=GET_SDF,
                seqlast=node('sequence', seqin=node('set', 'p', value=p_or()), seqlast=GET_SDF),
            ),
        ),
    ),
    function(
        'moves/scale',
        {'sdf': 'float'},
        'float',
        node('sequence', seqin=node('set', 'p', value=node('get_float3', 'p')), seqlast=GET_SDF),
    ),
    # it moves the ball itself, so it reads no variable of its caller's
    function(
        'moves/placed',
        {'p_input': 'float3'},
        'float',
        node(
            'instance',
            'pkg:///moves/twist?dependency=1',
            sdf=node('instance', 'pkg:///shapes/ball?dependency=1'),
            p_input=node('get_float3', 'p_input'),
        ),
    ),
    function('colour', {}, 'float4', node('get_float4', 'v_color')),
    # a variable of a default of its own: what nothing writes is no 0
    function(
        'tinted',
        {},
        'float4',
        node(
            'ifelse',
            condition=node('isdefined', 'v_tint'),
            ifpath=node('get_float4', 'v_tint'),
            elsepath=node('const_float4'),
        ),
    ),
    function('both', {}, 'float4', node('add', b=node('get_float4', 'v_id'), a=node('get_float4', 'v_color'))),
    function('far', {}, 'float', node('instance', 'pkg:///deep/looped?dependency=3')),
]
# used by the shapes, and not among the files a formula calls
VIEWER = [
    function(
        'deep/looped',
        {},
        'float',
        node(
            'while',
            init=node('const_float1'),
            cond=node('const_bool'),
            loop=node(
                'add',
                a=node('instance', 'pkg:///Random/noisy?dependency=2'),
                b=node('instance', 'pkg:///time?dependency=2'),
            ),
        ),
    ),
]


# two that can be read, and those that can't, each for a reason of its own; the last calls a file that isn't there
SOME_UNREAD = [
    function('fine', {}, 'float', node('const_float1')),
    function('good', {}, 'float', node('instance', 'pkg:///fine?dependency=1')),
    function('odd', {}, '4096', node('const_float1')),
    function('odd_input', {'x': '4096'}, 'float', node('const_float1')),
    function('headless', {}, 'float', None),
    function('calls_odd', {}, 'float', node('instance', 'pkg:///odd?dependency=1')),
    function('calls_gone', {}, 'float', node('instance', 'pkg:///deep/looped?dependency=9')),
]


def written_in(folder: Path) -> Path:
    """`folder`, holding the library's three files that a formula calls, and one that these use."""
    write(folder, 'functions.sbs', MATHS, {'2': 'functions.sbs'})
    write(folder, 'functions_hash.sbs', HASHES, {})
    write(folder, '3d_functions.sbs', SHAPES, {'1': '3d_functions.sbs', '3': '3d_viewer.sbs'})
    write(folder, '3d_viewer.sbs', VIEWER, {'2': 'functions.sbs'})
    return folder
