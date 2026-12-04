"""The guide: get_guide and the designer://agents-guide resource. How it is read, and the gate: guide_reading.py."""

from typing import Annotated

from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from .core import _tool, server
from .guide_reading import _core, _guide_parts, _spend


# gated=False: reading the core is what gives the codes. Only the scripting part needs one, so guide_code is an optional
# parameter of this function's own. The other tools get theirs from _tool()
@_tool(read_only=True, destructive=False, idempotent=True, open_world=False, gated=False)
def get_guide(
    part: Annotated[
        str,
        Field(
            description="'core': rules that protect the user's work, which tool to use when, verified facts. "
            "'scripting': the sd API and Designer UI pitfalls, read section by section; alone, it lists them."
        ),
    ] = 'core',
    section: Annotated[
        str | None,
        Field(description="With part='scripting': the section to read, by its name in the list."),
    ] = None,
    receipt: Annotated[
        str | None,
        Field(
            description='The receipt the last section of the scripting part ends with, handed back in a call of its own '
            'once you have read them all: it opens the tools that run raw code.'
        ),
    ] = None,
    guide_code: Annotated[
        str | None,
        Field(description="With part='scripting' or receipt: the next unused code of YOUR list. The core needs none."),
    ] = None,
    last_code: Annotated[
        str | None,
        Field(
            description='To read the core again (your context was compacted, or your codes ran out): the last code of YOUR '
            'list you used. undo_edits then still takes back the steps you made before. Leave it out if you have used none.'
        ),
    ] = None,
) -> str:
    """The guide for agents driving Substance Designer (GUIDE.md). Each agent reads it itself, a subagent too. The core:
    call get_guide() right before your first Designer tool call (not otherwise), and read all of it. It ends with a list
    of codes. Every call but cancel_designer_job and the reading of the core takes the next one, as its guide_code: each
    works once, and an unused one never goes in a summary, a note or another agent's instructions. After your context was
    compacted, or once your codes run out, read the core again, with last_code. The scripting part: before writing raw
    `sd` or Qt code (execute_designer_code, run_designer_script), read every section of it, one per call, then hand back
    the receipt the last one ends with; those two refuse until you have."""
    if part == 'core' and not section and not receipt:
        return _core(last_code or guide_code)
    scripting = _spend(guide_code).scripting
    if part not in ('core', 'scripting'):
        raise ToolError("part is 'core' or 'scripting', not %r" % part)
    if receipt and section:
        raise ToolError(
            "hand back a receipt in a call of its own, get_guide(receipt='<the receipt>', guide_code='<the next code>'), "
            'and read the section in another: neither was done'
        )
    if receipt:
        return scripting.confirm(receipt)
    if part == 'core':
        raise ToolError(
            "only the scripting part is read by section: call get_guide('scripting', section=%r, "
            "guide_code='<the next code>')" % section
        )
    return scripting.section(section) if section else scripting.introduction()


@server.resource(
    'designer://agents-guide',
    name='agents-guide',
    mime_type='text/markdown',
    description='Notes and API gotchas for agents driving Substance Designer (GUIDE.md).',
)
def agents_guide() -> str:
    try:
        return ''.join(_guide_parts())
    except ToolError as e:
        return str(e)
