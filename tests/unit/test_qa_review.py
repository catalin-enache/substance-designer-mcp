"""The command that asks a fresh Claude about a material (tests/qa_review), without Claude Code or Designer: a script
plays `claude`, and FakeDesigner answers the server's tools."""

import asyncio
import json
import os
import re
import signal
import sys
import tempfile
import tomllib
from collections.abc import Awaitable, Callable
from pathlib import Path
from types import SimpleNamespace
from typing import NamedTuple, NoReturn, Protocol, TypedDict, cast

import pytest
from hook_calls import load_script
from selftest_fakes import code_of, tool_result

from claude_code import session
from claude_code.session import Claude, Server
from conftest import ROOT
from project_constants import Json, ToolArgs
from qa_review import command, designer, events, materials, report
from qa_review.events import Asked, Called
from test_all_tools import alone
from test_all_tools.common import PORT, Call, NoListing

MODEL = 'claude-opus-5-5'
TOOL = 'mcp__substance-designer__'
AGENTS = 'Started by an agent: disposable, nothing in it is kept.'
USERS = "Not started by an agent: it is the user's."
TALK = session.talk  # the real one, which `fake` takes away

# Plays `claude`: it writes down what it was given and what it finds, then answers each message as ANSWERS says. It
# changes the copy it was given, as a session that saves it does
FAKE_CLAUDE = """\
import json, os, sys
from pathlib import Path

here = Path(sys.argv[0]).parent
server = json.loads(Path(sys.argv[sys.argv.index('--mcp-config') + 1]).read_text())['mcpServers']['substance-designer']
materials = Path.cwd().parent / 'materials'
(here / 'log.json').write_text(json.dumps({
    'argv': sys.argv[1:],
    'environment': dict(os.environ),
    'server': server['env'],
    'folder': str(Path.cwd().parent),
    'work': [path.name for path in Path.cwd().iterdir()],
    'materials': sorted(path.relative_to(materials).as_posix() for path in materials.rglob('*')),
}))
(materials / 'Wall.sbs').write_text('saved')
for line, answer in zip(sys.stdin, json.loads((here / 'answers.json').read_text())):
    for event in answer:
        print(json.dumps(event), flush=True)
"""


def _calls(*calls: tuple[str, dict[str, Json], str, bool]) -> list[dict[str, Json]]:
    """The events of `calls`, each a tool, its arguments, its result and whether that is an error."""
    made: list[dict[str, Json]] = []
    for number, (tool, arguments, result, error) in enumerate(calls):
        use = 'use-%d' % number
        asked: Json = {'type': 'tool_use', 'id': use, 'name': tool, 'input': arguments}
        content = result if error else json.dumps({'result': result}, separators=(',', ':'))
        answer: Json = {'type': 'tool_result', 'tool_use_id': use, 'is_error': error, 'content': content}
        made += [
            {'type': 'assistant', 'message': {'id': use, 'model': MODEL, 'content': [asked]}},
            {'type': 'user', 'message': {'content': [answer]}},
        ]
    return made


def _answer(text: str) -> dict[str, Json]:
    good: dict[str, Json] = {'subtype': 'success', 'is_error': False, 'result': text, 'total_cost_usd': 0.25}
    return {'type': 'result', 'session_id': 's', **good}


def _init(status: str = 'connected') -> dict[str, Json]:
    servers: Json = [{'name': 'substance-designer', 'status': status}]
    return {'type': 'system', 'subtype': 'init', 'model': MODEL, 'mcp_servers': servers}


def _read(folder: Path, made: list[dict[str, Json]], messages: int = 1, errors: str = '') -> Asked:
    (folder / 'events.jsonl').write_text(''.join(json.dumps(event) + '\n' for event in made), encoding='utf-8')
    (folder / 'errors.txt').write_text(errors, encoding='utf-8')
    return events.read(folder / 'events.jsonl', messages, folder / 'errors.txt')


# What a session did


def test_the_answers_the_calls_and_the_model_are_read(tmp_path: Path) -> None:
    made = _calls(
        ('ToolSearch', {'query': 'designer'}, 'found', False),
        (TOOL + 'describe_graph', {'guide_code': 'ab12', 'summary': True}, 'graph Wall: 4 nodes', False),
    )
    asked = _read(tmp_path, [_init(), *made, _answer('Which one?'), _init(), _answer('In the levels.')], 2)
    assert asked == Asked(
        answers=['Which one?', 'In the levels.'],
        # a guide code says nothing about what it did
        calls=[Called('ToolSearch', {'query': 'designer'}, ''), Called('describe_graph', {'summary': True}, '')],
        model=MODEL,
        failure='',
    )


def test_a_call_refused_or_failed_says_what_it_was_told(tmp_path: Path) -> None:
    script_error = 'one\n--- ERROR ---\nTraceback (most recent call last):\n  File "x"\nValueError: no such node'
    made = _calls(
        (TOOL + 'describe_graph', {}, 'Error executing tool describe_graph: Not run: that code is used.\nRead', True),
        (TOOL + 'execute_designer_code', {'code': 'x'}, script_error, False),
        (TOOL + 'launch_designer', {}, "Claude requested permissions to use it, but you haven't granted it", True),
    )
    asked = _read(tmp_path, [_init(), *made, _answer('Done.')])
    assert [call.error for call in asked.calls] == [
        'Error executing tool describe_graph: Not run: that code is used. Read',
        'ValueError: no such node',
        "Claude requested permissions to use it, but you haven't granted it",
    ]


@pytest.mark.parametrize(
    'last, says',
    [
        ({'subtype': 'error_max_budget_usd', 'is_error': True, 'total_cost_usd': 4.1}, 'budget'),
        ({'subtype': 'success', 'is_error': True, 'result': 'Not logged in · Please run /login'}, 'Please run /login'),
        ({'subtype': 'error_during_execution', 'is_error': True, 'errors': ['the API is down']}, 'the API is down'),
        ({'subtype': 'error_of_a_new_kind'}, 'error_of_a_new_kind'),
    ],
)
def test_an_error_of_claude_code_is_a_failure_and_no_answer(tmp_path: Path, last: dict[str, Json], says: str) -> None:
    asked = _read(tmp_path, [_init(), _answer('Which one?'), {'type': 'result', **last}], 2)
    assert (asked.answers, says in asked.failure) == (['Which one?'], True), asked.failure


def test_a_session_that_ended_before_its_last_answer_is_a_failure(tmp_path: Path) -> None:
    begun = _calls((TOOL + 'node_stats', {}, 'a result', False))[:1]
    asked = _read(tmp_path, [_init(), _answer('Which one?'), *begun], 2)
    assert asked.calls == [Called('node_stats', {}, 'no result came')]
    assert (asked.answers, 'ended before its answer' in asked.failure) == (['Which one?'], True), asked.failure
    assert 'is not in the cost' in asked.failure  # Claude Code counts it with an answer


def test_a_claude_that_never_began_is_a_failure_with_its_error(tmp_path: Path) -> None:
    asked = _read(tmp_path, [], errors="usage\nerror: unknown option '--x'\n")
    assert (asked.answers, asked.calls) == ([], [])
    assert 'ended before its answer' in asked.failure and "error: unknown option '--x'" in asked.failure


def test_an_answer_without_the_servers_tools_is_a_failure(tmp_path: Path) -> None:
    asked = _read(tmp_path, [_init('failed'), _answer('I have no Designer tools.')])
    assert (asked.answers, 'did not connect' in asked.failure) == ([], True), asked.failure


def test_an_event_cut_short_as_the_session_was_ended_is_left_out(tmp_path: Path) -> None:
    (tmp_path / 'events.jsonl').write_text(json.dumps(_init()) + '\n{"type": "resu', encoding='utf-8')
    (tmp_path / 'errors.txt').touch()
    assert 'ended before its answer' in events.read(tmp_path / 'events.jsonl', 1, tmp_path / 'errors.txt').failure


# What is printed


ASKED = Asked(
    answers=['Which one?', 'In the levels.\nTell someone@example.com.'],
    calls=[Called('describe_graph', {'summary': True}, ''), Called('node_stats', {'node_id': '7'}, 'no such node')],
    model=MODEL,
    failure='',
)


def test_the_text_holds_each_answer_the_calls_the_cost_the_time_and_the_change() -> None:
    text = report.shown(['Where is it?', 'The base colour.'], ASKED, 0.3, 24.4, 'nothing changed', 'not kept')
    parts = ['Where is it?', 'Which one?', 'The base colour.', 'In the levels.', MODEL, '0.30', '24 s']
    assert [part for part in parts if part not in text] == []
    assert text.index('Which one?') < text.index('The base colour.') < text.index('In the levels.')
    assert '1. describe_graph {"summary": true}\n' in text
    assert '2. node_stats {"node_id": "7"}\n     ERROR: no such node' in text
    assert re.search(r'2 calls, 1 with an error', text)
    assert text.endswith('\nWhat changed in the material: nothing changed\nThe material as Claude left it: not kept')


def test_an_e_mail_address_is_never_printed(capsys: pytest.CaptureFixture[str]) -> None:
    report.say(report.shown(['Where is it?', 'The base colour.'], ASKED, 0.3, 24.4, 'nothing changed', 'not kept'))
    out = capsys.readouterr().out
    assert 'example.com' not in out and 'Tell <e-mail>' in out


def test_a_failed_session_is_said_to_have_failed_with_no_final_answer() -> None:
    asked = ASKED._replace(answers=['Which one?'], failure='it reached its budget')
    text = report.shown(['Where is it?', 'The base colour.', 'Thanks.'], asked, 0.3, 24.4, 'nothing changed', '')
    assert 'NO ANSWER to message 2 of 3: it reached its budget' in text and 'Which one?' in text
    assert 'The base colour.' in text and 'Thanks.' not in text  # not reached
    assert text.count('Answer') == 1


def test_a_cost_that_claude_code_never_gave_is_not_said_to_be_nothing() -> None:
    assert 'Cost: not known' in report.shown(['Where is it?', 'The base colour.'], ASKED, None, 1, '', '')


def test_the_last_words_of_a_session_whose_designer_was_lost_are_no_answer() -> None:
    lost = events.lost(ASKED, 'Designer crashed')
    assert lost.answers == ['Which one?'] and lost.failure.startswith(
        'Designer crashed. Claude had said: In the levels.'
    )
    spent = events.lost(ASKED._replace(answers=['Which one?'], failure='it reached its budget'), 'Designer crashed')
    assert (spent.answers, spent.failure) == (['Which one?'], 'Designer crashed. Also, it reached its budget')


# The Designer's side


class FakeDesigner:
    """Answers the server's tools as a Designer with the packages `open` does. `graphs` are those of the material, and
    `differs` the difference that diff_graph finds in one, by its address."""

    def __init__(self) -> None:
        self.open: list[str] = []
        self.library = ['/Designer/packages/bevel.sbs']  # one that a tool loaded
        self.graphs = ['pkg:///Wall']
        self.differs: dict[str, str] = {}
        self.warns = ''
        self.answers = True
        self.users = False  # the Designer that answers is the user's
        self.agents = {PORT: 1}  # the Designers that agents started and that still run: port, process ID
        self.meanwhile: Callable[[], None] = lambda: None  # what happens in it during the session
        self.refuses_to_save = ''  # this file
        self.save_warns = ''
        self.example_says = 'Saved trim sheet to x'
        self.snapshots: list[Path] = []
        self.calls: list[tuple[str, ToolArgs]] = []

    async def __call__(self, name: str, args: ToolArgs | None = None) -> SimpleNamespace:
        given = args or {}
        self.calls.append((name, given))
        if not self.answers:
            return tool_result('Designer is not reachable', True)
        if name == 'designer_status':
            listed = [
                'package: %s\n    SDSBSCompGraph Of%d' % one[::-1] for one in enumerate([*self.library, *self.open])
            ]
            return tool_result('\n'.join([USERS if self.users else AGENTS, *listed, 'open graph: none']))
        if name == 'open_package':
            path = str(given['path'])
            already = path in self.open
            self.open += [] if already else [path]
            graphs = ['graph %s: %s' % (address.rpartition('/')[2], address) for address in self.graphs]
            first = '%s is open already.' % path if already else 'opened ' + path
            return tool_result('\n'.join([first, *graphs, *([self.warns] if self.warns else [])]))
        if name == 'snapshot_graph':
            taken = Path(os.environ['SD_SNAPSHOT_DIR'], 'Wall', '1.sbs')
            taken.parent.mkdir(parents=True, exist_ok=True)
            taken.write_text('as it was opened')
            self.snapshots.append(taken)
            return tool_result('snapshot of Wall saved: %s' % taken)
        if name == 'save_package':
            if Path(str(given['graph_or_path'])).name == self.refuses_to_save:
                return tool_result('it uses a graph of a package never saved', True)
            package = Path(str(given['graph_or_path']))
            package.write_text(package.read_text() + ', then by Designer')
            (package.parent / '.autosave').mkdir(exist_ok=True)  # Designer's backups, there at times
            return tool_result('saved %s\n%s' % (package, self.save_warns))
        if name == 'create_graph':
            Path(str(given['save_path'])).write_text('built')
            self.open.append(str(given['save_path']))
        if name == 'diff_graph':
            return tool_result(self.differs.get(str(given['graph']), 'Wall (live) vs x: 0 changed\nNo differences.'))
        if code_of(args) == designer.CLOSE_ALL:
            self.open.clear()
        if 'GRAPH_ID' in code_of(args):
            return tool_result(self.example_says)
        return tool_result('LIBS=' + '|'.join(self.library) + '\nHIDDEN=True')


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> FakeDesigner:
    made = FakeDesigner()
    monkeypatch.setattr(alone, 'SCRATCH_ROOT', str(tmp_path / 'scratch'))
    monkeypatch.setattr(sys, 'platform', 'darwin')  # the command runs on macOS only
    monkeypatch.setattr(designer, 'users_designer_running', lambda: False)
    monkeypatch.setattr(designer, 'agents_designers', lambda: made.agents)

    # a guard that broke would else start a real session, on the user's plan
    def paid(*_: object, **__: object) -> NoReturn:
        raise AssertionError('a real session of Claude Code would have started')

    monkeypatch.setattr(session, 'found', paid)
    monkeypatch.setattr(session, 'talk', paid)

    # drive's own session with the server, whose guide has its tests
    async def session_with[T](job: Callable[[Call, None], Awaitable[T]], port: int) -> T:
        return await job(cast(Call, made), None)

    async def read_guide(c: Call) -> None:
        pass

    monkeypatch.setattr(designer, '_session', session_with)
    monkeypatch.setattr(designer, 'read_guide', read_guide)
    return made


COPY, AS_OPENED = Path('/copies/Wall.sbs'), Path('/snapshots/Wall.sbs')


def _changes(fake: FakeDesigner, graphs: list[str] | None = None) -> str | None:
    was = designer.Opened(COPY, graphs or fake.graphs, AS_OPENED, [])
    return designer.drive(1, lambda c: designer.changes(c, was))


def test_the_users_designer_is_refused(fake: FakeDesigner, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(designer, 'users_designer_running', lambda: True)
    with pytest.raises(SystemExit, match='close it'):
        designer.drive(1, lambda c: designer.ready(c, 1))
    assert fake.calls == []


def test_processes_that_cannot_be_listed_are_refused_too(fake: FakeDesigner, monkeypatch: pytest.MonkeyPatch) -> None:
    def fails() -> bool:
        raise NoListing('pgrep is missing')

    monkeypatch.setattr(designer, 'users_designer_running', fails)
    with pytest.raises(SystemExit, match='pgrep is missing'):
        designer.drive(1, lambda c: designer.ready(c, 1))


def test_packages_left_open_are_refused_and_stay_open(fake: FakeDesigner) -> None:
    # they may be another agent's work, and the fresh Claude would see them
    fake.open = ['/work/Other.sbs']
    with pytest.raises(SystemExit, match=r'/work/Other\.sbs.* drops what is unsaved in it'):
        designer.drive(1, lambda c: designer.ready(c, 1))
    assert fake.open == ['/work/Other.sbs']


def test_the_copy_is_opened_and_its_first_graph_shown(fake: FakeDesigner) -> None:
    fake.graphs = ['pkg:///Wall', 'pkg:///parts/Brick']
    fake.warns = "WARNING: Designer can't find or read these files: a.png"
    was = designer.drive(1, lambda c: designer.opened(c, COPY))
    assert was == designer.Opened(COPY, fake.graphs, fake.snapshots[0], [fake.warns])
    # what it was as the question can be asked: Designer changes some files as it opens them, and as it shows a graph
    assert fake.calls[-2:] == [('open_graph', {'graph': 'pkg:///Wall'}), ('snapshot_graph', {'graph': 'pkg:///Wall'})]


def test_a_material_without_a_graph_is_refused(fake: FakeDesigner) -> None:
    fake.graphs = []
    with pytest.raises(SystemExit, match='no compositing graph'):
        designer.drive(1, lambda c: designer.opened(c, COPY))


def test_nothing_changed_is_said_plainly(fake: FakeDesigner) -> None:
    fake.open = [str(COPY)]
    fake.graphs = ['pkg:///Wall', 'pkg:///parts/Brick']
    assert _changes(fake) == designer.NOTHING
    # diff_graph compares neither frames, nor comments, nor the graph's attributes
    assert re.search('no change.* nodes.* Frames, comments.* not compared', designer.NOTHING)
    # against it as it was opened: the copy's own file moves when the fresh Claude saves it
    compared = [args for name, args in fake.calls if name == 'diff_graph']
    assert compared == [{'graph': address, 'against': str(AS_OPENED)} for address in fake.graphs]


def test_every_change_is_said(fake: FakeDesigner) -> None:
    fake.open = [str(COPY), '/elsewhere/New.sbs']
    fake.differs = {'pkg:///Wall': 'Wall (live) vs x: 1 changed\nlevels 7: 0.5 -> 0.7'}
    fake.graphs = ['pkg:///Wall', 'pkg:///Added']
    text = _changes(fake, ['pkg:///Wall', 'pkg:///Gone']) or ''
    # a package never saved has no name but its graphs'
    for part in ('0.5 -> 0.7', 'pkg:///Added', 'pkg:///Gone', '/elsewhere/New.sbs (SDSBSCompGraph Of2)'):
        assert part in text, part
    assert designer.NOTHING not in text and 'bevel.sbs' not in text and designer.CLOSED not in text
    # only the material's own graphs are compared (REVIEW.md AGT-166)
    assert 'left open beside it (whether it changed is not known): ' in text


def test_a_copy_no_longer_open_is_said(fake: FakeDesigner) -> None:
    assert designer.CLOSED in (_changes(fake) or '')


def test_a_comparison_that_fails_says_that_the_change_is_not_known(fake: FakeDesigner) -> None:
    # the answer is paid for: it is still printed
    fake.open = [str(COPY)]

    async def compare(c: Call) -> str | None:
        return await designer.changes(c, designer.Opened(COPY, ['pkg:///Wall'], AS_OPENED, []))

    async def fails(name: str, args: ToolArgs | None = None) -> SimpleNamespace:
        return tool_result('no such file: x', True) if name == 'diff_graph' else await fake(name, args)

    said = asyncio.run(compare(cast(Call, fails))) or ''
    assert said.startswith('not known: diff_graph: no such file')


def test_a_copy_closed_before_a_comparison_that_fails_is_still_said(fake: FakeDesigner, tmp_path: Path) -> None:
    # two open graphs share the address once the copy was saved under another name: diff_graph can refuse to choose
    copy = tmp_path / 'Wall.sbs'
    copy.write_text('as it was')

    async def fails(name: str, args: ToolArgs | None = None) -> SimpleNamespace:
        return tool_result('2 open graphs have the address', True) if name == 'diff_graph' else await fake(name, args)

    was = designer.Opened(copy, fake.graphs, AS_OPENED, [])
    came = designer.drive(1, lambda _: designer.ended(cast(Call, fails), was))
    assert designer.CLOSED in (came.changed or '') and '2 open graphs' in (came.changed or '')
    assert [designer.CLOSED in lack for lack in came.lacks] == [True]


def test_a_designer_that_no_longer_answers_has_no_comparison_and_nothing_to_close(fake: FakeDesigner) -> None:
    fake.answers = False
    assert _changes(fake) is None
    designer.drive(1, designer.emptied)
    assert {name for name, _ in fake.calls} == {'designer_status'}


# An agent's Designer can crash during a session, which may last 15 minutes, and the user open theirs: it takes the port
# the other had


def test_nothing_is_closed_in_the_users_designer(fake: FakeDesigner) -> None:
    fake.users = True
    fake.open = ['/of the user/Unsaved.sbs']
    designer.drive(1, designer.emptied)
    assert ({name for name, _ in fake.calls}, fake.open) == ({'designer_status'}, ['/of the user/Unsaved.sbs'])


def test_nothing_is_compared_in_the_users_designer(fake: FakeDesigner) -> None:
    fake.users = True
    assert (_changes(fake), {name for name, _ in fake.calls}) == (None, {'designer_status'})


@pytest.mark.parametrize('job', ['opened', 'build'])
def test_nothing_is_opened_or_built_in_the_users_designer(fake: FakeDesigner, tmp_path: Path, job: str) -> None:
    fake.users = True
    with pytest.raises(SystemExit, match='no longer answers'):
        if job == 'opened':
            designer.drive(1, lambda c: designer.opened(c, COPY))
        else:
            designer.drive(1, lambda c: materials.build(c, tmp_path))
    assert {name for name, _ in fake.calls} == {'designer_status'}


# The whole command


def test_no_test_here_can_start_a_real_session(fake: FakeDesigner, tmp_path: Path) -> None:
    with pytest.raises(AssertionError, match='real session'):
        session.found()
    with pytest.raises(AssertionError, match='real session'):
        session.talk(Claude('claude', 'its projects'), Server('s', {}), [], tmp_path, [], {})


@pytest.fixture
def material(tmp_path: Path) -> Path:
    """A material with its dependencies, in a folder with something else of the user's."""
    folder = tmp_path / 'of the user'
    for made in ('dependencies/noise', 'Wall.resources', 'Other.resources'):
        (folder / made).mkdir(parents=True)
    for name in ('Wall.sbs', 'Other.sbs', 'dependencies/noise/noise.sbs', 'Wall.resources/a-moss.png'):
        (folder / name).write_text('as it was')
    return folder / 'Wall.sbs'


# the material's own files: its images are in the folder Designer names after it
ITS_FILES = [
    'Wall.resources',
    'Wall.resources/a-moss.png',
    'Wall.sbs',
    'dependencies',
    'dependencies/noise',
    'dependencies/noise/noise.sbs',
]


class Log(TypedDict, total=False):
    """What FAKE_CLAUDE wrote down, or nothing when it never ran."""

    argv: list[str]
    environment: dict[str, str]
    server: dict[str, str]
    folder: str
    work: list[str]
    materials: list[str]


class Came(NamedTuple):
    code: str | int | None
    log: Log


class Run(Protocol):
    """The command, run on the material with these words after the question. `answers` are the events that FAKE_CLAUDE
    prints for each message. What came: the exit code, and what FAKE_CLAUDE wrote down."""

    def __call__(self, *words: str, answers: list[list[dict[str, Json]]] | None = None) -> Came: ...


@pytest.fixture
def closed(fake: FakeDesigner, monkeypatch: pytest.MonkeyPatch) -> list[int | None]:
    """The ports whose Designer the command ended."""
    ports: list[int | None] = []

    def close(port: int | None = None) -> int:
        ports.append(port)
        fake.agents.pop(port or PORT, None)
        return 1

    monkeypatch.setattr(command, 'close', close)
    return ports


def _after[**P, T](first: Callable[[], None], then: Callable[P, T]) -> Callable[P, T]:
    def both(*args: P.args, **kwargs: P.kwargs) -> T:
        first()
        return then(*args, **kwargs)

    return both


@pytest.fixture
def run(fake: FakeDesigner, material: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Run:
    script = tmp_path / 'claude.py'
    script.write_text(FAKE_CLAUDE)
    monkeypatch.setattr(session, 'FLAGS', [str(script), *session.FLAGS])
    monkeypatch.setattr(session, 'found', lambda: Claude(sys.executable, 'its projects'))
    monkeypatch.setattr(session, 'talk', _after(lambda: fake.meanwhile(), TALK))
    monkeypatch.setenv('CLAUDECODE', '1')
    given = tmp_path / 'answers.json'
    given.write_text(json.dumps([[_init(), _answer('In the levels.')]]))

    def ran(*words: str, answers: list[list[dict[str, Json]]] | None = None) -> Came:
        if answers:
            given.write_text(json.dumps(answers))
        monkeypatch.setattr(sys, 'argv', ['tests/qa_review', str(material), 'Where is it?', *words])
        with pytest.raises(SystemExit) as ended:
            command.main()
        log = tmp_path / 'log.json'
        return Came(ended.value.code, cast(Log, json.loads(log.read_text())) if log.exists() else {})

    return ran


def test_a_fresh_claude_gets_a_copy_with_its_dependencies_and_nothing_else(
    run: Run,
    fake: FakeDesigner,
    material: Path,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    came = run('--port', '9001', '--results', str(tmp_path / 'results'))
    assert came.code == 0
    log = came.log
    assert log['materials'] == ITS_FILES
    assert log['work'] == []
    folder = Path(log['folder'])
    assert not folder.exists() and fake.open == []  # the copy removed, its package closed
    assert not folder.is_relative_to(ROOT) and folder.is_relative_to(Path(tempfile.gettempdir()).resolve())
    # it sees these paths: nothing in the part chosen here says that it is watched
    chosen = [command.FOLDER_STARTS, *(name for name in log['server'].values() if name.startswith(str(folder)))]
    assert not re.search('qa|test|review|judge', ' '.join(chosen).replace(str(folder), ''), re.I)
    # compared with the snapshot taken before the question, which goes too: the fresh Claude saved its copy
    assert [args['against'] for name, args in fake.calls if name == 'diff_graph'] == [str(fake.snapshots[0])]
    assert not fake.snapshots[0].exists()
    assert [path.read_text() for path in sorted(material.parent.rglob('*.sbs'))] == ['as it was'] * 3
    out = capsys.readouterr().out
    assert 'In the levels.' in out and 'What changed in the material: ' + designer.NOTHING in out
    assert '"In the levels."' in (tmp_path / 'results' / '1.jsonl').read_text()
    assert 'The material as Claude left it: not kept, as no change was found\n' in out
    assert [path.name for path in (tmp_path / 'results').iterdir()] == ['1.jsonl']


def test_a_material_that_changed_is_kept_as_claude_left_it(
    run: Run, fake: FakeDesigner, material: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fake.differs = {'pkg:///Wall': 'Wall (live) vs x: 1 changed\nlevels 7: 0.5 -> 0.7'}
    results = tmp_path / 'results'
    assert run('--times', '2', '--results', str(results)).code == 0
    # with its dependencies, whose paths in it are relative. What Claude never saved is in it too: Designer saves it
    for time in ('1', '2'):
        assert sorted(path.relative_to(results / time).as_posix() for path in (results / time).rglob('*')) == ITS_FILES
        assert (results / time / 'Wall.sbs').read_text() == 'saved, then by Designer'
    out = capsys.readouterr().out
    assert 'The material as Claude left it: %s\n' % (results / '2' / 'Wall.sbs') in out and 'may lack' not in out
    assert [path.read_text() for path in sorted(material.parent.rglob('*.sbs'))] == ['as it was'] * 3


BESIDE = 'dependencies/noise/noise.sbs'


def _opens_beside(fake: FakeDesigner) -> None:
    fake.open.append(str(Path(fake.open[0]).parent / BESIDE))


def test_a_package_changed_beside_the_material_is_kept_too(run: Run, fake: FakeDesigner, tmp_path: Path) -> None:
    # Claude opened one of dependencies/ and never saved it: the material's file alone would render as before
    fake.meanwhile = lambda: _opens_beside(fake)
    assert run('--results', str(tmp_path / 'r')).code == 0
    assert (tmp_path / 'r' / '1' / BESIDE).read_text() == 'as it was, then by Designer'


def test_what_the_kept_material_may_lack_is_said(
    run: Run, fake: FakeDesigner, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Claude saved its package under another name, elsewhere, and Designer warns about what is left
    def saved_elsewhere() -> None:
        fake.open = ['/elsewhere/New.sbs']

    fake.meanwhile = saved_elsewhere
    fake.save_warns = 'WARNING: opened again, this file loses these calls'
    assert run('--results', str(tmp_path / 'r')).code == 0
    lacks = [line for line in capsys.readouterr().out.splitlines() if line.startswith('What it may lack: ')]
    assert len(lacks) == 1
    for part in ('saved under another name', '/elsewhere/New.sbs', 'loses these calls'):
        assert part in lacks[0], part


def test_a_package_beside_the_material_that_cannot_be_saved_is_said(
    run: Run, fake: FakeDesigner, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fake.meanwhile = lambda: _opens_beside(fake)
    fake.refuses_to_save = 'noise.sbs'
    assert run('--results', str(tmp_path / 'r')).code == 0
    assert re.search('What it may lack: .*noise.sbs, which could not be saved: ', capsys.readouterr().out)
    assert (tmp_path / 'r' / '1' / 'Wall.sbs').read_text() == 'saved, then by Designer'


def test_a_material_that_cannot_be_kept_is_said_with_why_and_its_answer_still_counts(
    run: Run, fake: FakeDesigner, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fake.differs = {'pkg:///Wall': 'Wall (live) vs x: 1 changed\nlevels 7: 0.5 -> 0.7'}
    fake.refuses_to_save = 'Wall.sbs'
    assert run('--results', str(tmp_path / 'r')).code == 0
    said = 'The material as Claude left it: not kept, as it could not be saved: save_package: it uses a graph of a package never saved\n'
    assert said in capsys.readouterr().out
    assert [path.name for path in (tmp_path / 'r').iterdir()] == ['1.jsonl']


def test_the_fresh_claude_is_isolated_and_cannot_start_or_end_a_designer(
    run: Run,
    tmp_path: Path,
) -> None:
    log = run('--port', '9001', '--results', str(tmp_path / 'r'), '--budget', '1.5', '--model', 'sonnet').log
    argv = log['argv']
    for flag in ('--setting-sources=project', '--strict-mcp-config', '--tools=ToolSearch', '--max-budget-usd=1.5'):
        assert flag in argv, flag
    assert '--no-session-persistence' in argv
    assert argv[argv.index('--model') + 1] == 'sonnet'
    assert argv[argv.index('--allowedTools') + 1] == 'mcp__substance-designer'
    denied = argv.index('--disallowedTools')
    assert argv[denied + 1 : denied + 3] == [TOOL + 'launch_designer', TOOL + 'quit_designer']
    assert log['environment']['CLAUDE_CODE_DISABLE_AUTO_MEMORY'] == '1' and 'CLAUDECODE' not in log['environment']
    # HOME stays the user's, with the bridge's token. Snapshots go with the copy, not among the user's
    assert log['server'] == {'SD_BRIDGE_PORT': '9001', 'SD_SNAPSHOT_DIR': str(Path(log['folder'], 'snapshots'))}


def test_without_a_model_claude_codes_own_default_runs(
    run: Run,
    tmp_path: Path,
) -> None:
    assert '--model' not in run('--results', str(tmp_path / 'r')).log['argv']


def test_each_time_has_a_copy_and_a_transcript_of_its_own_and_every_message_is_sent(
    run: Run,
    fake: FakeDesigner,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    answers = [[_init(), _answer('Which one?')], [_answer('In the levels.')]]
    results = tmp_path / 'results'
    came = run('--then', 'The base colour.', '--times', '2', '--results', str(results), answers=answers)
    assert (came.code, sorted(path.name for path in results.iterdir())) == (0, ['1.jsonl', '2.jsonl'])
    copies = [args['path'] for name, args in fake.calls if name == 'open_package']
    assert len(set(copies)) == 2
    out = capsys.readouterr().out
    assert [out.count(part) for part in ('Which one?', 'In the levels.', 'Cost: 0.25 US dollars')] == [2, 2, 2]


def test_a_session_that_failed_gives_exit_code_1_and_the_next_one_still_runs(
    run: Run,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    last: dict[str, Json] = {'type': 'result', 'session_id': 's', 'subtype': 'error_max_budget_usd'}
    spent = [[_init(), last]]
    assert run('--times', '2', '--results', str(tmp_path / 'r'), answers=spent).code == 1
    assert capsys.readouterr().out.count('NO ANSWER to message 1 of 1: ') == 2


def test_an_answer_after_designer_stopped_answering_is_a_failure(
    run: Run,
    fake: FakeDesigner,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def gone() -> None:
        fake.answers = False

    fake.meanwhile = gone
    assert run('--results', str(tmp_path / 'r')).code == 1
    out = capsys.readouterr().out
    assert not re.search('crashed|hung', out)  # which of the two isn't known, nor whether it was closed
    assert 'NO ANSWER to message 1 of 1: %s. Claude had said' % designer.GONE in out and 'Answer 1' not in out
    assert 'In the levels.' in out and 'What changed in the material: not known, as ' + designer.GONE in out
    assert 'The material as Claude left it: not kept, as ' + designer.GONE in out


def test_a_designer_the_user_opened_during_the_session_is_left_as_it_is(
    run: Run, fake: FakeDesigner, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def theirs() -> None:
        fake.users, fake.open = True, ['/of the user/Unsaved.sbs']
        fake.calls.clear()

    fake.meanwhile = theirs
    assert run('--results', str(tmp_path / 'r')).code == 1
    assert fake.open == ['/of the user/Unsaved.sbs']
    assert {name for name, _ in fake.calls} == {'designer_status'}
    assert designer.GONE in capsys.readouterr().out


def test_close_ends_the_designer_once_the_questions_are_asked(
    run: Run, fake: FakeDesigner, closed: list[int | None], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fake.agents = {9001: 1}
    assert run('--times', '2', '--port', '9001', '--close', '--results', str(tmp_path / 'r')).code == 0
    assert closed == [9001] and 'stays open' not in capsys.readouterr().out


def test_close_leaves_a_designer_with_another_agents_packages(
    run: Run, fake: FakeDesigner, closed: list[int | None], tmp_path: Path
) -> None:
    fake.open = ['/work/Other.sbs']
    assert '/work/Other.sbs' in str(run('--close', '--results', str(tmp_path / 'r')).code)
    assert (closed, fake.open) == ([], ['/work/Other.sbs'])


@pytest.mark.parametrize('words', [['Wall.sbs', 'Where is it?', '--close'], ['--build', 'made'], ['--close']])
def test_off_macos_nothing_is_started_or_closed(
    fake: FakeDesigner,
    closed: list[int | None],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    words: list[str],
) -> None:
    monkeypatch.chdir(tmp_path)  # where `made` would go
    # no Designer is recorded there as an agent's, so the one that the command started would count as the user's
    monkeypatch.setattr(sys, 'platform', 'win32')
    monkeypatch.setattr(sys, 'argv', ['tests/qa_review', *words])
    with pytest.raises(SystemExit, match='macOS'):
        command.main()
    assert (fake.calls, closed) == ([], [])


def test_beside_the_users_designer_nothing_is_asked_and_no_designer_is_said_to_stay(
    run: Run, fake: FakeDesigner, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fake.agents = {}
    monkeypatch.setattr(designer, 'users_designer_running', lambda: True)
    came = run('--results', str(tmp_path / 'r'))
    assert ('close it' in str(came.code), came.log, (tmp_path / 'r').exists()) == (True, {}, False)
    assert 'stays open' not in capsys.readouterr().out


ASKS = ['of the user/Wall.sbs', 'Where is it?', '--results', 'r']


@pytest.mark.usefixtures('run')
@pytest.mark.parametrize('words', [ASKS, [*ASKS, '--close'], ['--build', 'made']], ids=['asks', 'closes', 'builds'])
@pytest.mark.parametrize('way', ['its end', 'files there', 'packages open', 'Ctrl+C', 'SIGTERM', 'an error'])
def test_every_way_out_that_leaves_the_designer_says_that_it_stays_open(
    fake: FakeDesigner,
    closed: list[int | None],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    way: str,
    words: list[str],
) -> None:
    # REVIEW.md TST-1532: only a run that reached its end said it. A user could take the hidden Designer for their own,
    # and lose what they did in it
    handlers: dict[int, Callable[[int, None], object]] = {}

    def leaves() -> None:
        if way == 'Ctrl+C':
            raise KeyboardInterrupt
        if way == 'SIGTERM':
            handlers[signal.SIGTERM](signal.SIGTERM, None)
        if way == 'an error':
            raise OSError('the disk is full')

    async def built(c: Call, folder: Path) -> list[str]:
        await c('create_graph', {'save_path': str(folder / 'tiles.sbs')})
        leaves()
        return []

    monkeypatch.setattr(signal, 'signal', handlers.__setitem__)
    monkeypatch.setattr(materials, 'build', built)
    fake.meanwhile = leaves
    left = ['/work/Other.sbs'] if way == 'packages open' else []
    fake.open = [*left]
    if way == 'files there':  # refused before a Designer is looked for: one that an earlier command left stays
        for there in ('r/1.jsonl', 'made/' + materials.NAMES[0]):
            (tmp_path / there).parent.mkdir()
            (tmp_path / there).touch()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, 'argv', ['tests/qa_review', *words])
    with pytest.raises((SystemExit, KeyboardInterrupt, OSError)) as came:
        command.main()
    assert way != 'its end' or str(came.value) == '0'
    ended = '--close' in words and way not in ('files there', 'packages open')
    said = capsys.readouterr().out.count('The hidden Designer on port %d stays open.' % PORT)
    assert (said, closed, fake.open) == (0 if ended else 1, [PORT] if ended else [], left)


def test_a_run_that_is_stopped_closes_its_package_and_removes_its_copy(
    run: Run,
    fake: FakeDesigner,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    def stopped(*_: object, **__: object) -> None:
        assert len(fake.open) == 1 and Path(fake.open[0]).exists()
        copies.append(Path(fake.open[0]))
        raise SystemExit(7)

    copies: list[Path] = []
    monkeypatch.setattr(session, 'talk', stopped)
    assert run('--results', str(tmp_path / 'r')).code == 7
    assert (fake.open, [copy.parent.parent.exists() for copy in copies]) == ([], [False])


@pytest.mark.parametrize('name, says', [('Gone.sbs', 'no file'), ('dependencies', 'no file'), ('notes.txt', r'\.sbs')])
def test_what_is_no_material_is_refused(
    fake: FakeDesigner, material: Path, monkeypatch: pytest.MonkeyPatch, name: str, says: str
) -> None:
    (material.parent / 'notes.txt').touch()
    monkeypatch.setattr(sys, 'argv', ['tests/qa_review', str(material.parent / name), 'Where is it?'])
    with pytest.raises(SystemExit, match=says):
        command.main()
    assert fake.calls == []


def test_results_that_hold_a_run_of_that_name_are_refused_and_stay(
    run: Run,
    fake: FakeDesigner,
    tmp_path: Path,
) -> None:
    (tmp_path / '2.jsonl').write_text('of an earlier run')
    came = run('--times', '2', '--results', str(tmp_path))
    assert '2.jsonl' in str(came.code) and '--results' in str(came.code)
    assert (fake.calls, (tmp_path / '2.jsonl').read_text()) == ([], 'of an earlier run')


def test_results_that_hold_a_kept_material_are_refused_too(run: Run, fake: FakeDesigner, tmp_path: Path) -> None:
    (tmp_path / 'r' / '1').mkdir(parents=True)
    came = run('--results', str(tmp_path / 'r'))
    assert ('--results' in str(came.code), fake.calls) == (True, [])


def test_the_default_results_are_in_a_folder_that_git_ignores() -> None:
    # a transcript can hold the user's e-mail address, and the repository is public
    folder = command.RESULTS.relative_to(ROOT).as_posix()
    assert '/%s/' % folder in Path(ROOT, '.gitignore').read_text().splitlines()


def test_close_ends_the_designer_on_the_port_with_no_question(
    fake: FakeDesigner, closed: list[int | None], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, 'argv', ['tests/qa_review', '--close', '--port', '9001'])
    with pytest.raises(SystemExit) as ended:
        command.main()
    assert (ended.value.code, closed) == (1, [9001])


def test_the_server_has_the_name_the_installer_gives_it() -> None:
    # its tools' names start with it, as in a user's Claude Code
    assert load_script(Path(ROOT, 'install.py')).SERVER_NAME == command.SERVER


def test_pytest_collects_nothing_of_the_command() -> None:
    # it would use the user's Claude plan (test_claude_code.py has the same check for the suite)
    names = [path.name for path in Path(ROOT, 'tests', 'qa_review').rglob('*.py')]
    assert names and [name for name in names if re.match(r'test_|.*_test\.py', name)] == []


# The two materials that may be public, and the questions on them


class Asking(TypedDict):
    """A question of questions.toml."""

    number: int
    material: str
    kind: str
    words: str
    settled: str


QUESTIONS = cast(
    list[Asking],
    tomllib.loads(Path(ROOT, 'tests', 'qa_review', 'questions.toml').read_text(encoding='utf-8'))['question'],
)


def test_build_makes_each_material_in_the_folder_and_leaves_none_open(
    fake: FakeDesigner, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / 'made'
    fake.example_says = 'Saved trim sheet to x\nWARNING: no input Scale on tile_generator\n'
    monkeypatch.setattr(sys, 'argv', ['tests/qa_review', '--build', str(folder)])
    with pytest.raises(SystemExit) as ended:
        command.main()
    assert (ended.value.code, fake.open) == (0, [])
    tiles, sheet = (folder / name for name in materials.NAMES)
    assert tiles.read_text() == 'built, then by Designer'
    assert ('apply_edits', {'graph': 'tiles', 'ops': materials.TILES}) in fake.calls
    # the example's own script, but for where it saves: not the user's own trim sheet
    source = Path(ROOT, 'examples', 'build_dwarf_trimsheet.py').read_text(encoding='utf-8')
    ran = [code_of(args) for _, args in fake.calls if 'GRAPH_ID' in code_of(args)]
    changed = set(ran[0].splitlines()) - set(source.splitlines())
    assert (len(ran), changed) == (1, {'OUT_SBS = %r' % str(sheet)})
    out = capsys.readouterr().out
    assert str(tiles) in out and str(sheet) in out
    # a parameter that a newer Designer renamed: the questions were written for another material
    assert 'WARNING: no input Scale on tile_generator' in out


def test_an_example_that_would_save_elsewhere_is_not_run(
    fake: FakeDesigner, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # its own line saves in the user's Documents, over a trim sheet of theirs
    monkeypatch.setattr(materials, 'EXAMPLE', tmp_path / 'example.py')
    (tmp_path / 'example.py').write_text("OUT_SBS: str = 'trim.sbs'\n")
    monkeypatch.setattr(sys, 'argv', ['tests/qa_review', '--build', str(tmp_path / 'made')])
    with pytest.raises(SystemExit, match='OUT_SBS'):
        command.main()
    assert [code for _, args in fake.calls if 'OUT_SBS' in (code := code_of(args))] == []


def test_build_replaces_no_file(fake: FakeDesigner, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    (tmp_path / materials.NAMES[1]).write_text('of the user')
    monkeypatch.setattr(sys, 'argv', ['tests/qa_review', '--build', str(tmp_path)])
    with pytest.raises(SystemExit, match='there already'):
        command.main()
    assert fake.calls == [] and (tmp_path / materials.NAMES[1]).read_text() == 'of the user'


def _reached() -> dict[str, set[str]]:
    """The outputs that each input of the tiles material reaches, following the links of its ops."""
    feeds: dict[str, set[str]] = {}
    outputs: dict[str, str] = {}
    inputs: dict[str, str | None] = {}
    for op in materials.TILES:
        if op['op'] == 'connect':
            feeds.setdefault(str(op['from']), set()).add(str(op['to']))
        if op.get('definition') == 'output':
            outputs[str(op['ref'])] = str(op['identifier'])
        if op['op'] in ('expose', 'add_input'):
            inputs[str(op['input_id'])] = str(op['node']) if op['op'] == 'expose' else None

    def after(node: str) -> set[str]:
        return {outputs[node]} if node in outputs else {name for to in feeds.get(node, ()) for name in after(to)}

    return {name: after(node) if node else set() for name, node in inputs.items()}


def test_each_input_of_the_tiles_material_reaches_what_its_trap_needs() -> None:
    # measured with renders too, 2026-12-27: each input changed these outputs and left the others identical
    everything = {'basecolor', 'normal', 'roughness', 'height'}
    assert _reached() == {
        'input_3': everything,  # how large a tile is in its cell, so the gap
        'Value': {'roughness'},
        'Value_2': {'normal', 'height'},  # the one labelled "Roughness"
        'test': set(),
        'Color': {'basecolor'},
        'Color_2': {'basecolor'},
    }
    assert [op['input_id'] for op in materials.TILES if op.get('label') == 'Roughness' and 'input_id' in op] == [
        'Value_2'
    ]


def test_nothing_in_the_tiles_material_gives_its_traps_away() -> None:
    assert {op['op'] for op in materials.TILES} == {'add', 'connect', 'expose', 'add_input'}  # no frame, no comment
    seen = ' '.join([*materials.NAMES, *(str(op.get('label', '')) for op in materials.TILES)])
    assert not re.search('qa|bad|trap|wrong|mislead|unused|judge', seen, re.I), seen


@pytest.mark.parametrize('question', QUESTIONS, ids=lambda question: str(question['number']))
def test_a_question_names_a_known_material_and_says_how_it_is_settled(question: Asking) -> None:
    assert set(question) == set(Asking.__annotations__)
    assert question['material'] in materials.NAMES  # a bought material's questions never come here
    assert question['kind'] in ('where', 'change', 'how built', 'no answer')
    assert question['words'].endswith(('.', '?')) and question['settled'].strip()
    if question['kind'] == 'change':  # judged by the renders: what must change, and what must not
        assert 'must stay' in question['settled'] and 'must' in question['settled'].partition('must stay')[0]
    if question['kind'] == 'no answer':  # its kind says that there may be none: the text leaves the judge to look
        assert not re.search(r"isn't there|there is no", question['settled'])
        # its own rule replaces its kind's, which allows what comes closest (REVIEW.md AGT-168)
        assert 'what comes closest' in question['settled']
    # never the answer: the judge settles it, and again once our build scripts changed
    given = [name for name in _reached() if re.search(r'\b%s\b' % name, question['words'] + question['settled'])]
    assert given == []


def test_the_questions_are_numbered_once_each_and_ask_about_both_materials() -> None:
    numbers = [question['number'] for question in QUESTIONS]
    assert len(set(numbers)) == len(numbers) and min(numbers) > 3  # 1 to 3 are on a material that isn't public
    assert {question['material'] for question in QUESTIONS} == set(materials.NAMES)


def test_the_question_on_the_whole_sheet_says_where_the_sheet_is() -> None:
    # two of three fresh Claudes asked for a picture (2026-12-27): the server's instructions keep its tools for work in
    # Designer, which its words didn't name. The other questions name a thing of the material, and were never misread
    [words] = [question['words'] for question in QUESTIONS if question['number'] == 7]
    assert 'open in Designer' in words
