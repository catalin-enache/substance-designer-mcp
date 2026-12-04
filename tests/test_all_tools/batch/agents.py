"""Several agents of one session, for undo_edits' check: each makes its calls with the codes of its own reading of the
guide (common.calls), on one server, and each undo is checked against Designer's Undo list, read before it and after."""

import asyncio
import json
import os
import re
import tempfile
from collections.abc import Coroutine
from textwrap import dedent
from typing import Self

from mcp.client.session import ClientSession
from mcp.types import CallToolResult

from test_all_tools.common import (
    POLL_S,
    TOKEN_FILE,
    Call,
    ToolArgs,
    added_id,
    calls,
    check,
    jobs_waiting,
    raw_request,
    read_guide,
    script_path,
    sd_run,
    text,
    until_job_running,
)

# s at most for the scripts run with sd_run: above their rollback's own limit of 60 s, so that one waiting it out
# still reports (REVIEW.md TST-845)
SCRIPT_S = 2 * 60 + 10

# the marks after a step in undo_edits' reply (server_tools/undo.py)
READ_SAID = " (a read of this session's: it changed nothing)"
OWN_SAID = ' (yours)'  # in a refusal alone
AGENT_SAID = " (another agent's of this session)"
OTHER_SAID = " (not this session's)"


def undo_list() -> tuple[list[str], int]:
    """The steps the Undo dropdown lists, newest first, and the self-test graph's node count
    (batch/designer_scripts/undo_list.py, run outside any undo group)."""
    r = sd_run(script_path('batch/undo_list'), timeout=SCRIPT_S)
    steps = re.search(r'^STEPS=(.*)$', r.stdout, re.M)
    count = re.search(r'^NODES=(\d+)$', r.stdout, re.M)
    if not (steps and count):
        raise RuntimeError('batch/undo_list printed no state: ' + (r.stdout + r.stderr).strip()[-200:])
    names: list[str] = json.loads(steps.group(1))
    return names, int(count.group(1))


def undo_top() -> tuple[str, int]:
    """The newest step of the Undo dropdown ('' with none) and the self-test graph's node count."""
    steps, count = undo_list()
    return steps[0] if steps else '', count


def said_steps(steps: dict[str, str]) -> str:
    """Steps as undo_edits names them, each with its mark."""
    return ', '.join("'%s'%s" % step for step in steps.items())


# holds Designer's queue until the file %r exists, 9 s at most: raw_request waits 10 s for its reply
HOLD = dedent("""\
    import os, time
    POLL_S = 0.1
    end = time.monotonic() + 9
    while not os.path.exists(%r) and time.monotonic() < end:
        time.sleep(POLL_S)""")


async def at_once(scratch: str, *requests: Coroutine[object, None, CallToolResult]) -> list[CallToolResult]:
    """What the tool calls give, each waiting in Designer's queue, in this order, when the next is sent, and all of them
    when the first one runs: a job of another client's holds the queue meanwhile (HOLD)."""
    with open(TOKEN_FILE) as f:
        token = f.read().strip()  # used, never printed
    release = os.path.join(tempfile.mkdtemp(dir=scratch), 'release')
    hold = asyncio.create_task(asyncio.to_thread(raw_request, {'code': HOLD % release}, token))
    sent: list[asyncio.Task[CallToolResult]] = []
    try:
        await until_job_running(5)
        for request in requests:
            sent.append(asyncio.create_task(request))
            while await asyncio.to_thread(jobs_waiting, token) < len(sent):
                if hold.done():
                    raise RuntimeError('a call came too late for the queue')
                await asyncio.sleep(POLL_S)
    finally:
        open(release, 'w').close()
        await hold
    return [await call for call in sent]


class Agent:
    """One agent of a session, on the graph its tools' arguments `graph` name."""

    def __init__(self, call: Call, graph: ToolArgs) -> None:
        self.call, self.graph = call, graph
        self.node = ''  # the node its last edit added

    @classmethod
    async def of(cls, s: ClientSession, graph: ToolArgs, count: int) -> list[Self]:
        """`count` agents of the session `s`, each having read the guide."""
        agents = [cls(calls(s), graph) for _ in range(count)]
        for agent in agents:
            await read_guide(agent.call, scripting=False)
        return agents

    async def add(self) -> CallToolResult:
        """Adds a node, `node`: apply_edits' result."""
        add: ToolArgs = {'op': 'add', 'definition': 'uniform', 'position': [2400, 1200]}
        result = await self.call('apply_edits', {'ops': [add], **self.graph})
        self.node = added_id(text(result))
        return result

    async def edit(self) -> str:
        """Adds a node: the step's name, the newest of the Undo list."""
        await self.add()
        return undo_top()[0]

    async def look(self) -> str:
        """Previews its node, which feeds no output, so that the read makes a step (measured 2026-11-25): its name."""
        await self.call('preview_node', {'node_id': self.node, **self.graph})
        return undo_top()[0]

    async def _undo(self, args: ToolArgs) -> tuple[bool, str, list[str], list[str]]:
        """undo_edits called: whether it is an error, what it says, and the Undo list before and after."""
        before, _ = undo_list()
        result = await self.call('undo_edits', args)
        return bool(result.is_error), text(result), before, undo_list()[0]

    async def refused(self, what: str, args: ToolArgs, steps: dict[str, str]) -> bool:
        """The check that undo_edits undoes nothing, and names `steps`, what it would undo, newest first, each with its
        mark. It then gives the call that takes them back, with their count, and ends with what a subagent does instead,
        whoever made the steps (REVIEW.md SRV-343). Whether it passed."""
        error, t, before, after = await self._undo(args)
        edits = len([mark for mark in steps.values() if mark != OTHER_SAID])
        ok = (
            error
            and 'would take back, newest first: %s. ' % said_steps(steps) in t
            and 'undo_edits(count=%d, include_others=true)' % edits in t
            and t.strip().endswith('to the agent that started it.')
            and after == before
        )
        name = 'refused over %s: nothing undone, each step named' % what
        check('undo_edits', name, ok, ('' if after == before else 'the Undo list changed | ') + t)
        return ok

    async def takes_back(self, what: str, args: ToolArgs, steps: dict[str, str]) -> None:
        """The check that undo_edits takes back `steps`, newest first, and names each with its mark, none for an edit of
        this agent's. Those below stay in the Undo list: it lists its newest 25, so an older one may show at its end."""
        error, t, before, after = await self._undo(args)
        taken = len(steps)
        ok = (
            not error
            and 'Undid %d step%s, newest first: %s. ' % (taken, 's' * (taken > 1), said_steps(steps)) in t
            and before[:taken] == list(steps)
            and after[: len(before) - taken] == before[taken:]
        )
        detail = '%d listed before, %d after | %s' % (len(before), len(after), t)
        check('undo_edits', 'an agent takes back %s, and no other' % what, ok, detail)
