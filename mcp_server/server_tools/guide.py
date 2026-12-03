"""The guide: get_guide and the designer://agents-guide resource. How it is read, and the gate: guide_reading.py."""

from typing import Annotated

from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from .core import _tool, server
from .guide_reading import _guide_parts, _reader


# gated=False: reading the guide is what opens the other tools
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
            description='The receipt a part ends with, handed back in a call of its own once you have read the part: it '
            'opens the tools that need it.'
        ),
    ] = None,
) -> str:
    """The guide for agents driving Substance Designer (GUIDE.md). The core: call it right before the first Designer tool
    call of a session (not otherwise), read all of it, then hand back the receipt it ends with; every tool but
    cancel_designer_job refuses until you have. The scripting part: before writing raw `sd` or Qt code
    (execute_designer_code, run_designer_script), read every section of it, one per call, then hand back the receipt the
    last one ends with; those two refuse until you have."""
    if part not in ('core', 'scripting'):
        raise ToolError("part is 'core' or 'scripting', not %r" % part)
    if receipt and section:
        raise ToolError(
            "hand back a receipt in a call of its own, get_guide(receipt='<the receipt>'), and read the section in "
            'another: neither was done'
        )
    reader = _reader()
    if receipt:
        return reader.confirm(receipt)
    if section and part == 'core':
        raise ToolError("only the scripting part is read by section: call get_guide('scripting', section=%r)" % section)
    if section:
        return reader.section(section)
    return reader.core() if part == 'core' else reader.scripting()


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
