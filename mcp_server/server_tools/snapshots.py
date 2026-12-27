"""Snapshots and diffs: snapshot_graph, list_snapshots, diff_graph, and the .sbs model they read."""

import contextlib
import hashlib
import json
import os
import re
import shutil
import tempfile
import time
import uuid
import xml.etree.ElementTree as ET
from collections import Counter
from collections.abc import Callable, Container, Iterator, Mapping, Sequence
from dataclasses import replace
from typing import Annotated, NamedTuple, TypedDict, cast

from function_diff import SavedFunction, changes, instanced, saved_function
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from project_constants import Json

from .core import Graph, _bridge, _checked, _helpers_call, _tool
from .discovery import _graphs_in

SNAPSHOT_DIR = os.environ.get('SD_SNAPSHOT_DIR') or os.path.join(os.path.expanduser('~'), '.sd_mcp', 'snapshots')


def _safe_name(text: str) -> str:
    return re.sub(r'[^A-Za-z0-9_.-]+', '_', text).strip('_') or 'snapshot'


def _copy_package(graph: str | None, path: str) -> dict[str, str]:
    text = _bridge(_helpers_call('save_package_copy(%r, %r)' % (graph, path)), timeout=120)
    found: dict[str, str] = dict(re.findall(r'^(COPY|PACKAGE|PACKAGE_UID|GRAPH|ADDRESS)=(.*)$', text, re.M))
    if 'COPY' not in found or not os.path.exists(path):
        raise ToolError(text.strip().splitlines()[-1] if text.strip() else 'could not copy package')
    return found


@_tool(read_only=False, destructive=False, idempotent=False, open_world=False)
def snapshot_graph(
    graph: Graph = None,
    label: Annotated[
        str | None, Field(description="A label for the snapshot, which diff_graph's against takes.")
    ] = None,
) -> str:
    """Save a snapshot of a graph's package (a full .sbs copy) before risky work. It doesn't
    change the open package, its file or its saved state. Compare later with diff_graph;
    open_package opens the snapshot .sbs, to recover anything. Bitmaps aren't copied: the
    snapshot points to the files the package uses (its .resources folder, linked images). Snapshots live in
    ~/.sd_mcp/snapshots/<graph>/ (override with SD_SNAPSHOT_DIR), each with a note of the graph and the
    package it came from, which tells graphs of one name apart. A snapshot of an unsaved package
    also gets a UID of its own, so opened to recover it is a package of its own wherever it is saved;
    a saved package's snapshot is Designer's exact copy. A package using a graph of a never-saved package
    is refused, as in save_package."""
    # Designer writes resource paths (bitmaps) relative to the copy, so it is saved where it
    # stays: moved afterwards, those paths would point nowhere
    gid = _checked(_bridge(_helpers_call('print("GRAPH=" + find_graph(%r).getIdentifier())' % graph), timeout=60))
    gid = cast(re.Match[str], re.search(r'^GRAPH=(.*)$', gid, re.M)).group(1)  # printed, or _checked raised
    path = _new_snapshot_path(gid, label)
    with _whole_or_none(path):
        info = _copy_package(graph, path)
        if not info.get('PACKAGE'):  # unsaved: the notes tell it apart by UID only
            _fresh_uid(path)
        _note_package(path, info['ADDRESS'], info.get('PACKAGE'), info.get('PACKAGE_UID'))
    return 'snapshot of %s saved: %s' % (info['GRAPH'], path)


@contextlib.contextmanager
def _whole_or_none(snapshot: str) -> Iterator[None]:
    """Around writing a snapshot and its note: if any step fails (a full disk), remove what was written,
    so no snapshot is left half written or without its note, which would count for every package
    (REVIEW.md SRV-43)."""
    try:
        yield
    except BaseException:
        for leftover in (snapshot, snapshot + '.json'):
            with contextlib.suppress(OSError):
                os.remove(leftover)
        raise


# a package's own <fileUID>: a real {uuid} (each dependency's is "0"), before <dependencies>
_OWN_UID = re.compile(rb'<fileUID v="(\{[0-9a-fA-F-]{36}\})"\s*/>')


def _fresh_uid(snapshot: str) -> None:
    """Give a snapshot .sbs of an unsaved package a UID of its own (REVIEW.md SRV-42). Designer's copy
    keeps the package's (measured), and the notes tell unsaved packages apart by UID only, so such a
    snapshot opened to recover and saved anywhere looked like its unsaved original saved for the first
    time. A saved package's snapshots are told apart by file and stay exact copies. Only the UID's bytes
    change (same length; nothing else reformatted); a file without its own UID where expected is left
    alone. Designer loads it with the new UID, and a package using the original's graphs refers to it by
    file name, not UID (both measured); the note keeps the package's UID."""
    with open(snapshot, 'rb') as f:
        data = f.read()
    m = _OWN_UID.search(data)
    deps = data.find(b'<dependencies')
    if m is None or (deps != -1 and m.start() > deps):
        return
    stat = os.stat(snapshot)
    with open(snapshot, 'wb') as f:
        f.write(data[: m.start(1)] + ('{%s}' % uuid.uuid4()).encode() + data[m.end(1) :])
    # the file's date stays: re-stamping doesn't change its place among the snapshots
    os.utime(snapshot, ns=(stat.st_atime_ns, stat.st_mtime_ns))


class _Note(TypedDict, total=False):
    """A snapshot's note (<snapshot>.json): the address of the graph it was taken for, the package's file ('' for an
    unsaved package) and UID ('' when not given), and the snapshot's size and modification time as written.
    _note_package writes all five. The readers allow any of them to be missing, as older notes lack the address, and
    some the size and time."""

    graph: str
    package: str
    uid: str
    size: int
    mtime_ns: int


def _note_package(snapshot: str, address: str, file_path: str | None, uid: str | None = None) -> None:
    """Next to a snapshot, the address of the graph it was taken for and the package it came from: its file (when
    saved) and its UID (what tells two unsaved packages apart). The snapshot's folder says neither: it is named by the
    graph's identifier, which two graphs of a package can share, and every new graph is "New_Graph" (REVIEW.md SRV-34,
    SRV-440)."""
    st = os.stat(snapshot)  # as written: a snapshot saved over since no longer matches (REVIEW.md SRV-47)
    with open(snapshot + '.json', 'w', encoding='utf-8') as f:
        note: _Note = {
            'graph': address,
            'package': os.path.abspath(file_path) if file_path else '',
            'uid': uid or '',
            'size': st.st_size,
            'mtime_ns': st.st_mtime_ns,
        }
        json.dump(note, f)


def _read_note(snapshot: str) -> _Note:
    """A snapshot's note (<snapshot>.json), its fields as they read, unchecked. OSError when it can't be read, ValueError
    when it isn't JSON or isn't a JSON object (REVIEW.md SRV-173), so that the readers take it as no note."""
    with open(snapshot + '.json', encoding='utf-8') as f:
        note: Json = json.load(f)
    if not isinstance(note, dict):
        raise ValueError('a note holding no JSON object')
    return cast(_Note, note)  # its fields as written by _note_package: unchecked


def _changed_since(snapshot: str) -> bool:
    """Whether a snapshot's file changed after it was written (opened in Designer and saved in place):
    then it holds the user's edits, not the state it recorded (REVIEW.md SRV-47). A note without the size
    and time (taken before they were kept) can't tell: not changed."""
    try:
        note = _read_note(snapshot)
        st = os.stat(snapshot)
    except (OSError, ValueError):
        return False
    if 'size' not in note or 'mtime_ns' not in note:
        return False
    return bool(note['size'] != st.st_size or note['mtime_ns'] != st.st_mtime_ns)


def _from_package(snapshot: str, file_path: str | None, uid: str | None) -> bool:
    """Whether a snapshot came from this package, from its note (the file and UID the package had then):
    a note naming a file counts only for that file; a note without one (an unsaved package) counts for
    a package with its UID, saved since or not. A snapshot of an unsaved package opened to recover has a
    UID of its own (_fresh_uid, SRV-42), wherever it is saved later; one taken before that kept the package's, so a
    package whose file is in the snapshot folder is still excluded (SRV-38, SRV-40). The UID is the file's <fileUID>, kept by saving and shared by
    a copy of the file loaded again (measured; SRV-36). No note (taken before notes were kept): any
    package. Every case: tests/unit/test_snapshots.py, _NOTE_CASES."""
    try:
        note = _read_note(snapshot)
    except (OSError, ValueError):
        return True
    noted = note.get('package') or ''
    if noted:
        return bool(file_path) and noted == os.path.abspath(cast(str, file_path))
    recovered = bool(file_path) and os.path.abspath(cast(str, file_path)).startswith(
        os.path.join(os.path.abspath(SNAPSHOT_DIR), '')
    )
    return bool(uid) and note.get('uid') == uid and not recovered


_SNAPSHOT_NAME = re.compile(r'^\d{8}-\d{6}(?:_\d+)?(?:-(.*))?\.sbs$')


def _folder_name(graph: str) -> str:
    """The name of the folder that keeps a graph's snapshots, from its address or its identifier, the address's end."""
    return _safe_name(graph.rpartition('/')[2])


def _new_snapshot_path(graph: str, label: str | None = None) -> str:
    """<SNAPSHOT_DIR>/<graph's identifier>/<YYYYmmdd-HHMMSS>[_n][-label].sbs, never overwriting one taken in
    the same second."""
    folder = os.path.join(SNAPSHOT_DIR, _folder_name(graph))
    os.makedirs(folder, exist_ok=True)
    stamp, tail = time.strftime('%Y%m%d-%H%M%S'), ('-' + _safe_name(label) if label else '') + '.sbs'
    path, n = os.path.join(folder, stamp + tail), 1
    while os.path.exists(path):
        n += 1
        path = os.path.join(folder, '%s_%d%s' % (stamp, n, tail))
    return path


def _others(graph: str, package: tuple[str | None, str | None]) -> str:
    """For a refusal: whether this graph has snapshots from other packages (another file, a Save As
    since, a copy), which diff_graph takes by path (REVIEW.md SRV-39)."""
    every = _snapshots(graph)
    saved_over = [p for p in every if _from_package(p, *package) and _changed_since(p)]  # its own (SRV-50)
    others = len(every) - len(_snapshots(graph, package)) - len(saved_over)  # not its own (SRV-41)
    parts = (['%d from other packages, e.g. before a Save As' % others] if others else []) + (
        ["%d of this package's own, saved over since taken" % len(saved_over)] if saved_over else []
    )
    return ' (%s: list_snapshots shows them; diff against one by its path)' % '; '.join(parts) if parts else ''


def _snapshots(graph: str, package: tuple[str | None, str | None] | None = None) -> list[str]:
    """The snapshots of the graphs with this graph's identifier, oldest first; with package (file path, UID), that
    package's only, leaving out one saved over since it was taken (REVIEW.md SRV-47: it is no longer a snapshot of
    it)."""
    folder = os.path.join(SNAPSHOT_DIR, _folder_name(graph))
    if not os.path.isdir(folder):
        return []
    # oldest first by when the content was written: names alone misorder two snapshots taken in
    # the same second (set_link_display's live graph and its copy2 of the older saved file)
    paths = [os.path.join(folder, f) for f in os.listdir(folder) if f.endswith('.sbs')]
    if package is not None:
        paths = [p for p in paths if _from_package(p, *package) and not _changed_since(p)]

    def written(path: str) -> tuple[int, str]:
        return os.stat(path).st_mtime_ns, path

    return sorted(paths, key=written)


def _noted_graph(snapshot: str) -> str:
    """The address of the graph a snapshot was taken for, or '' when its note doesn't say (an older one, or none)."""
    try:
        return _read_note(snapshot).get('graph') or ''
    except (OSError, ValueError):
        return ''


def _newest(snapshots: list[str], address: str) -> str:
    """The newest of a package's `snapshots`, given oldest first, taken for the graph at this address. When none was,
    the newest of them all: an older note names no graph, and a graph moved to another folder has another address."""
    return next((path for path in reversed(snapshots) if _noted_graph(path) == address), snapshots[-1])


@_tool(read_only=True, destructive=False, idempotent=True, open_world=False)
def list_snapshots(
    graph: Annotated[
        str | None,
        Field(description='Graph identifier, or an address, for every graph of that name (default: all graphs).'),
    ] = None,
) -> str:
    """List saved snapshots, newest last (by when their content was written; set_link_display's
    copy of the saved file counts from when that file was saved), each with the graph it was taken for and the package
    it came from. A snapshot opened in Designer and saved in place since is marked as changed (one whose note records
    its size and time: taken by this version); diff_graph's
    'latest' and labels skip it (diff against it by its path)."""
    graphs = (
        [_folder_name(graph)] if graph else (sorted(os.listdir(SNAPSHOT_DIR)) if os.path.isdir(SNAPSHOT_DIR) else [])
    )
    lines: list[str] = []
    for gid in graphs:
        for path in _snapshots(gid):
            taken_for = gid
            try:
                note = _read_note(path)
                taken_for = note.get('graph') or gid
                # unsaved packages told apart by their UID (REVIEW.md SRV-37)
                package = note.get('package') or '(an unsaved package, UID %s)' % (note.get('uid') or '?')
            except (OSError, ValueError):
                package = '(package not noted)'
            changed = (
                "  (changed since it was taken: opened and saved in place; not used for 'latest' or labels)"
                if _changed_since(path)
                else ''
            )
            lines.append('%s  %s  from %s%s' % (taken_for, path, package, changed))
    return '\n'.join(lines) if lines else 'No snapshots%s.' % (' for ' + graph if graph else '')


def _found(el: ET.Element, path: str) -> ET.Element:
    """el.find(path), typed as found: for an element the .sbs format always has, or one checked
    just before. A missing one still fails as it did, on the attribute access that follows."""
    return cast(ET.Element, el.find(path))


def _v(el: ET.Element, path: str) -> str:
    """el.find(path).get('v') for such an element (the format always gives it a v)."""
    return cast(str, _found(el, path).get('v'))


def _xml_graph(root: ET.Element, address: str, where: str) -> ET.Element:
    """The <graph> element at this address in a parsed .sbs, which a message calls `where`. No other graph of its
    identifier will do: nothing tells that it is the one meant (REVIEW.md SRV-440)."""
    found = dict(_graphs_in(root)).get(address.removeprefix('pkg:///'))
    if found is None:
        raise ToolError('graph %r not found in %s' % (address, where))
    return found


def _address_then(then: str, now: str, address: str) -> str:
    """The address in `then`, an earlier .sbs of the package, of the graph at `address` in `now`, a copy of the open
    package. It is the same one, unless the graph was moved to another folder since: then it is that of the only graph
    of its identifier in `then` that is at its address no more. With none, it is `address` still, which _xml_graph
    refuses. Refused when several are."""
    name = address.rpartition('/')[2]

    def namesakes(sbs: str) -> set[str]:
        paths = (path for path, _ in _graphs_in(ET.parse(sbs).getroot()))
        return {'pkg:///' + path for path in paths if path.rpartition('/')[2] == name}

    before = namesakes(then)
    if address in before:
        return address
    moved = sorted(before - namesakes(now))
    if len(moved) > 1:
        raise ToolError(
            '%s has no graph at %s, but several of its name that are no longer at their addresses in the open package: '
            '%s. Nothing tells which one it was' % (then, address, ', '.join(moved))
        )
    return moved[0] if moved else address


# How a .sbs stores a size parameter's inheritance (<relativeTo>). The file's numbers differ from
# the sd API's SDPropertyInheritanceMethod (input 0, parent 1, absolute 2); measured in Designer 16
# and re-checked by the self-test ("designer facts"). A default isn't stored at all: relative to
# parent for a graph; for a node, its own (relative to input on a blur, relative to parent on an instance with no input).
_RELATIVE_TO: dict[str | None, str] = {'0': 'absolute', '1': 'relative to parent', '2': 'relative to input'}


_Value = str | SavedFunction  # a parameter's


class _NodeModel(TypedDict):
    kind: str
    params: dict[str, _Value]
    links: set[tuple[str, str]]  # (input, source node[.output])
    display: dict[tuple[str, str], str]  # link -> 'portal' or 'wire'
    pos: str | None


class _GraphModel(TypedDict):
    """One graph, and the function graphs of its package. Inputs, presets and function graphs hold their values by name:
    an input's settings, the value a preset gives each input, and a function graph's inputs, output and function."""

    nodes: dict[str, _NodeModel]
    inputs: dict[str, dict[str, str]]
    presets: dict[str, dict[str, str]]
    size: dict[str, _Value]
    functions: dict[str, dict[str, _Value]]


# The $ parameters, as the file names them. Their value means something else at another inheritance (REVIEW.md SRV-69)
_DOLLAR_PARAMETERS = {'outputsize', 'format', 'pixelsize', 'pixelratio', 'tiling', 'randomseed'}


def _inheriting(value: _Value, rel: ET.Element | None) -> _Value:
    """`value`, followed by how its parameter inherits, from its <relativeTo>."""
    to = rel.get('v') if rel is not None else '?'
    how = _RELATIVE_TO.get(to, 'relativeTo %s' % to)
    return replace(value, inherits=' (%s)' % how) if isinstance(value, SavedFunction) else '%s (%s)' % (value, how)


def _node_params(impl: ET.Element, value_of: Callable[[ET.Element], _Value]) -> dict[str, _Value]:
    """A node's parameters by a key of their own: same-named ones of a gradient's or curve's keys, or of an FX-Map's
    inner nodes, mustn't overwrite each other. A key is 'name', 'array[index] name' or 'paramset <uid> name', the uid
    being what describe_graph prints for the inner node. A $ parameter's name has its $, as the other tools give it,
    also on an instance whose graph has an input of that name: Designer holds one value for the two, the $ parameter's.
    Probes, not a check, measured it with int inputs, and with a float `tiling`, a float `randomseed` and a float2
    `pixelratio`. Those three read as the $ parameter's value, and refused a value of their own type. The randomseed of
    an FX-Map's inner node has none. Arrays also give their number of cells, an FX-Map a digest of its wiring."""
    params: dict[str, _Value] = {}

    def read(element: ET.Element, prefix: str) -> None:
        for prm in element.findall('parameters/parameter'):
            name, value, rel = _v(prm, 'name'), value_of(prm), prm.find('relativeTo')
            if name in _DOLLAR_PARAMETERS and rel is not None:
                value = _inheriting(value, rel)
            params[prefix + ('$' if name in _DOLLAR_PARAMETERS and not prefix else '') + name] = value
        for array in element.findall('paramsArrays/paramsArray'):
            name = prefix + _v(array, 'name')
            cells = array.findall('paramsArrayCells/paramsArrayCell')
            params[name + ' cells'] = str(len(cells))
            for index, cell in enumerate(cells):
                read(cell, '%s[%d] ' % (name, index))

    for implementation in impl:
        read(implementation, '')
    for graph in impl.iter('paramsGraph'):
        node_of = {_v(n, 'data'): _v(n, 'uid') for n in graph.findall('paramsGraphNodes/paramsGraphNode')}
        for data in graph.findall('paramsGraphDatas/paramsGraphData'):
            read(data, '%s %s ' % (_v(data, 'type'), node_of.get(_v(data, 'uid'), _v(data, 'uid'))))
        root = graph.find('rootnode')
        wiring = sorted(
            ET.canonicalize(ET.tostring(c), strip_text=True)
            for n in graph.findall('paramsGraphNodes/paramsGraphNode')
            for c in n
            if c.tag != 'GUILayout'
        )
        text = '\n'.join([root.get('v', '') if root is not None else '', *wiring])
        params['FX-Map wiring'] = hashlib.sha1(text.encode('utf-8')).hexdigest()[:8]
    return params


def _output_tags(output: ET.Element | None) -> dict[str, str]:
    """An output node's name, label and usage tags, kept in the graph's <graphoutput>: the set op can change them."""
    if output is None:
        return {}
    tags = {}
    if output.find('identifier') is not None:
        tags['identifier'] = _v(output, 'identifier')
    label = output.find('attributes/label')
    if label is not None:
        tags['label'] = label.get('v', '')
    usages = []
    for usage in output.findall('usages/usage'):
        if usage.find('name') is not None:
            details = [usage.find(key) for key in ('components', 'colorspace')]
            kept = [d.get('v', '') for d in details if d is not None]
            usages.append(_v(usage, 'name') + (' (%s)' % ', '.join(kept) if kept else ''))
    if usages:
        tags['usage'] = '; '.join(usages)
    return tags


# How a .sbs names the type of an input, and of a function graph's output (measured in Designer 16.1.2; the images' in its
# library)
_TYPES = {
    '1': 'colour image',
    '2': 'grey image',
    '4': 'bool',
    '16': 'int',
    '32': 'int2',
    '64': 'int3',
    '128': 'int4',
    '256': 'float',
    '512': 'float2',
    '1024': 'float3',
    '2048': 'float4',
    '16384': 'string',
    '65536': 'none',
}


def _type(el: ET.Element) -> str:
    return _TYPES.get(_v(el, 'type'), 'type ' + _v(el, 'type')) if el.find('type') is not None else 'none'


def _constant(holder: ET.Element | None) -> str | None:
    """The constant in a <defaultValue> or a <paramValue>, a text quoted; None for none."""
    if holder is None or not len(holder):
        return None
    value = holder[0].get('v', '')
    return repr(value) if holder[0].tag == 'constantValueString' else value


def _input_settings(paraminput: ET.Element) -> dict[str, str]:
    """An input's type, default value and settings, by the names the file gives them (label, group, visibleIf, min), its
    texts quoted. A widget's own copies of the default value are left out: its option `default`, and the first of a
    dropdown's `parameters`, whose others are its choices, each value with its label."""
    settings = {'type': _type(paraminput)}
    default = _constant(paraminput.find('defaultValue'))
    if default is not None:
        settings['default'] = default
    for held in (*paraminput.iterfind('attributes/*'), *paraminput):
        if held.get('v') is not None and held.tag not in ('identifier', 'uid', 'type'):
            settings[held.tag] = repr(held.get('v'))
    if paraminput.find('defaultWidget/name') is not None and _v(paraminput, 'defaultWidget/name'):
        settings['widget'] = _v(paraminput, 'defaultWidget/name')
    for option in paraminput.iterfind('defaultWidget/options/option'):
        name, value = _v(option, 'name'), _v(option, 'value')
        if name == 'parameters':
            settings['choices'] = value.partition(';')[2]
        elif name != 'default':
            settings[name] = value
    return settings


class _SharedNames(NamedTuple):
    """The identifiers that several graphs of a file have, and those that several of its function graphs have."""

    graphs: Container[str] = ()
    functions: Container[str] = ()


_NONE_SHARED = _SharedNames()


def _shared_names(*files: str) -> _SharedNames:
    """The identifiers that several graphs of one of the .sbs `files` share, and those of its function graphs."""
    graphs, functions = set[str](), set[str]()
    for root in (ET.parse(file).getroot() for file in files):
        for tag, names in (('graph', graphs), ('function', functions)):
            held = Counter(path.rpartition('/')[2] for path, _ in _graphs_in(root, tag=tag))
            names.update(name for name, times in held.items() if times > 1)
    return _SharedNames(graphs, functions)


def _function_graphs(root: ET.Element, shared: Container[str]) -> dict[str, dict[str, _Value]]:
    """The package's function graphs, by identifier, after its folders' for one in a folder. The function itself is
    under the key ''. `shared` as saved_function takes it."""
    found: dict[str, dict[str, _Value]] = {}
    for path, graph in _graphs_in(root, tag='function'):
        inputs = {_v(i, 'identifier'): _input_settings(i) for i in graph.iterfind('paraminputs/paraminput')}
        typed = ', '.join('%s %s' % (name, settings.pop('type')) for name, settings in inputs.items())
        values: dict[str, _Value] = {'inputs': '(%s)' % typed, 'output': _type(graph)}
        for name, settings in inputs.items():
            values.update({'input %s: %s' % (name, key): value for key, value in settings.items()})
        values[''] = saved_function(_found(graph, 'paramValue/dynamicValue'), shared)
        found[path] = values
    return found


def _graph_model(
    sbs_path: str, address: str, where: str | None = None, shared: _SharedNames = _NONE_SHARED
) -> _GraphModel:
    """Parse one graph of a .sbs, and the package's function graphs, into comparable dicts. A refusal calls the file
    `where`, its path by default. `shared`, the _shared_names of the two files compared, by default none, tells what the
    nodes instance from its namesakes: read from both, so that a namesake in one alone changes no node."""
    root = ET.parse(sbs_path).getroot()
    g = _xml_graph(root, address, where or sbs_path)

    def value_of(param: ET.Element) -> _Value:
        pv = param.find('paramValue')
        if pv is None or not len(pv):
            return ''
        el = pv[0]
        if el.tag == 'dynamicValue':
            return saved_function(el, shared.functions)
        # a resource's path names the package's own id, which differs after a reload: no change to the graph
        return re.sub(r'\?dependency=\d+$', '', el.get('v') or '')

    output_names = {_v(b, 'uid'): _v(b, 'identifier') for b in g.iter('outputBridging')}
    graph_outputs = {_v(o, 'uid'): o for o in g.iter('graphoutput') if o.find('uid') is not None}
    nodes: dict[str, _NodeModel] = {}
    for n in _found(g, 'compNodes') if g.find('compNodes') is not None else []:
        uid = _v(n, 'uid')
        impl = n.find('compImplementation')
        kind = '?'
        if impl is not None and len(impl):
            el = impl[0]
            if el.tag == 'compFilter':
                kind = _v(el, 'filter')
            elif el.tag == 'compInstance':
                path = _v(el, 'path') if el.find('path') is not None else ''
                kind = 'instance:' + instanced(path, shared.graphs)
            elif el.tag == 'compOutputBridge':
                kind = 'output'
            elif el.tag == 'compInputBridge':
                kind = 'input'
        # atomic and library (instance) nodes store parameters the same way
        params = _node_params(impl, value_of) if impl is not None else {}
        if kind == 'output' and impl is not None:
            bridge = impl[0].find('output')
            params.update(_output_tags(graph_outputs.get(bridge.get('v', '')) if bridge is not None else None))
        links: set[tuple[str, str]] = set()
        display: dict[tuple[str, str], str] = {}
        conns = n.find('connections')
        for c in conns if conns is not None else []:
            out = c.find('connRefOutput')
            # which output of the source matters: bevel.height and bevel.normal are different links. By name where
            # the file has one, a library node's; an atomic node's has only its uid (REVIEW.md SRV-59)
            output = cast(str, out.get('v')) if out is not None else None
            src = _v(c, 'connRef') + ('.' + output_names.get(output, output) if output is not None else '')
            key = (_v(c, 'identifier'), src)
            links.add(key)
            dt = c.find('displayType')
            display[key] = 'portal' if dt is not None and dt.get('v') == '1' else 'wire'
        pos = n.find('GUILayout/gpos')
        nodes[uid] = {
            'kind': kind,
            'params': params,
            'links': links,
            'display': display,
            'pos': pos.get('v') if pos is not None else '0 0 0',  # Designer writes no <gpos> for a node at (0, 0)
        }
    inputs = {_v(pi, 'identifier'): _input_settings(pi) for pi in g.iter('paraminput')}
    presets = {
        repr(_v(preset, 'label')): {
            _v(given, 'identifier'): _constant(given.find('paramValue')) or ''
            for given in preset.iterfind('presetinputs/presetinput')
        }
        for preset in g.iterfind('sbspresets/sbspreset')
    }
    size: dict[str, _Value] = {}
    for prm in _found(g, 'baseParameters') if g.find('baseParameters') is not None else []:
        size['$' + _v(prm, 'name')] = _inheriting(value_of(prm), prm.find('relativeTo'))
    size.setdefault('$outputsize', '(default: relative to parent)')
    for opt in g.iter('option'):
        if opt.find('name') is not None and _v(opt, 'name') == 'defaultParentSize':
            size['defaultParentSize'] = _v(opt, 'value')
    return {
        'nodes': nodes,
        'inputs': inputs,
        'presets': presets,
        'size': size,
        'functions': _function_graphs(root, shared.functions),
    }


def _changed(name: str, old: _Value, new: _Value, shown: str = '%s %s -> %s') -> list[str]:
    """The lines on the value `name`, which differs: `shown` with its name, old value and new. For a function that stays
    one, what changed in it."""
    plain = '~ ' + shown % (name, old, new)
    if not (isinstance(old, SavedFunction) and isinstance(new, SavedFunction)):
        return [plain]
    lines = []
    if replace(old, inherits=new.inherits) != new:
        said, *listed = changes(old, new)
        lines = ['~ %s: %s' % (name, said), *listed]
    if old.inherits != new.inherits:
        lines.append(plain)
    return lines


def _changed_items(
    what: str,
    old: Mapping[str, Mapping[str, _Value]],
    new: Mapping[str, Mapping[str, _Value]],
    naming: Sequence[str] = (),
) -> list[str]:
    """The lines on the items, each `what`, that were added or are gone, each with its values, and on the values changed
    in the others, each named with its values of `naming` as they are now, but an empty text and its name again."""
    out = []
    for name in sorted({*old, *new}):
        a, b = old.get(name), new.get(name)
        if a is None or b is None:
            values = ['%s %s' % (key, value) for key, value in (a or b or {}).items() if isinstance(value, str)]
            out.append('%s %s %s: %s' % ('+' if a is None else '-', what, name, ', '.join(values) or 'no values'))
            continue
        given = ', '.join('%s %s' % (key, b[key]) for key in naming if b.get(key) not in (None, "''", repr(name)))
        item = '%s %s' % (what, name) + (' (%s)' % given if given else '')
        for key in {**a, **b}:
            va, vb = a.get(key, '(not set)'), b.get(key, '(not set)')
            if va != vb:
                out.extend(_changed('%s: %s' % (item, key) if key else item, va, vb))
    return out


def _diff_models(old: _GraphModel, new: _GraphModel, show_positions: bool) -> tuple[str, list[str]]:
    out: list[str] = []
    on, nn = old['nodes'], new['nodes']
    added = [i for i in nn if i not in on]
    removed = [i for i in on if i not in nn]
    for i in added:
        out.append('+ node %s %s' % (i, nn[i]['kind']))
    for i in removed:
        out.append('- node %s %s' % (i, on[i]['kind']))
    moved = 0
    for i in (i for i in nn if i in on):
        a, b = on[i], nn[i]
        for name in sorted(set(a['params']) | set(b['params'])):
            va, vb = a['params'].get(name, '(default)'), b['params'].get(name, '(default)')
            if va != vb:
                out.extend(_changed('node %s %s: %s' % (i, b['kind'], name), va, vb))
        for port, src in sorted(b['links'] - a['links']):
            out.append('~ node %s %s: link %s <- %s added' % (i, b['kind'], port, src))
        for port, src in sorted(a['links'] - b['links']):
            out.append('~ node %s %s: link %s <- %s removed' % (i, b['kind'], port, src))
        for key in sorted(a['links'] & b['links']):
            if a['display'].get(key) != b['display'].get(key):
                out.append(
                    '~ node %s %s: link %s <- %s shown as %s (was %s)'
                    % (i, b['kind'], key[0], key[1], b['display'].get(key), a['display'].get(key))
                )
        if a['pos'] != b['pos']:
            moved += 1
            if show_positions:
                out.append('~ node %s %s: moved %s -> %s' % (i, b['kind'], a['pos'], b['pos']))
    # by the name and the group the user sees too, as describe_graph names one (designer_helpers/labels.py)
    out.extend(_changed_items('graph input', old['inputs'], new['inputs'], ('label', 'group')))
    out.extend(_changed_items('preset', old['presets'], new['presets']))
    for name in sorted(set(old['size']) | set(new['size'])):
        va, vb = old['size'].get(name, 'None'), new['size'].get(name, 'None')
        if va != vb:
            out.extend(_changed('graph ' + name, va, vb, '%s: %s -> %s'))
    out.extend(_changed_items('function graph', old['functions'], new['functions']))
    # a line under another, on what changed in a function, starts with spaces
    summary = '%d added, %d removed, %d changed line(s), %d node(s) moved' % (
        len([l for l in out if l.startswith('+')]),
        len([l for l in out if l.startswith('-')]),
        len([l for l in out if l.startswith('~') and ': moved ' not in l]),
        moved,
    )
    return summary, out


@_tool(read_only=True, destructive=False, idempotent=True, open_world=False)
def diff_graph(
    graph: Graph = None,
    against: Annotated[
        str,
        Field(
            description="'saved' (the package's file on disk), 'latest' (the graph's newest snapshot, else the newest of "
            'its name), a snapshot label, both of this package only, or a .sbs path (any snapshot: after a Save As, the '
            "earlier file's count as another package's)."
        ),
    ] = 'saved',
    show_positions: Annotated[
        bool, Field(description='Positions are only counted unless show_positions=True.')
    ] = False,
) -> str:
    """Show what changed in a graph: nodes added/removed, parameter changes, an output's identifier, label
    and usage, links added/removed, graph inputs with their type, default and settings, presets and size. It also
    shows the function graphs of the package that were added, are gone or changed, called by the graph or not.
    A function shows the lines, removed and added, of the text that set_function or set_fx_map built it from. The same
    text set again is no change. When the text is the same but the nodes aren't, or a side keeps no text, it says so and
    lists the function's nodes that differ, each with its constant and what feeds it. Under the same text, nodes change
    by hand, or as the text is built again. At most 60 lines are listed for a function, then how many are left out.
    When the texts differ, it doesn't say whether the nodes were also changed by hand after the later one was set:
    describe_graph shows that. The live graph is read without modifying it, so a package using a graph of a never-saved
    package is refused, as in save_package."""
    tmp_dir = tempfile.mkdtemp(prefix='sd_diff_')
    try:
        copy = os.path.join(tmp_dir, 'live.sbs')
        info = _copy_package(graph, copy)
        name, address = info['GRAPH'], info['ADDRESS']
        package = (info.get('PACKAGE'), info.get('PACKAGE_UID'))  # this package's snapshots only
        if against == 'saved':
            ref = info.get('PACKAGE')
            if not ref or not os.path.exists(ref):
                raise ToolError('the package has never been saved; diff against a snapshot instead')
        elif against == 'latest':
            snaps = _snapshots(address, package)
            if not snaps:
                raise ToolError(
                    'no snapshots of %s for this package; take one with snapshot_graph%s'
                    % (name, _others(address, package))
                )
            ref = _newest(snaps, address)
        elif against.endswith('.sbs'):
            ref = os.path.abspath(os.path.expanduser(against))
        else:
            matches = [
                p
                for p in _snapshots(address, package)
                if (_SNAPSHOT_NAME.match(os.path.basename(p)) or [None, None])[1] == _safe_name(against)
            ]
            if not matches:
                raise ToolError(
                    'no snapshot matching %r for this package; see list_snapshots%s'
                    % (against, _others(address, package))
                )
            ref = _newest(matches, address)
        if not os.path.isfile(ref):
            raise ToolError('no such file: %s' % ref)  # REVIEW.md SRV-30
        try:
            address_then = _address_then(ref, copy, address)
            shared = _shared_names(ref, copy)
            reference = _graph_model(ref, address_then, shared=shared)
        except ET.ParseError as e:
            raise ToolError('%s is not a readable .sbs (%s)' % (ref, e)) from e
        live = _graph_model(copy, address, 'the open package', shared)
        summary, lines = _diff_models(reference, live, show_positions)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    head = '%s (live) vs %s: %s' % (name, ref, summary)
    if address_then != address:
        head += (
            '\nThat file has no graph at %s. Compared with its graph %s, which has the same name and is no longer at '
            'that address in the open package.' % (address, address_then)
        )
    taken_for = _noted_graph(ref)
    if taken_for not in ('', address, address_then):  # the sentence above names that of a graph moved since
        head += '\nThat snapshot was taken for the graph %s, not for this one.' % taken_for
    if lines:
        return head + '\n' + '\n'.join(lines)
    moved_only = not summary.endswith(' 0 node(s) moved')
    return head + (
        '\nOnly node positions differ (show_positions=True lists them).' if moved_only else '\nNo differences.'
    )
