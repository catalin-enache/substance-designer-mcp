"""Opening, saving and closing packages (never a Designer library package) and exporting outputs."""

from .core import (
    _APP,
    _BY_A_SCRIPT,
    _FUNCTION_FILES,
    _PM,
    APIException,
    SDNode,
    SDPackage,
    SDPropertyCategory,
    SDSBSCompGraph,
    SDTexture,
    _address,
    _annotation_text,
    _current_graph,
    _graph_name,
    _is_library_file,
    _is_library_package,
    _library_refusal,
    _names_at,
    _open_graphs,
    _output_nodes,
    _package_name,
    _path_to_save,
    _refuse_unsaved_dependencies,
    _same_package,
    _shown_as,
    _texture,
    cast,
    find_graph,
    os,
)
from .describe import _gives_a_value
from .graph_inputs import _saved_package


def _package_of(
    identifier: str | None, refused: str = 'not saving it (saving it elsewhere would re-point the loaded library)'
) -> tuple[SDPackage, SDSBSCompGraph | None]:
    """The package to save or close, and the graph that named it, None for a file: never one of Designer's own library
    packages, which saving would overwrite in Designer's install folder. `refused` says what the refusal doesn't do. A
    .sbs file no open user package has is refused as such, not as a graph's name (REVIEW.md HLP-393)."""
    pkg: SDPackage | None
    g: SDSBSCompGraph | None
    if not identifier:
        g = find_graph(None)
        pkg = g.getPackage()
    else:
        pkg = g = None
        for p in _PM.getUserPackages():
            if os.path.normpath(p.getFilePath() or '') == os.path.normpath(os.path.expanduser(identifier)):
                pkg = p
                break
        if pkg is None:
            if identifier.lower().endswith('.sbs'):
                raise RuntimeError('No open user package has the file %s.' % identifier)
            g = find_graph(identifier)
            pkg = g.getPackage()
    if _is_library_package(pkg):
        raise _library_refusal("%s belongs to Designer's library; %s" % (pkg.getFilePath(), refused))
    return pkg, g


# the elements of a package's file that name a function in them: the child holding each one's name, and what goes before
_NAMED_BY = {
    'group': ('identifier', '/'),  # a folder: with the graph or the function graph in it, its path
    'graph': ('identifier', '/'),
    'function': ('identifier', '/'),
    'compNode': ('uid', '/'),
    'paramsGraphData': ('uid', '/'),  # the parameter set of an FX-Map's inner node, which _lost_calls names
    'parameter': ('name', '.'),
}
# the $ parameters, as the file names them. The randomseed of an FX-Map's inner node isn't one
_DOLLAR_PARAMETERS = ('outputsize', 'format', 'pixelsize', 'pixelratio', 'tiling', 'randomseed')


def _lost_calls(pkg: SDPackage) -> list[str]:
    """'<caller> calls <function graph>' for each call in the package's file, as last saved, that is lost once the file is
    opened again. The caller's graph is named by _names_at. Such a call holds the function graph's address with a
    dependency that the file doesn't hold (REVIEW.md HLP-439). Designer writes the package as a dependency of itself
    only while a call made right (_new_function_graph) is there, or when the file it opened had it. None of the calls
    in Designer's own library, 549 files, reads as lost (a probe, not a check)."""
    saved = _saved_package(pkg)
    held = {uid.get('v') for uid in saved.iterfind('dependencies/dependency/uid')} | {''}  # '' for a text, no address
    texts = saved.iter('constantValueString')
    lost = [text for text in texts if text.get('v', '').partition('?dependency=')[2] not in held]
    above = {child: parent for parent in saved.iter() for child in parent} if lost else {}
    # the id of an FX-Map's inner node, by its parameter set's (one of the nodes sharing the set)
    inner = saved.iter('paramsGraphNode')
    node_of = {s.get('v'): uid.get('v') for n in inner for s in n.iterfind('data') for uid in n.iterfind('uid')}
    said = []
    for text in lost:
        if above[above[text]].tag != 'funcData':
            continue  # a bitmap's address, not a call
        path, where, at = '', '', text
        while at in above:
            at = above[at]
            if at.tag in _NAMED_BY:
                child, before = _NAMED_BY[at.tag]
                name = at.find(child)
                value = name.get('v', '') if name is not None else ''
                if at.tag == 'paramsGraphData':
                    value = node_of.get(value) or value
                elif (
                    at.tag == 'parameter' and value in _DOLLAR_PARAMETERS and above[above[at]].tag != 'paramsGraphData'
                ):
                    before += '$'
                if child == 'identifier':
                    path = before + value + path
                else:
                    where = before + value + where
        called = text.get('v', '').removeprefix('pkg:///').partition('?')[0]
        said.append(('pkg://' + path, '%s calls %s' % (where, called)))
    names = _names_at(pkg, {address for address, _ in said})
    return [names[address] + call for address, call in said]


def _lost_calls_line(pkg: SDPackage) -> str:
    """What a tool that saved the package says of _lost_calls, '' for none. It fits every call that _lost_calls can name,
    so it gives no cause, and it holds too once the file has been opened again (REVIEW.md HLP-442, SRV-446). Its "then"
    is for a call made since the file was opened, which set_function on its caller doesn't mend before (measured)."""
    lost = _lost_calls(pkg)
    if not lost:
        return ''
    return (
        'WARNING: opened again, this file loses these calls of function graphs: %s. Give each caller its function again '
        "then: its expression with set_function, or with set_fx_map in an FX-Map, and in Designer for a graph's own "
        "parameter. Both tools call the package's own function graphs and those of %s, %s and %s in Designer's library, "
        'and no others.' % (', '.join(lost), *_FUNCTION_FILES)
    )


def save_package(identifier: str | None = None, path: str | None = None) -> None:
    """identifier: a graph's identifier or address, or a package file path (default: graph open in the UI)."""
    pkg, _ = _package_of(identifier)
    _refuse_unsaved_dependencies(pkg)
    if path:
        path = _path_to_save(path, "the package wasn't saved")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        _PM.savePackageAs(pkg, path)
        print('saved package as', path)
    else:
        if not pkg.getFilePath():
            raise RuntimeError('package was never saved; pass a path')
        _PM.savePackage(pkg)
        print('saved', pkg.getFilePath())
    if line := _lost_calls_line(pkg):
        print(
            line
            + " The guide's section Input values and function graphs says how to keep, before the package is closed, "
            'a call made or brought back by an Undo since it was opened.'
        )


def _load_package(path: str) -> SDPackage:
    """The package of the .sbs file `path`, loaded. For a file it can't read, Designer raises nothing, opens no dialog and
    gives None ("designer facts", save): a RuntimeError here. With reloadIfModified True, its default, it reloads a
    package open with unsaved changes and drops them in silence (the same check), so this passes False."""
    # sd's annotation leaves the None out
    pkg = cast(SDPackage | None, _PM.loadUserPackage(path, reloadIfModified=False))
    if pkg is None:
        raise RuntimeError(
            "Designer couldn't read %s, so nothing was opened: the file may be broken, closed to it, or saved by a newer "
            'Designer than this one (%s).' % (path, _APP.getVersion())
        )
    return pkg


def _is_its_package(pkg: SDPackage | None, file: str) -> bool:
    """Whether `pkg`, which Designer gives for the file `file`, is that file's package ('' for a never-saved one). For a
    file that is gone, Designer also gives an open package whose own file is gone ("designer facts", save): there the
    paths decide."""
    if pkg is None:
        return False
    return not file or os.path.exists(file) or os.path.normpath(pkg.getFilePath()) == os.path.normpath(file)


def _with_used(pkg: SDPackage) -> list[SDPackage]:
    """`pkg`, then the packages it uses, directly or through others, each once. Without Designer's library packages, which
    use only each other, nor the dependencies for which Designer has no package, their file gone or broken. A package that
    Designer gives for a missing file (_is_its_package) is one of them: unloaded, it stays loaded too (measured)."""
    found = [pkg]
    for user in found:  # it grows as the loop goes
        for used in (d.getPackage() for d in user.getDependencies()):
            if used is not None and not any(_same_package(used, p) for p in found) and not _is_library_package(used):
                found.append(used)
    return found


def _files_not_found(pkg: SDPackage) -> list[str]:
    """The files missing for `pkg`, or for a package it uses, directly or through others, each once: a package's that
    Designer can't find or read, and a resource's that is gone, such as a linked image's. A resource's file that is there
    isn't read. Designer opens `pkg` without them, with no dialog ("designer facts", save)."""
    missing: list[str] = []
    for user in _with_used(pkg):
        missing += [f for r in user.getChildrenResources(True) if (f := r.getFilePath()) and not os.path.exists(f)]
        missing += [
            d.getFilePath() for d in user.getDependencies() if not _is_its_package(d.getPackage(), d.getFilePath())
        ]
    return list(dict.fromkeys(missing))


def open_package(path: str) -> None:
    """Open the .sbs file `path` and print its graphs with their addresses, the files missing for it (_files_not_found),
    and the graphs of other open packages that have their names. A copy of an open package's file opens beside it: the
    two share their UID, but edits, computes, Undo and saves keep them apart ("designer facts", save). Only the tools'
    names and addresses don't, which the last line says. A file open already is left as it is. One loaded only for
    another package opens as Designer holds it: its file isn't read again (REVIEW.md HLP-452). Refused: a file that isn't
    a .sbs, one of Designer's library, one that isn't there or that Designer can't read."""
    if not path.lower().endswith('.sbs'):
        by_a_script = _BY_A_SCRIPT % 'open a .sbsar' if path.lower().endswith('.sbsar') else ''
        raise RuntimeError("%s isn't a .sbs file, so nothing was opened%s." % (path, by_a_script))
    if _is_library_file(path):
        raise _library_refusal("%s belongs to Designer's library; not opening it" % path)
    # Designer finds a package by any spelling of its file's path, through a link or in another case, and one loaded only
    # as another package's dependency too, which isn't among the user packages (measured)
    pkg = _PM.getUserPackageFromFilePath(path)
    if not _is_its_package(pkg, path):
        pkg = None
    there = os.path.isfile(path)
    if pkg is not None and any(_same_package(p, pkg) for p in _PM.getUserPackages()):
        again = "Its file wasn't read again: to go back to what the file holds, close_package it, then open it again."
        print(
            '%s is open already%s. %s'
            % (
                pkg.getFilePath(),
                ', with unsaved changes' if pkg.isModified() else '',
                again if there else 'There is no file there any more.',
            )
        )
    elif not there:
        raise RuntimeError('There is no file %s, so nothing was opened.' % path)
    elif pkg is not None:
        pkg = _load_package(path)
        print(
            "%s is open now%s. Designer had loaded it already for another package, so its file wasn't read again."
            % (pkg.getFilePath(), ', with unsaved changes' if pkg.isModified() else '')
        )
    else:
        pkg = _load_package(path)
        changed = ', with unsaved changes already, as when Designer updates a file of an older format'
        print('opened %s%s' % (pkg.getFilePath(), changed if pkg.isModified() else ''))
    opened = _open_graphs()
    graphs = [g for g in opened if _same_package(g.getPackage(), pkg)]
    names = {g.getIdentifier() for g in graphs}
    print(
        '\n'.join('graph %s: %s' % (g.getIdentifier(), _address(g)) for g in graphs) or 'it holds no compositing graph'
    )
    if missing := _files_not_found(pkg):
        print(
            "WARNING: Designer can't find or read these files, which the package, or one it uses, needs: "
            + ', '.join(missing)
        )
    others = [
        '%s in %s' % (_address(g), _package_name(g.getPackage()))
        for g in opened
        if g.getIdentifier() in names and not _same_package(g.getPackage(), pkg)
    ]
    if others:
        print(
            'WARNING: other open packages have graphs of these names too: %s. A call naming one takes the graph in '
            "Designer's editor, else is refused. Give the graph's address, or, where two have one address too, "
            'close_package one of the two by its file.' % ', '.join(others)
        )


def _package_said(pkg: SDPackage) -> str:
    """A package as close_package names it: its file, or for one never saved its graphs and UID."""
    if pkg.getFilePath():
        return pkg.getFilePath()
    graphs = [repr(r.getIdentifier()) for r in pkg.getChildrenResources(True) if isinstance(r, SDSBSCompGraph)]
    return 'a never-saved package holding %s (UID %s)' % (', '.join(graphs) or 'no graph', pkg.getUID())


def _refuse_in_use(pkg: SDPackage, refused: str) -> None:
    """Refuse a package that an open one uses, directly or through others, naming each: unloaded, it stays loaded for them
    (GUIDE.md, Packages and files), so its file isn't read again (REVIEW.md SRV-463). `refused` says what isn't done,
    and why."""
    users = ' and '.join(
        _package_said(p) for p in _PM.getUserPackages() if any(_same_package(u, pkg) for u in _with_used(p)[1:])
    )
    if users:
        raise RuntimeError('%s is used by %s, so %s. Close %s first.' % (_package_said(pkg), users, refused, users))


def _dropped(pkg: SDPackage) -> str:
    """What closing `pkg` dropped, as close_package says it."""
    if not pkg.getFilePath():
        return 'dropping all of it, as it had no file'
    if not os.path.exists(pkg.getFilePath()):
        return 'dropping all of it, as its file is gone'
    return 'dropping its unsaved changes' if pkg.isModified() else 'which had no unsaved changes'


def close_package(identifier: str | None = None) -> None:
    """Close the package of a graph or of a file (default: the graph open in the UI), every open copy of its file, as it
    is: unsaved changes are dropped, with no dialog. Refuses:

    - a library package (_package_of);
    - a package that isn't a user package, as one whose graph the editor shows, opened from an instance while the
      package is loaded only as the instance's package's dependency (REVIEW.md HLP-392);
    - a package another open package uses, saved or not (the user's decision, 2026-12-11; REVIEW.md HLP-391). Unloaded,
      it would leave the user packages but stay loaded as that package's dependency (GUIDE.md, Packages and files;
      REVIEW.md HLP-394, HLP-395). The user kept this a refusal, not a warning, on 2026-12-29.

    Each package is unloaded once, from one listing: unloading a package twice crashed Designer (describe.py,
    _unload_new_packages). Everything said is read before the first unload."""
    pkg, _ = _package_of(identifier, 'not closing it')
    closing = [p for p in _PM.getUserPackages() if _same_package(p, pkg)]
    name = _package_said(pkg)
    if not closing:
        raise RuntimeError(
            "%s isn't one of the open user packages, so nothing was closed. Designer has it loaded only as another "
            "package's dependency." % name
        )
    _refuse_in_use(pkg, "it wasn't closed. Closed, it would stay loaded as their dependency, outside the user packages")
    closed = name if len(closing) == 1 else 'one of the %d open copies of %s' % (len(closing), name)
    said = ['closed %s, %s' % (closed, _dropped(p)) for p in closing]
    shown = _current_graph()
    if shown is not None and _same_package(shown.getPackage(), pkg):
        said.append("the graph in Designer's editor, %s, was closed: the editor shows no graph now" % _shown_as(shown))
    for p in closing:
        _PM.unloadUserPackage(p)
    print('\n'.join(said))


def _output_ident(node: SDNode, i: int) -> str:
    try:
        name = _annotation_text(node, 'identifier')
    except (Exception, APIException):
        name = None
    return name if name is not None else 'output_%d' % i


def _output_textures(outputs: list[tuple[str, SDNode]]) -> list[tuple[str, SDTexture | None]]:
    found: list[tuple[str, SDTexture | None]] = []
    for ident, node in outputs:
        for prop in node.getProperties(SDPropertyCategory.Output):
            found.append((ident, _texture(node, prop)))
    return found


def export_outputs(
    identifier: str | SDSBSCompGraph | None, out_dir: str, names: list[str] | None = None, ext: str = 'png'
) -> None:
    """Compute the graph in Designer and save each output node's texture as <identifier>.<ext>. With the graph open in
    the editor and an output node added right after the node feeding it was measured, the compute sometimes gave it no
    texture: so a second compute, only then (REVIEW.md HLP-100, HLP-101). That came from the plugin starting the job at
    once after the one before; it now waits first (REVIEW.md PLG-38), and the second compute stays as a defence. An
    output node that a value feeds, such as a Value Processor's, holds that value and no texture: a line of the result
    names it, or the error when nothing was saved."""
    g = find_graph(identifier)
    out_dir = os.path.abspath(os.path.expanduser(out_dir))
    os.makedirs(out_dir, exist_ok=True)
    every = [(_output_ident(node, i), node) for i, node in enumerate(_output_nodes(g))]
    outputs = [(ident, node) for ident, node in every if not names or ident in names]
    # two outputs with one name would write one file, and the first would be lost (REVIEW.md HLP-34);
    # names differing only in case too, on the usual macOS and Windows file systems (HLP-36)
    idents = [ident for ident, _ in outputs]
    folded = [ident.lower() for ident in idents]
    twice = sorted({ident for ident in idents if folded.count(ident.lower()) > 1})
    if twice:
        raise RuntimeError(
            'several output nodes are named %s (file names ignore case); give each its own '
            'identifier' % ', '.join(twice)
        )
    values = [
        ident for ident, node in outputs if any(map(_gives_a_value, node.getProperties(SDPropertyCategory.Output)))
    ]
    outputs = [(ident, node) for ident, node in outputs if ident not in values]
    g.compute()
    textures = _output_textures(outputs)
    if any(texture is None for _, texture in textures):
        g.compute()
        textures = _output_textures(outputs)
    saved = []
    no_image = []  # an unconnected output still computes one (REVIEW.md HLP-48)
    for ident, texture in textures:
        if texture is None:
            no_image.append(ident)
            continue
        path = os.path.join(out_dir, '%s.%s' % (ident, ext))
        texture.save(path)
        size = texture.getSize()
        saved.append('%s  %dx%d %s' % (os.path.basename(path), size.x, size.y, texture.getPixelFormat()))
    if not saved:
        # a typo-only request: say which outputs there are (REVIEW.md HLP-36)
        raise RuntimeError(
            'no outputs exported (names %r; the outputs: %s%s%s)'
            % (
                names,
                ', '.join(sorted(i for i, _ in every)) or 'none',
                '; computed no image: %s' % ', '.join(no_image) if no_image else '',
                '; one value, not an image: %s' % ', '.join(values) if values else '',
            )
        )
    print('exported %d file(s) of graph %r to %s:' % (len(saved), _graph_name(g), out_dir))
    print('\n'.join(saved))
    if no_image:
        print('computed no image, not exported: %s' % ', '.join(no_image))
    if values:
        print('one value, not an image, not exported (node_stats gives it): %s' % ', '.join(values))
    missing = [n for n in (names or []) if n not in idents]
    if missing:  # a typo in outputs= would otherwise go unnoticed (REVIEW.md HLP-34)
        print('no output named %s (the outputs: %s)' % (', '.join(missing), ', '.join(sorted(i for i, _ in every))))
