"""Editing graphs: apply_edits (every node, connection, frame and comment edit), create_graph, and graph inputs
(list_graph_inputs, remove_graph_input, set_graph_size)."""

from typing import Annotated

from pydantic import Field

from .core import Graph, JsonObject, _bridge, _checked, _edit, _helpers_call, _local_path, _tool


@_tool(read_only=False, destructive=True, idempotent=False, open_world=False)
def create_graph(
    name: Annotated[str, Field(description="The new graph's identifier.")],
    save_path: Annotated[str | None, Field(description='Optional .sbs path to save the package to.')] = None,
    size_log2: Annotated[
        int, Field(description='Output size 2^size_log2 (default 2048; 13 is 8192 px, the largest).')
    ] = 11,
) -> str:
    """Create a new package with one empty compositing graph. One undo step. If the save fails, Designer's Undo takes
    that step back while it is the newest, the package with it, and the error says so. A save_path in the folder of
    Designer's library is refused, and no graph created."""
    return _edit('create_graph(%r, %r, %d)' % (name, _local_path(save_path), size_log2), 'Claude: create graph ' + name)


@_tool(read_only=True, destructive=False, idempotent=True, open_world=False)
def list_graph_inputs(graph: Graph = None) -> str:
    """List a graph's inputs, exposed or added (type, value, label/min/max, which node parameters they
    drive, FX-Map functions and those on the graph's own parameters as last saved included) and
    whether its output size is fixed or overridable. It says when a function computes that size, shown as
    stored, or another of the graph's own parameters, as last saved. A get
    node that doesn't feed its function's output, or a function with no output node, drives nothing
    and isn't listed, though remove_graph_input still refuses while it names the input."""
    return _checked(_bridge(_helpers_call('list_graph_inputs(%r)' % graph), timeout=60))


@_tool(read_only=False, destructive=True, idempotent=True, open_world=False)
def remove_graph_input(
    input_id: Annotated[str, Field(description="The graph input's identifier.")], graph: Graph = None
) -> str:
    """Delete a graph input, exposed or added. Parameters bound to it (as an expose op binds them) keep its
    current value. Refuses, changing nothing, while another function (an expression, a Pixel
    Processor, even if it is one get, an FX-Map's, one on the graph's own parameter as last saved, one
    with no output node yet, a leftover get node) still names the input,
    saying which have no effect today, or while a parameter can't hold its value (an int beyond an
    enum's values). One undo step."""
    return _edit('remove_graph_input(%r, %r)' % (graph, input_id), 'Claude: remove input ' + input_id)


@_tool(read_only=False, destructive=True, idempotent=True, open_world=False)
def set_graph_size(
    size_log2: Annotated[int, Field(description='Output size 2^size_log2 (13 is 8192 px, the largest).')],
    graph: Graph = None,
    overridable: Annotated[
        bool,
        Field(
            description='True (default) makes the size follow the parent with that default, so '
            "render_sbs(size_log2=...) can override it; False fixes it. A fixed size isn't exposed, so size overrides "
            'are ignored.'
        ),
    ] = True,
) -> str:
    """Set the graph's output size. One undo step. A function on it is replaced: the result says so when the package's
    file, as last saved, has one."""
    return _edit('set_graph_size(%r, %d, %r)' % (graph, size_log2, overridable), 'Claude: set graph size')


# What goes in apply_edits' ops: each op's fields, then what each op does
OPS = """\
Each op is a dict:
{"op": "add", "definition": "levels", "ref": "lv", "position"?: [x, y], "identifier"?: "...", "label"?: "...",
 "usage"?: "...", "params"?: {...}}
{"op": "bitmap", "path": "/abs/image.png", "ref": "img", "embed"?: "link", "position"?: [x, y],
 "name"?: "..."}
{"op": "copy", "node": "lv", "ref"?: "...", "position"?: [x, y], "links"?: true,
 "constants"?: {"k": 0.5, "#x": [1, 0, 0, 1]}}
{"op": "set", "node": "lv", "identifier"?: "...", "label"?: "...", "usage"?: "...", "params"?: {...}}
                                                        (node: a ref, a node id, or "graph")
{"op": "connect", "from": "a", "to": "lv", "input": "input1", "output"?: "..."}
{"op": "disconnect", "node": "lv", "input": "input1"}
{"op": "move", "node": "lv", "position": [x, y]}
{"op": "delete", "node": "lv"}
{"op": "expose", "node": "lv", "param": "...", "input_id"?: "...", "label"?: "...", "default"?: ...,
 "min"?: 0, "max"?: 1, "step"?: 0.1, "group"?: "..."}
{"op": "add_input", "input_id": "...", "type": "float", "default"?: ..., "label"?: "...", "min"?: 0, "max"?: 1,
 "step"?: 0.1, "group"?: "..."}
{"op": "delete_function", "function": "..."}
{"op": "add_frame", "title": "Wear", "nodes"?: ["lv", ...], "position"?: [x, y], "size"?: [w, h],
 "color"?: [r, g, b(, a)], "description"?: "..."}
{"op": "edit_frame", "frame": "Wear", "at"?: [x, y], "title"?: ..., "nodes"?: ..., "position"?: ..., "size"?: ...,
 "color"?: ..., "description"?: ...}
{"op": "delete_frame", "frame": "Wear", "at"?: [x, y]}
{"op": "add_comment", "text": "...", "on"?: "lv", "position"?: [x, y]}
{"op": "edit_comment", "comment": "<its text>", "on"?: "lv", "at"?: [x, y], "text"?: ..., "position"?: ...}
{"op": "delete_comment", "comment": "<its text>", "on"?: "lv", "at"?: [x, y]}
add: definition is atomic ('levels', 'blend') or library ('tile_generator', 'hbao.sbs/hbao', 'materials/pbr/bricks_001',
  'instance:arc_pavement', as describe_node takes it);
  position is the node's centre, by default to the right of the existing nodes; params as in set, and a bad one
  refuses the whole add, so no node is left.
identifier, label, usage: an output node's, on add or set; a set op gives these or params. identifier is the exported
  file's name (letters, digits, _ and -), label its display name, usage its tag, such as baseColor, normal, roughness,
  metallic, height or ambientOcclusion, which replaces any tag it had (RGBA; sRGB for baseColor, diffuse, emissive and
  specular, otherwise Linear). On another node, with params on a set op, or badly formed, they refuse the whole batch; an
  identifier another output has, in any case, is refused when its op runs, since export_outputs refuses two such outputs.
  Renaming an output that existed before this call can break a closed graph using it: the result says so, tell the user.
  describe_graph shows them.
bitmap: an image file (png, jpg, tga, exr, tif, psd...) as a Bitmap node (output connector
  `unique_filter_output`), for references, masks and hand-painted maps. embed: "link"
  references the file where it is (an existing link to the same file is reused); "copy" copies
  it into `<package>.resources/` (into a temp folder until the package is saved). Embedding the
  image in the .sbs is not available through the API. The node's size is each side rounded up to
  a power of 2, 8192 px at most, the image stretched or shrunk to it (50x10 computes 64x16); set
  its `$outputsize` to change it. name: resource identifier (default: the file name).
copy: another node like this one, in the same graph: its parameters with their inheritance, their functions with the
  comments and frames in them, an FX-Map's own graph, its input values, and links from what feeds it, unless links is
  false. Nothing reads the copy until a connect op links it to something. position as in add. The result says what isn't
  copied, such as the comments on the node. It can't say what the API doesn't tell: the copy isn't docked, its links
  show as wires, and each node of its FX-Map graph has a parameter set of its own. These refuse the whole batch: an
  output or an input node, as each needs an identifier of its own, which an add or an add_input op gives; an instance of
  a graph, or a node with a function calling a function graph, that Designer no longer finds.
  constants: a value for each graph input, by its id, or input value, by its #name, put in place of every read of it in
  the copy's functions, those inside an FX-Map too. The node's functions keep reading it. Values are converted as set
  converts them, and a colour takes all 4 numbers. The text that a function keeps then starts with a line for each of
  them it reads, such as `k: const = float(0.5)`, which set_function's and set_fx_map's changes can edit. A function
  graph that the functions call is shared, so nothing is put in it. Refused: a name that none of the functions reads,
  or that one of them, or a function graph they call, sets itself; a value of another type; a negative int; a size in
  pixels that a function gives $outputsize, which takes its log2. For a node that the call makes, or exposes a
  parameter of, these may show only as the copy op runs.
set: node "graph" = the graph itself, e.g. a fixed-size graph's $outputsize (an overridable
  graph's size is refused: use set_graph_size). Values are converted to the parameter's type:
  numbers, bools, lists for vectors/colors ([r,g,b(,a)]), enums by id or number ('max', 5 or
  '5'). Every value is checked before any is set. A parameter driven by a graph input (an
  expose op) or a function is refused: set the graph input instead (node "graph"), or replace the
  function with set_function; so is one with a function that has no output node, which drives
  nothing but would be deleted. On "graph" itself, a value replaces a function, unless it is the one shown: the result
  says which, for a function in the package's file as last saved. A $
  parameter is made Absolute so its value takes effect ($format and $outputsize ignore theirs
  while inherited); except $randomseed, on a node or the graph, whose inheritance is left as it
  is: inherited, its value counts (added to the parent's seed), and only an inherited seed
  follows the graph's seed and the cooked .sbsar's Random Seed. To fix a seed on purpose,
  change its inheritance with execute_designer_code. Prints old -> new for params. $outputsize is log2 of the size in pixels (11 is 2048 px; above 13 or below 0 is refused).
  A Gradient Map's gradientrgba takes keys [[position, [r, g, b(, a)]], ...], position 0 to 1, alpha 1 if left out; an
  optional third item is the midpoint, 0 if left out. The Gradient Map's own interpmode is linear at 0, its default,
  where midpoints change nothing, eases at 1, where they act, and at 3 holds each key's colour up to the next. At
  interpmode 0, of two keys at one position, the first listed shows. At interpmode 0, a colour input gave every pixel
  the colour of the key at position 0, also listed first. A Curve's curveluminance, curvered, curvegreen, curveblue
  and curvealpha take points [[x, y], ...], x 0 to 1, joined by straight lines; [[x, y], [left x, y], [right x, y]]
  gives a point Bezier handles, as absolute points, and set makes every point unlocked and unbroken. Only curveluminance acts on a grey input. On a
  colour one it acts on R, G and B after curvered, and each other array on its own channel. The list replaces every
  key, [] removes them. The result and describe_graph(include_params) read them back in this shape, a broken side with
  its handle on its point; past 16 keys, a whole graph's listing gives their count, and node_ids on the node gives
  every key.
connect: from's output (default: the one tagged base colour, else its first; the result says which) to to's input connector; replaces an existing
  link on that input. An input "#name" (a letter after the #) is an input value of the to node, which set_function's
  expressions on that node, and set_fx_map's in an FX-Map node, read as #name. It is made with the output's type if
  missing; the output must be a value (a Value Processor's) of its type. A Pixel or Value Processor's second and later
  input images are "input:1", "input:2"...: each appears once the one before it has a connection, so connect them in
  order.
disconnect: removes the connection(s) going into the node's input connector.
delete: the node and its connections.
expose: a node parameter as a graph input (same type as the parameter; enums become ints),
  like Designer's own "Expose" action. The input starts at the parameter's current value
  unless default is given; min/max/step/group set the slider (an int's min, max and step are whole
  numbers; a bool or a string takes none of the three). Once the node feeds an output, the input shows up in
  sbsar_info and can be set with render_sbs(params=...).
  Refuses a parameter that already has a function with nodes (replacing it would lose that logic).
add_input: a graph input that drives nothing, for functions to read by its id. type is float, float2, float3, float4,
  ColorRGBA (Designer holds it as a float4), int, int2, int3, int4, bool or string. It starts at zero, false or an empty
  text unless default is given (a list for a vector or a colour). label, min, max, step and group are as in expose. An
  id the graph's inputs have is refused, and Designer changes some ids ("a b" to a_b): the result gives the one to use.
  A .sbsar leaves the input out until a node feeding an output reads it.
delete_function: a function graph of the graph's package, by its identifier or address, as set_function's function
  takes it. While a node's function, one inside an FX-Map, one on a graph's own parameter or another function graph of
  the package calls it, it is refused, naming each caller. It doesn't see a caller in another package. The op looks
  for callers when it runs, so earlier ops of the call can delete them, but it reads the functions on graphs' own
  parameters from the package's file, as last saved. Undo, or a failed call, brings the function graph back, but its
  view in the editor stays closed.
Frames and comments: positions are the graph's, a frame's or comment's top-left corner, as describe_graph lists them.
  An op names a frame by its exact title, a comment by its exact text, each as describe_graph prints it (a JSON string);
  on narrows a comment to that node's, at to the one listed at [x, y], rounded as the listing rounds. Every name is
  matched against the graph as the call found it, before any op runs: no match, or several that differ, refuses the
  call, listing each match where it is and what tells them apart. Several alike in all that describe_graph lists, and a
  frame's description, can't be told apart: an op takes one no earlier op of the call took, and its line numbers that
  copy in the order describe_graph lists them, "copy 2 of 2 identical". A frame or comment added in a call can't be
  named in it: its add op gives every field. nodes and
  add_comment's on take refs and node ids; edit_comment's and delete_comment's on a node id, as a node the call adds
  has no comment when the call starts.
add_frame: nodes fits the frame around them and their comments (40 out, 30 more on top); position and size set it,
  over what nodes gave; it needs nodes, or both. A size must be at least 1, and Designer keeps whole units of it. A
  colour's channels run 0 to 1, and its alpha is 1 if left out; without color, it is (0.1, 0.55, 1, 0.25). The
  description is the text shown in the frame. Only the editor's graph view gives a node's height and a comment's size:
  for a graph not in the editor, the fit takes each node as 96 units square and each comment as its top-left corner,
  so a taller node or a comment's text may reach past the frame. It takes so too a comment the editor's graph view
  doesn't draw, as every comment while Designer's Home screen hides the view. The line says what the fit set, with the
  comments it took, and names the 96-unit squares and counts the corners when it took them.
edit_frame: the fields given, at least one; nodes refits the frame around them, as add_frame fits it.
add_comment: on attaches it to that node, which it moves and is deleted with. It goes below the node, its left edge on
  the node's, unless position places it. For a graph not in the editor it goes below a 96-unit node, and a taller one
  may hide its top. The line says which. Without on, position is needed.
edit_comment: its text, or its position; a node's comment stays that node's.
delete_frame, delete_comment: the one named."""


@_tool(read_only=False, destructive=True, idempotent=False, open_world=False)
def apply_edits(ops: Annotated[list[JsonObject], Field(description=OPS)], graph: Graph = None) -> str:
    """Edit a graph: one or more ops in one call and one undo step.
    Refs let later ops use nodes added earlier in the batch ("ref" is optional, a string other than "graph";
    the result prints each new node's id, which later calls take). Every field's name, every node, frame and comment
    an op names, and every position, is checked before any op runs. These refuse the whole batch, nothing changed:
    - a field the op doesn't take, a field it needs left out, an unknown id, a ref not added by an earlier op, a node an
      earlier delete op removes, "graph" anywhere but a set op, a position that isn't [x, y], a wrong identifier,
      label or usage, a node no copy is made of, or constants its copy can't take;
    - a frame or comment op's title, text or name that isn't text, nodes that isn't a non-empty list, a bad size, colour
      or at, or an edit of nothing;
    - a frame's or comment's name matching none, or several that differ, one an earlier op of the call deletes or
      whose node it deletes, or identical copies all taken by earlier ops of the call (see ops).
    Other mistakes (a node, input or function op's bad value, a wrong connector or parameter id, a function graph
    still called) show only when their op runs: ops run in order and stop at the first failing one. If the batch had
    changed something, Designer's Undo takes it back and the error says so. If that Undo can't be made, the error
    says what stays applied, with the nodes added; if it was sent but not seen landing, the error says to look first.
    An error saying none of these: nothing before the failing op was applied."""
    ops = [{**op, 'path': _local_path(path)} if isinstance(path := op.get('path'), str) else op for op in ops]
    return _edit('apply_edits(%r, %r)' % (graph, ops), 'Claude: apply %d edits' % len(ops))
