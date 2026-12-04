"""What plays Designer: the plugin's side of the bridge (its docstring has the protocol), with no Designer behind it."""

import hmac
import json
import secrets
import socketserver
import threading
from types import TracebackType
from typing import cast

from project_constants import BRIDGE_PROTOCOL, Greeting, Reply
from server_tools.core import bridge_answer
from test_all_tools.common import POLL_S

READ_LIMIT_S = 30  # for a request to come whole: a limit, as the plugin has


class _Connection(socketserver.StreamRequestHandler):
    timeout = READ_LIMIT_S

    def handle(self) -> None:
        stand_in = cast(StandIn, self.server)
        greeting: Greeting = {'nonce': secrets.token_hex(16), 'protocol': BRIDGE_PROTOCOL}
        self.wfile.write(json.dumps(greeting).encode() + b'\n')
        answer, body = self.rfile.readline().rstrip(b'\n'), self.rfile.read()
        signed = bridge_answer(stand_in.token, greeting['nonce'], stand_in.port, body)
        reply: Reply = {'ok': False, 'output': '', 'error': 'invalid token'}
        if hmac.compare_digest(answer, signed):
            reply = {'ok': True, 'output': stand_in.text, 'error': ''}
        self.wfile.write(json.dumps(reply).encode())


class StandIn(socketserver.ThreadingTCPServer):
    """Listens on a free port of this machine, `port`, while its `with` block runs. It answers every request signed with
    its own `token` with `text`, and runs nothing. It refuses a request signed with another token, as the plugin does."""

    daemon_threads = True

    def __init__(self, text: str) -> None:
        super().__init__(('127.0.0.1', 0), _Connection)
        self.text = text
        self.token = secrets.token_hex(32)
        self.port = int(self.server_address[1])

    def __enter__(self) -> 'StandIn':
        threading.Thread(target=self.serve_forever, args=(POLL_S,), daemon=True).start()
        return self

    def __exit__(self, kind: type[BaseException] | None, error: BaseException | None, at: TracebackType | None) -> None:
        self.shutdown()
        self.server_close()
