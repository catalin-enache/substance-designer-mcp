"""set_fx_map's read and build (ROADMAP item 115). fx_map_target prints FX_MAP_TARGET=<json>: an FX-Map node's own
graph as describe_graph reads it (_fx_map_read), and each node type's parameters, read from the definitions the graph
lists, so that no node is made to read them. set_fx_map applies the differences the server worked out from that read
(fx_map_list.planned), once it has read the graph again and found it unchanged: it makes the new nodes, deletes those
left out, deletes the functions left out, sets the values, builds the functions (_built_beside, as set_function builds
a node's), sets the inputs that changed, then the root. A failure raises, and the call's rollback takes its undo step
back (server_tools/core.py, _with_undo).

What Designer does in an FX-Map's graph, measured by the fx_maps checks (Designer 16.0.7, macOS, 2026-12-02, in
Designers an agent started; tests/test_all_tools/fx_maps/checks.py, most in its script fx_map_graphs.py). Each fact
names the check that measures it:

- **The graph** (check_what_an_fx_maps_graph_holds). An `sbs::compositing::fxmaps` node is an `SDSBSCompNode`. Its
  `getReferencedResource()` is its graph, an `SDSBSFxMapGraph` with no identifier and no inputs. The graph's
  `getNodeDefinitions()` lists four definitions:
  - `sbs::fxmap::paramset`, the Quadrant: inputs `output0` to `output3`;
  - `sbs::fxmap::markov2`, the Switch: inputs `output0` and `output1`;
  - `sbs::fxmap::addnode`, the Iterate: inputs `output0` and `output1`;
  - `sbs::fxmap::passthrough`, the Dot: input `output`.

  `newNode` makes each one, an `SDSBSFxMapNode`. Another definition, `sbs::compositing::blur`, raises
  `InvalidArgument`. No input has a type, and each node's output is `unique_filter_output`, of the type `Undefined`. A
  new FX-Map holds one Quadrant, which is its root (`getOutputNodes()`). `SDSBSFxMapGraph` and `SDSBSFxMapNode` add
  no method of their own: sd's `sd/api/sbs/sdsbsfxmapgraph.py` and `sdsbsfxmapnode.py` define `__init__` only.
- **The parameters** (check_what_an_fx_maps_graph_holds lists each one with its type and default). They are those of
  Designer's docs (`documentation/pythonapi/.../sbs_fxmap.rst.txt`), but for the type of the Quadrant's
  `blendingmode`. It reads `sbs::compositing::blendingmode`, the blend node's enum of 12 ids, not the docs'
  `sbs::fxmap::blendingmode`. The ids of `sbs::fxmap::blendingmode` set `addsub` 0, `max` 1 and `alphablend` 2, and
  the id `max` of `sbs::compositing::blendingmode` sets 5. `patterntype` lists 19 ids, from `null` 0 and `square` 2 to
  `hemisphere` 18. So set_fx_map sets an enum by its int (fx_map_list.BLENDING_MODES). It reads each type's
  parameters from the definitions the graph lists, with no node made: their ids, types and defaults are a new node's,
  but for `blendingmode`'s type, `sbs::fxmap::blendingmode` on the definition and `sbs::compositing::blendingmode` on
  the node, each of default 0 (check_what_an_fx_maps_graph_holds).
- **Connections** (check_linking_an_fx_maps_nodes):
  - `child.newPropertyConnectionFromId('unique_filter_output', parent, 'output1')` puts a child under its parent, and
    `getPropertyConnections` reads it on both ends;
  - one child goes under two parents, and under all four inputs of one Quadrant, raising nothing;
  - a second connection into an input replaces the first;
  - an input the node lacks, such as a Quadrant's `output7` or a Dot's `output0`, raises `ItemNotFound`;
  - `deleteNode` of a connected node removes its connections at both ends, and `deletePropertyConnections` on a
    node's output removes them at its parents. On a parent's input, it removes the child under it
    (check_set_fx_map_changes_an_fx_map_in_place).
- **The root** (check_linking_an_fx_maps_nodes). `setOutputNode(n, True)` makes `n` the root, the only one.
  `setOutputNode(n, False)` leaves none, and so does deleting the root.
- **A cycle** (the runner's probe, 2026-12-02, REVIEW.md HLP-368; no check repeats it, as it crashes Designer).
  Linking a child under its own descendant raises nothing and leaves the cycle, which describe_graph still reads. A
  compute while it stands crashes Designer (SIGBUS, in `Pfx::Linker::Detail::DecodeCN::decodeFxMapBranch`). So
  set_fx_map refuses a list holding one, and empties every input it sets before linking any (_linked).
- **Designer's own packages.** A scan of the 549 .sbs files of Designer 16.0.7's library (`Contents/Resources/packages`
  and its `materials` folder) found 306 FX-Maps in 193 of them, holding 2,142 nodes. It was run on 2026-12-02 by a
  script outside the repository, and no check repeats it:
  - 29 FX-Maps put one node under two parents or more (39 such nodes);
  - 167 put one node under several inputs of one parent, and of no other parent (1,006 such nodes);
  - 94 have nodes sharing one parameter set (534 nodes sharing 182 sets).
- **Nodes sharing one parameter set** (check_nodes_sharing_one_parameter_set). A .sbs stores each node of an FX-Map
  (`paramsGraphNode`) apart from its parameters (`paramsGraphData`), which the node's `data` names. Loaded through the
  API, two nodes sharing one set keep their own ids, and share the parameters the check sets:
  - a value set on one's `opacity` is the other's;
  - a function made on one's `patternsize` is the other's;
  - a save keeps them sharing;
  - once one is deleted, the other keeps that value and that function.

  A node `newNode` makes has a set of its own (check_an_fx_maps_graph_after_a_save_and_a_reload). No sd call tells
  two nodes sharing one set apart, so set_fx_map changes only what differs from the list, and a value set on one of
  them stays set on both (check_set_fx_map_changes_an_fx_map_in_place).
- **What the variables read** (check_what_an_fx_maps_variables_read, fx_maps/readings.py). At the root and at
  depths 1 and 2, each variable reads the same in a Quadrant's function, a Switch's and an Iterate's. In an Iterate's
  copies, it reads the same in a Quadrant's and a Switch's. A Switch and an Iterate add no depth: their children sit
  where they do.
  - `$depth` is the depth below Quadrants: 0 at the root and in an Iterate's copies there, 1 in a Quadrant's
    children, 2 in theirs.
  - `$depthpow2` is 1 / 2^depth: 1, 0.5 and 0.25.
  - `$number` is the copy of the nearest Iterate above: 0 to 3 in 4 copies, and 0 below no Iterate. An Iterate's own
    function reads the copy of the Iterate above it: an Iterate whose `numberadded` was int($number) + 1, in 4 copies,
    drew 10 copies. A Quadrant below two Iterates reads the inner one's copy. A Quadrant under a Quadrant, in an
    Iterate's 4 copies, reads the copy too: its $number + 1 summed to 10.
  - `$pos` is the centre of the node's frame, from 0 to 1, y from the top. It reads (0.5, 0.5) at the root and in
    each copy, whatever the copy's `frameoffset`. At depth 1 it reads each quarter's centre, (0.25, 0.25) for the
    child under `output0`. At depth 2 it read the centre of each of the five sixteenths read.

  Each of the four, compiled with the kind fxmap and built by set_fx_map on a Quadrant's `opacity`, reads at each place
  what the `variables` part's raw functions read there (check_set_fx_map_builds_functions_reading_each_variable).
- **The other variables** (check_what_the_other_variables_read_in_an_fx_map; REVIEW.md SRV-300). In a graph whose
  physical_size is (40, 80, 120), each reads in a Quadrant's function at depth 1, in all four quarters, what it reads
  in a Pixel Processor's function of the graph:
  - `$size` (64, 64), `$sizelog2` (6, 6), `$tiling` 3 and `$time` 0;
  - `$physicalsize` (40, 80, 120);
  - `$pixelratio` 1 at the FX-Map node's and the Pixel Processor's default inheritance, and 0 with each made Absolute
    at stretch.

  `$pos` read through a function graph of the package, which the Quadrant's function calls, reads each quarter's
  centre, as read directly; so does one set_fx_map builds (check_set_fx_map_builds_functions_reading_each_variable).
- **A function's kind** (check_the_helpers_kind_of_an_fx_maps_function; REVIEW.md TST-1172). The helpers'
  `_function_kind` gives `fxmap` for a Quadrant's `opacity`, a Switch's `switch` and an Iterate's `numberadded`.
- **What each function returns** (check_what_each_parameters_function_returns; REVIEW.md SRV-311). A function on
  each parameter of a Quadrant, a Switch and an Iterate returns one of two values, chosen by `$number`, `$depth`,
  `$depthpow2` or `$pos`. The FX-Map's draw is read against its draws with each value held:
  - by `$number`, in an Iterate's 4 copies: overlapping and added; each on a strip of its own, for the seeds and
    `randominherited`; or 3 copies blended, for `blendingmode`;
  - by the other three, at two places at depth 1 and one at depth 2.

  Each copy gets its own `$number`, and each node its own `$depth`, `$depthpow2` and `$pos`, on every parameter of
  the three types but those server_tools/fx_maps.py's WARNED lists. There every copy and every node gets the same
  value. A function Designer ignored, or one drawing nothing, would read so too. set_fx_map warns of a changed or new
  function reading one of the four variables there.

  The check asserts the seeds' strips too: a `randomseed` function choosing between seeds 0 and 3 by `$number` gave
  each copy its own seed. `int($number)`, a seed per copy, is unsettled, and set_fx_map doesn't warn of it. An earlier
  probe held each of seeds 0 to 3, then gave each copy `toint1($number)` as its seed, on each of the three types:
  copies 0 and 2 drew seed 0's draw, and copies 1 and 3 a draw no held seed gives.
- **The library's functions** (a scan, not a check: 2026-12-02, the 549 `.sbs` files under Designer 16.0.7's
  `Contents/Resources/packages`, read as XML). Their 306 FX-Maps hold 2,488 functions on their nodes' parameters. The
  functions reading a variable through a get node of their own, by parameter and variable (the files in brackets):
  - a Quadrant's `opacity`: `$number` 129 (51), `$pos` 9 (8), `$depth` 6 (2), `$depthpow2` 1 (1);
  - its `branchoffset`: `$number` 12 (12); its `frameoffset`: `$number` 12 (6), `$pos` 6 (2);
  - its `patternrotation`: `$number` 10 (10), `$pos` 5 (5); its `patternsize`: `$number` 5 (5), `$depthpow2` 1 (1);
  - a Switch's `switch`: `$pos` 116 (77), `$number` 26 (7);
  - an Iterate's `numberadded`: `$number` 23 (7), `$pos` 1 (1).

  None reads one on a parameter WARNED lists, though 45 functions are on `patterntype`, 39 on `blendingmode`, 30 on
  `imagefiltering` and 1 on `imagepremul`. The scan doesn't count a read through a function graph's call, or through
  a variable a function sets.
- **A function's own variables** (check_variables_of_a_functions_own_in_an_fx_map). A variable set in a node's
  function, a `sequence` of a `set` and then the parameter's value, is read in the functions of the nodes below it:
  from a Switch's `switch`, from an Iterate's `numberadded`, through a second Iterate, and from a Quadrant's
  `opacity`. A name never set reads 0. In a Quadrant with no pattern, a variable set in the `opacity` or `patternsize`
  function reaches no node below, and one set in the `branchoffset` or `patterntype` function does.
- **A function on `patterntype`** (check_a_function_on_patterntype). The Quadrant takes its result: one giving 2 drew
  a square, the stored value null. It reads as 0 each variable measured, wherever the Quadrant sits: `$number` in each
  copy, `$depth` and `$pos` at depth 1, `$depthpow2` at the root, and a variable the Iterate above sets to 1. So
  set_fx_map warns of a changed or new one reading one of the first four. `$size`, `$sizelog2`, `$tiling`, `$time`,
  `$physicalsize` and `$pixelratio` weren't measured there, and set_fx_map doesn't warn of them. One reading a graph
  input of 2 drew a square (check_what_each_parameters_function_returns).
- **What it draws** (check_what_an_fx_map_draws), each FX-Map's `hurst` reading 1 as made, in a colour FX-Map but
  where a grey one is said:
  - a Quadrant's `output0` to `output3` draw in the top-left, top-right, bottom-left and bottom-right quarters of its
    frame;
  - a pattern of opacity 1 drew 1 at the root and in an Iterate's copies, 0.5 at depth 1, and 0.333 at depth 2, the
    Quadrants above drawing nothing;
  - one Quadrant under two parents, an Iterate and a Switch, is drawn under each;
  - a Switch draws the node under its `output0` while `switch` is false, and the one under its `output1` while it is
    true. With a square of opacity 0.25 under `output0` and one of 0.75 under `output1`, a Switch at the root drew
    0.25, then 0.75. An Iterate draws the node under its `output1` once in each copy
    (check_what_an_fx_maps_variables_read);
  - the opacity, one square of (0.1, 0.2, 0.9, 0.5) at the root:
    - in a colour FX-Map, stored or from a function alike, each channel is drawn times the fourth component, and alpha
      is the fourth: (0.05, 0.1, 0.45, 0.5);
    - in a grey FX-Map, a stored opacity draws the mean of its first three components, 0.4, and a function's draws its
      fourth, 0.5;
  - `blendingmode`, two copies of one Quadrant, their opacities from a function, of (0.2, 0.2, 0.2, 0.6) and (0.1,
    0.1, 0.1, 0.3), one in copy 0 and the other in copy 1, then the other way round (BLENDS in checks.py):
    - in a colour FX-Map, 0 drew red 0.15 and alpha 0.72 either way, each copy's red times its fourth component
      added. 1 and 2 drew the same as each other: red 0.114, or 0.132 the other way round, and alpha 0.72, as copy 1
      blended over copy 0 by its fourth component gives;
    - in a grey FX-Map, each copy draws its fourth component, as a function's opacity does. 0 drew 0.9 either way,
      the two added. 1 and 2 drew 0.6 either way, the larger;
  - `samplecol` and `samplelum` read the FX-Map's input image (`inputpattern`, index 0) at the position given. At
    `$pos` at depth 1, the top-left quarter's centre, (0.25, 0.25), they read the image's pixel (16, 16) of 64, whose
    top-left corner that point is. A `sample` set_fx_map builds reads it too, and so does one in a function graph of
    the package the function calls (check_set_fx_map_builds_functions_reading_each_variable).
- **Undo** (check_one_undo_takes_back_edits_in_an_fx_maps_graph). One of the tools' undo steps, a `run_designer_script`
  call taken back with `undo_edits`, takes back what the call did inside an FX-Map's graph: a node added, a
  connection, the root moved, a parameter set and a function made. One `undo_edits` takes back a set_fx_map call
  (check_set_fx_map_changes_an_fx_map_in_place).
- **A save and a reload** (check_an_fx_maps_graph_after_a_save_and_a_reload). `savePackageAs` and a reload keep the
  graph's node ids, connections, root, parameters and functions, with their nodes' constants and links. The
  connections include a node under two parents and one under all four inputs of a Quadrant. The file stores each node
  under its API id.
- **A function deleted** (check_set_fx_map_changes_an_fx_map_in_place). `deletePropertyGraph` on a node's parameter
  removes its function, and the value set after it holds.
- **The editor** (check_opening_an_fx_maps_graph_in_the_editor). `openResourceInEditor` of an FX-Map's graph raises
  nothing and opens the compositing graph holding the FX-Map instead. It does so from the package's first graph, the
  FX-Map being in its second, and from another package's graph: the editor's current graph is the one holding the
  FX-Map, and the graph panel's title is its identifier. No graph view holds the FX-Map's graph, and `focusGraphNode`
  of one of its nodes raises `Undefined`. Neither call shows an FX-Map's graph in the editor."""

from functools import partial

from .core import (
    Json,
    SDDefinition,
    SDGraph,
    SDNode,
    SDProperty,
    SDPropertyCategory,
    SDSBSCompGraph,
    SDValue,
    Shown,
    TypedDict,
    _definition_id,
    _graph_to_edit,
    _new_node,
    _nodes,
    _type,
    cast,
    fmt,
)
from .describe_functions import _enum_ids, _fx_map_read, _fx_map_root, _FxMapRead
from .edits import _make_value, _node, _parameter
from .functions import _built_beside, _counted, _Function, _package_functions, _Typed, _typed
from .graph_inputs import _driving_graph, _fx_map_graph, _new_function_graph


class _FxParameter(_Typed):
    """A parameter of a node type of the FX-Map's graph, read from its definition (fx_map_list.ParameterRead): its
    type and getter, its default, and its enum's ids, None for no enum."""

    default: Shown
    enum: dict[str, int] | None


class _FxMapTarget(_FxMapRead):
    """What fx_map_target prints and set_fx_map gets back (server_tools/fx_maps.py reads the same keys): the FX-Map's
    graph as describe_graph reads it, the graph holding the FX-Map node, that node, and each node type's parameters, by
    its definition."""

    graph: str
    node: str
    types: dict[str, dict[str, _FxParameter]]


class _Made(TypedDict):
    """A node to make (fx_map_list.Made): its name in the list, its definition, its position."""

    name: str
    definition: str
    position: tuple[float, float]


class _ValueSet(TypedDict):
    """A parameter to set (fx_map_list.ValueSet): its node, by its id or its new name; the value, an enum's by its int;
    None for its default."""

    node: str
    parameter: str
    value: Json


class _FunctionBuilt(TypedDict):
    """A function to build or delete (server_tools/fx_maps.py): its node, the parameter, and its nodes compiled, None to
    delete it."""

    node: str
    parameter: str
    function: _Function | None


class _LinkSet(TypedDict):
    """An input to set (fx_map_list.LinkSet): its node, the input's id, and the child under it, None for none."""

    node: str
    input: str
    child: str | None


class _FxPlan(TypedDict):
    """The differences set_fx_map applies (fx_map_list.Plan), its functions compiled."""

    kept: list[str]
    made: list[_Made]
    deleted: list[str]
    values: list[_ValueSet]
    functions: list[_FunctionBuilt]
    links: list[_LinkSet]
    root: str | None


def _fx_map_target(g: SDSBSCompGraph, node_id: str) -> _FxMapTarget:
    """What set_fx_map reads of the FX-Map node node_id of g. Raises if the node is no FX-Map."""
    node = _node(g, node_id)
    fx_graph = _fx_map_graph(node)
    if fx_graph is None:
        raise RuntimeError(
            "node %s is %s, not an FX-Map (sbs::compositing::fxmaps): set_fx_map sets an FX-Map's own graph"
            % (node_id, _definition_id(node))
        )
    read = _fx_map_read(g, _nodes(fx_graph), _fx_map_root(fx_graph))
    types = {d.getId(): _parameters_of(d) for d in fx_graph.getNodeDefinitions()}
    return {**read, 'graph': g.getIdentifier(), 'node': node_id, 'types': types}


def _parameters_of(definition: SDDefinition) -> dict[str, _FxParameter]:
    """The parameters of a node type of the FX-Map's graph, its inputs left out, as its definition gives them."""
    return {
        prop.getId(): {
            **_typed(prop),
            'default': fmt(prop.getDefaultValue(), raw=True),
            'enum': _enum_ids(_type(prop)),
        }
        for prop in definition.getProperties(SDPropertyCategory.Input) or []
        if not prop.isConnectable()
    }


def fx_map_target(identifier: str | SDSBSCompGraph | None, node_id: str) -> None:
    """Prints FX_MAP_TARGET=<json>, the FX-Map node node_id as set_fx_map reads it (_fx_map_target)."""
    import json

    print('FX_MAP_TARGET=' + json.dumps(_fx_map_target(_graph_to_edit(identifier), node_id)))


def set_fx_map(identifier: str | SDSBSCompGraph | None, target: _FxMapTarget, plan: _FxPlan) -> None:
    """Applies `plan` to the FX-Map target['node'], which must be as fx_map_target gave it: nothing is changed
    otherwise. Prints what it kept, made and deleted, each node made with its id, and what it set (the module
    docstring)."""
    import json

    from sd.api.sdbasetypes import float2

    g = _graph_to_edit(identifier)
    node_id = target['node']
    if json.loads(json.dumps(_fx_map_target(g, node_id))) != target:  # as the JSON sent made tuples lists
        raise RuntimeError(
            'the FX-Map %s changed since set_fx_map read it; nothing was changed: read it again with describe_graph '
            'and give set_fx_map the list edited from that' % node_id
        )
    fx_graph = cast(SDGraph, _fx_map_graph(_node(g, node_id)))  # an FX-Map's, as _fx_map_target found
    nodes: dict[str, SDNode] = {n.getIdentifier(): n for n in _nodes(fx_graph)}
    for made in plan['made']:
        nodes[made['name']] = _new_node(fx_graph, made['definition'])
        nodes[made['name']].setPosition(float2(*made['position']))
    for gone in plan['deleted']:
        fx_graph.deleteNode(nodes.pop(gone))
    deleted = [f for f in plan['functions'] if f['function'] is None]
    built = [(f, function) for f in plan['functions'] if (function := f['function']) is not None]
    for change in deleted:  # before the values: the parameter is set after its function goes
        holder = nodes[change['node']]
        holder.deletePropertyGraph(_parameter(holder, change['node'], change['parameter']))
    for value in plan['values']:
        holder = nodes[value['node']]
        prop = _parameter(holder, value['node'], value['parameter'])
        # each of an FX-Map's parameters has a default (check_what_an_fx_maps_graph_holds)
        held = cast(SDValue, prop.getDefaultValue()) if value['value'] is None else _make_value(prop, value['value'])
        holder.setPropertyValue(prop, held)
    functions = _package_functions(g.getPackage()) if built else {}  # the function graphs its calls call
    function_nodes = 0
    for change, function in built:
        holder = nodes[change['node']]
        prop = _parameter(holder, change['node'], change['parameter'])
        made_graph = partial(_function_graph_of, holder, prop, '%s.%s' % (change['node'], change['parameter']))
        function_nodes += _built_beside(made_graph, function, functions, lambda added: None)[0]
    _linked(nodes, plan['links'])
    if plan['root'] is not None:
        fx_graph.setOutputNode(nodes[plan['root']], True)
    _print_done(g, node_id, plan, nodes, len(built), function_nodes)


def _linked(nodes: dict[str, SDNode], links: list[_LinkSet]) -> None:
    """Sets the inputs `links` of the FX-Map's `nodes`, by their ids or new names: every one emptied first, then each
    given its child. So each graph along the way is part of the final one, which the plan checked holds no cycle (the
    module docstring, A cycle; REVIEW.md HLP-368)."""
    for link in links:
        parent = nodes[link['node']]
        # an input of the node's type (fx_map_list.CHILDREN), which the node has
        parent.deletePropertyConnections(
            cast(SDProperty, parent.getPropertyFromId(link['input'], SDPropertyCategory.Input))
        )
    for link in links:
        if link['child'] is not None:
            nodes[link['child']].newPropertyConnectionFromId('unique_filter_output', nodes[link['node']], link['input'])


def _function_graph_of(node: SDNode, prop: SDProperty, where: str) -> SDGraph:
    """The function graph a function is built in, on `node`'s parameter `prop`: the one it has, else a new one."""
    return _driving_graph(node, prop) or _new_function_graph(node, prop, where)


def _print_done(
    g: SDSBSCompGraph, node_id: str, plan: _FxPlan, nodes: dict[str, SDNode], built: int, function_nodes: int
) -> None:
    """set_fx_map's lines: the nodes kept, made and deleted; each node made, by its name and its id; then the values
    and the inputs set, the functions built, with their nodes, and deleted, and the root set."""
    made = [m['name'] for m in plan['made']]
    print(
        'FX-Map %s of graph %s: kept %s, made %d, deleted %d'
        % (node_id, g.getIdentifier(), _counted(len(plan['kept']), 'node'), len(made), len(plan['deleted']))
    )
    if made:
        print('made: %s' % ', '.join('%s %s' % (name, nodes[name].getIdentifier()) for name in made))
    done = [
        'set %s and %s' % (_counted(len(plan['values']), 'value'), _counted(len(plan['links']), 'input')),
        'built %s (%s)' % (_counted(built, 'function'), _counted(function_nodes, 'function node')),
        'deleted %s' % _counted(len(plan['functions']) - built, 'function'),
    ]
    if plan['root'] is not None:
        done.append('the root is %s (%s)' % (plan['root'], nodes[plan['root']].getIdentifier()))
    print('; '.join(done))
