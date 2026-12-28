"""How agents find the functions of Designer's library: describe_node's answer for one and the form search_nodes lists it
in (library_listing.py), on the files of a small library (small_library.py). search_nodes itself is test_search.py's, and
the helpers' lookup of a name test_library_subfolders.py's. The discovery category finds and describes Designer's own
(check_a_library_function_is_found_described_and_refused_as_a_node)."""

import json
from pathlib import Path

import pytest
import small_library

from conftest import fake_bridge, server
from function_compiler import Resource
from library_functions import LibraryText, library_texts
from library_listing import described, signature


@pytest.fixture(scope='module')
def folder(tmp_path_factory: pytest.TempPathFactory) -> str:
    return str(small_library.written_in(tmp_path_factory.mktemp('packages')))


def test_a_library_functions_texts_are_read_apart_from_what_a_formula_needs(folder: str) -> None:
    # its markup taken out, its entities read as the characters they stand for, on one line
    texts = library_texts(folder)
    ball = {'radius': ('Radius', 'Its radius. Default: 1'), 'p_input': ('P', '')}
    assert texts['3d_functions.sbs/shapes/ball'] == LibraryText('Ball', 'A ball of radius < 1', '', False, ball)
    assert texts['functions_hash.sbs/hashed'] == LibraryText('Hashed minus', '', '', True, {})
    assert texts['3d_functions.sbs/moves/scale'] == LibraryText('', '', '', False, {'sdf': ('', '')})
    assert texts['functions.sbs/Math/oneminus'].group == 'Reversal'


SPHERE = Resource({'radius': 'float', 'at': 'float3'}, 'float', (), optional=('radius',))


@pytest.mark.parametrize(
    ('definition', 'function', 'shown'),
    [
        ('maths.sbs/Math/ease', Resource({'x': 'float'}, 'float2', ()), 'ease(x: float) -> float2'),
        ('maths.sbs/time', Resource({}, 'float', ()), 'time() -> float'),
        # one that a call may leave out
        ('3d.sbs/ball', SPHERE, 'ball(radius?: float, at: float3) -> float'),
        # names that no expression can write, and one of the grammar's
        ('3d.sbs/3d_ball', SPHERE, 'library("3d_ball", radius?: float, at: float3) -> float'),
        ('maths.sbs/Random/Uniform_[A,B[', Resource({}, 'float', ()), 'library("Uniform_[A,B[") -> float'),
        ('maths.sbs/clamp', Resource({'x': 'float'}, 'float', ()), 'library("clamp", x: float) -> float'),
        (
            'maths.sbs/odd',
            Resource({}, None, (), unread='it has no output node'),
            "odd: can't be read: it has no output node",
        ),
    ],
)
def test_a_functions_signature_is_the_form_that_calls_it_with_its_types(
    definition: str, function: Resource, shown: str
) -> None:
    assert signature(definition, function) == shown


# by definition, describe_node's lines
DESCRIBED = {
    'functions.sbs/Math/oneminus': """\
function of Designer's library functions.sbs/Math/oneminus "One minus": Gives 1 minus the input
no node: a formula of set_function or set_fx_map calls it, as oneminus(x), or as library("oneminus", x) where the \
package has a function graph of that name
output: float
inputs:
  x                            float "X\"""",
    '3d_functions.sbs/shapes/ball': """\
function of Designer's library 3d_functions.sbs/shapes/ball "Ball": A ball of radius < 1
no node: a formula of set_function or set_fx_map calls it, as ball(radius, p_input), or as library("ball", radius, \
p_input) where the package has a function graph of that name
output: float
inputs:
  radius                       float "Radius", may be left out
      Its radius. Default: 1
  p_input                      float3 "P", may be left out
an input after one left out is given by its name, as p_input=...
when the call leaves out p_input, reads the variable p, which another library function may write
writes the variable v_color, which a library function computed later can read""",
    # hidden, with no description and no input
    'functions_hash.sbs/hashed': """\
function of Designer's library functions_hash.sbs/hashed "Hashed minus" (hidden in the library)
no node: a formula of set_function or set_fx_map calls it, as hashed(), or as library("hashed") where the package has a \
function graph of that name
output: float
inputs: none""",
    # what those it calls do is its own
    '3d_functions.sbs/far': """\
function of Designer's library 3d_functions.sbs/far
no node: a formula of set_function or set_fx_map calls it, as far(), or as library("far") where the package has a \
function graph of that name
output: float
inputs: none
reads Designer's $time
holds a loop
may draw a rand""",
    '3d_functions.sbs/both': """\
function of Designer's library 3d_functions.sbs/both
no node: a formula of set_function or set_fx_map calls it, as both(), or as library("both") where the package has a \
function graph of that name
output: float4
inputs: none
reads the variables v_color and v_id, which another library function may write""",
}


@pytest.mark.parametrize('definition', DESCRIBED)
def test_a_library_function_is_described_from_its_file(folder: str, definition: str) -> None:
    assert described({'library': folder, 'definition': definition, 'users': []}) == DESCRIBED[definition]


def test_describe_node_describes_the_function_that_the_helpers_name(
    folder: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    # with the user's own of that name, which a listing gives as instance:hashed
    read = {'library': folder, 'definition': 'functions_hash.sbs/hashed', 'users': ['pkg:///hashed in /work/mine.sbs']}
    fake_bridge(monkeypatch, lambda code: 'LIBRARY_FUNCTION=%s\n' % json.dumps(read))
    assert server.describe_node('instance:hashed') == (
        DESCRIBED['functions_hash.sbs/hashed']
        + "\nthe user's own pkg:///hashed in /work/mine.sbs has this name too, and isn't the one described here"
    )
    fake_bridge(monkeypatch, lambda code: 'atomic node sbs::compositing::levels\n')
    assert server.describe_node('levels') == 'atomic node sbs::compositing::levels\n'


def test_a_function_that_cant_be_read_is_described_with_the_reason(tmp_path: Path) -> None:
    small_library.write(tmp_path, '3d_functions.sbs', small_library.SOME_UNREAD, {'1': '3d_functions.sbs'})
    assert described({'library': str(tmp_path), 'definition': '3d_functions.sbs/odd', 'users': []}) == (
        "function of Designer's library 3d_functions.sbs/odd\n"
        "it can't be read, so no formula can call it: it names '4096', which this server doesn't know"
    )
