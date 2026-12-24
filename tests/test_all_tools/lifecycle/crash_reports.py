"""The crash reports of a Designer an agent started, in its own home (the server's lifecycle.py: Crash reports): whether
it uploads them (Crashpad's settings), and one made for the next launch to keep."""

import contextlib
import os
import struct
import subprocess
import time
import uuid
from collections.abc import Iterator
from typing import NamedTuple

from project_constants import REPORT_FOLDERS

DATA = ('Library', 'Application Support', 'Adobe', 'Adobe Substance 3D Designer')
MAGIC = 0x43506473  # Crashpad's settings file ('sdPC')


def _settings(home: str) -> str:
    return os.path.join(home, *DATA, 'Sentry-Crashpad', 'settings.dat')


def uploads(home: str) -> str:
    """'on' or 'off' in the Crashpad settings of the Designer whose home is `home`, else why that can't be told."""
    path = _settings(home)
    try:
        with open(path, 'rb') as f:
            head = f.read(12)
    except OSError as e:
        return str(e)
    if len(head) < 12 or struct.unpack_from('<I', head)[0] != MAGIC:
        return "%s isn't Crashpad's settings" % path
    return 'on' if struct.unpack_from('<I', head, 8)[0] & 1 else 'off'


def uploads_on(home: str) -> None:
    """Uploads turned on in those settings, as Designer does as it starts: for a Designer the check started itself."""
    _set_uploads(home, True)


def uploads_off(home: str) -> None:
    """Uploads turned off again in those settings, where a check turned them on."""
    _set_uploads(home, False)


def _set_uploads(home: str, on: bool) -> None:
    import fcntl  # POSIX's: homes of their own are macOS's

    with open(_settings(home), 'r+b') as f:
        fcntl.flock(f, fcntl.LOCK_EX)  # Crashpad's own lock
        options: int = struct.unpack_from('<I', f.read(12), 8)[0]
        f.seek(8)
        f.write(struct.pack('<I', (options | 1) if on else (options & ~1)))


TOO_LARGE = 12 << 20  # bytes: Designer deleted a report of 10 MB as it started (the server's lifecycle.py)
MADE_LOG = 'the log of a made report\n'


class MadeReport(NamedTuple):
    """A made crash report's files: the dump and its log in Crashpad's database, then as launch_designer keeps them."""

    dump: str
    log: str
    kept_dump: str
    kept_log: str


@contextlib.contextmanager
def made_report(port: int) -> Iterator[MadeReport | None]:
    """A crash report made in the home launch_designer gives the next Designer on `port`, as if the last one there had
    crashed, and too large for Designer to keep as it starts. None off macOS, where that Designer has no home of its
    own. Removed at the end, however it ends, with its kept copy and the folders left empty."""
    from server_tools.lifecycle import _own_home  # made as launch_designer makes it, this user's alone

    home = _own_home(port)
    if home is None:
        yield None
        return
    name = str(uuid.uuid4())
    database, kept = (os.path.join(home, *DATA, folder) for folder in REPORT_FOLDERS)
    dump, log = os.path.join('completed', name + '.dmp'), os.path.join('attachments', name, 'log.txt')
    made = MadeReport(
        dump=os.path.join(database, dump),
        log=os.path.join(database, log),
        kept_dump=os.path.join(kept, dump),
        kept_log=os.path.join(kept, log),
    )
    try:
        for path, content in ((made.dump, b'MDMP'.ljust(TOO_LARGE, b'\0')), (made.log, MADE_LOG.encode())):
            os.makedirs(os.path.dirname(path))
            with open(path, 'wb') as f:
                f.write(content)
        # what Crashpad writes on a report, by which Designer picks those to delete
        for key, value in (('creation_time', str(int(time.time()))), ('uuid', name)):
            subprocess.run(['xattr', '-w', 'org.chromium.crashpad.database.' + key, value, made.dump], check=True)
        yield made
    finally:
        for path in made:
            with contextlib.suppress(OSError):
                os.remove(path)
            with contextlib.suppress(OSError):
                os.removedirs(os.path.dirname(path))
