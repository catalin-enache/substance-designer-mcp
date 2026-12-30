"""Unit tests that run without Designer: import server.py and test its pure-Python parts."""

import ast
import asyncio
import builtins
import configparser
import errno
import importlib.util
import itertools
import json
import os
import re
import subprocess
import sys
import tempfile
import types
from collections.abc import Awaitable, Callable, Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import IO, NoReturn, TypedDict, Unpack, cast
from unittest import mock

import pytest
from mcp.client import Client
from mcp.types import CallToolResult, InputRequiredResult

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures')
sys.path.insert(0, os.path.join(ROOT, 'tests'))  # for claude_code and test_all_tools
sys.path.insert(0, os.path.join(ROOT, 'mcp_server'))
sys.path.insert(0, ROOT)

from fake_defaults import FakeDefaults  # noqa: E402  (imports designer_preferences, from ROOT)

import designer_helpers  # noqa: E402
import designer_preferences  # noqa: E402
import project_constants  # noqa: E402
import server as _server_module  # noqa: E402  (importing doesn't start the server or contact Designer)
import server_tools  # noqa: E402  (server.py's code, one module per area)
from project_constants import Json  # noqa: E402

# server.py copies every name of server_tools/ into itself at import time, which mypy can't follow:
# as a plain module its attributes (server.describe_graph, server._bridge...) are Any to the checker.
server: types.ModuleType = _server_module
# how a refusal ends where Designer can do the thing and only the tool can't
BY_A_SCRIPT = '; a script can %s (search_api finds the calls)'
REAL_OWN_TEMP = server._own_temp  # the autouse fixture below replaces them
REAL_OWN_HOME = server._own_home
REAL_SHORT_TEMP = server.SHORT_TEMP
REAL_BIND_ERROR = server._bind_error  # binds a real socket: a Designer listening here would count
REAL_DESIGNER_PIDS = server._designer_pids  # runs pgrep
REAL_DESIGNER_RUNNING = server._designer_running  # runs pgrep (tasklist on Windows)
REAL_EXIT_WATCH = server._exit_watch  # watches a real process's exit (macOS: a kqueue)
REAL_FOUND_LAUNCHED = server._found_launched  # runs pgrep and ps -E
REAL_PROCESS_START = server._process_start  # runs ps
REAL_SAMPLE = server._sample  # runs macOS's sample on a process
REAL_PLUGIN_PATHS = server._plugin_paths  # reads the user's newest Designer project file
REAL_RUN_DEFAULTS = designer_preferences.run_defaults  # runs macOS's defaults, on the user's preferences
REAL_USERS_DATA_DIR = designer_preferences.users_data_dir  # the user's Designer's folder, its log in it
# as the test run found it, before the autouse fixture below replaces it
REAL_SNAPSHOT_DIR = os.environ.get('SD_SNAPSHOT_DIR') or os.path.join(os.path.expanduser('~'), '.sd_mcp', 'snapshots')


def patch_server(monkeypatch: pytest.MonkeyPatch, name: str, value: object) -> None:
    """monkeypatch.setattr for a server name: in server.py's re-exports and in every module of
    server_tools/ that defines or imports it, since a function looks names up in its own module."""
    modules = [m for m in (server, *server_tools.MODULES) if name in vars(m)]
    assert len(modules) > 1, 'no server module binds %r' % name
    for m in modules:
        monkeypatch.setattr(m, name, value)


class RunOptions(TypedDict, total=False):
    """The keyword arguments this repository's code passes to subprocess.run. A fake of subprocess.run takes them."""

    capture_output: bool
    text: bool
    check: bool
    timeout: float
    env: dict[str, str]
    cwd: str | None
    input: bytes
    stdin: int
    encoding: str
    errors: str


# how `claude` fails with no reason of its own, and what install.run_claude then says (REVIEW.md INS-52): it prints
# nothing (killed by a signal), or it doesn't start (an OSError: a bad shebang, an exe locked by an update)
SILENT_FAILURES: list[tuple[subprocess.CompletedProcess[str] | OSError, str]] = [
    (subprocess.CompletedProcess(['claude'], -9, '', ''), 'exit status -9'),
    (OSError(8, 'Exec format error'), '[Errno 8] Exec format error'),
]


def load_plugin(monkeypatch: pytest.MonkeyPatch, qtcore: SimpleNamespace) -> types.ModuleType:
    """The bridge plugin, loaded afresh as the package it is, `qtcore` standing in for PySide6.QtCore. It stays in
    sys.modules until the test ends, for its modules to import each other. They are taken out once loaded, or the next
    load would get them."""
    monkeypatch.setitem(sys.modules, 'PySide6', SimpleNamespace(QtCore=qtcore))
    monkeypatch.setitem(sys.modules, 'PySide6.QtCore', qtcore)
    name = 'bridge_plugin_under_test'
    file = os.path.join(project_constants.PLUGIN_PACKAGE_DIR, '__init__.py')
    spec = importlib.util.spec_from_file_location(name, file)
    assert spec is not None and spec.loader is not None  # a .py file that exists
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, name, module)
    spec.loader.exec_module(module)
    for part in [m for m in sys.modules if m.startswith(name + '.')]:
        del sys.modules[part]
    return module


def run_giving(
    outcome: subprocess.CompletedProcess[str] | OSError,
) -> Callable[[list[str]], subprocess.CompletedProcess[str]]:
    """A fake of subprocess.run that gives `outcome` for every command, or raises it."""

    def run(cmd: list[str], **kw: Unpack[RunOptions]) -> subprocess.CompletedProcess[str]:
        if isinstance(outcome, OSError):
            raise outcome
        return outcome

    return run


class DumpOptions(TypedDict, total=False):
    """The keyword arguments of json.dump and json.dumps, as typeshed lists them, without their **kwds. A fake of
    either passes them on."""

    skipkeys: bool
    ensure_ascii: bool
    check_circular: bool
    allow_nan: bool
    cls: type[json.JSONEncoder] | None
    indent: int | str | None
    separators: tuple[str, str] | None
    default: Callable[[object], object] | None  # called with what JSON can't hold; returns what it can
    sort_keys: bool


class LoadOptions(TypedDict, total=False):
    """The keyword arguments of json.loads, as typeshed lists them, and JSONDecoder's `strict`, which json.loads passes
    on to it. A fake of json.loads passes them on."""

    cls: type[json.JSONDecoder] | None
    object_hook: Callable[[dict[str, object]], object] | None
    parse_float: Callable[[str], object] | None
    parse_int: Callable[[str], object] | None
    parse_constant: Callable[[str], object] | None
    object_pairs_hook: Callable[[list[tuple[str, object]]], object] | None
    strict: bool


# a material Materials > Add added, as Designer saved it (measured 2026-11-26): its id its name, removable, mapped to no
# part of the mesh by material_mapping_table; its tiling 4
ADDED_MATERIAL = (
    '\t\t\t\t<_2 prefix="_">\n\t\t\t\t\t<material_instance_id>added</material_instance_id>\n\t\t\t\t\t<material>\n'
    '\t\t\t\t\t\t<parameters>\n\t\t\t\t\t\t\t<___usd___tiling>float(4)</___usd___tiling>\n\t\t\t\t\t\t</parameters>\n'
    '\t\t\t\t\t\t<name>added</name>\n\t\t\t\t\t\t<is_removable>true</is_removable>\n\t\t\t\t\t</material>\n'
    '\t\t\t\t</_2>\n'
)


def with_added_material(content: str) -> str:
    """The state file `content` (the fixture's layout) holding ADDED_MATERIAL after its own material, as Materials > Add
    leaves it."""
    end = '\t\t\t\t</_1>\n\t\t\t</materials>'
    assert end in content, 'no materials list ends there'
    return content.replace(end, '\t\t\t\t</_1>\n' + ADDED_MATERIAL + '\t\t\t</materials>', 1)


def with_materials(content: str, *names: str) -> str:
    """The state file `content` (the fixture's layout) holding a material of each name after its own, Default, in its
    materials list and in the renderer plugin's. Each is a copy of Default's, the name its id, its textures named after
    it, as Designer saved the project's OBJ's `first` and `second` with a graph's outputs on both, Default kept beside
    them (measured 2026-11-27). The mapping table is left as it is (mapped)."""
    for own in (
        r'\t{5}<_1 prefix="_">\n\t{6}<instance>.*?\n\t{5}</_1>\n',  # the renderer plugin's entry
        r'\t{4}<_1 prefix="_">\n\t{5}<material_instance_id>default<.*?\n\t{4}</_1>\n',  # the materials list's
    ):
        found = re.search(own, content, re.S)
        assert found is not None, 'no entry of the material Default'
        copies = [
            found.group(0)
            .replace('>default<', '>%s<' % name)
            .replace('<name>Default<', '<name>%s<' % name)
            .replace('_resources/default_', '_resources/%s_' % name)
            .replace('<_1 ', '<_%d ' % i)
            .replace('</_1>', '</_%d>' % i)
            for i, name in enumerate(names, 2)
        ]
        content = content.replace(found.group(0), found.group(0) + ''.join(copies), 1)
    return content


def held_by(content: str, material: str) -> tuple[str, str]:
    """The tiling and the shader model of the material of id `material` in the state file `content`, as the file holds
    them: found by that id, not as the set-up finds the material the mesh uses (state3d._used_material)."""
    tiling = re.search(
        r'<material_instance_id>%s</material_instance_id>\s*<material>(?:(?!</material>).)*?<___usd___tiling>([^<]*)<'
        % re.escape(material),
        content,
        re.S,
    )
    shader = re.search(r'<id>%s</id>\s*<definition>\s*<name>([^<]*)</name>' % re.escape(material), content)
    assert tiling is not None and shader is not None, 'no material %s' % material
    return tiling.group(1), shader.group(1)


def overridden_as(content: str, material: str, on: bool) -> str:
    """The state file `content` with the material of id `material` held overridden or not (its
    `override_existing_material`), as a Save writes its Materials > Override Material."""
    pattern = (
        r'(<material_instance_id>%s</material_instance_id>\s*<material>(?:(?!</material>).)*?'
        r'<override_existing_material>)(?:true|false)(</override_existing_material>)' % re.escape(material)
    )
    out, n = re.subn(pattern, r'\g<1>%s\2' % ('true' if on else 'false'), content, count=1, flags=re.S)
    assert n == 1, 'no Override Material of %s' % material
    return out


def held_overridden(content: str, material: str) -> bool:
    """Whether the state file `content` holds the material of id `material` overridden."""
    return overridden_as(content, material, True) == content


def mapped(content: str, *ids: str) -> str:
    """The state file `content` with the parts of its mesh mapped to the materials `ids` in turn, in its
    material_mapping_table, as Designer maps a mesh file's parts each to its material."""
    table = re.search(r'<material_mapping_table>.*?</material_mapping_table>', content, re.S)
    assert table is not None, 'no mapping table'
    turn = itertools.cycle(ids)
    entries = re.sub(
        r'<material_instance_id>[^<]*</material_instance_id>',
        lambda m: '<material_instance_id>%s</material_instance_id>' % next(turn),
        table.group(0),
    )
    return content.replace(table.group(0), entries, 1)


def over_two(content: str) -> str:
    """The state file `content` with a mesh file of one material, `only`, loaded over the project's OBJ's view: its
    table keeps the OBJ's `first` and `second` beside `only`, each in the materials list (REVIEW.md HLP-322, measured
    2026-11-28)."""
    return mapped(with_materials(content, 'first', 'second', 'only'), 'only', 'first', 'second')


class View3dOptions(TypedDict, total=False):
    """The keyword arguments of the 3D view's set-up: _3d_set_up's, and shoot_3d's after its path
    (designer_helpers/scene3d.py, shot3d.py)."""

    graph: str | None
    mesh: str | None
    view: str | None
    zoom: int
    tiling: float | None
    orbit: Sequence[float] | None  # a tuple from screenshot_designer (REVIEW.md HLP-188)
    pan: Sequence[float] | None
    environment: str | None
    environment_rotation: float | None
    environment_exposure: float | None
    shader_model: str | None
    aov: str | None
    height_scale: float | None
    tessellation: int | None


# What builtins.open takes as its file: typeshed's FileDescriptorOrPath, which exists for the checker only.
OpenedFile = int | str | bytes | os.PathLike[str] | os.PathLike[bytes]


def full_disk(monkeypatch: pytest.MonkeyPatch, full: Callable[[str, str], bool], opened_first: bool = False) -> None:
    """Fakes builtins.open: opening a file for which full(file, mode) is true fails as on a full disk. With
    `opened_first`, the file is opened first, and so created or emptied, then the write fails."""
    real_open = builtins.open

    def fake_open(
        file: OpenedFile,
        mode: str = 'r',
        buffering: int = -1,
        encoding: str | None = None,
        errors: str | None = None,
        newline: str | None = None,
        closefd: bool = True,
        opener: Callable[[str, int], int] | None = None,
    ) -> IO[str] | IO[bytes]:
        if full(str(file), mode):
            if opened_first:
                real_open(file, mode, buffering, encoding, errors, newline, closefd, opener).close()
            raise OSError(errno.ENOSPC, 'No space left on device')
        return real_open(file, mode, buffering, encoding, errors, newline, closefd, opener)

    monkeypatch.setattr(builtins, 'open', fake_open)


def fake_bridge(monkeypatch: pytest.MonkeyPatch, answer: Callable[[str], str]) -> None:
    """Fakes server._bridge with a function of its signature. Each call returns answer(code), for the code it was given.
    A fake that reads the other arguments is written out in its test instead."""

    def bridge(
        code: str,
        path: str | None = None,
        timeout: float | None = None,
        wait: float | None = None,
        port: int | None = None,
    ) -> str:
        return answer(code)

    patch_server(monkeypatch, '_bridge', bridge)


def undone(code: str) -> str:
    """The code inside an undo step (`_with_undo`'s text), as a tool sends it: the argument of its compile(), not the
    rollback's `_builtins.compile`."""
    tree = ast.parse(code)
    wrapped = next(n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, 'id', None) == 'compile')
    inner = wrapped.args[0]
    assert isinstance(inner, ast.Constant) and isinstance(inner.value, str), ast.dump(inner)
    return inner.value


@pytest.fixture
def sent(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The code each tool call sends to Designer, through a bridge that answers nothing: a test of a refusal asserts it
    stays empty."""
    calls: list[str] = []

    def bridge(code: str) -> str:
        calls.append(code)
        return ''

    fake_bridge(monkeypatch, bridge)
    return calls


def no_wait(state: Callable[[], bool], limit: float, signals: Sequence[str] = ()) -> NoReturn:
    """The helpers' _until, for code that must wait for nothing."""
    raise AssertionError('a wait')


def server_source() -> str:
    """The server's code as text: server.py and every module of server_tools/."""
    texts = []
    for path in [cast(str, server.__file__)] + [cast(str, m.__file__) for m in server_tools.MODULES]:
        with open(path, encoding='utf-8') as f:
            texts.append(f.read())
    return '\n'.join(texts)


SELFTEST_DIR = os.path.join(ROOT, 'tests', 'test_all_tools')  # the live self-test, one folder per category


def selftest_sources() -> dict[str, str]:
    """{path from the self-test's folder: source} of its Python files, the scripts of designer_scripts/ included."""
    sources: dict[str, str] = {}
    for folder, _, files in os.walk(SELFTEST_DIR):  # what designer_scripts/ runs inside Designer counts too
        for name in sorted(files):
            if name.endswith('.py'):
                path = os.path.join(folder, name)
                with open(path, encoding='utf-8') as f:
                    sources[os.path.relpath(path, SELFTEST_DIR)] = f.read()
    return sources


# The scripts a user starts, with whatever Python starts them: each refuses any Python but 3.13 before any other import,
# and keeps to the syntax Python 3.9 parses (DECISIONS.md, Project rules; test_old_python.py)
ENTRY_SCRIPTS = (
    'client/sd_run.py',
    'install.py',
    'scripts/read_crash_dump.py',
    'scripts/review_lookup.py',
    'uninstall.py',
)
# The server, started by Claude Code with the venv's Python, which another Python may have made: it refuses one the same
# way, saying to run install.py again (REVIEW.md SRV-176)
SERVER_SCRIPT = 'mcp_server/server.py'
VERSION_CHECKED = (*ENTRY_SCRIPTS, SERVER_SCRIPT)  # each checks the Python first, readable by 3.9


# what runs the suite's checks rather than being one: its own tool calls (launch_designer, quit_designer...) mustn't
# count as the suite exercising a tool
SELFTEST_RUNNERS = ('alone.py',)


def mypy_config() -> configparser.SectionProxy:
    """The [mypy] section of mypy.ini."""
    config = configparser.ConfigParser()
    config.read(os.path.join(ROOT, 'mypy.ini'), encoding='utf-8')
    return config['mypy']


def mypy_files() -> list[str]:
    """The folders mypy.ini's `files` names, as written: `.`, and each hidden folder holding Python files of the
    repository's own, which mypy's search of `.` skips (test_types.py)."""
    return [entry.strip() for entry in mypy_config()['files'].split(',')]


def selftest_check_sources() -> dict[str, str]:
    """selftest_sources() without SELFTEST_RUNNERS: what the coverage checks read."""
    return {name: source for name, source in selftest_sources().items() if name not in SELFTEST_RUNNERS}


@pytest.fixture
def faked_helpers(monkeypatch: pytest.MonkeyPatch) -> types.ModuleType:
    """The helpers as Designer runs them (designer_helpers.source(), one script) in a module of their own, every sd and
    PySide6 module they import faked by one MagicMock, and sd's APIException a BaseException, as in Designer. fmt,
    describe_graph and _make_value tell an array or an enum apart by its class (SDValueArray, SDTypeArray,
    SDValueStruct, SDTypeEnum), _shown_as a compositing graph (SDSBSCompGraph) and _library_node a function graph
    (SDSBSFunctionGraph), which a MagicMock can't stand for in isinstance: here each is a class no fake value belongs to.
    A test file's `helpers` fixture takes it and adds what its tests need."""
    fake = mock.MagicMock()
    imported = re.findall(r'^\s*(?:from|import) ((?:sd|PySide6)(?:\.\w+)*)', designer_helpers.source(), re.M)
    for name in sorted({'.'.join(m.split('.')[:i]) for m in imported for i in range(1, m.count('.') + 2)}):
        monkeypatch.setitem(sys.modules, name, fake)
    module = types.ModuleType('helpers_under_test')
    exec(compile(designer_helpers.source(), 'designer_helpers', 'exec'), module.__dict__)
    vars(module)['APIException'] = type('APIException', (BaseException,), {})
    classes = ('SDSBSCompGraph', 'SDSBSFunctionGraph', 'SDTypeArray', 'SDTypeEnum', 'SDValueArray', 'SDValueStruct')
    vars(module).update({name: type(name, (), {}) for name in classes})
    return module


class FakeGraph:
    """Stands for a compositing graph, with its identifier, its package and its folder there ('v2/'), if any. A test sets
    the helpers' SDSBSCompGraph to this class, so that their isinstance checks take a FakeGraph for a compositing
    graph."""

    def __init__(self, identifier: str, package: mock.MagicMock, folder: str = '') -> None:
        self.identifier, self.package, self.folder = identifier, package, folder

    def getIdentifier(self) -> str:
        return self.identifier

    def getUrl(self) -> str:
        return 'pkg:///%s%s?dependency=1' % (self.folder, self.identifier)

    def getFilePath(self) -> str:
        return ''  # as Designer gives for a graph: it uses no file of its own

    def getPackage(self) -> mock.MagicMock:
        return self.package


def fake_package(file: str, graph: str, *uses: mock.MagicMock, modified: bool = False) -> mock.MagicMock:
    """Stands for a package holding one graph, a FakeGraph named `graph`, its UID made from that name. It uses a graph of
    each package of `uses`, as Designer lists its dependencies: each one's file and package."""
    p = mock.MagicMock()
    p.getFilePath.return_value = file
    p.getUID.return_value = '{%s}' % graph
    p.isModified.return_value = modified
    p.getChildrenResources.return_value = [FakeGraph(graph, p)]
    p.getDependencies.return_value = [
        types.SimpleNamespace(getFilePath=lambda d=d: d.getFilePath(), getPackage=lambda d=d: d) for d in uses
    ]
    return p


def two_graphs(tmp_path: Path, first: str, second: str) -> str:
    """A .sbs holding the graph `wall` in the folder v2, then `wall` at its root, each with the elements given."""
    path = tmp_path / 'walls.sbs'
    path.write_text(
        '<package><content><group><identifier v="v2"/><content><graph><identifier v="wall"/>%s</graph></content></group>'
        '<graph><identifier v="wall"/>%s</graph></content></package>' % (first, second)
    )
    return str(path)


class FakeOutput:
    """Stands for a graph's output node, with its usages: its 'usages' annotation, as core._usage_names reads it (an
    SDValueArray of SDValueUsage), or None with no usage, as Designer gives an output without one."""

    def __init__(self, *usages: str) -> None:
        self.usages = usages

    def getAnnotationPropertyValueFromId(self, key: str) -> SimpleNamespace | None:
        names = self.usages
        if key != 'usages' or not names:
            return None

        def item(i: int) -> SimpleNamespace:
            return SimpleNamespace(get=lambda: SimpleNamespace(getName=lambda: names[i]))

        return SimpleNamespace(get=lambda: SimpleNamespace(getSize=lambda: len(names), getItem=item))


@pytest.fixture
def urls_as_posix(monkeypatch: pytest.MonkeyPatch) -> None:
    """A file URL's path read as POSIX reads it, whatever the system: urllib.request.url2pathname is nturl2path's on
    Windows, which a test expecting a POSIX path fails (REVIEW.md TST-926, TST-966)."""
    import urllib.parse
    import urllib.request

    monkeypatch.setattr(urllib.request, 'url2pathname', urllib.parse.unquote)


@pytest.fixture
def urls_as_windows(monkeypatch: pytest.MonkeyPatch) -> None:
    """A file URL's path read as Windows reads it, nturl2path's way, whatever the system: the drive after a third
    slash (REVIEW.md HLP-266, TST-966). The form Designer writes on Windows isn't measured (ROADMAP item 90)."""
    import nturl2path
    import urllib.request

    monkeypatch.setattr(urllib.request, 'url2pathname', nturl2path.url2pathname)


@pytest.fixture
def temp_folders(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The folders tempfile.mkdtemp makes, newest last, each named with a backslash where paths don't use one (macOS),
    as a Windows path has: a fake bridge takes its folder from here, never back out of the helper call, whose %r
    doubles a backslash (REVIEW.md TST-325, TST-330)."""
    made: list[str] = []
    real = tempfile.mkdtemp

    def mkdtemp(suffix: str | None = None, prefix: str | None = None, dir: str | None = None) -> str:
        made.append(real(suffix, (prefix or 'tmp') + ('back\\slash_' if os.sep == '/' else ''), dir))
        return made[-1]

    monkeypatch.setattr(tempfile, 'mkdtemp', mkdtemp)
    return made


@pytest.fixture(autouse=True)
def fresh_session(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each test starts as a new session does: no code of the guide's given, no package reloaded, no call's undo step
    remembered. A tool's own function, called as Python, needs no code: only a client's call does (call_tool)."""
    patch_server(monkeypatch, '_CODES', {})
    monkeypatch.setitem(server._session, 'package_reloaded', False)  # a test's reload doesn't reach the next
    patch_server(monkeypatch, 'STEPS', [])  # nor do the names of its calls' undo steps (core.py, STEPS)
    patch_server(monkeypatch, 'NAMED', {})  # nor those undo_edits refused over (undo.py)


def codes_in(text: str) -> list[str]:
    """The codes a reading of the guide's core ends with, in the order it gives them."""
    found = re.search(r'(?m)^[a-z2-9]{4}(?: [a-z2-9]{4})+$', text)
    assert found, text[-900:]
    return found.group().split()


def receipt_in(text: str) -> str:
    """The receipt that the guide's page before a first script ends with: the last thing in it, so that a client that
    cuts the text never shows the receipt without the rest."""
    found = re.search(r"get_guide\(receipt='([^']+)', guide_code='<the next code>'\)\Z", text)
    assert found, text[-300:]
    return found.group(1)


@pytest.fixture
def ran(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The tools whose function a client's call ran, each function replaced by one that only says so here. If the refusal
    a test is about failed, no tool would run on the machine (REVIEW.md TST-1207). get_guide's, which only gives text,
    stays."""
    names: list[str] = []

    def replace(name: str) -> None:
        def run(**arguments: Json) -> str:
            names.append(name)
            return 'ran'

        monkeypatch.setattr(server.server._tool_manager.get_tool(name), 'fn', run)

    for name in server.server.parameters.keys() - {'get_guide'}:
        replace(name)
    return names


def with_client(job: Callable[[Client], Awaitable[None]]) -> None:
    """Runs `job` with the SDK's client of the server, in this process. mode='legacy' sends the calls as messages through
    the server's loop, which runs each in a task of its own, as over stdio. Without it, the server's code runs in the
    caller's task, and what a call sets in its context (guide_reading.py, _AGENT) outlives the call."""

    async def run() -> None:
        async with Client(server.server, mode='legacy') as client:
            await job(client)

    asyncio.run(run())


def call_tool(tool: str, arguments: dict[str, Json]) -> CallToolResult | InputRequiredResult:
    """What a client's call of a tool gives, sent, if the tool needs one, with a code of an agent that has read the
    guide, the page before a first script too: the same agent in each call of a test. Raises what the server refuses
    the call with."""
    if tool in server.server.gated:
        reader = server.Reader(next(iter(server._CODES.values()), None))
        reader.scripting.confirmed = True
        arguments = {'guide_code': next(iter(reader.unused)), **arguments}
    result: CallToolResult | InputRequiredResult = asyncio.run(server.server.call_tool(tool, arguments))
    return result


@pytest.fixture
def sbs_path() -> str:
    return os.path.join(FIXTURES, 'two_graphs.sbs')


@pytest.fixture(autouse=True)
def no_real_designer_process(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, tmp_path_factory: pytest.TempPathFactory
) -> None:
    """No unit test looks at, or ends, a Designer really running here, reads the real record of who started it, the
    real bridge token or the user's project file, or removes the self-test's real snapshots."""
    patch_server(monkeypatch, '_designer_pids', list)
    # follows whatever _designer_pids gives now (REVIEW.md TST-147: it ran the real pgrep)
    patch_server(monkeypatch, '_designer_running', lambda: bool(server._designer_pids()))
    patch_server(monkeypatch, '_process_start', lambda pid: None)
    # a test's process IDs are made up: watched, a real process's exit would be waited for (REVIEW.md SRV-150)
    patch_server(monkeypatch, '_exit_watch', lambda pid: None)
    # the process `open` started: in a test, the fake opener's own (REVIEW.md SRV-152)
    patch_server(monkeypatch, '_found_launched', lambda opener, before, marks: opener.pid)
    # a test's process IDs are made up: a real sample would read whatever process has one (ROADMAP item 70)
    patch_server(monkeypatch, '_sample', lambda pid, path: pytest.fail('a real process sampled: %d' % pid))
    patch_server(monkeypatch, '_own_temp', lambda port: str(tmp_path / ('T_%d' % port)) + os.sep)
    patch_server(monkeypatch, '_own_home', lambda port: None)
    # a launch with a home of its own: not the plugin folders the user's own project file lists (REVIEW.md TST-379)
    patch_server(monkeypatch, '_plugin_paths', lambda: str(tmp_path / 'plugins'))
    # beside tmp_path, not in it: tests list what they put there (test_install.py)
    own = tmp_path_factory.mktemp('no_real_designer')
    (own / 'short').mkdir()  # exists, as /tmp does
    patch_server(monkeypatch, 'SHORT_TEMP', str(own / 'short'))  # not the real /tmp/sd_mcp_* folders
    patch_server(monkeypatch, '_listening_ports', lambda pid: set())  # listening nowhere yet: it may be on any port
    patch_server(monkeypatch, '_bind_error', lambda port: None)  # the user's Designer may hold the server's port
    monkeypatch.setitem(vars(project_constants), 'AGENT_RECORD_DIR', str(tmp_path))
    # the self-test's clean-up removes the snapshots of its graph there (common.remove_test_snapshots), which a live
    # run on the real folder still reads (REVIEW.md TST-230)
    monkeypatch.setenv('SD_SNAPSHOT_DIR', str(own / 'snapshots'))
    # a token of its own: the real one gives code execution in Designer, and a fresh clone has none (REVIEW.md
    # TST-165); sd_run.py, loaded by the tests that use it, takes it from project_constants
    token = own / 'clients_token'  # not test_plugin.py's tmp_path/'token', which its token tests start without
    token.write_text('t' * 64)
    patch_server(monkeypatch, 'TOKEN_FILE', str(token))
    monkeypatch.setitem(vars(project_constants), 'TOKEN_FILE', str(token))


@pytest.fixture(autouse=True)
def defaults(monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory) -> FakeDefaults:
    """No unit test reads or writes the user's preferences plist, or reads their Designer's log: `defaults` is a fake
    holding one domain (empty until a test fills it), and the user's data folder and plist file the test's (the folder
    empty, the file not there). Its copy goes in AGENT_RECORD_DIR, the test's (no_real_designer_process). `defaults`
    itself points nowhere, so a call that bypassed run_defaults would fail rather than reach the user's file (REVIEW.md
    TST-360)."""
    fake = FakeDefaults(tmp_path_factory.mktemp('users_designer_data'), tmp_path_factory.mktemp('users_preferences'))
    monkeypatch.setitem(vars(designer_preferences), 'run_defaults', fake)
    monkeypatch.setitem(vars(designer_preferences), 'users_data_dir', lambda: str(fake.users_data))
    monkeypatch.setitem(vars(designer_preferences), 'plist_file', lambda: str(fake.plist))
    monkeypatch.setitem(vars(designer_preferences), 'DEFAULTS', str(fake.users_data / 'no_defaults_here'))
    return fake
