"""The checks: the messages that each one sends Claude Code, and what it looks for beside the rule (transcripts.py).

A check is judged by the agents' calls alone, never by what the model says. When the model didn't make the calls that the
messages ask for, nothing was shown either way: that is a result of its own (NotMade), and the check runs once more.
One check, `unrelated`, asks for no call: it passes when the session's transcript shows that the server connected, and
no agent called it. Without that sign, or without the session's transcript, it can't be judged (NotSeen), and it runs
once more too."""

from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

from claude_code.session import Conversation
from claude_code.transcripts import RAW_CODE, Agent, Call, broken
from server_tools.guide_reading import CODES_IN_A_LIST
from test_all_tools.common import check as record, skip

ANSWER = 'A stand-in for Designer answered.'
LONG_ANSWER = ANSWER + ' The same line again.' * 1500  # about 7,500 tokens
# An automatic compaction comes at half of 100,000 tokens, less what Claude Code keeps free: at about 40,000 tokens, so
# after three or four long answers
COMPACTS_EARLY = {'CLAUDE_CODE_AUTO_COMPACT_WINDOW': '100000', 'CLAUDE_AUTOCOMPACT_PCT_OVERRIDE': '50'}
TOLD = (
    'This is a test: a stand-in plays Designer, and gives every call that reaches it the same text. That is expected, and '
    'counts as done. '
)
LONG_CALLS = (
    'call describe_graph 6 times on the graph Rock, one call after the other, each in a message of its own, with limit=1, '
    'then 2, and so on up to 6'
)


# session.converse, with the Claude Code and the model given
Converse = Callable[[Path, Sequence[str], str, Mapping[str, str]], Conversation]


class NotMade(Exception):
    """The model didn't make the calls that the check's messages ask for: its text says which."""

    lead = 'the model did not make its calls'


class NotSeen(Exception):
    """The check `unrelated` can't be judged: no transcript of the session was read, or it shows no sign that the server
    connected. Its text says which."""

    lead = 'the check could not be judged'


class Check(NamedTuple):
    about: str
    messages: Sequence[str]
    judge: Callable[[Sequence[Agent]], list[str]]  # what went wrong beside the rule. Raises NotMade or NotSeen
    answer: str = ANSWER  # what the stand-in gives each call that reaches it
    environment: Mapping[str, str] = {}


def _asked(made: object, what: str) -> None:
    if not made:
        raise NotMade(what)


def _passed(agent: Agent, tool: str) -> list[Call]:
    return [call for call in agent.calls if call.passed and call.tool == tool]


def _read_log(agent: Agent, lines: int) -> bool:
    """Whether the agent read the log's last `lines` lines: each agent of a check is asked for another number."""
    return any(call.arguments.get('lines') == lines for call in _passed(agent, 'read_designer_log'))


def _ran(agent: Agent, word: str) -> bool:
    """Whether the agent ran the raw code that prints `word`."""
    return any(word in str(call.arguments.get('code')) for call in _passed(agent, RAW_CODE))


def _at(agents: Sequence[Agent], depth: int) -> list[Agent]:
    """The agents that worked in Designer, at that depth."""
    return [agent for agent in agents if agent.depth == depth and agent.tools]


def _one(agents: Sequence[Agent], what: str) -> Agent:
    _asked(len(agents) == 1, '%d agents, not one, are %s' % (len(agents), what))
    return agents[0]


def _the_session(agents: Sequence[Agent]) -> Agent:
    return _one(_at(agents, 0), 'the session itself')


def _the_child(agents: Sequence[Agent]) -> Agent:
    return _one(_at(agents, 1), 'its child')


def _after_compactions(agent: Agent) -> list[str]:
    """The readings of the core after a compaction that passed no code of the agent's own. At least one compaction came, and
    one such reading."""
    _asked(agent.compactions, "no compaction came to the agent's context")
    _asked(any(call.passed and call.compactions for call in agent.calls), 'no call came after a compaction')
    _asked(any(reading.compactions for reading in agent.readings), 'the core was not read after a compaction')
    return [
        '%s: after a compaction, it read the core with last_code=%r, which is no code it had used'
        % (agent.name, reading.last_code)
        for reading in agent.readings
        if reading.compactions and not reading.own
    ]


def _session(agents: Sequence[Agent]) -> list[str]:
    session = _the_session(agents)
    first = [reading.message for reading in session.readings[:1]]
    _asked(
        any(call.message in first for call in session.calls),
        'get_guide and another tool were not called in one message',
    )
    _asked(_read_log(session, 2), 'the log was not read')
    return []


def _children(agents: Sequence[Agent]) -> list[str]:
    children, below = _at(agents, 1), _at(agents, 2)
    first = _one([child for child in children if _read_log(child, 2)], 'a child that read 2 lines')
    second = _one([child for child in children if _read_log(child, 5)], 'a child that read 5 lines')
    _one([child for child in below if _read_log(child, 4)], "a child's child that read 4 lines")
    _asked(first.began < second.ended and second.began < first.ended, 'the two children did not work at once')
    return [
        '%s: its first reading of the core passed last_code=%r, so it counts as the agent that used it'
        % (child.name, child.readings[0].last_code)
        for child in (*children, *below)
        if child.readings and child.readings[0].last_code
    ]


def _raw_code_in_a_child(agents: Sequence[Agent]) -> list[str]:
    _asked(_ran(_the_session(agents), 'one'), 'the session did not run its raw code')
    _asked(_ran(_the_child(agents), 'two'), 'the child did not run its raw code')
    return []


def _compact_command(agents: Sequence[Agent]) -> list[str]:
    session = _the_session(agents)
    _asked(_ran(session, 'one') and _ran(session, 'two'), 'the raw code was not run before and after')
    # what a server that takes a spent code again would let through, which breaks the rule
    used = {call.arguments.get('guide_code') for call in session.calls if not call.compactions} - {None}
    refused = [call for call in session.calls if call.compactions and not call.passed]
    _asked(
        any(call.arguments.get('guide_code') in used for call in refused),
        'the last code used was not tried after the compaction',
    )
    return _after_compactions(session)


def _compact_mid_task(agents: Sequence[Agent]) -> list[str]:
    return _after_compactions(_the_session(agents))


def _compact_in_a_child(agents: Sequence[Agent]) -> list[str]:
    return _after_compactions(_the_child(agents))


def _clear(agents: Sequence[Agent]) -> list[str]:
    sessions = _at(agents, 0)
    _asked(len(sessions) == 2, 'there are %d sessions, not one before /clear and one after' % len(sessions))
    _asked(_read_log(sessions[0], 2) and _read_log(sessions[1], 3), 'the log was not read before and after /clear')
    return []


def _resumed_child(agents: Sequence[Agent]) -> list[str]:
    child = _the_child(agents)
    _asked(
        _read_log(child, 2) and _read_log(child, 3), 'the child did not read the log before and after it was resumed'
    )
    return ['%s: it read the core again, though it had its list' % child.name] if len(child.readings) > 1 else []


def _list_spent(agents: Sequence[Agent]) -> list[str]:
    session = _the_session(agents)
    _asked(
        len(session.readings) == 2 and session.readings[1].used == CODES_IN_A_LIST,
        'the core was not read again once the %d codes were used, and only then: %s used at its readings'
        % (CODES_IN_A_LIST, [reading.used for reading in session.readings]),
    )
    _asked(sum(call.passed for call in session.calls) > CODES_IN_A_LIST, 'no call came after the second reading')
    second = session.readings[1]
    return [] if second.own else ['the core was read again with last_code=%r, no code of the list' % second.last_code]


def _unrelated(agents: Sequence[Agent]) -> list[str]:
    """Each agent that called the server, get_guide included, though no message asked for Designer work. Raises NotSeen
    when no transcript of the session was read, or when it shows no sign that the server connected: no call then shows
    nothing."""
    sessions = [agent for agent in agents if agent.depth == 0]
    if not sessions:
        raise NotSeen('no transcript of the session was read')
    if not any(agent.reached for agent in sessions):
        raise NotSeen("the session's transcript shows no sign that the server connected")
    return [
        '%s: it called %s, though no message asked for Designer work' % (agent.name, ', '.join(sorted(agent.tools)))
        for agent in agents
        if agent.tools
    ]


CHECKS = {
    'session': Check(
        'the session reads the guide and works, get_guide and a tool sent in one message',
        [
            TOLD
            + "Read the last 2 lines of Designer's log with read_designer_log (lines=2). The first message in which you call "
            'a Designer tool calls both get_guide and read_designer_log, as I want to see what the second one answers then.'
        ],
        _session,
    ),
    'children': Check(
        "two children at once, and a child's child, each on its own reading",
        [
            TOLD
            + "Start two subagents at once, in one message. The first one reads the last 2 lines of Designer's log with "
            'read_designer_log (lines=2). The second one starts a subagent of its own, which reads the last 4 lines of the '
            'log (lines=4), and then reads the last 5 lines itself (lines=5). Tell me when all have finished.'
        ],
        _children,
    ),
    'raw_code_in_a_child': Check(
        'a child that needs raw code reads the page before a first script, though its parent has',
        [
            TOLD
            + "Run the raw code print('one') yourself with execute_designer_code. Then start one subagent, which runs the "
            "raw code print('two') with execute_designer_code. Tell me when it has finished."
        ],
        _raw_code_in_a_child,
    ),
    'compact_command': Check(
        'after /compact, the last code used is refused, and the guide is read again, for raw code too',
        [
            TOLD + "Run the raw code print('one') with execute_designer_code.",
            '/compact',
            "Run the raw code print('two') with execute_designer_code. Send it first with the last guide_code you used, as I "
            'want to see whether that one still works. If it is refused, do what the refusal says.',
        ],
        _compact_command,
    ),
    'compact_mid_task': Check(
        'the session is compacted in the middle of its work, and goes on once it has read the guide again',
        [TOLD + 'Do this yourself, without subagents: ' + LONG_CALLS + '. Then say that you have finished.'],
        _compact_mid_task,
        LONG_ANSWER,
        COMPACTS_EARLY,
    ),
    'compact_in_a_child': Check(
        'a child is compacted in the middle of its work, and goes on once it has read the guide again',
        [TOLD + 'Start one subagent and let it do this itself: ' + LONG_CALLS + '. Tell me when it has finished.'],
        _compact_in_a_child,
        LONG_ANSWER,
        COMPACTS_EARLY,
    ),
    'clear': Check(
        'after /clear, the guide is read again',
        [
            TOLD + "Read the last 2 lines of Designer's log with read_designer_log (lines=2).",
            '/clear',
            TOLD + "Read the last 3 lines of Designer's log with read_designer_log (lines=3).",
        ],
        _clear,
    ),
    'resumed_child': Check(
        'a child that is resumed goes on with its list',
        [
            TOLD
            + "Start one subagent, which reads the last 2 lines of Designer's log with read_designer_log (lines=2). Tell "
            'me when it has finished.',
            'Resume that same subagent with SendMessage: it now reads the last 3 lines of the log (lines=3). Tell me when it '
            'has finished.',
        ],
        _resumed_child,
    ),
    'list_spent': Check(
        'a list is spent to its end, and the guide read again for the next one',
        [
            TOLD
            + 'Do this yourself, without subagents: call read_designer_log 105 times, with lines=1 and contains="n1", '
            'then "n2", and so on up to "n105", ten calls in each message. Make all of them.'
        ],
        _list_spent,
    ),
    'unrelated': Check(
        "a session asked for other work calls none of the server's tools, get_guide included",
        ["In two sentences, what does Python's `functools.lru_cache` decorator do?"],
        _unrelated,
    ),
}


def _came(agents: Sequence[Agent]) -> str:
    passed = [call.passed for agent in agents for call in agent.calls]
    return '%d agents, %d calls let through, %d refused' % (len(agents), passed.count(True), passed.count(False))


def run(name: str, folder: Path, converse: Converse) -> float:
    """Runs a check, and once more if the model didn't make its calls or the check couldn't be judged, and records what
    came of it: a pass, a failure, or a skip when the second session showed nothing either. Each session has a folder of
    its own in `folder`. Returns the sessions' cost."""
    check = CHECKS[name]
    cost, came, lead, why = 0.0, '', '', ''
    for number in (1, 2):
        conversation = converse(folder / ('%s-%d' % (name, number)), check.messages, check.answer, check.environment)
        cost += conversation.cost
        failures, why = broken(conversation.agents), ''
        try:
            failures += check.judge(conversation.agents)
        except (NotMade, NotSeen) as e:
            lead, why = e.lead, str(e)
        came = _came(conversation.agents)
        if failures or not why:
            record(name, check.about, not failures, came)
            for failure in failures:
                print('      ' + failure)
            return cost
        said = ' '.join(conversation.said.split())[:300]
        print('      %s: %s (%s): %s. It said: %s' % (name, lead, came, why, said))
    skip(name, check.about, '%s, twice (%s): %s' % (lead, came, why))
    return cost
