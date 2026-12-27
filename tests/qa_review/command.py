"""The command itself: its options, what it refuses, and one time of asking (__main__.py's docstring says what it is for)."""

import argparse
import shutil
import signal
import sys
import tempfile
import time
from pathlib import Path
from typing import NamedTuple

from claude_code import session
from claude_code.session import Claude, Server
from project_constants import ROOT
from qa_review import materials, report
from qa_review.designer import GONE, drive, emptied, ended, opened, ready, said_to_stay
from qa_review.events import lost, read
from test_all_tools.alone import close, scratch_root
from test_all_tools.common import PORT

RESULTS = Path(ROOT, 'temp', 'qa_review')  # each command's folder is in here, unless it names one. git ignores it
SERVER = 'substance-designer'  # the server's name in a user's Claude Code (install.py)
FOLDER_STARTS = 'designer_'  # the name of each time's folder, which the fresh Claude sees


class Question(NamedTuple):
    material: Path
    messages: list[str]
    port: int
    model: str | None  # as `claude --model` takes it, or None for Claude Code's default
    budget: float  # US dollars, for each session


def main() -> None:
    parser = argparse.ArgumentParser(
        prog='tests/qa_review',
        description="Asks a fresh Claude a user's question about a material open in a hidden Designer, and prints what it "
        'answered, did, cost and changed. Each time is a session on your Claude plan.',
    )
    parser.add_argument('material', nargs='?', type=Path, help='the .sbs file. It is only read: a copy is opened')
    parser.add_argument('question', nargs='?', help="the user's first message")
    parser.add_argument(
        '--then',
        action='append',
        default=[],
        metavar='MESSAGE',
        help='a further message, sent once the one before is answered. Give it again for another',
    )
    parser.add_argument(
        '--times', type=int, default=1, help='how many fresh sessions are asked, each on a new copy (default: 1)'
    )
    parser.add_argument('--port', type=int, default=PORT, help="the Designer's bridge port (default: %(default)s)")
    parser.add_argument(
        '--results',
        type=Path,
        metavar='FOLDER',
        help='where the transcripts go, which can hold your e-mail address, and the material each time a change was found '
        '(default: a new folder in %s)' % RESULTS,
    )
    parser.add_argument('--model', help="the model, as `claude --model` takes it (default: Claude Code's own)")
    parser.add_argument(
        '--budget', type=float, default=4, metavar='DOLLARS', help='the most a session may cost (default: 4)'
    )
    parser.add_argument(
        '--build', type=Path, metavar='FOLDER', help='build the materials of questions.toml in FOLDER, and ask nothing'
    )
    parser.add_argument(
        '--close',
        action='store_true',
        help='end the Designer on the port, at the end or alone: what is unsaved in it is lost',
    )
    options = parser.parse_args()
    if sys.platform != 'darwin':
        # launch_designer records none elsewhere
        sys.exit("This runs on macOS only: elsewhere, the Designer that it starts would count as the user's.")
    port: int = options.port
    times: int = options.times
    if not 1024 <= port <= 65535:
        parser.error('--port takes a number from 1024 to 65535')
    if times < 1:
        parser.error('--times takes 1 or more')
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))  # stopped so, it cleans up as after Ctrl+C
    with said_to_stay(port):
        if options.build is not None:
            if options.material is not None or options.close:
                parser.error('--build goes alone, or with --port')
            build(options.build.resolve(), port)
            sys.exit(0)
        if options.material is None and options.close:
            sys.exit(close(port=port))
        if options.question is None:
            parser.error('give the material and the question')
        question = Question(
            options.material.resolve(), [options.question, *options.then], port, options.model, options.budget
        )
        results: Path = options.results or RESULTS / time.strftime('%Y-%m-%d_%H-%M-%S')
        transcripts = [results.resolve() / ('%d.jsonl' % number) for number in range(1, times + 1)]
        if refused := refusal(question.material, transcripts):
            sys.exit(refused + ' Nothing was asked.')
        sys.exit(0 if ask(question, transcripts, options.close) else 1)


def ask(question: Question, transcripts: list[Path], closes: bool) -> bool:
    """Asks a fresh session for each of `transcripts`, then ends the Designer if `closes`. Whether each gave its
    answers."""
    port = question.port
    claude = session.found()
    answered = []
    in_use = False  # whether --close may end the Designer: one with packages open may be another agent's work
    try:
        for number, transcript in enumerate(transcripts, 1):
            in_use = False
            drive(port, lambda c: ready(c, port))
            in_use = True
            print('\n=== %d of %d. Its transcript: %s' % (number, len(transcripts), transcript), flush=True)
            answered.append(once(claude, question, transcript))
    finally:
        if closes and in_use:
            close(port=port)
    return all(answered)


def build(folder: Path, port: int) -> None:
    """Builds the materials of questions.toml in `folder`, in the Designer on the port, and prints where each one is."""
    files = [folder / name for name in materials.NAMES]
    if taken := [path for path in files if path.exists()]:
        sys.exit('%s is there already: give another folder. Nothing was built.' % taken[0])
    drive(port, lambda c: ready(c, port))
    folder.mkdir(parents=True, exist_ok=True)
    try:
        warned = drive(port, lambda c: materials.build(c, folder))
    finally:
        drive(port, emptied)
    for path in files:
        print('Built %s' % path)
    for warning in warned:
        print('%s: %s' % (materials.EXAMPLE.name, warning))


def refusal(material: Path, transcripts: list[Path]) -> str:
    """Why the question can't be asked, or ''."""
    if not material.is_file():
        return 'There is no file %s.' % material
    if material.suffix.lower() != '.sbs':
        return "%s isn't a .sbs file, which a material is." % material
    if taken := [path for one in transcripts for path in (one, _kept_in(one)) if path.exists()]:
        return '%s is there already, of an earlier run: give another folder with --results.' % taken[0]
    return ''


def copied(material: Path, folder: Path) -> Path:
    """The copy of `material` in `folder`, which this makes, with its images and the packages it uses: the folders
    `<name>.resources` and `dependencies` beside it, if there."""
    folder.mkdir()
    for beside in (material.with_suffix('.resources'), material.with_name('dependencies')):
        if beside.is_dir():
            shutil.copytree(beside, folder / beside.name)
    return Path(shutil.copy(material, folder))


def _kept_in(transcript: Path) -> Path:
    """The folder for the material as the fresh Claude left it, beside the transcript of its session."""
    return transcript.with_suffix('')


def once(claude: Claude, question: Question, transcript: Path) -> bool:
    """Asks a fresh session once, on a new copy, in the Designer that is ready on the port, and prints what came of it.
    Whether it gave its answers."""
    port = question.port
    transcript.parent.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix=FOLDER_STARTS)).resolve()
    try:
        copy = copied(question.material, folder / 'materials')
        was = drive(port, lambda c: opened(c, copy))
        report.say('\n'.join(['The graph in the editor: ' + was.graphs[0], *was.warnings]))
        # the snapshots go with the copy, not among the user's
        server = Server(SERVER, {'SD_BRIDGE_PORT': str(port), 'SD_SNAPSHOT_DIR': str(folder / 'snapshots')})
        began = time.monotonic()
        more = {'CLAUDE_CODE_DISABLE_AUTO_MEMORY': '1'}
        talked = session.talk(claude, server, _flags(question), folder, question.messages, more, transcript)
        seconds = time.monotonic() - began
        asked = read(transcript, len(question.messages), folder / 'errors.txt')
        came = drive(port, lambda c: ended(c, was))
        kept = 'not kept, ' + came.unkept
        if not came.unkept:
            # with its images and dependencies, but without Designer's own backups
            shutil.copytree(copy.parent, _kept_in(transcript), ignore=shutil.ignore_patterns('.autosave'))
            kept = str(_kept_in(transcript) / copy.name)
        if came.lacks:
            kept += '\nWhat it may lack: ' + '; '.join(came.lacks)
        changed = came.changed
        if changed is None:
            asked, changed = lost(asked, GONE), 'not known, as ' + GONE
        cost = sum(talked.costs.values()) if talked.costs else None
        report.say(report.shown(question.messages, asked, cost, seconds, changed, kept))
        return not asked.failure
    finally:
        try:
            drive(port, emptied)
        finally:
            for left in (folder, Path(scratch_root(port), 'snapshots')):  # `opened` takes one
                shutil.rmtree(left, ignore_errors=True)


def _flags(question: Question) -> list[str]:
    """What this session's `claude` gets beside session.FLAGS: this server's tools and no other, but the one that finds
    them, and no transcript of its own in Claude Code's folders."""
    tools = 'mcp__%s' % SERVER
    return [
        '--tools=ToolSearch',
        '--no-session-persistence',
        '--max-budget-usd=%s' % question.budget,
        *(['--model', question.model] if question.model else []),
        '--allowedTools',
        tools,
        '--disallowedTools',
        *('%s__%s' % (tools, tool) for tool in ('launch_designer', 'quit_designer')),
    ]
