"""The named steps of a Pixel Processor's function, for node_stats' `steps` (ROADMAP item 146): the function read, compiled
again from its text to give the steps (function_compiler.compile_steps), and run on a copy of the node
(designer_helpers/function_steps.py). measure.py makes the result of the pixels.

The read of the function is a job of its own, with no undo step, as set_function's is. The copy's job is one undo step,
which changes nothing."""

import json

from mcp.server.mcpserver.exceptions import ToolError

from function_compiler import ExpressionError, Resource, Step, compile_steps
from function_shown import LOST_CALL, shown

from .core import _bridge, _checked, _helpers_call, _sentence, _with_undo
from .functions import _callable, _read, _Target, _types


def _computed_steps(node_id: str, graph: str | None, names: list[str], folder: str) -> tuple[list[Step], str]:
    """The steps `names` of the function of the Pixel Processor `node_id`, computed: what each is and where its values are,
    and what dump_steps printed. The pixels of read k are in <k>.raw in `folder`."""
    target: _Target = json.loads(_read('steps_target(%r, %r)' % (graph, node_id), 'FUNCTION_TARGET'))
    inputs, functions = _types(target['inputs']), _callable(target['functions'])
    try:
        text = _text_of(target, inputs, functions)
        compiled = compile_steps(text, names, inputs, functions)
    except ExpressionError as e:
        raise ToolError('node %s: %s' % (node_id, _sentence(str(e)))) from e
    call = 'dump_steps(%r, %r, %r, %r, %r)' % (graph, target, compiled['nodes'], compiled['reads'], folder)
    # not an edit: its step, a node added and removed, changes nothing (core.py, SessionStep)
    code = _with_undo(_helpers_call(call), 'Claude: node stats', edit=False)
    return compiled['steps'], _checked(_bridge(code, '<node_stats>', 300))


def _text_of(target: _Target, inputs: dict[str, str], functions: dict[str, Resource]) -> str:
    """The text the function of `target` was built from, which names its steps. Raises ToolError without one that gives
    the function's nodes."""
    held, node = target['held'], 'node %s' % target['node']
    if held is None:
        raise ToolError('%s has no function yet' % node)
    if held['function'] is None:
        raise ToolError('%s has no function to read steps of: %s' % (node, held['why']))
    text = held['function']['text']
    if text is None:
        raise ToolError('%s has no named steps: it keeps no text, as one made by hand' % node)
    outdated = shown(held, inputs, functions, 'perpixel').outdated
    if outdated is None:
        return text
    if outdated == LOST_CALL:
        why = 'its text no longer gives its nodes: ' + LOST_CALL
    elif outdated:
        why = 'its text no longer compiles: ' + outdated
    else:
        why = 'its nodes are no longer those its text gives, as after a change by hand'
    raise ToolError('%s has no named steps now: %s' % (node, why))
