"""The functions of Designer's library as agents find them, pure Python, run on the server: the form that search_nodes
lists one in (signature), and describe_node's answer for one (described). Both come from what library_functions.py reads
in Designer's files, so neither needs a node, nor the library's package loaded in Designer."""

from collections.abc import Sequence
from itertools import pairwise
from typing import TypedDict

from function_compiler import Resource, called_bare, joined_with, library_call
from library_functions import library_functions, library_texts

NO_NODE = 'no node: a formula of set_function or set_fx_map calls it, as %s'
# as the package's function graph is what its bare name calls there (function_compiler.called_bare)
IN_FULL = ', or as %s where the package has a function graph of that name'
READS = '%sreads %s, which another library function may write'
WRITES = 'writes %s, which a library function computed later can read'
HIDDEN = '(hidden in the library)'  # as the helpers' refusals mark a graph (designer_helpers/library.py, _definitions)


class FunctionNamed(TypedDict):
    """What the helpers' describe_node prints after LIBRARY_FUNCTION= for a function of Designer's library
    (designer_helpers/describe.py, which prints the same keys): the folder of the library's packages, the function's
    definition, and the user's own graphs and function graphs of its identifier."""

    library: str
    definition: str
    users: list[str]


def signature(definition: str, function: Resource) -> str:
    """The library function as a formula calls it, with its types: `oneminus(x: float) -> float`. A `?` follows an input
    that the call may leave out. One that can't be read gives why."""
    name = definition.rpartition('/')[2]
    if function.unread:
        return "%s: can't be read: %s" % (name, function.unread)
    given = ('%s%s: %s' % (i, '?' * (i in function.optional), type_) for i, type_ in function.inputs.items())
    return '%s -> %s' % (library_call(name, given, called_bare(name, (), None)), function.output)


def described(read: FunctionNamed) -> str:
    """describe_node's answer for a function of Designer's library: its definition, label and description, how a formula
    calls it, its output and inputs, and what it does that its caller must know of (library_functions.py)."""
    definition = read['definition']
    function, text = library_functions(read['library'])[definition], library_texts(read['library'])[definition]
    name = definition.rpartition('/')[2]
    head = "function of Designer's library " + definition
    head += ' "%s"' % text.label if text.label else ''
    head += ' ' + HIDDEN if text.hidden else ''
    lines = [head + (': ' + text.description if text.description else '')]
    if function.unread:
        lines.append("it can't be read, so no formula can call it: " + function.unread)
    else:
        bare, in_full = called_bare(name, (), None), library_call(name, function.inputs, bare=False)
        call = library_call(name, function.inputs, bare)
        lines.append(NO_NODE % call + (IN_FULL % in_full if bare else ''))
        lines += ['output: %s' % function.output, *_inputs(function, text.inputs), *_effects(function)]
    if read['users']:
        own = "the user's own %s has this name too, and isn't the one described here"
        lines.append(own % ', '.join(read['users']))
    return '\n'.join(lines)


def _inputs(function: Resource, texts: dict[str, tuple[str, str]]) -> list[str]:
    """The lines on the function's inputs, each as describe_node gives a node's: its type, label and description."""
    if not function.inputs:
        return ['inputs: none']
    lines = ['inputs:']
    for name, type_ in function.inputs.items():
        label, description = texts[name]
        line = '  %-28s %s' % (name, type_) + (' "%s"' % label if label else '')
        lines.append(line + (', may be left out' if name in function.optional else ''))
        lines += ['      ' + description] if description else []
    after = next((following for i, following in pairwise(function.inputs) if i in function.optional), None)
    return [*lines, 'an input after one left out is given by its name, as %s=...' % after] if after else lines


def _effects(function: Resource) -> list[str]:
    """The lines on what the function does that its inputs and output don't show, with what those it calls do."""
    read: dict[str | None, list[str]] = {}  # the variables, by the input in whose place it reads them
    for event in function.trace:
        if event.kind == 'read':
            read.setdefault(event.unless, []).append(event.name)
    lines = [
        READS % ('when the call leaves out %s, ' % unless if unless else '', _variables(names))
        for unless, names in read.items()
    ]
    written = dict.fromkeys(event.name for event in function.trace if event.kind == 'write')
    lines += [WRITES % _variables(list(written))] if written else []
    lines += ["reads Designer's %s" % joined_with(function.variables, 'and')] if function.variables else []
    lines += ['holds a loop'] if function.loops else []
    return lines + (['may draw a rand'] if function.rand else [])


def _variables(names: Sequence[str]) -> str:
    """'the variable p', 'the variables p and v_color'."""
    return 'the variable%s %s' % ('s' if len(names) > 1 else '', joined_with(names, 'and'))
