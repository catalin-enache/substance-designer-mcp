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

**Last used:** PLG-45, SRV-361, HLP-395, INS-94, TST-1351, AGT-155.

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
| 2026-12-12, step 1 (`preview_node`'s tiled and crop) | Opus (developer) | 1 | 0 | 0 | 273,175 | 12 min |
| 2026-12-12, step 1's live check | Opus (developer) | 1 | 0 | 0 | 4,918 | 1 min |
| 2026-12-12, first review (step 1) | Sonnet | 2 | 4 [4 Low] | 4 [4 Low] | 272,342 | 6 min |
| 2026-12-12, the first review's fixes | Opus (developer) | 1 | 0 | 0 | 54,699 | 9 min |
| 2026-12-12, second review (the first review's fixes) | Sonnet | 2 | 0 | 0 | 230,403 | 4 min |
| 2026-12-12, third review (the entire branch) | Opus | 2 | 2 [2 Low] | 2 [2 Low] | 287,619 | 7 min |
| 2026-12-12, the third review's fixes | Opus (developer) | 1 | 0 | 0 | 8,124 | 1 min |
| 2026-12-12, PLAN.md's format (the user's request) | Opus (developer) | 1 | 0 | 0 | 27,963 | 4 min |
| **Total** | | **11** | **6 [6 Low]** | **6 [6 Low]** | **1,159,243** | **44 min** |

## Review log

### 2026-12-12: branch 2d-view-control, step 1 (`preview_node`'s tiled and crop)

- **Scope:** `git diff 3e842f9 db2bbba -- . ':(exclude)PLAN.md'`.
- **How:** two reviewers (Sonnet): one on the code and docs (`mcp_server`, README.md, ROADMAP.md), one on the tests
  (`tests`). No tests run, no probes. Settled as wrong or not worth a fix:
  - the plain call, with neither `tiled` nor `crop`, returns the image with no line. That is `preview_node`'s result
    from before this branch, and the docstring says the line comes with `tiled` or `crop`. Not a defect;
  - item 51's row in ROADMAP.md still says no tool zooms in on a detail or a tiling seam. The branch's next step
    rewrites that row, so it is not a defect of step 1;
  - no test pins the order of the output note and the new line. Nothing depends on that order: not worth a fix;
  - whether the tiled live check can fail at all, since its only failing run failed on the unknown parameter: taken
    into TST-1348's fix, which makes the check show the shift changed the image.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** SRV-361, TST-1347, TST-1348, TST-1349: 4 Low. SRV-361 merges both reviewers' notes on the docstring.
- **Suggested order:** any; all four are Low.
- **Checked and found fine:**
  - the shift is `ImageChops.offset` by integer halves, right and down, wrapping round, as `np.roll` does, for odd and
    even sizes. The 5x7 unit case tells a wrong direction from a right one;
  - the crop is taken after the shift and before `max_size`, and both orders are pinned by unit tests;
  - each case's line (tiled, crop, both, scaled down or not) matches the code, and the three exact strings are pinned;
  - `screenshot_designer`'s crop messages are unchanged, character for character, through the shared `_check_crop` and
    `_fraction_box`. Its live checks in `editor_open_and_zoom` still cover them;
  - a bad crop is refused before Designer is called, and the under-a-pixel refusal removes the temporary folder;
  - the schema entries for `crop` (`_FIXED`, `_REQUIRED`), and `tiled` and `crop` exercised live;
  - the live check's sizes: the graph is 512 px and `max_size` 4096, so neither image is scaled. The check leaves
    nothing behind for the later checks of `measure`.

### 2026-12-12: branch 2d-view-control, the first review's fixes

- **Scope:** `git diff 070cd3a 89d58e8 -- . ':(exclude)PLAN.md'`.
- **How:** two reviewers (Sonnet): one on the code and docs, one on the tests, both with REVIEW.md's resolutions. No
  tests run, no probes. The reviewers weighed and dropped as not worth a fix:
  - GUIDE's pointer doesn't say that a row `check_tiling` names moves by half the image's size under `tiled`. The
    call's own line gives the shift, and a seam runs the whole edge;
  - the live check's name says "pixel for pixel" with a tolerance of 1. Its docstring says why, and the computes
    measured identical;
  - SRV-361's "Test: none, docs only" covers a docstring too. The branch's final check runs both suites anyway.
- **Not verified:** none.
- **Resolutions assessed:** SRV-361, TST-1347, TST-1348 and TST-1349 all hold.
- **Findings:** none. Step 1's reviews are done.
- **Checked and found fine:**
  - GUIDE's and README's "up to `max_size`", and the docstring's order, match `_previewed`;
  - GUIDE's `check_tiling` sentence is a pointer, not a repeat, and the guide's core stays under its budget;
  - the live check's tiled condition, `shifted <= 1 < unshifted`, fails on no shift, a wrong distance or another
    image. The interior crop box fails on a wrong corner, a crop that ignores left and top, transposed fractions or a
    part scaled up;
  - the plain unit test fails without its `thumbnail`. The tiled one fails on scaling before the shift, by its line
    and by its pixels.

### 2026-12-12: branch 2d-view-control, the entire branch against main

- **Scope:** `git diff main...2d-view-control -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`, at `9020179`.
- **How:** two reviewers (Opus): one on the code and docs (`mcp_server`, README.md, ROADMAP.md), one on the tests
  (`tests`). No tests run, no probes. Nothing settled as wrong.
- **Not verified:** none.
- **Resolutions assessed:** SRV-361, TST-1347, TST-1348 and TST-1349 all hold. TST-1350 follows SRV-361: the
  ROADMAP row it names was written after SRV-361's fix.
- **Findings:** TST-1350, TST-1351: 2 Low. The longest chain still growing: SRV-361 → TST-1350, generation 2.
- **Unspecified:** `tiled` always shifts both axes, so a trim sheet, which tiles only horizontally, shows its
  top/bottom edges as a horizontal line through the middle, as expected. The line says where each edge pair meets;
  no doc says which line of the cross is which `check_tiling` axis, or that a trim sheet's horizontal line is
  expected.
- **Outside scope, for the user:** the branch changes `preview_node`'s description, so a run of `tests/claude_code`
  may be worth it (the `live-check` skill, What can change its result).
- **Checked and found fine:**
  - `screenshot_designer` behaves and reads as on main: the same crop check and message, first in its body, the same
    box and under-a-pixel message, the crop before `thumbnail`. `test_view3d.py`'s crop case still pins that message;
  - `preview_node` with neither parameter behaves as on main, and a direct call without the new parameters is
    unaffected;
  - every outcome line matches its case, and the Field descriptions read well to an agent new to the branch;
  - each unit test fails without what it guards, the bad-crop refusals included, and the `_FIXED` and `_REQUIRED`
    entries feed `test_server.py`'s array tests;
  - the live check sits after `check_tiling` and before `read_designer_log`, adds no node, guards every image read,
    and adds a few seconds to `measure`'s 88 s, so the pool's order holds.

---

## High

## Medium-high

## Medium

## Low-medium

## Low

- [x] **SRV-361 · `preview_node`'s docs promise full resolution without `max_size`, and its docstring puts the crop's box in the node's image** · `mcp_server/server_tools/views.py:72-74`, `mcp_server/GUIDE.md:43-44`, `README.md:99` · confirmed · found 2026-12-12 by two reviewers (Sonnet)
  - **Defect.** GUIDE.md says `crop=` shows "a detail at full resolution", and README's Tools row says "cropped to a
    part at full size". `_previewed` scales the crop down to `max_size` after cutting it, and `max_size` is 512 by
    default. The docstring says the line gives "the crop's box in pixels of the node's image". With `tiled`, the box is
    in the shifted image, as the line itself says ("of the shifted image").
  - **Scenario.** An agent reads GUIDE.md and asks for `crop=[0, 0, 0.5, 0.5]` of a 4096 px map. It gets the 2048 px
    part scaled down to 512, and only the line ("Shown scaled down to 512x512") tells it.
  - **Fix.** GUIDE.md and README say the crop is at full resolution up to `max_size`. The docstring says the box is in
    pixels of the image it was cut from, the shifted one with `tiled`.
  - **Resolution: done**.
    - **Test:** none, docs only; the docs tests pass.
    - **Fix:** GUIDE.md's Look line says "`crop=` a detail at full resolution, up to `max_size`", and README's Tools
      row "cropped to a part at full size, up to `max_size`". The docstring's line gives "the crop's box in pixels of
      the image it was cut from (the shifted one with tiled)".
    - **Also covered:** a grep of the repository for "full resolution", "full size" and "in pixels of the node". The
      `crop` Field and `_previewed`'s docstring were already right; the unit test module's docstring was narrowed.
  - Questioned by TST-1350 (2026-12-12)

- [x] **TST-1347 · GUIDE's `check_tiling` mention doesn't point to `preview_node(tiled=True)`, as step 1 says** · `mcp_server/GUIDE.md:49-50` · confirmed · found 2026-12-12 by a reviewer (Sonnet)
  - **Defect.** Step 1's text lists "GUIDE.md's line on `preview_node` and `check_tiling`" among the docs to update.
    Only the Look line, on `preview_node`, changed. The Measure line's `check_tiling` gives no way to see a seam it
    reports.
  - **Scenario.** `check_tiling` says VISIBLE SEAM at row 37. An agent reading the Measure line finds no pointer to the
    tool that shows the seam at full size.
  - **Fix.** The Measure line's `check_tiling` gains a pointer, not a repeat: the seam is seen with
    `preview_node(tiled=True, crop=...)`.
  - **Resolution: done**.
    - **Test:** none, docs only; the docs tests pass.
    - **Fix:** the Measure bullet gains a sentence of its own: "`preview_node(tiled=True, crop=...)` shows a seam
      `check_tiling` reports."

- [x] **TST-1348 · The live check of `preview_node`'s tiled and crop measures less than its name and docstring say** · `tests/test_all_tools/measure/checks.py:288-327` · confirmed · found 2026-12-12 by a reviewer (Sonnet)
  - **Defect.** The docstring says "A crop is that part of the node's image, at full resolution", and the check is
    named "crop: that part of the node's image at full resolution". It compares only the crop's size and the tool's
    own line, never its pixels. The tiled check compares the result with `np.roll` of another compute, but never
    shows the shift changed anything.
  - **Scenario.** A crop taken from the wrong corner, or a smaller part scaled up to the right size, passes. The tiled
    check's only failing run, before the code, failed on the unknown parameter, so no run has shown its comparison
    can fail.
  - **Fix.** Compare the crop's pixels with the whole image's `[:box[3], :box[2]]`, within 1. Require the tiled image
    to differ from the whole one by more than 1, so the check shows the shift happened.
  - **Resolution: done**.
    - **Test:** scratch runs of the check alone, on port 9913. Against `_previewed` mutated to shift nothing and to
      crop from the wrong place, it failed: tiled "shifted 163, as it is 0", the crop's pixels 161 and 162 apart, its
      size and line right. On the real code it passed: tiled "shifted 0, as it is 163", the crop 0 apart. The code
      was put back after each mutation.
    - **Cause:** the check took the crop's size and the tool's own line as evidence, and nothing tied the tiled result
      to a shift that happened.
    - **Fix:** the tiled result must be within 1 of the whole image shifted and more than 1 from it unshifted. The crop
      is now an interior box, `[0.25, 0.5, 0.75, 0.75]`, whose pixels must be within 1 of the whole image's same part,
      so a crop that ignores left and top fails too. The check's name and docstring say "pixel for pixel". Two
      computes of the clouds measured identical.

- [x] **TST-1349 · No unit test scales an image down without a crop** · `tests/unit/test_preview_node.py:99-102` · confirmed · found 2026-12-12 by a reviewer (Sonnet)
  - **Defect.** `test_with_neither_the_image_is_only_scaled_and_no_line_comes` gives a 100x80 image with the default
    `max_size` of 512, so nothing is scaled. The only unit test with a small `max_size` also crops. So no unit test
    covers the plain call's `thumbnail`, and none shows that the shift comes before the scaling.
  - **Scenario.** Deleting the plain call's `im.thumbnail(...)` passes every unit test; only a live check in `lookup`
    would catch it. A change that scaled first and shifted after passes too, and its line would give the shift in
    scaled pixels.
  - **Fix.** The plain test passes a `max_size` smaller than the image and checks the size shown. One more case, with
    `tiled=True` and a small `max_size`, checks the line and the pixels.
  - **Resolution: done**.
    - **Test:** against `_previewed` mutated to drop the plain call's `thumbnail` and to scale before shifting, 2
      tests failed: the plain one got (80, 100, 3) for (8, 10, 3), and the new tiled one differed at the seams, 94
      for 88. On the real code, 16 passed.
    - **Fix:** the plain test passes `max_size=10` and checks the shape, the pixels against the image scaled, and no
      line. `test_tiled_shifts_the_image_before_max_size_scales_it_down` checks a 100x80 image at `max_size` 10: its
      pixels are the shifted image scaled, and its line ends "Shown scaled down to 10x8.".

- [x] **TST-1350 · Item 51's ROADMAP row says `crop` shows a detail "at full resolution" without `max_size`** · `ROADMAP.md:156` · confirmed · follows SRV-361, generation 2 · found 2026-12-12 by a reviewer (Opus)
  - **Defect.** The row written in step 2 says "`preview_node` shows any node's output with its tiling seams crossing in
    the middle (`tiled`) and a detail at full resolution (`crop`)". `_previewed` scales the crop down to `max_size`
    after cutting it, the claim SRV-361 narrowed in GUIDE.md and README. The row came after SRV-361's fix, so its grep
    couldn't find it.
  - **Scenario.** A reader of the row takes a `crop` of a 4096 px map to come back at full size; at the default
    `max_size` of 512 it is scaled down. The effect is small: no agent learns to call the tool from ROADMAP.md.
  - **Fix.** Add "up to `max_size`" after "full resolution", as GUIDE.md and README say (a generation-2 fix narrows
    the claim).
  - **Resolution: done**.
    - **Test:** none, docs only, a generation-2 fix that narrows the claim; the docs tests pass.
    - **Fix:** the row says "a detail at full resolution, up to `max_size` (`crop`)", as GUIDE.md and README do.
    - **Also covered:** a grep of every `*.py` and `*.md` for "full resolution", "full size", "full-size" and
      "unscaled". Every place in the code and docs names `max_size`, or is the line's own "Shown at WxH, at full
      resolution".

- [x] **TST-1351 · The pool's comment on the `measure` category still lists its old contents** · `tests/test_all_tools/categories.py:49-50` · confirmed · found 2026-12-12 by a reviewer (Opus)
  - **Defect.** The comment reads "node_stats, sweep_param, check_tiling, read_designer_log". The branch added
    `preview_node`'s tiled and crop to the two other lists of what `measure` holds: its module's docstring and README's
    category row.
  - **Scenario.** A reader of the pool's order, looking for where `preview_node`'s tiled and crop are checked live, is
    told they aren't in `measure`.
  - **Fix.** Add "preview_node's tiled and crop" to the comment's list. The dated 88 s stays: the new check adds a few
    seconds.
  - **Resolution: done**.
    - **Test:** none, a comment.
    - **Fix:** the comment lists "node_stats, sweep_param, check_tiling, preview_node's tiled and crop,
      read_designer_log", as `measure/checks.py`'s docstring and README's category row do.
    - **Also covered:** the other lists of `measure`'s contents, README.md's category row and `measure/checks.py`'s
      docstring, were updated earlier in the branch. `server_tools/measure.py`'s docstring lists the tools of that
      module, and `preview_node` is in `views.py`, so it stays.
