"""
Local script runner for Substance 3D Designer.

Listens on 127.0.0.1:PORT. On connect the plugin sends one line, {"nonce": "<32 hex digits>", "protocol": 2}.
The client replies with one line, the answer: HMAC-SHA256 in hex, keyed with the secret in
TOKEN_FILE (mode 0600), over the nonce, "\n", the port it connected to in decimal, "\n" and the
request's bytes; then the request, one JSON object in UTF-8, those bytes exactly; then it closes
its sending side. The plugin answers with one JSON reply. The token itself never crosses the
socket, so a process squatting on the port while Designer is closed can't collect it. The answer
holds for that nonce, port and request only: a program on another port that a client is pointed
at can't pass it on to run anything here, and one on this port can't send a request of its own
with it (REVIEW.md SRV-82, TST-163). The plugin checks the answer over the bytes as received,
before parsing them, so a request without the right answer is never parsed (REVIEW.md PLG-32).
The server and client/sd_run.py send nothing to a greeting of another protocol.

  run:    {"code", "path"?, "timeout"?}  -> {"ok", "output", "error"}
          Code runs on Designer's main thread, one job each time Qt's event loop runs, none
          sooner than 30 ms after the one before ended: a job reaching an idle bridge wakes that
          thread, and starts once those 30 ms are over (at once after a pause); one queued
          behind another starts when they are over too. With "timeout" (seconds) the script is aborted once it
          exceeds that time. A script ending with sys.exit(), sys.exit(0) or sys.exit(None) ends
          normally; any other exit is an error. A function the script hands `_after_reply(fn)`, a name in its scope, while
          it runs, runs on the main thread after the reply, once its send is done or failed
          (quit_designer's close: REVIEW.md SRV-151). One handed over after the script ended never runs.
          macOS, which slows a hidden or minimized Designer, doesn't while a script runs (app_nap.py).
  cancel: {"cmd": "cancel"}              -> {"ok", "output"}
          Aborts the running script (and drops queued ones).
  status: {"cmd": "status"}              -> {"ok", "output"}

Aborting works by a trace hook checked while Python code runs, so a single long call
into Designer's C++ (e.g. one graph.compute()) finishes before the abort takes effect.
A job still queued when its client gives up waiting (QUEUE_WAIT) is dropped, never run late.
"""

import contextlib
import hashlib
import hmac
import io
import json
import math
import os
import queue
import secrets
import socket
import sys
import threading
import time
import traceback
import typing
import weakref
from collections.abc import Callable
from types import FrameType, TracebackType
from typing import ParamSpec, Protocol, TypedDict

from PySide6 import QtCore

from . import app_nap

PORT = int(os.environ.get('SD_BRIDGE_PORT', '9877'))
# The name comes from this package's folder, so renaming the folders renames everything
NAME = os.path.basename(os.path.dirname(os.path.abspath(__file__)))
TOKEN_FILE = os.path.join(os.path.expanduser('~'), '.%s_token' % NAME)
QUEUE_WAIT = 900  # seconds a job may wait for Designer before it is dropped
READ_TIMEOUT = 30  # seconds to receive a whole request
MAX_REQUEST = 64 << 20  # bytes
MAX_CLIENTS = 16  # connections not yet authenticated; more are closed straight away
MAX_OUTPUT = 8 << 20  # characters of a script's output sent back (the last ones)
VERSION = 10
# Between one job's end and the next one's start: started at once (about 1 ms after), a node measured right after the
# one feeding it got no texture in 5 runs of 5; after 5 ms in 4 of 5, after 20 ms and 50 ms in none of 5 (REVIEW.md
# PLG-38). Designer's own work after a job evidently needs that moment; what it is wasn't found. So no job starts sooner
# than this after the one before ended, whichever starts it (the wake, the poll, `later`), and none waits longer for it
# (PLG-40, PLG-42).
WAKE_DELAY_MS = 30
PROTOCOL = 2  # the greeting and the answer above; the clients check it before answering
ANSWER_LENGTH = 64  # characters of the answer: an HMAC-SHA256 in hex


class Reply(TypedDict, total=False):
    """The reply to a request (module docstring); its clients read the same shape (project_constants.py, Reply)."""

    ok: bool
    output: str
    error: str


class _Box(TypedDict, total=False):
    """A queued job's shared state between its client thread and the main thread."""

    result: Reply
    started: bool
    abandoned: bool
    after: list[Callable[[], object]]  # what the job handed _after_reply, run once its reply is sent


# A JSON value, as json.loads gives it: a request and its fields before they are checked
type _Json = bool | int | float | str | list[_Json] | dict[str, _Json] | None
# (code, path, timeout, box, done): one queued script; the path is the client's, unchecked
_Job = tuple[str, _Json, float | None, _Box, threading.Event]
# sys.settrace's function: called with a frame, an event and the event's argument, it returns the function for the
# frame's next events, or None
type _TraceFunc = Callable[[FrameType, str, object], _TraceFunc | None]
_P = ParamSpec('_P')  # the parameters of a hook _run's untraced calls


class _Unraisable(Protocol):
    """What sys.unraisablehook is called with: typeshed's sys.UnraisableHookArgs, whose members it repeats, so that the
    hook it replaces takes it too. That one isn't in sys at runtime (measured on Python 3.12 and Designer's 3.13), and
    Designer's Python evaluates an annotation as its function is defined."""

    exc_type: type[BaseException]
    exc_value: BaseException | None
    exc_traceback: TracebackType | None
    err_msg: str | None
    object: object


_server: '_Server | None' = None


class ScriptAborted(BaseException):
    """Raised inside a running script when it is cancelled or exceeds its timeout."""


def _load_token() -> str:
    """The shared secret, created on first use. An empty or short file (a crash mid-write, a
    user clearing it) is replaced, since an empty secret would match an empty answer."""
    try:
        with open(TOKEN_FILE) as f:
            token = f.read().strip()
    except FileNotFoundError:
        token = ''
    if len(token) < 32:
        token = secrets.token_hex(32)
        tmp = '%s.%d.tmp' % (TOKEN_FILE, os.getpid())
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, 'w') as f:
            f.write(token)
        os.replace(tmp, TOKEN_FILE)
    if os.name == 'posix':
        os.chmod(TOKEN_FILE, 0o600)  # an existing file may have been created with looser rights
    return token


def expected_auth(token: str, nonce: str, port: int, body: bytes | memoryview) -> bytes:
    """The answer a client must send for these request bytes (module docstring), in hex. The body is hashed where it
    lies: hashing copies nothing more of a request not yet known to be signed (REVIEW.md PLG-32)."""
    mac = hmac.new(token.encode('utf-8'), b'%s\n%d\n' % (nonce.encode('ascii'), port), hashlib.sha256)
    mac.update(body)
    return mac.hexdigest().encode('ascii')


def _make_tracer(deadline: float | None, cancel: threading.Event, pending: list[bool]) -> _TraceFunc:
    """Raises ScriptAborted in the running script. Python unsets a trace function that raises
    (sys.settrace docs), so the abort fires once, and the script's finally blocks and context
    exits that run after it run to the end. An abort that lands inside a context exit's own
    Python code cuts that exit short: in UndoGroup's __exit__, before its C commit, it left the
    transaction open. One on the `with` line as the block ends, before the exit is called, skips
    the exit whole, even one written in C (REVIEW.md SRV-273, SRV-277). The server's calls commit
    out of its reach: tracing is off from their code's end to the commit (server_tools/core.py,
    _with_undo). Where Python only reports an exception (a __del__, a weakref callback, a Qt
    slot), the abort is dropped: _run's hooks set
    `pending`, and the very next traced event raises it, wherever it is: dropped again in another
    finalizer, it is re-armed again, until it lands outside one (checking only every 64th event
    could land in the callback every time, in a loop of a fixed number of events; REVIEW.md PLG-25,
    PLG-30). The plugin's own code (those hooks, the output buffer) is never traced, so the abort
    can't land there (PLG-26)."""
    ticks = [0]

    def tracer(frame: FrameType, event: str, arg: object) -> _TraceFunc | None:
        if frame.f_code.co_filename == _OWN_FILE:
            return None
        if pending[0]:
            pending[0] = False
            raise ScriptAborted('cancelled by client' if cancel.is_set() else 'timed out')
        ticks[0] += 1
        # Checking every event is cheap enough, but skip most to keep overhead low
        if ticks[0] % 64 == 0:
            if cancel.is_set():
                raise ScriptAborted('cancelled by client')
            if deadline is not None and time.monotonic() > deadline:
                raise ScriptAborted('timed out')
        return tracer

    return tracer


_OWN_FILE = _make_tracer.__code__.co_filename


class _TailBuffer(io.TextIOBase):
    """Keeps only the last MAX_OUTPUT characters a script prints, so a script printing without end
    can't exhaust memory; getvalue() says how much was cut (REVIEW.md PLG-22). The text is a list of
    pieces replaced in one assignment when trimmed, so an abort landing inside write() (the tracer
    runs here too) never leaves the kept text missing (PLG-24)."""

    parts: list[str]
    size: int
    cut: int

    def __init__(self) -> None:
        super().__init__()
        self.parts, self.size, self.cut = [], 0, 0

    def writable(self) -> bool:
        return True

    def write(self, text: str) -> int:
        self.parts.append(text)
        self.size += len(text)
        if self.size > 2 * MAX_OUTPUT:
            value = ''.join(self.parts)
            self.parts, self.size, self.cut = [value[-MAX_OUTPUT:]], MAX_OUTPUT, self.cut + len(value) - MAX_OUTPUT
        return len(text)

    def getvalue(self) -> str:
        value = ''.join(self.parts)
        cut = self.cut + max(0, len(value) - MAX_OUTPUT)
        return ('[output cut: the first %d characters are not shown]\n' % cut if cut else '') + value[-MAX_OUTPUT:]


def _run(
    code: str,
    path: _Json,
    timeout: float | None,
    cancel: threading.Event,
    after: list[Callable[[], object]] | None = None,
) -> Reply:
    buf = _TailBuffer()
    result: Reply = {'ok': True, 'output': '', 'error': ''}
    scope: dict[str, object] = {'__name__': '__main__', '__file__': path or '<%s>' % NAME}
    if after is not None:
        # what the job hands it runs on the main thread once its reply is sent (_Waker.after; REVIEW.md SRV-151)
        scope['_after_reply'] = after.append
    deadline = time.monotonic() + timeout if timeout else None
    started = time.monotonic()
    previous = sys.gettrace()
    previous_hook = sys.unraisablehook
    previous_excepthook = sys.excepthook

    def rearm() -> None:
        # the abort was dropped and the tracer unset: tracing back on, and the next traced event
        # raises it, in the script, a module it imported or a loop driven from C (REVIEW.md PLG-27,
        # PLG-30; measured on Python 3.12 and Designer's 3.13: the frames already running get their
        # events again without anything set on them)
        pending[0] = True
        sys.settrace(tracer)

    def untraced(hook: Callable[_P, object], *args: _P.args, **kwargs: _P.kwargs) -> None:
        # Python drops an exception raised in a hook, unreported to this one, so the abort must not
        # land in the previous hooks (REVIEW.md PLG-26); tracing goes back as it was: off once the
        # abort reached the script, so its cleanup runs to the end
        was = sys.gettrace()
        sys.settrace(None)
        try:
            hook(*args, **kwargs)  # no keyword arguments are given: the ParamSpec that types them needs both
        finally:
            sys.settrace(was)

    def unraisable(info: _Unraisable) -> None:  # a __del__, a weakref callback
        if isinstance(info.exc_value, ScriptAborted):
            rearm()
        else:
            untraced(previous_hook, info)

    def excepthook(kind: type[BaseException], value: BaseException, tb: TracebackType | None) -> None:
        # PySide6 reports an exception raised in a Python slot here, and emit() returns (REVIEW.md PLG-29)
        if isinstance(value, ScriptAborted):
            rearm()
        else:
            untraced(previous_excepthook, kind, value, tb)

    pending = [False]
    tracer = _make_tracer(deadline, cancel, pending)
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            # the client's path, unchecked: one that isn't a str raises TypeError here, the job's error
            compiled = compile(code, path or '<%s>' % NAME, 'exec')  # type: ignore[arg-type]
            sys.unraisablehook, sys.excepthook = unraisable, excepthook
            sys.settrace(tracer)
            try:
                exec(compiled, scope)
            finally:
                sys.settrace(previous)
                sys.unraisablehook, sys.excepthook = previous_hook, previous_excepthook
                # typing keeps some of a job's objects, and their functions have this scope as their globals. Dropping
                # them lets the scope go:
                # - typing.overload keeps each stub it decorates, under its module's name: __main__ for every job
                #   (REVIEW.md PLG-44);
                # - typing's subscription caches keep the classes a job subscripts with, as in Optional[X], List[X] or
                #   G[int] (REVIEW.md PLG-45).
                registry = getattr(typing, '_overload_registry', None)
                if isinstance(registry, dict):
                    registry.pop('__main__', None)
                for clear in getattr(typing, '_cleanups', ()):  # each cache's cache_clear
                    clear()
    except ScriptAborted as e:
        result['ok'] = False
        result['error'] = 'ScriptAborted: %s after %.1fs\n%s' % (
            e,
            time.monotonic() - started,
            traceback.format_exc(limit=-3),
        )
    except BaseException as e:
        if not (isinstance(e, SystemExit) and e.code in (None, 0)):  # sys.exit(), (0) or (None): a normal end
            result['ok'] = False
            result['error'] = traceback.format_exc()
    result['output'] = buf.getvalue()
    return result


def _fail(error: str) -> Reply:
    return {'ok': False, 'output': '', 'error': error}


def _read_request(conn: socket.socket) -> bytes:
    # one deadline for the whole request: a timeout per recv lets a client sending a byte now
    # and then hold the connection, and its buffer, forever
    deadline = time.monotonic() + READ_TIMEOUT
    data = bytearray()
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError('request not received within %ds' % READ_TIMEOUT)
        conn.settimeout(remaining)
        chunk = conn.recv(65536)
        if not chunk:
            return bytes(data)
        data += chunk
        if len(data) > MAX_REQUEST:
            raise ValueError('request too large')


class _Waker(QtCore.QObject):
    """Wakes Designer's main thread for a job reaching an idle bridge, instead of its waiting up to 100 ms for the
    timer (about 85 ms for calls one after the other, measured 2026-11-10). Emitted from a client's thread; queued, so it
    runs `drain` on the thread this was made on, Designer's main one. `delay` brings `drain` back once the wait after
    the job before is over, when `_drain` found it too soon (`later`). It holds `drain` weakly: the server holds it,
    and a cycle would keep a stopped server until a garbage collection (REVIEW.md PLG-36)."""

    wake = QtCore.Signal()
    after = QtCore.Signal()  # a reply sent: what its job handed _after_reply waits in `pending`

    def __init__(self, drain: Callable[[], None]) -> None:
        super().__init__()
        self.drain = weakref.WeakMethod(drain)  # a bound method: _Server._drain
        self.pending: queue.Queue[Callable[[], object]] = queue.Queue()
        self.delay = QtCore.QTimer(self)
        self.delay.setSingleShot(True)
        self.delay.timeout.connect(self._on_wake)
        self.wake.connect(self._on_wake, QtCore.Qt.ConnectionType.QueuedConnection)
        self.after.connect(self._on_after, QtCore.Qt.ConnectionType.QueuedConnection)

    def _on_after(self) -> None:  # a method of this QObject: run on its thread, Designer's main one
        """Runs what jobs handed _after_reply, each once, in order, once their replies were sent (REVIEW.md SRV-151:
        quit_designer closed Designer's windows 300 ms after its call, so the bridge could still reply). One that
        raises is printed to Designer's log, or into the output of a job running then; the others still run. Tracing is off meanwhile, as _run's untraced does for
        its hooks: delivered inside another job's nested event loop, they ran under that job's tracer, whose abort (a
        BaseException) left the ones after it unrun (REVIEW.md PLG-43). It goes back as it was after."""
        was = sys.gettrace()
        sys.settrace(None)
        try:
            while True:
                try:
                    then = self.pending.get_nowait()
                except queue.Empty:
                    return
                try:
                    then()
                except Exception:
                    print('[%s] an after-reply callback failed:\n%s' % (NAME, traceback.format_exc()))
        finally:
            sys.settrace(was)

    def later(self, ms: int) -> None:  # main thread only: from _drain
        self.delay.start(ms)

    def _on_wake(self) -> None:  # a method of this QObject: run on its thread
        drain = self.drain()
        if drain is not None:  # None: the server is gone
            drain()


class _Server:
    def __init__(self) -> None:
        self.token = _load_token()
        self.jobs: queue.Queue[_Job] = queue.Queue()
        self.cancel = threading.Event()
        self.lock = threading.Lock()  # dequeuing a job and marking it running happen together
        self.busy_since: float | None = None
        self.draining = False  # main thread only: _drain is running
        self.ended: float | None = None  # main thread only: when the last job ended (time.monotonic)
        self.clients = 0  # connections being served (under self.lock)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if sys.platform == 'win32':
            # SO_REUSEADDR on Windows would let a second socket bind the same port
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(('127.0.0.1', PORT))
        self.port: int = self.sock.getsockname()[1]  # what clients sign (module docstring)
        self.sock.listen(4)
        self.running = True
        # Jobs are executed on the main (Qt) thread: woken for a job reaching an idle bridge, else polled by this timer
        self.waker = _Waker(self._drain)
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self._drain)
        self.timer.start(100)
        # last: a request served before the waker existed was queued, then told "bad request" (REVIEW.md PLG-34)
        self.thread = threading.Thread(target=self._accept_loop, daemon=True)
        self.thread.start()
        print('[%s] v%d listening on 127.0.0.1:%d' % (NAME, VERSION, PORT))

    def _accept_loop(self) -> None:
        delay, last_error = 0.1, None
        while self.running:
            try:
                conn, _ = self.sock.accept()
            except OSError as e:
                if not self.running:
                    break  # type: ignore[unreachable]  # stop() closed the socket (and cleared running) meanwhile
                # a momentary error (too many open files, a connection reset before accept) must
                # not end the loop: the bridge would stop answering until Designer restarts (PLG-15).
                # One that lasts is logged once and retried less and less often (PLG-20)
                if str(e) != last_error:
                    print('[%s] accept failed (%s); still listening' % (NAME, e))
                    last_error = str(e)
                time.sleep(delay)
                delay = min(delay * 2, 5)
                continue
            delay, last_error = 0.1, None
            with self.lock:
                full = self.clients >= MAX_CLIENTS
                if not full:
                    self.clients += 1
            if full:
                conn.close()  # a thread and a buffer per connection: never without a limit
                continue
            try:
                threading.Thread(target=self._serve, args=(conn,), daemon=True).start()
            except RuntimeError:  # can't start a thread: free the slot, drop the connection
                with self.lock:
                    self.clients -= 1
                conn.close()

    def _serve(self, conn: socket.socket) -> None:
        # The slot only limits connections that haven't authenticated yet: an authenticated client
        # waiting for its queued job must not shut out cancel and status (REVIEW.md PLG-10)
        held = [True]

        def release() -> None:
            with self.lock:
                if held[0]:
                    held[0] = False
                    self.clients -= 1

        try:
            self._handle(conn, release)
        finally:
            release()

    def _control(self, cmd: _Json) -> Reply:
        if cmd == 'cancel':
            with self.lock:
                dropped = 0
                while True:
                    try:
                        _, _, _, box, done = self.jobs.get_nowait()
                    except queue.Empty:
                        break
                    box['result'] = _fail('ScriptAborted: cancelled before start')
                    done.set()
                    if not box.get('abandoned'):  # counted as status counts them (PLG-14)
                        dropped += 1
                running = self.busy_since is not None
                if running:
                    self.cancel.set()
            return {
                'ok': True,
                'output': 'cancel requested (running: %s, queued dropped: %d)' % (running, dropped),
                'error': '',
            }
        if cmd == 'status':
            since = self.busy_since  # read once: the main thread may clear it meanwhile
            busy = 'idle' if since is None else 'running for %.1fs' % (time.monotonic() - since)
            with self.lock:
                # jobs dropped after QUEUE_WAIT stay in the queue until _drain skips them
                queued: list[_Job] = list(self.jobs.queue)  # typeshed leaves Queue.queue, a deque, untyped
                waiting = sum(1 for job in queued if not job[3].get('abandoned'))
            return {'ok': True, 'output': '%s v%d: %s, %d queued' % (NAME, VERSION, busy, waiting), 'error': ''}
        return _fail('unknown cmd %r' % cmd)

    def _handle(self, conn: socket.socket, release: Callable[[], None] = lambda: None) -> None:
        after: list[Callable[[], object]] = []  # what the job handed _after_reply
        with conn:
            try:
                nonce = secrets.token_hex(16)
                conn.sendall(json.dumps({'nonce': nonce, 'protocol': PROTOCOL}).encode('utf-8') + b'\n')
                try:
                    data = _read_request(conn)
                except (ValueError, OSError):
                    reply = _fail('bad request')  # no details before authentication
                else:
                    reply = self._authorised(data, nonce, release, after)
            except Exception:
                reply = _fail('bad request')
            try:
                conn.sendall(json.dumps(reply).encode('utf-8'))
            except OSError:
                pass
        if after:  # the reply sent, or the client gone: run on the main thread
            for then in after:
                self.waker.pending.put(then)
            self.waker.after.emit()

    def _authorised(
        self,
        data: bytes,
        nonce: str,
        release: Callable[[], None] = lambda: None,
        after: list[Callable[[], object]] | None = None,
    ) -> Reply:
        """The answer checked over the bytes as received, and only then the request parsed (module docstring)."""
        end = data.find(b'\n', 0, ANSWER_LENGTH + 1)  # looked for where an answer ends, not through the whole request
        body = memoryview(data)[end + 1 :] if end >= 0 else memoryview(b'')
        answer = data[:end] if end >= 0 else b''
        if not hmac.compare_digest(answer, expected_auth(self.token, nonce, self.port, body)):
            return _fail('invalid token')
        release()
        try:
            req: _Json = json.loads(body.tobytes().decode('utf-8'))  # checked next
            if not isinstance(req, dict):
                raise ValueError
        except (ValueError, UnicodeDecodeError):
            return _fail('bad request')
        if req.get('cmd'):
            # Control commands are answered from this thread, even while a script runs
            return self._control(req['cmd'])
        timeout = req.get('timeout')
        if timeout is not None and (isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout < 0):
            return _fail('timeout must be a number of seconds, got %r' % (timeout,))
        code = req.get('code', '')
        if not isinstance(code, str):
            return _fail('code must be a string')
        done = threading.Event()
        box: _Box = {}
        with self.lock:
            if not self.running:  # stop() has emptied the queue already; nothing would run it
                return _fail('Designer is closing; the script was not run')
            # only an idle bridge wakes the main thread: a job behind another waits for the timer, so two never run
            # back to back without Qt's event loop between them (REVIEW.md PLG-13)
            idle = self.jobs.empty() and self.busy_since is None
            self.jobs.put((code, req.get('path'), timeout, box, done))
        if idle:
            self.waker.wake.emit()
        if not box.get('started') and not done.wait(QUEUE_WAIT):
            with self.lock:
                if not box.get('started'):
                    box['abandoned'] = True  # _drain skips it: never run with nobody waiting
                    return _fail('Designer was busy for %ds; the script was not run' % QUEUE_WAIT)
        done.wait()  # started: it ends by itself, by its timeout or by a cancel
        if after is not None:
            after.extend(box.get('after', []))
        return box['result']

    def _drain(self) -> None:
        # Never start a job inside the running one: two callers run this, the timer and the wake, and a job that
        # processes events lets either fire inside it (the wake starts most jobs now), so this flag is what stops it
        # (test_a_job_never_starts_inside_the_running_one; REVIEW.md PLG-35)
        if self.draining:
            return
        self.draining = True
        try:
            while True:
                with self.lock:
                    if self.jobs.empty():
                        return
                    # too soon after the job before, whoever called: back once the wait is over (REVIEW.md PLG-40);
                    # under the lock, so a job a client queues meanwhile waits too (PLG-41)
                    rest = WAKE_DELAY_MS - (time.monotonic() - self.ended) * 1000 if self.ended is not None else 0
                    if rest > 0:
                        self.waker.later(max(1, math.ceil(rest)))
                        return
                    try:
                        code, path, timeout, box, done = self.jobs.get_nowait()
                    except queue.Empty:
                        return
                    if box.get('abandoned'):
                        continue
                    box['started'] = True
                    self.cancel.clear()
                    self.busy_since = time.monotonic()
                try:
                    with app_nap.held_off():
                        box['result'] = _run(code, path, timeout, self.cancel, box.setdefault('after', []))
                except BaseException:  # _run catches the script's own errors; this is the bridge's
                    box['result'] = _fail('the bridge failed running the job:\n' + traceback.format_exc())
                finally:
                    self.busy_since = None
                    self.ended = time.monotonic()
                    done.set()  # the client always gets an answer (REVIEW.md PLG-22)
                # One job per tick: Designer's event loop runs before the next one, as two separate
                # calls (an unload, then a load) need (GUIDE.md, Portals; REVIEW.md PLG-13)
                return
        finally:
            self.draining = False

    def stop(self) -> None:
        with self.lock:
            self.running = False
        self.timer.stop()
        # both hold the server through their slots (REVIEW.md PLG-36)
        with contextlib.suppress(RuntimeError, TypeError):  # stopped before: nothing connected
            self.waker.wake.disconnect()
        self.waker.delay.stop()  # a wake on its way
        with contextlib.suppress(RuntimeError, TypeError):
            self.timer.timeout.disconnect()
        # On macOS, close() alone woke a blocked accept(), and the port could be bound at once (measured without this
        # shutdown). The shutdown is a defence for platforms where close() doesn't; none was measured
        try:
            self.sock.shutdown(socket.SHUT_RDWR)  # wakes a blocked accept(), so the port is released
        except OSError:
            pass
        try:
            self.sock.close()
        except OSError:
            pass
        # Nothing will run the queued jobs now: answer their clients instead of letting them wait
        with self.lock:
            while True:
                try:
                    _, _, _, box, done = self.jobs.get_nowait()
                except queue.Empty:
                    break
                box['result'] = _fail('Designer is closing; the script was not run')
                done.set()


def initializeSDPlugin() -> None:
    global _server
    try:
        _server = _Server()
    except OSError as e:
        print('[%s] not started: %s (port %d; is another instance running?)' % (NAME, e, PORT))


# A stopped server's Qt objects, kept: the thread that drops the server last can be a client's being served as the
# plugin unloads, and they would be destroyed there, off the main thread they belong to (REVIEW.md PLG-39)
_retired: list[QtCore.QObject] = []


def uninitializeSDPlugin() -> None:
    global _server
    if _server:
        _server.stop()
        _retired.extend((_server.timer, _server.waker))
        _server = None
