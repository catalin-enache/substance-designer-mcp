"""tests/test_all_tools/gpu_load.py: the GPU's load that the pool's parent reads through a run (ROADMAP item 137), from
`ioreg`'s output to the lines printed after the run's wall time. No test starts ioreg: subprocess.run and the reader
are fakes. The pool's part: test_selftest_pool.py."""

import subprocess
import threading
import time
from textwrap import dedent
from types import ModuleType
from typing import TYPE_CHECKING, Unpack

import pytest
from selftest_fakes import fresh

from conftest import RunOptions

if TYPE_CHECKING:  # for the checker only: each test imports the self-test's modules afresh (fresh())
    from test_all_tools.gpu_load import Sampler

# `ioreg -r -d 1 -w 0 -c IOAccelerator` on an M1 Max, macOS 27.2.1 (2026-12-06): its first lines and its
# PerformanceStatistics, with some of its keys left out. The Tiler's and the Renderer's figures were 0 there: they are
# changed here, so that a parser reading the wrong key fails
IOREG = dedent("""\
    +-o AGXAcceleratorG13X  <class AGXAcceleratorG13X, id 0x100000b1e, registered, matched, active, busy 0 (1792 ms), retain 0>
        {
          "SchedulerState" = {"Stamps"=(),"BusyWorkQueues"=()}
          "PerformanceStatistics" = {"In use system memory (driver)"=0,"Alloc system memory"=5572591616,"Tiler Utilization %"=7,"recoveryCount"=4,"Renderer Utilization %"=21,"TiledSceneBytes"=1540096,"Device Utilization %"=13,"SplitSceneCount"=0}
        }
    """)
NO_KEY = 'ioreg ran but printed no "Device Utilization %"'


@pytest.fixture
def gpu_load() -> ModuleType:
    return fresh('gpu_load')


# --- ioreg's output


@pytest.mark.parametrize(
    'output, load',
    [
        (IOREG, 13),
        (IOREG.replace('"Device Utilization %"=13,', ''), None),
        ('', None),
        (IOREG + IOREG.replace('=13,', '=64,'), 64),
    ],
    ids=['the key', 'without the key', 'empty', 'of two GPUs the busiest'],
)
def test_the_parser_reads_the_device_utilization_of_ioregs_output(
    gpu_load: ModuleType, output: str, load: int | None
) -> None:
    assert gpu_load.parse(output) == load


@pytest.mark.parametrize(
    'done, said',
    [
        (subprocess.CompletedProcess([], 0, IOREG, ''), 13),
        (subprocess.CompletedProcess([], 0, IOREG.replace('"Device Utilization %"=13,', ''), ''), NO_KEY),
        (
            subprocess.CompletedProcess([], 1, '', 'ioreg: no such class\n'),
            'ioreg failed, exit code 1: ioreg: no such class',
        ),
        (subprocess.CompletedProcess([], 1, '', ''), 'ioreg failed, exit code 1, with no error printed'),
        (
            FileNotFoundError(2, 'No such file or directory', 'ioreg'),
            "ioreg couldn't run: [Errno 2] No such file or directory: 'ioreg'",
        ),
        (subprocess.TimeoutExpired(['ioreg'], 10), 'ioreg gave no answer within 10 s'),
    ],
    ids=['the load', 'no key', 'failed', 'failed silently', "couldn't run", 'no answer'],
)
def test_a_read_gives_the_load_or_says_why_it_has_none(
    gpu_load: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    done: subprocess.CompletedProcess[str] | Exception,
    said: int | str,
) -> None:
    calls: list[tuple[list[str], float | None]] = []

    def run(command: list[str], **kw: Unpack[RunOptions]) -> subprocess.CompletedProcess[str]:
        calls.append((command, kw.get('timeout')))
        if isinstance(done, Exception):
            raise done
        return done

    monkeypatch.setattr(subprocess, 'run', run)
    if isinstance(said, int):
        assert gpu_load.read_ioreg() == said
    else:
        with pytest.raises(gpu_load.Unread) as raised:
            gpu_load.read_ioreg()
        assert str(raised.value) == said
    # every GPU's statistics, and a limit on the call, so a hung ioreg can't hold the run's end
    assert calls == [(['ioreg', '-r', '-d', '1', '-w', '0', '-c', 'IOAccelerator'], gpu_load.IOREG_LIMIT_S)]


# --- which categories a reading counts for


def test_a_reading_counts_for_each_category_running_then_from_its_start_to_before_its_end(gpu_load: ModuleType) -> None:
    began = {'lifecycle': 0.0, 'facts': 5.0, 'lookup': 10.0}
    ended = {'lifecycle': 10.0, 'facts': 12.0}  # lookup still running as the run ends
    assert gpu_load.running_at(-1.0, began, ended) == [], 'before any started'
    assert gpu_load.running_at(0.0, began, ended) == ['lifecycle'], 'from its start'
    assert gpu_load.running_at(5.0, began, ended) == ['lifecycle', 'facts']
    assert gpu_load.running_at(10.0, began, ended) == ['facts', 'lookup'], 'lifecycle ended at 10'
    assert gpu_load.running_at(1e6, began, ended) == ['lookup'], 'a category with no end runs to the last reading'


# --- the lines printed


def test_the_summary_gives_the_runs_peak_and_average_then_each_categorys_highest_average_first(
    gpu_load: ModuleType,
) -> None:
    began = {'lifecycle': 0.0, 'facts': 10.0, 'lookup': 20.0, 'discovery': 30.0}
    ended = {'lifecycle': 10.0, 'facts': 20.0, 'lookup': 30.0, 'discovery': 31.0}
    # one category at a time; the last reading after every category ended counts for the run only
    readings = [(1.0, 10), (5.0, 20), (11.0, 90), (15.0, 70), (25.0, 30), (40.0, 0)]
    assert gpu_load.summary(readings, {}, began, ended).splitlines() == [
        'GPU load, ioreg\'s "Device Utilization %" about every 1 s: peak 90 %, average 36.7 %, 6 readings',
        'GPU load per category while its worker ran, highest average first; no reading came while two categories ran:',
        '   80.0 % average,  90 % peak, 2 readings  facts',
        '   30.0 % average,  30 % peak, 1 reading  lookup',
        '   15.0 % average,  20 % peak, 2 readings  lifecycle',
        '   no reading while it ran  discovery',
    ]


def test_with_categories_at_once_the_summary_says_their_figures_overlap(gpu_load: ModuleType) -> None:
    began = {'facts': 0.0, 'lookup': 0.0}
    ended = {'facts': 10.0, 'lookup': 5.0}
    lines = gpu_load.summary([(1.0, 40), (6.0, 60)], {}, began, ended).splitlines()
    assert lines[1:] == [
        'GPU load per category while its worker ran, highest average first; categories ran at once, so a reading '
        'counts for every category running then and the figures overlap:',
        '   50.0 % average,  60 % peak, 2 readings  facts',
        '   40.0 % average,  40 % peak, 1 reading  lookup',
    ]


def test_tries_that_gave_no_reading_get_a_line_each_beside_the_figures(gpu_load: ModuleType) -> None:
    failures = {'ioreg gave no answer within 10 s': 1, NO_KEY: 2}
    lines = gpu_load.summary([(1.0, 10)], failures, {'facts': 0.0}, {'facts': 2.0}).splitlines()
    assert lines[:3] == [
        'GPU load, ioreg\'s "Device Utilization %" about every 1 s: peak 10 %, average 10.0 %, 1 reading',
        'GPU load: 2 of 4 tries gave no reading: ' + NO_KEY,
        'GPU load: 1 of 4 tries gave no reading: ioreg gave no answer within 10 s',
    ]
    assert lines[-1] == '   10.0 % average,  10 % peak, 1 reading  facts'


@pytest.mark.parametrize('why', [NO_KEY, "ioreg couldn't run: [Errno 2] No such file or directory: 'ioreg'"])
def test_with_no_reading_the_summary_says_why_and_lists_no_category(gpu_load: ModuleType, why: str) -> None:
    # the sampler tries once as it enters, so a run with no reading had tries that failed
    assert gpu_load.summary([], {why: 300}, {'facts': 0.0}, {'facts': 2.0}).splitlines() == [
        'GPU load: 300 of 300 tries gave no reading: ' + why
    ]


# --- the sampler


def test_the_sampler_tries_as_it_enters_and_its_exit_waits_out_no_period(
    gpu_load: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(vars(gpu_load), 'PERIOD_S', 3600.0)  # its exit must not wait this out
    samplers: list[Sampler] = []

    def sample() -> None:
        with gpu_load.Sampler(lambda: 42) as sampler:  # exits at once
            samplers.append(sampler)

    before = time.monotonic()
    inside = threading.Thread(target=sample, daemon=True)  # a daemon: an exit that hangs fails the test, not the run
    inside.start()
    inside.join(10)  # a limit
    assert not inside.is_alive(), 'its exit returns without waiting out the period'
    [sampler] = samplers
    assert [load for _, load in sampler.readings] == [42], 'one try, made even though the exit came at once'
    assert before <= sampler.readings[0][0] <= time.monotonic(), "on the pool's clock, time.monotonic"
    assert sampler.failures == {}
    assert not [t for t in threading.enumerate() if t.name == gpu_load.THREAD], 'its thread ended'


@pytest.mark.parametrize(
    'unread, why',
    [(True, 'ioreg gave no answer within 10 s'), (False, 'the reader raised ValueError: a bug in the reader')],
    ids=['no reading', 'another error'],
)
def test_a_failed_try_is_counted_by_its_reason_and_the_sampling_goes_on(
    gpu_load: ModuleType, monkeypatch: pytest.MonkeyPatch, unread: bool, why: str
) -> None:
    # REVIEW.md TST-1245: another error than Unread ended the sampling, and no line said so
    monkeypatch.setitem(vars(gpu_load), 'PERIOD_S', 0.0)
    tries: list[int] = []
    second = threading.Event()

    def reader() -> int:
        tries.append(1)
        if len(tries) == 1:
            raise gpu_load.Unread(why) if unread else ValueError('a bug in the reader')
        second.set()
        return 7

    with gpu_load.Sampler(reader) as sampler:
        assert second.wait(10), 'a try after the failed one'  # 10 s: a limit
    assert sampler.failures == {why: 1}
    assert sampler.readings and {load for _, load in sampler.readings} == {7}
