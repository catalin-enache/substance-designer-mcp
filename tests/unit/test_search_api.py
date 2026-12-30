"""search_api: Designer's own Python API, looked up by a word in the files of an install (designer_api.py), with the map of
what the tools here don't do (api_map.py). The install is a small one written here, whose text is this test's own. The
discovery category looks up Designer's own files, and asks the running Designer for every name of the map."""

from pathlib import Path
from textwrap import dedent

import pytest
from api_map import NEEDS, Need

from conftest import fake_bridge, patch_server, server

HEAT = '''
    from enum import Enum

    class Heat(Enum):
        """
        How hot a vessel gets
        """
        """It stays cold"""
        Off = 0
        """It boils"""
        Full = 1
        _hidden = 2
'''
VESSEL = '''
    from .thing import Thing

    class Vessel(Thing):
        """
        Holds a liquid
        """
        def __init__(self, handle):
            """Constructor"""

        @staticmethod
        def sNew(parent : Thing) -> Vessel:
            """
            Make one

            :param parent: The shelf it stands on
            """

        def pour(self, cup : Cup, slowly : bool = True) -> None:
            """
            Empty it
            """

        @sd.deprecatedMethod('Vessel', 'Please use Vessel.pour instead')
        def tip(self):
            pass

        def _spill(self) -> None:
            """Never shown"""
'''
CUP = '''
    class Cup:
        class Handle(object):
            """
            Where to hold it
            """
        def fill(self, vessel : Vessel) -> None:
            """
            Pour some of a vessel's liquid
            """
'''
KITCHEN = '''
    # =====
    # INTERNAL USE ONLY
    # =====
    def setPlumbing(pipe):
        pass


    # =====
    def getKitchen():
        return 1

    def __lay():
        """Never shown"""
'''
SERVE = '''
    class _Tray:
        def lift(self):
            """Never shown"""

    def serveAll(guests, quick : bool = True) -> int:
        """
        Lay a table for each guest
        """
'''
FILES = {
    'python/sd/__init__.py': KITCHEN,
    'python/sd/capi.py': 'class Pipe:\n    pass\n',
    'python/sd/logger.py': 'class Drain:\n    pass\n',
    'python/sd/tools/serve.py': SERVE,
    'python/sd/api/__init__.py': '',
    'python/sd/api/cup.py': CUP,
    'python/sd/api/heat.py': HEAT,
    'python/sd/api/shelf/vessel.py': VESSEL,
}
PAGES = {
    'index.rst.txt': 'Kitchen\n=======\n\nA saucer goes under it.\nNo saucer, no tea.\n',
    'api/saucer.rst.txt': 'saucer module\n====\n\n.. automodule:: sd.api.saucer\n   :members:\n',
    'api/modules.rst.txt': "Python Package 'api'\n\n.. toctree::\n\n   saucer<saucer.rst>\n",
    'more/long.rst.txt': 'x' * 300 + ' a Teapot of its own ' + 'y' * 300 + '\n',
}
BREW = Need('a hot drink', ('Vessel.pour', 'Heat.Full'), 'boil it first')
STACK = Need('one on another', ('Cup',))
# the lines of the classes and of their members, as every list gives them
CUP_LINE = 'class Cup, in sd.api.cup'
CUP_LINES = [CUP_LINE, "  fill(vessel: Vessel) -> None  Pour some of a vessel's liquid"]
VESSEL_LINE = 'class Vessel(Thing), in sd.api.shelf.vessel  Holds a liquid'
POUR = '  pour(cup: Cup, slowly: bool=True) -> None  Empty it'
VESSEL_LINES = [
    VESSEL_LINE,
    '  @staticmethod sNew(parent: Thing) -> Vessel  Make one :param parent: The shelf it stands on',
    POUR,
    "  @sd.deprecatedMethod('Vessel', 'Please use Vessel.pour instead') tip()",
]
HEAT_LINE = 'class Heat(Enum), in sd.api.heat  How hot a vessel gets'
SERVE_LINE = 'def sd.tools.serve.serveAll(guests, quick: bool=True) -> int  Lay a table for each guest'
CLASSES = 'sd.getKitchen, Cup, Heat, Vessel, sd.tools.serve.serveAll'


def _write(resources: Path, files: dict[str, str]) -> None:
    for name, text in files.items():
        path = resources / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(dedent(text), encoding='utf-8')


def _pages(resources: Path) -> Path:
    return resources / 'documentation' / 'pythonapi' / 'html' / '_sources'


@pytest.fixture
def resources(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """The Resources folder of a small Designer, which SD_DESIGNER_APP names, with a map of two lines. A call that asks
    the running Designer fails."""
    folder = tmp_path / 'Designer.app' / 'Contents' / 'Resources'
    _write(folder, FILES)
    _write(_pages(folder), PAGES)
    monkeypatch.setenv('SD_DESIGNER_APP', str(tmp_path / 'Designer.app'))
    patch_server(monkeypatch, 'NEEDS', (BREW, STACK))

    def asked(code: str) -> str:
        raise AssertionError('search_api asked Designer')

    fake_bridge(monkeypatch, asked)
    return folder


def _header(resources: Path) -> str:
    """The line before the API's part of an answer."""
    header: str = server.IN_API % (resources / 'python' / 'sd')
    return header


def _parts(query: str = '', limit: int = 30) -> list[list[str]]:
    """The lines of each part of the answer, but for the line on how to go on."""
    parts = server.search_api(query, limit).split('\n\n')
    return [part.splitlines() for part in parts if part != server.IN_A_SCRIPT]


def test_an_answer_says_how_to_go_on_when_it_gives_something_to_use(resources: Path) -> None:
    for query, given in (('vessel', True), ('saucer', True), ('', True), ('zzz', False), ('saucer liquid', False)):
        assert (server.IN_A_SCRIPT in server.search_api(query).split('\n\n')) is given, query
    for told in ('execute_designer_code', 'run_designer_script', "get_guide('scripting')"):
        assert told in server.IN_A_SCRIPT
    assert '\n' not in server.IN_A_SCRIPT


def test_a_word_lists_names_then_descriptions(resources: Path) -> None:
    # Vessel, and its members through its name; then what only says the word: in a signature, or in a description
    api, *others = _parts('vessel')
    header = _header(resources)
    assert api == [header, *VESSEL_LINES, *CUP_LINES, HEAT_LINE]
    # the map's line that names Vessel.pour, then of what it names the member not listed above
    assert others == [[server.IN_MAP, server.need_line(BREW), HEAT_LINE, '  Full  It boils']]


def test_an_enums_values_are_found_with_the_text_before_each(resources: Path) -> None:
    api = _parts('heat')[0]
    assert api[1:] == [HEAT_LINE, '  Off  It stays cold', '  Full  It boils']


def test_an_enum_without_a_description_shows_its_first_values_and_so_does_the_value(resources: Path) -> None:
    _write(resources, {'python/sd/api/lid.py': 'class Lid(Enum):\n    """Open a bit"""\n    Ajar = 0\n    Shut = 1\n'})
    assert _parts('lid')[0][1:] == ['class Lid(Enum), in sd.api.lid  Open a bit', '  Ajar  Open a bit', '  Shut']


def test_a_class_inside_a_class_is_a_member_of_it(resources: Path) -> None:
    assert _parts('handle')[0][1:] == [CUP_LINE, '  class Handle  Where to hold it']


def test_the_map_is_found_by_its_need_its_names_and_its_hint(resources: Path) -> None:
    brewed = [server.IN_MAP, server.need_line(BREW), VESSEL_LINE, POUR, HEAT_LINE, '  Full  It boils']
    for words in ('Hot Drink', 'boil first', 'hot heat.full'):
        assert _parts(words) == [brewed], words
    assert server.need_line(BREW) == '- a hot drink: Vessel.pour, Heat.Full (boil it first)'
    assert server.need_line(STACK) == '- one on another: Cup'


def test_a_page_is_named_with_its_line_an_extract_and_how_many_more_say_it(resources: Path) -> None:
    # not the page that only names a module, whose classes are read from the module itself, nor the list of those
    header = server.IN_PAGES % _pages(resources)
    assert _parts('saucer') == [[header, 'index.rst.txt:4  A saucer goes under it. (and 1 more)']]
    ((_, line),) = _parts('teapot')
    where, _, extract = line.partition('  ')
    assert where == '%s:1' % Path('more', 'long.rst.txt')
    assert ' a Teapot of its own ' in extract and extract.startswith('...x') and extract.endswith('y...')
    assert len(extract) < 200


def test_every_word_must_match_and_each_words_count_is_told_when_none_match_together(resources: Path) -> None:
    assert _parts('pour slowly')[0][1:] == [VESSEL_LINE, POUR]
    together, classes = _parts('saucer liquid zzz')
    assert together == [server.NOT_TOGETHER % 'saucer 1, liquid 2, zzz 0']
    assert classes == [server.CLASSES, CLASSES]
    assert _parts('saucer liquid') == [[server.NOT_TOGETHER % 'saucer 1, liquid 2']]  # each leads somewhere


def test_words_are_taken_as_code_or_a_sentence_writes_them(resources: Path) -> None:
    assert _parts('pour()') == _parts('pour')
    for query in ('Vessel.pour(cup, slowly)', 'pour, slowly', '(pour slowly)'):
        assert _parts(query)[0][1:] == [VESSEL_LINE, POUR], query
    for query in ('()', ' , '):  # no word is left
        assert _parts(query) == _parts(''), query


def test_a_method_is_found_by_a_class_that_inherits_it(resources: Path) -> None:
    mugs = """
        class Mug(Vessel):
            def tip(self) -> bool:
                pass

        class Espresso(Mug, Sequence[T]):
            pass
    """
    _write(resources, {'python/sd/api/shelf/ware.py': mugs})
    # by the name, the signature or the description, as a class's own
    for query in ('Espresso.pour', 'Mug.pour()', 'Espresso.pour(cup, slowly)', 'Mug empty'):
        assert _parts(query)[0][1:] == [VESSEL_LINE, POUR], query
    assert _parts('espresso pour')[0][1:] == [VESSEL_LINE, POUR, VESSEL_LINES[-1]]  # `tip` says `pour` too
    # a class's own method comes before the one that it takes the place of
    own = ['class Mug(Vessel), in sd.api.shelf.ware', '  tip() -> bool']
    assert _parts('Mug.tip')[0][1:] == [*own, VESSEL_LINE, VESSEL_LINES[-1]]
    # the class alone lists nothing of its bases, and a method that no base has is said nowhere
    assert _parts('espresso') == [[_header(resources), 'class Espresso(Mug, Sequence[T]), in sd.api.shelf.ware']]
    assert _parts('Espresso.fill')[0] == [server.NOWHERE % 'espresso.fill']
    assert _parts('press pour') == [[server.NOT_TOGETHER % 'press 1, pour 4']]  # a class named in part is none


def test_a_function_is_found_by_its_name_as_a_script_writes_it(resources: Path) -> None:
    assert _parts('serveAll') == [[_header(resources), SERVE_LINE]]
    for query in ('sd.tools.serve.serveAll()', 'lay guest'):
        assert _parts(query)[0][1:] == [SERVE_LINE], query
    assert _parts('sd.getKitchen()')[0][1:] == ['def sd.getKitchen()']
    for private in ('__lay', '_Tray', 'lift'):
        assert _parts(private)[0] == [server.NOWHERE % private.lower()]


def test_what_adobe_keeps_for_itself_is_left_out(resources: Path) -> None:
    # sd/capi.py, sd/logger.py, and what a comment of Adobe's marks as internal, up to the next section
    for internal in ('Pipe', 'Drain', 'setPlumbing'):
        assert _parts(internal)[0] == [server.NOWHERE % internal.lower()]


def test_a_class_is_found_with_its_module_as_an_import_writes_it(resources: Path) -> None:
    _write(resources, {'python/sd/api/ware.py': 'class Mug(Vessel):\n    pass\n'})
    for short, module in (('Vessel', 'shelf.vessel'), ('Vessel.pour(cup)', 'shelf.vessel'), ('Heat.Off', 'heat')):
        assert _parts('sd.api.%s.%s' % (module, short)) == _parts(short), short
    assert _parts('sd.api.ware.Mug.sNew')[0][1:] == VESSEL_LINES[:2]
    # a class's module alone finds the class, as an import read in the guide is checked (REVIEW.md SRV-540). A folder of
    # modules finds none: every class is in one
    assert _parts('sd.api.shelf.Vessel') == _parts('sd.api.shelf.vessel') == [[_header(resources), VESSEL_LINE]]
    assert _parts('sd.api.cup') == [[_header(resources), CUP_LINE]]
    for folder in ('sd.api', 'sd.api.shelf'):
        assert _parts(folder)[0] == [server.NOWHERE % folder]


def test_a_word_said_nowhere_is_answered_with_the_classes(resources: Path) -> None:
    assert _parts('zzz') == [
        [server.NOWHERE % 'zzz'],
        [server.CLASSES, CLASSES],
    ]


def test_no_word_gives_the_map_then_the_classes(resources: Path) -> None:
    for query in ('', '  '):
        assert _parts(query) == [
            [server.IN_MAP, server.need_line(BREW), server.need_line(STACK)],
            [server.CLASSES, CLASSES],
        ]


def test_limit_caps_the_api_and_the_pages_each_and_counts_the_rest(resources: Path) -> None:
    _write(_pages(resources), {'n%d.rst.txt' % n: 'a spoon\n' for n in range(3)})
    api, *_ = _parts('vessel', limit=2)
    assert api[1:] == [*VESSEL_LINES[:2], '... 4 more (refine the query or raise limit)']
    assert _parts('pour', limit=1)[0][1:3] == [VESSEL_LINE, POUR]  # the line of a method's class isn't counted
    pages = _parts('spoon', limit=2)[0]
    assert pages[1:] == [
        'n0.rst.txt:1  a spoon',
        'n1.rst.txt:1  a spoon',
        '... 1 more (refine the query or raise limit)',
    ]


def test_the_files_are_read_once(resources: Path) -> None:
    before = server.search_api('vessel')
    (resources / 'python/sd/api/cup.py').write_text('', encoding='utf-8')
    assert server.search_api('vessel') == before


def test_a_file_that_cant_be_read_is_named_and_stops_nothing(resources: Path) -> None:
    _write(resources, {'python/sd/api/cup.py': 'class Cup(:\n', 'python/sd/api/plate.py': ''})
    (resources / 'python/sd/api/plate.py').write_bytes(b'\xff')
    for page in _pages(resources).rglob('*.txt'):
        page.unlink()
    for folder in ('api', 'more', ''):
        (_pages(resources) / folder).rmdir()
    *_, unread = _parts('vessel')
    assert unread[0] == server.UNREAD
    named = [line.partition(': ')[0] for line in unread[1:]]
    api = resources / 'python' / 'sd' / 'api'
    assert named == [str(api / 'cup.py'), str(api / 'plate.py'), str(_pages(resources))]
    assert _parts('vessel')[0][1:] == [*VESSEL_LINES, HEAT_LINE]  # Cup is in the first


@pytest.mark.parametrize(
    ('app', 'folder'),
    [
        ('D.app', 'D.app/Contents/Resources'),
        ('D.app/Contents/MacOS/Designer', 'D.app/Contents/Resources'),
        ('Adobe/Designer.exe', 'Adobe/resources'),
    ],
)
def test_the_install_is_the_one_launch_designer_starts(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, app: str, folder: str
) -> None:
    # SD_DESIGNER_APP is the .app or a binary on macOS, the .exe on Windows, whose layout Adobe's page on samples gives
    if app != 'D.app':
        _write(tmp_path, {app: ''})
    _write(tmp_path / folder, FILES)
    monkeypatch.setenv('SD_DESIGNER_APP', str(tmp_path / app))
    assert _header(tmp_path / folder) in server.search_api('vessel')


def test_an_install_without_the_api_is_refused_with_what_the_user_sets_and_what_a_script_answers(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv('SD_DESIGNER_APP', str(tmp_path / 'none.app'))
    with pytest.raises(server.ToolError) as raised:
        server.search_api('vessel')
    # no agent can set it, and a script needs no file of the install (REVIEW.md SRV-539)
    assert str(raised.value) == (
        "Designer's Python API not found in the Designer at %r. Ask the user to register the server again with "
        'SD_DESIGNER_APP set to their Designer (README.md, Configuration), then to start a new session. Meanwhile, '
        'dir() and help() in a script (execute_designer_code) say what a class has.' % str(tmp_path / 'none.app')
    )


def test_every_name_of_the_map_is_found_by_its_needs_words(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """In files made from the map itself, each class with the members the map names. That Designer has them is the
    discovery category's (check_designer_has_every_name_of_the_api_map)."""
    members: dict[str, list[str]] = {}
    for name in (name for need in NEEDS for name in need.names):
        owner, _, member = name.partition('.')
        members.setdefault(owner, []).extend([member] if member else [])
    text = '\n'.join(
        'class %s:\n    pass\n%s' % (owner, ''.join('    def %s(self): pass\n' % m for m in dict.fromkeys(named)))
        for owner, named in members.items()
    )
    _write(tmp_path / 'D.app' / 'Contents' / 'Resources', {'python/sd/api/all.py': text})
    monkeypatch.setenv('SD_DESIGNER_APP', str(tmp_path / 'D.app'))
    for need in NEEDS:
        said = server.search_api(need.need)
        assert server.need_line(need) in said.splitlines()
        for name in need.names:
            owner, _, member = name.partition('.')
            assert 'class %s, in sd.api.all' % owner in said and '\n  %s()' % member in said, name
