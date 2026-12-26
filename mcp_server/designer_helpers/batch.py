"""apply_edits: several edits in one call."""

from .copied_constants import constants_for, refuse_bad_constants
from .core import (
    APIException,
    Json,
    Literal,
    SDGraphObject,
    SDNode,
    SDSBSCompGraph,
    TypedDict,
    _find_node,
    _graph_to_edit,
    _no_such_node,
    _position,
    cast,
    re,
)
from .editor import move_nodes
from .edits import (
    _OUTPUT_DEFINITION,
    _atomic_id,
    _check_output_name,
    _node,
    add_node,
    connect,
    delete_nodes,
    disconnect,
    import_bitmap,
    set_output_tags,
    set_params,
)
from .functions import delete_function
from .graph_inputs import add_input, expose_param
from .layout import (
    _named,
    _node_of,
    _rgba,
    delete_graph_object,
    edit_comment,
    edit_frame,
    match_object,
    new_comment,
    new_frame,
)
from .node_copies import copy_node, refuse_a_copy

# the ops that make a node, which later ops name by the op's ref
_MAKE_A_NODE = ('add', 'bitmap', 'copy')
# the fields of each op kind that name a node: a ref, a node id, or 'graph' where listed in _GRAPH_OK. `nodes` holds a
# list of them. An op may leave out the fields of _OPTIONAL_NODES
_NODE_FIELDS: dict[str, tuple[str, ...]] = {
    'add': (),
    'bitmap': (),
    'copy': ('node',),
    'set': ('node',),
    'connect': ('from', 'to'),
    'disconnect': ('node',),
    'move': ('node',),
    'delete': ('node',),
    'expose': ('node',),
    'add_input': (),
    'delete_function': (),
    'add_frame': ('nodes',),
    'edit_frame': ('nodes',),
    'delete_frame': (),
    'add_comment': ('on',),
    'edit_comment': ('on',),
    'delete_comment': ('on',),
}
_OPTIONAL_NODES = {'nodes', 'on'}
_GRAPH_OK = {'set'}  # the graph's own parameters, as _target allows
Noun = Literal['frame', 'comment']  # what a frame or comment op names: _NAME_FIELDS' first field
# the fields of each op kind that name a frame or a comment, which _check_batch matches against the graph as the call
# found it, before any op runs (layout.match_object)
_NAME_FIELDS: dict[str, tuple[Noun, *tuple[str, ...]]] = {
    'edit_frame': ('frame', 'at'),
    'delete_frame': ('frame', 'at'),
    'edit_comment': ('comment', 'on', 'at'),
    'delete_comment': ('comment', 'on', 'at'),
}
# a frame or comment an op names, its copy's number among the identical ones it is one of, and their count
# (_match_named)
_Named = tuple[SDGraphObject, int, int]
# the fields each op kind can't do without, which _check_batch asks for before any op runs (REVIEW.md HLP-430). Left out:
# those with a refusal of their own, the nodes (_NODE_FIELDS) and a move's position. A set op giving an output node's
# identifier, label or usage needs no params. test_server.py compares this with what the ops below read as op['...']
_NEEDS: dict[str, tuple[str, ...]] = {
    'add': ('definition',),
    'bitmap': ('path',),
    'set': ('params',),
    'connect': ('input',),
    'disconnect': ('input',),
    'expose': ('param',),
    'add_input': ('input_id', 'type'),
    'delete_function': ('function',),
    'add_frame': ('title',),
    'edit_frame': ('frame',),
    'delete_frame': ('frame',),
    'add_comment': ('text',),
    'edit_comment': ('comment',),
    'delete_comment': ('comment',),
}
# the fields an edit op changes: it gives one at least
_CHANGES: dict[str, tuple[str, ...]] = {
    'edit_frame': ('title', 'nodes', 'position', 'size', 'color', 'description'),
    'edit_comment': ('text', 'position'),
}
# every field each op kind takes; another refuses the batch: a typo was ignored and the op reported as applied
# (REVIEW.md HLP-62). test_server.py compares this with what the ops below read, and _NAME_FIELDS
_OP_FIELDS: dict[str, tuple[str, ...]] = {
    'add': ('definition', 'ref', 'position', 'params', 'identifier', 'label', 'usage'),
    'bitmap': ('path', 'ref', 'embed', 'position', 'name'),
    'copy': ('node', 'ref', 'position', 'links', 'constants'),
    'set': ('node', 'params', 'identifier', 'label', 'usage'),
    'connect': ('from', 'to', 'input', 'output'),
    'disconnect': ('node', 'input'),
    'move': ('node', 'position'),
    'delete': ('node',),
    'expose': ('node', 'param', 'input_id', 'label', 'default', 'min', 'max', 'step', 'group'),
    'add_input': ('input_id', 'type', 'label', 'default', 'min', 'max', 'step', 'group'),
    'delete_function': ('function',),
    'add_frame': ('title', 'nodes', 'position', 'size', 'color', 'description'),
    'edit_frame': ('frame', 'at', 'title', 'nodes', 'position', 'size', 'color', 'description'),
    'delete_frame': ('frame', 'at'),
    'add_comment': ('text', 'on', 'position'),
    'edit_comment': ('comment', 'on', 'at', 'text', 'position'),
    'delete_comment': ('comment', 'on', 'at'),
}
# An apply_edits op as the description of its ops documents it (OPS, server_tools/edits.py): every field an op may
# have, with its type. The ops arrive as parsed JSON, so these are the types the agent was told to send, not checked ones:
# - _check_batch checks the fields' names, those an op needs, the nodes, the refs, the positions, an output's tags, and
#   a frame's or a comment's fields and name before any op runs.
# - A value of another type is converted when its op runs, and fails if it can't be: a node id, a position's numbers,
#   a parameter's value (_make_value).
# - A graph input's label, min, max, step and group are set as SDValues built from them: a bool as a bool, a
#   number as an int on an int input and as a float on any other, anything else as text (_set_annotation; REVIEW.md
#   HLP-183). An empty, zero, false or null label takes the default made from the input id (_new_input; REVIEW.md
#   HLP-185).
# The functional form, since one key ('from') is a Python keyword.
EditOp = TypedDict(
    'EditOp',
    {
        'op': str,
        'definition': str,
        'ref': str,
        'position': list[float],
        'params': dict[str, Json],
        'identifier': str,
        'label': str,
        'usage': str,
        'path': str,
        'embed': str,
        'name': str,
        'node': str,
        'links': bool,
        'constants': dict[str, Json],
        'from': str,
        'to': str,
        'input': str,
        'output': str,
        'param': str,
        'input_id': str,
        'type': str,
        'default': Json,
        'min': float,
        'max': float,
        'step': float,
        'group': str,
        'function': str,
        'title': str,
        'nodes': list[str],
        'size': list[float],
        'color': list[float],
        'description': str,
        'frame': str,
        'at': list[float],
        'text': str,
        'comment': str,
        'on': str,
    },
    total=False,
)


def _check_output_fields(i: int, kind: str, op: dict[str, Json], is_output: bool) -> None:
    """An op's identifier, label and usage: on an output node, and values Designer would otherwise rewrite or take
    as they are."""
    given = [field for field in ('identifier', 'label', 'usage') if op.get(field) is not None]
    if not given:
        return
    problem = None
    identifier, label, usage = op.get('identifier'), op.get('label'), op.get('usage')
    if not is_output:
        problem = '%s: only an output node has these' % ', '.join(given)
    elif kind == 'set' and op.get('params') is not None:
        problem = 'give params or %s, not both' % ', '.join(given)
    elif identifier is not None and not (isinstance(identifier, str) and re.fullmatch(r'[A-Za-z0-9_-]+', identifier)):
        problem = 'identifier %r: only letters, digits, _ and -, since it becomes a file name' % (identifier,)
    elif label is not None and not isinstance(label, str):
        problem = 'label must be text, not %r' % (label,)
    elif usage is not None and not (isinstance(usage, str) and re.fullmatch(r'\$?[A-Za-z0-9_]+', usage)):
        problem = "usage %r: one name, such as 'baseColor' or 'normal'" % (usage,)
    if problem:
        raise RuntimeError('op %d (%s): %s; nothing was applied' % (i, kind, problem))


def _check_object_fields(i: int, kind: str, op: dict[str, Json]) -> None:
    """A frame or comment op's own fields: where it goes, and at least one to change on an edit; text where text goes; a
    list of nodes; positions, sizes and colours as numbers."""
    changes, nodes = _CHANGES.get(kind, ()), op.get('nodes')
    not_text = next(
        (
            f
            for f in ('title', 'text', 'description', 'frame', 'comment')
            if not isinstance(op.get(f), (str, type(None)))
        ),
        None,
    )
    problem = None
    if not_text:
        problem = '%s must be text, not %r' % (not_text, op[not_text])
    elif kind == 'add_frame' and nodes is None and (op.get('position') is None or op.get('size') is None):
        problem = 'needs "nodes", or both "position" and "size"'
    elif kind == 'add_comment' and op.get('on') is None and op.get('position') is None:
        problem = 'a free comment needs "position"'
    elif changes and all(op.get(f) is None for f in changes):
        problem = 'changes nothing: give %s or %s' % (', '.join(changes[:-1]), changes[-1])
    elif nodes is not None and not (isinstance(nodes, list) and nodes):
        problem = 'nodes must be a list of nodes, not %r' % (nodes,)
    else:
        try:
            for field in ('position', 'size', 'at'):
                if op.get(field) is not None:
                    xy = _position(op[field], field)
                    # Designer keeps whole units of a size: below 1, a side is 0, a frame of no area (REVIEW.md
                    # HLP-381, HLP-383)
                    if field == 'size' and min(xy) < 1:
                        raise RuntimeError('size must be at least 1, not %r' % (op[field],))
            if op.get('color') is not None:
                _rgba(op['color'])
        except RuntimeError as e:
            problem = str(e)
    if problem:
        raise RuntimeError('op %d (%s): %s; nothing was applied' % (i, kind, problem))


def _check_copy(i: int, op: dict[str, Json], node: SDNode | None, added: str, exposed: bool) -> None:
    """A copy op's own fields: `links`; its node, one a copy is made of; and `constants`, which its functions read. `node`
    and `added` are as refuse_a_copy takes them. `exposed` is whether an earlier op of the call exposes a parameter of
    the node, which gives it a function: its copy then checks what its functions read as it starts, and so does the copy
    of a node that a copy op of the call makes."""
    links, constants = op.get('links'), op.get('constants')
    try:
        if links is not None and not isinstance(links, bool):
            raise RuntimeError('links must be true or false, not %r' % (links,))
        refuse_a_copy(str(op.get('node')), node, added)
        if constants is not None:
            refuse_bad_constants(constants)
        if constants and not exposed and (node is not None or added):
            constants_for(str(op.get('node')), node, cast(dict[str, Json], constants))
    except RuntimeError as e:
        raise RuntimeError('op %d (copy): %s; nothing was applied' % (i, e)) from e


def _match_named(
    g: SDSBSCompGraph,
    objects: list[SDGraphObject],
    i: int,
    kind: str,
    op: dict[str, Json],
    deleted: dict[str, int],
    taken: dict[str, int],
) -> _Named:
    """The frame or comment op i names, among g's as the call found them (layout.match_object), then the number of its
    copy and how many identical ones it is one of, as the call found them. One of several identical ones is the first
    no earlier op of the call took, and is marked taken in `taken`, by its op (REVIEW.md HLP-374). Its copy is numbered
    from 1 in the order describe_graph lists them (the user, 2026-12-11). Refused when earlier ops took every one, when
    an earlier op deletes the one named, or the node a comment goes with. A delete op's is then marked in `deleted`.
    Both mark a frame or comment under its id()."""
    noun, at, on = _NAME_FIELDS[kind][0], op.get('at'), op.get('on')
    # _check_object_fields refused a name that isn't text (REVIEW.md HLP-385). on is a node id, as text or as a JSON
    # number, which _check_batch's node loop found as text (HLP-377)
    name = cast(str, op.get(noun))
    try:
        found = match_object(
            g, objects, noun, name, None if on is None else str(on), None if at is None else _position(at, 'at')
        )
    except RuntimeError as e:
        raise RuntimeError('op %d (%s): %s; nothing was applied' % (i, kind, e)) from e

    def key(o: SDGraphObject) -> str:
        return 'object:%d' % id(o)  # the wrapper, kept in `objects` while the batch is checked

    if len(found) > 1:
        # in the order describe_graph lists them, as `objects` holds them
        copy = next((k for k, o in enumerate(found) if key(o) not in taken), None)
        if copy is None:
            raise RuntimeError(
                'op %d (%s): all %d copies of %s are taken by earlier ops of the call: ops %s; nothing was applied'
                % (i, kind, len(found), _named(found[0]), ', '.join(str(taken[key(o)]) for o in found))
            )
        match = found[copy]
        taken[key(match)] = i
    else:
        copy, match = 0, found[0]
        if key(match) in deleted:
            raise RuntimeError(
                'op %d (%s): %s was deleted by op %d; nothing was applied'
                % (i, kind, _named(match), deleted[key(match)])
            )
    node = _node_of(match)
    if node is not None and node.getIdentifier() in deleted:
        raise RuntimeError(
            'op %d (%s): %s went with its node, deleted by op %d; nothing was applied'
            % (i, kind, _named(match), deleted[node.getIdentifier()])
        )
    if kind.startswith('delete_'):
        deleted[key(match)] = i
    return match, copy + 1, len(found)


def _check_batch(g: SDSBSCompGraph, ops: list[dict[str, Json]]) -> dict[int, _Named]:
    """Refuse the batch before any op runs when an op's kind or a field is unknown, a field it needs is missing
    (_NEEDS), a ref isn't text, or a node it names is neither a ref defined by an earlier op that makes a node, 'graph'
    (set only), nor a node of g; a node an earlier delete op removes counts as gone; or no copy is made of a copy op's
    node (_check_copy); or an output's fields are wrong (_check_output_fields); or a frame's or comment's fields are
    (_check_object_fields). Matches the frame or comment each op names against g as the call found it (_match_named):
    one matched, or one of several identical ones, or the batch is refused, as it is for one an earlier op deletes, a
    comment going with its node too. Returns them, by the op naming them, each with its copy's number and the count of
    identical ones it is one of."""
    refs: dict[str, str] = {}  # ref -> what it stands for while checking ('ref:<name>', unique)
    deleted: dict[str, int] = {}  # node id, 'ref:<name>' or 'object:<id()>' (_match_named) -> the op that deletes it
    taken: dict[str, int] = {}  # 'object:<id()>' of one of identical frames or comments -> the op that took it
    exposed: set[str] = set()  # the nodes, as in `deleted`, that an expose op gives a function
    added: dict[str, str] = {}  # those of refs' values that an add op makes -> its definition (_atomic_id)
    objects: list[SDGraphObject] | None = None  # g's frames, comments and pins, read once, as the call found them
    named: dict[int, _Named] = {}  # op -> the frame or comment it names, which copy, of how many identical
    for i, op in enumerate(ops):
        kind = op.get('op') if isinstance(op, dict) else None
        if not isinstance(kind, str) or kind not in _NODE_FIELDS:
            raise RuntimeError('op %d: unknown op %r (%s); nothing was applied' % (i, kind, ', '.join(_NODE_FIELDS)))
        for field in op:
            if field != 'op' and field not in _OP_FIELDS[kind]:
                raise RuntimeError(
                    'op %d (%s): unknown field %r (this op takes: %s); nothing was applied'
                    % (i, kind, field, ', '.join(_OP_FIELDS[kind]))
                )
        tagged = any(op.get(field) is not None for field in ('identifier', 'label', 'usage'))
        missing = ['"%s"' % field for field in _NEEDS.get(kind, ()) if op.get(field) is None]
        if missing and not (kind == 'set' and tagged):
            raise RuntimeError('op %d (%s): needs %s; nothing was applied' % (i, kind, ' and '.join(missing)))
        if kind.endswith(('_frame', '_comment')):
            _check_object_fields(i, kind, op)
        for field in _NODE_FIELDS[kind]:
            given = op.get(field)
            if field in _OPTIONAL_NODES and given is None:
                continue
            for value in cast(list[Json], given) if field == 'nodes' else [given]:
                if kind in _GRAPH_OK and value == 'graph':
                    continue
                found = None
                if isinstance(value, str) and value in refs:
                    key = refs[value]
                elif value not in (None, '') and (found := _find_node(g, str(value))) is not None:
                    key = str(value)
                else:
                    raise RuntimeError('op %d (%s): %s; nothing was applied' % (i, kind, _no_such_node(g, value)))
                if key in deleted:
                    raise RuntimeError(
                        'op %d (%s): node %r was deleted by op %d; nothing was applied' % (i, kind, value, deleted[key])
                    )
                if kind == 'delete':
                    deleted[key] = i
                elif kind == 'copy':
                    _check_copy(i, op, found, added.get(key, ''), key in exposed)
                elif kind == 'expose':
                    exposed.add(key)
        if kind in _NAME_FIELDS:
            if objects is None:
                objects = list(g.getGraphObjects())
            named[i] = _match_named(g, objects, i, kind, op, deleted, taken)
        if kind == 'move' or (kind in _MAKE_A_NODE and op.get('position') is not None):
            try:
                _position(op.get('position'))
            except RuntimeError as e:
                raise RuntimeError('op %d (%s): %s; nothing was applied' % (i, kind, e)) from e
        if kind == 'set' and tagged:
            target = op.get('node')
            if isinstance(target, str) and target in refs:
                is_output = added.get(refs[target]) == _OUTPUT_DEFINITION
            elif target == 'graph':
                is_output = False
            else:
                found = _find_node(g, str(target))
                definition = found.getDefinition() if found is not None else None
                is_output = definition is not None and definition.getId() == _OUTPUT_DEFINITION
            _check_output_fields(i, kind, op, is_output)
        elif kind == 'add':
            _check_output_fields(i, kind, op, _atomic_id(str(op.get('definition'))) == _OUTPUT_DEFINITION)
        ref = op.get('ref')
        if kind in _MAKE_A_NODE and ref not in (None, ''):
            if not isinstance(ref, str):
                raise RuntimeError('op %d (%s): ref must be a string, not %r; nothing was applied' % (i, kind, ref))
            if ref == 'graph':  # it names the graph in a set op; the run would read it as the node
                raise RuntimeError("op %d (%s): ref 'graph' is reserved; nothing was applied" % (i, kind))
            refs[ref] = 'ref:%s:%d' % (ref, i)  # a ref reused later names the newer node
            if kind == 'add':
                added[refs[ref]] = _atomic_id(str(op.get('definition')))
    return named


def apply_edits(identifier: str | SDSBSCompGraph | None, ops: list[dict[str, Json]]) -> None:
    """Run a list of edit operations in order. 'ref' names a node added earlier in the batch;
    node fields accept a ref, a node id, or 'graph' (set only). Every node, frame and comment the batch names is
    checked before any op runs (_check_batch); after that, stops at the first failing op."""
    g = _graph_to_edit(identifier)
    named = _check_batch(g, ops)  # the frame or comment each op names, matched before any op runs
    gid = g  # the object, so every op edits this graph even if another has the same name
    refs: dict[str, str] = {}
    made: list[str] = []  # every node an op of _MAKE_A_NODE made, with its ref if any (REVIEW.md HLP-49)

    def node(value: str) -> str:
        return refs.get(value, value)

    def nodes(values: list[str] | None) -> list[str] | None:
        return [node(v) for v in values] if values else None

    def note(new_id: str, ref: str | None) -> None:
        made.append(new_id + (' (ref %r)' % ref if ref else ''))
        if ref:
            refs[ref] = new_id
            print('  ref %r = %s' % (ref, new_id))

    # the cast: EditOp gives the ops' documented types, which _check_batch checked in part (EditOp's comment)
    for i, op in enumerate(cast(list[EditOp], ops)):
        kind = op.get('op')
        nodes_before = g.getNodes().getSize()
        try:
            if kind == 'add':
                tags = (op.get('identifier'), op.get('label'), op.get('usage'))
                if tags[0] is not None:
                    _check_output_name(g, None, tags[0])  # before the node exists, so a refusal leaves none
                new_id = add_node(gid, op['definition'], op.get('position'), op.get('params'))
                note(new_id, op.get('ref'))
                if any(tag is not None for tag in tags):
                    set_output_tags(g, _node(g, new_id), *tags)
            elif kind == 'bitmap':
                new_id = import_bitmap(gid, op['path'], op.get('embed', 'link'), op.get('position'), op.get('name'))
                note(new_id, op.get('ref'))
            elif kind == 'copy':
                links = op.get('links') is not False
                new_id = copy_node(g, node(op['node']), op.get('position'), links, op.get('constants'))
                note(new_id, op.get('ref'))
            elif kind == 'set':
                tags = (op.get('identifier'), op.get('label'), op.get('usage'))
                if any(tag is not None for tag in tags):
                    target = str(node(op['node']))
                    added_here = {m.split()[0] for m in made}  # nothing can be using an output this batch made
                    set_output_tags(g, _node(g, target), *tags, warn_rename=target not in added_here)
                else:
                    set_params(gid, node(op['node']), op['params'])
            elif kind == 'connect':
                connect(gid, node(op['from']), node(op['to']), op['input'], op.get('output'))
            elif kind == 'disconnect':
                disconnect(gid, node(op['node']), op['input'])
            elif kind == 'move':
                move_nodes(gid, {node(op['node']): op['position']})
            elif kind == 'delete':
                gone = str(node(op['node']))
                delete_nodes(gid, [gone])
                made[:] = [m for m in made if m.split()[0] != gone]  # no longer added (REVIEW.md HLP-52)
            elif kind == 'expose':
                expose_param(
                    gid,
                    node(op['node']),
                    op['param'],
                    op.get('input_id'),
                    op.get('label'),
                    op.get('default'),
                    op.get('min'),
                    op.get('max'),
                    op.get('step'),
                    op.get('group'),
                )
            elif kind == 'add_input':
                add_input(
                    gid,
                    op['input_id'],
                    op['type'],
                    op.get('label'),
                    op.get('default'),
                    op.get('min'),
                    op.get('max'),
                    op.get('step'),
                    op.get('group'),
                )
            elif kind == 'delete_function':
                delete_function(gid, op['function'])
            elif kind == 'add_frame':
                new_frame(
                    g,
                    title=op['title'],
                    nodes=nodes(op.get('nodes')),
                    position=op.get('position'),
                    size=op.get('size'),
                    color=op.get('color'),
                    description=op.get('description'),
                )
            elif kind == 'edit_frame':
                edit_frame(
                    g,
                    *named[i],
                    title=op.get('title'),
                    nodes=nodes(op.get('nodes')),
                    position=op.get('position'),
                    size=op.get('size'),
                    color=op.get('color'),
                    description=op.get('description'),
                )
            elif kind == 'delete_frame':
                delete_graph_object(g, *named[i])
            elif kind == 'add_comment':
                on = op.get('on')
                new_comment(g, op['text'], node(on) if on is not None else None, op.get('position'))
            elif kind == 'edit_comment':
                edit_comment(*named[i], op.get('text'), op.get('position'))
            elif kind == 'delete_comment':
                delete_graph_object(g, *named[i])
            else:  # _check_batch refused it already; kept so every path through the loop is defined
                raise RuntimeError('unknown op %r (%s)' % (kind, ', '.join(_NODE_FIELDS)))
        except (Exception, APIException) as e:
            # What stays applied, said on a line of its own: the server adds it to the error unless the call's rollback
            # took it back (server_tools/core.py, _failure). With nothing applied, nothing is said, so nothing points to
            # undo_edits, which would take back the step before the batch
            kept: list[str] = []
            if i:  # with the nodes already added, so a retry needn't add them again (SRV-35, HLP-49)
                kept.append('ops 0-%d were applied' % (i - 1) + (' (added: %s)' % ', '.join(made) if made else ''))
            # an add can fail after creating its node (in setting its params), and so can a copy: say so only then
            if kind in _MAKE_A_NODE and g.getNodes().getSize() > nodes_before:
                kept.append('its node was added before the failure')
            if kept:
                print('KEPT=%s; undo_edits takes back the whole batch' % ', '.join(kept))
            raise RuntimeError('op %d (%s) failed: %s' % (i, kind, e)) from e
    print('applied %d op(s); refs: %s' % (len(ops), refs))
