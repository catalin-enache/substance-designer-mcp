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

**Last used:** PLG-45, SRV-363, HLP-395, INS-94, TST-1355, AGT-155.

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
| 2026-12-12, step 1 | Opus (developer) | 1 | 0 | 0 | 268,898 | 23 min |
| 2026-12-12, the first review (step 1) | Sonnet | 2 | 3 [3 Low] | 3 [3 Low] | 262,582 | 6 min |
| 2026-12-12, the first review (step 1) | settling | 1 | 0 | 0 | 113,213 | 10 min |
| 2026-12-12, the first review's fixes | Opus (developer) | 1 | 0 | 0 | 366,323 | 18 min |
| 2026-12-12, the second review (the entire branch) | Opus | 2 | 3 [3 Low] | 3 [3 Low] | 296,688 | 7 min |
| 2026-12-12, the second review's fixes | Opus (developer) | 1 | 0 | 0 | 398,661 | 7 min |
| 2026-12-12, the user's choice on the NaN test's warnings | Opus (developer) | 1 | 0 | 0 | 408,462 | 2 min |
| **Total** | | **9** | **6 [6 Low]** | **6 [6 Low]** | **2,114,827** | **73 min** |

## Review log

### 2026-12-12: the first review, step 1 (the edge-local seam metric)

- **Scope:** `git diff 334c82f 7959ce9 -- . ':(exclude)PLAN.md'`.
- **How:** two Sonnet reviewers. One had the metric and its unit tests (`measure.py`, `tests/unit/test_pixels.py`,
  ROADMAP.md), the other the new live check (`tests/test_all_tools/measure/checks.py`). No tests run. The reviewer of
  the metric printed PLAN.md's first 60 lines before it remembered it must not; it said so and judged from the code.
  The runner's probes, on port 9913:
  - A: 8 library noises (clouds_1, clouds_2, clouds_3, perlin_noise, fractal_sum_base, cells_1, bnw_spots_1,
    gaussian_noise), seeds 0 to 14, at 512 px, and clouds_2, perlin_noise and cells_1, seeds 0 to 9, at 2048 px. Every
    ratio was between 0.83 and 1.20, none above 1.5, and every line compared the seam with the steps beside it.
  - B and C: a Pixel Processor at `hdr_high_precision` (LUM32F). Designer folds `0.0/0.0` and `1.0/0.0` to 0. A zero
    taken from `$pos.x` gives NaN or inf pixels, which check_tiling reads as a flat image that tiles seamlessly
    (SRV-363).

  Settled as wrong:
  - the live check's docstring giving its sine 1.58 against the whole image: the reviewer's arithmetic gave 1.57, but
    the developer's scratch run measured `ratio 1.58` for this check before the fix;
  - a seamless noise reading above 1.5 for some seeds, since the two lines beside the seam are a noisier denominator
    than the whole image: probe A.

  Not worth a fix: the live check doesn't assert that its `$format` gave 16 bits. It fails on the old metric by its
  wording anyway, the scratch run's 1.58 shows the 16 bits took effect, and `functions/checks.py:332` covers `$format`
  through an add.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** SRV-362, SRV-363, TST-1352: 3 Low.
- **Suggested order:** SRV-363 and SRV-362 together, as both change `_seam_report`'s lines, then TST-1352, whose fix
  depends on how long those lines become.
- **Checked and found fine:**
  - every new unit test fails on the old metric by its logic, but the flat-lines test, which fails by its wording only,
    since the fallback keeps the old numbers;
  - the 1-, 2- and 3-pixel axes;
  - the new 0.00 hides no seam: with the whole image's mean step at or below FLAT, the seam's mean is under 1e-5;
  - the callers and parsers of the line: `example/checks.py`'s `ratio ([\d.]+)`, `lookup` and `render`'s checks, and
    `test_default_output.py`'s 4x4 image;
  - the live check's set-up through `refused`, its `finally` delete, and the state it leaves for the later checks of
    `measure`;
  - check_tiling's description, under its cap.

### 2026-12-12: the second review, the entire branch against main

- **Scope:** `git diff main...edge-local-tiling-metric -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`, at bbdb19f.
- **How:** two Opus reviewers. One had the metric, its unit tests and ROADMAP.md, the other the self-test and its unit
  tests. No tests run, no probes: every suspicion was settled by reading. The lead settled the developer's report that
  node_stats' `against` count leaves NaN pixels out (SRV-363's **Also covered**) as not worth a fix: the same line
  prints `nan` for its max and mean. Not a finding: the commit message of bbdb19f says "prints a failure whole" where
  the code cuts at 1,000 characters, since a squash replaces the branch's messages.
- **Not verified:** none.
- **Resolutions assessed:** SRV-362 and TST-1352 hold. SRV-363's fix holds; its test and its ROADMAP note were
  questioned by TST-1354 and TST-1355. TST-1352's resolution left ROADMAP item 113 stale: TST-1353.
- **Findings:** TST-1353, TST-1354, TST-1355: 3 Low, each generation 2. A note under TST-1352: its test's comment
  gives its fixture as 157 characters, where it is 154.
- **Unspecified:**
  - the 1,000 characters a failing check's detail keeps, which no doc decides; ROADMAP item 113 asked for the whole
    detail on a line of its own;
  - the RuntimeWarnings `test_seam_nan_or_infinite_pixels_get_no_verdict`'s inf cases leave in the unit tests'
    summary, since no doc says whether a unit test may leave warnings there.
- **Checked and found fine:**
  - every case `_seam_report` distinguishes has a line of its own and a test that fails without its branch: beside
    the seam, the fallback, flat, a 1-pixel axis, NaN or inf;
  - no input prints `inf` or `nan` as the ratio, and no verdict contradicts its line;
  - a 2-pixel axis always reads 1.00;
  - the code that reads the line: `example/checks.py`'s parser returns None on the no-verdict line, so that check
    fails and prints it, right for an image holding NaN; the measure, lookup and render checks;
    `test_default_output.py`;
  - nothing parses `check()`'s printed lines by their width: the summary reads the results, the pool reprints the
    logs whole, and no detail slice is longer than 1,000 characters;
  - the assertion removed from `test_selftest_undo.py` pinned the old cut, and the test still guards TST-685;
  - the 14 files' reworded comments, and the new live check's clean-up on every path.

---

## High

## Medium-high

## Medium

## Low-medium

## Low

- [x] **SRV-362 · The fallback line says the lines beside the seam are flat, where only the steps beside it are** · `mcp_server/server_tools/measure.py:454-462` · confirmed · found 2026-12-12 by a reviewer (Sonnet)
  - **Defect.** The fallback runs when `beside <= FLAT`: the first line of pixels equals the second, and the last but
    one equals the last. The line then says `as the columns beside the seam are flat` (`rows` on the vertical axis),
    and the docstring (`:441`) "where the lines beside the seam are flat". Two equal lines can still vary along their
    length.
  - **Scenario.** An image whose first two columns are equal but change down the image, as a padded or clamped edge
    does, reads "the columns beside the seam are flat", which they aren't.
  - **Fix.** Say what was tested, such as "as the steps beside the seam are zero", in the line, the docstring and the
    unit tests' pinned lines.
  - **Resolution: done**.
    - **Test:** `test_seam_between_equal_lines_falls_back_to_the_whole_image` (`tests/unit/test_pixels.py`, renamed
      from `..._flat_lines_...`). Its two lines at each end are equal but change down the image, and its pinned lines
      say `as the steps beside the seam are zero`. It failed on both axes, on `as the columns beside the seam are
      flat` and `as the rows beside the seam are flat`.
    - **Cause:** the fallback runs when the mean step beside the seam is at most FLAT, which shows the lines beside
      the seam equal, not constant. The line called them flat.
    - **Fix:** the line reads `against the mean step over the whole image, as the steps beside the seam are zero`, on
      both axes. `_seam_report`'s docstring, FLAT's comment, check_tiling's description and ROADMAP item 13's Done
      note say "zero" too.
    - **Also covered:** the flat case, `as the image is flat from left to right`, runs when every step along the axis
      is about 0, so each row is constant: its wording holds.

- [x] **SRV-363 · NaN or infinite pixels read as a flat image that tiles seamlessly** · `mcp_server/server_tools/measure.py:448-464` · measured · found 2026-12-12 by a reviewer (Sonnet)
  - **Defect.** `beside > FLAT` and `typical > FLAT` are False for NaN, so a seam or an image holding NaN or inf takes
    the "flat" wording, ratio 0.00, `tiles seamlessly`. Before the branch, the same pixels read `ratio inf` and
    `VISIBLE SEAM`.
  - **Scenario.** The runner's probe on port 9913: a Pixel Processor at `hdr_high_precision` (LUM32F) with the
    function `((0.0 * $pos.x) / (0.0 * $pos.x)) if $pos.x < 0.1 else $pos.x`, NaN on the left 10%, reads
    `seam step nan vs nan (ratio 0.00), as the image is flat from left to right; worst nan at row 0: tiles
    seamlessly`. With `1.0 / (0.0 * $pos.x)` on that 10% it reads `seam step inf vs nan (ratio 0.00), ... tiles
    seamlessly`, and numpy prints RuntimeWarnings for `:448` and `:452`. NaN everywhere reads the same.
    Designer folds a division of constants, `0.0/0.0` or `1.0/0.0`, to 0: the zero must depend on `$pos`.
  - **Fix.** A seam or a typical step that isn't finite gives a line of its own: the image holds NaN or infinite
    pixels, and no verdict on its tiling. A unit test for NaN and one for inf.
  - **Resolution: done**.
    - **Test:** `test_seam_nan_or_infinite_pixels_get_no_verdict` (`tests/unit/test_pixels.py`): a seamless sine whose
      left tenth is NaN, then inf, on both axes. It failed with `seam step nan vs nan (ratio 0.00), as the image is
      flat from left to right; worst nan at row 0: tiles seamlessly`, and `seam step inf vs nan ...: tiles
      seamlessly` for inf.
    - **Cause:** every guard is `x > FLAT`, False for NaN, so NaN took the flat branch: ratio 0, `tiles seamlessly`.
    - **Fix:** once the denominator is chosen, a seam mean or typical step that isn't finite returns `<Axis> tiling
      (<edges> edges): no verdict, as the image holds NaN or infinite pixels`. NaN only in the interior, with steps
      beside the seam above FLAT, still gets a verdict, since the metric doesn't read those pixels. numpy's
      RuntimeWarning for inf minus inf stays on the server's stderr.
    - **Also covered:** `_over`, node_stats' `against` count, is measure.py's only other such guard. It leaves NaN
      pixels out of its count, while the same line prints `nan` for the max and mean. The lead named it not worth a
      fix (the next review's log).
  - Questioned by TST-1354 (2026-12-12)
  - Questioned by TST-1355 (2026-12-12)

- [x] **TST-1352 · A failing check's detail cuts check_tiling's verdict** · `tests/test_all_tools/measure/checks.py:362` · confirmed · found 2026-12-12 by a reviewer (Sonnet)
  - **Defect.** `check()` prints `detail.strip()[:150]` (`tests/test_all_tools/common.py:80`). Three checks pass
    check_tiling's last line, `t.splitlines()[-1]`, as the detail: `measure/checks.py:362` (the new check), `:550`
    (the vertical gradient) and `example/checks.py:136` (the trim sheet). The lead measured three such lines from
    `_seam_report` at 154, 157 and 160 characters.
  - **Scenario.** The new check failing on a `probably fine` line prints `... at row 0: probably f`.
  - **Fix.** The detail shows the verdict whole: a shorter line from the tool, or a detail that keeps the ratio and
    the verdict, whichever SRV-362's new wording makes simpler.
  - **Resolution: done**.
    - **Test:** `test_a_failing_checks_detail_keeps_1000_characters_and_a_passing_ones_150`
      (`tests/unit/test_selftest_summary.py`): a failing check with check_tiling's 157-character `probably fine` line
      prints it whole, a passing one prints 150 characters, a failure of 1,200 prints 1,000. It failed on a FAIL line
      ending `... at row 0: probably `.
    - **Cause:** `check()` cut every detail at 150 characters, whatever its result.
    - **Fix:** `tests/test_all_tools/common.py`: `PASS_DETAIL = 150` and `FAIL_DETAIL = 1000`, and `check()` cuts by
      the result. `test_selftest_undo.py`'s `test_a_refused_resend_prints_its_state_whole` lost its assertion that
      the FAIL line cut `enabled=False`, which pinned the old cut. 25 comments in 14 files that gave the 150 now say
      `common.check` cuts a detail, or speak of it as history.
    - **Also covered:** the developer's search found other checks whose outcome sat past character 150, now shown
      whole on a failure: `functions/checks.py:1275`, `:1279`, `:1696-1698` and `:1966`, `measure/checks.py:451-457`
      and `:537`, `lifecycle/checks.py:237-242`, node_stats' channel lines, and 131 `[-N:]` slices of 150 or more.
      TST-747's workaround (`functions/checks.py:1671`, `:1688`) still puts the note last, and its test can no longer
      tell it from a whole detail on its 275-character fixture. Both are left: the property holds either way.
  - Note (2026-12-12): the test's comment gives its fixture as "a failing check_tiling line, 157 characters"
    (`tests/unit/test_selftest_summary.py:159-160`), where the fixture is 154 characters. The test holds: 154 is past
    150. Found by the second review.
  - Questioned by TST-1353 (2026-12-12)

- [x] **TST-1353 · ROADMAP item 113 still says `common.check` cuts every detail at 150 characters** · `ROADMAP.md:182` · confirmed · follows TST-1352, generation 2 · found 2026-12-12 by a reviewer (Opus)
  - **Defect.** Item 113 reads "`common.check` cuts every check's detail at 150 characters, so findings keep reshaping
    long details to fit", and proposes "On a FAIL, `common.check` prints the rest of the detail on a line of its own".
    TST-1352's fix made the first false: a failing check now prints up to 1,000 characters of its detail on its line.
    The item is still open and unchanged. Six checks still cut their own detail to 150 before `check()` sees it,
    the reshaping the item names: `facts/checks.py:2463`, `:2632` and `:2768`, `lookup/checks.py:78`,
    `render/checks.py:284` and `:379`.
  - **Scenario.** An agent taking item 113 reads a description of the code that is no longer true, and redoes the work.
  - **Fix.** Check item 113 with a Done note saying what the branch did: a failing check prints up to 1,000
    characters of its detail on its own line, not the whole detail on a line of its own. Drop the six `[:150]` cuts
    where they only served `check()`'s old cut.
  - **Resolution: done**.
    - **Test:** none applies: ROADMAP text has no test, and the dropped cuts change only details. The unit tests that
      read the self-test's source passed before and after.
    - **Fix:** item 113 is checked, **Done 2026-12-12** "in another form (REVIEW.md TST-1352)": a failing check
      prints up to 1,000 characters of its detail on its own line and a passing one 150, and the rest of a longer
      detail isn't printed. The four cuts that only served the old cut are dropped: `facts/checks.py:2463` and
      `:2632`, `lookup/checks.py:78`, `render/checks.py:284`.
    - **Also covered:** `facts/checks.py:2768` and `render/checks.py:379` keep their cuts: each cuts one half of a
      two-part detail, so the second half fits in a failure's 1,000, where the old cut never showed it. No other
      `[:150]` is left under `tests/test_all_tools`. The note under TST-1352 is fixed too: the comment says 154.

- [x] **TST-1354 · The NaN test can't tell that either half of the guard is needed** · `tests/unit/test_pixels.py:150-166` · confirmed · follows SRV-363, generation 2 · found 2026-12-12 by a reviewer (Opus)
  - **Defect.** The guard is `if not np.isfinite([seam_mean, typical]).all()` (`measure.py:467`). The test's image is
    NaN or inf in columns 0 to 5, the seam's own lines included, so both `seam_mean` and `typical` are non-finite in
    every case. The test passes if the guard checks only one of them.
  - **Scenario.** An edit that drops `typical` from the guard brings SRV-363 back for an image flat at its edges with
    NaN inside: zeros with one column of NaN at 30 read `(ratio 0.00), as the image is flat from left to right;
    ...: tiles seamlessly`, and no test fails.
  - **Fix.** A case of a flat image with one interior column of NaN, expecting the no-verdict line.
  - **Resolution: done**.
    - **Test:** `test_seam_nan_off_the_seam_gets_no_verdict` (`tests/unit/test_pixels.py`): zeros with column 30 NaN,
      and an 8x1 image all NaN, horizontal, each expecting the no-verdict line. With `typical` dropped from the guard,
      the first read `tiles seamlessly`; with `seam_mean` dropped, the second did. With the guard as it is, both
      pass.
    - **Cause:** the earlier test's NaN covered the seam's own lines, so both halves of the guard were non-finite.
    - **Fix:** the test alone; the guard was right.
    - **Also covered:** only a 1-pixel axis needs the `seam_mean` half. Elsewhere a non-finite seam line makes the
      step it is compared with non-finite too, through the steps beside it or the whole image's step.

- [x] **TST-1355 · ROADMAP item 13's Done note says more than the code does** · `ROADMAP.md:143` · confirmed · follows SRV-363, generation 2 · found 2026-12-12 by a reviewer (Opus)
  - **Defect.** The note says "NaN or infinite pixels get no verdict". An image with NaN only in its interior, and
    steps beside the seam above FLAT, gets a verdict, as SRV-363's resolution says. The note also says "The ratio is
    never `inf`: gradient_linear_2 read `inf`, `VISIBLE SEAM`", without saying that was before the change or what it
    reads now.
  - **Scenario.** A reader takes the note as a promise that any NaN in the image withholds the verdict.
  - **Fix.** Narrow it: "where the seam's step, or the step it is compared with, isn't finite, the line gives no
    verdict", and "before, gradient_linear_2 read `inf` ...; it now reads flat, 0.00".
  - **Resolution: done**.
    - **Fix:** the note now reads "Where the seam's step, or the step it is compared with, isn't finite, the line
      gives no verdict (REVIEW.md SRV-363)" and "The ratio is never `inf`: before the change, gradient_linear_2 read
      `inf`, `VISIBLE SEAM`, from left to right, and it now reads flat, 0.00". The 0.00 is the developer's probe of
      step 1, on port 9913.
