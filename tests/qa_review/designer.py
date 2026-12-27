"""The Designer that the questions are asked in: one an agent started, driven through a fresh server of this repository.

Each step is a session of its own with that server (drive), so that nothing of ours drives Designer while the fresh
Claude does, and Ctrl+C reaches the session of Claude Code, which no event loop holds then."""

import asyncio
import re
from collections.abc import AsyncIterator, Awaitable, Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from textwrap import dedent
from typing import NamedTuple

from mcp.client.session import ClientSession

from test_all_tools.alone import _own_designer, _session, on_port, scratch_root
from test_all_tools.common import (
    Call,
    NoListing,
    Unprepared,
    agents_designers,
    helpers_source,
    hide_designer,
    libs,
    prepared_call,
    read_guide,
    text,
    users_designer_running,
)

# what diff_graph compares, and what it doesn't
NOTHING = (
    'no change found in its nodes, links, values, inputs, outputs, presets, size and function graphs. '
    "Frames, comments and the graph's attributes are not compared"
)
CLOSED = 'its package was closed, or saved under another name'
GONE = 'the Designer that it was asked in no longer answered when the session had ended'
CLOSE = '`tests/qa_review --close --port %d`'  # what ends the Designer on that port
# every package open, those of the library that a tool loaded too: each once, from one listing, as close_package does
CLOSE_ALL = dedent("""\
    import sd
    packages = sd.getContext().getSDApplication().getPackageMgr()
    for package in list(packages.getUserPackages()):
        packages.unloadUserPackage(package)
""")


def drive[T](port: int, job: Callable[[Call], Awaitable[T]]) -> T:
    """What `job` gives, run with the tool calls of a fresh server on `port`, the guide read. Raises SystemExit when the
    job says that it can't go on (Unprepared)."""

    async def guided(c: Call, _: ClientSession) -> T | Unprepared:
        await read_guide(c)
        try:
            return await job(c)
        except Unprepared as e:  # raised through the server's session, it would come out in a group of exceptions
            return e

    with on_port(port, scratch_root(port)):
        came = asyncio.run(_session(guided, port))
    if isinstance(came, Unprepared):
        raise SystemExit(str(came))
    return came


@contextmanager
def said_to_stay(port: int) -> Iterator[None]:
    """However the block ends, a refusal and Ctrl+C included, says that the Designer on `port` stays open, when one that
    an agent started runs there: a user could take it for their own, and lose what they did in it (REVIEW.md TST-1532).
    """
    try:
        yield
    finally:
        if port in agents_designers():
            print(
                '\nThe hidden Designer on port %d stays open. %s ends it, and drops what is unsaved in it.'
                % (port, CLOSE % port),
                flush=True,
            )


async def ready(c: Call, port: int) -> None:
    """Returns with a Designer that an agent started answering on `port`, hidden, no package open in it but the
    library's. Raises Unprepared, saying what to do, when the user's Designer may be running, when none could be started,
    and when packages are open: they may be another agent's work, and the fresh Claude would see them."""
    try:
        users = users_designer_running()
    except NoListing as e:
        raise Unprepared("%s, so the user's Designer may be running." % e) from e
    if users:
        raise Unprepared(
            'A Designer runs that no agent started: ask the user to save and close it, then run this again.'
        )
    if refused := await _own_designer(c, port):
        raise Unprepared('No Designer to ask in: %s' % refused)
    await hide_designer(c, helpers_source())
    if left := await _packages(c):
        raise Unprepared(
            'The Designer on port %d has packages open: %s. Close them, or end it with %s, which drops what is unsaved '
            'in it. Then run this again.' % (port, ', '.join(left.values()), CLOSE % port)
        )


async def _packages(c: Call) -> dict[str, str]:
    """The packages open, but the library's: each by its file, or as designer_status names one never saved, with what it
    holds."""
    status = await prepared_call(c, 'designer_status')
    library, _ = await libs(c)
    listed: list[tuple[str, str]] = re.findall(r'(?m)^package: (.*)((?:\n    .*)*)', status)
    return {
        package: '%s (%s)' % (package, ', '.join(line.strip() for line in held.splitlines() if line))
        for package, held in listed
        if package not in (library or [])
    }


async def _beside(c: Call, copy: Path) -> dict[str, str]:
    """As _packages, without the package `copy`."""
    return {package: named for package, named in (await _packages(c)).items() if package != str(copy)}


async def ours(c: Call) -> bool:
    """Whether the Designer that answers is one that an agent started. A session may last 15 minutes: ours can go
    meanwhile, and the user open theirs on the same port, in which nothing here may act."""
    status = await c('designer_status')
    return not status.is_error and 'Started by an agent' in text(status)


async def still_ours(c: Call) -> None:
    """Raises Unprepared unless the Designer that answers is one that an agent started."""
    if not await ours(c):
        raise Unprepared('The Designer that an agent started no longer answers. Nothing was opened or built.')


def _graphs(said: str) -> list[str]:
    """The addresses of a package's graphs, as open_package lists them."""
    return re.findall(r'(?m)^graph .*: (pkg:///.*)$', said)


def warnings(said: str) -> list[str]:
    """The lines of a result that warn."""
    return re.findall(r'(?m)^WARNING: .*$', said)


class Opened(NamedTuple):
    """The package that the question is about."""

    copy: Path
    graphs: list[str]  # their addresses
    as_opened: Path  # the snapshot of it before the question
    warnings: list[str]  # Designer's, such as a file it can't find


async def opened(c: Call, copy: Path) -> Opened:
    """Opens the package `copy`, and its first graph in the editor."""
    await still_ours(c)
    said = await prepared_call(c, 'open_package', {'path': str(copy)})
    graphs = _graphs(said)
    if not graphs:
        raise Unprepared('%s holds no compositing graph, so there is nothing to ask about.' % copy.name)
    await prepared_call(c, 'open_graph', {'graph': graphs[0]})
    # opening some files changes them, such as an input's editor type (measured on one of Designer's own test files): the
    # material's file would show that as a change of the session's
    taken = await prepared_call(c, 'snapshot_graph', {'graph': graphs[0]})
    saved = re.search(r'(?m)^snapshot of .* saved: (.*)$', taken)
    if saved is None:
        raise Unprepared('snapshot_graph names no file: %s' % taken)
    return Opened(copy, graphs, Path(saved[1]), warnings(said))


async def changes(c: Call, was: Opened) -> str | None:
    """What changed in the package since `opened` gave `was`: NOTHING, or each change. None when no Designer
    that an agent started answers."""
    if not await ours(c):
        return None
    found = []
    try:
        async for change in _changes(c, was):
            found.append(change)
    except Unprepared as e:  # said, not raised: the answer it comes with is still worth reading
        found.append('not known: %s' % e)
    return '\n'.join(found) or NOTHING


async def _changes(c: Call, was: Opened) -> AsyncIterator[str]:
    said = await prepared_call(c, 'open_package', {'path': str(was.copy)})
    now = _graphs(said)
    if ' is open already' not in said:
        # find_graph takes the graph that the editor shows, of two with one address
        yield CLOSED + '. What follows compares the one saved so if the editor shows it, else the file.'
    for graph in was.graphs:
        if graph not in now:
            yield 'the graph %s is gone' % graph
    for graph in now:
        if graph not in was.graphs:
            yield 'there is a new graph, %s' % graph
    for graph in was.graphs:
        if graph in now:
            difference = await prepared_call(c, 'diff_graph', {'graph': graph, 'against': str(was.as_opened)})
            if not difference.strip().endswith('\nNo differences.'):
                yield difference.strip()
    if others := await _beside(c, was.copy):
        yield 'left open beside it (whether it changed is not known): ' + ', '.join(others.values())


class Ended(NamedTuple):
    changed: str | None  # as `changes` says it
    unkept: str  # why the package's file isn't worth keeping, or ''
    lacks: list[str]  # what that file may lack of what the session left


async def ended(c: Call, was: Opened) -> Ended:
    """What changed in the package since `opened` gave `was`. If something did, each package open in the copy's folder is
    saved in its own file first."""
    changed = await changes(c, was)
    if changed is None:
        return Ended(None, 'as ' + GONE, [])
    if changed == NOTHING:
        return Ended(changed, 'as no change was found', [])
    lacks = ['what changed before ' + CLOSED] if CLOSED in changed else []
    try:
        lacks += warnings(await prepared_call(c, 'save_package', {'graph_or_path': str(was.copy)}))
        beside = await _beside(c, was.copy)
    except Unprepared as e:
        return Ended(changed, 'as it could not be saved: %s' % e, [])
    for package, named in beside.items():
        if not Path(package).is_relative_to(was.copy.parent):
            lacks.append('a package left open, which is not kept: ' + named)
            continue
        try:
            lacks += warnings(await prepared_call(c, 'save_package', {'graph_or_path': package}))
        except Unprepared as e:
            lacks.append('%s, which could not be saved: %s' % (package, e))
    return Ended(changed, '', lacks)


async def emptied(c: Call) -> None:
    """Closes every package open, as it is, if an agent started the Designer that answers."""
    if await ours(c):
        await prepared_call(c, 'execute_designer_code', {'code': CLOSE_ALL})
