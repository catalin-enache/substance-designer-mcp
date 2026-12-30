"""Taking back this session's calls: undo_edits. The undo runs inside Designer, in one job (designer_rollback.py,
undo_session), by the names of the calls' undo steps the server remembers (core.py, STEPS). Every undo the server
sends, this one and a failed call's rollback, goes through the same function there (undo_steps).

`count` is of the session's newest edits, whichever agent made them. The job undoes them, with the steps on top, when all
are the caller's. Otherwise the refusal names them all (NAMED). With include_others the job undoes them when they are the
beginning of what was named: a step that came on top since, or that no refusal named, is refused over, not undone."""

import json
import re
from typing import Annotated, TypedDict

from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from .core import ROLLBACK, ROLLBACK_LIMIT_S, STEPS, STEPS_LOCK, SessionStep, _bridge, _checked, _session, _tool
from .guide_reading import _AGENT

UNDO_LINE = 'UNDO_EDITS='  # starts the job's line of JSON saying what it did
ON_REDO = "They are on Designer's Redo list until the next change."
MARK_READ = " (a read of this session's: it changed nothing)"  # after a read's step in the reply
MARK_OWN = ' (yours)'  # after the caller's own edit, in a refusal alone
MARK_AGENT = " (another agent's of this session)"  # after another agent's edit
MARK_OTHER = " (not this session's)"  # after a step of the user's or another session's
NO_STEPS = (
    "Nothing undone: no call of this session has a step in Designer's Undo list. A call undone, rolled back or that changed "
    'nothing has none, and one from before a reconnect no longer counts: if its step must go, tell the user, or as a '
    'subagent the agent that started you.'
)
WOULD_UNDO = 'Nothing undone. The call would take back, newest first: %s. '  # then one of the next two, and SUBAGENT
ASK_THE_USER = (
    "Not all are this session's: ask the user whether they may be undone. If they agree, undo_edits(count=%d, "
    'include_others=true) takes back these, and no others.'
)
MAIN_SESSION = 'The main session may take back these, and no others, with undo_edits(count=%d, include_others=true).'
SUBAGENT = ' A subagent stops, and reports the steps to the agent that started it.'  # the server can't tell who asks
BEYOND = (
    "Nothing undone: Designer's Undo list shows its newest %d steps, and only %d of the %d calls asked for are among "
    "them. An older step can't be checked, so none is undone."
)
FEWER = "Only %d of the %d calls asked for had a step in Designer's Undo list."
NO_HISTORY = "Nothing undone: Designer's history couldn't be read (%s)."
STEP_NOT_LANDED = (
    "the undo of %s was sent, but wasn't seen landing (%s): look with describe_graph or diff_graph before anything "
    "else, and don't undo again."
)
STEP_NOT_ON_TOP = 'the step on top was %s, not %s, so nothing more was undone.'
STEP_FAILED = "the undo of %s couldn't be sent (%s)."
# Designer's own steps of set_link_display's reload, as its Undo dropdown names them, untagged (REVIEW.md SRV-265;
# measured 2026-11-25, the link_display category's undo_edits check)
RELOAD_STEPS = ('Unset User Package', 'Unreference package', 'Unknown', 'Open Package(s)')
RELOAD_STEPS_NOTE = "Of these, %s are most likely Designer's own steps of set_link_display's reload of a package."


# For each agent (guide_reading.py, Reader.agent), the steps the refusal of its last undo_edits named, newest first. Its
# next undo_edits takes them out: Designer names some of the user's steps alike, and a later one is another
NAMED: dict[object | None, list[str]] = {}


class _Undone(TypedDict):
    """What the job did: designer_rollback.Undone, as JSON."""

    listed: int
    planned: list[str]
    undone: list[str]
    gone: list[str]
    state: str


@_tool(read_only=False, destructive=True, idempotent=False, open_world=False)
def undo_edits(
    count: Annotated[
        int,
        Field(description="How many of this session's calls to take back, newest first, whichever agent made them."),
    ] = 1,
    include_others: Annotated[
        bool,
        Field(
            description='Right after a refusal: take back the steps it named, or with a lower count the newest of them. '
            "Another agent's: the main session only, never a subagent. Any that isn't this session's: once the user has "
            'agreed.'
        ),
    ] = False,
) -> str:
    """Undo your own work with `undo_edits`, and only with it. It takes back your calls, newest first. If steps that
    aren't yours sit on top of them (the user's, or another session's), it stops and names them: ask the user whether
    those may be undone too, and if they agree, call it again with `include_others`. With no such steps on top, undo as
    you need. A step of another agent of this session isn't yours either: only the main session takes it back, with
    `include_others`. A subagent stops and reports it to the agent that started it.
    Each step is undone only while it is the newest of Designer's Undo list, and seen landing before the next. A read's
    step on the way (preview_node, node_stats, check_tiling, compare_to_reference, sweep_param, fit_to_reference,
    describe_node, search_nodes, and a describe_graph or list_graph_inputs that opened a package of Designer's library),
    which changed nothing, is undone too and not counted, whichever agent made it. set_link_display's
    reload leaves steps of Designer's own on top of the calls before it: they count as not this session's, and a refusal
    names them so. The reply names every step undone, newest first, and marks the reads' and those that aren't yours.
    Nothing is undone when the calls asked for aren't all among the newest 25 steps the Undo list shows.
    Your calls are those made with the codes of your own list, and of the lists before it, if you passed your last_code
    each time you read the guide again. A step undone counts again once a Redo puts it back on the
    Undo list. A step rolled back doesn't count, and a reconnect starts a new session. A call that made no step, such
    as code that changed nothing, still counts once it is older than the steps listed, so a count reaching past those
    is refused."""
    if count < 1:
        raise ToolError('count is 1 or more, not %d' % count)
    agent, steps = _AGENT.get(), [*STEPS]
    named = NAMED.pop(agent, [])
    if not any(step.edit for step in steps):
        raise ToolError(NO_STEPS)
    call = 'print(%r + __import__("json").dumps(undo_session(%r, %d, %r, %r)))' % (
        UNDO_LINE,
        [(step.name, step.edit, step.undone, step.agent is agent) for step in steps],
        count,
        named if include_others else None,
        ROLLBACK_LIMIT_S,
    )
    # untraced, as a failed call's rollback is (core.py, _with_undo): no abort lands between an undo sent and its landing
    text = _checked(_bridge('__import__("sys").settrace(None)\n' + ROLLBACK + '\n' + call + '\n', '<undo_edits>'))
    found = re.search(r'^%s(.*)$' % re.escape(UNDO_LINE), text, re.M)
    if not found:
        raise ToolError(text.strip().splitlines()[-1] if text.strip() else 'the undo said nothing')
    done: _Undone = json.loads(found.group(1))
    undone, gone = set(done['undone']), set(done['gone'])
    with STEPS_LOCK:
        STEPS[:] = [
            step._replace(undone=step.undone or step.name in undone)
            for step in STEPS
            if step.name not in gone or step.agent is not agent  # another agent's call may not have run yet
        ]
    known = {step.name: step for step in [*STEPS]}  # as it is now: another agent's call may have come meanwhile
    marks = {name: _mark(known.get(name), agent) for name in done['planned']}
    if done['state'] == 'others':
        NAMED[agent] = names = [name for name in done['planned'] if marks[name] != MARK_READ]
        raise ToolError(_would_undo(names, marks))
    return _said(done, count, marks)


def _mark(step: SessionStep | None, agent: object) -> str:
    """What the reply says after a step's name: nothing after an edit of the agent that asks. None is a step that isn't
    this session's."""
    if step is None:
        return MARK_OTHER
    if not step.edit:
        return MARK_READ
    return '' if step.agent is agent else MARK_AGENT


def _quoted(name: str) -> str:
    """A step's name as the replies give it: in quotes, as it is. repr would escape the characters of the tag's
    invisible form (project_constants.py, TAG_PREFIX; REVIEW.md SRV-271)."""
    return "'%s'" % name


def _named(names: list[str], marks: dict[str, str]) -> str:
    return ', '.join(_quoted(name) + marks[name] for name in names)


def _edits(names: list[str], marks: dict[str, str]) -> int:
    """How many of the steps `names` are the session's edits, which `count` counts."""
    return len([name for name in names if marks[name] in ('', MARK_AGENT)])


def _would_undo(names: list[str], marks: dict[str, str]) -> str:
    """The refusal over the steps `names`, each said as often as Designer lists it, which names some steps alike. The
    call it gives takes back all of them: more edits than were asked for, if another agent's landed meanwhile."""
    users = [name for name in names if marks[name] == MARK_OTHER]
    said = WOULD_UNDO % _named(names, {name: marks[name] or MARK_OWN for name in names})
    said += (ASK_THE_USER if users else MAIN_SESSION) % _edits(names, marks)
    reloaded = [_quoted(name) for name in users if name in RELOAD_STEPS]
    if reloaded and _session['package_reloaded']:
        said += ' ' + RELOAD_STEPS_NOTE % ', '.join(reloaded)
    return said + SUBAGENT


def _said(done: _Undone, count: int, marks: dict[str, str]) -> str:
    """undo_edits' reply for what the job did: the steps undone, or a ToolError saying why it undid nothing or
    stopped midway. `marks`: what it says after each planned step's name (_mark)."""
    planned, undone, state = done['planned'], done['undone'], done['state']
    counted = _edits(planned, marks)
    word, _, why = state.partition(': ')
    if state == 'beyond':
        raise ToolError(BEYOND % (done['listed'], counted, count))
    if state == 'none':
        raise ToolError(NO_STEPS)
    if word == 'failed' and not planned:
        raise ToolError(NO_HISTORY % why)
    if state == 'undone':
        plural = '' if len(undone) == 1 else 's'
        said = 'Undid %d step%s, newest first: %s. %s' % (len(undone), plural, _named(undone, marks), ON_REDO)
        return said + (' ' + FEWER % (counted, count) if counted < count else '')
    stopped_at = _quoted(planned[len(undone)])
    if word == 'not landed':
        stop = STEP_NOT_LANDED % (stopped_at, why)
    elif word == 'not ours':
        stop = STEP_NOT_ON_TOP % (why, stopped_at)
    else:
        stop = STEP_FAILED % (stopped_at, why)
    if not undone:
        raise ToolError('Nothing undone: ' + stop)
    raise ToolError(
        'Undid %d of the %d steps, newest first: %s. %s Then %s'
        % (len(undone), len(planned), _named(undone, marks), ON_REDO, stop)
    )
