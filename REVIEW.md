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

**Last used:** PLG-45, SRV-288, HLP-354, INS-51, TST-1111, AGT-138.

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
| Low-medium | 0 | 0 |
| Low | 0 | 26 |
| **Total** | **0** | **26** |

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
| 2026-11-29, Step 1 | Opus (developer) | 1 | 2 [2 Low] | 2 [2 Low] | 467,727 | 35 min |
| 2026-11-29, Step 1 | Sonnet | 1 | 3 [3 Low] | 3 [3 Low] | 218,762 | 10 min |
| 2026-11-29, Step 1's fixes | Opus (developer) | 1 | 0 | 0 | 579,988 | 21 min |
| 2026-11-29, Step 2 | Opus (developer) | 1 | 0 | 0 | 485,139 | 36 min |
| 2026-11-29, Step 2 | Sonnet | 3 | 9 [9 Low] | 9 [9 Low] | 595,375 | 8 min |
| 2026-11-29, Step 2's first fixes | Opus (developer) | 1 | 0 | 0 | 589,335 | 20 min |
| 2026-11-29, Step 2's first fixes | Sonnet | 2 | 3 [3 Low] | 3 [3 Low] | 332,594 | 7 min |
| 2026-11-29, Step 2's second fixes | Opus (developer) | 1 | 0 | 0 | 665,158 | 18 min |
| 2026-11-30, the whole branch | Opus | 3 | 4 [4 Low] | 4 [4 Low] | 717,077 | 13 min |
| 2026-11-30, the whole branch's fixes | Opus (developer) | 1 | 0 | 0 | 720,358 | 19 min |
| 2026-11-30, Step 3 and TST-1107 | Opus (developer) | 1 | 0 | 0 | 411,995 | 33 min |
| 2026-11-30, Step 3 | Sonnet | 2 | 2 [2 Low] | 2 [2 Low] | 386,083 | 8 min |
| 2026-11-30, Step 3's fixes | Opus (developer) | 1 | 0 | 0 | 423,815 | 3 min |
| 2026-11-30, the whole branch after Step 3 | Opus | 3 | 3 [3 Low] | 3 [3 Low] | 679,437 | 13 min |
| 2026-11-30, the last fixes | Opus (developer) | 1 | 0 | 0 | 440,706 | 4 min |
| **Total** | | 23 | 26 [26 Low] | 26 [26 Low] | 7,713,549 | 248 min |

## Review log

### 2026-11-30: the whole branch after Step 3, an Opus round

- **Scope:** `git diff main...HEAD -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'` at 45f28bd (19 files, +1135 -152).
- **How:** three Opus reviewers, without PyCharm's tools: the production code, the unit tests, and the live checks
  with the docs. Each had Steps 1 and 2 as approved and the user's four later decisions, word for word. No tests run,
  no probe. The lead read the lines each suspicion quotes.
- **Not verified:** none.
- **Resolutions assessed:** all 23 hold. TST-1105 questioned by HLP-353, TST-1109 by TST-1111 (generation 2 each).
- **Findings:** 3 Low: HLP-353, HLP-354, TST-1111, all docstrings and comments, none in the code. Only a few Low: the
  reviews converged once the developer fixes them. The longest chains still growing: TST-1105 and TST-1109,
  generation 2.
- **Not raised:** `screenshot_designer`'s `options` held as a plain dict, not a TypedDict (a pattern from before the
  branch, hiding no defect); `_aov_entry` reading an empty menu twice (no effect); `mesh=` shown already with an
  `aov=` refused at the step, said as "already set" with no put-back line (a menu empty at the check: rare); the
  "put-back's load" case of the none-checked test passing for code that picks nothing (it pins the docstring's
  sentence); ROADMAP item 83, checked, listing the STALE set-ups without the AOV (history); `renders.py`'s docstring
  not naming `BEAUTY` (incomplete, not wrong); `AOV_ALONE`'s `_aov_entry(...).trigger()` on a possible None (it fails
  loudly).
- **Unspecified:** none.
- **Checked and found fine:** Step 3 against the user's decision, `touched` and `picked` through every put-back path,
  an option shown already taking the AOV-only path; each new or changed unit test failing without its code, and the
  fake against `facts/aov_menu.py`; each live check failing without its code (`LOADS=1` without Step 3), and its
  clean-up on failure; the facts' order in their category; every doc's claim but the three findings'; the waits; the
  types.

### 2026-11-30: Step 3 (an AOV-only shot puts the AOV back with no load) and TST-1107, a Sonnet round

- **Scope:** `git diff e3b4319 93236fa -- . ':(exclude)PLAN.md'` (9 files with REVIEW.md).
- **How:** two Sonnet reviewers, without PyCharm's tools: the production code with the unit tests, and the live checks
  with the docs. Each had the user's two decisions of 2026-11-30 word for word, and Step 2's Put back text they
  replace. No tests run, no probe. The lead read the lines each suspicion quotes.
- **Not verified:** none.
- **Resolutions assessed:** TST-1105 and TST-1107 hold; TST-1105 questioned by TST-1110 (generation 2).
- **Findings:** 2 Low: TST-1109, TST-1110. Only a few Low: Step 3's reviews are done once the developer fixes them.
  The longest chain still growing: TST-1105, generation 2.
- **Not raised:** `_aov_back` returning True, the put-back saying "put back as it was", when the menu lists no entry
  named the user's AOV at the put-back (nothing between the step's pick and the put-back empties the menu: only a
  renderer switch does, and the shot makes none); no unit test pairing `aov=` with an option shown already, which takes
  the AOV-only path (each half is tested); the new live check's result naming "one pick", which it doesn't count (the
  unit test pins one pick, and the check counts loads); `FILL_LIMIT`'s comment opening on "s at most" (the
  `IMPORT_LIMIT` style). This log's 2026-11-30 entry names
  `test_an_aov_menu_checking_none_is_left_on_beauty_by_the_put_backs_load`, which Step 3 renamed
  `test_an_aov_menu_checking_none_is_left_on_beauty_by_the_put_back`.
- **Checked and found fine:** each put-back path (the AOV alone, with another option, shown already, an error after
  the pick, the abort, the look failing, the user's AOV as none, Designer hidden or minimized); the new live check
  failing without the change (`LOADS=1`) and its clean-up through `beauty_again`; the STALE check's AOV case;
  `FILL_LIMIT` as a safety net under `waits.md`; README's safety paragraph, ROADMAP item 81's row and the Put back rule,
  and the module docstrings; the types.

### 2026-11-30: the whole branch (item 81), an Opus round

- **Scope:** `git diff main...HEAD -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'` at 6c870b8 (19 files, +994 -124).
- **How:** three Opus reviewers, without PyCharm's tools: the production code, the unit tests, and the live checks
  with the docs. Each had Steps 1 and 2 as the user approved them, with the user's later decisions quoted (the OpenGL
  refusal, TST-1100's half dropped). No tests run, no probe. The lead read the lines each suspicion quotes; TST-1105
  was found by two reviewers.
- **Not verified:** none.
- **Resolutions assessed:** all 17 hold. TST-1092 questioned by TST-1106 (generation 2). A note under TST-1101: the
  test its resolution names was split by TST-1104's fix.
- **Findings:** 4 Low: TST-1105 to TST-1108, none in the production code. Only a few Low: the reviews look converged
  once the developer fixes them. The longest chain still growing: TST-1092, generation 2.
- **Not raised:** `test_selftest_state_file.py`'s docstring, whose list of the IDs its tests cite leaves out TST-1090
  and TST-1091 (nothing depends on it); TST-1104's test passing with `beauty_again` run before the shots (a
  generation-3, tests-only follow-up; DECISIONS.md, Low-value findings); no live check telling an `aov`-only refusal
  before any change from one at the step (no step is said either way, the backup goes back byte for byte, and unit
  tests guard the order); `in_designer`'s FAIL line not naming its check (the next PASS line points to it); from
  before the branch, a moved mesh file left unimported by a put-back's load, which an AOV-only shot can now reach, and
  `_aov_menu`'s `AttributeError` on a button with neither a menu nor a default action (no Designer measured has one).
- **Unspecified:**
  - no agent doc says an AOV-only shot ends with the base's load: a mesh file imported again, or a graph's outputs
    relinked through the Explorer (the approved plan accepted the cost);
  - after a switch from OpenGL back to the Rasterizer, the menu lists its 8 entries with none checked
    (`aov_menu.py:36-37`). The user's AOV then reads as None, the put-back's load leaves Beauty checked, and no doc or
    test says what "the user's AOV comes back" means then.
- **The user's answers (2026-11-30):** the first becomes Step 3 of the plan: an AOV-only shot puts the AOV back with
  a menu pick and no load ("Menu pick, no reload"). The second gets one sentence in `scene3d.py`'s docstring ("One
  sentence in docs"), now there with its unit test,
  `test_an_aov_menu_checking_none_is_left_on_beauty_by_the_put_backs_load`.
- **Checked and found fine:** the arguments' order through `views.py`, `shoot_3d` and `_3d_set_up`; `aov=''` as not
  given; each path of the step (alone, with loads, `graph=`, the relink, shown already, unknown before and at the step,
  OpenGL, no button, an empty menu, an error after the pick, an abort); `users_aov` read once the view has drawn;
  `_aov_entries`' effect on the older readers; the pick's wait; the editor check, `SHOWN_ALREADY` and the STALE case
  each failing without their code; the four facts' picks and clean-up; the docs but TST-1105's sentences.

### 2026-11-29: Step 2's first fixes, a Sonnet round

- **Scope:** `git diff eba6ee9 913a884 -- . ':(exclude)PLAN.md'` (7 files).
- **How:** two Sonnet reviewers, without PyCharm's tools: the production code with the unit tests, and the live checks
  with the docs. No tests run, no probe. The lead read the lines each suspicion quotes.
- **Not verified:** none.
- **Resolutions assessed:** all hold: HLP-351, HLP-352, TST-1095 to TST-1099, TST-1101; TST-1101 questioned by
  TST-1103 and TST-1104 (generation 2). A note under TST-1095. TST-1100 open, the user's answer noted under it.
- **Findings:** 3 Low: TST-1102 to TST-1104. Only a few Low: Step 2's reviews are done once the developer fixes them.
  The longest chain still growing: TST-1101, generation 2.
- **Not raised:** the real `_aov_menu`'s no-button branch run by no test (two lines; no Designer measured lacks the
  button); the AOV check's `finally` running before the check records a result, which a dead bridge would lose (a
  dead bridge after working calls); `BEAUTY`'s result unread (TST-1091's ROADMAP proposal covers the inline calls).
- **Checked and found fine:** the step's new order (window on screen, entry found, line printed, pick, wait) and
  `touched`, `changed` and the error path with it; `HEADER` in the fake; the probes' citations; ROADMAP's line.

### 2026-11-29: Step 2 of item 81 (`aov=`), a Sonnet round

- **Scope:** `git diff 76a3c46 eba6ee9 -- . ':(exclude)PLAN.md'` (17 files, +471 -103).
- **How:** three Sonnet reviewers, without PyCharm's tools: the production code, the unit tests, and the live checks
  with the docs. No tests run, no probe. The lead read the lines each suspicion quotes; HLP-351 and HLP-352 were found
  by two reviewers each.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** 9 Low: HLP-351, HLP-352, TST-1095 to TST-1101. More than a few: a Sonnet round reviews the fixes.
- **Not raised:** no wait for the menu at the step, where the GPU Pathtracer lists its entries 0.53 to 0.58 s after a
  switch (a shot that soon after a user's switch is improbable, and the step refuses, saying so); the user's AOV
  picked again after each load before the step picks another (correct, and rare); `may_change` with the AOV shown
  already (as the tiling's); the step run after a mesh file failed to import (harmless); the OpenGL check's renderer
  set back by a bridge call in its `finally` (as the facts' other checks do). The `begin(..., changing=False)` where
  the step's text said `changing=True`, and the OpenGL refusal, are the lead's choices (PLAN.md).
- **Checked and found fine:** the order of the steps and the arguments through `views.py`, `shoot_3d` and
  `_3d_set_up`; the `users_aov` rename; the put-back in each path; the shown-already skip; the unknown name before the
  set-up; each new live check failing without its code; `SHOWN_ALREADY`'s regex; the STALE case's two halves; the
  docs' claims, the Field's names pinned to the facts' `AOVS`.

### 2026-11-29: Step 1 of item 81 (the AOV facts), a Sonnet round

- **Scope:** `git diff bef577d 613680d -- . ':(exclude)PLAN.md'` (3 files, the new `facts/aov_menu.py`, three checks in
  `facts/checks.py`, `printed_rows` in `facts/state_file.py`).
- **How:** one Sonnet reviewer, without PyCharm's tools. No tests run, no probe. The lead read the lines each
  suspicion quotes. Settled as no finding: that no check pins the menu filled at a set-up's step (Step 1's fifth
  measurement, a probe's). Step 2's code refuses an empty menu, saying so, and its live check of `aov=` in a hidden
  Designer reads the menu at the step, so a fact would add nothing a user needs.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** 3 Low: TST-1092 to TST-1094. With the developer's TST-1090 and TST-1091, Step 1's reviews are done once
  the developer fixes them (only a few Low).
- **Not raised:** the `finally`'s `_sf_renderer(_am_back)` left unprinted (a failed put-back is rare, and TST-1091's
  fix makes a raise there seen); `printed_rows` without a unit test, as `printed` is; `KEPT`'s relink inside a
  `_Waiting` with no materials, where the put-back's has neither (the fact pins the AOV kept either way); no log of the
  final form of the checks failing, after `/simplify` changed no expectation.

---

## High

## Medium-high

## Medium

## Low-medium

## Low

- [x] **TST-1090 · `VIEW_SETTINGS` ends in a `StopIteration` its check never sees** · `tests/test_all_tools/facts/state_file.py:612` · confirmed · found 2026-11-29 by the developer (Opus)
  - **Defect.** The snippet's `finally` ends with `_sf_aov(aov[0] if aov else 'Beauty')`. The snippet's own hidden
    switch back to the Rasterizer has emptied the AOV menu by then, so `next()` raises after every key is printed.
    `check_a_state_file_load_resets_the_aov_and_keeps_the_renderer_and_displacement` reads only the printed keys and
    passes. The line sets nothing: `aov` is read right after a load, so it is Beauty, which `kept`'s end load puts
    back.
  - **Scenario.** The developer's run of the snippet printed `--- ERROR ---` and `StopIteration` after `PUT_BACK=True`,
    then `MENU_AFTER=[]` (the scratchpad's `aov_facts/view_settings_raw.txt`, read by the lead).
  - **Fix.** The line deleted, with any comment that names it.
  - **Resolution: done**.
    - **Test:** with TST-1091's fix, `check_a_state_file_load_resets_the_aov_and_keeps_the_renderer_and_displacement`
      failed in a scratch run: `a designer facts check's snippet ran | ... in _sf_aov / StopIteration`.
    - **Cause:** a put-back line left from before the snippet's hidden renderer switch, which empties the menu.
    - **Fix:** the line deleted, with the `aov` read only it used; the comment says `kept`'s end load shows Beauty again.
    - **Also covered:** the whole `facts` category passed with TST-1091's `in_designer` (324 checks, 0 failed): no other
      snippet raised.

- [x] **TST-1091 · `in_designer` returns a failed snippet's text as if it had run** · `tests/test_all_tools/facts/state_file.py:645-647` · confirmed · found 2026-11-29 by the developer (Opus)
  - **Defect.** `in_designer` returns `execute_designer_code`'s text without looking for `--- ERROR ---`, and the facts
    checks read the keys the snippet printed. A snippet that fails after its last key passes its check.
  - **Scenario.** TST-1090: a `finally` that raises, unseen. A put-back that raised the same way would leave the state
    it should restore changed, with the check passing.
  - **Fix.** `in_designer` fails on `--- ERROR ---` unless its caller says it expects one; a scratch run of the facts
    category shows which callers do.
  - **Resolution: done**.
    - **Test:** `test_a_facts_snippet_that_failed_is_a_failed_check_its_error_said` and
      `test_a_facts_snippet_that_ran_or_raised_as_expected_adds_no_check` (`tests/unit/test_selftest_state_file.py`):
      3 of 4 failed on the unfixed code, the two failures recording no check.
    - **Cause:** `in_designer` returned the text whatever it held.
    - **Fix:** `in_designer(ctx, body, raises=False)` records a failed check, with the error's last lines, on an error
      result or `--- ERROR ---`, unless `raises`. One caller opts in, the refusal check of a state file missing a field,
      which reads the refusal; found by reading every caller and confirmed by the whole `facts` category (324 checks, 0
      failed, 444 s).
    - **Also covered:** the other categories' inline `execute_designer_code` calls (about 230 in about 20 files) read
      printed keys the same way, and some read refusals on purpose: outside this branch, a ROADMAP proposal waiting in
      PLAN.md.

- [x] **TST-1092 · The AOV facts' docstrings claim more than their checks read** · `tests/test_all_tools/facts/aov_menu.py:5-12` · confirmed · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** Five claims outrun the checks of `facts/checks.py:2029-2085`:
    - "Beauty checked": `LISTED` prints every entry's name, and reads the checked one only after each pick;
    - "the Rasterizer set": the renderer is read (`_am_was`) but never printed or checked;
    - "the Rasterizer lists them again once it is set back": `BACK=` prints `_am_filled`'s bool, so one entry passes;
    - "one UpdateRequest": the check takes any count above the mark (`mark()[1] > _am_since[1]`);
    - "On screen again, the view drew the new AOV": `SHOWN=` prints whether the render differs from the one before.
  - **Scenario.** A reader, or Step 2's docs, takes a claim as pinned that no check would see fail.
  - **Fix.** Each claim narrowed to what its check reads, or the check made to read it (the checked entry printed with
    `LISTED=`, the renderer with it, `BACK=` the names), in the docstrings and the checks' docstrings and comments.
  - **Resolution: done**.
    - **Test:** the checks made stronger each failed on a wrong expectation in the round's scratch run (16 checks, 4
      failed), then passed.
    - **Fix:** made stronger: `RENDERER=` printed and checked as the Rasterizer; `LISTED=` prints the entries checked
      before the picks, checked as Beauty; `BACK=` prints the names, checked as `AOVS`; `PICKS` takes a render on screen
      after each on-screen pick and `SHOWN=` checks that the shown render is that one. Narrowed: "one UpdateRequest" to
      "an UpdateRequest", the exact one (10 of 10) moved to the probes' list. The checks' docstrings and comments match.
  - Questioned by TST-1106 (2026-11-30)

- [x] **TST-1093 · The hidden pick's "a frame asked" is read after two calls that run Designer's events** · `tests/test_all_tools/facts/aov_menu.py:144-151` · confirmed · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** `PICKS` reads `_am_frames.mark()` after `_3d_render` (Copy Render to Clipboard, then `processEvents`)
    and after `_am_names`, whose `_aov_menu` emits `aboutToShow` and processes events. An UpdateRequest either asked
    for counts as the pick's, and a paint in either breaks "none drawn" with no pick to blame.
  - **Scenario.** A Designer whose pick no longer asks for a frame, hidden, while the clipboard copy asks one: the
    element passes.
  - **Fix.** Both marks taken right after `_am_pick` returns, before the render and the names are read.
  - **Resolution: done**.
    - **Test:** a probe (`NO_PICK`): with Designer hidden, a wait with no pick, then a render and a menu read, brought
      no UpdateRequest and no paint (3 of 3), so the old order wasn't fooled in this Designer; recorded in
      `aov_menu.py`'s probes. The check still passes with the new order.
    - **Fix:** the mark taken right after `_am_pick` returns; "a frame asked" and "none drawn" read it.

- [x] **TST-1094 · The facts read the AOV menu in two ways** · `tests/test_all_tools/facts/aov_menu.py:58-82` · confirmed · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** The new `_am_*` helpers read the menu through the set-up's `scene3d._aov_menu`, beside STATE's
    `_sf_aov` (`state_file.py:274-285`), which finds it its own way; Step 1's text said `_sf_aov` would be reused.
    TST-1090's `StopIteration` is `_sf_aov`'s.
  - **Scenario.** A change of the menu's lookup fixed in one reader and not the other; two helpers to read for one
    menu.
  - **Fix.** One reader: `_sf_aov` on `_aov_menu`, as the new helpers are, or its callers moved to them.
  - **Resolution: done**.
    - **Test:** a refactor: the checks using `_sf_aov` (`VIEW_SETTINGS`'s, the put-back check's, the three AOV facts)
      passed before and after, and in the whole `facts` category.
    - **Fix:** STATE's `_sf_aovs()` reads the entries through `scene3d._aov_menu`; `_sf_aov` sits on it, its own lookup
      gone, and `aov_menu.py`'s helpers use them.

- [x] **HLP-351 · A refusal at the AOV step comes after its own "setting" line** · `mcp_server/designer_helpers/scene3d.py:895-900` · confirmed · found 2026-11-29 by two reviewers (Sonnet)
  - **Defect.** `begin('AOV ' + aov, changing=False)` prints `3D view, setting: AOV <name>` before `_aov_entry` can
    refuse the name, or `UNLISTED` refuses an empty menu. With nothing else set, `done` is empty and `touched` False, so
    the error ends with that line and no put-back line. The tool's docstring tells the agent that a call naming steps it
    began left the user's 3D view as it was then (`views.py:212-214`).
  - **Scenario.** A Designer just started and hidden, its menu empty at the check: `aov='Normal'` is refused at the
    step, saying a step began; the agent tells the user their 3D view may be changed, where nothing was.
  - **Fix.** The step's entry found, after the window is on screen, before its line is printed, so a refusal there
    says no step began.
  - **Resolution: done**.
    - **Test:** the two at-step refusal tests capture stdout:
      `test_an_unknown_aov_the_menu_lists_none_of_at_first_is_refused_at_the_step_changing_nothing` (`out == ''`) failed
      with `3D view, setting: AOV Normal` printed; the menu-still-empty test failed with the AOV's line printed.
    - **Cause:** `begin` printed the step's line before `_aov_entry` could refuse.
    - **Fix:** the step puts the window on screen (`between()`), finds its entry or refuses, and only then prints its
      line, as `put_back` prints its own; `begin` as it was.
    - **Also covered:** every other step that can refuse after its line runs with `touched` True, so its error carries
      the put-back's line.

- [x] **HLP-352 · A toolbar without the AOV button isn't refused first, and the late refusal says to shoot again** · `mcp_server/designer_helpers/scene3d.py:235, 343-347` · confirmed · found 2026-11-29 by two reviewers (Sonnet)
  - **Defect.** `_aov_entries` gives `[]` both for a menu not filled yet and for a toolbar with no `3dview.display.aov`
    button (`_aov_menu` None). The check before anything changes passes, and the step raises `UNLISTED` ("... shoot
    again"). ROADMAP's Checked first rule looks up a step's buttons before anything changes, as the set-up does the
    Scene and Materials entries.
  - **Scenario.** A Designer whose 3D view's toolbar has no AOV button: the call changes and puts back its other steps,
    then says to shoot again, which can't help. No Designer measured lacks the button.
  - **Fix.** The button looked up with the other menus, a missing one refused before anything changes, saying so.
  - **Resolution: done**.
    - **Test:** `test_a_toolbar_without_the_aov_button_is_refused_before_anything_changes` failed (DID NOT RAISE).
    - **Fix:** with no entry listed, `_aov_entry` refuses `NO_BUTTON` first, then OpenGL's `NO_AOV`; the pre-check
      beside the other menu lookups reaches it before anything changes. `UNLISTED` stays for a menu not filled yet.
      Not checkable live: no Designer measured lacks the button.

- [x] **TST-1095 · Nothing pins the AOV pick inside its wait, nor the put-back after the wait fails** · `tests/unit/test_view3d_helpers.py:1842` · confirmed · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** `test_each_step_waits_for_the_3d_view_to_take_it` has no AOV row. The AOV rows of
    `test_a_wait_failing_after_a_steps_change_says_it_was_set` and `test_a_step_whose_view_never_settled_says_so` need
    only `_Waiting.__exit__` to run, and assert the message, not the put-back's load.
  - **Scenario.** `entry.trigger()` moved below the `with`, or `touched = changed = True` below the wait: every AOV
    test passes; the shot renders without waiting for the pick, or an error after it leaves the AOV picked.
  - **Fix.** An AOV row in `test_each_step_waits_for_the_3d_view_to_take_it`; the AOV case of the failing wait asserts
    the put-back's load ran.
  - **Resolution: done**.
    - **Test:** an AOV row in `test_each_step_waits_for_the_3d_view_to_take_it`, and
      `test_a_wait_failing_after_the_aov_pick_still_loads_the_users_view_back` (the pick, then the put-back's load).
      Seen failing on mutations of the code: the trigger moved after the wait (both), `touched` set after it (the
      second).
  - Note (2026-11-29, a reviewer (Sonnet)): `test_a_wait_failing_after_the_aov_pick_still_loads_the_users_view_back`
    runs the path where the put-back's wait fails too, and asserts the load triggered, not the user's AOV shown again,
    which its comment says.
  - Note (2026-11-30): Step 3 (an AOV-only shot with no load) renamed that test
    `test_a_wait_failing_after_the_aov_pick_still_picks_the_users_aov_back`: it now asserts the user's AOV picked back,
    with no load.

- [x] **TST-1096 · The AOV entries' `isCheckable` filter has no test** · `tests/unit/test_view3d_helpers.py:1183-1185, 1281-1288` · confirmed · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** `_aov_entries` keeps only checkable actions (`scene3d.py:343-347`); every action of the fake's menu is
    checkable, so the filter removed passes every test.
  - **Scenario.** A separator or a header in Designer's AOV menu, with the filter gone: the refusal lists it, and the
    readers may match it.
  - **Fix.** The fake's menu gains an action that isn't checkable, which the refusal's list and the readers leave out.
  - **Resolution: done**.
    - **Test:** the fake's menu starts with a header that isn't checkable;
      `test_an_action_of_the_aov_menu_that_isnt_checkable_is_no_entry` refuses `aov='AOVs'`, listing the 8 entries. It
      and the unknown-name test failed with the filter removed.

- [x] **TST-1097 · Two comments cite a measurement `aov_menu.py` doesn't hold** · `tests/unit/test_view3d_helpers.py:1739` · confirmed · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** The test's comment says "facts' aov_menu.py: picking the entry checked restarts nothing"; `aov_menu.py`
    records only that its snippet skips the entry checked. `scene3d.py:902` gives the same claim to REVIEW.md HLP-195,
    which measured a mesh. Step 1's probe measured it (3 of 3, PLAN.md), unrecorded.
  - **Scenario.** A reader looks for the measurement where both comments send them, and finds none.
  - **Fix.** The probe's measurement recorded in `aov_menu.py`'s probes list, and both comments citing it.
  - **Resolution: done** (comments only).
    - **Fix:** `aov_menu.py`'s probes list records Step 1's measurement (the entry checked, picked again on screen,
      restarted nothing, 3 of 3); `scene3d.py`'s comment cites it in place of HLP-195.

- [x] **TST-1098 · The AOV check's first line must match exactly, where a late pick adds a note** · `tests/test_all_tools/editor_panels_and_fit/checks.py:929-931` · confirmed · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** `said[:1] == ['3D view: AOV Shading normal']` fails when the pick's wait ends at its limit, as
    `_unsettled` then adds a note to the line; the light check beside it matches with `in`. The last line is matched
    with `startswith`, for the relink's note, which a scratch run showed there.
  - **Scenario.** The parallel full run's load: a pick that settles late fails the check, which isn't what it tests.
  - **Fix.** The first line matched with `startswith`, as the last is.
  - **Resolution: done**.
    - **Test:** `test_the_aov_check_takes_the_line_of_a_pick_whose_wait_ended_at_its_limit`
      (`tests/unit/test_selftest_check_setups.py`) failed.
    - **Fix:** the first line matched with `startswith`; the scratch run passed.

- [x] **TST-1099 · ROADMAP's Checked live rule lists the STALE check's cases without the AOV** · `ROADMAP.md:73-75` · confirmed · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** "whose cases today are a pan, an exposure and a shader model": `STALE_SET_UPS` has an AOV case now.
  - **Scenario.** A reader takes the list as complete.
  - **Fix.** The AOV added, or the list dropped.
  - **Resolution: done** (docs only).
    - **Fix:** "a pan, an exposure, a shader model and an AOV".

- [x] **TST-1100 · The OpenGL fact waits out SETTLE_LIMIT to show the menu stays empty** · `tests/test_all_tools/facts/aov_menu.py:70-71` · confirmed · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** Under OpenGL the menu never fills, so `_am_filled`'s `frames.until(..., SETTLE_LIMIT)` runs to its
    limit every run; `.claude/rules/waits.md` says a limit is never the time a wait is expected to take, and this isn't
    among the user's exceptions.
  - **Scenario.** 3 s of each full run spent on a wait whose end is known.
  - **Fix.** Measured first: the callback that says the view has drawn with OpenGL (a frame, or the view at rest), the
    menu read once it comes. If none comes under OpenGL, say so to the lead, which asks the user for an exception.
  - Note (2026-11-29): measured by the developer (3 of 3 each, on screen): under OpenGL the view paints about 0.04 s
    after the title names OpenGL and is at rest in 0.29 to 0.32 s, its menu empty throughout and through SETTLE_LIMIT.
    The Rasterizer set back was at rest in 0.40 to 0.41 s with its menu still empty, which listed its entries later. So
    no callback tells OpenGL's empty menu from one not filled yet. Open for the user: an exception to the wait rule, a
    read once at rest, or that half of the fact dropped.
  - Note (2026-11-29): the user's answer: that half of the fact dropped ("Drop that half"), the live check of
    `aov=` refused under OpenGL kept, Adobe's docs saying AOVs exist only with the Rasterizer and the GPU Pathtracer.
  - **Resolution: done** (the user's decision, 2026-11-29: "Drop that half").
    - **Fix:** the OpenGL snippet sets OpenGL and prints the renderer the 3D panel's title names, with no wait for the
      menu and no read of it; the check, now `check_under_opengl_aov_is_refused_before_anything_changes`, pins the
      title and the 8 entries listed again with the renderer set back, and keeps the refusal's check. Adobe's 3D view
      page is quoted once, in `scene3d.py`'s module docstring, the others pointing to it. The scratch run passed
      without the 3 s.

- [x] **TST-1101 · The AOV check restores nothing when it fails** · `tests/test_all_tools/editor_panels_and_fit/checks.py:915-944` · confirmed · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** If the shot's put-back fails, the view stays on Shading normal, and the category's next checks start
    from it; `facts`' put-back check ends in a `finally` that picks Beauty again.
  - **Scenario.** A failed put-back fails the checks after it, which retake for up to RETAKE_S each.
  - **Fix.** A `finally` that shows Beauty again through the menu.
  - **Resolution: done**.
    - **Test:** `test_the_aov_check_shows_beauty_again_once_its_shot_failed` failed: no Beauty pick sent.
    - **Fix:** the check's shots in a `try`, its `finally` showing Beauty again (`BEAUTY`, through `_aov_entry`); the
      scratch run passed (21 of 21).
  - Questioned by TST-1103 (2026-11-29)
  - Questioned by TST-1104 (2026-11-29)
  - Note (2026-11-30): TST-1104's fix split the test this resolution names into
    `test_the_aov_check_shows_beauty_again_once_its_put_back_failed` and
    `test_the_aov_check_shows_beauty_again_once_its_shot_raised`.

- [x] **TST-1102 · `aov_menu.py` says both that a view at rest lists its entries and that it doesn't** · `tests/test_all_tools/facts/aov_menu.py:29-40, 65-66` · confirmed · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** The probe bullet TST-1100's measurement added says the Rasterizer, set back, "settled 0.40 to 0.41 s
    after its switch, its menu still empty then, and listed its entries later"; lines 38-40 say it "listed them once
    the view had come to rest", and the `AOV` comment says the menu lists none "until the view has drawn with the new
    renderer and come to rest". The bullet's "settled" and OpenGL's `_Frames.rested` aren't said to be one predicate.
  - **Scenario.** A reader gets two answers to whether a view at rest has its menu filled.
  - **Fix.** Each sentence says what was measured, the predicate named; the older two corrected, not left beside it.
  - **Resolution: done** (docs only).
    - **Fix:** each sentence names its predicate (`_Frames.rested` for OpenGL's renders alike, `_Frames.settled` for
      the Rasterizer's count back at rest, its menu filled later); the older two corrected.
    - **Also covered:** the same claim in `scene3d.py`'s docstrings and `UNLISTED`, `_sf_aovs`' comment, GUIDE.md's
      scripting paragraph, ROADMAP item 80 (now a pointer to `aov_menu.py`) and the test fake's docstring.

- [x] **TST-1103 · The STALE check's AOV case shows Beauty again only through the shot's put-back** · `tests/test_all_tools/editor_panels_and_fit/checks.py:2553-2605` · confirmed · follows TST-1101, generation 2 · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** The case shoots `aov='Shading normal'` through `execute_designer_code`, on screen and minimized; its
    `finally` restores the window (`at_rest`), not the AOV, which no leftover backup heals, as the state file's fields
    are.
  - **Scenario.** TST-1101's: a failed put-back there leaves Shading normal picked for the category's later checks.
  - **Fix.** Within generation 2, adding no check: `BEAUTY` sent in that case's `finally` too, from one place both
    checks import.
  - **Resolution: done** (generation 2, no check added).
    - **Fix:** `BEAUTY` and `beauty_again` in `editor_panels_and_fit/renders.py`, beside `users_checker`; the STALE
      check's `finally` calls it for its AOV case, and the AOV check imports it. The scratch run passed.

- [x] **TST-1104 · No run reaches `BEAUTY`'s trigger, and its test can't tell the `finally` from plain code** · `tests/unit/test_selftest_check_setups.py` · confirmed · follows TST-1101, generation 2 · found 2026-11-29 by two reviewers (Sonnet)
  - **Defect.** In every passing run Beauty is checked already, so `BEAUTY`'s `trigger()` never runs. The unit test
    asserts only that code naming Beauty was sent; its fake shot returns an error result and never raises, so a Beauty
    call after the shots, with no `finally`, passes, and so would a snippet that fails in Designer.
  - **Scenario.** A rename of `_aov_entry` breaks `BEAUTY`; every run passes until the put-back failure it exists for,
    which then fails the checks after it with no hint.
  - **Fix.** Within generation 2: `BEAUTY` run against the `helpers` fake with Beauty not checked, asserting the
    trigger; the check's test with a shot that raises, asserting Beauty was sent.
  - **Resolution: done**.
    - **Test:** `test_the_editor_checks_beauty_snippet_shows_beauty_again_after_another_aov` runs `BEAUTY` on the
      `helpers` fake with Shading normal shown and asserts Beauty's trigger; the AOV check's test is split into a shot
      that returns an error and one that raises, each asserting Beauty was sent. Seen failing on mutations: `BEAUTY`
      given a name the menu lacks, and the `finally` replaced by a call after the `try` (the raised case).

- [x] **TST-1105 · AOV sentences that mislead, in GUIDE.md, ROADMAP.md, a docstring and two test comments** · `mcp_server/GUIDE.md:575-577`, `ROADMAP.md:123`, `mcp_server/designer_helpers/scene3d.py:48`, `tests/unit/test_view3d_helpers.py:1529-1530, 3255-3261` · confirmed · found 2026-11-30 by two reviewers (Opus)
  - **Defect.** Five sentences say other than the code or the facts:
    - GUIDE.md's scripting paragraph: "A mesh file of the user's own is written there" now follows the AOV menu's
      sentence, so "there" reads as the menu. The menu "lists none before the view's first frame, nor for a while
      after a renderer switch" leaves out OpenGL, under which it lists none at all;
    - ROADMAP item 81: the set-up "picks it as the set-up's last step, after the loads and the relink, which keep it",
      where a load resets the AOV to Beauty (`aov_menu.py`'s docstring);
    - `scene3d.py`'s step 6: "refuses it then (UNLISTED)", where an unknown name at the step gets the "unknown AOV"
      text, and UNLISTED is the menu still empty;
    - `test_view3d_helpers.py:1529-1530`: the menu "still empty once the window is on screen (never measured)", where
      `aov_menu.py` measured it empty on screen for 0.53 to 0.58 s after a switch to the GPU Pathtracer. Only "never
      seen at a shot's look" holds;
    - `test_view3d_helpers.py:3255-3261`: the test says it covers "no AOV listed before the view has drawn", but it
      patches `_aov_menu` to None, which is the toolbar without the button (NO_BUTTON). The fake's empty menu
      (`designer.aovs = []`), the case it names, runs in no 3D-view-as-text test.
  - **Scenario.** A reader takes each sentence as what the code or the facts do, and a test named for one case covers
    another.
  - **Fix.** Each sentence says what the code and the facts say. The last test either names the missing button, or
    runs the fake's empty menu for the case it names.
  - **Resolution: done** (docs, one test).
    - **Fix:** GUIDE.md's mesh-file sentence moved back beside the state file's, and the menu "lists none under
      OpenGL, before the view's first frame, or for a while after a renderer switch"; ROADMAP item 81 says each load
      resets the AOV to Beauty and then shows the user's again; step 6 says an unknown name is refused at the step as
      before, and a menu still empty with UNLISTED; the comment at 1529-1530 says "never seen at a look".
    - **Test:** `test_what_the_menus_and_the_title_dont_give_is_left_out` parametrized over the fake's empty AOV menu
      (`designer.aovs = []`), the case it names, and no AOV button, so the no-button path of `_aov_entries` is run
      too. Both pass.
  - Questioned by TST-1110 (2026-11-30)
  - Questioned by HLP-353 (2026-11-30)

- [x] **TST-1106 · `LISTED`'s GPU half never checks that the GPU Pathtracer was set** · `tests/test_all_tools/facts/aov_menu.py:117-120` · confirmed · follows TST-1092, generation 2 · found 2026-11-30 by a reviewer (Opus)
  - **Defect.** After `_sf_renderer('GPU Pathtracer')` and `_am_filled(_frames)`, `GPU=` prints the menu's names only.
    TST-1092's fix checks the renderer before the picks (`RENDERER=`), but nothing reads it after the switch.
  - **Scenario.** A switch that changes nothing passes the Rasterizer's 8 names as the GPU Pathtracer's, and the fact
    "the GPU Pathtracer lists the same 8" passes unchecked.
  - **Fix.** Within generation 2, adding no check: `_sf_checked('Renderer')` printed with `GPU=`, and checked as the
    GPU Pathtracer.
  - **Resolution: done** (generation 2, no check function added).
    - **Test:** `GPU=` prints `[_sf_checked('Renderer'), names]`, checked as `[['GPU Pathtracer'], AOVS]`; `BACK=` the
      same, checked as `[['Rasterizer'], AOVS]`. Each half failed in a scratch run on a wrong renderer expected, then
      both passed (3 of 3).

- [x] **TST-1107 · No figure says how soon the Rasterizer's menu fills after a switch back, while two facts wait SETTLE_LIMIT for it** · `tests/test_all_tools/facts/aov_menu.py:33-34` · confirmed · found 2026-11-30 by a reviewer (Opus)
  - **Defect.** The probes' list says the Rasterizer, set back, "listed its entries later, within SETTLE_LIMIT", with no
    time measured. `LISTED`'s `BACK=` and `RENDERER_BACK` each wait SETTLE_LIMIT (3 s) at most for it (`_am_filled`).
    The GPU Pathtracer's time is measured (0.53 to 0.58 s).
  - **Scenario.** If the menu fills close to 3 s, those facts fail at random under the full run's load, and nothing
    says the margin is thin.
  - **Fix.** The time measured on screen, 5 times or more, after a switch back, and recorded beside the GPU
    Pathtracer's. A time near SETTLE_LIMIT is reported to the lead.
  - Note (2026-11-30): measured on screen, 7 of 7 each. Back from the GPU Pathtracer, the menu listed its 8 entries
    0.54 to 0.64 s after the switch, recorded in the probes list. Back from OpenGL, which `RENDERER_BACK` waits on, it
    listed them 0.57 to 2.27 s after (0.568, 0.839, 1.837, 2.268, 1.959, 2.051, 2.031 s), near SETTLE_LIMIT; the
    developer stopped there, as asked. The lead's choice: `_am_filled` gets a limit of its own, a safety net well past
    the slowest measured, and the OpenGL figure goes in the probes list. Given to the developer with Step 3.
  - **Resolution: done** (a margin that breaks only at random under load: no test seen failing).
    - **Fix:** `FILL_LIMIT` (10 s, a safety net) in `facts/aov_menu.py`, which `_am_filled` waits at most; the OpenGL
      figure, 0.57 to 2.27 s on screen (7 of 7), in the probes list beside the GPU Pathtracer's. The four facts checks
      that wait on `_am_filled` passed in the scratch runs.
    - **Also covered:** nothing else waits for the AOV menu to fill; the helpers' `_aov_entries` doesn't wait.

- [x] **TST-1108 · The test fake's 8 AOV names are a hand copy of the facts' `AOVS`** · `tests/unit/test_view3d_helpers.py:1058-1068` · confirmed · found 2026-11-30 by a reviewer (Opus)
  - **Defect.** The fake lists the 8 entries itself, beside `facts.aov_menu.AOVS`, which pins the views Field's names
    (`test_the_aov_description_names_each_entry_designer_lists`).
  - **Scenario.** A Designer release that changes the menu updates `AOVS`, the Field and its test, and leaves the fake
    on the old list: the helpers' unit tests then run against a menu Designer no longer lists.
  - **Fix.** The fake takes its names from `fresh('facts.aov_menu').AOVS`.
  - **Resolution: done**.
    - **Fix:** the fake's `AOVS` is `tuple(fresh('facts.aov_menu').AOVS)`, taken at the test module's import; the hand
      copy removed. The unit tests pass (2342).

- [x] **TST-1109 · Two sentences still say an AOV-only shot loads or relinks** · `ROADMAP.md:109`, `tests/test_all_tools/editor_panels_and_fit/checks.py:954-955` · confirmed · found 2026-11-30 by a reviewer (Sonnet)
  - **Defect.** Step 3 put an AOV-only shot's AOV back with a menu pick and no load, and left two sentences that say
    otherwise:
    - ROADMAP item 77's row: "an AOV `aov=` set (item 81) comes back with the base's load, as every other step's
      change";
    - the AOV check's comment above its `startswith` reads: "the editor's graph isn't the one the view showed
      (scene3d._relinked)". Its shots are AOV-only, and the put-back relinks only after a load (`relinked() if touched
      and linked`), so that note can't reach the line.
  - **Scenario.** A reader of item 77 takes it that every `aov=` shot ends with a load; a reader of the check looks for
    a relink note it can't get.
  - **Fix.** Item 77 says the AOV comes back with the base's load when another step changed the view, and with a pick
    in the menu when the AOV is the only change (item 81), or leaves it to item 81; the comment's second clause cut.
  - **Resolution: done** (docs and a comment only: no failing test).
    - **Fix:** item 77 says the AOV "comes back with the base's load when another step changed the view, and with a
      pick in the AOV menu when it is the only change"; the comment keeps only "the pick's wait ended at its limit
      (REVIEW.md TST-1098)".
    - **Also covered:** no other doc or comment ties an `aov=` shot to the base's load alone (`scene3d.py` and item 81
      say both cases).
  - Questioned by TST-1111 (2026-11-30)

- [x] **TST-1110 · GUIDE.md's "Its AOV" now follows the mesh-file sentence** · `mcp_server/GUIDE.md:576-577` · confirmed · follows TST-1105, generation 2 · found 2026-11-30 by a reviewer (Sonnet)
  - **Defect.** TST-1105's fix moved the mesh-file sentence back beside the state file's, so "Its AOV goes through the
    menu of its toolbar's "3D render AOVs" button" now follows "A mesh file of the user's own is written there by its
    URL".
  - **Scenario.** A hurried reader takes the AOV for the mesh file's.
  - **Fix.** Within generation 2, docs only: "The 3D view's AOV goes through ...".
  - **Resolution: done** (generation 2, docs only, no check added).
    - **Fix:** "The 3D view's AOV goes through the menu of its toolbar's ...", the lines rewrapped, no other word
      changed.

- [x] **HLP-353 · Two AOV readers' docstrings leave out a measured case** · `mcp_server/designer_helpers/scene3d.py:356-357, 363` · confirmed · follows TST-1105, generation 2 · found 2026-11-30 by a reviewer (Opus)
  - **Defect.** `_aov_entries` gives none "while the menu lists none yet": under OpenGL it never fills, which
    `_aov_entry` checks right after. `_aov_shown` gives None "when its menu lists none", and also does when the menu
    lists its 8 entries and checks none, the state after OpenGL is set back, on which `users_aov = ... or AOV_LOADED`
    depends.
  - **Scenario.** A maintainer reading either reader alone takes an empty list for "not filled yet", or a listed menu
    for one that always names an AOV, and builds a reader or a wait on that.
  - **Fix.** Within generation 2, docs only: `_aov_entries` without "yet"; `_aov_shown` "None when its menu lists none
    or checks none".
  - **Resolution: done** (generation 2, docs only, no check added).
    - **Fix:** `_aov_entries` gives none "while the menu lists none"; `_aov_shown` gives None "when its menu lists none
      or checks none".

- [x] **HLP-354 · `shoot_3d`'s docstring lists what is refused late without `aov=`'s** · `mcp_server/designer_helpers/shot3d.py:436-437` · confirmed · found 2026-11-30 by a reviewer (Opus)
  - **Defect.** "What the steps find as they go is refused after, the window's lines in the error: what the state file
    holds (a field missing); with graph=, its row in the Explorer." The list reads as complete, and leaves out `aov=`
    refused at its step (an unknown name, or UNLISTED) when the menu listed no entry at the check, after the window was
    put on screen and after any loads. It left out a mesh file of several materials, refused once loaded, before the
    branch.
  - **Scenario.** A maintainer takes it that `aov=` is always refused before the window changes.
  - **Fix.** The list says "such as", or names `aov=`'s refusal at its step (scene3d.py step 6).
  - **Resolution: done** (docs only).
    - **Fix:** both: the late refusals are a list introduced by "such as" (room for the mesh file of several
      materials), and it names `aov=`'s name when the AOV menu listed no entry at the check (scene3d.py, step 6).

- [x] **TST-1111 · Two unit-test comments still tie an AOV-only put-back to a load** · `tests/unit/test_shot3d.py:1157`, `tests/unit/test_view3d_helpers.py:2243` · confirmed · follows TST-1109, generation 2 · found 2026-11-30 by a reviewer (Opus)
  - **Defect.** `'view put back',  # before the put-back, whose load restarts the view again` sits in a test Step 2
    parametrized with `{'aov': 'Shading normal'}`, whose put-back is now one pick (`shot3d.py:477` says "whose load or
    AOV pick"). `AOV_BACK = ('aov', 'Material roughness')  # the user's AOV shown again after a load` is now also the
    AOV-only pick-back. TST-1109's Also covered said no other comment ties an `aov=` shot to the load alone.
  - **Scenario.** A reader takes both comments as saying an `aov=`-only shot reloads.
  - **Fix.** Within generation 2, comments only: "whose load or AOV pick restarts the view again"; "the user's AOV
    picked again: after a load, or by an AOV-only put-back".
  - **Resolution: done** (generation 2, comments only).
    - **Fix:** both comments as proposed.
    - **Also covered:** `test_view3d_helpers.py:2321`, a Step 3 comment comparing `_aov_back` to itself, now "the pick
      back waited for (_aov_back), as after a load". A grep of every `.py` and `.md` for the AOV with a load found no
      other line tying an `aov=` shot to the load alone: the rest say what a load does to the AOV, say both cases, or
      are about the facts' put-back check, whose set-up loads.
