"""Designer's own Python API as its install holds it: pure Python, run on the server, with no Designer running.

read_api(resources) reads two things in the install's resources folder, once per server and folder:
- the files of its `sd` package (API_FOLDER), parsed, never imported: its classes, and of each its public methods and its
  values, for an enum; and the functions of its modules, such as `sd.getContext`. What Adobe keeps for itself is left out
  (PLUMBING, INTERNAL). Designer 16.1.2 has 144 classes, 447 methods and 12 functions, some without a description;
- the text pages that its documentation is made from (PAGES_FOLDER): the parameters of the atomic nodes, the function
  nodes and the resources, and what each version changed. Two kinds of pages are left out, 142 of 16.1.2's 174: one that
  only names a module, whose text the documentation takes from the module itself, and `modules.rst.txt`, a list of those.

Nothing of Adobe's text is kept in this repository: each user's Designer gives its own. A file that can't be read, as a
later Designer's may be, stops nothing: it is named with the reason (Api.unread).

An enum's file gives the description of a value as a string before it. For an enum with no description of its own, Python
takes the first value's for the enum's (SDPropertyInheritanceMethod), so both are shown with it."""

import ast
import os
import re
from collections.abc import Iterator
from functools import cache
from pathlib import Path
from typing import NamedTuple

API_FOLDER = os.path.join('python', 'sd')
PAGES_FOLDER = os.path.join('documentation', 'pythonapi', 'html', '_sources')
# what Adobe keeps for itself: the files by which `sd` reaches Designer's binary and its log, and in `sd/__init__.py` what
# a comment marks as internal, up to the next section
PLUMBING = ('capi.py', 'logger.py')
INTERNAL = re.compile(r'^# INTERNAL USE ONLY\n# =+\n.*?(?=^# =)', re.DOTALL | re.MULTILINE)


class Definition(NamedTuple):
    """A class, or a function of a module (`sd.getContext`): its name, the same with the class's bases or as a call takes
    it, the bases, the module to import the class from, or '' for a function, whose name says it, and its description."""

    name: str
    shown: str
    bases: tuple[str, ...]
    module: str
    description: str


class Entry(NamedTuple):
    """A class, a function of a module, or a member of a class: a method, shown as a call takes it, an enum's value, or a
    class inside it. `member` is '' for the class or the function itself."""

    owner: Definition
    member: str
    shown: str
    description: str

    @property
    def name(self) -> str:
        """`SDGraph.newNode`, `SDGraph` for the class, or `sd.getContext`."""
        return self.owner.name + ('.' + self.member if self.member else '')


class Api(NamedTuple):
    """The entries, each class before its members; the lines of each page, by its path in PAGES_FOLDER; and the files
    that can't be read, each with why."""

    entries: list[Entry]
    pages: dict[str, list[str]]
    unread: list[str]


def resources_of(app: str) -> str | None:
    """The resources folder of the Designer at `app`, or None where no such folder has the API. On macOS, `app` is the
    .app, or a binary in it. On Windows it is the .exe, and Adobe's page on samples places the Python files in
    `resources`, beside it (not measured there)."""
    beside = os.path.dirname(app)
    folders = (
        os.path.join(app, 'Contents', 'Resources'),
        os.path.join(os.path.dirname(beside), 'Resources'),
        os.path.join(beside, 'resources'),
    )
    return next((folder for folder in folders if os.path.isdir(os.path.join(folder, API_FOLDER))), None)


@cache
def read_api(resources: str) -> Api:
    """The API of the Designer whose resources folder is `resources`."""
    api = Api([], {}, [])
    folder, pages = Path(resources, API_FOLDER), Path(resources, PAGES_FOLDER)
    for path in sorted(folder.rglob('*.py')):
        if path.name in PLUMBING:
            continue
        try:
            module = ast.parse(INTERNAL.sub('', path.read_text(encoding='utf-8')))
        except (OSError, SyntaxError, ValueError) as e:
            api.unread.append('%s: %s' % (path, e))
        else:
            name = '.'.join(('sd', *path.relative_to(folder).with_suffix('').parts))
            api.entries.extend(_entries(module, name.removesuffix('.__init__')))
    if not pages.is_dir():
        api.unread.append('%s: no such folder' % pages)
    for path in sorted(pages.rglob('*.txt')):
        try:
            text = path.read_text(encoding='utf-8')
        except (OSError, ValueError) as e:
            api.unread.append('%s: %s' % (path, e))
        else:
            if '.. automodule::' not in text and path.name != 'modules.rst.txt':
                api.pages[str(path.relative_to(pages))] = text.splitlines()
    return api


def _entries(module: ast.Module, name: str) -> Iterator[Entry]:
    """The entries of the file `module`, the module `name`."""
    for found in module.body:
        if not isinstance(found, (ast.ClassDef, ast.FunctionDef)) or found.name.startswith('_'):
            continue
        text = _flat(ast.get_docstring(found))
        if isinstance(found, ast.FunctionDef):
            function = Definition('%s.%s' % (name, found.name), '%s.%s' % (name, _call(found)), (), '', text)
            yield Entry(function, '', function.shown, text)
        else:
            bases = tuple(ast.unparse(base) for base in found.bases)
            shown = found.name + ('(%s)' % ', '.join(bases) if bases else '')
            owner = Definition(found.name, shown, bases, name, text)
            yield Entry(owner, '', shown, text)
            for k, statement in enumerate(found.body):
                member = _member(owner, statement, found.body[k - 1] if k else None)
                if member and not member.member.startswith('_'):
                    yield member


def _call(function: ast.FunctionDef) -> str:
    """The function, or the method, as a call takes it: without its `self`."""
    given = ast.unparse(function.args).removeprefix('self').removeprefix(', ')
    return '%s(%s)%s' % (function.name, given, ' -> ' + ast.unparse(function.returns) if function.returns else '')


def _member(owner: Definition, statement: ast.stmt, before: ast.stmt | None) -> Entry | None:
    """The method, the value or the class that `statement` of the class `owner` defines, after `before`; None for
    another one."""
    if isinstance(statement, ast.FunctionDef):
        marks = ''.join('@%s ' % ast.unparse(mark) for mark in statement.decorator_list)  # static, deprecated
        return Entry(owner, statement.name, marks + _call(statement), _flat(ast.get_docstring(statement)))
    if isinstance(statement, ast.ClassDef):  # SDHistoryUtils.UndoGroup alone, in 16.1.2
        return Entry(owner, statement.name, 'class ' + statement.name, _flat(ast.get_docstring(statement)))
    if isinstance(statement, ast.Assign) and isinstance(value := statement.targets[0], ast.Name):
        said = before.value if isinstance(before, ast.Expr) else None
        text = said.value if isinstance(said, ast.Constant) and isinstance(said.value, str) else None
        return Entry(owner, value.id, value.id, _flat(text))
    return None


def _flat(text: str | None) -> str:
    """`text` on one line."""
    return ' '.join((text or '').split())
