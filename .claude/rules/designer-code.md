---
paths:
  - "mcp_server/**/*"
  - "plugin/**/*"
  - "client/**/*"
  - "project_constants.py"
  - "designer_preferences.py"
  - "tests/test_all_tools/common.py"
---

# The server, the helpers, the plugin and the bridge

How the code that reaches Designer is laid out, and how a change reaches it (AGENTS.md, Deploying and diagnosing,
points here). How they fit together: README.md, How it works.

- **How changes reach Designer:** `server.py`, `server_tools/`, `designer_helpers/`, `designer_rollback.py` and
  `designer_preferences.py` changes take effect when the MCP server restarts. The server reads the helpers and the
  rollback once. It sends the helpers with the calls that use them, and the rollback with each call it wraps in an
  undo step and with `undo_edits`. The user reconnects in `/mcp`, or test with a fresh MCP client such
  as the self-test. **Plugin** changes must be copied into Designer's plugin folder (re-run `install.py`; paths in
  README.md, Install) and need a **Designer restart**: for a Designer an agent started, `quit_designer` then
  `launch_designer` without asking (say that you did); for the user's, ask them to save, close and reopen it.
- **The helpers** (`mcp_server/designer_helpers/`) are parts joined into one script (README.md, How it works). A part
  imports what it uses from other parts (`from .core import find_graph`), for PyCharm and readers; `part_source()` drops
  those lines. `tests/unit/test_designer_helpers.py` fails on a missing, extra or misplaced import, a name no part
  defines, and a part file not in `PARTS`. Code needing the helpers' text takes it from `designer_helpers.source()`,
  never from one file. A part that takes only the standard library's names from the others (`state3d`) also runs
  outside Designer, as a module of its own: `designer_helpers.standalone()`, for its unit tests and the self-test's
  checks of it.
- **The server** (`mcp_server/server.py`) only starts it and re-exports the names of `mcp_server/server_tools/`, one
  module per area (`core` holds the bridge and the `_tool` decorator; a new module goes into `MODULES` in its
  `__init__.py`). Its unit tests patch a name with `patch_server` (`.claude/rules/unit-tests.md`).
- The server (`server_tools/guide_reading.py`) loads the guide from `mcp_server/GUIDE.md`: keep it there. Its
  instructions (`INSTRUCTIONS` in `server_tools/core.py`) must stay under 4,096 characters. Every call but
  `cancel_designer_job` and the reading of the guide's core is refused without an unused code of the list that the core
  ends with. `_tool` adds that parameter, `guide_code`, to every tool but two: `get_guide` has it as a parameter of its
  own, and `cancel_designer_job` has none. `_Server.call_tool` takes the code before the tool runs. The two code tools
  also refuse until the same agent has read the page before a first script and handed back its receipt. That page is
  GUIDE.md's text from `# Scripting` to its first `##` heading. Each `##` section after it is read by its name, when the
  core's list or the page's says. Unit tests check all of this. Why codes, what else the server knows by them, and what
  they can't do: `guide_reading.py`'s docstring.
- **A tool that works on the graph open in Designer's editor when its call names none** marks that parameter with
  `OPEN_GRAPH`, as the shared `Graph` does (`server_tools/core.py`): `_tool` then refuses a call without it once several
  agents work. `tests/unit/test_graph_named.py` finds a tool that lacks the mark.
- **The bridge protocol** is defined in the plugin's docstring. `server_tools/core.py`, `client/sd_run.py` and the
  self-test's `raw_request` (`tests/test_all_tools/common.py`) all speak it: change them together with the plugin,
  and raise `BRIDGE_PROTOCOL` (`project_constants.py`) and the plugin's `PROTOCOL` with any change to it. Its messages' types (`Request`,
  `Reply`, `Greeting`) are defined once, in `project_constants.py`; the plugin, which can't import it, has its own
  `Reply` and reads requests as plain JSON.
- **The plugin's name** (`sd_claude_bridge_kve`, also its folder names and the token file
  `~/.sd_claude_bridge_kve_token`) is defined once, in `project_constants.py`; the plugin takes it from its own folder.
  To rename: change `PLUGIN` there, rename both `plugin/<name>` folders, update README.md, GUIDE.md and this file, and
  add the old name to `install.py`'s clean-up of old copies. `tests/unit/test_constants.py` fails on anything missed.
- Environment variables `SD_DESIGNER_BIN_DIR`, `SD_DESIGNER_APP`, `SD_DESIGNER_LOG`, `SD_SNAPSHOT_DIR`,
  `SD_BRIDGE_PORT`: README.md, Configuration. A port change must reach the plugin (Designer's environment) and the
  server alike.
