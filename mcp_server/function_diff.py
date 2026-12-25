"""A function as a .sbs stores it, compared with another, and what changed between the two (diff_graph,
server_tools/snapshots.py): pure Python, run on the server.

saved_function() reads the <dynamicValue> of a node's parameter, of a node inside an FX-Map, or of a function graph.
Two functions are equal when they keep the same text and hold the same nodes, with the same constants, connected the
same way, the same one as output (_connected). A link moved from one node to another just like it is a change: two get
nodes of one variable may read two values, one in a loop and one after it (REVIEW.md SRV-428). What tells two builds of
one text apart is left out (measured in Designer 16.1.2):
- the nodes' ids, places and order, and whether a link shows as a portal;
- the hash that ends the name of a function's own variable, which a change of any letter of the text renames
  (function_compiler.py);
- the `?dependency=` id in a call's path, a number that stands for the package;
- whether a constant at its default is stored: one never set isn't, one set back to its default is.
A node's output type is left out too, as the node's kind and what feeds it give it. A node feeding nothing counts,
though the function computes the same without it: someone added it, or left it there. It counts with all that feeds it.

changes() says what changed:
- the lines of the text the function was built from (designer_helpers/kept_text.py), when both functions keep one and
  the two differ. It doesn't tell whether the nodes were also changed by hand since the later text was set:
  describe_graph does, of the live function, by compiling its text;
- otherwise the nodes that one function has and the other lacks, each with its constant and what feeds its inputs. They
  are counted, not matched one to one: a constant changed shows as the constant and the nodes it feeds, gone and
  added. It also says when other nodes, not listed, feed one another otherwise. It sees that one level deep: two nodes
  that differ only further up may have changed places without a word (REVIEW.md SRV-433).
The nodes may also change under the same text without a change by hand, as the text is built again (REVIEW.md SRV-430,
SRV-432)."""

import xml.etree.ElementTree as ET
from collections import Counter
from collections.abc import Container, Iterator
from dataclasses import dataclass, replace

import designer_helpers
from function_changes import changed_lines
from function_compiler import DEFINITIONS, is_own_variable, without_own_hash

LISTED = 60  # at most so many lines on one function: a text's own diff, or its nodes
_KEPT = designer_helpers.constant('kept_text', '_BUILT_FROM') + '\n'
# nodes in the order they are met, each its label, and the inputs fed with the place of the node feeding each
type _Nodes = list[tuple[str, list[tuple[str, int]]]]
type _Feeds = Counter[tuple[str, tuple[tuple[str, str], ...]]]


@dataclass(frozen=True)
class SavedFunction:
    """A function read from a .sbs: the `text` kept in it, None for none; its `nodes`, how many times each line that
    describes one comes, its output node's saying so; `feeds`, how many times each line comes with the same inputs fed,
    each with the line of its node; `connected`, its nodes and links as _connected gives them; `reads`, the variables
    and inputs it reads, its own left out; and `inherits`, how the parameter it is on inherits, where that changes what
    the value means."""

    text: str | None
    nodes: Counter[str]
    feeds: _Feeds
    connected: tuple[_Nodes, list[_Nodes]]
    reads: tuple[str, ...]
    inherits: str = ''

    def __str__(self) -> str:
        """What a line shows of the function where it took a value's place, or a value took its."""
        notes = ['no output'] if NO_OUTPUT in self.nodes else []
        if self.reads:
            notes.append('reads ' + ', '.join(map(repr, self.reads)))
        return 'function%s%s' % (' (%s)' % ', '.join(notes) if notes else '', self.inherits)


NO_OUTPUT = 'no output node'


def _v(el: ET.Element, path: str) -> str:
    """The v of the element at `path` in `el`, '' for none."""
    found = el.find(path)
    return found.get('v', '') if found is not None else ''


def _default(kind: str) -> str:
    """The constant of a node of this kind that stores none: an empty text, a swizzle's input's first components in
    order, and zeros for the others (measured in Designer 16.1.2: check_a_constant_set_back_is_no_difference; a while
    node always stores its own). '' for a node with no constant."""
    held = DEFINITIONS[kind].inputs.get('__constant__', ()) if kind in DEFINITIONS else ()
    if not held:
        return ''
    if held == ('string',):
        return repr('')
    size = int(held[0][-1]) if held[0][-1].isdigit() else 1
    return ' '.join(str(k) if 'swizzle' in kind else '0' for k in range(size))


def instanced(url: str, shared: Container[str]) -> str:
    """The graph or the function graph that a node is an instance of, as its line names it, from the URL the file holds
    (pkg:///mats/wall?dependency=7): its path in the package. The whole address where its identifier is one of `shared`,
    those that several have: a path at the root is the identifier alone (REVIEW.md SRV-454)."""
    address = url.partition('?')[0]
    return address if address.rpartition('/')[2] in shared else address.removeprefix('pkg:///')


def _constant(kind: str, node: ET.Element, shared: Container[str]) -> str:
    """A node's constant as its line shows it: 0.5, 'amount', or the function graph an instance calls (instanced)."""
    stored = [held for constant in node.iterfind('funcDatas/funcData/constantValue') for held in constant]
    if not stored:
        return _default(kind)
    if kind == 'instance':
        return instanced(stored[0].get('v', ''), shared)
    if stored[0].tag == 'constantValueString':  # a variable's name, but in a const_string
        text = stored[0].get('v', '')
        return repr(text if kind == 'const_string' else without_own_hash(text))
    return ' '.join(held.get('v', '') for held in stored)


def _connected(
    output: str, labels: dict[str, str], fed: dict[str, list[tuple[str, str]]]
) -> tuple[_Nodes, list[_Nodes]]:
    """The nodes and links of a function without the nodes' ids, equal for two functions connected the same way:
    - the nodes met going up from the output, input by input. As an input takes one link, the order they are met in
      tells apart two nodes with the same label;
    - for each node that feeds nothing, the nodes met going up from it that the output doesn't reach, sorted. Two such
      nodes sharing what feeds them look here as two that each have their own, which the number of nodes tells."""

    def met(start: str, places: dict[str, int]) -> _Nodes:
        """The nodes met going up from `start` that `places` lacks, which it is given."""
        before, waiting = len(places), [start]
        while waiting:
            uid = waiting.pop()
            if uid not in places:
                places[uid] = len(places)
                waiting += [source for _, source in fed[uid]]
        return [(labels[uid], [(name, places[source]) for name, source in fed[uid]]) for uid in list(places)[before:]]

    places: dict[str, int] = {}
    reached = met(output, places) if output in labels else []
    feeding = {source for links in fed.values() for _, source in links}
    return reached, sorted(met(uid, dict(places)) for uid in labels if uid not in places and uid not in feeding)


def saved_function(function: ET.Element, shared: Container[str] = ()) -> SavedFunction:
    """The function that the <dynamicValue> `function` holds. `shared` as instanced takes it, the same for two functions
    to compare."""
    labels: dict[str, str] = {}  # each node's kind and constant, by its id
    fed: dict[str, list[tuple[str, str]]] = {}  # each input of a node that is connected, and the node feeding it
    reads: set[str] = set()
    for node in function.iterfind('paramNodes/paramNode'):
        uid, kind = _v(node, 'uid'), _v(node, 'function')
        labels[uid] = ('%s %s' % (kind, _constant(kind, node, shared))).rstrip()
        links = node.iterfind('connections/connection')
        fed[uid] = sorted((_v(link, 'identifier'), _v(link, 'connRef')) for link in links)
        if kind.startswith('get_'):
            reads.update(name.get('v', '') for name in node.iter('constantValueString'))
    output = _v(function, 'rootnode')
    lines = {
        uid: ('output: ' if uid == output else '')
        + labels[uid]
        + ('(%s)' % ', '.join('%s=%s' % (name, labels[source]) for name, source in fed[uid]) if fed[uid] else '')
        for uid in labels
    }
    feeds: dict[str, list[tuple[str, str]]] = {uid: [] for uid in labels}
    for uid in labels:
        for name, source in fed[uid]:
            feeds[source].append((name, lines[uid]))
    texts = [name.get('v', '') for name in function.iterfind('GUIObjects/GUIObject/GUIName')]
    return SavedFunction(
        next((text.removeprefix(_KEPT) for text in texts if text.startswith(_KEPT)), None),
        Counter([*lines.values(), *([] if output in lines else [NO_OUTPUT])]),
        Counter((lines[uid], tuple(sorted(feeds[uid]))) for uid in labels),
        _connected(output, labels, fed),
        tuple(sorted(name for name in reads if name and not is_own_variable(name))),
    )


def changes(old: SavedFunction, new: SavedFunction) -> list[str]:
    """What changed from `old` to `new`, whose texts or nodes differ: how the line naming the function goes on, then the
    lines to list under it, LISTED at most."""
    before, now = old.text, new.text
    same_nodes = replace(old, text=now, inherits=new.inherits) == new
    if before is not None and now is not None and before != now:
        alone = ", its nodes didn't" if same_nodes else ''
        return ['its text changed%s:' % alone, *_cut(changed_lines(before, now))]
    if same_nodes:
        return [
            'it %s the text it was built from, its nodes the same'
            % ('now keeps' if before is None else 'no longer keeps')
        ]
    without = [side for side, text in (('before', before), ('now', now)) if text is None]
    why = 'with no text kept ' + ' or '.join(without) if without else "its text didn't"
    gone, added = old.nodes - new.nodes, new.nodes - old.nodes
    if not gone and not added:
        return ['its nodes changed, %s: the same nodes, connected otherwise' % why]
    listed = {*gone, *added}
    if _links_between_others(old, listed) != _links_between_others(new, listed):
        why += ', and other nodes are connected otherwise'
    return ['its nodes changed, %s:' % why, *_cut([*_counted('-', gone), *_counted('+', added)])]


def _links_between_others(function: SavedFunction, listed: Container[str]) -> _Feeds:
    """function.feeds without the nodes whose lines are `listed`."""
    return Counter(
        (line, tuple(to for to in feeds if to[1] not in listed))
        for line, feeds in function.feeds.elements()
        if line not in listed
    )


def _counted(mark: str, nodes: Counter[str]) -> Iterator[str]:
    for line, times in nodes.items():
        yield mark + line + (' (%d nodes)' % times if times > 1 else '')


def _cut(lines: list[str]) -> list[str]:
    """The first LISTED of `lines`, and how many more there are."""
    more = len(lines) - LISTED
    left_out = ['... %d more lines: describe_graph shows the function as it is now' % more] if more > 0 else []
    return ['    ' + line for line in lines[:LISTED] + left_out]
