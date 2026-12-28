"""A function's nodes as the server reads them back (function_compiler.py's shape), and the text kept with them:
_held. describe_graph shows a function from them (describe_functions.py). set_function's `changes` are made in the text
shown, so its read gives them with the target, and its build compares them again (functions.py)."""

from .core import (
    Collection,
    SDGraph,
    SDNode,
    SDPackage,
    SDPropertyCategory,
    SDSBSFunctionGraph,
    Sequence,
    Shown,
    TypedDict,
    _address,
    _definition_id,
    _is_library_file,
    _library_definition,
    _nodes,
    _other_end,
    _output_nodes,
    _package_name,
    _type_ids,
    fmt,
)
from .kept_text import _kept_text

_INSTANCE = 'sbs::function::instance'


class _NodeRead(TypedDict):
    """A function's node as the server reads it (function_compiler.Node): its definition without `sbs::function::`;
    its output's types, joined by commas; its __constant__ as Designer holds it (fmt's raw), an instance's the function
    graph it calls (_constant_read); the index of the node feeding each connected input."""

    definition: str
    type: str
    constant: Shown
    inputs: dict[str, int]


class _NodesRead(TypedDict):
    """A function's nodes as the server reads them (function_compiler.Function): the output node's type, the nodes in
    getNodes()' order, the output node's index, and the text it was built from when one is kept in it (kept_text.py).
    samples and variables are left empty: same_function compares the nodes alone."""

    type: str
    nodes: list[_NodeRead]
    output: int
    samples: list[int]
    variables: list[str]
    text: str | None


class _Held(TypedDict):
    """A function as the server reads it, to show it or to change its text (function_shown.Held has the same
    keys): its nodes and the text kept in it, or None and why; and each node's identifier."""

    function: _NodesRead | None
    ids: list[str]
    why: str | None


def _held(fg: SDGraph, pkg: SDPackage) -> _Held:
    """The function `fg`, a node's or a function graph of `pkg`; without an output node, no nodes, and why."""
    nodes = _nodes(fg)
    function = _nodes_read(fg, nodes, pkg)
    why = None if function else 'it has no output node'
    return {'function': function, 'ids': [n.getIdentifier() for n in nodes], 'why': why}


def _nodes_read(fg: SDGraph, nodes: list[SDNode], pkg: SDPackage) -> _NodesRead | None:
    """`fg`'s `nodes` in the compiler's shape, its first output node the output, and the text kept in `fg`
    (kept_text.py); None without an output node."""
    outputs = _output_nodes(fg)
    if not outputs:
        return None
    place = {n.getIdentifier(): k for k, n in enumerate(nodes)}
    functions = _functions_to_call(nodes, pkg)  # read once
    read: list[_NodeRead] = [
        {
            'definition': _definition_id(n).removeprefix('sbs::function::'),
            'type': ','.join(_output_types(n)),
            'constant': _constant_read(n, pkg, functions),
            'inputs': {
                p.getId(): place[other.getIdentifier()]
                for p in n.getProperties(SDPropertyCategory.Input)
                if p.isConnectable()
                for other, _ in map(_other_end, n.getPropertyConnections(p))
            },
        }
        for n in nodes
    ]
    output = place[outputs[0].getIdentifier()]
    return {
        'type': read[output]['type'],
        'nodes': read,
        'output': output,
        'samples': [],
        'variables': [],
        'text': _kept_text(fg),
    }


def _constant_read(n: SDNode, pkg: SDPackage, functions: Collection[str]) -> Shown:
    """Node n's __constant__, its floats as Designer holds them in 32 bits (GUIDE.md, Functions: Reading one
    back); an instance's, which has none, the function graph it calls: one of `pkg`'s or of Designer's library as _called
    names it, given `functions`, another package's by its URL, which names none of those; None for a node with neither."""
    if _definition_id(n) == _INSTANCE:
        ref = n.getReferencedResource()
        return _called(n, pkg, functions) or (ref.getUrl() if ref is not None else None)
    held = n.getPropertyFromId('__constant__', SDPropertyCategory.Input)
    return fmt(n.getPropertyValue(held), raw=True) if held is not None else None


def _called(n: SDNode, pkg: SDPackage, functions: Collection[str]) -> str | None:
    """The function graph the instance node n calls: one of `pkg` by its name in `functions`, the names of the package's
    (_package_functions), and one of Designer's library by its definition, such as
    functions.sbs/Functions/Math/oneminus, as the server's compiler names both. None for an instance of another package's
    function graph."""
    ref = n.getReferencedResource()
    if not isinstance(ref, SDSBSFunctionGraph):
        return None
    if _package_name(ref.getPackage()) == _package_name(pkg):
        name = ref.getIdentifier()
        return name if name in functions else _address(ref)
    file = ref.getPackage().getFilePath()
    return _library_definition(file, _address(ref).removeprefix('pkg:///')) if _is_library_file(file) else None


def _package_functions(pkg: SDPackage) -> dict[str, SDSBSFunctionGraph]:
    """The package's function graphs, in its folders too, by name: the one lookup the reads and the builds use. A name is
    the identifier, or the address when several share that identifier, in different folders (REVIEW.md HLP-428)."""
    every = [r for r in pkg.getChildrenResources(True) if isinstance(r, SDSBSFunctionGraph)]
    identifiers = [f.getIdentifier() for f in every]
    return {i if identifiers.count(i) == 1 else _address(f): f for i, f in zip(identifiers, every, strict=True)}


def _functions_to_call(nodes: Sequence[SDNode], pkg: SDPackage) -> dict[str, SDSBSFunctionGraph]:
    """pkg's function graphs (_package_functions) for a reader of `nodes`, a function's. Empty when none of them is a
    call, as the lookup walks the whole package."""
    return _package_functions(pkg) if any(_definition_id(n) == _INSTANCE for n in nodes) else {}


def _shared_functions(nodes: Sequence[SDNode], pkg: SDPackage) -> set[str]:
    """The identifiers that several of pkg's function graphs have: `shared` of node_kind for `nodes`, a function's."""
    functions = _functions_to_call(nodes, pkg)
    return {f.getIdentifier() for name, f in functions.items() if name != f.getIdentifier()}


def _output_types(n: SDNode) -> list[str]:
    """The types a function node's output lists, by id: one once its inputs settle it (GUIDE.md, Functions: Types)."""
    return _type_ids(n.getPropertyFromId('unique_filter_output', SDPropertyCategory.Output))
