"""undo_edits (server_tools/undo.py): the server's memory of the undo steps of this session's calls (core.py,
_with_undo, STEPS), the job the tool sends, run here against Designer's history faked (history_fakes.py), and the
tool's text for each outcome. The undo itself (designer_rollback.undo_session): test_rollback.py."""

import ast
import contextlib
import contextvars
import inspect
import io
import os
import re
import sys
from collections.abc import Callable
from types import ModuleType

import pytest
from docs_text import flat
from history_fakes import E0, E1, E2, E3, LISTED, OTHER, READ, Designer, full, modules
from mcp.client import Client
from selftest_fakes import fresh
from test_guide_codes import Agent, said

import project_constants
from conftest import fake_bridge, patch_server, server, with_client
from project_constants import Json, Reply, ScriptRequest
from server_tools import core
from server_tools.core import SessionStep


@pytest.fixture
def steps() -> list[SessionStep]:
    """The server's memory of its calls' steps, empty: a session just started (conftest.py, fresh_session)."""
    return core.STEPS


def _remember(steps: list[SessionStep], edits: list[str], reads: tuple[str, ...] = ()) -> None:
    """The memory holding `edits` and `reads`, as calls of this session made them."""
    steps.extend([SessionStep(name, True) for name in edits] + [SessionStep(name, False) for name in reads])


@pytest.fixture
def jobs(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The code each call sends to Designer, run here as the plugin runs a job (a trace function set, its output the
    reply's) against the fake PySide6 of history_fakes.py, on the Designer the test made last."""
    for name, module in modules().items():
        monkeypatch.setitem(sys.modules, name, module)
    codes: list[str] = []

    def send(request: ScriptRequest, wait: float, port: int | None = None) -> Reply:  # the tools here send scripts
        code = request['code']
        codes.append(code)
        out = io.StringIO()
        previous = sys.gettrace()
        sys.settrace(lambda frame, event, arg: None)
        try:
            with contextlib.redirect_stdout(out):
                exec(compile(code, '<job>', 'exec'), {'__file__': '<job>'})
        finally:
            sys.settrace(previous)
        return {'ok': True, 'output': out.getvalue(), 'error': ''}

    patch_server(monkeypatch, '_send', send)
    return codes


@pytest.fixture
def invisible(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The tag's invisible form, which its constants allow (project_constants.py): characters repr escapes. The
    constants are switched here, where the names are made and read, in the self-test's common loaded afresh too.
    Returns the batch category's checks, loaded so, for their pattern of a step (said_step)."""
    batch_checks = fresh('batch.checks')
    for module in (project_constants, sys.modules['test_all_tools.common']):
        monkeypatch.setitem(vars(module), 'TAG_PREFIX', '')
        monkeypatch.setitem(vars(module), 'TAG_ALPHABET', '\u200b\u200c\u200d\u2060')
        monkeypatch.setitem(vars(module), 'TAG_LENGTH', 16)
    return batch_checks


Names = tuple[str, str, str]  # two of the session's steps, oldest first, and another session's


@pytest.fixture(params=['plain', 'invisible'])
def names(request: pytest.FixtureRequest) -> Names:
    """Steps' names, plain, or with tags of the invisible form (`invisible`): the replies must name them as they are,
    in the steps undone, a refusal's others and a stop midway (REVIEW.md SRV-272)."""
    if request.param == 'plain':
        return E1, E2, OTHER
    request.getfixturevalue('invisible')
    first, second, other = ('Claude: %s' % label + project_constants.new_tag() for label in ('a', 'b', 'c'))
    return first, second, other


def _error(call: Callable[[], object]) -> str:
    """The text of the ToolError `call` raises."""
    with pytest.raises(server.ToolError) as raised:
        call()
    return str(raised.value)


# --- the server's memory


def test_each_wrapped_call_adds_its_steps_name_in_order(steps: list[SessionStep]) -> None:
    codes = [server._with_undo('pass', 'Claude: a'), server._with_undo('pass', 'Claude: b', edit=False)]
    assert [step.edit for step in steps] == [True, False]
    for step, label, code in zip(steps, ['Claude: a', 'Claude: b'], codes, strict=True):
        assert step.name.startswith(label + server.TAG_PREFIX)
        assert '\n_step = %r\n' % step.name in code  # the name the call's undo step is opened with


@pytest.mark.parametrize(
    ('tool', 'args', 'label', 'edit'),
    [
        ('apply_edits', {'ops': [{'op': 'move', 'node': '1', 'position': [0, 0]}]}, 'Claude: apply 1 edits', True),
        ('create_graph', {'name': 'g'}, 'Claude: create graph g', True),
        ('execute_designer_code', {'code': 'pass'}, 'Claude: code', True),
        # the reads: their step, a temporary node added and removed or a value set and put back, changes nothing
        ('preview_node', {'node_id': '1'}, 'Claude: preview node', False),
        ('node_stats', {'node_id': '1'}, 'Claude: node stats', False),
        ('check_tiling', {'node_id': '1'}, 'Claude: check tiling', False),
        # its temporary package and node, and the library package it opens (REVIEW.md SRV-265)
        ('describe_node', {'definition': 'blend'}, 'Claude: describe node', False),
        # the library package they open, for a graph of Designer's library
        ('describe_graph', {'graph': 'bevel'}, 'Claude: describe graph', False),
        ('describe_graph', {'graph': 'bevel', 'node_id': '1'}, 'Claude: describe graph', False),
        ('list_graph_inputs', {'graph': 'bevel'}, 'Claude: list graph inputs', False),
        ('sweep_param', {'node_id': '1', 'param': 'x', 'values': [1]}, 'Claude: sweep x', False),
    ],
)
def test_each_tools_step_is_remembered_a_reads_as_not_counted(
    steps: list[SessionStep], sent: list[str], tool: str, args: dict[str, Json], label: str, edit: bool
) -> None:
    with contextlib.suppress(server.ToolError):  # a read finds no image in the empty reply
        getattr(server, tool)(**args)
    [step] = steps
    assert step.name.startswith(label + server.TAG_PREFIX) and step.edit is edit


def test_search_nodes_library_scan_is_remembered_as_a_read(
    steps: list[SessionStep], monkeypatch: pytest.MonkeyPatch, tmp_path: os.PathLike[str]
) -> None:
    # with no graph in the editor, its temporary package made steps of Designer's own (REVIEW.md SRV-265's pattern)
    patch_server(monkeypatch, '_LIBRARY_CACHE', {})  # a server's first search scans the library
    os.mkdir(os.path.join(tmp_path, 'packages'))  # Designer's library, empty
    fake_bridge(monkeypatch, lambda code: 'RESOURCES_DIR=%s\n' % tmp_path)
    server.search_nodes('levels')
    [step] = steps
    assert step.name.startswith('Claude: search nodes' + server.TAG_PREFIX) and not step.edit


READ_FAILED = 'Traceback (most recent call last):\n  File "<x>", line 1, in <module>\nRuntimeError: no such node'


def _failing(monkeypatch: pytest.MonkeyPatch, state: str) -> None:
    """Every call fails with READ_FAILED, its rollback saying `state`, as the code _with_undo sends prints it."""
    failed: Reply = {'ok': False, 'output': '\n%s%s\n' % (server.ROLLBACK_LINE, state), 'error': READ_FAILED}
    patch_server(monkeypatch, '_send', lambda request, wait, port=None: failed)


@pytest.mark.parametrize(
    ('tool', 'args', 'says'),
    [
        ('preview_node', {'node_id': '1'}, 'READ_UNDONE'),  # the reads
        ('node_stats', {'node_id': '1'}, 'READ_UNDONE'),
        ('sweep_param', {'node_id': '1', 'param': 'x', 'values': [1]}, 'READ_UNDONE'),
        ('apply_edits', {'ops': [{'op': 'move', 'node': '1', 'position': [0, 0]}]}, 'UNDONE'),  # an edit
    ],
)
def test_a_reads_failure_says_only_its_own_step_was_taken_back(
    steps: list[SessionStep], monkeypatch: pytest.MonkeyPatch, tool: str, args: dict[str, Json], says: str
) -> None:
    # REVIEW.md SRV-268: a read's failure said its edits were taken back, and its package might show as modified
    _failing(monkeypatch, 'undone')
    said = _error(lambda: getattr(server, tool)(**args))
    assert said == 'RuntimeError: no such node. ' + getattr(server, says)


@pytest.mark.parametrize('tool', ['describe_node', 'search_nodes', 'describe_graph', 'list_graph_inputs'])
def test_a_read_in_a_package_of_its_own_fails_with_its_error_alone(
    steps: list[SessionStep], monkeypatch: pytest.MonkeyPatch, tool: str
) -> None:
    # a refused describe_node said that "the package it worked in may still show as modified": it works in one it makes
    # and unloads, never in the user's. describe_graph and list_graph_inputs only open a package of the library
    patch_server(monkeypatch, '_LIBRARY_CACHE', {})
    _failing(monkeypatch, 'undone')
    assert _error(lambda: getattr(server, tool)('nope')) == 'RuntimeError: no such node'
    assert steps == []  # its step, taken back, is forgotten all the same


@pytest.mark.parametrize(('state', 'kept'), [('undone', False), ("not ours: 'Add Atomic Node'", True)])
def test_a_failed_calls_step_its_rollback_took_back_is_forgotten(
    steps: list[SessionStep], monkeypatch: pytest.MonkeyPatch, state: str, kept: bool
) -> None:
    # REVIEW.md SRV-269: rolled back, it was kept, and once 25 steps were listed it counted as maybe older
    _failing(monkeypatch, state)
    with pytest.raises(server.ToolError):
        server.apply_edits([{'op': 'move', 'node': '1', 'position': [0, 0]}])
    assert len(steps) == int(kept)


def test_a_script_runs_step_is_remembered_as_an_edit(
    steps: list[SessionStep], sent: list[str], tmp_path: os.PathLike[str]
) -> None:
    script = os.path.join(tmp_path, 'edit.py')
    with open(script, 'w', encoding='utf-8') as f:
        f.write('pass\n')
    server.run_designer_script(script)
    assert [(step.name.startswith('Claude: edit.py' + server.TAG_PREFIX), step.edit) for step in steps] == [
        (True, True)
    ]


def test_a_failed_calls_step_its_rollback_left_stays_for_undo_edits(
    steps: list[SessionStep], monkeypatch: pytest.MonkeyPatch, jobs: list[str]
) -> None:
    # its error says what stays and that undo_edits takes it back (designer_helpers/batch.py, the KEPT line)
    run_here = server._send  # the job run here (the `jobs` fixture)
    _failing(monkeypatch, "not ours: '%s'" % OTHER)
    with pytest.raises(server.ToolError):
        server.apply_edits([{'op': 'move', 'node': '1', 'position': [0, 0]}])
    [step] = steps
    assert step.edit
    designer = Designer([OTHER, step.name])
    patch_server(monkeypatch, '_send', run_here)
    _error(server.undo_edits)  # names the step on top
    text = server.undo_edits(include_others=True)
    assert "'%s'" % step.name in text and designer.steps == [] and steps == [step._replace(undone=True)]


# --- the tool's text for each outcome, the job run against Designer's history faked


def _in_quotes(name: str, mark: str = '') -> str:
    return "'%s'%s" % (name, mark)


def _yours(name: str) -> str:
    """The caller's own edit, as a refusal names it."""
    return _in_quotes(name, server.MARK_OWN)


def _theirs(name: str) -> str:
    """Another agent's edit, as the agent that asks is told of it."""
    return _in_quotes(name, server.MARK_AGENT)


USERS = "'%s'%s" % (OTHER, server.MARK_OTHER)  # a step of the user's, as a refusal names it


def _refused(*steps: str, note: str = '') -> str:
    """undo_edits' refusal of a plan of these steps, each as it names it. The count it gives is of the session's edits
    among them, and it ends with what a subagent does (REVIEW.md SRV-343)."""
    edits = [step for step in steps if not step.endswith(server.MARK_OTHER)]
    call = (server.MAIN_SESSION if len(edits) == len(steps) else server.ASK_THE_USER) % len(edits)
    return str(server.WOULD_UNDO % ', '.join(steps) + call + note + server.SUBAGENT)


def test_the_sessions_last_calls_are_undone_newest_first_and_named(steps: list[SessionStep], jobs: list[str]) -> None:
    _remember(steps, [E1, E2, E3])
    designer = Designer([E3, E2, E1, OTHER])
    text = server.undo_edits(count=3)
    assert text == "Undid 3 steps, newest first: '%s', '%s', '%s'. %s" % (E3, E2, E1, server.ON_REDO)
    assert designer.steps == [OTHER] and steps == [SessionStep(name, True, True) for name in (E1, E2, E3)]


def test_a_reads_step_is_undone_along_and_marked(steps: list[SessionStep], jobs: list[str]) -> None:
    _remember(steps, [E1], (READ,))
    designer = Designer([READ, E1])
    text = server.undo_edits()
    assert text == "Undid 2 steps, newest first: '%s'%s, '%s'. %s" % (READ, server.MARK_READ, E1, server.ON_REDO)
    assert designer.steps == [] and steps == [SessionStep(E1, True, True), SessionStep(READ, False, True)]


def test_a_step_that_isnt_the_sessions_on_top_is_named_and_nothing_undone(
    steps: list[SessionStep], jobs: list[str], names: Names
) -> None:
    first, _, other = names
    _remember(steps, [first])
    designer = Designer([other, first])
    assert _error(server.undo_edits) == _refused(_in_quotes(other, server.MARK_OTHER), _yours(first))
    assert designer.steps == [other, first] and designer.invoked == [] and len(steps) == 1


def test_with_include_others_the_step_on_top_is_undone_too_and_marked(
    steps: list[SessionStep], jobs: list[str], names: Names
) -> None:
    first, _, other = names
    _remember(steps, [first])
    designer = Designer([other, first])
    _error(server.undo_edits)
    text = server.undo_edits(include_others=True)
    assert text == "Undid 2 steps, newest first: '%s'%s, '%s'. %s" % (other, server.MARK_OTHER, first, server.ON_REDO)
    assert designer.steps == [] and steps == [SessionStep(first, True, True)]


def test_calls_asked_for_beyond_the_listed_steps_are_refused(steps: list[SessionStep], jobs: list[str]) -> None:
    _remember(steps, [E1, E2])
    designer = Designer([*full(E2), E1])
    assert _error(lambda: server.undo_edits(count=2, include_others=True)) == server.BEYOND % (LISTED, 1, 2)
    assert designer.invoked == [] and len(steps) == 2


def test_a_count_above_the_sessions_steps_listed_undoes_those_listed_and_says_so(
    steps: list[SessionStep], jobs: list[str]
) -> None:
    _remember(steps, [E0, E1])
    designer = Designer([E1, OTHER])
    text = server.undo_edits(count=3)
    assert text == "Undid 1 step, newest first: '%s'. %s %s" % (E1, server.ON_REDO, server.FEWER % (1, 3))
    assert designer.steps == [OTHER] and steps == [SessionStep(E1, True, True)]  # E0, not listed, is dropped


def test_with_none_of_the_sessions_calls_listed_nothing_is_undone(steps: list[SessionStep], jobs: list[str]) -> None:
    _remember(steps, [E1])
    designer = Designer([OTHER])
    assert _error(server.undo_edits) == server.NO_STEPS
    assert designer.invoked == [] and steps == []  # E1, not listed, is dropped


def test_the_description_gives_the_steps_the_undo_list_shows() -> None:
    # Designer's dropdown lists the newest LISTED steps (designer_rollback.py; the batch category's designer facts)
    assert 'the newest %d steps the Undo list shows' % LISTED in (inspect.getdoc(server.undo_edits) or '')


def test_with_the_dropdown_full_a_call_with_no_step_is_dropped_and_the_rest_undone(
    steps: list[SessionStep], jobs: list[str]
) -> None:
    # REVIEW.md SRV-266: E2 failed and was rolled back; it was refused as maybe older than the steps listed
    _remember(steps, [E1, E2, E3])
    designer = Designer(full(E3, E1))
    text = server.undo_edits(count=3)
    assert text == "Undid 2 steps, newest first: '%s', '%s'. %s %s" % (E3, E1, server.ON_REDO, server.FEWER % (2, 3))
    assert designer.undone == [E1, E3] and steps == [SessionStep(E1, True, True), SessionStep(E3, True, True)]


def test_a_step_undone_then_redone_counts_again_unmarked(steps: list[SessionStep], jobs: list[str]) -> None:
    # a step undone is kept, and counts as the session's again once a Redo lists it (the user, 2026-11-25)
    _remember(steps, [E1, E2])
    designer = Designer([E2, E1])
    server.undo_edits()
    designer.steps.insert(0, designer.undone.pop(0))  # a Redo from code
    text = server.undo_edits(count=2)
    assert text == "Undid 2 steps, newest first: '%s', '%s'. %s" % (E2, E1, server.ON_REDO)
    assert designer.steps == [] and steps == [SessionStep(E1, True, True), SessionStep(E2, True, True)]


def test_steps_undone_by_two_calls_then_redone_both_count_again(steps: list[SessionStep], jobs: list[str]) -> None:
    # a step undone isn't said gone while it is off the Undo list: it may be on the Redo list (the user, 2026-11-25)
    _remember(steps, [E1, E2])
    designer = Designer([E2, E1])
    server.undo_edits()
    server.undo_edits()
    for _ in range(2):  # two Redos from code
        designer.steps.insert(0, designer.undone.pop(0))
    text = server.undo_edits(count=2)
    assert text == "Undid 2 steps, newest first: '%s', '%s'. %s" % (E2, E1, server.ON_REDO)


def test_a_step_undone_that_never_comes_back_is_never_counted(steps: list[SessionStep], jobs: list[str]) -> None:
    # a change after the undo clears the Redo list: the step undone is nowhere, and stays in the memory, marked
    _remember(steps, [E1, E2])
    designer = Designer([E2, E1])
    server.undo_edits()
    designer.undone.clear()
    designer.steps.insert(0, E3)
    _remember(steps, [E3])
    text = server.undo_edits(count=3)
    assert text == "Undid 2 steps, newest first: '%s', '%s'. %s %s" % (E3, E1, server.ON_REDO, server.FEWER % (2, 3))
    assert SessionStep(E2, True, True) in steps


def test_with_the_dropdown_full_the_sessions_steps_all_undone_are_never_older_than_it(
    steps: list[SessionStep], jobs: list[str]
) -> None:
    # steps undone sit on the Redo list, not below the Undo list's: no BEYOND refusal (the user, 2026-11-25)
    _remember(steps, [E1, E2])
    designer = Designer([E2, E1, *full()])
    server.undo_edits(count=2)
    assert _error(server.undo_edits) == server.NO_STEPS
    assert designer.invoked == ['undo()'] * 2 and len(steps) == 2


# Designer's own steps of set_link_display's reload, as the Undo dropdown names them (REVIEW.md SRV-265; the
# link_display category's undo_edits check)
RELOADED = ['Open Package(s)', 'Unknown', 'Unreference package', 'Unset User Package']


@pytest.mark.parametrize('reloaded', [True, False])
def test_a_refusal_names_the_steps_of_a_reload_as_designers_own(
    steps: list[SessionStep], jobs: list[str], monkeypatch: pytest.MonkeyPatch, reloaded: bool
) -> None:
    # only once set_link_display has reloaded a package this session: the user's steps may have those names too
    monkeypatch.setitem(server._session, 'package_reloaded', reloaded)
    _remember(steps, [E1])
    Designer([*RELOADED, OTHER, E1])  # a step of another name too, which the note leaves out (REVIEW.md TST-879)
    others = [_in_quotes(name, server.MARK_OTHER) for name in [*RELOADED, OTHER]]
    note = ' ' + server.RELOAD_STEPS_NOTE % ', '.join("'%s'" % name for name in RELOADED) if reloaded else ''
    assert _error(server.undo_edits) == _refused(*others, _yours(E1), note=note)


def test_a_reads_rollback_text_claims_nothing_of_what_its_step_held() -> None:
    # REVIEW.md SRV-270: a sweep's step holds values set on the user's node, and a temporary output node is added to
    # the user's graph, either of which can leave its package marked modified
    assert 'made for itself' not in server.READ_UNDONE and 'may still show as modified' in server.READ_UNDONE


def test_with_the_tags_invisible_form_the_reply_names_each_step_as_it_is(
    steps: list[SessionStep], jobs: list[str], invisible: ModuleType
) -> None:
    # REVIEW.md SRV-271: a reply quoting names with repr showed escapes, and the live checks' pattern of a step
    # (SAID_STEP, batch/checks.py) found none
    server._with_undo('pass', 'Claude: apply 1 edits')
    server._with_undo('pass', 'Claude: preview node', edit=False)
    [edit, read] = [step.name for step in steps]
    Designer([OTHER, read, edit])
    refused = _error(server.undo_edits)
    text = server.undo_edits(include_others=True)
    for reply in (refused, text):
        assert '\\u' not in reply, reply
    assert re.findall(invisible.said_step() + invisible.READ_MARK, text) == [
        ('Claude: preview node', invisible.READ_SAID),
        ('Claude: apply 1 edits', ''),
    ]


def test_the_reload_note_says_the_steps_are_most_likely_its_own_and_where_its_save_stays() -> None:
    # REVIEW.md SRV-267: the flag holds for the session and the names are Designer's generic ones, so a step of the
    # user's can match; and the reload saved the package, which an undo in Designer leaves in the file
    assert 'most likely' in server.RELOAD_STEPS_NOTE and "not the user's" not in server.RELOAD_STEPS_NOTE
    described = flat(inspect.getdoc(server.set_link_display) or '')
    assert 'the file keeps what it saved, the edits made before it included' in described


def test_set_link_displays_reload_is_remembered(sent: list[str]) -> None:
    server._reload_package_file('/nowhere/g.sbs')
    assert server._session['package_reloaded'] and len(sent) == 2  # the unload, then the load


def test_a_session_with_no_call_wrapped_sends_nothing(steps: list[SessionStep], jobs: list[str]) -> None:
    # after a reconnect: a new server, its memory empty
    assert _error(server.undo_edits) == server.NO_STEPS and jobs == []


@pytest.mark.parametrize('count', [0, -1])
def test_a_count_below_1_is_refused(steps: list[SessionStep], jobs: list[str], count: int) -> None:
    _remember(steps, [E1])
    assert _error(lambda: server.undo_edits(count=count)) == 'count is 1 or more, not %d' % count and jobs == []


def test_a_step_not_landing_midway_stops_and_says_what_was_undone(
    steps: list[SessionStep], jobs: list[str], names: Names
) -> None:
    first, second, _ = names
    _remember(steps, [first, second])
    designer = Designer([second, first], landing=1)
    said = _error(lambda: server.undo_edits(count=2))
    assert said == "Undid 1 of the 2 steps, newest first: '%s'. %s Then %s" % (
        second,
        server.ON_REDO,
        server.STEP_NOT_LANDED % ("'%s'" % first, 'after %g s' % server.ROLLBACK_LIMIT_S),
    )
    # it may still land
    assert designer.invoked == ['undo()'] * 2 and steps == [SessionStep(first, True), SessionStep(second, True, True)]


def test_a_step_made_on_top_midway_stops_the_undo_and_is_named(
    steps: list[SessionStep], jobs: list[str], names: Names
) -> None:
    # the step on top is named as undo_steps' "not ours" gives it (designer_rollback.py)
    first, second, other = names
    _remember(steps, [first, second])
    designer = Designer([second, first])

    def undo() -> None:
        designer.undo_sent()
        if not designer.undone:  # a step made as the first undo lands, on top once it has
            designer.steps.insert(1, other)

    designer.manager.slots['undo()'] = undo
    said = _error(lambda: server.undo_edits(count=2))
    assert said == "Undid 1 of the 2 steps, newest first: '%s'. %s Then %s" % (
        second,
        server.ON_REDO,
        server.STEP_NOT_ON_TOP % ("'%s'" % other, "'%s'" % first),
    )
    assert designer.steps == [other, first]


def test_an_undo_that_cant_be_sent_says_so(steps: list[SessionStep], jobs: list[str]) -> None:
    _remember(steps, [E1])
    designer = Designer([E1])
    designer.manager.slots['undo()'] = lambda: False  # Qt says the slot wasn't called
    said = _error(server.undo_edits)
    assert said == 'Nothing undone: ' + server.STEP_FAILED % ("'%s'" % E1, "Designer's undo() slot wasn't called")
    assert designer.steps == [E1] and len(steps) == 1


def test_without_designers_history_nothing_is_undone_and_it_says_why(steps: list[SessionStep], jobs: list[str]) -> None:
    _remember(steps, [E1])
    designer = Designer([E1])
    designer.buttons.pop()
    assert _error(server.undo_edits) == server.NO_HISTORY % "no Undo and Redo dropdowns of Designer's history found"
    assert designer.steps == [E1] and len(steps) == 1


def test_the_job_undoes_untraced(steps: list[SessionStep], jobs: list[str]) -> None:
    # as the rollback does: no abort of the plugin's (a cancel, a timeout) stops it between an undo sent and its landing
    _remember(steps, [E1])
    designer = Designer([E1])
    traces: list[object] = []

    def undo() -> None:
        traces.append(sys.gettrace())
        designer.undo_sent()

    designer.manager.slots['undo()'] = undo
    server.undo_edits()
    assert traces == [None] and designer.undone == [E1]


# --- several agents of one session, each with the codes of its own reading of the guide (test_guide_codes.py, Agent)


class Work:
    """Designer's history as the agents' calls make it: the step of each call wrapped in one goes on top, and a job of
    undo_edits runs on it (the `jobs` fixture)."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.designer = Designer([])
        # what a call that lands between an undo's start and its job sends, once
        self.landing: Callable[[], str] | None = None
        self.run = server._send
        patch_server(monkeypatch, '_send', self.send)

    def send(self, request: ScriptRequest, wait: float, port: int | None = None) -> Reply:
        step = re.search(r'(?m)^_step = (.+)$', request['code'])
        if step is None:
            landing, self.landing = self.landing, None
            if landing:
                lands: ScriptRequest = {
                    'code': contextvars.Context().run(landing),
                    'path': None,
                }  # no agent this test has
                self.send(lands, wait)
            reply: Reply = self.run(request, wait, port)
            return reply
        self.designer.steps.insert(0, ast.literal_eval(step.group(1)))
        return {'ok': True, 'output': '', 'error': ''}

    async def edit(self, agent: Agent) -> str:
        """An edit of the agent's: its step's name."""
        assert not (await agent.call('create_graph', {'name': 'g'})).is_error
        return self.designer.steps[0]

    async def look(self, agent: Agent) -> str:
        """A read of the agent's that makes a step: the step's name."""
        await agent.call('preview_node', {'node_id': '1', 'graph': 'g'})  # an error, as no image came
        return self.designer.steps[0]

    async def undo(self, agent: Agent, **arguments: Json) -> str:
        """What undo_edits says to the agent. Undoing nothing, it left the history as it was and sent no undo."""
        steps, sent = [*self.designer.steps], len(self.designer.invoked)
        answer = said(await agent.call('undo_edits', arguments))
        if 'Nothing undone' in answer:
            assert self.designer.steps == steps and len(self.designer.invoked) == sent
        return answer


@pytest.fixture
def work(monkeypatch: pytest.MonkeyPatch, jobs: list[str]) -> Work:
    return Work(monkeypatch)


def _undid(*steps: str) -> str:
    """undo_edits' reply for these steps undone, each as it names it."""
    return 'Undid %d step%s, newest first: %s. %s' % (
        len(steps),
        's' * (len(steps) > 1),
        ', '.join(steps),
        server.ON_REDO,
    )


def test_an_agent_takes_back_its_own_newest_steps_alone(work: Work) -> None:
    async def job(client: Client) -> None:
        one, other = await Agent.of(client, 2)
        ones = await work.edit(one)
        first, second, third = [await work.edit(other) for _ in range(3)]
        assert await work.undo(other) == _undid(_in_quotes(third))
        refused = await work.undo(other, count=5)
        assert _refused(_yours(second), _yours(first), _theirs(ones)) in refused, 'the other agent made one of them'
        assert await work.undo(other, count=2) == _undid(_in_quotes(second), _in_quotes(first))
        assert _refused(_theirs(ones)) in await work.undo(other), 'it has none left'
        assert await work.undo(one) == _undid(_in_quotes(ones)) and work.designer.steps == []
        assert server.NO_STEPS in await work.undo(one)

    with_client(job)


def test_an_agent_alone_takes_back_its_steps_and_the_users_once_they_are_named(work: Work) -> None:
    async def job(client: Client) -> None:
        [agent] = await Agent.of(client, 1)
        first, second = await work.edit(agent), await work.edit(agent)
        work.designer.steps[:0] = [OTHER, OTHER]  # two of the user's steps, which Designer names alike
        refused = await work.undo(agent, count=2)
        assert _refused(USERS, USERS, _yours(second), _yours(first)) in refused
        undone = await work.undo(agent, count=2, include_others=True)
        assert undone == _undid(USERS, USERS, _in_quotes(second), _in_quotes(first))

    with_client(job)


def test_another_agents_step_on_top_or_between_is_named_and_nothing_undone(work: Work) -> None:
    async def job(client: Client) -> None:
        one, other = await Agent.of(client, 2)
        await work.edit(one)
        theirs = await work.edit(other)
        assert _refused(_theirs(theirs)) in await work.undo(one)
        newest = await work.edit(one)
        assert _refused(_yours(newest), _theirs(theirs)) in await work.undo(one, count=2), 'between its own'
        assert await work.undo(one) == _undid(_in_quotes(newest)), 'nothing on top of this one'

    with_client(job)


def test_include_others_takes_back_only_the_beginning_of_what_the_last_refusal_named(work: Work) -> None:
    # REVIEW.md SRV-334: a step made after the refusal was undone too, and its agent never learned it
    async def job(client: Client) -> None:
        one, other = await Agent.of(client, 2)
        mine, theirs = await work.edit(one), _theirs(await work.edit(other))
        assert _refused(theirs) in await work.undo(one, include_others=True), 'with no refusal before it'
        since = _theirs(await work.edit(other))
        assert _refused(since) in await work.undo(one, include_others=True), 'another came on top'
        both = await work.undo(one, count=2, include_others=True)
        assert _refused(since, theirs) in both, 'more than was named'
        assert await work.undo(one, include_others=True) == _undid(since), 'fewer'
        assert _refused(theirs, _yours(mine)) in await work.undo(one, count=2, include_others=True)
        assert await work.undo(one, count=2, include_others=True) == _undid(theirs, _in_quotes(mine))

    with_client(job)


def test_include_others_leaves_the_callers_own_step_that_no_refusal_named(work: Work) -> None:
    # REVIEW.md SRV-339: the user took the subagent's step back first, and the main session's own went instead
    async def job(client: Client) -> None:
        main, one = await Agent.of(client, 2)
        mains, ones = await work.edit(main), await work.edit(one)
        assert _refused(_theirs(ones)) in await work.undo(main)
        work.designer.steps.remove(ones)
        assert _refused(_yours(mains)) in await work.undo(main, include_others=True)
        assert work.designer.steps == [mains]

    with_client(job)


def test_the_steps_of_two_agents_in_turn_go_newest_first_down_to_the_count(work: Work) -> None:
    # REVIEW.md SRV-338: the main session had subagents build, has made no edit, and the user wants some of it undone
    async def job(client: Client) -> None:
        main, one, other = await Agent.of(client, 3)
        made = [await work.edit(agent) for agent in (one, other, one, other)]
        named = [_theirs(name) for name in made[::-1]]
        assert _refused(*named[:3]) in await work.undo(main, count=3)
        assert await work.undo(main, count=2, include_others=True) == _undid(*named[:2])
        assert _refused(*named[2:]) in await work.undo(main, count=5)
        everything = await work.undo(main, count=5, include_others=True)
        assert everything == _undid(*named[2:]) + ' ' + server.FEWER % (2, 5)

    with_client(job)


def test_a_refusal_counts_for_the_next_call_alone(work: Work) -> None:
    # Designer names the user's steps alike: one made later would pass for the one the user agreed to
    async def job(client: Client) -> None:
        [agent] = await Agent.of(client, 1)
        mine = await work.edit(agent)
        work.designer.steps.insert(0, OTHER)
        assert _refused(USERS, _yours(mine)) in await work.undo(agent)
        assert 'Undid 2 steps' in await work.undo(agent, include_others=True)
        work.designer.steps[:] = [OTHER, mine]  # a Redo, then a step of the user's of the same name
        assert _refused(USERS, _yours(mine)) in await work.undo(agent, include_others=True)

    with_client(job)


def test_what_one_agent_was_refused_over_opens_nothing_to_another(work: Work) -> None:
    async def job(client: Client) -> None:
        one, other, third = await Agent.of(client, 3)
        thirds = _theirs(await work.edit(third))
        assert _refused(thirds) in await work.undo(one)
        assert _refused(thirds) in await work.undo(other, include_others=True)

    with_client(job)


def test_a_call_that_lands_as_the_undo_is_asked_for_is_never_taken_back_unnamed(work: Work) -> None:
    # REVIEW.md SRV-335: the job isn't given its step, which came after the undo's call started
    async def job(client: Client) -> None:
        [agent] = await Agent.of(client, 1)
        mine = await work.edit(agent)
        work.landing = lambda: server._with_undo('pass', 'Claude: preview node', edit=False)
        assert _refused(_yours(mine)) in said(await agent.call('undo_edits')), 'over a read, the steps it would undo'
        read = _in_quotes(work.designer.steps[0], server.MARK_READ)
        assert await work.undo(agent) == _undid(read, _in_quotes(mine)), 'the same call again'
        mine = await work.edit(agent)
        work.landing = lambda: server._with_undo('pass', 'Claude: another agent')
        refused = said(await agent.call('undo_edits'))
        assert _refused(_theirs(work.designer.steps[0]), _yours(mine)) in refused

    with_client(job)


def test_each_refusal_says_what_its_case_needs() -> None:
    # the server can't tell a subagent from the main session
    assert 'ask the user whether' in server.ASK_THE_USER and 'If they agree, undo_edits(' in server.ASK_THE_USER
    assert server.MAIN_SESSION.startswith('The main session may') and 'user' not in server.MAIN_SESSION
    assert server.SUBAGENT == ' A subagent stops, and reports the steps to the agent that started it.'
    assert 'tell the user, or as a subagent the agent that started you' in server.NO_STEPS
    assert 'or you read the guide again without your last_code' in server.NO_GRAPH


def test_a_read_is_never_in_the_way_whichever_agent_made_it(work: Work) -> None:
    async def job(client: Client) -> None:
        one, other = await Agent.of(client, 2)
        mine = await work.edit(one)
        looked = [await work.look(other), await work.look(one)]
        reads = [_in_quotes(name, server.MARK_READ) for name in looked[::-1]]
        assert await work.undo(one) == _undid(*reads, _in_quotes(mine)) and work.designer.steps == []

    with_client(job)


def test_a_step_undone_through_another_agents_counts_again_for_its_own_once_redone(work: Work) -> None:
    async def job(client: Client) -> None:
        one, other = await Agent.of(client, 2)
        await work.edit(one)
        theirs = await work.edit(other)
        await work.undo(one, count=2)
        assert 'Undid 2 steps' in await work.undo(one, count=2, include_others=True)
        assert server.NO_STEPS in await work.undo(other)
        work.designer.undone.pop(0)
        work.designer.steps[:] = [theirs]  # two Redos from code, but for the step below
        assert await work.undo(other) == _undid(_in_quotes(theirs))

    with_client(job)


def test_an_agent_known_by_its_last_code_takes_back_the_steps_it_made_before(work: Work) -> None:
    async def job(client: Client) -> None:
        [agent] = await Agent.of(client, 1)
        before = await work.edit(agent)
        await agent.read(last_code=agent.last)
        after = await work.edit(agent)
        assert await work.undo(agent, count=2) == _undid(_in_quotes(after), _in_quotes(before))

    with_client(job)


def test_an_agent_that_reads_again_without_its_last_code_counts_as_another(work: Work) -> None:
    async def job(client: Client) -> None:
        [agent] = await Agent.of(client, 1)
        before = await work.edit(agent)
        await agent.read()
        assert _refused(_theirs(before)) in await work.undo(agent)
        after = await work.edit(agent)
        assert _refused(_yours(after), _theirs(before)) in await work.undo(agent, count=2)
        assert await work.undo(agent) == _undid(_in_quotes(after)) and work.designer.steps == [before]

    with_client(job)


def test_a_step_another_agents_failed_call_took_back_is_in_no_ones_way(
    work: Work, steps: list[SessionStep], monkeypatch: pytest.MonkeyPatch
) -> None:
    async def job(client: Client) -> None:
        one, other = await Agent.of(client, 2)
        mine = await work.edit(one)
        with monkeypatch.context() as failing:
            _failing(failing, 'undone')
            assert (await other.call('create_graph', {'name': 'g'})).is_error
        assert [step.name for step in steps] == [mine]
        assert _refused(_theirs(mine)) in await work.undo(other)
        assert await work.undo(one) == _undid(_in_quotes(mine))

    with_client(job)


def test_an_undo_forgets_no_call_of_another_agent_that_hasnt_run_yet(work: Work, steps: list[SessionStep]) -> None:
    # sent while the undo ran, or waiting in Designer's queue: its step isn't in the history yet
    async def job(client: Client) -> None:
        one, other = await Agent.of(client, 2)
        mine, newest = await work.edit(one), await work.edit(one)
        looked, theirs = await work.look(other), await work.edit(other)
        work.designer.steps[:] = [newest, mine]
        assert await work.undo(one) == _undid(_in_quotes(newest))
        work.designer.steps[:] = [looked, mine]
        assert await work.undo(one) == _undid(_in_quotes(looked, server.MARK_READ), _in_quotes(mine))
        work.designer.steps[:] = [theirs]
        assert await work.undo(other) == _undid(_in_quotes(theirs))

    with_client(job)


def test_no_step_is_lost_that_another_agents_call_adds_as_the_memory_changes(
    steps: list[SessionStep], jobs: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    # two agents' calls run in two threads, and the undo writes the memory anew from what it holds. REVIEW.md TST-1208: no
    # thread and no wait
    landed = SessionStep('Claude: another agent', True)

    class Lock:
        """The memory's lock, held just before by another agent's call: its step is there once the lock is taken."""

        def __enter__(self) -> None:
            steps.append(landed)

        def __exit__(self, *raised: object) -> None:
            pass

    patch_server(monkeypatch, 'STEPS_LOCK', Lock())
    _remember(steps, [E1])
    Designer([E1])
    server.undo_edits()
    assert steps == [SessionStep(E1, True, True), landed]
    _failing(monkeypatch, 'undone')
    _error(lambda: server.create_graph('g'))
    assert steps == [SessionStep(E1, True, True)] + [landed] * 3, 'its own step was added, then dropped, under the lock'
