"""
Installer for the Substance Designer bridge plugin + MCP server (macOS and Windows).

    uv run --python 3.13 install.py                 # copy plugin, create venv, add the Claude Code skill
    uv run --python 3.13 install.py --plugins-dir PATH   # custom Designer user-plugin folder
    uv run --python 3.13 install.py --no-skill      # don't add the skill to ~/.claude/skills
    uv run --python 3.13 install.py --scope folder  # register the server in this folder only, without asking

On a terminal it first asks whether Claude Code gets the server in every folder or in this folder only.
`--scope every-folder` or `--scope folder` answers without asking. Without a terminal and without --scope, the
default answer is taken: every folder, unless this server is registered in this folder only.

Run it with uv, which provides Python 3.13 and builds the server's venv (README.md, Requirements). Re-running is safe:
it updates in place, and leaves the plugin alone when its files are the same.
uninstall.py undoes all of it.
"""

import sys

# This project's code runs only on Python 3.13, Designer's own version, and the Python that starts this file may be
# another: a stock Mac's python3 is 3.9. This check comes before any other import, and this file stays readable by 3.9,
# so that another Python refuses with a message instead of a traceback (DECISIONS.md, Project rules)
if sys.version_info[:2] != (3, 13):
    sys.exit(
        'Python 3.13 is required (found %s). Run the installer with: uv run --python 3.13 install.py'
        % sys.version.split()[0]
    )

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
from collections.abc import Iterator
from typing import IO, Literal, NamedTuple, Protocol
from urllib.parse import urlsplit, urlunsplit

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from project_constants import NOT_COPIED, PLUGIN, PLUGIN_DIR, PYTHON_VERSION, Json  # noqa: E402  (the plugin's name lives there)

SERVER_NAME = 'substance-designer'
PYTHON = '%d.%d' % PYTHON_VERSION  # as uv's --python takes it
UV_MIN = (0, 8)  # the first uv with `uv venv --clear`: 0.8.0 (uv's changelog, 2025-07-17)
# Before the rename the plugin was "sd_bridge" with its token in ~/.sd_bridge_token. Both copies
# loaded together fight over the port, so an old copy of *this* plugin is removed.
OLD_PLUGIN, OLD_PLUGIN_NAME = 'sd_bridge', 'SD Bridge (local script runner)'
OLD_TOKEN = os.path.join(os.path.expanduser('~'), '.sd_bridge_token')


# The skill tells Claude Code sessions in other folders that this server exists and how to
# register it there; only its one-line description is in their context. The marker is how
# uninstall.py (and a re-install) know the skill folder is ours to replace or remove.
SKILL_MARKER = '<!-- Written by substance-designer-mcp install.py; uninstall.py removes it. -->'


def claude_config_dir() -> str:
    return os.environ.get('CLAUDE_CONFIG_DIR') or os.path.join(os.path.expanduser('~'), '.claude')


def default_skills_dir() -> str:
    return os.path.join(claude_config_dir(), 'skills')


Scope = Literal['user', 'local']  # Claude Code's scope of a registration: every folder, or one


def register_args(py: str, server: str, scope: Scope = 'local') -> list[str]:
    return ['claude', 'mcp', 'add', '--scope', scope, SERVER_NAME, '--', py, server]


def remove_args(scope: Scope) -> list[str]:
    return ['claude', 'mcp', 'remove', SERVER_NAME, '-s', scope]


def shell_command(args: list[str]) -> str:
    """For Claude Code's Bash tool, a POSIX shell on every platform (Git Bash on Windows): quoted,
    with forward slashes, since that shell drops unquoted backslashes."""
    return shlex.join(a.replace('\\', '/') if sys.platform == 'win32' else a for a in args)


def terminal_command(args: list[str]) -> str:
    """For the user's own terminal: cmd's quoting on Windows (REVIEW.md INS-46), a POSIX shell's elsewhere."""
    return subprocess.list2cmdline(args) if sys.platform == 'win32' else shlex.join(args)


def skill_text(py: str, server: str) -> str:
    return """---
name: %(name)s
description: Use when the user asks for work in Adobe Substance 3D Designer (materials, node graphs, .sbs or .sbsar files, trim sheets) and this session has no mcp__%(name)s__* tools, not even deferred ones. Explains how to enable the local %(name)s MCP server in the current folder.
---
%(marker)s

# Substance Designer MCP: enabling it in this folder

The %(name)s MCP server (it drives the user's running Substance 3D Designer) is installed on
this machine in `%(repo)s`. Its installer asks the user whether Claude Code gets it in every
folder or only in the folders where it is enabled. When it is enabled folder by folder,
sessions elsewhere don't start it or spend context on it.

If this session already has `mcp__%(name)s__*` tools (deferred counts), you don't need this
skill: follow that server's instructions instead.

Otherwise:

1. Tell the user the server is installed but not enabled in this folder, and ask whether to
   enable it here, or in every folder. If here, run in the current folder:
   ```
   %(cmd)s
   ```
   `--scope local` registers it for this folder and this user only (in Claude Code's own
   config, not in the project). If every folder, run the installer again with that answer
   (it also updates the Designer plugin if it changed, and the server's packages):
   ```
   %(every_folder)s
   ```
   Never use `--scope project` (writes this machine's paths into the project's `.mcp.json`).
2. New MCP servers load when a session starts: ask the user to exit and run `claude --continue`
   in this folder to come back to this conversation with the tools.
3. In the new session, follow the server's instructions (call `get_guide()` before the first
   Designer tool). If Designer isn't running, ask the user to open it.

To disable it here again: `claude mcp remove %(name)s -s local`. To remove everything (plugin,
token, this skill, every folder's registration), run on the user's word: `%(uninstall)s`.
""" % {
        'name': SERVER_NAME,
        'marker': SKILL_MARKER,
        'repo': HERE,
        'cmd': shell_command(register_args(py, server)),
        'every_folder': shell_command(uv_run('install.py', '--scope', 'every-folder')),
        'uninstall': shell_command([*uninstall_args(), '--yes']),
    }


def is_our_skill(folder: str) -> bool:
    try:
        with open(os.path.join(folder, 'SKILL.md'), encoding='utf-8') as f:
            return SKILL_MARKER in f.read()
    except OSError:
        return False


def install_skill(skills_dir: str, py: str, server: str) -> Literal['added', 'updated', 'unchanged'] | None:
    """Write <skills_dir>/substance-designer/SKILL.md. Returns 'added' (none was there), 'updated' (ours, with another
    text) or 'unchanged' (ours, with the same text, so nothing was written; REVIEW.md INS-69). None, writing nothing,
    when that folder holds someone else's skill."""
    folder = os.path.join(skills_dir, SERVER_NAME)
    there = os.path.exists(folder)  # then ours, with its SKILL.md, or None is returned
    if there and not is_our_skill(folder):
        return None
    path, text = os.path.join(folder, 'SKILL.md'), skill_text(py, server)
    if there:
        with open(path, encoding='utf-8') as f:
            if f.read() == text:
                return 'unchanged'
    os.makedirs(folder, exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)
    return 'updated' if there else 'added'


def default_plugins_dir() -> str:
    # Designer's default user plugin path on both platforms
    docs = os.path.join(os.path.expanduser('~'), 'Documents')
    return os.path.join(docs, 'Adobe', 'Adobe Substance 3D Designer', 'python', 'sduserplugins')


def venv_python(venv: str) -> str:
    if sys.platform == 'win32':
        return os.path.join(venv, 'Scripts', 'python.exe')
    return os.path.join(venv, 'bin', 'python')


def venv_version(py: str) -> str | None:
    """What the venv's Python says its version is ('Python 3.13.18'); None when it is missing or doesn't start. uv's
    version is read the same way (uv_version)."""
    if not os.path.exists(py):
        return None
    try:
        # a Python that doesn't start may say where it looked, a path the locale may not read (REVIEW.md INS-53)
        return subprocess.check_output([py, '--version'], stderr=subprocess.STDOUT, text=True, errors='replace').strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def usable(version: str | None) -> bool:
    """True when a venv's Python, by what venv_version read, starts and is 3.13 (PYTHON_VERSION). An install made with
    another Python left a venv that still runs (ROADMAP items 105, 138)."""
    return (version or '').startswith('Python %s.' % PYTHON)


def venv_dir() -> str:
    """The MCP server's venv, mcp_server/venv in this folder."""
    return os.path.join(HERE, 'mcp_server', 'venv')


def server_py() -> str:
    """The MCP server's script, mcp_server/server.py in this folder."""
    return os.path.join(HERE, 'mcp_server', 'server.py')


def uv_run(script: str, *args: str) -> list[str]:
    """The command running `script`, install.py or uninstall.py of this folder, with uv's Python 3.13, from any folder.
    `--no-project` keeps uv from taking the folder it runs in for a project: in a folder with a pyproject.toml,
    `uv run` made a .venv and a uv.lock there (uv 0.13.6, 2026-12-07)."""
    return ['uv', 'run', '--no-project', '--python', PYTHON, os.path.join(HERE, script), *args]


def uninstall_args() -> list[str]:
    """The command running uninstall.py with uv's Python 3.13, not the venv's, which uninstall.py removes."""
    return uv_run('uninstall.py')


def uv_version(uv: str) -> str | None:
    """What `uv --version` prints ('uv 0.13.6 (…)'); None when that uv is missing or doesn't start. The unit tests
    replace it: none runs a real uv."""
    return venv_version(uv)


def find_uv() -> str:
    """The uv that builds the server's venv: the one running this installer (`uv run` sets UV to its path), else the
    one on PATH. Exits, having installed nothing, when there is neither, when that uv doesn't start (a UV left by a uv
    since removed), or when it is older than UV_MIN."""
    uv = os.environ.get('UV') or shutil.which('uv')
    if not uv:
        sys.exit(
            "Nothing was installed: uv wasn't found, and the installer makes the server's environment with it. "
            'README.md, Requirements, shows how to install uv.'
        )
    said = uv_version(uv)
    if said is None:
        sys.exit(
            "Nothing was installed: %s didn't run, and the installer makes the server's environment with uv. "
            'README.md, Requirements, shows how to install uv.' % uv
        )
    found = re.match(r'uv (\d+)\.(\d+)', said)
    if found is None or tuple(map(int, found.groups())) < UV_MIN:
        sys.exit(
            'Nothing was installed: %s says "%s", and the installer needs uv %d.%d or later. README.md, Requirements, '
            'shows how to update uv.' % (uv, said, *UV_MIN)
        )
    return uv


def claude_json() -> str:
    """Claude Code's own config, where local- and user-scope MCP registrations live."""
    if os.environ.get('CLAUDE_CONFIG_DIR'):
        return os.path.join(os.environ['CLAUDE_CONFIG_DIR'], '.claude.json')
    return os.path.join(os.path.expanduser('~'), '.claude.json')


def _object(value: Json) -> dict[str, Json]:
    """`value` when it is a JSON object, else an empty one. ~/.claude.json is Claude Code's file, read here as found: a
    part that isn't the object it should be counts as absent (REVIEW.md SRV-173)."""
    return value if isinstance(value, dict) else {}


def _our_entry(holder: Json) -> dict[str, Json]:
    """The entry of this server's name in `holder`'s mcpServers, the config itself or a project in it: empty if any
    part of the way isn't a JSON object (_object)."""
    return _object(_object(_object(holder).get('mcpServers')).get(SERVER_NAME))


def _points_here(entry: dict[str, Json]) -> bool:
    """A registration (an MCP server's entry: its `command` and `args`) is ours when it runs this folder's server.py."""
    command, args = entry.get('command'), entry.get('args')
    parts = [command if isinstance(command, str) else ''] + [str(a) for a in (args if isinstance(args, list) else [])]
    return any(os.path.normcase(server_py()) in os.path.normcase(p) for p in parts)


def _claude_config(path: str | None = None) -> Json:
    """Claude Code's config (claude_json() by default) as parsed, or None when it is missing or isn't JSON. Each part is
    checked as it is read (_object)."""
    try:
        with open(path or claude_json(), encoding='utf-8') as f:
            config: Json = json.load(f)
    except (OSError, ValueError):
        return None
    return config


def _local_entries(config: Json) -> Iterator[tuple[str, dict[str, Json]]]:
    """(folder, entry) of each folder in Claude Code's config whose local scope has an entry of this server's name."""
    for folder, project in sorted(_object(_object(config).get('projects')).items()):
        if entry := _our_entry(project):
            yield folder, entry


def find_registrations(path: str | None = None) -> tuple[list[tuple[Scope, str | None]], list[str]]:
    """([(scope, folder or None)] that run this server, [notes about other ones]) from ~/.claude.json."""
    config = _claude_config(path)
    found: list[tuple[Scope, str | None]] = []
    notes: list[str] = []
    entry = _our_entry(config)
    if entry:
        if _points_here(entry):
            found.append(('user', None))
        else:
            notes.append('a user-scope "%s" that runs something else' % SERVER_NAME)
    for folder, entry in _local_entries(config):
        if _points_here(entry):
            found.append(('local', folder))
        else:
            notes.append('"%s" in %s runs something else' % (SERVER_NAME, folder))
    return found, notes


def _ours_in_every_folder() -> bool:
    """Whether this server is registered in every folder (Claude Code's user scope)."""
    return _points_here(_user_entry())


def _ours_in_this_folder() -> bool:
    """Whether this server is registered in this folder (Claude Code's local scope, here)."""
    return _points_here(_here_entry())


def _user_entry() -> dict[str, Json]:
    """The entry of this server's name in Claude Code's user scope (every folder), empty when there is none."""
    return _our_entry(_claude_config())


def _is_here(folder: str) -> bool:
    """Whether `folder`, a key of Claude Code's projects, is this folder. Claude Code keys a folder by its resolved
    path, symlinks resolved (Claude Code 2.1.337, 2026-12-05). The paths are compared as the system compares them."""
    return os.path.normcase(folder) == os.path.normcase(os.path.realpath(HERE))


def _here_entry() -> dict[str, Json]:
    """The entry of this server's name in this folder's local scope, empty when there is none."""
    return next((entry for folder, entry in _local_entries(_claude_config()) if _is_here(folder)), {})


def run_claude(cmd: list[str], cwd: str | None = None) -> str | None:
    """Runs a `claude` command (Claude Code's CLI owns ~/.claude.json). Returns None when it succeeded, else its error
    text: what it printed, its exit status when it printed nothing, or why it didn't start (REVIEW.md INS-52). Its stdin
    is the null device, so a prompt of `claude`'s can't wait for an answer."""
    try:
        # UTF-8, as claude writes it, whatever the locale (cp1252 on many Windows machines): its messages echo paths,
        # and a byte the locale doesn't define failed the read (REVIEW.md INS-53)
        result = subprocess.run(
            cmd, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding='utf-8', errors='replace'
        )
    except OSError as e:  # found on PATH but won't start: a bad shebang, an exe locked by an update
        return str(e)
    if result.returncode == 0:
        return None
    return (result.stderr or result.stdout).strip() or 'exit status %d' % result.returncode


def _claude_failure(args: list[str]) -> str | None:
    """Runs `args`, a `claude mcp` command, with the `claude` found on PATH, in this folder, where Claude Code keys this
    folder's local entry. Returns None when it succeeded, else why not: `claude` not found, or the command failed and
    what it said."""
    claude = shutil.which('claude')
    if not claude:
        return '`claude` not found'
    error = run_claude([claude, *args[1:]], HERE)
    return None if error is None else '`claude mcp %s` failed: %s' % (args[2], error)


class Registration(NamedTuple):
    """What step 3 did, as its last line reads it."""

    said: str  # what step 3 prints
    registered: bool  # whether the server is registered where the answer puts it
    still: str | None = None  # where an entry of ours stays against the answer, else None


def _anothers(entry: dict[str, Json], scope: Scope) -> str:
    """What step 3 says of another server's entry of this name, left as it is: what it runs, and how to replace it. The
    user chose "Name it and how to replace" (2026-12-05)."""
    where, there, run = (
        ('this folder', 'here', 'run in this folder') if scope == 'local' else ('every folder', 'there', 'run')
    )
    return (
        'Not registered in %s: Claude Code has another "%s" %s, which runs:\n'
        '      %s\n'
        '      It was left as it is. To put this server %s instead, %s\n'
        '      `%s`, then this installer again.'
        % (where, SERVER_NAME, there, _what_it_runs(entry), there, run, terminal_command(remove_args(scope)))
    )


def _register_here(py: str, server: str) -> tuple[str, bool]:
    """Registers the server in this folder (Claude Code's local scope) with `claude mcp add`, run here. Returns what
    step 3 says of this folder and of other folders, and whether the server is registered here now. An entry of this
    name here is left as it is: ours, as after a pull, or someone else's."""
    args = register_args(py, server)
    elsewhere = 'To use it in another folder, run there:\n      ' + terminal_command(args)
    entry = _here_entry()
    if _points_here(entry):
        return 'Already registered in this folder.\n      ' + elsewhere, True
    if entry:
        return _anothers(entry, 'local') + '\n      ' + elsewhere, False
    why = _claude_failure(args)
    if why is not None:
        return (
            'Not registered in this folder: %s.\n      To use it in this folder, or another, run there:\n      %s'
            % (why, terminal_command(args))
        ), False
    return 'Registered in this folder (`claude mcp add --scope local`).\n      ' + elsewhere, True


def folder_only(py: str, server: str) -> Registration:
    """Registers the server in this folder (_register_here). Once it is registered here, takes it out of every folder
    when it is there, with `claude mcp remove`. Returns what step 3 says, how to use the server in other folders
    included. When `claude` is missing or fails, the text says why and gives the command. Someone else's entry is never
    removed."""
    here, registered = _register_here(py, server)
    opening, still = 'This folder only, not every folder.', ''
    # the user chose "Really switch" (2026-12-05; REVIEW.md INS-63), then "Only once registered here" (2026-12-05)
    if _ours_in_every_folder():
        why = (
            _claude_failure(remove_args('user')) if registered else "left there, as it isn't registered in this folder"
        )
        if why is None:
            opening = 'This folder only: removed from every folder.'
        else:  # it doesn't open with "not every folder" (REVIEW.md INS-61)
            opening = 'This folder only.'
            still = '\n      It is still registered in every folder: %s. To remove it from there, run:\n      %s' % (
                why,
                terminal_command(remove_args('user')),
            )
    return Registration(opening + '\n      ' + here + still, registered, 'every folder' if still else None)


def _what_it_runs(entry: dict[str, Json]) -> str:
    """The command an MCP server's entry runs, quoted for the user's terminal, or its URL's scheme and host (with its
    port). The command's arguments are shown as they are. Never the rest of the URL, nor the entry's env or headers,
    which may hold a key (REVIEW.md INS-64, INS-66)."""
    command, args = entry.get('command'), entry.get('args')
    if isinstance(command, str):
        return terminal_command([command, *(str(a) for a in args)] if isinstance(args, list) else [command])
    url = entry.get('url')
    if not isinstance(url, str):
        return 'something with no command or URL'
    try:
        parts = urlsplit(url)
    except ValueError:  # such as an unclosed [ of an IPv6 host
        return 'a URL that is not well formed'
    return urlunsplit((parts.scheme, parts.netloc.rpartition('@')[2], '', '', ''))


def _not_in_every_folder(said: str) -> Registration:
    """What step 3 says when the every-folder answer registered nothing: `said`, then that this server stays registered
    in this folder when it is (REVIEW.md INS-67). The last line is the one the user chose for this case (option B)."""
    if _ours_in_this_folder():
        said += "\n      It is still registered in this folder: left there, as it isn't registered in every folder."
    return Registration(said, False)


def register_every_folder(py: str, server: str) -> Registration:
    """Registers the server in every folder (Claude Code's user scope) with `claude mcp add`, then takes this folder's
    local entry of ours out, with `claude mcp remove`. Returns what step 3 says. Once ours is in every folder, that
    includes the other folders' entries of ours (_other_folders). An entry of this name in every folder is left as it
    is: ours, as after a pull or a new venv, or someone else's. Without `claude`, or when it fails, the text gives the
    command to run by hand."""
    entry = _user_entry()
    if _points_here(entry):
        said = 'Already registered in every folder.'
    elif entry:
        return _not_in_every_folder(_anothers(entry, 'user'))
    else:
        args = register_args(py, server, 'user')
        why = _claude_failure(args)
        if why is not None:
            return _not_in_every_folder(
                '%s\n      To register it in every folder, run:\n      %s' % (why, terminal_command(args))
            )
        said = 'Registered in every folder (`claude mcp add --scope user`).'
    # one registration of ours stays, every folder's: the user chose "Remove the local one" (2026-12-05)
    still = None
    if _ours_in_this_folder():
        why = _claude_failure(remove_args('local'))
        if why is None:
            said += '\n      Removed its separate entry in this folder (`claude mcp remove %s -s local`).' % SERVER_NAME
        else:
            said += (
                '\n      It is still registered in this folder too: %s. To remove that entry, run in this folder:' % why
            )
            said += '\n      ' + terminal_command(remove_args('local'))
            still = 'this folder too'
    return Registration(said + _other_folders(), True, still)


# what the installer and uninstall.py say of a local entry whose folder no longer exists (REVIEW.md INS-60)
FOLDER_GONE = 'that folder no longer exists, so its entry does nothing'


def _other_folders() -> str:
    """What step 3 of the every-folder answer says, once ours is in every folder, of the other folders whose local scope
    holds an entry of ours: each left as it is, with the command that removes it there, or that the folder no longer
    exists (FOLDER_GONE). Empty when there is none. The user chose "List them" (2026-12-06)."""
    found, _notes = find_registrations()
    folders = [folder for _scope, folder in found if folder is not None and not _is_here(folder)]
    if not folders:
        return ''
    remove = terminal_command(remove_args('local'))
    said = '\n      Its separate entries in other folders were left as they are:'
    for folder in folders:
        if os.path.isdir(folder):
            said += (
                '\n      - %s: its entry runs this server too, and keeps working. To remove it, run in that folder:'
                '\n        %s' % (folder, remove)
            )
        else:
            said += '\n      - %s: %s.' % (folder, FOLDER_GONE)
    return said


def _plugin_name(info: IO[str]) -> str | None:
    """The name an open pluginInfo.json gives, None without one. ValueError when it isn't JSON, or isn't a JSON object
    (REVIEW.md SRV-173), so that the callers take it as they take a file that isn't JSON."""
    parsed: Json = json.load(info)
    if not isinstance(parsed, dict):
        raise ValueError('pluginInfo.json holds no JSON object')
    name = parsed.get('name')
    return name if isinstance(name, str) else None


def is_our_plugin(folder: str) -> bool:
    """True when an installed plugin folder is this project's: its pluginInfo.json names the same
    plugin as the repo's (the installer and the uninstaller both decide by this)."""
    try:
        with (
            open(os.path.join(folder, 'pluginInfo.json'), encoding='utf-8') as f,
            open(os.path.join(PLUGIN_DIR, 'pluginInfo.json'), encoding='utf-8') as g,
        ):
            return _plugin_name(f) == _plugin_name(g)
    except (OSError, ValueError):
        return False


def _plugin_files(root: str) -> dict[str, bytes]:
    """Every file under `root` but those NOT_COPIED names, which install_plugin doesn't copy: {relative path: bytes}."""
    found: dict[str, bytes] = {}
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in NOT_COPIED]
        for name in files:
            if name in NOT_COPIED:
                continue
            with open(os.path.join(folder, name), 'rb') as f:
                found[os.path.relpath(os.path.join(folder, name), root)] = f.read()
    return found


def install_plugin(src: str, dst: str) -> Literal['installed', 'updated', 'unchanged']:
    """Copy the plugin to dst, replacing this project's earlier copy (a fresh copy drops files an
    older version had). Copied beside it first and swapped in, so a failing copy leaves the
    installed plugin as it was; a folder of the same name that isn't ours is refused. Returns
    'installed' (none was there), 'updated' (another version was) or 'unchanged' (dst held the same
    files, so nothing was copied). A copy of ours that an earlier run left beside it (`.new`, `.old`)
    is removed first, with a line saying so."""
    there = os.path.isdir(dst)
    if there and not is_our_plugin(dst):
        sys.exit(
            "%s exists but is not this project's plugin (its pluginInfo.json differs); move it "
            'away and run the installer again' % dst
        )
    new, old = dst + '.new', dst + '.old'
    for leftover in (new, old):
        if os.path.isdir(leftover):
            if not is_our_plugin(leftover):
                sys.exit(
                    "%s exists but is not this project's (or is a partly deleted copy); move it away "
                    'and run the installer again' % leftover
                )
            shutil.rmtree(leftover)
            # an earlier run may have said to delete it by hand (REVIEW.md INS-70)
            print('Removed %s, a copy of the plugin that an earlier run left.' % leftover)
    if there and _plugin_files(src) == _plugin_files(dst):
        return 'unchanged'
    try:
        shutil.copytree(src, new, ignore=shutil.ignore_patterns(*NOT_COPIED))
    except BaseException:
        shutil.rmtree(new, ignore_errors=True)
        raise
    moved = False
    try:
        if there:
            os.rename(dst, old)
            moved = True
        os.rename(new, dst)
    except BaseException:
        # roll back, so a failed swap (Windows: a handle open in the folder) leaves the installed
        # plugin where it was and no second copy beside it (REVIEW.md INS-16, INS-19)
        try:
            if moved and not os.path.isdir(dst):
                os.rename(old, dst)
        except OSError:
            print('Note: the previous plugin is in %s; rename it back to %s by hand' % (old, dst))
        finally:
            shutil.rmtree(new, ignore_errors=True)
        raise
    shutil.rmtree(old, ignore_errors=True)
    if os.path.isdir(old):
        print('Note: could not remove %s (the previous plugin); delete it by hand' % old)
    return 'updated' if there else 'installed'


def is_old_plugin(folder: str) -> bool:
    """True if <folder> is this project's plugin from before the rename (its pluginInfo.json name)."""
    try:
        with open(os.path.join(folder, 'pluginInfo.json'), encoding='utf-8') as f:
            return _plugin_name(f) == OLD_PLUGIN_NAME
    except (OSError, ValueError):
        return False


def remove_old_plugin(plugins_dir: str) -> None:
    """Delete <plugins_dir>/sd_bridge and the old token, but only if that folder is this
    project's plugin; anything else called sd_bridge is left alone."""
    old = os.path.join(plugins_dir, OLD_PLUGIN)
    if not os.path.isdir(old):
        return
    if not is_old_plugin(old):
        print("      Note: %s exists but is not this project's old plugin; left as it is." % old)
        return
    shutil.rmtree(old)
    print('      Removed the old plugin (renamed to %s): %s' % (PLUGIN, old))
    if os.path.exists(OLD_TOKEN):
        os.remove(OLD_TOKEN)
        print('      Removed its old token file: %s' % OLD_TOKEN)


Answer = Literal['folder', 'every-folder']  # where Claude Code gets the server: the question's answer, or --scope
ANSWERS: dict[Answer, str] = {'every-folder': 'every folder', 'folder': 'this folder only'}


def default_answer() -> Answer:
    """The answer Enter gives, and a run without a terminal or --scope: every folder, unless this server is registered
    in this folder only. The user chose "Every folder, unless this folder only" (2026-12-05), so that an agent's run (a
    plugin deploy, a new venv) keeps the user's setup."""
    # every folder without a terminal too, the user's choice (2026-12-05: "in that case should be global/user ...
    # nobody installed this mcp enywhere so far"), but for a server registered only here
    return 'folder' if _ours_in_this_folder() and not _ours_in_every_folder() else 'every-folder'


def ask_where(default: Answer) -> Answer:
    """Asks on the terminal where Claude Code gets the server: every folder first, as the user chose ("make the
    global/user install first option", 2026-12-05). An empty answer is `default`, which the question names, with why.
    An answer other than 1 or 2 is asked again."""
    every, folder = '1. Every folder', '2. This folder only'
    if default == 'folder':
        folder += ' (the default, as it is registered only in this folder now)'
    elif _ours_in_every_folder():  # which 2 undoes
        every += ' (the default, as it is registered there now)'
        folder += ', removing it from every folder once registered here'
    else:
        every += ' (the default)'
    print(
        'Claude Code can get the server in every folder, or in this folder only:\n'
        '  %s: every Claude Code session starts it (claude mcp add --scope user).\n'
        "  %s: sessions in other folders don't start it or spend context on it." % (every, folder)
    )
    number = '2' if default == 'folder' else '1'
    while True:
        answer = input('Your answer, 1 or 2 [%s]: ' % number).strip() or number
        if answer in ('1', '2'):
            return 'every-folder' if answer == '1' else 'folder'


class _Args(Protocol):
    """The command line, as main's parser reads it."""

    plugins_dir: str
    skills_dir: str
    no_skill: bool
    scope: Answer | None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--plugins-dir', default=default_plugins_dir())
    ap.add_argument(
        '--skills-dir', default=default_skills_dir(), help='Claude Code user skills folder (default: ~/.claude/skills)'
    )
    ap.add_argument('--no-skill', action='store_true', help="don't add the Claude Code skill")
    ap.add_argument(
        '--scope',
        choices=list(ANSWERS),
        help='where Claude Code gets the server: every folder, or this folder only (default: asked on a terminal, '
        'else every folder, unless this server is registered in this folder only)',
    )
    args: _Args = ap.parse_args()
    uv = find_uv()  # before anything is asked or installed
    # where Claude Code gets the server, asked first so that the steps after it run unattended (ROADMAP item 5)
    if args.scope is None:
        default = default_answer()
        answer: Answer = ask_where(default) if sys.stdin.isatty() else default
    else:
        answer = args.scope

    # 1. Designer plugin
    src = PLUGIN_DIR
    dst = os.path.join(args.plugins_dir, PLUGIN)
    os.makedirs(args.plugins_dir, exist_ok=True)
    plugin = install_plugin(src, dst)
    step1 = {
        'installed': 'Plugin installed to %s',
        'updated': 'Plugin updated in %s',
        'unchanged': 'Plugin unchanged: %s holds the same files already.',
    }
    print('[1/4] ' + step1[plugin] % dst)
    remove_old_plugin(args.plugins_dir)

    # 2. Virtual environment for the MCP server
    venv = venv_dir()
    py = venv_python(venv)
    before = venv_version(py)
    there = os.path.isdir(venv)
    remade = ''
    if not usable(before):
        # also a venv whose Python was removed or upgraded: its python is a dead link (or, on Windows, points at a
        # missing home; REVIEW.md INS-23), and a venv another Python made. --clear replaces it: without it, uv refuses
        # to make a venv where one is
        subprocess.check_call([uv, 'venv', '-q', '--python', PYTHON, '--clear', venv], cwd=HERE)
        if there:  # it lost what it held, the tests' packages too (REVIEW.md INS-43, INS-45)
            dev = os.path.join(HERE, 'mcp_server', 'requirements-dev.txt')
            remade = ', made again: the one there %s. For the tests: %s' % (
                'ran %s' % before if before else "didn't start",
                terminal_command(['uv', 'pip', 'install', '--python', venv, '-r', dev]),
            )
    # a venv uv makes holds no pip: uv installs into it. Both uv calls run in this folder, not the one the installer was
    # started in, whose uv settings (a pyproject.toml's [tool.uv], a uv.toml) would apply: an exclude-newer there found
    # no mcp (REVIEW.md INS-85)
    subprocess.check_call(
        [uv, 'pip', 'install', '-q', '--python', venv, '-r', os.path.join(HERE, 'mcp_server', 'requirements.txt')],
        cwd=HERE,
    )
    # which Python the server runs on (the 3.13 uv chose, when it made the venv). "created" where no venv was, "ready"
    # for one kept or made again (REVIEW.md INS-70)
    print(
        '[2/4] MCP server environment %s (%s%s): %s'
        % ('ready' if there else 'created', venv_version(py) or 'Python version unknown', remade, venv)
    )

    # 3. Registration, as the user answered: this folder only (Claude Code's local scope, here), other folders opting in
    # one by one; or every folder (its user scope)
    server = server_py()
    step3 = register_every_folder if answer == 'every-folder' else folder_only
    registration = step3(py, server)
    print('[3/4] ' + registration.said)

    # 4. The skill: lets sessions in other folders know about the server (and how to register it)
    folder = os.path.join(args.skills_dir, SERVER_NAME)
    path = os.path.join(folder, 'SKILL.md')
    if args.no_skill:
        earlier = ' The one an earlier run added stays: %s' % path if is_our_skill(folder) else ''
        print('[4/4] Skill not added (--no-skill).' + earlier)
    else:
        skill = install_skill(args.skills_dir, py, server)
        if skill == 'unchanged':
            print('[4/4] Claude Code skill unchanged: %s holds the same text already.' % path)
        elif skill:
            print(
                '[4/4] Claude Code skill %s: %s\n'
                '      Sessions in a folder without the server now know it exists and offer to enable it.'
                % (skill, path)
            )
        else:
            print('[4/4] Skill not added: %s exists and was not written by this installer.' % folder)
    # The exit status is 0 in every case: the plugin and the venv are installed. A registration that failed shows in
    # step 3 and in this line, not in the exit status (the user's choice, 2026-12-05)
    print('\n' + _last_line(answer, registration, plugin != 'unchanged'))


def _last_line(answer: Answer, registration: Registration, new_plugin: bool) -> str:
    """The installer's last line: the answer when step 3 did what it asked, else what it didn't do; then what to
    restart. Designer, which loaded the plugin, needs a restart only for a new one (the user, 2026-12-05). Claude Code
    needs one only when the server is registered where the answer puts it: the user chose this line for every folder,
    without "restart Claude Code" (2026-12-05)."""
    designer = 'Restart Substance Designer so it loads the plugin'
    if registration.registered:
        restart = designer + ', then restart Claude Code.' if new_plugin else 'Restart Claude Code.'
    else:
        restart = designer + '.' if new_plugin else ''
    where = 'every folder' if answer == 'every-folder' else 'this folder'
    short = [] if registration.registered else ['not registered in ' + where]
    if registration.still:
        short.append('still registered in ' + registration.still)
    if not short:
        return 'Done (answer: %s). %s' % (ANSWERS[answer], restart)
    return ('Done, but %s: see step 3 above. %s' % (', and '.join(short), restart)).rstrip()


if __name__ == '__main__':
    main()
