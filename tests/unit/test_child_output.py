"""Other programs' output, read whatever the locale's code page (REVIEW.md INS-53). Python reads a child's output in
text mode with the locale's encoding, cp1252 on many Windows machines. A byte that code page doesn't define failed the
read with a UnicodeDecodeError, which the callers' except clauses don't catch. Each test runs a real child process,
since the decoding happens as subprocess reads its output. They see the code page only outside Python's UTF-8 mode:
in it (PYTHONUTF8=1 or -X utf8), subprocess reads UTF-8 whatever the locale (REVIEW.md TST-1234)."""

import locale
import os
import shutil
import sys
from pathlib import Path

import pytest
from hook_calls import load_script

from conftest import REAL_DESIGNER_RUNNING, ROOT, patch_server, server

INSTALL_PY = os.path.join(ROOT, 'install.py')
UNDEFINED_IN_CP1252 = 'Á'.encode()  # "Á" in UTF-8: cp1252 doesn't define its second byte, 0x81


@pytest.fixture
def cp1252_locale(monkeypatch: pytest.MonkeyPatch) -> None:
    """The locale's code page cp1252, which subprocess's text mode reads a child's output with outside Python's UTF-8
    mode."""
    monkeypatch.setattr(locale, 'getencoding', lambda: 'cp1252')


def _program_printing(folder: Path, name: str, output: bytes, status: int = 0) -> str:
    """An executable `name` in `folder` that prints `output` and exits with `status`: a POSIX shell script."""
    path = folder / name
    path.write_text("#!/bin/sh\nprintf '%s'\nexit %d\n" % (''.join('\\%03o' % b for b in output), status))
    path.chmod(0o755)
    return str(path)


@pytest.mark.usefixtures('cp1252_locale')
def test_run_claude_reads_claudes_output_as_utf_8() -> None:
    # claude writes UTF-8, and its messages echo the paths it registers or removes
    said = 'No MCP server found in C:\\Users\\Ádám'
    child = 'import sys; sys.stderr.buffer.write(%r); sys.exit(1)' % said.encode()
    assert load_script(INSTALL_PY).run_claude([sys.executable, '-c', child]) == said


@pytest.mark.usefixtures('cp1252_locale')
@pytest.mark.skipif(sys.platform == 'win32', reason="a POSIX shell script stands in for the venv's Python")
def test_venv_version_reads_a_message_in_any_code_page(tmp_path: Path) -> None:
    # a venv whose Python is gone says where it looked. check_output reads the output before it checks the exit status
    py = _program_printing(tmp_path, 'python', b'No Python at C:\\Users\\' + UNDEFINED_IN_CP1252, status=103)
    assert load_script(INSTALL_PY).venv_version(py) is None


@pytest.mark.usefixtures('cp1252_locale')
@pytest.mark.skipif(sys.platform == 'win32', reason='a POSIX shell script stands in for tasklist')
def test_windows_process_check_reads_tasklist_in_any_code_page(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # tasklist's messages are in the system's language, in a code page that may not be the locale's
    patch_server(monkeypatch, '_designer_running', REAL_DESIGNER_RUNNING)
    _program_printing(tmp_path, 'tasklist', b'INFORMATION: ' + UNDEFINED_IN_CP1252 + b'\r\n')
    monkeypatch.setenv('PATH', str(tmp_path) + os.pathsep + os.environ['PATH'])
    monkeypatch.setattr(sys, 'platform', 'win32')
    assert server._designer_running() is False


@pytest.mark.usefixtures('cp1252_locale')
@pytest.mark.skipif(sys.platform == 'win32', reason='a POSIX shell script stands in for tar')
def test_sbsar_default_size_reads_tars_listing_in_any_code_page(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # tar lists the archive's member names
    tar = _program_printing(tmp_path, 'tar', b'graph_' + UNDEFINED_IN_CP1252 + b'.xml\n')
    monkeypatch.setattr(shutil, 'which', lambda name: tar if name == 'tar' else None)
    assert server._sbsar_default_log2(str(tmp_path / 'a.sbsar')) is None  # its .xml isn't XML: no default
