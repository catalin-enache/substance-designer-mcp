# Substance Designer MCP

Lets Claude Code, in a terminal or in Claude Desktop's Code tab, drive a running **Adobe
Substance 3D Designer**: run Python with the full `sd` API inside Designer, build and edit
graphs, preview and measure any node, take screenshots of Designer's panels (including the 3D
view), expose parameters, and render or export the results. No Automation Toolkit (`pysbs`)
needed.

Tested with Designer 16.1.0 on macOS. Windows uses the same code with Windows default paths,
but hasn't been tested yet. How the pieces fit together: [How it works](#how-it-works).

**Documents:** this README is for people (what it does, install, configure, troubleshoot).
[mcp_server/GUIDE.md](mcp_server/GUIDE.md) is for the AI agent driving Designer (its rules, how to work, Designer
pitfalls), [AGENTS.md](AGENTS.md) for an agent changing this project; the
server serves the guide to the agent through `get_guide`. Each tool's exact parameters are described in its
schema, written in `mcp_server/server_tools/`.

## What you can ask for

Once installed, ask Claude things like "build a trim sheet for this reference", "why does this
node look wrong?", "expose the wear amount and render three variations", or "show me the
material in the 3D view". [examples/build_dwarf_trimsheet.py](examples/build_dwarf_trimsheet.py)
is a full example: a 2048² stone + wood trim sheet built entirely through this bridge.

Claude may split the work across several agents. Each one has to read the guide itself, and again once its context was
compacted: every later call but `cancel_designer_job`'s takes a code that the guide gave, and each code works once. The
agents share one Designer, and each can change which graph is open in it. So a call that would work on the open graph then
has to name its graph. Each agent takes back its own steps, and the main one can also take back another's.

Use Sonnet or Opus for Designer work: after a compaction, Haiku can go on without the guide.

## How it works

There are two programs, plus Designer's own command-line tools:

```
 Claude Code (MCP client)
      │  MCP over stdio: tool calls in, text and images back
      ▼
 MCP server ─ mcp_server/server.py + server_tools/ + designer_helpers/
 (a separate Python 3.13 process in mcp_server/venv, started by Claude Code)
      │                                         │
      │  JSON over TCP 127.0.0.1:9877            │  runs as needed
      │  (token-signed request: code, timeout)   ▼
      ▼                                     sbscooker / sbsrender
 sd_claude_bridge_kve plugin                (Designer's command-line tools:
 (inside Designer, in Designer's Python)     .sbs → .sbsar → image files)
      │  runs the code on Designer's main thread
      ▼
 Designer's own Python API (`sd`): graphs, nodes, parameters, rendering, UI
```

| Part | Runs where | What it does |
|---|---|---|
| **sd_claude_bridge_kve plugin** (`plugin/sd_claude_bridge_kve`) | Inside Designer, loaded at startup | A small, generic script runner. It listens on `127.0.0.1:9877`, checks that each request is signed with the secret token, queues the Python code it receives, runs it on Designer's main thread (the only place the `sd` API may be used), and sends back the printed output or the error. It also enforces timeouts, answers `status` / `cancel` while a script runs, and knows nothing about MCP or the individual tools. On macOS it also keeps Designer at full speed while a script runs: macOS slows an app that is hidden or minimized, and tools then took 2 to 5 times as long (measured on an M1 Max). Between scripts macOS slows Designer as it likes. The Mac may still go to sleep, also while a script runs. |
| **MCP server** (`mcp_server/server.py`, the entry point; the code in `mcp_server/server_tools/`) | Its own process, started by Claude Code | Defines the 41 tools Claude sees, one module per area (`core.py`: configuration, the bridge connection and the tool decorator; `edits.py`, `views.py`, `output.py`...: the tools; `mcp_server/function_compiler.py`, pure Python, turns `set_function`'s expression into Designer's function nodes, every name and type checked before anything is built, and compiles the copy of a function in which `node_stats` reads its steps; `mcp_server/library_functions.py` reads, in Designer's own files, the functions of its library that an expression can call; `mcp_server/library_listing.py` writes what `search_nodes` and `describe_node` say of them; `mcp_server/designer_api.py` reads the classes, the methods, the functions and the documentation pages of Designer's own Python API in your install's files, for `search_api`; `mcp_server/api_map.py` lists needs that no tool covers, each with what in that API does it; `mcp_server/function_text.py` writes such nodes back as that expression; `mcp_server/function_shown.py` gives `describe_graph` the text a function was built from, when it compiles back to the nodes read or the compiler refuses it, or else that one, when it compiles back to them; `mcp_server/function_changes.py` replaces pieces of that text, the `changes` of `set_function` and `set_fx_map`; `mcp_server/function_diff.py` says what changed in a function between two versions of a package, for `diff_graph`; `mcp_server/fx_map_list.py` writes an FX-Map's graph as the node list `describe_graph` shows, and works out what `set_fx_map` changes to make the graph match a list; `mcp_server/sbs_xml.py` holds what the modules reading a `.sbs` file share). Its instructions to Claude are one short paragraph (MCP clients cut long ones; the limit is in [`.claude/rules/designer-code.md`](.claude/rules/designer-code.md)): leave the Designer tools alone unless you ask for Designer work; right before the first Designer tool call, call `get_guide()`, which returns the core of [mcp_server/GUIDE.md](mcp_server/GUIDE.md); before its first script, read the page that `get_guide('scripting')` gives; and undo its own work with `undo_edits` only. The core ends with a list of codes: every call but `cancel_designer_job` and the reading of the core takes one, and each works once. So each agent reads the core itself, a subagent too, and the same agent again once its context was compacted. The page before a first script ends with a receipt, and the tools that run scripts refuse until Claude hands it back (`guide_reading.py`). The page lists the guide's sections on the sd API and Qt, which Claude reads as it needs them. Sessions started for other things never load the guide. Each tool does one or more of: send Python code to the plugin (most tools), run Designer's command-line tools (`render_sbs`, `sbsar_info`), or do the work itself outside Designer (decoding pixels, building preview images, reading a photo's palette, comparing `.sbs` files, reading the log, editing files for portals). |
| **Designer helpers** (`mcp_server/designer_helpers/`) | Sent to Designer with each call that uses them | The library of functions that actually do the work inside Designer: describing nodes, editing graphs, computing previews, layout, exposing inputs and so on. One file per area (`edits.py`, `editor.py`, `screenshots.py`...), joined into one script in the order of `PARTS` in its `__init__.py`, so they share one namespace. Each part imports what it uses from the others (`from .core import ...`) so editors see where names come from; those lines are dropped when the parts are joined. It's re-sent with every call that uses it, so updating it never needs a Designer restart. Designer compiles it once per version and keeps the compiled code between calls, by a hash of its text and of how it is compiled (`_helpers_start` in `server_tools/core.py`). Each call still runs that code in a scope of its own. |
| **The rollback** (`mcp_server/designer_rollback.py`) | Sent to Designer with each call the server wraps in an undo step, and with `undo_edits` | Read once by the server. It runs when a call fails: it takes back that call's own undo step, named with the call's tag, while that step is still the newest in Designer's history, and the error says so. `undo_edits` runs it to take back the last calls of the agent that asks, by the names the server remembers. Both undo each step only while it is the newest, and wait until it has landed. |
| **sbscooker / sbsrender** | Separate processes | Designer's own tools for compiling a saved `.sbs` into `.sbsar` and rendering its outputs, independently of the open Designer. |
| **CLI client** (`client/sd_run.py`) | Your terminal | The same connection to the plugin without MCP, for running scripts by hand. |
| `designer_preferences.py` | The MCP server, `uninstall.py` and the self-test's pool | On macOS, Designer keeps your window layout and last session in a preferences file every Designer shares, the ones an agent starts too, which change it. So `launch_designer` saves it as the first one starts, and `quit_designer` puts it back once none runs (for ones that ended otherwise, the next launch or quit does, if the copy is under 6 hours old), and says so; if your own Designer ran meanwhile, the file is left as yours. |
| `scripts/review_lookup.py` | Your terminal | Finds a code review finding by its ID, in `REVIEW.md` or its git history. Used by the review skills. |
| `install.py`, `uninstall.py`, `tests/` | Your terminal | Installation (including the Claude Code skill that tells sessions in other folders about the server), clean removal, the end-to-end self-test (on macOS several worker processes at once, each with a Designer and an MCP server of its own: `tests/test_all_tools/workers.py`), unit tests that need no Designer (`tests/unit`), a suite that runs the real Claude Code on the server (`tests/claude_code`, below), and a command that asks a fresh Claude about a material (`tests/qa_review`, below). |

**One tool call, step by step** (`preview_node`, "show me this node's image"):

1. Claude calls the tool; the MCP server builds a small Python program: the helpers plus a call
   to the preview function, wrapped in a single undo step, with the rollback that takes that step back if the program
   fails.
2. The server sends it to the plugin, signed with the token, with a timeout.
3. The plugin queues it, and Designer's main thread runs it: the graph is computed and the node's
   pixels are written to a temporary file.
4. The plugin replies with whatever the program printed (here, the image's size and format).
5. The server reads the temporary file, turns the pixels into a PNG, and returns it to Claude.

**Why it's split this way**

- **The plugin stays tiny and stable.** Every tool lives in the server, so new or improved tools
  only need the MCP connection restarted (`/mcp` in Claude Code), not Designer. The plugin only
  changes for connection-level features, like the timeout/cancel support.
- **Designer stays responsive.** Designer runs plugin code on its UI thread, so anything heavy
  that doesn't need the `sd` API (image decoding, statistics, file comparison) happens in the
  server process instead.
- **It doesn't depend on Designer's Python.** The server uses its own Python environment and
  libraries (`mcp`, `numpy`, `pillow`, with tested version ranges in
  `mcp_server/requirements.txt`); the plugin needs nothing beyond what Designer ships.

**When the API can't do something.** A few things aren't reachable through Designer's Python API,
for example showing a connection as a portal. For those, the server edits the saved `.sbs` file
directly and reloads it in Designer, after keeping a snapshot of the graph and a copy of your
saved file (details: [mcp_server/GUIDE.md](mcp_server/GUIDE.md), Portals).

## Tools (41)

| Area | Tools |
|---|---|
| Connection | `get_guide` (the agent guide: its core, which Claude reads before its first Designer tool call, and which lists the sections to read when needed and ends with the codes that later calls take, one each; with `last_code`, the core again for the same agent, with new codes, when its context was compacted or its codes ran out; with `part='scripting'`, the page that Claude reads before its first script, which lists the sections on the sd API and Qt pitfalls, each with when to read it, and with `part` a section's name, that section; with `receipt`, confirms the page as read by the receipt that it ends with, without which the tools that run scripts refuse), `designer_status` (the Designer running, its open packages, and the graph open in its editor), `launch_designer` (starts Designer and waits for it; with `port`, another one side by side on macOS, which `designer_status` and `quit_designer` reach by the same `port`), `quit_designer` (closes one an agent started, dropping unsaved changes; refuses one you opened), `cancel_designer_job`, `read_designer_log` (with `port`, the log of that Designer: each one an agent starts on macOS writes its own) |
| Finding nodes | `search_nodes` (built-in nodes and Designer's library of compositing graphs, its ready-made materials included, the ones it hides on request, and Designer's function nodes, `sbs::function::*`; apart from them, the functions of Designer's library, the ones it hides on request, each as a formula calls it, with its types), `describe_node` (parameters, types, ranges, descriptions, dropdown values; a function node's inputs and output, with the types each takes; a library function's inputs, output, description, the variables it writes, those it reads without testing them first, and how a formula calls it) |
| Beyond the tools | `search_api` (what Designer can do that no tool here does, for Claude to do with a script: a word looked up in Designer's own Python API, as your install's files hold it, with the methods' signatures and descriptions, and in a short list of such needs in an artist's words; it needs no Designer running) |
| Inspecting | `describe_graph` (a graph's nodes, and for a whole graph its frames, comments and package's function graphs; or only the nodes, frames and comments selected in the editor, or the nodes in a frame; or a node and the nodes feeding it, nearest first, each such part with what its nodes feed outside it; or an overview of a big graph: its inputs by group, its outputs, node types, frames, the graphs it instances, the functions of Designer's library its functions call, the function graphs no node's function calls and the nodes feeding nothing; or a function, as the text `set_function` or `set_fx_map` built it from, with the reason when that no longer compiles and needs a correction, or, when it has none or was changed by hand since, as a `set_function` expression written from its nodes, then its nodes if asked, or as its nodes, constants and connections when no expression can: a node's, with what feeds each `#name` input value it reads, and when the `$` parameter holding it isn't Absolute, or a function graph of the package; or an FX-Map's graph, as the JSON node list `set_fx_map` takes: each node's type, parameters, children and functions as expressions), `list_graph_inputs` (like `describe_graph`, it also reads a graph of Designer's library, by the definition `search_nodes` gives), `preview_node` (image of any node, shifted to show its tiling seams or cropped to a part at full size, up to `max_size`), `node_stats` (exact numbers: a node's range and its values at chosen pixels, every digit printed; or the one value a Value Processor gives; or, by name, the values a Pixel Processor's function computes on the way to its result, at a chosen pass of a loop too; or `against` another node or another output of the same node: how the two differ, pixel by pixel), `check_tiling` (does it tile seamlessly?), `compare_to_reference` (how far a node's tones are from a reference image, in numbers), `analyze_reference` (what a reference image holds, from its file alone: its palette as Gradient Map keys, with how far one Gradient Map lands from the image) |
| Tuning | `sweep_param` (try several values of a parameter side by side, each scored against a reference image if you give one; the original value is restored), `fit_to_reference` (search for the values of up to four parameters whose output comes closest to a reference image in its tones and colours; every value is restored, and Claude applies the best ones as an edit of its own; about a minute for 40 tries). Both can look at one part of the output alone, such as one strip of a trim sheet |
| Safety | `undo_edits` (takes back Claude's own last calls, newest first; it stops at a step of yours on top of them, and Claude asks you before undoing it; with several agents at work in one session, each takes back its own calls, and it stops at another agent's step too), `snapshot_graph`, `list_snapshots`, `diff_graph` (what changed vs the saved file or a snapshot: nodes, their parameters and links, the graph's size, its inputs and their settings, its presets, and the functions, by the lines of their text or by their nodes) |
| Readability | `arrange_graph` (tidy layout by data flow), `set_link_display` (show wires as portals to hide clutter; saves and reloads the package after a snapshot); frames and comments are `apply_edits` ops |
| Viewing | `screenshot_designer` (window, graph, 2D view, 3D view, panels; only Designer is captured, never other apps; the 3D view optionally set up first: a graph's outputs on a chosen mesh, one of the 3D view's own or a mesh file of yours (FBX, OBJ, glTF, USD and the other formats Designer imports), viewpoint, the camera turned and panned, zoom and tiling, how strong the relief of its height output is (`height_scale`) and how finely the mesh is split to show it (`tessellation`, on the 3D view's own meshes, not with the GPU path tracer), the light: one of Designer's environment maps, its angle and its exposure, the material's shader model, and one of the 3D view's AOVs, such as Material roughness or Shading normal, shown alone; a picture to match put beside the 3D shot, whole or one part of it; your 3D view put back after the shot; or, with no image, what the 3D view shows as text: its mesh, camera, tiling, light, shader model, height scale, tessellation, renderer, AOV and Override Material), `open_graph` (open a graph or a function graph of its package, fitted whole, zoomed to a frame, nodes or rectangle, or centred on a node; an FX-Map's own graph it can't open, so you open that one in Designer) |
| Editing | `apply_edits` (add nodes and image files, set parameters (a Gradient Map's keys and a Curve's points too), name and tag output nodes, connect (a Value Processor's value into another node's `#name` input value, and a processor's second and later input images, too), disconnect, move, delete, expose parameters as graph inputs, add graph inputs that only functions read, copy a node with its parameters, its functions, an FX-Map's own graph and the links into it, and put constants in the copy in place of the graph inputs and `#name` input values that its functions read, delete a function graph of the package that nothing calls, add, edit and delete frames and comments (named by their title or text; with the graph in the editor, a node's comment goes below its node's body and a frame fits around its nodes' bodies, and out of it below and around 96-unit squares): one or many edits per call, one undo step; a typo'd node id, or a frame's or comment's name matching none or several that differ, changes nothing, and a batch failing partway is undone whole while its step is the newest), `set_function` (an expression, its `for` loops and its lists of values included, compiled into a Pixel Processor's, a Value Processor's or a parameter's function, reading graph inputs, the node's `#name` input values and a processor's input images, or into a function graph stored in the package, which any expression of the package calls by name, as it does the functions of Designer's library; or changes to the text a function has, each a piece of it and what replaces it; one undo step; a name the function's result doesn't use gets no nodes, and a warning; the expression, its comments and such names included, is kept in your `.sbs` as a comment inside the function, below its nodes, which whoever opens the function sees), `set_fx_map` (an FX-Map's own graph made to match a node list, changed in place: the nodes it names kept, new names made, the others deleted, only what differs set, its functions as `set_function` expressions, kept the same way, or as changes to the text they have; one undo step), `create_graph`, `set_graph_size` |
| Controls | `remove_graph_input` (`apply_edits` makes a graph input: its `expose` op from a parameter, its `add_input` op for functions to read) |
| Scripting | `execute_designer_code`, `run_designer_script` (with timeout and `args`) |
| Output | `open_package` (opens a `.sbs` file and lists its graphs with their addresses; a file open already is left as it is), `save_package`, `close_package` (closes a package as it is, saved or not, its unsaved changes dropped; refuses a package another open package uses), `export_outputs` (straight from Designer), `sbsar_info`, `render_sbs` (parameters, size, PNG/EXR…), `preview_maps` (a folder of maps, or two compared) |

If a package has two graphs of one name, in different folders, tell Claude which one you mean by its address: its folders
and its name, such as `pkg:///mats/wall`.

Every change Claude makes through these tools is **one undo step** in Designer ("Claude: …", ending with a short tag
of its own), so Ctrl+Z reverts it while it is the newest step: Designer keeps one undo history, shared by all open
packages. Claude undoes its own calls with `undo_edits`, and asks you first when a step of yours sits on top of them.
A call that fails after it changed something takes its own step back at once, if that step is still the newest, and
its error says so; a file the call wrote stays. Otherwise `apply_edits` and `set_function` say in their error what
stays changed. Two exceptions:
`set_link_display` saves and reloads the package, which adds steps of its own to the history and clears none (a
snapshot is kept before it), and `quit_designer` ends only a Designer an agent started, dropping its unsaved changes; yours it refuses, and asks you to save, close and reopen it. Before bigger
changes to your graphs, Claude can take a snapshot and afterwards show you exactly what changed.

## Requirements

- Substance 3D Designer 16 (tested on 16.1.0, which bundles Python 3.13). Older versions aren't supported.
- [uv](https://docs.astral.sh/uv/) 0.8 or later, which provides Python 3.13 and builds the server's environment. With
  an older uv, or none, the installer installs nothing and says so. Every script here
  runs on Python 3.13, Designer's own version: the installer and the uninstaller under uv, and the MCP server, the tests
  and the other scripts on the environment's Python, `mcp_server/venv`. The plugin uses Designer's own Python. By
  default, uv downloads a Python 3.13 when none is installed
  ([Installing Python](https://docs.astral.sh/uv/guides/install-python/)). On another Python each script says it needs
  3.13, and the command to run. The installer and `designer_status` show which Python the server uses.

  To check whether uv is installed, run `uv --version`: it prints uv's version, or the shell says it can't find `uv`.
  To install it, run, as uv's [installation page](https://docs.astral.sh/uv/getting-started/installation/) shows:
  ```bash
  curl -LsSf https://astral.sh/uv/install.sh | sh                                      # macOS
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"   # Windows
  ```
  That page also gives other ways, such as `brew install uv` (Homebrew) or `winget install --id=astral-sh.uv -e`
  (WinGet). If `uv --version` then says it can't find `uv`, open a new terminal: the install puts uv on the PATH of
  the terminals opened after it. To update an older uv, run `uv self update` when uv's install script installed it,
  as above; otherwise use the upgrade of the package manager that installed it (uv's
  [Upgrading uv](https://docs.astral.sh/uv/getting-started/installation/#upgrading-uv)).
- Claude Code (`claude` command), in a terminal or in Claude Desktop's Code tab

## Install

Put this folder somewhere permanent (the server's Python environment is created inside it),
for example `~/Tools/substance-designer-mcp` or `C:\Tools\substance-designer-mcp`, then:

```bash
uv run --python 3.13 install.py   # macOS, and Windows in PowerShell
```

The installer first asks whether Claude Code gets the server in **every folder** (answer 1) or
in **this folder only** (answer 2), so the steps below then run unattended. The default answer
is every folder, unless this server is registered in this folder only: then it is this folder
only, so a re-run keeps that setup. `--scope every-folder` or `--scope folder` answers without
asking. When the installer runs without a terminal, as from a script, and without `--scope`, it
takes the default. Then the installer:

1. Copies `plugin/sd_claude_bridge_kve` into Designer's user plugin folder, unless the same files are
   there already:
   - macOS: `~/Documents/Adobe/Adobe Substance 3D Designer/python/sduserplugins/`
   - Windows: `%USERPROFILE%\Documents\Adobe\Adobe Substance 3D Designer\python\sduserplugins\`

   If your Documents folder is redirected (OneDrive, for example), check
   **Edit > Preferences > Projects > Python > Plugin paths** in Designer and pass that folder:
   `uv run --python 3.13 install.py --plugins-dir "<that folder>"`.

   The plugin used to be called `sd_bridge` (token `~/.sd_bridge_token`). If that old copy is
   there and is this project's, the installer removes it and its token, since two copies
   loaded together fight over the port.
2. Has uv create `mcp_server/venv` with Python 3.13, and install `mcp`, `pillow` and `numpy` into it for the server.
   It also installs `scipy`, `scikit-image`, `opencv-python-headless` and `matplotlib`, for scripts agents run on the
   venv's Python to measure exported images against a reference photo. It makes the venv again when another Python
   made it, or when the venv's Python is gone. Without uv, it installs nothing and says so.
3. Registers the server, or prints how, as you answered (see **Where the tools are available**
   below).
4. Adds a small Claude Code skill, `~/.claude/skills/substance-designer/SKILL.md` (in
   `$CLAUDE_CONFIG_DIR/skills` if you set that), so sessions in a folder without the server
   know it exists and offer to enable it. `--no-skill` skips it. A `substance-designer` skill you
   wrote yourself is left alone.

**After updating this folder** (`git pull`), re-run the installer (its default keeps the server
where it is registered, in this folder only or in every folder, and is every folder when it is
registered in neither), restart Designer if its last line asks you to, then
reconnect `substance-designer` in `/mcp` in each open session, or start a new one: the
plugin and the server must be the same version, and the server serves the guide as it is now. A server newer than the plugin says the two speak
different bridge protocols and sends nothing; an older one gets "invalid token" for every request.

Then:

1. **Restart Substance Designer** (the plugin loads at startup). Don't also load it from
   Tools > Plugin Manager; a second copy can't open the port and stays inactive.
2. Check Designer's console (Windows > Console) for `[sd_claude_bridge_kve] v10 listening on 127.0.0.1:9877`.
3. **Start `claude` in this folder.** `claude mcp list` here shows
   `substance-designer: … ✔ Connected`.

### Where the tools are available

The server works in Claude Code, in a terminal and in Claude Desktop's Code tab. The Code tab
is Claude Code inside Claude Desktop. Claude Code's docs say that MCP servers registered for
Claude Code in a terminal work in the Code tab too, so the installer's registration reaches
both ([Coming from the CLI](https://code.claude.com/docs/en/desktop#coming-from-the-cli)).
Claude Desktop's Chat and Cowork aren't supported (the maintainer's choice, 2026-12-07).

The installer asks whether Claude Code gets the server in every folder or in this folder only.
Every folder is the default, unless this server is registered in this folder only. With this
folder only, sessions in other folders don't start it or spend context on it. The first two
bullets below are the this-folder-only answer; the third is the every-folder one:

- **This folder:** the installer runs this command in this folder, with this folder's absolute
  paths:
  ```bash
  claude mcp add --scope local substance-designer -- <this folder>/mcp_server/venv/bin/python <this folder>/mcp_server/server.py
  ```
  `--scope local` keeps it to the folder and to you, in Claude Code's own config. A session
  started in a subfolder gets it too (Claude Code 2.1.337, 2026-12-05). An entry of that name
  already here is left as it is, whether this server's, from an earlier run, or another
  server's. For another server's, the installer shows what it runs and how to replace it.
  Without `claude` on your PATH, or when the command fails, the installer prints it for you to
  run here.
- **Another folder** (for example a material project): run the same command there once. The
  installer prints it, with the venv's Python as it is on your system
  (`mcp_server\venv\Scripts\python.exe` on Windows).

  You don't have to remember this: the installer's skill is visible in every folder (only its
  one-line description, a few dozen tokens). Ask for Designer work in a folder without the
  server and Claude offers to run the command, then asks you to restart with `claude --continue`
  (new MCP servers load when a session starts).
- **Every folder:** answer 1 to the installer's question, or run it with `--scope every-folder`.
  It runs `claude mcp add --scope user substance-designer -- <venv python> <server.py>`, so every
  Claude Code session starts the server, wherever it runs. Without `claude` on your PATH, or when
  that command fails, the installer prints it for you to run. An entry of that name already
  there is left as it is, whether this server's, from an earlier run, or another server's. For
  another server's, the installer shows what it runs and how to replace it. Once this server is
  in every folder, the installer removes this folder's own entry of it, if there is one, with
  `claude mcp remove substance-designer -s local` run here. Another server's entry here is left
  as it is. Without `claude`, or when that command fails, the installer says the server is still
  registered in this folder too, and prints the command for you to run here. Other folders you
  registered one by one keep their own entries, which run this server too. Once this server is
  in every folder, the installer lists them, each with the command that removes it, run in that
  folder: `claude mcp remove substance-designer -s local`. It leaves them as they are. A folder
  that no longer exists is listed as such: its entry does nothing.

  To remove this server from every folder, answer 2 to the installer's question, or run it with
  `--scope folder`. The installer then registers this folder. Once the server is registered
  here, the installer runs `claude mcp remove substance-designer -s user`. When it isn't
  registered here, or that command fails, the installer says the server is still in every folder
  and prints the command for you to run.

<details>
<summary>Manual install (without install.py)</summary>

1. Copy `plugin/sd_claude_bridge_kve` (the folder containing `pluginInfo.json`) into the plugin folder above.
2. Create the environment with uv, in this folder:
   ```bash
   uv venv --python 3.13 mcp_server/venv
   uv pip install --python mcp_server/venv -r mcp_server/requirements.txt
   ```
3. Registration: as in **Where the tools are available**.
</details>

## Self-test

Check every tool end to end against the real Designer. On macOS it runs each category of checks (below) in a Designer
started for it and closed after it, several at once (how many: `--help`), with the unit tests (`pytest`) beside them,
their result one line of its summary: about 19 minutes for both, four Designers side by side (2026-12-07). With
a Designer of yours open it starts nothing and asks you to close it first: they would share its settings. On Windows
it is one run in one Designer, without the unit tests: it starts Designer if none runs and leaves it open at the end,
as it leaves yours. Off macOS, its 3D set-up checks write your own default 3D view state file, as a 3D screenshot that
sets the view up does: each backs the file up first and puts it back after (accepted on 2026-11-26).

### Running it

From the repository's folder, once `install.py` has made `mcp_server/venv`, with no Designer of yours open (macOS).
The rows that run the unit tests also need their packages, which `install.py` doesn't install:
`uv pip install --python mcp_server/venv -r mcp_server/requirements-dev.txt` (pytest, mypy and ruff).

| To run | Command |
|---|---|
| Both suites, the check before merging into `main` | `mcp_server/venv/bin/python tests/test_all_tools` |
| The live checks alone, without the unit tests | `mcp_server/venv/bin/python tests/test_all_tools --no-unit` |
| Another number of Designers at once (1: one after the other) | `mcp_server/venv/bin/python tests/test_all_tools --workers 2` |
| Chosen categories (below), without the unit tests | `mcp_server/venv/bin/python tests/test_all_tools --only render measure` |
| The unit tests alone | `mcp_server/venv/bin/python -m pytest` |
| Every option | `mcp_server/venv/bin/python tests/test_all_tools --help` |
| Windows: one run of every category but `lifecycle` | `mcp_server\venv\Scripts\python tests\test_all_tools` |

Each Designer takes about 2 GB after a run, and took up to about 11 GB after a heavy compute; four side by side ran
on a 64 GB Mac: with less memory, run fewer at once (`--workers 2`).

After the summary, a run on macOS prints the GPU's load (`ioreg`'s "Device Utilization %"): the whole run's, then each
category's. It is the whole GPU's load, whatever else the Mac draws included. With `--workers 1 --no-unit`, each
category's figure is the GPU's load while it ran with no other part of the run beside it.

`--only` takes one name or more, from the table below; an unknown name is refused with the list. It runs those
categories the same way, each in a Designer of its own, to check one area quickly; it judges only the tools they use,
so before merging, run everything. At the end it prints each category's lines, then one summary: the tools covered,
the checks passed and skipped, and the time per category. Exit code 0: every check that ran passed; 1: a check failed,
or, in a full run, a tool no check exercised; 2: nothing was run (a Designer of yours open, an unknown name, `--only` on Windows).

### The categories

| Category | What it checks |
|---|---|
| `lifecycle` | Quitting and starting Designer, also forced, on other ports, in Designers of its own (about 3 minutes, 2026-11-23) |
| `render` | Output: `export_outputs`, `sbsar_info`, `render_sbs` (seeds, sizes, formats) and `preview_maps`; a library noise that a cooked render draws otherwise than Designer |
| `facts` | The Designer behaviour the agent guide relies on, so a Designer update that changes it shows up |
| `safeguards` | Refusals and failure paths: `set_link_display`'s reload never unloading unsaved changes, bad node ids, failed restores |
| `graph_edit_wire` | One-op edits: `apply_edits`' connect, disconnect, move and delete |
| `link_display` | `set_link_display`: portals and wires, by node, by link, by fan-out and by length; with `snapshot_graph` and `diff_graph`, on each of two graphs of one name in a package |
| `inputs` | Graph inputs and graph size: `set_graph_size`, the expose and add_input ops, `list_graph_inputs`, `remove_graph_input`; the labels and groups the tools give with an input's identifier; what `list_graph_inputs` and `describe_graph` say of the functions on a graph's own parameters; `diff_graph` on the inputs' settings, the presets and the `$` parameters |
| `params` | `apply_edits`' set op: value types, `$outputsize`, `$format`, `$randomseed` and their inheritance, a Gradient Map's keys and a Curve's points |
| `bridge` | The connection: `designer_status`, `cancel_designer_job`, the bridge's security and job queue, a job at full speed in a Designer that macOS slows, the guide's codes, several agents on one server naming their graph, the command-line client |
| `example` | README's full example, the trim sheet, built from a renamed copy |
| `measure` | Measuring: `node_stats` (a Value Processor's value and the named steps of a function, inside loops too), `sweep_param` and `fit_to_reference` (against a reference image, and on one part of the output), `check_tiling`, `compare_to_reference` of an output holding NaN, `preview_node`'s tiled and crop, and `read_designer_log` |
| `lookup` | Finding a graph (same-named graphs, addresses, library graphs) and a node with several outputs |
| `functions` | The Designer behaviour function graphs are built on: function nodes' types and constants, the while node and a function's own variables, Pixel and Value Processors, input values, function graphs of the package and their calls, sampling an image and a processor's input images, what the editor opens of a function; `set_function`, its loops and its lists against Python's arithmetic, in Designer and cooked, a long list as an image, the text each kind of function was built from, shown after a save and a reload, after `undo_edits` and in a function graph renamed, not after a change by hand, and to be corrected once a function graph it calls takes another input, `changes` made in it by both tools, in Designer and cooked, or refused with nothing changed, the comments made by hand beside it, `diff_graph` on functions set again, changed through their text and by hand, and on function graphs added and gone, `delete_function` refused while something calls the function graph, and one it deleted brought back by `undo_edits` and by a failed call's rollback, calls on a parameter that held a value, saved, and in a file saved broken, the parameters where a loop's value and an input value's are lost, and the functions calling a function graph given a loop there, a function on `colorswitch` refused, loops in functions that share their variables, the functions of Designer's library called in each kind of function, and in one made by hand, read back as text and changed through it, the variables they share with it and a graph input of such a name, a function whose result doesn't use every name, in a Pixel Processor and in an FX-Map, and a Value Processor driving a parameter through `apply_edits`' connect; `describe_graph`, `describe_node`, `search_nodes` and `open_graph` reading functions, and the function graphs `describe_graph`'s summary names uncalled |
| `fx_maps` | The Designer behaviour an FX-Map's own graph is built on: its classes, nodes, connectors and parameters, links and root, nodes sharing parameters, what its variables read, what each parameter's function returns by each variable, by a loop and by an input value, a function's own variables, a function on `patterntype`, what it draws, what `rand` draws in its copies, what a seed's function gives, the unit of `patternrotation`, sampling, one undo of an edit inside it, a save and a reload, what the editor opens of it; `describe_graph` showing an FX-Map's graph as a node list; `set_function` naming an FX-Map's call of a function graph whose output changed; `set_fx_map` building one from new names, changing one in place, the functions and comments it deletes, its refusals, its warnings, one undo of it, and its functions reading each variable, sampling, and reading a value connected into the FX-Map node; `open_graph` on an FX-Map node, saying its own graph isn't opened |
| `discovery` | Finding nodes: `search_nodes` and `describe_node`; finding the functions of Designer's library with them, the hidden ones on request, and one refused as a node; `search_api`: Designer's Python API looked up by a word, each name of its list of needs in the running Designer, and what each need's line says done there |
| `editor_open_and_zoom` | The editor: `open_graph`'s targets and zoom, `screenshot_designer('graph')` with crops, `describe_graph(selected=True)`, the selection getters it reads, the graph views as graphs open, the Properties panel as `setSelected` selects and a package is unloaded, `parentItem()` on the graph view's items, a node's comment as its node moves and goes, a node's body as `getGraphNodeBBox` gives it and `apply_edits`' comment below it and frame around it, a frame's fit behind the Home screen, a comment's scene item, the comments of a column of nodes 200 apart, and the nodes a frame's drag moves |
| `bitmaps` | Bitmaps: `apply_edits`' bitmap op, `compare_to_reference` and `analyze_reference`; the greys Designer's nodes make of a colour image, and a photo's palette on a Gradient Map |
| `editor_panels_and_fit` | The editor: every panel's screenshot, the clipboard, `open_graph` fitting the whole graph, the 3D view set up, a reference picture beside its shot (about 11 minutes in a full run, 2026-12-07) |
| `graph_edit_create` | `create_graph` and `apply_edits`' add op |
| `node_copies` | `apply_edits`' copy op: each atomic node and each kind of instance beside its copy, also saved and opened again, the functions and links of a copy, an FX-Map copied with its graph, the constants put in a copy's functions, the nodes and constants it refuses, and the Designer behaviour it relies on |
| `layout` | Snapshots, diffs and readable graphs: `snapshot_graph`, `list_snapshots`, `diff_graph`, `arrange_graph`; `apply_edits`' frame and comment ops, their names, refusals, undo and rollback; `describe_graph`'s lines of frames and comments, and `describe_graph` of a frame's nodes, of what feeds a node, of what some nodes feed outside the listing, and its summary of a graph |
| `save` | Opening, saving and closing: `open_package` (a file open already, one Designer can't read, a library package, files that are gone, a copy of an open package's file), `save_package`, `close_package`, snapshots of a saved package, a diff against a `.sbs`, copied bitmaps |
| `graph_edit_output_fields` | Naming and tagging output nodes with `apply_edits` |
| `batch` | Several edits in one `apply_edits` call; a ref used in a later call; a failed call's undo step taken back (`apply_edits`, `create_graph`, `sweep_param` and the code tools), also with a cancel or another job arriving meanwhile; a script's `sys.exit(0)` as a normal end; `undo_edits`, with several agents too; Designer's undo history |
| `undo` | One tool call is one undo step |
| `script_runner` | `run_designer_script`, and what the guide's page before a first script claims of the `sd` API |

A few never run beside some others, `--only` included: `undo` runs last, alone, and `facts` and
`editor_panels_and_fit` never at the same time (both use the clipboard).

### What it checks


It builds temporary graphs (`mcp_selftest`), checks every tool including error cases, and removes
them; in your Designer (Windows) it reopens the graph you had open. It doesn't touch your packages. Its files go in a
temporary folder (`sd_mcp_selftest_...`), deleted once its Designer has closed, unless one of a category's own checks
failed, or its run broke off. Then the folder is kept, with the pictures its checks saved, and on macOS that
category's Designer folder too (its log, about 90 MB). A category whose quit check failed keeps its Designer's folder
too. On Windows, where Designer stays open, the folder is always left: deleting it while Designer ran
crashed Designer twice. The output names each folder it keeps. Delete them by hand once Designer is closed (the system
may clear old temporary files itself, but don't count on it). To check that
one change is one undo step it triggers Undo through the Edit menu, and reads the graph until the step shows undone,
then triggers Redo the same way. It triggers each only when its own graph is in the editor and the top step of
Designer's Undo (or Redo) list bears its own call's name: the tool's label, then a tag. Otherwise the check fails,
naming the graph in the editor or that step. That Undo lands a few tens of ms after it fires and takes the step on
top then, so a change you make in your Designer at that moment (a run on Windows) would be undone instead. An Undo
that fired and never showed is redone. It also re-checks the Designer behaviour the
agent notes rely on ("designer facts"), so a Designer update that changes it shows up, and it
checks the Security promises below (unsigned and wrongly signed requests refused, not
reachable from the network, private token file), the command-line client, that the plugin Designer loaded matches
this repo (re-run `install.py` if not), and that the example trim sheet still builds (a renamed
copy, so a trim sheet you have open is never touched). The screenshot of a panel not visible in your Designer (Windows) is skipped; the clipboard checks run
on macOS only: they use your clipboard for a few seconds, then put your text back (only the text). On macOS the
self-test's Designers start hidden, without taking your keyboard, but for one a `lifecycle` check starts from
Designer's binary, and all but the `lifecycle` checks' own stay hidden once they answer. The window checks, which measure what a 3D screenshot does with a minimized, covered
or hidden Designer, set those states up behind your windows. The few that need a window in front of yours (where a
click on Designer's window lands, the 3D view drawn while visible, windows brought over Designer's during a 3D
screenshot, and a few more) run together, near the end of `editor_panels_and_fit`, for a few seconds each. Exit code
0 means everything that ran passed; the summary lists tools whose checks
were all skipped (`quit_designer` on Windows) instead of counting them as
covered. Run it after installing, after updates, and
after a Designer update (`--no-unit` where the unit tests' packages aren't installed). To run chosen checks on their own, in an environment built for them (how agents see a check
fail and then pass while changing it), see `tests/test_all_tools/alone.py` (`.claude/skills/live-check/`).

### Unit tests (no Designer needed)

`tests/unit` tests everything that can run outside
Designer: the plugin's server and authentication (with Qt replaced), both clients' protocol
(the MCP server's and `client/sd_run.py`'s, against that plugin server),
pixel decoding, image comparison, the tiling metric, `.sbs` parsing, diffing and portal
selection, render command building, search ranking, the installer, launch/quit edge cases,
environment variables and log reading. It also checks that this README lists every tool and that
the self-test exercises every tool and parameter and passes every `apply_edits` op, runs mypy (strict,
`mypy.ini`) over every Python file, checking the code that runs inside Designer against
Designer's own `sd` API and PySide6 stubs when Designer is installed, and runs Ruff
(`ruff.toml`): lint rules, and every file formatted. While working, run the tests you added or changed, and the unit
tests that read the source of the files you changed (`.claude/rules/python.md`), always with the lint and type checks;
run them all as the final check, before merging into `main`, except for a change of docs alone, which runs the docs
tests (`.claude/rules/docs-tests.md`):

```bash
uv pip install --python mcp_server/venv -r mcp_server/requirements-dev.txt   # pytest, mypy and ruff
mcp_server/venv/bin/ruff check --fix . && mcp_server/venv/bin/ruff format .   # lint and format
mcp_server/venv/bin/python -m pytest tests/unit/test_x.py::test_name tests/unit/test_lint.py tests/unit/test_types.py   # while working
mcp_server/venv/bin/python -m pytest   # all of them (on macOS the self-test runs them too: Running it, above)
```

### The suite that runs Claude Code

`tests/claude_code` runs the real Claude Code on this server, to check what only Claude decides: that each agent reads
the guide itself, a subagent too, and reads it again after a compaction or a `/clear`. It also checks that a session
asked for work unrelated to Designer calls none of the server's tools, as every session has them once the server is in
every folder. An agent runs it only when you
ask, and it is no part of the final check: a whole run takes about 2 US dollars' worth of your Claude plan, with Sonnet,
and 5 minutes. It needs `claude` on the PATH and logged in, and no Designer: a stand-in answers in its place. It uses
none of your Claude Code settings, and leaves nothing in Claude Code's folders. Each run leaves one entry in
`~/.claude.json`, under `projects`: the folder, gone by then, of the session that tests `/clear`. It does no harm, and the
suite leaves that file alone, as it holds your login.

| To run | Command |
|---|---|
| All of its checks | `mcp_server/venv/bin/python tests/claude_code` |
| Some of them (`--help` lists them) | `mcp_server/venv/bin/python tests/claude_code --only clear children` |
| Another model | `mcp_server/venv/bin/python tests/claude_code --model opus` |

Each check is a session of its own, judged by the calls in its transcripts, never by what Claude says. SKIP means that
Claude didn't make the calls a check asks for, twice. Look at how many calls its line says were refused: with none, the
check showed nothing, and with several, the server may be refusing good codes. SKIP also comes when the check `unrelated`
can't be judged, twice: no transcript of the session was read, or it shows no sign that the server connected. Its line
says which. Exit code 0: every check passed.

### Asking a fresh Claude about a material

`tests/qa_review` asks a fresh Claude a user's question about a material open in a real, hidden Designer. It prints what
Claude answered, its calls, the cost, the time and what changed in the material. It judges nothing: you do, or the project's
`qa-reviewer` agent. An agent runs it only when you ask, as each time is a session on your Claude plan: a question about
a trim sheet of 191 nodes cost 0.30 US dollars. `--budget` caps a session, at 4 dollars by default.

```bash
mcp_server/venv/bin/python tests/qa_review wall.sbs "Where do I change how wide the bricks are?" --times 2
mcp_server/venv/bin/python tests/qa_review wall.sbs "Make the bricks wider." --then "Twice as wide as now."
mcp_server/venv/bin/python tests/qa_review --build ~/qa   # build the materials of its questions.toml
mcp_server/venv/bin/python tests/qa_review --close   # end the hidden Designer
```

It runs on macOS only, and needs `claude` on the PATH and logged in, and your own Designer closed. The hidden Designer
stays open after the command, for the next one. End it with `--close` before you open your own: what is done in it is
lost. Your file is only read: each time works on a copy, with the folders `dependencies` and `<name>.resources` beside
the file, and the copy is removed at the end. The fresh Claude has this server and none of your Claude Code settings,
skills or memory.
The transcripts stay in `temp/qa_review/`, which git ignores, or in the folder given with `--results`. They can hold your
e-mail address. When a change was found in the material, it is kept there too, as Claude left it, for you to open, and
the text says what that file may lack. `--help` lists the other options.

What a result can't show:

- **A conversation.** A question that Claude asks back is answered in a new session, which may not ask the same.
- **Claude as you use it.** It is told that its Designer is disposable, so it may change things more freely. It lacks
  Claude Code's own tools, such as Read and Bash. This server's code tools still run any Python inside Designer, which
  can reach your files. Without `--model` it is Claude Code's default model.
- **Every change.** Frames, comments and the graph's attributes are not compared, nor is a file of `dependencies` that
  Claude changed, saved and closed.
- **A second opinion.** The `qa-reviewer` is one judge, and another run of it can give another verdict.

### Working in PyCharm

The repo's `.idea` marks the source roots, excludes `mcp_server/venv`,
sets pytest as the test runner, and switches on PyCharm's built-in Ruff integration. Its source roots
include Designer's own `sd` and PySide6 folders at the default macOS install location, since the venv
doesn't have them. With Designer elsewhere, add yours under Settings → Project Structure, or PyCharm reports
those imports as errors: adding them as interpreter paths isn't enough for PySide6, whose stubs PyCharm
then doesn't read (measured: 14 of `QtWidgets`' 193 classes found). The rest is per user (not in git), so do this once:

1. **Interpreter:** choose `mcp_server/venv/bin/python` (Settings → Python → Interpreter). Ruff
   then runs the venv's `ruff` with `ruff.toml`.
2. **Settings → Python → External Tools** (or search for "External Tools"): configure Ruff and
   tick **Formatting** and **Import optimizer**, so PyCharm's Reformat Code and Optimize Imports
   use Ruff instead of PyCharm's own formatter.
3. **Settings → Tools → Actions on Save**: tick **Reformat code** and **Optimize imports**.

To check it, change a `'quote'` to `"quote"` and press ⌥⌘L (Code → Reformat File): Ruff turns it
back to single quotes. Lint fixes beyond imports (such as `raise ... from e`) show as warnings with
a quick fix (⌥⏎), or apply them all with `ruff check --fix .`.

### Claude Code's hooks in this repository

The committed `.claude/settings.json` registers hooks for every Claude Code session opened in this repository, yours
included (`.claude/hooks/large_reads.py`). They keep large reads out of the main session's context, and let a
subagent's calls through:

- a read that would return more than a size limit is refused, with a message saying how to read less;
- the main session's web fetches and searches are refused, its `curl` and `wget` commands included: the project's
  `analyst` agent makes them;
- a large Bash output, and many reading calls in one turn, get a note suggesting the `analyst`.

The same settings save a long output of a Bash command that succeeds to a file, and show the session a preview
(`bashOutputMaxChars`). The limits and the rules are in the docstring of `.claude/hooks/large_reads.py`. The hooks run
on `mcp_server/venv`'s Python, so they let every call through until `install.py` has made it. To turn every hook off
for yourself only, put `{"disableAllHooks": true}` in `.claude/settings.local.json` and keep that file out of git
(Claude Code's docs: hooks, Disable or remove hooks). It doesn't reach hooks an organization deploys through managed
settings.

## Configuration (optional environment variables)

| Variable | Default | Used for |
|---|---|---|
| `SD_DESIGNER_BIN_DIR` | macOS: `/Applications/Adobe Substance 3D Designer/Adobe Substance 3D Designer.app/Contents/MacOS`; Windows: `C:\Program Files\Adobe\Adobe Substance 3D Designer` | finding `sbscooker` / `sbsrender` |
| `SD_DESIGNER_APP` | macOS: `/Applications/Adobe Substance 3D Designer/Adobe Substance 3D Designer.app`; Windows: `C:\Program Files\Adobe\Adobe Substance 3D Designer\Adobe Substance 3D Designer.exe` | `launch_designer` (on macOS the .app, which it opens hidden; a binary there starts shown), and where `search_api` reads Designer's Python API |
| `SD_DESIGNER_LOG` | newest `log.txt` in Designer's settings folder (see Troubleshooting) | `read_designer_log` |
| `SD_SNAPSHOT_DIR` | `~/.sd_mcp/snapshots` | where `snapshot_graph` keeps snapshots (one folder per graph name, each snapshot noting its graph and package; safe to delete, except a snapshot you opened and saved in place, which may hold your work: `list_snapshots` marks those taken by this version) |
| `SD_BRIDGE_PORT` | `9877` | plugin, MCP server and CLI client (set the same value for all three; the plugin reads it from Designer's environment, so start Designer from a shell where it is set, or set it system-wide; `launch_designer` sets it for the Designer it starts, and on macOS a temp folder and home of its own) |

Set them in your shell before starting `claude`, or pass them when registering:
`claude mcp add --scope local -e SD_DESIGNER_BIN_DIR="D:\Adobe\Designer" -e SD_DESIGNER_APP="D:\Adobe\Designer\Adobe Substance 3D Designer.exe" substance-designer -- ...`
(`--scope user` for every folder). A Designer in another folder than the default needs both of these. The installer
registers the server without them. To add one to its registration, remove that registration
(`claude mcp remove substance-designer -s local`, or `-s user` for every folder), then register again with `-e`. A later
run of the installer with the same answer leaves that entry as it is.

## Using it without MCP

With the server's own Python, `mcp_server/venv/bin/python` (Windows: `mcp_server\venv\Scripts\python.exe`):

```bash
mcp_server/venv/bin/python client/sd_run.py my_script.py          # run a file inside Designer
mcp_server/venv/bin/python client/sd_run.py -c "print('hello')"   # run a snippet
mcp_server/venv/bin/python client/sd_run.py long.py --timeout 60  # abort after 60 s
mcp_server/venv/bin/python client/sd_run.py --status              # idle / running
mcp_server/venv/bin/python client/sd_run.py --cancel              # abort the running script
```

## Security

- The plugin only listens on `127.0.0.1`, so other machines can't reach it.
- Every request must be signed with the secret in `~/.sd_claude_bridge_kve_token` (Windows:
  `%USERPROFILE%\.sd_claude_bridge_kve_token`): the plugin sends a random challenge and the client answers
  with an HMAC of it, the port it connected to and the request itself. So the secret never crosses the
  connection, and a program posing as the plugin (while Designer is closed, or on another port a tool is
  pointed at) can't pass the answer on to a real plugin to run code of its own.
- Only the client proves it knows the secret, not the plugin. So a program listening where a tool
  connects (port 9877 while Designer is closed, or another port given to a tool) would receive the
  next script and could send back a made-up reply. This is accepted: a program running as you could read the token file anyway, so only
  another user account on the same machine gains anything, and scripts carry no secrets.
- The plugin creates the token on first run, owner-only on macOS (it also tightens an existing
  file's permissions), and replaces an empty or truncated one. Anything that can read that file
  can run code inside Designer. To rotate it, delete the file and restart Designer.
- Requests are size- and time-limited (a whole request must arrive within 30 s, and at most 16
  connections that haven't authenticated yet are served at once, which bounds the memory and
  threads they can take; `status` and `cancel` still get through behind queued jobs). That cap is
  not a lock against other local programs: one holding 16 idle connections turns other clients away
  until it stops. A request is checked against its signature before it is even parsed, so an
  unsigned one costs Designer only its bytes. Malformed requests get no details back, only the last 8 million characters of a
  script's output come back, and on Windows the port is bound exclusively so a second program can't share it.
- Screenshots only ever capture Designer's own panels. The 3D view uses Designer's own render
  through the clipboard, then puts back its text; anything else on it (an image, formatting, copied files) may
  be lost.
- A 3D screenshot can set the view up: a camera, a mesh, a graph's outputs, the tiling, the height scale, the
  tessellation, the light, the shader model or the AOV. It puts your 3D view back after its render. It does so through
  Designer's default 3D view state file (Scene > Save Current State As Default), in Designer's settings folder, or your
  Default State File if your project settings set one.
  - The shot copies that file and its textures' folder aside, writes its own, then puts yours back byte for byte.
  - If Designer crashes between the two, its next start reads the shot's file instead of yours. The next shot that sets
    the view up puts yours back first.
  - Asking what the 3D view shows as text (`as_text`) goes through the same file. It saves the session's state there to
    read it, then puts yours back the same way.
  - Designer reads the Default State File setting as it starts, so restart Designer after you change it. Until then, a
    shot with a set-up, or `as_text`, is refused, but only after Designer's own Save has written the session's state to
    the file it started with.
  - A mesh file of yours is read where it is.
  - A shot that changes only the AOV picks yours back in the 3D view's AOV menu instead, without reloading the view. It
    reads no mesh file again and puts no graph's outputs back.
- After such a shot, the 3D view shows the outputs of the graph open in the editor, on the materials that showed
  outputs, as Designer doesn't tell which graph's outputs the view showed. Putting them back selects that graph in the
  Explorer, expanding its package, and turns the Properties panel to it. A graph whose single output has no usage, or a
  usage no channel takes, isn't put back on the view, and the shot says so.
- Such a shot leaves a copy of the textures your material shows in the system's temp folder
  (`sd_mcp_3d_view_textures`), where the view put back reads them. A later shot replaces the copy. A default state you
  save while the view shows that copy names it too, so your material shows bare from that state once the copy is
  replaced or cleared.
- The 3D view draws only while Designer's window is on screen. So on macOS, when Designer's window is minimized,
  covered by other windows or hidden, a 3D screenshot brings it in front for the shot, fully transparent, and puts it
  back where it was afterwards. While it is transparent, your clicks go to the window under it. If you switch to
  Designer during the shot, it becomes visible, and it stays up if Designer is still the app in front when the shot
  ends. None of this takes the keyboard from the app you are using.
- To turn the bridge off, disable it in Tools > Plugin Manager or delete the `sd_claude_bridge_kve`
  folder from the plugin directory.

## Uninstall

```bash
uv run --python 3.13 uninstall.py --dry-run   # shows what it would remove
uv run --python 3.13 uninstall.py             # lists it again, asks, then removes it (--yes to skip the question)
```

Run it with uv, as for the install, not with the server's own Python: it removes `mcp_server/venv`. With that venv
active in the terminal, `uv run` takes its Python: run `deactivate` first. The uninstaller says so when it happens.
It asks only on a terminal. Run without one, as in an agent's shell, and without `--yes`, it removes nothing and
says so.

It removes the `sd_claude_bridge_kve` plugin from Designer's plugin folder (and the old `sd_bridge`
one), `~/.sd_claude_bridge_kve_token`, the skill, `mcp_server/venv`, and this server's registration in
every folder where it was registered with `claude mcp add --scope local`, this one included (found
in Claude Code's `~/.claude.json`, removed with `claude mcp remove` in each folder). It also removes the
user-scope registration (the installer's every-folder answer), if there is one, with
`claude mcp remove substance-designer -s user`. A plugin, skill or
registration with the same name that isn't this project's is reported and left alone. Your graph
snapshots (`~/.sd_mcp/snapshots`) stay unless you pass `--remove-snapshots`; even then, a
snapshot taken by this version that you opened in Designer and saved in place stays (it may hold your
work), and is listed; older snapshots can't be told apart and are deleted. Pass
`--plugins-dir` if you installed with it. It also removes what `launch_designer` left for the
Designers an agent started: their records (`~/.sd_claude_bridge_kve_agent_designer_<port>.json`),
their folders (`/tmp/sd_mcp_<user ID>_<port>/`, each one's settings, log, crash dumps and, for one that was about
to be forced, a sample of its threads, about 300 KB) and, on macOS, the copy of Designer's preferences it keeps
while they run (`~/.sd_claude_bridge_kve_preferences.plist`, put back into Designer's first unless your own Designer
ran since or it is over 6 hours old) with its lock (`~/.sd_claude_bridge_kve_preferences.lock`).
While any Designer runs, or when that can't be told (its processes couldn't be listed, or not on
macOS), those folders, that copy and its lock are kept instead, the folders and the copy (else the lock) listed, since
one an agent started uses its own folder and writes Designer's preferences as it quits. To remove what uninstall.py
kept, quit every Designer, then run uninstall.py again. When it couldn't tell whether a Designer runs: on macOS, run
it again once none runs, so it can put the copy back. Elsewhere, delete what it kept by hand once none runs. Its last lines name what it kept or couldn't remove, which of
Designer and Claude Code to restart, and when to delete this folder: once nothing is left to remove.

The uninstaller leaves what uv keeps for every project on this computer: the Python 3.13 uv may have downloaded for
`uv run --python 3.13` (Requirements), and uv's cache. uv's own commands remove them:

```bash
uv python uninstall 3.13   # removes the Python 3.13 uv installed
uv cache clean             # empties uv's cache
```

Another project using uv may need that Python 3.13: remove it only when none does. `uv python uninstall` removes only
Pythons uv installed. A Python 3.13 installed another way, such as Homebrew's, stays (uv's
[Python versions](https://docs.astral.sh/uv/concepts/python-versions/#managed-and-system-python-installations)). To
remove uv itself, follow uv's
[Uninstallation](https://docs.astral.sh/uv/getting-started/installation/#uninstallation) steps.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `substance-designer` isn't in `/mcp` in this folder, or fails there and `mcp_server/venv` is missing | The installer hasn't run here (a fresh clone), or the venv was deleted: run `uv run --python 3.13 install.py`. It makes the venv and registers the server as you answer. Then start a new session. If the server was registered before the installer ran (a deleted venv), reconnecting it in `/mcp` is enough. |
| `No bridge token found` | The plugin has never run. Restart Designer and check its console. |
| `Designer is not reachable` | Designer isn't running, or the plugin failed to load. Check the Designer log. |
| Every call returns `invalid token`, or says the plugin `speaks another bridge protocol` | The plugin and the server are different versions (for example after `git pull`): re-run `install.py`, restart Designer and reconnect `/mcp`. |
| `Designer's preferences couldn't be put back` (macOS) | The copy `launch_designer` saved stays in `~/.sd_claude_bridge_kve_preferences.plist`, and the next `quit_designer` or `launch_designer` with no Designer running tries again while the copy is under 6 hours old, then drops it (a copy that isn't a plist is dropped at once: the message says so). To put its values back yourself, with every Designer closed and only if you haven't opened your own Designer since (otherwise just delete the copy): `defaults import 'com.adobe.Adobe Substance 3D Designer' ~/.sd_claude_bridge_kve_preferences.plist`, then delete the copy (keys an agent's Designer added stay). |
| `This Designer wasn't started by an agent` | The tools never close a Designer you opened. Save, close and reopen it yourself. |
| `Designer ... did not answer` and it may be stuck closing | If its windows closed but the process stayed, end it in Activity Monitor, or with the `kill` command the message gives. On Windows, in Task Manager. Nothing is lost then. If its windows are open, save and close it as usual: ending it would lose unsaved work. |
| Claude's calls are refused with `Not run: ...` and a `guide_code`, or told to pass a `graph` | Nothing to do. For a code, it reads the guide again by itself: after a `/mcp` reconnect or a compaction, and in a subagent that hasn't read the guide. For a graph, it names the one it means, as several agents share Designer. After a `/clear`, Claude counts as another agent than before: the refusal comes then too, and its earlier steps are called another agent's. |
| Bridge accepts connections but never answers | The plugin code was replaced while running (for example by a hot reload). Restart Designer. |
| A 3D shot of a mesh file of yours says it `didn't import within 30 s`, and shows no mesh | Designer didn't import the file within 30 s, and shooting again won't help. If its log says `Scene import failed`, with the importer's error before it (`read_designer_log`), export the mesh again, or in another format Designer imports. If not, its import takes longer than the shot waits. |
| `Address already in use` in the Designer log | The plugin was loaded twice, or another app uses port 9877. Restart Designer, or change `SD_BRIDGE_PORT`. |
| `sbscooker/sbsrender not found` | Set `SD_DESIGNER_BIN_DIR`. |
| `Designer's Python API not found` | Designer isn't in its default folder. Register the server with `SD_DESIGNER_APP` set to it ([Configuration](#configuration-optional-environment-variables)), then start a new session. |
| MCP shows `Failed to connect` | Run `<venv python> mcp_server/server.py` by hand to see the error (usually a venv another Python than 3.13 made, or the venv missing). |
| New tools don't show up in Claude Code | Reconnect `substance-designer` in `/mcp`, or restart Claude Code. |

Designer log (every plugin traceback ends up here; Claude can read it with `read_designer_log`):
- macOS: `~/Library/Application Support/Adobe/Adobe Substance 3D Designer/<version>/log.txt`; a Designer an agent
  started (`launch_designer`) writes its own, under `/tmp/sd_mcp_<user ID>_<port>/home/Library/Application Support/...`,
  with its crash dumps and settings
- Windows: under `%LOCALAPPDATA%\Adobe\Adobe Substance 3D Designer\` (version subfolder).
  The same messages appear in Designer's Console window.

Crash dumps: Designer's crash reporter writes one per crash into `Sentry-Crashpad/completed/` (`pending/` while its
upload waits), beside the log, and may open Adobe's crash window. `mcp_server/venv/bin/python scripts/read_crash_dump.py` says what the
newest one holds (macOS on Apple silicon). Designer deletes large and old ones as it starts. So on macOS, before
`launch_designer` starts a Designer on a port, it copies the dumps an agent's Designer left there into
`Crashpad-kept/`, beside `Sentry-Crashpad/`, and names them in its result. macOS deletes files left untouched in `/tmp`
for more than 3 days, these copies too. The launch never touches the dumps of your own Designer.
A Designer an agent started on macOS doesn't upload its reports once `launch_designer` sees it answer: it turns that off
in that Designer's own settings, never in yours. Your own Designer keeps Adobe's setting.

## Credits

The `open_graph` editor calls (`openResourceInEditor`, `focusGraphNode`), node-type listing via
`getNodeDefinitions()` and the validate-before-`newNode` safeguard were learned from
[matthieuhuguet/substance-designer-mcp](https://github.com/matthieuhuguet/substance-designer-mcp)
(MIT). No code was copied; this project's implementation is independent.

## License

MIT, see [LICENSE](LICENSE). Not affiliated with or endorsed by Adobe; Substance 3D Designer is
a trademark of Adobe.
