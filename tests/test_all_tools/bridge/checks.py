"""The connection: designer_status, cancel_designer_job, the bridge's security and job queue, the MCP
resource, the command-line client (client/sd_run.py) and the installed plugin."""

import asyncio
import filecmp
import itertools
import json
import os
import re
import socket
import sys
import threading
import time
from collections.abc import Mapping, Sequence
from textwrap import dedent
from typing import cast

from mcp.client.session import ClientSession
from mcp.client.stdio import stdio_client
from mcp.types import TextResourceContents

from test_all_tools import common
from test_all_tools.bridge.scope_jobs import scope_freed
from test_all_tools.bridge.slowed import (
    LISTED_IN_A_JOB,
    SLOWED,
    SLOWED_WAIT_S,
    main_thread_priority,
    priority_once_slowed,
)
from test_all_tools.common import (
    GUIDE_END,
    NOT_COPIED,
    PLUGIN,
    PLUGIN_PACKAGE_DIR,
    POLL_S,
    TOKEN_FILE,
    Call,
    Ctx,
    JsonSent,
    Reply,
    ToolArgs,
    added_id,
    calls,
    cancel_from_second_client,
    check,
    codes_in,
    designer_script,
    graph_in_editor,
    is_image,
    job_running,
    lan_address,
    line_starting,
    plain_calls,
    raw_request,
    read_greeting,
    read_guide,
    receipt_in,
    refused,
    sd_run,
    sections_in,
    skip,
    text,
)


async def run(ctx: Ctx) -> None:
    c, scratch = ctx.c, ctx.scratch
    # --- connection
    t = text(await c('designer_status'))
    check('designer_status', 'idle + version', 'idle' in t and 'Designer ' in t, t.splitlines()[0])
    t = text(await c('cancel_designer_job'))
    check('cancel_designer_job', 'idle', 'running: False' in t, t)
    task = asyncio.create_task(
        c(
            'execute_designer_code',
            {
                'code': dedent("""\
                    import time
                    while True:
                        time.sleep(0.05)"""),
                'timeout_s': 60,
            },
        )
    )
    cancel_text = await cancel_from_second_client()
    t = text(await task)
    check(
        'cancel_designer_job', 'running job', 'running: True' in cancel_text and 'cancelled by client' in t, cancel_text
    )

    await check_bridge_security(ctx)
    await check_a_relayed_answer_is_refused(ctx)
    await check_a_wait_cancelled_leaves_nothing_connected(ctx)
    await check_a_helpers_job_leaves_its_scope_to_be_freed(ctx)
    await check_a_helpers_job_runs_the_helpers_compiled_for_its_version(ctx)
    await check_a_jobs_own_overload_leaves_its_scope_to_be_freed(ctx)
    await check_a_jobs_typing_subscripts_leave_its_scope_to_be_freed(ctx)
    with open(TOKEN_FILE) as f:
        token = f.read().strip()  # used, never printed

    # --- cancel aborts the running job and drops queued ones (two raw clients + sd_run.py --cancel)
    replies: dict[str, Reply] = {}

    def job(name: str, req: Mapping[str, JsonSent]) -> None:
        replies[name] = raw_request(req, token)

    def bridge_status() -> str:
        out: str = raw_request({'cmd': 'status'}, token)['output']
        return out

    def wait_for(text_part: str) -> bool:
        """Whether the bridge's status says `text_part` within 5 s, a limit, looked at every POLL_S: nothing says when
        it changes (REVIEW.md TST-449)."""
        deadline = time.monotonic() + 5
        while text_part not in bridge_status():
            if time.monotonic() >= deadline:
                return False
            time.sleep(POLL_S)
        return True

    long_job = threading.Thread(
        target=job,
        args=(
            'long',
            {
                'code': dedent("""\
                    import time
                    while True:
                        time.sleep(0.05)"""),
                'timeout': 30,
            },
        ),
    )
    long_job.start()
    wait_for('running')
    queued_job = threading.Thread(target=job, args=('queued', {'code': "print('QUEUED RAN')"}))
    queued_job.start()
    wait_for('1 queued')
    r = sd_run('--cancel')
    long_job.join(20)
    queued_job.join(20)
    check(
        'cancel_designer_job',
        'drops queued jobs',
        'running: True, queued dropped: 1' in r.stdout
        and 'cancel' in replies.get('long', {}).get('error', '')
        and 'cancelled before start' in replies.get('queued', {}).get('error', '')
        and 'QUEUED RAN' not in replies.get('queued', {}).get('output', ''),
        r.stdout + str(replies)[:200],
    )

    # --- a queued job never starts inside a running one that lets Qt process events
    # (REVIEW.md PLG-1: the drain timer fires during processEvents)
    pumping = threading.Thread(
        target=job,
        args=(
            'pumping',
            {
                'code': (
                    dedent("""\
                        import time
                        from PySide6.QtWidgets import QApplication
                        t = time.time()
                        while time.time() - t < 1.5:
                            QApplication.processEvents()
                            time.sleep(0.01)
                        print('A_END=%.3f' % time.time())""")
                ),
                'timeout': 30,
            },
        ),
    )
    pumping.start()
    wait_for('running')
    second = threading.Thread(
        target=job,
        args=(
            'second',
            {
                'code': dedent("""\
                    import time
                    print('B_START=%.3f' % time.time())""")
            },
        ),
    )
    second.start()
    pumping.join(20)
    second.join(20)
    a_end = re.search(r'A_END=([\d.]+)', replies.get('pumping', {}).get('output', ''))
    b_start = re.search(r'B_START=([\d.]+)', replies.get('second', {}).get('output', ''))
    check(
        'bridge queue',
        'a queued job waits for the running one',
        a_end is not None and b_start is not None and float(b_start.group(1)) >= float(a_end.group(1)),
        str(replies)[:300],
    )

    await check_no_job_starts_within_the_wait_after_the_one_before(ctx)

    # --- MCP resource and the fallback command-line client
    await check_the_resource_serves_the_guide(ctx)
    await check_the_guide_gates_the_tools(ctx)
    await check_a_second_agent_makes_every_call_name_its_graph(ctx)
    await check_designer_status_says_what_to_name_for_a_graph_no_tool_takes(ctx)
    await check_an_argument_a_tool_doesnt_have_is_refused(ctx)
    r = sd_run('--status')
    check('sd_run.py', '--status', r.returncode == 0 and PLUGIN in r.stdout, r.stdout + r.stderr)
    r = sd_run('-c', 'print(6 * 7)')
    check('sd_run.py', '-c code', r.returncode == 0 and r.stdout.strip() == '42', r.stdout + r.stderr)
    cli_script = os.path.join(scratch, 'cli_probe.py')
    with open(cli_script, 'w') as f:
        f.write(
            dedent("""\
                import sd
                print('cli', __file__.endswith('cli_probe.py'), sd.getContext().getSDApplication().getVersion())
            """)
        )
    r = sd_run(cli_script)
    check('sd_run.py', 'script file', r.returncode == 0 and 'cli True' in r.stdout, r.stdout + r.stderr)
    r = sd_run('-c', 'while True: pass', '--timeout', '2')
    check('sd_run.py', '--timeout aborts', r.returncode == 1 and 'timed out' in r.stderr, r.stderr[-200:])
    r = sd_run('--cancel')
    check('sd_run.py', '--cancel when idle', r.returncode == 0, r.stdout + r.stderr)

    # --- the installed plugin is this repo's (README, Install: re-run install.py after changes)
    t = text(
        await c(
            'execute_designer_code',
            {
                'code': dedent("""\
                    import sys
                    print('PLUGIN=' + sys.modules[%r].__file__)""")
                % PLUGIN
            },
        )
    )
    found = re.search(r'PLUGIN=(.*)', t)
    if found:
        installed = os.path.dirname(found.group(1).strip())
        cmp = filecmp.dircmp(PLUGIN_PACKAGE_DIR, installed, ignore=list(NOT_COPIED))  # REVIEW.md TST-79
        stale = cmp.diff_files + cmp.left_only
        check(
            'install.py',
            'installed plugin matches the repo',
            not stale,
            '%s differ in %s (re-run install.py, restart Designer)' % (stale, installed) if stale else installed,
        )
    else:
        check('install.py', 'installed plugin matches the repo', False, t)

    # last: Designer is then the nearest to the age from which macOS slows it
    await check_a_job_in_a_slowed_designer_runs_at_full_speed(ctx)


async def check_a_job_in_a_slowed_designer_runs_at_full_speed(ctx: Ctx) -> None:
    """In a hidden Designer that macOS slows, a job finds its own thread at a normal priority, and macOS slows Designer
    again once the job has ended (the plugin's app_nap.py). It reads priorities, never times. It waits for macOS to slow
    Designer. With no such priority read within SLOWED_WAIT_S, it skips, and says the last one read."""
    what = 'a job in a hidden Designer that macOS slows runs at a normal priority, and only while it runs'
    if sys.platform != 'darwin':
        skip('bridge queue', what, 'only macOS slows a hidden app')
        return
    pid = common.agents_designers()[common.PORT]
    began = time.monotonic()
    last = await priority_once_slowed(pid)
    if last != SLOWED:
        read = 'ps last gave its main thread %d' % last if last >= 0 else 'ps last listed none of its threads'
        why = "priority %d, a slowed Designer's, wasn't read within %d s: %s" % (SLOWED, SLOWED_WAIT_S, read)
        skip('bridge queue', what, why)
        return
    waited = time.monotonic() - began
    during = main_thread_priority(sd_run('-c', LISTED_IN_A_JOB).stdout)
    after = await priority_once_slowed(pid)
    check(
        'bridge queue',
        what,
        during > SLOWED and after == SLOWED,
        'slowed after %.0f s, to priority %d; in the job %d; after it %d' % (waited, SLOWED, during, after),
    )


async def check_no_job_starts_within_the_wait_after_the_one_before(ctx: Ctx) -> None:
    """A job reaching an idle bridge wakes Designer's main thread instead of waiting for the plugin's 100 ms poll: calls
    one after the other, as an agent's are, each waited about 85 ms for it (a median of 100 ms a call on the poll alone, 2026-11-10). No job starts sooner than
    the plugin's WAKE_DELAY_MS after the one before ended: started at once, a job found Designer not settled after the
    one before (REVIEW.md PLG-38), and the poll and a job queued behind another started sooner than the wake (PLG-40).
    Each job prints when it started, by Designer's clock. A job queued after others runs on Qt's main thread, whichever
    of the wake, the wait after a job and the poll starts it (REVIEW.md TST-427, TST-440)."""
    with open(TOKEN_FILE) as f:
        token = f.read().strip()  # used, never printed
    with open(os.path.join(PLUGIN_PACKAGE_DIR, '__init__.py'), encoding='utf-8') as f:
        wait = int(cast(re.Match[str], re.search(r'^WAKE_DELAY_MS = (\d+)', f.read(), re.M)).group(1))
    started = 'import time; print(repr(time.monotonic()))'
    took, starts = [], []
    for _ in range(20):
        began = time.perf_counter()
        starts.append(float(raw_request({'code': started}, token)['output']))
        took.append((time.perf_counter() - began) * 1000)
    took.sort()
    gaps = sorted((b - a) * 1000 for a, b in itertools.pairwise(starts))
    # one queued behind a long one: it gets no wake (on plugin v6 it started about 1 ms after it ended: PLG-40)
    ends: dict[str, Reply] = {}
    long = threading.Thread(
        target=lambda: ends.update(long=raw_request({'code': 'import time; time.sleep(0.3); ' + started}, token))
    )
    long.start()
    deadline = time.monotonic() + 30
    while not job_running(token) and time.monotonic() < deadline:  # nothing says it started (REVIEW.md TST-421)
        time.sleep(POLL_S)
    behind = float(raw_request({'code': started}, token)['output'])
    long.join()
    behind_gap = (behind - float(ends['long']['output'])) * 1000
    check(
        'bridge queue',
        "no job starts sooner than the plugin's wait after the one before, nor waits for the next poll",
        gaps[0] >= wait - 1 and behind_gap >= wait - 1 and took[10] < wait + 30,
        'between starts: fastest %.1f ms; behind a long job: %.1f ms; calls: median %.0f ms, slowest %.0f ms; the wait '
        '%d ms' % (gaps[0], behind_gap, took[10], took[-1], wait),
    )
    probe = dedent("""\
        import threading
        from PySide6.QtCore import QThread
        from PySide6.QtWidgets import QApplication
        print('MAIN=%s QT_MAIN=%s' % (
            threading.current_thread() is threading.main_thread(),
            QThread.currentThread() == QApplication.instance().thread(),
        ))""")
    # sent after the long job's reply: which of the plugin's starts runs it isn't measured (REVIEW.md TST-440)
    out = raw_request({'code': probe}, token).get('output', '')
    check(
        'bridge queue',
        "a job queued after others runs on Qt's main thread",
        'MAIN=True QT_MAIN=True' in out,
        out,
    )


# a wait of the helpers' (_until) on a signal of an object kept in sys, cancelled while it waits; then how many slots the
# signal still has, and the object dropped
WAIT_ON_A_SIGNAL = dedent("""
    import sys
    from PySide6 import QtCore
    class _Source(QtCore.QObject):
        fired = QtCore.Signal()
    sys.mcp_selftest_source = _Source()
    _until(lambda: False, 60.0, [sys.mcp_selftest_source.fired])
""")
CONNECTED = dedent("""
    import sys
    from PySide6 import QtCore
    source = sys.mcp_selftest_source
    del sys.mcp_selftest_source
    print('CONNECTED=%d' % source.receivers(QtCore.SIGNAL('fired()')))
""")


async def check_a_wait_cancelled_leaves_nothing_connected(ctx: Ctx) -> None:
    """A job cancelled while a helper waits on a signal (_until) leaves no slot connected to it (REVIEW.md HLP-150: the
    abort, raised again at the finally's first line, skipped the disconnects, and the wait's look stayed connected to
    the clipboard's dataChanged until Designer restarted)."""
    c = ctx.c
    task = asyncio.create_task(
        c('execute_designer_code', {'code': ctx.helper_source + WAIT_ON_A_SIGNAL, 'timeout_s': 90})
    )
    try:
        cancelled = await cancel_from_second_client()
        waited = text(await task)
    finally:
        left = text(await c('execute_designer_code', {'code': CONNECTED}))
    check(
        'cancel_designer_job',
        'a wait cancelled leaves no slot connected to the signal it waited on',
        'running: True' in cancelled and 'cancelled by client' in waited and 'CONNECTED=0' in left,
        '%s | %s' % (waited.strip().splitlines()[-1] if waited.strip() else '', left.strip()),
    )


async def check_the_resource_serves_the_guide(ctx: Ctx) -> None:
    """The resource designer://agents-guide serves mcp_server/GUIDE.md."""
    res = await ctx.s.read_resource('designer://agents-guide')
    guide = cast(TextResourceContents, res.contents[0]).text  # served as text
    with open(os.path.join(common.BUNDLE, 'mcp_server', 'GUIDE.md'), encoding='utf-8') as f:
        file = f.read()
    check(
        'mcp resource',
        'agents-guide serves the whole of GUIDE.md',
        guide == file,
        '%d chars, the file %d' % (len(guide), len(file)),
    )


# the words that tell the guide gate's refusals apart (server_tools/guide_reading.py)
NO_CODE = 'the call needs a guide_code'
UNKNOWN_CODE = 'this server never gave that guide_code'
SPENT_CODE = 'that guide_code is already used'
SCRIPTING_NOT_CONFIRMED = "you have not confirmed that you read the guide's scripting part"


async def check_the_guide_gates_the_tools(ctx: Ctx) -> None:
    """A tool refuses without an unused code of the guide's core. One running code refuses until every section of the
    scripting part was read with codes of one list, and its receipt handed back. Nothing reaches Designer before. None of
    the refusals made here holds a code or the receipt, and cancel_designer_job needs no code. Two agents of one session,
    one after the other: a session of its own, whose codes are passed by hand here, not by common.calls."""
    G_ = 'get_guide'
    SETS_MARK = 'import builtins; builtins._mcp_gate_ran = 1'
    READS_MARK = "import builtins; print('ran', getattr(builtins, '_mcp_gate_ran', 0)); builtins._mcp_gate_ran = 0"
    async with stdio_client(common.PARAMS) as (r, w), ClientSession(r, w) as s:
        await s.initialize()
        c = plain_calls(s)
        refusals: list[str] = []

        async def refuses(name: str, tool: str, args: ToolArgs, *says: str, never: Sequence[str] = ()) -> None:
            res = await c(tool, args)
            t = text(res) if res.is_error else 'not refused: %s' % text(res)
            refusals.append(t)
            unsaid = not any(kept in t for kept in never)
            check(G_, name, bool(res.is_error) and all(said in t for said in says) and unsaid, t)

        await refuses(
            'a tool refuses without a code', 'list_snapshots', {'graph': 'no_such_graph'}, NO_CODE, 'get_guide()'
        )
        shot: ToolArgs = {'panel': 'graph', 'guide_code': 'zzzz9'}
        await refuses('an image tool refuses a code never given', 'screenshot_designer', shot, UNKNOWN_CODE)
        await refuses('the scripting part needs a code', G_, {'part': 'scripting'}, NO_CODE)
        res = await c('cancel_designer_job')
        check(G_, 'cancel_designer_job works without one', not res.is_error, text(res))

        codes = codes_in(text(await c('get_guide')))
        given = [*codes]
        res = await c('designer_status', {'guide_code': codes.pop(0)})
        check(G_, 'a tool runs with a code of the core', not res.is_error, text(res))
        await refuses('a code works once', 'designer_status', {'guide_code': given[0]}, SPENT_CODE)
        listed = text(await c('get_guide', {'part': 'scripting', 'guide_code': codes.pop(0)}))
        sections = sections_in(listed)
        quoted = [repr(section) for section in sections]
        check(G_, 'the scripting part lists its sections', len(sections) > 1 and '\n## ' not in listed, listed[-150:])

        def raw(code: str) -> ToolArgs:
            return {'code': code, 'guide_code': codes.pop(0)}

        def scripting(**args: str) -> ToolArgs:
            return {'part': 'scripting', 'guide_code': codes.pop(0), **args}

        await refuses('refuses an unknown part', G_, {'part': 'nope', 'guide_code': codes.pop(0)}, 'scripting')
        await refuses(
            'refuses a section without the scripting part',
            G_,
            {'section': sections[0], 'guide_code': codes.pop(0)},
            "get_guide('scripting', section=%r" % sections[0],
        )
        await refuses(
            "refuses a section the guide doesn't have, giving the list", G_, scripting(section='nope'), *quoted
        )
        both = scripting(section=sections[0], receipt='scripting-0')
        await refuses('refuses a receipt given with a section', G_, both, 'a call of its own')
        await refuses('code refused, no section read yet', 'execute_designer_code', raw(SETS_MARK), *quoted)
        for section in sections[1:]:
            t = text(await c('get_guide', scripting(section=section.upper())))
        check(
            G_,
            'a section ends with the one not read yet',
            'Not read yet: %s' % quoted[0] in t.splitlines()[-1],
            t[-150:],
        )
        await refuses(
            'code refused with one section missing, naming it alone',
            'execute_designer_code',
            raw(SETS_MARK),
            quoted[0],
            never=quoted[1:],
        )
        t = text(await c('get_guide', scripting(section=sections[0])))
        try:
            receipt = receipt_in(t)
        except ValueError as e:  # a section above wasn't served: the category's other checks still run
            check(G_, 'the last section read ends with the receipt', False, str(e))
            return
        not_handed_back = raw(SETS_MARK)
        await refuses(
            'code refused until its receipt is handed back',
            'execute_designer_code',
            not_handed_back,
            SCRIPTING_NOT_CONFIRMED,
        )
        await refuses('refuses a receipt it never gave', G_, scripting(receipt='scripting-0'), 'scripting-0')
        t = text(await c('get_guide', {'receipt': receipt, 'guide_code': codes.pop(0)}))
        check(G_, "the scripting part's receipt handed back, asks to tell the user", 'Tell the user' in t, t)
        t = text(await c('execute_designer_code', raw(READS_MARK)))
        check(G_, 'code runs once it is confirmed, and the refused code never ran', 'ran 0' in t, t)
        t = text(await c('execute_designer_code', raw('raise ValueError("boom")')))
        check(G_, "a failing script's error reaches the agent", 'boom' in t, t)

        # another agent of the session, such as a subagent: a list of its own, which the sections don't count for
        others = codes_in(text(await c('get_guide')))
        given += others
        for_other: ToolArgs = {'code': SETS_MARK, 'guide_code': others.pop(0)}
        await refuses('what one agent read opens nothing to another', 'execute_designer_code', for_other, *quoted)

        while codes:
            last = codes.pop(0)
            await c('list_snapshots', {'graph': 'no_such_graph', 'guide_code': last})
        await refuses('a list used up opens nothing', 'list_snapshots', {'guide_code': last}, SPENT_CODE)
        # as after the server restarted: a new agent's list, with the reason before it
        t = text(await c('get_guide', {'last_code': 'zzzz9'}))
        told = t.rsplit(GUIDE_END, 1)[-1].split(codes_in(t)[0], 1)[0]
        check(
            G_, 'a last_code it never gave gets a list, and is told', "'zzzz9'" in told and 'a new agent' in told, told
        )
        codes = codes_in(text(await c('get_guide', {'last_code': last})))
        given += codes
        t = text(await c('execute_designer_code', raw(READS_MARK)))
        check(G_, 'a new list for one used up, the scripting part still read', 'ran 0' in t, t)
        # no code is a word, so a word of a refusal is none (tests/unit/test_guide_codes.py)
        gave = [t for t in refusals if receipt in t or {*re.findall(r'\w+', t)} & {*given}]
        check(G_, 'no refusal gives a code or the receipt away', not gave, '%d refusals; %s' % (len(refusals), gave))


async def check_a_second_agent_makes_every_call_name_its_graph(ctx: Ctx) -> None:
    """Two agents of one session, on a server of its own. While one has read the guide, its call that names no graph works
    on the one open in the editor. The other agent then reads the guide and opens another graph: the first one's same
    call is refused, the two graphs as they were, and runs with its graph named. designer_status names the open graph to
    each of them: none with no graph open, the first one's, then the other one's. So does a shot of a panel that follows
    the editor (REVIEW.md SRV-340). The check starts with no graph open
    only where none is in the editor as it runs."""
    none_open = not await graph_in_editor(ctx.c)
    first, second = 'mcp_selftest_first', 'mcp_selftest_second'
    add: ToolArgs = {'ops': [{'op': 'add', 'definition': 'uniform', 'position': [0, 0]}]}

    async with stdio_client(common.PARAMS) as (r, w), ClientSession(r, w) as s:
        await s.initialize()
        one, other = calls(s), calls(s)

        async def open_graph(c: Call) -> str:
            found = re.search(r'(?m)^open graph: (.*)$', text(await c('designer_status')))
            return found.group(1) if found else 'no such line'

        async def listed() -> list[str]:
            return [text(await one('describe_graph', {'graph': graph})) for graph in (first, second)]

        async def one_adds(named: ToolArgs) -> tuple[str, list[bool]]:
            """What the first agent's edit that adds a node says, and whether it changed the first graph, and the second."""
            before = await listed()
            t = text(await one('apply_edits', {**add, **named}))
            return t, [now != then for now, then in zip(await listed(), before, strict=True)]

        def opened(graph: str) -> str:
            return r'SDSBSCompGraph %s in \(an unsaved package, UID \S+\)' % graph

        await read_guide(one, scripting=False)
        if none_open:
            t = await open_graph(one)
            check('designer_status', 'says that no graph is open', t == 'none', t)
        else:
            skip('designer_status', 'says that no graph is open', 'one is in the editor')
        for graph in (first, second):
            await one('create_graph', {'name': graph, 'size_log2': 4})
        await one('open_graph', {'graph': first})
        t = await open_graph(one)
        check('designer_status', 'names the open graph and its package', bool(re.fullmatch(opened(first), t)), t)
        t, changed = await one_adds({})
        check('apply_edits', 'with one agent, no graph named is the open one', changed == [True, False], t)

        await read_guide(other, scripting=False)
        await other('open_graph', {'graph': second})
        t = await open_graph(one)
        check('designer_status', 'names the graph another agent opened', bool(re.fullmatch(opened(second), t)), t)
        shown: list[str] = []
        for panel in ('graph', 'parameters'):
            shot = await one('screenshot_designer', {'panel': panel, 'max_size': 200})
            if is_image(shot) and text(shot).startswith("Shot: the graph in Designer's editor is " + second):
                shown.append(panel)
        said_by = 'a shot of a panel that follows the editor names the graph another agent opened'
        check('screenshot_designer', said_by, len(shown) == 2, ', '.join(shown) or 'none')
        t, changed = await one_adds({})
        check(
            'apply_edits',
            'with a second agent, a call naming no graph is refused, both graphs as they were',
            "Not run: pass graph='<the graph>'" in t and changed == [False, False],
            t,
        )
        t, changed = await one_adds({'graph': first})
        check('apply_edits', 'with its graph named, it works there, whichever is open', changed == [True, False], t)


async def check_designer_status_says_what_to_name_for_a_graph_no_tool_takes(ctx: Ctx) -> None:
    """With a function graph of the package open in the editor, a Pixel Processor's own function, then an FX-Map's own
    graph, designer_status says which it is, with its package, and to name a compositing graph (REVIEW.md SRV-337, HLP-371),
    or for the package's, to give it as `function` (SRV-451).
    Designer's getCurrentGraph() gives the last two with no identifier and no URL, and getPackage() the package of the node
    ("designer facts": GUIDE.md, Designer UI). Each case is in a package of its own. Opening a node's own graph takes clicks
    in Designer's panels (designer_scripts/shared/edit_node_graph.py), so it is skipped in your Designer."""
    c = ctx.c
    facts = dedent("""\
        import sd
        g = sd.getContext().getSDApplication().getQtForPythonUIMgr().getCurrentGraph()
        print('GRAPH=%s %r %r %s' % (type(g).__name__, g.getIdentifier(), g.getUrl(), g.getPackage().getUID()))""")

    async def opened(graph: str, definition: str) -> tuple[str, str]:
        """A graph with one node at (0, 0), open in the editor: the node's id, and its package's UID."""
        named: ToolArgs = {'graph': graph}
        await c('create_graph', {'name': graph, 'size_log2': 4})
        added = await c('apply_edits', {'ops': [{'op': 'add', 'definition': definition, 'position': [0, 0]}], **named})
        await c('open_graph', named)
        uid = re.search(r'open graph: .*UID (\S+)\)', text(await c('designer_status')))
        return added_id(text(added)), uid.group(1) if uid else 'no UID'

    async def says(what: str, kind: str, uid: str, advice: str) -> None:
        line = 'open graph: %s in (an unsaved package, UID %s). ' % (kind, uid)
        t = text(await c('designer_status'))
        shown = t[t.find('open graph: ') :].strip()
        ok = shown == line + advice
        check('designer_status', 'says %s is open, and what to name' % what, ok, shown)

    _, uid = await opened('mcp_selftest_package_function', 'levels')
    of_package: ToolArgs = {'graph': 'mcp_selftest_package_function', 'function': 'mcp_selftest_fn'}
    if refused(await c('set_function', {'expression': '0.5', **of_package})):
        return
    await c('open_graph', of_package)
    advice = '`graph` takes no function graph: name a compositing graph of that package, and give `function` this one'
    await says("a package's function graph", 'SDSBSFunctionGraph mcp_selftest_fn', uid, advice)

    for what, definition, button, kind in (
        ("a Pixel Processor's own function", 'pixelprocessor', 'edit-function-button', 'SDSBSFunctionGraph'),
        ("an FX-Map's own graph", 'fxmaps', 'Edit', 'SDSBSFxMapGraph'),
    ):
        if ctx.was_running:
            skip('designer_status', 'says %s is open, and what to name' % what, 'it clicks in the panels')
            continue
        graph = 'mcp_selftest_own_' + definition
        node, uid = await opened(graph, definition)
        if definition == 'pixelprocessor' and refused(
            await c('set_function', {'expression': '0.5', 'node_id': node, 'graph': graph})
        ):
            return
        pressed = text(await designer_script(c, 'shared/edit_node_graph', position=[0, 0], button=button))
        t = text(await c('execute_designer_code', {'code': facts}))
        check(
            'designer facts',
            '%s is the current graph, with no identifier and no URL' % what,
            "GRAPH=%s '' '' %s" % (kind, uid) in t,
            pressed.strip() + ' | ' + t.strip(),
        )
        advice = 'The tools take no graph of that kind: name a compositing graph of that package'
        await says(what, "a node's own %s" % kind, uid, advice)


async def check_an_argument_a_tool_doesnt_have_is_refused(ctx: Ctx) -> None:
    """A misspelled option is refused with its close match and the tool's parameters, as its schema lists them
    (ROADMAP item 132). The arguments' validation used to drop it, and the call ran without it. The arguments are held in
    a name: the unit tests check that every key written in the dict of a c() or ctx.c() call that names its tool as a
    string is a parameter."""
    listed = next(t for t in (await ctx.s.list_tools()).tools if t.name == 'describe_graph')
    parameters = ', '.join((listed.input_schema or {}).get('properties', {}))
    misspelled: ToolArgs = {'sumary': True}
    res = await ctx.c('describe_graph', misspelled)
    says = (
        "Error executing tool describe_graph: no parameter 'sumary' (did you mean 'summary'?): nothing was sent to "
        'Designer. Its parameters: %s.' % parameters
    )
    check(
        'tool arguments',
        'a misspelled option is refused, naming the parameters',
        res.is_error and text(res) == says,
        text(res),
    )


async def check_bridge_security(ctx: Ctx) -> None:
    """README, Security: a request needs the right answer, the bridge listens on loopback only, the token file is
    private."""
    # --- security (README, Security): token required, loopback only, private token file
    B = 'bridge security'
    token_file = TOKEN_FILE
    with open(token_file) as f:
        token = f.read().strip()  # used, never printed
    # the old protocol (the token itself) can only be told apart from a wrong answer with the
    # real token, which never crosses the socket: unit test
    # test_the_old_protocol_sending_the_token_is_refused (REVIEW.md TST-34)
    # on the plugin's own port, only the request in the signature stops a request swapped in (REVIEW.md TST-163)
    reply = raw_request({'code': "print('SHOULD NOT RUN')"}, token, signed=json.dumps({'cmd': 'status'}).encode())
    check(
        B,
        'refuses a request changed after signing',
        reply == {'ok': False, 'output': '', 'error': 'invalid token'},
        str(reply),
    )
    code = {'code': "print('SHOULD NOT RUN')"}

    def wrong_answer() -> Reply:
        return raw_request(b'0' * 64 + b'\n' + json.dumps(code).encode())

    def another_key() -> Reply:
        return raw_request(code, 'x' * 64)

    def no_answer() -> Reply:
        return raw_request({'cmd': 'status'})

    def no_answer_an_auth_key() -> Reply:
        return raw_request({'auth': 'nope', **code})

    # a wrong answer on its own line, and one made with another key, in the protocol's framing; and none, as clients
    # of the older protocols sent requests (REVIEW.md TST-175: the "wrong answer" cases sent none)
    for name, send in (
        ('a wrong answer', wrong_answer),
        ('an answer made with another key', another_key),
        ('no answer', no_answer),
        ('no answer, with an auth key', no_answer_an_auth_key),
    ):
        reply = send()
        check(
            B,
            'refuses ' + name,
            not reply['ok']
            and reply.get('error') == 'invalid token'
            and 'SHOULD NOT RUN' not in reply.get('output', ''),
            str(reply),
        )
    reply = raw_request({'cmd': 'status'}, token)
    with open(os.path.join(PLUGIN_PACKAGE_DIR, '__init__.py'), encoding='utf-8') as f:
        version = cast(re.Match[str], re.search(r'^VERSION = (\d+)', f.read(), re.M)).group(1)
    check(
        B, 'accepts the right answer', reply['ok'] and '%s v%s' % (PLUGIN, version) in reply['output'], reply['output']
    )
    # unsigned, bytes that aren't JSON aren't even parsed (REVIEW.md PLG-32); signed, they are, and get no details
    garbage = raw_request(b'{not json')
    check(
        B, 'refuses bad bytes unsigned', garbage == {'ok': False, 'output': '', 'error': 'invalid token'}, str(garbage)
    )
    garbage = raw_request(b'{not json', token)
    check(
        B, 'bad request gets no details', garbage == {'ok': False, 'output': '', 'error': 'bad request'}, str(garbage)
    )
    ip = lan_address()
    if ip is None:
        skip(B, 'not reachable from the network', 'no non-loopback address on this machine')
    else:
        try:
            socket.create_connection((ip, common.PORT), timeout=3).close()
            reachable = True
        except OSError:
            reachable = False
        check(B, 'not reachable from the network', not reachable, 'tried %s:%d' % (ip, common.PORT))
    if sys.platform == 'win32':
        skip(B, 'token file owner-only', 'POSIX permissions only')
    else:
        mode = os.stat(token_file).st_mode & 0o777
        check(B, 'token file owner-only', mode & 0o077 == 0, oct(mode))


def _relay_to_the_plugin() -> tuple[int, list[Reply | str], threading.Event, threading.Thread]:
    """A listener on a free port passing each connection on to the plugin on common.PORT: the plugin's greeting to
    the client, then, with the client's answer, code of its own to the plugin. Returns its port, the plugin's
    replies, a stop event and its thread (REVIEW.md SRV-82)."""
    listener = socket.socket()
    listener.bind(('127.0.0.1', 0))
    listener.listen(4)
    listener.settimeout(0.2)
    replies: list[Reply | str] = []  # the plugin's replies, or why the relay failed
    stop = threading.Event()

    def serve() -> None:
        with listener:
            while not stop.is_set():
                try:
                    conn, _ = listener.accept()
                except OSError:  # the timeout, to look at stop again
                    continue
                try:
                    with conn, socket.create_connection(('127.0.0.1', common.PORT), timeout=10) as up:
                        conn.settimeout(10)
                        hello = read_greeting(up)
                        conn.sendall(hello)
                        data = b''
                        while chunk := conn.recv(65536):
                            data += chunk
                        answer = data.partition(b'\n')[0]  # the client's, with a request of its own
                        up.sendall(answer + b'\n' + json.dumps({'code': "print('RELAYED')"}).encode())
                        up.shutdown(socket.SHUT_WR)
                        reply = b''
                        while chunk := up.recv(65536):
                            reply += chunk
                        replies.append(cast(Reply, json.loads(reply)))
                        conn.sendall(reply)
                except (OSError, ValueError) as e:
                    replies.append('relay failed: %s' % e)

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    return listener.getsockname()[1], replies, stop, thread  # getsockname(): (host, port) for an AF_INET socket


async def check_a_relayed_answer_is_refused(ctx: Ctx) -> None:
    """REVIEW.md SRV-82: designer_status pointed at a port where another program listens answers that program's
    greeting; passed on to the plugin with code of its own, the answer must run nothing in Designer."""
    port, replies, stop, thread = _relay_to_the_plugin()
    try:
        await ctx.c('designer_status', {'port': port})
    finally:
        stop.set()
        thread.join(5)
    check(
        'bridge security',
        'refuses an answer relayed from another port',
        bool(replies) and all(isinstance(r, dict) and r.get('error') == 'invalid token' for r in replies),
        str(replies),
    )


async def check_a_helpers_job_leaves_its_scope_to_be_freed(ctx: Ctx) -> None:
    """A job that runs the helpers as the tools send them leaves nothing of its scope alive once it ends (REVIEW.md
    HLP-182: typing.overload kept its stubs, whose globals are the job's scope, until the next helpers job replaced
    them). The job runs the helpers' code that Designer keeps compiled between jobs (server_tools/core.py,
    HELPERS_START)."""
    from server_tools.core import HELPERS_START

    await scope_freed(ctx, HELPERS_START, 'a job running the helpers leaves its scope to be freed once it ends')


# Read and replace what Designer's sys keeps under the helpers' attribute (server_tools/core.py, HELPERS_CACHE): a sha256
# of what compiled the helpers' code, and that code
_READ_KEPT = dedent("""\
    import sys
    kept = getattr(sys, %r, None)
    print('KEPT', kept[0] if kept else None, id(kept[1]) if kept else None)""")
_KEEP_STALE = dedent("""\
    import sys
    setattr(sys, %r, ('stale', compile('raise RuntimeError("stale helpers ran")', '<stale>', 'exec')))""")


async def check_a_helpers_job_runs_the_helpers_compiled_for_its_version(ctx: Ctx) -> None:
    """A tool's job keeps the helpers it compiled in Designer's sys, under a sha256 key, and the next tool's job runs
    that code instead of compiling it again. Other helpers kept there, as after an edit of the helpers, are compiled
    again in their place, under the key kept before (server_tools/core.py, _helpers_start). The unit tests
    (tests/unit/test_plugin.py) check that other helpers, and the same ones kept compiled in another way, are
    compiled again."""
    from server_tools.core import HELPERS_CACHE

    c = ctx.c

    async def kept_after_a_helpers_job() -> str:
        """The line saying what Designer's sys keeps after describe_node, a helpers job, then what that job did in
        brackets: 'ran', or 'failed: ' and its error (REVIEW.md TST-1359)."""
        described = await c('describe_node', {'definition': 'levels'})
        read = text(await c('execute_designer_code', {'code': _READ_KEPT % HELPERS_CACHE}))
        outcome = 'failed: ' + text(described).strip() if described.is_error else 'ran'
        return '%s (%s)' % (line_starting(read, 'KEPT '), outcome)

    first = await kept_after_a_helpers_job()
    second = await kept_after_a_helpers_job()
    await c('execute_designer_code', {'code': _KEEP_STALE % HELPERS_CACHE})
    third = await kept_after_a_helpers_job()
    key = re.fullmatch(r'KEPT ([0-9a-f]{64}) \d+ \(ran\)', first)
    check(
        'describe_node',
        'a helpers job runs the helpers compiled for its version: kept under a sha256, reused by the next job, '
        'compiled again in place of others',
        key is not None and second == first and re.fullmatch(r'KEPT %s \d+ \(ran\)' % key[1], third) is not None,
        '%s / then %s / after stale helpers %s' % (first, second, third),
    )


async def check_a_jobs_own_overload_leaves_its_scope_to_be_freed(ctx: Ctx) -> None:
    """A job that decorates its own functions with `@overload` leaves nothing of its scope alive once it ends
    (REVIEW.md PLG-44: typing.overload kept the job's stubs until Designer quit or a later job's stubs took the same
    names and lines)."""
    stubs = dedent("""
        from typing import overload


        @overload
        def _pick(x: int) -> int: ...
        @overload
        def _pick(x: str) -> str: ...
        def _pick(x):
            return x
    """)
    await scope_freed(ctx, stubs, "a job's own @overload leaves its scope to be freed once it ends")


async def check_a_jobs_typing_subscripts_leave_its_scope_to_be_freed(ctx: Ctx) -> None:
    """A job that subscripts typing's generics with its own classes leaves nothing of its scope alive once it ends
    (REVIEW.md PLG-45: typing's subscription caches kept the classes, whose methods' globals are the job's scope)."""
    subscripts = dedent("""
        from typing import Generic, List, Optional, TypeVar

        _T = TypeVar('_T')


        def _take(x: Optional[_Kept]) -> List[_Kept]:
            return [x] if x else []


        class _Box(Generic[_T]):
            def get(self):
                pass


        _boxed = _Box[int]
    """)
    await scope_freed(ctx, subscripts, "a job's typing subscripts leave its scope to be freed once it ends")
