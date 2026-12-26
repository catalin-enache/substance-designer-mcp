"""
Keeps macOS from slowing Designer while a job runs: held_off, around each job of the bridge (_Server._drain).

macOS slows an app that has idled out of the user's sight, which it calls App Nap. Measured in Designer 16.1.2 on an
M1 Max with macOS 27.3 (probes, 2026-12-26; the `bridge` check of a slowed Designer sees the priorities):

- **When:** Designer hidden or minimized, from about 35 s after its start, once it had idled for 2 s. In front of the
  other windows, or covered by one, it wasn't slowed.
- **How much:** its main thread went from priority 46 to 4 and off the fast cores. 0.30 s of Python took 1.0 to 2.3 s,
  and the slowing lasted through a job of 40 s.
- **What lifts it:** an activity of NSProcessInfo begun with OPTIONS. The thread was at priority 20 and at full speed
  as the call returned, and at 4 again within 0.13 s of its end. Beginning and ending one took 0.05 ms, and beginning
  one in a slowed Designer 5 to 7 ms. In a slowed Designer, `set_function` of 304 nodes took 0.65 s with an activity
  held, and 3.4 s with none.
- **What doesn't:** NSActivityBackground and NSActivityLatencyCritical. NSActivityUserInitiated also keeps the Mac from
  going to sleep, which OPTIONS leaves to macOS.

One is held for each job, not from Designer's start to its end: between jobs macOS saves the energy it wants to.
"""

import contextlib
import ctypes
import functools
import sys
from collections.abc import Callable, Iterator

OPTIONS = 0x00EFFFFF  # NSActivityUserInitiatedAllowingIdleSystemSleep
NOT_BEGUN = (
    'could not ask macOS to keep Designer at full speed during a job (%s): jobs run, but slower while Designer is '
    'hidden or minimized. This is printed once'
)
NOT_ENDED = (
    'could not tell macOS that a job has ended (%s): it may keep Designer at full speed until Designer quits. This is '
    'printed once'
)
_printed: set[str] = set()  # NOT_BEGUN and NOT_ENDED, once each is printed


@contextlib.contextmanager
def held_off() -> Iterator[None]:
    """Keeps macOS from slowing Designer while its block runs. On another OS the block runs, and nothing else happens. A
    failure is printed to Designer's console, once and not at every job, and the block runs as it would have."""
    activity = _tried(_begin, NOT_BEGUN) if sys.platform == 'darwin' else None
    try:
        yield
    finally:
        if activity is not None:
            _tried(functools.partial(_end, activity), NOT_ENDED)


def _tried[T](ask: Callable[[], T], failed: str) -> T | None:
    """What `ask` returns; None when it raises, `failed` then printed with the error, the first time."""
    try:
        return ask()
    except Exception as e:
        if failed not in _printed:
            _printed.add(failed)
            print('[%s] %s' % (__package__, failed % e))
        return None


def _begin() -> int:
    """An activity begun, retained: the call returns it autoreleased."""
    why = _send(_class(b'NSString'), 'stringWithUTF8String:', b'a job of the bridge runs')
    info = _send(_class(b'NSProcessInfo'), 'processInfo')
    activity = _send(info, 'beginActivityWithOptions:reason:', OPTIONS, why)
    if activity is None:
        raise RuntimeError('it gave no activity')
    _send(activity, 'retain')
    return activity


def _end(activity: int) -> None:
    _send(_send(_class(b'NSProcessInfo'), 'processInfo'), 'endActivity:', activity)
    _send(activity, 'release')


@functools.cache
def _runtime() -> ctypes.CDLL:
    """The Objective-C runtime."""
    objc = ctypes.CDLL('/usr/lib/libobjc.dylib')
    objc.objc_getClass.restype = objc.sel_registerName.restype = ctypes.c_void_p
    return objc


def _class(name: bytes) -> int | None:
    found: int | None = _runtime().objc_getClass(name)
    return found


def _send(receiver: int | None, selector: str, *arguments: int | bytes | None) -> int | None:
    """objc_msgSend: `selector` sent to `receiver` with `arguments`, each in one register of 64 bits, whatever it is.
    None for nil, which is also what nil answers."""
    kinds = (ctypes.c_void_p,) * (2 + len(arguments))
    send = ctypes.CFUNCTYPE(ctypes.c_void_p, *kinds)(('objc_msgSend', _runtime()))
    answer: int | None = send(receiver, _runtime().sel_registerName(selector.encode()), *arguments)
    return answer
