# REVIEW.md: review findings

Findings from code reviews of this repository, kept across several reviews as a file in the project. How many is
the user's choice, most likely the life of a feature branch; the history stays in git for good.

This file is the **memory per branch**. The lead writes it from the reviewers' and the developer's reports, as in a
PR review: a finding is raised, then fixed or answered with why not, so the next reviewers know what was settled and
don't raise it again. Once the branch is merged it can be cleaned up. `DECISIONS.md` is the memory for
the whole project.

A new review **appends** its findings to the matching severity section and adds itself to the log; it never removes
or rewrites existing entries. An entry is checked when it is resolved, always with a resolution line that starts
with one of these wordings: `done`, `not a bug`, `not reproducible`, `won't fix`, `moved to ROADMAP.md (item N, the
user, <date>)`. Format and rules: `.claude/skills/project-code-review/` (SKILL.md, TEMPLATE.md).

**Confidence.**
- *Confirmed*: the lead agent read the code and the defect is visible in it, as quoted.
- *Measured*: reading couldn't settle it, and the lead agent's scratch probe in Designer showed it (the entry gives
  the probe and what it measured; the `project-code-review` skill). A failure of the final check is *measured* too:
  the entry gives the failing test and its output. A finding is one or the other, never a guess.

**Found by.** An entry's title line ends with who found the finding and the model that agent ran on:
`found 2026-11-20 by a reviewer (Sonnet)`, `by the developer (Opus)`, `by the runner (Sonnet)` or `by the lead (Opus)`.
Two reviewers who found it are both named: `by two reviewers (Opus, Sonnet)`, or `by two reviewers (Sonnet)` when
both ran on one model. The model is the one the agent ran on: its file's, or the one the lead passed on the Agent call.
Older entries don't have it.

**IDs.** One prefix per area, numbered on: **PLG** plugin and bridge protocol, **SRV**
`mcp_server/server.py`, `server_tools/` and `designer_preferences.py`, **HLP** `mcp_server/designer_helpers/`, **INS** installer, uninstaller,
command-line client, example and `scripts/`, **TST** tests and the docs outside `.claude/`, **AGT** everything in
`.claude/` (agents, hooks, skills, rules, `settings.json`). A finding over several files takes the prefix of its first
location. A new area gets a new prefix, added here.

**Last used:** PLG-45, SRV-345, HLP-372, INS-73, TST-1244, AGT-147.

A new finding takes the next number for its area, and whoever writes it updates this line in the same edit. Only a
new finding raises it, and a cleanup leaves it as it is. Nothing lowers a committed number; dropping a finding before
committing it undoes its change.

**Findings no longer here.** Only the user starts a cleanup of this file (the `cleanup-review` skill). An ID
cited elsewhere but missing here was usually removed by one, which isn't a dangling reference.
`python3 scripts/review_lookup.py HLP-56` prints the whole entry, from this file or its git history, from any folder
of the repo. If it can't, it says why: the ID never existed, a squash lost it, or the clone is shallow.

## Status

| Severity | Open | Resolved |
|---|---|---|
| High | 0 | 0 |
| Medium-high | 0 | 0 |
| Medium | 0 | 0 |
| Low-medium | 0 | 2 |
| Low | 0 | 48 |
| **Total** | **0** | **50** |

## Reviews by model

What each model found in each review round, the time it took and the tokens it spent. After each round, the lead adds
that round's rows, every column filled: one row per model that ran, and a `settling` row when the lead used agents to
settle suspicions (a runner's probes, analysts). The last row is **Total**, which the lead updates after each round and
each developer run to sum every row above it, and adds after the first round:

- **Review:** the round's date, and which round it is.
- **Model:** the model the row's agents ran on, `settling`, or `<model> (developer)` (below).
- **Instances:** how many agents the row counts.
- **Real findings:** the real findings the round's reviewers on the row's model found, counted from each finding's
  `found ... by <who> (<model>)` (**Found by.**, above). The cell gives their count, then in brackets the count of
  each severity among them, most severe first: `9 [1 Low-medium, 8 Low]`, or `0` for none. The **Total** row sums each
  severity too.
- **Found only by this model:** how many of those no other row of the round found, written the same way.
- **Tokens:** the tokens of the row's agents, together.
- **Time:** the round's slowest agent of the row.

The developer gets a row for each run: every Agent call to a `developer`, and every resume of one with SendMessage
that ends in a report (the user, 2026-11-20). Its **Review** names the work, such as `2026-11-20, the nineteenth
review's fixes`. Its **Model** is `<model> (developer)`, such as `Opus (developer)`, and its **Instances** is 1. Its
two findings cells count the new problems it found that the lead settled as real, or `0` for none. Its **Tokens** and
**Time** come from its completion notice, as a reviewer's do. For a resumed developer, the Tokens are those its notice
adds since that agent's previous notice, and the Time is that run's duration, in minutes. A finding the runner or the
lead found is recorded on its title line only, in no row.

The figures are the usage each agent's completion notice gives (its tokens and duration). The lead's own share isn't
in it. A cleanup empties the table at its end, and git keeps the rows (the `cleanup-review` skill).

| Review | Model | Instances | Real findings | Found only by this model | Tokens | Time |
|---|---|---|---|---|---|---|
| 2026-12-05, step 1 | Opus (developer) | 1 | 0 | 0 | 317,987 | 17 min |
| 2026-12-05, step 1's follow-ups | Opus (developer) | 1 | 0 | 0 | 43,131 | 5 min |
| 2026-12-05, step 1, first round | Sonnet | 2 | 5 [5 Low] | 5 [5 Low] | 310,240 | 7 min |
| 2026-12-05, step 1, first round | settling | 1 | 0 | 0 | 85,498 | 3 min |
| 2026-12-05, the first round's fixes | Opus (developer) | 1 | 0 | 0 | 70,767 | 8 min |
| 2026-12-05, the entire branch, first Opus round | Opus | 2 | 6 [6 Low] | 6 [6 Low] | 309,784 | 8 min |
| 2026-12-05, the first Opus round's fixes | Opus (developer) | 1 | 0 | 0 | 85,908 | 15 min |
| 2026-12-05, the last line (B) and every outcome line | Opus (developer) | 1 | 0 | 0 | 68,700 | 9 min |
| 2026-12-05, the outcome lines, an Opus round | Opus | 1 | 4 [4 Low] | 4 [4 Low] | 159,654 | 7 min |
| 2026-12-05, the outcome lines round's fixes | Opus (developer) | 1 | 1 [1 Low] | 1 [1 Low] | 79,693 | 11 min |
| 2026-12-05, INS-58 | Opus (developer) | 1 | 0 | 0 | 27,695 | 4 min |
| 2026-12-05, the entire branch, second Opus round | Opus | 2 | 7 [7 Low] | 7 [7 Low] | 415,160 | 11 min |
| 2026-12-05, the second Opus round's fixes and the user's answers | Opus (developer) | 1 | 0 | 0 | 71,376 | 9 min |
| 2026-12-05, the second Opus round's fixes, an Opus round | Opus | 1 | 4 [4 Low] | 4 [4 Low] | 166,566 | 7 min |
| 2026-12-05, INS-63 (the user's "Really switch"), INS-64, TST-1236, TST-1237 | Opus (developer) | 1 | 0 | 0 | 46,546 | 7 min |
| 2026-12-05, INS-63's switch and the last fixes, an Opus round | Opus | 1 | 2 [2 Low] | 2 [2 Low] | 159,413 | 7 min |
| 2026-12-05, INS-65 and INS-66 | Opus (developer) | 1 | 0 | 0 | 22,036 | 3 min |
| 2026-12-05, the docs rule and ROADMAP item 5 | Opus (developer) | 1 | 0 | 0 | 12,266 | 2 min |
| 2026-12-05, the entire branch, third Opus round | Opus | 2 | 1 [1 Low] | 1 [1 Low] | 440,251 | 12 min |
| 2026-12-05, TST-1238 | Opus (developer) | 1 | 0 | 0 | 1,927 | 1 min |
| 2026-12-05, `run_claude` given no input (the user's choice) | Opus (developer) | 1 | 0 | 0 | 17,489 | 3 min |
| 2026-12-05, the plugin installed, updated or unchanged (the user's request) | Opus (developer) | 1 | 0 | 0 | 36,616 | 6 min |
| 2026-12-05, `.DS_Store` left out of the plugin's copy | Opus (developer) | 1 | 0 | 0 | 26,115 | 9 min |
| 2026-12-05, step 2b: the server no longer in `.mcp.json` | Opus (developer) | 1 | 0 | 0 | 351,038 | 21 min |
| 2026-12-05, the switch only once registered here, and step 3's check | Opus (developer) | 1 | 0 | 0 | 74,495 | 8 min |
| 2026-12-05, every folder first and the default | Opus (developer) | 1 | 0 | 0 | 49,023 | 6 min |
| 2026-12-05, the entire branch, fourth Opus round | Opus | 2 | 5 [5 Low] | 5 [5 Low] | 468,102 | 11 min |
| 2026-12-05, the entire branch, fourth Opus round | settling | 1 | 0 | 0 | 64,677 | 1 min |
| 2026-12-05, the fourth Opus round's fixes | Opus (developer) | 1 | 0 | 0 | 45,239 | 5 min |
| 2026-12-05, step 5b's first measurement | Opus (developer) | 1 | 0 | 0 | 292,593 | 13 min |
| 2026-12-05, step 5b's run 2 prepared | Opus (developer) | 1 | 0 | 0 | 323,224 | 26 min |
| 2026-12-06, step 5b's run 2b | Sonnet (runner) | 1 | 0 | 0 | 79,154 | 20 min |
| 2026-12-06, step 5b's run 2b read | Opus (developer, resumed) | 0 | 0 | 0 | 395,907 | 5 min |
| 2026-12-06, step 5: JetBrains repaint reports (web) | Sonnet (analyst) | 1 | 0 | 0 | 120,864 | 9 min |
| 2026-12-06, step 5: PyCharm MCP stress test | Sonnet (analyst) | 1 | 0 | 0 | 73,276 | 3 min |
| 2026-12-06, step 5: PyCharm MCP flood (resumed) | Sonnet (analyst) | 0 | 0 | 0 | 125,546 | 5 min |
| 2026-12-06, step 5b's run 2c | Sonnet (runner) | 1 | 0 | 0 | 70,475 | 21 min |
| 2026-12-06, step 4, a Sonnet round | Sonnet | 1 | 5 [2 Low-medium, 3 Low] | 5 [2 Low-medium, 3 Low] | 209,788 | 10 min |
| 2026-12-06, step 4's fixes, stopped to ask (the failing cut counts bytes) | Opus (developer) | 1 | 0 | 0 | 249,148 | 11 min |
| 2026-12-06, step 4's fixes, resumed (the failing cut in bytes) | Opus (developer) | 1 | 0 | 0 | 294,896 | 18 min |
| 2026-12-06, step 4's fixes, a Sonnet round | Sonnet | 1 | 2 [2 Low] | 2 [2 Low] | 138,844 | 6 min |
| 2026-12-06, AGT-145 and AGT-146 (resumed) | Opus (developer) | 1 | 0 | 0 | 304,523 | 2 min |
| 2026-12-06, the entire branch, the fifth Opus round | Opus | 3 | 7 [7 Low] | 7 [7 Low] | 753,616 | 12 min |
| 2026-12-06, the fifth Opus round's fixes | Opus (developer) | 1 | 0 | 0 | 403,086 | 30 min |
| 2026-12-06, `tests/claude_code --only unrelated` (TST-1242, live) | Sonnet (runner) | 1 | 0 | 0 | 62,586 | 1 min |
| 2026-12-06, "List them": step 3 lists the other folders' entries (the user's decision) | Opus (developer) | 1 | 0 | 0 | 224,635 | 10 min |
| 2026-12-06, "List them", an Opus round | Opus | 1 | 1 [1 Low] | 1 [1 Low] | 130,463 | 5 min |
| 2026-12-06, INS-73 (resumed) | Opus (developer) | 1 | 0 | 0 | 237,779 | 2 min |
| 2026-12-06, the final check at 411827e | Sonnet (runner) | 1 | 0 | 0 | 70,089 | 20 min |
| **Total** | | **54** | **50 [2 Low-medium, 48 Low]** | **50 [2 Low-medium, 48 Low]** | **8,587,884** | **452 min** |

## Review log

### 2026-12-05: step 1 of PLAN.md (ROADMAP item 5), the first Sonnet round

- **Scope:** `git diff 355729a f663e3a -- . ':(exclude)PLAN.md'`: `install.py`, `uninstall.py`,
  `tests/unit/test_install.py`, README.md, `.claude/rules/install.md`.
- **How:** two reviewers (Sonnet), one on the code (`install.py`, `uninstall.py`), one on the tests and the docs. No
  tests run. One probe, by a runner (Sonnet), with Claude Code 2.1.337 and a scratch `CLAUDE_CONFIG_DIR`, settled
  TST-1227 (its entry). The probe also wrote its approval choices into this folder's real `.claude/settings.local.json`:
  Claude Code keeps the `.mcp.json` choice there, whatever `CLAUDE_CONFIG_DIR` says. It left
  `"disabledMcpjsonServers": ["substance-designer"]` there, reported to the user the same day.
  - Settled as wrong: both reviewers' "the question comes before step 1, and the folder answer's quoting changed,
    unlike the approved text". Both are the lead's choices, recorded in PLAN.md and told the user before the change.
  - Not worth a fix: Ctrl-D or Ctrl-C at the question gives a traceback, as `uninstall.py`'s own question does, before
    anything is installed; a closed stdin (`<&-`) makes `sys.stdin` None.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** INS-52, TST-1224, TST-1225, TST-1226, TST-1227: 5 Low.
- **Unspecified:** the last line and the exit status when the every-folder answer registered nothing (`claude` not
  found or failing, someone else's entry): "Done (answer: every folder)" and exit 0 today, step 3's line saying what
  happened. For the user, when the reviews converge.
- **Checked and found fine:**
  - `uninstall.py` behaves as before the move: `find_registrations`, `_points_here`, `remove_registration`, a
    `~/.claude.json` with non-object parts;
  - Python 3.9 readability of both entry scripts, and their types;
  - the question and the flag; the every-folder command, a list run without a shell; both answers' quoting;
  - the tests keep off the real home and the real `claude`; every test the step lists exists and would fail without
    its change;
  - no doc still says the server is never registered globally.

### 2026-12-05: the entire branch against `main`, the first Opus round

- **Scope:** `git diff main...installer-every-folder -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`, at 98af750.
- **How:** two reviewers (Opus), one on `install.py` and `uninstall.py`, one on `tests/unit/`, README.md and
  `.claude/rules/install.md`. No tests run, no probes: reading settled every suspicion kept.
  - Not probed: whether `claude mcp remove substance-designer -s project` edits the committed `.mcp.json`. TST-1228's
    fix narrows the sentence whatever it does.
  - Not worth a fix:
    - `run_giving`'s return type in `tests/unit/conftest.py` leaves out the fake's keyword arguments: the fake only
      goes to `monkeypatch.setattr`, so no checker sees a call with them;
    - `python3 install.py > log` on a terminal writes the question to the file and waits for an answer, and a Windows
      Python under Git Bash's mintty sees no terminal and answers this folder only, which its last line says.
      `--scope` answers both;
    - the new setup helpers of `test_install.py` (`_on_a_terminal`, `_write_claude_json`, `_user_scope`) stay in
      the file, as its older helpers and `test_uninstall.py`'s do.
  - Outside the diff, not taken up: `install_skill` returning None (someone else's skill) prints no `[4/4]` line.
- **Not verified:** none.
- **Resolutions assessed:** INS-52, TST-1224, TST-1225, TST-1226 and TST-1227 hold. INS-52 left a neighbouring case,
  INS-53. TST-1227's sentence says more than was measured, TST-1228.
- **Findings:** INS-53, INS-54, TST-1228, TST-1229, TST-1230, TST-1231: 6 Low. Each Opus reviewer raised TST-1228;
  merged. The longest chain still growing: INS-52 → INS-53 and TST-1227 → TST-1228, generation 2.
- **Unspecified:** none new.
- **Checked and found fine:**
  - every path through `main()`; `claude` run from its resolved path and printed bare, right for `.cmd` shims on
    Windows; only the every-folder answer writes `~/.claude.json`, and only when no entry of that name is there;
  - `uninstall.py` as before the move, but for INS-52's change; no reference left to `register_command`,
    `uninstall.SERVER`, `uninstall.claude_json` or `_Scope`;
  - Python 3.9: both scripts parse there, the new annotations evaluated only after the version check;
  - the tests' isolation (`CLAUDE_CONFIG_DIR`, `run_claude`, `which`, `subprocess` faked), no coverage lost, the
    Windows simulation, no silenced diagnostics; `tests/claude_code` runs with `--strict-mcp-config`, so a
    user-scope entry doesn't reach it.

### 2026-12-05: the outcome lines, an Opus round

- **Scope:** `git diff 0b69403 dc86a93 -- . ':(exclude)PLAN.md'`: the user's option B for the installer's last line,
  and the user's rule applied to every outcome line of `install.py` and `uninstall.py` ("it is important that the user
  know exactly what happend and not be mislead or confused", 2026-12-05).
- **How:** one reviewer (Opus) on the whole diff. No tests run, no probes: reading settled each suspicion.
  - Not worth a fix: the last line stays plain "Done (answer: …)" when a skill the user wrote is left alone; the
    `[4/4]` line says so already, and only a skill without `SKILL_MARKER` hits it.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** INS-55, INS-56, INS-57, TST-1232: 4 Low.
- **Unspecified:** none.
- **Checked and found fine:** the old `sd_bridge` plugin removed with `shutil.rmtree` as before, on macOS and Windows;
  the token reported once; `Later` items under "Not touched", a failure taking precedence over them; the dry run's and
  the "no" answer's lines; option B's line word for word in each case it covers; each changed message's test fails on
  the old code; Python 3.9 readability; types.

### 2026-12-05: the entire branch against `main`, the second Opus round

- **Scope:** `git diff main...installer-every-folder -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`, at 42b7b9e; the
  user asked for it (2026-12-05: "another full opus review after that").
- **How:** two reviewers (Opus), one on `install.py`, `uninstall.py` and `mcp_server/`, one on `tests/unit/`, README.md
  and `.claude/rules/install.md`. No tests run, no probes: reading settled each suspicion.
  - Not worth a fix: `run_claude` reporting a `claude` killed by a signal as "exit status -9".
  - The code reviewer named a chain (AGENTS.md, Rethink the design when fixes chain): INS-56 → INS-58 → INS-59, and
    INS-56 → INS-60, all in `uninstall.py`'s kept items and closing. Weighed before any fix and brought to the user.
- **Not verified:** none.
- **Resolutions assessed:** INS-52 to INS-57, TST-1224 to TST-1232 hold. INS-58 holds for the folders and the lock;
  for the copy, INS-59. TST-1228's neighbour sentences, TST-1233. INS-53's tests, TST-1234.
- **Findings:** INS-59, INS-60, INS-61, INS-62, TST-1233, TST-1234, TST-1235: 7 Low. The longest chain still growing:
  TST-1227 → TST-1228 → TST-1233 and INS-52 → INS-53 → TST-1234, generation 3.
- **Unspecified:**
  - the installer's default answer on a re-run, for a user who answered every folder before: today "this folder
    only", which prints the remove command and "Done, but still registered in every folder", though nothing changed;
  - the note for an entry of that name that runs something else (an entry from a moved or second clone of this
    repository included) names neither what it runs nor how to replace it.
  For the user, with the chain.
- **Checked and found fine:** every path through both scripts' `main()`; the user's config written only by the
  every-folder answer, when no entry of that name is there; `uninstall.py` as before but for its messages and the
  INS fixes; the `errors='replace'` reads; Python 3.9; types; each new or changed test fails without its change; the
  tests' isolation; `test_child_output.py` and the shared fakes against the unit-test rules.

### 2026-12-05: the second Opus round's fixes and the user's answers, an Opus round

- **Scope:** `git diff 42b7b9e 672436e -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer (Opus). No tests run, no probes: reading settled each suspicion; INS-63's fix waits for the
  user's answer, as the option the lead put to the user promised more than the code does.
  - Not raised: `_kept_while_in_use`'s `name` reaching only the folders now; `pgrep` missing on macOS advising a run
    again (a system binary); a folder on an unmounted volume read as gone (the user's decision, rare).
- **Not verified:** none.
- **Resolutions assessed:** INS-59 to INS-62, TST-1233, TST-1234 hold; TST-1235's row overlaps another, TST-1237.
- **Findings:** INS-63, INS-64, TST-1236, TST-1237: 4 Low.
- **Unspecified:** none new.
- **Checked and found fine:** decisions 1 and 3 as chosen; the default answer with a missing or broken
  `~/.claude.json`; env and headers never printed; every outcome line of the diff but INS-63's; each test fails
  without its change; Python 3.9; types; no new chain.

### 2026-12-05: INS-63's switch and the last fixes, an Opus round

- **Scope:** `git diff 672436e 3032f49 -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer (Opus). No tests run, no probes: reading, and the first round's probe (Claude Code keeps the
  `.mcp.json` choice in the folder's `.claude/settings.local.json`), settled each suspicion.
  - Not worth a fix: `~/.claude.json` read twice, for the default and for the removal, so a registration made in
    between could be removed on a default answer; `_points_here`'s substring test taking another clone whose path
    ends with this one's for ours.
- **Not verified:** none.
- **Resolutions assessed:** INS-63, TST-1236, TST-1237 hold; INS-64 holds for the userinfo, query and fragment, and
  its neighbour, the path, is INS-66.
- **Findings:** INS-65, INS-66: 2 Low.
- **Unspecified:** none.
- **Checked and found fine:** INS-63 as the user's option says and no further (only this server's own entry removed;
  Enter and a run without a terminal remove nothing; `--scope folder` removes, as answer 1 does); every outcome line of
  the diff; `remove_args` and `_claude_failure`; the tests' isolation; Python 3.9; types; README and the rule against
  the code; no new chain.

### 2026-12-05: the entire branch against `main`, the third Opus round

- **Scope:** `git diff main...installer-every-folder -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`, at 6a8a62b,
  `.claude/rules/docs.md`'s new bullet and ROADMAP.md's items 5 and 136 included; the user asked for it (2026-12-05:
  "then another opus full review").
- **How:** two reviewers (Opus), one on `install.py`, `uninstall.py` and `mcp_server/`, one on `tests/unit/`,
  README.md, `.claude/rules/` and ROADMAP.md. No tests run, no probes. The code reviewer read Claude Code 2.1.337's
  own texts for `claude mcp reset-project-choices`: on success it clears the approvals and rejections kept for the
  project, local settings included, which INS-65's advice relies on.
  - Not worth a fix: test parameters typed `str` or `int` that take a few fixed values (`scope`, `default`,
    `platform`): a typo fails the test's own run; `platform: str` is the older tests' convention.
  - Not raised (the reviewer's notes): README's "then" after the removal sentences, and a test comment's "or its URL",
    generation 3 and 4 wording that changes nothing a reader does.
- **Not verified:** none.
- **Resolutions assessed:** INS-52 to INS-66 and TST-1224 to TST-1237 hold; INS-65's README half is TST-1238.
- **Findings:** TST-1238: 1 Low. No new chain beyond generation 2.
- **Unspecified:** `run_claude` passes no timeout and leaves stdin to the terminal, so a `claude` that waited would
  hang the installer after step 2 with nothing printed; `claude mcp add` and `remove` read no stdin in 2.1.337. For
  the user.
- **Checked and found fine:** every path through both scripts' `main()`; only this server's own entry ever removed,
  never on a default answer, and nothing replaced; what could print a secret; the `errors='replace'` reads; Python
  3.9; types; simplicity; the tests' isolation and coverage; README, the rules and ROADMAP's item 5 against the code.

### 2026-12-05: the entire branch against `main`, the fourth Opus round (after steps 2 and 3)

- **Scope:** `git diff main...installer-every-folder -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`, at f2ebfb8:
  `.mcp.json` gone, the installer registering this folder, every folder first and the default, the Claude Code check
  `unrelated`.
- **How:** two reviewers (Opus), one on `install.py`, `uninstall.py`, `project_constants.py` and `mcp_server/`, one on
  `tests/`, README.md, AGENTS.md, `.claude/` and ROADMAP.md. No tests run. One probe, by a runner (Sonnet), Claude Code
  2.1.337, a scratch `CLAUDE_CONFIG_DIR`: `claude mcp add --scope local` run with `cwd` folder A and `PWD` naming
  folder B keys the entry under A, so `run_claude`'s `cwd` decides, not the inherited `PWD`.
  - Settled as wrong: "`PWD` could make the local entry land in the folder the installer was started from" (the
    probe above).
  - Settled by the user: "the default can switch someone upgrading from `main`'s `.mcp.json` to every folder on an
    agent's run" (Low-medium as raised). The user, 2026-12-05: "without a terminal i understand there is no choice and
    we're forced to chose a drfault ? in that case should be global/user. Any concerns ? nobody installed this mcp
    enywhere so far": every folder is the intended default without a terminal, the exception for a server registered
    only in this folder kept; a code comment records it. The tests reviewer's question, whether an agent on a fresh
    clone should ask before that default, is answered by the same words.
  - The user on a reviewer's Unspecified item (a plugin updated, Designer not restarted, then a run saying
    "unchanged"): "Leave it".
  - Not worth a fix: the every-folder answer registering ours while another server's local entry here wins in this
    folder (another server under this exact name); ROADMAP item 30's `.mcp.json` chain, moot and misleading no one.
  - Note: a comment repeated twice in a row in `test_install.py` (~630-631), a leftover; removed with this round's
    fixes.
- **Not verified:** none.
- **Resolutions assessed:** INS-52 to INS-66 and TST-1224 to TST-1238 hold, or their text went with `.mcp.json`
  (INS-65, TST-1227, TST-1228, TST-1238, TST-1233's Windows half); INS-54's every-folder sentence went stale with the
  plugin step, INS-68.
- **Findings:** INS-67, INS-68, INS-69, TST-1239, AGT-141: 5 Low. INS-68 found by both reviewers.
- **Checked and found fine:** every path through both scripts' `main()`; only this server's own entries ever added or
  removed; secrets; the plugin comparison; `uninstall.py`; Python 3.9; types; waits; no new chain; the `unrelated`
  judge (a core reading, a child's calls, refused calls; `ToolSearch` not counted); the tests' isolation; nothing
  `test_mcp_json.py` guarded still needed; the docs against the code but for TST-1239 and AGT-141.


### 2026-12-06: step 4 of PLAN.md (the hook's note on saved Bash outputs, the Bash refusal removed), a Sonnet round

- **Scope:** `git diff 7a1666c^ 7a1666c`, the step's one commit, by the other lead: `.claude/hooks/large_reads.py`,
  `.claude/hooks/command_lines.py` (deleted), `.claude/settings.json`, AGENTS.md, README.md, `docs/agent-workflow.md`,
  `tests/unit/test_large_reads.py`, `tests/unit/test_lint.py`.
- **How:** one reviewer (Sonnet), no tests run. It ran one `python3 -c` that read `.claude/settings.json`, outside its
  allowed commands, changing nothing. The lead's probes, in its own session where the hook runs (Claude Code 2.1.337),
  are in AGT-142 and AGT-143.
  - Not a finding, the lead's call: the splitter now lives in `large_reads.py`, where AGT-101 had moved a parser out.
    It is about 70 lines, 7 % of the file against AGT-101's 17 %. The `sys.path` entry and the lazy import that
    AGT-103 and AGT-104 chased went with `command_lines.py`.
  - Not worth a fix: "at least 10,028" for an output of 9,989 to 10,027 characters; AGT-143's fix rewrites that note.
  - The reviewer's Unspecified items (the note for a saved output under 8,000 characters; whether the failing size is
    exact) are decided by `.claude/rules/docs.md`'s Outcome lines: AGT-142, AGT-143.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** AGT-142, AGT-143: 2 Low-medium. AGT-144, TST-1240, TST-1241: 3 Low.
- **Checked and found fine:** no case of the note prints another case's sentence; the hook's four registrations and
  their test; the docs against the code but for AGT-142 to AGT-144; nothing left of the refusal but `more_env`; each
  new or changed test fails without its change; the Windows paths of the hook's tests; no DECISIONS.md entry touched.


### 2026-12-06: step 4's fixes, a Sonnet round

- **Scope:** `git diff 036167e 7c622fc -- . ':(exclude)PLAN.md'`: `.claude/hooks/large_reads.py`, AGENTS.md, REVIEW.md,
  `tests/unit/hook_calls.py`, `tests/unit/test_large_reads.py`.
- **How:** one reviewer (Sonnet), no tests run. The lead's live checks of the fixed hook, in its own session, are in
  AGT-142's and AGT-143's resolutions.
  - Not a defect: a failing output of exactly 10,000 bytes gets "at least … the rest was dropped", though nothing may
    have been dropped. The hook can't tell it from a cut output of the same length.
  - Not worth a fix: "1 lines" in the note; `'x' * 10_028` in the cut test, an old figure any size of 10,000 bytes or
    more would replace (given to the developer with AGT-145 and AGT-146).
- **Not verified:** none.
- **Resolutions assessed:** AGT-142, AGT-143, AGT-144, TST-1240, TST-1241 hold. AGT-142 questioned by AGT-145 and
  AGT-146, which widen and narrow AGENTS.md's sentences.
- **Findings:** AGT-145, AGT-146: 2 Low. The longest chain still growing: AGT-142 → AGT-145 and AGT-146, generation 2.
- **Checked and found fine:** the note's branches and sentences against the live results (5,156 characters, 52 lines,
  10,000 bytes); the bytes test safe for any split character; each new test fails on the old hook; no 2026-11-19
  figure left; the status and usage tables' sums.


### 2026-12-06: the entire branch against `main`, the fifth Opus round (after steps 4 and 5)

- **Scope:** `git diff main...installer-every-folder -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`, at a99a7e6: steps
  1 to 3 as before, step 4 (the hook) and its fixes, ROADMAP item 137 (step 5 changed no code).
- **How:** three reviewers (Opus): the installer's and the server's code; the tests, README, the rules and skills,
  ROADMAP.md; the hook, AGENTS.md and `docs/agent-workflow.md`. No tests run. The lead, in its own session: a `cat`
  of the 48 KB hook file wasn't refused and got "was 49,678 characters and 848 lines. Claude Code saved it to a file"
  (step 4's live check, on the final hook).
  - Settled as wrong: step 2a's second answer missing from README. 2a measured that identical local and user entries
    print no "Conflicting scopes", so README has nothing to explain.
  - Not worth a fix: a 50 MB saved output read whole by the hook; `uninstall.py`'s docstring "which install.py adds
    when asked to"; the every-folder failure's opening words (style).
  - Note under INS-63: the test its resolution names was renamed.
- **Not verified:** none.
- **Resolutions assessed:** INS-52 to INS-69, TST-1224 to TST-1241, AGT-141 to AGT-146 hold, or their text went with
  `.mcp.json`. AGT-141 questioned by TST-1243, TST-1241 by TST-1244.
- **Findings:** INS-70, INS-71, INS-72, TST-1242, TST-1243, TST-1244, AGT-147: 7 Low. The longest chains still
  growing: AGT-141 → TST-1243 and TST-1241 → TST-1244, generation 2.
- **Unspecified:** after a switch to every folder, other folders the user registered one by one keep their local entry
  beside the every-folder one (both run this server), and step 3 doesn't name them. For the user, when the reviews
  converge.
- **Checked and found fine:** every path through both scripts' `main()` against the user's decisions; every `claude`
  command run in this folder with no input; secrets; Python 3.9; types and diagnostics; the hook's note cases against
  the live results; nothing left of the Bash refusal; README, the rules and ROADMAP items 5, 39, 136 and 137 against
  the code; the tests' isolation from the real `claude`, home and skills folder.


### 2026-12-06: "List them", the user's decision at the convergence, an Opus round

- **Scope:** `git diff b0cd788 513866f -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`: `install.py`, `uninstall.py`,
  `tests/unit/test_install.py`, README.md, `.claude/rules/install.md`.
- **How:** one reviewer (Opus), no tests run.
  - Not worth a fix: another server's local entry of this name in another folder, overriding ours there, isn't named
    (the pattern the fourth Opus round judged so for this folder).
  - ROADMAP item 5's result doesn't mention the list: added with INS-73's fix.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** INS-73: 1 Low.
- **Checked and found fine:** the user's decisions kept (only this folder's entry removed, another server's never
  listed or touched, `claude` run here with no input); a line per case (a folder there, a folder gone, none, this
  folder's removal failed); the refactors (`_is_here`, `install.FOLDER_GONE`) change no behaviour; the tests fail
  without the change; types; Python 3.9; README.md.

---

## High

## Medium-high

## Medium

## Low-medium

- [x] **AGT-142 · Claude Code's cap on a successful output counts bytes: a saved output under 8,000 characters gets no note, and the docs say characters** · `.claude/hooks/large_reads.py:357-359` · measured · found 2026-12-06 by a reviewer (Sonnet)
  - **Defect.** `bash_note` returns None for any output under `OUTPUT_LIMIT` (8,000 characters), saved to a file or
    not. Claude Code's cap counts UTF-8 bytes, so a saved output can be that small. AGENTS.md ("caps a successful
    command's output at 10,000 characters (`bashOutputMaxChars`)") and the module docstring say characters.
  - **Measured.** In the lead's session (Claude Code 2.1.337, `bashOutputMaxChars` 10,000, 2026-12-06):
    - `python3 -c "print('é' * 6000)"` (6,001 characters, 12,001 bytes) was saved to a file: "Output too large
      (11.7KB)", a 2 KB preview, and no note;
    - `python3 -c "print('x' * 9000)"` (9,001 bytes) reached the context whole, with the note "9,000 characters … All
      of it reached your context".
  - **Scenario.** A command prints 4,000 to 8,000 characters of accented text, box drawing or emoji. The lead sees a
    2 KB preview and no note, and every agent reads a wrong unit in AGENTS.md.
  - **Fix.** Every saved output gets the note, whatever its size, with a test of a saved output under 8,000
    characters. AGENTS.md, the module docstring and the docs test that reads them say the cap counts bytes, citing
    this measurement. Authority: `.claude/rules/docs.md` (Outcome lines say what happened); step 4's text, "The note
    fires on a saved output too".
  - **Resolution: done**.

    - **Test:** `test_any_saved_bash_output_gets_the_note_sized_by_the_saved_files_text`, its saved file 6,004
      characters and 12,004 bytes, failed with None on the old hook; `test_the_docs_give_the_limits_the_hook_and_the_settings_apply`
      failed on the bytes claims.
    - **Cause:** `bash_note` dropped every output under 8,000 characters, saved or not, while Claude Code's cap counts
      bytes.
    - **Fix:** a saved output always gets the note, the first branch of `bash_note`'s chain. The module docstring,
      AGENTS.md and the docs test say the cap counts bytes, citing the 2026-12-06 probes. Checked live in the lead's
      session: `print('é' * 6000)` was saved and got "was 6,001 characters and 1 lines. Claude Code saved it to a
      file, and only a preview of it reached your context."
    - **Also covered:** a saved file the hook can't read already got a note at any size; README.md and
      `docs/agent-workflow.md` state no unit; the same pattern on the failing path, in AGT-143.
  - Questioned by AGT-145, AGT-146 (2026-12-06).

- [x] **AGT-143 · A failing command's note says about 20,000 characters reached the context with the middle cut; the first 10,000 did** · `.claude/hooks/large_reads.py:78-82` · measured · found 2026-12-06 by a reviewer (Sonnet)
  - **Defect.** The note on a failing output of 10,000 characters or more says "Your context got at most about
    20,000 characters of it, its middle cut out past that" (`FAILURE_SHOWN`, line 213). AGENTS.md says "A failing
    command's output isn't capped by it".
  - **Measured.** In the lead's session, 2026-12-06, the transcript's tool results:
    - `python3 -c "import sys; print('A' * 30000 + 'B' * 30000); sys.exit(4)"` put 10,012 characters in the context:
      `Exit code 4` and the first 10,000 characters, all `A`, no `B` and no marker;
    - the same with 60,000 `y` and `sys.exit(3)`: 10,012 characters;
    - both notes said "at least 10,000 characters … at most about 20,000 characters of it, its middle cut out past
      that".
    - The docstring's "about 20 KB of a 40,001-character output" fits 10,000 two-byte `é` read as characters.
  - **Scenario.** A test run fails with a long output. The note tells the lead the end, where the failures are
    summed up, reached it with only the middle cut. In fact only the start reached it.
  - **Fix.** The note says the context got only about the first 10,000 characters, the rest dropped; `FAILURE_SHOWN`
    goes. AGENTS.md, the module docstring and the tests say so, citing this measurement. The docstring's "a failing
    15,000-character output reached the context whole" is measured again or dropped. Authority:
    `.claude/rules/docs.md` (Outcome lines say what happened).
  - **Resolution: done**.

    - **Test:** `test_a_failing_commands_output_cut_short_is_at_least_its_size` failed on the 20,000 sentence, and its
      accented cases (5,000 `é`; 4,999 `é` and U+FFFD) got None from a hook that sized the cut in characters.
    - **Cause:** the note and the docs rested on a 2026-11-19 reading that the 2026-12-06 probes contradict. Claude Code
      keeps only the first 10,000 bytes of a failing output, which can split a character. The developer measured the
      bytes in its own session and the lead repeated it: a failing command printing 120 lines of 100 characters and 194
      bytes put lines 1 to 51, line 52's number, 50 `é` and a `�` in the context, 10,000 bytes, and the old hook gave
      no note.
    - **Fix:** `FAILURE_SHOWN` removed; the cut is measured in bytes of `error`, and a cut output always gets the note:
      "… was at least N characters and M lines. Only about its first 10,000 bytes reached your context, and the rest was
      dropped." The docstring holds the 2026-12-06 measurements and says whether the cut follows `bashOutputMaxChars`
      isn't measured; AGENTS.md says "the first 10,000 bytes", tied to `FAILURE_CUT` by the docs test. Checked live in
      the lead's session: the accented probe got "at least 5,156 characters and 52 lines. Only about its first 10,000
      bytes reached your context", so `error` holds the split character as U+FFFD.
    - **Also covered:** the 2026-11-19 failing figures in the docstring and the tests' comments, dropped.

## Low

- [x] **INS-52 · `run_claude` reports two failures of `claude` wrongly** · `install.py:266-270`, `uninstall.py:363-371` · confirmed · found 2026-12-05 by a reviewer (Sonnet)
  - **Defect.** On a non-zero exit, `run_claude` returns `(result.stderr or result.stdout).strip()`, which is `''` when
    `claude` printed nothing. It also lets an `OSError` from `subprocess.run` through.
  - **Scenario.**
    - A `claude mcp remove` that fails without a word (killed by a signal): `uninstall.py` tests `elif error:`, so the
      `''` prints "Removed MCP registration …". `register_every_folder` tests `is not None`, so it prints "`claude mcp
      add` failed: " with no reason.
    - A `claude` that `shutil.which` finds but that won't start (a bad shebang, an exe locked by an update on Windows):
      the installer stops with a traceback after the plugin and the venv, without the skill or its last line.
      `uninstall.py` catches `OSError` in its loop; `install.py` doesn't.
  - **Fix.** In `run_claude`, return `'exit status %d' % result.returncode` when both outputs are empty, and `str(e)`
    for an `OSError`. Both callers are then right as they are.
  - **Resolution: done**.

    - **Test:** `test_install.py::test_every_folder_reports_a_claude_that_fails_silently_or_doesnt_start` and
      `test_uninstall.py::test_reports_a_claude_that_fails_silently_or_doesnt_start`, each for `claude` exiting 1 with
      no output and for an `OSError` from `subprocess.run` (the shared cases in `tests/unit/conftest.py`). Before the
      fix, the installer printed "`claude mcp add` failed: " with nothing after it, and stopped on `OSError: [Errno 8]
      Exec format error`; the uninstaller printed "Removed MCP registration". The uninstaller's `OSError` case passed
      before the fix, as its loop catches `OSError`: kept as a guard.
    - **Cause:** on a non-zero exit, `run_claude` returned what `claude` printed, `''` when it printed nothing, which
      `uninstall.py`'s `elif error:` reads as success. It let an `OSError` through, and `install.py` has no outer
      `except`.
    - **Fix:** `run_claude` (`install.py`) returns `str(e)` for an `OSError`, and `'exit status %d'` when `claude`
      printed nothing. Both callers are unchanged.
    - **Also covered:** every error text built from a command's output in the repository: `uninstall.py:147`,
      `server_tools/core.py:124`, `lifecycle.py:255` and `output.py:334` print the exit code beside the text, and
      `lifecycle.py`'s `_sample` catches `OSError` already. `run_claude` is the only place `claude` runs.
  - Questioned by INS-53 (2026-12-05).

- [x] **TST-1224 · The skill test checks that one old sentence is gone, not the new rule** · `tests/unit/test_install.py:326` · confirmed · found 2026-12-05 by a reviewer (Sonnet)
  - **Defect.** `assert 'Never use `--scope user`' not in text` passes for any wording without that sentence, one
    telling the agent to run `claude mcp add --scope user` included.
  - **Scenario.** A later edit of `skill_text` tells the agent to register with `--scope user` when the user wants
    every folder. The test still passes, though the step has the agent register this folder only.
  - **Fix.** `assert '--scope user' not in text` (the skill's text has none today), with an assert that the skill
    says the agent registers this folder only.
  - **Resolution: done**.

    - **Test:** `test_install.py::test_adds_the_skill_with_this_folders_paths` now asserts `'--scope user' not in
      text` and `'Register it for this folder only' in text`. Against a copy of `skill_text` telling the agent to run
      `claude mcp add --scope user`, the old assert passed and the new one failed.
    - **Cause:** the test checked that one old sentence was gone, not what the new text says.
    - **Fix:** the test only; the skill's text is unchanged.
    - **Also covered:** the skill's other claims (`--scope local`, `install.py`, `--scope every-folder`,
      `uninstall.py`) were asserted already.

- [x] **TST-1225 · A test comment describes the old quoting as the current one** · `tests/unit/test_install.py:222-224` · confirmed · found 2026-12-05 by a reviewer (Sonnet)
  - **Defect.** "The folder answer quoted with list2cmdline everywhere." reads as what the code does. The folder answer
    now uses `terminal_command`.
  - **Scenario.** A reader of the test takes the folder answer's quoting on macOS for cmd's.
  - **Fix.** Say it was so before ROADMAP item 5, or delete the sentence.
  - **Resolution: done**.

    - **Test:** none, a comment.
    - **Cause:** a sentence about the old quoting read as the current behaviour.
    - **Fix:** the sentence deleted from the comment of `test_each_answer_prints_its_command_for_the_users_terminal`.
    - **Also covered:** no other `list2cmdline` in `tests/unit/test_install.py`.

- [x] **TST-1226 · Two README sentences the change made misleading** · `README.md:178-180`, `README.md:486-489` · confirmed · found 2026-12-05 by a reviewer (Sonnet)
  - **Defect.**
    - Where the tools are available: "This folder only is the default, so that sessions in other folders don't start
      it or spend context on it:" introduces all three bullets. The third, Every folder, says the opposite.
    - Uninstall: the inserted "(`--scope user`, the installer's every folder answer)" puts the user-scope
      registration under "removed with `claude mcp remove` in each folder". It is removed once, with `-s user`.
  - **Scenario.** A reader takes the reason as applying to every folder too, and the user-scope removal for one done
    in each folder.
  - **Fix.** End the intro's reason with a full stop, and introduce the first two bullets as this folder only's. In
    Uninstall, say the user-scope registration is removed once (`claude mcp remove -s user`), and the local ones in
    each folder.
  - **Resolution: done**.

    - **Test:** none, README text.
    - **Cause:** the intro's colon made "this folder only" the reason for all three bullets, and the inserted
      parenthesis put the user-scope removal under "in each folder".
    - **Fix:** Where the tools are available: the reason ends with a full stop, then "The first two bullets below are
      the this-folder-only answer; the third is the every-folder one:". Uninstall: the local registrations are removed
      in each folder, and the user-scope one, if there is one, with `claude mcp remove substance-designer -s user`,
      the command `uninstall.py` runs.
    - **Also covered:** both sections and `.claude/rules/install.md` reread; no other sentence mixes the two scopes.

- [x] **TST-1227 · README doesn't say what every folder gives in this repository's folder** · `README.md:197-203` · measured · found 2026-12-05 by a reviewer (Sonnet)
  - **Defect.** With the every-folder answer, a session in this repository's folder has two entries named
    `substance-designer`: `.mcp.json`'s (project scope) and the user-scope one. The Every folder bullet doesn't say so.
  - **Scenario.** Measured by a runner with Claude Code 2.1.337 and a scratch `CLAUDE_CONFIG_DIR` (the review log):
    - `.mcp.json` approved: the session gets its entry, connected; the user entry is shadowed.
    - `.mcp.json` declined: the user entry, connected.
    - Not yet decided: the user entry (seen in a copy of the folder, with no choice made anywhere).
    - In each state, `claude mcp list` prints "MCP config diagnostics ⚠ [Conflicting scopes]" and tells the user to
      remove one of them. Both run this server, so the server is there either way, but a user who follows that
      advice, or wonders about it, finds nothing in README.
  - **Fix.** One or two sentences in the Every folder bullet: in this folder, `.mcp.json`'s entry is used once
    approved, the user-scope one otherwise; `claude mcp list` warns about the two scopes here, and either works.
  - **Resolution: done**.

    - **Test:** none: the sentence states the runner's measurement (this entry's Scenario), not run again.
    - **Fix:** a paragraph at the end of README's Every folder bullet: two entries of that name in this folder, both
      running this server; `.mcp.json`'s used once approved, the every-folder one until then or if declined;
      `claude mcp list` warns about the two scopes and either works (Claude Code 2.1.337).
  - Questioned by TST-1228 (2026-12-05).

- [x] **INS-53 · `run_claude` decodes `claude`'s output with the locale's code page · follows INS-52, generation 2** · `install.py:270` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** `subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)` decodes with the locale's encoding.
    `claude` writes UTF-8, and its messages echo the paths it registers or removes. A byte the code page doesn't
    define fails the read: `UnicodeDecodeError`, or on Windows an `IndexError` from `communicate`, as the reader
    thread dies. Neither is an `OSError`, so INS-52's fix doesn't catch it.
  - **Scenario.** Windows with the cp1252 locale and a user folder holding "Á", "Í" or "Ý" (UTF-8 `C3 81`, `C3 8D`,
    `C3 9D`; 0x81, 0x8D and 0x9D are undefined in cp1252). The installer stops with a traceback after `claude` has
    registered the server, without the skill or the last line. `uninstall.py`'s loop catches only `OSError`, so it
    stops before the venv and the snapshots.
  - **Fix.** `encoding='utf-8', errors='replace'`, as `mcp_server/server_tools/output.py:275` already reads another
    program's output ("UTF-8 whatever the locale (cp1252 on many Windows machines); a stray byte can't fail the
    call"). Look for the same pattern elsewhere: a review named `server_tools/core.py:133-137` (`tasklist`) and
    `output.py:248` (`tar -tf` on Windows), unverified.
  - **Resolution: done**.

    - **Test:** `tests/unit/test_child_output.py`: a real child prints a byte cp1252 doesn't define (0x81, from
      `'Á'.encode()`), with the locale's encoding patched to cp1252, the encoding subprocess's text mode reads with.
      Four tests: `run_claude` (a `sys.executable` child, every platform), `venv_version`, the Windows process check
      that reads `tasklist`, and `_sbsar_default_log2`'s `tar -tf` (POSIX shell stand-ins, skipped on Windows). All
      four stopped on `UnicodeDecodeError: 'charmap' codec can't decode byte 0x81` without the fixes.
    - **Cause:** with `text=True` and no `encoding`, subprocess reads a child's output in the locale's code page, and a
      byte the code page doesn't define raises `UnicodeDecodeError`. It isn't an `OSError`, so neither INS-52's
      `except` nor `uninstall.py`'s loop catches it.
    - **Fix:** `run_claude` reads with `encoding='utf-8', errors='replace'`, as `output.py`'s other reader does;
      `uninstall.py`'s removal goes through it. `venv_version` (`install.py`), the `tasklist` check
      (`server_tools/core.py`) and the `tar -tf` listing (`server_tools/output.py`) read with `errors='replace'`,
      their programs' encodings being unknown.
    - **Also covered:** every `subprocess` call with `text=True` in the repository. Not affected: `pgrep`
      (`core.py:119`, `uninstall.py:140`), `ps`, `lsof` and `sample` (`lifecycle.py:246,265,501,1323`) and `atos`
      (`scripts/read_crash_dump.py:280`) run only on macOS, whose locale is UTF-8, and read ASCII or UTF-8 output.
      Already safe: `output.py:276`, `scripts/review_lookup.py:38`.
  - Questioned by TST-1234 (2026-12-05).

- [x] **INS-54 · The skill's every-folder sentence: a command quoted for Bash, given as the user's** · `install.py:91-103,117` · confirmed · found 2026-12-05 by two reviewers (Opus)
  - **Defect.**
    - "every folder is the installer's answer, which the user gives by running it again: `%(every_folder)s`" shows
      a command quoted by `shell_command`, which is for the agent's Bash tool (POSIX quotes, forward slashes). A
      command for the user's own terminal uses `terminal_command` (INS-46).
    - The intro, "Its installer asks the user whether Claude Code gets it in every folder or only in the folders
      where it is enabled, so that sessions elsewhere don't start it or spend context on it", gives a reason that
      fits only the folder answer.
  - **Scenario.** Windows, with Python or the repository under a path with a space (`C:\Users\John Smith\...`): an
    agent relays the command as the skill gives it, and cmd.exe or PowerShell can't run it.
  - **Fix.** Reword: the agent runs the installer's every-folder command itself, with the user's yes, as step 1 runs
    `claude mcp add`; the Bash quoting is then right. Put the reason with the folder answer.
  - **Resolution: done**.

    - **Test:** `test_adds_the_skill_with_this_folders_paths` reads the skill's two code blocks: the first holds
      `--scope local`, the second ends with `[<repo>/install.py, '--scope', 'every-folder']`, and `--scope user` is
      nowhere. `test_skill_commands_survive_a_posix_shell` and `test_uninstall_runs_with_the_system_python…` use the
      second block. Before the fix they failed on `assert len(blocks) == 2`.
    - **Cause:** the skill gave the every-folder command, quoted for Bash, as one for the user to run, and put the
      folder answer's reason in its intro, as if it covered both answers.
    - **Fix:** `skill_text`'s step 1 asks whether to enable the server here or in every folder; for every folder the
      agent runs the installer again, a code block, noting that it also copies the plugin again and updates the
      server's packages. The intro: "When it is enabled folder by folder, sessions elsewhere don't start it or spend
      context on it." `.claude/rules/install.md` says the skill gives both.
    - **Also covered:** no other skill or doc text hands the user a Bash-quoted command.
  - Questioned by INS-68 (2026-12-05).

- [x] **TST-1228 · README's "either works" says more than was measured, and fails on Windows · follows TST-1227, generation 2** · `README.md:206-209` · confirmed · found 2026-12-05 by two reviewers (Opus)
  - **Defect.** "`claude mcp list` warns about the two scopes here and advises removing one; either works" was
    measured on macOS only.
    - README says `.mcp.json` runs `sh`, so macOS and Linux (lines 184-186, 190-191). On Windows, an approved
      `.mcp.json` entry shadows the working every-folder one (TST-1227's measurement) and fails without `sh`.
    - Claude Code's warning offers `claude mcp remove substance-designer -s project` too, which would act on this
      repository's committed `.mcp.json`.
  - **Scenario.** A Windows user answers every folder, starts `claude` in this folder and approves
    `substance-designer`: no Designer tools here. Or a user follows the warning and removes the project entry.
  - **Fix.** Narrow the sentence: both run this server, so nothing needs removing; if one goes, the every-folder one
    (`-s user`), as `.mcp.json` belongs to the repository; on Windows, decline `.mcp.json`'s server here, since it
    needs `sh`.
  - **Resolution: done** (narrowed).

    - **Test:** none: narrowing the sentence is the fix (generation 2).
    - **Fix:** README's Every folder paragraph: a session uses `.mcp.json`'s entry once approved, the every-folder one
      until then or if declined (Claude Code 2.1.337, on macOS); `claude mcp list` warns about the two scopes, but
      nothing needs removing; if one goes, the every-folder one, as `.mcp.json` belongs to this repository; on
      Windows, decline `.mcp.json`'s server here.
  - Questioned by TST-1233 (2026-12-05).

- [x] **TST-1229 · README's Install step 4 is untrue for the every-folder answer** · `README.md:158-161` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** "so sessions in other folders know the server exists and offer to enable it there". With every
    folder, sessions in other folders have the server, and the skill stays idle. The installer's own `[4/4]` line was
    changed for this ("Sessions in a folder without the server now know it exists and offer to enable it").
  - **Scenario.** A user who answered every folder reads that other folders still need enabling.
  - **Fix.** The installer's wording: sessions in a folder without the server know it exists and offer to enable it.
  - **Resolution: done**.

    - **Test:** none, README text.
    - **Fix:** Install step 4: "so sessions in a folder without the server know it exists and offer to enable it".
    - **Also covered:** no other sentence of that kind in the docs.

- [x] **TST-1230 · A test comment says the question names both answers; the assert checks one** · `tests/unit/test_install.py:204-205` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** "# the question names both answers, before the first step" over
    `assert 'every folder' in out.split('[1/4]')[0], out`.
  - **Scenario.** A question naming only "every folder" passes.
  - **Fix.** Also assert `'this folder only' in out.split('[1/4]')[0]` (the question's text holds it).
  - **Resolution: done**.

    - **Test:** `test_on_a_terminal_the_installer_asks` asserts both answers before `[1/4]`. Against a copy of the
      question naming only "every folder", the new assert failed and the old one passed.

- [x] **TST-1231 · `_add_args` types its scope as `str`** · `tests/unit/test_install.py:94` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** `_add_args(module, scope: str = 'user', ...)` takes only `'user'` and `'local'`; `install.Scope` is the
    `Literal` of those (`.claude/rules/python.md`: the most specific type that fits).
  - **Scenario.** None at run time; a typo in a scope passes the type check.
  - **Fix.** `scope: Literal['user', 'local']`, or `install.Scope` if the test file can name it.
  - **Resolution: done**.

    - **Test:** a temporary `_add_args(module, 'usr')` failed `test_types.py` with `arg-type: incompatible type
      "Literal['usr']"`; typed as `str`, it passed. The line was removed.
    - **Fix:** `scope: Literal['user', 'local']`; the test file loads `install.py` with `load_script`, so it can't
      name `install.Scope`.

- [x] **INS-55 · The folder answer's last line is plain "Done" while the server stays in every folder** · `install.py:505-510,531-534` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** `said, as_answered = folder_only(py, server), True` hard-codes `True`. When an every-folder entry of
    ours is there, step 3 says "It is still registered in every folder, from before …", and the last line still says
    "Done (answer: this folder only). … then restart Claude Code."
  - **Scenario.** A user who once answered every folder re-runs the installer after a pull and presses Enter (this
    folder only). The last line reads as if the server were now in this folder only; it is still in every folder.
  - **Fix.** `folder_only` also returns whether the answer holds (no every-folder entry of ours), and the last line
    gets a variant, such as "Done, but still registered in every folder: see step 3 above. Restart …". A test of the
    last line for that case.
  - **Resolution: done**.

    - **Test:** `test_scope_folder_asks_nothing_and_says_how_to_remove_ours_from_every_folder[ours|another|none]`
      asserts the last line; the `ours` case failed: the plain "Done (answer: this folder only) …".
    - **Cause:** `main` set `True` by hand for the folder answer.
    - **Fix:** `folder_only` returns `(text, not everywhere)`, as `register_every_folder` does, and the last line has a
      third variant: "Done, but still registered in every folder: see step 3 above. Restart Substance Designer so it
      loads the plugin, then restart Claude Code."
    - **Also covered:** a second look at every outcome line of both scripts made three more exact: the skill rewritten
      says "updated", `--no-skill` names an earlier run's skill that stays, and a failed removal is named in the
      closing (`test_rerun_replaces_its_own_skill`, `test_no_skill_flag_says_the_skill_an_earlier_run_added_stays`,
      `test_one_failure_does_not_stop_the_rest`, each seen failing first).

- [x] **INS-56 · The uninstaller's closing doesn't say which kept items or how to deal with them** · `uninstall.py:351,359-360,380-394`, `README.md:511` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.**
    - "Delete this folder once those are dealt with:" follows "Restart Substance Designer … and Claude Code", so
      "those" reads as the two programs, not the items kept.
    - Items kept while a Designer runs are dealt with by quitting every Designer and running `uninstall.py` again;
      neither line says so, and the restart advice keeps them kept.
    - A second run while Designer still runs has only kept items: it prints "Nothing to remove." over the "Not
      touched" list and ends with no closing line (`if not actions: return`).
    - README.md: "Then restart Designer and delete this folder, once anything it kept is dealt with."
  - **Scenario.** On macOS, with Designer open and an agent's `/tmp` folders or the copy of Designer's preferences
    there: the user restarts Designer, runs the uninstaller again, gets the same items kept, and may delete the folder,
    so the copy of their preferences is never put back.
  - **Fix.** Name the items and the way: the kept items are removed once every Designer is quit and the uninstaller
    runs again. With only kept items, say nothing can be removed now, and why. README the same.
  - **Resolution: done**.

    - **Test:** `KEPT` ("Done, but these were kept:") and `AGAIN` (the way to remove them) asserted in
      `test_without_claude_prints_the_command`, `test_keeps_those_folders_while_a_designer_runs` and
      `test_keeps_the_copy_of_designers_preferences_while_a_designer_runs`; a new
      `test_with_only_kept_items_it_says_nothing_can_be_removed_now`. All failed before the fix.
    - **Cause:** kept items said why, not how; the closing's "those" followed a restart sentence; with no actions,
      `main` returned right after the list.
    - **Fix:** `_kept_while_in_use` builds the three kept-while-running items, each ending "(to remove: quit every
      Designer, then run uninstall.py again)". The closing lists the kept items again under "Done, but these were
      kept:"; a run with only kept items ends with "Nothing can be removed now. These were kept:" and the list. The
      delete line: "Delete this folder once nothing is left to remove:". README's Uninstall sentence the same.
    - **Also covered:** a failed removal's closing names each item and its error (INS-55's Also covered).
  - Questioned by INS-60 (2026-12-05).

- [x] **INS-57 · The uninstaller's restart line is the same whatever the run removed** · `uninstall.py:387-388` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** Every run that removed something ends with "Restart Substance Designer (it still has the plugin
    loaded) and Claude Code."
  - **Scenario.** The run after INS-56's, with Designer closed, removes only the agents' folders and the copy: it still
    says Designer has the plugin loaded, which an earlier run removed. The same when the plugin was never in the plan.
  - **Fix.** Say to restart Designer only when this run removed the plugin, and Claude Code only when it removed a
    registration or the skill.
  - **Resolution: done**.

    - **Test:** `test_the_restart_line_follows_what_the_run_removed`, over everything, the plugin, the old plugin, the
      skill and a registration, and nothing; it counts every line holding "Restart". The four cases written before the
      fix failed on it; the old plugin's, added by `/simplify`, passes with it.
    - **Cause:** the restart line was a fixed text.
    - **Fix:** the action loop keeps what it removed, and the restart line follows it: Designer when the plugin or the
      old plugin went, Claude Code when a registration or the skill went, both, or none.

- [x] **TST-1232 · Test comments credit the lead's wording to the user** · `tests/unit/test_install.py`, `tests/unit/test_uninstall.py` (the comments added in dc86a93) · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** Comments such as the `KEPT` one ("it said "Done." and to delete this folder, which holds the
    uninstall.py that finishes the job") and "it ended on the list" carry "(the user, 2026-12-05)". The user gave the
    rule ("it is important that the user know exactly what happend and not be mislead or confused"); the cases and
    their wording were the lead's.
  - **Scenario.** A later reader takes a comment's reasoning for the user's own words, and treats it as a decision of
    theirs.
  - **Fix.** Cite the user's rule once, quoted, and let each comment say what must hold, without crediting it to the
    user.
  - **Resolution: done**.

    - **Test:** none, comments.
    - **Fix:** the user's rule quoted once, in `test_install.py` beside the last-line constants, and `test_uninstall.py`
      points to it; each comment says what must hold. The `NOT_REGISTERED` comment keeps its credit: the user chose
      that line (option B).

- [x] **INS-58 · Kept items say to run the uninstaller again also when that can't help** · `uninstall.py:88,143-159` · confirmed · found 2026-12-05 by the developer (Opus)
  - **Defect.** `_kept_while_in_use` ends every kept item with "(to remove: quit every Designer, then run uninstall.py
    again)", whatever `folders_in_use()` saw. Off macOS it returns "Designer's processes can't be told apart here
    (only tried on macOS)", and when `pgrep` fails, "couldn't be listed": a second run keeps the items again.
  - **Scenario.** On Linux, a user quits every Designer and runs the uninstaller again, as told: the same items are kept,
    with the same advice.
  - **Fix.** Give that advice only when a Designer runs; when that can't be told, say to delete the items by hand once
    no Designer runs.
  - **Resolution: done**.

    - **Test:** `test_keeps_those_folders_when_it_cant_tell_whether_a_designer_runs` (`pgrep` failing in two ways,
      missing, not macOS) and a new `test_keeps_the_copy_of_designers_preferences_when_it_cant_tell_whether_a_designer_runs`
      assert the by-hand advice and no run-again advice; all five failed before the fix. The two tests of a running
      Designer passed before and after, guarding the advice that stays.
    - **Cause:** `_kept_while_in_use` appended the run-again advice whatever reason `folders_in_use()` gave.
    - **Fix:** `_kept_while_in_use` gives the run-again advice when a Designer runs, and otherwise "once no Designer
      runs, delete <the folders | the copy | these files> by hand". README's Uninstall sentence says both.
    - **Also covered:** the three kept-while-running items go through that helper; the lock's item, which differs from
      the copy's only by its noun, has no test of its own.
  - Questioned by INS-59 (2026-12-05).

- [x] **INS-59 · The by-hand advice tells the user to delete the copy of Designer's preferences · follows INS-58, generation 2** · `uninstall.py:86-94,217-218`, `README.md:512-513` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** When `folders_in_use()` can't tell whether a Designer runs, the copy's item ends "(to remove: once no
    Designer runs, delete the copy by hand)", and README says "delete what it kept by hand instead". The copy holds
    the user's preferences from before the agents' Designers changed them; README:507 says it is put back.
  - **Scenario.** On macOS, `pgrep` fails while a recent copy waits to be put back: a user who deletes it by hand
    never gets those preferences back.
  - **Fix.** The copy only exists on macOS, where "can't tell" means the listing failed, which a later run may not:
    its item says to run `uninstall.py` again once no Designer runs, so the copy is put back. The by-hand advice stays
    for what holds nothing of the user's, where a later run can't tell either (off macOS).
  - **Resolution: done**.

    - **Test:** `test_keeps_those_folders_when_it_cant_tell_whether_a_designer_runs`, each case expecting its
      platform's advice, and `test_keeps_the_copy_of_designers_preferences_when_it_cant_tell_whether_a_designer_runs`.
      The three macOS cases (`pgrep` failing in two ways, missing) and the copy's test failed before the fix: they
      printed "delete … by hand". The off-macOS case passed before and after, a guard.
    - **Cause:** `_kept_while_in_use` gave the by-hand advice for any reason that couldn't be told; on macOS that is a
      failed listing, which a later run may not hit, and which then puts the copy back.
    - **Fix:** when the listing failed on macOS, an item says "(to remove: once no Designer runs, run uninstall.py
      again)"; the by-hand advice stays off macOS, where only the agents' folders reach it. README the same.

- [x] **INS-60 · A registration for a folder that no longer exists fails every run · follows INS-56, generation 2** · `uninstall.py:68-69,408-424` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** `remove_registration` returns "folder no longer exists; remove the entry from <claude.json> by hand, or
    ignore it" as an error. The closing then says "fix the cause, then run uninstall.py again" and "Delete this folder
    once nothing is left to remove", on every run.
  - **Scenario.** `~/.claude.json` keeps a local entry of ours for a folder the user deleted. Each run fails the same
    way; the user who ignores it, as the item allows, is never told the folder can go.
  - **Fix.** Decide it when the plan is built: that entry is a "Not touched" item (nothing to remove: its entry does
    nothing), not an action, so the run can end with "Done." and "To finish, delete this folder".
  - **Resolution: done**.

    - **Test:** `test_reports_registrations_it_cannot_remove`, now
      `test_a_registration_for_a_folder_that_no_longer_exists_is_not_touched`, failed before the fix: "Could not
      remove …" and the failed closing.
    - **Cause:** `remove_registration` returned an error for the missing folder, on every run.
    - **Fix:** `plan()` makes it a "Not touched" item, "MCP registration, <folder>: that folder no longer exists, so its
      entry does nothing"; the run ends with "Done." and "To finish, delete this folder". The check in
      `remove_registration` goes: a folder that vanishes between the plan and the removal fails through `run_claude`.

- [x] **INS-61 · Two outcome lines say something false in one case each** · `uninstall.py:417-420`, `install.py:288-305` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.**
    - "Restart Substance Designer: it still has the plugin loaded." whenever the run removed the plugin, also when no
      Designer runs, the natural order being to quit it first.
    - The folder answer opens step 3 with "This folder only, not every folder." also when it goes on to say "It is
      still registered in every folder, from before."
  - **Scenario.** A user who quit Designer reads that it has the plugin loaded; a user still in every folder reads
    "not every folder" first.
  - **Fix.** "If Substance Designer is open, restart it: it still has the plugin loaded." (and the same where Claude
    Code is named too); drop ", not every folder" when the server is still in every folder.
  - **Resolution: done**.

    - **Test:** `test_the_restart_line_follows_what_the_run_removed` (its four cases with a removal failed before the
      fix; `none` passed, a guard), and the `ours` case of
      `test_scope_folder_asks_nothing_and_says_how_to_remove_ours_from_every_folder` (it opened with ", not every
      folder").
    - **Fix:** two lines, "If Substance Designer is open, restart it: it still has the plugin loaded." and "If Claude
      Code is open, restart it."; `folder_only` opens with "This folder only." while the server is in every folder.

- [x] **INS-62 · Without `claude`, the user-scope item says "run there" with no folder** · `uninstall.py:330` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** "MCP registration, user scope (every folder): `claude` not found; run there: claude mcp remove … -s user".
    The user scope has no folder; the line was written for local entries.
  - **Scenario.** A user who answered every folder and has no `claude` on PATH wonders where "there" is.
  - **Fix.** Say "run:" for the user scope, "run in <folder>:" for a local entry.
  - **Resolution: done**.

    - **Test:** `test_without_claude_prints_the_command`, with a user-scope entry and a local one; both said "run
      there" before the fix.
    - **Fix:** "run:" for the user scope, "run in <folder>:" for a local entry.

- [x] **TST-1233 · README's Then step 3 and "go back to this folder only" don't fit every folder on Windows · follows TST-1228, generation 3** · `README.md:173-174,202-203` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** "Then: 3." tells every user to approve `.mcp.json`'s server here; the Every folder paragraph tells a
    Windows user to decline it. "To go back to this folder only, run `claude mcp remove substance-designer -s user`"
    leaves a Windows user who declined `.mcp.json` with no server here.
  - **Scenario.** A Windows user who answered every folder follows Then step 3 and gets no tools in this folder.
  - **Fix (generation 3: narrow the claims).** Then step 3: approve when asked, on Windows see Where the tools are
    available. "To go back to this folder only" becomes "To remove it from every folder".
  - **Resolution: done** (narrowed).

    - **Test:** none: narrowing is the fix (generation 3).
    - **Fix:** README's Then step 3: "On Windows, `.mcp.json` needs `sh`: see **Where the tools are available**
      first."; "To go back to this folder only" became "To remove this server from every folder".

- [x] **TST-1234 · `test_child_output.py` claims more than it sees in Python's UTF-8 mode · follows INS-53, generation 3** · `tests/unit/test_child_output.py:1-3,22-24` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** The fixture patches `locale.getencoding`, which `subprocess._text_encoding()` reads only outside UTF-8
    mode; in it, the child's `'Á'.encode()` decodes fine and the four tests pass without the fixes.
  - **Scenario.** The unit tests run with `PYTHONUTF8=1`, or on a venv of a Python where UTF-8 mode is the default:
    a dropped `errors='replace'` goes unseen.
  - **Fix (generation 3: narrow the claim).** The module's and the fixture's docstrings say the tests see the code page
    only outside Python's UTF-8 mode.
  - **Resolution: done** (narrowed).

    - **Test:** none: narrowing is the fix (generation 3).
    - **Fix:** the module's and the fixture's docstrings say the tests see the code page only outside Python's UTF-8
      mode.

- [x] **TST-1235 · README's Troubleshooting covers a missing venv only for `.mcp.json`'s entry** · `README.md:520` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** The row "its log says "no Python environment"" comes from `.mcp.json`'s `sh` wrapper. A user-scope or
    local entry runs the venv's Python directly, so a missing venv fails without that message.
  - **Scenario.** A user who answered every folder deletes the venv, or clones again: the server fails in every folder,
    and no Troubleshooting row matches what they see.
  - **Fix.** The row also covers a user-scope or local entry: the server fails to start because the venv's Python is
    missing; run `python3 install.py`.
  - **Resolution: done**.

    - **Test:** none, README text.
    - **Fix:** the Troubleshooting row covers a server that fails to start or to connect, "its log may say "no Python
      environment"", with the same remedy.
  - Questioned by TST-1237 (2026-12-05).

- [x] **INS-63 · Answer 1 keeps the server in every folder, though the question and the option put to the user say otherwise** · `install.py:446-458`, `tests/unit/test_install.py:333` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** With this server in every folder, option 1 still reads "1. This folder only: sessions in other folders
    don't start it or spend context on it", and the option the lead put to the user said "Choosing 1 explicitly still
    switches to this folder only". The code doesn't switch: `folder_only` leaves the every-folder entry, prints the
    remove command and ends with "Done, but still registered in every folder". The test's comment says "Answering 1
    still gives this folder only" beside a case that expects the server still in every folder.
  - **Scenario.** A re-run on a terminal with the server in every folder: the user answers 1, as the question promises
    other folders won't start it, and the server stays in every folder.
  - **Fix.** As the user answers (asked 2026-12-05): answer 1 removes this server's every-folder registration, or the
    question says it stays there and how to remove it.
  - **Resolution: done** (the user: "Really switch", 2026-12-05).

    - **Test:** `test_scope_folder_asks_nothing_and_takes_ours_out_of_every_folder[ours|another|none]`, a new
      `test_scope_folder_that_cant_take_ours_out_of_every_folder_says_so[no claude|claude fails]`, and
      `test_the_default_answer_follows_ours_in_every_folder`'s cases (`ours, 1` removes it; Enter and no terminal
      remove nothing; option 1's text). Five failed before the fix; the guards (`another`, `none`, `ours, no
      terminal`, the other entry's cases) passed before and after.
    - **Cause:** `folder_only` only printed the remove command, so after answer 1 the server stayed in every folder.
    - **Fix:** with this server's own entry in every folder, `folder_only` runs `claude mcp remove substance-designer
      -s user` (`_claude_failure(remove_args('user'))`): step 3 opens "This folder only: removed from every folder.",
      and the last line is the plain this-folder one. Without `claude`, or when the removal fails, step 3 gives the
      reason and the command, and the last line stays "Done, but still registered in every folder …". Someone else's
      entry is never removed. The default stays every folder in that state. Option 1 reads "1. This folder only,
      removing it from every folder: …". README.md and `.claude/rules/install.md` the same.
  - Note (2026-12-06): the test its resolution names was renamed `test_the_default_answer_is_every_folder_unless_ours_is_only_here`
    with the default's reorder; the path it guarded stays guarded through `--scope folder`
    (`test_scope_folder_asks_nothing_and_takes_ours_out_of_every_folder`) and option 2's text (`IN_EVERY_FOLDER`).

- [x] **INS-64 · Another entry's URL or arguments may carry a key that step 3 prints** · `install.py:313-320,330-337` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** `_what_it_runs`'s docstring says the printed part leaves out what may hold secrets (env, headers), but
    a hosted server's URL often carries a key in its query (`…/mcp?api_key=…`), printed whole.
  - **Scenario.** The user-scope entry named `substance-designer` is another server's, with a key in its URL; the
    every-folder answer prints the key, in the model's context too when an agent runs the installer for the user.
  - **Fix.** Print the URL without its userinfo, query and fragment (`urllib.parse.urlsplit`), with a test; the
    docstring says what is left out and that arguments are shown as they are.
  - **Resolution: done**.

    - **Test:** `test_what_another_entry_runs[a URL with a key]` (`https://me:pw@example.com:8443/mcp?api_key=k#f`)
      failed: the URL printed whole. `[a malformed URL]`, added by `/simplify`, failed with `ValueError: Invalid IPv6
      URL`.
    - **Fix:** `_what_it_runs` prints the URL without its userinfo, query and fragment (`urlsplit`), and "a URL that is
      not well formed" for one `urlsplit` refuses; its docstring says what is left out and that a command's arguments
      are shown as they are.
  - Questioned by INS-66 (2026-12-05).

- [x] **TST-1236 · README still says this folder only is always the default** · `README.md:181-183`, `tests/unit/test_install.py:217` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** "This folder only is the default, so that sessions in other folders don't start it …" Since the user's
    "Follow what's registered", the default is every folder when this server is there; README's Install paragraph says
    so. The test comment "an empty answer is this folder only" holds only for its setup.
  - **Scenario.** A user who answered every folder expects Enter, or a scripted re-run, to give this folder only.
  - **Fix.** "This folder only is the default unless this server is in every folder already"; the comment says "with
    nothing registered".
  - **Resolution: done**.

    - **Test:** none, README text and a comment.
    - **Fix:** "This folder only is the default unless this server is in every folder already."; the comment says
      "With nothing registered, an empty answer is this folder only".

- [x] **TST-1237 · A Troubleshooting row names a missing venv as the cause of any failure to start · follows TST-1235, generation 2** · `README.md:524,536` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** "`substance-designer` fails to start or to connect in `/mcp` (its log may say "no Python environment")
    | The venv is missing …" now matches any failure, which the row "MCP shows `Failed to connect`" also covers, with
    the advice to run the server by hand to see why.
  - **Scenario.** The venv is there and the server fails on an import: the user reads that the venv is missing.
  - **Fix (narrow).** The symptom includes the cause: the server fails in `/mcp` and `mcp_server/venv` is missing.
  - **Resolution: done** (narrowed).

    - **Test:** none: narrowing is the fix (generation 2).
    - **Fix:** the row's symptom: "`substance-designer` fails in `/mcp` and `mcp_server/venv` is missing (its log may
      say "no Python environment")".

- [x] **INS-65 · After answer 1 removes the every-folder entry, step 3's "approve when asked" fails where `.mcp.json` was declined** · `install.py:313,324-326` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** On macOS, step 3 says "This folder only: removed from every folder. In this folder, .mcp.json registers
    it: start `claude` here and approve "substance-designer" when asked." Claude Code keeps a declined choice in the
    folder's `.claude/settings.local.json` and doesn't ask again (the first round's probe).
  - **Scenario.** A user who answered every folder declined `.mcp.json`'s server here, as README presents as harmless,
    then answers 1: the removal succeeds, and sessions in this folder have no Designer tools, nor a question to approve.
  - **Fix.** After a removal on macOS, step 3 adds: if you declined it here before, run `claude mcp
    reset-project-choices` first. README's sentence on removing it from every folder the same.
  - **Resolution: done**.

    - **Test:** `test_scope_folder_asks_nothing_and_takes_ours_out_of_every_folder` asserts the sentence exactly when
      ours was removed off Windows; its `ours` case failed before the fix.
    - **Fix:** after the removal, step 3's macOS text adds "If you declined it here before, run `claude mcp
      reset-project-choices` first."; README's Every folder bullet says to run it here after the removal, so that
      Claude Code asks again.
  - Questioned by TST-1238 (2026-12-05).

- [x] **INS-66 · Another entry's URL path is printed, and may hold a key · follows INS-64, generation 2** · `install.py:346` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** `urlunsplit((parts.scheme, parts.netloc.rpartition('@')[2], parts.path, '', ''))` keeps the path, where
    some hosted MCP services put the key (`https://host/mcp/<key>/sse`).
  - **Scenario.** The user-scope entry named `substance-designer` is such a server: the every-folder answer prints its
    key, into the model's context too when an agent runs the installer.
  - **Fix.** Print the scheme and host only; the docstring and the `a URL with a key` case the same.
  - **Resolution: done**.

    - **Test:** `test_what_another_entry_runs[a URL with a key]`, its URL now
      `https://me:pw@example.com:8443/mcp/k3y/sse?api_key=k#f`, failed: the path was printed.
    - **Fix:** `_what_it_runs` prints the URL's scheme and host, with its port; its docstring says the rest of the URL,
      the env and the headers are never shown, and a command's arguments are shown as they are.
    - **Also covered:** a command's arguments may hold a key too (`--api-key K`); kept as they are, as the user chose
      that the note show the command the entry runs, and the case needs another server registered under this exact
      name (the lead, 2026-12-05).

- [x] **TST-1238 · README gives the `reset-project-choices` advice on Windows too · follows INS-65, generation 2** · `README.md:210-211` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** "If you declined `.mcp.json`'s server here before, run `claude mcp reset-project-choices` here after the
    removal, so that Claude Code asks again." applies to every user; the installer gives it only off Windows, and the
    same bullet tells a Windows user to decline `.mcp.json`'s server here, as it needs `sh`.
  - **Scenario.** A Windows user takes this server out of every folder, runs the reset as README says, and is asked
    again about an entry that fails without `sh`; the step they need, the printed `claude mcp add --scope local`, isn't
    in this bullet.
  - **Fix.** Limit the sentence to macOS; on Windows, register this folder with the command the installer prints.
  - **Resolution: done** (narrowed).

    - **Test:** none, README text (generation 2: the sentence narrowed).
    - **Fix:** "On macOS, if you declined `.mcp.json`'s server here before, run `claude mcp reset-project-choices` here
      after the removal, so that Claude Code asks again. On Windows, register this folder with the command the
      installer prints."

- [x] **INS-67 · The every-folder answer that registered nothing doesn't say ours is still in this folder** · `install.py:414-426` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** With ours registered locally here, an every-folder answer that registers nothing (`claude` missing or
    failing, another server's entry in every folder) prints its reason and "Done, but not registered in every folder";
    nothing says the server is still registered in this folder. The folder answer's mirror case says "It is still
    registered in every folder".
  - **Scenario.** A user registered here answers every folder without `claude` on PATH, and thinks the server is now
    registered nowhere.
  - **Fix.** When ours is in this folder, step 3 adds that it is still registered in this folder; the last line stays
    the user's option B.
  - **Resolution: done**.

    - **Test:** `test_every_folder_that_registers_nothing_says_ours_is_still_in_this_folder` (`claude` missing, the add
      failing, another server's entry in every folder), with ours here: all three failed before the fix, step 3
      ending after its reason.
    - **Fix:** `register_every_folder`'s two returns that register nothing add, when ours is here, "It is still
      registered in this folder: left there, as it isn't registered in every folder."; the last line stays option B.
    - **Also covered:** no other path of `register_every_folder` registers nothing; `folder_only` has the mirror line.

- [x] **INS-68 · The skill says the installer copies the plugin again · follows INS-54, generation 2** · `install.py:109-110` · confirmed · found 2026-12-05 by two reviewers (Opus)
  - **Defect.** "(it also copies the Designer plugin again and updates the server's packages)". Since the plugin step,
    the installer leaves an identical plugin alone ("Plugin unchanged").
  - **Scenario.** An agent tells the user the plugin will be copied again, and may suggest restarting Designer.
  - **Fix.** Narrow it: it also updates the Designer plugin if it changed, and the server's packages.
  - **Resolution: done** (narrowed).

    - **Test:** an assertion in `test_adds_the_skill_with_this_folders_paths`; it failed before the fix.
    - **Fix:** "(it also updates the Designer plugin if it changed, and the server's packages)".

- [x] **INS-69 · "[4/4] skill updated" when the skill's text is the same** · `install.py:672-678` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** `'updated' if ours_before else 'added'`: a re-run that writes the same text says "updated".
  - **Scenario.** Every re-run says the skill was updated, though nothing changed; step 1 says "Plugin unchanged" in the
    same case (the user's rule, `.claude/rules/docs.md`, Outcome lines say what happened).
  - **Fix.** Compare the file with `skill_text(...)`; say "unchanged" when they match.
  - **Resolution: done**.

    - **Test:** `test_a_rerun_says_a_skill_with_the_same_text_is_unchanged` (step 4's exact line, the file not written
      again) failed before the fix: "Claude Code skill updated".
    - **Fix:** `install_skill` returns 'added', 'updated' or 'unchanged', and writes nothing when the text is the same;
      step 4: "[4/4] Claude Code skill unchanged: PATH holds the same text already."
    - **Also covered:** no other step says "added", "updated", "Registered" or "Removed" when nothing changed.

- [x] **TST-1239 · ROADMAP item 5's test count is stale, and its result leaves out the Claude Code check** · `ROADMAP.md:170` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** "`tests/unit/test_install.py` (96 tests today)": 101 are collected (168 with `test_uninstall.py`'s 63 and
    `test_child_output.py`'s 4). The result doesn't name `tests/claude_code`'s check `unrelated`, step 3's test.
  - **Scenario.** A reader takes 96 for the installer's tests, and the item for one without a Claude Code check.
  - **Fix.** Drop the counts, which go stale with each case, and name the check `unrelated`.
  - **Resolution: done**.

    - **Test:** none, ROADMAP text.
    - **Fix:** the three test files named without counts, and the check `unrelated` named with what it sees.

- [x] **AGT-141 · The live-check skill says a change of a tool can't change the Claude Code suite's result** · `.claude/skills/live-check/SKILL.md:225-228` · confirmed · found 2026-12-05 by a reviewer (Opus)
  - **Defect.** "What can change its result: the gate's code …, the words an agent reads about the codes …, a new Claude
    Code and a new model. A change of a tool can't." The check `unrelated` sees whether a session calls the server's
    tools, which the server's instructions and the tools' descriptions can change.
  - **Scenario.** A later branch rewords tool descriptions; by this list the lead doesn't tell the user a run may be
    worth it, though `unrelated` is the check that would show the change.
  - **Fix.** Limit "A change of a tool can't" to the guide-gate checks, and say that for `unrelated` the server's
    instructions and the tools' descriptions can change the result.
  - **Resolution: done**.

    - **Test:** none, a skill's text.
    - **Fix:** "A change of a tool can't change the gate's checks. The check `unrelated` sees whether a session calls the
      server's tools at all, so the server's instructions and the tools' descriptions can change its result.", and the
      lead tells the user a run may be worth it when a branch changes the tools' descriptions too.
  - Questioned by TST-1243 (2026-12-06).

- [x] **AGT-144 · The hook's docstring says `stdout` keeps 30,000 characters, a figure measured under the default cap only** · `.claude/hooks/large_reads.py:76` · confirmed · found 2026-12-06 by a reviewer (Sonnet)
  - **Defect.** "`stdout` keeps only 30,000 characters of it" comes from the 2026-11-18 measurement, under the default
    cap of 30,000. The project has set `bashOutputMaxChars` to 10,000 since 2026-11-20. The test comment at
    `tests/unit/test_large_reads.py:729` repeats it.
  - **Scenario.** A maintainer reads 30,000 as what `stdout` holds today and sizes a change on it.
  - **Fix.** Drop the figure and say `stdout` keeps only part of the output, as the comment at line 346 does.
  - **Resolution: done**.

    - **Test:** none, a docstring and a comment.
    - **Fix:** the docstring and the saved-output test's comment say `stdout` keeps "only part of it". The dated
      2026-11-18 measurement ("`stdout` was cut to 30,000 characters") stays: its date gives its condition.

- [x] **TST-1240 · `run_hook`'s `more_env` parameter is left over from the removed refusal's tests** · `tests/unit/hook_calls.py:71-76` · confirmed · found 2026-12-06 by a reviewer (Sonnet)
  - **Defect.** Its only caller was the deleted
    `test_the_hook_finds_its_parser_when_python_puts_no_script_folder_on_its_path`. `git grep more_env` finds only
    the definition.
  - **Scenario.** A reader looks for the tests that need it and finds none.
  - **Fix.** Drop the parameter and its docstring clause. Authority: step 4's text, what existed only for the refusal
    goes.
  - **Resolution: done**.

    - **Test:** a removal: `test_large_reads.py` passed before (128) and after.
    - **Fix:** `run_hook`'s `more_env` and its docstring clause removed; `git grep more_env` finds only REVIEW.md.

- [x] **TST-1241 · No reading-call test pins `_comment`'s quote and backslash handling, which the docstring describes** · `tests/unit/test_large_reads.py:808-812` · confirmed · found 2026-12-06 by a reviewer (Sonnet)
  - **Defect.** In `grep -c '# type: ignore' conftest.py` and `grep -c \# conftest.py`, the `#` comes right after the
    quote or the backslash. `before` alone then starts no comment, so both pass with `_comment`'s quote and backslash
    branches deleted. No case has a blank before a `#` inside quotes or after an escaped blank.
  - **Scenario.** A change drops the quote tracking. A quoted `'a #b'` then cuts the line, which no longer counts as a
    read, and no test fails.
  - **Fix.** Add counted cases with a blank before the `#`: in single quotes, in double quotes, and after an escaped
    blank (`a\ #b`).
  - **Resolution: done**.

    - **Test:** counted rows `grep -c 'a #b' conftest.py`, `grep -c "a #b" conftest.py` and `grep -c "a\" #b"
      conftest.py`, and the other-call row `grep -c a\ #b conftest.py; rm x`. Each failed with its branch of `_comment`
      deleted in a scratch copy (the quote branch: the three counted rows; the escape in double quotes: the third; the
      backslash branch: the other-call row), while the two older AGT-6 rows passed on every copy.
    - **Fix:** the four rows. The escaped blank is an other-call row: cut at its `#`, the line leaves `grep -c a\ `,
      which still counts as a read, so only the `; rm x` after it shows the cut.
  - Questioned by TST-1244 (2026-12-06).

- [x] **AGT-145 · AGENTS.md still gives 8,000 characters as the only size that gets a Bash output a note · follows AGT-142, generation 2** · `AGENTS.md:143-144` · confirmed · found 2026-12-06 by a reviewer (Sonnet)
  - **Defect.** "They add a note to an output of 8,000 characters or more". Since AGT-142 and AGT-143, the hook also
    notes every output Claude Code saved to a file or cut, at any size (`bash_note`). The module docstring says so;
    AGENTS.md doesn't, and `test_the_docs_give_the_limits_the_hook_and_the_settings_apply` pins the old wording.
    AGT-142's **Also covered** named README.md and `docs/agent-workflow.md`, not this sentence.
  - **Scenario.** An agent reads AGENTS.md and expects no note for an output under 8,000 characters. The 6,001-character
    `é` output gets one.
  - **Fix.** Add that a saved or cut output gets the note too, and pin the words in the docs test. Generation 2:
    the sentence widened to what the code does, no new check.
  - **Resolution: done**.

    - **Test:** `test_the_docs_give_the_limits_the_hook_and_the_settings_apply` pins "any output Claude Code saved to a
      file or cut" in the module docstring and AGENTS.md; it failed on AGENTS.md before the edit.
    - **Fix:** AGENTS.md: "They add a note to an output of 8,000 characters or more, to any output Claude Code saved to
      a file or cut, and to the lead's 8th reading call of a turn, and each 8th after it."
    - **Also covered:** `docs/agent-workflow.md` ("a note to a large output") and README.md ("a large Bash output")
      stay true.

- [x] **AGT-146 · AGENTS.md gives the cap on a successful output as exactly 10,000 bytes, measured only between 9,001 and 12,001 · follows AGT-142, generation 2** · `AGENTS.md:147` · confirmed · found 2026-12-06 by a reviewer (Sonnet)
  - **Defect.** "caps a successful command's output at 10,000 bytes (`bashOutputMaxChars`)". The 2026-12-06
    measurements show the cap counts bytes, with the threshold between 9,001 and 12,001 bytes; the module docstring
    says "about 10,000 bytes" and that the exact threshold wasn't measured. The docs test pins "10,000 bytes".
  - **Scenario.** A reader takes 10,000 as measured, where only the unit was.
  - **Fix.** "about 10,000 bytes" in AGENTS.md and its docs test, as the docstring says. Generation 2: the claim
    narrowed, no new probe.
  - **Resolution: done**.

    - **Test:** the same docs test pins "caps a successful command's output at about 10,000 bytes" in AGENTS.md; it
      failed before the edit.
    - **Fix:** "about 10,000 bytes" in AGENTS.md, as the docstring says. The cut test's old `'x' * 10_028` became
      `'x' * FAILURE_CUT`, with a comment on the 2026-12-06 measurement.
    - **Also covered:** "the first 10,000 bytes" of a failing output stays exact: four probes measured exactly 10,000.

- [x] **INS-70 · The installer's step 2 prints one line for a venv made now and one kept, and step 1 removes an earlier run's leftover copies silently** · `install.py:504-512, 670-672` · confirmed · found 2026-12-06 by a reviewer (Opus)
  - **Defect.** Step 2 tells three cases apart (no venv, made now; a usable one, kept; an unusable one, made again),
    and only the third changes its line: "[2/4] MCP server environment ready (…)" for the first two. `install_plugin`
    deletes a `.new` or `.old` copy left by an earlier run without a word, and step 1 may then say "Plugin unchanged".
  - **Scenario.** A fresh clone gets the same line as a re-run that kept its venv. On Windows, a run prints "could not
    remove …sd_claude_bridge_kve.old … delete it by hand"; the next run deletes it silently, and the user looks for a
    folder that is gone.
  - **Fix.** "created" when no venv was there, "ready" when it was kept; one line when a leftover copy is removed.
    Authority: `.claude/rules/docs.md`, Outcome lines say what happened, and the user's instruction of 2026-12-05 for
    every outcome line of `install.py` and `uninstall.py`.
  - **Resolution: done**.

    - **Test:** `test_step_2_says_it_created_the_venv_where_none_was` failed (the line said "ready"), and
      `test_says_so_when_it_removes_a_copy_an_earlier_run_left[.new]` and `[.old]` failed (no "Removed …" line);
      `test_rerun_remakes_a_venv_only_when_a_python_older_than_3_12_made_it` now asserts "ready" for a venv kept or
      made again.
    - **Cause:** step 2 changed its wording only for a venv made again; `install_plugin` deleted leftover copies
      without a print.
    - **Fix:** "created" when no venv was there, else "ready"; "Removed <path>, a copy of the plugin that an earlier
      run left.", before the `[1/4]` line.
    - **Also covered:** `uninstall.py` already gives each leftover copy its own "Removed …" item; the installer's other
      outcomes already have a line per case.

- [x] **INS-71 · The install rule says only the installer runs `claude mcp add --scope user`, which README has the user run** · `.claude/rules/install.md:13` · confirmed · found 2026-12-06 by a reviewer (Opus)
  - **Defect.** "Every folder is `claude mcp add --scope user`, which only the installer runs". README's Configuration
    has the user run it with `-e`, and step 3 prints it for the user to run when `claude` is missing or fails.
  - **Scenario.** An agent editing `install.py` takes the rule literally and drops README's command or the printed
    fallback.
  - **Fix.** Say the installer runs it and the skill never has an agent run it, which TST-1224 and INS-54 guard.
  - **Resolution: done**.

    - **Test:** none, a rule's sentence.
    - **Fix:** "Every folder is `claude mcp add --scope user`. The installer runs it (`register_every_folder`) on that
      answer or `--scope every-folder`. The skill never gives that command to an agent." TST-1224's test guards the
      last sentence.

- [x] **INS-72 · AGENTS.md says a fresh clone's server shows up after a `/mcp` reconnect; the installer's skill says a new server loads only when a session starts** · `AGENTS.md:162-164` · confirmed · found 2026-12-06 by a reviewer (Opus)
  - **Defect.** "run `python3 install.py` … first: it registers the server … Then the user starts a new session or
    reconnects `/mcp`." Since step 2b a fresh clone has no registration until the installer runs, and the skill text
    `install.py` writes says "New MCP servers load when a session starts". Whether `/mcp` picks up a server added
    during the session isn't measured. README.md (around line 535) says the same as AGENTS.md.
  - **Scenario.** After a fresh clone and the installer, the user reconnects `/mcp` and finds no server.
  - **Fix.** A new session after a fresh clone; a `/mcp` reconnect only for a venv made again, where the server was
    registered already. AGENTS.md and README.md alike.
  - **Resolution: done**.

    - **Test:** none reads the sentence; AGENTS.md's budget test passes (14,996 of 15,000 bytes).
    - **Fix:** AGENTS.md: "Then the user starts a new session, or reconnects `/mcp` for a server registered already."
      README's Troubleshooting row: "Then start a new session. If the server was registered before the installer ran
      (a deleted venv), reconnecting it in `/mcp` is enough."
    - **Also covered:** README's reconnect after updating this folder, and AGENTS.md's for a bridge that never
      answers, are both for a server registered already.

- [x] **TST-1242 · The check `unrelated` passes when the server never connected, and its skip says the model didn't make its calls** · `tests/claude_code/checks.py:177-184` · confirmed · found 2026-12-06 by a reviewer (Opus)
  - **Defect.** Nothing in `converse` or `_Session` reads whether the `designer` server connected: `_unrelated` sees no
    call to the server and passes. Its one skip, "no transcript of the session was read", prints as "the model did not
    make its calls", though the check asks for no call.
  - **Scenario.** A branch breaks the server's start. `tests/claude_code --only unrelated` prints PASS, "1 agents, 0
    calls let through, 0 refused", the line of a real pass.
  - **Fix.** Read from the session's stream whether the server connected (Claude Code's `system` `init` event lists
    the MCP servers with a status, to be confirmed from its docs or a recorded stream); without it, the check doesn't
    pass and says the server wasn't connected; the other skip says what was missing. Unit tests with recorded events;
    a run of the suite only on the user's word.
  - **Resolution: done**.

    - **Test:** `test_unrelated_passes_only_when_the_transcript_shows_that_the_server_reached_the_session`, five rows
      (no transcript, no sign, another server's signs, its tools, its instructions): the "no sign" rows recorded PASS
      before the fix, and the no-transcript row skipped as "the model did not make its calls".
    - **Cause:** `_unrelated` took no call as a pass, and nothing read whether the server reached the session.
    - **Fix:** the lead's choice, after the developer found that Claude Code's `init` event can list a server as
      `pending` (a reported issue, unmeasured here), which would have skipped every check: only `unrelated` changed.
      It passes only when the session's transcript shows the server reached it, a `deferred_tools_delta` attachment
      naming `mcp__designer__` tools or an `mcp_instructions_delta` naming `designer` (both in the kept run of
      2026-12-05, Claude Code 2.1.337; Claude Code's own format, undocumented, as `transcripts.py` says). Otherwise it
      skips with "the check could not be judged: the session's transcript shows no sign that the server connected".
      The suite's summary label reads "skipped:"; README and the live-check skill say what a skip is.
    - **Live:** `tests/claude_code --only unrelated`, on the user's word (2026-12-06, Claude Code 2.1.337, Sonnet):
      "PASS unrelated … 1 agents, 0 calls let through, 0 refused", 0.03 US dollars.

- [x] **TST-1243 · The Claude Code suite's docstring still leaves out what can change `unrelated`'s result · follows AGT-141, generation 2** · `tests/claude_code/__main__.py:9-10` · confirmed · found 2026-12-06 by a reviewer (Opus)
  - **Defect.** "what it tests changes with the gate, the words that agents read about the codes, Claude Code and the
    model". AGT-141 added to the live-check skill that the server's instructions and the tools' descriptions can change
    `unrelated`'s result; this list wasn't.
  - **Scenario.** A maintainer changes the tools' descriptions, reads this docstring, and sees no reason to run the
    suite.
  - **Fix.** A pointer to the live-check skill's list instead of a copy (generation 2: the sentence narrowed).
  - **Resolution: done** (generation 2, the sentence narrowed).

    - **Test:** none.
    - **Fix:** the docstring points to the live-check skill's "What can change its result" instead of its own list.

- [x] **TST-1244 · The reading-call tests lost the splitter cases only the removed refusal's tests had · follows TST-1241, generation 2** · `tests/unit/test_large_reads.py:794-847` · confirmed · found 2026-12-06 by a reviewer (Opus)
  - **Defect.** The deleted refusal tests held `'cat big.py;# a comment'` (a `#` after an operator), `'; cat big.py'`
    and `'cat big.py ;; cat big.py'` (an empty command) and `'cat big.py\r'` (a lone CR). No reading-call row covers
    those branches of `_comment` and `_commands` now. The docstring's "It reads a quoted operator alone, such as
    `'|'`, as the operator" has no test.
  - **Scenario.** A change drops one of those branches; `ls tests;# ; rm -r tests` stops counting, or `; ls` and
    `ls\rrm x` count, and no test fails. The effect is a research note one call early or late.
  - **Fix.** Rows: `ls tests;# ; rm -r tests` counted; `; ls`, `ls ;; ls` and `ls\rrm x` not; a row for the quoted
    operator, or the sentence dropped.
  - **Resolution: done**.

    - **Test:** rows `ls tests;# ; rm -r tests` counted; `ls\rrm x`, `; ls`, `ls ;; ls` and `grep -c '|' conftest.py`
      not. Each failed on a scratch copy of the hook with its branch removed (`OPERATORS` dropped from the `#` test;
      the empty-command check; the other-operator branch; the `\r` check; a quoted operator read as a word), and all 42
      rows pass on the real hook.
    - **Fix:** the rows; the docstring's quoted-operator sentence keeps its row.

- [x] **AGT-147 · The note's line count ends a line at a lone CR and other separators, where Read and `wc -l` end one only at LF** · `.claude/hooks/large_reads.py:390` · confirmed · found 2026-12-06 by a reviewer (Opus)
  - **Defect.** `lines = sum(len(output.splitlines()) for output in outputs)`. `str.splitlines()` also splits at a
    lone CR, VT, FF, `\x1c` to `\x1e`, NEL, U+2028 and U+2029. Since AGT-142 the note sizes saved files too, read with
    `newline=''`, so a progress meter's `\r` updates count as lines. The module docstring says Read ends a line only at
    LF.
  - **Scenario.** A saved output of 100 lines with `\r` progress updates gets "was N characters and 600 lines"; Read on
    the saved file shows 100.
  - **Fix.** Count LF line ends, plus one for a last line without one.
  - **Resolution: done**.

    - **Test:** `test_a_notes_lines_end_at_lf_alone_as_reads_lines_do` failed with "was 2,400 characters and 600
      lines" for a saved file of 100 lines with CR progress updates; it also checks VT, FF, `\x1c` to `\x1e`, NEL,
      U+2028 and U+2029 in stdout and in a failed output.
    - **Fix:** the count is LF line ends, plus one for a last line without one. Checked live in the lead's session: 100
      lines of five CR updates each got "was 11,300 characters and 100 lines".
    - **Also covered:** the module's other line counts split at LF or map CR on purpose for PyCharm.

- [x] **INS-73 · The install rule and `register_every_folder`'s docstring say the every-folder answer always lists the other folders' entries; it lists them only once ours is in every folder** · `.claude/rules/install.md:18-19` · confirmed · found 2026-12-06 by a reviewer (Opus)
  - **Defect.** The rule: "The every-folder answer leaves other folders' local entries of ours as they are, and lists
    them in step 3." The docstring (`install.py:428-429`): "Returns what step 3 says, the other folders' entries of ours
    included". `register_every_folder` lists them only on the path where ours is in every folder; when `claude` is
    missing or fails, or another server holds the name in every folder, it lists nothing, as
    `test_other_folders_are_listed_only_beside_every_folders_entry` asserts and README.md says.
  - **Scenario.** An agent runs `--scope every-folder` without `claude` on the PATH and expects the list in step 3.
  - **Fix.** Both sentences say "once ours is in every folder", as README.md does.
  - **Resolution: done**.

    - **Test:** none new; `test_other_folders_are_listed_only_beside_every_folders_entry` pins the behaviour (nothing
      listed when another server holds the name in every folder, nor on the folder answer).
    - **Fix:** the rule: "The every-folder answer leaves other folders' local entries of ours as they are. Once ours is
      in every folder, step 3 lists them." `register_every_folder`'s docstring: "Once ours is in every folder, that
      includes the other folders' entries of ours".
    - **Also covered:** `_other_folders`' docstring had the same claim, narrowed; ROADMAP item 5's result names the
      list, with the condition; README.md already said it.
