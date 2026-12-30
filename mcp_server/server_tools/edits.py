"""Editing graphs: apply_edits (every node, connection, frame and comment edit), create_graph, and graph inputs
(list_graph_inputs, remove_graph_input, set_graph_size)."""

from typing import Annotated

from pydantic import Field

from .core import Graph, GraphToRead, JsonObject, _edit, _local_path, _read_step, _tool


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
def list_graph_inputs(graph: GraphToRead = None) -> str:
    """List a graph's inputs, exposed or added (type, value, label/min/max, which node parameters they
    drive, FX-Map functions and those on the graph's own parameters as last saved included) and
    whether its output size is fixed or overridable. It says when a function computes that size, shown as
    stored, or another of the graph's own parameters, as last saved. A get
    node that doesn't feed its function's output, or a function with no output node, drives nothing
    and isn't listed, though remove_graph_input still refuses while it names the input."""
    return _read_step('list_graph_inputs(%r)' % graph, 'Claude: list graph inputs')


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


# What goes in apply_edits' ops: each op's fields, then what most edits need. A session loads the tool whole, so what
# only a rarer edit needs is in GUIDE.md, Edit ops
OPS = """\
Each op is a dict; ? marks what can be left out:
{"op": "add", "definition": "levels", "ref"?: "lv", "position"?: [x, y], "params"?: {...}, "identifier"?: "...",
 "label"?: "...", "usage"?: "..."}
{"op": "set", "node": "lv", "params": {...}} or, on an output node, "identifier", "label" or "usage" instead
{"op": "connect", "from": "a", "to": "lv", "input": "input1", "output"?: "..."}
{"op": "disconnect", "node": "lv", "input": "input1"}
{"op": "move", "node": "lv", "position": [x, y]}
{"op": "delete", "node": "lv"}
{"op": "copy", "node": "lv", "ref"?: "...", "position"?: [x, y], "links"?: true, "constants"?: {"k": 0.5, "#x": 2}}
{"op": "bitmap", "path": "/abs/image.png", "ref"?: "img", "embed"?: "link" or "copy", "position"?: [x, y],
 "name"?: "..."}
{"op": "expose", "node": "lv", "param": "...", "input_id"?: "...", "label"?: "...", "default"?: ..., "min"?: 0,
 "max"?: 1, "step"?: 0.1, "group"?: "..."}
{"op": "add_input", "input_id": "...", "type": "float", and the optional fields of expose but input_id}
{"op": "delete_function", "function": "..."}
{"op": "add_frame", "title": "Wear", "nodes"?: ["lv", ...], "position"?: [x, y], "size"?: [w, h],
 "color"?: [r, g, b(, a)], each 0 to 1, "description"?: "..."}
{"op": "edit_frame", "frame": "<its title>", "at"?: [x, y], and the fields of add_frame to change}
{"op": "delete_frame", "frame": "<its title>", "at"?: [x, y]}
{"op": "add_comment", "text": "...", "on"?: "lv", "position"?: [x, y]}
{"op": "edit_comment", "comment": "<its text>", "on"?: "lv", "at"?: [x, y], "text"?: "...", "position"?: [x, y]}
{"op": "delete_comment", "comment": "<its text>", "on"?: "lv", "at"?: [x, y]}
A node is a ref, a node id or, for set, "graph": the graph itself. edit_comment's and delete_comment's on takes a
  node id only.
add: an atomic node ('levels') or a library one ('tile_generator', 'hbao.sbs/hbao'), as search_nodes names it. position
  is its centre.
params: numbers, true or false, lists for vectors and colours, an enum's id or number, text. $outputsize is log2 of the
  pixels (11 is 2048). A Gradient Map's gradientrgba takes keys [[position, [r, g, b]], ...], a Curve's points
  [[x, y], ...], x 0 to 1. A parameter driven by a graph input is changed at that input, on "graph".
connect replaces the input's link. Without output it takes the node's base colour, else its first. A Pixel or Value
  Processor's further images are "input:1", "input:2"..., connected in order. "#name" makes a value for the functions of
  the to node, from an output that is a value, such as a Value Processor's.
usage: such as baseColor, normal, roughness, metallic, height or ambientOcclusion. identifier: the exported file's name.
copy: with its parameters, functions and the links that feed it, unless links is false. constants puts a value in place
  of a graph input or a "#name" that its functions read.
bitmap: "link" uses the file where it is, "copy" puts it beside the package.
expose makes a graph input that drives the parameter, from its current value unless default is given. add_input makes
  one that drives nothing, for functions to read. Its type: float to float4, ColorRGBA, int to int4, bool or string.
delete_function is refused while something in the package calls the function. It doesn't see callers in another
  package.
add_frame needs nodes, and fits around them and their comments, or position and size.
add_comment on a node goes below it, unless position places it. It moves with the node and is deleted with it. Without
  on, it needs a position."""


@_tool(read_only=False, destructive=True, idempotent=False, open_world=False)
def apply_edits(ops: Annotated[list[JsonObject], Field(description=OPS)], graph: Graph = None) -> str:
    """Edit a graph: one or more ops in one call and one undo step. Each op's field names, and every node, frame,
    comment and position it gives, are checked before any op runs: a mistake there refuses the whole call, and nothing
    changes. When an op fails as it runs, the ops before it are taken back, or the error says what stays. "ref" names a
    new node for later ops of the same call. The result gives each new node's id, for later calls. Read
    get_guide('Edit ops') before you use copy's constants, a Gradient Map's or a Curve's keys, a $ parameter other than
    $outputsize, or frames in a graph that isn't open in the editor."""
    ops = [{**op, 'path': _local_path(path)} if isinstance(path := op.get('path'), str) else op for op in ops]
    return _edit('apply_edits(%r, %r)' % (graph, ops), 'Claude: apply %d edits' % len(ops))
