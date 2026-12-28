"""The functions of Designer's own library, as a formula calls them: pure Python, run on the server.

library_functions(folder) reads them from Designer's files, the package files FILES of its `packages` folder, whose path
the helpers' reads give. It loads no package in Designer: a build loads the file of a function it calls
(designer_helpers/functions.py). What a function does is worked out through the functions it calls, in its own file and
in others, so a formula's compiler needs only the function itself (function_compiler.Resource):
- whether it holds a loop, may draw a `rand`, and which of Designer's variables it reads;
- the inputs it tests with an isdefined node, which a call may leave out. No function hands one it doesn't test to a
  function that does (a scan of Designer 16.1's three files);
- the variables it shares with its caller (Event). Designer shares a variable between a function and the function graphs
  it calls, so a function that sets `p` sets its caller's too, and one that reads `p` without setting it reads its
  caller's. An `ifelse` on an isdefined node is how the library's functions read a variable in place of an input left
  out: `ifelse(isdefined p_input, p_input, p)`. One on a variable gives it a value of its own when nothing wrote it, so
  that read isn't reported.

A file or a function that can't be read, as a later Designer's may be, stops no formula: it is kept with the reason
(Resource.unread), which a call that asks for it gets (function_compiler.py).

library_texts(folder) gives what the same files say of each function for whoever looks for one (library_listing.py).

shared_variables() says what the functions a formula calls share, in lines of the result of the tools that build it.
overwritten_by_callers() says what a function graph changed to write a variable does to the functions calling it.
Designer shares the variables between the functions of one node's parameters too, and in an FX-Map with those of the
nodes below it, not of a sibling (GUIDE.md, FX-Maps, A variable of its own). The lines on one function say only that
another of the node or FX-Map can read them, as the others aren't read.

Both follow the order Designer computes a function in (_events). It computes each node once, when a node reading it
first needs it, and a call's argument when the function called first reads that input. So a function that sets `p` and
then reads its input moves the shape given there (measured on 3d_sdf_transform_offset: the functions category,
check_a_library_function_computes_its_argument_after_it_writes)."""

import os
import xml.etree.ElementTree as ET
from collections.abc import Collection, Iterable, Mapping, Sequence
from functools import cache
from typing import NamedTuple

from function_compiler import (
    DEFINITIONS,
    Event,
    Function,
    Node,
    Resource,
    is_library,
    joined_with,
    written_by,
)
from sbs_xml import TYPES, flat, graphs_in, text_at

# the files whose function graphs a formula calls. Another library file's are read only when one of these calls them
FILES = ('functions.sbs', 'functions_hash.sbs', '3d_functions.sbs')
WRITTEN = 'Variables written, which a library function computed later can read: %s.'
READ = '%s reads the variable%s %s, %s, and nothing in %s writes %s before it%s: it reads what %s, or %s.'
# a formula reads its own graph inputs before the functions it calls (function_compiler.py, _save_the_overwritten)
INPUT_WRITTEN = 'Another function of this node or FX-Map that reads the graph input %s can get the value written.'
NOW_WRITTEN = '%s now writes %s, and %s call%s it. Read there, the graph input %s can give the value written.'


class _UnreadError(Exception):
    """Why a file or a function of the library can't be read."""


class LibraryText(NamedTuple):
    """What a library file says of a function: its label, its description, the group Designer's library shows it in (its
    tags), whether Designer hides it from its library, and the label and the description of each input, by name. A text
    the file doesn't give is ''."""

    label: str
    description: str
    group: str
    hidden: bool
    inputs: dict[str, tuple[str, str]]


def library_functions(folder: str) -> Mapping[str, Resource]:
    """The function graphs of FILES in `folder`, by definition: the file and the function's path in it, such as
    functions.sbs/Functions/Math/oneminus. A file that can't be read has one, under its name alone, whose `unread` says
    why."""
    return _read(folder)[0]


def library_texts(folder: str) -> Mapping[str, LibraryText]:
    """The texts of the functions of library_functions, by definition: none for a file that can't be read."""
    return _read(folder)[1]


@cache
def _read(folder: str) -> tuple[dict[str, Resource], dict[str, LibraryText]]:
    """The functions and the texts, which one reading of the files gives."""
    library = _Library(folder)
    found: dict[str, Resource] = {}
    texts: dict[str, LibraryText] = {}
    for file in FILES:
        try:
            functions = library.file(file).functions
        except _UnreadError as e:
            found[file] = _unread(str(e))
        else:
            found |= {name: library.resource(name) for name in functions}
            texts |= {name: _text(function) for name, function in functions.items()}
    return found, texts


def _text(function: ET.Element) -> LibraryText:
    given = function.iterfind('paraminputs/paraminput')
    hidden = text_at(function, 'attributes/hideInLibrary') == '1'
    group = text_at(function, 'attributes/tags')
    return LibraryText(*_texts(function), group, hidden, {text_at(i, 'identifier'): _texts(i) for i in given})


def _texts(element: ET.Element) -> tuple[str, str]:
    """The label and the description of `element`, a function or an input."""
    return text_at(element, 'attributes/label'), flat(text_at(element, 'attributes/description'))


def _unread(why: str) -> Resource:
    """A function that can't be read, for the reason `why`: nothing says that it doesn't draw a `rand`."""
    return Resource({}, None, (), rand=True, unread=why)


class _File(NamedTuple):
    """A library file: the files it uses, itself too, by the number its calls give, and its functions, by definition."""

    used: dict[str, str]
    functions: dict[str, ET.Element]


def _file_read(folder: str, file: str) -> _File:
    path = os.path.join(folder, file)
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError) as e:
        raise _UnreadError('%s: %s' % (path, e.strerror if isinstance(e, OSError) else e)) from None
    used = ((text_at(d, 'uid'), text_at(d, 'filename')) for d in root.iterfind('dependencies/dependency'))
    return _File(
        {uid: file if name == '?himself' else name.removeprefix('sbs://') for uid, name in used},
        {'%s/%s' % (file, path): f for path, f in graphs_in(root, tag='function')},
    )


class _Library:
    """Designer's library files in `folder`, each read when first needed, and their functions."""

    def __init__(self, folder: str) -> None:
        self.folder = folder
        self.files: dict[str, _File] = {}
        self.resources: dict[str, Resource] = {}

    def file(self, file: str) -> _File:
        if file not in self.files:
            self.files[file] = _file_read(self.folder, file)
        return self.files[file]

    def resource(self, name: str) -> Resource:
        """The function `name`, with what those it calls do counted as its own."""
        if name not in self.resources:
            try:
                self.resources[name] = self._read(name)
            except _UnreadError as e:
                self.resources[name] = _unread(str(e))
            except KeyError as e:  # the number of a type that TYPES lacks, or a function that its file lacks
                self.resources[name] = _unread("it names %s, which this server doesn't know" % e)
        return self.resources[name]

    def _read(self, name: str) -> Resource:
        file = self.file(name.partition('.sbs/')[0] + '.sbs')
        function = file.functions[name]
        given = function.iterfind('paraminputs/paraminput')
        inputs = {text_at(i, 'identifier'): TYPES[text_at(i, 'type')] for i in given}
        nodes, output = _nodes(function, file.used)
        called = {str(n['constant']): self.resource(str(n['constant'])) for n in nodes if n['definition'] == 'instance'}
        for definition, resource in called.items():
            if resource.unread:
                raise _UnreadError("it calls %s, which can't be read: %s" % (definition, resource.unread))
        kinds = {n['definition'] for n in nodes}
        read = {str(n['constant']) for n in nodes if n['definition'].startswith('get_')}
        tested = {n['constant'] for n in nodes if n['definition'] == 'isdefined'}
        return Resource(
            inputs,
            TYPES[text_at(function, 'type')],
            (),
            variables=tuple(
                sorted({v for v in read if v.startswith('$')}.union(*(r.variables for r in called.values())))
            ),
            loops='while' in kinds or any(r.loops for r in called.values()),
            rand='rand' in kinds or any(r.rand for r in called.values()),
            optional=tuple(i for i in inputs if i in tested),
            trace=tuple(dict.fromkeys(done.event for done in _events(nodes, output, inputs, called))),
        )


def _nodes(function: ET.Element, used: Mapping[str, str]) -> tuple[list[Node], int]:
    """The nodes of `function`, and the index of its output node, `used` its file's (_File). Of their constants, only the
    names are read: a variable's, an input's, or the definition of the function an instance node calls."""
    body = function.findall('paramValue/dynamicValue/paramNodes/paramNode')
    places = {text_at(n, 'uid'): k for k, n in enumerate(body)}
    nodes: list[Node] = []
    for n in body:
        constant = text_at(n, 'funcDatas/funcData/constantValue/constantValueString')
        if text_at(n, 'function') == 'instance':
            path, _, uid = constant.partition('?dependency=')
            constant = '%s/%s' % (used[uid], path.removeprefix('pkg:///'))
        links = n.iterfind('connections/connection')
        fed = {text_at(link, 'identifier'): places[text_at(link, 'connRef')] for link in links}
        type_ = TYPES.get(text_at(n, 'type'), '')
        nodes.append({'definition': text_at(n, 'function'), 'type': type_, 'constant': constant, 'inputs': fed})
    output = text_at(function, 'paramValue/dynamicValue/rootnode')
    if not output:
        raise _UnreadError('it has no output node')
    return nodes, places[output]


class _Done(NamedTuple):
    """An event of a function's own, or of a function it calls, `by`; and the input that a call of that one leaves out, in
    whose place it reads the variable."""

    event: Event
    by: str | None = None
    left_out: str | None = None


def _events(
    nodes: Sequence[Node], output: int, inputs: Collection[str], functions: Mapping[str, Resource]
) -> list[_Done]:
    """What the function of `nodes` and `output`, with `inputs`, does with what it shares with its caller, in the order
    Designer computes it: each read of an input, and each read of a variable that nothing wrote before it, and each
    write. `functions` are those it calls. Both sides of a condition are taken as computed, so a write on one counts as
    made for what follows it."""
    done: list[_Done] = []
    written: set[str] = set()
    computed: set[int] = set()
    waiting: list[int | _Done] = [output]
    while waiting:
        step = waiting.pop()
        if isinstance(step, _Done):
            if step.event.kind == 'write':
                written.add(step.event.name)
            if step.event.kind != 'read' or step.event.name not in written:
                done.append(step)
        elif step not in computed:
            computed.add(step)
            waiting += reversed(_steps(nodes, step, inputs, functions))
    return done


def _steps(
    nodes: Sequence[Node], k: int, inputs: Collection[str], functions: Mapping[str, Resource]
) -> list[int | _Done]:
    """What computing node `k` runs, in order: the nodes feeding it, and its own events."""
    definition, name, fed = nodes[k]['definition'], str(nodes[k]['constant']), nodes[k]['inputs']
    if definition == 'instance':
        return _call_steps(name, fed, functions)
    if definition.startswith('get_'):
        return [_Done(event)] if (event := _got(nodes[k], inputs)) else []
    if definition == 'set':
        return [fed['value'], _Done(Event('write', name))]
    condition = nodes[fed['condition']] if definition == 'ifelse' and 'condition' in fed else None
    if condition and condition['definition'] == 'isdefined':
        tested, otherwise = str(condition['constant']), fed['elsepath']
        if tested not in inputs:
            return [otherwise]
        event = _got(nodes[otherwise], inputs)
        if event and event.kind == 'read':
            return [fed['ifpath'], _Done(event._replace(unless=tested))]
    order = DEFINITIONS[definition].inputs if definition in DEFINITIONS else fed
    return [fed[i] for i in order if i in fed]


def _got(node: Node, inputs: Collection[str]) -> Event | None:
    """The event of `node`, a get node; None for another node, and for one that reads one of Designer's variables."""
    name = str(node['constant'])
    if not node['definition'].startswith('get_') or name.startswith('$'):
        return None
    return Event('input' if name in inputs else 'read', name)


def _call_steps(name: str, fed: Mapping[str, int], functions: Mapping[str, Resource]) -> list[int | _Done]:
    """What a call of the function graph `name`, given the arguments `fed`, runs, in order. Of one of the package's the
    order isn't known: it is taken to write what those it calls write, then to read its inputs. The variables that they
    read are left out: the result of the build of that function graph names them."""
    called, said = functions[name], name.rpartition('/')[2]
    trace: Iterable[Event] = called.trace
    if not is_library(name):
        trace = [Event('write', v) for v in written_by(name, functions)] + [Event('input', i) for i in called.inputs]
    steps: list[int | _Done] = []
    for event in trace:
        if event.kind == 'input':
            steps += [fed[event.name]] if event.name in fed else []
        elif event.unless not in fed:
            steps.append(_Done(event._replace(unless=None), said, event.unless))
    return steps


def shared_variables(
    function: Function, inputs: Collection[str], functions: Mapping[str, Resource], defining: str | None
) -> list[str]:
    """The lines on the variables that the function graphs `function` calls share with it, `inputs`, `functions` and
    `defining` as compile_expression takes them, as no formula can write one:
    - one for each library function that reads some before anything in `function` wrote them, a write on either side of
      a condition counting as made (_events). Those that a function graph of the package reads through its calls aren't
      told (_call_steps);
    - one naming those written, by the functions that write them;
    - one naming the graph inputs of their names, which a node's other functions may read. A function graph's own inputs
      keep their values."""
    done = dict.fromkeys(_events(function['nodes'], function['output'], inputs, functions))
    written = dict.fromkeys(event.name for event, _, _ in done if event.kind == 'write')
    reads: dict[tuple[str, str, bool], list[str]] = {}  # the variables each function reads, why, and if written later
    writes: dict[str, list[str]] = {}  # those each writes
    for event, by, left_out in done:
        if by and event.kind == 'read':
            why = 'as its call leaves out %s' % left_out if left_out else 'whatever its call gives it'
            reads.setdefault((by, why, event.name in written), []).append(event.name)
        elif by and event.kind == 'write':
            writes.setdefault(by, []).append(event.name)
    here, elsewhere = 'this function', 'another function of this node or FX-Map wrote'
    if defining:
        here, elsewhere = defining, "a library function wrote before %s's caller called it" % defining
    lines = []
    for (by, why, later), names in reads.items():
        what = names[0] if len(names) == 1 else 'them'
        # GUIDE.md, Functions, A function's own variables. The `p` that 3d_sdf_transform_offset reads, then writes, gave
        # wrong values, an infinite one among them (a probe, not a check)
        after, otherwise = (', only after it', 'any value') if later else ('', '0')
        read = by, 's'[: len(names) > 1], joined_with(names, 'and'), why
        lines.append(READ % (*read, here, what, after, elsewhere, otherwise))
    writers: dict[tuple[str, ...], list[str]] = {}  # the functions writing the same ones
    for by, names in writes.items():
        writers.setdefault(tuple(names), []).append(by)
    if writers:
        said = [
            '%s write%s %s' % (joined_with(who, 'and'), 's' if len(who) == 1 else '', joined_with(names, 'and'))
            for names, who in writers.items()
        ]
        lines.append(WRITTEN % '; '.join(said))
    overwritten = [v for v in written if v in inputs]
    if overwritten and not defining:
        lines.append(INPUT_WRITTEN % joined_with(overwritten, 'or'))
    return lines


def overwritten_by_callers(
    name: str, function: Function, functions: Mapping[str, Resource], callers: Mapping[str, Collection[str]]
) -> list[str]:
    """The line on the variables that the function graph `name`, changed to `function`, writes and didn't before, and
    that are also graph inputs where a node's function reaches it, or none. `callers` are the functions that reach it,
    each with its graph's inputs. Built before, they read such an input in place (function_compiler.py,
    _save_the_overwritten). The line promises no cure: given again, one still reads what another function of its node
    wrote before it. `functions` holds what `name` was."""
    called = [str(n['constant']) for n in function['nodes'] if n['definition'] == 'instance']
    before = written_by(name, functions)
    new = dict.fromkeys(v for f in called for v in written_by(f, functions) if v not in before)
    named = [caller for caller, inputs in callers.items() if new.keys() & inputs]
    if not named:
        return []
    read = [v for v in new if any(v in inputs for inputs in callers.values())]
    s = 's'[: len(named) == 1]
    return [NOW_WRITTEN % (name, joined_with(read, 'and'), joined_with(named, 'and'), s, joined_with(read, 'or'))]
