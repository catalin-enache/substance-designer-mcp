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

**Last used:** PLG-45, SRV-394, HLP-411, INS-94, TST-1423, AGT-158.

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
| Low-medium | 0 | 4 |
| Low | 0 | 19 |
| **Total** | **0** | **23** |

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
| 2026-12-22, step 7.1 (trial 1's tool faults and Designer facts) | Opus (developer) | 1 | 0 | 0 | 447,045 | 36 min |
| 2026-12-22, step 7.1, round 1 | Sonnet | 2 | 6 [1 Low-medium, 5 Low] | 6 [1 Low-medium, 5 Low] | 390,056 | 5 min |
| 2026-12-22, step 7.1, round 1's fixes | Opus (developer) | 1 | 0 | 0 | 73,511 | 12 min |
| 2026-12-22, step 7.1, round 2 (the fixes) | Sonnet | 1 | 3 [3 Low] | 3 [3 Low] | 173,268 | 4 min |
| 2026-12-22, step 7.1, round 2's fixes and the skills' text | Opus (developer) | 1 | 0 | 0 | 126,033 | 5 min |
| 2026-12-22, the skills' four wording fixes | Opus (developer) | 1 | 0 | 0 | 95,809 | 1 min |
| 2026-12-22, what goes to main, round 1 | Opus | 2 | 4 [1 Low-medium, 3 Low] | 4 [1 Low-medium, 3 Low] | 370,175 | 11 min |
| 2026-12-22, what goes to main, round 1's code fixes | Opus (developer) | 1 | 0 | 0 | 178,017 | 11 min |
| 2026-12-22, the guide line on agents' scripts | Opus (developer) | 1 | 0 | 0 | 111,385 | 3 min |
| 2026-12-22, what goes to main, round 2 (the fixes) | Opus | 1 | 5 [5 Low] | 5 [5 Low] | 183,585 | 9 min |
| 2026-12-22, what goes to main, round 2's fixes | Opus (developer) | 1 | 0 | 0 | 114,840 | 2 min |
| 2026-12-22, what goes to main, round 3 (the whole diff) | Opus | 2 | 1 [1 Low] | 1 [1 Low] | 394,024 | 9 min |
| 2026-12-22, the final check's failures, TST-1420 | Opus (developer) | 1 | 0 | 0 | 252,588 | 28 min |
| 2026-12-22, TST-1421 | Opus (developer) | 1 | 0 | 0 | 74,425 | 50 min |
| 2026-12-22, the final check's fixes, round 4 | Opus | 1 | 2 [2 Low] | 2 [2 Low] | 179,288 | 4 min |
| 2026-12-22, round 4's fixes | Opus (developer) | 1 | 0 | 0 | 18,568 | 4 min |
| **Total** | | **19** | **21 [2 Low-medium, 19 Low]** | **21 [2 Low-medium, 19 Low]** | **3,182,617** | **194 min** |

## Review log

### 2026-12-22: step 7.1 of `material-from-reference`, round 1

- **Scope:** `git diff d8a0e77 da24459 -- . ':(exclude)PLAN.md'` (the developer's change: the zoom, orbit and pan limits in
  `screenshot_designer`'s description, an int input's range as whole numbers, four Designer facts in GUIDE.md with their
  checks; and ROADMAP.md's item 158, the lead's text approved by the user, not reviewed).
- **How:** two Sonnet reviewers: the server's code and unit tests; the live self-test's checks and GUIDE.md. No tests
  run. The lead read every quoted line: the plugin answers control commands on its own thread while a script runs
  (`plugin/sd_claude_bridge_kve/sd_claude_bridge_kve/__init__.py:534`); `skipped_in_users`' reason (`STATE_FILE_USERS`,
  `facts/checks.py:75`) speaks of the state file, so it is no fix for TST-1407, as the developer had judged. Not worth a
  fix: a numeric `group` or `label` on an int input now going in as an int; the numpy check failing on a Designer whose
  plugin folders vendor numpy; the events check leaving a flag in Designer when its second call never runs.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** TST-1404 (Low-medium); TST-1405, TST-1406, TST-1407, HLP-411 (two reviewers, merged), SRV-393 (Low).
- **Suggested order:** TST-1404 first (an agent could believe a hung script can't be cancelled), then the rest together.
- **Checked and found fine:** the limits stated match those the code enforces (zoom, orbit, pan, and those already
  stated); a refused number leaves the graph as it was (the raise is inside `expose_param`'s `try`, and the call's Undo
  rollback); float, bool and string values take the classes they took before; `_set_annotation` has one caller; both
  new unit tests fail without their change; the atomic, events, int and light checks fail when their fact or fix is
  false and clean up in `finally`; the light check's margins (39 and 19 grey levels at the recorded values); the guide's
  core within its budget (by reading).

### 2026-12-22: step 7.1 of `material-from-reference`, round 2 (the fixes)

- **Scope:** `git diff c2262ff d0cff7e -- . ':(exclude)PLAN.md'` (the fixes of TST-1404 to TST-1407, HLP-411 and SRV-393,
  and their resolutions).
- **How:** one Sonnet reviewer. No tests run. The lead read the quoted lines: `cancel_designer_job`'s description
  (`scripting.py:24-26`), GUIDE.md:36-42 and 168-174, and the test's cases (`test_selftest_check_setups.py:592-611`).
  Not worth a fix: the events check's printed name ("Designer handles no event while a script runs"), which its second
  half limits; `_SetUp`'s docstring "as the shot takes them" (zoom 0 rather than None, no effect).
- **Not verified:** none.
- **Resolutions assessed:** all six hold on their code; TST-1404, TST-1405 and TST-1407 questioned on their wording by
  TST-1408, TST-1409 and TST-1410.
- **Findings:** TST-1408, TST-1409, TST-1410 (Low, generation 2). TST-1410, the lead's own text, resolved at once. The
  longest chain still growing: generation 2.
- **Checked and found fine:** TST-1406's sentence, the check's name and docstring agree with its skip; each skip reason
  is true for its case; `render_saved`'s callers keep their verdicts and details, none expects a refused shot, and the
  pool prints each worker's log; the off-macOS case and the shot-with-no-image test fail without their change; the
  int2 case fails without the fix and its `finally` removes both inputs and the node; `_SetUp`'s 14 keys match the
  literal and every read; REVIEW.md's counts add up; the guide's core is 13,470 characters of its 14,000.

### 2026-12-22: what `material-from-reference` moves to `main`, Opus round 1

- **Scope:** `git diff fa9cb04 0d3bdcd -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md' ':(exclude)skills'` (`fa9cb04` is `main`;
  `skills/` and PLAN.md stay in the branch, the user, 2026-12-22).
- **How:** two Opus reviewers: the server's code, `requirements.txt`, README.md and the unit tests; the live checks,
  GUIDE.md and ROADMAP.md. No tests run. The lead read `designer_status` (`lifecycle.py:140-160`), `environment_rotation`
  (`views.py:303-309`), item 73 (done), `sweep_param` (`sweep.py:108-112`) and `preview_maps`' parameters
  (`output.py:377-394`). Dropped: that the promoted code cites REVIEW.md IDs that `main` won't have; REVIEW.md moves to
  `main` with the code (the user: "all tracked files in this branch except skills/ and PLAN.md").
- **Not verified:** none.
- **Resolutions assessed:** HLP-411, SRV-393, TST-1404 to TST-1410 hold.
- **Findings:** TST-1412 (Low-medium); SRV-394, TST-1411, TST-1413 (Low). All generation 1.
- **Unspecified, answered by the user (2026-12-22):** ranges, not pins ("Ranges are fine"); scikit-image's `<1` stays
  ("Leave <1"); one line in GUIDE.md on where agents' scripts run ("Yes, one line"). The questions were: whether "freezing them" meant exact pins, where the project's rule asks for ranges
  (`test_every_requirement_has_a_tested_range`); whether `scikit-image>=0.25,<1` is the bound wanted for a 0.x library
  that removes APIs in minor releases; whether GUIDE.md on `main` says that agents' scripts run on the Python
  `designer_status` names and never install into it, since only the branch's skills say it (and README:172's "scripts that
  measure exported images against a reference photo").
- **Checked and found fine:** no existing requirement changed; the lowest bounds fit together by their wheels' metadata
  (not measured: a scratch venv with `--resolution lowest-direct` would show it); `designer_status` names the venv's
  Python, unresolved, in every way the server starts; its test fails without the change; README's step 2 matches
  `install.py`; every check fails when its fact or fix is false and cleans up; the light check's first read is the start
  state; the ROADMAP claims listed by the reviewer hold (node_stats' parameters, the presets, the annotations, the
  Library's counts, the sd API names, and the others).

### 2026-12-22: what `material-from-reference` moves to `main`, Opus round 2 (the fixes)

- **Scope:** `git diff b5c55a1 8093425 -- . ':(exclude)PLAN.md' ':(exclude)skills'` (the fixes of SRV-394, TST-1411,
  TST-1412 and TST-1413, the guide line on agents' scripts, README's sentence).
- **How:** one Opus reviewer. No tests run. The lead read `sweep_param`'s summary (`sweep.py:70-80`), the dropped rows of
  ROADMAP.md (items 11, 33, 136) and its header ("Numbers are stable IDs"), and the test's fake
  (`test_lifecycle_env.py:479-481`). Not worth a fix: a token file that can't be read, and a JSON reply that isn't a
  dict, escaping `designer_status`'s handling (unrealistic, as before for every tool). The reviewer's Unspecified item
  (item 169 deleted) became TST-1417: ROADMAP.md's dropped rows settle it.
- **Not verified:** none.
- **Resolutions assessed:** SRV-394 and TST-1411 hold; TST-1412 and TST-1413 questioned by TST-1414, TST-1415 and
  TST-1417.
- **Findings:** TST-1414, TST-1415, TST-1417 (Low, generation 2, resolved by the lead); TST-1416, TST-1418 (Low,
  generation 1). The longest chain still growing: generation 2.
- **Checked and found fine:** `_status` is the old body unchanged; every failure to reach the bridge raises `ToolError`
  and gets the server's line; both new tests fail without the fix; the import test's reasons hold and the Windows
  simulation skips it; item 145's correction and item 31's list; the GUIDE line's place and its other claims; REVIEW.md's
  counts and totals.

### 2026-12-22: what `material-from-reference` moves to `main`, Opus round 3 (the whole diff)

- **Scope:** `git diff fa9cb04 016023c -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md' ':(exclude)skills'`.
- **How:** two Opus reviewers, the split of round 1, reading the diff as a whole. No tests run. The lead read ROADMAP.md's
  side note. For the record of the approved step: of the four suspected bugs, the developer measured three as not real
  (`add_comment`'s `position` with `on` is an offset, the reply the graph position, as documented; the camera is the
  same with `reference_path`, the sheet scales the shot to the picture's height; the tool reported Designer's own
  Tessellation factor field, which no agent code set) and fixed the fourth (HLP-411's int range). Of the six Designer
  facts, four are in GUIDE.md with checks (the default light, a script holding Designer's events, no numpy or PIL, an
  atomic node's graph); two (a Preview value over a default, a slider's reset value) weren't confirmed by a script and
  were left out.
- **Not verified:** none.
- **Resolutions assessed:** every resolution in scope holds; TST-1413 questioned by TST-1419 for one sentence.
- **Findings:** TST-1419 (Low, generation 2, resolved by the lead). One Low finding on the whole diff: **the reviews
  look converged.** Not worth a fix: REVIEW.md's usage rows naming the branch's skills (the per-branch record).
- **Checked and found fine:** the server's part had no finding: SRV-393, SRV-394, HLP-411, TST-1411, TST-1418 hold;
  the limits, the docs and README agree with the code; the checks fail when their fact or fix is false and clean up; the
  GUIDE lines match their checks; the ROADMAP items' claims match the code; no duplicate item number.

### 2026-12-22: the final check's fixes, round 4

- **Scope:** `git diff d61462e 2aba99b -- . ':(exclude)PLAN.md' ':(exclude)skills'` (the fixes of TST-1420 and TST-1421).
- **How:** one Opus reviewer. No tests run. The first final check, on e0c8ad5, had failed on both; the runner found them, so
  they are in no row of the table. Not worth a fix: the light check's averages over the whole 3D render (the note under
  TST-1421), and Library thumbnails still loading between a shot and the one at rest.
- **Not verified:** none.
- **Resolutions assessed:** TST-1420 holds; TST-1421 holds, its docstring questioned by TST-1422.
- **Findings:** TST-1422, TST-1423 (Low).
- **Checked and found fine:** a shot that doesn't show the edit still fails; too few pixels fails and says so; all six
  callers pass the right starting colour; the state file checks are still last.

---

## High

## Medium-high

## Medium

## Low-medium

- [x] **TST-1412 · Some ROADMAP items say a tool lacks what it has, or does what it doesn't** · `ROADMAP.md`, items 169, 167, 145, 158 and item 31's note · confirmed · found 2026-12-22 by a reviewer (Opus)
  - **Defect.** Item 169 proposes that `screenshot_designer` take the environment's rotation: it has `environment_rotation`
    (`views.py:303-309`, "Set it to see relief lit from the side"; item 73, done). Item 167: "Only `render_sbs` takes
    values", while `sweep_param` computes the live graph with an exposed input's values and restores them. Item 145: the
    gap it names, "says only the largest difference, the mean and a count", leaves out `preview_maps`' sheet of difference
    tiles. Item 158 lists `preview_maps` among the tools that compute in Designer: it reads PNG files. Item 31's note lists
    "`preview_maps` on files" as a wish: it works on files.
  - **Scenario.** A developer builds or measures again what exists; the user approved item 169 believing the tool can't
    turn the light.
  - **Fix.** Item 169 dropped or reduced to what is missing (the user approved it); the others name what exists and say
    what is missing.
  - **Resolution: done** (2026-12-22, the lead).
    - **Fix:** item 169 dropped (the user: "Drop it"; it is `environment_rotation`, item 73). Item 167 names `render_sbs`
      and `sweep_param` and what they lack (a 3D shot, `node_stats`' numbers, several inputs at once). Item 145: the sheet
      of difference tiles exists; what it lacks is a node's difference without a second export, by numbers and by where.
      Item 158 no longer lists `preview_maps`. Item 31's note: `preview_maps`' statistics, points and masks on exported
      files, and items 167 and 168.
  - Questioned by TST-1414 and TST-1417 (2026-12-22).

- [x] **TST-1404 · The guide says every other call waits while a script runs, but cancel and status still answer** · `mcp_server/GUIDE.md:170-172`, `tests/test_all_tools/script_runner/checks.py:73-74` · confirmed · found 2026-12-22 by a reviewer (Sonnet)
  - **Defect.** GUIDE.md: "while a script runs, Designer handles no event, so its window neither redraws nor answers.
    Every other call waits until the script ends"; the events check's docstring says the same. The plugin answers
    control commands on its socket thread "even while a script runs" (`plugin/.../__init__.py:534`), so
    `cancel_designer_job` and `designer_status` answer; and a script that runs events itself (`processEvents`) lets them
    run. The checks show only a pure-Python loop and a second queued job waiting.
  - **Scenario.** A script hangs; an agent that read the guide concludes it can neither ask the status nor cancel the
    job until the script ends, and waits or asks the user to restart Designer.
  - **Fix.** Say what the checks show: until a script itself lets events run, Designer handles none; another call that
    runs code in Designer waits for the script to end; `cancel_designer_job` and `designer_status` still answer. The same
    in the check's docstring.
  - **Resolution: done** (2026-12-22, the developer).
    - **Test:** none new: the claim is narrowed to what checks show already (`script_runner`'s events check; `bridge`'s
      checks of a queued job and of a running job's cancel, "running: True", "cancelled by client").
    - **Fix:** GUIDE.md (Nodes and graphs): a script that doesn't run Designer's events itself (`processEvents`) holds
      them all until it ends, so the window neither redraws nor answers; a call that runs code in Designer waits for the
      script, but `cancel_designer_job` still answers and ends it. The events check's docstring says the same.
      `designer_status` isn't named: no check asserts it answers during a script.
  - Questioned by TST-1408 (2026-12-22).

- [x] **TST-1420 · The default light check runs in the middle of the state file checks** · `tests/test_all_tools/facts/checks.py`, `run` · measured · found 2026-12-22 by the runner (Sonnet)
  - **Defect.** The final check on e0c8ad5 failed
    `tests/unit/test_selftest_state_file.py::test_the_state_file_checks_run_last_all_together`, and again rerun alone:
    "At index 0 diff: 'check_a_tessellation_shows_...' != 'check_height_scale_sets_...'". The new light check is awaited
    inside the block of checks that write Designer's default 3D view state, which run last, all together.
  - **Scenario.** The unit suite fails. The light check reads the state a Designer starts with, after a check that wrote it.
  - **Fix.** Await it before the block.
  - **Resolution: done** (2026-12-22, the developer).
    - **Test:** the failing test passes; the whole `facts` category in a scratch run, exit 0, 361 checks.
    - **Cause:** the comment heading the block sat seven checks below its real start, and the light check went just above it.
    - **Fix:** the light check comes before `check_height_scale_...`; the comment heads the block's real start and says that
      other checks go above it.
    - **Also covered:** the seven checks above the old comment all use `state_file.kept`, so the comment holds for them.

- [x] **TST-1421 · The window check after an edit depends on the user's dock layout** · `tests/test_all_tools/editor_panels_and_fit/`, `_check_edited` · measured · found 2026-12-22 by the runner (Sonnet)
  - **Defect.** `screenshot_designer window right after an edit` averages the change over the whole window, so the 2D view's
    share of it sets the number, and a self-test's Designer opens with the user's saved docks. Measured by the developer:
    1.37 on this branch and on `main` (fa9cb04) alike, where more than 2.0 is needed; in one Designer 1.60, 3.05 with the
    2D view widened to 404 px and 1.84 at 235. The shots show the edit correctly.
  - **Scenario.** The final check fails, or passes, by how the user left their panels. It also passes on a change that isn't
    the edit's: 6.29 of a 7.88 came from the Library's thumbnails still loading.
  - **Fix.** The limit of 2.0 kept, the average taken only over the pixels that show the starting colour before the edit
    (37.5 to 38.7 in every layout on the kept shots; 0.00 between two shots of one state).
  - **Resolution: done** (2026-12-22, the developer).
    - **Test:** `tests/unit/test_selftest_renders.py`: a changed area, an unrelated change alone, too few pixels, the wrong
      starting colour, the shot from before the edit. On made-up shots the old code failed a correct edit (1.56) and passed
      a change of the Library alone (22.80). Live: the six edit checks of `editor_panels_and_fit` pass (window 38.28, graph
      38.72); 21 of 21 real sets of shots pass, and all fail with the shot from before the edit in place.
    - **Cause:** the average covered the whole shot, so the docks and unrelated repaints set it.
    - **Fix:** `colour_change` (`renders.py`) averages over the pixels within 50 levels of the starting colour;
      `_check_edited` takes that colour, keeps the limit of 2.0, and fails, saying so, when under 0.5% of the shot shows it.
    - **Also covered:** all six callers; the graph check's limit is 2.0 again (TST-1059 had lowered it to 0): 37.0 to 39.0
      in five layouts.
  - Questioned by TST-1422 (2026-12-22).
  - Note (2026-12-22): the light check's averages (`checks.py:889`, `:897`, `:904`) are over the whole 3D render too, so a much
    wider 3D dock lowers them. Today's margins are 7.8 against 3, 8.0 against 3 and 11.7 against 5: not worth a fix.

## Low

- [x] **TST-1405 · The guide's atomic-node sentence contradicts the next one, and `set_fx_map` doesn't make the FX-Map's graph** · `mcp_server/GUIDE.md:38-42` · confirmed · found 2026-12-22 by a reviewer (Sonnet)
  - **Defect.** "An atomic node has no graph behind it to open or read ... An FX-Map, and a Pixel or Value Processor given
    a function, hold a graph of their own, which `set_fx_map` and `set_function` make". The FX-Map and the processors
    are atomic nodes; a new FX-Map already holds its graph (the new `discovery` check asserts it); any atomic node's
    parameter can hold a function graph, which `describe_graph(function=)` reads.
  - **Scenario.** An agent reads that an FX-Map has no graph until `set_fx_map` makes one, or that no atomic node holds
    anything to read.
  - **Fix.** Of the atomic nodes, only an FX-Map (from the start) and a Pixel or Value Processor given a function hold a
    graph of their own; say no more than the checks show.
  - **Resolution: done** (2026-12-22, the developer).
    - **Test:** none new: the claim is narrowed to the `discovery` check and the `facts` check of what a pass over a
      graph's nodes reads.
    - **Fix:** GUIDE.md: most atomic nodes have no graph of their own to open; of them, only an FX-Map holds one from the
      start, and a Pixel or Value Processor once given a function. No more "`set_fx_map` makes" or "or read". The
      `discovery` check's docstring says the same.
  - Questioned by TST-1409 (2026-12-22).

- [x] **TST-1406 · The guide says every Designer starts with panorama_map at rotation 0** · `mcp_server/GUIDE.md:53-54`, `tests/test_all_tools/facts/checks.py:836-841` · confirmed · found 2026-12-22 by a reviewer (Sonnet)
  - **Defect.** "A Designer starts with the environment panorama_map at rotation 0." A user's Designer starts from their
    own saved default 3D state (README.md, the Default State File; `facts/state_file.py`), which is why the check skips in
    the user's Designer.
  - **Scenario.** An agent in the user's Designer places the light in front of yaw -104, while the user's view shows
    another environment or rotation.
  - **Fix.** Qualify it: with no default 3D state of the user's own, a Designer starts with panorama_map at rotation 0.
    The same in the check's docstring.
  - **Resolution: done** (2026-12-22, the developer).
    - **Test:** none new: the light check runs only where the claim holds, which its skip ensured already.
    - **Fix:** GUIDE.md: "With no default 3D state of the user's own, a Designer starts with ... panorama_map at rotation
      0"; the check's name and docstring say the same.

- [x] **TST-1407 · The light check's outcome lines: the skip names the user's Designer off macOS too, and a failed shot reads "nan"** · `tests/test_all_tools/facts/checks.py:840-846` · confirmed · found 2026-12-22 by a reviewer (Sonnet)
  - **Defect.** `if ctx.was_running or sys.platform != 'darwin':` skips with "the user's Designer shows the user's own
    environment", also for a Designer the run started off macOS; the docstring says only "a Designer the run didn't
    start". A shot that returns no image is reported as "-104: nan", without the tool's refusal text.
  - **Scenario.** A run off macOS reports a skip for a reason that isn't true there; a failed shot leaves no clue why.
    `.claude/rules/docs.md`: outcome lines say exactly what happened.
  - **Fix.** A skip reason true in both cases (not `STATE_FILE_USERS`, which speaks of the state file), and the shot's
    text in the detail when it returns no image.
  - **Resolution: done** (2026-12-22, the developer).
    - **Test:** `tests/unit/test_selftest_check_setups.py`:
      `test_the_default_light_check_skips_for_a_reason_true_of_each_designer` (both cases failed before the fix: the
      off-macOS reason lacked "no home of its own") and `test_the_default_light_check_says_what_a_shot_with_no_image_said`
      (failed before: "-104: nan" with no text).
    - **Cause:** the shared `render_saved` dropped a shot that returned no image without a word.
    - **Fix:** one skip reason per case ("the user's Designer shows the user's own environment"; "the run's Designer has
      no home of its own: it starts from the user's saved default 3D state, if any"). `render_saved` now prints "the 3D
      shot <name> returned no image: <its text>".
    - **Also covered:** `render_saved`'s other callers (the planes, height scale, tessellation, path tracer and HLP-401
      checks) get the same line.
  - Note (2026-12-22): only the off-macOS case of the first test failed before the fix; the case "the users" guards
    behaviour that didn't change (TST-1410).
  - Questioned by TST-1410 (2026-12-22).

- [x] **HLP-411 · The int fix claims int to int4, but only a scalar int's range is checked** · `mcp_server/designer_helpers/graph_inputs.py:60-62`, `tests/test_all_tools/inputs/checks.py:632-662` · confirmed · found 2026-12-22 by two reviewers (Sonnet)
  - **Defect.** `_set_annotation`'s docstring: "A number goes in as an int on an int input (int to int4, an enum's too)
    ... (the inputs' check of an int input's range)". The check exposes only an int1 (`Samples`); no check sets min, max
    or step on an int2 to int4 input.
  - **Scenario.** If Designer wanted another class for an int2's range, `expose` of an int2 with `min`, `max` and `step`
    would raise `InvalidValue` again, and no check would show it.
  - **Fix.** Add an int2 case to the check (the developer measured int2 and int4 in its scratch run), or narrow the
    docstring to what the check covers.
  - **Resolution: done** (2026-12-22, the developer).
    - **Test:** the inputs check's int2 case, a uniform's `$outputsize` with min 0, max 13 and step 1: with the fix taken
      out, the int, int2 and whole-number cases all raised InvalidValue (scratch run, exit 1); with it, exit 0.
    - **Fix:** `_set_annotation`'s docstring says what the check measures: Designer refused a float on an int and an
      int2 input.

- [x] **SRV-393 · `screenshot_designer`'s two records are `dict[str, object]`** · `mcp_server/server_tools/views.py:384`, `:404` · confirmed · found 2026-12-22 by a reviewer (Sonnet)
  - **Defect.** `options` and `reference` have fixed keys and are inferred as `dict[str, object]`. The step changed this
    function (its parameters' descriptions), and `.claude/rules/python.md` asks that a function changed gets its records
    narrowed in the same change.
  - **Scenario.** A mistyped key or value in either record passes mypy.
  - **Fix.** A `TypedDict` for each.
  - **Resolution: done** (2026-12-22, the developer).
    - **Test:** none can fail first (a typing change); mypy and `test_view3d.py` pass.
    - **Fix:** a `_SetUp` TypedDict for `options` in `views.py`; `reference` is no longer a record: `beside` is listed
      from the two parameters directly.

- [x] **TST-1408 · The guide says `cancel_designer_job` ends a running script, though a long C++ call finishes first** · follows TST-1404, generation 2 · `mcp_server/GUIDE.md:171-172` · confirmed · found 2026-12-22 by a reviewer (Sonnet)
  - **Defect.** "A call that runs code in Designer waits until the script ends, but `cancel_designer_job` still answers
    and ends it". The tool's own description (`mcp_server/server_tools/scripting.py:24-26`): "Takes effect the next time
    Python code runs, so one long C++ call (e.g. graph.compute()) finishes first"; both `bridge` checks cancel a Python
    loop.
  - **Scenario.** A script is stuck in one long call; an agent cancels, takes the script as ended, and sends a call that
    sits queued behind it.
  - **Fix.** "still answers; the abort takes effect once Python code next runs". Line 107's "it ends the job that runs"
    speaks of whose work it ends, where the delay doesn't matter: left as it is.
  - **Resolution: done** (2026-12-22, the developer).
    - **Test:** none new: the claim is narrowed to the tool's own description (`server_tools/scripting.py:24-26`) and to
      what the `bridge` checks show (a queued job waits; a running job's cancel gives "running: True", "cancelled by
      client").
    - **Fix:** GUIDE.md: "... but `cancel_designer_job` still answers (the `bridge` checks ...). Its abort takes effect
      the next time Python code runs, as its description says." Line 107 unchanged.
    - **Also covered:** no other text says "answers and ends it"; the events check's docstring says only "still answers".

- [x] **TST-1409 · The guide's "Of them" points to the atomic nodes that have no graph** · follows TST-1405, generation 2 · `mcp_server/GUIDE.md:38-41` · confirmed · found 2026-12-22 by a reviewer (Sonnet)
  - **Defect.** "Most atomic nodes ... have no graph of their own to open. Of them, only an FX-Map holds one from the
    start": read literally, among the nodes with no graph, an FX-Map holds one.
  - **Scenario.** A reader takes the FX-Map's graph for one that can't be opened.
  - **Fix.** "Of the atomic nodes, only ...".
  - **Resolution: done** (2026-12-22, the developer).
    - **Test:** none new: wording that the `discovery` check and the `facts` check of a pass over a graph's nodes cover.
    - **Fix:** GUIDE.md: "Of the atomic nodes, only an FX-Map holds one from the start ...".
    - **Also covered:** "Of them" appears nowhere else; the `discovery` check's docstring has no such ambiguity.

- [x] **TST-1410 · TST-1407's resolution says both cases of a test failed before the fix; one couldn't** · follows TST-1407, generation 2 · `REVIEW.md`, TST-1407 · confirmed · found 2026-12-22 by a reviewer (Sonnet)
  - **Defect.** The resolution reads "both cases failed before the fix". The case "the users" (`darwin`, the Designer
    running) expects "the user's Designer", which the code at `c2262ff` already printed for both skips
    (`tests/unit/test_selftest_check_setups.py:592-596`); only "off macOS" fails without the fix.
  - **Scenario.** A later reader trusts that both cases guard the fix.
  - **Fix.** A note under TST-1407 saying which case failed.
  - **Resolution: done** (2026-12-22, the lead): the note is under TST-1407. The fix and the off-macOS case hold.

- [x] **SRV-394 · `designer_status` gives the server's Python path only when Designer answers** · `mcp_server/server_tools/lifecycle.py:149` · confirmed · found 2026-12-22 by a reviewer (Opus)
  - **Defect.** `state = _control('status', wait=10, port=port)` comes before `_server_versions()`; `_send` raises "Designer
    is not reachable" on a refused connection, so the line never comes.
  - **Scenario.** Designer crashed or was closed; an agent in another folder wants to run its own script on maps it
    exported, and can't learn the venv's Python, the only one with scipy and the others. The approved step: "designer_status
    reports the server's Python's path, so an agent in any folder finds it".
  - **Fix.** The server's line in the error `designer_status` gives when the bridge can't be reached.
  - **Resolution: done** (2026-12-22, the developer).
    - **Test:** `tests/unit/test_lifecycle_env.py`: `test_designer_status_gives_the_servers_python_when_designer_cant_be_reached`
      (refused, timeout and reset, through the real `_send`: the error is `_send`'s message, a line break and
      `_server_versions()`) and `..._when_designer_refuses_or_goes` (the plugin refusing the status; Designer gone before
      the listing). All five cases failed before the fix.
    - **Cause:** `designer_status` called `_control('status')` first, and every failure to reach the bridge raised out of
      `_send` before `_server_versions()` ran.
    - **Fix:** the body is `_status(port)`; `designer_status` checks the port, then gives any `ToolError` of `_status` again
      with the server's line added (`lifecycle.py`); its docstring says so. A bad port is refused before, without the line.
    - **Also covered:** `_send`'s other failures (no token, closed without a reply, another protocol) and the listing's
      `_bridge` call raise `ToolError` too, so the same handling covers them.

- [x] **TST-1411 · No test imports the four new libraries** · `mcp_server/requirements.txt:1-2`, `:12-15` · confirmed · found 2026-12-22 by a reviewer (Opus)
  - **Defect.** "Tested on Python 3.13 with ... scipy 1.18.1, ..." rests on the developer's scratch run. The guard
    (`test_designer_status_reports_the_servers_python_and_versions`) reads `importlib.metadata.version`, which shows a
    library installed, not that it imports with the venv's numpy; no project code imports them.
  - **Scenario.** A later install picks a cv2 or skimage that fails to import with numpy 2; no test fails, and an agent's
    script meets the ImportError first.
  - **Fix.** A unit test that imports `scipy.ndimage`, `skimage`, `cv2` and `matplotlib.pyplot` (the Agg backend) on the
    venv.
  - **Resolution: done** (2026-12-22, the developer).
    - **Test:** `tests/unit/test_venv_libraries.py`: imports `scipy.ndimage` and `cv2`, sets matplotlib to Agg and imports
      `matplotlib.pyplot`, and reads `skimage.measure.label` (about 1 s). With each module made missing by a scratch pytest
      plugin, it failed with `ModuleNotFoundError` for each; without it, it passes.
    - **Cause:** the only guard read `importlib.metadata.version`, which shows a library installed, not importing.
    - **Fix:** the test, in a file of its own (the Windows simulation reruns `test_install.py` and `test_lifecycle_env.py`
      with POSIX modules blocked). scikit-image loads its compiled modules only when a name is first read, so the test reads
      `label` (measured). `requirements.txt`'s note names the test.

- [x] **TST-1413 · ROADMAP.md goes to `main` but names what stays in the branch** · `ROADMAP.md`, item 31's note, items 159, 160 and 168 · confirmed · found 2026-12-22 by a reviewer (Opus)
  - **Defect.** Item 31's note: "the three skills in `skills/`", which `main` won't have. Items 159, 160 and 168 cite
    `tool_feedback.md`, a file of the trial's runs that no tracked file explains on `main`.
  - **Scenario.** A reader of `main` looks for `skills/` or `tool_feedback.md` and finds nothing.
  - **Fix.** "the skills of the branch `material-from-reference` (`skills/`)", and once, what `tool_feedback.md` is (the
    agents' notes on the tools in each trial run).
  - **Resolution: done** (2026-12-22, the lead).
    - **Fix:** item 31's note: "the three skills of the branch `material-from-reference` (its `skills/`)", and the skills'
      text written again "on that branch". Item 159 says once what `tool_feedback.md` is: the agents' notes on the tools in
      each trial run.
  - Questioned by TST-1415 (2026-12-22).
  - Questioned by TST-1419 (2026-12-22).

- [x] **TST-1414 · Items 167 and 158 still misstate `sweep_param`** · follows TST-1412, generation 2 · `ROADMAP.md`, items 167 and 158 · confirmed · found 2026-12-22 by a reviewer (Opus)
  - **Defect.** Item 167: `sweep_param` "gives neither a 3D shot nor `node_stats`' numbers", while it prints each
    channel's min, max and mean for each value (`sweep.py:70-80`). Item 158's list of tools that compute in Designer
    leaves out `sweep_param`, the one the trial saw go wrong, and others (`compare_to_reference`, `check_tiling`,
    `fit_to_reference`). Item 31's note: "`preview_maps`' statistics" on files, which `compare_to` gives for two maps.
  - **Scenario.** A developer builds statistics `sweep_param` already prints, or item 158 covers four tools and not the one
    that went wrong.
  - **Fix.** Name what `sweep_param` gives and lacks; "every tool that computes a node in Designer, `sweep_param` included".
  - **Resolution: done** (2026-12-22, the lead): item 167 says `sweep_param` gives "each value's channel ranges and means,
    but no 3D shot, and none of `node_stats`' standard deviation, `points`, `region` or `against`"; item 158 says "every
    tool that computes a node in Designer (`sweep_param` included)"; item 31's note says "one map's own statistics, points
    and masks, on exported files".

- [x] **TST-1415 · `tool_feedback.md` is explained, but not that it is outside the repository** · follows TST-1413, generation 2 · `ROADMAP.md`, item 159 · confirmed · found 2026-12-22 by a reviewer (Opus)
  - **Defect.** "(`tool_feedback.md`, the agents' notes on the tools in each trial run: ...)": no branch ever tracked the
    file; the agents write it in each run's folder.
  - **Scenario.** A reader of `main` searches the repository for it and finds nothing.
  - **Fix.** Say it is kept outside the repository.
  - **Resolution: done** (2026-12-22, the lead): "the notes on the tools that the agents write in each trial run's
    folder, kept outside this repository".

- [x] **TST-1416 · The guide line's "`?` for one missing" has no test** · `mcp_server/GUIDE.md:170` · confirmed · found 2026-12-22 by a reviewer (Opus)
  - **Defect.** "`designer_status` gives their versions, `?` for one missing": the code does it (`core.py:701-705`), but no
    test makes a library missing.
  - **Scenario.** A later change of `_server_versions` drops the `?`, and the guide's claim goes on unguarded.
  - **Fix.** Drop the words (the `address-review` skill prefers narrowing), or a unit test that makes
    `importlib.metadata.version` raise `PackageNotFoundError` for one name.
  - **Resolution: done** (2026-12-22, the developer): the claim narrowed.
    - **Test:** none: an agent doesn't need the `?` to act, and can import a library to check it.
    - **Fix:** GUIDE.md: "... `designer_status` gives their versions."; ", `?` for one missing" dropped.
    - **Also covered:** no other doc states the `?`; `designer_status`' docstring ("the versions of the libraries in it")
      stays true.

- [x] **TST-1417 · Item 169 was deleted, while dropped items keep their rows** · follows TST-1412, generation 2 · `ROADMAP.md` · confirmed · found 2026-12-22 by a reviewer (Opus)
  - **Defect.** ROADMAP.md's header: "Numbers are stable IDs (other docs cite them)"; items dropped before stay as checked
    rows "(dropped: the user's decision, <date>; ...)" (items 11, 33, 136). With 169 deleted, the next new item could take
    169 again, while TST-1412 cites it.
  - **Scenario.** A later item 169 that REVIEW.md's TST-1412 seems to name.
  - **Fix.** Item 169 back as a dropped row.
  - **Resolution: done** (2026-12-22, the lead): item 169 is a checked row at the end of the done ones, "(dropped: the
    user's decision, 2026-12-22; `screenshot_designer` has it as `environment_rotation`, item 73)".

- [x] **TST-1418 · A test's fake is typed `Callable` where the file's `_Send` Protocol fits** · `tests/unit/test_lifecycle_env.py:481` · confirmed · found 2026-12-22 by a reviewer (Opus)
  - **Defect.** `send: Callable[[Request, float, int | None], Reply]`; the file's `_Send` Protocol (line 68) keeps the
    keyword names `wait` and `port` that `_control` and `_bridge` use, and the file's other `_send` fakes use it.
  - **Scenario.** None today: the value only goes to `patch_server`. `.claude/rules/python.md`: the most specific type.
  - **Fix.** `_Send`.
  - **Resolution: done** (2026-12-22, the developer).
    - **Test:** none (an annotation); `test_lifecycle_env.py` passed before and after.
    - **Fix:** `send` typed `_Send`.
    - **Also covered:** no other `_send` fake in `tests/unit` is still typed with `Callable[...]`.

- [x] **TST-1419 · ROADMAP's side note says "the skills" without saying they are the branch's** · follows TST-1413, generation 2 · `ROADMAP.md`, the side note above Next · confirmed · found 2026-12-22 by a reviewer (Opus)
  - **Defect.** "So the agents look at the image as it is first, and the skills will try to enforce it": the skills meant
    are the branch's `skills/`, which `main` won't have; `.claude/skills/` holds none about images.
  - **Scenario.** A reader of `main` looks for them in `.claude/skills/`.
  - **Fix.** "the skills of the branch `material-from-reference`".
  - **Resolution: done** (2026-12-22, the lead): the sentence says so. No other added line names those skills.

- [x] **TST-1422 · The window check's docstring says that it shows the 2D view's edit** · follows TST-1421, generation 2 · `tests/test_all_tools/editor_panels_and_fit/checks.py:1684-1695` · confirmed · found 2026-12-22 by a reviewer (Opus)
  - **Defect.** "shows the window as edited, its 2D view and node thumbnails included". The average is now over the pixels of
    the starting colour, and the thumbnails alone are 2.2% of the window, enough for a verdict.
  - **Scenario.** A 2D view that stays black or stale in both shots passes this check. The separate 2D check catches it.
  - **Fix.** The docstring narrowed: identical to a window at rest after, its starting colour changed; the 2D view's own
    change is the 2D check's.
  - **Resolution: done** (2026-12-22, the developer).
    - **Test:** none (words only).
    - **Fix:** the docstring says that the shot is the one at rest after, where the starting colour's pixels changed; that the
      thumbnails alone can be enough, so it doesn't show the 2D view's change; and names the 2D check, which does.

- [x] **TST-1423 · `colour_change` takes its colour as `list[Json]`** · `tests/test_all_tools/editor_panels_and_fit/renders.py:158`, `checks.py:1485` · confirmed · found 2026-12-22 by a reviewer (Opus)
  - **Defect.** The items are floats, and the function computes with them; `Json` allows None, a string or a dict.
  - **Scenario.** A wrong value passes mypy. `.claude/rules/python.md`: the most specific type that fits.
  - **Fix.** `Sequence[float]`, with the colours it is given typed so.
  - **Resolution: done** (2026-12-22, the developer).
    - **Test:** in a scratch file, mypy refused a `list[Json]` and a None in the colour.
    - **Fix:** `Sequence[float]` in `colour_change`, `_check_edited`, `slow_colour`, `shots_around_an_edit` and the three
      `SLOW_*` colours; `_slow_ops` passes a plain list of the same values, as `Ops` takes only JSON lists.
