"""
A suite that runs the real Claude Code on this server, to test what only the model and Claude Code decide: that the
agents of a session use the guide's codes without trouble, that no agent goes on without the guide, and that a session
asked for other work calls none of the server's tools (mcp_server/server_tools/guide_reading.py has the codes; their own
code is in the unit tests).

    mcp_server/venv/bin/python tests/claude_code [--only CHECK ...] [--model MODEL]

It runs only when the user asks, and is no part of the full suites or of the final check: it uses their Claude plan or
account. The live-check skill lists what can change its results (.claude/skills/live-check/SKILL.md, What can change
its result).

It needs `claude` on the PATH and logged in, and no Designer. Each check is a session of `claude -p` in a folder of its
own, with none of the user's settings (session.py), on a stand-in for Designer (stand_in.py). Its transcripts are judged
by one rule (transcripts.py), and each check adds what it is about (checks.py).

It prints a PASS, FAIL or SKIP line for each check, and a summary. A SKIP is a check whose calls the model didn't make,
or that couldn't be judged, twice: its line says which (README.md, The suite that runs Claude Code, says how to read
it). The exit code is 0 when every check passed, else 1. The sessions' folders are removed then, or kept and named if a
check didn't pass.

Nothing stays in Claude Code's own folders, but Claude Code adds the folder of the session with a /clear to the `projects`
of `~/.claude.json`. The suite doesn't touch that file, which holds the user's login."""

import argparse
import os
import shutil
import signal
import sys
import tempfile
import time
from functools import partial
from pathlib import Path

# `python tests/claude_code` puts this package's folder first, where its modules' names could shadow others: the folder
# that holds the package instead
sys.path.pop(0)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from claude_code import session
from claude_code.checks import CHECKS, run
from test_all_tools.common import results, skipped


def main() -> None:
    parser = argparse.ArgumentParser(
        prog='tests/claude_code', description="Tests the guide's codes with the real Claude Code."
    )
    parser.add_argument('--only', nargs='+', choices=CHECKS, metavar='CHECK', help='of ' + ', '.join(CHECKS))
    parser.add_argument('--model', default='sonnet', help='the model, as `claude --model` takes it (default: sonnet)')
    options = parser.parse_args()
    names: list[str] = options.only or [*CHECKS]
    model: str = options.model
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))  # stopped so, it cleans up as after Ctrl+C
    claude = session.found()
    print(
        "%d of %d checks, each a session of Claude Code (%s) on your own login. A whole run takes about 2 US dollars' worth "
        'of Sonnet, and 5 minutes.' % (len(names), len(CHECKS), model),
        flush=True,
    )
    folder = Path(tempfile.mkdtemp(prefix='sd_claude_code_')).resolve()
    began, cost, passed = time.monotonic(), 0.0, False
    try:
        for name in names:
            cost += run(name, folder, partial(session.converse, claude, model))
            sys.stdout.flush()  # each check's line as it comes, in a file too
        failed = [name for name, oks in results.items() if not all(oks)]
        passed = not failed and not skipped
        print(
            '\nchecks passed: %d/%d; failed: %s; skipped: %s; %.2f US dollars, %.1f minutes'
            % (
                len(names) - len(failed) - len(skipped),
                len(names),
                ', '.join(failed) or 'none',
                ', '.join(name for name, _ in skipped) or 'none',
                cost,
                (time.monotonic() - began) / 60,
            )
        )
    finally:
        if passed:
            shutil.rmtree(folder, ignore_errors=True)
        else:
            print("the sessions' folders are kept, with their transcripts:", folder)
    sys.exit(0 if passed else 1)


if __name__ == '__main__':
    main()
