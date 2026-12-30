"""Running code in Designer: execute_designer_code, run_designer_script, cancel_designer_job."""

import json
import os
from typing import Annotated

from pydantic import Field

from .core import TAG_FORM, JsonObject, _bridge, _control, _tool, _with_undo

# the two code tools' timeout_s
Timeout = Annotated[
    int,
    Field(
        description='Seconds after which the script is aborted (0 = no limit in Designer). As with '
        'cancel_designer_job, the abort waits for the next Python code to run.'
    ),
]


# gated=False: stopping a runaway script must never wait for the guide
@_tool(read_only=False, destructive=False, idempotent=True, open_world=False, gated=False)
def cancel_designer_job() -> str:
    """Abort the script currently running in Designer (and drop queued ones). Takes effect the
    next time Python code runs, so one long C++ call (e.g. graph.compute()) finishes first. It ends a fit_to_reference
    search, which gives the best values so far."""
    return _control('cancel', wait=10)


@_tool(read_only=False, destructive=True, idempotent=False, open_world=True, scripting=True)
def execute_designer_code(
    code: Annotated[str, Field(description='The Python code to run.')],
    undo_label: Annotated[
        str, Field(description="The undo step's name, followed by a tag of the call's own: %s." % TAG_FORM)
    ] = 'Claude: code',
    timeout_s: Timeout = 120,
) -> str:
    """Run Python inside Substance Designer and return printed output and errors. The code may do anything Designer's
    Python API offers, whether or not a tool does it too.
    All changes form one undo step. If the code raises after it changed something,
    or a timeout or cancel_designer_job stops it, Designer's Undo takes that step back while it is the newest, and the
    error says so. sys.exit(), sys.exit(0) and sys.exit(None) end the code normally, its changes kept; any other exit
    fails as a raise does. To undo, use `undo_edits`; don't trigger Undo in your code. Don't open an undo group
    of your own: the call is one already, and a timeout inside yours can leave its step open. A script queued
    behind another can wait up to 15 minutes before it starts, and one still queued then is dropped, never run late.
    This call stops waiting 15 minutes + `timeout_s` (15 minutes if 0) + 1 minute after it is sent, about 31 minutes
    for 0, while the script goes on (cancel_designer_job stops it)."""
    # The code tools don't block an Undo triggered in their code: a check of the code's text is easy to get around, and
    # would refuse harmless code that reads the Undo list. Their descriptions ask for undo_edits instead (the user,
    # 2026-11-25)
    return _bridge(_with_undo(code, undo_label), '<execute_designer_code>', timeout_s)


# finite=False: its args reach Designer as JSON, which keeps inf and nan
@_tool(read_only=False, destructive=True, idempotent=False, open_world=True, scripting=True, finite=False)
def run_designer_script(
    path: Annotated[str, Field(description='The Python file to run.')],
    timeout_s: Timeout = 600,
    args: Annotated[
        JsonObject | None,
        Field(
            description='JSON values that reach the script as the global dict `ARGS`, empty without any; a script '
            "checked by mypy reads it with `ARGS: Args = globals()['ARGS']`, Args a TypedDict of its keys."
        ),
    ] = None,
) -> str:
    """Run a Python file inside Substance Designer; `__file__` is set to its absolute path. The script may do anything
    Designer's Python API offers, whether or not a tool does it too. Only this tool sets `ARGS`.
    All changes form one undo step, named after the file and a tag of the call's own. If the script raises after it
    changed something, or a timeout or cancel_designer_job stops it, Designer's Undo takes that step back while it is the
    newest, and the error says so. sys.exit(), sys.exit(0) and sys.exit(None) end the script normally, its changes kept;
    any other exit fails as a raise does. To undo, use `undo_edits`; don't trigger Undo in your code. Don't open an undo group
    of your own: the call is one already, and a timeout inside yours can leave its step open. A script queued
    behind another can wait up to 15 minutes before it starts, and one still queued then is dropped, never run late.
    This call stops waiting 15 minutes + `timeout_s` (15 minutes if 0) + 1 minute after it is sent, while the script
    goes on (cancel_designer_job stops it)."""
    path = os.path.abspath(os.path.expanduser(path))
    with open(path, encoding='utf-8') as f:
        script = _with_undo(f.read(), 'Claude: ' + os.path.basename(path))
    # on a line of its own, before the script's own compile, so its line numbers stay its own
    return _bridge('ARGS = __import__("json").loads(%r)\n' % json.dumps(args or {}) + script, path, timeout_s)
