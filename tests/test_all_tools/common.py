"""What every category of the live self-test shares (each in a folder of its own: categories.py): the check/skip record, the MCP and bridge helpers,
the code snippets sent to Designer, and the summary. The run itself is in __main__.py."""

import asyncio
import base64
import hashlib
import hmac
import itertools
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import time
from collections.abc import Awaitable, Callable, Coroutine, Mapping, Sequence
from textwrap import dedent
from typing import Literal, Protocol

from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client
from mcp.types import CallToolResult

# on sys.path, the repository's root and mcp_server: test_all_tools/__init__.py
import designer_helpers
from project_constants import (  # `X as X` re-exports them
    DESIGNER_PROCESS,
    NOT_COPIED as NOT_COPIED,
    PLUGIN as PLUGIN,
    PLUGIN_PACKAGE_DIR as PLUGIN_PACKAGE_DIR,
    QUIT_FORCED_IN_SHUTDOWN as QUIT_FORCED_IN_SHUTDOWN,
    QUIT_SAMPLED as QUIT_SAMPLED,
    REPORT_FOLDERS as REPORT_FOLDERS,
    ROLLED_BACK as ROLLED_BACK,  # in a failed call's error once its step was taken back
    ROOT,
    SHORT_TEMP as SHORT_TEMP,  # where launch_designer makes the folders of a Designer it starts
    TAG_ALPHABET,
    TAG_LENGTH,
    TAG_PREFIX,
    TOKEN_FILE as TOKEN_FILE,
    Greeting,
    Json as Json,  # a tool's arguments, a bridge request
    JsonSent as JsonSent,  # the same, sent: a list[str] is one
    Reply as Reply,
    ToolArgs as ToolArgs,  # a tool's arguments, sent
    agent_designer_file,
    agent_folder_name,
    read_agent_record,
)
from test_all_tools.crash_watch import CrashWatch  # lifecycle's, kept on its Ctx

BUNDLE = ROOT  # the repository's root
helpers_source = designer_helpers.source  # the helpers as sent to Designer (used by the categories)
SERVER = os.path.join(BUNDLE, 'mcp_server', 'server.py')
TEST_GRAPH = 'mcp_selftest'
SAVED_GRAPH = 'mcp_selftest_saved'  # create_graph(save_path=...)
DUP_GRAPH = 'mcp_selftest_dup'  # two open graphs with the same identifier
EXAMPLE_GRAPH = 'mcp_selftest_trimsheet'  # examples/build_dwarf_trimsheet.py, renamed
PORT = int(os.environ.get('SD_BRIDGE_PORT', '9877'))
POLL_S = 0.1  # s between looks at a state whose change nothing says (`.claude/rules/waits.md`)
END_WAIT_S = 5  # s a Designer the run left open may take to exit after SIGTERM: a limit, then SIGKILL
# this process's whole environment: stdio_client passes a minimal one otherwise, without SD_BRIDGE_PORT, and the
# server would listen for another port than PORT (REVIEW.md TST-153)
PARAMS = StdioServerParameters(command=sys.executable, args=[SERVER], env=dict(os.environ))

results: dict[str, list[bool]] = {}
skipped: list[tuple[str, str]] = []
# when each check and skip was recorded, time.monotonic(), and its "tool: name": what the start of a front watch's
# stretch is placed between (window_server.said)
checked: list[tuple[float, str]] = []
times: dict[str, float] = {}  # seconds each category took: __main__.py's run_steps
PASS_DETAIL = 150  # characters of a passing check's detail that check() prints
# characters of a failing check's detail that check() prints. At 150, a tool's line whose outcome came last lost it
# (REVIEW.md TST-1352).
FAIL_DETAIL = 1000


def check(tool: str, name: str, ok: bool, detail: str = '') -> None:
    """Record a check and print its line: PASS or FAIL, the tool, the check's name, and its detail on one line, cut to
    PASS_DETAIL or FAIL_DETAIL characters."""
    # a condition built from a value mypy can't type may still be [] or None, like `refs and not missing` once was
    # (REVIEW.md TST-29)
    ok = bool(ok)
    results.setdefault(tool, []).append(ok)
    checked.append((time.monotonic(), '%s: %s' % (tool, name)))
    shown = detail.strip()[: PASS_DETAIL if ok else FAIL_DETAIL].replace('\n', ' / ')
    print('%s  %-22s %s | %s' % ('PASS' if ok else 'FAIL', tool, name, shown))


# how a refusal ends where Designer can do the thing and only the tool can't
BY_A_SCRIPT = '; a script can %s (search_api finds the calls)'
NO_LINE = 'no line '  # how said()'s note on a missing line starts


def said(t: str, label: str) -> str:
    """What the line of `t` starting with `label |` says after it, or a note that there is none, starting NO_LINE."""
    found = re.search(r'^%s \| (.*)$' % re.escape(label), t, re.M)
    return found.group(1) if found else '%s%r: %s' % (NO_LINE, label, t.strip()[-200:])


def expect(t: str, name: str, lines: dict[str, str]) -> None:
    """One "designer facts" check per line of `lines`, {label: what it must say}, named `name: <label>`: a facts
    script's lines, `label | what it measured`, read from its output `t`."""
    for label, expected in lines.items():
        got = said(t, label)
        check('designer facts', '%s: %s' % (name, label), got == expected, got)


def skip(tool: str, name: str, why: str) -> None:
    results.setdefault(tool, [])
    skipped.append((tool, name))
    checked.append((time.monotonic(), '%s: %s' % (tool, name)))
    print('SKIP  %-22s %s | %s' % (tool, name, why))


forced_in_shutdown: list[str] = []  # this process's normal closes forced during their shutdown, for the pool to count


def normal_close(t: str, what: str) -> bool:
    """closed_by_quit, for a check of a normal close (`what`), when the check reaches it: a quit forced during its
    shutdown is recorded, reported to the pool (its count, its folder kept: REVIEW.md TST-293), and any forced quit
    printed whole, as a check's detail is cut."""
    if 'forced' in t:
        print('      %s, its quit whole: %s' % (what, ' / '.join(t.strip().splitlines())))
    if QUIT_FORCED_IN_SHUTDOWN in t:
        forced_in_shutdown.append(what)
    return closed_by_quit(t)


def closed_by_quit(t: str) -> bool:
    """quit_designer's reply `t` says Designer quit with its close taken: not forced, or forced during its own shutdown,
    every window closed (it can hang there: server_tools/lifecycle.py, Quitting; DECISIONS.md, Bridge and quitting)."""
    return 'Designer quit after' in t and ('forced' not in t or QUIT_FORCED_IN_SHUTDOWN in t)


def text(r: CallToolResult) -> str:
    return '\n'.join(c.text for c in r.content if c.type == 'text')


def is_image(r: CallToolResult) -> bool:
    return bool(r.content) and r.content[0].type == 'image' and not r.is_error


def added_id(t: str) -> str:
    # no match raises AttributeError, which the run's except reports (REVIEW.md TST-63)
    return re.search(r'added (\d+)', t).group(1)  # type: ignore[union-attr]


def _mean_png(path: str) -> float:
    import numpy as np
    from PIL import Image

    a = np.array(Image.open(path)).astype(float)
    return float(a.mean() / (65535.0 if a.max() > 255 else 255.0))


CLOSE = 1 / 255 + 1e-3  # an 8-bit pixel's step, and a little


def near(got: list[float] | None, want: list[float], within: float = CLOSE) -> bool:
    """Whether a pixel read has the values wanted, within `within`: CLOSE by default, for an 8-bit pixel."""
    return (
        got is not None and len(got) == len(want) and all(abs(g - w) <= within for g, w in zip(got, want, strict=True))
    )


def pixel_values(t: str) -> dict[tuple[int, int], list[float]]:
    """'pixel (x,y): R=0.1, G=1e-07' lines -> {(x, y): [0.1, 1e-07]}"""
    return {
        (int(x), int(y)): [float(v) for v in re.findall(r'=([^,\s]+)', vals)]
        for x, y, vals in re.findall(r'pixel \((\d+),(\d+)\): (.*)', t)
    }


def read_greeting(sock: socket.socket) -> bytes:
    """The bridge's greeting line, as it came; ConnectionResetError when the connection closes before its end, where
    adding recv()'s b'' forever would spin (REVIEW.md TST-176). The one loop for the tests' greetings."""
    hello = b''
    while not hello.endswith(b'\n'):
        chunk = sock.recv(1024)
        if not chunk:
            raise ConnectionResetError('closed before the greeting')
        hello += chunk
    return hello


def raw_request(
    request: Mapping[str, JsonSent] | bytes, token: str | None = None, signed: bytes | None = None
) -> Reply:
    """One request straight to the bridge, bypassing the MCP server: a dict as JSON, bytes as they are. With token,
    it answers the plugin's challenge properly (the plugin's docstring: an HMAC of the nonce, the port and the bytes
    sent, on a line before them), over `signed` instead of the bytes sent when given (a request changed after
    signing); without, the request is sent alone, as clients of the older protocols sent it."""
    body = request if isinstance(request, bytes) else json.dumps(request).encode('utf-8')
    with socket.create_connection(('127.0.0.1', PORT), timeout=10) as sock:
        hello = read_greeting(sock)
        greeting: Greeting = json.loads(hello)
        nonce = greeting['nonce']
        if token:
            message = b'%s\n%d\n' % (nonce.encode(), PORT) + (body if signed is None else signed)
            body = hmac.new(token.encode(), message, hashlib.sha256).hexdigest().encode() + b'\n' + body
        sock.sendall(body)
        sock.shutdown(socket.SHUT_WR)
        data = b''
        while chunk := sock.recv(65536):
            data += chunk
    reply: Reply = json.loads(data.decode('utf-8'))
    return reply


def lan_address() -> str | None:
    """This machine's non-loopback IPv4 address, or None (a UDP connect sends no packets)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as u:
            u.connect(('192.0.2.1', 9))
            ip: str = u.getsockname()[0]
        return None if ip.startswith('127.') or ip == '0.0.0.0' else ip
    except OSError:
        return None


SD_RUN = [sys.executable, os.path.join(BUNDLE, 'client', 'sd_run.py')]  # the command-line client's command


def sd_run(*args: str, timeout: float = 60) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [*SD_RUN, *args],
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def picture(r: CallToolResult) -> str:
    """A screenshot's image as the tool sent it, base64: two alike pictures are the same text."""
    return next(x.data for x in r.content if x.type == 'image')


def image_size(r: CallToolResult) -> tuple[int, int]:
    import io

    from PIL import Image

    img = next(x for x in r.content if x.type == 'image')
    return Image.open(io.BytesIO(base64.b64decode(img.data))).size


def line_starting(t: str, start: str) -> str:
    """The first line of `t` starting with `start`, or '' when none does: a line of describe_graph's summary."""
    return next((line for line in t.splitlines() if line.startswith(start)), '')


def positions(t: str) -> dict[str, tuple[float, float]]:
    """describe_graph text -> {node id: (x, y)}"""
    return {i: (float(x), float(y)) for i, x, y in re.findall(r'^(\d+) \S+ @\((-?[\d.]+),(-?[\d.]+)\)', t, re.M)}


def clipboard_text() -> bytes:
    """The text on the clipboard (macOS: pbpaste), never printed; b'' if it holds none."""
    return subprocess.run(['pbpaste'], capture_output=True, check=True).stdout


def set_clipboard_text(data: bytes) -> None:
    """The clipboard made this text alone (macOS: pbcopy): whatever else it held is gone."""
    subprocess.run(['pbcopy'], input=data, check=True)


# Designer's library packages loaded right now (their paths), so the run can unload the ones it
# loaded itself (describe_node, add ops of library graphs) and leave the user's (REVIEW.md TST-30)
LIBRARY_PACKAGES = dedent("""\
    import os, sd
    from sd.api.sdapplication import SDApplicationPath
    app = sd.getContext().getSDApplication()
    lib = os.path.normcase(os.path.join(app.getPath(SDApplicationPath.DefaultResourcesDir), 'packages'))
    print('LIBS=' + '|'.join(sorted(p.getFilePath() for p in app.getPackageMgr().getUserPackages()
                                    if os.path.normcase(p.getFilePath() or '').startswith(lib))))""")
UNLOAD_LIBRARY_PACKAGES = dedent("""\
    import os, sd
    from sd.api.sdapplication import SDApplicationPath
    app = sd.getContext().getSDApplication()
    keep = set(%r)
    lib = os.path.normcase(os.path.join(app.getPath(SDApplicationPath.DefaultResourcesDir), 'packages'))
    for p in list(app.getPackageMgr().getUserPackages()):
        path = p.getFilePath() or ''
        if os.path.normcase(path).startswith(lib) and path not in keep:
            app.getPackageMgr().unloadUserPackage(p)
""")
# Every graph the self-test creates is named mcp_selftest...: this closes them all
CLEAN = dedent("""\
    import sd
    pm=sd.getContext().getSDApplication().getPackageMgr()
    n=0
    for p in list(pm.getUserPackages()):
        if any(r.getIdentifier().startswith('mcp_selftest') for r in p.getChildrenResources(False)):
            pm.unloadUserPackage(p); n+=1
    print('removed', n)""")
# Undo/Redo via Designer's Edit menu, scheduled to run after this call's own undo group closes (undo/edit_menu.py reads
# it back; ROADMAP item 112). undo_redo gives its code:
# - It prints Designer's state as it schedules the action (AT_SCHEDULE), and keeps it as the action fires, in
#   sys._selftest_undo_fired (None until then). Scheduling nothing, it prints why, with the state seen (NOT_FOCUSED,
#   NO_ACTION). The state is Designer's own (Qt's).
# - The action fires only while it is the one armed: UNDO_FIRED's read disarms it, and the next send arms its own. So
#   a read saying it never fired means it never will, and sending it again can't undo twice.
# - It fires only if the self-test graph is still the current one as its timer fires (REVIEW.md TST-693). Edit > Undo
#   itself reverts the newest step of Designer's one history, whichever graph is current
#   (mcp_server/designer_rollback.py). Otherwise it keeps NOT_CURRENT and the graph current then, and doesn't fire.
#   Measured, 3 of 3: another package's graph opened after the schedule read as current there, and the Undo still
#   undid the self-test graph's step, so this refuses some actions that would have landed on it.
# - It fires only while the top step of its toolbar dropdown, Undo's or Redo's, is named as the check's own call names
#   its step: the call's label, then a tag. The check has read its call's change before it sends, so that step is its
#   call's. The name is read as the rollback reads it (mcp_server/designer_rollback.py), as the timer fires. Otherwise
#   it keeps NOT_OURS and that step's name, and doesn't fire.
# - The Undo lands as Designer next processes events after the trigger, a few tens of ms later, and takes the step on
#   top then, not the one checked: a step made in that window, by the same callback or a job starting 30 ms or more
#   later, was the one undone, 8 of 8 (REVIEW.md TST-873). In the user's Designer, a step of theirs made then would be
#   undone. The self-test presses Edit > Undo to test Ctrl+Z itself, outside undo_edits on purpose (the Undo rule
#   of GUIDE.md), and the user takes that window (2026-11-25: "not a problem for me").
# - The app in front as macOS says it is read by the self-test's client (REVIEW.md TST-650): nothing runs a process in
#   Designer around the Undo (undo/edit_menu.py says what lsappinfo run there did).
UNDO_REDO = dedent("""\
    import re, sd, sys
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtWidgets import QApplication, QMenu, QWidget
    def _name(o):
        return 'none' if o is None else '%%s:%%s' %% (type(o).__name__, o.objectName())
    def _windows(menu):
        # an Edit menu has no parent: the windows of the menu bars holding it
        return '/'.join(_name(o.window()) for o in menu.menuAction().associatedObjects() if isinstance(o, QWidget))
    def _state():
        # the app's state, its active and focus windows, and each Edit menu's action found: its windows, text, enabled
        try:
            return 'app=%%s active=%%s focus=%%s menus: %%s' %% (
                QGuiApplication.applicationState().name, _name(QApplication.activeWindow()),
                _name(QGuiApplication.focusWindow()),
                ', '.join('%%s %%r enabled=%%s' %% (_windows(w), a.text(), a.isEnabled()) for w, a in found) or 'none')
        except Exception as e:  # a diagnostic, never in the way of the action
            return 'unread (%%s)' %% e
    def _current():
        # the identifier of the graph in the editor, 'none' without one
        g=sd.getContext().getSDApplication().getQtForPythonUIMgr().getCurrentGraph()
        return g.getIdentifier() if g is not None else 'none'
    _rollback={}
    exec(compile(%(rollback)r, %(rollback_file)r, 'exec'), _rollback)
    def _top():
        # the newest step's name in the toolbar's %(which)s dropdown, as the rollback reads it: None when it lists
        # none, and a text that is no call's step name when the dropdowns aren't found (REVIEW.md TST-858)
        found=_rollback['history']()
        if found is None:
            return "no Undo and Redo dropdowns of Designer's history found"
        return _rollback['_top'](found.%(dropdown)s)
    scheduled_on=_current()
    if scheduled_on!='%(graph)s':
        print('NOT_FOCUSED current=' + scheduled_on)
    else:
        found=[(w, a) for w in QApplication.instance().allWidgets() if isinstance(w, QMenu) and w.title()=='&Edit'
               for a in w.actions() if a.text()=='%(which)s']
        acts=[a for w, a in found if a.isEnabled()]
        if acts:
            # in a Designer just started, with another Designer in front, Undo of an output's fields sometimes did
            # nothing without this (8 in 8 beside one idle Designer, 3 pool runs in 4, 1 in 3 in scratch runs; with it 4 in 4); it leaves the other
            # app in front
            mw=sd.getContext().getSDApplication().getQtForPythonUIMgr().getMainWindow()
            mw.raise_()
            mw.activateWindow()
            sys._selftest_undo_armed=_armed=object()
            sys._selftest_undo_fired=None
            def _fire(armed=_armed):
                if sys._selftest_undo_armed is not armed:
                    return  # disarmed by UNDO_FIRED's read, or a later send armed its own
                current=_current()
                if current!=scheduled_on:
                    sys._selftest_undo_fired='NOT_CURRENT current=' + current
                    return
                top=_top()
                if top is None or not re.fullmatch(%(own)r, top):
                    sys._selftest_undo_fired='NOT_OURS top=%%r' %% (top,)
                    return
                sys._selftest_undo_fired=_state()
                acts[0].trigger()
            QTimer.singleShot(0, _fire)
            print('AT_SCHEDULE ' + _state())
            print('SCHEDULED')
        else:
            print('NO_ACTION ' + _state())""")
Which = Literal['Undo', 'Redo']


def own_step(label: str) -> str:
    """The pattern of the name of a call's own undo step, the call labelled `label`: the label, then a tag
    (project_constants.py, new_tag)."""
    return re.escape(label + TAG_PREFIX) + '[%s]{%d}' % (re.escape(TAG_ALPHABET), TAG_LENGTH)


def undo_redo(which: Which, label: str) -> str:
    """UNDO_REDO's code for `which`, sent through the self-test graph's Edit menu: it fires only while a step of a call
    labelled `label` tops its toolbar dropdown (own_step)."""
    from server_tools.core import ROLLBACK, ROLLBACK_FILE

    return UNDO_REDO % {
        'graph': TEST_GRAPH,
        'which': which,
        'dropdown': which.lower(),
        'own': own_step(label),
        'rollback': ROLLBACK,
        'rollback_file': ROLLBACK_FILE,
    }


# The state UNDO_REDO keeps as its action fires ('FIRED None' before), read and removed; the action is disarmed, so
# one not fired yet never fires. ARMED says whether one was armed since the last read: 'FIRED None' then says it hadn't
# fired, else nothing (REVIEW.md TST-690)
UNDO_FIRED = dedent("""\
    import sys
    print('ARMED %s' % (getattr(sys, '_selftest_undo_armed', None) is not None))
    sys._selftest_undo_armed=None
    print('FIRED %s' % sys.__dict__.pop('_selftest_undo_fired', None))""")
# The start of a short snippet: finds the graph with this identifier as g
GRAPH_OF = dedent("""\
    import sd
    g = [r for p in sd.getContext().getSDApplication().getPackageMgr().getUserPackages() for r in p.getChildrenResources(False) if r.getIdentifier() == '%s'][0]
""")
# The graph in the editor when the run starts; the graph object is kept so the end of the run can
# check that the very same graph is back in the editor (REVIEW.md TST-5)
CURRENT_GRAPH = dedent("""\
    import sd, sys
    g=sd.getContext().getSDApplication().getQtForPythonUIMgr().getCurrentGraph()
    sys._selftest_user_graph = g
    print('CURRENT=' + (g.getIdentifier() if g else ''))""")
# The graph in the editor now, for a check: nothing kept, as the run's start keeps the user's (REVIEW.md TST-271)
GRAPH_IN_EDITOR = dedent("""\
    import sd
    g=sd.getContext().getSDApplication().getQtForPythonUIMgr().getCurrentGraph()
    print('CURRENT=' + (g.getIdentifier() if g else ''))""")
# For each open package whose file is one of %r: PACKAGE, its file, the node count of each
# graph at its root and whether it has unsaved changes
PACKAGES_OPEN = dedent("""
    import sd
    from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph
    for p in sd.getContext().getSDApplication().getPackageMgr().getUserPackages():
        if p.getFilePath() in %r:
            nodes = [len(r.getNodes()) for r in p.getChildrenResources(False) if isinstance(r, SDSBSCompGraph)]
            print('PACKAGE', p.getFilePath(), nodes, p.isModified())""")
# A function graph in a folder of its own, given the package's graph, the folder's name and its own, sent after the
# helpers. A tool makes one at the package's root only
FUNCTION_IN_A_FOLDER = dedent("""
    folder = SDResourceFolder.sNew(find_graph(%r).getPackage())
    folder.setIdentifier(%r)
    fg = SDSBSFunctionGraph.sNew(folder)
    fg.setIdentifier(%r)
    fg.setOutputNode(_new_node(fg, 'sbs::function::const_float1'), True)""")
# An empty graph in a folder of its own, given as FUNCTION_IN_A_FOLDER is, sent after the helpers
IN_A_FOLDER = dedent("""
    folder = SDResourceFolder.sNew(find_graph(%r).getPackage())
    folder.setIdentifier(%r)
    SDSBSCompGraph.sNew(folder).setIdentifier(%r)""")
# In the graph %r, an instance of the graph %r, each a name or an address, sent after the helpers
INSTANCE = dedent("""
    print('ID=' + find_graph(%r).newInstanceNode(find_graph(%r)).getIdentifier())""")
# The address of the graph or the function graph there
ADDRESS_IN_EDITOR = dedent("""\
    import sd
    g=sd.getContext().getSDApplication().getQtForPythonUIMgr().getCurrentGraph()
    print('CURRENT=' + (g.getUrl().partition('?')[0] if g else 'none'))""")
# Reopens that graph object, not a graph found by name: two open graphs can share a name
SAME_GRAPH_BACK = dedent("""\
    import sd, sys
    from PySide6.QtWidgets import QApplication
    g = sys.__dict__.pop('_selftest_user_graph', None)
    app = sd.getContext().getSDApplication()
    if g is not None:
        app.getUIMgr().openResourceInEditor(g)
        QApplication.processEvents()
    cur = app.getQtForPythonUIMgr().getCurrentGraph()
    same = cur is not None and g is not None and cur.getPackage().getUID() == g.getPackage().getUID() and cur.getIdentifier() == g.getIdentifier()
    print('SAME=%s current=%s' % (same, cur.getIdentifier() if cur else None))""")

# The plugin's abort, raised as its tracer raises one: at a traced line, then no more tracing (sys.settrace's docs).
# _aborted_at(lines, call) raises it at the first of `lines` the call reaches, lines of the helpers' text
# (helper_lines), and prints ABORTED once it reached the caller. Appended to the helpers' text (REVIEW.md HLP-177)
ABORT_AT = dedent("""
    import sys as _sys


    class _Aborted(BaseException):
        pass


    def _aborted_at(lines, call):
        previous = _sys.gettrace()  # the plugin's, which watches the job's time
        here = _aborted_at.__code__.co_filename

        def tracer(frame, event, arg):
            if event == 'line' and frame.f_code.co_filename == here and frame.f_lineno in lines:
                raise _Aborted()
            return tracer

        _sys.settrace(tracer)
        try:
            call()
        except _Aborted:
            print('ABORTED')
        finally:
            _sys.settrace(previous)
""")


def helper_lines(helper_source: str, pattern: str) -> list[int]:
    """The lines of the helpers' text matching `pattern` (a regex), numbered as code appended to it runs them."""
    return [i for i, line in enumerate(helper_source.splitlines(), 1) if re.search(pattern, line)]


def agent_folder(port: int) -> str:
    """The folder launch_designer makes for the Designer it starts on `port` (its temp folder and home inside)."""
    return os.path.join(SHORT_TEMP, agent_folder_name(port))


def crash_dumps(ports: Sequence[int] = (), run_port: bool = True) -> set[str]:
    """Designer's crash dumps (Crashpad's reports, done with their upload or waiting for it: completed/ and pending/,
    REVIEW.md TST-351, and those launch_designer kept before a start), as a set of paths, each report once; empty where
    none are found. Compare them with new_dumps: a report moves to completed/ once its upload is done or skipped, and a
    start may leave only its kept copy. On macOS also those in the homes of this run's Designers (agent_folder(port)/home,
    where they write theirs): on PORT (unless run_port is False: the pool's parent has no Designer there, REVIEW.md
    TST-280) and on `ports`, never another run's beside it (REVIEW.md TST-155)."""
    if sys.platform == 'darwin':
        bases = [os.path.expanduser('~/Library/Application Support/Adobe/Adobe Substance 3D Designer')]
        homes = [os.path.join(agent_folder(port), 'home') for port in ((PORT,) if run_port else ()) + tuple(ports)]
        bases += [
            os.path.join(home, 'Library', 'Application Support', 'Adobe', 'Adobe Substance 3D Designer')
            for home in homes
        ]
    else:
        bases = [os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Adobe', 'Adobe Substance 3D Designer')]
    dumps: dict[str, str] = {}  # by file name, Crashpad's ID: one report, wherever it is
    # pending/ first: Crashpad moves a report from it to completed/, so one moving between the two listings is in
    # both, kept once, rather than in neither (REVIEW.md TST-355)
    for base, database, part in itertools.product(bases, REPORT_FOLDERS, ('pending', 'completed')):
        folder = os.path.join(base, database, part)
        if os.path.isdir(folder):
            for f in os.listdir(folder):
                dumps.setdefault(f, os.path.join(folder, f))
    return set(dumps.values())


def crash_handlers() -> list[str] | None:
    """The crash handlers running (Crashpad's: every app's that uses it, Designer's among them), each process's ID and
    command line; None when pgrep fails, as nothing is known then (REVIEW.md TST-447: its empty output read as none
    running). pgrep exits 1 when nothing matches."""
    if sys.platform != 'darwin':
        return []
    try:
        listed = subprocess.run(['pgrep', '-fl', 'crashpad_handler'], capture_output=True, text=True)
    except OSError:
        return None
    return listed.stdout.splitlines() if listed.returncode in (0, 1) else None


def dumps_may_come(ports: Sequence[int], before: set[str], run_port: bool = True) -> bool:
    """Whether a crash dump may still come from a Designer this run started (on PORT unless not `run_port`, and on
    `ports`): its crash handler still runs, its database in that Designer's home, and no dump new since `before` is
    there. Measured on macOS (2026-11-15, REVIEW.md SRV-151): at a quit the handler ends with its Designer; after a crash
    the dump is written as Adobe's crash window opens, and the handler runs as long as that window does. Elsewhere, or
    when the handlers can't be listed, nothing is known: True, and the wait runs to its limit."""
    if sys.platform != 'darwin':
        return True
    handlers = crash_handlers()
    if handlers is None:
        return True
    for port in ((PORT,) if run_port else ()) + tuple(ports):
        home = os.path.join(agent_folder(port), 'home')
        mark = '/%s/home/' % agent_folder_name(port)  # /tmp or /private/tmp, as the handler was given it
        if not any('--database=' in line and mark in line for line in handlers):
            continue
        if not {d for d in new_dumps(crash_dumps([port], run_port=False), before) if d.startswith(home)}:
            return True
    return False


def new_dumps(after: set[str], before: set[str]) -> set[str]:
    """The dumps of `after` (crash_dumps) whose reports `before` didn't hold, in any folder (REVIEW.md TST-351)."""
    held = {os.path.basename(d) for d in before}
    return {d for d in after if os.path.basename(d) not in held}


def new_crash_dumps(before: set[str], wait_s: float = 10, ports: Sequence[int] = ()) -> set[str]:
    """Crash dumps (crash_dumps(ports)) that appear within wait_s seconds (Designer writes one a few seconds after it
    goes down), compared with `before`."""
    deadline = time.time() + wait_s
    while True:
        new = new_dumps(crash_dumps(ports), before)
        if new or time.time() >= deadline:
            return new
        time.sleep(POLL_S)


def end_own_designer() -> None:
    """After a run that failed before its quit checks: the Designer the self-test started is disposable."""
    try:
        record = read_agent_record(agent_designer_file(PORT))
        pid, start = int(record['pid']), record['start']
        # the server's: its reading wrote the record (REVIEW.md SRV-92); its wait, woken by the exit (TST-421)
        from server_tools.lifecycle import _exited, _process_start

        if _process_start(pid) == start:
            os.kill(pid, signal.SIGTERM)
            if not _exited(pid, END_WAIT_S):  # its own, not any Designer: another run's may be up (REVIEW.md TST-170)
                os.kill(pid, signal.SIGKILL)
            print('ended the Designer this run started and left open:', pid)
    except Exception as e:  # a clean-up in main()'s finally: a line, not a traceback (the server's ToolError too)
        print('could not end a Designer this run left open:', e)


class NoListing(OSError):
    """Designer's processes couldn't be listed (pgrep failing or missing): not the same as none running (REVIEW.md
    INS-27; the server's _NoListing)."""


def _pgrep() -> 'subprocess.CompletedProcess[str]':
    """pgrep for Designer's process, as the server looks for it (project_constants.DESIGNER_PROCESS); NoListing when
    it fails (exit code 2 or 3; 1 is nothing found)."""
    try:
        done = subprocess.run(['pgrep', '-f', DESIGNER_PROCESS], capture_output=True, text=True)
    except OSError as e:
        raise NoListing("Designer's processes couldn't be listed: %s" % e) from e
    if done.returncode not in (0, 1):
        raise NoListing(
            "Designer's processes couldn't be listed (pgrep exit code %d: %s)" % (done.returncode, done.stderr.strip())
        )
    return done


def designer_pids() -> list[int]:
    """Designer's processes (as the server's own list; none on Windows). NoListing when they can't be listed."""
    if sys.platform == 'win32':
        return []
    return [int(pid) for pid in _pgrep().stdout.split()]


def free_port() -> int:
    """A TCP port nothing on this machine listens on now."""
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        port: int = s.getsockname()[1]
    return port


def agents_designers() -> dict[int, int]:
    """{port: process ID} of the Designers an agent started that still run, as the server sees them (its records)."""
    from server_tools.lifecycle import _agents

    return _agents()


def users_designer_running() -> bool:
    """Whether a Designer runs that no agent's record names, on any port: the user's, or one still starting. Another
    run's, on its own port, isn't one (REVIEW.md TST-170). On Windows nothing is recorded: any Designer counts."""
    if sys.platform == 'win32':
        return designer_alive()
    agents = set(agents_designers().values())
    return any(pid not in agents for pid in designer_pids())


def designer_here() -> bool:
    """Whether a Designer runs that may be on this run's port (PORT): this run's, the user's, or one still starting;
    not another run's, recorded on its own port (REVIEW.md TST-170). On Windows, any Designer."""
    if sys.platform == 'win32':
        return designer_alive()
    elsewhere = {pid for port, pid in agents_designers().items() if port != PORT}
    return any(pid not in elsewhere for pid in designer_pids())


def designer_alive() -> bool:
    """True while a Designer process exists, on any port (as the server's own check). NoListing when pgrep fails."""
    if sys.platform == 'win32':
        out = subprocess.run(
            ['tasklist', '/FI', 'IMAGENAME eq Adobe Substance 3D Designer.exe', '/FO', 'CSV', '/NH'],
            capture_output=True,
            text=True,
        ).stdout
        return '"Adobe Substance 3D Designer.exe"' in out
    return _pgrep().returncode == 0


STATE: dict[str, bool] = {'was_running': False}  # set by run(): the run used the user's own, already open Designer
# the start of a run's scratch folder's name (__main__.one_run): in a pool, the only folder so named in the worker's
# temp folder, where workers.py finds a failed worker's
SCRATCH_PREFIX = 'sd_mcp_selftest_'


class Call(Protocol):
    """ctx.c: one tool call over the run's MCP session, `c(name, args)`."""

    # A Coroutine, which asyncio.create_task takes. It yields object: what it yields goes to the event loop, never read
    # here.
    def __call__(self, name: str, args: ToolArgs | None = None, /) -> Coroutine[object, None, CallToolResult]: ...


def plain_calls(s: ClientSession) -> Call:
    """The tool calls over the session `s`, as they are."""
    return lambda name, args=None: s.call_tool(name, dict(args or {}))


def calls(s: ClientSession) -> Call:
    """The tool calls over the session `s`, as ctx.c makes them over the run's. Each takes the next guide_code of the list
    that the guide's core gave (read_guide), as an agent's calls do. Once that list is used up, the core is read again
    first. Each reading after the first is the same agent's, by its last code. Before the guide is read, a call goes
    without a code, and the server refuses it."""
    send = plain_calls(s)
    codes: list[str] = []
    last = ''  # the last code used
    one_at_a_time = asyncio.Lock()  # two calls at once would each read the core again for a list used up

    async def call(name: str, args: ToolArgs | None = None) -> CallToolResult:
        nonlocal last
        if name == 'get_guide' and not args:  # the core, read again as the same agent
            result = await send(name, {'last_code': last} if last else None)
            codes[:] = codes_in(text(result))
            return result
        if name != 'cancel_designer_job':
            async with one_at_a_time:
                if last and not codes:
                    codes[:] = codes_in(text(await send('get_guide', {'last_code': last})))
                if codes:
                    last = codes.pop(0)
                    args = {'guide_code': last, **(args or {})}
        return await send(name, args)

    return call


GUIDE_END = '\n\n---\n'  # between the guide's text and what get_guide says after it


def codes_in(t: str) -> list[str]:
    """The codes a reading of the guide's core gives, in order."""
    found = re.search(r'(?m)^[a-z2-9]{4}(?: [a-z2-9]{4})+$', t)
    if found is None:
        raise ValueError("get_guide's text holds no codes: %r" % t[-200:])
    return found.group().split()


def receipt_in(t: str) -> str:
    """The receipt that the guide's page before a first script ends with."""
    found = re.search(r"get_guide\(receipt='([^']+)', guide_code='<the next code>'\)\Z", t)
    if found is None:
        raise ValueError("get_guide's text holds no receipt: %r" % t[-200:])
    return found.group(1)


def sections_in(t: str) -> list[str]:
    """The sections of the guide that `t` lists under its last heading: its core, or its page before a first script. A line
    may name several, as the core's does for the sections that tools' descriptions name."""
    return [n for names in re.findall(r'(?m)^- \*\*(.+?):\*\*', re.split(r'\n##+ ', t)[-1]) for n in names.split(', ')]


async def read_guide(c: Call, scripting: bool = True) -> list[str]:
    """The guide read as an agent reads it, so that the tools run: the core, which gives the codes that `c` then takes
    (calls). With `scripting`, also the page before a first script, and its receipt handed back, without which the code
    tools refuse. The texts read: the core, then the page."""
    texts = [text(await c('get_guide'))]
    if scripting:
        texts.append(text(await c('get_guide', {'part': 'scripting'})))
        await c('get_guide', {'receipt': receipt_in(texts[-1])})
    return texts


Ops = list[dict[str, Json]]  # apply_edits' ops, as the checks build them


# a Designer the self-test started, hidden once it answers, so nothing of it shows on the user's screen (DECISIONS.md,
# Project rules): every category's checks passed in a Designer hidden so (2026-11-15), and the 3D shot shows its
# windows transparent for its renders; macOS only, with the helpers' text
HIDE = dedent("""
    mw = _APP.getQtForPythonUIMgr().getMainWindow()
    mac = _MacWindow(mw)
    top = mw.window()  # the top-level window: getMainWindow() is a page of it
    # held: a handle taken through a wrapper dropped at once is deleted by the next line (REVIEW.md TST-432)
    handle = top.windowHandle()
    spy = _event_signal(handle, ('Expose',))
    try:
        mac.hide()
        # off screen: macOS says it hidden, as AppKit's notification comes (HIDDEN), and Qt's expose event that the
        # window no longer is (REVIEW.md TST-421)
        _until_notified(mac, lambda: mac.hidden() and not handle.isExposed(), 3.0, HIDDEN, [spy.fired])
    finally:
        handle.removeEventFilter(spy)
    print('HIDDEN=%s' % mac.hidden())
""")


async def hide_designer(c: Call, helper_source: str) -> None:
    """Hides the Designer the self-test started (HIDE), on macOS; a refusal or a Designer still shown is said."""
    if sys.platform != 'darwin':
        return
    t = text(await c('execute_designer_code', {'code': helper_source + HIDE}))
    if 'HIDDEN=True' not in t:
        print("self-test: Designer wasn't hidden: %s" % ' / '.join(t.strip().splitlines()[-2:]))


Step = Callable[['Ctx'], Awaitable[None]]  # a category's run(ctx), one of its checks, or its prepare(ctx)


def call_failed(result: CallToolResult) -> bool:
    """Whether a tool call failed: an error result, or a Designer script's error, which the code tools give as normal
    text after `--- ERROR ---`."""
    return result.is_error or '--- ERROR ---' in text(result)


async def designer_script(c: Call, name: str, /, **args: JsonSent) -> CallToolResult:
    """Run a Designer script, name being '<category>/<script>' for <category>/designer_scripts/<script>.py, the folder
    of the category that runs it, or 'shared/<script>' for designer_scripts/shared/<script>.py, one that several run:
    Python with real logic lives in real files, which ruff and mypy check (the live-check skill).
    The keywords reach it as its ARGS. A script that raises is a failed check here, whatever the caller reads from the
    result: a traceback shows the failing source line, output token included, and a tool returns a script's error as
    normal text."""
    path = script_path(name)
    result = await c('run_designer_script', {'path': path, 'timeout_s': 120, 'args': args})
    if call_failed(result):
        print(text(result))  # a setup script discards its result: this is the only place the error shows
        check('run_designer_script', 'script %s ran' % name, False, text(result).strip().splitlines()[-1])
    return result


def script_path(name: str) -> str:
    """The file of designer_script's `name`: '<category>/<script>' or 'shared/<script>'."""
    owner, script = name.split('/')
    here = os.path.dirname(os.path.abspath(__file__))
    folder = (
        os.path.join(here, 'designer_scripts', 'shared')
        if owner == 'shared'
        else os.path.join(here, owner, 'designer_scripts')
    )
    return os.path.join(folder, script + '.py')


class Ctx:
    """What one category runs on (category_run.py): the run's session and folder, set when the run starts, and what
    the category's own preparation (<category>/preparations.py) sets for its checks. Each category gets a fresh one
    (fresh()), so none reads what another prepared; one not set raises AttributeError when read."""

    c: Call  # c(tool name, args): one tool call
    s: ClientSession
    scratch: str  # the category's temporary folder, in the run's
    helper_source: str  # the Designer helpers, sent ahead of snippets that call them
    was_running: bool  # the user's own Designer was already running
    # set by a category's preparation, for its checks: the names they read
    G: dict[str, str]  # {'graph': TEST_GRAPH}, the self-test graph
    clouds: str  # node ids (clouds -> slope blur -> levels -> output)
    slope: str
    lv: str
    out: str
    pp: str  # a Pixel Processor
    ramp: str  # a Pixel Processor whose grey ramp feeds `gradient` and `curve`
    gradient: str  # a Gradient Map node
    curve: str  # a Curve node
    vp: str  # a Value Processor
    blend: str  # a blend node
    img: str  # a bitmap node of an image to sample
    nm: str  # a normal node
    png: str  # the path of a PNG the preparation wrote
    sbs: str  # where the self-test graph was saved
    stats_before: str  # node_stats of lv, before set_link_display
    slow_colour: str  # the Uniform Color of the 3D view checks' slow graph (editor_panels_and_fit)
    fx: str  # an FX-Map node (fx_maps)

    def __init__(self, c: Call, s: ClientSession, scratch: str, helper_source: str, was_running: bool) -> None:
        self.c, self.s, self.scratch, self.helper_source, self.was_running = c, s, scratch, helper_source, was_running
        self.crash_watch: CrashWatch | None = None  # crash_watch.watching_crashes

    def fresh(self, category: str) -> 'Ctx':
        """A Ctx for one category: the run's session and Designer, a scratch folder of its own, nothing prepared."""
        scratch = os.path.join(self.scratch, category)
        os.makedirs(scratch, exist_ok=True)
        return Ctx(c=self.c, s=self.s, scratch=scratch, helper_source=self.helper_source, was_running=self.was_running)


async def described(ctx: Ctx, node_ids: list[str] | None = None) -> str:
    """describe_graph of the self-test graph, or of `node_ids`, its parameters included."""
    focus: ToolArgs = {'node_ids': node_ids} if node_ids else {}
    return text(await ctx.c('describe_graph', {'include_params': True, **focus, **ctx.G}))


async def delete_frames(c: Call, *titles: str) -> None:
    """Delete the frames of the self-test graph titled `titles`: a check's clean-up after its add_frame ops."""
    await _delete_graph_objects(c, 'frame', titles)


async def delete_comments(c: Call, *texts: str) -> None:
    """Delete the comments of the self-test graph whose text is one of `texts`, free or a node's: a check's clean-up
    after its comments."""
    await _delete_graph_objects(c, 'comment', texts)


# a frame's and a comment's sd class, and its getter of what names it: a frame's title, a comment's text
_GRAPH_OBJECTS: dict[Literal['frame', 'comment'], tuple[str, str]] = {
    'frame': ('SDGraphObjectFrame', 'getTitle'),
    'comment': ('SDGraphObjectComment', 'getDescription'),
}


async def _delete_graph_objects(c: Call, noun: Literal['frame', 'comment'], names: tuple[str, ...]) -> None:
    """Delete the self-test graph's frames or comments (`noun`) named by one of `names` (_GRAPH_OBJECTS)."""
    kind, getter = _GRAPH_OBJECTS[noun]
    code = dedent("""\
        from sd.api.%s import %s
        for o in g.getGraphObjects():
            if isinstance(o, %s) and o.%s() in %r:
                g.deleteGraphObject(o)""")
    await c('execute_designer_code', {'code': GRAPH_OF % TEST_GRAPH + code % (kind.lower(), kind, kind, getter, names)})


async def frame_descriptions(c: Call) -> list[tuple[str, str]]:
    """The self-test graph's frames, each as its title and description, sorted: describe_graph lists no description."""
    code = dedent("""\
        import json
        from sd.api.sdgraphobjectframe import SDGraphObjectFrame
        frames = [(o.getTitle(), o.getDescription()) for o in g.getGraphObjects() if isinstance(o, SDGraphObjectFrame)]
        print('FRAMES=' + json.dumps(sorted(frames)))""")
    t = text(await c('execute_designer_code', {'code': GRAPH_OF % TEST_GRAPH + code}))
    found = re.search(r'FRAMES=(.*)', t)
    frames: object = json.loads(found.group(1)) if found is not None else None
    if not (
        isinstance(frames, list)
        and all(isinstance(f, list) and len(f) == 2 and all(isinstance(v, str) for v in f) for f in frames)
    ):  # the run's except reports it, as the check can't go on (REVIEW.md TST-63)
        raise RuntimeError('the frames were not read: %s' % t.strip()[-200:])
    return [(title, said) for title, said in frames]


def object_lines(t: str) -> list[str]:
    """describe_graph's lines of frames and comments, in its order."""
    return [line for line in t.splitlines() if line.startswith(('frame "', 'comment '))]


Rect = tuple[float, float, float, float]  # left, top, right, bottom, in graph units


def drawn_rects(t: str) -> dict[str, Rect]:
    """What designer_scripts/shared/drawn_rects.py printed, `t`: where the graph view in the editor draws nodes and
    comments, and the part of the graph it shows, keyed `NODE <id>`, `COMMENT <its text as JSON writes it>` and `VIEW`.
    A script that failed is a failed check (designer_script), and its keys are missing."""
    found = re.findall(r'^(NODE \S+|COMMENT .+|VIEW) \| (\S+),(\S+),(\S+),(\S+)$', t, re.M)
    return {key: (float(left), float(top), float(right), float(bottom)) for key, left, top, right, bottom in found}


def holds(outer: Rect, inner: Rect) -> bool:
    """Whether the rectangle `outer` holds `inner` whole, edges included."""
    return outer[0] <= inner[0] and outer[1] <= inner[1] and inner[2] <= outer[2] and inner[3] <= outer[3]


class Unprepared(Exception):
    """A category's preparation couldn't build its environment: its checks don't run (category_run.py)."""


async def prepared_call(c: Call, name: str, args: ToolArgs | None = None) -> str:
    """A tool call of a preparation: its text, or Unprepared if it failed (an error result, or a Designer script's
    traceback), so a preparation records no check of its own."""
    result = await c(name, args or {})
    t = text(result)
    if call_failed(result):
        last = t.strip().splitlines()[-1] if t.strip() else 'no answer'
        raise Unprepared('%s: %s' % (name, last))
    return t


def refused(result: CallToolResult) -> bool:
    """Whether the tool refused a check's set-up call: a call whose result the check doesn't read, such as a
    set_function building the function the check then reads. A refusal is recorded as a failed check of the call's
    tool, named `<check>: a set-up refused` after the check calling refused, its detail the refusal. The check then
    returns, its `finally` still running, and the checks after it still run:
    `if refused(await c('set_function', {...})): return`. A script given to execute_designer_code that raises is one too
    (REVIEW.md TST-1438).

    A refusal thrown away showed later as another failure, its text lost, or the check passed on a function an earlier
    check left (REVIEW.md TST-1139, TST-1145). The call stays written in the check, where the unit tests' scans of the
    self-test read its arguments (tests/unit/test_server.py)."""
    if not call_failed(result):
        return False
    said = text(result).strip()
    if result.is_error:  # 'Error executing tool <tool>: <why>': the tool named once, more of `why` in the detail
        tool, _, why = said.removeprefix('Error executing tool ').partition(': ')
    else:
        tool, why = 'execute_designer_code', said.splitlines()[-1]
    check(tool, '%s: a set-up refused' % sys._getframe(1).f_code.co_name, False, why)
    return True


def snapshot_folder(graph: str) -> str:
    """The folder snapshot_graph keeps the snapshots of `graph` in."""
    root = os.environ.get('SD_SNAPSHOT_DIR') or os.path.join(os.path.expanduser('~'), '.sd_mcp', 'snapshots')
    return os.path.join(root, graph)


def remove_test_snapshots() -> None:
    """The self-test graph's snapshots (snapshot_graph's folder for TEST_GRAPH), none other."""
    shutil.rmtree(snapshot_folder(TEST_GRAPH), ignore_errors=True)


def refs(t: str) -> dict[str, str]:
    """apply_edits' result -> {ref: the id of the node added under it}."""
    return dict(re.findall(r"^\s*ref '(\w+)' = (\d+)", t, re.M))


def job_running(token: str) -> bool:
    """Whether the bridge says a job runs now: its status, which the plugin's own thread answers, a job running or not
    (`token` the bridge's, used, never printed)."""
    return 'running for' in str(raw_request({'cmd': 'status'}, token).get('output', ''))


def jobs_waiting(token: str) -> int:
    """How many jobs wait behind the one that runs, as job_running reads the bridge's status."""
    waiting = re.search(r'(\d+) queued', str(raw_request({'cmd': 'status'}, token).get('output', '')))
    return int(waiting.group(1)) if waiting else 0


def shown_by_output(name: str) -> Ops:
    """The ops that show the node of ref `name` by an output of that identifier."""
    return [
        {'op': 'add', 'definition': 'output', 'ref': 'to_' + name, 'identifier': name},
        {'op': 'connect', 'from': name, 'to': 'to_' + name, 'input': 'inputNodeOutput'},
    ]


async def exported_and_rendered(ctx: Ctx, name: str) -> tuple[str, str] | None:
    """The folders of the graph `name`'s maps: Designer's own, then those rendered from its package, saved. None when a
    call was refused."""
    c, graph = ctx.c, {'graph': name}
    exported, rendered = (os.path.join(ctx.scratch, name, folder) for folder in ('exported', 'rendered'))
    sbs = os.path.join(ctx.scratch, name + '.sbs')
    if refused(await c('export_outputs', {'output_dir': exported, **graph})):
        return None
    if refused(await c('save_package', {'graph_or_path': name, 'save_as': sbs})):
        return None
    if refused(await c('render_sbs', {'sbs_path': sbs, 'output_dir': rendered})):
        return None
    return exported, rendered


async def until_job_running(limit: float) -> None:
    """Returns once the bridge says a job runs, `limit` s at most: its status looked at every POLL_S, as nothing says a
    job started (REVIEW.md TST-421: 2 s, whatever the job did)."""
    with open(TOKEN_FILE) as f:
        token = f.read().strip()  # used, never printed
    deadline = time.monotonic() + limit
    # off the event loop, a blocking socket call: the job's own call is sent meanwhile (REVIEW.md TST-426)
    while not await asyncio.to_thread(job_running, token) and time.monotonic() < deadline:
        await asyncio.sleep(POLL_S)


async def cancel_from_second_client(limit: float = 30.0) -> str:
    """cancel_designer_job from a second client, a server of its own, once the bridge says a job runs (until_job_running,
    `limit` s at most)."""
    await until_job_running(limit)
    async with stdio_client(PARAMS) as (r, w), ClientSession(r, w) as s:
        await s.initialize()
        return text(await s.call_tool('cancel_designer_job', {}))


async def libs(c: Call) -> tuple[list[str] | None, str]:
    """(the library packages loaded now, '') or (None, the bridge's answer) on an error."""
    t = text(await c('execute_designer_code', {'code': LIBRARY_PACKAGES}))
    m = re.search(r'LIBS=(.*)', t)
    return ([l for l in m.group(1).strip().split('|') if l], '') if m else (None, t)


async def editor_graph(c: Call) -> str:
    """The identifier of the graph in the editor when the run starts ('' if none), or '' and a failed
    check if the bridge answers with an error, so the run goes on to its summary (REVIEW.md TST-59)."""
    t = text(await c('execute_designer_code', {'code': CURRENT_GRAPH}))
    m = re.search(r'CURRENT=(.*)', t)
    if m is None:
        check('self-test', 'reads the graph in the editor at the start', False, t)
    return m.group(1).strip() if m else ''


async def opened_again(c: Call, path: str) -> str:
    """Closes the package of the file `path` and opens it again: '', or a refused call's text. Refused, the close leaves
    it open, and open_package would leave it as it was."""
    if refused(r := await c('close_package', {'graph_or_path': path})):
        return text(r)
    return text(r) if refused(r := await c('open_package', {'path': path})) else ''


async def saved_and_closed(c: Call, graph_or_path: str) -> bool:
    """Saves an open package to its file and closes it. Whether both calls were taken."""
    for tool in ('save_package', 'close_package'):
        if refused(await c(tool, {'graph_or_path': graph_or_path})):
            return False
    return True


async def chained_packages(ctx: Ctx, *names: str) -> list[str]:
    """The files of a package for each of `names`, saved in the category's folder and open: one graph of that name, 16
    px, which holds an instance of the graph before it. [] if a call was refused."""
    files = [os.path.join(ctx.scratch, name + '.sbs') for name in names]
    for i, (name, file) in enumerate(zip(names, files, strict=True)):
        if refused(await ctx.c('create_graph', {'name': name, 'size_log2': 4, 'save_path': file})):
            return []
        if i:
            instance = ctx.helper_source + INSTANCE % (name, names[i - 1])
            if refused(await ctx.c('execute_designer_code', {'code': instance})):
                return []
            if refused(await ctx.c('save_package', {'graph_or_path': file})):
                return []
    return files


async def packages_open(c: Call, *files: str) -> list[str]:
    """PACKAGES_OPEN's line of each open package of `files`, without PACKAGE."""
    t = text(await c('execute_designer_code', {'code': PACKAGES_OPEN % (files,)}))
    return re.findall(r'(?m)^PACKAGE (.*)$', t)


async def graph_in_editor(c: Call) -> str:
    """The identifier of the graph in the editor now ('' if none or if the bridge answers with an error), for a check:
    unlike editor_graph, it keeps nothing."""
    m = re.search(r'CURRENT=(.*)', text(await c('execute_designer_code', {'code': GRAPH_IN_EDITOR})))
    return m.group(1).strip() if m else ''


async def address_in_editor(c: Call) -> str:
    """The address of the graph or the function graph in the editor now, 'none' without one. '' for a node's own
    function, which has none, and if the bridge answers with an error."""
    t = text(await c('execute_designer_code', {'code': ADDRESS_IN_EDITOR}))
    m = re.search(r'CURRENT=(.*)', t)
    return m.group(1).strip() if m else ''


async def library_packages(c: Call) -> list[str] | None:
    """The library packages loaded when the run starts, or None (a failed check) if the bridge
    answers with an error, so the run goes on to its summary and clean-up (REVIEW.md TST-51)."""
    found, error = await libs(c)
    if found is None:
        check('self-test', 'reads the library packages loaded at the start', False, error)
    return found


async def restore_library_packages(c: Call, libs_before: list[str] | None) -> None:
    """Unloads the library packages the run loaded and checks the user's are still there. A bridge
    error is a failed check, so the rest of the clean-up still runs (REVIEW.md TST-33)."""
    if libs_before is None:
        skip(
            'self-test',
            'leaves the library packages loaded as it found them',
            'the list at the start could not be read',
        )
        return
    loaded, error = await libs(c)
    if loaded is not None:
        await c('execute_designer_code', {'code': UNLOAD_LIBRARY_PACKAGES % libs_before})
        after, error = await libs(c)
    if loaded is None or after is None:
        check('self-test', 'leaves the library packages loaded as it found them', False, error)
        return
    check(
        'self-test',
        'leaves the library packages loaded as it found them',
        after == libs_before,
        'the run had loaded %d more; before %d, after %d: %s'
        % (
            len([l for l in loaded if l not in libs_before]),
            len(libs_before),
            len(after),
            sorted(set(after) ^ set(libs_before))[:4],
        ),
    )


def summarize(
    tools: list[str],
    results: dict[str, list[bool]],
    skipped: list[tuple[str, str]],
    times: dict[str, float] | None = None,
) -> tuple[str, bool]:
    """(summary text, ok). A tool counts as covered only with at least one check that ran; one
    whose checks were all skipped (quit_designer on Windows) is listed, and
    doesn't fail the run. Missing tools and failed checks do. `times`, the seconds per category, are listed slowest
    first."""
    ran = {t for t, v in results.items() if v}
    covered = set(tools) & ran
    only_skipped = sorted(set(tools) & (set(results) - ran))
    missing = sorted(set(tools) - set(results))
    failed = sorted(k for k, v in results.items() if not all(v))
    passed = sum(sum(v) for v in results.values())
    total = sum(len(v) for v in results.values())
    lines = [
        '%d/%d tools covered%s%s'
        % (
            len(covered),
            len(tools),
            ('; only skipped: %s' % only_skipped) if only_skipped else '',
            ('; NOT covered: %s' % missing) if missing else '',
        ),
        'checks passed: %d/%d; skipped: %d; tools with failures: %s'
        % (passed, total, len(skipped), ', '.join(failed) or 'none'),
    ]
    if times:
        lines.append('time per category, slowest first (total %.1f s):' % sum(times.values()))
        lines += ['%7.1f s  %s' % (seconds, name) for name, seconds in sorted(times.items(), key=lambda t: -t[1])]
    return '\n'.join(lines), not failed and not missing
