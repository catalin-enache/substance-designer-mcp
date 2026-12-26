"""Designer's main thread as macOS schedules it, for the check of a Designer that macOS slows (App Nap; the plugin's
app_nap.py says when, and what lifts it). ps reads any process's threads, so nothing is asked of Designer meanwhile."""

import asyncio
import re
import subprocess
import time

from test_all_tools.common import POLL_S

SLOWED = 4  # the main thread's priority while macOS slows Designer; 46 otherwise, and 20 in a job (app_nap.py)
SLOWED_WAIT_S = 60  # a limit: a hidden Designer was slowed about 35 s after its start
PS = ['/bin/ps', '-M', '-p']  # a process's threads, the main one first
# a job printing what PS lists of Designer
LISTED_IN_A_JOB = (
    'import os, subprocess; '
    'print(subprocess.run([*%r, str(os.getpid())], capture_output=True, text=True).stdout)' % (PS,)
)


def main_thread_priority(listed: str) -> int:
    """The main thread's priority in what PS `listed`, its sixth column, such as 46T; -1 when it lists none."""
    fields = ''.join(listed.splitlines()[1:2]).split()
    number = re.match(r'\d+', fields[5]) if len(fields) > 5 else None
    return int(number[0]) if number else -1


async def priority_once_slowed(pid: int) -> int:
    """The main thread's priority in the Designer `pid`: SLOWED as soon as macOS slows it, else the last one read, after
    SLOWED_WAIT_S. Nothing says when macOS does."""
    deadline = time.monotonic() + SLOWED_WAIT_S
    while True:
        listed = subprocess.run([*PS, str(pid)], capture_output=True, text=True).stdout
        priority = main_thread_priority(listed)
        if priority == SLOWED or time.monotonic() >= deadline:
            return priority
        await asyncio.sleep(POLL_S)
