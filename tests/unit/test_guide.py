"""The guide reaches every session: short instructions (MCP clients cut long ones; Claude Code at 4,096 characters) that
point to get_guide(), which returns the core of mcp_server/GUIDE.md, and the sections of its scripting part one by one.
What the tools refuse until an agent has read it is in test_guide_codes.py. AGENTS.md holds what contributors need; each
file has its own size limit."""

import functools
import os
import posixpath
import re
from collections.abc import Callable, Iterable
from pathlib import Path, PurePosixPath
from typing import cast

import pytest
from doc_pointers import AFTER_FILE, TO_PART, dangling_pointers, labels
from docs_text import (
    DOC_SUFFIXES,
    agents_md,
    bare_tags,
    flat,
    guide_md,
    headings,
    read,
    repo_docs,
    repo_files,
    repo_texts,
    rule,
    section,
    skill,
    story_md,
    without_code,
)
from mcp.server.mcpserver.exceptions import ToolError
from test_server import CLAUDE_CODE_LIMIT, _described, _tools

import server_tools
from conftest import ROOT, codes_in, patch_server, receipt_in, server

AGENTS_MD_BUDGET = 15_000  # bytes (test_agents_md_stays_within_its_budget)
GUIDE_CORE_BUDGET = 14_000  # characters (test_the_core_of_the_guide_stays_within_its_budget)
GUIDE_SECTION_BUDGET = 15_000  # characters (test_each_section_of_the_guide_stays_within_its_budget)
# the sections of each file, by the audience that reads it
GUIDE_SECTIONS = (
    "## Rules that protect the user's work",
    '## Which tool for what',
    '## Splitting Designer work across agents',
    '## Environment facts',
    '## First sd pitfalls',
    '## Library node facts (Designer 16)',
)
SCRIPTING_SECTIONS = (
    '## Nodes and graphs',
    '## Packages and files',
    '## Values',
    '## Images',
    '## Functions',
    '## Loops and lists',
    '## Processors',
    '## Input values and function graphs',
    '## FX-Maps',
    '## Designer UI (Qt)',
    '## Example',
)
AGENTS_SECTIONS = (
    '## Working on this project',
    '### Running the tests',
    '### Delegating to subagents',
    '### Deploying and diagnosing',
)
# what the guide holds, as a link to it names it: its sections, one it had until 2026-12-03 (sd API) included, and the
# bold paragraphs other files point to
MOVED = (
    r'Rules|rules|Which tool|Undo|Environment facts|sd API|Designer UI|Library node|Example'
    r'|Portals|Output nodes|Graph size|Screenshots|Quitting'
)


def _rule_paths(name: str) -> list[str]:
    """The `paths:` of the rule `name`, as Claude Code parses them: a rule it can't parse never loads, silently."""
    frontmatter = re.match(r'---\npaths:\n((?:  - "[^"]+"\n)+)---\n', rule(name))
    assert frontmatter, name
    return re.findall(r'"([^"]+)"', frontmatter.group(1))


def _parts() -> tuple[str, str]:
    """The guide file's two parts, the second starting at its level-1 Scripting heading."""
    parts: list[str] = re.split(r'(?m)^(?=# Scripting)', guide_md())
    assert len(parts) == 2, 'one Scripting heading'
    return parts[0].rstrip('\n') + '\n', parts[1]


def _scripting_sections() -> dict[str, str]:
    """The sections of the guide's scripting part, as GUIDE.md's headings name them, each with its text."""
    texts: list[str] = re.split(r'(?m)^(?=## )', _parts()[1])[1:]
    return {text.split('\n', 1)[0].removeprefix('## '): text for text in texts}


def _reading_sections() -> Callable[[str | None], str]:
    """get_guide('scripting', section=...) as an agent that has just read the core calls it, each time with the next code
    of its list. None for the section gives the part's introduction."""
    codes = iter(codes_in(server.get_guide()))
    return lambda name: cast(str, server.get_guide('scripting', section=name, guide_code=next(codes)))


def _refusal(call: Callable[[], object]) -> str:
    """What a call is refused with."""
    with pytest.raises(ToolError) as refused:
        call()
    return str(refused.value)


# Calls of get_guide that are wrong but for their code, and what each is refused with
BAD_CALLS: dict[str, tuple[dict[str, str], list[str]]] = {
    'an unknown part': ({'part': 'nope'}, ["'core' or 'scripting'"]),
    'an unknown section': (
        {'part': 'scripting', 'section': 'no such section'},
        ["no section 'no such section'", "get_guide('scripting', section='<name>', guide_code=", "'Nodes and graphs'"],
    ),
    'a section without the part': (
        {'section': 'Images'},
        ["call get_guide('scripting', section='Images', guide_code="],
    ),
    'a receipt with a section': (
        {'part': 'scripting', 'section': 'Images', 'receipt': 'x'},
        ["get_guide(receipt='<the receipt>', guide_code=", 'a call of its own'],
    ),
    'a receipt never given': (
        {'receipt': 'scripting-0'},
        ["'scripting-0'", "Not read yet: 'Nodes and graphs', ", "get_guide('scripting', section='<name>', guide_code="],
    ),
}


def _quoted(names: Iterable[str]) -> str:
    """Names as get_guide and the gate list them."""
    return ', '.join(map(repr, names))


def test_instructions_fit_and_ask_for_the_guide_on_first_use() -> None:
    text = server.INSTRUCTIONS
    assert len(text) < CLAUDE_CODE_LIMIT
    # nothing up front: a session started for other work never loads the guide
    assert (
        'Do not call get_guide() or any other tool from this server unless the user asks for work in Designer' in text
    )
    assert 'Right before your first Designer tool call in this session, call get_guide()' in text
    assert 'Every later call but cancel_designer_job takes the next code of the list it ends with, as its' in text
    assert 'tell the user' in text
    assert 'AGENTS.md' not in text, 'the guide is GUIDE.md now'
    assert "get_guide('scripting') lists its sections. Read every one" in text
    assert 'tell the user in one line that you have read the scripting part' in text


def test_get_guide_returns_the_core_of_the_guide_file_ending_with_its_codes() -> None:
    core, _ = _parts()
    text = server.get_guide()
    assert text.startswith(core)
    after = text.removeprefix(core)
    assert 'End of the core of the Designer guide (%d characters, complete)' % len(core) in after
    assert len(codes_in(after)) == server.CODES_IN_A_LIST
    assert not headings(text) & set(SCRIPTING_SECTIONS)


def test_the_texts_about_the_codes_say_who_reads_the_guide_and_where_no_code_goes() -> None:
    # the server can't see a compaction or a subagent: it is the agents that keep an unused code to themselves
    # (guide_reading.py). Claude Code gives its subagents no server instructions, so get_guide's description says it too
    core = server.get_guide()
    texts = [server.INSTRUCTIONS, server.get_guide.__doc__, _parts()[0], core.rsplit('\n---\n', 1)[1]]
    for text in map(flat, texts):
        assert 'a subagent' in text and 'compacted' in text, text[:80]
    # beside the list, and before an agent has one: the description is all that a subagent gets then (REVIEW.md SRV-344)
    for text in map(flat, (server.INSTRUCTIONS, server.get_guide.__doc__, texts[-1])):
        assert 'an unused' in text and 'summary, a note or' in text, text[:80]


@pytest.mark.parametrize(
    'rule',
    [
        'Every call but cancel_designer_job and reading this core takes the next code of this list as its guide_code, '
        "get_guide's for the scripting part and its receipt too",  # REVIEW.md SRV-329
        'Each code works once, even if the call fails',  # REVIEW.md SRV-330
        'Once your codes run out or your context was compacted, read this core again for a new list, with get_guide('
        "last_code='<the last code of your list you used>')",
        'which says that you are the same agent: undo_edits then still takes back the steps you made before',
        'That code is spent, so your summary may keep it. Never give it to another agent, which would count as you',
    ],
)
def test_the_core_ends_with_the_rules_of_its_codes(rule: str) -> None:
    assert rule in flat(server.get_guide().rsplit('\n---\n', 1)[1])


def test_the_scripting_part_alone_gives_its_introduction_and_lists_its_sections() -> None:
    introduction = _parts()[1].split('\n## ', 1)[0].rstrip('\n')
    text = _reading_sections()(None)
    assert text.startswith(introduction + '\n\n---\n')
    listed = text.removeprefix(introduction)
    assert re.findall(r'(?m)^- (.*)$', listed) == list(_scripting_sections())
    assert "get_guide('scripting', section='<name>', guide_code='<the next code>')" in listed
    assert 'receipt=' not in text and not headings(text), "no section's text"


def test_the_sections_served_are_the_scripting_part_whole() -> None:
    # none is lost or cut, whatever the headings: two of one name, or one in a code block, would lose text
    read = _reading_sections()
    served = {name: read(name) for name in _scripting_sections()}
    assert ['## ' + name for name in served] == re.findall(r'(?m)^## .*$', without_code(_parts()[1]))
    texts = [text.rsplit('\n\n---\n', 1)[0] for text in (read(None), *served.values())]
    assert '\n\n'.join(texts) == _parts()[1].rstrip('\n')


def test_a_section_is_served_by_its_heading_whatever_the_capitals() -> None:
    read = _reading_sections()
    for name, body in _scripting_sections().items():
        for asked in (name, name.lower(), name.upper()):
            text = read(asked)
            assert text.startswith(body.rstrip('\n')), asked
            assert 'End of the section %r (%d characters, complete)' % (name, len(body.rstrip('\n'))) in text
            assert 'tell the user' not in text.splitlines()[-1].lower(), 'once for the part, not for each section'


def test_a_section_ends_with_those_not_read_yet_and_the_last_one_with_the_receipt() -> None:
    read = _reading_sections()
    names = list(_scripting_sections())
    assert len(names) > 2
    left = names[:]
    receipts = set()
    # from the last to the first, each read twice
    for name in names[::-1]:
        left.remove(name)
        for _ in range(2):
            text = read(name)
            if left:
                end = text.splitlines()[-1]
                assert 'Not read yet: %s.' % _quoted(left) in end and 'receipt=' not in text
            else:
                receipts.add(receipt_in(text))
    assert len(receipts) == 1, 'read again, it gives the same receipt'
    # REVIEW.md SRV-326: what the agent was given, not what it still has in its context
    assert 'Every section has been given to you.' in text


def test_the_receipt_handed_back_opens_the_tools_and_asks_to_tell_the_user() -> None:
    codes = codes_in(server.get_guide())
    texts = [server.get_guide('scripting', section=name, guide_code=codes.pop(0)) for name in _scripting_sections()]
    answer = server.get_guide(receipt=receipt_in(texts[-1]), guide_code=codes.pop(0))
    # REVIEW.md SRV-331: the other tools ran before, and every call still takes a code
    assert 'Every tool now runs' not in answer
    assert 'execute_designer_code and run_designer_script now run, each call with the next code' in answer
    assert 'Tell the user in one line that you have read the scripting part' in answer


@pytest.mark.parametrize('arguments, says', BAD_CALLS.values(), ids=BAD_CALLS)
def test_a_wrong_call_for_the_scripting_part_is_refused_saying_the_right_one(
    arguments: dict[str, str], says: list[str]
) -> None:
    codes = codes_in(server.get_guide())
    refused = _refusal(lambda: server.get_guide(guide_code=codes[0], **arguments))
    assert not [words for words in says if words not in refused], refused
    (reader,) = {*server._CODES.values()}
    assert not reader.scripting.given and not reader.scripting.confirmed


def test_an_empty_option_is_not_given() -> None:
    # a client filling optional fields with empty values (REVIEW.md SRV-147)
    empty = dict.fromkeys(('section', 'receipt', 'last_code'), '')
    assert codes_in(server.get_guide('core', **empty, guide_code=''))
    code, again, *_ = codes_in(server.get_guide())
    listed = server.get_guide('scripting', **empty, guide_code=code)
    assert listed == server.get_guide('scripting', guide_code=again)


def test_the_pitfalls_everyone_hits_are_in_the_core() -> None:
    core, scripting = map(flat, _parts())
    for fact in ('derives from `BaseException`', 'graph.getNodeDefinitions()', 'Blend modes: copy 0'):
        assert fact in core and fact not in scripting, fact


def test_the_core_says_what_a_blend_of_a_grey_image_and_a_colour_one_gives() -> None:
    # ROADMAP item 127: a grey source over a colour destination gave the destination, black, with no error
    facts = flat(section(_parts()[0], '## Library node facts (Designer 16)'))
    assert "gives its `destination`'s type" in facts
    assert 'a `source` of the other type blends as a zero of that type' in facts


@pytest.mark.parametrize('label', ["A blend's opacity", 'A blend of a grey image and a colour one'])
def test_the_core_names_the_section_holding_the_cases_measured_of_a_blend(label: str) -> None:
    # the cases, with their check, stay in the scripting part. An agent that only uses the tools can read that section
    # alone, by the call the core gives
    core, scripting = _parts()
    facts = flat(section(core, '## Library node facts (Designer 16)'))
    assert "The cases measured: %s, in `get_guide('scripting', section='Images')`." % label in facts
    assert '**%s** ("designer facts"' % label in flat(section(scripting, '## Images'))


def test_every_section_a_doc_names_is_one_the_guide_has() -> None:
    # a doc names a section by the call that reads it ("section='Images'"), where its capitals are ignored. The sections
    # of the scripting part name each other in words ("the section Functions")
    sections = tuple(_scripting_sections())
    asked = [(doc, name) for doc, text in repo_docs() for name in re.findall(r"section='(\w[^']*)'", flat(text))]
    assert 'mcp_server/GUIDE.md' in dict(asked)
    assert not [(doc, name) for doc, name in asked if name.casefold() not in map(str.casefold, sections)]
    in_words: list[str] = re.findall(r'\bthe section ([A-Z].{,60})', flat(_parts()[1]))
    assert in_words and not [words for words in in_words if not words.startswith(sections)]


def test_the_servers_code_names_no_section_of_the_scripting_part() -> None:
    # the headings of GUIDE.md are the only list of them. Quoted, as a list in code or a call in a message gives a name:
    # a section may be named by a plain word
    written = [cast(str, module.__file__) for module in (server_tools.guide, server_tools.guide_reading)]
    texts = [Path(path).read_text(encoding='utf-8') for path in written] + [server.INSTRUCTIONS]
    assert not [
        name for name in _scripting_sections() for text in texts if re.search('[\'"]%s[\'"]' % re.escape(name), text)
    ]


def test_the_resource_serves_the_guide_file() -> None:
    assert server.agents_guide() == guide_md()


def test_each_section_of_the_guide_stays_within_its_budget() -> None:
    # agents are told to read every section before writing code, each in a call of its own, and a client may not give a
    # long result whole. Past 50,000 characters, Claude Code saves it to a file and gives the agent the file's path (its
    # docs, https://code.claude.com/docs/en/mcp.md, "MCP output limits and warnings"). On 2026-12-03, after ROADMAP item
    # 134's split by topic, the largest section was Functions, 10,362 characters
    read = _reading_sections()
    for name in (None, *_scripting_sections()):
        size = len(read(name))
        assert size <= GUIDE_SECTION_BUDGET, (
            '%s of the scripting part of GUIDE.md is %d characters as get_guide returns it, over its budget of %d: '
            'split it by subtopic, each with a heading of its own'
            % ('The introduction' if name is None else 'The section %r' % name, size, GUIDE_SECTION_BUDGET)
        )


def test_the_core_of_the_guide_stays_within_its_budget() -> None:
    # every Designer session reads the core whole (get_guide()) before any other tool works, so each character costs
    # all of them. The budget leaves room for about 30 lines of 200 characters (7,667 characters on 2026-11-24, after
    # ROADMAP item 126 trimmed it from 19,981; 7,885 with REVIEW.md INS-47's line)
    core, _ = _parts()
    assert len(core) <= GUIDE_CORE_BUDGET, (
        'The core of GUIDE.md is %d characters, over its budget of %d: move what an agent using only the tools '
        "doesn't need on its first try to where the table of `.claude/rules/docs.md` puts it"
        % (len(core), GUIDE_CORE_BUDGET)
    )


def _within(text: str, limit: int) -> bool:
    """Whether `text` takes at most `limit` bytes in UTF-8."""
    return len(text.encode('utf-8')) <= limit


def test_agents_md_stays_within_its_budget() -> None:
    # AGENTS.md is loaded whole into every session and every agent in this repo, so each byte costs all of them. The
    # budget leaves room for about ten rounds of 100 to 200 bytes (13,145 bytes on 2026-11-20); Claude Code itself warns
    # only from 40 KB
    text = agents_md()
    assert _within(text, AGENTS_MD_BUDGET), (
        'AGENTS.md is %d bytes, over its budget of %d: move what only some work needs to a rule or a skill'
        % (len(text.encode('utf-8')), AGENTS_MD_BUDGET)
    )


def test_the_docs_rule_points_to_the_budget_without_its_figure() -> None:
    # the user, 2026-11-20: the rule every doc change loads names the budget by its constant. The figure stays here
    # alone, as `.claude/rules/docs.md` keeps each fact in one place
    docs = flat(rule('docs.md'))
    assert (
        'AGENTS.md has a byte budget (`AGENTS_MD_BUDGET` in `tests/unit/test_guide.py`), so what only some work needs'
        ' goes in a rule or a skill.' in docs
    )
    figures = (
        f'{AGENTS_MD_BUDGET:,}',
        f'{AGENTS_MD_BUDGET:_}',
        str(AGENTS_MD_BUDGET),
        f'{AGENTS_MD_BUDGET // 1000} KB',
    )
    assert [figure for figure in figures if figure in docs] == []


def test_a_text_within_a_budget_has_at_most_its_bytes() -> None:
    assert _within('a' * 10, 10) and not _within('a' * 11, 10)
    assert not _within('é' * 5, 9), 'bytes, not characters'


def test_each_audience_has_its_own_file() -> None:
    core, scripting = _parts()
    assert headings(core) == set(GUIDE_SECTIONS)
    assert headings(scripting) == set(SCRIPTING_SECTIONS)
    assert headings(agents_md()) == set(AGENTS_SECTIONS)


def test_the_live_check_skill_is_one_claude_code_can_find() -> None:
    assert re.match(
        r"---\nname: live-check\ndescription: '(?:[^']|'')*alone\.run(?:[^']|'')*'\n---\n", skill('live-check')
    )


@pytest.mark.parametrize(
    'fact',
    [
        '`<category>/preparations.py`',
        '**The check lives in the suite:**',
        '**The order:**',
        "**What a scratch run can't prove**",
        '**When the final check fails,**',
        '**The suites.**',
        '<category>/designer_scripts/',
    ],
)
def test_the_procedure_of_live_checks_is_in_the_skill(fact: str) -> None:
    # REVIEW.md TST-219: flat, or a rewrap breaks the test, or hides a copy from the second half
    assert flat(fact) in flat(skill('live-check')) and flat(fact) not in flat(agents_md())


@pytest.mark.parametrize(
    'label',
    [
        '**Tests run at two stages**',
        '**The full suites run only when the user asks:**',
        '**Lint and types always run too**',
    ],
)
def test_agents_md_keeps_the_hard_rules(label: str) -> None:
    assert flat(label) in flat(agents_md()) and flat(label) not in flat(skill('live-check'))


@pytest.mark.parametrize(
    'said', ['**Load the `live-check` skill', "with `alone.run` from a script in the session's scratchpad"]
)
def test_the_rule_of_the_self_test_says_how_a_live_check_runs_even_if_the_skill_is_skipped(said: str) -> None:
    # ROADMAP item 110: moved out of AGENTS.md to the rule every file of the self-test loads, not to the skill, which
    # can't ask for itself
    assert flat(said) in flat(rule('live-checks.md'))
    assert flat(said) not in flat(agents_md()) and flat(said) not in flat(skill('live-check'))


DOC_GLOBS = ['**/*' + suffix for suffix in DOC_SUFFIXES]  # the files whose text is read as docs, comments included
# every rule in .claude/rules/: its `paths:`, and the skill it asks for, or None. Each holds text moved out of AGENTS.md
RULES: dict[str, tuple[list[str], str | None]] = {
    'changing-tools.md': (['mcp_server/server_tools/**/*', 'mcp_server/designer_helpers/**/*'], 'mcp-builder'),
    'live-checks.md': (['tests/test_all_tools/**/*'], 'live-check'),
    'python.md': (['**/*.py'], None),
    'docs.md': (DOC_GLOBS, None),  # where docs, docstrings and comments are written
    'docs-tests.md': (DOC_GLOBS, None),  # on a change of a comment or a docstring too
    'unit-tests.md': (['tests/unit/**/*'], None),
    'waits.md': (  # the code that waits on Designer, Qt or the OS: test_waits.py's folders, the scripts and the tests
        [
            'mcp_server/**/*.py',
            'plugin/**/*.py',
            'client/**/*.py',
            'examples/**/*.py',
            'tests/**/*.py',
            'scripts/**/*.py',
            'designer_preferences.py',
        ],
        None,
    ),
    'designer-code.md': (
        [
            'mcp_server/**/*',
            'plugin/**/*',
            'client/**/*',
            'project_constants.py',
            'designer_preferences.py',
            'tests/test_all_tools/common.py',  # its `raw_request` speaks the bridge protocol (REVIEW.md AGT-70)
        ],
        None,
    ),
    'install.md': (['install.py', 'uninstall.py'], None),
}


@pytest.mark.parametrize('rule_name', sorted(RULES))
def test_a_path_scoped_rule_parses_and_matches_files(rule_name: str) -> None:
    # Claude Code loads it for a matching file (AGENTS.md, Working on this project: Rules for some files only). A rule
    # it can't parse never loads, silently
    patterns = RULES[rule_name][0]
    assert _rule_paths(rule_name) == patterns
    for pattern in patterns:
        assert any(Path(ROOT).glob(pattern)), '%s matches no file' % pattern


@pytest.mark.parametrize('name', sorted(name for name, (_, skill_name) in RULES.items() if skill_name))
def test_a_path_scoped_rule_asks_for_the_skill(name: str) -> None:
    asked = RULES[name][1]
    assert asked and '`%s`' % asked in rule(name) and Path(ROOT, '.claude', 'skills', asked, 'SKILL.md').is_file()


def test_rules_names_every_rule_there_is_and_no_other() -> None:
    # a new rule fails here until RULES has it, and a rule RULES names that no file holds fails too
    assert sorted(RULES) == sorted(path.name for path in Path(ROOT, '.claude', 'rules').glob('*.md'))


@pytest.mark.parametrize('rule_name', sorted(RULES))
def test_a_rule_moved_out_of_agents_md_is_listed_there(rule_name: str) -> None:
    # ROADMAP item 110: PyCharm's read_file loads no rule (AGENTS.md, Working on this project: Rules for some files
    # only), so AGENTS.md lists each one for the agents to read. A rule asking for a skill holds text moved out of
    # AGENTS.md too, so it is listed as well
    listed = re.search(r'(?ms)^\*\*Rules for some files only\*\*.*?(?=^\*\*)', agents_md())
    assert listed and '`%s`' % rule_name in listed.group(0)


def test_the_delegate_skill_is_one_claude_code_can_find_and_agents_md_names_it() -> None:
    # ROADMAP item 110: what a brief holds, loaded before starting an agent. The test below reads its frontmatter, and
    # test_review_lookup.py checks every skill's description is valid YAML
    text = skill('delegate')
    assert '`.claude/skills/delegate/SKILL.md`' in agents_md()
    assert "**The brief is the agent's only context about the task.**" in text
    assert "only context about the task.** Don't paste" not in agents_md(), 'one home'


def test_monitors_events_count_as_output_of_unknown_size() -> None:
    # the user, 2026-11-20: "yes add it". Monitor's events land in the lead's context, so its command is filtered as a
    # read is capped. The rule holds it, not a hook (the user's choice), and the story points to it
    caps = flat(agents_md()).split('**Any other output of unknown size is capped in the call itself,**')[1]
    assert (
        "Monitor too: its events land in the lead's context, so the lead filters its command to the few lines it acts "
        'on. A log to read goes to the `analyst`, and waiting for an end is a background Bash that exits on it (the '
        '`delegate` skill, `.claude/skills/delegate/SKILL.md`, A long run).'
    ) in caps.split('**')[0]
    assert '**A long run**' in skill('delegate')
    assert "Monitor's events count too (AGENTS.md, Delegating to subagents)" in flat(story_md())


@pytest.mark.parametrize('trigger', ['before starting or resuming an agent', 'before continuing the loop from PLAN.md'])
def test_agents_md_and_the_delegate_skill_give_the_same_triggers(trigger: str) -> None:
    # REVIEW.md AGT-81: a round of fixes resumes the developer, and a session's start or a compaction continues the loop
    # from PLAN.md, whose stop list is in the skill alone. AGENTS.md says when to load the skill, and Claude Code
    # matches the skill's description
    description = re.match(r'---\nname: delegate\ndescription: (.*)\n---\n', skill('delegate'))
    assert description and trigger.lower() in description.group(1).lower()
    assert trigger.lower() in flat(agents_md()).lower()


# the forms a link to AGENTS.md took for what moved out of it to a rule or a skill, where the link names no section,
# names one AGENTS.md still has, or names the part in prose. Of the moved parts, only those named in lowercase are
# found in any prose form: the callbacks, navigating and checking, and the `mcp-builder` paragraph (REVIEW.md TST-611).
# The other forms are found as the links gave them (ROADMAP item 110; REVIEW.md AGT-66, AGT-72). A link naming a
# section AGENTS.md no longer has is test_every_pointer_names_a_section_its_file_has's
#
# where the pointer finder reads prose, in its own grammar (`doc_pointers.py`): a name in lowercase after a pointer to
# AGENTS.md, or after the name of a section and a part's separator. The finder reads a capitalised name as a section's,
# so this leaves it out. "AGENTS.md: " is no pointer to the finder, so this adds it
PROSE_AFTER_AGENTS_MD = r'AGENTS\.md`?(?:%s|:\s+)(?:[A-Z][^)]*?%s)?(?=[a-z])' % (AFTER_FILE, TO_PART)
MOVED_OUT = (
    r"AGENTS\.md(?:'s)?,?\s+(?:typing\s+(?:rules|paragraph)|mark(?:ed)?\b|registration\s+note)",
    r'(?:mark|platform\s+reason)\s+AGENTS\.md\s+asks\s+for',
    r'AGENTS\.md\s+(?:now\s+)?asks\s+for\s+the\s+most\s+specific\s+type',
    r'AGENTS\.md\s+command\b',
    r'AGENTS\.md:\s+a\s+fake',
    # the review rules, under a bold label AGENTS.md still has
    r"AGENTS\.md(?:'s)?[^)]{0,40}?\bReviews\s+go\s+in",
    # the wait rule, PyCharm's tools and the `mcp-builder` skill, named in prose within a few words, the link's
    # parentheses not closed between them
    PROSE_AFTER_AGENTS_MD + r'[^)]{0,40}?\b(?:callback|navigating\s+and\s+checking|the\s+`mcp-builder`\s+paragraph)',
    # the loop, named in prose
    r"AGENTS\.md\s+lists\*\*\s+\(The\s+loop\s+is\s+the\s+lead's",
    # the wait rule, and the skills' rules, named by the file's name alone
    r'(?:\btime|\bstate|_until\s+instead)\s+\(AGENTS\.md\)',
    r'wait\s+rule\s+in\s+AGENTS\.md',
    r'`(?:mcp-builder|live-check)`\s+skill(?:\s+first)?\s+\(AGENTS\.md\)',
    # PyCharm's tools, the routing table, the loop, the server's instructions, the hooks' rules, a hung quit's file
    r"PyCharm's\s+tools\s+first[^)]{0,60}\(AGENTS\.md",
    r'PyCharm\s+has\s+open\s+\(AGENTS\.md\)',
    r'brief\s+per\s+runner\s+\(AGENTS\.md',
    r'small\s+steps\s+\(AGENTS\.md\)',
    r'the\s+limit\s+is\s+in\s+\[AGENTS\.md\]',
    r'limits\s+and\s+the\s+rules\s+are\s+in\s+AGENTS\.md',
    r"quit's\s+result\s+names\s+\(AGENTS\.md",
    # how to document a finished item, and the size of a whole page a fetch returns (REVIEW.md AGT-82)
    r'as\s+AGENTS\.md\s+describes',
    r'whole\s+(?:#\s+)?page[^)]{0,60}?\(AGENTS\.md',
    # how the lead writes PLAN.md, and the merge, both moved from Working on this project to the `delegate` skill
    # (REVIEW.md TST-605). The final check before the merge stays AGENTS.md's (Running the tests)
    r'\blead\s+writes\s+PLAN\.md\b[^)]{0,80}?\(AGENTS\.md',
    r"(?:\bsquash|\bthe\s+merge\b|outlast\s+the\s+branch|branch's\s+last\s+commit)[^)]{0,60}?"
    r'\(AGENTS\.md(?=\)|,\s+Working\s+on\s+this\s+project)',
)
MOVED_OUT_LINK = re.compile('|'.join(MOVED_OUT))

# sentences pointing into AGENTS.md, `%s` standing for its name, each with what finds it: 'section' when it names a
# section AGENTS.md no longer has (the pointer finder), 'pattern' for the other stale forms (MOVED_OUT), None when it
# is correct
POINTERS_INTO_AGENTS_MD = [
    # the stale forms the move left (REVIEW.md AGT-66, AGT-72)
    ("one that stays takes %s's mark (typing)", 'pattern'),
    ("other than %s's marked `[explicit-any]`", 'pattern'),
    ("as %s's typing rules say", 'pattern'),
    ("%s's typing paragraph gives the mark and its line", 'pattern'),
    ('%s now asks for the most specific type', 'pattern'),
    ('with lint and types (the %s command).', 'pattern'),
    ("%s's registration note", 'pattern'),
    ('(%s, PyCharm)', 'section'),
    ('the platform reason %s asks for', 'pattern'),
    ("(%s: a fake standing in for a type it can't subclass)", 'pattern'),
    # the stale forms the moves of ROADMAP item 110's last step left
    ('(%s,\n  Keeping the docs current, says which fact goes where)', 'section'),
    ("as the table in %s's Keeping the docs current says", 'section'),
    ('as %s\'s "Keeping the docs current" table says', 'section'),
    ('(%s, Wait for callbacks)', 'section'),
    ('(%s: callbacks first, never a time measured here)', 'pattern'),
    ("%s's rule (callbacks, a poll every 100 ms, limits as safety nets)", 'pattern'),
    ('never a fixed time (%s). The', 'pattern'),
    ('a time measured here\n    # after a state (%s)', 'pattern'),
    ('goes through _until instead\n    (%s).', 'pattern'),
    ('the wait rule in %s, added after it', 'pattern'),
    ('(%s, Simplify the change before reviewing it)', 'section'),
    ('(%s, Working on this project: navigating and checking code)', 'pattern'),
    ('in its\n> %s (the `mcp-builder` paragraph)', 'pattern'),
    ('load the `mcp-builder` skill (%s).', 'pattern'),
    ('Load the `mcp-builder`\nskill first (%s).', 'pattern'),
    ('load the `live-check` skill (%s).', 'pattern'),
    ("(%s, The loop is the lead's)", 'section'),
    ("only for what %s lists** (The loop is the lead's)", 'pattern'),
    ('(%s, An agent that stops to ask)', 'section'),
    ('%s, Delegating to subagents (A long run): the developer', 'section'),
    ('%s (Delegating to subagents, A long\nrun)', 'section'),
    ('(%s, Deploying and diagnosing: How changes reach the\nagents)', 'section'),
    ("PyCharm's tools first, then `grep` when they don't help (%s, Working on this\n  project)", 'pattern'),
    ('the limit is in [%s](%s), Working on this project', 'pattern'),
    ('The limits and the rules are in %s, Delegating to subagents.', 'pattern'),
    ("the sample file the quit's result names\n  (%s, Deploying and diagnosing)", 'pattern'),
    ('# %s: a state no callback says is looked at every 100 ms', 'pattern'),
    ('the project PyCharm has open\n    (%s).', 'pattern'),
    ('gathered in one brief per runner (%s, Delegating to\n  subagents)', 'pattern'),
    ("after a step of the lead's loop, or a group of small steps (%s), or when", 'pattern'),
    ('and document the result as %s describes; checked', 'pattern'),
    ('a fetch may return a whole page, up to 100,000 characters, into your context (%s, Delegating', 'pattern'),
    ('as a fetch may return a whole\n    # page into the context (%s, Delegating to subagents)', 'pattern'),
    # the stale forms of PLAN.md's writing and the merge (REVIEW.md TST-605), the story's old line first
    ('The lead writes PLAN.md: the work in steps, each in full detail (%s, Working on this project).', 'pattern'),
    ("The merge into `main` is a squash, on the user's word (%s, Working on this project)", 'pattern'),
    ('what must outlast the branch is in DECISIONS.md or ROADMAP.md before the merge (%s)', 'pattern'),
    ("the lead deletes PLAN.md in the branch's last commit (%s, Working on this project)", 'pattern'),
    ('(%s, The merge)', 'section'),
    # the review rules, moved to the review skills from under a bold label still there
    ('each entry as in (%s, Reviews go in REVIEW.md)', 'pattern'),
    # a moved part named in lowercase, which the pointer finder reads as prose (REVIEW.md TST-611)
    ('(%s, callbacks first)', 'pattern'),
    ('(%s, Working on this project: wait for callbacks)', 'pattern'),
    ('(%s, Working on this project: the `mcp-builder` paragraph)', 'pattern'),
    # correct sentences both tests must leave alone
    ('%s marks the rule as the lead decided', None),
    ('%s commands no agent to commit', None),
    ('%s asks for a test with every change', None),
    ('%s, Running the tests', None),
    ('(%s, Start with the tests)', None),
    ('the `analyst` agent (%s, Delegating to subagents).', None),
    ('%s, Working on this project (Rules for some files only), lists them', None),
    ('the limits %s states (Delegating to subagents)', None),
    ('(%s, Deploying and diagnosing, points here)', None),
    ('the lead commits (%s), with `REVIEW.md` in the same commit', None),
    ('the final check before the squash merge (%s, Running the tests), when the brief asks', None),
    ('the final check (%s, Running the tests) and then the squash merge', None),
    ('A subagent never writes PLAN.md (%s, Working on this project)', None),
    ('Push, or merge into `main`, only when the user asks (%s)', None),
]


@pytest.mark.parametrize('sentence, found_by', POINTERS_INTO_AGENTS_MD)
def test_the_moved_out_patterns_find_the_stale_forms_only(sentence: str, found_by: str | None) -> None:
    # the file's name is filled in here, so that this file holds no stale link for the test below to find
    assert bool(MOVED_OUT_LINK.search(sentence.replace('%s', 'AGENTS.md'))) == (found_by == 'pattern')


def _stale_links(link: re.Pattern[str]) -> list[str]:
    """Each match of `link` in `repo_texts`, as `<file>: <match>`."""
    return ['%s: %s' % (name, m.group(0)) for name, text in repo_texts() for m in link.finditer(text)]


def test_no_link_points_to_agents_md_for_what_moved_to_a_rule() -> None:
    stale = _stale_links(MOVED_OUT_LINK)
    assert not stale, stale


@pytest.mark.parametrize(
    'file, sentence, dangles',
    [('AGENTS.md', sentence, found_by == 'section') for sentence, found_by in POINTERS_INTO_AGENTS_MD]
    + [
        # the forms of a name the finder reads: quoted, possessive, in backticks, after a comment's or a quote's marker
        # on each line, shortened, followed by prose or by a part of the section
        ('AGENTS.md', '%s ("Start with the tests, always (TDD)"); this is the procedure', False),
        ('AGENTS.md', '%s\'s "Keep it yourself": the lead', False),
        ('AGENTS.md', "%s's (Running the tests)", False),
        ('AGENTS.md', '`%s`, Running the tests. The commands', False),
        ('AGENTS.md', '# point to %s, Running the tests\n    says = re.compile(r"final")', False),
        ('AGENTS.md', '# (%s, Working on this\n# project: Rules for some files only)', False),
        ('AGENTS.md', '%s, Running the tests and the `live-check` skill', False),
        ('AGENTS.md', '(%s, Working on this project and Running the tests, point here)', False),
        ('AGENTS.md', '(%s, Working on this project and Running the test suites, point here)', True),
        ('AGENTS.md', '%s\'s "a claim without a test is a guess" applies', False),
        ('AGENTS.md', '(%s, README.md)', False),
        ('AGENTS.md', '%s, Running the test suites', True),
        ('AGENTS.md', '# (%s, Keeping the\n# docs current)', True),
        ('AGENTS.md', '> (%s, Keeping the\n> docs current)', True),
        ('AGENTS.md', '%s (Working on this project, Rules for all files)', True),
        ('DECISIONS.md', '(%s, Project rules; ROADMAP item 105)', False),
        ('DECISIONS.md', '(%s, No agent has a write guard)', False),
        ('DECISIONS.md', '(%s, Output...), so ask first', False),
        ('DECISIONS.md', '%s, "No job starts sooner than 30 ms after the one before ended"; the wait rule', False),
        ('DECISIONS.md', '(%s, the 3D screenshot entry)', False),
        ('DECISIONS.md', '(%s, Projects rules)', True),
        ('DECISIONS.md', '%s, "No job starts sooner than 20 ms"', True),
        # a section of the guide, alone or with a part of it, and a part's bold label alone (REVIEW.md TST-1194)
        ('mcp_server/GUIDE.md', '(%s, Images)', False),
        ('mcp_server/GUIDE.md', '(%s, Functions: Types)', False),
        ('mcp_server/GUIDE.md', '(%s, Function nodes: Types)', True),
        ('mcp_server/GUIDE.md', '(%s, Functions: Kinds)', True),
        ('mcp_server/GUIDE.md', '(%s, Sampling an image)', False),
    ],
)
def test_the_pointer_finder_finds_a_name_its_file_lacks(file: str, sentence: str, dangles: bool) -> None:
    # the file's name is filled in here, so that this file holds no dangling pointer for the test below to find. Of the
    # stale forms, it finds those naming a section AGENTS.md no longer has. Those naming a section AGENTS.md still has,
    # with the content moved out, are MOVED_OUT's, as are those naming no section and those naming the part in prose,
    # as far as MOVED_OUT's comment says
    name = Path(file).name
    found = dangling_pointers(sentence.replace('%s', name), name, labels(read(file)))
    assert bool(found) == dangles, found


def test_a_bold_label_is_never_paired_from_the_stars_of_inline_code() -> None:
    # REVIEW.md TST-1198: a `**` in code paired with the next label's, and every label after it was read wrong
    assert labels('- `2 ** x` is a power\n- **Types:** an `add`\n- **Swizzles:** an int') == {'Types', 'Swizzles'}


@pytest.mark.parametrize('file', ['AGENTS.md', 'DECISIONS.md', 'mcp_server/GUIDE.md'])
def test_every_pointer_names_a_section_its_file_has(file: str) -> None:
    # a pointer names the section by a heading or a bold label of the file (`doc_pointers.py`), so a heading renamed
    # fails here until its pointers follow (ROADMAP item 134; REVIEW.md TST-1194). Pointers into the skills, the rules
    # and README.md aren't read: they name a step or a point of a list as well
    known = labels(read(file))
    dangling = [
        '%s: %s' % (name, found)
        for name, text in repo_texts()
        for found in dangling_pointers(text, Path(file).name, known)
    ]
    assert not dangling, dangling


def _cells(row: str) -> int:
    """The cells of a row of a Markdown table that opens and closes with `|`: every `|` between them ends a cell, one
    in code too, but not one after a backslash (GitHub's tables, GFM)."""
    return row.replace('\\|', '').count('|') - 1


def test_no_doc_writes_a_placeholder_github_drops() -> None:
    # REVIEW.md TST-639: GitHub drops a tag it doesn't know, such as a bare `<date>` or `<who>`, so a placeholder of a
    # tag's form goes in backticks. README's collapsible section is HTML on purpose
    kept = ('<details>', '<summary>')
    found = ['%s: %s' % (name, tag) for name, text in repo_docs() for tag in bare_tags(text) if tag not in kept]
    assert not found, found


def test_every_row_of_a_docs_table_has_as_many_cells_as_its_header() -> None:
    # REVIEW.md TST-613, TST-615: ROADMAP item 111's row had 4 cells in a table of 6, and GitHub showed its steps under
    # Why and left the next cells empty. Every doc's tables are read, an indented one too, but not a fenced example.
    # REVIEW.md is no doc of `repo_docs`, but its tables before the review log are the lead's to write: the status
    # table, and the table by model, which gets the figures of each review
    review = read('REVIEW.md').split('\n## Review log\n')[0]
    wrong = []
    for name, text in (*repo_docs(), ('REVIEW.md', review)):
        header = 0
        for line in without_code(text).splitlines():
            row = line.strip()
            if not row.startswith('|'):
                header = 0  # the table ended
            elif not header:
                header = _cells(row)
            elif _cells(row) != header:
                wrong.append('%s: %d of %d cells: %s' % (name, _cells(row), header, row[:80]))
    assert not wrong, wrong


@functools.cache
def _repo_paths() -> frozenset[str]:
    """The files `repo_files` lists that are on disk, and their folders, with `/` between folders. The repository's
    own folder is `.`."""
    files = [Path(name).as_posix() for name in repo_files() if Path(ROOT, name).is_file()]
    return frozenset(files) | {str(folder) for name in files for folder in PurePosixPath(name).parents}


def _dead_links(name: str, text: str) -> list[str]:
    """The relative links of the Markdown `text`, the file `name`'s, that lead to no file or folder of the repository.
    A link resolves from its file's folder, and its target must be one of `_repo_paths`, in the same case, as on GitHub.
    Code is left out: `defaultdict[str, Any](int)` is no link."""
    folder = Path(name).parent.as_posix()
    targets: list[str] = re.findall(r'\]\(([^)\s:#]+)(?:#[^)]*)?\)', re.sub(r'(?ms)^```.*?^```|`[^`\n]*`', '', text))
    return [target for target in targets if posixpath.normpath(posixpath.join(folder, target)) not in _repo_paths()]


@pytest.mark.parametrize(
    'target, dead',
    [
        ('../ROADMAP.md', False),
        ('../.claude/rules/', False),
        ('..', False),
        # REVIEW.md TST-607: dead on GitHub, though `Path.exists` finds each here (the wrong case on a case-insensitive
        # volume)
        ('../roadmap.md', True),
        ('../mcp_server/venv', True),  # a folder git ignores
        ('../../%s/ROADMAP.md' % Path(ROOT).name, True),  # this file, by a path out of the repository
    ],
)
def test_a_link_leads_to_a_file_only_as_on_github(target: str, dead: bool) -> None:
    assert _dead_links('docs/agent-workflow.md', '[the link](%s)' % target) == ([target] if dead else [])


def test_every_relative_link_in_the_docs_leads_to_a_file() -> None:
    # REVIEW.md AGT-82: docs.md's `[ROADMAP.md](ROADMAP.md)`, moved from the root to `.claude/rules/`, led nowhere
    dead = ['%s: %s' % (name, target) for name, text in repo_docs() for target in _dead_links(name, text)]
    assert not dead, dead


# each home of a part moved out of AGENTS.md, with a phrase of each part it holds
MOVED_HOMES = {
    '.claude/rules/python.md': (
        "which `search_symbol` doesn't give",
        '**Simplify the change before reviewing it.**',
        '**Keep each file to its main logic.**',
    ),
    '.claude/rules/waits.md': ('**Wait for callbacks, never for measured times.**',),
    '.claude/rules/docs.md': ('| Kind of knowledge | Where it goes |', '**Subject and verb first.**'),
    '.claude/rules/changing-tools.md': ("Its defaults this project doesn't follow",),
    '.claude/rules/designer-code.md': (
        'must stay under 4,096 characters',
        "A port change must reach the plugin (Designer's environment) and the server alike.",
    ),
    '.claude/rules/live-checks.md': ('**Live checks while working: a scratch run.**',),
    '.claude/skills/project-code-review/SKILL.md': ('Each finding is one entry starting with a checkbox',),
    '.claude/skills/delegate/SKILL.md': (
        '| Agent | What to give it |',
        "**The loop is the lead's**",
        '**The `analyst` and the `code-reviewer` only read, by their instructions:**',
        '**An agent that stops to ask**',
        '**A long run**',
        '**Pass `model` on an Agent call only when the user asks for another model for that run**',
        '**What comes back is evidence, not a verdict:**',
        '**How changes reach the agents**',
        # REVIEW.md AGT-87: what only the lead needs, at a branch's start and end
        "If it isn't, research the branch's work first, with analysts",
        '**The merge** into `main` is a squash',
    ),
    '.claude/skills/live-check/SKILL.md': ('**When a Designer crashed or hung:**',),
}


@pytest.mark.parametrize('part, home', [(part, home) for home, parts in MOVED_HOMES.items() for part in parts])
def test_a_part_moved_out_of_agents_md_has_one_home(part: str, home: str) -> None:
    # ROADMAP item 110: each part only some work needs is where that work loads it, and AGENTS.md keeps a pointer.
    # Every doc counts, so a copy in a second rule, skill or agent file fails too (REVIEW.md TST-604). The story is left
    # out: it retells the setup by design (`.claude/rules/docs.md`, Keeping the docs current)
    wanted = flat(part)
    found = {name for name, text in repo_docs() if name != 'docs/agent-workflow.md' and wanted in flat(text)}
    assert found == {home}


# where a doc names AGENTS.md as an authority, or as the home of a kind of fact, it names the rules and skills that hold
# what moved out of AGENTS.md too (REVIEW.md AGT-83, AGT-84)
BESIDE_AGENTS_MD = {
    '.claude/rules/python.md': ('goes against AGENTS.md, a rule or skill it points to, or DECISIONS.md',),
    '.claude/agents/developer.md': (
        'AGENTS.md and the rules and skills it points to are your authority',
        'the sibling, AGENTS.md, a rule or skill AGENTS.md points to, GUIDE.md or DECISIONS.md settles it',
    ),
    '.claude/agents/code-reviewer.md': ('an AGENTS.md section, a rule or skill AGENTS.md points to, a GUIDE.md rule',),
    '.claude/skills/address-review/SKILL.md': (
        'a sentence of AGENTS.md, a rule or skill AGENTS.md points to, GUIDE.md or README.md that the fix made untrue',
        "A choice that AGENTS.md, a rule or skill AGENTS.md points to, or the code's comments already answer",
    ),
    '.claude/rules/docs.md': (
        '**AGENTS.md**, Deploying and diagnosing, or the rule or skill it points to for that work',
    ),
    # what wins over the `mcp-builder` skill, and what waits for the user's word (REVIEW.md AGT-90)
    '.claude/rules/changing-tools.md': (
        'Where it differs from AGENTS.md, a rule or skill AGENTS.md points to, or this file',
    ),
    'AGENTS.md': ("Where this file, or a rule or skill it points to, waits for the user's word",),
}


@pytest.mark.parametrize('path, said', [(path, said) for path, says in BESIDE_AGENTS_MD.items() for said in says])
def test_a_doc_naming_agents_md_as_an_authority_names_its_rules_and_skills_too(path: str, said: str) -> None:
    assert said in flat(read(path))


def test_one_doc_says_when_a_rule_loads() -> None:
    # REVIEW.md AGT-67, AGT-71: a Read, a Write, and a Bash `sed -n` or `grep` printing the file unpiped each load a
    # matching rule; a `wc -c`, a piped command and PyCharm's read_file don't (measured 2026-11-19). A `cat`, a `head`
    # and a `tail` do too, their output saved to a file past the cap included (measured 2026-11-20). After a compaction
    # the next such read loads it again (seen 2026-11-20). AGENTS.md says so once, and the other docs point there
    # instead of giving a trigger of their own, but the story, which retells it by design
    commands = '`cat`, `head`, `tail`, `sed -n` or `grep` prints its lines unpiped'
    rules = flat(agents_md()).split('**Rules for some files only**')[1].split('- `python.md`')[0]
    assert (
        "once per agent and again after a compaction, when a Read or a Write touches a file the rule's `paths:` match,"
        ' or a Bash ' + commands in rules
    )
    assert (
        "A `wc -c`, a piped command and PyCharm's `read_file` load none (measured 2026-11-19 and 2026-11-20; the"
        ' compaction, 2026-11-20)' in rules
    )
    assert 'or a shell ' + commands in flat(story_md())
    stale = _stale_links(re.compile(r'Read\s+(?:or\s+Write\s+)?opens|read\s+or\s+edited|Bash\s+read\b'))
    assert not stale, stale


def test_the_mcp_builder_description_covers_changing_a_tool_here() -> None:
    text = skill('mcp-builder')
    found = re.search(r'(?m)^description: (.*)$', text)
    assert found, 'a description line'
    assert 'before adding, merging or removing a tool or changing its parameters' in found.group(1)
    assert ': ' not in found.group(1), 'would end the plain YAML value and break the frontmatter'


def test_agents_md_asks_for_the_rules_before_touching_the_bridge() -> None:
    # REVIEW.md TST-204: they were loaded automatically before the split
    assert 'before touching the bridge, the token or the plugin, or running anything against Designer' in flat(
        agents_md()
    )


def test_a_tools_only_agent_is_told_the_units() -> None:
    # REVIEW.md TST-205: the core is all it reads, and pixels passed as log2 were taken silently
    core, scripting = map(flat, _parts())
    assert '`$outputsize` is log2' in core and 'node **centres**' in core
    assert '**Graph size** is log2' not in scripting and 'node **centres**' not in scripting, 'one place'
    ops = flat(_described('apply_edits', 'ops'))
    assert 'log2' in ops and 'centre' in ops


def test_the_core_names_the_tool_that_gives_the_slider_range_it_asks_for() -> None:
    # REVIEW.md TST-827: the core asks for values inside the slider range, so it says which tool gives one
    tools = flat(section(_parts()[0], '## Which tool for what'))
    assert 'pick values inside the slider range' in tools
    assert re.search(r'`describe_node` for [^.]*slider ranges', tools), tools


def test_apply_edits_says_which_of_two_gradient_keys_at_one_position_shows() -> None:
    # REVIEW.md SRV-245: an agent setting a hard edge with apply_edits reads its ops, not the scripting part. The
    # `params` check of keys measures it at the default interpmode alone (tests/test_all_tools/params/checks.py), so
    # the sentence names that mode, and so does the one on a colour input, measured there too (REVIEW.md SRV-246)
    ops = flat(_described('apply_edits', 'ops'))
    assert 'At interpmode 0, of two keys at one position, the first listed shows.' in ops
    assert 'At interpmode 0, a colour input gave every pixel the colour of the key at position 0' in ops
    assert 'first listed' not in flat(_parts()[1]), 'one place'


def test_the_core_names_every_tool() -> None:
    # REVIEW.md TST-1482: an agent that uses only the tools reads the core alone, and open_package was missing there
    core = _parts()[0]
    assert sorted(tool for tool in _tools()[1] if not re.search(r'`%s\b' % tool, core)) == []


def test_the_core_routes_a_misbehaving_bridge_to_the_log() -> None:
    # REVIEW.md TST-835: no error message points to the log, and an agent reads read_designer_log's docstring only once
    # it has picked the tool
    assert '**Diagnose:** `read_designer_log`' in flat(section(_parts()[0], '## Which tool for what'))


def test_the_cores_rules_ask_to_say_of_each_change_suggested_whether_it_was_tried() -> None:
    # the user, 2026-12-27: in the rules, which an agent that only answers a question also reads. At the end of the Loop,
    # ten answers of a fresh Claude gave a tip that it hadn't tried, and none said so
    rules = flat(section(_parts()[0], "## Rules that protect the user's work"))
    assert ' - **Say of each change you suggest whether you tried it.** - ' in rules


def test_our_texts_name_the_panel_as_designers_window_does() -> None:
    # its title is `Blend - PROPERTIES` (the editor_open_and_zoom check of the panel). An agent repeats our name to the
    # user, who looks for it on screen
    old = re.compile(r'[Pp]arameters?[\s#]+panel')
    assert len(repo_texts()) > 200, 'only %d files scanned' % len(repo_texts())
    # ROADMAP.md's entries quote the old name
    assert [name for name, text in repo_texts() if name != 'ROADMAP.md' and old.search(text)] == []
    # the one place that explains the value `parameters`, and the title of the panel with nothing in it
    said = _described('screenshot_designer', 'panel')
    assert "'parameters' shows the Properties panel, titled PARAMETERS while nothing is in it" in said


def test_export_outputs_says_which_map_was_measured_against_the_cooked_render() -> None:
    # REVIEW.md SRV-247: the `render` check compares the height map alone (tests/test_all_tools/render/checks.py), and
    # renders of an AO map differ far more (ROADMAP item 17)
    _, tools = _tools()
    said = flat(tools['export_outputs'])
    assert 'An exported height map was within a few 1/65535 steps of the cooked render' in said
    assert 'Its textures are within' not in said


def test_the_two_renders_say_when_a_published_material_looks_different_from_designer() -> None:
    # the `render` check of a noise in a graph sized by its parent, then in one of a fixed size. The old sentence, on a
    # height map alone, was read as true of any graph
    _, tools = _tools()
    said = flat(tools['export_outputs'])
    assert "It gives what Designer's 2D view shows." in said
    # by default, set_graph_size makes the size follow the parent (REVIEW.md SRV-485)
    fixed = "With the graph's size fixed (set_graph_size with overridable=False)"
    assert 'In a graph whose size follows its parent' in said and fixed in said
    assert 'can differ from what Designer shows: export_outputs says when' in flat(tools['render_sbs'])


def test_the_default_of_grayscale_conversion_advanced_is_given_once() -> None:
    # REVIEW.md SRV-248: the scripting part's list of the measured greys holds it (the `bitmaps` check of greys)
    _, tools = _tools()
    said = flat(tools['analyze_reference'])
    assert '(not Grayscale Conversion Advanced)' in said and 'Desaturation' not in said
    assert 'Its default is Desaturation.' in flat(section(_parts()[1], '## Images'))


def test_the_core_says_to_name_the_graph_once_several_agents_work() -> None:
    # the server refuses the other calls (test_graph_named.py) and can't read raw code
    rules = flat(section(_parts()[0], "## Rules that protect the user's work"))
    assert '**Name the graph in every call once another agent works here too,** in raw code as well' in rules
    assert '`designer_status` names the open one.' in rules
    # REVIEW.md SRV-340, TST-1222
    assert (
        'A screenshot is not refused: one of the window, the graph, the 2D view or the Properties panel names the'
        in rules
    )
    assert "A '3d' one shows the material of the graph opened last, so pass it `graph`" in rules


def test_the_texts_on_a_second_agent_say_that_it_counts_once_it_used_a_code() -> None:
    # REVIEW.md SRV-345: a reading of the guide alone makes none (guide_reading.py, _several_agents)
    assert 'Once several agents have used a code, a gated' in flat(server_tools.core._tool.__doc__ or '')
    assert 'once a second agent has used a code, a call' in flat(read('ROADMAP.md'))


def test_the_core_says_how_to_split_designer_work_across_agents() -> None:
    # what only the agent that starts the others can act on. The rules say the rest, to every agent: the graph named, whose
    # step an undo takes back
    split = flat(section(_parts()[0], '## Splitting Designer work across agents'))
    for said in (
        'Designer runs their calls one at a time',
        'A brief holds no code of yours',
        'targets of its own',
        'Give each graph a name that no other open graph has',
        "'s report says what it undid",
        'once the others have stopped',
        'The main session takes those back',  # not a subagent that started its own child
    ):
        assert said in split, said
    kept = split.partition('**Keep for yourself**')[2]
    for tool in ('cancel_designer_job', 'set_link_display', 'save_package', 'launch_designer', 'quit_designer'):
        assert '`%s`' % tool in kept, tool


def test_the_readme_says_what_a_person_meets_when_claude_counts_as_another_agent() -> None:
    # REVIEW.md TST-1221: someone alone with one Claude read that another agent works there
    rows = [row for row in read('README.md').splitlines() if row.startswith('|') and 'Not run: ...' in row]
    assert len(rows) == 1 and '`guide_code`' in rows[0] and 'a `graph`' in rows[0]
    assert 'Nothing to do' in rows[0] and 'a `/clear`' in rows[0]
    update = flat(read('README.md')).partition('**After updating this folder**')[2][:400]
    assert 'reconnect `substance-designer` in `/mcp`' in update


def test_the_readme_says_which_models_to_use_for_designer_work() -> None:
    # the user, 2026-12-04: "yes Haiku is out of the question". Measured: guide_reading.py's docstring
    asked = flat(section(read('README.md'), '## What you can ask for'))
    assert 'Use Sonnet or Opus for Designer work' in asked and 'Haiku can go on without the guide' in asked
    assert 'Haiku' not in guide_md()


CLAUDE_CODE_SUITE = '`mcp_server/venv/bin/python tests/claude_code`'


@pytest.mark.parametrize(
    'doc, says',
    [
        ('AGENTS.md', 'only when the user asks'),
        ('README.md', 'only when you ask'),
        ('.claude/skills/live-check/SKILL.md', 'only when the user asks'),
        ('.claude/agents/runner.md', 'when the brief says that the user asked for it'),
    ],
)
def test_each_doc_naming_the_suite_of_claude_code_says_it_runs_only_when_the_user_asks(doc: str, says: str) -> None:
    # the user, 2026-12-04: "just a separate one to run sometimes". It uses their Claude plan
    named = [flat(text) for text in _paragraphs(read(doc)) if 'tests/claude_code`' in text]
    assert any(says in text for text in named), named


def test_the_command_of_the_suite_of_claude_code_is_in_the_skill_and_the_readme() -> None:
    assert CLAUDE_CODE_SUITE in flat(skill('live-check')) and CLAUDE_CODE_SUITE in flat(read('README.md'))


def test_designer_status_says_the_library_packages_the_tools_loaded_are_listed() -> None:
    # REVIEW.md SRV-249: describe_node and apply_edits' add load them as user packages, and they stay loaded
    _, tools = _tools()
    assert "library packages the tools loaded, their file in Designer's packages folder" in flat(
        tools['designer_status']
    )


def test_the_core_says_when_outputsize_is_an_offset() -> None:
    # REVIEW.md TST-213: `expose` of a value read as log2 computed 8192 px on a 512 px graph
    core, scripting = map(flat, _parts())
    assert 'while inherited it is a log2 offset, and so is a graph input bound to it' in core  # REVIEW.md HLP-90
    # REVIEW.md TST-221: a Pixel Processor computed the graph's 2048 px from a 512 px input
    assert (
        'Generators inherit the graph size; filters inherit from their input, a Pixel Processor from the graph' in core
    )
    assert 'is a log2 offset' not in scripting and 'Generators inherit' not in scripting, 'one place'


def test_the_core_names_the_tools_that_refuse_too_large_a_size() -> None:
    # REVIEW.md HLP-84
    assert '`apply_edits`, `sweep_param`, `create_graph` and `set_graph_size` refuse more' in flat(_parts()[0])


@pytest.mark.parametrize('tool', ['create_graph', 'set_graph_size'])
def test_the_size_tools_state_the_largest_size(tool: str) -> None:
    # REVIEW.md HLP-84
    assert '13 is 8192 px, the largest' in flat(_described(tool, 'size_log2'))


def test_the_hot_reload_rule_is_among_the_rules() -> None:
    # REVIEW.md TST-212: AGENTS.md sends whoever touches the plugin to the guide's rules
    core = _parts()[0]
    assert 'Never hot-reload' in section(core, "## Rules that protect the user's work")
    assert core.count('Never hot-reload') == 1


def test_the_core_gives_the_rules_the_servers_instructions_promise() -> None:
    # REVIEW.md TST-830: every session reads them there, so a cut of the core for its budget keeps each one
    assert "the rules that protect the user's work (Undo, the bridge token, quitting Designer, snapshots)" in flat(
        server.INSTRUCTIONS
    )
    rules = flat(section(_parts()[0], "## Rules that protect the user's work"))
    for promised in (
        '**Never print, log or send the bridge token**',
        '**Undo your own work with `undo_edits`, and only with it.**',
        '**A Designer the user opened is theirs: never close it.**',
        'A Designer an agent started is disposable: `quit_designer` ends it.',
        '**`snapshot_graph` before risky or large edits**',
    ):
        assert promised in rules, promised


# The rule the user approved, word for word (2026-11-25: "all agnets will use it exclusively for undoing work")
UNDO_RULE = (
    '**Undo your own work with `undo_edits`, and only with it.** It takes back your calls, newest first. If steps that '
    "aren't yours sit on top of them (the user's, or another session's), it stops and names them: ask the user whether "
    'those may be undone too, and if they agree, call it again with `include_others`. With no such steps on top, undo '
    'as you need.'
)
# with several agents in one session (the user, 2026-12-04, with the plan of ROADMAP item 135)
AGENTS_UNDO = (
    "With no such steps on top, undo as you need. A step of another agent of this session isn't yours either: only the "
    'main session takes it back, with `include_others`. A subagent stops and reports it to the agent that started it.'
)
CODE_TOOLS_UNDO = "To undo, use `undo_edits`; don't trigger Undo in your code."  # the code tools' line of the rule


# The user's rule on Redo, word for word in GUIDE.md's scripting part
REDO_RULE = (
    'Redo you may trigger from code when you need it, for example to bring back steps `undo_edits` undid (the user, '
    '2026-11-25: "an agent can trigger redo from code as well if it needs it").'
)


def test_the_scripting_part_says_redo_may_be_triggered_from_code() -> None:
    assert REDO_RULE in flat(section(_parts()[1], '## Designer UI (Qt)'))


def test_the_rules_say_to_undo_with_undo_edits_only() -> None:
    assert UNDO_RULE in flat(section(_parts()[0], "## Rules that protect the user's work"))


def test_every_agent_is_told_to_undo_with_undo_edits_in_four_places() -> None:
    # the guide's core, the server's instructions, undo_edits' description and the code tools' descriptions
    _, tools = _tools()
    assert UNDO_RULE in flat(_parts()[0]) and AGENTS_UNDO in flat(_parts()[0])
    assert 'Undo your own work with undo_edits, and only with it.' in server.INSTRUCTIONS
    for rule_ in (UNDO_RULE, AGENTS_UNDO):
        assert rule_.replace('**', '').replace('`', '') in flat(tools['undo_edits']).replace('`', '')
    for tool in ('execute_designer_code', 'run_designer_script'):
        assert CODE_TOOLS_UNDO in flat(tools[tool]), tool


def test_no_rule_steers_an_agent_from_undo_edits() -> None:
    # REVIEW.md TST-881: the snapshot rule said "Prefer this over Undo", two bullets below the rule to undo with
    # undo_edits; a snapshot reverts nothing
    assert 'Prefer this over Undo' not in flat(guide_md())


@pytest.mark.parametrize('path', ['README.md', 'mcp_server/GUIDE.md', 'ROADMAP.md'])
def test_the_one_undo_history_is_said_shared_by_every_package(path: str) -> None:
    # REVIEW.md TST-883: "one undo history for every package" read as one per package; Designer keeps one for the app
    text = flat(read(path)).lower()
    assert 'one undo history for every' not in text, path


def test_no_part_of_the_guide_describes_triggering_undo_another_way() -> None:
    # GUIDE.md's scripting part had a recipe (Edit > Undo's action, triggered from a timer): an Undo so triggered took
    # the step on top as it landed, not the one checked before (REVIEW.md TST-873)
    guide = flat(guide_md())
    ways = (
        'Edit > Undo',
        '.trigger',
        'singleShot',
        'undo()',
        'invokeMethod',
        'Ctrl+Z',
        'HistoryActionsMgr',
        'undo-button',
    )
    for way in ways:
        assert way not in guide, way


def test_the_scripting_part_says_where_library_graphs_are_and_how_loaded_ones_count() -> None:
    # REVIEW.md TST-828: some of Designer's library packages are in subfolders of `packages`, and a loaded one is among
    # the user packages, as the API has no flag for it (`_is_library_package`, designer_helpers/core.py)
    facts = flat(section(_parts()[1], '## Nodes and graphs'))
    assert '`app.getPath(SDApplicationPath.DefaultResourcesDir)/packages` and its subfolders' in facts
    assert 'A loaded library package is among `getUserPackages()` too' in facts


def test_the_core_names_the_seed_and_the_values_of_matching_tile_masks() -> None:
    # REVIEW.md TST-832: the seed and the per-tile values the line means, as the example's planks use them
    # (examples/build_dwarf_trimsheet.py, plank_layout)
    facts = flat(section(_parts()[0], '## Library node facts (Designer 16)'))
    assert (
        'The same layout and `Offset_Random_Seed` twice give a matching per-tile random mask, with '
        '`Luminance_Variation-Contrast` on the second.' in facts
    )


def test_the_file_level_pattern_comes_with_the_inheritance_numbers() -> None:
    # REVIEW.md TST-203: the API's numbers and the file's differ
    core, scripting = map(flat, _parts())
    assert 'RelativeToInput 0' in scripting and 'A .sbs `<relativeTo>`: 0 absolute' in scripting
    assert 'RelativeToInput 0' not in core
    # REVIEW.md TST-215: with the pattern, not among the Qt notes
    files = section(_parts()[1], '## Packages and files')
    assert 'RelativeToInput 0' in files and '**file-level edit pattern**' in files
    # REVIEW.md TST-222: an instance with no input isn't relative to input by default
    assert 'relative to input on a blur, relative to parent on an instance with no input' in scripting


def test_a_tools_only_agent_is_told_where_the_crash_dumps_are() -> None:
    # REVIEW.md TST-226
    core, scripting = map(flat, _parts())
    assert 'Sentry-Crashpad/completed' in core and 'Sentry-Crashpad/completed' not in scripting


def test_apply_edits_says_what_it_refuses_for_a_size() -> None:
    # REVIEW.md HLP-87
    assert 'above 13 or below 0 is refused' in flat(_described('apply_edits', 'ops'))


def test_the_skill_doesnt_call_a_guide_only_fix_code() -> None:
    # REVIEW.md TST-223: docs changed alone need no live run (`.claude/rules/docs-tests.md`)
    assert '`mcp_server/` (not GUIDE.md alone, which is docs: `.claude/rules/docs-tests.md`)' in flat(
        skill('live-check')
    )


def test_the_texts_say_which_part_of_the_guide_a_call_returns() -> None:
    # REVIEW.md SRV-101
    text = flat(server.INSTRUCTIONS)
    assert 'core of the guide' in text and 'first sd pitfalls' in text and 'full guide' not in text
    # REVIEW.md SRV-329: which calls take a code
    assert 'Every call but cancel_designer_job and the reading of the core takes the next one' in flat(
        server.get_guide.__doc__ or ''
    )
    assert 'until then those two refuse' in flat(guide_md())
    assert "`get_guide('scripting')`" in agents_md()[:600]
    # REVIEW.md TST-1193
    assert 'ending with the codes that later calls take' in flat(agents_md())[:700]
    # REVIEW.md AGT-140: cancel_designer_job is a tool that takes none, and most of get_guide's calls take one
    for name in ('developer', 'runner'):
        assert 'It ends with the codes that later calls take.' in flat(read('.claude', 'agents', name + '.md')), name
    assert '`get_guide` has it as a parameter of its own, and `cancel_designer_job` has none' in flat(
        rule('designer-code.md')
    )
    readme = flat(read('README.md'))
    assert (
        'The core ends with a list of codes: every call but `cancel_designer_job` and the reading of the core takes one'
        in readme
    )
    assert 'the server sends it to the agent automatically' not in readme
    assert 'the server serves the guide to the agent' in readme


@pytest.mark.parametrize(
    'said',
    [
        # the typing rules (REVIEW.md TST-206)
        'never only under `if TYPE_CHECKING:`',
        'from __future__ import annotations',
        # the server's modules and every unit test, not only live checks (REVIEW.md TST-216)
        'A string of several lines is written `dedent',
        'Tests that read source text match whitespace-tolerantly',
        # the commands after a change: the live-check skill has the suites' commands, not these
        'tests/unit/test_lint.py tests/unit/test_types.py',
        'ruff check --fix .',
    ],
)
def test_the_rules_for_all_python_are_where_every_python_change_sees_them(said: str) -> None:
    # ROADMAP item 110 and REVIEW.md TST-592: in the rule every Python file loads (RULES), and in neither AGENTS.md nor
    # any skill
    assert said in flat(rule('python.md'))
    skills = Path(ROOT, '.claude', 'skills').glob('*/SKILL.md')
    texts = {'AGENTS.md': agents_md(), **{path.parent.name: skill(path.parent.name) for path in skills}}
    assert sorted(name for name, text in texts.items() if said in flat(text)) == []


def test_where_the_final_check_is_given_so_is_its_form_for_docs_alone() -> None:
    # REVIEW.md TST-590: docs changed alone run only the docs tests, the final check included
    final = flat(agents_md()).split('The final check is both suites in full')[1].split('**')[0]
    suites = flat(skill('live-check')).split('- **Both suites**')[1].split('- **')[0]
    for text in (final, suites):
        assert '`.claude/rules/docs-tests.md`' in text, text


def test_the_docs_tests_run_on_a_change_of_a_comment_or_a_docstring_too() -> None:
    # the user, 2026-11-20, on the docs tests, which check comments and docstrings too (DOC_SUFFIXES): "widen the
    # trigger to include comment and docstring changes". The rule loads for those files (RULES), and a paragraph that
    # says they run on a change of Markdown names comments and docstrings too
    said = (
        'They run too on a change of a comment or a docstring in a `.py`, `.ini` or `.toml` file, which they also check'
    )
    assert said in flat(rule('docs-tests.md'))
    names = re.compile(r'docs[\s-]tests\b')
    stale = [
        '%s: %s' % (name, paragraph[:100])
        for name, text in repo_texts()
        if names.search(text)
        for paragraph in map(flat, _paragraphs(text))
        if names.search(paragraph) and 'Markdown' in paragraph and 'a comment or a docstring' not in paragraph
    ]
    assert not stale, stale


def test_no_paragraph_says_what_the_final_check_runs_without_its_form_for_docs_alone() -> None:
    # REVIEW.md TST-597: the review skill's step 7 and live-check's `--only` bullet gave both suites in full, or a full
    # run, as what the final check runs, out of reach of TST-590's clause. A paragraph that says so gives the
    # docs-alone form too; the others name the final check and point to AGENTS.md, Running the tests
    says = re.compile(r'final\s+check\b[^.]*?(?:both\s+suites\s+in\s+full|stays\s+a\s+full\s+run)')
    stale = [
        '%s: %s' % (name, found.group(0))
        for name, text in repo_texts()
        if says.search(text)
        for paragraph in _paragraphs(text)
        for found in says.finditer(paragraph)
        if '`.claude/rules/docs-tests.md`' not in paragraph
    ]
    assert not stale, stale


def test_docs_changed_alone_means_markdown_files_only() -> None:
    # the user, 2026-11-20: "Markdown only". A change of a comment or a docstring, even alone, is a change of code: the
    # final check runs both full suites for it, and after a failed final check, a fix of only a comment in the code the
    # live self-test reaches runs that suite again. A paragraph that names docs (changed) alone says Markdown, or
    # points to the rule
    said = flat(rule('docs-tests.md'))
    assert 'Docs changed alone means a change of Markdown files only (the user, 2026-11-20)' in said
    assert 'A change of a comment or a docstring, even with nothing else changed, is a change of code' in said
    assert 'touch code it reaches, a comment or a docstring included' in flat(skill('live-check'))
    alone = re.compile(r'\bdocs?\s+(?:changed\s+)?alone\b', re.IGNORECASE)
    stale = [
        '%s: %s' % (name, paragraph[:100])
        for name, text in repo_texts()
        if alone.search(text)
        for paragraph in map(flat, _paragraphs(text))
        if alone.search(paragraph) and 'Markdown' not in paragraph and '`.claude/rules/docs-tests.md`' not in paragraph
    ]
    assert not stale, stale


def test_the_wait_rule_names_its_exceptions() -> None:
    # the user, 2026-11-20: three fixed waits stay, as the exceptions the rule names. The 30 ms between two jobs
    # (WAKE_DELAY_MS, the plugin), by its DECISIONS.md entry's title, which
    # test_every_pointer_names_a_section_its_file_has finds. The 300 ms before an older plugin's quit closes Designer's
    # windows, where no reply callback exists (REVIEW.md SRV-151). The settles of the self-test's window-state facts,
    # which time macOS's covered state on purpose (REVIEW.md TST-412). The user, 2026-11-29, four more: LATE_CHANGES,
    # DRAIN_CAP, NO_RESTART and the retakes' wait for a frame (REVIEW.md TST-1078). test_waits.py's STAYS lists the
    # waits themselves
    waits = flat(rule('waits.md'))
    for said in (
        '**The exceptions the user chose** (the user, 2026-11-20):',
        'the 30 ms between two jobs, `WAKE_DELAY_MS` in the plugin',
        'DECISIONS.md, "No job starts sooner than 30 ms after the one before ended"',
        "the 300 ms before an older plugin's quit closes Designer's windows",
        '(`mcp_server/designer_helpers/quit.py`; REVIEW.md SRV-151)',
        "the 0.5 s and 1 s the self-test's click and window-under facts wait after a window is shown or its look is set",
        '(`tests/test_all_tools/editor_panels_and_fit/window_states.py`; REVIEW.md TST-412)',
        'LATE_CHANGES, the 2 s a shot of the 2D view, the graph or the window lets Designer run its events',
        'The user chose the 2 s on 2026-11-29',
        'DRAIN_CAP, a limit of 1 s, checked between events,',
        "NO_RESTART, the 1 s a step of the 3D view's set-up waits for the view to restart",
        "the 1 s each retake of an identical 3D render waits for the view's next frame",
    ):
        assert said in waits, said
    assert waits.count('The user chose it on 2026-11-29') == 3, 'DRAIN_CAP, NO_RESTART and the retakes'


def _paragraphs(text: str) -> list[str]:
    """The paragraphs of `text`, each item of a list one of its own."""
    return re.split(r'\n\s*\n|\n(?=\s*(?:-|\d+\.)\s)', text)


def test_the_live_check_skill_says_once_how_the_pool_runs() -> None:
    # REVIEW.md TST-591: an edit to one copy would leave the other stale
    assert flat(skill('live-check')).count('a Designer of its own, several at once') == 1


@pytest.mark.parametrize('doc', ['AGENTS.md', 'DECISIONS.md'])
def test_agents_md_and_decisions_md_name_each_skill_with_its_path(doc: str) -> None:
    # REVIEW.md AGT-65: an agent without the Skill tool, such as a reviewer or an analyst, Reads the file instead.
    # Reviewers read DECISIONS.md first (the user, 2026-11-20)
    text = read(doc)
    named: set[str] = set(re.findall(r'the `([\w-]+)` skill', text))
    assert named, '%s names skills' % doc
    assert sorted(name for name in named if '`.claude/skills/%s/' % name not in text) == []


def test_no_doc_says_every_measured_fact_is_in_the_guide() -> None:
    # REVIEW.md TST-217: the table of `.claude/rules/docs.md` sends what only a maintainer needs to the module
    decisions = flat(read('DECISIONS.md'))
    assert "Measured Designer behaviour lives in `GUIDE.md` or the module's docstring" in decisions
    assert "the Designer behaviour GUIDE.md or a module's docstring states" in flat(skill('live-check'))


def test_the_docs_rule_says_which_part_of_the_guide_a_fact_goes_in() -> None:
    # REVIEW.md TST-220: facts in the wrong part are how TST-203 and TST-205 came about
    assert (
        'the core if an agent using only the tools needs it or every script hits it on the first try, otherwise under '
        '`# Scripting`, in the section of its topic, or in a new `##` section when none fits' in flat(rule('docs.md'))
    )


def _broken_guide(monkeypatch: pytest.MonkeyPatch, path: Path, content: bytes | None) -> None:
    """The server's guide file made `content`, or missing with None."""
    if content is not None:
        path.write_bytes(content)
    patch_server(monkeypatch, 'GUIDE_MD', str(path))


@pytest.mark.parametrize(
    'content', [None, b'# GUIDE.md\n\xff\xfe\n# Scripting\n\n## A section\n\nbody\n'], ids=['missing', 'not text']
)
def test_a_guide_that_cant_be_read_is_refused_and_opens_nothing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, content: bytes | None
) -> None:
    # REVIEW.md SRV-102, SRV-104
    read = _reading_sections()
    (reader,) = {*server._CODES.values()}
    _broken_guide(monkeypatch, tmp_path / 'GUIDE.md', content)
    for refused in (_refusal(server.get_guide), _refusal(lambda: read(None)), _refusal(lambda: read('Images'))):
        assert "GUIDE.md can't be read" in refused
    assert {*server._CODES.values()} == {reader}, 'no list of codes'
    assert "GUIDE.md can't be read" in _refusal(reader.scripting.require), (
        'the sections missing are unknown: never none'
    )
    assert 'GUIDE.md' in server.agents_guide(), 'the resource only says so'


@pytest.mark.parametrize(
    'content',
    [
        '# GUIDE.md\n\nonly a core\n',
        '# GUIDE.md\n\na core\n# Scripting: raw code\n\n',
        '# GUIDE.md\n\na core\n\n## Of the core\n\nrules\n# Scripting: raw code\n\nan introduction\n',
    ],
)
def test_a_guide_with_no_section_for_raw_code_opens_nothing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, content: str
) -> None:
    # REVIEW.md SRV-102, SRV-104
    _broken_guide(monkeypatch, tmp_path / 'GUIDE.md', content.encode())
    read = _reading_sections()  # the core is still served
    (reader,) = {*server._CODES.values()}
    for refused in (_refusal(lambda: read(None)), _refusal(lambda: read('Images'))):
        assert 'GUIDE.md has no scripting section' in refused
        assert 'the tools refuse' not in refused, 'the other tools still work here'  # REVIEW.md SRV-105
    assert 'GUIDE.md has no scripting section' in _refusal(reader.scripting.require), (
        'no section left to read is not every section read'
    )


@pytest.mark.parametrize('content', ['', '\n \n', '\n# Scripting: only this part\n', '# Scripting: only this part\n'])
def test_a_guide_without_its_core_opens_nothing(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, content: str) -> None:
    # REVIEW.md SRV-103
    _broken_guide(monkeypatch, tmp_path / 'GUIDE.md', content.encode())
    assert 'GUIDE.md has no core' in _refusal(lambda: server.get_guide('core'))
    assert not server._CODES
    assert 'GUIDE.md' in server.agents_guide(), 'the resource only says so'


@pytest.mark.parametrize(
    'scope',
    [
        'float4 and enum parameters of atomic nodes, float4 of an instance node',
        'relative to input on a levels node, all six; relative to parent on an instance node, `$outputsize` measured',
        "on a node's `$outputsize` and the graph's `$randomseed`, both directions",
    ],
)
def test_a_claim_keeps_the_scope_it_was_measured_on(scope: str) -> None:
    # REVIEW.md TST-207
    assert scope in flat(guide_md())


def test_the_examples_claim_keeps_the_scope_it_was_measured_on() -> None:
    # REVIEW.md TST-207; the example's notes for whoever changes it are in its docstring (REVIEW.md TST-782)
    assert 'caused no crash in five tries' in flat(read('examples', 'build_dwarf_trimsheet.py'))


def test_what_a_helper_cites_for_a_measurement_states_it() -> None:
    # REVIEW.md TST-207
    text = read('mcp_server', 'designer_helpers', 'graph_inputs.py')
    assert (
        '(measured on all six on a levels node and `$outputsize` on an instance node, tests/test_all_tools/facts/designer_scripts/function_states.py)'
        in flat(text)
    )
    # REVIEW.md HLP-207: why `_delete_function`'s inheritance calls have no guard, once in DECISIONS.md
    assert 'Neither inheritance call raised in any of those cases, so neither has a guard' in flat(text)


def test_address_review_sends_a_measured_fact_where_the_table_says() -> None:
    # REVIEW.md TST-208
    text = flat(skill('address-review'))
    # the table of where each fact goes, in the docs' rule (Keeping the docs current)
    assert text.count("GUIDE.md or the module's docstring, as the table in `.claude/rules/docs.md` says") == 2


def test_small_text_defects_stay_fixed() -> None:
    # REVIEW.md TST-210
    core, _ = _parts()
    assert '\n\n## First sd pitfalls' in core
    guide = flat(guide_md())
    assert 'in its home)' not in guide and '`/tmp/sd_mcp_<uid>_<port>/home`' in guide
    assert 'It ends only a Designer an agent started' not in guide
    lifecycle = flat(read('mcp_server', 'server_tools', 'lifecycle.py'))
    assert 'a main thread frozen outside a job reads as idle' in lifecycle
    assert lifecycle.count('41 bytes') == 1, 'the socket is explained once'
    # REVIEW.md TST-215
    assert lifecycle.count('writes its `session.instancePID` there') == 1, 'the plist is explained once'


def test_the_guide_and_agents_md_point_to_each_other() -> None:
    assert 'mcp_server/GUIDE.md' in agents_md()
    assert 'AGENTS.md' in guide_md()


@pytest.mark.parametrize(
    ('fact', 'module'),
    [
        ('algipc', 'server_tools/lifecycle.py'),
        ('CFFIXED_USER_HOME', 'server_tools/lifecycle.py'),
        ('SBS_DESIGNER_PYTHON_PATH', 'server_tools/lifecycle.py'),
        ('BinaryHardeningService', 'server_tools/lifecycle.py'),
        ('QThreadPool', 'server_tools/lifecycle.py'),
        ('agent_designer_file', 'server_tools/lifecycle.py'),
        ('node_align_tools', 'server_tools/layout.py'),
        ('userId', 'server_tools/layout.py'),
        ('close_btn', 'designer_helpers/editor.py'),
        ('Copy Render to Clipboard', 'designer_helpers/screenshots.py'),
        # ROADMAP item 134, the scripting part
        ('_given_keys', 'designer_helpers/edits.py'),
        ('_shown_keys', 'designer_helpers/core.py'),
        ('_3d_shown', 'designer_helpers/scene3d.py'),
        ('untested against Designer', 'server_tools/measure.py'),
    ],
)
def test_what_only_a_maintainer_needs_lives_with_the_code(fact: str, module: str) -> None:
    # would an agent using the tools act differently if it knew this? If not, it is in the module, not the guide
    assert fact not in flat(guide_md())
    assert fact in read('mcp_server', module)


@pytest.mark.parametrize('module', ['server_tools/lifecycle.py', 'server_tools/layout.py'])
def test_the_guide_says_where_the_details_went(module: str) -> None:
    assert '`%s`' % module in guide_md()


@pytest.mark.parametrize(
    ('name', 'fact'),
    [
        # REVIEW.md TST-1199, TST-1204: what an agent's own code for the 3D view trips on
        (
            'Designer UI (Qt)',
            "Do neither in a script: a Save overwrites the user's default 3D state, and a load replaces the view they have",
        ),
        ('Designer UI (Qt)', 'The AOV goes through the menu of the 3D view\'s "3D render AOVs" button'),
        # REVIEW.md TST-1200: Designer's layouts, whatever a tool decodes
        ('Images', '`RGB*`, `BGR8`, `BGRA8` and `LUMALPHA*`'),
        # REVIEW.md TST-1201: `sweep_param` makes the graph's seed Absolute while it runs
        ('Nodes and graphs', "A `$randomseed` (graph or node) is the `set` op's exception"),
        # REVIEW.md TST-1203: not only Designer's own variables read 0 there
        ('FX-Maps', "on a quadrant's `patterntype`, all four read 0, and so does a variable the iterate above sets"),
        ('FX-Maps', "Measured with the read on a quadrant's `opacity`"),
    ],
)
def test_what_an_agents_own_code_needs_stays_in_the_guide(name: str, fact: str) -> None:
    # facts that left the guide, or were never in it, as if only a maintainer needed them (ROADMAP item 134)
    assert fact in flat(section(_parts()[1], '## ' + name))


def test_no_link_points_to_agents_md_for_what_moved_to_the_guide() -> None:
    stale = _stale_links(re.compile(r"AGENTS\.md(?:'s)?(?:,\s*|\s*\(|\s+)(?:the\s+)?(?:%s)" % MOVED))
    assert not stale, stale


# the instructions limit; the atomic node count (not a ROADMAP item number `| 29 |` or an ID like HLP-29); where the
# record of a Designer an agent started is kept (REVIEW.md TST-159)
@pytest.mark.parametrize('fact', [r'4,096', r'(?<!\| )(?<!-)\b29\b(?! \|)', r'agent_designer_file\(port\)'])
def test_facts_are_stated_once_in_the_docs(fact: str) -> None:
    # `.claude/rules/docs.md`, Keeping the docs current: each fact in one place, linked from elsewhere (REVIEW.md
    # TST-10, TST-18). Every doc counts, so a fact moved to a rule or a skill is still counted
    found = {name: len(re.findall(fact, text)) for name, text in repo_docs()}
    assert sum(found.values()) <= 1, '%r appears in %s' % (fact, {name: n for name, n in found.items() if n})


def test_the_lifecycle_checks_that_run_alone_are_the_ones_the_skill_names() -> None:
    # REVIEW.md TST-168: the live-check skill (its paragraph on lifecycle.py) names the lifecycle checks that run alone; a
    # check saying so in its docstring and missing there, or named there without saying so, is a list gone stale
    import ast

    tree = ast.parse(read('tests', 'test_all_tools', 'lifecycle', 'checks.py'))
    say_so = {
        node.name
        for node in tree.body
        if isinstance(node, ast.AsyncFunctionDef)
        and node.name.startswith('check_')
        and 'runs in a scratch run too' in flat(ast.get_docstring(node) or '')
    }
    listed = re.search(r'Three of its checks end only.*?(?=\n\n)', skill('live-check'), re.S)
    assert listed, "the live-check skill's list of the lifecycle checks that run alone"
    named: set[str] = set(re.findall(r'`(check_\w+)`', listed.group(0)))
    assert say_so and named == say_so, 'named in the skill: %s; saying so in their docstring: %s' % (
        sorted(named),
        sorted(say_so),
    )


# the names of the pool's rules, as workers.py's docstring gives them
POOL_RULES = ('launch_lock', 'CLIPBOARD', 'SOLO', 'start checks', 'worker_env', 'spawn')
# phrases of workers.py's docstring saying where and when the pool runs things
POOL_RULE_WORDINGS = (
    'starts first',
    'never run at once',
    'last, alone',
    'first category to start after',
    'one wait at the end',
)


def _selftest_docstring(module: str) -> str:
    """The docstring of tests/test_all_tools/<module>, flat."""
    import ast

    return flat(ast.get_docstring(ast.parse(read('tests', 'test_all_tools', module))) or '')


def _skill_bullet() -> str:
    """The live-check skill's bullet on the self-test, flat."""
    bullet = re.search(
        r'(?ms)^- `mcp_server/venv/bin/python tests/test_all_tools`.*?(?=^ {2}- |^- |^$)', skill('live-check')
    )
    assert bullet, "the live-check skill's bullet on the self-test"
    return flat(bullet.group(0))


def _skill_cant_prove_list() -> str:
    """The live-check skill's list of what a scratch run can't prove, flat."""
    found = re.search(r"(?s)\*\*What a scratch run can't prove\*\*.*?(?=\n\n\*\*)", skill('live-check'))
    assert found, "the live-check skill's list of what a scratch run can't prove"
    return flat(found.group(0))


@pytest.mark.parametrize('rule_name', POOL_RULES)
def test_the_skills_bullet_points_at_workers_py_and_names_none_of_the_pools_rules(rule_name: str) -> None:
    # ROADMAP item 68: the skill's bullet on the self-test repeated the rules workers.py's docstring holds, and a copy
    # had drifted once; it points there, as it does for alone.py's. Only these names are looked for, as whole words
    # (REVIEW.md TST-284, TST-286)
    text = _skill_bullet()
    # REVIEW.md TST-600: the rules there are the pool's, not the live suite's
    assert '(the pool: `tests/test_all_tools/workers.py`)' in text
    word = r'\b%s\b' % re.escape(rule_name)
    assert re.search(word, _selftest_docstring('workers.py')) and not re.search(word, text)


@pytest.mark.parametrize('wording', POOL_RULE_WORDINGS)
def test_the_skills_pool_passages_have_none_of_these_phrases_of_workers_py(wording: str) -> None:
    # REVIEW.md TST-283: the skill's bullet on the self-test and its list of what a scratch run can't prove name the
    # pool's rules and leave where and when they run to workers.py's docstring (the start checks' sentence had gone
    # false once: TST-265). Only these phrases are looked for, and only there: elsewhere the skill words other modules'
    # rules alike (REVIEW.md TST-286)
    assert wording in _selftest_docstring('workers.py')
    assert wording not in _skill_bullet() and wording not in _skill_cant_prove_list()


def test_workers_py_sends_a_windows_run_to_the_index_which_says_what_it_does() -> None:
    # REVIEW.md TST-285: the skill points at workers.py, whose sentence on Windows said only "one run, as before"
    assert "one run in one Designer (`__main__.py`'s docstring)" in _selftest_docstring('workers.py')
    index = _selftest_docstring('__main__.py')
    assert 'every category but `lifecycle`' in index and 'leaves it open at the end' in index


@pytest.mark.parametrize(
    'name',
    [
        'README.md',
        'AGENTS.md',
        os.path.join('.claude', 'skills', 'live-check', 'SKILL.md'),
        os.path.join('tests', 'test_all_tools', '__main__.py'),
    ],
)
def test_these_docs_have_none_of_these_phrasings_of_four_at_once_or_by_default(name: str) -> None:
    # ROADMAP item 68: each of these said "four at once" or "4 by default"; the number is workers.AT_ONCE, which --help
    # prints. Only these phrasings are looked for (REVIEW.md TST-284, TST-286): four or 4 up to two words before "at
    # once", or right beside "by default", "default", "default:" or "defaults to"; a measurement made with four is
    # written without "at once" ("four side by side")
    text = flat(read(name))
    pattern = (
        r'\b(?:four|4)(?: \S+){0,2} at once\b'
        r'|\b(?:four|4) by default\b|\bdefault:? (?:four|4)\b|\bdefaults to (?:four|4)\b'
    )
    assert not re.search(pattern, text, re.I)


def test_the_code_tools_and_the_scripting_part_say_not_to_open_an_undo_group() -> None:
    # REVIEW.md SRV-275: the call is one undo step already, and a timeout inside a group of the code's own can leave it
    # open
    tools = _tools()[1]
    for text in (tools['execute_designer_code'], tools['run_designer_script'], _parts()[1]):
        assert 'undo group of your own' in flat(text), text[:80]
