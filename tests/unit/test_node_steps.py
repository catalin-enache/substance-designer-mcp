"""node_stats' `steps` (ROADMAP item 146): the two jobs, the refusals and the result's text (server_tools/function_steps.py
and measure.py), the bridge faked; and the helpers' reads (designer_helpers/function_steps.py) with Designer faked. The
nodes compiled are test_function_steps's, and the values Designer computes the measure category's (measure/steps.py)."""

import ast
import json
import os
import types
from typing import cast
from unittest import mock

import numpy as np
import numpy.typing as npt
import pytest
from aborts import at_each_event
from mcp.server.mcpserver.exceptions import ToolError
from test_function_changes import built_from, compiled, held, holding
from test_put_backs import FILES, Graph, Node
from test_server import _described
from test_set_function import TYPES

from conftest import fake_bridge, server, undone
from function_compiler import Node as FunctionNode, Steps, compile_steps
from function_shown import LOST_CALL, Held
from server_tools import core
from server_tools.functions import _Target
from server_tools.measure import _Layout

type Reads = list[npt.NDArray[np.float32]]  # each read's pixels, (H, W, 4)
type Sent = tuple[str | None, _Target, list[FunctionNode], list[int], str]  # dump_steps' arguments


class Faked:
    """The bridge answering steps_target with `target`, and dump_steps with `reads`, written where the server looks for
    them, or with the error `failed`, if given. `asked` holds what each steps_target was given, and `sent` what each
    dump_steps was."""

    def __init__(
        self, monkeypatch: pytest.MonkeyPatch, folders: list[str], target: _Target, reads: Reads, failed: str = ''
    ) -> None:
        self.asked: list[tuple[str | None, str]] = []
        self.sent: list[tuple[str | None, _Target, Steps]] = []

        def bridge(code: str) -> str:
            last = code.rstrip().splitlines()[-1]
            if last.startswith('steps_target'):
                self.asked.append(cast(tuple[str | None, str], ast.literal_eval(last.removeprefix('steps_target'))))
                return 'FUNCTION_TARGET=%s\n' % json.dumps(target)
            call = undone(code).rstrip().splitlines()[-1].removeprefix('dump_steps')
            graph, sent, nodes, outputs, folder = cast(Sent, ast.literal_eval(call))
            assert folder == folders[-1] and "'Claude: node stats" in code
            self.sent.append((graph, sent, {'nodes': nodes, 'reads': outputs, 'steps': []}))
            if failed:
                return '--- ERROR ---\nTraceback\nRuntimeError: %s\n' % failed
            for k, pixels in enumerate(reads):
                with open(os.path.join(folder, '%d.raw' % k), 'wb') as f:
                    f.write(pixels.tobytes())
            return ''.join('STEPS=%s\n' % json.dumps(layout(pixels)) for pixels in reads)

        fake_bridge(monkeypatch, bridge)


def layout(pixels: npt.NDArray[np.float32]) -> _Layout:
    h, w, _ = pixels.shape
    return {'width': w, 'height': h, 'pitch': w * 16, 'bpp': 16, 'format': 'RGBA32F'}


TEXT = """\
k: const = float(3)
a = $pos.x * k
far = a > 0.5
n = int(a * 100) * 16777217
p = float2(a, 0.25)
q = float3(p, a) * a
q * float(n) + (p.x if far else 0.0)"""


def image(*pixels: tuple[float, float, float, float]) -> npt.NDArray[np.float32]:
    """A read, one row of `pixels`."""
    return np.array([pixels], np.float32)


READS = [
    image((0.5, 0, 0, 0), (np.nextafter(np.float32(0.5), np.float32(0)), 1, 16777216, 0)),
    image((-0.25, 0.25, 0, 0), (1e-7, 0.25, 0, 0)),
    image((np.inf, 1, 2, 0), (3, 1, 2, 0)),
]


@pytest.mark.filterwarnings('ignore:invalid value encountered:RuntimeWarning')  # the std of an infinite pixel
def test_each_steps_figures_and_points(monkeypatch: pytest.MonkeyPatch, temp_folders: list[str]) -> None:
    fake = Faked(monkeypatch, temp_folders, holding(built_from(TEXT)), READS)
    names = ['a', 'far', 'n', 'p', 'q', 'a']
    said = server.node_stats('7', graph='G', steps=names, points=[[1, 0], [0, 0], [2, 0]])
    assert said.splitlines() == [
        '7 pixelprocessor: 2x1, steps of its function: a (float), far (bool), n (int), p (float2), q (float3)',
        'a: min 0.49999997  max 0.5  mean 0.5000  std 0.0000',
        'far: min false  max true  mean 0.5000  std 0.5000',
        # an int goes through a 32-bit float, exact below 16777216 only
        'n: min 0  max about 16777216  mean 8388608.0000  std 8388608.0000',
        'p.x: min -0.25  max 1e-07  mean -0.1250  std 0.1250',
        'p.y: min 0.25  max 0.25  mean 0.2500  std 0.0000',
        'q.x: min 3.0  max inf  mean inf  std nan',
        'q.y: min 1.0  max 1.0  mean 1.0000  std 0.0000',
        'q.z: min 2.0  max 2.0  mean 2.0000  std 0.0000',
        'pixel (1,0): a=0.49999997, far=true, n=about 16777216, p.x=1e-07, p.y=0.25, q.x=3.0, q.y=1.0, q.z=2.0',
        'pixel (0,0): a=0.5, far=false, n=0, p.x=-0.25, p.y=0.25, q.x=inf, q.y=1.0, q.z=2.0',
        'pixel (2,0): outside the 2x1 image',
    ]
    # the text compiled for the steps, and the target sent back whole, so that dump_steps sees a change made meanwhile
    want = compile_steps(TEXT, names, TYPES, {})
    [(graph, target, sent)] = fake.sent
    assert fake.asked == [('G', '7')] and graph == 'G' and target == holding(built_from(TEXT))
    assert (sent['nodes'], sent['reads']) == (want['nodes'], want['reads'])
    # a read, which undo_edits passes over, and its files gone
    assert not core.STEPS[-1].edit and not os.path.exists(temp_folders[-1])


def test_a_rand_the_function_may_not_compute_is_said(monkeypatch: pytest.MonkeyPatch, temp_folders: list[str]) -> None:
    text = 'd = rand(1); n = float2(rand(2), rand(3)); m = d if $pos.x > 0.5 else n.y; m + 0'
    Faked(monkeypatch, temp_folders, holding(built_from(text)), [image((k, k + 5, 0, 0)) for k in range(4)])
    # at any pixel: one was wrong where the function does compute it (REVIEW.md SRV-474)
    drawn = "the values of d, n.x and n.y may not be the function's own: a `rand` in each may draw another number here"
    lines = server.node_stats('7', steps=['d', 'm', 'n'], region=[0, 0, 1, 1], points=[[0, 0]]).splitlines()
    assert lines[1:3] == [drawn, 'region [0, 0, 1, 1] (1x1 px)']
    # each number from the read that holds it, those read apart after the rest
    assert lines[-1] == 'pixel (0,0): d=1.0, m=0.0, n.x=2.0, n.y=3.0'


def test_a_step_split_between_reads_is_said_in_its_order(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str]
) -> None:
    text = 'n = float3(rand(1), rand(2), rand(3)); float4(n.x, n.z, n.x, 1)'
    Faked(monkeypatch, temp_folders, holding(built_from(text)), [image((5, 6, 0, 0)), image((7, 0, 0, 0))])
    lines = server.node_stats('7', steps=['n'], points=[[0, 0]]).splitlines()
    assert lines[1].startswith('the values of n.y may not be') and lines[-1] == 'pixel (0,0): n.x=5.0, n.y=7.0, n.z=6.0'


def test_a_grey_nodes_steps_are_read_as_a_colour_ones(monkeypatch: pytest.MonkeyPatch, temp_folders: list[str]) -> None:
    # the alpha too: every read computes it, and nothing tried showed a grey node leaving it out (REVIEW.md TST-1501)
    text = 'c = float4(rand(1), rand(1), rand(1), rand(1)); c'
    for colorswitch in (False, True):
        target: _Target = {**holding(built_from(text)), 'colorswitch': colorswitch}
        fake = Faked(monkeypatch, temp_folders, target, [image((1, 2, 3, 0))])
        said = server.node_stats('7', steps=['c'])
        assert len(fake.sent[0][2]['reads']) == 1 and 'may not be' not in said, colorswitch


def test_the_parameter_says_when_in_a_pass_a_value_is_taken() -> None:
    # a body may give a name several values: without this, an agent blames the wrong line (REVIEW.md SRV-479)
    assert 'as that pass ends' in _described('node_stats', 'steps')


def test_steps_at_passes_are_named_with_them(monkeypatch: pytest.MonkeyPatch, temp_folders: list[str]) -> None:
    text = 'x = 0.0\nfor i in range(3):\n    t = $pos * float(i)\n    x = x + t.x\nx'
    Faked(monkeypatch, temp_folders, holding(built_from(text)), [image((0.5, 1, 1.5, 0))])
    said = server.node_stats('7', steps=['t@2', 'x@ 1'], points=[[0, 0]]).splitlines()
    assert said[0] == '7 pixelprocessor: 1x1, steps of its function: t@2 (float2), x@1 (float)'
    assert said[1].startswith('t@2.x: min 0.5  max 0.5') and said[-1] == 'pixel (0,0): t@2.x=0.5, t@2.y=1.0, x@1=1.5'


def test_a_region_restricts_the_figures_of_the_steps(monkeypatch: pytest.MonkeyPatch, temp_folders: list[str]) -> None:
    pixels = image((0.5, 3, 0, 0), (0.25, 7, 0, 0))
    Faked(monkeypatch, temp_folders, holding(built_from(TEXT)), [pixels])
    said = server.node_stats('7', steps=['a', 'n'], region=[0, 0, 1, 1], points=[[1, 0]]).splitlines()
    assert said[1:] == [
        'region [0, 0, 1, 1] (1x1 px)',
        'a: min 0.5  max 0.5  mean 0.5000  std 0.0000',
        'n: min 3  max 3  mean 3.0000  std 0.0000',
        'pixel (1,0): a=0.25, n=7',
    ]


def test_an_int_is_said_to_be_rounded_only_where_a_float_may_have_rounded_it(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str]
) -> None:
    pixels = image((16777215, 0, 0, 0), (16777216, 0, 0, 0), (-16777216, 0, 0, 0), (-5, 0, 0, 0))
    Faked(monkeypatch, temp_folders, holding(built_from('n = int($pos.x * 9)\nfloat(n)')), [pixels])
    points = [[x, 0] for x in range(4)]
    assert [line.split('=')[1] for line in server.node_stats('7', steps=['n'], points=points).splitlines()[2:]] == [
        '16777215',
        'about 16777216',
        'about -16777216',
        '-5',
    ]


def test_an_empty_list_of_steps_is_none(monkeypatch: pytest.MonkeyPatch) -> None:
    said: list[str] = []

    def bridge(code: str) -> str:
        said.append(undone(code).rstrip().splitlines()[-1])
        return ''

    fake_bridge(monkeypatch, bridge)
    with pytest.raises(ToolError, match='no pixel data'):
        server.node_stats('7', steps=[])
    assert said[0].startswith('dump_node_pixels(')


LOST: FunctionNode = {
    'definition': 'instance',
    'type': 'float',
    'constant': None,
    'inputs': {},
}  # its function graph is gone
NOW = 'node 7 has no named steps now: '


@pytest.mark.parametrize(
    ('function', 'name', 'message'),
    [
        (None, 'a', 'node 7 has no function yet'),
        (
            {'function': None, 'ids': ['10'], 'why': 'it has no output node'},
            'a',
            'node 7 has no function to read steps of: it has no output node',
        ),
        (held(compiled(TEXT), None), 'a', 'node 7 has no named steps: it keeps no text, as one made by hand'),
        (
            held(compiled('$pos.x'), TEXT),
            'a',
            NOW + 'its nodes are no longer those its text gives, as after a change by hand',
        ),
        (held(compiled(TEXT), TEXT + ' + gone'), 'a', NOW + 'its text no longer compiles: line 7, column'),
        (
            held({**compiled('$pos.x'), 'nodes': [*compiled('$pos.x')['nodes'], LOST]}, TEXT),
            'a',
            NOW + 'its text no longer gives its nodes: ' + LOST_CALL,
        ),
        (built_from(TEXT), 'b', 'node 7: the function has no step `b`; its steps are k, a, far, n, p and q.'),
    ],
)
def test_a_function_without_the_step_is_refused(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str], function: Held | None, name: str, message: str
) -> None:
    fake = Faked(monkeypatch, temp_folders, holding(function), [])
    with pytest.raises(ToolError) as e:
        server.node_stats('7', steps=[name])
    assert message in str(e.value) and not fake.sent


def test_steps_with_an_output_or_a_node_to_compare_are_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_bridge(monkeypatch, lambda code: pytest.fail('a job ran'))
    with pytest.raises(ToolError, match=r'^Give steps or output, not both'):
        server.node_stats('7', steps=['a'], output='unique_filter_output')
    with pytest.raises(ToolError, match=r'^Give steps or against, not both'):
        server.node_stats('7', steps=['a'], against='8')


def test_a_read_that_fails_gives_its_error_and_leaves_no_file(
    monkeypatch: pytest.MonkeyPatch, temp_folders: list[str]
) -> None:
    failed = 'node 7 changed as node_stats read its function: call it again'
    Faked(monkeypatch, temp_folders, holding(built_from(TEXT)), [], failed)
    with pytest.raises(ToolError, match=failed):
        server.node_stats('7', steps=['a'])
    assert not os.path.exists(temp_folders[-1])


# --- the helpers ------------------------------------------------------------------------------------------------------


def steps_faked(h: types.ModuleType) -> Graph:
    """Fakes what dump_steps calls in the helpers `h`, but for the nodes it adds and deletes. Returns the graph, which
    holds the node `theirs`."""
    graph = Graph()
    vars(graph)['getPackage'] = mock.MagicMock()

    def new_like(g: Graph, node: Node) -> Node:
        copy = g.newNode('sbs::compositing::pixelprocessor')
        vars(copy)['setPropertyValue'] = mock.MagicMock()
        return copy

    vars(h).update(
        _new_like=new_like,
        _graph_to_edit=lambda identifier, why: graph,
        _target_of=lambda g, node, parameter, held: (graph.nodes['theirs'], None, {'node': 'theirs'}),
        refuse_a_copy=mock.MagicMock(),
    )
    for name in ('_copy_parameters', '_same', '_made_absolute', '_make_value', '_copy_inputs', '_new_function_graph'):
        vars(h)[name] = mock.MagicMock()
    vars(h)['_build_nodes'] = lambda fg, nodes, places, functions, built: built.extend(['one', 'other'])
    vars(h)['_package_functions'] = mock.MagicMock()
    return graph


def test_an_abort_anywhere_in_a_read_of_steps_leaves_no_copy_in_the_graph(faked_helpers: types.ModuleType) -> None:
    h = faked_helpers
    graph = steps_faked(h)
    read = vars(h)['_write_pixels'] = mock.MagicMock(return_value={})

    def run() -> None:
        h.dump_steps('G', {'node': 'theirs'}, [], [0, 1], '/out')

    for where in at_each_event(run, FILES, fresh=graph.reset):
        assert list(graph.nodes) == ['theirs'], where
    assert [call.args[1] for call in read.call_args_list[-2:]] == [
        os.path.join('/out', name) for name in ('0.raw', '1.raw')
    ]


@pytest.mark.parametrize('late', [0, 1], ids=['given at once', 'given by the second compute'])
def test_a_read_of_steps_computes_once_its_copy_feeds_an_output(faked_helpers: types.ModuleType, late: int) -> None:
    # The copy feeds nothing, so a compute before that may not give its image, and one took about 1.1 s in a graph with an
    # output node (REVIEW.md HLP-463). A compute after it may give none: then a second one (HLP-100).
    h = faked_helpers
    graph = steps_faked(h)
    computed: list[int] = []  # how many nodes each compute found: theirs, the copy, and its output
    vars(graph)['compute'] = lambda: computed.append(len(graph.nodes))
    vars(h)['_texture'] = lambda node, read: 'its texture' if computed.count(3) > late else None
    vars(h)['_write_pixels'] = mock.MagicMock(return_value={})
    h.dump_steps('G', {'node': 'theirs'}, [], [0], '/out')
    assert computed == [3] * (late + 1) and list(graph.nodes) == ['theirs']


@pytest.mark.parametrize(('feeding', 'computes'), [(True, [2]), (False, [1, 2])], ids=['an output node', 'nothing'])
def test_another_read_computes_the_graph_as_it_is_first(
    faked_helpers: types.ModuleType, feeding: bool, computes: list[int]
) -> None:
    # a node that feeds an output node gives its image so, and no node is added to the user's graph
    graph = Graph()
    if feeding:
        graph.nodes['output'] = Node('output', graph)
    computed: list[int] = []  # how many nodes each compute found
    vars(graph)['compute'] = lambda: computed.append(len(graph.nodes))
    read = mock.MagicMock()
    faked_helpers._with_node_texture(graph, graph.nodes['theirs'], None, read)
    assert computed == computes and graph.added == len(computes) - 1 and read.call_count == 1


def test_a_compute_that_fails_names_the_node_asked_for(faked_helpers: types.ModuleType) -> None:
    # the copy's own identifier names no node of the graph once the call ends (REVIEW.md HLP-461)
    h = faked_helpers
    graph = steps_faked(h)
    vars(h)['_texture'] = lambda node, read: None
    with pytest.raises(
        RuntimeError, match=r'^the copy of node theirs produced no texture \(are its inputs connected\?\)$'
    ):
        h.dump_steps('G', {'node': 'theirs'}, [], [0], '/out')
    assert list(graph.nodes) == ['theirs']


def test_steps_of_a_node_no_copy_can_be_made_of_are_refused_as_a_copy_is(faked_helpers: types.ModuleType) -> None:
    h, graph = faked_helpers, Graph()
    vars(h).update(
        _graph_to_edit=lambda identifier, why: graph,
        _target_of=lambda g, node, parameter, held: (graph.nodes['theirs'], None, {'node': 'theirs'}),
        _definition_id=lambda node: 'sbs::compositing::pixelprocessor',
        _with_a_lost_call=lambda node: ['$outputsize'],
    )
    with pytest.raises(
        RuntimeError, match=r"^node 'theirs' has a function on \$outputsize calling a function graph that"
    ):
        h.dump_steps('G', {'node': 'theirs'}, [], [0], '/out')
    assert graph.added == 0


def test_steps_of_a_function_changed_since_it_was_read_are_not_computed(faked_helpers: types.ModuleType) -> None:
    h, graph = faked_helpers, Graph()
    vars(h).update(
        _graph_to_edit=lambda identifier, why: graph,
        _target_of=lambda g, node, parameter, held: (None, None, {'node': 'theirs', 'held': 'another'}),
    )
    with pytest.raises(RuntimeError, match='node theirs changed as node_stats read its function: call it again'):
        h.dump_steps('G', {'node': 'theirs', 'held': 'one'}, [], [0], '/out')
    assert graph.added == 0
