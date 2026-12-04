"""The suite that runs the real Claude Code on this server (see __main__.py's docstring)."""

import os
import sys

# the repository's root, for project_constants, and mcp_server, for the server's modules, as test_all_tools/__init__.py
# does: importing any module of this package first must work
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for _path in (_ROOT, os.path.join(_ROOT, 'mcp_server')):
    if _path not in sys.path:
        sys.path.insert(0, _path)
