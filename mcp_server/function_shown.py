"""A function read back from Designer, shown as set_function's expression (describe_graph; ROADMAP items 117 and 154):
pure Python, run on the server.

shown(function, ids, inputs, functions, kind, defining, images) gives the text the function was built from, kept in it
(designer_helpers/kept_text.py), when compile_expression, given the inputs, function graphs, kind, function graph
defined and input images set_function gives it, compiles that text to the very nodes read. The text doesn't compile to
them once a node was changed by hand, an input or a function graph it names is gone, or changed so that the text gives
other nodes or none, or an input takes a name it binds. Shown.outdated then says which: the compiler's refusal, or other
nodes. A text the compiler refuses is given all the same, to be corrected (the user, 2026-12-23; REVIEW.md SRV-411): a
loop's nodes have no other text, and set_function asks for the text again just when a function graph it calls changed.
Nothing then says that the nodes are those the text gave.

With a text that gives other nodes, or none kept, it gives one written from the nodes, only when that one compiles back
to the same nodes:
- normalized() first makes one get node of each name and getter, and drops the nodes no path from the output reaches.
  Neither changes what the function computes, and an expression can write neither the duplicates nor the strays
  (function_text.py);
- function_text() writes the normalized function;
- compile_expression() compiles the text back;
- same_function() compares the result with the normalized function.

Otherwise it gives why the text isn't shown: the node function_text can't write, by its Designer identifier, the
compiler's error, or that the text compiles to other nodes. describe_graph then lists the nodes instead
(server_tools/discovery.py), and an FX-Map's node list keeps the function as Designer holds it (fx_map_list.py).
"""

from collections.abc import Mapping, Sequence
from typing import NamedTuple

from function_compiler import ExpressionError, Function, Kind, Node, Resource, compile_expression
from function_text import FunctionTextError, function_text, same_function


class Normalized(NamedTuple):
    """A function as normalized() gives it: the function; for each of its nodes, the index of the node read; how many
    get nodes were merged into another; and how many nodes were dropped."""

    function: Function
    places: list[int]
    merged: int
    dropped: int


class Shown(NamedTuple):
    """How describe_graph shows a function: `text`, set_function's expression, or None for its nodes. `line` is a
    clause that ends the caller's sentence: with a text, what setting it back changes ('' for nothing); without one,
    why. `outdated` is for a function keeping a text that no longer compiles to its nodes: what the compiler refuses in
    it, `text` then being that text, to be corrected; or '' when it compiles, to other nodes. None for any other
    function."""

    text: str | None
    line: str
    outdated: str | None


def outdated_clause(refusal: str, nodes: str) -> str:
    """How the callers' line on a kept text that no longer compiles to the function's nodes ends, from Shown.outdated's
    `refusal`; `nodes` is how the line names them."""
    if refusal:
        return (
            'no longer compiles: %s. Correct the text shown before giving it back. Whether the nodes were changed by hand '
            "since can't be told until it compiles." % refusal
        )
    return "no longer compiles to %s, so it isn't shown." % nodes


def normalized(function: Function) -> Normalized:
    """`function` as an expression can write it, computing the same: each get node merged into the first one reading
    its name with its definition, and the nodes no path from the output reaches dropped. The nodes kept keep their
    order. Get nodes reading one name with two definitions stay apart: function_text refuses them."""
    nodes, output = function['nodes'], function['output']
    reached, waiting = {output}, [output]
    while waiting:
        for source in nodes[waiting.pop()]['inputs'].values():
            if source not in reached:
                reached.add(source)
                waiting.append(source)
    first: dict[tuple[str, str], int] = {}  # the first get node of each definition and name
    same: dict[int, int] = {}  # each node reached, and the node it is merged into: itself when kept
    for k in sorted(reached):
        definition, name = nodes[k]['definition'], nodes[k]['constant']
        same[k] = (
            first.setdefault((definition, name), k) if definition.startswith('get_') and isinstance(name, str) else k
        )
    places = [k for k in sorted(reached) if same[k] == k]
    index = {k: i for i, k in enumerate(places)}
    kept: list[Node] = [
        {**nodes[k], 'inputs': {i: index[same[source]] for i, source in nodes[k]['inputs'].items()}} for k in places
    ]
    normal: Function = {**function, 'nodes': kept, 'output': index[output]}
    return Normalized(normal, places, len(reached) - len(places), len(nodes) - len(reached))


def shown(
    function: Function,
    ids: Sequence[str],
    inputs: Mapping[str, str],
    functions: Mapping[str, Resource],
    kind: Kind | None,
    defining: str | None,
    images: bool,
) -> Shown:
    """How describe_graph shows `function`, read from Designer, its nodes' identifiers `ids`: the text kept in it when
    compile_expression, given `inputs`, `functions`, `defining`, `images` and `kind`, compiles that text to its nodes,
    or refuses it; else the text of its normal form when that one compiles back to the same nodes, with what setting it
    back changes; else None and why, as a clause."""
    kept, outdated = function['text'], None
    if kept is not None:
        try:
            if same_function(compile_expression(kept, inputs, functions, defining, images, kind), function):
                return Shown(kept, '', None)
        except ExpressionError as e:
            return Shown(kept, '', str(e).rstrip('.'))
        outdated = ''
    normal = normalized(function)
    try:
        text = function_text(normal.function, inputs, functions, kind, defining)
    except FunctionTextError as e:
        node = ids[normal.places[e.index]]
        return Shown(
            None, "set_function's expression can't write node %s (%s): %s" % (node, e.definition, e.reason), outdated
        )
    try:
        again = compile_expression(text, inputs, functions, defining, images, kind)
    except ExpressionError as e:
        return Shown(None, "the expression written for them doesn't compile back: %s" % str(e).rstrip('.'), outdated)
    if not same_function(again, normal.function):
        return Shown(None, 'the expression written for them compiles back to other nodes', outdated)
    return Shown(text, _changes(normal), outdated)


def _changes(normal: Normalized) -> str:
    """What setting the normal form's text back changes in Designer, as a clause ('makes one get node of each name (1
    fewer)'): '' for nothing."""
    changes = []
    if normal.merged:
        changes.append('makes one get node of each name (%d fewer)' % normal.merged)
    if normal.dropped:
        one = normal.dropped == 1
        changes.append(
            'drops %d node%s that feed%s nothing the output reads'
            % (normal.dropped, '' if one else 's', 's' if one else '')
        )
    return ' and '.join(changes)
