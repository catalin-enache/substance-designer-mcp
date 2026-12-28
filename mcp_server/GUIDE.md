# GUIDE.md: notes for AI agents driving Substance Designer

`get_guide()` serves this part, the core, and ends it with the codes that later calls take. Each agent that works in
Designer reads it itself: a subagent too, and the same agent again after its context was compacted.

The part for raw `sd` and Qt code, at the end, is served section by section: `get_guide('scripting')` lists them.

## Rules that protect the user's work

- **Never print, log or send the bridge token** (`~/.sd_claude_bridge_kve_token`): it gives code execution in Designer.
- **Undo your own work with `undo_edits`, and only with it.** It takes back your calls, newest first. If steps
  that aren't yours sit on top of them (the user's, or another session's), it stops and names them: ask the user
  whether those may be undone too, and if they agree, call it again with `include_others`. With no such steps on top,
  undo as you need. A step of another agent of this session isn't yours either: only the main session takes it back,
  with `include_others`. A subagent stops and reports it to the agent that started it.
  Designer keeps one Undo history, shared by all packages, so any other Undo can hit the user's
  step (it happened once; a Redo at once restored it). A call that fails after it changed something takes back its
  own step itself, only when that step, named with the call's tag, is on top (`_with_undo`, `server_tools/core.py`).
- **Name the graph in every call once another agent works here too,** in raw code as well: each agent's `open_graph`
  changes which graph is open. A call that would work on the open graph is then refused, and raw code isn't checked.
  `designer_status` names the open one. A screenshot is not refused: one of the window, the graph, the 2D view or the
  Properties panel names the open graph. A '3d' one shows the material of the graph opened last, so pass it `graph`.
- **A Designer the user opened is theirs: never close it.** If a task needs it closed or restarted, or needs Designer
  while it is closed, ask the user to save, close and reopen it, or to open it. Don't get around that with `kill` or a
  script, even when the user asks: tell them to close it, as Designer then asks them about unsaved work itself. A
  Designer an agent started is disposable: `quit_designer` ends it. Close yours when done, so the user doesn't start
  working in it.
- **`snapshot_graph` before risky or large edits** to a user's graph, then `diff_graph` and report the diff.
- **Say of each change you suggest whether you tried it.**
- **Never hot-reload the sd_claude_bridge_kve plugin** (`importlib.reload` inside Designer): the running server keeps
  references to the old module and the bridge breaks until Designer restarts.

## Which tool for what

Each tool's schema describes its parameters; this is when to reach for which.

- **Start:** `designer_status`; `quit_designer` (the rules).
- **Find and understand nodes:** `search_nodes`, then `describe_node` for connector ids, parameter types, **enum
  values**, library slider ranges. Never guess ids or enum numbers; pick values inside the slider range. Most atomic
  nodes, whose type `describe_graph` gives as an atomic name, have no graph of their own to open. Of the atomic nodes,
  only an FX-Map holds one from the start, and a Pixel or Value Processor once given a function ("designer facts", the
  `discovery` check of atomic nodes, and the `facts` check of what a pass over a graph's nodes reads).
- **Inspect a graph:** `describe_graph`, `list_graph_inputs`. On a big graph, `describe_graph(summary=True)` first,
  then `frame=` or `upstream_of=` for the part you need.
- **Safety net:** `undo_edits`, `snapshot_graph`, `list_snapshots`, `diff_graph` (the rules).
- **Look:** `preview_node` (any node, even one feeding no output), `screenshot_designer` (what the user sees),
  `open_graph` (first, so the user and screenshots see it). `preview_node(tiled=True)` shows a map's
  tiling seams, and `crop=` a detail at full resolution, up to `max_size`. A material on a mesh, in Designer's own
  renderer: `screenshot_designer('3d', graph=...)`; `mesh='Plane'`, `view='Top'` and `tiling=2` show how it repeats.
  A material made for one asset is judged on it: `mesh=` takes the path of the asset's mesh file.
  `shader_model` renders the material under another shader model, and `aov` one of its channels alone, by the 3D
  view's AOV names (`aov='Material roughness'`). What the 3D view shows, with no image:
  `screenshot_designer('3d', as_text=True)`, which gives the camera's yaw. With no default 3D state of the user's
  own, a Designer starts with the environment panorama_map at rotation 0. Its light stands in front of a camera at yaw about -104: a glossy surface seen low from
  there comes out white ("designer facts", the `facts` check of the default light).
- **Measure:** `node_stats` (exact numbers, a Value Processor's too; prefer them to eyeballing). Its `steps` gives
  those inside a Pixel Processor's function, its `against` compares two outputs, of two nodes or one. `check_tiling`
  (only horizontal for trim sheets); `preview_node(tiled=True, crop=...)` shows a seam it reports.
  `compare_to_reference`: tones against an image.
  `analyze_reference` reads a photo's palette as Gradient Map keys; its result says how to read its errors.
- **Tune a value:** `sweep_param`, not edit-rebuild-look loops. To match a picture, give it a reference
  (one parameter), or use `fit_to_reference` (up to four at once). Both match colours and how much of the image each
  covers, not shapes, sizes or layout: look at the image too, not only at the number.
- **Edit:** `apply_edits` for every node edit. Also `create_graph`, `remove_graph_input`,
  `set_graph_size`.
- **Write a function:** `set_function`. To change one, read it with `describe_graph(node_id=...)` or
  `describe_graph(function=...)`, then give `set_function` `changes` to its text, or that text edited. The tools
  keep the text they build a function from in the file, as a comment in its own graph. The read shows it whole. If it
  no longer compiles, a line says why: correct it. After a change by hand, which a line says, `changes` is refused. The
  text is then written from the nodes, as for a function without one, or they are listed if they hold a loop.
  In a Pixel Processor, every pixel makes all N passes of a loop, which costs little on the GPU and far more on the CPU.
  A long list costs more at each read, unless an image holds it (the scripting part, Loops and lists).
- **Build or change an FX-Map's graph:** `set_fx_map`. To change one, read it with
  `describe_graph(node_id=<the FX-Map node>)`, edit that node list, and give it back to `set_fx_map`.
- **Make graphs readable** (every graph you build or restructure): `arrange_graph` (positions only), then
  `apply_edits` `add_comment` ops for non-obvious choices, then an `add_frame` op per logical section, whose `nodes`
  fit takes in those nodes' comments. `edit_frame`'s `nodes` refits a frame after a re-arrange. `add_comment` puts a
  node's comment 32 below its body by default, so give `arrange_graph` a `spacing` of [200, 200] when nodes 96 units
  high carry comments: at its default 150, a comment of one line reaches into the node below, and 200 apart, comments
  of one and two lines reach none. A taller node, such as a Tile Sampler, needs more room.
  - **Portals when the wires get cluttered.** Check with `screenshot_designer('graph')` after `open_graph`. Signs: one
    output fanning out to many nodes, wires crossing sections, a bundle you can't follow. Then
    `set_link_display(mode='portal')`, typically `fanout_at_least=4` plus `longer_than=1000`, screenshot again, and keep
    short local wires visible.
- **Bigger logic:** `run_designer_script` (a script on disk, preferred for anything long) or `execute_designer_code`;
  `cancel_designer_job` aborts. First read every section of the guide's scripting part, which `get_guide('scripting')`
  lists, and hand back its receipt: until then those two refuse to run.
- **Output:** `open_package` for a .sbs file; `save_package`; `close_package` for your scratch packages, as they are;
  `export_outputs`; `sbsar_info` + `render_sbs` (exposed params, size, formats); `preview_maps` for rendered files.
  After a change that should leave the output as it was, export again into a new folder and compare the two:
  `preview_maps(compare_to=...)`.
- **Diagnose:** `read_designer_log` when the bridge misbehaves.

**Loop:** search/describe → build (script or `apply_edits`) → `describe_graph` + `preview_node` on intermediate nodes →
`sweep_param` → `node_stats` / `check_tiling` → render or export → `preview_maps` → fix → repeat. Look at the result,
on a mesh too (`screenshot_designer('3d', graph=...)`), before telling the user it works.

Fallback without MCP: `client/sd_run.py script.py [--timeout N]`, `-c CODE`, `--status`, `--cancel`, run with the
venv's Python 3.13, `mcp_server/venv/bin/python` (Windows: `mcp_server\venv\Scripts\python.exe`). It has no undo
grouping and no `ARGS`.

## Splitting Designer work across agents

For an agent that starts others. The rules above hold for each.

- **Split only big work.** Each subagent reads the guide itself: about 6,000 tokens for this core, and 31,000 more if it
  needs raw code. Designer runs their calls one at a time, so only the thinking runs in parallel.
- **A brief holds no code of yours.** It says that the subagent calls `get_guide()` first.
- **Give each subagent targets of its own,** and name them in its brief: a graph, nodes of a graph, or function graphs.
  Give each graph a name that no other open graph has. Given a name two have, a tool takes the one in the editor, else
  refuses. The address, `pkg:///<folders>/<name>`, picks one within a package.
- **Keep for yourself** what reaches the others' work: `cancel_designer_job` (it ends the job that runs and drops those
  that wait, theirs too), `set_link_display` (it reloads the package under them), `save_package`, `launch_designer` and
  `quit_designer`. Keep the last look at the result too.
- **A subagent's report says what it undid,** and which steps it needs undone but may not take back itself. The main
  session takes those back, once the others have stopped: `undo_edits` names them and refuses, then takes them back with
  `include_others`. A step goes only with all the steps on top of it.

## Environment facts

- Crash dumps: Designer's `Sentry-Crashpad/completed` (`pending` while uploading); an agent's on macOS under
  `/tmp/sd_mcp_<uid>_<port>/home` (older: `Crashpad-kept`). How: `server_tools/lifecycle.py`.

## First sd pitfalls

- `$outputsize` is log2 of the size in pixels (11 is 2048 px, 13 is 8192 px, the largest; `apply_edits`, `sweep_param`,
  `create_graph` and `set_graph_size` refuse more). That holds at Absolute, which is what `set` makes it; while
  inherited it is a log2 offset, and so is a graph input bound to it (`describe_graph` shows `0 x 0` for an overridable
  graph). Generators inherit the graph size; filters inherit from their input, a Pixel Processor from the graph. Node
  positions are node **centres**; a node is 96×96 graph units.
- **`sd.api.apiexception.APIException` derives from `BaseException`, not `Exception`:** `except Exception` won't catch
  it. Use `except (Exception, APIException)`.
- Valid atomic ids: `graph.getNodeDefinitions()` (29 in Designer 16; a function graph lists `sbs::function::*`). Check
  an id is in that set **before** `graph.newNode(id)`: an unknown id reportedly hangs Designer 15 (16 raises).
- Blend modes: copy 0, add 1, subtract 2 (enum id spelled `substract`), multiply 3, addsub 4, max 5, min 6, switch 7,
  divide 8, overlay 9, screen 10, softlight 11.

## Library node facts (Designer 16)

- `gradient_linear_1` with `rotation` 0: **1.0 at the top row, 0.0 at the bottom**, constant across x. With levels this
  makes a vertical coordinate, handy for per-row height profiles (bands, chamfers) in trim sheets.
- `tile_generator`: `Offset` is the row offset. The same layout and `Offset_Random_Seed` twice give a matching per-tile
  random mask, with `Luminance_Variation-Contrast` on the second.
- `bevel`: `distance` ~0.02–0.08 for small chamfers.
- Ready-made materials (`materials/pbr/...`): outputs start with `diffuse`, which is black on a metal (`metal_003`).
- `noise_anisotropic_noise`: default streaks run horizontally (`X_Amount`, `Y_Amount`).
- Atomic `hsl`: its `hue` goes round once every 0.5: 0, 0.5 and 1 give the same image, and 0.3 gives
  that of 0.8.
- Atomic `normal`: `inversedy=True` gives **OpenGL** normals (Blender): where height rises towards the top of the image,
  green is below 0.5 (a raised band's top chamfer is above 0.5).
- `curvature_smooth`'s `normal_format` (DirectX 0, OpenGL 1) must match the normals fed: 1 after atomic `normal` with
  `inversedy=True`, 0 after `inversedy=False`. The other value reads a horizontal ridge as concave.
- Atomic `blend`'s `opacity` input, `opacitymult` at 1, its default, in every `blendingmode`: a grey image there is
  the opacity. A colour one gave the `destination`, as opacity 0, also with R = G = B. Grey and colour are the image's
  type, LUM or RGBA, as `node_stats` names its format. A Pixel Processor's float with `colorswitch` on, its default,
  is RGBA, and so is the bitmap of an RGB PNG. The bitmap of an 8-bit grey PNG is LUM, a mask as it is. For a mask,
  turn a Pixel Processor's `colorswitch` off, or add Grayscale Conversion. The cases measured: A blend's opacity, in
  `get_guide('scripting', section='Images')`.
- Atomic `blend` of a grey image and a colour one: it gives its `destination`'s type, and a `source` of the other type
  blends as a zero of that type. So a grey `source` over a colour `destination` gives the `destination`, in every
  `blendingmode` but switch. The cases measured: A blend of a grey image and a colour one, in
  `get_guide('scripting', section='Images')`.

# Scripting: raw `sd` and Qt code

Read every section of this part before writing code for `execute_designer_code` or `run_designer_script`. The rules and
the first pitfalls are in the core, `get_guide()`. Changing this project itself: [AGENTS.md](../AGENTS.md).

## Nodes and graphs

- No `pysbs` (the Automation Toolkit is enterprise-licensed): everything goes through the in-app `sd` API via the
  bridge, plus `sbscooker`/`sbsrender`.
- Designer's Python has no numpy and no PIL (Pillow) ("designer facts", the `script_runner` check of the modules).
- Your own scripts outside Designer, run from a shell, run on the Python `designer_status` names: the server's venv. It
  has numpy, Pillow, scipy, scikit-image, OpenCV and matplotlib, and `designer_status` gives their versions. Never
  install into the venv: the server runs on it, and `install.py` installs its libraries from
  `mcp_server/requirements.txt`. Ask the user for a library the venv lacks.
- Code runs on Designer's main thread: a script that doesn't run Designer's events itself (`processEvents`) holds them
  all until it ends, so Designer's window neither redraws nor answers meanwhile ("designer facts", the `script_runner`
  check of events). A call that runs code in Designer waits until the script ends, but `cancel_designer_job` still
  answers (the `bridge` checks of a queued job and of a running job's cancel). Its abort takes effect the next time
  Python code runs, as its description says. Keep scripts finite.
- **The abort of a timeout or `cancel_designer_job`** comes from a trace hook in the plugin. A script catching
  `BaseException` swallows it: don't.
- **An abort landing where Python only reports an exception** (a finalizer such as every sd object's `__del__`, a
  weakref callback, a Qt slot) is raised again at the next traced event (in the script, a module it imports or a loop
  driven from C), also when the finalizer raises an error of its own or runs long.
- Atomic nodes: `graph.newNode('sbs::compositing::<name>')`, output connector `unique_filter_output`. Common inputs:
  `input1` (levels, blur, normal, warp, directionalwarp, transformation…), blend `source` / `destination` / `opacity`,
  warp `inputgradient`, directionalwarp `inputintensity`, output node `inputNodeOutput`.
- **Library graphs in a script:** they are in `app.getPath(SDApplicationPath.DefaultResourcesDir)/packages` and its
  subfolders; `pkgMgr.loadUserPackage(path)` loads one (check `getPackages()` first to reuse an open one), then
  `pkg.findResourceFromUrl('<graph id>')` and `graph.newInstanceNode(resource)`. A loaded library package is among
  `getUserPackages()` too: the API has no flag for it. The tools refuse to change a library graph, but your own code
  isn't checked: Designer takes an edit to a library graph, and a package using it sees it at once (seen by hand).
- Instance (library) nodes: connector ids are the library graph's identifiers (bevel: in `input`, outs `height` /
  `normal`; tile_generator: out `TileGenerator`).
- Slider ranges exist only for **library** node parameters, as annotations (`min`, `max`, `step`, `clamp`) on the
  referenced graph's input property. Atomic nodes have none.
- **Connections are reported from the queried node's side:** for `c` in `node.getPropertyConnections(prop)`,
  `getOutputPropertyNode()` / `getOutputProperty()` is `node`/`prop` itself and `getInputPropertyNode()` is the
  **other** node, whatever direction the data flows.
- **Output nodes:** annotation `usages` = `SDValueArray` of `SDValueUsage.sNew(SDUsage.sNew('baseColor', 'RGBA',
  'sRGB'))`; annotations `identifier` / `label` via `SDValueString`. The identifier becomes the exported/rendered file
  name; `apply_edits` sets all three. In your own code Designer checks little: a new output gets a name of its own
  (`output`, `output_1`), but two can be given the same one; other characters are rewritten (`../a b.c` gives
  `___a_b_c`; `1abc` and `a-b` stay); a usage's name, components and colour space are taken as given; another node
  raises. **Renaming an output reaches only what is open.** A graph using it through an instance, open during the
  rename, follows (connector and link renamed, also after saving and reloading). One that was closed keeps the old
  connector and computes black, with no error and not marked modified. A new instance wired from the new name computes
  right again, with default parameters. Renaming back with that graph open doesn't help: the connector and the link go
  too.
- **Graph size** is set with `graph.setInputPropertyValueFromId('$outputsize', SDValueInt2.sNew(int2(11, 11)))`;
  `setDefaultParentSize()` takes **pixels**. A node's `$format` and an absolute `$outputsize` only take effect with
  inheritance set to Absolute. The graph's own `$format` too (a new graph's follows its parent: 16 bits
  left a generator at RGBA8 until made Absolute). `apply_edits`' `set` op and `sweep_param` set Absolute for these. A
  `$randomseed` (graph or node) is the `set` op's exception, its inheritance left as it is: inherited, its value is
  added to its parent's seed (a render's, or the graph's), and only an inherited graph seed stays a control of the
  cooked .sbsar; made Absolute, it stops following its parent. **Changing a parameter's inheritance doesn't keep its
  value** (on a node's `$outputsize` and the graph's `$randomseed`, both directions; back to inherited gave the
  default): set the inheritance first, then the value. Compare computed pixels with a tolerance: two computes of one
  setting differed by 2/65535, and raw buffers carry row padding.
- Frames: `SDGraphObjectFrame.sNew(graph)` with `setTitle`, `setPosition` (top-left), `setSize`, `setColor`,
  `setDescription`; comments: `SDGraphObjectComment.sNew(graph)` or `sNewAsChild(node)` with `setPosition` (top-left)
  and `setDescription`; list them with `graph.getGraphObjects()`.
- **A comment made with `sNewAsChild(node)` is the node's** ("designer facts", the `editor_open_and_zoom` check of a
  node's comment, which also measures a free comment drawn from its top-left corner):
  - Its `getPosition` is its top-left corner's offset from the node's centre, and the graph view draws it there. It is
    (0, 0) as made: the comment then starts at the node's centre, over the node.
  - It moves with the node, its offset unchanged.
  - Deleting the node deletes it.
- **A node's body, as `getGraphNodeBBox` gives it** ("designer facts", the `editor_open_and_zoom` check of a node's
  body):
  - `getUIMgr().getGraphNodeBBox(viewID, node)` gives its top-left corner, width and height, from a graph view's id.
    Only the graph in the editor has a view (Graph views, under Designer UI).
  - A levels node's body is 96 units square. A Pixel Processor fed four images is 136.67 high.
  - It gives a body changed in the same script at once, before Designer processes any event.
  - A node's comment 32 units below the body has its top at or below the bottom of the node's scene item.
  - `apply_edits`' `add_comment` and a frame's `nodes` read the body so, with the graph in the editor, and take a
    96-unit square without it (layout's and `editor_open_and_zoom`'s checks of the ops).
  - A comment's scene item, the selectable one at z -100 whose top-left corner is the comment's, is there at once,
    before Designer processes any event, as large as after. A change of its text resizes it at once. A frame's `nodes`
    fit and `open_graph`'s fits of nodes and of the whole graph read it so. Out of the editor, a frame's fit takes a
    comment's top-left corner alone. Each of these fits takes the corner of a comment the graph view doesn't draw too,
    and its line counts them. A frame's fit so takes every comment while the Home screen is in front (Designer UI),
    where `getGraphNodeBBox` still reads the graph's bodies through its view's id, but no graph view is visible.

## Packages and files

- **Opening a .sbs file:** `open_package` does it. In a script, `pkgMgr.loadUserPackage(path)` of a package open with
  unsaved changes reads its file again and drops the changes, with no dialog: pass `reloadIfModified=False` to keep
  them. For a file Designer can't read, such as a broken one or one of a newer format, it returns `None` and raises
  nothing. A package whose dependency or linked image is gone opens with no dialog. A file of an older format opens
  updated, with unsaved changes ("designer facts", `save`). Once an open package's own file is gone, Designer gives
  that package for any path without a file (`getUserPackageFromFilePath`, a dependency's `getPackage()`): compare the
  paths (the same facts).
- **Saving a package that uses a graph of a never-saved package opens a modal "Save Dependency" file dialog**
  (`savePackage`, `savePackageAs`, `saveCopyOfPackageAs`, measured): the call waits for a person, a timer calling
  `reject()` didn't close it, and cancelling raises `SDApiError.Undefined`. The tools refuse first; in a script, check
  `pkg.getDependencies()` for an empty `getFilePath()`. A saved dependency with unsaved changes opens none. A
  never-saved package unloaded while in use (`unloadUserPackage`, as a script does) stays such a dependency until the
  nodes using it are deleted; a package's own graphs aren't listed. A dependency whose file is gone has a path and
  `getPackage()` `None`, and saves with no dialog.
- **A package unloaded while another uses it stays loaded** (`unloadUserPackage`; "designer facts", the `save` check
  of a saved package unloaded while in use): it leaves `getUserPackages()` but stays in `getPackages()` until the
  package using it is closed. The nodes using it compute again as before. So `close_package` and
  `set_link_display`, which reloads the package, refuse a package another open package uses, directly or through
  others, saved or not: close the one using it first.
- `pkgMgr.saveCopyOfPackageAs(pkg, path)` writes a copy without changing the package's path or saved state (what
  snapshots use); `savePackageAs` changes both. `SDPackage.isModified()` tells whether a package has unsaved changes. To
  close a build of a generated graph, `close_package` it before building the graph again under the same name: two open
  builds sharing a graph name can't be told apart by name. Builds already sharing a name: close a saved one by its file
  path, the one in the editor by name; any other needs a script that unloads those builds' packages.
- `SDPackage.getUID()` is the file's `<fileUID>`: unchanged by saving or Save As, and shared by a copy of the file
  loaded again and by a `saveCopyOfPackageAs` copy. A .sbs whose package-level `<fileUID>` (the first, before
  `<dependencies>`) is rewritten loads with the new UID. A package using another's graph stores the dependency by file
  name, its `<fileUID>` `"0"`, so a package whose UID changes (a snapshot restored over it) still serves it. Tell
  packages apart by file first. Two open packages of one UID, such as a file and its copy, stay apart in Designer: each
  computes with its own function graphs, and an edit, its Undo or a save of one leaves the other as it was ("designer
  facts", `save`). `mHandle` differs for every Python object wrapping the same package, so it identifies
  nothing.
- **Portals** are a per-connection display flag (`<displayType v="1"/>` in a node's own `<connections>/<connection>` in
  the .sbs; function graphs on parameters have their own connections, leave those alone) that the API can't read or set,
  so `set_link_display` uses the **file-level edit pattern** (Designer's own Dot-node portals:
  `server_tools/layout.py`). Use it for other things the API can't do: snapshot the live graph and copy the saved file,
  decide on the copy (no change → no save), save, edit the .sbs XML, then unload, load and reopen as **three separate
  bridge calls** (back to back, Designer once crashed while tearing down the old views; returning to its event loop
  between the steps lets that finish: the bridge runs it between two calls, and an unload's widgets were all gone by
  the next call, so no pause is needed; measured in Designers an agent started, hidden and on screen, not the active
  app). If it recurs, read the newest crash dump's crashing module first.
  A package whose graphs were **never opened in a view** has nothing to tear down, so a script that builds one can save,
  edit and reload it in one call (the example script does, for its portals). Afterwards, check with `diff_graph` plus
  `node_stats`.
- **Inheritance numbers differ between the API and the file.** API `SDPropertyInheritanceMethod`: RelativeToInput 0,
  RelativeToParent 1, Absolute 2. A .sbs `<relativeTo>`: 0 absolute, 1 relative to parent, 2 relative to input; the
  default isn't stored (parent for a graph; a node's is its own, relative to input on a blur, relative to parent on an
  instance with no input).

## Values

- **Imports:** most classes of the API are each in a module of its name in lower case: `SDValueFloat2` in
  `sd.api.sdvaluefloat2`, `SDSBSFunctionGraph` in `sd.api.sbs.sdsbsfunctiongraph`. `float2`, `int2`, `ColorRGBA` and
  the like are in `sd.api.sdbasetypes`, and `SDPropertyCategory` and `SDPropertyInheritanceMethod` in
  `sd.api.sdproperty`. A value class's `sNew` makes a value, such as `SDValueInt.sNew(5)` and
  `SDValueFloat2.sNew(float2(0.5, 1))`, and `node.setPropertyValue(prop, value)` sets it.
- Property types matter (`node.getPropertyFromId(id, SDPropertyCategory.Input).getType()`): levels `levelin*/levelout*`
  are **float4**; uniform `outputcolor` is **ColorRGBA**; `blendingmode`, `$format`, `$tiling` are **enums** (set via an
  enumerator's `getDefaultValue()` or `SDValueEnum.sFromValueId('sbs::compositing::format', '8_bits_per_channel')`, two
  strings: the type's `getId()` and that of one of its `getEnumerators()`). `apply_edits`' `set` op converts for you and
  validates before changing anything.
- **An instance's value set to its graph's default is no value set,** and follows the default (the `node_copies` check
  of what a copy relies on). A float set to 0.5, the default, read 0.7 and then 0.9 as the default changed to those. One
  set to 0.7 while the default was 0.5 read 0.7 throughout.
- `$format` enum ids: `8_bits_per_channel`, `16_bits_per_channel`, `hdr_low_precision`, `hdr_high_precision` (type
  `sbs::compositing::format`).
- **Gradient Map keys and Curve points** ("designer facts", the `params` check of keys; Undo, the `undo` category).
  Measured on a 16 px ramp in 32-bit float:
  - **The types:** a gradient's `gradientrgba` is an `SDTypeArray<sbs::compositing::gradient_key_rgba>`, whose
    members are `value` (ColorRGBA), `position` and `midpoint` (floats). A curve's `curveluminance`, `curvered`,
    `curvegreen`, `curveblue` and `curvealpha` are `SDTypeArray<sbs::compositing::curve_key>`, whose members are
    `position`, `left` and `right` (float2), and `isLocked`, `isLeftBroken` and `isRightBroken` (bools).
    `interpmode` (an int, 0) and `smoothness` (a float, 0.5) are the gradient node's own parameters, not a key's.
  - **A new node** has no keys, and `getDefaultValue()` of these parameters is None. A new `gradient_key_rgba` holds
    the colour (0, 0, 0, 1), position 0 and midpoint 0. A new `curve_key` holds (0, 0) in all three points, and False
    in each bool.
  - **Setting:** `node.setPropertyValue(prop, array)` takes an `SDValueArray` built with `SDValueArray.sNew(item, 0)`
    and `pushBack` of `SDValueStruct.sNew(item)` structs, and keeps the keys in the order given. It takes an array of
    another item type too, raising nothing: an array of `curve_key` became one key of the new key's values, and an
    array of floats no key. An empty array removes every key. A curve point's `isLocked` and broken flags read back as
    set. A value read is a copy: a set after the read leaves it
    as it was, and changing it changes nothing on the node. The array set is copied too. One Undo of `apply_edits`'
    set reverts a gradient's keys and a curve's points, and Redo brings them back (the `undo` category). The keys and
    their order survive a save and a reload.
  - **A gradient computes** its keys sorted by position, each key's colour exact at its position:
    - with no keys, it gives its input as a grey colour; with one key, that colour everywhere;
    - outside the first and last keys, the nearest key's colour;
    - a colour beyond 0..1 is kept in a float format, and alpha is interpolated too;
    - a key below position 0 (-0.1) made every pixel the last key's colour. One above 1 (1.5) is taken;
    - with `colorswitch` off, it gives the mean of the colour's R, G and B;
    - the midpoints, the `interpmode`s, two keys at one position and a colour image fed: `apply_edits`' `ops`, its
      `set` op.
  - **A curve computes** its points sorted by x, joined by Bezier segments whose handles are absolute points:
    - with no points it gives its input as it is, and with one point, its handles on it, that y everywhere;
    - handles on their point give straight lines. A point made from its position alone keeps its handles at (0, 0),
      which bend the curve: (0, 1) and (1, 0) so gave 0.072 at 0.2, where the line gives 0.8;
    - `isLocked` changes nothing computed. A side marked broken (`isLeftBroken`, `isRightBroken`) computes as if its
      handle were on its point, each side on its own: the first point's right side broken gave the curve with that
      handle on its point, and so did the second point's left side. Both sides of every point broken gave the
      straight line. A side facing no segment, the first point's left, its handle off its point, changed nothing,
      broken or not;
    - two points at one x make a step, each side of it the point given on that side;
    - outside the first and last points, the nearest point's y. A y beyond 0..1 is kept in a float format. A point at
      x -0.2 made the pixel at 0 compute 0, off the line through the points;
    - which arrays act on a grey input and on a colour one: `apply_edits`' `ops`, its `set` op.

  `apply_edits`' `set` builds these keys and points from plain lists.

## Images

- Bitmaps: `SDResourceBitmap.sNewFromFile(pkg, path, EmbedMethod.X)` + `graph.newInstanceNode(res)` gives an atomic
  `bitmap` node (out `unique_filter_output`, param `bitmapresourcepath` = `pkg:///<resource id>`). The `EmbedMethod`
  docstrings in `sdresource.py` are shifted by one: `Linked` references the original file; `CopiedAndLinked` copies it
  into `<package>.resources/` with an `XXXXXX-` prefix (before the package's first save, into
  `<QDir.tempPath()>/Adobe/Adobe Substance 3D Designer/` (Designer's own temp folder), moved on saving; copies there
  stay after an unsaved package closes, and a later copy of a taken name gets `1-`, `2-`... in front); `BinaryEmbedded`
  raises `NotSupported`. The node's `$outputsize` is the log2 of each of the image's sides, rounded up, and the image
  is stretched to that size with a bilinear filter, not padded: a 50x10 image computed 64x16, its two halves meeting
  at x 32 with two pixels blended. A side computes 8192 px at most, even where `$outputsize` reads 14, the image shrunk
  to it: a 9000x10 image computed 8192x16, two pixels blended at its halves' boundary ("designer facts", the `bitmaps`
  check of bitmap sizes). A JPEG's EXIF orientation is applied (3, 6 and 8 measured, and a multi-picture JPEG's, saved
  as .jpg), and a PNG's (eXIf) and a TIFF's are kept in the stored frame (the `bitmaps` check of orientations).
- **Pixel buffers:** a texture's raw buffer, which `node_stats` reads: little-endian, uint8 / uint16 / float16 / float32
  per `getPixelFormat()`, row stride `getRowPitch()`. Outputs seen so far are `RGBA*` or `LUM*` (even an imported RGB
  JPG or grey+alpha PNG computes as `RGBA8`). `SBSPixelFormat` has other layouts, none seen so far: `RGB*`, `BGR8`,
  `BGRA8` and `LUMALPHA*`.
- `graph.compute()` computes the nodes feeding an **output node**. In a graph with one, a compute takes over 0.5 s
  however small the graph, with nothing changed since the last compute too ("designer facts", the `facts` check of
  compute's floor). On 2026-12-13, on macOS with Designer 16.1.0, a 3-node 4×4 graph and a 63-node one took 0.91 to
  1.53 s per compute. A `sample` of the main thread during computes found it sleeping inside Designer in 2105 of 2111
  samples. Where each figure was measured: `tests/test_all_tools/facts/designer_scripts/compute_floor.py`.

  Build what you need to read, compute once, then read every node. `node.getPropertyValue(outputProp).get()` is then an
  `SDTexture`. A node feeding no output got no texture in a fresh graph but did in the self-test's busier one, so rely
  on neither: attach a temporary output node, as `preview_node` and `node_stats` do.
- **The greys of a colour image** ("designer facts", the `bitmaps` check of greys), measured in 32-bit float:
  - Grayscale Conversion's default `channelsweights`, (0.33, 0.33, 0.33, 0) as `describe_node` shows them, compute the
    mean of R, G and B, and so do those values set: red gave 0.3333 and white 1. Other weights are taken as given,
    not divided by their sum: (0.34, 0.33, 0.33, 0), summing to 1, gave 0.34 on red, and (0.5, 0.5, 0.5, 0) and
    (0.1, 0.1, 0.1, 0) gave 1.5 and 0.3 on white.
  - Grayscale Conversion Advanced's `grayscale_type`: 0 Desaturation, the mean of the largest and the smallest of R, G
    and B; 1 Luma, Rec.601's weights (0.299, 0.587, 0.114); 2 Average, the mean; 3 Max; 4 Min. Its default is
    Desaturation.
- **A blend's opacity** ("designer facts", the `facts` check of a blend's opacity): an atomic blend, `blendingmode`
  copy, `opacitymult` at its default. Its sides are colour, a white `source` over a `destination` of (0.2, 0.4, 0.6,
  1), or grey, white over 0.2, in 8-bit, 16-bit and 32-bit float graphs. Fed into its `opacity` input:
  - grey images (LUM) gave their value as the opacity: a `uniform` and a Pixel Processor's float, each with
    `colorswitch` off, the bitmap of an 8-bit grey PNG (mode L), and Grayscale Conversion of three colour images: a
    `uniform`, a Pixel Processor's float with `colorswitch` on, and the bitmap of an RGB PNG whose R, G and B are
    equal;
  - colour images (RGBA) gave the `destination`, as opacity 0: `uniform`s with `colorswitch` on of grey, white, red,
    green and blue, white at alpha 0.5, a Pixel Processor's float with `colorswitch` on, and the bitmap of an RGB PNG
    whose R, G and B are equal;
  - with nothing connected, the blend gave its `source`.

  Every `blendingmode` was measured too, in a 32-bit float graph, a source of (0.7, 0.5, 0.3, 1) over that
  destination. In each, a grey `uniform` 0.5 gave the blend that `opacitymult` 0.5 gives with nothing connected. A
  colour `uniform` (0.5, 0.5, 0.5, 1) gave the one `opacitymult` 0 gives, the `destination`. The blends of
  `opacitymult` 0.5 and 0 differ in each mode.
- **A blend of a grey image and a colour one** ("designer facts", the `facts` check of a blend of a grey image and a
  colour one): an atomic blend whose `source` and `destination` differ in type, LUM and RGBA, gives the
  `destination`'s type. Its `source` blends as a zero of that type:
  - a grey `source` 0.3 over a colour `destination` of (0.2, 0.4, 0.6, 1) gave what a colour `uniform` (0, 0, 0, 0)
    gives there. In every `blendingmode` but switch, that was the `destination`;
  - a colour `source` of (0.3, 0.3, 0.3, 1) over a grey `destination` 0.2 gave what a grey `uniform` 0 gives there.

  Both were measured in a 32-bit float graph, in every `blendingmode`, with nothing in `opacity` and with a grey
  `uniform` 0.5 there. Each differed from the blend of a `source` 0.3 of the `destination`'s type. Designer drew the
  link of a LUM16 grey `source` into an RGBA8 colour `destination` red and dotted, and solid once the `destination`
  was grey (seen once, in a demo).

## Functions

Building a function graph, from The definitions on: "designer facts", the `functions` checks.

- **Exposing a parameter** = a graph input via `graph.newProperty(id, type, SDPropertyCategory.Input)` (annotations
  `label`, `min`, `max`, `step`, `group`…) plus a function graph on the node parameter (`node.newPropertyGraph(prop,
  'SDSBSFunctionGraph')`) whose output node is `sbs::function::get_<type>` with `__constant__` = the input id
  (`get_float1..4`, `get_integer1..4`, `get_bool`, `get_string`). Use the parameter's own type; enums → int. What a
  function graph on a parameter does (float4 and enum parameters of atomic nodes, float4 of an instance node, "designer
  facts"; only a graph with an output node drives the value, and `fg.getOutputNodes()` tells, also after a reload):

  | Function graph | Output follows | `setPropertyValue` | `deletePropertyGraph` | The tools |
  |---|---|---|---|---|
  | None | stored value | sets it | - | set, sweep, expose |
  | Empty | stored value | sets it, **deletes the graph** | stored value stays reset | set, sweep, expose (reuses it) |
  | Nodes, no output node | stored value | sets it, **deletes the graph and its nodes** | stored value stays reset | refuse, and say it drives nothing; `set_function` replaces it |
  | Nodes and an output node | the function | sets it, **deletes the graph and its nodes** | stored value stays reset | refuse; `set_function` replaces it |

  `$` parameters differ: `deletePropertyGraph` switches them back to the node's default inheritance (relative to input
  on a levels node, all six; relative to parent on an instance node, `$outputsize` measured), so put the inheritance
  back, then set the value. At Absolute, `$outputsize` with an empty function or none reaching an output node follows
  its input or parent, not the stored value. An enum parameter takes any int; for one beyond its values, `get()` raises.
  Adding a function graph resets the stored value to the default. **Never add one to a curve's `exposecurve`:**
  `newPropertyGraph` crashed Designer 16.1 there (a probe, not a check), so the tools refuse it. `newPropertyGraph` on a
  parameter that has one returns it, nodes kept. A graph has one output node: `setOutputNode(k, True)` moves it to `k`,
  leaving the old function unused. A `get` node not feeding the output has no effect. An FX-Map's functions (the section
  FX-Maps) read the graph's inputs too, and drive the node's output. A function on the graph's own parameter drives it
  too (measured on `$outputsize`), but `SDGraph` has no `getPropertyGraph`, so the tools read those from the package's
  file, as last saved: `describe_graph` and `list_graph_inputs` name them. Any value set there but the one shown
  replaces it: `set` and `set_graph_size` say so; a sweep refuses. Removing an input that a connected `get` reads
  changes the output with no error: `remove_graph_input` looks for one first.
- **The definitions:** `app.getModuleMgr().getModuleFromId('sbs::function').getDefinitions()` lists 85. Each has
  its inputs and one output, `unique_filter_output`. Read a property's types with `getTypes()`. `getType()` gives
  only the first: `int` for an unconnected `add`, which lists all eight number types. Every input but `__constant__`
  connects. `fg.newNode('sbs::function::add')` makes a node in the function graph `fg`, and
  `m.newPropertyConnectionFromId('unique_filter_output', n, 'a')` puts `m`'s result into `n`'s input `a`.
- **Input ids:** `a` and `b` on operators and comparisons, `a` alone on one-argument functions. `mulscalar` takes `a`
  and `scalar`, `lerp` `a`, `b` and `x`, `ifelse` `condition`, `ifpath` and `elsepath`, `cartesian` `rho` and
  `theta`. Vectors take `componentsin` and `componentslast`, swizzles `vector`, the casts (`tofloat*`, `toint*`)
  `value`, `samplecol` and `samplelum` `pos`. `atan2` takes one float2, `a`. There is no `clamp`, `length`,
  `normalize`, `step`, `frac`, `asin` or `acos`.
- **`atan2`** of a float2 (x, y) gives atan2(y, x) in radians: (1, 0) gives 0, (0, 1) π/2, (-1, 0) π and (0, -1)
  -π/2. So y is the second component, a `vector2`'s `componentslast`.
- **Variables:** a `get_*` node whose `__constant__` is a variable's name reads it. In a Pixel Processor of an 8 px
  graph, `get_float2` reads `$pos` as the pixel's centre over the size, y from the top row: (0.06, 0.06) at pixel
  (0, 0) and (0.69, 0.31) at pixel (5, 2), read at 8 bits. `get_float2` reads `$size` as (8, 8) and `$sizelog2` as
  (3, 3), and `get_integer1` reads `$tiling` as 3. In a Value Processor's function of that graph, `$pos` reads (0, 0)
  and `$size` (8, 8). In a parameter's (a blend's `opacitymult`), `$size` reads (8, 8), and `$pos` isn't the pixel's:
  at pixel (5, 2), where a Pixel Processor's reads (0.69, 0.31), it reads something else. A function graph reading
  `$pos` reads (0, 0) when the Value Processor's function calls it, and not the pixel's when `opacitymult` does. So
  `$pos` is the pixel's only in a Pixel Processor's function and the function graphs one calls. Adobe's
  system-variables page gives these types, and a float for `$time`, which reads 0 (the `fx_maps` checks). Adobe's page
  lists `$depth`, `$depthpow2` and `$number` under the FX-Map (the section FX-Maps). Three more variables were read in
  that 8 px graph with the getter of Adobe's type, in a Pixel Processor's function, a Value Processor's and
  `opacitymult`, and read the same in all three:
  - `$physicalsize`, with `get_float3`, reads the graph's `physical_size` annotation: (40, 80, 120) once set to it,
    and (0, 0, 0) before, in a Value Processor's function;
  - `$pixelratio`, with `get_integer1`, reads the node's own `$pixelratio` parameter: 0 made Absolute at `stretch`,
    and 1 at `square`. At each node's default inheritance it reads 1: relative to its parent on a Pixel or Value
    Processor, to its input on a blend;
  - `$normalformat`, with `get_integer1`, reads 0 with Designer's default settings, as `$notavariable`, a name
    Designer doesn't have, does. Adobe's page says it has no effect in Designer.
- **Types:** an `add`'s first connection settles its inputs and output: a float2 into its `a`, or into its `b`, makes
  `a`, `b` and the output float2. **A connection of the wrong type is made anyway, raising nothing**, such
  as a float into that `add`'s `b`, or into `samplecol`'s float2 `pos`: the input then holds that one connection.
  That `add` of a float2 and a float computes the float2 alone, so check the types before connecting. `gt` takes int
  or float and gives a bool. `ifelse` lists eleven types until `ifpath` is connected, then takes its type. `dot` of a
  float2 gives a float, and `mulscalar` of a float3 a float3.
- **Constants:** `__constant__` takes the value class of the node's type: `SDValueFloat` on `const_float1`,
  `SDValueFloat2` to `SDValueFloat4` on `const_float2` to `const_float4`, and so on for `const_int*` (`SDValueInt`
  on `const_int1`), `const_bool`, and `SDValueString` on `const_string`, the `get_*` nodes and `set` (`set` by the
  `fx_maps` checks). `n.setInputPropertyValueFromId('__constant__', value)` sets it. Another class raised
  `APIException` `InvalidType`: an `SDValueFloat` on `const_float2`, an `SDValueInt` on `const_float1`.
- **Swizzles:** `swizzle1`'s `__constant__` is an int, 0 for x up to 3 for w. `swizzle2` to `swizzle4` take an int2
  to int4, one index per component of the result: (2, 0) gives (z, x), and (3, 2, 1, 0) gives (w, z, y, x).
- **Reading one back:** `getNodes()` lists the nodes in the order they were built. `get()` of a `__constant__` gave
  a float, int, bool or str, and an `int2` or `float2` of `x` and `y`, the only vectors read. A float comes back in
  32 bits: 0.1234567891 and 0.12345679 both give 0.12345679104328156. An instance node has no `__constant__`. The
  resource it references has the function graph's identifier, and the URL `pkg:///<identifier>?dependency=<n>`.
- **The text a function was built from** is kept in the function's own graph, as one comment below its nodes, in each
  kind of function (the `functions` check of the text):
  - `set_function` and `set_fx_map` write it: a line saying which tools built the nodes, then the expression, whole.
    Building the function again replaces it, in the same undo step. A comment made by hand there stays, except in a
    parameter's function without nodes. One on a node replaced becomes a free one at its place;
  - it survives a save and a reload. The cooked `.sbsar` doesn't hold it (a probe, not a check);
  - `describe_graph` shows it while it compiles to the nodes there. Once it compiles to others, as after a change by
    hand, a line says so, then a text written from the nodes, or their list, but for a lost call (Input values and
    function graphs);
  - a text the compiler refuses is shown too, to be corrected, under a line giving the reason: an input or a function
    graph it names is gone or takes other inputs, or a graph input took a name it binds. The nodes may have been changed
    by hand too: `list_nodes` lists them. An FX-Map's node list given back with such a text as it is leaves that
    function as it is;
  - `diff_graph` shows its changes. `describe_graph` of the whole graph omits it;
  - it also holds the names the function's result doesn't use, which the tool's result lists. They have no nodes, nor
    has a loop giving only such names. A name read only for its own next value, as in `total = total + x`, is one.
- **Vectors:** `vector3` and `vector4` put `componentsin` first. `vector3` takes a float or a float2 on each input,
  `vector4` a float, a float2 or a float3. Sizes that don't add up connect too, raising nothing: the missing
  components compute 0, and the extra are dropped.
- **What nodes compute**, of asymmetric constants, against Python's values:
  - as Python does: the order of `vector2` to `vector4`, `ivector2` to `ivector4`, the swizzles and the `iswizzle`s;
    `sub`, `div`, `pow`, `mod` and `lerp` (`x` weighs `b`), and `sub`, `div`, `pow`, `mod`, `min` and `max` of two
    float2 component by component; `lr`, `lreq`, `gt`, `gteq`, `eq` and `noteq` as `<`, `<=`, `>`, `>=`, `==` and
    `!=`; `and`, `or` and `not`. Float `mod` of -0.3 by 1 gives 0.7, as Python's `%`;
  - so do `abs`, `sqrt`, `sin`, `cos`, `tan` (angles in radians), `exp`, `log` (the natural one), `log2`, `pow2` as
    `2 ** x`, `floor` and `ceil` (-0.3 gives -1 and 0), `neg`, `min`, `max` and `dot` of floats. `rand` of 0.1 gave
    a value from 0 to 0.1. `rand` of 1 in a Pixel Processor gave values varying from pixel to pixel;
  - `ifelse` takes `ifpath` when the condition is true. `cartesian` takes (rho, theta), theta in radians. `mul` of
    two float2 multiplies them component by component. `toint1` to `toint4` truncate (1.7 gives 1, 2.5 gives 2), and
    so does `div` of the ints 7 and 2 (3);
  - **an int below 0 can compute a wrong value** (measured on macOS arm64), by where the int comes from:
    - from constants, it does. `lr` of -1 and 1 is false. `div` of 7 by -2, `mod` of -7 by 3, `neg` of 3 and `toint1`
      of -1.7 give 0. A constant -7 cast to a float gives 5 or more, as does `sub` of the ints 2 and 5. Write signed
      constants as floats;
    - from an int graph input, it does in a Pixel Processor on the GPU, which reads the input as a large number: with
      -1, `k < 0` is false, and `2 + k` is no 1. A Value Processor's function and a parameter's read it right, and so
      did `sbsrender`'s CPU engine (a probe, not a check);
    - from a float graph input, these are right, in a Pixel Processor and a Value Processor. With `g` at -5.0,
      `int(g) < 0` is true and `int(g) + 6` is 1. In a probe, not a check, `float(int(g))` gave -5, `int(g) % 3` gave 1
      and `int(g) / 2` gave -2, but 0 in a Pixel Processor on `sbsrender`'s `ogl3` engine. `set_function` refuses
      `-int(g)`. So take a signed whole number as `int(g)` of a float input;
    - from `$pos` or a loop's counter, it compares right, as an index does, and a counter's `%` is Python's (Loops and
      lists). A cast to a float (`float(i - 1)`), `abs`, `*` and `/`, which truncates toward 0, were right too of a
      counter below 0, in a Pixel Processor's, a Value Processor's and a parameter's function, rendered too (a probe,
      not a check);
  - **an int above 16777216 can compute a wrong value in a Pixel Processor,** as a 32-bit float holds it:
    `x + 16777216 - 16777215` did (a probe, not a check).
- **A function's own variables:** a `set` node writes the variable its `__constant__` names, and a `get_*` node of its
  type reads it. A `sequence` runs `seqin`, then `seqlast`, whose value it gives:
  - a `get_*` node reads its variable once. Read before and after a second `set`, one node gave the first value both
    times, so make a new one after each `set`;
  - a name no function sets reads 0, those of a function graph's callers and of an FX-Map's nodes above included. One
    set elsewhere, but not before the read, reads anything: one set to 0.7 in the arm an `ifelse` didn't take read 0.7.
    Set each name before it is read, on every path;
  - a function graph shares its variables with its caller: one setting its own `n` changed the caller's `n`. The
    functions of one node's parameters share theirs, in an FX-Map with the nodes below too. There one name of two
    types computed wrong values, and `sbscooker` refused the package (a probe, not a check). An input's id never holds a
    `.` (`y.1` becomes `y_1`), so a variable named with one is no input's.
- **The while node:** `init` runs once. Then `cond` is read before each pass, and the `loop` runs until `cond` is
  **true**: it is an exit test. Values go from pass to pass, and out of the loop, in variables:
  - `__constant__` caps the passes, and a loop it ends says nothing. It is 32 on a new node, and -1 sets no cap;
  - after no pass, the node itself gives 0, not `init`'s value. So read a result with a `sequence` of the node, then a
    `get_*`;
  - **a node that feeds `cond` or `loop`, directly or through others, must feed nothing outside the loop.** Designer
    computes a wrong value, raising nothing (0.1 for a loop giving 0.5), and `sbscooker` refuses the package. A value
    from outside goes in through a `set` in `init`, and a `get_*` node made for the loop reads it.
- **A function on a `$` parameter** of a uniform colour in a 64 px graph: at its default inheritance,
  RelativeToParent, one on `$outputsize` gives an offset (the int2 (1, 1) computed 128 px), and one on `$format` is
  ignored (the int 1 left RGBA8). Made Absolute after the function is built, the function stays and both take effect:
  2 px, and RGBA16. `set_function` makes them Absolute, as `set` does.

## Loops and lists

The facts of this section: the `functions` checks, against Python's arithmetic, but for the times.

- **Loops in `set_function`'s expression** compute what the same Python does: a sum, the smallest, the index of the
  nearest, nested loops, two in a row, a function graph's loop called in a loop, one in a Value Processor, on a
  parameter or in an FX-Map's `opacity`. `render_sbs` renders the same. But an int divided by an int truncates, the
  counter included (`i / 2` is 1 in the pass where `i` is 3):
  - `range(0)` makes no pass, and the names keep their values. A loop can't end early: a name stays as it is with
    `name = value if condition else name`. What a body computes is computed again in each pass, so a value no pass
    changes costs less bound before the loop. `rand` gives another value in each pass;
  - a name first bound in a body is bound once in it, and holds its value to the end of the pass. One bound before the
    loop can be given new values;
  - a name is a variable of the function's own in its nodes, such as `total.1.3fa9c1b2` for `total`, or a constant when
    it is bound to a number that no loop changes. The hash, of its type and the function's text, keeps it apart from the
    names of the other functions it shares variables with (Functions, A function's own variables);
  - a loop's nodes have no other text than the one kept with them (Functions). Without it, `describe_graph` lists them,
    and gives a function in an FX-Map as `{"kept": true}`;
  - what one Pixel Processor costs at 2048 px, summing a `sin` per pass (a probe with `sbsrender` on an M1 Max, not
    a check):

    | | Loop, GPU | Written out, GPU | Loop, CPU | Written out, CPU |
    |---|---|---|---|---|
    | 16 passes | under 2 ms | under 2 ms | 37 ms | 20 ms |
    | 144 passes | 5 ms | 4 ms | 350 ms | 220 ms |
    | 1,000 passes | 18 ms | not measured | 2.4 s | not measured |

    The loop is the same 44 nodes at any N. The sum written out for 144 is 1,592 nodes.
- **A loop's value and an input value's (`#name`) are lost on some parameters,** a called function graph's loop too,
  though the same value computed without them arrives. `set_function` and `set_fx_map` refuse both there. A
  function graph given a loop is built, and the result names each function calling it there. Those of the nodes inside
  an FX-Map are in `set_fx_map`'s description. Each enum, int and bool parameter of the atomic nodes was measured, but a
  curve's `exposecurve` and an FX-Map node's `culling`. Of the 42 float and colour ones, both are lost on 3 and arrive
  on 38, and a Pixel Processor's `$pixelsize` showed nothing (a probe, not a check, but for the 3). On these, an input
  value never came, and a loop's value came in some runs only, in Designer and rendered:
  - `$format`, `$tiling` and `$pixelratio`, each on one node;
  - a blend's `blendingmode`, `colorblending`, `alphablending` and `maskrectangle`, and a shuffle's four `channel...`;
  - `addressingrepeat` of a curve, a gradient and a dyngradient, a gradient's `interpmode` and `smoothness`, and a
    dyngradient's `uvselector`;
  - a bitmap's `resizemode`, `resizealignment` and `paddingcolor`, and a transformation's `mipmapmode`;
  - a distance's `combinedistance`, a grayscaleconversion's `alphamult` and a levels' `clampinterm`;
  - a text's `text`, the one string parameter measured, where a string picked from a list arrives;
  - an input value alone, a loop's arriving: `$randomseed` (a Pixel Processor's, and two library noises' in a probe, not
    a check), a bitmap's `resizemethod` and a transformation's `filtering`;
  - a loop on an instance's input that drives one of these in its graph (a probe with a `blendingmode`, not a check).
    Nothing refuses it there;
  - on an atomic node's `colorswitch`, any function is ignored: the default comes back. So the tools refuse one.
- **Lists in `set_function`'s expression:** `points[i]` gives what the same Python does, but at an index out of range.
  It does in each kind of function that loops do, inside loops and outside, and `render_sbs` renders the same:
  - an index doesn't wrap: past the end it gives the last item, and below 0 the first, computed from `$pos`, a loop's
    counter or a float graph input. So `points[i - 1]` is the first item where `i` is 0, and the last one in Python. To
    wrap, write `points[(i - 1) % len(points)]`. For a value of your own, write
    `points[i - 1] if i > 0 else float2(0.5, 0.5)`. An index below 0 gives the last item when it uses an int graph input
    in a Pixel Processor on the GPU, alone (`points[k]`) or in a sum, or only int constants (`int(0) - 1`): Functions,
    an int below 0. A number written as the index must be one of the list's;
  - in an index and in a `range`, `+`, `-`, `*`, `//` and `%` of whole numbers and lengths give a whole number:
    `range(len(points) - 1)`, `range(len(points) // 2)`, or `points[len(points) - 1 - i]` to read a list backwards.
    Anywhere else `2 * 8` is a float, and `//` is refused;
  - numbers all whole are ints, and one with a decimal point makes them all floats. An item computed keeps the value
    it had where the list is bound;
  - each read costs about 4 nodes an item, so an item used twice costs less bound to a name (`p = points[i]`). In a
    function holding a loop, each item computed adds 2 nodes. `set_function` took about 0.6 s for a list of 64 float2
    and 7 s for one of 256, each in place of one as long (a probe on an M1 Max, not a check);
  - a small image holds a list too, and a read of it is one `sample`, whatever the length. What one Pixel Processor
    costs at 2048 px, a loop of 144 passes reading one float in each (a probe as for the loops' times, not a check):

    | | No list | 16 items | 64 items | 256 items | An image of 256 |
    |---|---|---|---|---|---|
    | GPU | 5 ms | 6 ms | 19 ms | 66 ms | 5 ms |
    | CPU | 300 ms | 550 ms | 1.7 s | 4.9 s | 470 ms |

    So a list of 16 items cost about a fifth more than the image, and one of 64 nearly four times as much;
  - such an image is a Pixel Processor whose function holds the list and gives each pixel its item
    (`values[int($pos.x * 64)]`), so it takes as many nodes and as long to build. Another function's `sample` reads
    every item exactly, negative ones and those above 1 too, when:
    - its `$outputsize` is 1 px high and at least as wide as the list is long: `[6, 0]` is 64 x 1 px. A side is a power
      of 2, so 50 items take 64 px, the last ones repeating the last item;
    - its `$format` is 32-bit float, `hdr_high_precision`. 16-bit float rounds (by up to 0.015 for values up to 30),
      and 16 bits hold only 0 to 1;
    - the position is the pixel's centre, `float2((float(i) + 0.5) / 64, 0.5)`, with the `nearest` filter. With
      `wrap='clamp'`, an index out of range gives the nearest end. With `repeat`, it starts over after the image's
      width, so past 50 items in 64 px it first gives the last item.

## Processors

The facts of this section: "designer facts", the `functions` checks.

- **A processor's function:** a new Pixel or Value Processor has none: `getPropertyGraph` and
  `getReferencedResource()` give None. `newPropertyGraph(prop, 'SDSBSFunctionGraph')` makes it.
- **`perpixel`** lists float4 whatever `colorswitch` says (on by default), also once its function's output node is a
  float, with `colorswitch` on or off. What that output computes:
  - `colorswitch` on gives a colour texture (RGBA8 in an 8-bit graph): a float4 is the colour, a float its value in
    R, G and B, alpha 1;
  - `colorswitch` off gives a grayscale one (LUM8 in an 8-bit graph): a float is the value, a float4 the mean of its
    R, G and B, alpha left out;
  - a float2, a float3, a bool, or an int to int4 computes black either way, raising nothing. Of these number and
    bool types, only a float or a float4 makes a value.
- **A Value Processor's** `function` lists bool, int to int4 and float to float4. Its output takes the type of its
  function's output node: float with none, then float2, bool, int3 or float4 as that node changed. That output holds
  nothing, also after a compute, until an output node reads it, then its value, which `node_stats` gives. An int past
  16777216, alone or in a vector, comes out rounded to a 32-bit float (16777217 gave 16777216), while the function
  computes with it exactly. A division by 0 gives 0 when made of constants and `$size` alone. With an input value or a
  sampled image in it, it gives an infinity, and 0 / 0 a NaN (measured on macOS arm64), as in a Pixel Processor with
  `$pos` in it. A result past the largest float is an infinity, but a `pow` or an `exp` of constants and `$size` alone
  may give 0. The root of a number below 0 gives 0 ("designer facts", the `measure` check of a Value Processor's
  output).
- **Replacing a Pixel Processor's function** keeps the node's connections, its `$randomseed` and an Absolute
  `$outputsize`, and computes the new function, each of three ways:
  - new nodes built beside the old ones, the output node moved to them, then the old ones deleted;
  - the old nodes deleted, then new ones built;
  - `deletePropertyGraph` on `perpixel`, then `newPropertyGraph`. Unlike a `$` parameter's own function (the section
    Functions), deleting `perpixel`'s left the `$outputsize` inheritance as it was.
- **`rand` in a Pixel Processor:** each `rand` takes the pixel's next random number, in the order Designer computes the
  function. Designer leaves out what the output doesn't need, such as:
  - what an `ifelse` reads only on the side not taken, while the second operand of `and` and `or` is computed at every
    pixel;
  - a component the output doesn't use, such as `n.y` when it reads only `n.x`.

  But in a function holding a loop, `set_function` sets each name at every pixel: there, `d = rand(1)` takes a number
  even where only the side not taken reads `d`.

  So a function changed to output one of its steps can give that step another value, and reading a `rand` through
  `node_stats`' `steps` can move the draws of another ("designer facts", the `measure` checks of the rands).
- **A float's last digit** changes with what else the function computes: `-$pos.y` was equal over each row in a function
  that also gave a `rand`, and a last digit apart in 5 rows of 32 px in one that gave it alone ("designer facts",
  `measure`; macOS arm64).
- **A Pixel Processor's size:** its `$outputsize` defaults to RelativeToParent 0,0, so it computes at the graph's
  size, not its input's: 64 px in a 64 px graph from an 8 px input, where a levels node computes 8 px. RelativeToInput
  sizes it from the graph too: 64 px at 0,0, 128 px at 1,1. Only Absolute gives it a size of its own.
- **Sampling an image** (the `sampling` part of the `functions` checks): `samplecol` gives a float4, and `samplelum`
  a float, of a Pixel Processor's input image at `pos` (a Value Processor's: the last bullet; an FX-Map's:
  `set_fx_map`'s `fx_map`). With `colorswitch` off, a colour image is still sampled in colour (the `measure` check of
  a grey processor):
  - `__constant__` is an int2: the input's index (0 for `input`, 1 for `input:1`...), then the mode. The mode is 1
    for bilinear (else nearest) plus 2 for clamp (else repeat), measured on a 4 px image at -0.1, 0.3, 0.7 and 1.1:
    along x with both nodes, along y with `samplecol`. A new node's is (0, 0): nearest, repeating. It holds an index
    up to 2147483647; 2147483648 wraps around to -2147483648;
  - `pos` is a float2 in `$pos`'s frame: (0, 0) the top-left corner, (1, 1) the bottom-right. Sampled at `$pos`, a
    pixel reads the input's same pixel (two measured);
  - `samplelum` gives the mean of R, G and B, as `perpixel` does with `colorswitch` off;
  - an index with nothing connected, beyond the inputs or between two connected ones, reads (0, 0, 0, 0): 70,
    2147483647 and -1 with `input` alone connected too, Designer answering after them. Index 39 of 40 inputs
    connected reads `input:39`;
  - a Value Processor's function samples its own input images: index 0 and 1 measured, nearest and repeating. A
    function graph samples its caller's: called from a Pixel Processor, and from a Value Processor.

  `set_function`'s `sample` and `sample_lum` build them, refusing a sample in a parameter's function, which has no
  input images.
- **A processor's input images** (the `image_inputs` part): a Pixel or Value Processor's second and later inputs are
  `input:1`, `input:2`...:
  - `newProperty` makes none: `input:1`, `input` and `input1`, of the input's type, raise `InvalidType`, and
    `isVariadic()` of `input` gives False;
  - `newPropertyConnectionFromId` connects into an input once the node lists it. A new node lists `input`, and a
    connection into the last one listed adds the next one, empty. One into an input not listed raises
    `ItemNotFound`. After 40 connections, `input:40` is listed next. A disconnected input stays listed while a later
    one is connected; once the later ones are disconnected too, the list ends with one empty input after the last
    connected;
  - the connections survive a save and a reload.

  `apply_edits`' `connect` connects into these inputs too, in the same order.

## Input values and function graphs

The facts of this section: "designer facts", the `functions` checks.

- **Input values** carry a value from one node into another's functions:
  - `node.newProperty('#x', SDTypeFloat.sNew(), SDPropertyCategory.Input)` makes one: a connector of that type,
    which `getProperties` lists. A name without `#` gets one added (`y` gives `#y`). The type of a Value Processor's
    output makes one of that type, for each of the nine it gives (bool, int to int4, float to float4);
  - on an instance of a library graph (`contrast_luminosity_grayscale`), `apply_edits`' `connect` into `#v` makes it
    on the node alone: the library graph has no `#v` after it, and its package doesn't read as modified. The node's
    `Luminosity`, its function reading `#v`, followed the Value Processor: 0, then 0.3;
  - `vp.newPropertyConnectionFromId('unique_filter_output', node, '#x')` connects into it, and a second connection
    replaces the first. Connecting into `x` raises `ItemNotFound`;
  - a `get_*` node whose `__constant__` is `#x` reads the node's own `#x`: in a parameter's function (a blend's
    `opacitymult` followed the Value Processor, 0.25 then 0.75), in a Pixel Processor's `perpixel` and in a Value
    Processor's `function`. On some parameters its value is lost (Loops and lists). In a Pixel Processor, a name the
    node lacks reads 0. In a Pixel Processor's `perpixel` and a Value Processor's `function`, a float `#x` with nothing
    connected, never or after a disconnect, reads 0 too: each read + 0.5 gave 0.5. Other types aren't measured;
  - **a mismatch connects and computes a wrong value, raising nothing:**
    - an image, or a float2, into a float `#x` made `opacitymult` compute 1, not the value. So did a `#x` with
      nothing connected, never or after a disconnect, read in `opacitymult`'s function;
    - a float `#x` read with `get_float2`, in a `vector4` with (0, 1), gave (0, 1, 0, 0);
    - when the Value Processor's output changes type, the connection stays and `#x` keeps its own type. Reading it
      then computed 1 too.

    The tools check these types: `apply_edits`' `connect` makes `#x` and connects into it, `set_function` reads it, and
    `set_fx_map` reads an FX-Map node's;
  - the drive survives a save with `savePackageAs` (what `save_package` calls given a path) and a reload: `#x`, its
    connection and the function. After the reload, the blend read the value saved, not one changed after the save,
    and followed the Value Processor;
  - one Undo of `apply_edits`' connect into a new `#x` removes the connection and `#x`, and Redo brings both back
    (the `undo` category).
- **A graph input that drives nothing** (the `inputs` checks), as `apply_edits`' `add_input` makes, is one no parameter
  is bound to: `graph.newProperty` alone makes it (Functions, Exposing a parameter). Functions read it by its id. Until
  a value is set, `getPropertyValue` gives None for it, whatever its type. Designer changes some ids: `a b` becomes
  `a_b`. A ColorRGBA one reads back as a float4. A `.sbsar` leaves out a graph input, an exposed one too, until a
  node feeding an output reads it.
- **A graph input's id in a function,** measured with a float (the `node_copies` check of functions made by hand):
  - once a `set` node has set a variable of that name, a `get_*` node reads what was set, not the input. So it does
    after a call of a function graph that holds the `set` node;
  - a function graph never reads an input of the graph whose node calls it. A name that it has no input of its own for,
    and that no `set` node set, reads 0, whatever the graph's input of that name gives.
- **A copy's constants** (the `node_copies` check of a copy with constants): those of `apply_edits`' `copy` op stand in
  the copy in place of the `get_*` nodes that read their names. The text that a function keeps then starts with a line
  for each it reads, such as `k: const = float(0.5)`.
- **Function graphs of the package** (the `resources` part of the `functions` checks):
  - `SDSBSFunctionGraph.sNew(package)` makes one, and `setIdentifier` names it. **On one that a node calls,
    `setIdentifier` opens a modal dialog,** "Affected Path(s)", and the call waits until a person answers it (a probe, not
    a check). On one nothing calls, no dialog opened. An identifier its folder has already
    gets `_1` added: a second `paint` is `paint_1`, and so is one named like the package's compositing graph. Function
    graphs in different folders can share one: a tool then takes the address, such as `pkg:///folder/paint`, by which
    `describe_graph` lists each, and an expression can call neither. `delete()` removes one. `getType()` gives the
    class, `SDSBSFunctionGraph`, not what it returns;
  - `fn.newProperty('uv', SDTypeFloat2.sNew(), SDPropertyCategory.Input)` makes an input, of each type: bool, int to
    int4, float to float4 and string. `getProperties` lists them in the order they were made, also after a save and
    a reload. Ids such as `Uv`, `_k`, `k_`, `a1` and `x_2` are kept as given, and `$x` becomes `_x`. Its body reads
    one with a `get_*` node whose `__constant__` is the input's id, as a graph input is read: measured with float,
    float2, int and bool inputs. Read there in a 4 px graph, called from a Pixel Processor, a Value Processor's
    function or `opacitymult`, `$size`, `$sizelog2`, `$tiling` and `$pixelratio` read as in the caller's own function
    (`$pixelratio` at stretch only from a Pixel Processor), and `$physicalsize` reads (0, 0, 0). `$pos` reads as in a
    calling Pixel Processor, but (0, 0) called from a Value Processor's function, and not the pixel's from a parameter's
    (the section Functions, Variables);
  - a function graph has no output of its own: a call gives its output node's type (a float, float4, bool and int
    measured), which follows that node as it changes;
  - `fg.newInstanceNode(fn)` makes an `sbs::function::instance` node: one input per input of `fn`, of the same id and
    type, in its order, and the output `unique_filter_output`. `getReferencedResource()` gives `fn`. It computes
    `fn` with the values connected in a Pixel Processor's `perpixel`, a Value Processor's `function`, a parameter's
    function (a blend's `opacitymult`) and another function graph. An input left unconnected reads 0, (0, 0, 0) for a
    float3. **Never make one that calls itself:** `fn.newInstanceNode(fn)` is taken, but Designer 16.1.2 then crashed
    as `fn` was deleted, as `set_function` replaced its nodes, or as its package was closed (probes, not checks);
  - replacing `fn`'s nodes the way a node's function is replaced (built beside, the output moved, the old nodes
    deleted) after a compute, a call computes the new function. The call follows `fn`'s inputs at once: one added
    shows on it, and one deleted, or deleted and made again of another type, goes with the call's connection into
    it. The connections into the others stay, one after an input deleted too. An input made again is listed last.
    After such a change, some of the call's inputs listed no types until a save and a reload. The call follows a
    change of `fn`'s output's type too;
  - **deleting an input of `fn` empties the name in each `get_*` node of its body that reads it,** and making the input
    again doesn't give the name back: set the node's `__constant__` again, as `set_function` does. Deleting a
    compositing graph's input does the same in a Pixel Processor's function that reads it (and in a parameter's and an
    FX-Map's: a probe, not a check);
  - the call survives a save with `savePackageAs` and a reload, unless its function was made on a parameter that wasn't
    as a new node has it: one holding another value, or a `$` parameter made Absolute. The call then computes until the
    package is closed (a probe, not a check). Opened again, it gives another value, and `sbscooker` can refuse the file.
    So the tools make the function, delete it, which puts the parameter back, and make it again. They build in one made
    by hand that holds nodes, so a call they give it there is lost too. An Undo, or a failed call's rollback, that gives
    a graph's own parameter its function back loses its call at the next save. `save_package` names the calls lost. Those
    made or brought back since the package was opened are kept while one call made right is there. So before the package
    is closed, add a node, give it with `set_function` a function that calls the same function graph as one of them, and
    save again. Once the file has been opened again, that node can go (the `save` check of a call the file loses). In a
    file already saved so, `describe_graph` shows the function's text, which given again with `set_function` computes,
    and is saved right. In an FX-Map, the list holds `{"kept": true}`, which given back to `set_fx_map` mends nothing.
    The line before the list gives the text, which does (the check of a lost call's text);
  - one Undo of `set_function`'s `function` removes the function graph it made, and one Undo of a replacement brings
    back its inputs and nodes before; Redo brings each back (the `undo` category);
  - **deleting `fn` while something calls it** (`delete()`; probes, not checks): the call's `getReferencedResource()`
    then gives None. The caller keeps its pixels until it is computed again, then it is black. `sbscooker` reports no
    error for a caller in the same package, and refuses one in another package. One Undo brings `fn` back and its
    callers compute again, but the call can list its output's type as `void` until the file is opened again.

  `set_function`'s `function` makes or replaces a function graph so. `apply_edits`' `delete_function` deletes one, and
  is refused while it finds a caller: the op's text says which it doesn't see.

- **Functions of Designer's library:** `functions.sbs`, `functions_hash.sbs` and `3d_functions.sbs` hold 278 function
  graphs. An expression of `set_function` or `set_fx_map` calls them by name, so that takes no code. `search_nodes` finds
  them, and `describe_node` describes one. On a compositing graph, `newInstanceNode` of one raises `InvalidArgument` and
  makes no node ("designer facts", the `discovery` checks). The facts below are the `functions` checks of
  `library_calls.py`:
  - some of their inputs may be left unconnected, those the function tests with an `isdefined` node. It then takes a
    value of its own, or reads a variable of its caller: `3d_sdf_sphere` without its `p_input` is computed at `p`. That
    reads 0 when nothing sets it, in the function or in another that shares its variables (Functions, A function's own
    variables, says which do, and what else it can read);
  - one that the library hides may not compute what its name says: `Ln` gives the natural logarithm divided by e, and
    `2d_sdf_circle` never reads its `position`;
  - some set variables of their caller, as `3d_sdf_transform_offset` sets `p`. Given its `p_input`, it leaves `p` moved,
    and a shape computed after it without its own `p_input` is moved too. Without its `p_input`, it puts `p` back;
  - **in a node's function, a graph input of such a name gives the variable's value after the call,** and a wrong one in
    the call's own arguments. So read the graph input into a variable of another name first, as the tools do in each
    function they build. In another function computed later that shares the variables (Functions, A function's own
    variables), the graph input gives the variable's value too. A function graph's own input keeps its value;
  - **a call's argument is computed when the function called first reads that input.** `3d_sdf_transform_offset` sets
    `p`, then reads its `sdf`: a shape given there that reads `p` is moved. A shape computed earlier in the function
    isn't, as each node is computed once.

## FX-Maps

The facts of this section: "designer facts", the `fx_maps` checks, the part measuring each in brackets.

- **First, `set_fx_map`:** it makes and changes an FX-Map's nodes, links, root, values and functions, refusing a cycle
  or a wrong type. Its `fx_map` says what the nodes draw. Write code for what it can't: move a node
  already there (`setPosition`), or make or change a function `set_function`'s grammar has no form for, such as one with
  a `set` and a `sequence` that pass a value to the nodes below (A variable of its own).
- **The graph** (`graph`) of an `sbs::compositing::fxmaps` node `fx` is `fg = fx.getReferencedResource()`. A new one's
  only node, `fg.getNodes()[0]`, is a quadrant and the root. `fg.newNode(definition)` makes a node. Its inputs take its
  children (`drawing`, `variables`):

  | Type | Definition | Inputs |
  |---|---|---|
  | quadrant | `sbs::fxmap::paramset` | `output0` to `output3`: the quarters of its frame, row by row from the top left |
  | switch | `sbs::fxmap::markov2` | `output0`, drawn while `switch` is false; `output1`, while true |
  | iterate | `sbs::fxmap::addnode` | `output1`, drawn `numberadded` times; `output0`, `set_fx_map`'s `background`, may stay empty |
  | dot | `sbs::fxmap::passthrough` | `output` |

- **Links** (`links`): `child.newPropertyConnectionFromId('unique_filter_output', parent, 'output1')`. A child may go
  under several inputs and parents. A second link into an input replaces the first. `fg.deleteNode(n)` removes
  `n`'s links. `n.deletePropertyConnections(prop)` takes `n` from all its parents when `prop` is its output. When
  `prop` is an input, it empties it (the check of `set_fx_map` changing one in place).
- **The root** (`links`): `fg.setOutputNode(n, True)` makes `n` the only root. Deleting the root leaves none.
- **A cycle crashes Designer.** Linking a node under its own descendant raises nothing, and the next compute crashes (a
  probe, not a check). Before a link, check that the child is neither the parent nor above it: the
  `getInputPropertyNode()` of each connection of a node's output is a node above. To rearrange nodes, unlink them first.
- **Parameters** (`graph`), set as any node's (the section Values):
  - a quadrant's: float4 `opacity`; float2 `patternsize`, `frameoffset`, `branchoffset`; float `patternrotation`,
    `patternsuppl`; int `imageindex`; bool `imagepremul`; enums `patterntype`, `blendingmode`, `imagefiltering`;
  - a switch's bool `switch`, an iterate's int `numberadded`, and on all three int `randomseed`, bool `randominherited`;
  - a new quadrant's `patterntype` is `null`, drawing nothing. `SDValueEnum.sFromValueId('sbs::fxmap::patterntype',
    'square')` makes it fill its frame;
  - `patternsize` is the pattern's width and height, as fractions of its frame. The frame is the whole image at the
    root. Each quadrant above halves its width and height, and an iterate doesn't. `frameoffset` moves the pattern from
    the frame's centre, by fractions of the whole image at any depth, y down (`drawing`);
  - **`blendingmode` reads as another enum,** the blend node's, whose `max` sets 5. Set it with the ids of
    `'sbs::fxmap::blendingmode'`: `addsub` (0), `max` (1) and `alphablend` (2).
- **Nodes may share one parameter set** (`shared`), and no tool tells which: an `opacity` set on one was the other's
  too, and so was a function on its `patternsize`. After changing a node you didn't make, read the others.
- **A function on a parameter** is built as on any node's (the section Functions). It gives the parameter's type, an int
  for an enum. It reads the inputs of the compositing graph that holds `fx`, the input values of `fx` (`#x`, `returns`;
  the section Input values and function graphs), and four variables (`variables`):
  - `$number`, a float: the copy the nearest iterate above draws, from 0, and 0 below no iterate. With `patternsize`
    (0.25, 1), a `frameoffset` of (($number + 0.5) / 4 - 0.5, 0) put 4 copies side by side, left to right;
  - `$depth`, a float: the quadrants above the node. `$depthpow2`: 1 / 2^`$depth`;
  - `$pos`, a float2: the centre of the node's frame in the whole image, 0 to 1, y from the top. In the copies of an
    iterate at the root it reads (0.5, 0.5), whatever their `frameoffset`;
  - on a quadrant's `patterntype`, all four read 0, and so does a variable the iterate above sets (`patterntype`). On
    its `blendingmode`, `imagepremul` and `imagefiltering`, and on any `randominherited`, every copy and node drew with
    the same value, as they would if Designer ignored the function (`returns`). On all of these a function holding a
    loop didn't give the value it computes, nor did one reading an input value, nor one calling a function graph that
    holds a loop (a probe, not a check), so `set_fx_map` refuses the three.
- **A variable of its own** (`set_and_get`): a function's output may be a `sequence`. Its `seqin` is a `set`
  (`__constant__` the name, `value` the value), its `seqlast` the parameter's value. Functions of the nodes below read
  the name with a `get_float1`, and a name set nowhere reads 0. Measured with the read on a quadrant's `opacity`, and the
  `set` in a `switch`, a `numberadded` and a square's `opacity`. In a quadrant with no pattern, `branchoffset` and
  `patterntype` passed it on, `opacity` and `patternsize` didn't. It goes downward only: a sibling doesn't read it (the
  `functions` checks of `library_calls.py`), nor does an iterate's next copy (a probe, not a check).

## Designer UI (Qt)

- The graph editor's node view is a `QGraphicsView` inside the `areaB_` dock (a title bar and two toolbar rows above
  it); its **scene coordinates are graph units**. **Don't set its transform** (`fitInView`, `scale`): Designer keeps its
  own zoom level beside it, and the user's next wheel step jumps from that stale level (seen once). Zoom with synthetic
  `QWheelEvent`s on the viewport, 1.2x per notch in Designer 16, and pan with `centerOn` (safe); `open_graph(frame=...)`
  does this. **Don't send it synthetic key events or right-clicks**: twice (right-click menus, then a sent Ctrl+C, which
  copied nothing, as sent key events bypass Qt's shortcuts) the view went empty, its nodes intact, and only unloading
  the package brought it back. A synthetic left click on a node selected it and switched the Properties panel to it
  (seen twice); `setSelected(True)` on its scene item selects it too (the API reports it) but leaves the panel as it
  was, and so does `clearSelection()`. The `editor_open_and_zoom` check of the Properties panel ("designer facts")
  measures this on a node, a Dot, a frame and a comment, reading the panel after one `processEvents()` pass. It starts
  from the panel on the graph in the editor, then from the panel on another graph, which `setExplorerSelection` turns
  it to while the editor keeps its graph. The API itself can't select nodes in the view (`focusGraphNode` only centres
  one). After such experiments, restart Designer before real work (the user's: ask them): once, with the Properties
  panel still showing a Dot of a package unloaded since, the next edit in another graph crashed Designer.
- **Unloading a package leaves the Properties panel showing its graph**, even the graph that was in the editor
  ("designer facts", the `editor_open_and_zoom` check of the Properties panel). `setExplorerSelection` of a graph still
  loaded turns the panel to it and keeps the graph in the editor, so a script can turn the panel off a package it
  unloads. The crash above didn't recur in 21 trials on macOS, in a Designer an agent started (2026-11-23), with the
  panel left on a graph, a Dot or a node of an unloaded package. Each trial went on with edits and computes in another
  graph through the tools, and a paint of the panel and a quit crashed nothing either.
- Current graph: `getQtForPythonUIMgr().getCurrentGraph()`, None with none open. A Pixel Processor's own function
  (an `SDSBSFunctionGraph`) and an FX-Map's own graph (an `SDSBSFxMapGraph`) have no identifier and no URL there, both
  `''`, and `getPackage()` gives the node's package ("designer facts", the `bridge` check of a graph no tool takes).
  Editor control via **`app.getUIMgr()`**:
  `openResourceInEditor(graph)`, `focusGraphNode(graphViewID, node)` (ids via `getGraphViewIDCount/At`,
  `getGraphFromGraphViewID`), `getGraphNodeBBox`, `setExplorerSelection`. `openResourceInEditor` opens a function
  graph of the package too: it is then the current graph, and the graph panel's title is its identifier. A node's
  function (a Pixel Processor's `perpixel`, a levels node's `leveloutlow`) it opens as the node's graph instead, also
  from a function graph open (the `editor` part of the `functions` checks). The dock's "Fit in view (selection)" (F)
  fits the selection, or everything when nothing is selected; `open_graph` fits every node, frame and comment by wheel
  zoom instead.
- **Graph views**, for code that uses their ids ("designer facts", the `editor_open_and_zoom` check of the graph views):
  - Opening a graph other than the current one adds a graph view, also for a graph that has one already. Opening the
    current graph again adds none.
  - A graph's older views stay in `getGraphViewIDCount/At`, hidden, until the call ends. A later call finds them gone.
  - The view shown is the last of the graph's views in `getGraphViewIDAt`'s order. Give `focusGraphNode` that one, as
    `open_graph`'s `node_id` does.
- **The editor's selection**, which `describe_graph(selected=True)` reads ("designer facts", the `editor_open_and_zoom`
  checks of the selection getters):
  - `getQtForPythonUIMgr().getCurrentGraphSelectedNodes()` gives the selected nodes, a Dot too.
    `getCurrentGraphSelectedObjects()` gives the selected frames, comments (a node's own too) and pins, each reading as
    `getGraphObjects()`'s does: its title, text, position, size, colour and node. Each getter gives an empty array, not
    None, when nothing is selected. A selected link is in neither. The sd API marks
    `getCurrentGraphSelection()` deprecated in favour of the first (`sd/api/qtforpythonuimgrwrapper.py`).
  - They read the graph in the editor, and show a `setSelected` at once, before any event is processed. Opening the
    graph already there keeps its selection. Opening another gives that graph's, and the first graph's selection is
    gone when it is opened again.
  - Once the editor's graph is closed and Designer's event loop has removed its view (`getGraphViewIDCount()` 0),
    `getCurrentGraph()` gives None and both getters raise `APIException` (`InvalidArgument`). So check
    `getCurrentGraph()` first.
- **Never call `parentItem()` on the graph view's scene items** ("designer facts", the `editor_open_and_zoom` check of
  `parentItem`). On a node's comment item, it made the node's item Python's (`shiboken6.Shiboken.ownedByPython` turned
  True). Python then deleted the item with its wrapper: the node left the view, still in the graph, and a later
  deletion crashed Designer (seen 2026-11-23). `Shiboken.invalidate()` on that wrapper at once left the item in the view.
- **Undo from a script:** don't. Undo your own work with `undo_edits` (the rules, in the core). It undoes each step
  only while it is on top of Designer's one Undo history, and waits in the same job until the step has landed, the
  user's input held (`mcp_server/designer_rollback.py`). Redo you may trigger from code when you need it, for example
  to bring back steps `undo_edits` undid (the user, 2026-11-25: "an agent can trigger redo from code as well if it
  needs it"). Don't open an undo group of your own either (`SDHistoryUtils.UndoGroup`, `newTransaction`): each code
  call is one step already, and a timeout or cancel inside your group can leave that step open (REVIEW.md SRV-275).
- **Quitting:** through `quit_designer` (the rules), not from a script: `QApplication.exit(0)` has crashed Designer and
  left it hung. The plugin answers status from another thread, so a main thread frozen outside a job reads as idle.
  How: `server_tools/lifecycle.py`.
- `getQtForPythonUIMgr().getMainWindow()` is a **hidden** QMainWindow; the window the user sees is a top-level
  `QStackedWidget` with two pages, the main window and the **Home screen** (current after a fresh start). While Home
  shows, no panel reports itself visible, so `launch_designer` and `open_graph` close it first. Help > "Home
  screen..." shows it again, from a script too, once the Help menu's `aboutToShow` has filled it (the
  `editor_open_and_zoom` check of a frame's fit behind it).
- PySide wrappers for Designer's Qt objects go stale ("Internal C++ object already deleted") unless you keep Python
  references to their parents; menus fill lazily (emit `menu.aboutToShow` first).
- **Never install a Python event filter on the application** (`QApplication.instance().installEventFilter`): it is
  called with Qt's own long-lived objects too (the pixmap cache, for its timer), which get Python wrappers, and
  Designer aborts as it quits, after Python has shut down (a filter on 40 s, then a quit: a crash dump in PySide's
  clean-up; without it, none; measured 2026-11-12). Filter the widget you mean and remove the filter when done.
- **Screenshots:** `QWidget.grab()` on Designer's widgets only. **Never use `QScreen.grabWindow`**, not even with
  Designer's own window id: on macOS both copy the screen area, capturing whatever covers Designer (the user's other
  apps). Widget capture can't see the GPU-drawn 3D view: use `screenshot_designer('3d')`. Never use "Save Render...":
  its modal file dialog blocks the bridge.
- **The 3D view** has no API. `screenshot_designer('3d', ...)` drives its menus to set it up and render it, then puts
  the user's view back, and its `as_text` says what the view shows, with no render. The shot opens a context menu on the
  Explorer's tree only: the warning above about the graph view stands. An open menu holds the bridge until it closes.
  The view's camera, mesh, tiling, height scale, tessellation, environment and shader model go through its own state
  file, which the Scene menu saves (Save Current State As Default) and loads (Reset Scene). Do neither in a script: a
  Save overwrites the user's default 3D state, and a load replaces the view they have. The shot does both, then puts
  both back. The AOV goes through the menu of the 3D view's "3D render AOVs" button, which lists none under OpenGL,
  before the view's first frame, or for a while after a renderer switch. What Designer does in the 3D view, measured:
  `designer_helpers/view3d.py`, `scene3d.py` and `state3d.py`. How to tell when the view has drawn a change (its paints
  and its overlay's sample count), instead of waiting a fixed time: `designer_helpers/frames3d.py`. How to tell when
  Designer's engine has computed an edit (the status bar's progress label): `designer_helpers/engine.py`.
- Dock titles change with content, so find panels by object name: `areaA_` explorer, `areaB_` graph, `areaC_`
  parameters, `areaD_` 3D view, `areaE_` 2D view, `areaF_` console (hidden by default; Windows > Console), `areaG_`
  library.

## Example

`examples/build_dwarf_trimsheet.py`: a config-driven generator for a 2048² stone + wood trim sheet (11 horizontal
strips, tileable in U) with baseColor, normal (OpenGL), roughness, metallic, height and AO. A template for band and tile
helpers, type-safe parameter setting, rebuild-safe package handling, and a readable graph: nodes grouped into sections
as built, laid out by data flow inside each, one titled frame per section (its description carries the notes), portals
for long links between sections, an overridable size (2048 by default). Re-running it closes the previous build (the
package at `OUT_SBS`) and builds a fresh graph, so later edits are lost: change the script instead. It refuses while
that build has unsaved changes (more, for whoever changes it: its docstring).
