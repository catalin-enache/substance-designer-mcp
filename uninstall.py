"""
Uninstaller: undoes what install.py set up (macOS and Windows).

    uv run --python 3.13 uninstall.py               # show what will be removed, ask, then remove it
    uv run --python 3.13 uninstall.py --dry-run     # only show what would be removed
    uv run --python 3.13 uninstall.py --yes         # don't ask
    uv run --python 3.13 uninstall.py --remove-snapshots   # also delete the graph snapshots (kept by default)

Removes: the Designer plugin and its token, the Claude Code skill, every folder's
`claude mcp add --scope local` registration of this server (and the user-scope one, for every
folder, which install.py adds when asked to), mcp_server/venv, and what launch_designer left
for the Designers it started: their records, their folders in /tmp and, on macOS, the copy it
keeps of Designer's preferences, put back first unless your own Designer ran since or it is over
6 hours old (both kept while a Designer runs).
Only things that are this project's are touched: a plugin, skill or registration with the same name
that points elsewhere is reported and left alone. This folder itself is left for you to delete.
"""

import sys

# This project's code runs only on Python 3.13, Designer's own version, and the Python that starts this file may be
# another: a stock Mac's python3 is 3.9. This check comes before any other import, and this file stays readable by 3.9,
# so that another Python refuses with a message instead of a traceback (DECISIONS.md, Project rules)
if sys.version_info[:2] != (3, 13):
    sys.exit(
        'Python 3.13 is required (found %s). Run the uninstaller with: uv run --python 3.13 uninstall.py'
        % sys.version.split()[0]
    )

import argparse
import contextlib
import json
import os
import re
import shutil
import stat
import subprocess
from collections.abc import Callable, Sequence
from typing import Protocol, cast

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import designer_preferences  # noqa: E402  (the copy launch_designer keeps of Designer's preferences)
import install  # noqa: E402  (shares paths, names and the skill marker with the installer)
import project_constants  # noqa: E402  (AGENT_RECORD_DIR, read when called)
from project_constants import (  # noqa: E402
    PLUGIN,
    TOKEN_FILE,
    Json,
    agent_designer_file,
    agent_designer_folders,
    agent_designer_ports,
)

VENV = install.venv_dir()


def snapshot_dir() -> str:
    # same default as SNAPSHOT_DIR in mcp_server/server_tools/snapshots.py (which needs the venv to import)
    return os.environ.get('SD_SNAPSHOT_DIR') or os.path.join(os.path.expanduser('~'), '.sd_mcp', 'snapshots')


is_our_plugin = install.is_our_plugin
# in install.py, which reads ~/.claude.json with the same code for its every-folder answer
find_registrations = install.find_registrations


def remove_registration(scope: install.Scope, folder: str | None, claude: str) -> str | None:
    """Through Claude Code's own CLI (it owns ~/.claude.json); a local entry is keyed by the
    folder Claude Code started in, so the command runs there. Returns an error text or None."""
    return install.run_claude([claude, *install.remove_args(scope)[1:]], folder)


# <folder>/<graph>/<YYYYmmdd-HHMMSS>[_n][-label].sbs, as mcp_server/server_tools/snapshots.py names them
# a snapshot, and the note of its package beside it (REVIEW.md SRV-34, INS-26)
SNAPSHOT_FILE = re.compile(r'^\d{8}-\d{6}(?:_\d+)?(?:-.*)?\.sbs(?:\.json)?$')


class Kept(str):
    """What an action returns when it did its part but something stays (not an error)."""


class Later(str):
    """A plan item's text when the item is kept for the user to deal with: a registration that `claude` isn't there to
    remove, or what a running Designer may still use. The text says why, and how to remove it. The closing lines name
    these again, and ask to delete this folder, which holds this script, only once nothing is left (REVIEW.md INS-56)."""


def _kept_while_in_use(what: str, in_use: str, where: str, name: str) -> Later:
    """An item kept because a Designer runs, or because that can't be told (folders_in_use's reason), with how to
    remove it. `name` names the item in the advice to delete it by hand."""
    if in_use == 'Designer runs':
        why, how = 'while Designer runs', 'quit every Designer, then run uninstall.py again'
    elif sys.platform == 'darwin':  # the listing failed, which a later run may not; it puts the copy back (INS-59)
        why, how = 'since %s' % in_use, 'once no Designer runs, run uninstall.py again'
    else:  # off macOS, another run can't tell either (REVIEW.md INS-58)
        why, how = 'since %s' % in_use, 'once no Designer runs, delete %s by hand' % name
    return Later('%s, kept %s: %s (to remove: %s)' % (what, why, where, how))


def remove_snapshots(folder: str) -> Kept | None:
    """Only the snapshot files the server wrote, then the folders they leave empty: the folder may
    be a shared one (SD_SNAPSHOT_DIR). Says so when the folder stays."""
    saved_over = []
    for graph in os.listdir(folder):
        sub = os.path.join(folder, graph)
        if not os.path.isdir(sub):
            continue
        for name in os.listdir(sub):
            path = os.path.join(sub, name)
            snapshot = path[: -len('.json')] if name.endswith('.json') else path
            if not SNAPSHOT_FILE.match(name):
                continue
            if changed_since(snapshot):  # saved over since: it holds the user's work (REVIEW.md SRV-47)
                if path == snapshot:
                    saved_over.append(snapshot)
                continue
            os.remove(path)
        if not os.listdir(sub):
            os.rmdir(sub)
    if saved_over:
        return Kept(
            'the snapshots were deleted, except %d saved over since they were taken (they may hold your '
            'work): %s' % (len(saved_over), ', '.join(sorted(saved_over)))
        )
    if os.listdir(folder):
        return Kept('the snapshots were deleted; folder kept, other files are in it')
    os.rmdir(folder)
    return None


def changed_since(snapshot: str) -> bool:
    """Whether a snapshot's file no longer matches the size and time its note recorded when it was
    written (the server's _changed_since): opened in Designer and saved in place."""
    try:
        with open(snapshot + '.json', encoding='utf-8') as f:
            note: Json = json.load(f)  # checked below
        st = os.stat(snapshot)
    except (OSError, ValueError):
        return False
    if not isinstance(note, dict) or 'size' not in note or 'mtime_ns' not in note:
        return False
    return bool(note['size'] != st.st_size or note['mtime_ns'] != st.st_mtime_ns)


# an uninstall step: returns None when done, or an error text (Kept: done, but something stays)
Action = Callable[[], str | None]


def folders_in_use() -> str | None:
    """Why the folders launch_designer made must be kept now, or None when they can go: a Designer runs (found as the
    server finds it), or that can't be told: pgrep failing or missing, or not macOS, where the pattern was made and
    tried (REVIEW.md INS-27). On Windows launch_designer makes no folders."""
    if sys.platform == 'win32':
        return None
    if sys.platform != 'darwin':
        return "Designer's processes can't be told apart here (only tried on macOS)"
    try:
        done = subprocess.run(['pgrep', '-f', project_constants.DESIGNER_PROCESS], capture_output=True, text=True)
    except OSError as e:
        return "Designer's processes couldn't be listed (%s)" % e
    if done.returncode == 0:
        return 'Designer runs'
    if done.returncode == 1:  # nothing found
        return None
    return "Designer's processes couldn't be listed (pgrep exit code %d: %s)" % (done.returncode, done.stderr.strip())


def put_back_preferences() -> str | None:
    """Designer's preferences put back from the copy launch_designer kept, unless the user's Designer ran since or it
    is over LEFTOVER_HOURS old (designer_preferences.py), then the files beside it removed. The error text while the
    copy is kept: why it couldn't be put back, or what folders_in_use() saw (a Designer runs, or Designer's processes
    couldn't be listed). One that isn't a plist of keys is removed, and said."""
    seen: list[str] = []

    def running() -> bool:
        in_use = folders_in_use()
        if in_use is not None:
            seen.append(in_use)
        return in_use is not None

    said = designer_preferences.put_back(running, ended=False)
    if os.path.exists(designer_preferences.saved_file()):
        # the check's own words: it is True when the listing fails too (REVIEW.md INS-36)
        why = seen[-1] if seen else 'Designer runs'
        return said or ('a Designer runs' if why == 'Designer runs' else why)
    for leftover in _beside_the_copy().values():
        with contextlib.suppress(OSError):  # the copy is gone: these hold nothing of the user's work
            os.remove(leftover)
    return Kept(said) if said else None


def _beside_the_copy() -> dict[str, str]:
    """{what: path} of what launch_designer leaves beside the copy of Designer's preferences, if there: its lock, and a
    save of it cut short (REVIEW.md INS-35)."""
    paths = {'lock': designer_preferences.lock_file(), 'a save cut short': designer_preferences.saved_file() + '.new'}
    return {name: path for name, path in paths.items() if os.path.exists(path)}


def _remove_all(paths: list[str]) -> None:
    for path in paths:
        with contextlib.suppress(FileNotFoundError):
            os.remove(path)


def _preferences_items() -> list[tuple[str, Action | None]]:
    """The copy of Designer's preferences launch_designer keeps while agents' Designers run, put back first unless the
    user's Designer ran since or it is over LEFTOVER_HOURS old, with its lock and a save of it cut short (macOS); kept
    while a Designer runs, which writes the file again as it quits, and whose launch may hold the lock."""
    copy, beside = designer_preferences.saved_file(), _beside_the_copy()
    if sys.platform != 'darwin' or not (os.path.exists(copy) or beside):
        return []
    in_use = folders_in_use()
    what = "the copy of Designer's preferences launch_designer saved"
    if not os.path.exists(copy):
        listed, files = '%s of %s' % (' and '.join(beside), what), list(beside.values())
        if in_use:
            return [(_kept_while_in_use(listed, in_use, ', '.join(files), 'these files'), None)]
        return [('%s: %s' % (listed, ', '.join(files)), cast(Action, lambda: _remove_all(files)))]
    if in_use:
        return [(_kept_while_in_use(what, in_use, copy, 'the copy'), None)]
    first = 'put back first unless your own Designer ran since or it is over %d hours old' % (
        designer_preferences.LEFTOVER_HOURS
    )
    return [('%s, %s: %s' % (what, first, copy), put_back_preferences)]


def _is_the_venv(folder: str) -> bool:
    """Whether `folder` is mcp_server/venv, as the system compares paths."""
    return bool(folder) and os.path.normcase(os.path.realpath(folder)) == os.path.normcase(os.path.realpath(VENV))


def _print_list(heading: str, texts: Sequence[str]) -> None:
    """The heading, then each text as an item of a list."""
    print(heading)
    for text in texts:
        print('  - ' + text)


class _Args(Protocol):
    """The command line, as main's parser reads it."""

    plugins_dir: str
    skills_dir: str
    dry_run: bool
    yes: bool
    remove_snapshots: bool


def plan(args: _Args) -> list[tuple[str, Action | None]]:
    """[(description, action or None)]; an action of None is only reported. An action returns
    None when done, or an error text."""
    items: list[tuple[str, Action | None]] = []
    plugin = os.path.join(args.plugins_dir, PLUGIN)
    if os.path.isdir(plugin):
        if is_our_plugin(plugin):
            items.append(('Designer plugin: %s' % plugin, lambda: shutil.rmtree(plugin)))
        else:
            items.append(("%s is not this project's plugin; left as it is" % plugin, None))
    for suffix in ('.new', '.old'):  # left by an interrupted install (REVIEW.md INS-16)
        leftover = plugin + suffix
        if os.path.isdir(leftover):
            if is_our_plugin(leftover):
                items.append(('leftover plugin copy: %s' % leftover, cast(Action, lambda f=leftover: shutil.rmtree(f))))
            else:  # not ours, or a partly deleted copy (REVIEW.md INS-20)
                items.append(
                    ("%s is not this project's plugin (or a partly deleted copy); left as it is" % leftover, None)
                )
    old = os.path.join(args.plugins_dir, install.OLD_PLUGIN)
    if os.path.isdir(old):
        if install.is_old_plugin(old):
            items.append(('old plugin (before the rename): %s' % old, lambda: shutil.rmtree(old)))
        else:
            items.append(("%s is not this project's old plugin; left as it is" % old, None))
    for token in (TOKEN_FILE, install.OLD_TOKEN):
        if os.path.exists(token):
            items.append(('bridge token: %s' % token, cast(Action, lambda t=token: os.remove(t))))
    # one per bridge port, and the single one of earlier versions
    records = [agent_designer_file(port) for port in agent_designer_ports()]
    records.append(os.path.join(project_constants.AGENT_RECORD_DIR, '.%s_agent_designer.json' % PLUGIN))
    for record in records:
        if os.path.exists(record):
            items.append(
                (
                    'record of a Designer an agent started: %s' % record,
                    cast(Action, lambda r=record: os.remove(r) if os.path.exists(r) else None),
                )
            )
    # the folders launch_designer made for Designers it started: their homes (settings, logs, crash dumps)
    agent_folders: list[str] = []
    for agent_folder in agent_designer_folders():
        info = os.lstat(agent_folder)
        if stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid():
            agent_folders.append(agent_folder)
        else:  # a link, or not this user's: not one launch_designer made
            items.append(('%s is not a folder launch_designer made; left as it is' % agent_folder, None))
    items += _preferences_items()
    in_use = folders_in_use() if agent_folders else None  # one an agent started uses its folder as its home
    if in_use:
        items.append(
            (
                _kept_while_in_use(
                    'folders of Designers an agent started', in_use, ', '.join(agent_folders), 'the folders'
                ),
                None,
            )
        )
    else:
        for agent_folder in agent_folders:
            items.append(
                (
                    'folder of a Designer an agent started (its settings, log, crash dumps): %s' % agent_folder,
                    cast(Action, lambda f=agent_folder: shutil.rmtree(f)),
                )
            )
    skill = os.path.join(args.skills_dir, install.SERVER_NAME)
    if os.path.isdir(skill):
        if install.is_our_skill(skill):
            items.append(('Claude Code skill: %s' % skill, lambda: shutil.rmtree(skill)))
        else:
            items.append(('%s was not written by install.py; left as it is' % skill, None))

    found, notes = find_registrations()
    claude = shutil.which('claude')
    for scope, folder in found:
        where = 'user scope (every folder)' if scope == 'user' else folder
        if folder is not None and not os.path.isdir(folder):  # its entry does nothing (REVIEW.md INS-60)
            items.append(
                (
                    'MCP registration, %s: %s' % (folder, install.FOLDER_GONE),
                    None,
                )
            )
        elif claude:
            items.append(
                (
                    'MCP registration, %s' % where,
                    cast(Action, lambda scope=scope, folder=folder: remove_registration(scope, folder, claude)),
                )
            )
        else:
            items.append(
                (
                    Later(
                        'MCP registration, %s: `claude` not found; run%s: %s'
                        % (
                            where,
                            '' if folder is None else ' in %s' % folder,
                            install.terminal_command(install.remove_args(scope)),
                        )
                    ),
                    None,
                )
            )
    for note in notes:
        items.append(('%s; left as it is' % note, None))

    if os.path.isdir(VENV):
        items.append(('MCP server environment: %s' % VENV, lambda: shutil.rmtree(VENV)))
    snapshots = snapshot_dir()
    if os.path.isdir(snapshots):
        if args.remove_snapshots:
            items.append(('graph snapshots: %s' % snapshots, lambda: remove_snapshots(snapshots)))
        else:
            items.append(('graph snapshots kept (--remove-snapshots deletes them): %s' % snapshots, None))
    return items


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--plugins-dir', default=install.default_plugins_dir())
    ap.add_argument('--skills-dir', default=install.default_skills_dir())
    ap.add_argument('--dry-run', action='store_true', help='only show what would be removed')
    ap.add_argument('--yes', '-y', action='store_true', help="don't ask before removing")
    ap.add_argument('--remove-snapshots', action='store_true', help='also delete the graph snapshots')
    args: _Args = ap.parse_args()

    if _is_the_venv(sys.prefix):
        # its own files can't be deleted while it runs on Windows, and it removes them
        again = install.terminal_command(install.uninstall_args())
        # `uv run` takes an active venv's Python when it is a 3.13, as this one is (REVIEW.md INS-86): the command alone
        # would run it here again
        if _is_the_venv(os.environ.get('VIRTUAL_ENV', '')):
            advice = 'That venv is active, and uv runs the Python of an active venv. Run `deactivate`, then'
        else:
            advice = 'Run it with uv instead'
        print(
            "Note: this runs with the MCP server's own Python (mcp_server/venv), which it removes. %s: %s\n"
            % (advice, again)
        )
    items = plan(args)
    actions = [(text, act) for text, act in items if act]
    kept = [text for text, act in items if not act]
    later = [text for text in kept if isinstance(text, Later)]
    if not items:
        print('Nothing to remove: the plugin, token, skill, registrations and venv are already gone.')
        return
    if not actions:  # it ends on what was kept for later, if anything: why, and how to remove each
        if not later:
            print('Nothing to remove.')
        plain = [text for text in kept if not isinstance(text, Later)]
        if plain:
            _print_list('Not touched:', plain)
        if later:
            _print_list('\nNothing can be removed now. These were kept:', later)
        return
    _print_list('Will remove:', [text for text, _act in actions])
    if kept:
        _print_list('Not touched:', kept)
    if args.dry_run:
        print('Nothing removed (--dry-run).')
        return
    if not args.yes:
        # as the installer, it asks only on a terminal: in Claude Code's Bash, input() raised EOFError (REVIEW.md INS-94)
        if not sys.stdin.isatty():
            print(
                'Nothing removed: there is no terminal to ask on. To remove what is listed, run uninstall.py again '
                'with --yes.'
            )
            return
        if input('Proceed? [y/N] ').strip().lower() not in ('y', 'yes'):
            print('Nothing removed.')
            return
    removed: list[str] = []
    failed: list[str] = []  # each item not removed, with why
    for text, act in actions:
        try:
            error = act()
        except OSError as e:  # a locked or vanished file (Windows: a running server): go on
            error = str(e)
        if isinstance(error, Kept):
            print('Removed %s (%s)' % (text, error))
        elif error:
            failed.append('%s: %s' % (text, error))
            print('Could not remove ' + failed[-1])
            continue
        else:
            print('Removed ' + text)
        removed.append(text)
    print()
    if failed:
        _print_list('Some items were not removed (fix the cause, then run uninstall.py again):', failed)
    if later:
        _print_list('These were kept:' if failed else 'Done, but these were kept:', later)
    if not failed and not later:
        print('Done.')
    # Designer has the plugin loaded until it restarts, and Claude Code the server and the skill (REVIEW.md INS-57)
    designer = any(text.startswith(('Designer plugin:', 'old plugin')) for text in removed)
    claude_code = any(text.startswith(('MCP registration', 'Claude Code skill:')) for text in removed)
    if designer:  # Designer, or Claude Code, may not be open (REVIEW.md INS-61)
        print('If Substance Designer is open, restart it: it still has the plugin loaded.')
    if claude_code:
        print('If Claude Code is open, restart it.')
    if failed or later:
        print('Delete this folder once nothing is left to remove: %s' % HERE)
    else:
        print('To finish, delete this folder: %s' % HERE)


if __name__ == '__main__':
    main()
