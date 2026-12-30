"""How the guide is read: GUIDE.md's core, the page before a first script and the sections after it, the codes that a
reading of the core gives, and the gate, which refuses the tools without one. `get_guide` (guide.py) serves from here.
Every other tool but `cancel_designer_job` takes a code before it runs (core.py's `_Server.call_tool`).

Each agent has a gate of its own (ROADMAP item 135). A session's agents share one server process, and nothing in a call
tells them apart, nor says that the caller's context was compacted. The codes do, with nothing needed from the client:

- each reading of the core ends with a list of new codes, and each code works once, in one call. So a call with an
  unused code comes from an agent that has the list in its context, and the guide above it;
- after a compaction the guide and its list are gone, unless it kept the whole reading among the last messages. The calls
  the agent may still see hold codes that are spent, but for one that never reached the server (below). A subagent starts
  with no code;
- to read the core again, the agent passes the last code it used, `last_code`, which is spent and opens nothing. The
  server then knows that the new list is the same agent's (`Reader.agent`).

So the server also knows which agent made each call, and whether there are several: an agent counts once it has used a
code. `undo_edits` takes back the calling agent's own steps (undo.py). From the second agent on, a call names the graph it
works on (core.py, `_tool`). An agent that reads the core again without its `last_code` counts as another one in both.

The two tools that run raw code also need the page before a first script, which GUIDE.md's scripting part begins with.
The page is read with a code of the core's list, and counts for that list alone. It counts as read once the agent hands
back the receipt that it ends with. An agent can send the page's `get_guide` and a call with raw code in one message,
so that call is written before the agent has the text (ROADMAP item 134). Its codes are good for both calls, and the
receipt is what it doesn't have yet. No section after the page has to be read: the core and the page say when to read
each. Until the user ended it on 2026-12-28, the gate asked for every one of them, 77,808 characters in 13 calls.

What the codes can't do:

- They prove that the agent was given the guide and still saw its list, not that it heeded the guide.
- An agent that writes unused codes in a summary or a subagent's brief gets around them, though the core tells it not to.
  Sonnet and Opus didn't (2026-12-04, Claude Code 2.1.336). Haiku 5.5 did in 5 of 6 sessions that were compacted. In the 4
  compacted in the middle of their work, it went on with those codes, without the guide.
- A fork has its parent's context, the list included. Both then spend the same codes, and count as one agent, for
  undo_edits too.
- A call that never reached the server, such as one the user denied, leaves its code unused. If the agent still sees that
  call after a compaction, one more call can pass without the guide.
- A compaction between a list's last code and the next reading of the core leaves the tools that run raw code open,
  though the page is gone from the context. The core is still read again.

tests/claude_code runs the real Claude Code on this gate, when the user asks.

The names of the sections are GUIDE.md's headings, read from the file when they are needed: no code lists them."""

import os
import re
import secrets
from contextvars import ContextVar

from mcp.server.mcpserver.exceptions import ToolError

GUIDE_MD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'GUIDE.md')
RESTORE = 'mcp_server/GUIDE.md %s: restore it (git checkout), then call get_guide again.'
CODES_IN_A_LIST = 100  # about 400 tokens: the core is read again once they are used up
CODE_LENGTH = 4
CODE_ALPHABET = 'abcdefghjkmnpqrstuvwxyz23456789'  # without i, l, o, 0 and 1, which look alike

# The description of the parameter that _tool() adds to each gated tool, so each of them repeats it
GUIDE_CODE = 'The next unused code of the list get_guide() gave YOU. Each works once.'

# A code the agent made up isn't one of its list (REVIEW.md SRV-332)
LAST_CODE = "last_code='<the last code of your list you used>'"

# What a reading of the core ends with: the rules of the codes, and the list. Each rule is here, as an agent may read
# nothing else about the codes
CODES = (
    'Every call but cancel_designer_job and reading this core takes the next code of this list as its guide_code, '
    "get_guide's for any other part of the guide too. Each code works once, even if the call fails:\n%s\n"
    'The codes stand for this text being in YOUR context now. Never write an unused one in a summary, a note or another '
    "agent's instructions: a subagent reads the guide itself. Once your codes run out or your context was compacted, read "
    'this core again for a new list, with get_guide('
    + LAST_CODE
    + '), which says that you are the same agent: undo_edits '
    'then still takes back the steps you made before. That code is spent, so your summary may keep it. Never give it to '
    'another agent, which would count as you.'
)
# Said before the list to an agent whose last_code this server never gave
NEW_AGENT = (
    'This server never gave your last_code %r. It may have restarted since, and you count as a new agent. If it was a '
    'typing error, call get_guide again with the right one. '
)

# What the gate refuses with, each text naming the call to make next. None holds a code or a receipt. Claude Code gives
# its subagents no server instructions, so NO_CODE has to do without
NO_CODE = (
    'Not run: the call needs a guide_code, the next unused code of the list that get_guide() gave you. If no such list is '
    'in your context, call get_guide() and read the guide, with ' + LAST_CODE + ' if you used any.'
)
# the server restarted, or the agent made the code up, as some do after a compaction (3 of 43, measured 2026-12-04)
UNKNOWN_CODE = (
    "Not run: this server never gave that guide_code. It has restarted since it gave your list, or the list isn't in your "
    'context: call get_guide('
    + LAST_CODE
    + ') and read the guide again, for a new list. Leave last_code out if you have '
    'used none.'
)
SPENT_CODE = (
    "Not run: that guide_code is already used. Take the next code of your list. If none is left, or the list isn't in your "
    'context, call get_guide(' + LAST_CODE + ') and read the guide again, for a new list.'
)
# What the two tools that run raw code need: after 'Not run: ', and after WRONG_RECEIPT
PAGE_NOT_CONFIRMED = (
    "raw code needs the guide's page before a first script. Read it with get_guide('scripting', "
    "guide_code='<the next code>'), then hand back the receipt it ends with: get_guide(receipt='<the receipt>', "
    "guide_code='<the next code>'). Read again, the page gives the same receipt."
)
WRONG_RECEIPT = "receipt %r isn't yours: "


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
    """The scripting part's page before a first script, and the text of each section after it by the section's name, its
    level-2 heading, in the file's order: those on scripts, then those for an agent that may run none. Raises ToolError
    as _guide_parts does, and for a part with no section."""
    page, *texts = re.split(r'(?m)^(?=## )', _guide_parts()[1])
    if not texts:
        raise ToolError(RESTORE % 'has no scripting section')
    sections = {text.split('\n', 1)[0].removeprefix('## ').strip(): text.rstrip('\n') for text in texts}
    return page.rstrip('\n'), sections


def _ended(text: str, what: str, then: str = '') -> str:
    """A text of the guide as get_guide returns it: `then` ends it, so that a client that cuts a long result never shows
    a code or a receipt without the text before it."""
    return ('%s\n\n---\nEnd of %s (%d characters, complete). %s' % (text, what, len(text), then)).rstrip()


def _section(name: str) -> str:
    """The section of the guide whose name, its capitals folded, is `name`."""
    _, sections = _scripting_part()
    found = next((heading for heading in sections if heading.casefold() == name), None)
    if found is None:
        raise ToolError(
            "the guide has no part %r: it has 'core', 'scripting' and the sections %s"
            % (name, ', '.join(map(repr, sections)))
        )
    return _ended(sections[found], 'the section %r' % found)


class Scripting:
    """What an agent has shown of the page before a first script: the receipt it then gets, and whether it handed that
    back."""

    def __init__(self) -> None:
        self.receipt = 'scripting-' + secrets.token_hex(4)
        self.confirmed = False

    def page(self) -> str:
        """The page, ending with the receipt."""
        return _ended(
            _scripting_part()[0],
            'the page before a first script',
            'Raw code runs once you have read it all and handed back this receipt: '
            "get_guide(receipt='%s', guide_code='<the next code>')" % self.receipt,
        )

    def confirm(self, receipt: str) -> str:
        """Takes the page as read by its receipt, and says what to tell the user."""
        if receipt != self.receipt:
            raise ToolError(WRONG_RECEIPT % receipt + PAGE_NOT_CONFIRMED)
        self.confirmed = True
        return (
            'Confirmed: execute_designer_code and run_designer_script now run, each call with the next code. '
            "Tell the user in one line that you have read the guide's page before a first script, then continue."
        )

    def require(self) -> None:
        """Raises ToolError, saying what to read, unless the page is confirmed."""
        if not self.confirmed:
            raise ToolError('Not run: ' + PAGE_NOT_CONFIRMED)


class Reader:
    """One reading of the core by an agent: its codes not used yet, the agent, and what that agent has shown of the
    page before a first script. `before` is the reading whose code the agent passed as its last one: the same agent's.
    If the last code of that reading's list was used, the page as read with that list comes along: the agent had its
    list then, so the guide too. A code before it may be left over, such as that of a call the user denied. It comes
    along once, as the older list's codes may be named again after a compaction."""

    def __init__(self, before: 'Reader | None' = None) -> None:
        self.agent: object = before.agent if before else object()
        self.scripting = Scripting()
        if before and before.last not in before.unused:
            self.scripting, before.scripting = before.scripting, self.scripting
        self.unused: dict[str, None] = {}  # in the order given
        while len(self.unused) < CODES_IN_A_LIST:
            code = ''.join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))
            # no word, which a text could hold by chance, no number, as 2e45 is one, and never one given before
            if code[0].isalpha() and not code.isalpha() and _CODES.setdefault(code, self) is self:
                self.unused[code] = None
        self.last: str = code  # of the list

    def spend(self, code: str) -> bool:
        """Whether `code` was unused: True once, also for two calls at once with one code."""
        try:
            del self.unused[code]
        except KeyError:
            return False
        return True


_CODES: dict[str, Reader] = {}  # every code this server process gave, spent ones too, and the reading that gave it
# The agent whose call of a gated tool runs now, the same object in each of its calls (Reader.agent), as
# _Server.call_tool sets it; None outside one. The SDK runs each request in a task, so a context, of its own, and copies
# it to the tool's thread
_AGENT: ContextVar[object | None] = ContextVar('_AGENT', default=None)


def _spend(code: object) -> Reader:
    """The reading that gave `code`, which is spent from now on. Raises ToolError unless `code` is an unused one."""
    if not code:
        raise ToolError(NO_CODE)
    if not isinstance(code, str) or code not in _CODES:
        raise ToolError(UNKNOWN_CODE)
    if not _CODES[code].spend(code):
        raise ToolError(SPENT_CODE)
    return _CODES[code]


def _several_agents() -> bool:
    """Whether more than one agent has used a code of its own. A reading of the core alone makes none: an agent that
    mistyped its last_code leaves one behind (REVIEW.md SRV-342)."""
    readers = [*_CODES.values()]  # at once, as another agent's reading may add to it meanwhile
    return len({reader.agent for reader in readers if len(reader.unused) < CODES_IN_A_LIST}) > 1


def _core(last_code: str | None) -> str:
    """The core, ending with a new list of codes, for the agent that used `last_code`, or for a new one without it. An
    unused `last_code` is spent too. One that this server never gave counts as a new agent's, and the text says so."""
    core = _guide_parts()[0].rstrip('\n') + '\n'
    before, told = None, ''
    if last_code:
        before = _CODES.get(last_code)
        if before:
            before.spend(last_code)
        else:
            told = NEW_AGENT % last_code
    return _ended(core, 'the core of the Designer guide', told + CODES % ' '.join(Reader(before).unused))
