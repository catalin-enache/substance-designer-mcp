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

**Last used:** PLG-45, SRV-385, HLP-395, INS-94, TST-1381, AGT-158.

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
| Low-medium | 0 | 2 |
| Low | 0 | 31 |
| **Total** | **0** | **33** |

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
| 2026-12-15, `sweep_param`'s reference built (step 2) | Opus (developer) | 1 | 2 [2 Low] | 2 [2 Low] | 318,603 | 22 min |
| 2026-12-15, ties, SRV-365 and SRV-366 fixed (step 2) | Opus (developer) | 1 | 0 | 0 | 58,937 | 11 min |
| 2026-12-15, the first review (step 2) | Sonnet | 1 | 4 [4 Low] | 4 [4 Low] | 177,692 | 9 min |
| 2026-12-15, the first review's fixes (step 2) | Opus (developer) | 1 | 0 | 0 | 31,166 | 5 min |
| 2026-12-15, `fit_to_reference` built (step 4) | Opus (developer) | 1 | 0 | 0 | 605,276 | 57 min |
| 2026-12-15, the first review (step 4) | Sonnet | 2 | 9 [2 Low-medium, 7 Low] | 9 [2 Low-medium, 7 Low] | 494,586 | 15 min |
| 2026-12-15, the first review's probes (step 4) | settling | 1 | 0 | 0 | 100,233 | 8 min |
| 2026-12-15, the first review's fixes (step 4) | Opus (developer) | 1 | 0 | 0 | 101,592 | 21 min |
| 2026-12-15, the second review (step 4) | Sonnet | 1 | 2 [2 Low] | 2 [2 Low] | 218,468 | 11 min |
| 2026-12-15, the version that passed built in, `region`, the second review's fixes (step 6b) | Opus (developer) | 1 | 0 | 0 | 165,793 | 44 min |
| 2026-12-15, the third review (step 6b) | Sonnet | 1 | 7 [7 Low] | 7 [7 Low] | 237,987 | 12 min |
| 2026-12-15, the third review's fixes and the docs (steps 6b and 7) | Opus (developer) | 1 | 0 | 0 | 57,803 | 10 min |
| 2026-12-15, the fourth review (the entire branch) | Opus | 2 | 8 [8 Low] | 8 [8 Low] | 563,223 | 8 min |
| 2026-12-15, the fourth review's fixes (the entire branch) | Opus (developer) | 1 | 0 | 0 | 189,162 | 25 min |
| **Total** | | **16** | **32 [2 Low-medium, 30 Low]** | **32 [2 Low-medium, 30 Low]** | **3,320,521** | **258 min** |

## Review log

### 2026-12-15: the entire branch against main

- **Scope:** `git diff main...2f37cf9 -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`.
- **How:** two reviewers (Opus), one for the code and docs, one for the tests. No tests run. The lead settled their
  suspicions by reading. Three margins that reading can't settle were printed by the developer with the
  fixes, and none is tight: 25 of 27 (at least 20), 24 of 24 (at least 18), 0.018 (under 0.05).
- **Not verified:** Esc in Claude Code, as in step 4's entry.
- **Resolutions assessed:** SRV-365 to SRV-380 and TST-1370 to TST-1378 hold. SRV-379's message is questioned.
- **Findings:** SRV-381 to SRV-385 and TST-1379 to TST-1381, 8 Low. SRV-385 is older than the branch.
- **Suggested order:** as numbered.
- **Not worth a fix:** a warning that a parameter may not be back when Designer was closed between two jobs, which errs
  on the safe side.
- **Simplifications:** the region check's sweep and search over the whole output (13 computes, about 15 s) add nothing;
  a hand-made copy of `a_colour_to_fit`; a parameter of `_holed` never passed.
- **Unspecified:** nothing new.
- **Checked and found fine:**
  - nothing found that loses or changes the user's work, or says that a parameter is back when that isn't known;
  - no simpler design that does the same; imports go one way, and one loop serves both tools;
  - no box that was right before is refused;
  - the figures in the docs don't contradict each other; nothing is tied to macOS;
  - the expected values of the unit tests, recomputed by hand;
  - the two cancel checks don't depend on timing closely, and every check cleans up after itself;
  - no older test was weakened.


### 2026-12-15: step 6b, the colour-aware score, the hue on a circle, the warning and `region`

- **Scope:** `git diff 7b41179 2cba2e1 -- . ':(exclude)PLAN.md' ':(exclude)ROADMAP.md'`.
- **How:** one reviewer (Sonnet). No tests run. The lead settled its eleven suspicions by reading, and SRV-375's figure by
  computing it.
- **Not verified:** none new.
- **Resolutions assessed:** SRV-374 holds. TST-1377 holds for its check, and is questioned on a docstring.
- **Findings:** SRV-375 to SRV-380 and TST-1378, 7 Low. The longest chain is of generation 3, and only about a docstring.
- **Suggested order:** as numbered.
- **Not worth a fix:** the score reads every fifth pixel or so of a large image, and a pattern that repeats at just that
  step both ways is read along one diagonal. The common periods, powers of two, are read evenly.
- **Simplifications:** a fallback in `_lost_colour` for a try without a score, which the closest one never is.
- **Unspecified:**
  - whether the thresholds 0.02 and 0.05 fit a mean over six figures;
  - a graph input that drives a hue isn't known as one. The helper's docstring says so.
- **Checked and found fine:**
  - the region is cut before the NaN test, the tones, the colourfulness, the tiles and the channel figures;
  - every parameter is back after a region refused once the size is known, and the text says so;
  - `sweep_param` without a reference and a region gives what it gave;
  - two hues, an int beside a hue, ranges under one turn;
  - no "R, G and B" alone is left where the score is described.


### 2026-12-15: step 4, the fixes

- **Scope:** `git diff 0809224 7b41179 -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer (Sonnet). No tests run. The lead settled its two suspicions by reading.
- **Not verified:** none new. Esc in Claude Code stays as in the entry below.
- **Resolutions assessed:** SRV-370 to SRV-373 and TST-1371 to TST-1376 hold. SRV-370's and SRV-373's are questioned on
  one point each.
- **Findings:** TST-1377 and SRV-374, 2 Low. The longest chains are of generation 2.
- **Suggested order:** as numbered.
- **Unspecified:**
  - whether a tool's schema may hold a `$ref`, as this one's does for a parameter: only a real client shows it;
  - whether a library that comes with `mcp` and is imported directly (`anyio`, `pydantic`) goes in `requirements.txt`.
- **Checked and found fine:**
  - the cancellation passes every handler above the loop, and nothing is left behind when it does;
  - no call accepted before the strict types is refused now, and the refusals name the wrong key;
  - each new test fails without what it guards, TST-1377's apart.


### 2026-12-15: step 4, `fit_to_reference`

- **Scope:** `git diff 2edf197 0809224 -- . ':(exclude)PLAN.md'`.
- **How:** two reviewers (Sonnet), one for `mcp_server/`, one for the tests and README, each given the step's text as
  the user approved it and the later change of 4.3, quoted whole. No tests run. The lead settled the suspicions by
  reading the lines each quotes. A runner settled four points on a copy of the code, without Designer.
- **Not verified:** that Claude Code tells the server when the user presses Esc (SRV-373). The probe sent MCP's
  cancellation notification itself. Only the user can press Esc in this session: a search interrupted a few seconds
  in, then `designer_status`, would show it.
- **Resolutions assessed:** none in scope.
- **Findings:** TST-1371 and SRV-373, 2 Low-medium; SRV-370 to SRV-372 and TST-1372 to TST-1376, 8 Low.
- **Suggested order:** SRV-373, TST-1371, then as numbered.
- **Settled as no defect:**
  - the margins of the search's unit tests: none is within 25% of its limit;
  - a current value far outside its range: no effect up to 1,000 times the range, and the search stops helping only
    past 10,000 times.
- **Not worth a fix:**
  - a job that returns neither a try nor an error would make the loop go on: no way to it was found;
  - the first try of an inherited `$` parameter is its value made Absolute, not inherited.
- **Not findings:** ROADMAP row 39's "38 tools" is updated with the branch's docs (step 7).
- **Unspecified:** whether 4.7's "known values found again" means the values or the tones. The live check asks for the
  tones, as the tool promises, and a unit test for the values.
- **Checked and found fine:**
  - the put-back of several parameters after an error or an abort at any line, and one that fails alone;
  - `sweep_param`'s behaviour and texts through the shared loop;
  - rounding, ranges of a few ints, duplicates, NaN, tries all alike, a singular system;
  - another agent's edit between two jobs is kept; a deleted node ends the search with nothing changed;
  - the older tests changed for the shared loop check as much as before;
  - the live checks clean up on failure, and the cancel check has a wide margin.


### 2026-12-15: step 2, `sweep_param` takes a reference

- **Scope:** `git diff 6ec4cc3 8781063 -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer (Sonnet), given the step's text as the user approved it, quoted whole. No tests run. The lead
  settled its six suspicions by reading. One is wrong: the live check's `rotation` 2 is half a turn, as its docstring
  says (`gradient_linear_1.sbs` in Designer's packages: 0, 1, 2, 3 for 0, 90, 180 and 270 degrees).
- **Not verified:** none.
- **Resolutions assessed:** SRV-365 and SRV-366 hold.
- **Findings:** SRV-367 to SRV-369 and TST-1370, 4 Low.
- **Suggested order:** as numbered.
- **Not findings:** README's and GUIDE.md's lines on `sweep_param`, and ROADMAP row 118, are updated in a later step of
  the branch. Ties compared at 3 decimals can hold two values on either side of a threshold, which misleads no one.
- **Unspecified:**
  - `sweep_param` has no region of the node's output, as `compare_to_reference` has: one strip of a trim sheet can't be
    scored against a photo. The lead brings it to the user.
  - The node's own transparent pixels count in the score, as they do in `compare_to_reference`.
  - Whether the thresholds 0.02 and 0.05, made for the luma's distance, fit the mean over R, G and B.
- **Checked and found fine:**
  - without a reference, the text, the tiles' order and labels, and the warnings are the same as before the move;
  - every refusal of a reference comes before anything is sent to Designer;
  - the score of each pairing: colour, grey, grey with alpha, transparent pixels, a region;
  - a value whose output holds NaN is never the closest, and the test fails without the guard;
  - the live checks would fail if the region were ignored or the parameter not put back.


---

## High

## Medium-high

## Medium

## Low-medium

- [x] **TST-1371 · The line that says a job set something is tested only against a fake that prints it** · `tests/unit/test_fit.py:62` · confirmed · found 2026-12-15 by a reviewer (Sonnet)
  - **Defect.** `fit_to_reference` says "every parameter is back as it was" when the last job's text has no `TRYING` line,
    as the helper prints it before its first change (`designer_helpers/sweep.py:225`). Only `test_fit.py`'s fake prints
    it in a test. `test_put_backs.py`, which runs the real helper, looks for neither `TRYING` nor the ` to ` that the
    server wants in a `restored` line.
  - **Scenario.** A later change drops the line, or prints it after the first set. A job then fails to put a parameter
    back, the server takes it for a job that changed nothing, and the user is told that every parameter is back. No test
    fails.
  - **Fix.** Pin both lines on the real helper: `TRYING` before the first change, none when a job is refused before it,
    and `restored <node>.<param> to `.
  - **Resolution: done**.
    - **Test.** `test_put_backs.py` runs the real helper and gives what it prints to the server's `_not_back`, at every abort
      point and for a job refused early. With the line dropped, printed after the first set or before the refusals, or
      `restored` worded otherwise, it fails.
    - **Cause.** Only the fake's lines were checked.
    - **Fix.** Tests only.
    - **Also covered.** The exact `restored <node>.<param> to `.
- [x] **SRV-373 · A search goes on in Designer after its call is interrupted** · `mcp_server/server_tools/fit.py:334` · measured · found 2026-12-15 by a reviewer (Sonnet)
  - **Defect.** The server runs a tool in a worker thread that a client's cancellation doesn't stop. A search then sends
    its remaining jobs, up to 5 more, and its result is dropped. Measured on a scratch server: a tool of ten turns,
    cancelled after 2.5 s, ran all ten. With `anyio.from_thread.check_cancelled()` after each turn it stopped at the
    third, and the server answered the next call in both cases.
  - **Scenario.** The user presses Esc a few seconds into a search. Designer goes on computing for up to a minute, its
    window frozen, and the next call waits behind it.
  - **Fix.** Check for the cancellation before each job. Called outside such a thread, as the unit tests call tools,
    `check_cancelled()` raises a `RuntimeError`, which the check has to allow for.
  - **Resolution: done**.
    - **Test.** `test_a_call_the_client_cancelled_sends_no_other_job` failed with 4 jobs sent for 1. Live,
      `check_a_search_the_client_cancels_sends_no_other_job` failed with 2 batches, then passed with 1 and the parameter
      back.
    - **Cause.** A client's cancellation doesn't stop the worker thread, and nothing looked for one.
    - **Fix.** `_stop_if_the_client_cancelled()` (`fit.py`), before each batch. The batch running still finishes, up to
      about 13 s.
    - **Also covered.** This loop only: a tool such as `set_link_display` must not stop between two of its jobs.
  - Questioned by TST-1377 (2026-12-15).

## Low

- [x] **SRV-365 · `compare_to_reference` refuses a fully transparent reference only after Designer has worked** · `mcp_server/server_tools/compare.py:252` · confirmed · found 2026-12-15 by the developer (Opus)
  - **Defect.** `_opaque`, which refuses a reference with no opaque pixel, runs in `_compare_report`, after
    `_node_pixels` has had Designer compute the node. `_load_reference` checks the rest before Designer is reached, so
    that a refused reference costs Designer nothing (SRV-236).
  - **Scenario.** A cut-out PNG with the wrong `reference_region`, its pixels all transparent there: Designer computes
    the node, over a second, adds an undo step, and the call then fails with "the reference is fully transparent".
  - **Fix.** Refuse it where the reference is read, before anything is sent to Designer.
  - **Resolution: done**.
    - **Test.** `test_compare.py::test_a_refused_reference_sends_nothing_to_designer`, cases `transparent` and
      `transparent region`. Both failed with "no pixel data", as the node had been asked for first, then passed.
    - **Cause.** `_opaque` ran only in `_compare_report`, after `_node_pixels`.
    - **Fix.** `_load_reference` calls it on the part of the image read. The message is the same.
    - **Also covered.** `sweep_param` reads its reference through `_load_reference` too. `analyze_reference` uses no
      Designer.
- [x] **SRV-366 · `compare_to_reference` gives a verdict on a node whose output holds NaN** · `mcp_server/server_tools/compare.py:120` · confirmed · found 2026-12-15 by the developer (Opus)
  - **Defect.** `_compare_report` doesn't look for non-finite pixels in the node's output. The numbers come out as NaN,
    every comparison with a threshold fails, and the verdict reads "luma distributions: different (EMD nan; ...)".
    SRV-231 refused such pixels in the reference only.
  - **Scenario.** A node at a 32-bit float format with one NaN pixel, whose other pixels match the reference: the agent
    reads "different" and goes on changing a material that matches.
  - **Fix.** Say how many pixels are non-finite and give no verdict, as `sweep_param` does for a value.
  - **Resolution: done**.
    - **Test.** `test_compare.py::test_a_node_holding_non_finite_pixels_is_shown_but_not_compared`, for NaN and infinite
      pixels, with and without `aligned`: all 4 failed with "EMD nan", then passed. Live,
      `check_nan_pixels_get_no_score_and_no_verdict` failed with "different (EMD nan; ...)", then passed.
    - **Cause.** `_compare_report` never looked for non-finite pixels in the node's output.
    - **Fix.** It counts them and returns before any figure: "no comparison: the node's output holds N non-finite
      pixels", with the advice to give a `region` without them. The images are still shown.
    - **Also covered.** A `region` that leaves them out is compared as usual. `aligned` gives the same line and no
      difference tile. The histogram draws the finite values. `check_tiling` was fixed in SRV-363.

- [x] **SRV-367 · The closest line says no value tried matches when one tried had no score** · `mcp_server/server_tools/sweep.py:86` · confirmed · found 2026-12-15 by a reviewer (Sonnet)
  - **Defect.** When the closest score is "different", the line adds "so no value tried matches the reference". A value
    whose output holds NaN has no score, so the code doesn't know whether it matches.
  - **Scenario.** Value 1 gives the reference's image but for one NaN pixel, and value 3 is far off. The last line reads
    "p = 3 ...: different, so no value tried matches the reference", and the agent gives up on value 1.
  - **Fix.** Say "no value scored matches" when a value tried has no score.
  - **Resolution: done**.
    - **Test.** Six cases of `tests/unit/test_sweep.py` failed first, five with "no value tried matches" where "no value
      scored matches" is right. Two rows had pinned the old wording, and three others checked only the line's start.
    - **Cause.** `_closest_line` got only the values with a score.
    - **Fix.** It gets the number of values asked for too, and says "tried" only when every one has a score.
    - **Also covered.** A sweep stopped partway: the value it stopped on has no score. The line for no score at all now
      says "every output computed holds NaN or infinite pixels".
- [x] **SRV-368 · `layout: str` where `PixelLayout` fits** · `mcp_server/server_tools/compare.py:59` · confirmed · found 2026-12-15 by a reviewer (Sonnet)
  - **Defect.** `_channels` and `_compare_channels` (`compare.py`), `_channel_summary` (`sweep.py`) and
    `_channel_names` (`measure.py`) take the layout as a `str`, though `PixelLayout` names its two values and their
    callers hold one (`.claude/rules/python.md`, The most specific type that fits).
  - **Scenario.** A mistyped layout, such as 'RGB', passes mypy and is read as grey.
  - **Fix.** Type the four parameters as `PixelLayout`.
  - **Resolution: done**.
    - **Test.** mypy on a scratch file passing 'RGB' to the four functions: no error before, 5 after.
    - **Cause.** The parameters were typed `str`.
    - **Fix.** `PixelLayout` in all four.
    - **Also covered.** No `layout: str` is left in `server_tools/`.
- [x] **SRV-369 · Two module docstrings say the sweep's distance is `compare_to_reference`'s** · `mcp_server/server_tools/compare.py:2`, `mcp_server/server_tools/sweep.py:2` · confirmed · found 2026-12-15 by a reviewer (Sonnet)
  - **Defect.** `compare_to_reference` takes its verdict from the luma alone. `sweep_param` scores the mean over R, G
    and B when both images are colour. Only the distance per channel and the words are shared.
  - **Scenario.** A flat grey node against a colour of the same luma: `compare_to_reference` says "close", and
    `sweep_param` "different". A maintainer who trusts the docstrings looks for a bug.
  - **Fix.** Say what is shared and what differs. `image_reading.py`'s docstring names the tools that read a reference:
    add `sweep.py`.
  - **Resolution: done**.
    - **Test.** None, as only docstrings change. The scenario was run: `compare_to_reference`'s report says "close (EMD
      0.000)", and the sweep's score is 0.404.
    - **Cause.** The docstrings said the whole distance was shared.
    - **Fix.** Both say what is shared and what differs, and `image_reading.py` names `sweep.py`.
    - **Also covered.** `sweep_param`'s docstring says that values are named together when their differences print the
      same.
- [x] **TST-1370 · No test sends a grey reference with alpha through the sweep's score** · `tests/unit/test_sweep.py` · confirmed · found 2026-12-15 by a reviewer (Sonnet)
  - **Defect.** The code is right by reading. Only `_compare_report` is tested with a grey image with alpha, the kind
    of reference that once lost its alpha (SRV-9).
  - **Scenario.** A later change of `_tones` counts the transparent pixels of a grey PNG, and no test fails.
  - **Fix.** A case with a half transparent LA image in the sweep's test of transparent pixels.
  - **Resolution: done**.
    - **Test.** `test_the_references_transparent_pixels_are_left_out`, its new `grey` case. With the alpha ignored for grey
      references in `_tones`, it alone failed, then passed with the code put back.
    - **Cause.** Only `_compare_report` was tested with such an image.
    - **Fix.** The case, and `tests/unit/image_files.py`'s helpers take a grey image with alpha.
    - **Also covered.** With the alpha ignored for every reference, the `colour` case fails too.

- [x] **SRV-370 · `fit_to_reference`'s description leaves out three things an agent needs** · `mcp_server/server_tools/fit.py:317` · confirmed · found 2026-12-15 by a reviewer (Sonnet) and the lead (Opus)
  - **Defect.** It says that the result gives the best values, their ops and a third image, which isn't so when nothing
    tried is closer than the current values. It says that each 10 tries are an undo step, not that `undo_edits` reaches
    only the newest 25. And it doesn't say that narrower ranges do better in as many tries (0.023 over 0 to 1, 0.005 over
    half of it, in 20 tries).
  - **Scenario.** An agent makes an edit, runs seven searches, and `undo_edits` refuses: its edit is below 28 steps.
  - **Fix.** Say the three, shortly, and that the current values are the first try.
  - **Resolution: done**.
    - **Test.** `test_the_description_says_how_far_undo_edits_reaches_past_a_search` failed first. That narrower ranges
      usually come closer has a test on made-up tones: for at least 20 of 27 targets.
    - **Cause.** The description was written for a full search that finds something closer.
    - **Fix.** It says the three, and that the current values are tried first.
    - **Also covered.** The 10 and the 25 in it are tied to the code's batch size and to Designer's limit.
  - Questioned by SRV-374 (2026-12-15).
- [x] **SRV-371 · Three types of the new tool are wider than known** · `mcp_server/server_tools/core.py:653`, `mcp_server/server_tools/fit.py:64`, `:299` · confirmed · found 2026-12-15 by a reviewer (Sonnet)
  - **Defect.** `CONTROLS` is a `Counter[str]`, though its keys are 'cancel' and 'status'. A parameter's kind is a `str`,
    though it is 'float' or 'int'. `parameters` is a list of `JsonObject`, though its four keys are known
    (`.claude/rules/python.md`, The most specific type that fits).
  - **Scenario.** `CONTROLS['cancle']` passes mypy, and a search never sees a cancel. The tool's schema doesn't show an
    agent the four keys: only the description's example does.
  - **Fix.** `Literal` for the first two, and a `TypedDict` for a parameter, if the refusals stay as clear.
  - **Resolution: done**.
    - **Test.** mypy now refuses `CONTROLS['cancle']`. Five wrong shapes of a parameter, sent as a client's call, failed
      on the old texts, and a test checks the schema.
    - **Cause.** The types were the widest that worked.
    - **Fix.** `Literal` for the first two. A strict `TypedDict` for a parameter: the code is shorter, and pydantic's
      refusal names the wrong key and value, though it is longer.
    - **Also covered.** An unknown key, `"0"` and `true` as a number are refused, which pydantic takes by default.
- [x] **SRV-372 · A search stopped by a refused job loses the line that names the output scored** · `mcp_server/server_tools/fit.py:360` · confirmed · found 2026-12-15 by a reviewer (Sonnet)
  - **Defect.** The note on which output was scored is read from the last job's text. A job refused before its first try
    has none.
  - **Scenario.** A view node with several outputs, no `output` given, and a node deleted after the first job: the result
    gives the best values, and not which output they match.
  - **Fix.** Keep the note of the first job that has one.
  - **Resolution: done**.
    - **Test.** `test_the_line_saying_which_output_was_taken_is_kept`, its case `its last job refused`, failed without
      the line.
    - **Cause.** The note was read from the last job's text.
    - **Fix.** The first note found is kept.
    - **Also covered.** `sweep_param` runs one job, so it isn't affected.
- [x] **TST-1372 · No test checks the values and ops of a search stopped partway** · `tests/unit/test_fit.py:335` · confirmed · found 2026-12-15 by a reviewer (Sonnet)
  - **Defect.** The tests of a stopped search check its first, second and last lines. The plan's "the result gives the
    best values so far" has no test on the lines that give them.
  - **Scenario.** A change that leaves the parameters' lines and the ops out of a stopped search's result passes.
  - **Fix.** Check both in the test of a job stopped partway.
  - **Resolution: done**.
    - **Test.** The test of a job stopped partway checks the parameters' lines and the ops against the best of the 13
      tries made. With those lines left out, it fails.
    - **Cause.** Only a full search's lines were checked.
    - **Fix.** Tests only.
    - **Also covered.** None.
- [x] **TST-1373 · No test shows that `output` reaches the helper** · `tests/unit/test_fit.py:53` · confirmed · found 2026-12-15 by a reviewer (Sonnet)
  - **Defect.** The unit tests' fake drops the view node and the output it is given, and the live check names the only
    output of its node.
  - **Scenario.** A change that sends no output scores a node's default output instead of the one asked for, and no test
    fails.
  - **Fix.** The fake keeps both arguments, and a test checks them.
  - **Resolution: done**.
    - **Test.** The fake keeps the view node and the output, and a new test checks both. With the output not sent, it
      fails with `('v', None)`.
    - **Cause.** The fake dropped them.
    - **Fix.** Tests only.
    - **Also covered.** The view node. The live check still names its node's only output.
- [x] **TST-1374 · The abort test of several parameters has none whose inheritance changes** · `tests/unit/test_put_backs.py:154` · confirmed · found 2026-12-15 by a reviewer (Sonnet)
  - **Defect.** It checks that each inheritance is back, but none of its three parameters is made Absolute, so that part
    passes whatever the code does. Only the sweep's test changes one, with a single parameter.
  - **Scenario.** A change that puts back the inheritance of the first parameter only passes.
  - **Fix.** A parameter made Absolute among them.
  - **Resolution: done**.
    - **Test.** The abort test has four parameters, the third made Absolute. With only the first one's inheritance put
      back, it fails.
    - **Cause.** None of the three had its inheritance changed.
    - **Fix.** Tests only.
    - **Also covered.** None.
- [x] **TST-1375 · No test holds that the points tried are kept apart** · `tests/unit/test_tone_search.py` · measured · found 2026-12-15 by a reviewer (Sonnet)
  - **Defect.** `next_points`' docstring says that its points are kept a little apart. With the rule taken out, all 16
    tests pass. The rule makes no difference on the lead's two stand-in materials either (median 0.0162 with it and
    0.0169 without, 0.0093 and 0.0091).
  - **Scenario.** A change loses the rule, and the docstring goes on promising it.
  - **Fix.** A test of the distance between the points of a batch. The rule stays: the search passed in Designer with it.
  - **Resolution: done**.
    - **Test.** A test of the distance between a batch's points. With the rule out, it fails for the first batch after the
      spread. Its case of a later batch holds only that later batches lie closer together.
    - **Cause.** The rule came with the search and had no test.
    - **Fix.** Tests only.
    - **Also covered.** None.
- [x] **TST-1376 · Three starts of the search's test give the same figures** · `tests/unit/test_tone_search.py:60` · measured · found 2026-12-15 by a runner's probe (Sonnet)
  - **Defect.** The 9 cases are 3 targets with 3 starts each. The start is never the best try, so the 3 cases of a target
    give identical numbers. No test searches 4 parameters, the most the tool takes.
  - **Scenario.** Six of the nine cases add time and test nothing more.
  - **Fix.** One start per target, outside its range for one of them, and a case with 4 parameters.
  - **Resolution: done**.
    - **Test.** Four cases instead of nine: three targets with one start each, one of them outside its range, and one
      with 4 parameters, which fails with one of the spread's four primes taken out.
    - **Cause.** The starts were added before it was known that the start is never the best try.
    - **Fix.** Tests only.
    - **Also covered.** None.
- [x] **TST-1377 · The live check of an interrupted search can pass with the search going on** · `tests/test_all_tools/measure/fitting.py:68` · confirmed · follows SRV-373, generation 2 · found 2026-12-15 by a reviewer (Sonnet)
  - **Defect.** `batches_run` counts the batches by their folders, looked at every 100 ms, and ends at the first look that
    finds none. Between two batches there is none for a moment, as the server scores the last one and picks the next
    tries.
  - **Scenario.** The stop is lost, and a look falls in that moment: the check counts one batch and passes. The unit test
    still fails.
  - **Fix.** Count the search's undo steps afterwards, as the check at `measure/checks.py:510` does.
  - **Resolution: done**.
    - **Test.** The check counts the search's undo steps afterwards. With the stop taken out it failed with 2 batches, and
      passes with 1.
    - **Cause.** It counted the batches' folders, and a look could fall between two of them.
    - **Fix.** The count of undo steps, as the check of `undo_edits` after a search does.
    - **Also covered.** None.
  - Questioned by TST-1378 (2026-12-15).
- [x] **SRV-374 · The description says that narrower ranges come closer, whatever they hold** · `mcp_server/server_tools/fit.py:321` · confirmed · follows SRV-370, generation 2 · found 2026-12-15 by a reviewer (Sonnet)
  - **Defect.** Its test narrows the ranges around the best values. The sentence doesn't say that they must hold them.
  - **Scenario.** An agent narrows a range around a wrong guess, and the values it looks for are outside.
  - **Fix.** Say that ranges do so when they still hold the values wanted.
  - **Resolution: done**.
    - **Test.** The test of the description looks for the condition.
    - **Cause.** The sentence left out what its test sets up.
    - **Fix.** "while they hold the values wanted".
    - **Also covered.** None.
- [x] **SRV-375 · A hue range of one turn can read as less, and get a wrong hint** · `mcp_server/server_tools/fit.py:278` · confirmed · found 2026-12-15 by a reviewer (Sonnet)
  - **Defect.** A range of a whole turn holds every hue, so the result must not say that a value beyond its end may come
    closer. The test is `turns >= 1` without a tolerance, and 0.2 to 0.7 gives 0.9999999999999999.
  - **Scenario.** A search over hues 0.2 to 0.7 ends at 0.7: "a higher one may come closer", which no higher one can.
  - **Fix.** A tolerance, with that range as a case.
  - **Resolution: done**.
    - **Test.** `test_a_range_that_holds_every_hue_has_no_closer_one_beyond_its_ends`, its case 0.2 to 0.7, failed with
      the wrong hint.
    - **Cause.** 0.7 - 0.2 is just under 0.5 in floats.
    - **Fix.** The number of turns is rounded where it is worked out.
    - **Also covered.** The search uses the same number.
- [x] **SRV-376 · The first batch tries the same hues twice** · `mcp_server/server_tools/tone_search.py:47` · confirmed · found 2026-12-15 by a reviewer (Sonnet)
  - **Defect.** `first_points` keeps its points apart as if a hue were on a line. Over 0 to 1, its spread values 0.25 and
    0.75, 0.125 and 0.625, 0.375 and 0.875 are the same hues.
  - **Scenario.** A search over one hue from 0 to 1: 4 or 5 of its first 10 tries compute an image already tried.
  - **Fix.** Compare the points where the prediction places them.
  - **Resolution: done**.
    - **Test.** `test_the_first_tries_of_a_hue_are_each_another_hue` failed with 6 hues for 10.
    - **Cause.** `first_points` didn't know of the circle.
    - **Fix.** It compares the points through `_placed`, as `next_points` does.
    - **Also covered.** `turns` has no default any more in either.
- [x] **SRV-377 · The warning on a lost colour shows for nearly grey references, and can advise against the result** · `mcp_server/server_tools/fit.py:286` · confirmed · found 2026-12-15 by a reviewer (Sonnet)
  - **Defect.** It has no lower limit, and always says to raise the least saturation.
  - **Scenario.** Grey concrete with a colourfulness of 0.02 against a grey output: "has lost the reference's colour",
    beside "close". Or a saturation searched from 0 to 0.2, the best at 0.2: the result says both that a higher one may
    come closer and to raise the least.
  - **Fix.** Warn only when the output is also at least 0.05 less colourful, and say to search higher saturations.
  - **Resolution: done**.
    - **Test.** A reference with a colourfulness of 0.039 failed, as the warning showed.
    - **Cause.** The rule was a ratio alone.
    - **Fix.** Both conditions, and the advice to search higher saturations.
    - **Also covered.** The trial's two grey endings still warn, by their figures.
- [x] **SRV-378 · A search doesn't say which part of the output it scored** · `mcp_server/server_tools/fit.py:404` · confirmed · found 2026-12-15 by a reviewer (Sonnet)
  - **Defect.** `sweep_param` and `compare_to_reference` print the size of the region. `fit_to_reference` doesn't, and a
    region partly outside the output is cut to it in silence.
  - **Scenario.** A region [0, 0, 5000, 5000] on a 512 px output scores everything, and nothing in the result shows it.
  - **Fix.** A line with the region's size and the output's.
  - **Resolution: done**.
    - **Test.** A region of [0, 0, 5000, 5000] failed, as no line showed its size.
    - **Cause.** Only `sweep_param` wrote it, in each value's line.
    - **Fix.** A line such as `region 8x2 of 32x2` when a region is given, from one function for both tools.
    - **Also covered.** None.
- [x] **SRV-379 · A region that is empty at any size is refused only after a job** · `mcp_server/server_tools/fit.py:237`, `mcp_server/server_tools/sweep.py:170` · confirmed · found 2026-12-15 by a reviewer (Sonnet)
  - **Defect.** x1 not above x0, or y1 not above y0, needs no Designer to be seen, and a refusal that the server can decide
    comes first (SRV-236).
  - **Scenario.** A region given as x, y, width, height: ten computes with Designer frozen, then the refusal.
  - **Fix.** Refuse it before anything is sent. One outside the output still needs its size.
  - **Resolution: done**.
    - **Test.** `test_a_box_that_is_empty_at_any_size_is_refused_before_designer`, 27 cases over the tools that take a
      box.
    - **Cause.** A box was only checked against an image's size.
    - **Fix.** The shared type `Box` refuses it, with "no width and height".
    - **Also covered.** `compare_to_reference`, `node_stats`, every `reference_region` and `preview_maps`' crop. A
      region outside the output still costs a search its first job, as only the output's size shows it.
  - Questioned by SRV-381 (2026-12-15).
- [x] **SRV-380 · Four sentences on the new score and the hue mislead** · `mcp_server/server_tools/fit.py:366`, `mcp_server/server_tools/tone_search.py:8`, `mcp_server/server_tools/compare.py:10`, `mcp_server/GUIDE.md:135` · confirmed · found 2026-12-15 by a reviewer (Sonnet)
  - **Defect.**
    - The description says that an hsl node's saturations under 0.4 are plain grey. Where grey ends depends on the
      material, and only 0 to 0.2 is tested.
    - In `tone_search.py`, "It left a smaller tone difference" follows the sentence on the circle, and reads as if it
      were about it.
    - `compare.py` gives "nearer in 5 cases of 8" without saying which score was nearer.
    - The guide's "and 0.3 and 0.8 another" can be read as two images.
  - **Scenario.** An agent leaves out saturations of 0.3 that a pale material needs.
  - **Fix.** "its lowest values are plain grey", and the other three reworded.
  - **Resolution: done**.
    - **Test.** The test of the description looks for "its lowest values are plain grey".
    - **Cause.** Sentences written before the figures they stand beside.
    - **Fix.** The four sentences.
    - **Also covered.** `image_reading.py`'s and `measure.py`'s docstrings name `fit.py` and the shared loop.
- [x] **TST-1378 · A helper's docstring says that the search has no batch left when it only looked between two** · `tests/test_all_tools/measure/fitting.py:79` · confirmed · follows TST-1377, generation 3 · found 2026-12-15 by a reviewer (Sonnet)
  - **Defect.** `batches_scored` returns at the first look that finds no folder, which can fall between two batches. The
    count of undo steps after it is what decides.
  - **Scenario.** A later check trusts the docstring and starts while a search still runs.
  - **Fix.** The sentence says what the helper does (generation 3: a smaller claim, no new check).
  - **Resolution: done**.
    - **Test.** None: a docstring.
    - **Cause.** The sentence said what the check needs, not what the helper does.
    - **Fix.** It says that the helper returns at the first look without a folder, which can fall between two batches.
    - **Also covered.** None.
- [x] **SRV-381 · The refusal of an empty box reads as its own opposite** · `mcp_server/server_tools/core.py:220` · confirmed · follows SRV-379, generation 2 · found 2026-12-15 by a reviewer (Opus)
  - **Defect.** "[100, 300, 200, 200] holds no pixel: x1 is more than x0, and y1 more than y0 (no width and height)" reads
    as if x1 being more than x0 were the fault. And [-9, 0, 0, 5] meets the rule stated, as it doesn't say that x1 must
    also be over 0.
  - **Scenario.** An agent that gave a width and a height swaps its corners instead of adding them up.
  - **Fix.** An instruction: two corners and not a width and height, x1 greater than x0 and than 0, y1 the same.
  - **Resolution: done**.
    - **Test.** `test_a_box_that_is_empty_at_any_size_is_refused_before_designer` pins the whole text, and failed on the
      old one.
    - **Cause.** The rule was written as a statement after the refusal.
    - **Fix.** "give two corners, not a width and a height: x1 greater than x0 and than 0, y1 greater than y0 and than
      0".
    - **Also covered.** Every tool that takes a box.
- [x] **SRV-382 · A search stopped before any try has a score doesn't say why there is none** · `mcp_server/server_tools/fit.py:311` · confirmed · found 2026-12-15 by a reviewer (Opus)
  - **Defect.** `_outcome` gives no line when nothing is scored, as the reason the search ended says it. That holds only
    when it ended by itself, not when a job was stopped.
  - **Scenario.** The output holds NaN, and the first job is cancelled after 3 tries: "stopped after 3 of 40 tries", and
    nothing on the 3 outputs that had no score. The agent runs the same search again.
  - **Fix.** The line that says how many tries have no tone difference, in that case too.
  - **Resolution: done**.
    - **Test.** `test_a_search_stopped_before_any_score_says_why_there_is_none` failed without the line.
    - **Cause.** `_outcome` left the reason to the line on how the search ended.
    - **Fix.** "3 of the 3 tries have no tone difference: their outputs hold NaN or infinite pixels".
    - **Also covered.** A search that ends by itself still says it once.
- [x] **SRV-383 · The result doesn't say that only the luma was compared** · `mcp_server/server_tools/fit.py:316` · confirmed · found 2026-12-15 by a reviewer (Opus)
  - **Defect.** When the output or the reference is grey, the score is the luma's alone. `compare_to_reference` and
    `sweep_param` show it. `fit_to_reference`'s result doesn't, nor does its description.
  - **Scenario.** A grey blend as the view node and a purple photo: "close", for an output with no colour.
  - **Fix.** A line that says so.
  - **Resolution: done**.
    - **Test.** A unit test of each case: a grey output, a grey reference, both, none.
    - **Cause.** Nothing in the result named the figures compared.
    - **Fix.** "only their luma is compared: the output is grey (one channel)", or the reference. None when both are
      grey, as nothing is lost.
    - **Also covered.** `sweep_param` shows the channels in each value's line.
- [x] **SRV-384 · A wrong `output` is refused only once the first job has set the parameters** · `mcp_server/designer_helpers/sweep.py:208` · confirmed · found 2026-12-15 by a reviewer (Opus)
  - **Defect.** `parameters_to_fit` says that it refuses what `try_values` would, but isn't given the `output`.
  - **Scenario.** A typo in the output's name: the parameters are set and put back, and the package can stay marked as
    modified.
  - **Fix.** Give it the output, and refuse a name that the view node lacks.
  - **Resolution: done**.
    - **Test.** A unit test, and a live one in `check_a_fit_refuses_what_it_cant_search`, which failed with the old
      behaviour.
    - **Cause.** `parameters_to_fit` wasn't given the output.
    - **Fix.** `_output_to_read` (`designer_helpers/describe.py`), shared with `_with_node_texture`, before anything is
      set.
    - **Also covered.** `sweep_param` still refuses it after its first value, puts the value back and says so: the live
      check of a read's rollback rests on that.
- [x] **SRV-385 · A sweep that computes no value doesn't say whether its parameter is back** · `mcp_server/server_tools/sweep.py:159` · confirmed · found 2026-12-15 by a reviewer (Opus)
  - **Defect.** When the first value fails, the tool raises the error's last line alone. `fit_to_reference` says in that
    case whether every parameter is back. It was so before this branch.
  - **Scenario.** The first value times out, and the put-back fails: the error doesn't say that the parameter may have
    changed.
  - **Fix.** The line about the put-back in the error too.
  - **Resolution: done**.
    - **Test.** A unit test, and the `batch` check of a failed sweep looks for the line.
    - **Cause.** The error was the last line alone.
    - **Fix.** It ends with the `restored` line, or with "original NOT restored!".
    - **Also covered.** A job refused before it set anything gives the error alone.
- [x] **TST-1379 · The live check of the ops passes when they set nothing** · `tests/test_all_tools/measure/checks.py:514` · confirmed · found 2026-12-15 by a reviewer (Opus)
  - **Defect.** `undo_edits` has just put back the values the reference was made from, so the comparison after the ops is
    close without them. The result of `apply_edits` is thrown away.
  - **Scenario.** The ops name a wrong parameter, and Designer refuses them: the check passes. No other one applies them.
  - **Fix.** Read the parameters after the ops, and look for each op's value.
  - **Resolution: done**.
    - **Test.** The check applies values far from the best, then the ops, and looks for each best value. With ops that
      set nothing it fails.
    - **Cause.** The state before the ops was already close.
    - **Fix.** The check alone.
    - **Also covered.** None.
- [x] **TST-1380 · The test of a put-back that fails doesn't raise the error Designer raises** · `tests/unit/test_put_backs.py:187` · confirmed · found 2026-12-15 by a reviewer (Opus)
  - **Defect.** It raises a `RuntimeError`. Designer raises `APIException`, a `BaseException`, which the helper catches by
    name (`designer_helpers/sweep.py:121`).
  - **Scenario.** That line is shortened to `except Exception`: the first parameter that can't be put back leaves those
    after it changed, and no test fails.
  - **Fix.** Raise `APIException`.
  - **Resolution: done**.
    - **Test.** With `except Exception` in the helper, all three cases fail.
    - **Cause.** The test raised a `RuntimeError`.
    - **Fix.** It raises `APIException`.
    - **Also covered.** None.
- [x] **TST-1381 · Types in the new tests that are false or wider than known** · `tests/unit/test_put_backs.py:42`, `:212`, `:225`, `tests/unit/test_fit.py:38` · confirmed · found 2026-12-15 by a reviewer (Opus)
  - **Defect.** `Target` holds ints but is typed `list[int] | str`, `refuse` gets an int for its `list[int]`, two
    inheritances are `object`, and a parameter's kind is a `str` (`.claude/rules/python.md`).
  - **Scenario.** A mistyped 'hue' passes mypy.
  - **Fix.** The types they hold.
  - **Resolution: done**.
    - **Test.** mypy.
    - **Cause.** The fakes grew with the second tool, and their types didn't.
    - **Fix.** The types they hold, in two aliases, and `Kind` for a parameter's kind.
    - **Also covered.** None.
