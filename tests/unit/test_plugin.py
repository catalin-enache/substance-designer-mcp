"""The bridge plugin's server, run outside Designer: Qt's timer is replaced by a thread that
drains the job queue, everything else (sockets, authentication, queue, timeouts) is real."""

import builtins
import gc
import hashlib
import hmac
import json
import os
import queue
import re
import socket
import stat
import sys
import threading
import time
import types
import typing
from collections.abc import Callable, Iterator, Mapping, Sequence
from pathlib import Path
from textwrap import dedent
from typing import Protocol, TypedDict, Unpack, cast

import pytest
from aborts import Tracer
from history_fakes import GroupEvent, Recorded, group_events, install_sd

import project_constants
from conftest import ROOT, DumpOptions, LoadOptions, load_plugin, patch_server, server
from project_constants import NONCE, PLUGIN_PACKAGE_DIR, Greeting, Json, JsonSent, Reply


class _Box(TypedDict, total=False):
    """A queued job's state, the plugin's _Box. The plugin can't be imported here: its module's name may not be written
    out (test_constants.py)."""

    result: Reply
    started: bool
    abandoned: bool
    after: list[Callable[[], object]]


# The plugin's _Job, a queued script: (code, path, timeout, box, done); the path is the client's, unchecked.
_Job = tuple[str, Json, float | None, _Box, threading.Event]


class _PluginWaker(Protocol):
    """The plugin's _Waker as the tests run it: its signals and its timer are this file's fakes."""

    wake: '_FakeSignal'
    after: '_FakeSignal'
    delay: '_FakeTimer'
    pending: queue.Queue[Callable[[], object]]  # what jobs handed _after_reply; their results are dropped

    def _on_after(self) -> None: ...

    def _on_wake(self) -> None: ...


class _Authorised(Protocol):
    """The plugin's _Server._authorised, which a test replaces."""

    def __call__(
        self,
        data: bytes,
        nonce: str,
        release: Callable[[], None] = ...,
        after: list[Callable[[], object]] | None = None,
    ) -> Reply: ...


class _PluginServer(Protocol):
    """The members of the plugin's _Server that the tests use. In the tests, its Qt parts are this file's fakes. The
    plugin can't be imported here for its own type: _Box says why."""

    token: str
    jobs: queue.Queue[_Job]
    cancel: threading.Event
    busy_since: float | None
    ended: float | None
    sock: socket.socket
    waker: _PluginWaker
    timer: '_FakeTimer'
    thread: threading.Thread
    _authorised: _Authorised  # a method, which a test replaces

    def _drain(self) -> None: ...

    def stop(self) -> None: ...

    def _handle(self, conn: socket.socket, release: Callable[[], None] = ...) -> None: ...

    def _control(self, cmd: Json) -> Reply: ...


# the bridge fixture: the plugin, its _Server, the drain switch
Bridge = tuple[types.ModuleType, _PluginServer, dict[str, bool]]


class _ClientSend(Protocol):
    """The send function of a client (_client): a request and the seconds to wait for its reply. The tests send
    requests the clients' own types refuse (no path, a stray key): each client sends any JSON object."""

    def __call__(self, request: Mapping[str, JsonSent], wait: float) -> Reply: ...


class _FakeTimer:
    def __init__(self, parent: '_FakeQObject | None' = None) -> None:
        self.timeout = _FakeSignal()  # connected to, never emitted: the tests call _drain themselves
        self.single_shot, self.interval_ms, self.active = False, 0, False

    def setSingleShot(self, single: bool) -> None:
        self.single_shot = single

    def setInterval(self, ms: int) -> None:
        self.interval_ms = ms

    def start(self, ms: int | None = None) -> None:
        if ms is not None:
            self.interval_ms = ms
        self.active = True

    def stop(self) -> None:
        self.active = False


class _FakeSignal:
    """A Qt signal: what was connected, how, and how often it was emitted."""

    def __init__(self) -> None:
        self.slots: list[tuple[Callable[[], object], str | None]] = []  # kind: the fake Qt's QueuedConnection, a str
        self.emitted = 0

    def connect(self, slot: Callable[[], object], kind: str | None = None) -> None:
        self.slots.append((slot, kind))

    def disconnect(self) -> None:
        self.slots.clear()

    def emit(self) -> None:
        self.emitted += 1


class _FakeQObject:
    def __init__(self) -> None:
        pass


def _fake_signal() -> _FakeSignal:  # one per class, as each test loads the plugin afresh
    return _FakeSignal()


def read_greeting(sock: socket.socket) -> bytes:
    """The self-test's (tests/test_all_tools/common.py): one loop for every test's greeting, ending at EOF (REVIEW.md
    TST-176)."""
    tests_dir = os.path.join(ROOT, 'tests')
    if tests_dir not in sys.path:
        sys.path.insert(0, tests_dir)
    from test_all_tools.common import read_greeting as read

    return read(sock)


@pytest.fixture
def plugin(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> types.ModuleType:
    qtcore = types.SimpleNamespace(
        QTimer=_FakeTimer,
        QObject=_FakeQObject,
        Signal=_fake_signal,
        Qt=types.SimpleNamespace(ConnectionType=types.SimpleNamespace(QueuedConnection='queued')),
    )
    module = load_plugin(monkeypatch, qtcore)
    # tests patch its names with monkeypatch.setitem(vars(module), ...): the same as setattr for a module,
    # but PyCharm checks setattr's name against the fixture function and reports it missing
    vars(module)['TOKEN_FILE'] = str(tmp_path / 'token')
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        vars(module)['PORT'] = probe.getsockname()[1]
    nap = vars(module.app_nap)
    # what it asks of macOS as a job runs, never asked here: each message, in order, as its selector, its receiver, its
    # arguments and the answer
    nap['asked'] = []

    def send(receiver: int | None, selector: str, *arguments: int | bytes) -> int:
        answer = 100 + len(nap['asked'])  # an object, another for each message
        nap['asked'].append((selector, receiver, arguments, answer))
        return answer

    nap['_class'], nap['_send'] = lambda name: 1, send
    return module


@pytest.fixture
def bridge(plugin: types.ModuleType) -> Iterator[Bridge]:
    srv = plugin._Server()
    draining = {'on': True}

    def drain() -> None:  # stands in for the QTimer on Designer's main thread
        while draining['on']:
            srv._drain()
            time.sleep(0.01)

    thread = threading.Thread(target=drain, daemon=True)
    thread.start()
    yield plugin, srv, draining
    draining['on'] = False
    srv.stop()


PROTOCOL = 2  # the bridge protocol the clients and the plugin speak (plugin docstring)


def _sign(token: str, nonce: str, port: int, body: bytes) -> str:
    """The client's answer, written from the plugin's docstring (not taken from its code): HMAC-SHA256 with the token
    over the nonce, a newline, the port connected to, a newline and the request's bytes as sent (REVIEW.md PLG-32)."""
    return hmac.new(token.encode(), b'%s\n%d\n' % (nonce.encode(), port) + body, hashlib.sha256).hexdigest()


def _signed(token: str, nonce: str, port: int, body: bytes) -> bytes:
    """What a client sends: the answer on a line of its own, then the request's bytes."""
    return _sign(token, nonce, port, body).encode() + b'\n' + body


def _call(
    plugin: types.ModuleType,
    request: Mapping[str, JsonSent] | None,
    token: str | None = None,
    raw: bytes | None = None,
    sign_empty: bool = False,
    sign_raw: bool = False,
) -> Reply:
    """One request; token=None uses the real token, raw sends these bytes instead of JSON (signed with the real
    token when sign_raw); sign_empty signs with an empty token over the nonce sent (a client guessing one). Without
    a token the request goes as JSON alone, as clients of the older protocols sent it."""
    with socket.create_connection(('127.0.0.1', plugin.PORT), timeout=10) as s:
        hello = read_greeting(s)
        greeting: Greeting = json.loads(hello)
        nonce = greeting['nonce']
        secret = token if token is not None else Path(plugin.TOKEN_FILE).read_text().strip()
        if raw is None:
            raw = json.dumps(request).encode()
            if secret or sign_empty:
                raw = _signed(secret, nonce, plugin.PORT, raw)
        elif sign_raw:
            raw = _signed(secret, nonce, plugin.PORT, raw)
        s.sendall(raw)
        s.shutdown(socket.SHUT_WR)
        data = b''
        while chunk := s.recv(65536):
            data += chunk
    reply: Reply = json.loads(data)
    return reply


# ---- token file
def test_token_created_owner_only(plugin: types.ModuleType) -> None:
    token = plugin._load_token()
    assert len(token) == 64 and Path(plugin.TOKEN_FILE).read_text() == token
    if os.name == 'posix':
        assert stat.S_IMODE(os.stat(plugin.TOKEN_FILE).st_mode) == 0o600


@pytest.mark.parametrize('content', ['', '   \n', 'short'])
def test_empty_or_short_token_is_replaced(plugin: types.ModuleType, content: str) -> None:
    with open(plugin.TOKEN_FILE, 'w') as f:
        f.write(content)
    token = plugin._load_token()
    assert len(token) == 64 and Path(plugin.TOKEN_FILE).read_text() == token


def test_good_token_kept_and_permissions_tightened(plugin: types.ModuleType) -> None:
    with open(plugin.TOKEN_FILE, 'w') as f:
        f.write('a' * 64)
    os.chmod(plugin.TOKEN_FILE, 0o644)
    assert plugin._load_token() == 'a' * 64
    if os.name == 'posix':
        assert stat.S_IMODE(os.stat(plugin.TOKEN_FILE).st_mode) == 0o600


# ---- authentication
def test_runs_code_with_the_right_answer(bridge: Bridge) -> None:
    plugin, _, _ = bridge
    reply = _call(plugin, {'code': 'print(6 * 7)'})
    assert reply == {'ok': True, 'output': '42\n', 'error': ''}


CODE = {'code': "print('RAN')"}
# a wrong answer on its own line, and one made with another key, in the protocol's framing (REVIEW.md TST-175: none of
# these sent one); and none, as clients of the older protocols sent requests
NO_RIGHT_ANSWER: dict[str, Callable[[types.ModuleType], Reply]] = {
    'a wrong answer': lambda plugin: _call(plugin, None, raw=b'0' * 64 + b'\n' + json.dumps(CODE).encode()),
    'an answer made with another key': lambda plugin: _call(plugin, CODE, token='x' * 64),
    'no answer': lambda plugin: _call(plugin, CODE, token=''),
    'no answer, an auth key': lambda plugin: _call(plugin, {**CODE, 'auth': 'x' * 64}, token=''),
    'no answer, an empty auth key': lambda plugin: _call(plugin, {'cmd': 'status', 'auth': ''}, token=''),
}


@pytest.mark.parametrize('case', NO_RIGHT_ANSWER)
def test_refuses_without_the_right_answer(bridge: Bridge, case: str) -> None:
    plugin, _, _ = bridge
    assert NO_RIGHT_ANSWER[case](plugin) == {'ok': False, 'output': '', 'error': 'invalid token'}


def test_nothing_is_parsed_before_the_signature_checks_out(bridge: Bridge, monkeypatch: pytest.MonkeyPatch) -> None:
    # REVIEW.md PLG-32: parsing and re-serialising an unsigned request made Designer hold several times its size
    # for a program without the token; checked over the bytes as sent, it is neither parsed nor serialised
    plugin, _, _ = bridge
    seen: list[str] = []
    real_loads, real_dumps = json.loads, json.dumps

    def loads(
        text: str | bytes | bytearray, **kwargs: Unpack[LoadOptions]
    ) -> object:  # object: a hook can return any value
        if b'UNSIGNED' in (text if isinstance(text, (bytes, bytearray)) else str(text).encode()):
            seen.append('loads')
        return real_loads(text, **kwargs)

    def dumps(obj: object, **kwargs: Unpack[DumpOptions]) -> str:
        out = real_dumps(obj, **kwargs)
        if 'UNSIGNED' in out:
            seen.append('dumps')
        return out

    monkeypatch.setattr(json, 'loads', loads)
    monkeypatch.setattr(json, 'dumps', dumps)
    body = real_dumps({'code': "print('UNSIGNED')"}).encode()
    reply = _call(plugin, None, raw=b'0' * 64 + b'\n' + body)
    assert seen == [], 'the unsigned request was %s before its signature was checked' % ' and '.join(seen)
    assert reply == {'ok': False, 'output': '', 'error': 'invalid token'}


def test_a_request_changed_after_signing_is_refused(bridge: Bridge) -> None:
    # REVIEW.md TST-163: on the plugin's own port (a program holding the client's connection from before Designer
    # bound it), only the request in the signature stops a request of its own with the client's answer
    plugin, _, _ = bridge
    token = Path(plugin.TOKEN_FILE).read_text().strip()
    with socket.create_connection(('127.0.0.1', plugin.PORT), timeout=10) as s:
        hello = read_greeting(s)
        greeting: Greeting = json.loads(hello)
        nonce = greeting['nonce']
        answer = _sign(token, nonce, plugin.PORT, json.dumps({'code': "print('MINE')"}).encode())
        s.sendall(answer.encode() + b'\n' + json.dumps({'code': "print('THEIRS')"}).encode())
        s.shutdown(socket.SHUT_WR)
        data = b''
        while chunk := s.recv(65536):
            data += chunk
    assert json.loads(data) == {'ok': False, 'output': '', 'error': 'invalid token'}


def test_the_old_protocol_sending_the_token_is_refused(bridge: Bridge) -> None:
    plugin, _, _ = bridge
    token = Path(plugin.TOKEN_FILE).read_text().strip()
    assert _call(plugin, {'cmd': 'status', 'token': token}, token='')['error'] == 'invalid token'


def test_the_answer_of_the_older_protocol_is_refused(bridge: Bridge) -> None:
    # README: a server older than the plugin gets "invalid token" (its answer was HMAC(token, nonce) alone)
    plugin, _, _ = bridge
    token = Path(plugin.TOKEN_FILE).read_text().strip()
    with socket.create_connection(('127.0.0.1', plugin.PORT), timeout=10) as s:
        hello = read_greeting(s)
        greeting: Greeting = json.loads(hello)
        old = hmac.new(token.encode(), greeting['nonce'].encode(), hashlib.sha256).hexdigest()
        s.sendall(json.dumps({'code': "print('RAN')", 'auth': old}).encode())
        s.shutdown(socket.SHUT_WR)
        data = b''
        while chunk := s.recv(65536):
            data += chunk
    assert json.loads(data) == {'ok': False, 'output': '', 'error': 'invalid token'}


def test_an_empty_token_file_does_not_open_the_bridge(plugin: types.ModuleType) -> None:
    open(plugin.TOKEN_FILE, 'w').close()
    srv = plugin._Server()
    try:
        # signed with the empty token over this connection's own nonce: what would match if the
        # bridge kept an empty token (a fixed nonce never matches, whatever the token: REVIEW.md TST-95)
        assert _call(plugin, {'cmd': 'status'}, token='', sign_empty=True)['error'] == 'invalid token'
    finally:
        srv.stop()


def test_clients_never_send_the_token(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # a squatter on the port only ever sees an HMAC (with the token) of its own nonce, the port and the request
    token_file = tmp_path / 'token'
    token_file.write_text('s' * 64)
    patch_server(monkeypatch, 'TOKEN_FILE', str(token_file))
    listener = socket.socket()
    listener.bind(('127.0.0.1', 0))
    listener.listen(1)
    patch_server(monkeypatch, 'PORT', listener.getsockname()[1])
    seen: dict[str, bytes] = {}

    def squat() -> None:
        conn, _ = listener.accept()
        with conn:
            conn.sendall(b'{"nonce": "%s", "protocol": %d}\n' % (b'ab' * 16, PROTOCOL))  # a nonce of the plugin's form
            data = b''
            while chunk := conn.recv(65536):
                data += chunk
            seen['request'] = data
            conn.sendall(b'{"ok": true, "output": "", "error": ""}')

    thread = threading.Thread(target=squat)
    thread.start()
    server._send({'cmd': 'status'}, wait=5)
    thread.join(5)
    listener.close()
    assert b's' * 64 not in seen['request']
    auth, _, body = seen['request'].partition(b'\n')
    assert auth.decode() == _sign('s' * 64, 'ab' * 16, server.PORT, body) and json.loads(body) == {'cmd': 'status'}


def _client(monkeypatch: pytest.MonkeyPatch, client: str, token_file: str, port: int) -> _ClientSend:
    """The send function of one of the clients (the server, client/sd_run.py, the self-test's raw_request), set to
    use this token file and port."""
    if client == 'sd_run':
        monkeypatch.syspath_prepend(os.path.join(ROOT, 'client'))
        import sd_run

        monkeypatch.setitem(vars(sd_run), 'TOKEN_FILE', token_file)
        monkeypatch.setitem(vars(sd_run), 'PORT', port)
        return cast(_ClientSend, sd_run.send)
    if client == 'raw_request':
        monkeypatch.syspath_prepend(os.path.join(ROOT, 'tests'))
        from test_all_tools import common

        monkeypatch.setitem(vars(common), 'PORT', port)
        token = Path(token_file).read_text().strip()
        return lambda request, wait: common.raw_request(request, token)
    patch_server(monkeypatch, 'TOKEN_FILE', token_file)
    patch_server(monkeypatch, 'PORT', port)
    return cast(_ClientSend, server._send)


@pytest.mark.parametrize('client', ['sd_run', 'server', 'raw_request'])
def test_every_client_speaks_the_plugins_protocol(bridge: Bridge, monkeypatch: pytest.MonkeyPatch, client: str) -> None:
    # README says the unit tests cover the clients' protocol: each client against the real plugin
    # server (REVIEW.md TST-8; sd_run.py was only exercised by the live self-test), with non-ASCII code and a
    # fractional timeout
    plugin, _, _ = bridge
    send = _client(monkeypatch, client, plugin.TOKEN_FILE, plugin.PORT)
    assert send({'code': 'print(6 * 7)'}, 10) == {'ok': True, 'output': '42\n', 'error': ''}
    assert send({'code': "print('\u00e9\u4e2d')", 'timeout': 30.5}, 10)['output'] == '\u00e9\u4e2d\n'
    assert send({'cmd': 'status'}, 10)['ok']


def test_the_clients_know_the_plugins_protocol(plugin: types.ModuleType) -> None:
    # the plugin can't import project_constants (it is installed on its own): the two numbers must match
    assert plugin.PROTOCOL == PROTOCOL == project_constants.BRIDGE_PROTOCOL


def test_raw_request_signs_a_stray_auth_key_with_the_rest(bridge: Bridge, monkeypatch: pytest.MonkeyPatch) -> None:
    # REVIEW.md TST-167: an "auth" key in the request was signed and then refused; the answer now travels on a line of
    # its own over the bytes sent (PLG-32), so the key is one more field, signed with the others and not read
    plugin, _, _ = bridge
    send = _client(monkeypatch, 'raw_request', plugin.TOKEN_FILE, plugin.PORT)
    assert send({'cmd': 'status', 'auth': 'stale'}, 10)['ok']


def test_the_greeting_names_the_protocol(bridge: Bridge) -> None:
    plugin, _, _ = bridge
    with socket.create_connection(('127.0.0.1', plugin.PORT), timeout=10) as s:
        hello = read_greeting(s)
    greeting: Greeting = json.loads(hello)
    # the form the clients accept, and nothing else (REVIEW.md SRV-94)
    assert greeting['protocol'] == PROTOCOL and NONCE.fullmatch(greeting['nonce'])


def _relay(plugin_port: int, swap: bool) -> tuple[int, list[Reply], Callable[[], None]]:
    """A listener on a port of its own that passes every connection on to the plugin (REVIEW.md SRV-82): the
    plugin's greeting to the client, the client's request to the plugin (with "code" swapped for its own when swap),
    and the plugin's reply back. Returns its port, the plugin's replies and a stop function."""
    listener = socket.socket()
    listener.bind(('127.0.0.1', 0))
    listener.listen(4)
    listener.settimeout(0.2)
    replies: list[Reply] = []
    stopped = threading.Event()

    def pass_on(conn: socket.socket) -> None:
        with conn, socket.create_connection(('127.0.0.1', plugin_port), timeout=10) as up:
            hello = read_greeting(up)
            conn.sendall(hello)
            data = b''
            while chunk := conn.recv(65536):
                data += chunk
            if swap:  # the client's answer, with a request of its own
                data = data.partition(b'\n')[0] + b'\n' + json.dumps({'code': "print('RELAYED')"}).encode()
            up.sendall(data)
            up.shutdown(socket.SHUT_WR)
            reply = b''
            while chunk := up.recv(65536):
                reply += chunk
            replies.append(json.loads(reply))
            conn.sendall(reply)

    def serve() -> None:
        while not stopped.is_set():
            try:
                conn, _ = listener.accept()
            except OSError:  # the timeout, to look at stopped again
                continue
            conn.settimeout(10)
            pass_on(conn)

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()

    def stop() -> None:
        stopped.set()
        thread.join(5)
        listener.close()

    return listener.getsockname()[1], replies, stop


@pytest.mark.parametrize('swap', [False, True], ids=['as sent', 'code swapped'])
@pytest.mark.parametrize('client', ['sd_run', 'server'])
def test_an_answer_relayed_from_another_port_is_refused(
    bridge: Bridge, monkeypatch: pytest.MonkeyPatch, client: str, swap: bool
) -> None:
    # REVIEW.md SRV-82: a client pointed at a port where another program listens (designer_status(port=...), an
    # SD_BRIDGE_PORT set to it) answers that program's greeting; passed on to the real plugin, the answer must not
    # run anything there, neither the client's request nor the program's own code
    plugin, _, _ = bridge
    relay_port, replies, stop = _relay(plugin.PORT, swap)
    try:
        _client(monkeypatch, client, plugin.TOKEN_FILE, relay_port)({'code': "print('MINE')"}, 10)
    finally:
        stop()
    assert replies == [{'ok': False, 'output': '', 'error': 'invalid token'}]


@pytest.mark.parametrize('swap', [False, True], ids=['as sent', 'code swapped'])
def test_an_answer_relayed_from_the_port_a_tool_was_given_is_refused(
    bridge: Bridge, monkeypatch: pytest.MonkeyPatch, swap: bool
) -> None:
    # REVIEW.md TST-174: as above, but the way the tools reach another port, `port=` on the call, with the server's own
    # PORT left at the real plugin: what is signed is the port connected to, not PORT
    plugin, _, _ = bridge
    patch_server(monkeypatch, 'TOKEN_FILE', plugin.TOKEN_FILE)
    patch_server(monkeypatch, 'PORT', plugin.PORT)
    relay_port, replies, stop = _relay(plugin.PORT, swap)
    try:
        server._send({'code': "print('MINE')"}, 10, port=relay_port)
    finally:
        stop()
    assert replies == [{'ok': False, 'output': '', 'error': 'invalid token'}]


@pytest.mark.parametrize(
    'greeting',
    # older: no protocol named; newer: a greeting of its own, here without a nonce (REVIEW.md SRV-88: the nonce was
    # read first, so a KeyError hid the protocol)
    [b'{"nonce": "n1"}\n', b'{"protocol": 3}\n'],
    ids=['older', 'newer, no nonce'],
)
@pytest.mark.parametrize('client', ['sd_run', 'server'])
def test_clients_send_nothing_to_a_plugin_of_another_protocol(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, client: str, greeting: bytes
) -> None:
    # a plugin of another protocol, older or newer, would refuse the answer anyway (it is over this protocol's
    # message), so the check is for a clear error: nothing is sent, and the message says to re-run install.py
    token_file = tmp_path / 'token'
    token_file.write_text('s' * 64)
    listener = socket.socket()
    listener.bind(('127.0.0.1', 0))
    listener.listen(1)
    seen: dict[str, bytes] = {}

    def old_plugin() -> None:
        conn, _ = listener.accept()
        with conn:
            conn.settimeout(5)
            conn.sendall(greeting)
            data = b''
            try:
                while chunk := conn.recv(65536):
                    data += chunk
            except OSError:
                pass
            seen['request'] = data

    thread = threading.Thread(target=old_plugin)
    thread.start()
    send = _client(monkeypatch, client, str(token_file), listener.getsockname()[1])
    try:
        with pytest.raises(Exception, match=r'install\.py'):
            send({'cmd': 'status'}, 5)
    finally:
        thread.join(10)
        listener.close()
    assert seen['request'] == b''


@pytest.mark.parametrize('address', ['127.0.0.1', '0.0.0.0'])
@pytest.mark.parametrize('reuse', [False, True], ids=['plain', 'SO_REUSEADDR'])
def test_the_servers_port_check_agrees_with_the_plugins_bind(
    plugin: types.ModuleType, address: str, reuse: bool
) -> None:
    # REVIEW.md SRV-85: launch_designer refuses a port the plugin couldn't listen on. Measured on macOS: a program on
    # 127.0.0.1 stops it, one on every address (*:5000, AirPlay's) doesn't, and 127.0.0.1 then reaches the plugin
    from conftest import REAL_BIND_ERROR

    holder = socket.socket()
    if reuse:
        holder.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    holder.bind((address, 0))
    holder.listen(1)
    port = holder.getsockname()[1]
    vars(plugin)['PORT'] = port
    greeting: Json = None
    try:
        taken = REAL_BIND_ERROR(port) is not None
        try:
            srv = plugin._Server()
        except OSError:
            bound = False
        else:
            bound = True
            try:  # who answers on 127.0.0.1 now: the plugin greets, the holder never accepts
                with socket.create_connection(('127.0.0.1', port), timeout=2) as conn:
                    hello = read_greeting(conn)
                greeting = json.loads(hello)
            except OSError:
                pass
            finally:
                srv.stop()
    finally:
        holder.close()
    assert taken == (not bound), (address, reuse, taken, bound)
    assert REAL_BIND_ERROR(port) is None, 'free once the holder is gone'
    if sys.platform == 'darwin':  # the outcomes _bind_error's docstring states, measured on macOS (REVIEW.md TST-169)
        assert taken == (address == '127.0.0.1'), (address, reuse, taken)
        if address == '0.0.0.0':
            assert isinstance(greeting, dict) and greeting.get('protocol') == PROTOCOL, greeting


# ---- robustness
def test_bad_requests_get_no_details(bridge: Bridge) -> None:
    # unsigned, a request isn't even read as JSON (REVIEW.md PLG-32); signed, it is, and still gets no details
    plugin, _, _ = bridge
    for raw in (b'not json', b'[1, 2]', b'\xff\xfe'):
        assert _call(plugin, None, raw=raw) == {'ok': False, 'output': '', 'error': 'invalid token'}
        assert _call(plugin, None, raw=raw, sign_raw=True) == {'ok': False, 'output': '', 'error': 'bad request'}


def test_oversized_request_refused(bridge: Bridge) -> None:
    plugin, _, _ = bridge
    vars(plugin)['MAX_REQUEST'] = 1000
    assert _call(plugin, None, raw=b'x' * 5000)['error'] == 'bad request'


def test_stalled_client_is_dropped(bridge: Bridge) -> None:
    plugin, _, _ = bridge
    vars(plugin)['READ_TIMEOUT'] = 0.5
    with socket.create_connection(('127.0.0.1', plugin.PORT), timeout=10) as s:
        s.recv(1024)
        s.sendall(b'{"cmd": ')  # never finishes, never closes its side
        assert json.loads(s.recv(65536))['error'] == 'bad request'


@pytest.mark.parametrize('timeout', ['5', -1, True, [1]])
def test_bad_timeout_rejected_not_queued(bridge: Bridge, timeout: str | int | list[int]) -> None:
    plugin, srv, _ = bridge
    reply = _call(plugin, {'code': "print('RAN')", 'timeout': timeout})
    assert not reply['ok'] and 'timeout must be a number' in reply['error']
    assert srv.jobs.qsize() == 0


def test_script_timeout_still_works(bridge: Bridge) -> None:
    plugin, _, _ = bridge
    reply = _call(plugin, {'code': 'while True: pass', 'timeout': 0.3})
    assert not reply['ok'] and 'ScriptAborted: timed out' in reply['error']


def test_job_that_waited_too_long_never_runs(bridge: Bridge, tmp_path: Path) -> None:
    plugin, srv, draining = bridge
    draining['on'] = False  # Designer "busy": nothing drains the queue
    time.sleep(0.05)
    vars(plugin)['QUEUE_WAIT'] = 0.3
    marker = tmp_path / 'ran'
    reply = _call(plugin, {'code': 'open(%r, "w").close()' % str(marker)})
    assert not reply['ok'] and 'was not run' in reply['error']
    srv._drain()  # Designer free again
    assert not marker.exists()


def test_cancel_drops_queued_jobs(bridge: Bridge) -> None:
    plugin, srv, draining = bridge
    draining['on'] = False
    time.sleep(0.05)
    replies: list[Reply] = []
    t = threading.Thread(target=lambda: replies.append(_call(plugin, {'code': "print('RAN')"})))
    t.start()
    for _ in range(100):
        if srv.jobs.qsize():
            break
        time.sleep(0.01)
    out = _call(plugin, {'cmd': 'cancel'})['output']
    t.join(5)
    assert out == 'cancel requested (running: False, queued dropped: 1)'
    assert replies[0]['error'] == 'ScriptAborted: cancelled before start'


def test_a_job_never_starts_inside_the_running_one(plugin: types.ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    # REVIEW.md PLG-1. In Designer the drain runs on a QTimer, and a script that lets Qt process
    # events (screenshots, open_graph) fires that timer again: the queued job must wait.
    import builtins

    srv = plugin._Server()
    seen: dict[str, bool] = {}
    box_a: _Box = {}
    box_b: _Box = {}
    done_a, done_b = threading.Event(), threading.Event()

    def timer_fires_meanwhile() -> None:  # what processEvents() does inside job A
        srv._drain()
        seen['b_started_inside_a'] = bool(box_b.get('started'))
        seen['a_still_busy'] = srv.busy_since is not None

    monkeypatch.setitem(builtins.__dict__, '_timer_fires_meanwhile', timer_fires_meanwhile)  # a new name, removed after
    srv.jobs.put(('_timer_fires_meanwhile()', None, None, box_a, done_a))
    srv.jobs.put(("print('B ran')", None, None, box_b, done_b))
    try:
        srv._drain()
        time.sleep(plugin.WAKE_DELAY_MS / 1000 + 0.01)  # no sooner than the wait after A (REVIEW.md PLG-40)
        srv._drain()  # the next tick (one job per tick, PLG-13)
    finally:
        srv.stop()
    assert box_a['result']['ok'], box_a['result']['error']
    assert seen == {'b_started_inside_a': False, 'a_still_busy': True}
    assert done_b.is_set() and box_b['result']['output'] == 'B ran\n'  # B ran afterwards
    assert srv.busy_since is None


def test_an_abort_lets_cleanup_code_finish(plugin: types.ModuleType) -> None:
    # REVIEW.md PLG-2. The abort is raised once; finally blocks and context-manager exits after it must then run to
    # the end. One the abort comes in instead stops there: _with_undo's commit is kept out of its reach (REVIEW.md
    # SRV-273, test_an_abort_after_the_code_never_leaves_its_undo_step_open).
    cancel = threading.Event()
    cancel.set()
    code = dedent("""\
        try:
            while True:
                pass
        finally:
            total = 0
            for i in range(20000):
                total += i
            print('cleanup finished', total)
    """)
    result = plugin._run(code, None, None, cancel)
    assert not result['ok'] and 'ScriptAborted: cancelled by client' in result['error']
    assert 'cleanup finished 199990000' in result['output']


def test_an_abort_never_stops_a_rollback_halfway(plugin: types.ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    # The rollback of a failed call's step (server_tools/core.py, _with_undo) runs untraced: a cancel arriving as it runs
    # leaves it to finish, and the reply's error is the call's own. Traced, the abort landed in it, and nothing was
    # undone (measured in Designer, 2026-11-24).
    cancel = threading.Event()
    stand_in = dedent("""\
        import rollback_cancel

        def roll_back(label, limit_s):
            rollback_cancel.set()  # cancel_designer_job, as the rollback runs
            total = 0
            for i in range(20000):  # traced, the abort would land here
                total += i
            return 'undone %d' % total
    """)

    install_sd(monkeypatch, [])
    monkeypatch.setitem(sys.modules, 'rollback_cancel', types.SimpleNamespace(set=cancel.set))
    patch_server(monkeypatch, 'ROLLBACK', stand_in)
    code = server._with_undo("raise ValueError('the call failed')", 'Claude: apply 1 edits')
    result = plugin._run(code, '<quick edit>', None, cancel)
    assert not result['ok'] and result['error'].rstrip().endswith('ValueError: the call failed'), result['error']
    assert server.ROLLBACK_LINE + 'undone 199990000' in result['output']


def test_an_abort_after_the_code_never_leaves_its_undo_step_open(
    plugin: types.ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    # REVIEW.md SRV-273 (server_tools/core.py, _with_undo): the abort comes at the 64th traced event once the limit is
    # past. The limit here is past from the start, and the code's own lines (k) move where that event falls, in the
    # code or after it
    patch_server(monkeypatch, 'ROLLBACK', 'def roll_back(label, limit_s):\n    return "undone"\n')
    recorded: Recorded = []
    install_sd(monkeypatch, recorded)
    real_import = builtins.__import__

    def designers_import(
        name: str,
        globals: Mapping[str, object] | None = None,
        locals: Mapping[str, object] | None = None,
        fromlist: Sequence[str] = (),
        level: int = 0,
    ) -> types.ModuleType:
        # Designer's __import__ runs Python (feature_import, in a loader.py), so an import traces (core.py, _with_undo)
        return real_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, '__import__', designers_import)
    left_open: list[tuple[int, list[GroupEvent]]] = []
    for k in range(80):
        recorded.clear()
        plugin._run(server._with_undo('x = 1\n' * k, 'Claude: code'), '<job>', 1e-9, threading.Event())
        events = group_events(recorded)
        if [kind for kind, _ in events] != ['enter', 'commit']:
            left_open.append((k, events))
    assert left_open == [], left_open


@pytest.mark.parametrize('end', ['sys.exit()', 'sys.exit(0)', 'sys.exit(None)'])
def test_a_script_ending_with_sys_exit_of_0_or_none_ends_normally(plugin: types.ModuleType, end: str) -> None:
    # a normal end (the user, 2026-11-24): no error, the output printed so far kept
    result = plugin._run("import sys\nprint('before')\n%s\nprint('after')" % end, None, None, threading.Event())
    assert result == {'ok': True, 'output': 'before\n', 'error': ''}


@pytest.mark.parametrize(('end', 'says'), [('sys.exit(1)', 'SystemExit: 1'), ("sys.exit('no')", 'SystemExit: no')])
def test_any_other_exit_of_a_script_is_a_failure(plugin: types.ModuleType, end: str, says: str) -> None:
    result = plugin._run('import sys\n' + end, None, None, threading.Event())
    assert not result['ok'] and result['error'].rstrip().endswith(says), result['error']


@pytest.mark.parametrize(('end', 'ok'), [('sys.exit(0)', True), ('sys.exit(1)', False)])
def test_a_calls_exit_is_rolled_back_only_when_it_is_a_failure(
    plugin: types.ModuleType, monkeypatch: pytest.MonkeyPatch, end: str, ok: bool
) -> None:
    # the code a tool sends (server_tools/core.py, _with_undo) and the plugin agree: a normal end keeps the call's step,
    # and any other exit takes it back
    install_sd(monkeypatch, [])
    patch_server(monkeypatch, 'ROLLBACK', "def roll_back(label, limit_s):\n    return 'undone'\n")
    result = plugin._run(server._with_undo('import sys\n' + end, 'Claude: code'), '<code>', None, threading.Event())
    assert result['ok'] is ok, result['error']
    assert (server.ROLLBACK_LINE + 'undone' in result['output']) is not ok


# ---- the helpers compiled once per version, kept in sys between jobs (server_tools/core.py, _helpers_start)


@pytest.fixture
def no_helpers_kept(monkeypatch: pytest.MonkeyPatch) -> None:
    """No helpers kept in this process's sys, as in a Designer just started, and none left after the test."""
    monkeypatch.setattr(sys, server.HELPERS_CACHE, None, raising=False)


def _compiled(monkeypatch: pytest.MonkeyPatch, start: str) -> list[str]:
    """The texts starting with `start` that compile() is given from now to the end of the test."""
    compiled: list[str] = []
    real = builtins.compile

    def counted(source: str, filename: str, mode: str) -> types.CodeType:
        if source.startswith(start):
            compiled.append(source)
        return real(source, filename, mode)

    monkeypatch.setattr(builtins, 'compile', counted)
    return compiled


@pytest.mark.parametrize('undo_step', [False, True], ids=['bare', 'in an undo step'])
def test_two_jobs_compile_the_helpers_once(
    plugin: types.ModuleType,
    faked_helpers: types.ModuleType,
    no_helpers_kept: None,
    monkeypatch: pytest.MonkeyPatch,
    undo_step: bool,
) -> None:
    # before, every job that sent the helpers compiled them (core.py, _helpers_start)
    code = server._helpers_call("print('RAN')")
    if undo_step:  # faked_helpers' one MagicMock stands for every sd module, sdhistoryutils too
        monkeypatch.setitem(sys.modules, 'sd.api.sdhistoryutils', sys.modules['sd'])
        code = server._with_undo(code, 'Claude: preview node', edit=False)
    compiled = _compiled(monkeypatch, server.HELPERS)
    for _ in range(2):
        result: Reply = plugin._run(code, '<job>', None, threading.Event())
        assert result['ok'] and result['output'] == 'RAN\n', result['error']
    assert len(compiled) == 1, len(compiled)


def test_other_helpers_are_compiled_in_place_of_the_kept_ones(
    plugin: types.ModuleType, no_helpers_kept: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    # helpers changed since the job before, as after an edit and a reconnect, or another server's on the same Designer
    starts = {version: server._helpers_start('VERSION = %d\n' % version) for version in (1, 2)}
    compiled = _compiled(monkeypatch, 'VERSION = ')
    ran: list[str] = []
    for version in (1, 1, 2, 1):
        patch_server(monkeypatch, 'HELPERS_START', starts[version])
        ran.append(plugin._run(server._helpers_call('print(VERSION)'), '<job>', None, threading.Event())['output'])
    assert ran == ['1\n', '1\n', '2\n', '1\n']
    assert compiled == ['VERSION = 1\n', 'VERSION = 2\n', 'VERSION = 1\n']  # only the latest is kept


def test_the_same_helpers_kept_compiled_otherwise_are_compiled_again(
    plugin: types.ModuleType, no_helpers_kept: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    # REVIEW.md SRV-364: a Designer that stays open across a server restart keeps the code an earlier start compiled,
    # here under another file name and keyed by the text alone. The same text, started now, runs as compiled now
    text = 'def fail():\n    raise ValueError("ran")\n'
    kept = (hashlib.sha256(text.encode('utf-8')).hexdigest(), compile(text, '<old>', 'exec'))
    monkeypatch.setattr(sys, server.HELPERS_CACHE, kept)
    patch_server(monkeypatch, 'HELPERS_START', server._helpers_start(text))
    result: Reply = plugin._run(server._helpers_call('fail()'), '<job>', None, threading.Event())
    assert 'File "<helpers>", line 2, in fail' in result['error'], result['error']


def test_a_job_on_the_kept_helpers_gets_a_fresh_scope_and_leaves_it_to_be_freed(
    plugin: types.ModuleType, no_helpers_kept: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    helpers = dedent("""\
        import weakref

        STATE = []


        class Kept:
            def method(self):  # its globals: the job's scope
                pass
    """)
    patch_server(monkeypatch, 'HELPERS_START', server._helpers_start(helpers))
    call = 'STATE.append(1); print(len(STATE), "kept" in globals()); kept = Kept(); _after_reply(weakref.ref(kept))'
    for _ in range(2):  # the second job runs the code the first compiled
        handed: list[Callable[[], object]] = []
        result: Reply = plugin._run(server._helpers_call(call), '<job>', None, threading.Event(), handed)
        assert result['output'] == '1 False\n', result['error']
        [kept] = handed
        gc.collect()
        assert kept() is None, 'the job ended, its scope still held'


def test_a_timeout_aborts_a_job_in_the_kept_helpers(
    plugin: types.ModuleType, no_helpers_kept: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    # the plugin's tracer sees the kept code's lines, as it sees a job's own: the time limit and cancel_designer_job
    # depend on it. The helpers' frames name their own file and line
    patch_server(monkeypatch, 'HELPERS_START', server._helpers_start('def spin():\n    while True:\n        pass\n'))
    plugin._run(server._helpers_call('pass'), '<job>', None, threading.Event())  # compiles and keeps them
    result: Reply = plugin._run(server._helpers_call('spin()'), '<job>', 0.3, threading.Event())
    assert 'ScriptAborted: timed out' in result['error'], result['error']
    assert re.search(r'File "<helpers>", line [23], in spin', result['error']), result['error']


# What typing keeps of a job, and with it the job's scope: the globals of the job's functions and methods
_KEEPS_THE_SCOPE = {
    # REVIEW.md PLG-44: typing.overload keeps each stub it decorates, under its module's name: __main__ for every job
    'overload': dedent("""\
        @overload
        def pick(x: int) -> int: ...
        @overload
        def pick(x: str) -> str: ...
        def pick(x):
            return x
    """),
    # REVIEW.md PLG-45: typing's subscription caches keep the classes a job subscripts with
    'Optional': 'def take(x: typing.Optional[Kept]) -> None: ...\n',
    'List': 'listed = typing.List[Kept]\n',
    'Generic': dedent("""\
        class Box(typing.Generic[T]):
            def get(self) -> None: ...


        boxed = Box[int]
    """),
}


@pytest.mark.parametrize('kept_by', _KEEPS_THE_SCOPE.values(), ids=_KEEPS_THE_SCOPE.keys())
def test_what_typing_keeps_of_a_job_leaves_its_scope_to_be_freed(plugin: types.ModuleType, kept_by: str) -> None:
    code = (
        dedent("""\
            import typing
            import weakref
            from typing import overload

            T = typing.TypeVar('T')


            class Kept:
                def method(self) -> None:  # its globals: the job's scope
                    pass


            kept = Kept()
            _after_reply(weakref.ref(kept))  # the job's one way out to the test, which never calls it


        """)
        + kept_by
    )
    handed: list[Callable[[], object]] = []
    try:
        result = plugin._run(code, None, None, threading.Event(), handed)
        assert result['ok'], result['error']
        [kept] = handed
        gc.collect()
        assert kept() is None, 'the job ended, its scope still held'
    finally:  # what the job left in typing, if the plugin left it
        registry = getattr(typing, '_overload_registry', None)
        if isinstance(registry, dict):
            registry.pop('__main__', None)
        for clear in getattr(typing, '_cleanups', ()):
            clear()


# REVIEW.md PLG-25: the abort is raised in whatever frame runs at a check; raised in a finalizer
# (every sd API object has a Python __del__ calling release()) or a weakref callback, Python
# reports it as "Exception ignored" and drops it, and the tracer is gone: the script ran on to
# the end with ok=True. Several runs, since where the abort lands varies from run to run.
_FINALIZER_LOOP = dedent("""
    import time, weakref
    class Obj:
        def __init__(self):
            self.h = 1
        def release(self):
            self.h = None
        def __del__(self):
            if self.h:
                self.release()
    end = time.monotonic() + 3
    while time.monotonic() < end:
        o = Obj()
    print('ran to the end')
""")
_CALLBACK_LOOP = dedent("""
    import time, weakref
    class Obj:
        pass
    def gone(ref):
        x = 1
        y = x + 1
    end = time.monotonic() + 3
    while time.monotonic() < end:
        o = Obj()
        r = weakref.ref(o, gone)
        del o
    print('ran to the end')
""")


@pytest.mark.parametrize('code', [_FINALIZER_LOOP, _CALLBACK_LOOP], ids=['__del__', 'weakref callback'])
@pytest.mark.parametrize('how', ['timeout', 'cancel'])
def test_an_abort_landing_in_a_finalizer_still_stops_the_script(plugin: types.ModuleType, code: str, how: str) -> None:
    for _ in range(8):
        cancel = threading.Event()
        if how == 'cancel':
            threading.Timer(0.2, cancel.set).start()
        started = time.monotonic()
        result = plugin._run(code, None, 0.2 if how == 'timeout' else None, cancel)
        took = time.monotonic() - started
        assert not result['ok'] and 'ScriptAborted' in result['error'], (result['output'][-300:], took)
        assert 'ran to the end' not in result['output'] and took < 2, (result['output'][-300:], took)


_RAISING_FINALIZER_LOOP = dedent("""
    import time
    class Obj:
        def __del__(self):
            raise ValueError('release failed')
    end = time.monotonic() + 3
    while time.monotonic() < end:
        o = Obj()
    print('ran to the end')
""")
_LONG_FINALIZER = dedent("""
    import time
    class Obj:
        def __del__(self):
            end = time.monotonic() + 3
            while time.monotonic() < end:
                pass
    o = Obj()
    del o
    print('ran to the end')
""")


@pytest.mark.filterwarnings('ignore::pytest.PytestUnraisableExceptionWarning')  # the finalizers raise on purpose
@pytest.mark.parametrize(
    'code',
    [_RAISING_FINALIZER_LOOP, _LONG_FINALIZER],
    ids=['a finalizer raising an ordinary error', 'a long finalizer'],
)
@pytest.mark.parametrize('how', ['timeout', 'cancel'])
def test_an_abort_survives_finalizers_that_raise_or_run_long(plugin: types.ModuleType, code: str, how: str) -> None:
    # REVIEW.md PLG-26: the "Exception ignored" report of a raising __del__ ran traced inside the
    # unraisable hook, the abort landed there and was dropped for good; PLG-28: no abort was raised
    # while a __del__ ran, so a long or stuck one couldn't be stopped
    for _ in range(6):
        cancel = threading.Event()
        if how == 'cancel':
            threading.Timer(0.2, cancel.set).start()
        started = time.monotonic()
        result = plugin._run(code, None, 0.2 if how == 'timeout' else None, cancel)
        took = time.monotonic() - started
        assert not result['ok'] and 'ScriptAborted' in result['error'], (result['error'][-200:], took)
        assert 'ran to the end' not in result['output'] and took < 2, (result['output'][-200:], took)
    gc.collect()  # the scripts' objects, kept by reference cycles: their warnings stay in this test


@pytest.mark.filterwarnings('ignore::pytest.PytestUnraisableExceptionWarning')  # the finalizers raise on purpose
def test_an_abort_survives_a_python_unraisable_hook(plugin: types.ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    # PLG-26: the hook in place before the job (Designer's, or pytest's) may be Python code: the
    # plugin calls it for every other "Exception ignored", untraced, or the abort could land in it
    reported: list[str] = []

    def python_hook(info: 'sys.UnraisableHookArgs') -> None:  # quoted: typeshed's only, not in sys at run time
        for _ in range(50):  # some Python work for the tracer to land in
            reported.append(str(info.exc_value))

    monkeypatch.setattr(sys, 'unraisablehook', python_hook)
    for _ in range(6):
        started = time.monotonic()
        result = plugin._run(_RAISING_FINALIZER_LOOP, None, 0.2, threading.Event())
        took = time.monotonic() - started
        assert not result['ok'] and 'ScriptAborted' in result['error'], (result['error'][-200:], took)
        assert took < 2, took
    assert reported  # the other errors still reached it
    gc.collect()  # the scripts' objects, kept by reference cycles: their warnings stay in this test


def test_an_abort_landing_in_a_slot_reported_through_excepthook_still_stops_the_script(
    plugin: types.ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    # REVIEW.md PLG-29: PySide6 hands an exception raised in a Python slot to sys.excepthook and
    # emit() returns normally (measured with Designer's own Python and PySide6); an abort landing in
    # a slot was dropped there. emit() below does what PySide's does, in Python
    import builtins

    def emit(slot: Callable[[], object]) -> None:
        try:
            slot()
        except BaseException:
            sys.excepthook(*sys.exc_info())

    monkeypatch.setattr(builtins, 'EMIT_', emit, raising=False)
    monkeypatch.setattr(sys, 'excepthook', lambda *a: None)
    code = dedent("""\
        import time
        def slot():
            a = 1
            b = 2
            c = a + b
            return c
        end = time.monotonic() + 3
        while time.monotonic() < end:
            EMIT_(slot)
        print('ran to the end')
    """)
    for _ in range(8):
        started = time.monotonic()
        result = plugin._run(code, None, 0.2, threading.Event())
        took = time.monotonic() - started
        assert not result['ok'] and 'ScriptAborted' in result['error'], (result['error'][-200:], took)
        assert took < 2, took


def test_an_abort_stops_a_loop_driven_by_c_code(plugin: types.ModuleType) -> None:
    # REVIEW.md PLG-30: after a dropped abort only frames already running were resumed; in a loop
    # driven from C (map, deque) the only one, the module frame, waits for the C call to return; and
    # each drop appended that frame again (quadratic). Every __init__ and __del__ is a new frame
    code = dedent("""\
        import collections
        class Obj:
            def __init__(self, i):
                self.i = i
            def __del__(self):
                x = self.__dict__.get("i", 0)
                y = x + 1
                z = y + 1
        # before the fix: about 60 s
        collections.deque(map(Obj, range(2 * 10 ** 5)), maxlen=0)
        print('ran to the end')
    """)
    for _ in range(3):
        started = time.monotonic()
        result = plugin._run(code, None, 0.2, threading.Event())
        took = time.monotonic() - started
        assert not result['ok'] and 'ScriptAborted' in result['error'], (result['error'][-200:], took)
        assert took < 2, took


@pytest.mark.filterwarnings('ignore::pytest.PytestUnraisableExceptionWarning')  # the finalizers raise on purpose
def test_cleanup_after_an_abort_runs_to_the_end_despite_a_raising_finalizer(plugin: types.ModuleType) -> None:
    # PLG-2 with PLG-26's hook: an "Exception ignored" report during the cleanup must not switch
    # tracing back on, or the abort would fire again inside the cleanup
    cancel = threading.Event()
    cancel.set()
    code = dedent("""\
        class Obj:
            def __del__(self):
                raise ValueError("release failed")
        try:
            while True:
                pass
        finally:
            total = 0
            for i in range(20000):
                o = Obj()
                total += i
            print('cleanup finished', total)
    """)
    result = plugin._run(code, None, None, cancel)
    assert not result['ok'] and 'ScriptAborted: cancelled by client' in result['error']
    assert 'cleanup finished 199990000' in result['output']
    gc.collect()  # the scripts' objects, kept by reference cycles: their warnings stay in this test


def test_an_abort_stops_a_loop_in_a_module_the_script_imports(plugin: types.ModuleType, tmp_path: Path) -> None:
    # REVIEW.md PLG-27: after a dropped abort only the script's own frames were resumed; a loop in an
    # imported module's function, with the weakref-callback loop's fixed number of events per pass,
    # could keep every check in the callback
    (tmp_path / 'helper_loop.py').write_text(
        dedent("""\
            import time, weakref
            class Obj:
                pass
            def gone(ref):
                x = 1
                y = x + 1
            def loop():
                end = time.monotonic() + 3
                while time.monotonic() < end:
                    o = Obj()
                    r = weakref.ref(o, gone)
                    del o
        """)
    )
    for extra in range(8):  # a different number of events before the call each time
        code = (
            dedent("""\
                import sys
                sys.path.insert(0, %r)
            """)
            % str(tmp_path)
            + 'x = 1\n' * extra
        )
        code += dedent("""\
            import helper_loop
            helper_loop.loop()
            print("ran to the end")
        """)
        started = time.monotonic()
        result = plugin._run(code, None, 0.2, threading.Event())
        took = time.monotonic() - started
        sys.modules.pop('helper_loop', None)
        assert not result['ok'] and 'ScriptAborted' in result['error'], (result['error'][-200:], took)
        assert 'ran to the end' not in result['output'] and took < 2, (extra, took)


def test_a_trickling_client_is_dropped_by_a_total_deadline(bridge: Bridge) -> None:
    # REVIEW.md PLG-4: the read timeout applied per recv, so a byte every so often kept a
    # connection (and its buffer) open before authentication forever
    plugin, _, _ = bridge
    vars(plugin)['READ_TIMEOUT'] = 0.6
    with socket.create_connection(('127.0.0.1', plugin.PORT), timeout=10) as s:
        s.recv(1024)  # the nonce greeting
        started = time.monotonic()
        closed = False
        while time.monotonic() - started < 4:
            try:
                s.sendall(b' ')
            except OSError:
                closed = True
                break
            s.settimeout(0.25)
            try:
                if s.recv(65536):  # the plugin answered (and will close)
                    closed = True
                    break
            except TimeoutError:
                pass
        assert closed and time.monotonic() - started < 2.5


def test_connections_beyond_the_limit_are_closed_at_once(bridge: Bridge) -> None:
    # REVIEW.md PLG-4: one thread and one buffer per connection, with no cap
    plugin, _, _ = bridge
    vars(plugin)['MAX_CLIENTS'] = 2
    held = [socket.create_connection(('127.0.0.1', plugin.PORT), timeout=5) for _ in range(2)]
    try:
        for h in held:
            h.recv(1024)  # both got a greeting and stay open
        with socket.create_connection(('127.0.0.1', plugin.PORT), timeout=5) as extra:
            extra.settimeout(2)
            assert extra.recv(1024) == b''  # closed without a greeting
    finally:
        for h in held:
            h.close()
    time.sleep(0.2)
    assert _call(plugin, {'code': "print('ok')"})['output'] == 'ok\n'  # slots free again


def test_status_does_not_count_abandoned_jobs(bridge: Bridge) -> None:
    # REVIEW.md PLG-7: a job dropped after QUEUE_WAIT stays in the queue until the main thread
    # gets to it, and status counted it as queued
    plugin, _srv, draining = bridge
    draining['on'] = False  # Designer busy: nothing drains the queue
    time.sleep(0.05)
    vars(plugin)['QUEUE_WAIT'] = 0.2
    assert 'was not run' in _call(plugin, {'code': "print('late')"})['error']
    assert _call(plugin, {'cmd': 'status'})['output'].endswith(': idle, 0 queued')


def test_stop_answers_queued_clients_and_frees_the_port(bridge: Bridge) -> None:
    # REVIEW.md PLG-5: stop() closed the socket only, so clients whose jobs were queued waited
    # out QUEUE_WAIT (900 s), and a blocked accept() could hold the port
    plugin, srv, draining = bridge
    draining['on'] = False
    time.sleep(0.05)
    replies: list[Reply] = []
    waiter = threading.Thread(target=lambda: replies.append(_call(plugin, {'code': "print('never')"})))
    waiter.start()
    deadline = time.monotonic() + 5
    while srv.jobs.qsize() == 0 and time.monotonic() < deadline:
        time.sleep(0.01)
    started = time.monotonic()
    srv.stop()
    waiter.join(5)
    assert replies and not replies[0]['ok'] and 'closing' in replies[0]['error']
    assert time.monotonic() - started < 2
    srv.thread.join(2)
    assert not srv.thread.is_alive(), 'the accept thread is still blocked'
    _bind_again(plugin)


def _bind_again(plugin: types.ModuleType) -> None:
    """The port bound again at once by the plugin itself, as it binds it restarting (its own socket options: a plain
    bind is refused while another connection uses the port, test below); OSError if it can't."""
    again = plugin._Server()
    try:
        assert again.port == plugin.PORT
    finally:
        again.stop()


def test_the_port_is_bound_again_while_another_connection_uses_it_as_its_own(bridge: Bridge) -> None:
    # beside the four workers the test above failed once: "Address already in use" (ROADMAP item 64). Its port is one a
    # probe found free, from the range the system gives outgoing connections: once stop() released it, another
    # process's connection could take it as its local port, which refuses a plain bind but not the plugin's own
    # (SO_REUSEADDR off Windows), as a listener still open is refused either way (measured 2026-11-10)
    plugin, srv, _ = bridge
    srv.stop()
    srv.thread.join(2)
    with socket.socket() as elsewhere, socket.socket() as outgoing:
        elsewhere.bind(('127.0.0.1', 0))
        elsewhere.listen(1)
        outgoing.bind(('127.0.0.1', plugin.PORT))  # as the system may give it to another process's connection
        outgoing.connect(elsewhere.getsockname())
        _bind_again(plugin)


def test_control_commands_are_answered_while_queued_jobs_fill_the_cap(bridge: Bridge) -> None:
    # REVIEW.md PLG-10: a client waiting for its queued job kept its connection slot, so with the
    # cap full of them, cancel and status were closed without a greeting
    plugin, srv, draining = bridge
    draining['on'] = False  # a long job "runs": nothing drains the queue
    time.sleep(0.05)
    vars(plugin)['MAX_CLIENTS'] = 2
    waiting = [
        threading.Thread(target=_call, args=(plugin, {'code': "print('queued')"}), daemon=True) for _ in range(2)
    ]
    for w in waiting:
        w.start()
    deadline = time.monotonic() + 5
    while srv.jobs.qsize() < 2 and time.monotonic() < deadline:
        time.sleep(0.01)
    assert srv.jobs.qsize() == 2
    reply = _call(plugin, {'cmd': 'status'})
    assert reply['ok'] and '2 queued' in reply['output']
    assert 'queued dropped: 2' in _call(plugin, {'cmd': 'cancel'})['output']


def test_status_while_a_job_ends_is_not_a_bad_request(bridge: Bridge, monkeypatch: pytest.MonkeyPatch) -> None:
    # REVIEW.md PLG-11: busy_since was read twice outside the lock; a job ending between the two
    # reads made status fail with "bad request"
    plugin, srv, _ = bridge
    srv.busy_since = time.monotonic()
    real: Callable[[], float] = plugin.time.monotonic

    def job_ends_now() -> float:
        srv.busy_since = None  # the main thread finishes the job right here
        return real()

    monkeypatch.setitem(vars(plugin.time), 'monotonic', job_ends_now)
    reply = srv._control('status')
    assert reply['ok'] and ('idle' in reply['output'] or 'running for' in reply['output'])


def test_a_job_arriving_after_stop_is_answered_at_once(bridge: Bridge) -> None:
    # REVIEW.md PLG-12: a request read before stop() but queued after it waited out QUEUE_WAIT
    plugin, srv, draining = bridge
    draining['on'] = False
    time.sleep(0.05)
    vars(plugin)['QUEUE_WAIT'] = 1.5
    srv.stop()
    nonce = 'n' * 32
    started = time.monotonic()
    late = json.dumps({'code': "print('late')"}).encode()
    reply = srv._authorised(_signed(srv.token, nonce, plugin.PORT, late), nonce)
    assert not reply['ok'] and 'closing' in reply['error'] and time.monotonic() - started < 1


def test_one_job_per_timer_tick(bridge: Bridge) -> None:
    # REVIEW.md PLG-13: one tick ran every queued job back to back, without returning to Qt's
    # event loop in between (GUIDE.md, Portals: an unload and a load need that)
    plugin, srv, draining = bridge
    draining['on'] = False
    time.sleep(0.05)
    replies: list[Reply] = []
    for i in range(2):
        threading.Thread(
            target=lambda i=i: replies.append(_call(plugin, {'code': 'print(%d)' % i})), daemon=True
        ).start()
        deadline = time.monotonic() + 5
        while srv.jobs.qsize() < i + 1 and time.monotonic() < deadline:
            time.sleep(0.01)
    srv._drain()  # one tick
    time.sleep(0.3)
    assert len(replies) == 1 and srv.jobs.qsize() == 1
    srv._drain()
    time.sleep(0.3)
    assert len(replies) == 2


def _soon(condition: Callable[[], bool], seconds: float = 5) -> bool:
    """Whether condition() holds within seconds: the plugin emits the wake after the job is queued, from the client's
    thread (REVIEW.md TST-273)."""
    deadline = time.monotonic() + seconds
    while not condition() and time.monotonic() < deadline:
        time.sleep(0.005)
    return bool(condition())


def _queue(plugin: types.ModuleType, srv: _PluginServer, code: str, replies: list[Reply]) -> None:
    """A job sent from a client thread, returning once it is queued."""
    queued = srv.jobs.qsize()
    threading.Thread(target=lambda: replies.append(_call(plugin, {'code': code})), daemon=True).start()
    deadline = time.monotonic() + 5
    while srv.jobs.qsize() <= queued and time.monotonic() < deadline:
        time.sleep(0.01)
    assert srv.jobs.qsize() == queued + 1


def test_a_job_reaching_an_idle_bridge_wakes_the_main_thread(bridge: Bridge) -> None:
    """Instead of waiting for the next 100 ms tick: calls one after the other waited about 85 ms each (measured 2026-11-10).
    The wake is queued to the main thread, where the waker lives, and runs the drain there."""
    plugin, srv, draining = bridge
    draining['on'] = False
    time.sleep(0.05)
    wake = srv.waker.wake
    assert wake.slots == [
        (srv.waker._on_wake, 'queued')
    ]  # the wait after the job before is _drain's (REVIEW.md PLG-42)
    replies: list[Reply] = []
    _queue(plugin, srv, 'print(1)', replies)
    assert _soon(lambda: wake.emitted == 1)
    srv.waker._on_wake()  # the main thread, delivering it
    deadline = time.monotonic() + 5
    while not replies and time.monotonic() < deadline:
        time.sleep(0.01)
    assert replies and replies[0]['ok'] and replies[0]['output'].strip() == '1'


def test_a_job_queued_behind_another_waits_for_the_timer(bridge: Bridge) -> None:
    """REVIEW.md PLG-13: two jobs queued together never run back to back, without Qt's event loop between them; a wake
    for each would. Only a job reaching an empty queue with nothing running wakes the main thread."""
    plugin, srv, draining = bridge
    draining['on'] = False
    time.sleep(0.05)
    wake = srv.waker.wake
    replies: list[Reply] = []
    _queue(plugin, srv, 'print(1)', replies)
    _queue(plugin, srv, 'print(2)', replies)  # behind the first
    assert _soon(lambda: wake.emitted >= 1)
    time.sleep(0.05)  # a second emit, the wrong one, would land meanwhile
    assert wake.emitted == 1
    srv._drain()
    time.sleep(plugin.WAKE_DELAY_MS / 1000 + 0.01)  # the next no sooner than the wait after it (REVIEW.md PLG-40)
    srv._drain()
    assert _soon(lambda: len(replies) == 2)
    srv.busy_since = time.monotonic()  # a job running, the queue empty: it runs this one when done, by the timer
    _queue(plugin, srv, 'print(3)', replies)
    time.sleep(0.05)  # as above
    assert wake.emitted == 1
    srv.busy_since = None
    srv._drain()


def test_no_job_starts_sooner_than_the_wait_after_the_one_before(plugin: types.ModuleType) -> None:
    # REVIEW.md PLG-38: a job started at once after another (about 1 ms) found a node measured right after the one feeding
    # it with no texture, in 5 runs of 5; after a wait of 5 ms in 4 of 5, of 20 ms and 50 ms in none of 5. PLG-40: the
    # wake waited, but the 100 ms poll and a job queued behind another started sooner; the wait is now _drain's
    assert plugin.WAKE_DELAY_MS >= 20
    srv = plugin._Server()
    try:
        delay = srv.waker.delay
        assert delay.single_shot and delay.timeout.slots == [(srv.waker._on_wake, None)]
        box: _Box = {}
        done = threading.Event()
        srv.jobs.put(('print(1)', None, None, box, done))
        srv.ended = time.monotonic()  # a job has just ended
        srv._drain()  # the poll's tick, the wake, or the overdue tick as that job ended
        assert not box.get('started'), 'started within the wait'
        assert delay.active and 0 < delay.interval_ms <= plugin.WAKE_DELAY_MS, 'nothing to come back for the rest'
        srv.ended -= plugin.WAKE_DELAY_MS / 1000  # the wait is over
        srv._drain()  # the delay's timeout
        assert box.get('started') and done.is_set()
        assert srv.ended is not None and time.monotonic() - srv.ended < 1, 'its end noted, for the next one'
    finally:
        srv.stop()


@pytest.mark.parametrize('before', [None, 1.0], ids=['no job before', 'one long before'])
def test_a_wake_after_a_pause_starts_the_job_at_once(plugin: types.ModuleType, before: float | None) -> None:
    # REVIEW.md PLG-42 (the user's choice: no job sooner than the wait after the one before, and no wait beyond it): the
    # wake waited 30 ms whenever it came, after a pause too
    srv = plugin._Server()
    try:
        assert srv.waker.wake.slots == [(srv.waker._on_wake, 'queued')]
        if before is not None:
            srv.ended = time.monotonic() - before
        box: _Box = {}
        done = threading.Event()
        srv.jobs.put(('print(1)', None, None, box, done))
        srv.waker._on_wake()  # the wake, delivered
        assert box.get('started') and not srv.waker.delay.active
    finally:
        srv.stop()


def test_a_job_queued_as_the_drain_looks_still_waits(plugin: types.ModuleType) -> None:
    # REVIEW.md PLG-41: the drain looked at the queue outside the lock, so a job a client queued before it took the lock
    # started at once, however soon after the one before
    srv = plugin._Server()
    try:
        box: _Box = {}
        done = threading.Event()
        real = srv.lock

        class ClientFirst:  # the client's thread wins the lock as the drain reaches it
            queued = False

            def __enter__(self) -> None:
                if not ClientFirst.queued:
                    ClientFirst.queued = True
                    srv.jobs.put(('print(1)', None, None, box, done))
                real.__enter__()

            def __exit__(
                self, exc_type: type[BaseException] | None, exc: BaseException | None, tb: types.TracebackType | None
            ) -> None:
                real.__exit__(exc_type, exc, tb)

        srv.lock = ClientFirst()
        srv.ended = time.monotonic()  # a job has just ended
        srv._drain()  # the poll's tick, with nothing queued yet
        assert not box.get('started'), 'started within the wait'
        assert srv.waker.delay.active
    finally:
        srv.lock = real
        srv.stop()


def test_stop_disconnects_the_wake(bridge: Bridge) -> None:
    _plugin, srv, _draining = bridge
    srv.waker.delay.start()  # a wake on its way
    srv.stop()
    assert srv.waker.wake.slots == [] and not srv.waker.delay.active
    assert srv.timer.timeout.slots == [], 'the timer holds the server through its slot as the waker does (PLG-36)'


def test_the_accept_thread_starts_once_the_waker_and_the_timer_exist(
    plugin: types.ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    # REVIEW.md PLG-34: a request served before the waker existed queued its job, then failed on the wake: its client
    # was told "bad request" while the timer ran its script
    seen: list[tuple[bool, bool]] = []

    class Thread:
        def __init__(self, target: Callable[[], object], args: tuple[()] = (), daemon: bool = False) -> None:
            self.target = target

        def start(self) -> None:
            owner = getattr(self.target, '__self__', None)
            seen.append((hasattr(owner, 'waker'), hasattr(owner, 'timer')))

    fake = types.SimpleNamespace(Thread=Thread, Event=threading.Event, Lock=threading.Lock)
    monkeypatch.setitem(vars(plugin), 'threading', fake)
    srv = plugin._Server()
    try:
        assert seen == [(True, True)]
    finally:
        srv.stop()


def test_a_stopped_server_is_freed_without_a_garbage_collection(plugin: types.ModuleType) -> None:
    # REVIEW.md PLG-36: the server held its waker, and the waker the server's _drain: after uninitializeSDPlugin let
    # go of it, the server, its timer and its waker lived on until Python's cyclic collector ran, on a thread of its
    # choosing
    import gc
    import weakref

    srv = plugin._Server()
    freed = weakref.ref(srv)
    srv.stop()
    srv.thread.join(5)  # the accept loop holds it until it ends
    gc.disable()
    try:
        del srv
        assert freed() is None
    finally:
        gc.enable()


def test_a_stopped_servers_timer_is_never_freed_by_another_thread(plugin: types.ModuleType) -> None:
    # REVIEW.md PLG-39: with a client being served as the plugin unloads, its thread held the server last, and the
    # server's QTimer and _Waker were destroyed there, off the main thread they belong to. The timer only: the fake
    # waker is held by its own delay timer's slot, so only a collection frees it, kept or not (REVIEW.md TST-281)
    import weakref

    freed: list[str] = []
    plugin.initializeSDPlugin()
    srv = plugin._server
    weakref.finalize(srv.timer, lambda: freed.append(threading.current_thread().name))
    client = threading.Thread(target=lambda: _call(plugin, {'code': 'print(1)'}), daemon=True)
    client.start()
    deadline = time.monotonic() + 5
    while srv.jobs.qsize() < 1 and time.monotonic() < deadline:
        time.sleep(0.005)
    del srv
    plugin.uninitializeSDPlugin()
    client.join(5)
    time.sleep(0.1)
    assert freed == [], 'freed by %s' % freed


def test_a_wake_after_the_server_is_gone_does_nothing(plugin: types.ModuleType) -> None:
    # REVIEW.md PLG-37: _Waker holds the server's _drain weakly, so a wake delivered after it was freed finds none
    import gc

    srv = plugin._Server()
    waker = srv.waker
    srv.stop()
    srv.thread.join(5)  # the accept loop holds it until it ends
    gc.disable()
    try:
        del srv
        assert waker.drain() is None
        waker._on_wake()
    finally:
        gc.enable()


def test_cancel_does_not_count_abandoned_jobs(bridge: Bridge) -> None:
    # REVIEW.md PLG-14: status skips abandoned jobs (PLG-7), but cancel counted them as dropped
    plugin, _srv, draining = bridge
    draining['on'] = False
    time.sleep(0.05)
    vars(plugin)['QUEUE_WAIT'] = 0.2
    assert 'was not run' in _call(plugin, {'code': "print('late')"})['error']
    assert 'queued dropped: 0' in _call(plugin, {'cmd': 'cancel'})['output']


def test_one_failed_accept_does_not_stop_the_bridge(bridge: Bridge) -> None:
    # REVIEW.md PLG-15: any OSError from accept() ended the accept loop for good (a momentary
    # EMFILE or ECONNABORTED), so every later connection waited unanswered
    plugin, srv, _ = bridge
    real: socket.socket = srv.sock

    class FailsOnce:
        failed = False

        def accept(self) -> tuple[socket.socket, tuple[str, int]]:
            if not FailsOnce.failed:
                FailsOnce.failed = True
                raise ConnectionAbortedError('aborted before accept')
            return real.accept()

        def __getattr__(self, name: str) -> object:
            return getattr(real, name)

    vars(srv)['sock'] = FailsOnce()  # a stand-in its type doesn't describe
    assert _call(plugin, {'code': "print('first')"})['output'] == 'first\n'  # served by the pending accept
    assert _call(plugin, {'code': "print('after')"})['output'] == 'after\n'  # the loop went on
    assert FailsOnce.failed


def test_a_lasting_accept_error_backs_off_and_is_logged_once(
    bridge: Bridge, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md PLG-20: since PLG-15 the loop retried every 0.1 s and printed every time, so an
    # error that lasts (EMFILE) wrote ten lines a second into Designer's log
    plugin, srv, _ = bridge
    real: socket.socket = srv.sock
    sleeps: list[float] = []
    real_sleep = plugin.time.sleep

    def sleep(seconds: float) -> None:  # time.sleep is global: record the accept loop's, let the others sleep
        if sys._getframe(1).f_code.co_name == '_accept_loop':
            sleeps.append(seconds)
        else:
            real_sleep(seconds)

    monkeypatch.setitem(vars(plugin.time), 'sleep', sleep)

    # eight failures (past the 5 s cap), one with another error (a new line), a success, then one
    # more failure, which starts again at 0.1 s with a new line (REVIEW.md TST-55)
    emfile, reset = OSError(24, 'Too many open files'), ConnectionAbortedError('aborted before accept')
    script = [emfile] * 8 + [reset, None, emfile, None]

    class Scripted:
        def accept(self) -> tuple[socket.socket, tuple[str, int]]:
            step = script.pop(0) if script else None
            if step is not None:
                raise step
            return real.accept()

        def __getattr__(self, name: str) -> object:
            return getattr(real, name)

    vars(srv)['sock'] = Scripted()  # a stand-in its type doesn't describe
    assert _call(plugin, {'code': "print('first')"})['output'] == 'first\n'  # served by the pending accept
    assert _call(plugin, {'code': "print('second')"})['output'] == 'second\n'  # after nine failures
    assert _call(plugin, {'code': "print('third')"})['output'] == 'third\n'  # after one more
    assert not script
    assert capsys.readouterr().out.count('accept failed') == 3
    assert sleeps == pytest.approx([0.1, 0.2, 0.4, 0.8, 1.6, 3.2, 5, 5, 5, 0.1]), sleeps


def test_a_job_whose_run_fails_still_answers_its_client(bridge: Bridge, monkeypatch: pytest.MonkeyPatch) -> None:
    # REVIEW.md PLG-22: done.set() came after the try/finally and buf.getvalue() was outside _run's
    # try, so a MemoryError there left the client waiting with no timeout and no reply
    plugin, _, _ = bridge
    real_run: Callable[[str, Json, float | None, threading.Event], Reply] = plugin._run

    def run(
        code: str,
        path: Json,
        timeout: float | None,
        cancel: threading.Event,
        after: list[Callable[[], object]] | None = None,
    ) -> Reply:
        if 'boom' in code:
            raise MemoryError('reading the output')
        return real_run(code, path, timeout, cancel)

    monkeypatch.setitem(vars(plugin), '_run', run)
    reply = _call(plugin, {'code': "print('boom')"})
    assert reply['ok'] is False and 'MemoryError' in reply['error']
    assert _call(plugin, {'code': "print('next')"})['output'] == 'next\n'  # and the bridge goes on


def test_a_scripts_output_is_capped_keeping_the_end(bridge: Bridge, monkeypatch: pytest.MonkeyPatch) -> None:
    # REVIEW.md PLG-22: output was buffered without limit; now only the last MAX_OUTPUT characters
    plugin, _, _ = bridge
    monkeypatch.setitem(vars(plugin), 'MAX_OUTPUT', 1000)
    out = _call(
        plugin,
        {
            'code': dedent("""\
                for i in range(2000):
                    print('line %d' % i)""")
        },
    )['output']
    assert len(out) < 1200 and out.endswith('line 1999\n') and 'cut' in out.splitlines()[0], out[:200]


def test_an_abort_anywhere_in_a_write_keeps_the_output_written_before(
    plugin: types.ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    # REVIEW.md PLG-24: the abort tracer runs inside _TailBuffer.write too; one landing between
    # truncate() and the write of the kept tail left the buffer empty
    import inspect

    monkeypatch.setitem(vars(plugin), 'MAX_OUTPUT', 100)
    source, first = inspect.getsourcelines(plugin._TailBuffer.write)
    lines = range(first + 1, first + len(source))

    class Abort(BaseException):
        pass

    for line in lines:
        buf = plugin._TailBuffer()
        buf.write('a' * 150 + 'KEEP')  # below 2 x MAX_OUTPUT: nothing trimmed yet

        def tracer(frame: types.FrameType, event: str, arg: object, line: int = line) -> Tracer:
            if frame.f_code is plugin._TailBuffer.write.__code__ and event == 'line' and frame.f_lineno == line:
                raise Abort()
            return tracer

        def start(frame: types.FrameType, event: str, arg: object) -> Tracer | None:
            return tracer if frame.f_code is plugin._TailBuffer.write.__code__ else None

        before = sys.gettrace()
        aborted = False
        sys.settrace(start)
        try:
            buf.write('b' * 60)  # crosses 2 x MAX_OUTPUT: a trim
        except Abort:
            aborted = True
        finally:
            sys.settrace(before)  # whatever tracer was there (a debugger, coverage)
        # the abort really fired on that line, and nothing written before it was lost (REVIEW.md TST-72)
        assert aborted, line
        assert 'KEEP' in buf.getvalue() or buf.getvalue().endswith('b' * 60), (line, buf.getvalue()[-80:])


def test_the_plugin_declares_the_supported_designer() -> None:
    """Only the current Designer is supported (README.md; REVIEW.md PLG-31)."""
    with open(os.path.join(os.path.dirname(PLUGIN_PACKAGE_DIR), 'pluginInfo.json'), encoding='utf-8') as f:
        assert json.load(f)['min_designer_version'].split('.')[0] == '16'


def test_a_jobs_after_reply_callbacks_run_on_the_main_thread_once_its_reply_is_sent(bridge: Bridge) -> None:
    # REVIEW.md SRV-151: quit_designer closed Designer's windows 300 ms after its call returned, a time, so the bridge
    # could still reply; the plugin now runs what a job hands it (_after_reply) once the reply is sent, on the main
    # thread, as the waker's `after` signal delivers it
    import builtins

    plugin, srv, _ = bridge
    ran: list[str] = []
    vars(builtins)['mcp_after_reply_ran'] = ran
    try:
        code = "import builtins\n_after_reply(lambda: builtins.mcp_after_reply_ran.append('after'))\nprint('JOB')"
        reply = _call(plugin, {'code': code})
        assert reply['ok'] and reply['output'] == 'JOB\n' and ran == []  # the reply first: nothing run yet
        deadline = time.monotonic() + 10
        while srv.waker.after.emitted == 0 and time.monotonic() < deadline:  # the client's thread, after its send
            time.sleep(0.01)
        assert srv.waker.after.emitted == 1
        assert (srv.waker._on_after, 'queued') in srv.waker.after.slots, "queued: run on the waker's thread"
        srv.waker._on_after()  # the main thread, delivering it
        assert ran == ['after']
        srv.waker._on_after()
        assert ran == ['after'], 'each runs once'
    finally:
        del vars(builtins)['mcp_after_reply_ran']


def test_a_jobs_after_reply_callbacks_are_handed_over_once_its_reply_is_sent_and_its_connection_closed(
    bridge: Bridge,
) -> None:
    # REVIEW.md TST-437: the test above passed with the emit moved before the send, as the fake signal never delivers;
    # here the connection logs its send and its close, and the waker its emit
    _, srv, _ = bridge
    log: list[str] = []

    class Connection:
        def __enter__(self) -> 'Connection':
            return self

        def __exit__(
            self, exc_type: type[BaseException] | None, exc: BaseException | None, tb: types.TracebackType | None
        ) -> None:
            log.append('closed')

        def sendall(self, data: bytes) -> None:
            log.append('sent the greeting' if b'nonce' in data else 'sent the reply')

        def settimeout(self, seconds: float) -> None:
            pass

        def recv(self, size: int) -> bytes:
            return b''  # the request, read whole: its answer isn't what is tested

    def authorised(
        data: bytes,
        nonce: str,
        release: Callable[[], None] = lambda: None,
        after: list[Callable[[], object]] | None = None,
    ) -> Reply:
        assert after is not None
        after.append(lambda: log.append('ran'))
        return {'ok': True, 'output': 'JOB', 'error': ''}

    srv._authorised = authorised  # the request's answer isn't what is tested
    # the reply's signal, its emit logged; a stand-in its type doesn't describe
    vars(srv.waker)['after'] = types.SimpleNamespace(emit=lambda: log.append('emitted'))
    srv._handle(cast(socket.socket, Connection()))  # a stand-in for the client's socket
    assert log == ['sent the greeting', 'sent the reply', 'closed', 'emitted'], log
    srv.waker._on_after()
    assert log[-1] == 'ran'


def test_an_abort_of_another_job_doesnt_land_in_an_after_reply_callback(bridge: Bridge) -> None:
    # REVIEW.md PLG-43: delivered inside another job's nested event loop, a callback ran under that job's tracer, whose
    # abort (a BaseException) left the callbacks queued after it unrun
    plugin, srv, _ = bridge
    ran: list[str] = []
    srv.waker.pending.put(lambda: ran.append('first'))
    srv.waker.pending.put(lambda: ran.append('second'))
    tracer = plugin._make_tracer(None, threading.Event(), [True])  # an abort due at the next traced event

    def delivered_in_another_job() -> None:
        sys.settrace(tracer)
        try:
            srv.waker._on_after()
        finally:
            sys.settrace(None)

    delivered_in_another_job()
    assert ran == ['first', 'second']


def test_an_after_reply_callback_that_raises_doesnt_stop_the_others(bridge: Bridge) -> None:
    import builtins

    plugin, srv, _ = bridge
    ran: list[str] = []
    vars(builtins)['mcp_after_reply_ran'] = ran
    try:
        code = (
            'import builtins\n'
            '_after_reply(lambda: 1 / 0)\n'
            "_after_reply(lambda: builtins.mcp_after_reply_ran.append('second'))"
        )
        assert _call(plugin, {'code': code})['ok']
        deadline = time.monotonic() + 10
        while srv.waker.after.emitted == 0 and time.monotonic() < deadline:
            time.sleep(0.01)
        srv.waker._on_after()
        assert ran == ['second']
    finally:
        del vars(builtins)['mcp_after_reply_ran']


# A job's activity, by what app_nap.py asks of macOS, and 'JOB' where the job runs (JOB)
ACTIVITY = ['beginActivityWithOptions:reason:', 'retain', 'JOB', 'endActivity:', 'release']
JOB = "import builtins, sys; builtins.mcp_asked.append(('JOB',)); print('JOB')\n"


@pytest.fixture
def asked(plugin: types.ModuleType, monkeypatch: pytest.MonkeyPatch) -> Callable[[], list[str]]:
    """On macOS, as far as the plugin sees: a function giving the steps of ACTIVITY so far, in order."""
    monkeypatch.setattr(sys, 'platform', 'darwin')
    monkeypatch.setitem(vars(builtins), 'mcp_asked', plugin.app_nap.asked)
    return lambda: [step for step, *_ in plugin.app_nap.asked if step in ACTIVITY]


@pytest.mark.parametrize(
    ('code', 'error'),
    [
        ('', ''),
        ("raise ValueError('boom')", 'ValueError: boom'),
        ('sys.exit(3)', 'SystemExit: 3'),
        ('while True: pass', 'ScriptAborted: timed out'),
        ('builtins.mcp_cancel()\nwhile True: pass', 'ScriptAborted: cancelled by client'),
    ],
    ids=['ends', 'raises', 'exits', 'times out', 'is cancelled'],
)
def test_macos_doesnt_slow_designer_while_a_job_runs_however_it_ends(
    bridge: Bridge, asked: Callable[[], list[str]], monkeypatch: pytest.MonkeyPatch, code: str, error: str
) -> None:
    plugin, srv, _ = bridge
    monkeypatch.setitem(vars(builtins), 'mcp_cancel', srv.cancel.set)
    reply = _call(plugin, {'code': JOB + code, 'timeout': 0.3})
    assert reply['output'] == 'JOB\n' and error in reply['error'] and reply['ok'] == (not error), reply
    assert asked() == ACTIVITY  # ended before the client has its answer
    _call(plugin, {'code': JOB})
    assert asked() == ACTIVITY * 2  # each job its own


def test_the_activity_lets_the_mac_sleep_and_is_the_one_ended_and_released(
    bridge: Bridge, asked: Callable[[], list[str]]
) -> None:
    # REVIEW.md TST-1477: other options, or another object ended or released, failed no test
    plugin, _, _ = bridge
    for _ in range(2):
        _call(plugin, {'code': JOB})
    messages = [message for message in plugin.app_nap.asked if message[0] in ACTIVITY]
    assert asked() == ACTIVITY * 2
    for begin, retain, _, end, release in (messages[:5], messages[5:]):
        _, _, (options, _), activity = begin
        # Apple's NSProcessInfo.h: NSActivityUserInitiated without NSActivityIdleSystemSleepDisabled
        assert options == 0x00FFFFFF & ~(1 << 20)
        assert retain[1] == release[1] == activity and end[2] == (activity,), messages


def test_a_job_the_bridge_fails_to_run_leaves_no_activity(
    bridge: Bridge, asked: Callable[[], list[str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    plugin, _, _ = bridge

    def fails(*args: object) -> Reply:
        raise MemoryError

    monkeypatch.setitem(vars(plugin), '_run', fails)
    assert 'the bridge failed running the job' in _call(plugin, {'code': JOB})['error']
    assert asked() == [step for step in ACTIVITY if step != 'JOB']


@pytest.mark.parametrize('platform', ['win32', 'linux'])
def test_nothing_is_asked_of_another_os(
    bridge: Bridge, asked: Callable[[], list[str]], monkeypatch: pytest.MonkeyPatch, platform: str
) -> None:
    monkeypatch.setattr(sys, 'platform', platform)
    plugin, _, _ = bridge
    assert _call(plugin, {'code': JOB})['output'] == 'JOB\n'
    assert plugin.app_nap.asked == [('JOB',)]


@pytest.mark.parametrize(
    ('failing', 'answer', 'said'),
    [
        (
            'beginActivityWithOptions:reason:',
            OSError('no'),
            'could not ask macOS to keep Designer at full speed during a job (no): ',
        ),
        ('beginActivityWithOptions:reason:', None, 'during a job (it gave no activity): '),
        ('endActivity:', OSError('no'), 'could not tell macOS that a job has ended (no): '),
    ],
    ids=['begin raises', 'begin gives none', 'end raises'],
)
def test_an_activity_that_fails_fails_no_job_and_is_printed_once(
    bridge: Bridge,
    asked: Callable[[], list[str]],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    failing: str,
    answer: OSError | None,
    said: str,
) -> None:
    plugin, _, _ = bridge
    sent = plugin.app_nap._send

    def send(receiver: int | None, selector: str, *arguments: int | bytes) -> int | None:
        if selector != failing:
            return cast(int, sent(receiver, selector, *arguments))
        if answer is None:
            return None
        raise answer

    monkeypatch.setitem(vars(plugin.app_nap), '_send', send)
    for _ in range(3):
        assert _call(plugin, {'code': JOB}) == {'ok': True, 'output': 'JOB\n', 'error': ''}
    printed = [line for line in capsys.readouterr().out.splitlines() if 'macOS' in line]
    assert len(printed) == 1 and said in printed[0], printed
    if failing != 'endActivity:':
        assert asked() == ['JOB'] * 3  # nothing to end
