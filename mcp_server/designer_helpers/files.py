"""Package files: snapshot copies, and saving, unloading and reloading for edits the API can't
make."""

from .core import (
    _PM,
    SDPackage,
    SDSBSCompGraph,
    _address,
    _current_graph,
    _graph_at,
    _graph_name,
    _is_library_package,
    _library_refusal,
    _refuse_unsaved_dependencies,
    _same_package,
    find_graph,
    os,
)
from .save_export import _load_package, _lost_calls_line, _refuse_in_use


def save_package_copy(identifier: str | SDSBSCompGraph | None, path: str) -> None:
    """Write a copy of the graph's package to `path` without changing the package's own file
    path or saved state (saveCopyOfPackageAs)."""
    g = find_graph(identifier)
    pkg = g.getPackage()
    _refuse_unsaved_dependencies(pkg)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    _PM.saveCopyOfPackageAs(pkg, path)
    print('COPY=' + path)
    print('PACKAGE=' + (pkg.getFilePath() or ''))
    print('PACKAGE_UID=' + package_uid(pkg))
    print('GRAPH=' + _graph_name(g))
    print('ADDRESS=' + _address(g))


def package_uid(pkg: SDPackage) -> str:
    """The package's UID: what tells two unsaved packages apart (no file path) when their graphs
    share a name, as every new graph is "New_Graph" (REVIEW.md SRV-34). Not mHandle, which differs
    for every Python object wrapping the same package (measured)."""
    return str(pkg.getUID() or '')


def graph_in_file(path: str, address: str) -> SDSBSCompGraph:
    """The graph at this address in the open package saved at `path`: unlike find_graph, never another package's graph
    at the same address (REVIEW.md SRV-34)."""
    want = os.path.normpath(path)
    for pkg in _PM.getUserPackages():
        if os.path.normpath(pkg.getFilePath() or '') == want and (g := _graph_at(pkg, address)) is not None:
            return g
    raise RuntimeError('graph %r not found in the package %s' % (address, path))


def package_file_of(identifier: str | SDSBSCompGraph | None, save: bool = False) -> None:
    """Report the graph's package file (for edits the API can't make), what to call the graph, its address, by which the
    edit finds it in the file (REVIEW.md SRV-440), and what the editor shows of the package, if anything: the address of a
    graph (OPEN) or a function graph (OPEN_FUNCTION), or that it is a node's own function or an FX-Map's graph, which has
    no address (OPEN_OWN). With save, save the package first. Refused, with nothing saved: a package an open one uses."""
    g = find_graph(identifier)
    pkg = g.getPackage()
    if _is_library_package(pkg):
        # with no graph given, the editor's graph can be a library one: never edit Designer's own
        # files (REVIEW.md HLP-33)
        raise _library_refusal("Graph %r belongs to Designer's library; its file is not edited" % _graph_name(g))
    path = pkg.getFilePath()
    if not path:
        raise RuntimeError('the package has never been saved; save it first (the save_package tool, save_as=...)')
    _refuse_unsaved_dependencies(pkg)
    _refuse_in_use(
        pkg, "its file wasn't edited. Designer keeps a package in use loaded, so it wouldn't read the edited file"
    )
    if save:
        _PM.savePackage(pkg)
        if line := _lost_calls_line(pkg):
            print('LOST=' + line)
    current = _current_graph()
    if current is not None and not _same_package(current.getPackage(), pkg):
        current = None
    shown = _address(current) if current is not None else ''
    is_graph = isinstance(current, SDSBSCompGraph)
    print('FILE=' + path)
    print('GRAPH=' + _graph_name(g))
    print('ADDRESS=' + _address(g))
    print('OPEN=' + (shown if is_graph else ''))
    print('OPEN_FUNCTION=' + ('' if is_graph else shown))
    print('OPEN_OWN=' + ('yes' if current is not None and not shown else ''))


def unload_package_file(path: str) -> None:
    """Close every open copy of the package at `path` (its graph views are torn down when this
    call returns to Designer's event loop; load it again in a separate call)."""
    norm = os.path.normpath(path)
    matches = [p for p in _PM.getUserPackages() if os.path.normpath(p.getFilePath() or '') == norm]
    if any(p.isModified() for p in matches):
        # edited after the save that came before the file edit: never drop those changes
        raise RuntimeError(
            '%s has unsaved changes (made after it was saved for the edit); not unloading it. '
            'Save it and try again.' % path
        )
    count = 0
    for p in matches:
        _PM.unloadUserPackage(p)
        count += 1
    print('unloaded %d package(s): %s' % (count, path))


def load_package_file(path: str) -> None:
    _load_package(path)
    print('loaded', path)
