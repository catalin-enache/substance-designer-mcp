"""What the tools share: configuration, the MCP server and its tool decorator (with the
gate on the guide), the bridge to the plugin inside Designer, and the helpers' calls."""

import difflib
import functools
import hashlib
import hmac
import inspect
import json
import math
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import threading
from collections import Counter
from collections.abc import Callable
from textwrap import dedent
from typing import Annotated, Literal, NamedTuple, ParamSpec, TypeVar

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult, InputRequiredResult, ToolAnnotations
from pydantic import AfterValidator, BeforeValidator, Field, JsonValue, WithJsonSchema

from .guide_reading import _AGENT, GUIDE_CODE, _several_agents, _spend

PORT = int(os.environ.get('SD_BRIDGE_PORT', '9877'))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from project_constants import (  # noqa: E402  (the plugin's name and the bridge's messages live there)
    BRIDGE_PROTOCOL,
    DESIGNER_PROCESS,
    NONCE,
    PLUGIN,
    QUEUE_WAIT,
    ROLLED_BACK,
    TAG_ALPHABET,
    TAG_LENGTH,
    TAG_PREFIX,
    TOKEN_FILE,
    Control,
    Json,
    JsonSent,
    Reply,
    Request,
    ScriptRequest,
    new_tag,
)

# Folder holding sbscooker / sbsrender. Override with SD_DESIGNER_BIN_DIR.
DEFAULT_BIN_DIRS = {
    'darwin': ['/Applications/Adobe Substance 3D Designer/Adobe Substance 3D Designer.app/Contents/MacOS'],
    'win32': [r'C:\Program Files\Adobe\Adobe Substance 3D Designer'],
}
EXE = '.exe' if sys.platform == 'win32' else ''


def _find_tool(name: str) -> str | None:
    dirs = [os.environ['SD_DESIGNER_BIN_DIR']] if os.environ.get('SD_DESIGNER_BIN_DIR') else []
    dirs += DEFAULT_BIN_DIRS.get(sys.platform, [])
    for d in dirs:
        path = os.path.join(d, name + EXE)
        if os.path.isfile(path):
            return path
    return shutil.which(name)


SBSCOOKER = _find_tool('sbscooker')
SBSRENDER = _find_tool('sbsrender')

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # mcp_server/
sys.path.insert(0, HERE)  # designer_helpers/, a folder of parts joined into one script
from designer_helpers import source as _helpers_source  # noqa: E402

HELPERS = _helpers_source()


# Claude Code cuts a server's instructions at 4,096 characters (measured: the guide arrived cut
# there), so the instructions only point to get_guide(), whose result arrives in full. Claude Code
# starts this server with every session, so the guide is read on first use: a session started for
# other work never loads it.
INSTRUCTIONS = (
    "Tools for driving the user's Adobe Substance 3D Designer. Do not call get_guide() or any other "
    'tool from this server unless the user asks for work in Designer. Right before your first '
    'Designer tool call in this session, call get_guide() and read the whole result: it is the core '
    "of the guide, with the rules that protect the user's work (Undo, the bridge token, "
    'quitting Designer, snapshots) and the list of its other sections. Then tell the user in one line that you have '
    'read the Designer guide, and continue (if Designer is not running, ask the user to open it). Every later call but '
    'cancel_designer_job takes the next code of the list it ends with, as its guide_code. Each agent reads the guide '
    'itself, a subagent too, and you again after your context was compacted: never write an unused code in a summary, a '
    "note or a subagent's brief. "
    "Before your first script, also read the page that get_guide('scripting') gives, hand back the receipt it ends with, "
    'then tell the user in one line that you have read it. Undo your own work with undo_edits, and only with it.'
)


def _designer_data_dir(home: str | None = None) -> str:
    """Where Designer keeps its log, settings and crash dumps: in the user's home, or, given `home`, in that one: the
    home of its own launch_designer gives a Designer it starts on macOS."""
    if sys.platform == 'darwin':
        base = os.path.join(home or os.path.expanduser('~'), 'Library', 'Application Support')
    elif sys.platform == 'win32':
        base = os.environ.get('LOCALAPPDATA', '')
    else:
        base = os.path.expanduser('~/.local/share')
    return os.path.join(base, 'Adobe', 'Adobe Substance 3D Designer')


class _NoListing(ToolError):
    """pgrep couldn't list Designer's processes: an empty list would read as none running (REVIEW.md SRV-83)."""


def _pgrep() -> subprocess.CompletedProcess[str]:
    """pgrep for Designer's processes: exit code 0 with their IDs, or 1 when none is found. Raises _NoListing when
    pgrep fails (exit code 2 or 3) or can't run."""
    try:
        done = subprocess.run(['pgrep', '-f', DESIGNER_PROCESS], capture_output=True, text=True)
    except OSError as e:
        raise _NoListing("Designer's processes couldn't be listed: %s" % e) from e
    if done.returncode not in (0, 1):
        raise _NoListing(
            "Designer's processes couldn't be listed (pgrep exit code %d: %s)" % (done.returncode, done.stderr.strip())
        )
    return done


def _designer_running() -> bool:
    """True while a Designer process exists (the bridge port closes before the process exits). Raises _NoListing when
    pgrep fails, which isn't none running (REVIEW.md SRV-163)."""
    if sys.platform == 'win32':
        # CSV: the default table cuts image names to 25 characters
        out = subprocess.run(
            ['tasklist', '/FI', 'IMAGENAME eq Adobe Substance 3D Designer.exe', '/FO', 'CSV', '/NH'],
            capture_output=True,
            text=True,
            errors='replace',  # its messages are in the system's language, in a code page the locale may not read
        ).stdout
        return '"Adobe Substance 3D Designer.exe"' in out
    return _pgrep().returncode == 0


class _Server(MCPServer[object]):
    """The MCP server. Before a tool runs, it refuses two kinds of call, so that nothing reaches Designer first:

    - a call of a gated tool without an unused `guide_code` or, for a tool that runs code the caller wrote, by an agent
      that hasn't confirmed the guide's page before a first script (guide_reading.py). The code is spent before the
      arguments are looked at: a call refused for them stays in the agent's context, and a code it left unused would
      still work from there once the guide is gone;
    - a call that gives an argument its tool doesn't have. The refusal, in the SDK's form for a tool's error, names each
      such argument, with its close match among the tool's parameters when there is one. Then it lists the tool's
      parameters. Without it, the SDK's validation of the arguments drops a key no parameter has: a misspelled option
      was never given, and the call ran without it (ROADMAP item 132).

    A name `_tool()` didn't register goes on to the SDK, which refuses an unknown tool. The lifespan result and the
    context are typed `object`: the server has no lifespan of its own, and the context only passes through."""

    def __init__(self, name: str, instructions: str) -> None:
        super().__init__(name=name, instructions=instructions)
        self.parameters: dict[str, list[str]] = {}  # each tool's parameters in order, as _tool() registers the tool
        # the tools that need a guide_code, as _tool() registers them, and whether each needs the page before a first
        # script read too
        self.gated: dict[str, bool] = {}

    async def call_tool(
        self, name: str, arguments: dict[str, Json], context: Context[object, object] | None = None
    ) -> CallToolResult | InputRequiredResult:
        if name in self.gated:
            reader = _spend(arguments.get('guide_code'))
            if self.gated[name]:
                reader.scripting.require()
            _AGENT.set(reader.agent)
        known = self.parameters.get(name)
        if known is not None and (unknown := [key for key in arguments if key not in known]):
            named = []
            for key in unknown:
                close = difflib.get_close_matches(key, known, n=1)
                named.append('%r (did you mean %r?)' % (key, close[0]) if close else repr(key))
            said = (
                'parameter ' + named[0]
                if len(named) == 1
                else 'parameters %s and %s' % (', '.join(named[:-1]), named[-1])
            )
            raise ToolError(
                'Error executing tool %s: no %s: nothing was sent to Designer. Its parameters: %s.'
                % (name, said, ', '.join(known) or 'none')
            )
        return await super().call_tool(name, arguments, context)


server = _Server(name='substance-designer', instructions=INSTRUCTIONS)
_session: dict[str, bool] = {
    # set_link_display reloaded a package, which leaves steps of Designer's own (server_tools/undo.py)
    'package_reloaded': False,
}  # one server process per client session (stdio)


P = ParamSpec('P')
R = TypeVar('R')

# The types of the tools' JSON parameters: a JSON object, and any JSON value. Their schemas are pinned to the ones
# agents saw before these parameters were narrowed to JsonValue, with the description each parameter's annotation adds.
JsonObject = Annotated[dict[str, JsonValue], WithJsonSchema({'additionalProperties': True, 'type': 'object'})]
AnyJson = Annotated[JsonValue, WithJsonSchema({})]


def _array(items: Literal['integer', 'number', 'string'], count: int) -> WithJsonSchema:
    """The schema of a parameter holding `count` values of the JSON type `items`: pydantic would describe a tuple's
    every position, which costs agents more to read. A call with another number is still refused before the tool runs,
    by the tuple type (REVIEW.md SRV-177)."""
    return WithJsonSchema({'type': 'array', 'items': {'type': items}, 'minItems': count, 'maxItems': count})


def _holding_a_pixel(box: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    """Refuses a box that is empty in an image of any size, before anything is sent to Designer (REVIEW.md SRV-379)."""
    x0, y0, x1, y1 = box
    if x1 <= max(x0, 0) or y1 <= max(y0, 0):
        raise ValueError(
            '%s holds no pixel: give two corners, not a width and a height: x1 greater than x0 and than 0, '
            'y1 greater than y0 and than 0' % list(box)
        )
    return box


# The parameters of a fixed number of values (REVIEW.md SRV-177)
XY = Annotated[tuple[float, float], _array('number', 2)]  # [x, y], [dx, dy], [right, up]
Four = Annotated[tuple[float, float, float, float], _array('number', 4)]  # a rect, a crop's fractions
Box = Annotated[  # [x0, y0, x1, y1] in pixels
    tuple[int, int, int, int], AfterValidator(_holding_a_pixel), _array('integer', 4)
]
Pixel = Annotated[tuple[int, int], _array('integer', 2)]  # [x, y] in pixels
Link = Annotated[tuple[str, str], _array('string', 2)]  # [to_node, input]
T = TypeVar('T')


def _empty_is_none(value: object) -> object:
    """[] for an optional parameter of a fixed number of values: not given, as a client filling optional fields with
    empty values means it (REVIEW.md SRV-178; SRV-147 for strings)."""
    return None if value == [] else value


NoneIfEmpty = Annotated[T | None, BeforeValidator(_empty_is_none)]  # an optional XY, Four or Box: None, or []

# Marks a parameter that names the graph a call works on, and means the one open in Designer's UI when left out. Once
# several agents work, _tool() refuses a call that leaves it out: each one's open_graph changes which graph is open
OPEN_GRAPH = 'left out, the open graph'

# The parameters that mean one thing in several tools, with the description their schema shows
_GRAPH = (
    "The graph's identifier, or its address, such as pkg:///mats/wall (default: the graph open in Designer's UI, while "
    'you are the only agent).'
)
Graph = Annotated[str | None, Field(description=_GRAPH), OPEN_GRAPH]
# For a tool that only reads, whose calls go through _read_step: find_graph(library=True) finds the library's graphs too.
# describe_graph says this in fewer words of its own, the rest being in GUIDE.md, Reading graphs
GraphToRead = Annotated[
    str | None,
    Field(
        description=_GRAPH + " Or a graph of Designer's library, to see how Adobe built it: its definition, as "
        "search_nodes gives it ('bevel', 'invert.sbs/invert_grayscale'), or an instance of it, as describe_graph lists "
        "it ('instance:bevel'). A graph of the user's with that name comes first."
    ),
    OPEN_GRAPH,
]
GraphOrPath = Annotated[
    str | None,
    Field(
        description="A graph's identifier or address, or the package's file path (default: the graph open in "
        "Designer's UI, while you are the only agent)."
    ),
    OPEN_GRAPH,
]
Output = Annotated[
    str | None,
    Field(
        description="Which of the node's outputs (default: the one tagged base colour, else the first; the result says "
        'which).'
    ),
]
ViewOutput = Annotated[
    str | None,
    Field(
        description="Which of view_node's outputs (default: the one tagged base colour, else the first; the result says "
        'which).'
    ),
]
TileSize = Annotated[
    int, Field(description="Each tile's longest side in pixels, at most (a larger image is scaled down).")
]
Port = Annotated[
    int | None,
    Field(description="The Designer on that bridge port (launch_designer's port); this server's when omitted."),
]
GuideCode = Annotated[str, Field(description=GUIDE_CODE)]  # the parameter _tool() adds
NO_GRAPH = (
    "Not run: pass %s='<the graph>'. Another agent works here too, or you read the guide again without your last_code, and "
    "so the open graph may be one you don't mean. designer_status names the open graph."
)


def _not_finite(value: JsonSent, where: str) -> tuple[str, float] | None:
    """The first number in `value`, its lists and dicts walked, that isn't finite, and where it is; or None. `value` is
    one of a tool's arguments, a JSON value once they are validated."""
    items: list[tuple[str, JsonSent]]
    if isinstance(value, float):
        return None if math.isfinite(value) else (where, value)
    if isinstance(value, dict):
        items = [('%s[%r]' % (where, k), v) for k, v in value.items()]
    elif isinstance(value, (list, tuple)):
        items = [('%s[%d]' % (where, i), v) for i, v in enumerate(value)]
    else:
        return None
    for inner, v in items:
        found = _not_finite(v, inner)
        if found:
            return found
    return None


def _tool(
    *,
    read_only: bool,
    destructive: bool,
    idempotent: bool,
    open_world: bool,
    scripting: bool = False,
    gated: bool = True,
    finite: bool = True,
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """server.tool(), with the parameter `guide_code` added to the tool's own, first and required: the server refuses a
    call without an unused code before the tool runs (`_Server`). The tool's function has no such parameter, so it is
    called from Python without one. Once several agents have used a code, a gated tool's call that leaves out a
    parameter marked OPEN_GRAPH is refused too (NO_GRAPH). `scripting`: for a tool that runs code the caller wrote, the
    server also refuses the call until the agent confirmed the guide's page before a first script. `gated=False` for a
    tool that must work without a code.
    `finite`: a number that isn't (JSON's
    1e999, Infinity, NaN, which the arguments' validation turns into inf and nan) is refused by where it is. No
    parameter is meant to take one, and a nan written into a helper call with %r would be a name Designer doesn't know
    (REVIEW.md SRV-119). False for a tool that sends its values as JSON. It also records the tool's parameters in
    `server.parameters`, by which the server refuses an argument the tool doesn't have (`_Server`).

    `read_only`, `destructive`, `idempotent` and `open_world` are the tool's four MCP hints:

    - `read_only`: the call changes none of the user's graphs, packages or files, not even while it runs, and nothing
      else they see, such as Designer's view, the editor's graph or the clipboard. A package the tool makes for itself
      and unloads isn't the user's, nor is a library package it opens to read (`describe_node` leaves it open). A tool
      that adds a temporary node to the user's graph isn't read-only: the graph changes while the call runs, and a
      library package can stay marked modified (DECISIONS.md, Library packages). The undo step a read-only tool's call
      can make (`describe_node`'s, `search_nodes`') isn't a change: it holds a temporary package and what was made in
      it, made and removed within the call, and `undo_edits` undoes it along the way, uncounted. It changes no graph,
      though, like any step, it clears Designer's Redo list.
    - `destructive`: the call can overwrite or remove the user's work or files. A change of the view, of the editor's
      graph or of the clipboard's text, put back, isn't one.
    - `idempotent`: a second call with the same arguments leaves the user's work as the first did.
    - `open_world`: True only for the two code tools, whose code can reach anything. The others talk only to the local
      Designer.

    The tool's description is its docstring cleaned by `inspect.getdoc`. The SDK would send the raw `__doc__`, which
    Python 3.13 strips of its common indentation but not of an empty first line, nor of the newline before closing
    quotes on a line of their own."""
    hints = ToolAnnotations(
        read_only_hint=read_only,
        destructive_hint=destructive,
        idempotent_hint=idempotent,
        open_world_hint=open_world,
    )

    def decorate(fn: Callable[P, R]) -> Callable[P, R]:
        signature = inspect.signature(fn)
        graph = next(
            (p.name for p in signature.parameters.values() if OPEN_GRAPH in getattr(p.annotation, '__metadata__', ())),
            None,
        )

        @functools.wraps(fn)
        def checked(*args: P.args, **kwargs: P.kwargs) -> R:
            if finite:
                for name, value in signature.bind_partial(*args, **kwargs).arguments.items():
                    found = _not_finite(value, name)
                    if found:
                        raise ToolError("%s is %r, which isn't a finite number: nothing was sent to Designer" % found)
            return fn(*args, **kwargs)

        @functools.wraps(fn)
        def coded(guide_code: str, *args: P.args, **kwargs: P.kwargs) -> R:
            # _Server.call_tool has taken the code. The graph is looked at here, as the SDK passes it: by name, and None
            # for the string 'null'
            if graph and not kwargs.get(graph) and _several_agents():
                raise ToolError(NO_GRAPH % graph)
            return checked(*args, **kwargs)

        register = server.tool(annotations=hints, description=inspect.getdoc(fn))
        server.parameters[fn.__name__] = list(signature.parameters)
        if gated:
            code = inspect.Parameter('guide_code', inspect.Parameter.POSITIONAL_OR_KEYWORD, annotation=GuideCode)
            # what the SDK makes the tool's schema from
            vars(coded)['__signature__'] = signature.replace(parameters=[code, *signature.parameters.values()])
            server.parameters[fn.__name__].insert(0, code.name)
            server.gated[fn.__name__] = scripting
            register(coded)
        else:
            register(checked)
        return checked

    return decorate


def _output_note_in(text: str) -> str | None:
    """The helpers' line saying which of several outputs was taken, when none was named (REVIEW.md HLP-65)."""
    found = re.search(r'^no output given: .*$', text, re.M)
    return found.group(0) if found else None


# The tag that makes a call's undo step its own: project_constants.py's TAG_PREFIX, TAG_ALPHABET and TAG_LENGTH, and
# its new_tag
TAG_FORM = '%r, then %d random characters of %r' % (TAG_PREFIX, TAG_LENGTH, TAG_ALPHABET)  # for the docs
# The rollback _with_undo sends, run inside Designer, read once as the helpers are
ROLLBACK_FILE = os.path.join(HERE, 'designer_rollback.py')
with open(ROLLBACK_FILE, encoding='utf-8') as _file:
    ROLLBACK = _file.read()
ROLLBACK_LIMIT_S = 60  # s at most for an undo to land: a safety net (2000 added nodes took 2.9 s)
ROLLBACK_LINE = 'ROLLBACK='  # starts the line of a failed call's output saying what its rollback did
KEPT_LINE = 'KEPT='  # starts a helper's line saying what a failed call left changed, unless the rollback took it back
UNDONE = (
    "Designer's Undo %s, with its edits. What the call did that the step doesn't hold stays, such as a file it wrote, "
    'and its package may still show as modified.' % ROLLED_BACK
)
# A read's (SessionStep): no edits of its own, but a temporary node added to the user's graph or a value set and put
# back can leave the package marked modified (REVIEW.md SRV-268, SRV-270; DECISIONS.md, Library packages). A read `apart`
# from the user's packages says nothing: what its step held was its own
READ_UNDONE = "Designer's Undo %s, and the package it worked in may still show as modified." % ROLLED_BACK
NOT_LANDED = (
    "Designer's Undo of what the call had done before it failed was sent, but wasn't seen landing (%s): look with "
    "describe_graph or diff_graph before anything else, and don't undo again."
)
NOT_RUN = "The call's rollback couldn't run (%s)."  # why, after what a helper said stays changed


class SessionStep(NamedTuple):
    """The undo step of one call this session wrapped (_with_undo): its name, the call's label and tag, whether it is an
    edit's, whether undo_edits undid it, the agent that made the call (guide_reading.py, Reader.agent), and whether it is
    a read's that changes nothing in the user's packages: it works in a package it makes and unloads, or only opens one
    of Designer's library (_read_step). undo_edits counts edits alone. A
    read's step (a temporary node added and removed, a value set and put back) changes nothing once the call ends, so
    undo_edits undoes it on the way. A step undone counts again once a Redo lists it (designer_rollback.undo_session)."""

    name: str
    edit: bool
    undone: bool = False
    agent: object | None = None
    apart: bool = False


# The undo steps of the calls of all this session's agents, oldest first: every call _with_undo wraps, whether or not it
# made a step. The server is one session's (stdio), so a reconnect starts with none. undo_edits marks those it undoes,
# which stay, and drops the caller's others that Designer's history no longer holds (server_tools/undo.py)
STEPS: list[SessionStep] = []
STEPS_LOCK = threading.Lock()  # held to change STEPS, as two agents' calls run in two threads


def _with_undo(code: str, label: str, edit: bool = True, apart: bool = False) -> str:
    """The script that runs `code` in Designer as one undo step, named `label` and a tag of its own (new_tag), the
    name remembered in STEPS with the calling agent (`edit` False for a read's call, `apart` True for one apart from the
    user's packages: SessionStep). If `code` raises, once the step has committed (an undo inside its group does nothing), the
    script runs the rollback (designer_rollback.py) in a scope of its own, prints what it did on a ROLLBACK_LINE of its
    own, after a newline, and raises the error again. The SystemExit of sys.exit(), sys.exit(0) or sys.exit(None) is a
    normal end, as the plugin's _run ends it too: it is raised again with no rollback. Any other exit is rolled back. How
    the step and the rollback run:

    - the step's transaction is opened and committed by sd's public SDHistoryUtils.newTransaction and
      commitTransaction, the functions UndoGroup calls, which raise on a refused open or commit. Nothing traced comes
      between `code`'s end and the commit, so the plugin's abort (a timeout, a cancel), which lands at a traced event,
      can't skip the commit. The script's own frame stops being traced (its f_trace None) first. Python's tracing is
      off around the open, and the plugin's tracer is put back before `code` runs; a refused open raises before it,
      and the plugin puts its tracer back after the job. Tracing is turned off again before the commit, and left
      off. Through UndoGroup, an abort landing in sd's Python after `code`'s last
      line skipped the commit, and the transaction stayed open, taking in every later change (REVIEW.md SRV-273,
      SRV-276; designer_rollback.py's docstring);
    - the rollback runs untraced, so that no abort of the plugin's stops it halfway; the plugin puts its tracer back
      after the job;
    - what the script needs after `code` is bound before `code` runs, as `code` shares its globals and may rebind
      print, exec or compile (`from re import *` does: REVIEW.md SRV-253). sys.settrace is bound too, so that turning
      tracing off before the commit imports nothing: Designer's __import__, a builtin named __feature_import__, runs
      Python (feature_import, in a loader.py), where the abort landed and the commit was skipped (measured 2026-11-25,
      the batch category's timeout check);
    - an error of the rollback's is said as its state ('failed: ...'), never raised in place of `code`'s. roll_back
      catches its own, but the module's imports and classes run before it, unguarded there (REVIEW.md SRV-257), so the
      script guards the whole rollback;
    - the state is printed on one line, its whitespace collapsed, as _failure reads it to the end of its line and an
      error's text can span several (PySide6's list signatures below: REVIEW.md SRV-258)."""
    tagged = label + new_tag()
    with STEPS_LOCK:
        STEPS.append(SessionStep(tagged, edit, agent=_AGENT.get(), apart=apart))
    return dedent("""\
        import builtins as _builtins
        import sys as _sys
        from sd.api.sdhistoryutils import SDHistoryUtils as _mcp_history
        _step = %r
        _sys._getframe().f_trace = None
        _mcp_settrace, _mcp_tracer = _sys.settrace, _sys.gettrace()
        _mcp_settrace(None)
        _mcp_history.newTransaction(_step)
        _mcp_settrace(_mcp_tracer)
        try:
            exec(compile(%r, __file__, "exec"), globals())
        except BaseException as _raised:
            _mcp_settrace(None)
            _mcp_history.commitTransaction()
            if _builtins.isinstance(_raised, _builtins.SystemExit) and _raised.code in (None, 0):
                raise
            try:
                _rollback = {}
                _builtins.exec(_builtins.compile(%r, %r, "exec"), _rollback)
                _state = _rollback["roll_back"](%r, %r)
            except BaseException as _error:
                _state = "failed: " + _builtins.type(_error).__name__ + ": " + _builtins.str(_error)
            _builtins.print("\\n" + %r + " ".join(_state.split()))
            raise
        else:
            _mcp_settrace(None)
            _mcp_history.commitTransaction()
    """) % (tagged, code, ROLLBACK, ROLLBACK_FILE, tagged, ROLLBACK_LIMIT_S, ROLLBACK_LINE)


def _failure(output: str, error: str, code: str = '') -> tuple[str, str]:
    """A failed call's output without the rollback's line and the helpers' KEPT_LINE lines, and its error saying what
    the rollback did (designer_rollback.roll_back). The rollback's line is the last ROLLBACK_LINE printed after a
    newline (_with_undo), so a line of the script's own, or one it left unfinished, can't hide it (REVIEW.md SRV-255).
    `code` is the script sent, which names the call's step on its `_step = ...` line, opened with newTransaction:

    - 'undone': that Designer's Undo took back the call's step (UNDONE; READ_UNDONE for a read's; nothing for a read's
      apart from the user's packages), and the step is dropped from STEPS, as nothing is left to undo (REVIEW.md SRV-269);
    - 'not landed: <why>': to look before anything else (NOT_LANDED);
    - 'failed: <why>': the error as it was, then what a helper said stays changed, then why the rollback couldn't run
      (NOT_RUN);
    - 'not ours', or no rollback: the error as it was, then what a helper said stays changed, if anything."""
    lines = list(re.finditer(r'\n%s(.*)' % re.escape(ROLLBACK_LINE), output))
    state: str = lines[-1].group(1) if lines else ''
    if lines:
        output = output[: lines[-1].start()] + output[lines[-1].end() + 1 :]
    kept: list[str] = re.findall(r'^%s(.*)$' % re.escape(KEPT_LINE), output, re.M)
    output = re.sub(r'^%s.*\n?' % re.escape(KEPT_LINE), '', output, flags=re.M)
    word, _, why = state.partition(': ')
    if word == 'undone':
        with STEPS_LOCK:
            step = next((step for step in reversed(STEPS) if '\n_step = %r\n' % step.name in code), None)  # the newest
            if step is not None:
                STEPS.remove(step)
        if step is None or step.edit:
            notes = [UNDONE]
        elif step.apart:
            notes = []
        else:
            notes = [READ_UNDONE]
    elif word == 'not landed':
        notes = [NOT_LANDED % why]
    elif word == 'failed':
        notes = [*kept, NOT_RUN % why]
    else:
        notes = kept
    if not notes:
        return output, error
    return output, ' '.join([_sentence(error.rstrip())] + [_sentence(note) for note in notes])


HELPERS_CACHE = '_%s_helpers' % PLUGIN  # the attribute of Designer's sys keeping the helpers compiled (_helpers_start)


def _helpers_start(helpers: str) -> str:
    """The start of a job that runs `helpers`, the helpers' text: it runs their code in the job's own scope, and
    compiles it only when Designer keeps none compiled from that text in the same way. Designer keeps the code in its
    sys module, under HELPERS_CACHE, with the sha256 of what compile() is given: the text, the file name and the mode.
    It keeps only the latest version. Other helpers, after an edit of the helpers or from another server, are compiled
    again in their place, and so are the same ones that an earlier version of this start compiled in another way
    (REVIEW.md SRV-364). Each job runs the code again, in its own scope, so nothing a job defines reaches the next.
    Only the code stays, and it holds none of a job's objects.

    In a traceback, the helpers' frames name the file <helpers>, at their own lines. Compiling the helpers took 0.29 s
    in Designer 16.1.0, and running their code 0.02 to 0.04 s. A job running only the helpers took 0.55 s from the
    server, and 0.27 s with them kept (measured 2026-12-13)."""
    args = '%r, "<helpers>", "exec"' % helpers  # compile()'s arguments as the job gives them, all of them in the key
    return dedent("""\
        import sys as _mcp_sys
        _mcp_helpers = getattr(_mcp_sys, %(cache)r, None)
        if _mcp_helpers is None or _mcp_helpers[0] != %(key)r:
            _mcp_helpers = %(key)r, compile(%(args)s)
            setattr(_mcp_sys, %(cache)r, _mcp_helpers)
        exec(_mcp_helpers[1], globals())
    """) % {'cache': HELPERS_CACHE, 'key': hashlib.sha256(args.encode('utf-8')).hexdigest(), 'args': args}


HELPERS_START = _helpers_start(HELPERS)  # built once, as the server reads the helpers once


def _helpers_call(call: str) -> str:
    """A job's script: the helpers' start (HELPERS_START), a blank line, then `call`."""
    return HELPERS_START + '\n' + call + '\n'


OTHER_PROTOCOL = (
    'The %s plugin in Designer speaks another bridge protocol than this server (they are different versions); '
    'nothing was sent. Re-run install.py, then restart Designer: quit_designer and launch_designer for one an agent '
    "started; the user's, ask them to save, close and reopen it. If the server is the older one, the user reconnects "
    '/mcp.' % PLUGIN
)


class _Refused(ToolError):
    """A Designer's plugin answered, but refused the request (its reply's ok is false, e.g. 'invalid token') or speaks
    another bridge protocol: starting or waiting for another Designer wouldn't help."""


def bridge_answer(token: str, nonce: str, port: int, body: bytes) -> bytes:
    """The answer to the plugin's greeting (plugin docstring): HMAC(token) over the nonce, the port connected to and
    the request's bytes as sent, so it can't be passed on to a plugin on another port or with another request
    (REVIEW.md SRV-82, PLG-32)."""
    message = b'%s\n%d\n' % (nonce.encode('ascii'), port) + body
    return hmac.new(token.encode('utf-8'), message, hashlib.sha256).hexdigest().encode('ascii')


def _exchange(sock: socket.socket, token: str, request: Request, port: int) -> bytes:
    """The bridge protocol (plugin docstring): read the greeting, send the answer (an HMAC of the nonce, the port and
    the request's bytes) on a line before those bytes, instead of the token itself, and return the raw reply bytes. A
    greeting of another protocol gets nothing."""
    hello = b''
    while not hello.endswith(b'\n'):
        chunk = sock.recv(1024)
        if not chunk:
            raise ConnectionResetError('closed before the greeting')
        hello += chunk
    greeting: Json = json.loads(hello.decode('utf-8'))  # checked next
    if not isinstance(greeting, dict):
        raise ValueError("not the bridge's greeting")
    # the protocol first: another one's greeting may hold no nonce (REVIEW.md SRV-88)
    if greeting.get('protocol') != BRIDGE_PROTOCOL:
        if 'protocol' not in greeting and 'nonce' not in greeting:  # no bridge's, of any version (REVIEW.md SRV-95)
            raise ValueError("not the bridge's greeting")
        raise _Refused(OTHER_PROTOCOL)  # a Designer answering (REVIEW.md SRV-85)
    nonce = greeting['nonce']
    if not isinstance(nonce, str) or not NONCE.fullmatch(nonce):  # nothing signed with it (REVIEW.md SRV-94)
        raise ValueError("not the bridge's greeting")
    body = json.dumps({key: value for key, value in request.items() if key != 'auth'}).encode('utf-8')
    sock.sendall(bridge_answer(token, nonce, port, body) + b'\n' + body)
    sock.shutdown(socket.SHUT_WR)
    data = b''
    while chunk := sock.recv(65536):
        data += chunk
    return data


def _send(request: Request, wait: float, port: int | None = None) -> Reply:
    """Send one JSON request to the plugin on `port` (this server's PORT by default) and return its reply dict."""
    try:
        with open(TOKEN_FILE) as f:
            token = f.read().strip()
    except FileNotFoundError as e:
        raise ToolError('No bridge token found. Is the %s plugin loaded in Designer?' % PLUGIN) from e
    try:
        port = PORT if port is None else port
        with socket.create_connection(('127.0.0.1', port), timeout=wait) as s:
            data = _exchange(s, token, request, port)
    except ConnectionRefusedError as e:
        raise ToolError(
            'Designer is not reachable: if it is closed, ask the user to open it (the %s plugin loads on startup).'
            % PLUGIN
        ) from e
    except TimeoutError as e:
        raise ToolError(
            'No reply from Designer after %ds. It may be busy with a long call; '
            'try cancel_designer_job or check Designer.' % wait
        ) from e
    except (OSError, ValueError, KeyError, TypeError) as e:
        # reset mid-quit or mid-start, or something that isn't the bridge on the port (REVIEW.md PLG-23)
        raise ToolError('Designer is not reachable (%s: %s).' % (type(e).__name__, e)) from e
    try:
        reply: Reply = json.loads(data.decode('utf-8'))
        return reply
    except ValueError as e:
        raise ToolError('Designer closed the connection without a reply (it may be starting or quitting).') from e


# How many control requests of each kind this server has sent. A tool that runs several jobs looks at its 'cancel' before
# each one: the plugin cancels what runs or waits, so one that comes between two jobs finds nothing to cancel, and the
# next job would run (measured, 2026-12-15). One that another server sends then goes unseen
CONTROLS: Counter[Control] = Counter()


def _control(cmd: Control, wait: float, port: int | None = None) -> str:
    """A control request ('status', 'cancel') and its output; a refusal raises _Refused with the
    plugin's error instead of reading as an answer (REVIEW.md SRV-33)."""
    CONTROLS[cmd] += 1
    reply = _send({'cmd': cmd}, wait=wait, port=port)
    if not reply.get('ok'):
        raise _Refused('Designer refused the %r request: %s' % (cmd, reply.get('error') or 'no reason given'))
    return reply.get('output', '')


def _bridge(
    code: str, path: str | None = None, timeout: float | None = None, wait: float | None = None, port: int | None = None
) -> str:
    # timeout: seconds before the plugin aborts the script (None = no limit)
    # wait: seconds to wait for a reply, for a job that may start late or not at all (None = as long as it may take)
    # port: the plugin's port (None = this server's PORT; launch_designer, designer_status and quit_designer take one)
    request: ScriptRequest = {'code': code, 'path': path}
    if timeout:
        request['timeout'] = timeout
    # wait for the plugin's queue and the script itself, or a job we gave up on could start later
    reply = _send(request, wait=QUEUE_WAIT + (timeout or 900) + 60 if wait is None else wait, port=port)
    text = reply['output']
    if not reply['ok']:
        text, error = _failure(text, reply['error'], code)
        text += '\n--- ERROR ---\n' + error
    return text or '(no output)'


def _server_versions() -> str:
    from importlib.metadata import PackageNotFoundError, version

    def of(dist: str) -> str:
        try:
            return version(dist)
        except PackageNotFoundError:
            return '?'

    # agents run their scripts with this Python, by this path, and import the libraries listed: the last four are only
    # for those scripts (requirements.txt; the user, 2026-12-18). The path is the one the server started with, never
    # resolved: a venv's python is a link to uv's own Python, which lacks the venv's libraries
    libraries = ('mcp', 'pillow', 'numpy', 'scipy', 'scikit-image', 'opencv-python-headless', 'matplotlib')
    return 'MCP server: Python %s (%s), %s' % (
        platform.python_version(),
        sys.executable,
        ', '.join('%s %s' % (dist, of(dist)) for dist in libraries),
    )


def _local_path(path: str | None) -> str | None:
    """A path as the user meant it: relative to this server's working directory, ~ expanded.
    Designer would resolve a relative path against its own working directory (REVIEW.md SRV-27)."""
    return os.path.abspath(os.path.expanduser(path)) if path else path


def _edit(call: str, label: str) -> str:
    # Quick edits run inside one undo step, like execute_designer_code. The limit only stops a
    # hang: a big apply_edits batch or a first use of many library packages can take minutes
    return _checked(_bridge(_with_undo(_helpers_call(call), label), '<quick edit>', 300))


def _read_step(call: str, label: str) -> str:
    """The answer of a call that changes nothing in the user's packages, but may open one of Designer's library or make
    one it unloads. It runs in one undo step of its own, a read's: Designer's own steps of it, 8 or 9 for describe_node,
    were taken for someone else's by undo_edits (REVIEW.md SRV-265). A call that opens and makes none leaves no step, and
    the Redo list as it was (measured 2026-12-28; the undo checks, which describe a graph between an Undo and its
    Redo)."""
    return _checked(_bridge(_with_undo(_helpers_call(call), label, edit=False, apart=True), timeout=60))


def _sentence(text: str) -> str:
    """`text` ending in one stop: its own (. ? !), or a period: for a message a sentence of the caller's goes on after
    (REVIEW.md SRV-114, SRV-117)."""
    return text if text.endswith(('.', '?', '!')) else text + '.'


def _checked(text: str) -> str:
    # Turn a Designer-side traceback into a clean tool error
    if '--- ERROR ---' in text:
        raise ToolError(text.strip().splitlines()[-1])
    return text
