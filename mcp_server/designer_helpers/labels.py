"""How the tools name a parameter and a graph's input to an agent: its identifier, which the calls take, then the label,
and an input's group, that the user sees in Designer's Properties panel: `Amount_2`, "Rust Amount". An agent told the
identifier alone gave it to the user (three fresh Claudes of three, 2026-12-27).

These lines name them so, and others may give the identifier alone:

- describe_graph's on a node's parameters (include_params), the first on a node's function, and those on the graph's
  inputs in its summary or read by a function;
- set_function's on the parameter it sets, and on the nodes' parameters whose functions call the function graph it sets;
- the results of apply_edits' set op, and of its expose op for the parameter;
- the nodes' parameters among the callers in delete_function's refusal;
- the refusals of those two ops, set_function, sweep_param and fit_to_reference saying what drives a parameter, or that
  it takes no function, and fit_to_reference's of a type.

diff_graph, list_graph_inputs and an output node's line print a label their own way, in single quotes. set_fx_map's
lines name the keys of the node list they were given.

- A node's parameter has its label only where a reader couldn't match the identifier to it: `Nb_X`, "Number X". In
  Designer 16.1.2's visible library, 1,662 of 6,446 inputs are so (measured by a probe, not checked).
- A graph's input has any label that isn't its identifier, as a user may give it any."""

from .core import (
    APIException,
    SDProperty,
    SDPropertyCategory,
    SDSBSCompGraph,
    Shown,
    fmt,
    json,
    re,
)


def _quoted(text: str) -> str:
    """A label or a group as the lines made with these helpers print it: in double quotes and on one line, its own quotes
    escaped. An identifier stands bare or in single quotes."""
    return json.dumps(text, ensure_ascii=False)


def _label_text(label: str, group: str = '') -> str:
    """What follows an identifier: ' (label "Rust Amount", group "Rust")', an empty one left out, '' with neither."""
    given = ['%s %s' % (key, _quoted(text)) for key, text in (('label', label), ('group', group)) if text]
    return ' (%s)' % ', '.join(given) if given else ''


def _parameter_name(prop: SDProperty) -> str:
    """A node's parameter: its identifier, then its label where the two differ in more than case, spaces and
    punctuation. A $ parameter has none, as every node has the same few: two of the labels, "Output format" for $format and
    "Tiling mode" for $tiling, would show on every node that sets them, and still name them."""
    identifier, label = prop.getId(), prop.getLabel() or ''
    read, shown = (re.sub(r'[\W_]+', '', name).lower() for name in (identifier, label))
    return identifier + _label_text('' if read == shown or identifier.startswith('$') else label)


def _parameter_at(node_id: str | None, prop: SDProperty) -> str:
    """A node's parameter as a line about it names it: '7.Nb_X (label "Number X")'. `node_id` may be a path that ends
    with the node, such as graph/node."""
    return '%s.%s' % (node_id, _parameter_name(prop))


def _input_setting(g: SDSBSCompGraph, inp: SDProperty, key: str) -> Shown:
    """The annotation `key` of the input `inp` of `g`, such as 'min' or 'group'; None without one."""
    try:
        return fmt(g.getPropertyAnnotationValueFromId(inp, key))
    except (Exception, APIException):
        return None


def _label_and_group(g: SDSBSCompGraph, inp: SDProperty) -> tuple[str, str]:
    """The label of the input `inp` of `g`, '' when it is the identifier, and its group, '' for none."""
    label = inp.getLabel() or ''
    return '' if label == inp.getId() else label, str(_input_setting(g, inp, 'group') or '')


def _input_label_text(g: SDSBSCompGraph, name: str) -> str:
    """What follows the identifier `name` of an input of `g` (_label_text). '' for a name that is no input of it, or a $
    parameter of its own."""
    inp = None if name.startswith('$') else g.getPropertyFromId(name, SDPropertyCategory.Input)
    return _label_text(*_label_and_group(g, inp)) if inp is not None else ''
