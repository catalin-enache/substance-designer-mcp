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

**Last used:** PLG-45, SRV-364, HLP-395, INS-94, TST-1369, AGT-158.

A new finding takes the next number for its area, and whoever writes it updates this line in the same edit. Only a
new finding raises it, and a cleanup leaves it as it is. Nothing lowers a committed number; dropping a finding before
committing it undoes its change.

**Findings no longer here.** Only the user starts a cleanup of this file (the `cleanup-review` skill). An ID
cited elsewhere but missing here was usually removed by one, which isn't a dangling reference.
`mcp_server/venv/bin/python scripts/review_lookup.py HLP-56` prints the whole entry, from this file or its git history, from any folder
of the repo. If it can't, it says why: the ID never existed, a squash lost it, or the clone is shallow.

## Status

| Severity | Open | Resolved |
|---|---|---|
| High | 0 | 0 |
| Medium-high | 0 | 0 |
| Medium | 0 | 0 |
| Low-medium | 0 | 0 |
| Low | 0 | 6 |
| **Total** | **0** | **6** |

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
| 2026-12-14, item 141 applied to ROADMAP.md (step 3) | Opus (developer) | 1 | 0 | 0 | 191,963 | 10 min |
| 2026-12-14, the checked rows of Next moved (step 3) | Opus (developer) | 1 | 0 | 0 | 4,223 | 1 min |
| 2026-12-14, the first review (step 3) | Sonnet | 1 | 5 [5 Low] | 5 [5 Low] | 164,343 | 9 min |
| 2026-12-14, the first review's fixes (step 3) | Opus (developer) | 1 | 0 | 0 | 30,006 | 3 min |
| 2026-12-14, the second review (the entire branch) | Opus | 1 | 1 [1 Low] | 1 [1 Low] | 192,602 | 10 min |
| 2026-12-14, the second review's fix (the entire branch) | Opus (developer) | 1 | 0 | 0 | 10,070 | 1 min |
| **Total** | | **6** | **6 [6 Low]** | **6 [6 Low]** | **593,207** | **34 min** |

## Review log

### 2026-12-14: step 3, item 141 applied to ROADMAP.md

- **Scope:** `git diff 88ec242 a815211 -- . ':(exclude)PLAN.md'`. The branch's earlier commits changed only PLAN.md.
- **How:** one reviewer (Sonnet), given the text the user approved, quoted whole in a scratch file. No tests run. The
  lead settled the five suspicions by reading the lines each quotes. The reviewer's two points that reading couldn't
  settle hold:
  - row 72's SQLite 3.53.1 and FTS5: the lead measured them on 2026-12-14 with `mcp_server/venv/bin/python`, which
    made an FTS5 table;
  - row 14's missing live check of `search_nodes` with a function graph open: an analyst's reading of the checks
    found none either.

  The reviewer wrote three scratch files outside the repository (copies of ROADMAP.md at both commits, and an empty
  script), against its read-only rule. Nothing in the repository changed.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** TST-1364 to TST-1368, 5 Low.
- **Suggested order:** as numbered. All five are text in ROADMAP.md.
- **Checked and found fine:**
  - every changed row does what the approved text says for it, and the other 99 rows are byte-identical;
  - the set of item numbers is the same before and after, with no duplicate;
  - each table row keeps its header's cell count;
  - the moved rows are unchanged, in their old relative order, and the open rows keep theirs;
  - the code references in rows 22, 44, 18, 139, 118, 72, 14, 39 and 86 hold at a815211;
  - no open row, and no text above the tables, cites a number merged away or dropped;
  - REVIEW.md's rows add up.

  Noticed outside the scope, not reported: ROADMAP.md:17's "from 43 tools to 35" is history, correct as written.
  Some rows pin their line numbers "at 88ec242" and others don't, which is style.


### 2026-12-14: the entire branch against main

- **Scope:** `git diff main...0e8f8cc -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`, which changes only ROADMAP.md.
- **How:** one reviewer (Opus), given the text the user approved, quoted whole in a scratch file. No tests run. The
  lead settled its one suspicion by reading: bc2dda8 (2026-11-07) gave each Designer its own temp folder before the
  crashes row 59 records, and row 59's own Why says five of five runs passed once each worker's server had its own
  (`tests/test_all_tools/workers.py:155-164`).
- **Not verified:** none.
- **Resolutions assessed:** TST-1364 to TST-1368 hold.
- **Findings:** TST-1369, 1 Low.
- **Unspecified:** the order, within the done rows of Next, of rows checked together, or checked earlier but never
  moved. ROADMAP.md says only "An item checked moves to the end of the done ones". The branch keeps their old relative
  order.
- **Checked and found fine:**
  - each item does what the approved text says, and each dropped or closed row differs from main only by its title's
    note;
  - the merges lose nothing still open, 107's into 90 included;
  - every `file:line` and fact in the changed rows holds, the reasons in the titles of 11, 114, 66, 70 and 28
    included;
  - the structure: the same item numbers, cell counts unchanged, the order of the open rows and of the moved ones kept;
  - every statement of item 141's Done note;
  - `tests/unit/doc_pointers.py` reads the new GUIDE.md pointers as prose.

  Not reported: row 22's "GUIDE.md's lines 191-199" is an approximate pointer to the Graph size bullet, which runs to
  line 200, and misleads no one.

---

## High

## Medium-high

## Medium

## Low-medium

## Low

- [x] **TST-1364 · Three cites in checked rows that the approved text named for update were left** · `ROADMAP.md:96`, `:106`, `:116` · confirmed · found 2026-12-14 by a reviewer (Sonnet)
  - **Defect.** The text the user approved says the cites inside ROADMAP.md "are updated either way: those of a number
    merged away (rows 22, 101, 131 and 139, and the section intro at line 80), and those of 33 if it is dropped (line
    20 and row 47)". Row 101 still says "(item 107)", row 131 "Windows isn't measured (items 90, 107)", and row 47
    "what item 33 can check". The lead's brief left checked rows as written, by ROADMAP.md's intro: "A checked item's
    figures (sizes, counts, times) ... aren't updated after". That sentence is about figures, not cites.
  - **Scenario.** A reader of row 47 takes item 33 for a tool still planned. Rows 101 and 131 send the reader through
    row 107's pointer.
  - **Fix.** Rows 101 and 131 name item 90. Row 47's cite says that item 33 was dropped.
  - **Resolution: done**.

    - **Test:** a scan of the checked rows for an "item N" cite of a number merged away or dropped found rows 47
      ("what item 33 can check"), 69 (cites 70), 101 ("(item 107)") and 131 ("(items 90, 107)") before the fix, and
      only 69 and the reworded 47 after.
    - **Cause:** the lead's brief left every checked row as written, though the approved text named rows 47, 101 and
      131 for update.
    - **Fix:** row 47 says "what item 33, dropped on 2026-12-14, would have checked"; rows 101 and 131 cite item 90.
      Nothing else in those rows changed.
    - **Also covered:** the same scan over every checked row finds only row 69, whose cite of 70 stays (70 is closed
      until it recurs). Row 138 cites 139, which stays open.

- [x] **TST-1365 · The merge of 107 into 90 lost 107's note on item 131's file route** · `ROADMAP.md:245` · confirmed · found 2026-12-14 by a reviewer (Sonnet)
  - **Defect.** Row 107 ended, on main: "Note (2026-11-24): item 131's file route opens no window; not measured on
    Windows." No row says "opens no window" now: `grep -c` counts 1 at 88ec242 and 0 at a815211. Row 90 keeps a
    different note, "item 131's file route needs no drags".
  - **Scenario.** Whoever measures row 90's window states on Windows doesn't learn that the file route opens no window
    on macOS, and that this is unmeasured on Windows. That bears on whether a window must be hidden at all.
  - **Fix.** Add the note to row 90's off-screen part.
  - **Resolution: done**.

    - **Test:** `grep -c 'opens no window' ROADMAP.md` counted 0 before the fix and 1 after.
    - **Cause:** the merge treated 107's Note as context, not as something to carry.
    - **Fix:** row 90's off-screen part carries 107's Note whole.
    - **Also covered:** the developer compared each row merged away, at 88ec242, with the row that took it: every code
      span, date, ID, quoted string and Note. It also found 107's macOS facts missing (a hidden window put on screen,
      transparent and click-through, through `shot3d.py` and `mac_window.py`, and item 101's AppKit wake), now in row
      90. Every other token it listed has a fuller form in the row that took it.

- [x] **TST-1366 · Row 39 cites `stand_in.py` for the tools the session allows** · `ROADMAP.md:178` · confirmed · found 2026-12-14 by a reviewer (Sonnet)
  - **Defect.** Row 39 says the session "allows three of its tools (`stand_in.py`)". The list is
    `TOOLS = ('get_guide', 'read_designer_log', 'describe_graph', RAW_CODE)`, at `tests/claude_code/session.py:31`:
    four tools, three of them Designer tools beside `get_guide`.
  - **Scenario.** A reader looking for the allowed tools opens the wrong file, and counts three where there are four.
  - **Fix.** Cite `session.py`, and say "three Designer tools beside `get_guide`".
  - **Resolution: done**.

    - **Test:** "allows three of its tools (`stand_in.py`)" counted 1 before the fix and 0 after.
    - **Cause:** the cite was put on `stand_in.py` from `session.py`'s docstring.
    - **Fix:** row 39 says the session runs a stand-in (`stand_in.py`) and allows three Designer tools beside
      `get_guide` (`TOOLS`, `session.py`).

- [x] **TST-1367 · Row 18 cites `__main__.py:311` for the skipped quit checks** · `ROADMAP.md:237` · confirmed · found 2026-12-14 by a reviewer (Sonnet)
  - **Defect.** Row 18 says the run on Windows "runs without the unit suite and skips the checks that quit Designer",
    citing `tests/test_all_tools/__main__.py:311` among others. Line 311 is the `--only` refusal off macOS. The skip is
    at `:226` (`skip('quit_designer', ...)`), and the one run, without the unit suite, is `one_run()` at `:317`.
  - **Scenario.** A reader checking the claim finds a line about `--only`.
  - **Fix.** Cite `:226` and `:317` in place of `:311`.
  - **Resolution: done**.

    - **Test:** `grep -c '__main__.py:311'` counted 1 before the fix and 0 after.
    - **Cause:** one group of cites backed three claims, and `:311`, the `--only` refusal, backed none of them.
    - **Fix:** each cite sits beside its claim: one run without the unit suite, `workers.py:127` and `__main__.py:317`;
      no Designer counted as an agent's, `lifecycle.py:633`; the quit checks skipped, `__main__.py:226`.
    - **Also covered:** every `file:line` the change wrote in ROADMAP.md was checked against the code at HEAD, and all
      hold.

- [x] **TST-1368 · Item 141's Done note leaves out changes the step made** · `ROADMAP.md:144` · confirmed · found 2026-12-14 by a reviewer (Sonnet)
  - **Defect.** The note doesn't say:
    - that the rows taking a merge were re-estimated: 44 S to M, 139 S to M, 118 M to L, 87 S to L, 90 S to S–L;
    - that some of them got wider titles;
    - that 44's first claim was narrowed to the one decision `describe_node` and `_resolve_definition` share;
    - that the checked rows of Next moved to the end of its done rows, 60, 115, 5 and 113 among them, though they were
      checked before this branch.
  - **Scenario.** A reader of the Done note, or of the history through it, doesn't learn of the moves or the new
    estimates.
  - **Fix.** One or two sentences in the Done note naming them.
  - **Resolution: done**.

    - **Test:** a grep of row 141 for "estimat" or "moved" counted 0 before the fix.
    - **Cause:** the note was written before the rows moved, and listed only the decisions.
    - **Fix:** the Done note names the re-estimated efforts, the wider titles of 22, 44, 87, 90 and 118 and 14's
      narrower one, 44's narrowed claim, and the checked rows of Next moved, 60, 115, 5 and 113 included. It also
      names rows 47, 101 and 131 as updated (TST-1364), in place of "checked rows keep theirs".

- [x] **TST-1369 · Row 59's title gives the wrong change as the reason nothing recurred** · `ROADMAP.md:151` · confirmed · found 2026-12-14 by a reviewer (Opus)
  - **Defect.** Row 59's title says "nothing recurred since each agent's Designer got its own TMPDIR". Each Designer
    had its own temp folder from bc2dda8 (2026-11-07), before the crashes the row records. The row's own Why says the
    workers' MCP servers shared one temp folder, and that five of five runs passed with a temp folder per worker
    (2026-11-10): `worker_env`, `tests/test_all_tools/workers.py:155-164`.
  - **Scenario.** Someone deciding whether to reopen item 59 concludes that the Designer's own temp folder removed the
    cause for every setup. The change that worked is in the self-test only, and a user running several servers still
    shares one folder.
  - **Fix.** Name the change that worked, such as "nothing recurred since each worker's server got its own TMPDIR
    (2026-11-10)".
  - **Resolution: done**.

    - **Test:** `grep -c "each agent's Designer got its own TMPDIR" ROADMAP.md` counted 1 before the fix and 0 after.
    - **Cause:** the developer put the reason in its own words instead of taking it from row 59's Why.
    - **Fix:** row 59's title says "nothing recurred since each worker's server got its own TMPDIR, 2026-11-10".
    - **Also covered:** the developer checked the other twelve reasons it wrote in the titles of dropped and closed
      rows against their rows' Why and the code. One more slipped the same way: row 28's "each kind and error path has
      a live check" was untrue for an empty graph, which its row lists among the error paths and whose fit is skipped
      with no check (`designer_helpers/editor.py:294-295`). Its title now excepts the empty graph, "which has nothing
      to fit". The other eleven hold.
