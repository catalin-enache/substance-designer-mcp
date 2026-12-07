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

**Last used:** PLG-45, SRV-345, HLP-372, INS-73, TST-1251, AGT-147.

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
| Low | 0 | 7 |
| **Total** | **0** | **7** |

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
| 2026-12-06, the merge's step that deletes the squashed branch (the `delegate` skill) | Opus (developer) | 1 | 0 | 0 | 119,866 | 2 min |
| 2026-12-06, step 1 (the GPU reading in the pool's output) | Opus (developer) | 1 | 0 | 0 | 303,282 | 21 min |
| 2026-12-06, the first review (step 1 and the merge step) | Sonnet | 2 | 4 [4 Low] | 4 [4 Low] | 246,660 | 6 min |
| 2026-12-06, the first review's fixes | Opus (developer) | 1 | 0 | 0 | 361,975 | 10 min |
| 2026-12-07, item 137's close (its ROADMAP result, README's run time, `git merge-base` for the reading agents) | Opus (developer) | 1 | 0 | 0 | 217,127 | 11 min |
| 2026-12-07, the entire branch against main | Opus | 2 | 3 [3 Low] | 3 [3 Low] | 311,488 | 8 min |
| 2026-12-07, the Opus round's fixes | Opus (developer) | 1 | 0 | 0 | 47,364 | 5 min |
| **Total** | | **9** | **7 [7 Low]** | **7 [7 Low]** | **1,607,762** | **63 min** |

## Review log

### 2026-12-06: step 1 of ROADMAP item 137 (the GPU reading) and the merge step, a Sonnet round

- **Scope:** `git diff b34734d c83f5f6 -- . ':(exclude)PLAN.md'`: `tests/test_all_tools/gpu_load.py` (new),
  `workers.run_pool`, the pool's unit tests, README.md, and the `delegate` skill's merge step with its retelling in
  `docs/agent-workflow.md`.
- **How:** two reviewers (Sonnet): the code and tests (`tests/`), and the docs and docstrings against the code. No
  tests run. The lead read every quoted line. The reviewer's one probe, the real format of `ioreg`'s line, the lead
  had measured already on 2026-12-06: `ioreg -r -d 1 -w 0 -c IOAccelerator` printed one `"Device Utilization %"=13`,
  with no spaces around `=`, so the parser's fixture holds and this Mac has one GPU entry.
  Notes kept as notes, not findings: `docs/agent-workflow.md`'s step 10 retells the merge step without its condition,
  but defers to the skill by a pointer; README doesn't name the reading's no-reading lines, which the one sentence the
  step asked for leaves out; ROADMAP item 137's row says "in the summary" where the lines come after it, to be
  reworded when the item is checked.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** TST-1245, TST-1246, TST-1247, TST-1248: 4 Low.
- **Suggested order:** all four in one go: three are a line of code or docstring each, one a test.
- **Checked and found fine:** thread safety (the sampler alone writes `readings` and `failures`, read after the
  join; `began` and `ended` are the main thread's); the run can't be held longer than one try, at most
  `IOREG_LIMIT_S`, and `wall` is measured before the join; the attribution's boundaries and the summary tests' figures,
  recomputed by hand; each outcome line's test; typing and lint; the `live-check` skill needs no change; the merge
  step matches the sentence the user approved, and `git branch -d` refusing a squashed branch was measured by the
  developer in a throwaway repository.

### 2026-12-07: the entire branch against main, an Opus round

- **Scope:** `git diff main...selftest-gpu-load -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'` at e3b94b4. Besides
  step 1 and the merge step, it holds the item's close, which got no Sonnet round of its own (small docs): ROADMAP
  item 137 checked with its result, the run's 19 minutes in README.md and `workers.py`'s docstring, and `git
  merge-base` in `reviewer.md` and `analyst.md`.
- **How:** two reviewers (Opus): the code and tests (`tests/`), and the docs and rules against the code and the
  outputs of the 2026-12-07 runs and probes. No tests run. The lead read every quoted line and settled the figures
  against run 1's worker lines: `editor_panels_and_fit` from 0 s to 639 s, `facts` from 639 s to 1105 s, the last
  other worker ending at 407 s.
- **Not verified:** none. The docs reviewer couldn't recompute "the ten checks … hold 49 %": the runner's per-check
  report gave 14265 of 29114 %-s for those ten rows, and the lead read that each edits VIEW3D_SLOW and that the 2D
  shot's check sets no window state.
- **Resolutions assessed:** TST-1245 to TST-1248 hold. TST-1248's Also covered missed ROADMAP item 137's row:
  questioned by TST-1251.
- **Findings:** TST-1249, TST-1250, TST-1251: 3 Low. Both reviewers found TST-1251; merged.
- **Longest chain still growing:** TST-1248 → TST-1251, generation 2.
- **Suggested order:** all three in one go: wording of a docstring and of item 137's row.
- **Unspecified:** whether a checked ROADMAP item's approach text, as the user approved it, is reworded when its
  result shows a phrase was off, or kept with the Done note correcting it. The lead has TST-1251 narrow it, as the
  2026-12-06 log planned. For the user at the convergence report. The user, 2026-12-07: rewording it is fine.
- **Outside the areas, not findings:** `categories.py`'s per-category times (343 s and 196 s, 2026-11-26) and README's
  lifecycle "about 3 minutes, 2026-11-23" carry their dates and conditions. Run 2's one failure is ROADMAP's known
  random failure, `check_designer_stayed_behind`, told to the user.
- **Not worth a fix:** the reader's test pins `ioreg`'s command and timeout but not `text=True`, `capture_output=True`
  or `errors='replace'`; dropping one would print a "the reader raised" line on every run.
- **Checked and found fine:** the sampler's start and stop against step 1, and no reading in `alone.run` or off
  macOS; each outcome line, and the reading counting as no check; each test failing without its code (the first try,
  an exit that doesn't wait out the period, the failure lines' order, the overlap wording, the attribution); `ioreg`'s
  run in the sampler's thread beside `spawn` (both close their descriptors, pipes not inherited); README's 19 and 10
  minutes and its GPU paragraph; `gpu_load.py`'s docstrings; `workers.py`'s lifecycle bullet; the two agent files'
  lists match, and no other list or allow-list holds them.

---

## High

## Medium-high

## Medium

## Low-medium

## Low

- [x] **TST-1245 · A reader that raises anything but `Unread` ends the sampling with no line saying so** · `tests/test_all_tools/gpu_load.py:86-96`, `:118-122` · confirmed · found 2026-12-06 by a reviewer (Sonnet)
  - **Defect.** `Sampler._sample` catches only `Unread`. Any other exception from the reader ends the thread, with a
    traceback only on stderr. If no reading came before, `summary([], {}, began, ended)` returns `''`, so the pool
    prints an empty line. If some came, it prints those, with nothing saying the sampling stopped early. The approved
    step asked for a test of the printed lines "with no samples", and none exists.
  - **Scenario.** A reader raising, say, a `ValueError` at the run's first try: the run ends with a blank line where
    the GPU lines go (`.claude/rules/docs.md`, Outcome lines: "no case prints nothing"). The real `read_ioreg` turns
    every error it knows into `Unread`, so today it takes an unexpected error.
  - **Fix.** Count any exception from the reader in `failures` by its type and message, so every case prints its
    line; a test with a reader that raises another exception.
  - **Resolution: done**.
    - **Test:** `test_selftest_gpu_load.py::test_a_failed_try_is_counted_by_its_reason_and_the_sampling_goes_on[another
      error]`, a reader raising ValueError on its first try, failed with "a try after the failed one": the sampling had
      ended. `test_selftest_pool.py::test_the_pool_reads_the_gpu_through_its_reader_until_the_run_ends_and_no_load_fails_nothing[another
      error]` failed too: the pool printed no GPU line.
    - **Cause:** `Sampler._sample` caught only `Unread`, so any other error from the reader ended the daemon thread,
      which has no caller to raise to.
    - **Fix:** `_sample` catches `Exception`. `Unread` keeps its message, and any other error counts in `failures` as
      `the reader raised <Type>: <message>`, which the summary prints on its own line. The sampler tries once as it
      enters, and every try now ends as a reading or a counted failure, so the summary is never empty: "no samples" is
      every try failing, tested by `test_with_no_reading_the_summary_says_why_and_lists_no_category`.
    - **Also covered:** the other sampling threads, `window_server.FrontWatch` and `popups.PopupWatch`, have the same
      shape but call functions that turn each failure they know into a value, and feed checks that fail when their
      samples run short. Not changed.

- [x] **TST-1246 · No test pins that the sampler reads until the unit suite has ended** · `tests/unit/test_selftest_pool.py:528-617` · confirmed · found 2026-12-06 by a reviewer (Sonnet)
  - **Defect.** `gpu_load.py`'s docstring says the parent reads "until its workers and the unit suite have ended", as
    the step asked ("stops it after `unit_proc.wait()`"). The pool tests check only `['enter', 'exit']` on the fake
    sampler, so a `with` narrowed to `schedule(...)` alone passes every test.
  - **Scenario.** A later edit moves `unit_proc.wait()` out of the `with`: the readings taken while the unit suite
    finishes are lost and the docstring is false, with every test passing.
  - **Fix.** The unit fake's `wait` records its own event, and the test asserts `['enter', 'unit ended', 'exit']`.
  - **Resolution: done**.
    - **Test:** `test_selftest_pool.py::test_the_pool_prints_each_categorys_gpu_load_after_the_wall_time_and_counts_no_check`
      now asserts `['enter', 'unit ended', 'exit']`, the unit suite's fake `wait` recording its event. The code was
      right, so the test was seen failing on a mutation moving `unit_proc.wait()` out of the `with`:
      `['enter', 'exit', 'unit ended']`.
    - **Cause:** nothing pinned the docstring's "until its workers and the unit suite have ended".
    - **Fix:** the test; no code changed.
    - **Also covered:** the exit when the run raises is pinned by
      `test_the_pool_stops_reading_the_gpu_when_a_workers_start_raises`.

- [x] **TST-1247 · `spawn`'s docstring still calls it the pool's one way to start a process** · `tests/test_all_tools/workers.py:183-184`, `:46-47` · confirmed · found 2026-12-06 by a reviewer (Sonnet)
  - **Defect.** "The pool's one way to start a process (a worker, the unit suite)." The pool's parent now also starts
    `ioreg`, through `gpu_load.read_ioreg` and `subprocess.run`, which `spawn`'s refusal under pytest doesn't guard.
    What keeps the unit tests from starting it is `selftest_fakes.pool()` replacing `workers.gpu_reading`.
  - **Scenario.** A reader of `spawn` or of the docstring's "No unit test starts a real run" takes every process of
    the pool as refused under pytest; a pool test that skips `pool()` would run the real `ioreg`, harmless and
    read-only, with no refusal.
  - **Fix.** Narrow both sentences: `spawn` starts the workers and the unit suite; `ioreg` goes through
    `gpu_load.read_ioreg`, which the unit tests replace (`workers.gpu_reading`).
  - **Resolution: done**. Narrowing the claim is the fix; no new test.
    - **Cause:** `spawn`'s docstring and the bullet "No unit test starts a real run" predate the reading, which starts
      `ioreg` through `subprocess.run`.
    - **Fix:** `spawn`: "The pool's way to start a worker or the unit suite". The bullet adds that `ioreg` goes through
      neither, the pool's unit tests replacing the reader (`gpu_reading`).
    - **Also covered:** `test_under_pytest_a_real_process_start_is_refused`'s comment and assertion message said the
      same; both narrowed. Its assertion, one `subprocess.Popen(` in `workers.py`, still holds.

- [x] **TST-1248 · The docs say the reading tells each category's own load, where it reads the whole GPU** · `tests/test_all_tools/workers.py:40-43`, `README.md:270-271`, `tests/test_all_tools/gpu_load.py:10-11` · confirmed · found 2026-12-06 by a reviewer (Sonnet)
  - **Defect.** `workers.py`: "the reading tells which categories load it", with no `--workers 1`, where with several
    workers the printed lines themselves say the figures overlap. README and `gpu_load.py`: "With `--workers 1`, each
    category's figure is its own load". The reading is the whole GPU's (`gpu_load.py:6`), and with `--workers 1` the
    unit suite still runs beside each category unless `--no-unit`, and whatever else the Mac draws counts too.
  - **Scenario.** A reader sees "62 % average … lookup" from a `--workers 1` run and takes it for that category's
    Designer alone. It is the GPU's load while that category ran.
  - **Fix.** Narrow the three sentences: with `--workers 1` (and `--no-unit`), each category's figure is the GPU's load
    while it ran with no other category beside it; the workers.py sentence names `--workers 1`.
  - **Resolution: done**. Narrowing the claim is the fix; no new test.
    - **Cause:** the three docs called each category's figure "its own load", where a reading is the whole GPU's.
    - **Fix:** `workers.py`'s bullet, `gpu_load.py`'s docstring and README now say a reading is the whole GPU's load,
      whatever else the Mac draws included, and that with `--workers 1 --no-unit` each category's figure is the GPU's
      load while it ran with no other part of the run beside it.
    - **Also covered:** no other doc says "own load" or describes `--workers 1`'s figures.
  - Questioned by TST-1251 (2026-12-07)

- [x] **TST-1249 · `workers.py`'s docstring gives the two long categories' reading counts as their times** · `tests/test_all_tools/workers.py:9` · confirmed · found 2026-12-07 by a reviewer (Opus)
  - **Defect.** "editor_panels_and_fit (617 s) and facts (443 s) took nearly all of that time, one after the other".
    617 and 443 are the readings the GPU summary credited to them in the run of 2026-12-07 (the lead's brief gave them
    as seconds). The same run's worker lines say 639 s (from 0 s to 639 s) and 466 s (from 639 s to 1105 s).
  - **Scenario.** A reader who plans around a suite's length takes 617 s for `editor_panels_and_fit`'s worker, which
    took 639 s.
  - **Fix.** 639 s and 466 s, the workers' times with Designer's launch and quit. "Nearly all" still holds: 1105 of
    1128 s.
  - **Resolution: done**. Narrowing the claim is the fix; no new test.
    - **Cause:** the docstring gave the GPU summary's reading counts for the two categories as their workers' seconds.
    - **Fix:** `workers.py`'s docstring now gives 639 s and 466 s, the workers' times in run 1.
    - **Also covered:** README's categories table, whose "about 10 minutes" for `editor_panels_and_fit` came from 617,
      now says about 11 minutes (639 s). No other 617 or 443 is used as a time.
- [x] **TST-1250 · ROADMAP item 137's result says more than its readings show** · `ROADMAP.md:135` (item 137's Done note) · confirmed · found 2026-12-07 by a reviewer (Opus)
  - **Defect.** Five sentences against their sources (the lead's brief gave the figures and most of the wording):
    - "each reaches 100 % alone" (run 2, `--workers 1 --no-unit`: `facts`' peak 100 %) and "`facts` never reaches
      90 %" (the reading per check, a run of its own: peak 82 %) stand side by side, without saying they are two runs;
    - "the Designers beside them add almost nothing": in the usual run, `facts`' worker ran from 639 s to 1105 s,
      after every other worker had ended (the last at 407 s), so nothing ran beside it. Only `editor_panels_and_fit`'s
      47.7 % against 49.1 % supports the sentence;
    - "only `editor_panels_and_fit` and `facts` load the GPU": in run 2 other categories peaked at 88 % (`measure`),
      78 % (`lifecycle`) and 75 % (`render`), though they averaged 2.7 to 10.5 %;
    - "at 41 to 49 % in a 306 x 357 3D view": those are the floated view's readings. Docked at the same size, the
      self-test's layout, the Pathtracer read 37 to 41 %;
    - "Both full suites read a peak of 100 % and an average of 44.1 %" reads as both runs, where run 2 averaged
      22.7 %. The figures are the usual run's, the unit suite and the self-test together.
  - **Scenario.** A later reader of item 137 (the approved step 3: a part that doesn't go ahead is written in its
    result "with the reading that decided it") takes `facts` for a category that never fills the GPU, or reads that
    Designers side by side were shown harmless beside both categories.
  - **Fix.** Narrow each sentence to its source: name the two runs; the "beside them" sentence to
    `editor_panels_and_fit`, saying `facts` ran alone in the usual run too; "load the GPU for long", with the others'
    bursts; 37 to 49 %; "the usual run (both suites at once)". The decisions on parts 2 and 3 don't change.
  - **Resolution: done**. Narrowing each sentence is the fix; no new test.
    - **Cause:** the result blended three runs and two of the probe's layouts.
    - **Fix:** item 137's Done note names each run: the usual run (both suites at once), the run with `--workers 1
      --no-unit` (the two categories loaded the GPU for long, each peaking at 100 %; the others' bursts up to 88 %),
      and a third run per check (`facts` peaking at 82 %). The "beside" sentence is narrowed to
      `editor_panels_and_fit`, with `facts` running after every other worker had ended. The probe reads 37 to 49 %.
      The conclusion is narrowed to `editor_panels_and_fit`'s 100 % moments. The note's "Part 1" sentence, which the
      approach now says (TST-1251), is cut, so the row is about as long as before.
    - **Also covered:** none of the five old wordings is left outside REVIEW.md and PLAN.md. `workers.py`'s "During
      both full suites … 100 % busy (2026-12-06)" tells the incident of that day, when both suites ran, and holds.
- [x] **TST-1251 · ROADMAP item 137's plan keeps "in the summary" and "each category's own load"** · `ROADMAP.md:135` (item 137's approach, before its Done note) · confirmed · follows TST-1248, generation 2 · found 2026-12-07 by two reviewers (Opus, Opus)
  - **Defect.** Part (1) still reads "with its peak and average in the summary" and "A run with `--workers 1` then
    gives each category's own load". The lines print after the summary, which the 2026-12-06 review log noted, to be
    reworded when the item is checked. TST-1248 narrowed "own load" in the other docs; its Also covered said no other
    doc says it, and missed this row.
  - **Scenario.** A reader of the checked item runs `--workers 1` without `--no-unit` and takes each figure for the
    category's own load, where the unit suite ran beside it and a reading is the whole GPU's.
  - **Fix.** Narrow the two phrases: "after the summary", and with `--workers 1 --no-unit`, the GPU's load while each
    category ran alone. Generation 2: narrowing is the fix.
  - **Resolution: done**. Generation 2: narrowing is the fix; no new test.
    - **Cause:** the approach kept the plan's wording after the readings showed otherwise, and TST-1248's search
      missed this row.
    - **Fix:** part (1) now reads "with its peak and average after the summary. A run with `--workers 1 --no-unit`
      then gives the GPU's load while each category runs alone."
    - **Also covered:** "own load" and "in the summary" are left only in unrelated text (`scene3d.py`, `state3d.py`,
      `runner.md`'s failing lines).
