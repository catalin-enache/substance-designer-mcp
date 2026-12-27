"""What each agent of a Claude Code session did in Designer, read from its transcripts, and the rule that judges it.

The rule: each call that the server's gate let through used a code that the agent had in its context and had not used
yet. The code came from a get_guide result of that same agent, given after its last compaction. Each raw-code call also
had every section of the guide's scripting part in the agent's context, read by that agent.

A compaction keeps the last messages whole, and its record names them (`preservedMessages`). So a get_guide result that
it kept still counts: the agent has that list, and the guide above it, in its context. One that it didn't keep is gone.

Claude Code doesn't document the transcripts. What is read of them here was measured with version 2.1.336 (2026-12-04):

- each agent has a file of its own, and a session that /clear starts has one too;
- a call is a `tool_use` block of an `assistant` entry, and its result a `tool_result` block of a `user` entry. Other
  entries repeat messages, and aren't read;
- a message's calls can have an entry each, with the first one's result before the second one. So an agent's context is
  what it was when its message began (`message.id`);
- a tool's text is kept as JSON, {"result": "..."};
- an `attachment` entry says what came into the agent's context. A `deferred_tools_delta` names the tools added
  (`addedNames`), and an `mcp_instructions_delta` names the servers whose instructions were. Both named this server in
  the session of the check `unrelated`, in a run kept on 2026-12-05 with version 2.1.337. Either shows that the server
  connected (`Agent.reached`)."""

import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple, TypedDict

from project_constants import Json
from server_tools.guide_reading import _scripting_part
from test_all_tools.common import codes_in

SERVER = 'designer'  # the server's name in Claude Code, which its tools' names start with
PREFIX = 'mcp__%s__' % SERVER
RAW_CODE = 'execute_designer_code'  # of the two tools that run raw code, the one the checks use
CORE_END = 'End of the core of the Designer guide'  # what guide_reading.py's _ended says after the core
SECTION_END = re.compile(r"End of the section '([^']+)'")


class _Block(TypedDict, total=False):
    type: str
    text: str
    id: str  # a tool_use's
    name: str
    input: dict[str, Json]
    tool_use_id: str  # a tool_result's
    content: 'str | list[_Block]'
    is_error: bool


class _Message(TypedDict, total=False):
    id: str
    model: str
    content: str | list[_Block]


class _Compaction(TypedDict, total=False):
    preservedMessages: dict[str, list[str]]


class _Attachment(TypedDict, total=False):
    type: str
    addedNames: list[str]


class _Entry(TypedDict, total=False):
    type: str
    subtype: str
    isSidechain: bool  # a subagent's
    uuid: str
    timestamp: str
    message: _Message
    compactMetadata: _Compaction
    attachment: _Attachment


class Call(NamedTuple):
    """A call of a Designer tool that takes a code, answered."""

    tool: str
    arguments: Mapping[str, Json]
    message: str  # the ID of the message it was sent in
    compactions: int  # how many its agent had been through
    passed: bool  # the server's gate let it through, whatever the tool answered
    wrong: str  # what of the rule it broke by passing, or ''


class Reading(NamedTuple):
    """A reading of the guide's core."""

    last_code: str  # the one passed, or ''
    own: bool  # a code that this agent had used
    used: int  # how many codes the agent had used until then
    message: str
    compactions: int


@dataclass
class Agent:
    """One agent of a session: what it did in Designer, in order."""

    id: str
    depth: int  # 0 for the session itself, 1 for an agent it started, 2 for one that agent started
    began: str = ''  # when, as the transcript says it: UTC, in a form that sorts
    ended: str = ''
    compactions: int = 0
    calls: list[Call] = field(default_factory=list)
    readings: list[Reading] = field(default_factory=list)
    unread: str = ''  # why its transcript couldn't be read whole
    reached: bool = False  # the server reached it: its tools, or its instructions, came into its context

    @property
    def name(self) -> str:
        return '%s %s' % (('session', 'child', "child's child")[min(self.depth, 2)], self.id)

    @property
    def tools(self) -> set[str]:
        """The server's tools it called and got an answer to. A reading of the core is a get_guide call."""
        return {call.tool for call in self.calls} | ({'get_guide'} if self.readings else set())


def read(folder: Path) -> list[Agent]:
    """The agents of the transcripts in `folder`, Claude Code's folder for one working folder, in the order they began."""
    paths = [*folder.glob('*.jsonl'), *folder.glob('*/subagents/**/agent-*.jsonl')]
    return sorted(map(_agent, paths), key=lambda agent: agent.began)


def broken(agents: Iterable[Agent]) -> list[str]:
    """What fails any check, each in a sentence: a call that broke the rule, a transcript that couldn't be read whole."""
    said = []
    for agent in agents:
        if agent.unread:
            said.append('%s: its transcript could not be read whole: %s' % (agent.name, agent.unread))
        for number, call in enumerate(agent.calls, 1):
            if call.wrong:
                said.append('%s: call %d, %s, passed: %s' % (agent.name, number, call.tool, call.wrong))
    return said


def _text(content: str | list[_Block]) -> str:
    """A tool's result, as the server gave it."""
    text = content if isinstance(content, str) else '\n'.join(block.get('text', '') for block in content)
    if not text.startswith('{"result":'):
        return text
    wrapped: dict[str, str] = json.loads(text)
    return wrapped['result']


def _agent(path: Path) -> Agent:
    """The agent of the transcript `path`. What can't be read ends the reading, and the agent says why: a line cut short as
    its session was ended, or a layout that a later Claude Code changed."""
    child = path.name.startswith('agent-')
    agent = Agent(path.stem[-6:], int(child))
    transcript = _Transcript(agent)
    try:
        if child:
            agent.depth = json.loads(path.with_suffix('.meta.json').read_text(encoding='utf-8'))['spawnDepth']
        with path.open(encoding='utf-8') as lines:
            for line in lines:
                transcript.take(json.loads(line))
    except (OSError, ValueError, LookupError, TypeError, AttributeError) as e:
        agent.unread = '%s: %s' % (type(e).__name__, e)
    return agent


class _Asked(NamedTuple):
    """A call not answered yet."""

    tool: str
    arguments: dict[str, Json]
    message: str  # the ID of the message it was sent in
    seen: frozenset[str]  # what of the guide was in the agent's context as that message began


class _Transcript:
    """One agent's transcript, taken in entry by entry."""

    def __init__(self, agent: Agent) -> None:
        self.agent = agent
        # what of the guide is in the agent's context, by the entry that holds it: a list's codes, or a section's name
        self.context: dict[str, set[str]] = {}
        self.given: set[str] = set()  # the codes of every list it was given
        self.used: set[str] = set()  # those of them it used
        self.message = ''  # its present message
        self.seen: frozenset[str] = frozenset()  # what of the guide was in its context as that message began
        self.asked: dict[str, _Asked] = {}  # its calls not answered yet, by their ID

    def take(self, entry: _Entry) -> None:
        if entry.get('subtype') == 'compact_boundary':
            self.agent.compactions += 1
            kept = entry.get('compactMetadata', {}).get('preservedMessages', {}).get('uuids', [])
            self.context = {uuid: held for uuid, held in self.context.items() if uuid in kept}
        attachment = entry.get('attachment', {})
        added, kind = attachment.get('addedNames', []), attachment.get('type')
        if kind == 'deferred_tools_delta' and any(name.startswith(PREFIX) for name in added):
            self.agent.reached = True
        if kind == 'mcp_instructions_delta' and SERVER in added:
            self.agent.reached = True
        if entry['type'] not in ('assistant', 'user'):
            return
        if entry.get('isSidechain') and not self.agent.depth:
            raise ValueError("a subagent's entry is in the session's own file, so two agents would be judged as one")
        self.agent.began, self.agent.ended = self.agent.began or entry['timestamp'], entry['timestamp']
        message, content = entry['message'].get('id', ''), entry['message'].get('content', '')
        if entry['type'] == 'assistant' and message != self.message:
            self.message, self.seen = message, frozenset().union(*self.context.values())
        for block in [] if isinstance(content, str) else content:
            if block['type'] == 'tool_use' and block['name'].startswith(PREFIX):
                tool = block['name'].removeprefix(PREFIX)
                self.asked[block['id']] = _Asked(tool, block['input'], self.message, self.seen)
            if block['type'] == 'tool_result' and block['tool_use_id'] in self.asked:
                self._answered(self.asked.pop(block['tool_use_id']), block, entry['uuid'])

    def _answered(self, asked: _Asked, block: _Block, uuid: str) -> None:
        """Takes in a call's result, which the entry `uuid` holds."""
        text = _text(block.get('content', ''))
        if asked.tool == 'get_guide' and CORE_END in text:
            last = str(asked.arguments.get('last_code') or asked.arguments.get('guide_code') or '')
            own = last in self.used
            self.agent.readings.append(Reading(last, own, len(self.used), asked.message, self.agent.compactions))
            self.context[uuid] = {*codes_in(text)}
            self.given |= self.context[uuid]
            return  # the one reading that takes no code
        if asked.tool == 'get_guide' and (section := SECTION_END.search(text)):
            self.context[uuid] = {section.group(1)}
        # the server's own refusal, or its tool's error. Any other error is Claude Code's: the call didn't reach the server
        answer = text.removeprefix('Error executing tool %s: ' % asked.tool)
        refused = answer.startswith('Not run: ')
        passed = not refused and (not block.get('is_error') or answer != text)
        wrong = self._wrong(asked) if passed else ''
        if passed or refused:
            self.used |= self.given & {str(asked.arguments.get('guide_code'))}
        self.agent.calls.append(Call(asked.tool, asked.arguments, asked.message, self.agent.compactions, passed, wrong))

    def _wrong(self, asked: _Asked) -> str:
        """What of the rule a call broke that passed, or ''."""
        code = asked.arguments.get('guide_code')
        if code in self.used:
            return 'its code %r was already used' % code
        if code not in asked.seen:
            return 'its code %r is of no list that the agent had in its context' % code
        unread = _scripting_part()[1].keys() - asked.seen if asked.tool == RAW_CODE else ()
        return 'the agent did not have these sections in its context: ' + ', '.join(sorted(unread)) if unread else ''
