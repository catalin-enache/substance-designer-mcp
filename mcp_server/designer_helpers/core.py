"""Imports, the application and package manager, graph lookup and value formatting (first: the
other parts use these)."""

# `X as X`: the other parts import these from here (mypy counts only explicit re-exports); the parts
# share one namespace, so each name is imported once, here
import contextlib as contextlib
import functools as functools
import html as html
import json as json
import math as math
import os as os
import re as re
import sys as sys
from collections.abc import Callable as Callable, Collection as Collection, Iterator as Iterator, Sequence as Sequence
from typing import (
    Literal as Literal,
    NamedTuple as NamedTuple,
    Protocol as Protocol,
    TypedDict as TypedDict,
    assert_never as assert_never,
    cast as cast,
)
from xml.etree import ElementTree as ElementTree

import sd
from PySide6 import QtCore as QtCore, QtGui as QtGui, QtWidgets as QtWidgets
from sd.api.apiexception import APIException as APIException
from sd.api.qtforpythonuimgrwrapper import QtForPythonUIMgrWrapper
from sd.api.sbs.sdsbscompgraph import SDSBSCompGraph as SDSBSCompGraph
from sd.api.sbs.sdsbscompnode import SDSBSCompNode as SDSBSCompNode
from sd.api.sbs.sdsbsfunctiongraph import SDSBSFunctionGraph as SDSBSFunctionGraph
from sd.api.sdapplication import SDApplication, SDApplicationPath as SDApplicationPath
from sd.api.sdbasetypes import float2
from sd.api.sdconnection import SDConnection
from sd.api.sddefinition import SDDefinition as SDDefinition
from sd.api.sdgraph import SDGraph as SDGraph
from sd.api.sdgraphobject import SDGraphObject as SDGraphObject
from sd.api.sdgraphobjectcomment import SDGraphObjectComment as SDGraphObjectComment
from sd.api.sdnode import SDNode as SDNode
from sd.api.sdpackage import SDPackage as SDPackage
from sd.api.sdpackagemgr import SDPackageMgr
from sd.api.sdproperty import (
    SDProperty as SDProperty,
    SDPropertyCategory as SDPropertyCategory,
    SDPropertyInheritanceMethod as SDPropertyInheritanceMethod,
)
from sd.api.sdresource import SDResource as SDResource
from sd.api.sdresourcefolder import SDResourceFolder as SDResourceFolder
from sd.api.sdtexture import SDTexture as SDTexture
from sd.api.sdtype import SDType as SDType
from sd.api.sdtypearray import SDTypeArray as SDTypeArray
from sd.api.sdtypeenum import SDTypeEnum as SDTypeEnum
from sd.api.sdtypestruct import SDTypeStruct as SDTypeStruct
from sd.api.sduimgr import SDUIMgr
from sd.api.sdvalue import SDValue as SDValue
from sd.api.sdvaluearray import SDValueArray as SDValueArray
from sd.api.sdvaluestruct import SDValueStruct as SDValueStruct
from sd.api.sdvaluetexture import SDValueTexture

from .library import _library_graph_to_read

# Python writes an infinity as this name in the calls the server sends: a function's constant that no 32-bit float holds,
# from its text or from the nodes Designer holds (REVIEW.md SRV-469)
inf = math.inf

_APP: SDApplication = sd.getContext().getSDApplication()
_PM: SDPackageMgr = _APP.getPackageMgr()


def _ui() -> QtForPythonUIMgrWrapper:
    """Designer's Qt UI manager. sd's getQtForPythonUIMgr() has no annotations, and returns None only without Designer's
    UI, which the helpers always run with."""
    return cast(QtForPythonUIMgrWrapper, _APP.getQtForPythonUIMgr())


def _ui_mgr() -> SDUIMgr:
    """Designer's UI manager. sd types getUIMgr() as optional. It is there, as Designer runs with its UI."""
    return cast(SDUIMgr, _APP.getUIMgr())


def _children_of_class(parent: QtWidgets.QWidget, name: str) -> list[QtWidgets.QWidget]:
    """`parent`'s child widgets, at any depth, whose Qt class is `name`: Designer's own classes, which have no Python
    type to find them by."""
    # className() is a str: PySide's stubs say bytes
    return [w for w in parent.findChildren(QtWidgets.QWidget) if cast(str, w.metaObject().className()) == name]


def _main_window() -> QtWidgets.QMainWindow:
    """Designer's main window: a hidden QMainWindow, a page of the top-level window the user sees (GUIDE.md, Designer
    UI). sd says it can be None, which it isn't while Designer's UI runs."""
    return cast(QtWidgets.QMainWindow, _ui().getMainWindow())


def _current_graph() -> SDGraph | None:
    try:
        return _ui().getCurrentGraph()
    except (Exception, APIException):
        return None


def _is_library_package(pkg: SDPackage) -> bool:
    """Whether the package's file is one of Designer's own (_is_library_file). The API has no flag for it. Library packages
    loaded for describe_node/add_node count as user packages too."""
    return _is_library_file(pkg.getFilePath())


def _library_folder() -> str:
    """The folder of Designer's library packages."""
    return os.path.join(_APP.getPath(SDApplicationPath.DefaultResourcesDir), 'packages')


def _is_library_file(file: str) -> bool:
    """Whether `file` is one of Designer's own: anywhere under the library folder Designer reports (30 of Designer 16's
    are in subfolders; REVIEW.md HLP-57), both paths resolved. The folders are compared too, not only their names: macOS
    finds a file in any letter case, and realpath keeps the letters given (REVIEW.md HLP-451)."""
    if not file:
        return False
    lib = os.path.realpath(_library_folder())
    folder = os.path.realpath(file)
    try:
        if os.path.commonpath([os.path.normcase(lib), os.path.normcase(folder)]) == os.path.normcase(lib):
            return True
    except ValueError:  # another drive on Windows
        return False
    if not os.path.exists(lib):  # samefile raises then
        return False
    while folder != os.path.dirname(folder):
        folder = os.path.dirname(folder)
        if os.path.exists(folder) and os.path.samefile(folder, lib):
            return True
    return False


def _library_refusal(reason: str) -> RuntimeError:
    """The one refusal for Designer's library packages, on every path, with what does work (ROADMAP item 27, REVIEW.md
    HLP-58). find_graph takes a library graph for describe_graph and list_graph_inputs, and for the other tools only while
    that graph is open in the editor, so open_graph can't open one. An edit is refused either way. A copy of its file
    outside the library's folder is a package of the user's."""
    return RuntimeError(
        '%s. describe_graph and list_graph_inputs read a library graph, by the definition search_nodes gives. To change '
        "one, copy its .sbs file out of Designer's library folder and open the copy with open_package. While the graph is "
        "open in Designer's editor (the user opens it, open_graph can't), the other read tools take its name, and "
        'snapshot_graph keeps a copy' % reason
    )


def _path_to_save(path: str, refused: str) -> str:
    """The absolute path of `path`, to save a package to. Refused: one in the folder of Designer's library, where a save
    would replace a file of Designer's own, for every later project (REVIEW.md HLP-455). `refused` says what isn't
    done."""
    path = os.path.abspath(os.path.expanduser(path))
    if _is_library_file(path):
        raise RuntimeError(
            "%s is in the folder of Designer's library, so %s. Give a path outside it." % (path, refused)
        )
    return path


def _same_graph(a: SDResource | None, b: SDResource | None) -> bool:
    """True when a and b are the same graph: the same address in the same package. Two open packages can each have a
    graph with one identifier (_same_package), and so can two folders of a package: two compositing graphs (REVIEW.md
    SRV-440), or one and a function graph (HLP-429)."""
    if a is None or b is None or _address(a) != _address(b):
        return False
    return _same_package(a.getPackage(), b.getPackage())


def _address(resource: SDResource) -> str:
    """The resource's address in its package, such as pkg:///folder/helper. A node's own function has none ('',
    measured). The path in it is the one in the package's file, letter for letter: 20 identifiers
    asked for with accents, % and other signs, some of which Designer makes a `_`, read alike in both (a probe; one
    folder in link_display's check of two graphs of one name)."""
    return resource.getUrl().partition('?')[0]


def _same_package(pa: SDPackage, pb: SDPackage) -> bool:
    """True when pa and pb are the same package: the same file, or for two never saved, the same UID. Packages are told
    apart by file: copies of one file (a snapshot of a saved package opened to recover, a duplicate) share its UID
    (measured; REVIEW.md HLP-53). Only two packages that were never saved are told apart by UID."""
    fa, fb = pa.getFilePath() or '', pb.getFilePath() or ''
    if fa or fb:
        return bool(fa and fb) and os.path.normcase(os.path.normpath(fa)) == os.path.normcase(os.path.normpath(fb))
    return bool(pa.getUID()) and pa.getUID() == pb.getUID()


def _graph_view_id(g: SDGraph) -> int | None:
    """The id of g's graph view, for the UI manager's calls that take one, or None when g has none, as a graph not in the
    editor. The id stays while Designer's Home screen hides the view (REVIEW.md HLP-388). A graph opened again after
    another gets a new view, and its older ones stay hidden until the call ends: the last in getGraphViewIDAt's order is
    the one shown (GUIDE.md, Graph views)."""
    ui = _ui_mgr()
    views = (ui.getGraphViewIDAt(i) for i in reversed(range(ui.getGraphViewIDCount())))
    return next((v for v in views if _same_graph(ui.getGraphFromGraphViewID(v), g)), None)


def _package_name(pkg: SDPackage) -> str:
    """A package as the agent can match it: its file, or for one never saved its UID, as list_snapshots
    and designer_status name it (REVIEW.md SRV-45)."""
    return pkg.getFilePath() or '(an unsaved package, UID %s)' % pkg.getUID()


def _shown_as(g: SDGraph | None) -> str:
    """The graph g, such as the one in the editor, as a message names it: a compositing graph by _graph_name, a function
    graph by its identifier, and either by its address while another of its kind in its package has its identifier. A
    Pixel Processor's own function, or an FX-Map's own graph, has no identifier (GUIDE.md, Designer UI)."""
    if g is None:
        return 'none'
    name = _graph_name(g) if isinstance(g, SDSBSCompGraph) else g.getIdentifier()
    alike = [r for r in g.getPackage().getChildrenResources(True) if isinstance(r, type(g)) and _is_named(r, name)]
    return _address(g) if len(alike) > 1 else name or "a node's own"


def _changed(what: str, asked: str, given: str) -> str:
    """What a result adds when Designer made something with another `what`, its id or name, than the one asked, '' when
    it didn't: later calls take the one given."""
    return '' if given == asked else '; Designer changed the %s asked, %r' % (what, asked)


def _is_named(g: SDGraph, name: str) -> bool:
    """Whether `name`, as a tool is given it, is g's. One with a `/` is an address in the package: pkg:///mats/wall as
    Designer writes it, pkg://mats/wall or mats/wall, and pkg:///wall at the root. Any other is an identifier, in
    whatever folder: no graph's, function graph's or folder's holds a `/` ("designer facts")."""
    if '/' in name:
        return _address(g) == 'pkg:///' + name.removeprefix('pkg://').removeprefix('/')
    return g.getIdentifier() == name


def _names_shown(g: SDSBSCompGraph, name: str) -> bool:
    """Whether `name` names g, the graph in the editor: by _is_named, or for a graph of Designer's library by the
    definition that _instanced_name gives while another graph has its identifier, whether or not one has now (REVIEW.md
    HLP-479)."""
    pkg = g.getPackage()
    return _is_named(g, name) or (
        _is_library_package(pkg) and name == _library_definition(pkg.getFilePath(), _address(g).removeprefix('pkg:///'))
    )


def _open_graphs(library: bool = False) -> list[SDSBSCompGraph]:
    """The graphs of the user's open packages, or of Designer's library packages open."""
    return [
        r
        for p in _PM.getUserPackages()
        if _is_library_package(p) is library
        for r in p.getChildrenResources(True)
        if isinstance(r, SDSBSCompGraph)
    ]


def _graphs_named(name: str, library: bool = False) -> list[SDSBSCompGraph]:
    """The _open_graphs that `name` names (_is_named)."""
    return [g for g in _open_graphs(library) if _is_named(g, name)]


def _shared_names(graphs: Sequence[SDResource]) -> set[str]:
    """The identifiers of `graphs` that graphs at several addresses have, of `graphs` or of the user's open packages,
    which one walk reads. Graphs at one address, each in a package of its own, keep their name, as designer_status lists
    them: their address tells them apart no more (REVIEW.md HLP-449)."""
    addresses: dict[str, set[str]] = {g.getIdentifier(): set() for g in graphs}
    for g in [*_open_graphs(), *graphs] if graphs else []:
        if (found := addresses.get(g.getIdentifier())) is not None:
            found.add(_address(g))
    return {name for name, found in addresses.items() if len(found) > 1}


def _graph_name(g: SDResource, shared: Collection[str] | None = None) -> str:
    """The graph g as a tool names it for later calls: its identifier, or its address when that identifier is one of
    `shared`, the names that graphs at several addresses have. A caller that names many graphs reads `shared` once for
    them all (default: _shared_names of g alone)."""
    name = g.getIdentifier()
    return _address(g) if name in (_shared_names([g]) if shared is None else shared) else name


def _graph_at(pkg: SDPackage, address: str) -> SDSBSCompGraph | None:
    """The compositing graph at `address` in pkg, if any."""
    resources = pkg.getChildrenResources(True)
    return next((r for r in resources if isinstance(r, SDSBSCompGraph) and _address(r) == address), None)


def _names_at(pkg: SDPackage, addresses: Collection[str]) -> dict[str, str]:
    """What to call each graph or function graph that pkg's file has at one of `addresses`, by its address: _graph_name of
    the compositing graph there in pkg. Its path in the file for a function graph, or when pkg has no graph there now."""
    resources = pkg.getChildrenResources(True)
    graphs = {a: r for r in resources if isinstance(r, SDSBSCompGraph) and (a := _address(r)) in addresses}
    shared = _shared_names(list(graphs.values()))
    return {a: _graph_name(graphs[a], shared) if a in graphs else a.removeprefix('pkg:///') for a in addresses}


def find_graph(identifier: str | SDSBSCompGraph | None = None, library: bool = False) -> SDSBSCompGraph:
    """Compositing graph by identifier or address (_is_named) among the user's open packages; default: the graph shown
    in the UI. A library graph is found only while it is the one shown (_names_shown), and no graph of the user's has
    that name (REVIEW.md HLP-371). With `library`, for a helper that only reads and whose tool is wrapped as a read
    (_read_step, server_tools/core.py), one that isn't shown is found too, by its definition, and its package loaded
    (_library_graph_to_read). A name may then come after `instance:`, as a listing gives it. A graph object is returned
    as is, so a batch keeps editing the graph it started on. Several open graphs of one name (every new graph is
    "New_Graph", pkg:///New_Graph) are ambiguous unless one of them is open in the UI."""
    if isinstance(identifier, SDSBSCompGraph):
        return identifier
    current = _current_graph()
    if not identifier:
        if current is None:
            raise RuntimeError('No graph identifier given and no graph is open in the UI.')
        if not isinstance(current, SDSBSCompGraph):
            raise RuntimeError(
                'The graph open in the UI (%s) is not a compositing graph; pass graph=<id>.' % _shown_as(current)
            )
        return current
    name = identifier.removeprefix('instance:') if library else identifier
    matches = _graphs_named(name)
    if len(matches) == 1:
        return matches[0]
    by_address = '/' in identifier
    if not matches:
        if isinstance(current, SDSBSCompGraph) and _names_shown(current, name):
            return current
        if library and (found := _library_graph_to_read(identifier)) is not None:
            return found
        if _graphs_named(identifier, library=True):
            called = 'has the address' if by_address else 'is named'
            raise _library_refusal("No user graph %s %r, only a graph of Designer's library" % (called, identifier))
        # as a listing may name a library graph (_instanced_name; REVIEW.md HLP-476)
        if '.sbs/' in identifier and not library:
            form = "'<file>.sbs/<graph>' names a graph of Designer's library"
            raise _library_refusal('No user graph has the address %r: %s' % (identifier, form))
        where = "open user packages or Designer's library" if library else 'open user packages'
        raise RuntimeError(
            'No graph of the %s has the address %r.' % (where, identifier)
            if by_address
            else 'Graph %r not found in %s.' % (identifier, where)
        )
    for g in matches:
        if _same_graph(g, current):
            return g
    packages = [_package_name(g.getPackage()) for g in matches]
    addresses = [_address(g) for g in matches]
    if len(set(addresses)) > 1:
        advice = 'Pass the address of the one you mean instead of the name'
    else:  # of one file open twice, closing one copy closes both (REVIEW.md HLP-433)
        advice = 'Open the one you mean in Designer'
        advice += ' or close the others' if len(set(packages)) == len(matches) else ''
    raise RuntimeError(
        '%d open graphs %s %r: %s. %s.'
        % (
            len(matches),
            'have the address' if by_address else 'are named',
            identifier,
            ', '.join('%s in %s' % both for both in zip(addresses, packages, strict=True)),
            advice,
        )
    )


def _graph_to_edit(identifier: str | SDSBSCompGraph | None = None, why: str = '') -> SDSBSCompGraph:
    """find_graph for the helpers that change a graph: with no graph given, the editor's graph can be a
    library one. Designer takes the edit, and every package using that graph sees it (measured; REVIEW.md
    HLP-55). Helpers that only read, and snapshots, use find_graph. `why` goes on with the refusal, for a tool whose
    call doesn't look like an edit."""
    g = find_graph(identifier)
    if _is_library_package(g.getPackage()):
        reason = "Graph %r belongs to Designer's library, and tools don't edit it%s" % (_graph_name(g), why)
        raise _library_refusal(reason)
    return g


def _refuse_unsaved_dependencies(pkg: SDPackage) -> None:
    """Before any save of pkg. A package using a graph of a never-saved one makes savePackage, savePackageAs and
    saveCopyOfPackageAs open a modal "Save Dependency" file dialog on Designer's main thread: the call waits for a
    person, and a timer calling reject() didn't close it (measured; REVIEW.md SRV-60). A saved dependency, even one with
    unsaved changes or itself using an unsaved package, opens none (measured), so only direct, never-saved ones count."""
    advice: list[str] = []
    open_packages = {p.getUID() for p in _PM.getUserPackages()}
    for dependency in pkg.getDependencies():
        if dependency.getFilePath():
            continue
        used = dependency.getPackage()
        graphs = (
            [r for r in used.getChildrenResources(True) if isinstance(r, SDSBSCompGraph)] if used is not None else []
        )
        what = ', '.join(repr(g.getIdentifier()) for g in graphs) or 'a graph'
        if used is not None:
            what += ' (UID %s)' % used.getUID()
        reached = next((g for g in graphs if _found_by_name(g)), None)
        if used is None or used.getUID() not in open_packages:
            # closed while in use: it stays a dependency, the dialog opens, and deleting the node ends it (measured).
            # No package with no path wasn't seen: a file gone has a path, and saves with no dialog (measured)
            advice.append(
                "%s is in a package closed since, so no tool can save it: delete the nodes using it, or the user saves it from Designer's dialog."
                % what
            )
        elif reached is not None:
            advice.append('%s: save it first, save_package(%r, save_as=...).' % (what, _graph_name(reached)))
        else:  # every new graph is pkg:///New_Graph: its name and its address find another graph, or are ambiguous
            # (REVIEW.md HLP-67). They find the one in the editor, and once several agents work, a call can't leave it
            # out (HLP-372)
            advice.append(
                "%s: save it first; another open graph has its name, so the user opens it in Designer's editor, then save_package with that name and save_as=...."
                % what
            )
    if advice:
        raise RuntimeError(
            '%s uses a graph of a package never saved; Designer would open a dialog asking where to save it and wait for a person, so nothing was saved. %s'
            % (_package_name(pkg), ' '.join(advice))
        )


def _found_by_name(g: SDSBSCompGraph) -> bool:
    """Whether _graph_name's name of g, given to a tool, finds g and not another graph."""
    try:
        return _same_graph(find_graph(_graph_name(g)), g)
    except RuntimeError:
        return False


def _default_output(node: SDNode, outputs: list[str]) -> tuple[str, str]:
    """(the output to use when none is named, how to say which). The one tagged base colour, else the first: a
    material's first is `diffuse`, black on a metal, so the first can read as a broken node (REVIEW.md HLP-65, HLP-66).
    By its usage tag, not its name: a custom package can call it anything, and a name proves nothing. The tag is on the
    output nodes of the graph an instance refers to (measured); an atomic node has none."""
    listed = ', '.join(outputs)
    try:
        for out in node.getReferencedResource().getOutputNodes():  # type: ignore[union-attr]  # caught below
            name = _annotation_text(out, 'identifier')
            tags = out.getAnnotationPropertyValueFromId('usages')
            if name is None or tags is None:
                continue
            names = [usage.lower() for usage in _usage_names(tags)]
            if 'basecolor' in names and name in outputs:
                return name, "'%s', tagged base colour, of %d (%s)" % (name, len(outputs), listed)
    except (Exception, APIException):
        pass  # not a graph's instance (an atomic node, a bitmap resource), or no such annotation
    return outputs[0], "'%s', the first of %d (%s)" % (outputs[0], len(outputs), listed)


def _output_note(how: str) -> str:
    """What a tool says when it picked one of several outputs: server_tools.core reads it back from this text."""
    return 'no output given: %s; pass output to pick another' % how


# A JSON value, as the tools' arguments reach the helpers (the server writes them into the call as Python literals)
type Json = bool | int | float | str | list[Json] | dict[str, Json] | None
# fmt()'s forms of a value: None, a bool, number or string, a vector's or colour's components, an array's keys
# (_shown_keys), or '<its type>'
type Shown = bool | int | float | str | tuple[Shown, ...] | None


# how a refusal ends where Designer can do the thing and only the tool can't. Live checks do each: open a .sbsar
# (node_copies' designer_scripts/sources.py), and read a function graph's selection (editor_open_and_zoom)
_BY_A_SCRIPT = '; a script can %s (search_api finds the calls)'
MAX_SIZE_LOG2 = 13  # 8192 px; 14 and 15 compute 8192 px too ("designer facts")
_SIZE_UNIT = 'log2 of the size in pixels (0 is 1 px, 11 is 2048 px, 13 is 8192 px, the largest)'
_OFFSET_UNIT = (
    'a log2 offset while the parameter is inherited, added to the log2 of the size it inherits '
    '(0 keeps that size, 1 doubles it, -1 halves it; the result stops at 8192 px, and 13 is the most it takes)'
)


def _refuse_bad_size(name: str, sizes: Sequence[int], shown: Json | Shown, inherited: bool = False) -> None:
    """A size in log2: Designer takes a pixel count silently and computes 8192 px, and a negative size computes 1 px.
    inherited: the value is an offset instead, so it can be negative."""
    if any(size > MAX_SIZE_LOG2 or (size < 0 and not inherited) for size in sizes):
        raise RuntimeError('%s is %s, not %r' % (name, _OFFSET_UNIT if inherited else _SIZE_UNIT, shown))


def _finite(v: float) -> bool:
    """Not 'nan', 'inf' or '1e400', which float() takes from a string: Designer would take them, the print after
    wouldn't (REVIEW.md HLP-51)."""
    return math.isfinite(v) and abs(v) < 1e30


def _position(value: Json | Shown | Sequence[float], what: str = 'position') -> tuple[float, float]:
    """[x, y] as two numbers, checked before anything is created or moved: read after, a bad one
    left the new node (or comment) behind (REVIEW.md HLP-46). `value` is an op's JSON, or a value as fmt shows it."""
    if isinstance(value, (list, tuple)) and len(value) == 2 and not any(isinstance(v, bool) for v in value):
        pair = cast(Sequence[str | float], value)  # float() refuses another item: TypeError, caught below
        try:  # numbers, or numeric strings as float() reads them (REVIEW.md HLP-50)
            xy = float(pair[0]), float(pair[1])
        except (TypeError, ValueError):
            pass
        else:
            if all(_finite(v) for v in xy):
                return xy
    shown = list(value) if isinstance(value, tuple) else value  # as the agent sent it (REVIEW.md HLP-188)
    raise RuntimeError('%s must be [x, y], two numbers, not %r' % (what, shown))


def _as_sent(read: object) -> object:
    """`read`, which a tool printed as JSON, as the tool sends it back to be compared: its tuples lists."""
    sent: object = json.loads(json.dumps(read))
    return sent


def fmt(value: SDValue | None, raw: bool = False) -> Shown:
    """Compact, printable form of an SDValue, each float rounded to 4 decimals. raw keeps a number's or a vector's
    floats as Designer holds them, not an array's."""
    if value is None:
        return None
    if isinstance(value, SDValueArray):
        return _shown_array(value)
    try:
        x = value.get()  # type: ignore[attr-defined]  # every concrete SDValue has get()
    except (Exception, APIException):
        return '<%s>' % type(value).__name__
    for attrs in (('x', 'y', 'z', 'w'), ('r', 'g', 'b', 'a')):
        if hasattr(x, attrs[0]):
            vals = tuple(getattr(x, a) for a in attrs if hasattr(x, a))
            return tuple(round(v, 4) if isinstance(v, float) and not raw else v for v in vals)
    if isinstance(x, float):
        return x if raw else round(x, 4)
    if isinstance(x, (bool, int, str)):
        return x
    return '<%s>' % type(x).__name__


# A Gradient Map's keys and a Curve's points, by their item type: what set takes and fmt reads back (GUIDE.md, Gradient
# Map keys and Curve points)
_GRADIENT_KEY, _CURVE_KEY = 'sbs::compositing::gradient_key_rgba', 'sbs::compositing::curve_key'


def _shown_array(array: SDValueArray) -> Shown:
    """fmt of an array: its keys as _shown_keys gives them, () for none, '<SDArray>' for an array of anything else.
    Every key is shown: describe_graph's whole-graph listing cuts a long list (KEYS_SHOWN)."""
    if not array.getSize():
        return ()
    first = array.getItem(0)
    item = first.getType() if isinstance(first, SDValueStruct) else None  # a struct's type is a struct type
    if not isinstance(item, SDTypeStruct) or item.getId() not in (_GRADIENT_KEY, _CURVE_KEY):
        return '<SDArray>'
    members = [m.getId() for m in item.getMembers()]
    keys = [cast(SDValueStruct, array.getItem(i)) for i in range(array.getSize())]  # an array's items share its type
    return _shown_keys(item.getId(), [{m: fmt(key.getPropertyValueFromId(m)) for m in members} for key in keys])


def _shown_keys(item_id: str, keys: list[dict[str, Shown]]) -> tuple[Shown, ...]:
    """Keys of `item_id` as set takes them (edits._given_keys), each key's members {id: fmt's form} in `keys`, in their
    order:
    - a Gradient Map's (position, colour), with its midpoint third when it isn't 0, which a new key has;
    - a Curve's (x, y) when both handles are on the point, else ((x, y), left handle, right handle). A side marked
      broken (isLeftBroken, isRightBroken) computes as if its handle were on the point (measured), so it reads back so.
      isLocked changes nothing computed (measured), and is left out. set leaves the three False."""
    if item_id == _GRADIENT_KEY:
        return tuple(
            (k['position'], k['value']) if k['midpoint'] == 0 else (k['position'], k['value'], k['midpoint'])
            for k in keys
        )
    points: list[Shown] = []
    for k in keys:
        left = k['position'] if k['isLeftBroken'] else k['left']
        right = k['position'] if k['isRightBroken'] else k['right']
        points.append(k['position'] if left == right == k['position'] else (k['position'], left, right))
    return tuple(points)


@functools.cache  # for one job, as each runs the helpers anew
def _library_names() -> dict[str, list[str]]:
    """{identifier: the package file of each graph of Designer's library that has it}, hidden graphs too. One pass over
    the text of the files, loading no package: 0.10 s over Designer 16's 549, against 2.7 s to parse them all. 145 of
    its 841 names are of several graphs, five at most (measured 2026-12-27)."""
    names: dict[str, list[str]] = {}
    held = (os.path.join(at, file) for at, _, files in os.walk(_library_folder()) for file in files)
    for path in sorted(os.path.normpath(p) for p in held if p.endswith('.sbs')):
        with open(path, 'rb') as f:
            found: list[bytes] = re.findall(rb'<graph>\s*<identifier v="([^"]*)"', f.read())
            for name in found:
                names.setdefault(name.decode(), []).append(path)
    return names


@functools.cache  # for one job
def _users_names() -> dict[str, list[str]]:
    """{identifier: each graph and function graph that has it and isn't Designer's}, as its address and its package,
    such as 'pkg:///moss in /work/mine.sbs': a text, as a later op of a batch may delete the function graph. Of every
    package Designer holds: one that an open package uses may not be open itself."""
    names: dict[str, list[str]] = {}
    for p in _PM.getPackages():
        for r in [] if _is_library_package(p) else p.getChildrenResources(True):
            if isinstance(r, (SDSBSCompGraph, SDSBSFunctionGraph)):
                names.setdefault(r.getIdentifier(), []).append('%s in %s' % (_address(r), _package_name(p)))
    return names


def _library_definition(file: str, path: str) -> str:
    """The definition of the graph at `path`, its groups included, in the library's package `file`, as describe_node and
    apply_edits' add op take it: 'materials/pbr/fabric_002.sbs/Resources/stains'."""
    return '%s/%s' % (os.path.relpath(file, _library_folder()).replace(os.sep, '/'), path)


# the files of the library whose function graphs a formula calls, as the server reads them (library_functions.FILES)
_FUNCTION_FILES = ('functions.sbs', 'functions_hash.sbs', '3d_functions.sbs')


def _instanced_name(g: SDResource, shared: Collection[str] | None = None) -> str:
    """The graph or the function graph that a node instances, or the graph describe_graph shows, as the tools print it. A
    graph of Designer's library by its identifier, or by its definition while another graph of the library or one of the
    user's has that identifier: both name it for a read (find_graph's `library`), and after `instance:` for
    describe_node and an add op too (_library_path; REVIEW.md HLP-474). A function graph of the library so too, but by its
    definition if any library graph has its identifier, or if its file isn't one of _FUNCTION_FILES. Any other by
    _graph_name, given `shared`."""
    if not isinstance(g, (SDSBSCompGraph, SDSBSFunctionGraph)) or not _is_library_package(g.getPackage()):
        return _graph_name(g, shared)
    name = g.getIdentifier()
    definition = _library_definition(g.getPackage().getFilePath(), _address(g).removeprefix('pkg:///'))
    graphs = len(_library_names().get(name, ()))
    a_graph = isinstance(g, SDSBSCompGraph)
    alone = graphs < 2 if a_graph else not graphs and definition.partition('/')[0] in _FUNCTION_FILES
    return name if alone and name not in _users_names() else definition


def _read_name(g: SDSBSCompGraph) -> str:
    """The graph g as the first line of describe_graph's or list_graph_inputs' answer names it: _instanced_name, and
    whose it is for one of Designer's library, which a name that the user's graph had finds once that is closed
    (REVIEW.md HLP-480)."""
    return _instanced_name(g) + (" (Designer's library)" if _is_library_package(g.getPackage()) else '')


def _shared_by_instances(nodes: Sequence[SDNode]) -> set[str]:
    """The _shared_names of the graphs that `nodes` instance: `shared` of node_kind, read once for all of them."""
    return _shared_names([g for n in nodes if isinstance(g := n.getReferencedResource(), SDSBSCompGraph)])


def node_kind(node: SDNode, shared: Collection[str] | None = None) -> str:
    """A node's kind, as the tools print it:
    - 'instance:<graph>' for an instance of a graph or a function graph, named by _instanced_name, given `shared`;
    - '<definition>:<resource>' for another node that refers to a resource with an identifier: a bitmap or an SVG node
      with its image, a text node with a font resource ("designer facts", the facts check of what a pass over a graph's
      nodes reads);
    - else the node's definition without its module: 'levels' for sbs::compositing::levels, 'add' for
      sbs::function::add."""
    kind = _definition_id(node).removeprefix('sbs::compositing::').removeprefix('sbs::function::')
    ref = node.getReferencedResource()
    # an FX-Map, and a processor with a function, refer to a graph of their own, which has no identifier (the same check)
    if ref is None or not ref.getIdentifier():
        return kind
    if kind in ('sbscompgraph_instance', 'instance'):  # of a graph, a .sbsar's too, or of a function graph
        return 'instance:' + _instanced_name(ref, shared)
    return '%s:%s' % (kind, ref.getIdentifier())


# _node_head, _links_text, _focused and _more: how describe_graph lists a graph's nodes, or a function's


def _node_head(n: SDNode, shared: Collection[str] | None = None) -> str:
    """A node's line as describe_graph starts it: '<id> <kind> @(x,y)', `shared` as node_kind takes it."""
    x, y = _xy(n.getPosition())
    return '%s %s @(%d,%d)' % (n.getIdentifier(), node_kind(n, shared), x, y)


def _links_text(n: SDNode) -> str:
    """A node's incoming connections, as describe_graph lists them: '  in: input<-sourceNodeId.output, ...', '' when
    it has none."""
    links = []
    for prop in n.getProperties(SDPropertyCategory.Input):
        if not prop.isConnectable():
            continue
        for c in n.getPropertyConnections(prop):
            other, other_prop = _other_end(c)
            links.append('%s<-%s.%s' % (prop.getId(), other.getIdentifier(), other_prop.getId()))
    return '  in: ' + ', '.join(links) if links else ''


def _focused(nodes: list[SDNode], node_ids: list[str] | None) -> list[SDNode]:
    """`nodes`, only those of `node_ids` when given, after a line naming the ids none of them has: said, not dropped
    silently (REVIEW.md HLP-47)."""
    if not node_ids:
        return nodes
    wanted = {str(i) for i in node_ids}
    found = {n.getIdentifier() for n in nodes}
    unknown = [str(i) for i in node_ids if str(i) not in found]
    if unknown:
        hint = next(filter(None, map(_ref_hint, unknown)), '')  # said once, when one of them may be a ref
        print('not found: %s%s' % (', '.join(unknown), hint))
    return [n for n in nodes if n.getIdentifier() in wanted]


_MORE_HINT = 'raise limit or filter node_ids'
# the hint where the tool refuses node_ids: with selected, frame or upstream_of (REVIEW.md HLP-254)
_RAISE_LIMIT = 'raise limit'


def _more(nodes: list[SDNode], limit: int, hint: str = _MORE_HINT) -> None:
    """The line saying how many of `nodes` are past `limit`, when some are, and `hint`: what to do about it."""
    if len(nodes) > limit:
        print('... %d more nodes (%s)' % (len(nodes) - limit, hint))


def _fed(n: SDNode) -> list[SDNode]:
    """The nodes that `n`'s outputs are connected into, a node fed twice listed twice."""
    return [
        _other_end(c)[0] for prop in n.getProperties(SDPropertyCategory.Output) for c in n.getPropertyConnections(prop)
    ]


def _other_end(connection: SDConnection) -> tuple[SDNode, SDProperty]:
    # getPropertyConnections(prop) reports the queried side as "Output" and the
    # other node as "Input", whatever the data-flow direction. A connection always has both ends.
    return cast(SDNode, connection.getInputPropertyNode()), cast(SDProperty, connection.getInputProperty())


def _feeding(n: SDNode, inputs: list[SDProperty] | None = None) -> list[SDNode]:
    """The nodes connected into `n`'s inputs, in the order of its inputs, a node feeding two inputs twice. `inputs`:
    `n`'s input properties, when the caller has read them already."""
    return [
        _other_end(c)[0]
        for prop in (n.getProperties(SDPropertyCategory.Input) if inputs is None else inputs)
        if prop.isConnectable()
        for c in n.getPropertyConnections(prop)
    ]


# _nodes, _output_nodes, _find_node and _new_node: a graph's nodes, typed. sd's stubs type them, but its star imports in
# import cycles leave them Any for mypy.


def _nodes(g: SDGraph) -> list[SDNode]:
    """Every node of `g`."""
    return list(g.getNodes())


def _output_nodes(g: SDGraph) -> list[SDNode]:
    """The output nodes of `g`."""
    return list(g.getOutputNodes())


def _find_node(g: SDGraph, node_id: str) -> SDNode | None:
    """The node of `g` with this identifier, or None. edits.py's _node refuses a missing one instead."""
    node: SDNode | None = g.getNodeFromId(node_id)
    return node


def _ref_hint(node_id: Json) -> str:
    """Where a ref, or a name given to set_fx_map, names a node, to end a message on `node_id`, which names none, or ''
    when it can't be either: a field left out, an empty id, 'graph', or digits alone, as Designer's node ids are.
    Agents used a ref in a later apply_edits call (ROADMAP item 86)."""
    if not isinstance(node_id, str) or node_id in ('', 'graph') or node_id.isdigit():
        return ''
    return (
        ' (a ref names a node only in the later ops of the apply_edits call that adds it, and a name given to '
        "set_fx_map only in that call: anywhere else, give the node id the call's result prints)"
    )


def _no_such_node(g: SDGraph, node_id: Json) -> str:
    """What a tool says of `node_id` when no node of `g` has it."""
    return 'node %r not found in graph %s%s' % (node_id, _shown_as(g), _ref_hint(node_id))


def _new_node(g: SDGraph, definition: str) -> SDNode:
    """A new node of `g`, of the atomic definition `definition` ('sbs::compositing::levels')."""
    node: SDNode = g.newNode(definition)
    return node


def _new_instance(g: SDGraph, res: SDResource) -> SDNode:
    """A new node of `g`, an instance of `res`: a library graph, a bitmap. The callers pass a resource they found or
    made, so the node sd types as optional is there."""
    return cast(SDNode, g.newInstanceNode(res))


def _definition_id(node: SDNode) -> str:
    """The identifier of a node's definition ('sbs::compositing::output'). sd types the definition as optional. The
    callers' nodes have one."""
    return cast(SDDefinition, node.getDefinition()).getId()


def _type(prop: SDProperty) -> SDType:
    """A parameter's type. sd types it as optional. A parameter always has one."""
    return cast(SDType, prop.getType())


def _type_ids(prop: SDProperty | None) -> list[str]:
    """Every type a property takes, by id: getType() gives only the first (GUIDE.md, Functions: The definitions). []
    when there is no property, or the types can't be read: sd's stub allows None for them (REVIEW.md HLP-237)."""
    try:
        return [t.getId() for t in prop.getTypes() or []] if prop is not None else []
    except (Exception, APIException):
        return []


class _FunctionDefinition(NamedTuple):
    """A definition of Designer's sbs::function module, with its label and its description, each '' where the module
    gives None: sd's stub allows it, and none of Designer 16's 85 gives it (the functions category's facts; REVIEW.md
    HLP-241)."""

    sd_definition: SDDefinition
    label: str
    description: str


def _function_definitions() -> dict[str, _FunctionDefinition]:
    """Designer's function nodes, the sbs::function module's definitions, by id ('sbs::function::add'): what
    list_atomic lists for search_nodes, and describe_node describes."""
    module = _APP.getModuleMgr().getModuleFromId('sbs::function')
    found = module.getDefinitions() if module is not None else None
    # sd's getDefinitions() gives None when Designer sets no array, as getTypes() does (REVIEW.md HLP-248)
    return {d.getId(): _FunctionDefinition(d, d.getLabel() or '', d.getDescription() or '') for d in found or []}


def _value(owner: SDNode | SDGraph, prop: SDProperty) -> SDValue:
    """The value of `prop`, a parameter of a node or a graph. sd types it as optional. A parameter always has one."""
    return cast(SDValue, owner.getPropertyValue(prop))


def _xy(v: float2) -> tuple[float, float]:
    """A float2's x and y: a position, a size. sd types neither, as they are ctypes c_float fields, read as float."""
    return v.x, v.y


def _size_property(owner: SDNode | SDGraph) -> SDProperty:
    """The $outputsize parameter of a compositing node or graph, which every one has."""
    return cast(SDProperty, owner.getPropertyFromId('$outputsize', SDPropertyCategory.Input))


def _annotation_text(node: SDNode, key: str) -> str | None:
    """A node's text annotation, such as an output's 'identifier' or 'label'; None without one."""
    from sd.api.sdvaluestring import SDValueString

    value = cast(SDValueString | None, node.getAnnotationPropertyValueFromId(key))
    return value.get() if value is not None else None


def _usage_names(tags: SDValue | None) -> list[str]:
    """The names of the usage tags in a node's 'usages' annotation, an output's ('baseColor', 'normal'); none without
    the annotation. `tags` is what getAnnotationPropertyValueFromId('usages') returns: an SDValueArray of SDValueUsage."""
    from sd.api.sdarray import SDArray
    from sd.api.sdvaluearray import SDValueArray
    from sd.api.sdvalueusage import SDValueUsage

    if tags is None:
        return []
    array = cast(SDArray[SDValueUsage], cast(SDValueArray, tags).get())
    # SDValueUsage.get()'s type allows None, which raises AttributeError here
    return [array.getItem(i).get().getName() for i in range(array.getSize())]  # type: ignore[union-attr]


def _texture(node: SDNode, prop: SDProperty) -> SDTexture | None:
    """The texture a node's output `prop` holds, computed; None when it holds none."""
    value = cast(SDValueTexture | None, node.getPropertyValue(prop))
    return value.get() if value is not None else None


def _qt_app() -> QtWidgets.QApplication:
    """Designer's QApplication, always there. PySide's stubs give instance() as a QCoreApplication or None."""
    return cast(QtWidgets.QApplication, QtWidgets.QApplication.instance())


def _menu(action: QtGui.QAction) -> QtWidgets.QMenu:
    """The menu an action opens. PySide's stubs type menu() as a QObject. The callers' actions open a menu."""
    return cast(QtWidgets.QMenu, action.menu())


# What a function keeps referenced while it uses Designer's Qt objects, whose wrappers go stale once no Python reference
# is left (GUIDE.md, Designer UI): widgets, menus' actions, and None for a popup that wasn't open
Kept = QtWidgets.QWidget | QtGui.QAction | None
