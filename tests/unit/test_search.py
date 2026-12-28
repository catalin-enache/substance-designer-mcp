import os
from pathlib import Path

import pytest
import small_library

from conftest import patch_server, server
from server_tools.discovery import LIBRARY_FUNCTIONS, _FunctionEntry, _LibraryEntry, _LibraryIndex


def _entry(
    file: str, graph: str, label: str = '', category: str = '', description: str = '', hidden: bool = False
) -> _LibraryEntry:
    return {
        'file': file,
        'graph': graph,
        'label': label,
        'category': category,
        'description': description,
        'hidden': hidden,
        'url': graph,
    }


def _function(name: str, label: str, description: str) -> _FunctionEntry:
    return {'definition': 'sbs::function::' + name, 'label': label, 'description': description}


@pytest.fixture(scope='module')
def folder(tmp_path_factory: pytest.TempPathFactory) -> str:
    """The files of a small library's functions."""
    return str(small_library.written_in(tmp_path_factory.mktemp('packages')))


@pytest.fixture(autouse=True)
def library(monkeypatch: pytest.MonkeyPatch, folder: str) -> None:
    """A fake library index, so search_nodes never asks Designer."""
    cache: _LibraryIndex = {
        'atomic': ['sbs::compositing::levels', 'sbs::compositing::blend', 'sbs::compositing::blur'],
        'entries': [
            _entry('levels_plus.sbs', 'levels_plus', 'Levels plus', 'Filter', 'More levels'),
            _entry('auto_levels.sbs', 'auto_levels', 'Auto Levels', 'Filter', '<b>Stretches</b>\n the  range'),
            _entry(
                'slope_blur.sbs',
                'slope_blur_grayscale_2',
                'Slope Blur Grayscale',
                'Filter',
                'Directional blur driven by levels of slope',
            ),
            _entry('secret.sbs', 'secret_levels', 'Secret levels', 'Filter', hidden=True),
            # holds "add" in its name, listed before the function nodes: ranked by its name, it comes after add
            _entry('add_noise.sbs', 'add_noise', 'Add Noise', 'Filter', 'Adds noise'),
            # of a word that only a hidden function has too
            _entry('hash_grid.sbs', 'hash_grid', 'Hash Grid', 'Pattern'),
        ],
        'pkg_dir': folder,
        # Designer's function nodes, as its sbs::function module describes them
        'functions': [
            _function('add', 'Add', 'The <b>Add</b> function adds two same type values: A+B'),
            _function(
                'lr',
                'Lower',
                'The <b>Lower</b> function returns true if first entry is lower than second entry: A&lt;B',
            ),
            _function('samplecol', 'Sample color', 'Returns the color pixel value of input image.'),
            # "gray" in its label alone
            _function('samplelum', 'Sample Gray', 'Returns the luminance pixel value of input image.'),
        ],
    }
    patch_server(monkeypatch, '_LIBRARY_CACHE', cache)


NOTHING = "No node types match %r, nor do functions shown in Designer's library"
MINUS = 'oneminus(x: float) -> float  Gives 1 minus the input'
HIDDEN_FUNCTION = "\n\n1 hidden function(s) of Designer's library match too: include_hidden=True"


def _names(text: str) -> list[str]:
    return [line.split()[1] for line in text.splitlines() if not line.startswith('...')]


def test_exact_atomic_name_ranks_first() -> None:
    out = server.search_nodes('levels')
    assert out.splitlines()[0].startswith('atomic   levels')
    # exact, then prefix, then all words in the name, then description-only
    assert _names(out) == ['levels', 'Levels', 'Auto', 'Slope']


def test_definition_formats() -> None:
    out = server.search_nodes('levels')
    assert "definition='levels_plus'" in out  # graph named like its file
    assert "definition='slope_blur.sbs/slope_blur_grayscale_2'" in out  # graph inside another file


def test_description_html_is_flattened() -> None:
    assert '[Filter]  Stretches the range' in server.search_nodes('auto levels')


def test_all_words_must_match() -> None:
    assert _names(server.search_nodes('slope directional')) == ['Slope']
    assert server.search_nodes('slope nothing') == NOTHING % 'slope nothing' + '.'


def test_hidden_entries() -> None:
    assert server.search_nodes('secret') == NOTHING % 'secret' + '. 1 hidden graph(s) match too: include_hidden=True'
    shown = server.search_nodes('secret', include_hidden=True)
    assert "definition='secret.sbs/secret_levels'" in shown and 'Secret levels' in shown


def test_limit() -> None:
    out = server.search_nodes('levels', limit=2)
    assert len(out.splitlines()) == 3 and out.endswith('... 2 more (refine the query or raise limit)')


def test_a_function_node_is_found_by_its_description_or_its_label() -> None:
    # the definition describe_node takes, and the description flattened as a library graph's, its entities read as the
    # characters they stand for (REVIEW.md HLP-246). "than" is in lr's description alone, and of the entries holding
    # "sample", "gray" is in samplelum's label alone (TST-755)
    lower = server.search_nodes('lower than')
    assert lower == (
        "function lr                           definition='sbs::function::lr'  [Lower]  The Lower function returns true "
        'if first entry is lower than second entry: A<B'
    )
    assert _names(server.search_nodes('sample gray')) == ['samplelum']


def test_a_function_nodes_exact_name_ranks_first() -> None:
    # Add Noise is listed first, and "add" starts its name: add ranks first by its exact name (REVIEW.md TST-755)
    assert _names(server.search_nodes('add')) == ['add', 'Add']


def test_the_librarys_functions_are_listed_apart_as_a_formula_calls_them() -> None:
    # by their name, label, description or group, 'reversal' here, the best match first, as the nodes (REVIEW.md SRV-510)
    ball = 'ball(radius?: float, p_input?: float3) -> float  A ball of radius < 1'
    assert server.search_nodes('ball') == "No node types match 'ball'.\n\n%s\n%s" % (LIBRARY_FUNCTIONS, ball)
    # the last two as a listing names it
    for query in ('one minus', 'gives', 'reversal', 'instance:oneminus', 'functions.sbs/Math/oneminus'):
        assert server.search_nodes(query).endswith('%s\n%s' % (LIBRARY_FUNCTIONS, MINUS)), query
    coloured = 'colour() -> float4\ncoloured(shape: float) -> float'
    assert server.search_nodes('colour').endswith(LIBRARY_FUNCTIONS + '\n' + coloured)


def test_the_functions_that_the_library_hides_are_counted_or_listed_as_hidden() -> None:
    # REVIEW.md SRV-499. Counted beside nodes and beside functions too, as few functions are hidden, not half as of the
    # graphs (SRV-58)
    hashed = 'hashed() -> float  (hidden in the library)'
    assert server.search_nodes('hashed') == NOTHING % 'hashed' + '.' + HIDDEN_FUNCTION
    beside_a_node = server.search_nodes('hash')
    assert beside_a_node.endswith(HIDDEN_FUNCTION)
    assert _names(beside_a_node.removesuffix(HIDDEN_FUNCTION)) == ['Hash']
    assert server.search_nodes('minus').endswith('%s\n%s%s' % (LIBRARY_FUNCTIONS, MINUS, HIDDEN_FUNCTION))
    listed = server.search_nodes('minus', include_hidden=True)
    assert listed.endswith('%s\n%s\n%s' % (LIBRARY_FUNCTIONS, MINUS, hashed))
    assert 'hidden function' not in server.search_nodes('gives')  # which none of them matches
    nothing = "No node types match 'xyz', nor do functions of Designer's library."
    assert server.search_nodes('xyz', include_hidden=True) == nothing


def test_the_librarys_functions_push_no_node_out() -> None:
    # `limit` caps each list on its own
    nodes, functions, hidden = server.search_nodes('o', limit=2).split('\n\n')
    kinds = [line.split()[0] for line in nodes.splitlines()]
    assert kinds == ['library', 'library', '...'] and nodes.endswith(' more (refine the query or raise limit)')
    listed = functions.splitlines()
    assert listed[0] == LIBRARY_FUNCTIONS and len(listed) == 4 and listed[3].endswith('raise limit)')
    assert '\n\n' + hidden == HIDDEN_FUNCTION
    assert LIBRARY_FUNCTIONS not in server.search_nodes('levels')


def test_a_function_or_a_file_that_cant_be_read_stops_no_search(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    small_library.write(tmp_path, '3d_functions.sbs', small_library.SOME_UNREAD, {'1': '3d_functions.sbs'})
    monkeypatch.setitem(server._LIBRARY_CACHE, 'pkg_dir', str(tmp_path))
    odd = "odd: can't be read: it names '4096', which this server doesn't know"
    files = "Files of Designer's library that can't be read: %s" % ', '.join(
        '%s: No such file or directory' % os.path.join(tmp_path, name)
        for name in ('functions.sbs', 'functions_hash.sbs')
    )
    found = server.search_nodes('odd').splitlines()
    assert found[2:4] == [LIBRARY_FUNCTIONS, odd] and found[-1] == files
    assert server.search_nodes('slope nothing') == NOTHING % 'slope nothing' + '.\n\n' + files
    # nodes alone don't hide it: the functions looked for may be in those files (REVIEW.md SRV-500)
    assert server.search_nodes('levels').endswith('\n\n' + files)
