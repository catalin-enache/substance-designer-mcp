"""The plugin's name lives only in project_constants.py (plus the two plugin folders, which
Designer loads by name). A rename = change PLUGIN, rename the folders, and these tests point at
anything left over."""

import ast
import os
import sys

import pytest
from docs_text import repo_files

from conftest import ROOT
from project_constants import PLUGIN, PLUGIN_DIR, PLUGIN_PACKAGE_DIR, TOKEN_FILE


def test_plugin_folders_match_the_constant() -> None:
    # hidden files left out: Finder writes .DS_Store into any folder it shows (REVIEW.md TST-79)
    assert [n for n in os.listdir(os.path.join(ROOT, 'plugin')) if not n.startswith('.')] == [PLUGIN]
    assert os.path.isfile(os.path.join(PLUGIN_DIR, 'pluginInfo.json'))
    assert os.path.isfile(os.path.join(PLUGIN_PACKAGE_DIR, '__init__.py'))


def test_plugin_takes_its_name_from_its_folder(monkeypatch: pytest.MonkeyPatch) -> None:
    import importlib.util
    import sys
    import types

    qtcore = types.SimpleNamespace(QTimer=object, QObject=object, Signal=lambda: None)  # what loading it needs
    monkeypatch.setitem(sys.modules, 'PySide6', types.SimpleNamespace(QtCore=qtcore))
    monkeypatch.setitem(sys.modules, 'PySide6.QtCore', qtcore)
    spec = importlib.util.spec_from_file_location('plugin_name_check', os.path.join(PLUGIN_PACKAGE_DIR, '__init__.py'))
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.NAME == PLUGIN and module.TOKEN_FILE == TOKEN_FILE


def test_no_code_spells_out_the_name() -> None:
    offenders = []
    scanned = 0
    for rel in repo_files():
        if rel == 'project_constants.py' or not rel.endswith(('.py', '.json', '.txt', '.cfg', '.toml', '.ini')):
            continue
        path = os.path.join(ROOT, rel)
        if os.path.isfile(path):
            scanned += 1
            with open(path, encoding='utf-8', errors='replace') as f:
                if PLUGIN in f.read():
                    offenders.append(rel)
    assert scanned > 50, 'only %d files scanned' % scanned  # the repo has well over a hundred
    assert not offenders, 'use project_constants.PLUGIN instead of spelling the name out in: %s' % offenders


def test_docs_mention_the_current_name() -> None:
    for doc in (
        'README.md',
        os.path.join('.claude', 'rules', 'designer-code.md'),
        os.path.join('mcp_server', 'GUIDE.md'),
    ):
        with open(os.path.join(ROOT, doc), encoding='utf-8') as f:
            text = f.read()
        assert PLUGIN in text and os.path.basename(TOKEN_FILE) in text, doc


# what runs without the venv's packages: project_constants in Designer's Python too, for the self-test's Designer
# scripts; install.py and uninstall.py, with the modules they import, on uv's Python 3.13 (REVIEW.md TST-1294)
WITHOUT_THE_VENV = ('project_constants.py', 'designer_preferences.py', 'install.py', 'uninstall.py')


@pytest.mark.parametrize('module', WITHOUT_THE_VENV)
def test_what_runs_without_the_venv_imports_only_the_standard_library(module: str) -> None:
    # each may import the others of the list
    allowed = sys.stdlib_module_names | {name.removesuffix('.py') for name in WITHOUT_THE_VENV}
    with open(os.path.join(ROOT, module), encoding='utf-8') as f:
        tree = ast.parse(f.read())
    imported = {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
    imported |= {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module}
    outside = sorted(name for name in imported if name.split('.')[0] not in allowed)
    assert not outside, outside
