"""The MCP server's code, one module per area; importing this package registers every tool on
core.server. server.py (the entry point) re-exports the names these modules define."""

from . import (
    compare,
    core,
    discovery,
    edits,
    functions,
    fx_maps,
    guide,
    image_reading,
    layout,
    lifecycle,
    log,
    measure,
    output,
    reference,
    scripting,
    snapshots,
    undo,
    views,
)

MODULES = (
    core,
    guide,
    lifecycle,
    scripting,
    discovery,
    views,
    edits,
    undo,
    functions,
    fx_maps,
    measure,
    image_reading,
    compare,
    reference,
    log,
    snapshots,
    layout,
    output,
)
