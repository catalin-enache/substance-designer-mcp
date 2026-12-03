"""How the guide is read: GUIDE.md's core and the sections of its scripting part, what a reader was given of them and
confirmed, and the gate, which refuses the tools until then. `get_guide` (guide.py) serves from here, and every tool
asks here before it runs (core.py's `_tool`).

A part of the guide counts as read once the agent hands back the receipt its text ends with. An agent can send
`get_guide` and another tool's call in one message, so that call is written before the agent has the text. A gate that
counted the reads let it through (ROADMAP item 134).

The names of the sections are GUIDE.md's headings, read from the file when they are needed: no code lists them."""

import os
import re
import secrets
from collections.abc import Iterable
from typing import Literal, get_args

from mcp.server.mcpserver.exceptions import ToolError

GUIDE_MD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'GUIDE.md')
RESTORE = 'mcp_server/GUIDE.md %s: restore it (git checkout), then call get_guide again.'
Part = Literal['core', 'scripting']

# What the gate refuses with, several of them joined. None holds a receipt
CORE_NOT_READ = (
    'Not run: the core of the Designer guide has not been read in this session. Call get_guide() and read it: it has '
    "the rules that protect the user's work. Then hand back the receipt it ends with."
)
CORE_NOT_CONFIRMED = (
    'Not run: you have not confirmed that you read the core of the Designer guide. Hand back the receipt it ends with: '
    "get_guide(receipt='<the receipt>'). get_guide() gives it again."
)
SECTIONS_NOT_READ = (
    "Not run: raw code needs every section of the guide's scripting part. Not read yet: %s. Call "
    "get_guide('scripting', section='<name>') for each, then hand back the receipt the last one ends with."
)
SCRIPTING_NOT_CONFIRMED = (
    "Not run: you have not confirmed that you read the guide's scripting part. Hand back the receipt its last section "
    "ended with: get_guide(receipt='<the receipt>'). Any of its sections, read again, gives it again."
)


def _guide_parts() -> tuple[str, str]:
    """The guide file's two parts: the core, then the scripting part, from its level-1 Scripting heading ('' without
    one). Raises ToolError if the file can't be read or has no core, as a guide that wasn't read must not count as
    read."""
    try:
        with open(GUIDE_MD, encoding='utf-8') as f:
            core, *scripting = re.split(r'(?m)^(?=# Scripting)', f.read(), maxsplit=1)
    except (OSError, UnicodeDecodeError) as e:
        raise ToolError(RESTORE % "can't be read") from e
    if not core.strip():
        raise ToolError(RESTORE % 'has no core')
    return core, ''.join(scripting)


def _scripting_part() -> tuple[str, dict[str, str]]:
    """The scripting part's introduction, and the text of each of its sections by the section's name, its level-2
    heading, in the file's order. Raises ToolError as _guide_parts does, and for a part with no section."""
    introduction, *texts = re.split(r'(?m)^(?=## )', _guide_parts()[1])
    if not texts:
        raise ToolError(RESTORE % 'has no scripting section')
    sections = {text.split('\n', 1)[0].removeprefix('## ').strip(): text.rstrip('\n') for text in texts}
    return introduction.rstrip('\n'), sections


def _quoted(names: Iterable[str]) -> str:
    return ', '.join(map(repr, names))


def _ended(text: str, what: str, then: str) -> str:
    """A text of the guide as get_guide returns it: `then` ends it, so that a client that cuts a long result never shows
    a receipt without the text it confirms."""
    return '%s\n\n---\nEnd of %s (%d characters, complete). %s' % (text, what, len(text), then)


class Reader:
    """One reader of the guide: what it was given, the receipts of the two parts, and which it handed back."""

    def __init__(self) -> None:
        self.core_given = False
        self.sections_given: set[str] = set()  # names of the scripting part's
        # by part, the same each time the part is read again
        self.receipts: dict[Part, str] = {part: '%s-%s' % (part, secrets.token_hex(4)) for part in get_args(Part)}
        self.confirmed: set[Part] = set()  # the parts whose receipt came back

    def core(self) -> str:
        """The core, ending with its receipt."""
        core = _guide_parts()[0].rstrip('\n') + '\n'
        self.core_given = True
        return _ended(
            core,
            'the core of the Designer guide',
            "The other tools run once you confirm that you have read it: get_guide(receipt='%s')"
            % self.receipts['core'],
        )

    def scripting(self) -> str:
        """The scripting part's introduction and the list of its sections, none of which counts as read."""
        introduction, sections = _scripting_part()
        return (
            "%s\n\n---\nThe scripting part has %d sections. Read every one, each with get_guide('scripting', "
            "section='<name>'). The last one you read ends with the receipt to hand back.\n%s"
            % (introduction, len(sections), '\n'.join('- ' + name for name in sections))
        )

    def section(self, name: str) -> str:
        """The section of the scripting part `name` names, its capitals ignored. It ends with the sections not read yet
        or, once every one was given, with the part's receipt."""
        _, sections = _scripting_part()
        found = next((heading for heading in sections if heading.casefold() == name.strip().casefold()), None)
        if found is None:
            raise ToolError(
                "the scripting part has no section %r: call get_guide('scripting', section='<name>') with one of %s"
                % (name, _quoted(sections))
            )
        self.sections_given.add(found)
        left = self._left(sections)
        if left:
            then = 'Not read yet: %s.' % _quoted(left)
        else:
            then = (
                'Every section has been given in this session. Raw code runs once you have read them all and handed back '
                "this receipt: get_guide(receipt='%s')" % self.receipts['scripting']
            )
        return _ended(sections[found], 'the section %r' % found, then)

    def _left(self, sections: Iterable[str]) -> list[str]:
        return [name for name in sections if name not in self.sections_given]

    def confirm(self, receipt: str) -> str:
        """Takes a part as read by its receipt, and says which tools now run and what to tell the user."""
        part = next((part for part, its_own in self.receipts.items() if its_own == receipt), None)
        if part is None:
            raise ToolError(
                "receipt %r isn't one of this session's. Read the part again, and hand back the receipt it ends with: "
                "get_guide() for the core, get_guide('scripting') for the scripting part's sections." % receipt
            )
        self.confirmed.add(part)
        if len(self.confirmed) == len(self.receipts):
            runs = 'Every tool now runs.'
        elif part == 'core':
            runs = (
                'Every tool now runs but execute_designer_code and run_designer_script, which need the scripting part too: '
                'before writing code for them, hand back its receipt if you have read it, else read it: '
                "get_guide('scripting')."
            )
        else:
            runs = (
                'execute_designer_code and run_designer_script need the core too: hand back its receipt if you have read '
                'it, else read it: get_guide().'
            )
        return 'Confirmed. %s Tell the user in one line that you have read %s, then continue.' % (
            runs,
            'the Designer guide' if part == 'core' else 'the scripting part of the Designer guide',
        )

    def require(self, scripting: bool) -> None:
        """Raises ToolError, saying what is missing, unless the core is confirmed and, with `scripting`, for a tool that
        runs code the caller wrote, the scripting part too."""
        missing = []
        if 'core' not in self.confirmed:
            missing.append(CORE_NOT_CONFIRMED if self.core_given else CORE_NOT_READ)
        if scripting and 'scripting' not in self.confirmed:
            left = self._left(_scripting_part()[1])
            missing.append(SECTIONS_NOT_READ % _quoted(left) if left else SCRIPTING_NOT_CONFIRMED)
        if missing:
            raise ToolError(' '.join(missing))


_READER = Reader()  # one server process per client session (stdio), whose agents share it


def _reader() -> Reader:
    """The reader whose call this is: the session's only one, until each agent has its own (ROADMAP item 135)."""
    return _READER
