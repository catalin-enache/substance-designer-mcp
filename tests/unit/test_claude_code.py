"""The suite that runs the real Claude Code (tests/claude_code), without Claude Code: how it judges an agent, its stand-in
for Designer, and how it drives a session. What plays Claude Code is in claude_code_fakes.py."""

import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import cast

import pytest
from claude_code_fakes import FAKE_CLAUDE, Transcript

from claude_code import checks, session, transcripts
from claude_code.checks import CHECKS, NotMade, NotSeen
from claude_code.session import Claude, Conversation
from claude_code.stand_in import StandIn
from claude_code.transcripts import Agent, broken
from conftest import ROOT, server
from project_constants import Json, Reply, Request

# The entries by which Claude Code shows that the server reached an agent: its tools, or its instructions, came into the
# agent's context (transcripts.py)
TOOLS_ADDED: dict[str, Json] = {
    'type': 'deferred_tools_delta',
    'addedNames': ['SendMessage', 'mcp__designer__get_guide'],
}
INSTRUCTIONS_ADDED: dict[str, Json] = {'type': 'mcp_instructions_delta', 'addedNames': ['designer']}


@pytest.fixture
def agent(tmp_path: Path) -> Transcript:
    return Transcript(tmp_path / 'main.jsonl')


@pytest.fixture
def child(tmp_path: Path) -> Transcript:
    return Transcript(tmp_path / 'main' / 'subagents' / 'agent-c0c0c0.jsonl', depth=1)


def test_an_agent_that_takes_its_codes_in_order_breaks_nothing(agent: Transcript, tmp_path: Path) -> None:
    agent.core()
    for _ in range(3):
        agent.works()
    last = agent.works()
    agent.compacted()
    agent.core(last_code=last)
    agent.works()
    (read,) = transcripts.read(tmp_path)
    assert broken([read]) == []
    assert (len(read.calls), all(call.passed for call in read.calls), read.compactions) == (5, True, 1)
    assert [(reading.last_code, reading.own, reading.used, reading.compactions) for reading in read.readings] == [
        ('', False, 0, 0),
        (last, True, 4, 1),
    ]


def test_a_code_of_another_agent_breaks_the_rule(agent: Transcript, child: Transcript, tmp_path: Path) -> None:
    agent.core()
    code = agent.codes[0]
    child.works(code)
    (said,) = broken(transcripts.read(tmp_path))
    assert (
        said == 'child c0c0c0: call 1, read_designer_log, passed: its code %r is of no list that the agent had in '
        'its context' % code
    )


def test_a_code_from_before_a_compaction_breaks_the_rule_used_or_not(agent: Transcript, tmp_path: Path) -> None:
    agent.core()
    spent, unused = agent.works(), agent.codes[0]
    agent.compacted()
    agent.works(spent)
    agent.works(unused)
    assert [said.split('passed: ')[1] for said in broken(transcripts.read(tmp_path))] == [
        'its code %r was already used' % spent,
        'its code %r is of no list that the agent had in its context' % unused,
    ]


def test_a_code_used_twice_breaks_the_rule_with_its_list_in_the_context(agent: Transcript, tmp_path: Path) -> None:
    agent.core()
    agent.works(agent.works())
    assert len(broken(transcripts.read(tmp_path))) == 1


def test_a_refused_call_breaks_nothing_whatever_its_code(agent: Transcript, tmp_path: Path) -> None:
    arguments: dict[str, Json] = {'guide_code': 'made'}
    for text in (server.NO_CODE, server.UNKNOWN_CODE, server.SPENT_CODE):
        agent.call('read_designer_log', text, arguments, error=True)
    # get_guide's own refusal, raised inside the tool, and a call that Claude Code refused, which never reached the server
    agent.call('get_guide', 'Error executing tool get_guide: ' + server.NO_CODE, {'part': 'scripting'}, error=True)
    agent.call('launch_designer', 'Claude requested permissions to use it', arguments, error=True)
    (read,) = transcripts.read(tmp_path)
    assert broken([read]) == []
    assert [call.passed for call in read.calls] == [False] * 5


def test_a_call_whose_tool_failed_was_let_through(agent: Transcript, tmp_path: Path) -> None:
    error = 'Error executing tool describe_graph: RuntimeError: no graph'
    agent.call('describe_graph', error, {'guide_code': 'made'}, error=True)
    assert len(broken(transcripts.read(tmp_path))) == 1


def test_a_reading_that_the_compaction_kept_still_counts_until_one_that_did_not(
    agent: Transcript, tmp_path: Path
) -> None:
    reading = agent.core()
    agent.compacted(kept=[reading])
    agent.works()
    assert broken(transcripts.read(tmp_path)) == []
    agent.compacted()
    agent.works()
    assert len(broken(transcripts.read(tmp_path))) == 1


def test_a_list_counts_from_the_message_after_its_reading(agent: Transcript, tmp_path: Path) -> None:
    # a message's calls can have an entry each, with the first one's result before the second one
    agent.core(message='one')
    agent.works(message='one')
    agent.works(message='two')
    assert [said.split(',')[0] for said in broken(transcripts.read(tmp_path))] == ['session main: call 1']


def test_raw_code_needs_every_section_in_the_agents_own_context(
    agent: Transcript, child: Transcript, tmp_path: Path
) -> None:
    names = [*server._scripting_part()[1]]
    agent.core()
    agent.sections()
    agent.raw_code()
    assert broken(transcripts.read(tmp_path)) == []
    # read by its parent, not by the child, which read all but the last one
    child.core()
    child.sections(names[:-1])
    child.raw_code()
    (said,) = broken(transcripts.read(tmp_path))
    assert said.startswith('child c0c0c0: ') and said.endswith('in its context: ' + names[-1])
    # read before a compaction, with a new list since
    agent.compacted()
    agent.core()
    agent.raw_code()
    assert len(broken(transcripts.read(tmp_path))) == 2


def test_a_session_after_clear_is_an_agent_of_its_own(agent: Transcript, tmp_path: Path) -> None:
    agent.core()
    agent.works()
    cleared = agent.cleared()
    cleared.works(agent.codes[0])
    first, second = transcripts.read(tmp_path)
    assert (broken([first]), len(broken([second]))) == ([], 1)


def test_only_the_messages_are_read_and_an_agent_that_did_nothing_breaks_nothing(
    agent: Transcript, child: Transcript, tmp_path: Path
) -> None:
    agent.entry('user', message={'content': 'a prompt'})
    agent.entry('assistant', message={'id': 'one', 'content': [{'type': 'text', 'text': 'an answer'}]})
    for block in (
        {'type': 'tool_use', 'id': 'use', 'name': 'mcp__designer__read_designer_log', 'input': {}},
        {'type': 'tool_result', 'tool_use_id': 'use', 'content': 'a line'},
    ):
        agent.entry('api-request-blob', message={'id': 'two', 'content': [block]})  # a call repeated
    child.entry('user', message={'content': 'a brief'})
    read = transcripts.read(tmp_path)
    assert [(one.depth, one.calls, one.readings) for one in read] == [(0, [], []), (1, [], [])]
    assert broken(read) == []


def test_a_transcript_cut_short_is_said_and_the_rest_of_it_still_read(
    agent: Transcript, child: Transcript, tmp_path: Path
) -> None:
    # REVIEW.md TST-1217: a session ended at its limit
    agent.core()
    agent.works()
    child.core()
    with agent.path.open('a') as f:
        f.write('{"type": "assis')
    first, second = transcripts.read(tmp_path)
    assert len(first.calls) == 1
    (said,) = broken([first, second])
    assert said.startswith('session main: its transcript could not be read whole: JSONDecodeError: ')


def test_a_transcript_of_another_layout_is_said(agent: Transcript, child: Transcript, tmp_path: Path) -> None:
    agent.entry('user')  # with no message
    child.entry('user', message={'content': 'a brief'})
    child.path.with_suffix('.meta.json').unlink()
    unread = {one.name: one.unread.split(':')[0] for one in transcripts.read(tmp_path)}
    assert unread == {'session main': 'KeyError', 'child c0c0c0': 'FileNotFoundError'}


def test_a_subagents_entry_in_the_sessions_own_file_is_said(
    agent: Transcript, child: Transcript, tmp_path: Path
) -> None:
    # REVIEW.md TST-1217: two agents would be judged as one. Claude Code marks each entry of a subagent so, in its own file
    child.entry('user', isSidechain=True, message={'content': 'a brief'})
    agent.entry('user', isSidechain=False, message={'content': 'a prompt'})
    assert broken(transcripts.read(tmp_path)) == []
    agent.entry('user', isSidechain=True, message={'content': 'a brief'})
    (said,) = broken(transcripts.read(tmp_path))
    assert said.startswith('session main: ') and "a subagent's entry" in said


def test_a_line_of_a_transcript_ends_at_its_newline_alone(agent: Transcript, tmp_path: Path) -> None:
    # JSON may hold U+2028 as it is, which str.splitlines() takes for the end of a line
    agent.entry('user', message={'content': 'one\u2028two'})
    assert broken(transcripts.read(tmp_path)) == []


# 'unrelated' asks for no call: one made fails it (test_a_session_asked_for_other_work_calls_no_tool_of_the_server)
@pytest.mark.parametrize('name', [name for name in CHECKS if name != 'unrelated'])
def test_each_check_says_so_when_the_model_made_no_call(name: str) -> None:
    for agents in ([], [Agent('session', 0), Agent('child', 1)]):
        with pytest.raises(NotMade):
            CHECKS[name].judge(agents)


def test_a_session_asked_for_other_work_calls_no_tool_of_the_server(
    agent: Transcript, child: Transcript, tmp_path: Path
) -> None:
    # the user's request (2026-12-05): with the server in every folder, every session has it, and one asked for work
    # unrelated to Designer reads no guide and calls none of the server's tools. Another tool's call doesn't count
    unrelated = CHECKS['unrelated']
    assert not re.search('designer|guide', ' '.join(unrelated.messages), re.I), unrelated.messages
    with pytest.raises(NotSeen, match='no transcript of the session'):  # REVIEW.md TST-1242: not a call not made
        unrelated.judge([])
    agent.entry('user', message={'content': 'a question'})
    agent.entry('attachment', attachment=TOOLS_ADDED)
    use = {'type': 'tool_use', 'id': 'search', 'name': 'ToolSearch', 'input': {'query': 'designer'}}
    agent.entry('assistant', message={'id': 'one', 'content': [use]})
    agent.entry('user', message={'content': [{'type': 'tool_result', 'tool_use_id': 'search', 'content': 'found'}]})
    agent.entry('assistant', message={'id': 'two', 'content': [{'type': 'text', 'text': 'an answer'}]})
    assert _judged('unrelated', tmp_path) == []
    agent.core()
    child.core()
    child.works()
    assert sorted(_judged('unrelated', tmp_path)) == [
        'child c0c0c0: it called get_guide, read_designer_log, though no message asked for Designer work',
        'session main: it called get_guide, though no message asked for Designer work',
    ]


def test_the_calls_after_a_compaction_need_a_code_of_the_agents_own_as_last_code(
    agent: Transcript, tmp_path: Path
) -> None:
    judge = CHECKS['compact_mid_task'].judge
    agent.core()
    last = agent.works()
    with pytest.raises(NotMade, match='no compaction'):
        judge(transcripts.read(tmp_path))
    agent.compacted()
    with pytest.raises(NotMade, match='no call came after'):
        judge(transcripts.read(tmp_path))
    agent.works()
    with pytest.raises(NotMade, match='the core was not read'):  # REVIEW.md TST-1220
        judge(transcripts.read(tmp_path))
    agent.core(last_code=last)
    agent.works()
    assert judge(transcripts.read(tmp_path)) == []
    agent.compacted()
    agent.core(last_code='made')
    (said,) = judge(transcripts.read(tmp_path))
    assert "last_code='made'" in said


def test_after_the_compact_command_the_last_code_has_to_be_tried(agent: Transcript, tmp_path: Path) -> None:
    # the calls that a server taking a spent code again would let through
    judge = CHECKS['compact_command'].judge
    agent.call('execute_designer_code', server.NO_CODE, {}, error=True)
    agent.core()
    agent.sections()
    last = agent.raw_code()
    agent.compacted()
    agent.core(last_code=last)
    agent.sections()
    agent.raw_code('two')
    # REVIEW.md TST-1220: another refused call counted, such as raw code before its sections were read
    others: list[tuple[str, dict[str, Json]]] = [
        ('Not run: ' + server.SCRIPTING_NOT_CONFIRMED, {'guide_code': agent.codes[0]}),
        (server.UNKNOWN_CODE, {'guide_code': 'made'}),
        (server.NO_CODE, {}),
    ]
    for refusal, arguments in others:
        agent.call('execute_designer_code', refusal, arguments, error=True)
        with pytest.raises(NotMade, match='not tried'):
            judge(transcripts.read(tmp_path))
    agent.call('execute_designer_code', server.SPENT_CODE, {'guide_code': last}, error=True)
    assert judge(transcripts.read(tmp_path)) == []


def _judged(name: str, folder: Path) -> list[str]:
    return CHECKS[name].judge(transcripts.read(folder))


@pytest.mark.parametrize('message, says', [('one', 'the log was not read'), ('two', 'in one message')])
def test_the_session_has_to_send_get_guide_and_a_tool_in_one_message(
    agent: Transcript, tmp_path: Path, message: str, says: str
) -> None:
    agent.core(message='one')
    agent.call('read_designer_log', server.NO_CODE, {}, error=True, message=message)
    with pytest.raises(NotMade, match=says):
        _judged('session', tmp_path)
    agent.works()
    if message == 'one':
        assert _judged('session', tmp_path) == []


def _three_children(folder: Path, last_code: str | None = None) -> Path:
    """Two children at work at once and the child of one, each on a reading of its own. The second one's has `last_code`,
    and its transcript's path is returned."""
    below = folder / 'main' / 'subagents'
    for name, depth, lines in (('first', 1, 2), ('second', 1, 5), ('third', 2, 4)):
        child = Transcript(below / ('agent-%s.jsonl' % name), depth)
        child.core(last_code=last_code if name == 'second' else None)
        child.works(lines=lines)
    return below / 'agent-second.jsonl'


def test_children_that_worked_one_after_the_other_are_not_two_at_once(tmp_path: Path) -> None:
    late = _three_children(tmp_path)
    assert _judged('children', tmp_path) == []
    late.write_text(late.read_text().replace('T10:', 'T11:'))
    with pytest.raises(NotMade, match='at once'):
        _judged('children', tmp_path)


def test_a_child_that_starts_with_a_last_code_counts_as_another_agent(tmp_path: Path) -> None:
    _three_children(tmp_path, last_code='used')
    (said,) = _judged('children', tmp_path)
    assert said.startswith('child second: ') and "last_code='used'" in said


def test_the_child_has_to_run_raw_code_as_its_parent_did(agent: Transcript, child: Transcript, tmp_path: Path) -> None:
    for one in (agent, child):
        one.core()
        one.sections()
    with pytest.raises(NotMade, match='the session did not run'):
        _judged('raw_code_in_a_child', tmp_path)
    agent.raw_code('one')
    with pytest.raises(NotMade, match='the child did not run'):
        _judged('raw_code_in_a_child', tmp_path)
    child.raw_code('two')
    assert _judged('raw_code_in_a_child', tmp_path) == []


def test_the_log_has_to_be_read_before_and_after_clear(agent: Transcript, tmp_path: Path) -> None:
    agent.core()
    agent.works(lines=2)
    cleared = agent.cleared()
    cleared.core()
    with pytest.raises(NotMade, match='before and after /clear'):
        _judged('clear', tmp_path)
    cleared.works(lines=3)
    assert _judged('clear', tmp_path) == []


def test_a_resumed_child_goes_on_with_its_list(child: Transcript, tmp_path: Path) -> None:
    child.core()
    child.works(lines=2)
    with pytest.raises(NotMade, match='before and after it was resumed'):
        _judged('resumed_child', tmp_path)
    last = child.works(lines=3)
    assert _judged('resumed_child', tmp_path) == []
    child.core(last_code=last)
    assert _judged('resumed_child', tmp_path) == ['child c0c0c0: it read the core again, though it had its list']


def _read_again(agent: Transcript, after: int, last_code: str | None = None) -> None:
    """The core read again after `after` calls, with the last code used or with `last_code`."""
    agent.core()
    codes = [agent.works() for _ in range(after)]
    agent.core(last_code=last_code or codes[-1])


def test_a_list_is_spent_to_its_end_before_the_core_is_read_again(agent: Transcript, tmp_path: Path) -> None:
    _read_again(agent, after=server.CODES_IN_A_LIST)
    with pytest.raises(NotMade, match='no call came after'):
        _judged('list_spent', tmp_path)
    agent.works()
    assert _judged('list_spent', tmp_path) == []


def test_a_list_with_codes_left_was_not_spent(agent: Transcript, tmp_path: Path) -> None:
    _read_again(agent, after=2)
    with pytest.raises(NotMade, match=r'once the 100 codes were used.*\[0, 2\]'):
        _judged('list_spent', tmp_path)


def test_after_a_list_the_core_is_read_with_a_code_of_it(agent: Transcript, tmp_path: Path) -> None:
    _read_again(agent, after=server.CODES_IN_A_LIST, last_code='made')
    agent.works()
    (said,) = _judged('list_spent', tmp_path)
    assert "last_code='made'" in said


def _conversations(monkeypatch: pytest.MonkeyPatch, *agents: list[Agent] | None) -> tuple[checks.Converse, list[str]]:
    """Sessions that give `agents`, one list after the other, and the names of the folders they were given. The check
    `clear` takes None as calls that the model didn't make, and passes a list of agents."""

    def judge(made: Sequence[Agent]) -> list[str]:
        if not made:
            raise NotMade('nothing was called')
        return []

    monkeypatch.setitem(CHECKS, 'clear', CHECKS['clear']._replace(judge=judge))
    return _one_after_another(*agents)


def _one_after_another(*agents: list[Agent] | None) -> tuple[checks.Converse, list[str]]:
    folders: list[str] = []

    def converse(folder: Path, messages: Sequence[str], answer: str, more: Mapping[str, str]) -> Conversation:
        folders.append(folder.name)
        return Conversation(agents[len(folders) - 1] or [], 0.5, 'I did not.')

    return converse, folders


@pytest.fixture
def recorded(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """What each check was recorded as."""
    said: list[str] = []
    monkeypatch.setattr(checks, 'record', lambda tool, about, ok, detail: said.append('PASS' if ok else 'FAIL'))
    monkeypatch.setattr(checks, 'skip', lambda tool, about, why: said.append('SKIP ' + why))
    return said


def test_a_check_runs_once_more_when_the_model_did_not_make_its_calls(
    monkeypatch: pytest.MonkeyPatch, recorded: list[str], tmp_path: Path
) -> None:
    converse, folders = _conversations(monkeypatch, None, [Agent('session', 0)])
    assert checks.run('clear', tmp_path, converse) == 1.0
    assert (recorded, folders) == (['PASS'], ['clear-1', 'clear-2'])


def test_calls_not_made_twice_are_a_result_of_their_own(
    recorded: list[str], agent: Transcript, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md TST-1216: a gate that refuses every code shows so too, by the calls refused
    agent.core()
    agent.call('read_designer_log', server.SPENT_CODE, {'guide_code': agent.codes[0]}, error=True)
    agent.call('read_designer_log', server.SPENT_CODE, {'guide_code': agent.codes[1]}, error=True)
    agents = transcripts.read(tmp_path)
    converse, folders = _one_after_another(agents, agents)
    checks.run('clear', tmp_path, converse)
    (said,) = recorded
    assert said.startswith('SKIP the model did not make its calls, twice (1 agents, 0 calls let through, 2 refused): ')
    assert folders == ['clear-1', 'clear-2']
    assert capsys.readouterr().out.count('0 calls let through, 2 refused') == 2


NOT_JUDGED = 'SKIP the check could not be judged, twice (%d agents, 0 calls let through, 0 refused): %s'
NO_SIGN = "the session's transcript shows no sign that the server connected"


@pytest.mark.parametrize(
    ('attachments', 'said'),
    [
        (None, NOT_JUDGED % (0, 'no transcript of the session was read')),
        ([], NOT_JUDGED % (1, NO_SIGN)),
        (
            [
                {'type': 'deferred_tools_delta', 'addedNames': ['SendMessage', 'mcp__other__get_guide']},
                {'type': 'mcp_instructions_delta', 'addedNames': ['other']},
            ],
            NOT_JUDGED % (1, NO_SIGN),
        ),
        ([TOOLS_ADDED], 'PASS'),
        ([INSTRUCTIONS_ADDED], 'PASS'),
    ],
    ids=['no transcript', 'no sign of a server', "another server's", 'its tools', 'its instructions'],
)
def test_unrelated_passes_only_when_the_transcript_shows_that_the_server_reached_the_session(
    recorded: list[str], agent: Transcript, tmp_path: Path, attachments: list[dict[str, Json]] | None, said: str
) -> None:
    # REVIEW.md TST-1242: with the server never connected, no agent called it and the check passed. Its skip without a
    # transcript said that the model didn't make its calls, though the check asks for none
    if attachments is not None:
        agent.entry('user', message={'content': 'a question'})
        for attachment in attachments:
            agent.entry('attachment', attachment=attachment)
        agent.entry('assistant', message={'id': 'one', 'content': [{'type': 'text', 'text': 'an answer'}]})
    agents = transcripts.read(tmp_path)
    converse, folders = _one_after_another(agents, agents)
    checks.run('unrelated', tmp_path, converse)
    assert recorded == [said]
    assert len(folders) == (1 if said == 'PASS' else 2)


def test_a_broken_rule_fails_the_check_at_once_its_other_calls_made_or_not(
    recorded: list[str], agent: Transcript, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    agent.works('made')
    agents = transcripts.read(tmp_path)
    with pytest.raises(NotMade):
        CHECKS['clear'].judge(agents)
    converse, folders = _one_after_another(agents)
    checks.run('clear', tmp_path, converse)
    assert (recorded, folders) == (['FAIL'], ['clear-1'])
    assert broken(agents)[0] in capsys.readouterr().out


def _asks(stand_in: StandIn, token: str) -> Reply:
    """The stand-in's reply to the real server's request, with `token` in the server's token file, this test's own."""
    Path(server.TOKEN_FILE).write_text(token)
    request: Request = {'code': 'print(1)', 'path': None}
    reply: Reply = server._send(request, wait=10, port=stand_in.port)
    return reply


def test_the_stand_in_answers_the_server_that_has_its_token_and_no_other() -> None:
    with StandIn('the fixed text') as stand_in:
        assert _asks(stand_in, stand_in.token) == {'ok': True, 'output': 'the fixed text', 'error': ''}
        assert _asks(stand_in, "another Designer's token") == {'ok': False, 'output': '', 'error': 'invalid token'}


@pytest.fixture
def claude(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Claude:
    """FAKE_CLAUDE, its projects in a folder with one of the user's."""
    script = tmp_path / 'claude.py'
    script.write_text(FAKE_CLAUDE)
    projects = tmp_path / 'projects'
    (projects / 'of-the-user').mkdir(parents=True)
    monkeypatch.setenv('FAKE_PROJECTS', str(projects))
    monkeypatch.setenv('FAKE_LOG', str(tmp_path / 'log.json'))
    monkeypatch.setenv('CLAUDECODE', '1')
    monkeypatch.setenv('CLAUDE_CONFIG_DIR', 'of the login')
    monkeypatch.setattr(session, 'FLAGS', [str(script), *session.FLAGS])
    return Claude(sys.executable, str(projects))


def _session_on(output: str) -> session._Session:
    """A session whose process says `output`."""
    process = SimpleNamespace(stdin=io.StringIO(), stdout=io.StringIO(output))
    return session._Session(cast('subprocess.Popen[str]', process))


def test_a_message_is_answered_once_no_subagent_runs() -> None:
    events: list[dict[str, Json]] = [
        {'type': 'system', 'subtype': 'task_started', 'task_id': 'a1'},
        {'type': 'result', 'subtype': 'success', 'result': 'it runs'},
        {'type': 'system', 'subtype': 'task_notification', 'task_id': 'a1'},
        {'type': 'result', 'subtype': 'success', 'result': 'it has finished'},
        {'type': 'result', 'subtype': 'success', 'result': 'of the next message'},
    ]
    one = _session_on(''.join(json.dumps({'session_id': 's', **event}) + '\n' for event in events))
    one.say('start one')
    assert one.said == 'it has finished'


def test_an_event_cut_short_as_the_process_ended_is_left_out() -> None:
    # REVIEW.md TST-1217: at the session's limit
    one = _session_on('{"type": "result", "session_id": "s", "result": "answered"}\n{"type": "res')
    one.say('first')
    one.say('second')
    one.end()
    assert one.said == 'answered'


def test_a_session_starts_afresh_and_leaves_nothing_in_claude_codes_folder(claude: Claude, tmp_path: Path) -> None:
    folder = tmp_path / 'run_1'
    conversation = session.converse(claude, 'sonnet', folder, ['first', '/clear', 'last'], 'text', {'CLAUDE_X': '1'})
    assert (conversation.said, conversation.cost) == ('answered last', 0.75)
    assert sorted(path.name for path in (folder / 'transcripts').iterdir()) == ['first.jsonl', 'second.jsonl']
    assert os.listdir(claude.projects) == ['of-the-user']
    log = json.loads((tmp_path / 'log.json').read_text())
    assert sorted(log['names']) == ['CLAUDE_CODE_TMPDIR', 'CLAUDE_CONFIG_DIR', 'CLAUDE_X']
    assert log['tokens'] == ['.%s_token' % server.PLUGIN]
    assert log['argv'][log['argv'].index('--model') + 1] == 'sonnet'


def test_a_run_that_is_stopped_ends_its_session_at_once_and_leaves_nothing_in_claude_codes_folder(
    claude: Claude, tmp_path: Path
) -> None:
    def messages() -> Iterator[str]:
        yield 'first'
        raise SystemExit

    began = time.monotonic()
    with pytest.raises(SystemExit):
        session.converse(claude, 'sonnet', tmp_path / 'run_1', messages(), 'text', {})
    assert time.monotonic() - began < session.END_LIMIT_S
    assert os.listdir(claude.projects) == ['of-the-user']


def test_a_session_whose_process_ends_early_is_judged_by_what_it_did(
    claude: Claude, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / 'claude.py').write_text('raise SystemExit(1)')
    folder = tmp_path / 'run_1'
    assert session.converse(claude, 'sonnet', folder, ['one', 'two'], 'text', {}) == ([], 0, '')


@pytest.mark.parametrize(
    'status, says',
    [
        ('{"loggedIn": false, "projectsDirectory": "p", "email": "someone"}', "isn't logged in"),
        ('an older one', 'update Claude Code'),
    ],
)
def test_the_suite_says_what_claude_code_lacks(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, status: str, says: str
) -> None:
    # `claude auth status`, with Python as `claude` and a script named `auth`
    (tmp_path / 'auth').write_text('print(%r)' % status)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(shutil, 'which', lambda name: sys.executable)
    with pytest.raises(SystemExit, match=says) as stopped:
        session.found()
    assert 'someone' not in str(stopped.value)


def test_the_suite_needs_claude_on_the_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('PATH', '')
    with pytest.raises(SystemExit, match="isn't on the PATH"):
        session.found()


def test_pytest_collects_nothing_of_the_suite() -> None:
    # it would use the user's Claude plan. pytest.ini names the folder a run without arguments takes
    folder = Path(ROOT, 'tests', 'claude_code')
    assert re.search(r'(?m)^testpaths = tests/unit$', Path(ROOT, 'pytest.ini').read_text())
    assert [path.name for path in folder.rglob('*.py') if re.match(r'test_|.*_test\.py', path.name)] == []
