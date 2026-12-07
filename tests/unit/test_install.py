"""install.py, with everything that would change this machine (uv, claude, the user's skills folder, Claude Code's
config) intercepted, and stdin no terminal unless a test makes it one."""

import filecmp
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import types
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import Literal, Unpack

import pytest
from hook_calls import load_script

from conftest import ROOT, SILENT_FAILURES, RunOptions, run_giving
from project_constants import NOT_COPIED, PLUGIN, PLUGIN_DIR, PLUGIN_PACKAGE_DIR, PYTHON_VERSION, JsonSent

Install = tuple[types.ModuleType, list[list[str]]]  # the install fixture: install.py's module, the commands it ran
CLAUDE = '/usr/local/bin/claude'  # where the install fixture's shutil.which finds `claude`
UV = '/Users/me/.local/bin/uv'  # the uv running the installer, as `uv run` gives it in UV (the install fixture)
UV_SAYS = 'uv 0.13.6 (329bf9448 2026-10-26 aarch64-apple-darwin)'  # what that uv's --version prints (the fixture)
PYTHON = '%d.%d' % PYTHON_VERSION
SERVER_PY = os.path.join(ROOT, 'mcp_server', 'server.py')
INSTALL_PY = os.path.join(ROOT, 'install.py')
UNINSTALL_PY = os.path.join(ROOT, 'uninstall.py')
# a repo folder whose path has a space, a $ or a ', per platform
REPOS = [
    ('darwin', '/Users/me/My Tools/sd mcp'),
    ('darwin', '/Users/me/$work/sd'),
    ('darwin', "/Users/me/John's/sd"),
    ('win32', r'C:\Users\me\My Tools\sd-mcp'),
]


@pytest.fixture
def install(monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory) -> Install:
    module = load_script(INSTALL_PY)
    skills = str(tmp_path_factory.mktemp('skills'))
    monkeypatch.setitem(vars(module), 'default_skills_dir', lambda: skills)
    # Claude Code's config (~/.claude.json) in a folder of the test's, empty until a test writes it
    monkeypatch.setenv('CLAUDE_CONFIG_DIR', str(tmp_path_factory.mktemp('claude_config')))
    monkeypatch.setattr(sys, 'stdin', io.StringIO())  # no terminal, also under pytest -s
    monkeypatch.setenv('UV', UV)  # started with `uv run`: found even where a test takes `claude` off PATH
    monkeypatch.setattr(shutil, 'which', lambda name: {'claude': CLAUDE}.get(name))
    monkeypatch.setitem(vars(module), 'uv_version', lambda uv: UV_SAYS)  # no unit test runs a real uv
    calls: list[list[str]] = []
    monkeypatch.setattr(subprocess, 'check_call', lambda cmd, **kw: calls.append(cmd))
    monkeypatch.setattr(subprocess, 'call', lambda cmd, **kw: calls.append(cmd))

    def run_claude(cmd: list[str], cwd: str | None = None) -> None:  # None: it succeeded
        # every `claude` command runs in this folder, where Claude Code keys this folder's local entry
        if cwd != vars(module)['HERE']:
            pytest.fail('%r ran in %r, not in this folder' % (cmd, cwd))
        calls.append(cmd)

    monkeypatch.setitem(vars(module), 'run_claude', run_claude)
    monkeypatch.setitem(
        vars(os.path),
        'exists',
        lambda p, _real=os.path.exists: True if p.endswith(('bin%spython' % os.sep, 'python.exe')) else _real(p),
    )
    return module, calls


def _run(module: types.ModuleType, monkeypatch: pytest.MonkeyPatch, *args: str) -> None:
    monkeypatch.setattr(sys, 'argv', ['install.py', *args])
    module.main()


def test_copies_the_plugin(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    module, calls = install
    monkeypatch.setattr(shutil, 'which', lambda name: None)
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    src = PLUGIN_DIR
    cmp = filecmp.dircmp(src, str(tmp_path / PLUGIN), ignore=list(NOT_COPIED))
    assert not (cmp.left_only or cmp.diff_files)
    assert not cmp.subdirs[PLUGIN].left_only and not cmp.subdirs[PLUGIN].diff_files
    assert not (tmp_path / PLUGIN / PLUGIN / '__pycache__').exists()
    # requirements installed into the project venv; nothing registered
    assert any('-r' in c and c[-1].endswith(os.path.join('mcp_server', 'requirements.txt')) for c in calls)


def test_rerun_updates_in_place(install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    module, _ = install
    monkeypatch.setattr(shutil, 'which', lambda name: None)
    stale = tmp_path / PLUGIN / PLUGIN / '__init__.py'
    stale.parent.mkdir(parents=True)
    stale.write_text('old')
    (tmp_path / PLUGIN / 'pluginInfo.json').write_bytes(Path(PLUGIN_DIR, 'pluginInfo.json').read_bytes())
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    with open(os.path.join(PLUGIN_PACKAGE_DIR, '__init__.py')) as f:
        assert stale.read_text() == f.read()


@pytest.mark.parametrize(
    ('before', 'step1', 'restart'),
    [
        (
            'none',
            'Plugin installed to %s',
            'Restart Substance Designer so it loads the plugin, then restart Claude Code.',
        ),
        (
            'another version',
            'Plugin updated in %s',
            'Restart Substance Designer so it loads the plugin, then restart Claude Code.',
        ),
        ('the same files', 'Plugin unchanged: %s holds the same files already.', 'Restart Claude Code.'),
    ],
)
def test_step_1_and_the_last_line_say_what_happened_to_the_plugin(
    install: Install,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    before: str,
    step1: str,
    restart: str,
) -> None:
    # an install over the same plugin copies nothing, and Designer, which loaded it, needs no restart: the user asked
    # that the installer tell it from a new one (2026-12-05; `.claude/rules/docs.md`, Outcome lines say what happened)
    module, _ = install
    installed = _installed_before(tmp_path, before)
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    out = capsys.readouterr().out
    assert '[1/4] %s\n' % (step1 % installed) in out, out
    if before != 'none':  # Python's own files make no other version: left as they are, or replaced with the rest
        assert (installed / PLUGIN / '__pycache__').exists() == (before == 'the same files'), out
    assert _last_line(out) == 'Done (answer: every folder). ' + restart, out  # the default, with nothing registered


@pytest.mark.parametrize(
    ('answer', 'registered', 'still', 'last'),
    [
        ('every-folder', False, None, 'Done, but not registered in every folder: see step 3 above.'),
        (
            'every-folder',
            True,
            'this folder too',
            'Done, but still registered in this folder too: see step 3 above. Restart Claude Code.',
        ),
        ('folder', False, None, 'Done, but not registered in this folder: see step 3 above.'),
        (
            'folder',
            False,
            'every folder',
            'Done, but not registered in this folder, and still registered in every folder: see step 3 above.',
        ),
        (
            'folder',
            True,
            'every folder',
            'Done, but still registered in every folder: see step 3 above. Restart Claude Code.',
        ),
    ],
    ids=[
        'every folder, not registered',
        'every folder, ours here stays',
        'this folder, not registered',
        'this folder, not registered, ours in every folder stays',
        'this folder, ours in every folder stays',
    ],
)
def test_the_other_last_lines_ask_no_designer_restart_for_the_same_plugin(
    install: Install, answer: str, registered: bool, still: str | None, last: str
) -> None:
    # each case's last line says what step 3 didn't do: register where the answer puts the server (then no Claude Code
    # restart, as the user chose for every folder, 2026-12-05), or take ours out of the other place. The tests of each
    # case below check that step 3 gives these values
    module, _ = install
    assert module._last_line(answer, module.Registration('', registered, still), False) == last


def test_finders_ds_store_is_neither_copied_nor_another_version(install: Install, tmp_path: Path) -> None:
    # a .DS_Store, which Finder writes into a folder it shows, is nothing the plugin runs: not copied, no other version
    module, _ = install
    src = tmp_path / 'source'
    shutil.copytree(PLUGIN_DIR, src, ignore=shutil.ignore_patterns('__pycache__', '.DS_Store'))
    (src / '.DS_Store').write_bytes(b"the source's")
    dst = tmp_path / 'plugins' / PLUGIN
    assert module.install_plugin(str(src), str(dst)) == 'installed'
    assert not (dst / '.DS_Store').exists()
    (dst / PLUGIN / '.DS_Store').write_bytes(b"the installed copy's")
    assert module.install_plugin(str(src), str(dst)) == 'unchanged'


def _installed_before(plugins: Path, before: str) -> Path:
    """The plugin folder in `plugins`, as an earlier install left it: none, 'another version' or 'the same files', with
    the files Python writes in it."""
    installed = plugins / PLUGIN
    if before != 'none':
        shutil.copytree(PLUGIN_DIR, installed, ignore=shutil.ignore_patterns('__pycache__'))
        (installed / PLUGIN / '__pycache__').mkdir()
        (installed / PLUGIN / '__pycache__' / 'x.cpython-313.pyc').write_bytes(b'compiled')
    if before == 'another version':
        (installed / PLUGIN / '__init__.py').write_text('# an older version\n')
    return installed


def _claude_calls(calls: list[list[str]]) -> list[list[str]]:
    """The commands the installer ran that are `claude`'s."""
    return [c for c in calls if os.path.basename(str(c[0])) == 'claude']


def _add_args(module: types.ModuleType, scope: Literal['user', 'local'] = 'user', claude: str = 'claude') -> list[str]:
    """`claude mcp add` with the scope, this folder's venv Python and server.py, `claude` as given."""
    py = module.venv_python(module.venv_dir())
    return [claude, 'mcp', 'add', '--scope', scope, 'substance-designer', '--', py, module.server_py()]


def _write_claude_json(module: types.ModuleType, config: Mapping[str, JsonSent]) -> None:
    """Claude Code's config, in the folder the install fixture's CLAUDE_CONFIG_DIR names."""
    Path(module.claude_json()).write_text(json.dumps(config), encoding='utf-8')


def _user_scope(args: list[str]) -> dict[str, JsonSent]:
    """Claude Code's config holding a "substance-designer" in every folder, which runs `args`."""
    return {'mcpServers': {'substance-designer': {'command': 'py', 'args': args}}}


def _local_scope(module: types.ModuleType, args: list[str]) -> dict[str, JsonSent]:
    """Claude Code's config holding a "substance-designer" in this folder's local scope, which runs `args`. Claude Code
    keys it by the folder's resolved path (Claude Code 2.1.337, 2026-12-05)."""
    return {'projects': {os.path.realpath(module.HERE): _user_scope(args)}}


def _scopes(
    module: types.ModuleType,
    user: list[str] | None,
    local: list[str] | None,
    elsewhere: Mapping[Path, list[str]] | None = None,
) -> dict[str, JsonSent]:
    """Claude Code's config holding a "substance-designer" in every folder that runs `user`, and one in this folder's
    local scope that runs `local`, each left out when None. Also one in the local scope of each of `elsewhere`'s
    folders, which runs that folder's args."""
    projects = {str(folder): _user_scope(args) for folder, args in (elsewhere or {}).items()}
    if local:
        projects[os.path.realpath(module.HERE)] = _user_scope(local)  # keyed as _local_scope keys it
    return {**(_user_scope(user) if user else {}), **({'projects': projects} if projects else {})}


def _claude_failing(module: types.ModuleType, monkeypatch: pytest.MonkeyPatch, failing: str) -> None:
    """`claude` not found when `failing` is 'claude', else `claude mcp <failing>` failing with 'boom', recorded as the
    install fixture records the commands that succeed."""
    if failing == 'claude':
        monkeypatch.setattr(shutil, 'which', lambda name: None)
        return
    succeeding = vars(module)['run_claude']

    def run_claude(cmd: list[str], cwd: str | None = None) -> str | None:
        error = succeeding(cmd, cwd)
        return 'boom' if cmd[2] == failing else error

    monkeypatch.setitem(vars(module), 'run_claude', run_claude)


def _last_line(out: str) -> str:
    return out.strip().splitlines()[-1]


# The user's rule for what the installer and the uninstaller print (2026-12-05): "it is important that the user know
# exactly what happend and not be mislead or confused". Each outcome line below is one case's.
# The last line once step 3 did what the answer asked. Each test's main() returned, so the exit status was 0
DONE = 'Done (answer: %s). Restart Substance Designer so it loads the plugin, then restart Claude Code.'
# The last line when the every-folder answer registered nothing: the user chose this line, and exit status 0
NOT_REGISTERED = (
    'Done, but not registered in every folder: see step 3 above. Restart Substance Designer so it loads the plugin.'
)
# The last line when the folder answer registered nothing in this folder, as the every-folder one's above
NOT_REGISTERED_HERE = (
    'Done, but not registered in this folder: see step 3 above. Restart Substance Designer so it loads the plugin.'
)
# The last line when the folder answer leaves ours in every folder (REVIEW.md INS-55)
STILL_EVERY_FOLDER = (
    'Done, but still registered in every folder: see step 3 above. Restart Substance Designer so it loads the plugin, '
    'then restart Claude Code.'
)
# The last line when the folder answer registered nothing here and left ours in every folder
NOT_HERE_STILL_EVERY_FOLDER = (
    'Done, but not registered in this folder, and still registered in every folder: see step 3 above. '
    'Restart Substance Designer so it loads the plugin.'
)
# why: the user chose "Only once registered here" (2026-12-05)
LEFT = "left there, as it isn't registered in this folder"
# The last line when the every-folder answer leaves ours in this folder's local scope too
STILL_HERE = (
    'Done, but still registered in this folder too: see step 3 above. Restart Substance Designer so it loads the '
    'plugin, then restart Claude Code.'
)
# what step 3 says of this folder's registration, and of the folders it isn't in
REGISTERED_HERE = 'Registered in this folder (`claude mcp add --scope local`).'
ELSEWHERE = 'To use it in another folder, run there:\n      %s\n'


def _on_a_terminal(monkeypatch: pytest.MonkeyPatch, answers: list[str]) -> list[str]:
    """Makes the install fixture's stdin a terminal, whose user gives `answers` in turn; returns the prompts asked, as
    they are asked. A prompt past the answers fails the test."""
    prompts: list[str] = []
    replies = iter(answers)

    def ask(prompt: str) -> str:
        prompts.append(prompt)
        reply = next(replies, None)
        if reply is None:
            pytest.fail('asked once more: %r' % prompt)
        return reply

    monkeypatch.setattr(sys.stdin, 'isatty', lambda: True)
    monkeypatch.setattr('builtins.input', ask)
    return prompts


def test_scope_folder_registers_this_folder(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # the installer runs `claude mcp add --scope local` in this folder, on every platform: the repository ships no
    # .mcp.json (the user, 2026-12-05: "B: drop .mcp.json's entry", then "Run it")
    module, calls = install
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path), '--scope', 'folder')
    assert _claude_calls(calls) == [_add_args(module, 'local', CLAUDE)], calls
    out = capsys.readouterr().out
    step3 = _step3(out)
    assert step3.startswith(' This folder only, not every folder.\n      %s\n' % REGISTERED_HERE), step3
    assert ELSEWHERE % module.terminal_command(_add_args(module, 'local')) in step3, step3
    assert '.mcp.json' not in out and 'approve' not in out, out
    assert _last_line(out) == DONE % 'this folder only', out


# what the folder answer runs with ours in every folder, and the every-folder answer with ours in this folder
REMOVE_USER = ['mcp', 'remove', 'substance-designer', '-s', 'user']
REMOVE_LOCAL = ['mcp', 'remove', 'substance-designer', '-s', 'local']


@pytest.mark.parametrize(
    ('args', 'removed'),
    [([SERVER_PY], True), (['other-server'], False), (None, False)],
    ids=['ours', 'another', 'none'],
)
def test_scope_folder_asks_nothing_and_takes_ours_out_of_every_folder(
    install: Install,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    args: list[str] | None,
    removed: bool,
) -> None:
    # this folder only means this folder only: ours goes from every folder, someone else's entry stays (REVIEW.md
    # INS-63; the user chose "Really switch", 2026-12-05)
    module, calls = install
    prompts = _on_a_terminal(monkeypatch, [])
    if args is not None:
        _write_claude_json(module, _user_scope(args))
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path), '--scope', 'folder')
    removing = [[CLAUDE, *REMOVE_USER]] if removed else []
    assert not prompts and _claude_calls(calls) == [_add_args(module, 'local', CLAUDE), *removing], calls
    out = capsys.readouterr().out
    step3 = _step3(out)
    opening = 'This folder only: removed from every folder.' if removed else 'This folder only, not every folder.'
    assert step3.startswith(' %s\n      %s\n' % (opening, REGISTERED_HERE)) and 'still registered' not in step3, step3
    assert _last_line(out) == DONE % 'this folder only', out
    # no server of .mcp.json's left to approve, or to reset a choice about (REVIEW.md INS-65)
    assert 'reset-project-choices' not in step3, step3


@pytest.mark.parametrize(
    ('failing', 'here', 'ran', 'reason', 'last'),
    [
        ('claude', 'Not registered in this folder: `claude` not found.', [], LEFT, NOT_HERE_STILL_EVERY_FOLDER),
        (
            'add',
            'Not registered in this folder: `claude mcp add` failed: boom.',
            ['add'],
            LEFT,
            NOT_HERE_STILL_EVERY_FOLDER,
        ),
        (
            'another here',
            'Not registered in this folder: Claude Code has another "substance-designer" here, which runs:',
            [],
            LEFT,
            NOT_HERE_STILL_EVERY_FOLDER,
        ),
        ('remove', REGISTERED_HERE, ['add', 'remove'], '`claude mcp remove` failed: boom', STILL_EVERY_FOLDER),
    ],
    ids=['no claude', 'claude add fails', 'another here', 'claude remove fails'],
)
def test_scope_folder_that_cant_take_ours_out_of_every_folder_says_so(
    install: Install,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    failing: str,
    here: str,
    ran: list[str],
    reason: str,
    last: str,
) -> None:
    # it says why, that the server is still in every folder, and the command to run (REVIEW.md INS-63). Not registered
    # in this folder, it leaves ours in every folder untouched: the user chose "Only once registered here" (2026-12-05)
    module, calls = install
    config = _user_scope([SERVER_PY])
    if failing == 'another here':
        config |= _local_scope(module, ['other-server'])
    else:
        _claude_failing(module, monkeypatch, failing)
    _write_claude_json(module, config)
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path), '--scope', 'folder')
    commands = {'add': _add_args(module, 'local', CLAUDE), 'remove': [CLAUDE, *REMOVE_USER]}
    assert _claude_calls(calls) == [commands[command] for command in ran], calls
    out = capsys.readouterr().out
    step3 = _step3(out)
    assert step3.startswith(' This folder only.\n      %s\n' % here), step3
    expected = 'It is still registered in every folder: %s. To remove it from there, run:\n      %s\n' % (
        reason,
        module.terminal_command(['claude', *REMOVE_USER]),
    )
    assert step3.endswith(expected), step3
    assert _last_line(out) == last, out


@pytest.mark.parametrize(
    ('failing', 'reason'),
    [('claude', '`claude` not found'), ('add', '`claude mcp add` failed: boom')],
    ids=['no claude', 'claude fails'],
)
def test_scope_folder_that_cant_register_here_says_why_and_gives_the_command(
    install: Install,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    failing: str,
    reason: str,
) -> None:
    # the reason, and the command to run in this folder, or in another
    module, calls = install
    _claude_failing(module, monkeypatch, failing)
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path), '--scope', 'folder')
    out = capsys.readouterr().out
    assert _step3(out) == (
        ' This folder only, not every folder.\n'
        '      Not registered in this folder: %s.\n'
        '      To use it in this folder, or another, run there:\n'
        '      %s\n' % (reason, module.terminal_command(_add_args(module, 'local')))
    ), out
    assert _claude_calls(calls) == ([] if failing == 'claude' else [_add_args(module, 'local', CLAUDE)]), calls
    assert _last_line(out) == NOT_REGISTERED_HERE, out


@pytest.mark.parametrize(
    ('args', 'said', 'last'),
    [
        (
            [SERVER_PY],
            ' This folder only, not every folder.\n      Already registered in this folder.\n',
            DONE % 'this folder only',
        ),
        (
            ['other-server'],
            # what it runs, and how to replace it, as of an entry in every folder (the user chose "Name it and how to
            # replace", 2026-12-05)
            ' This folder only, not every folder.\n'
            '      Not registered in this folder: Claude Code has another "substance-designer" here, which runs:\n'
            '      py other-server\n'
            '      It was left as it is. To put this server here instead, run in this folder\n'
            '      `claude mcp remove substance-designer -s local`, then this installer again.\n',
            NOT_REGISTERED_HERE,
        ),
    ],
    ids=['ours', 'another'],
)
def test_scope_folder_leaves_an_entry_of_that_name_in_this_folder(
    install: Install,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    args: list[str],
    said: str,
    last: str,
) -> None:
    # ours, as on a run after a pull, where `claude mcp add` would fail on the name; or someone else's
    module, calls = install
    _write_claude_json(module, _local_scope(module, args))
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path), '--scope', 'folder')
    assert not _claude_calls(calls), calls
    out = capsys.readouterr().out
    step3 = _step3(out)
    assert step3 == said + '      ' + ELSEWHERE % module.terminal_command(_add_args(module, 'local')), step3
    assert _last_line(out) == last, out


@pytest.mark.skipif(sys.platform == 'win32', reason='symlinks')
def test_this_folders_entry_is_found_by_its_resolved_path(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Claude Code keys a local entry by the folder's resolved path, symlinks resolved (Claude Code 2.1.337, 2026-12-05):
    # an install run through a link to this folder finds it there
    module, calls = install
    real = tmp_path / 'real'
    real.mkdir()
    (tmp_path / 'link').symlink_to(real)
    monkeypatch.setitem(vars(module), 'HERE', str(tmp_path / 'link'))
    _write_claude_json(module, {'projects': {str(real): _user_scope([module.server_py()])}})
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path / 'plugins'), '--no-skill', '--scope', 'folder')
    assert not _claude_calls(calls), calls
    assert 'Already registered in this folder.' in _step3(capsys.readouterr().out)


def test_scope_every_folder_registers_with_the_user_scope(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # ROADMAP item 5: `claude mcp add --scope user` with this folder's venv Python and server.py, nothing asked
    module, calls = install
    prompts = _on_a_terminal(monkeypatch, [])
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path), '--scope', 'every-folder')
    assert not prompts
    assert _claude_calls(calls) == [_add_args(module, claude=CLAUDE)], calls
    assert module.server_py() == SERVER_PY
    out = capsys.readouterr().out
    assert 'Registered in every folder' in out, out
    assert _last_line(out) == DONE % 'every folder', out


@pytest.mark.parametrize(
    ('answers', 'every_folder'),
    [([''], True), (['1'], True), (['2'], False), (['3', '2'], False)],
    ids=['empty', '1', '2', 'another answer, then 2'],
)
def test_on_a_terminal_the_installer_asks(
    install: Install,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    answers: list[str],
    every_folder: bool,
) -> None:
    # ROADMAP item 5: the question, only without --scope. 1 is every folder, 2 this folder only: the user chose "make
    # the global/user install first option" (2026-12-05). With nothing registered, an empty answer is every folder;
    # another answer asks again
    module, calls = install
    prompts = _on_a_terminal(monkeypatch, answers)
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    assert len(prompts) == len(answers), prompts
    out = capsys.readouterr().out
    # the question names both answers, before the first step: the slow ones then run unattended (REVIEW.md TST-1230)
    question = out.split('[1/4]')[0]
    assert 'this folder only' in question and 'every folder' in question, out
    expected = _add_args(module, claude=CLAUDE) if every_folder else _add_args(module, 'local', CLAUDE)
    assert _claude_calls(calls) == [expected], calls


@pytest.mark.parametrize('scope', ['folder', 'every-folder'])
@pytest.mark.parametrize(('platform', 'repo'), REPOS)
def test_each_answer_prints_its_command_for_the_users_terminal(
    install: Install,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    platform: str,
    repo: str,
    scope: str,
) -> None:
    # quoted by terminal_command (REVIEW.md INS-46): cmd.exe takes no single quotes, and a POSIX shell splits on an
    # unquoted space, expands an unquoted $ and fails on an unquoted '. Without `claude`, each answer says so and prints
    # its command
    module, calls = install
    monkeypatch.setattr(shutil, 'which', lambda name: None)
    monkeypatch.setattr(sys, 'platform', platform)
    monkeypatch.setitem(vars(module), 'HERE', repo)
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path), '--no-skill', '--scope', scope)
    assert not _claude_calls(calls), calls
    out = capsys.readouterr().out
    step3 = _step3(out)
    args = _add_args(module, 'user' if scope == 'every-folder' else 'local')
    assert module.terminal_command(args) in step3, step3
    assert '`claude` not found' in step3, step3
    assert _last_line(out) == (NOT_REGISTERED if scope == 'every-folder' else NOT_REGISTERED_HERE), out


@pytest.mark.parametrize(
    ('args', 'said', 'last'),
    [
        ([SERVER_PY], ['Already registered in every folder.'], DONE % 'every folder'),
        (
            ['other-server'],
            # what it runs, and how to replace it: the user chose "Name it and how to replace" (2026-12-05)
            [
                'another "substance-designer" there, which runs:\n      py other-server\n',
                'It was left as it is. To put this server there instead, run',
                'claude mcp remove substance-designer -s user',
                'then this installer again',
            ],
            NOT_REGISTERED,
        ),
    ],
    ids=['ours', 'another'],
)
def test_every_folder_leaves_an_entry_of_that_name_there(
    install: Install,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    args: list[str],
    said: list[str],
    last: str,
) -> None:
    # ours, as on a run after a pull or a new venv, where `claude mcp add` would fail on the name; or someone else's
    module, calls = install
    _write_claude_json(module, _user_scope(args))
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path), '--scope', 'every-folder')
    assert not _claude_calls(calls), calls
    out = capsys.readouterr().out
    step3 = _step3(out)
    assert all(part in step3 for part in said), out
    assert _last_line(out) == last, out


@pytest.mark.parametrize(
    ('entry', 'runs'),
    [
        ({'command': 'npx', 'args': ['-y', 'other server']}, ['npx', '-y', 'other server']),
        ({'type': 'http', 'url': 'https://example.com/mcp'}, 'https://example.com'),
        # its userinfo, path, query and fragment may hold a key (REVIEW.md INS-64, INS-66)
        ({'type': 'http', 'url': 'https://me:pw@example.com:8443/mcp/k3y/sse?api_key=k#f'}, 'https://example.com:8443'),
        # one urlsplit can't read: said so, rather than a traceback in step 3
        ({'type': 'http', 'url': 'http://[bad/mcp?api_key=k'}, 'a URL that is not well formed'),
        ({'type': 'stdio', 'env': {'TOKEN': 'secret'}}, 'something with no command or URL'),
    ],
    ids=['a command', 'a URL', 'a URL with a key', 'a malformed URL', 'neither'],
)
def test_what_another_entry_runs(install: Install, entry: dict[str, JsonSent], runs: list[str] | str) -> None:
    # its command, quoted for the user's terminal, or its URL: never the whole entry, whose env or headers may hold
    # secrets
    module, _ = install
    assert module._what_it_runs(entry) == (module.terminal_command(runs) if isinstance(runs, list) else runs)


# what the question says of each answer, and the default it names
EVERY_FOLDER = '  1. Every folder%s: every Claude Code session starts it (claude mcp add --scope user).\n'
THIS_FOLDER = "  2. This folder only%s: sessions in other folders don't start it or spend context on it.\n"
EVERY_FOLDER_BY_DEFAULT = EVERY_FOLDER % ' (the default)' + THIS_FOLDER % ''
ONLY_HERE = EVERY_FOLDER % '' + THIS_FOLDER % ' (the default, as it is registered only in this folder now)'
IN_EVERY_FOLDER = EVERY_FOLDER % ' (the default, as it is registered there now)' + THIS_FOLDER % (
    ', removing it from every folder once registered here'
)


@pytest.mark.parametrize('terminal', [False, True], ids=['no terminal', 'Enter'])
@pytest.mark.parametrize(
    ('here', 'there', 'ran', 'last', 'question'),
    [
        (None, None, ['add user'], DONE % 'every folder', EVERY_FOLDER_BY_DEFAULT),
        ([SERVER_PY], None, [], DONE % 'this folder only', ONLY_HERE),
        (None, [SERVER_PY], [], DONE % 'every folder', IN_EVERY_FOLDER),
        ([SERVER_PY], [SERVER_PY], ['remove local'], DONE % 'every folder', IN_EVERY_FOLDER),
        (None, ['other-server'], [], NOT_REGISTERED, EVERY_FOLDER_BY_DEFAULT),
    ],
    ids=['nothing', 'ours only here', 'ours in every folder', 'ours in both', 'another in every folder'],
)
def test_the_default_answer_is_every_folder_unless_ours_is_only_here(
    install: Install,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    terminal: bool,
    here: list[str] | None,
    there: list[str] | None,
    ran: list[str],
    last: str,
    question: str,
) -> None:
    # the default, Enter's and a run's without a terminal or --scope: the user chose "Every folder, unless this folder
    # only" (2026-12-05). A run that registered this folder only keeps it so, as an agent's run (a plugin deploy, a new
    # venv) must not switch the user's setup. The question names the default, and what 2 does with ours in every folder
    module, calls = install
    _write_claude_json(module, _scopes(module, there, here))
    prompts = _on_a_terminal(monkeypatch, ['']) if terminal else []
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    commands = {'add user': _add_args(module, claude=CLAUDE), 'remove local': [CLAUDE, *REMOVE_LOCAL]}
    assert _claude_calls(calls) == [commands[command] for command in ran], calls
    out = capsys.readouterr().out
    assert _last_line(out) == last, out
    if terminal:
        number = 2 if last == DONE % 'this folder only' else 1
        assert prompts == ['Your answer, 1 or 2 [%d]: ' % number], prompts
        assert question in out.split('[1/4]')[0], out
    else:
        assert 'Your answer' not in out and '1. Every folder' not in out, out


def test_every_folder_reports_a_failing_claude_and_the_command(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    module, _ = install
    monkeypatch.setitem(vars(module), 'run_claude', lambda cmd, cwd=None: 'Invalid configuration')
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path), '--scope', 'every-folder')
    out = capsys.readouterr().out
    step3 = _step3(out)
    assert 'Invalid configuration' in step3, step3
    assert module.terminal_command(_add_args(module)) in step3, step3
    assert _last_line(out) == NOT_REGISTERED, out


REMOVED_HERE = '\n      Removed its separate entry in this folder (`claude mcp remove substance-designer -s local`).\n'


@pytest.mark.parametrize(
    ('user', 'local', 'ran', 'said'),
    [
        (
            None,
            [SERVER_PY],
            ['add', 'remove'],
            ' Registered in every folder (`claude mcp add --scope user`).' + REMOVED_HERE,
        ),
        ([SERVER_PY], [SERVER_PY], ['remove'], ' Already registered in every folder.' + REMOVED_HERE),
        ([SERVER_PY], ['other-server'], [], ' Already registered in every folder.\n'),
    ],
    ids=['registered, ours here', 'already, ours here', 'already, another here'],
)
def test_every_folder_takes_ours_out_of_this_folder(
    install: Install,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    user: list[str] | None,
    local: list[str],
    ran: list[str],
    said: str,
) -> None:
    # one registration of ours stays, every folder's: the user chose "Remove the local one" (2026-12-05). Only once ours
    # is in every folder (test_every_folder_that_registers_nothing_says_ours_is_still_in_this_folder), and only ours:
    # someone else's entry here is left
    module, calls = install
    _write_claude_json(module, _scopes(module, user, local))
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path), '--scope', 'every-folder')
    commands = {'add': _add_args(module, claude=CLAUDE), 'remove': [CLAUDE, *REMOVE_LOCAL]}
    assert _claude_calls(calls) == [commands[command] for command in ran], calls
    out = capsys.readouterr().out
    assert _step3(out) == said, out
    assert _last_line(out) == DONE % 'every folder', out


@pytest.mark.parametrize(
    ('failing', 'reason'),
    [('claude', '`claude` not found'), ('remove', '`claude mcp remove` failed: boom')],
    ids=['no claude', 'claude fails'],
)
def test_every_folder_that_cant_take_ours_out_of_this_folder_says_so(
    install: Install,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    failing: str,
    reason: str,
) -> None:
    # it says why, that the server is still registered in this folder too, and the command to run here
    module, _ = install
    _claude_failing(module, monkeypatch, failing)
    _write_claude_json(module, _scopes(module, [SERVER_PY], [SERVER_PY]))
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path), '--scope', 'every-folder')
    out = capsys.readouterr().out
    assert _step3(out) == (
        ' Already registered in every folder.\n'
        '      It is still registered in this folder too: %s. To remove that entry, run in this folder:\n'
        '      %s\n' % (reason, module.terminal_command(['claude', *REMOVE_LOCAL]))
    ), out
    assert _last_line(out) == STILL_HERE, out


@pytest.mark.parametrize(
    ('there', 'failing', 'said'),
    [
        (None, 'claude', '`claude` not found\n'),
        (None, 'add', '`claude mcp add` failed: boom\n'),
        (['other-server'], None, 'Not registered in every folder: Claude Code has another "substance-designer" there'),
    ],
    ids=['no claude', 'claude fails', 'another there'],
)
def test_every_folder_that_registers_nothing_says_ours_is_still_in_this_folder(
    install: Install,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    there: list[str] | None,
    failing: str | None,
    said: str,
) -> None:
    # REVIEW.md INS-67: nothing said that ours stays registered in this folder, as the folder answer's mirror case says
    # it stays in every folder. The last line stays the one the user chose (option B)
    module, calls = install
    if failing:
        _claude_failing(module, monkeypatch, failing)
    _write_claude_json(module, _scopes(module, there, [SERVER_PY]))
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path), '--scope', 'every-folder')
    assert [CLAUDE, *REMOVE_LOCAL] not in _claude_calls(calls), calls
    out = capsys.readouterr().out
    step3 = _step3(out)
    assert step3.startswith(' ' + said), step3
    assert step3.endswith(
        "\n      It is still registered in this folder: left there, as it isn't registered in every folder.\n"
    ), step3
    assert _last_line(out) == NOT_REGISTERED, out


@pytest.mark.parametrize(
    ('user', 'opening'),
    [
        (None, 'Registered in every folder (`claude mcp add --scope user`).'),
        ([SERVER_PY], 'Already registered in every folder.'),
    ],
    ids=['registered', 'already'],
)
def test_every_folder_lists_the_other_folders_registered_one_by_one(
    install: Install,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    user: list[str] | None,
    opening: str,
) -> None:
    # the user chose "List them" (2026-12-06): each other folder holding a local entry of ours keeps it beside the
    # every-folder one, and step 3 says so, with the command that removes it, run in that folder. A folder that no
    # longer exists is said so, as uninstall.py says it (REVIEW.md INS-60). Never another server's entry, nor this
    # folder's, which the every-folder answer removes. Nothing is run in the other folders
    module, calls = install
    ours, gone, theirs = tmp_path / 'a project', tmp_path / 'gone', tmp_path / 'theirs'
    ours.mkdir()
    theirs.mkdir()
    folders = {ours: [SERVER_PY], gone: [SERVER_PY], theirs: ['other-server']}
    _write_claude_json(module, _scopes(module, user, [SERVER_PY], folders))
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path / 'plugins'), '--no-skill', '--scope', 'every-folder')
    adding = [] if user else [_add_args(module, claude=CLAUDE)]
    assert _claude_calls(calls) == [*adding, [CLAUDE, *REMOVE_LOCAL]], calls
    out = capsys.readouterr().out
    assert _step3(out) == (
        ' %s%s'
        '      Its separate entries in other folders were left as they are:\n'
        '      - %s: its entry runs this server too, and keeps working. To remove it, run in that folder:\n'
        '        %s\n'
        '      - %s: that folder no longer exists, so its entry does nothing.\n'
        % (opening, REMOVED_HERE, ours, module.terminal_command(['claude', *REMOVE_LOCAL]), gone)
    ), out
    assert _last_line(out) == DONE % 'every folder', out


@pytest.mark.parametrize(
    ('user', 'answer', 'said'),
    [
        # the every-folder answer that registered nothing: ours in the other folder stands alone, not beside an entry
        # in every folder, so it isn't listed
        (['other-server'], 'every-folder', ' Not registered in every folder: Claude Code has another'),
        # the folder answer, which lists no other folder
        (None, 'folder', ' This folder only, not every folder.\n      Already registered in this folder.\n'),
    ],
    ids=['not registered in every folder', 'the folder answer'],
)
def test_other_folders_are_listed_only_beside_every_folders_entry(
    install: Install,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    user: list[str] | None,
    answer: str,
    said: str,
) -> None:
    # no line when ours isn't in every folder for the other folder's entry to stand beside. Each answer's own lines stay
    # as they were
    module, _ = install
    folder = tmp_path / 'a project'
    folder.mkdir()
    _write_claude_json(module, _scopes(module, user, [SERVER_PY], {folder: [SERVER_PY]}))
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path / 'plugins'), '--no-skill', '--scope', answer)
    step3 = _step3(capsys.readouterr().out)
    assert said in step3, step3
    assert 'other folders' not in step3 and str(tmp_path) not in step3, step3


def test_run_claude_gives_claude_no_input(monkeypatch: pytest.MonkeyPatch) -> None:
    # a `claude` that would wait for input gets end-of-input at once, and fails as any other: the user chose "Give it
    # no input" (2026-12-05)
    passed: list[RunOptions] = []

    def run(cmd: list[str], **kw: Unpack[RunOptions]) -> subprocess.CompletedProcess[str]:
        passed.append(kw)
        return subprocess.CompletedProcess(cmd, 0, '', '')

    monkeypatch.setattr(subprocess, 'run', run)
    assert load_script(INSTALL_PY).run_claude([CLAUDE, 'mcp', 'list']) is None
    assert [kw.get('stdin') for kw in passed] == [subprocess.DEVNULL], passed


@pytest.mark.parametrize(('outcome', 'said'), SILENT_FAILURES, ids=['no output', 'an OSError'])
def test_every_folder_reports_a_claude_that_fails_silently_or_doesnt_start(
    install: Install,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    outcome: subprocess.CompletedProcess[str] | OSError,
    said: str,
) -> None:
    # REVIEW.md INS-52: run_claude gave '' for a `claude` that failed without a word, and let its OSError through, so
    # the installer stopped with a traceback before the skill and its last line
    module, _ = install
    monkeypatch.setitem(vars(module), 'run_claude', load_script(INSTALL_PY).run_claude)  # the real one
    monkeypatch.setattr(subprocess, 'run', run_giving(outcome))  # venv_version's too, which takes it as no version
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path), '--scope', 'every-folder')
    out = capsys.readouterr().out
    assert '`claude mcp add` failed: %s\n' % said in _step3(out), out
    assert '[4/4]' in out and _last_line(out) == NOT_REGISTERED, out


def _old_plugin(root: Path, name: str) -> Path:
    folder = root / 'sd_bridge'
    (folder / 'sd_bridge').mkdir(parents=True)
    (folder / 'pluginInfo.json').write_text('{"name": "%s"}' % name)
    return folder


def test_removes_this_projects_old_plugin_and_token(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    module, _ = install
    monkeypatch.setattr(shutil, 'which', lambda name: None)
    token = tmp_path / 'old_token'
    token.write_text('x' * 64)
    monkeypatch.setitem(vars(module), 'OLD_TOKEN', str(token))
    old = _old_plugin(tmp_path, 'SD Bridge (local script runner)')
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    assert not old.exists() and not token.exists()
    assert (tmp_path / PLUGIN / PLUGIN / '__init__.py').exists()


def test_leaves_someone_elses_sd_bridge_alone(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    module, _ = install
    monkeypatch.setattr(shutil, 'which', lambda name: None)
    token = tmp_path / 'old_token'
    token.write_text('x' * 64)
    monkeypatch.setitem(vars(module), 'OLD_TOKEN', str(token))
    other = _old_plugin(tmp_path, 'Some other bridge')
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    assert other.exists() and token.exists()


def _skill(module: types.ModuleType) -> str:
    path: str = os.path.join(module.default_skills_dir(), module.SERVER_NAME, 'SKILL.md')
    return path


def test_adds_the_skill_with_this_folders_paths(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    module, _ = install
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    with open(_skill(module), encoding='utf-8') as f:
        text = f.read()
    # frontmatter Claude Code reads: name + a description that says when to load it
    head = text.split('---')[1]
    assert 'name: substance-designer\n' in head and 'description: ' in head and 'Substance 3D Designer' in head
    assert module.SKILL_MARKER in text
    # the paths as shell_command writes them, with slashes on Windows (REVIEW.md TST-1297)
    assert _in_bash(SERVER_PY, sys.platform) in text and '--scope local' in text
    assert _in_bash(UNINSTALL_PY, sys.platform) in text
    # ROADMAP item 5: with the user's yes, the agent registers this folder, or runs the installer again for every
    # folder, as the user's own answer would. Never with --scope user itself (REVIEW.md TST-1224, INS-54)
    register, _, every_folder = _skill_commands(text)
    assert '--scope local' in register and '--scope user' not in text
    assert shlex.split(every_folder)[-3:] == [_in_bash(INSTALL_PY, sys.platform), '--scope', 'every-folder']
    # the installer leaves a plugin with the same files as it is (REVIEW.md INS-68)
    assert 'it also updates the Designer plugin if it changed, and the server' in ' '.join(text.split()), text
    assert 'Claude Code skill added' in capsys.readouterr().out


def test_rerun_replaces_its_own_skill(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    module, _ = install
    os.makedirs(os.path.dirname(_skill(module)))
    with open(_skill(module), 'w', encoding='utf-8') as f:
        f.write('stale\n' + module.SKILL_MARKER)
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    with open(_skill(module), encoding='utf-8') as f:
        assert 'stale' not in f.read()
    # step 4 says the skill was updated, not added: it was there
    assert '[4/4] Claude Code skill updated: %s\n' % _skill(module) in capsys.readouterr().out


def test_a_rerun_says_a_skill_with_the_same_text_is_unchanged(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md INS-69: every re-run said "updated", though it wrote the same text, as step 1 says "Plugin unchanged"
    module, _ = install
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    written = os.stat(_skill(module)).st_mtime_ns
    capsys.readouterr()
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    step4 = _step4(capsys.readouterr().out)
    assert step4 == ' Claude Code skill unchanged: %s holds the same text already.\n' % _skill(module), step4
    assert os.stat(_skill(module)).st_mtime_ns == written  # not written again


def test_leaves_someone_elses_skill_alone(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    module, _ = install
    os.makedirs(os.path.dirname(_skill(module)))
    with open(_skill(module), 'w', encoding='utf-8') as f:
        f.write('my own skill')
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    with open(_skill(module), encoding='utf-8') as f:
        assert f.read() == 'my own skill'
    # step 4 says the skill wasn't added, and why
    step4 = _step4(capsys.readouterr().out)
    assert step4.startswith(' Skill not added: ') and os.path.dirname(_skill(module)) in step4, step4
    assert 'not written by this installer' in step4, step4


def test_no_skill_flag(install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    module, _ = install
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path), '--no-skill')
    assert not os.path.exists(os.path.dirname(_skill(module)))


def test_no_skill_flag_says_the_skill_an_earlier_run_added_stays(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # sessions elsewhere still read that skill, with the paths it was written with
    module, _ = install
    os.makedirs(os.path.dirname(_skill(module)))
    with open(_skill(module), 'w', encoding='utf-8') as f:
        f.write("an earlier run's\n" + module.SKILL_MARKER)
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path), '--no-skill')
    expected = '[4/4] Skill not added (--no-skill). The one an earlier run added stays: %s\n' % _skill(module)
    assert expected in capsys.readouterr().out


def test_skills_dir_follows_claude_config_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    fresh = load_script(INSTALL_PY)
    monkeypatch.setenv('CLAUDE_CONFIG_DIR', str(tmp_path))
    assert fresh.default_skills_dir() == os.path.join(str(tmp_path), 'skills')


def _in_bash(path: str, platform: str) -> str:
    """`path` as shell_command writes it for Claude Code's Bash: with forward slashes on 'win32'."""
    return path.replace('\\', '/') if platform == 'win32' else path


def _step2(out: str) -> str:
    """The installer's [2/4] line, from its output."""
    return out.split('[2/4]')[1].split('[3/4]')[0]


def _step3(out: str) -> str:
    """The installer's [3/4] lines, from its output."""
    return out.split('[3/4]')[1].split('[4/4]')[0]


def _step4(out: str) -> str:
    """The installer's [4/4] lines, from its output."""
    return out.split('[4/4]')[1].split('\nDone')[0]


def _skill_commands(text: str) -> tuple[str, str, str]:
    """The skill's commands for the agent to run: registering this folder (its first code block), uninstalling (the
    last backticks with uninstall.py) and the installer again for every folder (its second code block)."""
    blocks = [block.strip() for block in re.findall(r'```\n(.*?)```', text, re.S)]
    assert len(blocks) == 2, blocks
    uninstall = re.findall(r'`([^`]*uninstall\.py[^`]*)`', text)[-1]
    return blocks[0], uninstall, blocks[1]


@pytest.mark.parametrize(('platform', 'repo'), REPOS)
def test_skill_commands_survive_a_posix_shell(
    install: Install, monkeypatch: pytest.MonkeyPatch, platform: str, repo: str
) -> None:
    # REVIEW.md INS-4: Claude Code's Bash tool is a POSIX shell everywhere (Git Bash on Windows),
    # which drops unquoted backslashes and splits on spaces
    module, _ = install
    monkeypatch.setattr(sys, 'platform', platform)
    sep = '\\' if platform == 'win32' else '/'
    monkeypatch.setitem(vars(module), 'HERE', repo)
    py = sep.join(
        [repo, 'mcp_server', 'venv', 'Scripts', 'python.exe']
        if platform == 'win32'
        else [repo, 'mcp_server', 'venv', 'bin', 'python']
    )
    server_py = sep.join([repo, 'mcp_server', 'server.py'])
    register, uninstall, every_folder = _skill_commands(module.skill_text(py, server_py))
    assert shlex.split(register)[-2:] == [_in_bash(py, platform), _in_bash(server_py, platform)]
    # the path as os.path.join builds it, which keeps its backslash on Windows outside 'win32' (REVIEW.md TST-536)
    assert shlex.split(uninstall)[-2:] == [_in_bash(os.path.join(repo, 'uninstall.py'), platform), '--yes']
    install_py = _in_bash(os.path.join(repo, 'install.py'), platform)
    assert shlex.split(every_folder)[-3:] == [install_py, '--scope', 'every-folder']


def test_reports_the_venvs_python(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md INS-11: which Python the server runs on was nowhere to be seen
    module, _ = install
    monkeypatch.setattr(subprocess, 'check_output', lambda cmd, **kw: 'Python 3.13.18\n')
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    assert any(l.startswith('[2/4]') and 'Python 3.13.18' in l for l in capsys.readouterr().out.splitlines())


def test_rerun_removes_files_dropped_from_the_plugin(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # REVIEW.md INS-10: copytree(dirs_exist_ok=True) kept stale modules importable
    module, _ = install
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path))  # an earlier install of ours
    stale = tmp_path / PLUGIN / PLUGIN / 'old_module.py'
    stale.write_text('# from an older version')
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    assert not stale.exists() and (tmp_path / PLUGIN / PLUGIN / '__init__.py').exists()


def test_every_requirement_has_a_tested_range() -> None:
    # REVIEW.md INS-9: an unbounded pillow or numpy lets a later install pick up a major version
    # nobody has tested; each line gives a lower bound and an upper bound below the next major
    path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'mcp_server', 'requirements.txt'
    )
    with open(path, encoding='utf-8') as f:
        lines = [l.split('#')[0].strip() for l in f if l.split('#')[0].strip()]
    loose = [l for l in lines if not re.fullmatch(r'[\w-]+>=[\d.]+,<\d+', l)]
    assert lines and not loose, 'requirements without a tested range: %s' % loose


def test_leaves_someone_elses_plugin_folder_alone(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md INS-12: the installer deleted any folder with the plugin's name, while the
    # uninstaller leaves one whose pluginInfo.json isn't ours
    module, _ = install
    foreign = tmp_path / PLUGIN
    foreign.mkdir()
    (foreign / 'pluginInfo.json').write_text('{"name": "someone else"}')
    (foreign / 'theirs.py').write_text('keep me')
    with pytest.raises(SystemExit) as stop:
        _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    assert 'not this project' in str(stop.value)
    assert (foreign / 'theirs.py').read_text() == 'keep me'


def test_a_failed_copy_keeps_the_installed_plugin(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # REVIEW.md INS-12: the old plugin was deleted before the new one was copied, so a failing
    # copy (disk full, a locked file) left no plugin at all
    module, _ = install
    installed = tmp_path / PLUGIN
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    marker = installed / PLUGIN / 'installed_before.txt'
    marker.write_text('previous install')

    def failing_copy(src: str, dst: str, *, ignore: Callable[[str, list[str]], Iterable[str]] | None = None) -> None:
        os.makedirs(dst)
        raise OSError('disk full')

    monkeypatch.setattr(shutil, 'copytree', failing_copy)
    with pytest.raises(OSError):
        _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    assert marker.read_text() == 'previous install'
    assert sorted(os.listdir(tmp_path)) == [PLUGIN]  # nothing half-copied left beside it


@pytest.mark.parametrize('failing_rename', [1, 2])
def test_a_failed_swap_rolls_back(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, failing_rename: int
) -> None:
    # REVIEW.md INS-16: a failing rename (Windows: a handle open in the folder) left <name>.new
    # beside the plugin, or no plugin at all with .new and .old beside it
    module, _ = install
    installed = tmp_path / PLUGIN
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    marker = installed / PLUGIN / 'installed_before.txt'
    marker.write_text('previous install')
    renames: list[tuple[str, str]] = []
    real_rename = os.rename

    def rename(a: str, b: str) -> None:
        renames.append((a, b))
        if len(renames) == failing_rename:
            raise PermissionError('folder in use')
        real_rename(a, b)

    monkeypatch.setattr(os, 'rename', rename)
    with pytest.raises(OSError):
        _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    monkeypatch.setattr(os, 'rename', real_rename)
    assert marker.read_text() == 'previous install'  # the old plugin is back in place
    assert sorted(os.listdir(tmp_path)) == [PLUGIN]  # no .new or .old left beside it


def test_a_failed_rollback_still_removes_the_new_copy_and_says_where_the_old_one_is(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md INS-19: when renaming the old plugin back failed too, the new copy was never removed
    module, _ = install
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    (tmp_path / PLUGIN / PLUGIN / 'installed_before.txt').write_text('previous install')  # a copy to swap
    renames: list[tuple[str, str]] = []
    real_rename = os.rename

    def rename(a: str, b: str) -> None:
        renames.append((a, b))
        if len(renames) >= 2:  # the swap's second rename, then the rollback
            raise PermissionError('folder in use')
        real_rename(a, b)

    monkeypatch.setattr(os, 'rename', rename)
    with pytest.raises(OSError):
        _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    assert not (tmp_path / (PLUGIN + '.new')).exists()
    assert (tmp_path / (PLUGIN + '.old')).exists() and PLUGIN + '.old' in capsys.readouterr().out


def test_refuses_a_leftover_copy_that_isnt_ours(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # REVIEW.md INS-21: a <plugin>.new or .old that isn't ours stops the installer, untouched
    module, _ = install
    foreign = tmp_path / (PLUGIN + '.new')
    foreign.mkdir()
    (foreign / 'theirs.txt').write_text('keep me')
    with pytest.raises(SystemExit) as stop:
        _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    assert 'not this project' in str(stop.value) and 'partly deleted' in str(stop.value)  # INS-20
    assert (foreign / 'theirs.txt').read_text() == 'keep me'


def test_reports_an_old_copy_it_could_not_remove(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md INS-21: the "could not remove" note had no test
    module, _ = install
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    (tmp_path / PLUGIN / PLUGIN / 'installed_before.txt').write_text('previous install')  # a copy to swap
    real_rmtree = module.shutil.rmtree
    monkeypatch.setattr(
        shutil,
        'rmtree',
        lambda path, ignore_errors=False: (
            None if str(path).endswith('.old') else real_rmtree(path, ignore_errors=ignore_errors)
        ),
    )
    capsys.readouterr()
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    assert 'could not remove' in capsys.readouterr().out


@pytest.mark.parametrize('suffix', ['.new', '.old'])
def test_says_so_when_it_removes_a_copy_an_earlier_run_left(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str], suffix: str
) -> None:
    # REVIEW.md INS-70: a run that said "could not remove ….old … delete it by hand" was followed by one that removed it
    # without a word, and the user looked for a folder that was gone
    module, _ = install
    leftover = tmp_path / (PLUGIN + suffix)
    leftover.mkdir()
    (leftover / 'pluginInfo.json').write_bytes(Path(PLUGIN_DIR, 'pluginInfo.json').read_bytes())
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path))
    out = capsys.readouterr().out
    assert 'Removed %s, a copy of the plugin that an earlier run left.\n' % leftover in out, out
    assert not leftover.exists()


def _venv_calls(calls: list[list[str]]) -> list[list[str]]:
    """The commands the installer ran that make a venv (`uv venv ...`)."""
    return [c for c in calls if c[1:2] == ['venv']]


def _made(venv: str | Path, uv: str = UV) -> list[str]:
    """The command making the venv: uv's, with the one Python this project runs on, over whatever is there."""
    return [uv, 'venv', '-q', '--python', PYTHON, '--clear', str(venv)]


def _venv_with_python(
    module: types.ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, target: str | Path
) -> None:
    """A repo folder whose venv's python links to `target`; the installer pointed at it."""
    import genericpath  # the fixture fakes os.path.exists itself (on the real os module)

    monkeypatch.setitem(vars(os.path), 'exists', genericpath.exists)
    here = tmp_path / 'repo'
    bindir = here / 'mcp_server' / 'venv' / 'bin'
    bindir.mkdir(parents=True)
    (bindir / 'python').symlink_to(target)
    monkeypatch.setitem(vars(module), 'HERE', str(here))


@pytest.mark.skipif(sys.platform == 'win32', reason='a dangling symlink venv is the macOS/Linux case')
def test_rerun_repairs_a_venv_whose_python_is_gone(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md INS-23: after a Python upgrade the venv's python is a dangling link. `-m venv` over it without --clear
    # kept the link, so pip then failed: the documented repair didn't. uv refuses to make a venv over a folder that
    # holds one, unless told to clear it (uv 0.13.6, 2026-12-07)
    module, calls = install
    _venv_with_python(module, monkeypatch, tmp_path, tmp_path / 'gone' / 'python3.13')
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path / 'plugins'), '--no-skill')
    venv_calls = _venv_calls(calls)
    assert venv_calls and '--clear' in venv_calls[0], calls
    # REVIEW.md INS-45: made again, it lost the tests' packages as when an older Python made it
    step2 = _step2(capsys.readouterr().out)
    assert 'made again' in step2 and 'requirements-dev.txt' in step2, step2


def test_step_2_says_it_created_the_venv_where_none_was(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # REVIEW.md INS-70: a fresh clone got the line of a re-run that kept its venv, which says "ready"
    # (test_rerun_remakes_a_venv_only_when_another_python_than_3_13_made_it)
    module, calls = install
    venv = tmp_path / 'repo' / 'mcp_server' / 'venv'
    monkeypatch.setitem(vars(module), 'HERE', str(tmp_path / 'repo'))

    def check_output(cmd: list[str], **kw: object) -> str:
        if not _venv_calls(calls):  # no venv yet, so no Python in it
            raise OSError('no such file')
        return 'Python 3.13.18\n'

    monkeypatch.setattr(subprocess, 'check_output', check_output)
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path / 'plugins'), '--no-skill')
    assert _venv_calls(calls) == [_made(venv)], calls
    assert _step2(capsys.readouterr().out) == ' MCP server environment created (Python 3.13.18): %s\n' % venv


@pytest.mark.skipif(sys.platform == 'win32', reason='symlinks')
def test_rerun_keeps_a_working_venv(install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    module, calls = install
    _venv_with_python(module, monkeypatch, tmp_path, sys.executable)
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path / 'plugins'), '--no-skill')
    assert not _venv_calls(calls), calls


@pytest.mark.parametrize(
    ('version', 'remade'), [('3.9.6', True), ('3.12.10', True), ('3.13.0', False), ('3.14.0', True)]
)
def test_rerun_remakes_a_venv_only_when_another_python_than_3_13_made_it(
    install: Install,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    version: str,
    remade: bool,
) -> None:
    # ROADMAP item 105: the installer kept any venv whose python still ran, so an install made with Python 3.10 went on
    # running the server on 3.10 after the minimum became 3.12. Since ROADMAP item 138 the venv runs exactly 3.13, the
    # one Python this project runs on, so a newer one is made again too
    module, calls = install
    here = tmp_path / 'repo'
    venv = str(here / 'mcp_server' / 'venv')
    os.makedirs(venv)  # the fixture says its python exists
    monkeypatch.setitem(vars(module), 'HERE', str(here))
    py = module.venv_python(venv)

    def check_output(cmd: list[str], **kw: object) -> str:
        # only the venv's python answers, as the one another Python made until the venv is made again (REVIEW.md
        # TST-529: a fake answering anything couldn't tell which Python was asked)
        if cmd != [py, '--version']:
            pytest.fail('asked %r' % (cmd,))
        made = bool(_venv_calls(calls))
        return 'Python %s\n' % ('3.13.18' if made else version)

    monkeypatch.setattr(subprocess, 'check_output', check_output)
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path / 'plugins'), '--no-skill')
    assert _venv_calls(calls) == ([_made(venv)] if remade else []), calls
    # REVIEW.md INS-43: made again, the venv lost the tests' packages, which the installer doesn't install. uv makes a
    # venv without pip, so the command is uv's
    step2 = _step2(capsys.readouterr().out)
    dev = os.path.join(str(here), 'mcp_server', 'requirements-dev.txt')
    said = 'made again: the one there ran Python %s. For the tests: %s' % (
        version,
        module.terminal_command(['uv', 'pip', 'install', '--python', venv, '-r', dev]),
    )
    assert said in step2 if remade else 'made again' not in step2, step2
    # REVIEW.md INS-70: kept or made again, a venv was there, and the line says "ready", not "created"
    assert step2.startswith(' MCP server environment ready ('), step2


def test_uv_installs_the_packages_into_the_venv_from_this_folder(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # ROADMAP item 138: uv makes the venv, and installs into it: a venv uv makes holds no pip. REVIEW.md INS-85: run in
    # this folder, not the one the installer was started in, whose uv settings (a pyproject.toml's [tool.uv], a
    # uv.toml) would otherwise apply: an exclude-newer there found no mcp
    module, _ = install
    ran: list[tuple[list[str], object]] = []  # each command, with the folder it ran in
    monkeypatch.setattr(subprocess, 'check_call', lambda cmd, **kw: ran.append((cmd, kw.get('cwd'))))
    here = str(tmp_path / 'repo')
    monkeypatch.setitem(vars(module), 'HERE', here)
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path / 'plugins'), '--no-skill')
    venv = os.path.join(here, 'mcp_server', 'venv')
    requirements = os.path.join(here, 'mcp_server', 'requirements.txt')
    assert ran == [
        (_made(venv), here),
        ([UV, 'pip', 'install', '-q', '--python', venv, '-r', requirements], here),
    ], ran


@pytest.mark.parametrize(('uv_run', 'made_by'), [(True, UV), (False, '/opt/uv')], ids=['uv run', 'a Python 3.13'])
def test_the_uv_running_the_installer_comes_before_the_one_on_path(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, uv_run: bool, made_by: str
) -> None:
    # REVIEW.md INS-88: `uv run` sets UV to the uv that runs the installer, which PATH may not hold. A Python 3.13
    # started without uv leaves it unset: the uv on PATH makes the venv. INS-91: only that uv's version is read: asked
    # about another, the fake raises KeyError
    module, calls = install
    if not uv_run:
        monkeypatch.delenv('UV')
    monkeypatch.setattr(shutil, 'which', lambda name: {'claude': CLAUDE, 'uv': '/opt/uv'}.get(name))
    monkeypatch.setitem(vars(module), 'uv_version', lambda uv: {made_by: UV_SAYS}[uv])
    here = str(tmp_path / 'repo')
    monkeypatch.setitem(vars(module), 'HERE', here)
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path / 'plugins'), '--no-skill')
    assert _venv_calls(calls) == [_made(os.path.join(here, 'mcp_server', 'venv'), made_by)], calls


@pytest.mark.parametrize(
    ('has_uv', 'version', 'expected'),
    [
        (
            False,
            None,
            "Nothing was installed: uv wasn't found, and the installer makes the server's environment with it. "
            'README.md, Requirements, shows how to install uv.',
        ),
        # REVIEW.md INS-87: a UV left by a uv since removed, and a uv before 0.8, which has no `uv venv --clear`
        (
            True,
            None,
            f"Nothing was installed: {UV} didn't run, and the installer makes the server's environment with uv. "
            'README.md, Requirements, shows how to install uv.',
        ),
        (
            True,
            'uv 0.7.22 (Homebrew 2025-07-01)',
            f'Nothing was installed: {UV} says "uv 0.7.22 (Homebrew 2025-07-01)", and the installer needs uv 0.8 or '
            'later. README.md, Requirements, shows how to update uv.',
        ),
    ],
    ids=['no uv', "a uv that doesn't run", 'uv 0.7'],
)
def test_without_a_working_uv_the_installer_installs_nothing_and_says_why(
    install: Install,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    has_uv: bool,
    version: str | None,
    expected: str,
) -> None:
    # it says so before it asks where Claude Code gets the server (REVIEW.md INS-88: on a terminal, where it asks), or
    # copies the plugin
    module, calls = install
    if has_uv:
        monkeypatch.setitem(vars(module), 'uv_version', lambda uv: version)
    else:
        monkeypatch.delenv('UV')
        monkeypatch.setattr(shutil, 'which', lambda name: None)
    prompts = _on_a_terminal(monkeypatch, [])
    with pytest.raises(SystemExit) as refused:
        _run(module, monkeypatch, '--plugins-dir', str(tmp_path / 'plugins'))
    assert str(refused.value) == expected
    assert not prompts and 'Claude Code can get the server' not in capsys.readouterr().out
    assert not calls and not (tmp_path / 'plugins').exists() and not os.path.exists(_skill(module))


@pytest.mark.parametrize('version', ['uv 0.8.0', 'uv 1.2.0 (4d2a1c3 2027-03-01)'])
def test_uv_0_8_or_later_makes_the_venv(
    install: Install, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, version: str
) -> None:
    # REVIEW.md INS-87: `uv venv --clear` came in uv 0.8.0 (uv's changelog, 2025-07-17)
    module, calls = install
    monkeypatch.setitem(vars(module), 'uv_version', lambda uv: version)
    monkeypatch.setitem(vars(module), 'HERE', str(tmp_path / 'repo'))
    _run(module, monkeypatch, '--plugins-dir', str(tmp_path / 'plugins'), '--no-skill')
    assert [c[:2] for c in _venv_calls(calls)] == [[UV, 'venv']], calls


def test_uv_version_asks_that_uv(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # what find_uv reads, the one call the install fixture replaces: here the real one, uv's own run faked
    uv = tmp_path / 'uv'
    uv.write_text('')
    asked: list[list[str]] = []

    def check_output(cmd: list[str], **kw: object) -> str:
        asked.append(cmd)
        return UV_SAYS + '\n'

    monkeypatch.setattr(subprocess, 'check_output', check_output)
    module = load_script(INSTALL_PY)
    assert module.uv_version(str(uv)) == UV_SAYS and asked == [[str(uv), '--version']]
    assert module.uv_version(str(tmp_path / 'gone')) is None


def test_the_skill_runs_the_installer_and_the_uninstaller_with_uv(install: Install) -> None:
    # ROADMAP item 138: both run under uv's Python 3.13, as README.md's Install and Uninstall say. --no-project, as
    # the skill runs them in another folder: in a folder with a pyproject.toml, `uv run` made a .venv and a uv.lock
    # there (uv 0.13.6, 2026-12-07)
    module, _ = install
    _, uninstall, every_folder = _skill_commands(module.skill_text('py', 'server.py'))
    uv_run = ['uv', 'run', '--no-project', '--python', PYTHON]
    assert shlex.split(uninstall) == [*uv_run, _in_bash(UNINSTALL_PY, sys.platform), '--yes']
    assert shlex.split(every_folder) == [*uv_run, _in_bash(INSTALL_PY, sys.platform), '--scope', 'every-folder']


def test_the_skill_gives_the_uninstaller_with_yes_on_the_users_word(install: Install) -> None:
    # REVIEW.md INS-94: an agent's Bash has no terminal, where the uninstaller doesn't ask and removes nothing
    module, _ = install
    text = module.skill_text('py', 'server.py')
    _, uninstall, _ = _skill_commands(text)
    assert shlex.split(uninstall)[-1] == '--yes'
    assert "run on the user's word: `%s`" % uninstall in ' '.join(text.split())


@pytest.mark.parametrize(
    ('platform', 'quoted'),
    [('darwin', "'/My Tools/python' x"), ('win32', '"/My Tools/python" x')],
    ids=['posix', 'cmd'],
)
def test_a_command_for_the_users_terminal_is_quoted_for_it(
    install: Install, monkeypatch: pytest.MonkeyPatch, platform: str, quoted: str
) -> None:
    # REVIEW.md INS-46: cmd.exe takes no single quotes, a POSIX shell no unquoted $ or '
    module, _ = install
    monkeypatch.setattr(sys, 'platform', platform)
    assert module.terminal_command(['/My Tools/python', 'x']) == quoted


@pytest.mark.parametrize('info', ['[]', '"text"', '{"name": '], ids=['a list', 'a string', 'not JSON'])
def test_a_plugin_info_holding_no_json_object_is_not_this_projects(install: Install, tmp_path: Path, info: str) -> None:
    # REVIEW.md SRV-173: a pluginInfo.json holding JSON that isn't an object was taken for a dict, and its .get()
    # raised AttributeError past except (OSError, ValueError): the install stopped with a traceback
    module, _ = install
    (tmp_path / 'pluginInfo.json').write_text(info)
    assert module.is_our_plugin(str(tmp_path)) is False
    assert module.is_old_plugin(str(tmp_path)) is False
