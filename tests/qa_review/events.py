"""What a session of Claude Code did, read from the events it printed (`--output-format=stream-json`, one a line).

Claude Code documents few of them. What is read here was measured with version 2.1.340 (2026-12-27):

- `system` with the subtype `init` begins the work on each message, and says whether the server connected;
- `assistant` and `user` hold the messages: a call is a `tool_use` block of the first, and its result a `tool_result`
  block of the second (transcripts.py reads the same blocks in the session's own files);
- `result` ends the work on a message, and holds the answer or an error."""

from pathlib import Path
from typing import NamedTuple

from claude_code.session import LIMIT_S, Event, events_in
from claude_code.transcripts import _Block, _text
from project_constants import Json
from server_tools.sweep import _error_in


class Called(NamedTuple):
    """A call of a tool."""

    tool: str
    arguments: dict[str, Json]  # but the guide's code
    error: str  # why it was refused or how it failed, or ''


class Asked(NamedTuple):
    """What came of a session."""

    answers: list[str]  # one for each message, as far as it came
    calls: list[Called]
    model: str
    failure: str  # why it gave no answer to the message after these answers, or ''


def read(transcript: Path, messages: int, errors: Path) -> Asked:
    """What the session of `transcript` did, which was sent `messages` messages. `errors` is what it printed as errors."""
    calls: dict[str, Called] = {}  # by the call's ID, in the order they were made
    models: dict[str, None] = {}
    answers: list[str] = []
    failure = ''
    with transcript.open(encoding='utf-8') as lines:
        for event in events_in(lines):
            message = event.get('message', {})
            if event['type'] == 'assistant':
                models[message.get('model', '')] = None
            content = message.get('content', '')
            for block in [] if isinstance(content, str) else content:
                if block['type'] == 'tool_use':
                    arguments = {name: value for name, value in block['input'].items() if name != 'guide_code'}
                    calls[block['id']] = Called(block['name'].rpartition('__')[2], arguments, 'no result came')
                if block['type'] == 'tool_result' and block['tool_use_id'] in calls:
                    calls[block['tool_use_id']] = calls[block['tool_use_id']]._replace(error=_error(block))
            if any(server['status'] == 'failed' for server in event.get('mcp_servers', [])):
                failure = "the server did not connect, so Claude had none of Designer's tools"
            if event['type'] == 'result':
                failure = failure or _failed(event)
                if not failure:
                    answers.append(event['result'])
    if not failure and len(answers) < messages:
        failure = (
            'the session ended before its answer, whose price is not in the cost (one is ended after %d s)' % LIMIT_S
        )
        if said := errors.read_text(encoding='utf-8').strip():
            failure += '. Its last error: ' + said.splitlines()[-1]
    return Asked(answers, [*calls.values()], ', '.join(models), failure)


def lost(asked: Asked, why: str) -> Asked:
    """`asked` as a session that failed, `why` said first: its last answer is shown, but no longer as one."""
    if asked.failure:
        return asked._replace(failure='%s. Also, %s' % (why, asked.failure))
    return asked._replace(answers=asked.answers[:-1], failure='%s. Claude had said: %s' % (why, asked.answers[-1]))


def _failed(result: Event) -> str:
    """Why this result of a message is no answer, or ''."""
    kind = result.get('subtype', '')
    if kind == 'success' and not result.get('is_error'):
        return ''
    if kind == 'error_max_budget_usd':
        return 'the session reached its budget'
    return 'Claude Code gave an error: %s' % (result.get('result') or '; '.join(result.get('errors', [])) or kind)


def _error(block: _Block) -> str:
    """What a call's result says went wrong, on one line, or ''. A script's error comes in a result that is no error."""
    text = _text(block.get('content', ''))
    return ' '.join((text if block.get('is_error') else _error_in(text) or '').split())
