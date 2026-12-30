"""set_fx_map's read and build (ROADMAP item 115). fx_map_target prints FX_MAP_TARGET=<json>: an FX-Map node's own
graph as describe_graph reads it (_fx_map_read), and each node type's parameters, read from the definitions the graph
lists, so that no node is made to read them. set_fx_map applies the differences the server worked out from that read
(fx_map_list.planned), once it has read the graph again and found it unchanged: it makes the new nodes, deletes those
left out, deletes the functions left out, sets the values, builds the functions (_built_beside, as set_function builds
a node's), sets the inputs that changed, then the root. A failure raises, and the call's rollback takes its undo step
back (server_tools/core.py, _with_undo).

What an agent's own code needs to know of an FX-Map's graph is in GUIDE.md, FX-Maps: its nodes, links, root and
parameters, a cycle, nodes sharing parameters, and what a function there reads and passes on. What follows is the rest,
for whoever changes this project, measured by the fx_maps checks (Designer 16.0.7, macOS, 2026-12-02, in Designers an
agent started; tests/test_all_tools/fx_maps/checks.py, most in its script fx_map_graphs.py). Each fact names the check
that measures it:

- **The graph** (check_what_an_fx_maps_graph_holds). An FX-Map node is an `SDSBSCompNode`. Its graph is an
  `SDSBSFxMapGraph`, with no identifier and no inputs, whose `getNodeDefinitions()` lists the four definitions. Each
  node in it is an `SDSBSFxMapNode`. Both classes add no method of their own: sd's `sd/api/sbs/sdsbsfxmapgraph.py` and
  `sdsbsfxmapnode.py` define `__init__` only. `newNode` of another definition, `sbs::compositing::blur`, raises
  `InvalidArgument`. No input has a type, and each node's output is of the type `Undefined`.
- **The parameters** (check_what_an_fx_maps_graph_holds lists each one with its type and default). They are those of
  Designer's docs (`documentation/pythonapi/.../sbs_fxmap.rst.txt`), but for the type of the Quadrant's `blendingmode`,
  which the docs give as `sbs::fxmap::blendingmode` (GUIDE.md, FX-Maps: Parameters). `patterntype` lists 19 ids, from
  `null` 0 and `square` 2 to `hemisphere` 18. set_fx_map sets an enum by its int (fx_map_list.BLENDING_MODES). It reads
  each type's parameters from the definitions the graph lists, with no node made: their ids, types and defaults are a
  new node's, but for `blendingmode`'s type, `sbs::fxmap::blendingmode` on the definition and
  `sbs::compositing::blendingmode` on the node, each of default 0.
- **Connections** (check_linking_an_fx_maps_nodes; GUIDE.md, FX-Maps: Links). `getPropertyConnections` reads a link on
  both ends. One child goes under all four inputs of one Quadrant too, raising nothing. An input the node lacks, such as
  a Quadrant's `output7` or a Dot's `output0`, raises `ItemNotFound`. `deletePropertyConnections` on a parent's input is
  measured by check_set_fx_map_changes_an_fx_map_in_place.
- **The root** (check_linking_an_fx_maps_nodes; GUIDE.md, FX-Maps: The root). `setOutputNode(n, False)` leaves none.
- **A cycle** (the runner's probe, 2026-12-02, REVIEW.md HLP-368; no check repeats it, as it crashes Designer; GUIDE.md,
  FX-Maps: A cycle crashes Designer). While the cycle stands, describe_graph still reads the graph. The crash is a
  SIGBUS, in `Pfx::Linker::Detail::DecodeCN::decodeFxMapBranch`. So set_fx_map refuses a list holding a cycle, and
  empties every input it sets before linking any (_linked).
- **Designer's own packages.** A scan of the 549 .sbs files of Designer 16.0.7's library (`Contents/Resources/packages`
  and its `materials` folder) found 306 FX-Maps in 193 of them, holding 2,142 nodes. It was run on 2026-12-02 by a
  script outside the repository, and no check repeats it:
  - 29 FX-Maps put one node under two parents or more (39 such nodes);
  - 167 put one node under several inputs of one parent, and of no other parent (1,006 such nodes);
  - 94 have nodes sharing one parameter set (534 nodes sharing 182 sets).
- **Nodes sharing one parameter set** (check_nodes_sharing_one_parameter_set; GUIDE.md, FX-Maps: Nodes may share one
  parameter set). A .sbs stores each node of an FX-Map (`paramsGraphNode`) apart from its parameters
  (`paramsGraphData`), which the node's `data` names. The check shares one set between two nodes, sets a value on one's
  `opacity` and makes a function on the other's `patternsize`. Loaded through the API, the two keep their own ids. A
  save keeps them sharing, and once one is deleted, the other keeps that value and that function. A node `newNode` makes
  has a set of its own (check_an_fx_maps_graph_after_a_save_and_a_reload). No sd call was found that tells two nodes
  sharing one set apart, so set_fx_map changes only what differs from the list, and a value set on one of them stays
  set on both (check_set_fx_map_changes_an_fx_map_in_place).
- **What the variables read** (check_what_an_fx_maps_variables_read, fx_maps/readings.py; GUIDE.md, FX-Maps: A function
  on a parameter). At the root and at depths 1 and 2, each variable reads the same in a Quadrant's function, a Switch's
  and an Iterate's. In an Iterate's copies, it reads the same in a Quadrant's and a Switch's. A Switch and an Iterate
  add no depth: their children sit where they do. What the check reads beyond the guide's values:
  - `$number` in an Iterate's own function is the copy of the Iterate above: an Iterate whose `numberadded` was
    int($number) + 1, in 4 copies, drew 10 copies. A Quadrant below two Iterates reads the inner one's copy. A Quadrant
    under a Quadrant, in an Iterate's 4 copies, reads the copy too: its $number + 1 summed to 10;
  - `$pos` at depth 1 reads each quarter's centre, (0.25, 0.25) for the child under `output0`. At depth 2 it read the
    centre of each of the five sixteenths read.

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
  the three types but those server_tools/fx_maps.py's WARNED lists, as GUIDE.md does (FX-Maps: A function on a
  parameter). There every copy and every node gets the same value. A function Designer ignored, or one drawing nothing,
  would read so too. set_fx_map warns of a changed or new function reading one of the four variables there, or
  rand(max), which gives 0 there (check_where_rand_gives_0_in_an_fx_map).

  A function computing one of the two values in a loop gives that value on every parameter but the same ones, WARNED's.
  There the draw isn't the computed value's: `patterntype` drew nothing, and `blendingmode` drew as `max` whatever the
  loop gave. A function graph holding the loop, called there, did the same (a probe, not a check). So set_fx_map
  refuses a function holding a loop there (REVIEW.md SRV-410). A function choosing between the two by an input value of
  the FX-Map node, `#name`, gives its value on the same parameters as a loop, and set_fx_map refuses it on the others
  (REVIEW.md SRV-423).

  The check asserts the seeds' strips too: a `randomseed` function choosing between seeds 0 and 3 by `$number` gave
  each copy its own seed. What a seed's function computes with the numbers' bits: GUIDE.md, FX-Map node lists,
  `randomseed` (check_what_a_seeds_function_gives). The seeds 0 and 1073741824, the bits of 2.0, draw alike, so copies 0
  and 2 do with `int($number)`.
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
- **A function's own variables** (check_variables_of_a_functions_own_in_an_fx_map): GUIDE.md, FX-Maps: A variable of
  its own. The check sets a float, 0.75, and reads one set in an Iterate's `numberadded` below a second Iterate too.
- **A function on `patterntype`** (check_a_function_on_patterntype). The Quadrant takes its result: one giving 2 drew
  a square, the stored value null. It reads as 0 each variable measured, wherever the Quadrant sits: `$number` in each
  copy, `$depth` and `$pos` at depth 1, `$depthpow2` at the root, and a variable the Iterate above sets to 1. So
  set_fx_map warns of a changed or new one reading one of the first four. `$size`, `$sizelog2`, `$tiling`, `$time`,
  `$physicalsize` and `$pixelratio` weren't measured there, and set_fx_map doesn't warn of them. One reading a graph
  input of 2 drew a square (check_what_each_parameters_function_returns).
- **What it draws** (check_what_an_fx_map_draws), each FX-Map's `hurst` reading 1 as made, in a colour FX-Map but
  where a grey one is said:
  - the node types' inputs (GUIDE.md, FX-Maps: The graph). With a square of opacity 0.25 under a Switch's `output0` and
    one of 0.75 under its `output1`, the Switch at the root drew 0.25 while `switch` was false, then 0.75. An Iterate's
    `output1` is read in its copies (check_what_an_fx_maps_variables_read);
  - `patternsize` and `frameoffset` (GUIDE.md, FX-Maps: Parameters), by the pixels a square covers at the root, at
    depths 1 and 2, and under an Iterate at the root and at depth 1 (2026-12-03);
  - the weight of each pattern by `hurst` (the rule: GUIDE.md, FX-Map node lists). Patterns of opacity 1 at depths
    0, 1 and 2, each under the one before, and one more at depth 1 beside them drew 0.333 each at 1, with the deepest
    drawing nothing too; 0.571, 0.286, 0.143 and 0.286 at 0.5; and 1 each at 0, where the rule would give 1 to the root
    alone. A pattern alone drew 1 at the root and in an Iterate's copies, 0.5 at depth 1 and 0.333 at depth 2. What an
    untaken input of a Switch and an Iterate of no copies hold counts as reached too, a Switch, an Iterate and a dot add
    no depth, and `opacitymult` multiplies on top (a probe, not a check);
  - one Quadrant under two parents, an Iterate and a Switch, is drawn under each;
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
  removes its function, and the value set after it holds. Two nodes sharing one parameter set share its function:
  deleted on one, it is gone from both.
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
    _address,
    _as_sent,
    _definition_id,
    _graph_name,
    _graph_to_edit,
    _new_node,
    _nodes,
    _type,
    cast,
    fmt,
)
from .describe_functions import _enum_ids, _fx_map_read, _fx_map_root, _FxMapRead
from .edits import _make_value, _node, _parameter
from .function_nodes import _package_functions
from .functions import (
    _built_beside,
    _counted,
    _End,
    _freed_part,
    _Function,
    _input_values,
    _Typed,
    _typed,
)
from .graph_inputs import _driving_graph, _functions_of, _fx_map_graph, _new_function_graph
from .kept_text import _made_by_hand
from .layout import _comments_on


class _FxParameter(_Typed):
    """A parameter of a node type of the FX-Map's graph, read from its definition (fx_map_list.ParameterRead): its
    type and getter, its default, and its enum's ids, None for no enum."""

    default: Shown
    enum: dict[str, int] | None


class _FxMapTarget(_FxMapRead):
    """What fx_map_target prints and set_fx_map gets back (server_tools/fx_maps.py reads the same keys): the FX-Map's
    graph as describe_graph reads it, the address of the graph holding the FX-Map node, that node, what is connected into
    each of its input values, None for nothing, and each node type's parameters, by its definition."""

    graph: str
    node: str
    fed: dict[str, _End | None]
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
    read = _fx_map_read(g, node, _nodes(fx_graph), _fx_map_root(fx_graph))
    types = {d.getId(): _parameters_of(d) for d in fx_graph.getNodeDefinitions()}
    return {**read, 'graph': _address(g), 'node': node_id, 'fed': _input_values(node)[1], 'types': types}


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

    from sd.api.sdbasetypes import float2

    g = _graph_to_edit(identifier)
    node_id = target['node']
    if _as_sent(_fx_map_target(g, node_id)) != target:
        raise RuntimeError(
            'the FX-Map %s changed since set_fx_map read it; nothing was changed: read it again with describe_graph '
            'and give set_fx_map the list edited from that' % node_id
        )
    fx_graph = cast(SDGraph, _fx_map_graph(_node(g, node_id)))  # an FX-Map's, as _fx_map_target found
    nodes: dict[str, SDNode] = {n.getIdentifier(): n for n in _nodes(fx_graph)}
    for made in plan['made']:
        nodes[made['name']] = _new_node(fx_graph, made['definition'])
        nodes[made['name']].setPosition(float2(*made['position']))
    gone = [nodes.pop(deleted) for deleted in plan['deleted']]
    functions_lost = 0
    comments_lost = len(_comments_on(fx_graph, gone))
    # said in words, not counted: a node that stays may share one, which nothing tells (REVIEW.md HLP-419, HLP-421)
    with_nodes = any(_functions_of(n) for n in gone)
    for n in gone:
        fx_graph.deleteNode(n)
    for f in plan['functions']:  # before the values: the parameter is set after its function goes
        if f['function'] is None:
            holder = nodes[f['node']]
            prop = _parameter(holder, f['node'], f['parameter'])
            left_out = _driving_graph(holder, prop)
            if left_out is not None:  # None once it went from a node sharing its parameters with this one
                functions_lost += 1
                comments_lost += _made_by_hand(left_out)
                holder.deletePropertyGraph(prop)
    built = [(f, function) for f in plan['functions'] if (function := f['function']) is not None]
    for value in plan['values']:
        holder = nodes[value['node']]
        prop = _parameter(holder, value['node'], value['parameter'])
        # each of an FX-Map's parameters has a default (check_what_an_fx_maps_graph_holds)
        held = cast(SDValue, prop.getDefaultValue()) if value['value'] is None else _make_value(prop, value['value'])
        holder.setPropertyValue(prop, held)
    functions = _package_functions(g.getPackage()) if built else {}  # the function graphs its calls call
    function_nodes = freed = 0
    for change, function in built:
        holder = nodes[change['node']]
        prop = _parameter(holder, change['node'], change['parameter'])
        made_graph = partial(_function_graph_of, holder, prop, '%s.%s' % (change['node'], change['parameter']))
        counts = _built_beside(made_graph, function, functions, lambda added: None)
        function_nodes += counts.built
        freed += counts.freed
    _linked(nodes, plan['links'])
    if plan['root'] is not None:
        fx_graph.setOutputNode(nodes[plan['root']], True)
    lost = _counted(functions_lost, 'function') + (' of the nodes kept' if with_nodes else '')
    if comments_lost:
        lost += ' and ' + _counted(comments_lost, 'comment')
    if with_nodes:
        lost += '; the functions that only the deleted nodes held went with them, and any comments in those'
    _print_done(g, node_id, plan, nodes, len(built), function_nodes, lost, freed)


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
    g: SDSBSCompGraph,
    node_id: str,
    plan: _FxPlan,
    nodes: dict[str, SDNode],
    built: int,
    function_nodes: int,
    lost: str,
    freed: int,
) -> None:
    """set_fx_map's lines: the nodes kept, made and deleted; each node made, by its name and its id; then the values
    and the inputs set, the functions built, with their nodes, `lost`, what went with the functions left out and the
    nodes deleted, the root set, and the comments that the nodes of the functions replaced held."""
    made = [m['name'] for m in plan['made']]
    print(
        'FX-Map %s of graph %s: kept %s, made %d, deleted %d'
        % (node_id, _graph_name(g), _counted(len(plan['kept']), 'node'), len(made), len(plan['deleted']))
    )
    if made:
        print('made: %s' % ', '.join('%s %s' % (name, nodes[name].getIdentifier()) for name in made))
    done = [
        'set %s and %s' % (_counted(len(plan['values']), 'value'), _counted(len(plan['links']), 'input')),
        'built %s (%s)' % (_counted(built, 'function'), _counted(function_nodes, 'function node')),
        'deleted ' + lost,
    ]
    if plan['root'] is not None:
        done.append('the root is %s (%s)' % (plan['root'], nodes[plan['root']].getIdentifier()))
    print('; '.join(done) + _freed_part(freed))
