"""A function read back from Designer, shown as set_function's expression (describe_graph; ROADMAP item 117): pure
Python, run on the server.

shown(function, ids, inputs, functions, kind, defining, images) gives the function's text only when that text compiles
back to the same nodes:
- normalized() first makes one get node of each name and getter, and drops the nodes no path from the output reaches.
  Neither changes what the function computes, and an expression can write neither the duplicates nor the strays
  (function_text.py);
- function_text() writes the normalized function;
- compile_expression(), given the inputs, function graphs, kind, function graph defined and input images set_function
  gives it, compiles the text back;
- same_function() compares the result with the normalized function.

Otherwise it gives why the text isn't shown: the node function_text can't write, by its Designer identifier, the
compiler's error, or that the text compiles to other nodes. describe_graph then lists the nodes instead
(server_tools/discovery.py).
"""

from collections.abc import Mapping, Sequence
from typing import NamedTuple

from function_compiler import ExpressionError, Function, Kind, Node, Resource, compile_expression
from function_text import FunctionTextError, function_text, same_function

NODES = 'Its nodes follow, as %s.'  # the line before the nodes, saying why no text is shown


class Normalized(NamedTuple):
    """A function as normalized() gives it: the function; for each of its nodes, the index of the node read; how many
    get nodes were merged into another; and how many nodes were dropped."""

    function: Function
    places: list[int]
    merged: int
    dropped: int


class Shown(NamedTuple):
    """How describe_graph shows a function: `text`, set_function's expression, or None for its nodes. `line` says what
    setting the text back changes ('' for nothing), or why the nodes are shown."""

    text: str | None
    line: str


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
    """How describe_graph shows `function`, read from Designer, its nodes' identifiers `ids`: the text of its normal
    form when compile_expression, given `inputs`, `functions`, `defining`, `images` and `kind`, compiles that text back
    to the same nodes, with what setting it back changes; else None and why."""
    normal = normalized(function)
    try:
        text = function_text(normal.function, inputs, functions, kind, defining)
    except FunctionTextError as e:
        node = ids[normal.places[e.index]]
        return Shown(
            None, NODES % ("set_function's expression can't write node %s (%s): %s" % (node, e.definition, e.reason))
        )
    try:
        again = compile_expression(text, inputs, functions, defining, images, kind)
    except ExpressionError as e:
        return Shown(None, NODES % ("the expression written for them doesn't compile back: %s" % str(e).rstrip('.')))
    if not same_function(again, normal.function):
        return Shown(None, NODES % 'the expression written for them compiles back to other nodes')
    return Shown(text, _changes(normal))


def _changes(normal: Normalized) -> str:
    """The line saying what setting the normal form's text back changes in Designer: '' for nothing."""
    changes = []
    if normal.merged:
        changes.append('makes one get node of each name (%d fewer)' % normal.merged)
    if normal.dropped:
        one = normal.dropped == 1
        changes.append(
            'drops %d node%s that feed%s nothing the output reads'
            % (normal.dropped, '' if one else 's', 's' if one else '')
        )
    return 'Setting the expression below back with set_function %s.' % ' and '.join(changes) if changes else ''
