"""search_api: what in Designer's own Python API does a thing, by a word. It reads the files of the user's install
(designer_api.py) and the map of what the tools here don't do (api_map.py)."""

import os
import re
from collections.abc import Iterable, Iterator
from itertools import groupby
from typing import Annotated, NamedTuple

from api_map import NEEDS, Need
from designer_api import API_FOLDER, PAGES_FOLDER, Api, Definition, Entry, read_api, resources_of
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from .core import _tool
from .lifecycle import _designer_app

# what comes before each part of an answer
IN_API = "Designer's Python API, in %s:"
IN_MAP = 'Needs that no tool here covers, and what in the API does it:'
IN_PAGES = "Pages of the API's documentation, in %s:"
CLASSES = 'Its classes and functions, each found by its name:'
UNREAD = "Files of Designer's API that can't be read:"
NOWHERE = "%r is said nowhere in Designer's Python API: no name, no description, no page of its documentation."
NOT_TOGETHER = "Nothing in Designer's Python API says all these words together. Results for each alone: %s."
IN_A_SCRIPT = (
    "To use it: a script (execute_designer_code, run_designer_script), once you have read the guide's page before a "
    "first script (get_guide('scripting'))."
)
AROUND = 80  # the characters of a page's line shown on each side of the word


class _Found(NamedTuple):
    """What the words match: the API's entries, those they name first; the needs; and a line for each page."""

    entries: list[Entry]
    needs: list[Need]
    pages: list[str]

    def total(self) -> int:
        return len(self.entries) + len(self.needs) + len(self.pages)


@_tool(read_only=True, destructive=False, idempotent=True, open_world=False)
def search_api(
    query: Annotated[
        str,
        Field(
            description="Words as an artist or a programmer would say them, such as 'preset'. All must match. Without "
            'a word, the result lists the needs that no tool covers, then every class and function.'
        ),
    ] = '',
    limit: Annotated[
        int,
        Field(
            ge=1,
            description='How many matches in the API to list, and how many pages (the rest are counted). A line that only '
            "names a method's class isn't counted.",
        ),
    ] = 30,
) -> str:
    """Designer can do more than these tools do, and a script reaches it (execute_designer_code, run_designer_script).
    When no tool does a thing, look up here what does it in Designer's own Python API. The result gives, in this order:
    the classes, methods and functions whose name holds the words, with their signatures and descriptions; what a class
    named by the words inherits, under the class that defines it; those whose description holds the words; needs that no
    tool covers, each with what does it; and lines of the API's documentation pages. For words said nowhere, it names
    every class and function. It reads the files of the user's Designer, which needn't be running."""
    app = _designer_app()
    resources = resources_of(app) if app else None
    if resources is None:
        raise ToolError(
            "Designer's Python API not found in the Designer at %r. Ask the user to register the server again with "
            'SD_DESIGNER_APP set to their Designer (README.md, Configuration), then to start a new session. Meanwhile, '
            'dir() and help() in a script (execute_designer_code) say what a class has.' % app
        )
    api = read_api(resources)
    # as code has them: `newNode(definitionId)`, `sd.api.sdgraph.SDGraph`
    words = [_without_module(api, word) for word in re.findall(r'[^\s(),]+', query.lower())]
    if words:
        parts = _said(api, resources, words, limit)
    else:
        parts = [[IN_MAP, *map(need_line, NEEDS)], _classes(api), [IN_A_SCRIPT]]
    if api.unread:
        parts.append([UNREAD, *api.unread])
    return '\n\n'.join('\n'.join(part) for part in parts)


def _without_module(api: Api, word: str) -> str:
    """`word`, without the module of the class it names: `sdgraph.newnode`, for `sd.api.sdgraph.sdgraph.newnode`."""
    for entry in api.entries:
        word = word.replace(('%s.%s' % (entry.owner.module, entry.name)).lower(), entry.name.lower())
    return word


def _said(api: Api, resources: str, words: list[str], limit: int) -> list[list[str]]:
    """The parts of the answer for `words`, each as its lines. With no result, every class and function is named, but
    where each word has results alone."""
    found = _found(api, words)
    listed = found.entries[:limit]
    parts = []
    if listed:
        parts.append([IN_API % os.path.join(resources, API_FOLDER), *_listed(listed), *_more(found.entries, limit)])
    if found.needs:
        parts.append([IN_MAP, *(line for need in found.needs for line in _covered(need, api, listed))])
    if found.pages:
        pages = found.pages[:limit]
        parts.append([IN_PAGES % os.path.join(resources, PAGES_FOLDER), *pages, *_more(found.pages, limit)])
    if parts:
        return [*parts, [IN_A_SCRIPT]]
    alone = {word: _found(api, [word]).total() for word in words}
    counts = ', '.join('%s %d' % (word, total) for word, total in alone.items())
    none = [NOT_TOGETHER % counts if len(alone) > 1 else NOWHERE % words[0]]
    return [none] if all(alone.values()) else [none, _classes(api)]


def _classes(api: Api) -> list[str]:
    return [CLASSES, ', '.join(entry.name for entry in api.entries if not entry.member)]


def _found(api: Api, words: list[str]) -> _Found:
    """What holds all of `words`, in lower case."""
    inherited = _inherited(api, words)
    entries = [
        e
        for e in api.entries
        if _holds(words, e.name, e.shown, e.description)
        or e in inherited
        or (not e.member and words == [e.owner.module.lower()])  # a class's module, alone
    ]
    # the names first, then what a class inherits, then the descriptions, each kind in the files' order
    entries.sort(key=lambda e: 0 if _holds(words, e.name) else 1 if e in inherited else 2)
    needs = [need for need in NEEDS if _holds(words, need.need, *need.names, need.hint)]
    pages = []
    for page, lines in api.pages.items():
        said = [number for number, line in enumerate(lines) if _holds(words, line)]
        if said:
            others = ' (and %d more)' % (len(said) - 1) if len(said) > 1 else ''
            pages.append('%s:%d  %s%s' % (page, said[0] + 1, _extract(lines[said[0]], words[0]), others))
    return _Found(entries, needs, pages)


def _holds(words: list[str], *texts: str) -> bool:
    """Whether `texts` hold every one of `words`, in lower case."""
    text = ' '.join(texts).lower()
    return all(word in text for word in words)


def _inherited(api: Api, words: list[str]) -> list[Entry]:
    """The members that a class named in `words`, beside something else, has from its bases, matched as its own are:
    SDGraph's newNode, for `sdsbscompgraph.newnode`."""
    classes = {entry.name: entry.owner for entry in api.entries if not entry.member}
    said = {name for word in words for name in word.split('.')}
    found: list[Entry] = []
    for owner in classes.values():
        if len(said) > 1 and owner.name.lower() in said:
            above = set(_above(owner, classes))
            members = (entry for entry in api.entries if entry.member and entry.owner.name in above)
            found += [e for e in members if _holds(words, owner.name + '.' + e.member, e.shown, e.description)]
    return found


def _above(owner: Definition, classes: dict[str, Definition]) -> Iterator[str]:
    """The names of the classes of the API that `owner` inherits from, directly or through others."""
    for base in owner.bases:
        if base in classes:
            yield base
            yield from _above(classes[base], classes)


def _extract(line: str, word: str) -> str:
    """The part of a page's `line` around `word`."""
    line = line.strip()
    at = line.lower().index(word)
    start, end = max(0, at - AROUND), at + len(word) + AROUND
    return ('...' if start else '') + line[start:end] + ('...' if end < len(line) else '')


def _listed(entries: Iterable[Entry]) -> list[str]:
    """The lines of `entries`: each function, and each class, then those of its members, indented."""
    lines = []
    for owner, members in groupby(entries, key=lambda entry: entry.owner):
        shown = 'class %s, in %s' % (owner.shown, owner.module) if owner.module else 'def ' + owner.shown
        lines.append(_described(shown, owner.description))
        lines += ['  ' + _described(entry.shown, entry.description) for entry in members if entry.member]
    return lines


def _described(shown: str, description: str) -> str:
    return shown + ('  ' + description if description else '')


def _more(found: list[Entry] | list[str], limit: int) -> list[str]:
    """The line on what `limit` cuts, or none."""
    return ['... %d more (refine the query or raise limit)' % (len(found) - limit)] if len(found) > limit else []


def need_line(need: Need) -> str:
    return '- %s: %s%s' % (need.need, ', '.join(need.names), ' (%s)' % need.hint if need.hint else '')


def _covered(need: Need, api: Api, above: list[Entry]) -> list[str]:
    """The need's line, then what it names in the API, but for the entries listed `above`."""
    by_name = {entry.name: entry for entry in api.entries}
    named = [by_name[name] for name in need.names if name in by_name]
    return [need_line(need), *_listed(entry for entry in named if entry not in above)]
