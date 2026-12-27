"""Driving Claude Code: a `claude -p` process that gets its messages one after the other, with this repository's server as
its only one. Its flags and events were measured with version 2.1.336 (2026-12-04).

`talk` drives any such session: it works in a folder of the run's own, with none of the user's settings, servers, skills
or hooks. tests/qa_review calls it for a session on a real Designer.

`converse` is this suite's session, on a stand-in for Designer (stand_in.py). What is the user's stays out of it, but
for the login and the model's use:

- the server has a home folder of the run's own, with the stand-in's token in it. So it never reads the user's token;
- it may call three Designer tools beside get_guide, none of which starts or ends a Designer;
- the folder that Claude Code makes for it under `projects` is moved into the run's own."""

import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
from collections.abc import Iterable, Iterator, Mapping, Sequence
from pathlib import Path
from typing import IO, NamedTuple, TypedDict, cast

from claude_code import transcripts
from claude_code.stand_in import StandIn
from claude_code.transcripts import PREFIX, RAW_CODE, SERVER, Agent, _Message
from project_constants import TOKEN_FILE, Json
from test_all_tools.common import SERVER as SERVER_SCRIPT

TOOLS = ('get_guide', 'read_designer_log', 'describe_graph', RAW_CODE)
LOG = ''.join('[INFO] line %d of the log\n' % number for number in range(1, 21))  # read_designer_log's
FLAGS = [  # any session's
    '-p',
    '--verbose',
    '--input-format=stream-json',
    '--output-format=stream-json',
    '--strict-mcp-config',
    '--setting-sources=project',
]
OPTIONS = [  # this suite's
    '--tools=ToolSearch,Agent,SendMessage',
    '--max-budget-usd=4',  # a limit, several times what one session takes
    '--allowedTools',
    'Agent',
    'SendMessage',
    *(PREFIX + tool for tool in TOOLS),
]
LIMIT_S = 900  # for one session: a limit, several times what one takes
END_LIMIT_S = 30  # for its process to end, once asked


class Claude(NamedTuple):
    """The Claude Code of this machine."""

    command: str
    projects: str  # the folder of its transcripts


class Server(NamedTuple):
    """This repository's server, as a session has it."""

    name: str  # in Claude Code, which its tools' names start with
    environment: Mapping[str, str]


class Conversation(NamedTuple):
    """What came of one session."""

    agents: list[Agent]
    cost: float  # US dollars, as Claude Code counts them
    said: str  # its last answer


class _McpServer(TypedDict):
    name: str
    status: str


class Event(TypedDict, total=False):
    """A line of the process's output."""

    type: str
    subtype: str
    session_id: str
    task_id: str
    mcp_servers: list[_McpServer]  # an init's
    message: _Message  # an assistant's or a user's
    result: str  # a result's, and so are those below
    is_error: bool
    errors: list[str]
    total_cost_usd: float


def environment() -> dict[str, str]:
    """This process's environment, without what the Claude Code session that runs it may have set. CLAUDE_CONFIG_DIR
    stays, as the login is in that folder."""
    return {
        name: value
        for name, value in os.environ.items()
        if not name.startswith('CLAUDE') or name == 'CLAUDE_CONFIG_DIR'
    }


def found() -> Claude:
    """Claude Code, on the PATH and logged in. Raises SystemExit, saying what is missing."""
    command = shutil.which('claude')
    if command is None:
        raise SystemExit("claude isn't on the PATH: install Claude Code, or add its folder to the PATH.")
    # the answer holds the user's e-mail address too: nothing of it is printed
    asked = subprocess.run([command, 'auth', 'status'], capture_output=True, text=True, env=environment())
    try:
        status: dict[str, Json] = json.loads(asked.stdout)
        logged_in, projects = status['loggedIn'], str(status['projectsDirectory'])
    except (ValueError, KeyError) as e:
        raise SystemExit("`claude auth status` didn't say whether Claude Code is logged in: update Claude Code.") from e
    if not logged_in:
        raise SystemExit("Claude Code isn't logged in: run `claude`, then /login.")
    return Claude(command, projects)


def talk(
    claude: Claude,
    server: Server,
    options: Sequence[str],
    folder: Path,
    messages: Iterable[str],
    more: Mapping[str, str],
    events: Path | None = None,
) -> '_Session':
    """A session that gets `messages`, one after the other, and has ended. It works in the folder `work` that this makes in
    `folder`, empty, with `server` as its only one. Its errors are in `folder`'s errors.txt. `options` are the command's
    beside FLAGS, and `more` the environment variables of this session alone. `events` is the file that gets the
    process's output as it comes, for a caller that reads it."""
    work, temp = folder / 'work', folder / 'temp'
    for made in (work, temp):
        made.mkdir(parents=True)
    config = folder / 'mcp.json'
    command = {'command': sys.executable, 'args': [SERVER_SCRIPT], 'env': dict(server.environment)}
    config.write_text(json.dumps({'mcpServers': {server.name: command}}), encoding='utf-8')
    with (
        open(folder / 'errors.txt', 'w', encoding='utf-8') as errors,
        open(events, 'w', encoding='utf-8') if events else contextlib.nullcontext() as log,
    ):
        process = subprocess.Popen(
            [claude.command, *FLAGS, *options, '--mcp-config', str(config)],
            cwd=work,
            env={**environment(), 'CLAUDE_CODE_TMPDIR': str(temp), **more},
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=errors,
            encoding='utf-8',
        )
        session = _Session(process, log)
        limit = threading.Timer(LIMIT_S, process.terminate)
        limit.start()
        try:
            for message in messages:
                session.say(message)
            session.end()
        except BaseException:  # the run is being stopped
            process.terminate()
            raise
        finally:
            limit.cancel()
            _ended(process)
    return session


def converse(
    claude: Claude, model: str, folder: Path, messages: Iterable[str], answer: str, more: Mapping[str, str]
) -> Conversation:
    """A session of this suite (talk) in `folder`, which it makes. `answer` is what the stand-in gives each call that
    reaches it. Its transcripts are in `folder` at the end."""
    home = folder / 'home'
    home.mkdir(parents=True)
    (folder / 'designer.log').write_text(LOG, encoding='utf-8')
    with StandIn(answer) as designer:
        (home / os.path.basename(TOKEN_FILE)).write_text(designer.token, encoding='utf-8')
        server = Server(
            SERVER,
            {
                'HOME': str(home),
                'USERPROFILE': str(home),  # what Windows has for it
                'SD_BRIDGE_PORT': str(designer.port),
                'SD_DESIGNER_LOG': str(folder / 'designer.log'),
                'SD_SNAPSHOT_DIR': str(folder / 'snapshots'),
            },
        )
        try:
            session = talk(claude, server, ['--model', model, *OPTIONS], folder, messages, more)
        finally:
            moved = _transcripts(Path(claude.projects), folder / 'work')
    return Conversation(transcripts.read(moved), sum(session.costs.values()), session.said)


def events_in(lines: Iterable[str]) -> Iterator[Event]:
    """The events of a process's output, but for one cut short as the process was ended."""
    for line in lines:
        try:
            event: Event = json.loads(line)
        except ValueError:
            continue
        yield event


class _Session:
    """The messages and the events of a Claude Code process."""

    def __init__(self, process: subprocess.Popen[str], log: IO[str] | None = None) -> None:
        self.stdin, self.stdout = cast(IO[str], process.stdin), cast(IO[str], process.stdout)
        self.log = log  # gets the output as it comes
        self.costs: dict[str, float] = {}  # by session: /clear starts another one, and the count again
        self.said = ''
        self.running: set[str] = set()  # its subagents

    def say(self, text: str) -> None:
        """Sends a message, and returns once it is answered and no subagent runs any more. A session that answers while
        one runs answers again once that one ends. Returns too if the process ended."""
        message = {'type': 'user', 'message': {'role': 'user', 'content': text}}
        try:
            self.stdin.write(json.dumps(message) + '\n')
            self.stdin.flush()
        except OSError:  # it ended before: at its budget, or at LIMIT_S
            return
        for event in self._events():
            if self._answered(event) and not self.running:
                return

    def end(self) -> None:
        """Returns once the process has said all it had to say."""
        with contextlib.suppress(OSError):  # it ended before
            self.stdin.close()
        for event in self._events():
            self._answered(event)

    def _events(self) -> Iterator[Event]:
        """The events as they come."""
        return events_in(self._lines())

    def _lines(self) -> Iterator[str]:
        for line in self.stdout:
            if self.log:
                self.log.write(line)
                self.log.flush()
            yield line

    def _answered(self, event: Event) -> bool:
        """Takes in an event. Whether it ends an answer."""
        kind = event.get('subtype')
        if event['type'] == 'system' and kind == 'task_started':
            self.running.add(event['task_id'])
        if event['type'] == 'system' and kind == 'task_notification':
            self.running.discard(event['task_id'])
        if event['type'] != 'result':
            return False
        self.costs[event['session_id']] = event.get('total_cost_usd', 0)
        self.said = event.get('result') or str(kind)
        return True


def _ended(process: subprocess.Popen[str]) -> None:
    """Returns once the process has ended: by itself, else asked to, else killed. One that ends by itself or when asked
    also ends its server, and removes what Claude Code keeps of a running session."""
    for end in (process.terminate, process.kill):
        try:
            process.wait(END_LIMIT_S)
        except subprocess.TimeoutExpired:
            end()
    process.wait()


def _transcripts(projects: Path, work: Path) -> Path:
    """Where the transcripts of the sessions that worked in `work` are now: beside it, moved out of Claude Code's
    `projects`. Claude Code names their folder there after `work`'s path, whose part that mkdtemp made is this run's
    alone, so no folder of the user's is moved."""
    moved = work.parent / 'transcripts'
    for made in projects.glob('*' + re.sub(r'[^A-Za-z0-9]', '-', '-'.join(work.parts[-3:]))):
        shutil.move(made, moved)
    return moved
