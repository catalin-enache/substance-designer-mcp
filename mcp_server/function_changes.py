"""Pieces of a function's text replaced by others, the `changes` of set_function and of set_fx_map's list: pure Python,
run on the server.

changed(where, found, changes) makes the changes in the text describe_graph shows of a function, `found`
(function_shown.Shown): the text it was built from, one the compiler refuses or whose call was lost included, or with
none kept, the one written from its nodes. The tool then compiles the text that comes out and builds the function whole,
as it does any expression. Both tools refuse with nothing changed what changed() refuses (ChangeError):
- a function with no text, and one whose nodes are no longer those its text gives, as after a change by hand. The text
  written from such nodes holds the change made by hand, but not the author's names and comments, so building from
  either text would lose something: the agent reads the function, and gives the whole expression it chooses. A text
  the compiler refuses gives no nodes to compare with, and the nodes of a lost call differ in any case
  (function_shown.LOST_CALL), so such a text is changed all the same, and UNTOLD says what that leaves unknown;
- a change whose old isn't in the text exactly once, so that no other place than the one meant is ever changed."""

import difflib
from collections.abc import Sequence
from typing import TypedDict

from pydantic import with_config

from function_shown import CALLS_NOW, LOST_CALL, Shown


# A piece of the text, `old`, and what replaces it. Another key, or a value that is no text, is refused by its name. A
# comment, as pydantic would send a docstring to the agent with the schema
@with_config(extra='forbid', strict=True)
class Change(TypedDict):
    old: str
    new: str


class ChangeError(ValueError):
    """Changes refused: the message says of which function, which change, and why."""


WHOLE = 'Read it with describe_graph, and give its whole expression'
UNTOLD = (
    "%s: its text no longer gave its nodes, so whether they were changed by hand since couldn't be told. The function is "
    'built from its text, which holds no such change.'
)
LOST = ' A call in the old nodes found no function graph: ' + CALLS_NOW  # after it, for a lost call


def changed(where: str, found: Shown | None, changes: Sequence[Change]) -> tuple[str, list[str]]:
    """The text of the function on `where` (`found`, None for no function) with `changes` made, each in the text the
    ones before it left; and the lines that say which of its lines changed, as a diff gives them, then UNTOLD for a text
    the compiler refuses, or whose call was lost, and LOST for a lost call. Raises ChangeError on a function with
    no text to change, or a change that can't be made."""
    if found is None:
        raise ChangeError('%s: there is no function to change: give its whole expression' % where)
    if found.outdated == '':
        raise ChangeError(
            '%s: its nodes are no longer those its text gives. Building it from that text would lose any change made to '
            'them by hand. %s' % (where, WHOLE)
        )
    if found.text is None:
        raise ChangeError('%s: it has no text to change, as %s. %s' % (where, found.line, WHOLE))
    if not changes:
        raise ChangeError('%s: changes is empty: give one {"old": ..., "new": ...} at least' % where)
    text = found.text
    for k, change in enumerate(changes):
        if why := _refusal(text, change, 'the text, as the changes before it left it' if k else 'the text'):
            raise ChangeError('%s: changes[%d]: %s' % (where, k, why))
        text = text.replace(change['old'], change['new'])
    lines = ['%s: the lines of its text changed:' % where, *changed_lines(found.text, text)]
    if found.outdated:
        lines.append(UNTOLD % where + (LOST if found.outdated == LOST_CALL else ''))
    return text, lines


def _refusal(text: str, change: Change, named: str) -> str | None:
    """Why `change` can't be made in `text`, which the message calls `named`; None when it can."""
    old = change['old']
    if not old:
        return 'its old is empty'
    if old == change['new']:
        return 'its old and its new are the same'
    # each place it starts at: str.count leaves out one that shares a part with the one before, as in `)))` for `))`
    times = sum(text.startswith(old, at) for at in range(len(text)))
    if not times:
        return "its old isn't in %s: copy it from what describe_graph shows" % named
    if times > 1:
        return 'its old is %d times in %s: add what stands beside the one to change, so that it is there once' % (
            times,
            named,
        )
    return None


def changed_lines(before: str, after: str) -> list[str]:
    """The lines of `before` that `after` lacks, each after a `-`, and those it has instead, after a `+`, under where
    they are: `@@ -3 +3 @@`."""
    diff = difflib.unified_diff(before.split('\n'), after.split('\n'), n=0, lineterm='')
    return list(diff)[2:]  # without its two lines naming the files
