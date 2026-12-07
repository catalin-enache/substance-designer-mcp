"""The GPU's load through a run of the pool, on macOS (why: workers.py's docstring). The pool's parent
(workers.run_pool) reads `ioreg`'s "Device Utilization %" in a thread of its own, about once a second, from the run's
start until its workers and the unit suite have ended. After the run's wall time it prints the run's peak and average,
then each category's over the readings taken while its worker ran.

- **Only the parent reads:** the whole Mac shares the GPU, so a reading per worker would read the same thing.
- **A category's window** runs from its worker's start to its end, its Designer's launch and quit included: the times
  the pool records. A category with no end recorded runs to the last reading.
- **Categories at once share a reading:** it counts for every category running then, and the lines say the figures
  overlap.
- **A reading is the whole GPU's load,** whatever else the Mac draws included. With `--workers 1 --no-unit`, each
  category's figure is the GPU's load while it ran with no other part of the run beside it.
- **Several GPUs:** the busiest one's figure counts. The M1 Max the reading was written on has one.
- **ioreg's keys aren't documented:** Apple documents none of them, so a macOS update may drop the key. Every try that
  gives no reading is counted by its reason, and the summary prints each reason on a line of its own: the key missing,
  ioreg failed, couldn't run or didn't answer, or the reader raised another error.

One ioreg call took about 40 ms on an M1 Max, macOS 27.2.1 (2026-12-06)."""

import math
import re
import subprocess
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from statistics import fmean
from types import TracebackType

COMMAND = ['ioreg', '-r', '-d', '1', '-w', '0', '-c', 'IOAccelerator']  # every GPU's statistics
KEY = 'Device Utilization %'
PERIOD_S = 1.0  # a sampling period, not a wait for a state: the time between one reading's end and the next try
IOREG_LIMIT_S = 10  # s at most for one ioreg call: a limit, so that a hung ioreg can't hold the run's end
THREAD = 'gpu load'


class Unread(Exception):
    """A try that gave no reading. Its message says why: ioreg couldn't run, gave no answer, failed, or printed no
    "Device Utilization %"."""


def parse(output: str) -> int | None:
    """The busiest GPU's "Device Utilization %" in ioreg's output, or None when the output has none."""
    found = re.findall(r'"%s"=(\d+)' % re.escape(KEY), output)
    return max(map(int, found)) if found else None


def read_ioreg() -> int:
    """The GPU's load now, in %, from ioreg. Raises Unread, saying why, when the try gives no reading."""
    try:
        done = subprocess.run(COMMAND, capture_output=True, text=True, errors='replace', timeout=IOREG_LIMIT_S)
    except subprocess.TimeoutExpired as e:
        raise Unread('ioreg gave no answer within %d s' % IOREG_LIMIT_S) from e
    except OSError as e:
        raise Unread("ioreg couldn't run: %s" % e) from e
    if done.returncode:
        error = done.stderr.strip()
        raise Unread(
            'ioreg failed, exit code %d%s' % (done.returncode, ': ' + error if error else ', with no error printed')
        )
    load = parse(done.stdout)
    if load is None:
        raise Unread('ioreg ran but printed no "%s"' % KEY)
    return load


class Sampler:
    """While inside it, a daemon thread reads the GPU's load: a try as it enters, then one PERIOD_S after each try
    ends, until it exits once the try under way, if any, has ended. Each reading goes in `readings`, with the
    time.monotonic() its try began at. Each try that gave no reading counts in `failures`, by its reason: Unread's
    message, or the type and message of another error the reader raised."""

    def __init__(self, read: Callable[[], int]) -> None:
        self._read = read
        self.readings: list[tuple[float, int]] = []
        self.failures: dict[str, int] = {}
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._sample, name=THREAD, daemon=True)

    def __enter__(self) -> 'Sampler':
        self._thread.start()
        return self

    def __exit__(
        self, kind: type[BaseException] | None, value: BaseException | None, traceback: TracebackType | None
    ) -> None:
        self._stop.set()
        self._thread.join()

    def _sample(self) -> None:
        while True:
            at = time.monotonic()
            try:
                self.readings.append((at, self._read()))
            except Exception as e:  # any error gets its line, not only Unread (REVIEW.md TST-1245)
                why = str(e) if isinstance(e, Unread) else 'the reader raised %s: %s' % (type(e).__name__, e)
                self.failures[why] = self.failures.get(why, 0) + 1
            if self._stop.wait(PERIOD_S):
                return


def running_at(at: float, began: Mapping[str, float], ended: Mapping[str, float]) -> list[str]:
    """The categories running at `at`: started at or before it and not yet ended, in `began`'s order."""
    return [name for name, start in began.items() if start <= at < ended.get(name, math.inf)]


def summary(
    readings: Sequence[tuple[float, int]],
    failures: Mapping[str, int],
    began: Mapping[str, float],
    ended: Mapping[str, float],
) -> str:
    """The lines the run prints about the GPU's load: its peak and average, a line for each reason tries gave no
    reading, then each category's figures over the readings taken while its worker ran, highest average first.
    `began` and `ended`: each category's worker's start and end, on the readings' clock."""
    tries = len(readings) + sum(failures.values())
    lines = []
    loads = [load for _, load in readings]
    if loads:
        lines.append(
            'GPU load, ioreg\'s "%s" about every %g s: peak %d %%, average %.1f %%, %s'
            % (KEY, PERIOD_S, max(loads), fmean(loads), _readings(len(loads)))
        )
    for why, count in sorted(failures.items(), key=lambda item: -item[1]):
        lines.append('GPU load: %d of %d tries gave no reading: %s' % (count, tries, why))
    if not loads:
        return '\n'.join(lines)
    each: dict[str, list[int]] = {name: [] for name in began}
    shared = False
    for at, load in readings:
        running = running_at(at, began, ended)
        shared = shared or len(running) > 1
        for name in running:
            each[name].append(load)
    if shared:
        how = 'categories ran at once, so a reading counts for every category running then and the figures overlap'
    else:
        how = 'no reading came while two categories ran'
    lines.append('GPU load per category while its worker ran, highest average first; %s:' % how)
    heard = {name: theirs for name, theirs in each.items() if theirs}
    for name, theirs in sorted(heard.items(), key=lambda item: -fmean(item[1])):
        lines.append(
            '%7.1f %% average, %3d %% peak, %s  %s' % (fmean(theirs), max(theirs), _readings(len(theirs)), name)
        )
    lines += ['   no reading while it ran  %s' % name for name in each if name not in heard]
    return '\n'.join(lines)


def _readings(count: int) -> str:
    return '%d reading%s' % (count, '' if count == 1 else 's')
