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

**Last used:** PLG-45, SRV-359, HLP-390, INS-94, TST-1334, AGT-155.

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
| Low-medium | 0 | 3 |
| Low | 0 | 19 |
| **Total** | **0** | **22** |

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
| 2026-12-11, step 1 (measuring render noise) | Opus (developer) | 1 | 0 | 0 | 207,739 | 9 min |
| 2026-12-11, step 2 | Opus (developer) | 1 | 0 | 0 | 330,777 | 20 min |
| 2026-12-11, step 2's follow-ups (module, tiles) | Opus (developer) | 1 | 0 | 0 | 34,168 | 6 min |
| 2026-12-11, first review (steps 1-2) | Sonnet | 2 | 10 [3 Low-medium, 7 Low] | 10 [3 Low-medium, 7 Low] | 295,992 | 8 min |
| 2026-12-11, the first review's fixes, until its question on TST-1323 | Opus (developer) | 1 | 0 | 0 | 65,497 | 7 min |
| 2026-12-11, the first review's fixes | Opus (developer) | 1 | 0 | 0 | 25,150 | 12 min |
| 2026-12-11, second review (the first review's fixes) | Sonnet | 2 | 7 [7 Low] | 7 [7 Low] | 315,360 | 7 min |
| 2026-12-11, the second review's fixes | Opus (developer) | 1 | 0 | 0 | 29,871 | 5 min |
| 2026-12-11, third review (the entire branch) | Opus | 2 | 5 [5 Low] | 5 [5 Low] | 368,067 | 10 min |
| 2026-12-11, third review (the entire branch) | settling | 1 | 0 | 0 | 29,017 | 1 min |
| 2026-12-11, the third review's fixes | Opus (developer) | 1 | 0 | 0 | 32,371 | 5 min |
| **Total** | | **14** | **22 [3 Low-medium, 19 Low]** | **22 [3 Low-medium, 19 Low]** | **1,734,009** | **90 min** |

## Review log

### 2026-12-11: branch compare-maps, steps 1-2 (ROADMAP item 1, `preview_maps(compare_to, tolerance)`)

- **Scope:** `git diff main be2fd93 -- . ':(exclude)PLAN.md'` (no earlier review on this branch).
- **How:** two reviewers (Sonnet): the code and docs (`-- mcp_server README.md ROADMAP.md`), and the tests
  (`-- tests`), each given the steps' text the user approved (from ec3b882) and the user's later instruction. No
  tests run. The lead settled each suspicion by reading the quoted lines; the float boundary (SRV-352) also by
  arithmetic in Python: `abs(132/255 - 130/255) > 2/255` is True, and of the pairs `(a, a+k)` over 0..255, 48 (k=1),
  65 (k=2) and 112 (k=3) differ by more than `k/255`. No Designer probe was needed.
  - Settled as wrong: the code reviewer's question whether the user knew `render_sbs`' noise passes 0.02. The user
    answered "do the measuring then go on" (2026-12-11), which replaced step 1's stop, and was told the figures.
  - Not worth a fix (AGENTS.md, Keep it simple):
    - a grey map with alpha against one without compares the grey channel only, unsaid: Designer's grey outputs carry
      no alpha;
    - one unreadable PNG fails the whole call, as `preview_maps` did before the change, naming the file;
    - two 4096-pixel colour maps peak at about 2 GB of float64, as the approved design (one pair at a time) allows;
    - a name given twice in `names` counts twice, as before the change;
    - a 16-bit colour pair that differs below one 8-bit step gets a tile labelled "identical", without the "read at
      8 bits" its line carries.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** SRV-352 (two reviewers, merged), SRV-353 (two reviewers, merged), TST-1321: 3 Low-medium. SRV-354,
  SRV-355, TST-1322 to TST-1326: 7 Low.
- **Suggested order:** SRV-352 first (a wrong FAIL), then SRV-353 with TST-1323 (one claim, one check), then the rest.
- **Simplifications:** the comparison's unit tests move from `tests/unit/test_output.py` (176 lines grew to 376) to a
  test file of `map_comparison.py`, which they test (the tests reviewer). Done in the branch with the fixes.
- **Checked and found fine:** the figures' units and rounding (`round(peak * 65535)` exact; 3 significant digits, no
  scientific notation); the precision per map from the PNG header's bit depth; pairing by stem, `names`, the union of
  both folders, sizes checked before the crop; `_max_pooled`'s blocks and white level; the result's shape with and
  without `compare_to`; the README row and `MODULES`; ROADMAP item 1's place; each new unit test failing without the
  code it guards (the `>` against `>=` case, the 16-bit dark scale, `names`' order, the crop on both sides); both live
  checks independent of render noise, able to run alone, restoring `floor` in a `finally`; the moved test helpers
  byte-identical; the three existing `preview_maps` live checks still meaningful.

---

### 2026-12-11: branch compare-maps, the first review's fixes

- **Scope:** `git diff 332ca86 907a1bd -- . ':(exclude)PLAN.md'`.
- **How:** two reviewers (Sonnet): the code and docs (`-- mcp_server README.md ROADMAP.md REVIEW.md`), and the tests
  (`-- tests REVIEW.md`), with the approved text and the user's later instruction. No tests run. The lead settled each
  suspicion by reading the quoted lines; SRV-356 also by arithmetic: `abs(132/255 - 130/255) - 2/255` is 8.3e-17, and
  1.4e-17 for 31 to 33.
  - Settled as wrong: none.
  - Not worth a fix (AGENTS.md, Keep it simple):
    - refusing a `compare_to` that is `map_dir`'s folder (the code reviewer, after TST-1321): the lead chose GUIDE's
      wording alone for TST-1321, which covers the usual way into it;
    - no test that a difference one 16-bit step over the tolerance still fails, so a margin of 1e-4 would pass;
    - the `floor` check returning when the set op's answer has no `old -> new`, which leaves `floor` changed: it fails
      loudly, and no check follows it in `render.run`;
    - a 166-character docstring line in `output.py:393`, style only (E501 is off);
    - ROADMAP item 1's result naming two live checks, now three: ROADMAP.md says a checked item's text isn't updated
      after.
- **Not verified:** none.
- **Resolutions assessed:** SRV-352, SRV-354, SRV-355, TST-1321, TST-1324, TST-1325, TST-1326 hold. Questioned:
  SRV-353 (by SRV-357), TST-1322 (by TST-1328), TST-1323 (by TST-1327 and TST-1330).
- **Findings:** SRV-356, SRV-357, TST-1327 to TST-1331: 7 Low. TST-1330 found by both reviewers, merged. The longest
  chains still growing are at generation 2 (SRV-353, TST-1322, TST-1323).
- **Suggested order:** TST-1327 first (the check could pass with no recompute), then the rest.
- **Checked and found fine:** `_over`'s margin and both callers, and no other tolerance comparison in the server, the
  plugin, the client, the scripts or the examples; `tolerance=0` exact for PNGs; SRV-352's tests fail without the fix
  (16-bit pairs worked by hand); the test move lost no test and no assertion (`--color-moved`); the recompute check
  runs alone, its size put back in a `finally`; the `floor` put-back's new form; the regexes against the tools' prints;
  the GUIDE core within its budget; REVIEW.md's counts.

---

### 2026-12-11: branch compare-maps, the entire branch against main

- **Scope:** `git diff main...e2f9480 -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`.
- **How:** two reviewers (Opus): the code and docs (`-- mcp_server README.md ROADMAP.md`), and the tests (`-- tests`),
  with the approved text and the user's later instruction. No tests run. The lead settled each suspicion by reading
  the quoted lines. SRV-358 also by a probe in the server's venv, no Designer: `_difference_tile` on a 256-pixel
  difference with one pixel at 1.0, at `tile_size` 384, gave a largest value of 224 below the label's bar, over 9
  pixels.
  - Settled as wrong: a dark 16-bit grey map read 257 times too bright on an older Pillow (the code reviewer). Pillow
    reads a 16-bit grey PNG as `I;16` from 10.3.0 on (PR #7849, CHANGES.rst of 10.3.0), and 10.4.0's
    `PngImagePlugin._MODES` maps `(16, 0)` to `I;16`; `requirements.txt` allows 10.4 and up (an analyst, from Pillow's
    sources on GitHub).
  - Not worth a fix (AGENTS.md, Keep it simple):
    - Pillow 13 reads a 16-bit grey PNG with alpha as RGBA, so its line says colour read at 8 bits: Designer's grey
      outputs carry no alpha;
    - `measure.py`'s module docstring names only its own tools, though other modules share its tile helpers: so
      before the branch, and `_fitted`'s docstring says whom it serves;
    - `compare_to=''` is taken as no comparison;
    - `test_pil_facts.py`'s docstring doesn't name `map_comparison._read_map` among those relying on its facts;
    - the `floor` check's comment "for the checks after this one", with none after it; the recompute check's name
      claiming a recompute it can't confirm (generation 3, docs only, its comment saying so).
  - The tests reviewer's note on Rethink the design when fixes chain: two `render_sbs` renders always compute afresh,
    so the recompute check would need no size change. Not taken: TST-1327 and TST-1330 refine one check, not fixes of
    an earlier fix's side effects, and the approved text names exports.
- **Not verified:** none.
- **Resolutions assessed:** SRV-352 to SRV-357, TST-1321 to TST-1331 hold. Questioned: TST-1325 (by TST-1332).
- **Findings:** SRV-358, SRV-359, TST-1332 to TST-1334: 5 Low. The code reviewer's tolerance printed with `%g`, given
  as unspecified, is SRV-359: `test_no_figure_is_in_scientific_notation` claims no figure is. The longest chain still
  growing is at generation 2 (TST-1325).
- **Converged:** an Opus round of the entire branch found only a few Low ones (the `project-code-review` skill, step 7).
- **Checked and found fine:** the feature end to end (pairing, figures, verdicts, errors, the result's shapes);
  8-bit against 16-bit values giving equal floats; the PNG header's bit depth; `_max_pooled`; the placement of
  `_over` and `_fitted`; the registration and hints; the docs; the test split and moves; each unit test failing
  without the code it guards; the live checks' put-backs, independence and regexes; types.

---

## High

## Medium-high

## Medium

## Low-medium

- [x] **SRV-352 · A difference equal to the tolerance can fail, from float rounding** · `mcp_server/server_tools/map_comparison.py:67-70` · confirmed · found 2026-12-11 by two reviewers (Sonnet)
  - **Defect.** `difference > tolerance` compares float quotients: `fl(132/255) - fl(130/255)` is above `fl(2/255)`.
    The design and `_compared_map`'s docstring say a difference equal to the tolerance passes. The unit test
    (`test_output.py:244-255`) uses pairs with 0 on one side, where the quotient is exact, so it can't see it.
  - **Scenario.** An agent passes `tolerance=2/255` ("two 8-bit steps"). A map whose pixels differ by exactly two steps
    at bright values (130 against 132) reads FAIL with "N over the tolerance", while its line says max 2 8-bit steps.
    Of the 8-bit pairs `(a, a+2)`, 65 of 254 do this; for k=1, 48 of 255; 16-bit pairs alike.
  - **Fix.** Compare with a margin far below a 16-bit step (1.5e-5), or in integer steps of the read precision, and
    test with nonzero values on both sides, bright and dark. The same `d > tolerance` is in `node_stats`'
    `_diff_lines` (`measure.py:170`), tested the same way (`test_pixels.py:247`): fix the pattern there too.
  - **Resolution: done**.
    - **Test:** `test_map_comparison.py::test_a_difference_equal_to_the_tolerance_passes_between_values_neither_0`
      (8-bit 31 to 33 and 130 to 132 at 2/255; 16-bit 30 to 33 and 64509 to 64512 at 3/65535), and
      `test_pixels.py::test_a_difference_equal_to_the_tolerance_is_not_counted_between_values_neither_0` for
      `node_stats`. Before the fix, both pixels counted as over ("2 over the tolerance", "over 0.00784314: 2 px").
    - **Cause:** `difference > tolerance` on floats: `fl((a+k)/n) - fl(a/n)` can round above `k/n`.
    - **Fix:** `measure._over` counts a difference only when it passes the tolerance by more than 1e-9, far below a
      16-bit step (1.5e-5). `_compared_map` and `node_stats`' `_diff_lines` both use it.
    - **Also covered:** no other tolerance comparison in `server_tools` or `designer_helpers` (the developer's grep).

- [x] **SRV-353 · The docstring says the default tolerance lets render noise through; `render_sbs`' noise passes it** · `mcp_server/server_tools/output.py:401` · confirmed · found 2026-12-11 by two reviewers (Sonnet)
  - **Defect.** "A render computed again isn't bit-identical: the default tolerance lets that noise through (ROADMAP.md
    item 17 gives the figures)." Item 17's figures: two exports up to 257/65535, under the default's 524; but two
    `render_sbs` renders reach 854 in ambient occlusion, and an export against a render 824 in roughness. No check
    holds the sentence (TST-1323). The ROADMAP pointer serves no agent reading the schema, and item 17 will go.
  - **Scenario.** An agent renders a graph twice with `render_sbs`, or compares an export with a render, reads the
    docstring and expects PASS; it gets FAIL on an unchanged graph and looks for a change that isn't there.
  - **Fix.** Narrow the sentence to what the tests hold (exports of one graph computed again, TST-1323), saying a
    render through `render_sbs`, or against an export, can differ more. The reason for the default goes in a comment
    beside it, with the ROADMAP pointer, not in the tool's docstring.
  - **Resolution: done**.
    - **Test:** TST-1323's live check holds the docstring's sentence on exports.
    - **Fix:** the docstring says two exports of one graph computed again pass at the default, and that two
      `render_sbs` renders, or an export against a render, can differ more. The default's reason is a comment beside
      it, with the ROADMAP item 17 pointer.
  - Questioned by SRV-357 (2026-12-11)

- [x] **TST-1321 · GUIDE's new line doesn't say to export to another folder** · `mcp_server/GUIDE.md:75-76` · confirmed · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** "After a change that should leave the output as it was, export again and compare the new maps to
    those exported before". `export_outputs`' `output_dir` has no default, and nothing says it must differ.
  - **Scenario.** An agent exports again into the same folder, overwriting the maps from before, then compares the
    folder with itself: every map "PASS identical", a false all-clear.
  - **Fix.** Say to export to a new folder, keeping the earlier one.
  - **Resolution: done**.
    - **Fix:** GUIDE says to "export again into a new folder and compare it with the folder exported before".

## Low

- [x] **SRV-354 · The docstring says the result is text then a sheet, but it is the text alone when no map was compared** · `mcp_server/server_tools/output.py:392` · confirmed · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** "text, then a sheet of difference tiles"; the code returns `[text]` when no map could be compared
    (`return [text, _sheet(tiles)] if tiles else [text]`), as the design says.
  - **Scenario.** Every map is missing from one folder or of another size; an agent expecting an image gets none.
  - **Fix.** Say the text comes alone when no map could be compared.
  - **Resolution: done**.
    - **Fix:** the docstring adds "or the text alone when no map could be compared".

- [x] **SRV-355 · `image_reading.py`'s docstrings name only the reference tools and `preview_maps` as its readers** · `mcp_server/server_tools/image_reading.py:1-3` · confirmed · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** "For the reference tools, _reference_pixels turns the image into pixels 0..1": `map_comparison.py`
    now reads maps with `_open_image`, `_integer_scale` and `_reference_pixels` too.
  - **Scenario.** A change to `_reference_pixels` made for the reference tools changes `compare_to`'s figures, and the
    docstring gives no hint of it.
  - **Fix.** Name `map_comparison.py` among the readers, in the module's docstring and where `_reference_pixels`' is.
  - **Resolution: done**.
    - **Fix:** `image_reading.py`'s module docstring and `_reference_pixels`' name `map_comparison.py` as a reader.

- [x] **TST-1322 · No test that a map's difference is the largest over its channels** · `tests/unit/test_output.py:311` · confirmed · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** The design and the docstring say the per-pixel difference is the largest over the channels; every
    colour test changes channel 0 only, so `each[:, :, 0]` or a sum would pass.
  - **Scenario.** A refactor reads one channel; a change of basecolor's blue reads PASS identical.
  - **Fix.** A colour pair differing in G by 3 steps and in B by 5 at one pixel, and in B alone at another: max 5.
  - **Resolution: done**.
    - **Test:** `test_map_comparison.py::test_a_pixels_difference_is_the_largest_over_its_channels`: G by 3 and B by 5
      at one pixel, B by 2 at another, so max 1285/65535, mean 450, FAIL. It passed with the code as it was; a seeded
      bug reading channel 0 only, or summing the channels, fails it.
  - Questioned by TST-1328 (2026-12-11)

- [x] **TST-1323 · No live check holds the default tolerance against an export computed again** · `tests/test_all_tools/render/checks.py:480-498` · confirmed · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** The approved step 2 asked for "two exports of the unchanged graph pass at the default `tolerance`".
    The check compares an export with a copy of itself, always identical. Two exports back to back are byte-identical
    anyway (Designer reuses its result; ROADMAP item 17), so a real pair needs the graph computed again.
  - **Scenario.** A change of the default, or of the comparison, that fails a graph computed again goes unseen.
  - **Fix.** Compute the graph again between two exports (change its size and set it back, as step 1 did), and check
    PASS at the default, with a largest difference above 0. The render graph's height measured 2-3/65535 against the
    default's 524, so the check doesn't rest on the noise's size.
  - **Resolution: done**.
    - **Test:** `check_preview_maps_passes_a_graph_computed_again` exports, sets the graph's size to 256 and back (both
      answers checked), exports again, and requires PASS at the default; its detail is the matched line. Red: with
      `tolerance` 0 in a scratch edit it failed 3 of 3 ("FAIL height: max 3/65535"); with the edit reverted it passed.
    - **Why it can't require a difference:** a graph computed again gave identical maps in 2 of 8 recomputes (the
      developer, 2026-12-11). Requiring a difference would fail at random, and nothing tells an identical recompute
      from none.
  - Questioned by TST-1327 and TST-1330 (2026-12-11)

- [x] **TST-1324 · Three comments cite PLAN.md, which the branch deletes before the merge** · `tests/unit/test_output.py:183`, `tests/test_all_tools/render/checks.py:481`, `:504` · confirmed · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** "(PLAN.md, The design)", "(PLAN.md, step 2)": PLAN.md never enters `main` (the `delegate` skill).
  - **Scenario.** After the squash a reader follows the pointer to a file that isn't there.
  - **Fix.** Cite ROADMAP item 1, and item 17 for the cache fact, or say the reason in place.
  - **Resolution: done**.
    - **Fix:** the citations point to ROADMAP item 1, and to item 17 for the cache fact.

- [x] **TST-1325 · Behaviours of the design without a unit test** · `tests/unit/test_output.py` · confirmed · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** No test for: a negative `tolerance` refused (`ge=0`; precedent `test_default_output.py:332`);
    `tolerance` ignored without `compare_to`; a sheet of several tiles (one per compared map, in order, each label,
    none for a map not compared beside compared ones); the compare path's errors naming both folders; an empty
    `crop` on the compare path.
  - **Scenario.** A refactor drops a tile or mislabels one, or loses a folder from an error, and every test passes.
  - **Fix.** A few lines each; the two-map test can check its labels and the sheet's width.
  - **Resolution: done**.
    - **Test:** new tests: a negative `tolerance` refused; `tolerance` ignored without `compare_to`; the tiles in
      order, with their labels and the sheet's width, and none for a map not compared; the errors naming both folders;
      an empty `crop` refused in a comparison. Each passed with the code as it was. A seeded bug fails each of the
      others: `ge=-1`, a tile dropped, one folder named, the crop skipped. The test of `tolerance` ignored has none.
  - Questioned by TST-1332 (2026-12-11)

- [x] **TST-1326 · The live check's put-back of `floor` repeats the prepared value and isn't checked** · `tests/test_all_tools/render/checks.py:512` · confirmed · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** The `finally` sets `floor` to `[0.25] * 4`, the value `render/preparations.py:46` sets, written again,
    and ignores the call's answer; the check at :140 checks its put-back.
  - **Scenario.** The prepared value changes, or the put-back fails: the graph is left with another `floor`, unseen.
  - **Fix.** Read `floor` before the change and put that value back, checking the answer.
  - **Resolution: done**.
    - **Fix:** the check reads `floor`'s old value from the `set` op's `old -> new` answer, stops if it has none, and
      puts that value back in its `finally`. A `self-test` check confirms the put-back's answer. No red against the old
      code: its put-back wrote the same value.

- [x] **SRV-356 · `_over`'s docstring gives its example's rounding as about 1e-17; it is 8.3e-17** · `mcp_server/server_tools/measure.py:160-162` · confirmed · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** "132/255 - 130/255 is above 2/255 by about 1e-17": Python gives 8.3e-17; 1.4e-17 is the dark pair's
    (31 to 33).
  - **Scenario.** A reader weighing the 1e-9 margin takes a figure eight times too small; no behaviour changes.
  - **Fix.** Say "about 1e-16", or drop the figure.
  - **Resolution: done**.
    - **Fix:** the docstring says "about 1e-16".

- [x] **SRV-357 · The narrowed docstring says exports of any graph computed again pass; one map of one graph is checked** · `mcp_server/server_tools/output.py:400-401` · confirmed · follows SRV-353, generation 2 · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** "Two exports of one graph computed again pass at the default tolerance. Two render_sbs renders, or an
    export against a render, can differ more." The live check holds the first sentence for the render graph's
    `height` (2-3/65535 against 524). Ambient occlusion's export noise reached 242 in three pairs, while one
    `render_sbs` pair of the same graph reached 854: a run of exports may pass the default too. "Can differ more" has
    no check and doesn't say more than what. The comment beside the default cites ROADMAP item 17 alone, which will
    be deleted.
  - **Scenario.** An agent exports an ambient-occlusion-heavy graph twice after a change that alters nothing, expects
    PASS from the docstring, gets FAIL in a few pixels and looks for a change that isn't there.
  - **Fix.** Make the claim smaller: say renders computed again aren't bit-identical, so a FAIL with a few pixels over
    the tolerance can be that noise, the line's counts telling it from a change; no promise that exports pass. Keep
    the figure the default rests on (257/65535, one 8-bit step) in the comment beside it.
  - **Resolution: done**.
    - **Fix:** the docstring promises nothing about exports passing: "Renders computed again aren't bit-identical, so a
      FAIL with a few pixels over the tolerance can be that noise. The line's counts tell it from a change." The
      comment above the default gives its figure (twice one 8-bit step, 257/65535, rounded up) and the ROADMAP pointer.

- [x] **TST-1327 · The recompute check doesn't check the size change that makes the graph compute again** · `tests/test_all_tools/render/checks.py:519` · confirmed · follows TST-1323, generation 2 · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** `await c('set_graph_size', {'size_log2': log2 - 1, ...})` drops its answer; only the put-back's is
    checked. `ctx.c` returns a tool error instead of raising. TST-1323's resolution says "both answers checked".
  - **Scenario.** The first size change is refused or does nothing; the put-back still answers the old size, the two
    exports are back to back and byte-identical, and "PASS height: identical" passes the check: the uncomputed pair
    TST-1323 was raised to remove.
  - **Fix.** Check the first answer names the halved size.
  - **Resolution: done**.
    - **Test:** the check requires the first `set_graph_size` answer to read `default 256 px`. Red: a scratch edit
      asking for the size the graph had failed it ("default 512 px"); reverted, it passed.
    - **Cause:** the first answer was dropped, so a refused size change left two exports back to back.
    - **Fix:** the answer is checked, and the check returns after its put-back when the size didn't halve, so no PASS
      on an uncomputed pair follows.

- [x] **TST-1328 · The channel test passes for a reader of channel B alone** · `tests/unit/test_map_comparison.py:223-232` · confirmed · follows TST-1322, generation 2 · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** B is the largest channel at both pixels (G 3 and B 5; B alone 2), so `each[:, :, 2]` gives the same
    line. The comment says one channel read, or a sum, differs.
  - **Scenario.** A refactor reads the last channel only; the test passes.
  - **Fix.** Make the second pixel's difference G alone (`changed[0, 1, 1] = 2`): the expected line stays, and every
    single-channel read changes it.
  - **Resolution: done**.
    - **Test:** the second pixel's difference is G alone; the expected line is unchanged. A seeded reader of channel B
      alone passed the old test and fails the new one; the code as it is passes it.

- [x] **TST-1329 · `image_files.py`'s docstring names `test_output.py` as a user, not `test_map_comparison.py`** · `tests/unit/image_files.py:5-6` · confirmed · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** After the move, `test_output.py` no longer imports `image_files`; `test_map_comparison.py` imports
    `drawn_labels` and `png_rgba16`.
  - **Scenario.** A change of `png_rgba16` checks the wrong test file's use of it.
  - **Fix.** Name `test_map_comparison.py` in both places.
  - **Resolution: done**.
    - **Fix:** the docstring names no user, saying the unit tests that use the helpers import them from here: with
      `test_map_comparison.py` added, the list still lacked `test_selftest_mesh_renders.py` and `reference_results.py`
      (`/simplify`'s finding).

- [x] **TST-1330 · The recompute check's comment says identical maps came in 1 of 3 runs; the record says 2 of 8** · `tests/test_all_tools/render/checks.py:507-508` · confirmed · follows TST-1323, generation 2 · found 2026-12-11 by two reviewers (Sonnet)
  - **Defect.** "gave identical maps in 1 of 3 runs (measured 2026-12-11)"; TST-1323's resolution says 2 of 8
    recomputes, ROADMAP item 17 three pairs, none identical.
  - **Scenario.** A reader can't tell which figure holds, or how often a recompute is identical.
  - **Fix.** Drop the figure and cite REVIEW.md TST-1323, whose record the developer makes right if it isn't.
  - **Resolution: done**.
    - **Fix:** the comment says "identical maps in some runs (REVIEW.md TST-1323)". TST-1323's "2 of 8" was right when
      written; the developer's later recompute differed (2/65535), so 2 identical of 9 in this session.

- [x] **TST-1331 · The `floor` put-back's value is a `list[Any]`** · `tests/test_all_tools/render/checks.py:549` · confirmed · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** `floor = list(literal_eval(was.group(1)))`: `literal_eval` returns `Any`, which mypy doesn't report in
    an expression (`.claude/rules/python.md`).
  - **Scenario.** A wrong shape of the answer reaches `apply_edits` untyped.
  - **Fix.** `[float(v) for v in literal_eval(was.group(1))]`.
  - **Resolution: done**.
    - **Fix:** `[float(v) for v in literal_eval(was.group(1))]`. No red: mypy reports no `Any` inside an expression.

- [x] **SRV-358 · An enlarged difference tile is resampled bicubic: a lone differing pixel isn't white, its neighbours not black** · `mcp_server/server_tools/map_comparison.py:119` · measured · found 2026-12-11 by a reviewer (Opus)
  - **Defect.** `_fitted` resizes with Pillow's default filter (bicubic). `_max_pooled` handles only shrinking, so a
    map or a `crop` smaller than `tile_size` is enlarged smoothly. The docstrings say "white at its largest difference,
    black where none" (`output.py:402-403`, `_difference_tile`'s).
  - **Scenario.** A 256-pixel `render_sbs` render shown at the default 384: the lead's probe gave a lone differing
    pixel a largest value of 224, blurred over 9 pixels.
  - **Fix.** Enlarge the difference tile with `NEAREST`, the plain preview keeping its filter; a test with a lone pixel
    in a map smaller than the tile.
  - **Resolution: done**.
    - **Test:** `test_map_comparison.py::test_a_lone_differing_pixel_stays_white_and_alone_on_a_tile_larger_than_the_map`
      (an 8-pixel map at `tile_size` 64: the pixel's 8x8 block 255, nothing else lit). Before the fix the tile held
      blurred values (0, 2, 3, 5 ... 31) and no white block.
    - **Cause:** `_fitted` enlarged with Pillow's default filter, bicubic.
    - **Fix:** `measure._fitted` takes `resample`, Pillow's own filter when None; `_difference_tile` passes `NEAREST`,
      and the plain preview's call is unchanged.
    - **Also covered:** `_fitted`'s one other caller is the plain preview, left as it was.

- [x] **SRV-359 · The first line prints the tolerance with `%g`, in scientific notation below 1e-4** · `mcp_server/server_tools/map_comparison.py:136-142` · confirmed · found 2026-12-11 by a reviewer (Opus)
  - **Defect.** `'... within the tolerance %g ...' % tolerance` gives `4.57771e-05` for 3/65535, while every other
    figure goes through `_figure`. `test_no_figure_is_in_scientific_notation` claims no figure is, at a tolerance of 0.4.
  - **Scenario.** An agent passes `tolerance=3/65535` and reads `4.57771e-05` beside figures written plainly.
  - **Fix.** Print the tolerance without scientific notation, and test it with a small tolerance.
  - **Resolution: done**.
    - **Test:** `test_map_comparison.py::test_no_figure_is_in_scientific_notation` at `tolerance=3/65535` expects
      `the tolerance 0.0000457771`; it failed first with `4.57771e-05`.
    - **Cause:** the first line printed the tolerance with `%g`.
    - **Fix:** `_figure` (moved to `measure.py`) takes `digits`; the tolerance is printed with 6, `%g`'s precision.
    - **Also covered:** `node_stats`' `_diff_lines` printed `over %g`; it uses `_figure` too, with
      `test_pixels.py::test_a_small_tolerance_is_in_plain_notation` failing first (`over 4.57771e-05`). For 0.002, 2/255
      and 0.3, the values the live checks use, the text is the same as before.

- [x] **TST-1332 · Two pairs of unit tests check one path; one test of each can't fail** · `tests/unit/test_map_comparison.py:218`, `:247` · confirmed · follows TST-1325, generation 2 · found 2026-12-11 by a reviewer (Opus)
  - **Defect.** `test_tolerance_is_ignored_without_compare_to` repeats `test_output.py:179`'s call with `tolerance=0`
    added and the same assertion; `test_a_name_in_neither_folder_is_refused` and the `'a name in neither'` case of
    `test_the_errors_of_a_comparison_name_both_folders` take one branch, each checking half of one message.
  - **Scenario.** Twice the tests for one behaviour, one of each pair never seen failing.
  - **Fix.** Keep one test of each pair: `tolerance=0` in `test_output.py`'s test; the name and both folders in one
    test of the error.
  - **Resolution: done**.
    - **Fix:** `test_tolerance_is_ignored_without_compare_to` removed, its `tolerance=0` and map moved into
      `test_output.py::test_without_compare_to_the_result_is_the_image_alone`; `test_a_name_in_neither_folder_is_refused`
      removed, `test_the_errors_of_a_comparison_name_both_folders` asserting each message whole.

- [x] **TST-1333 · No test that sizes are checked before the crop** · `tests/unit/test_map_comparison.py:170` · confirmed · found 2026-12-11 by a reviewer (Opus)
  - **Defect.** The design reads maps at full resolution, then crops; `_compared_map` checks sizes first. No test
    combines a size difference with `crop`.
  - **Scenario.** A refactor crops each map as it reads it; a 512-pixel map against a 1024-pixel one with a crop is
    compared on mismatched content instead of "not compared, sizes differ", and every test passes.
  - **Fix.** The `'sizes'` case with a `crop` too, expecting the same line.
  - **Resolution: done**.
    - **Test:** `test_maps_not_compared_fail_saying_why_with_no_tile` runs whole and with `crop=(0, 0, 2, 2)`, expecting
      the same lines. It passed with the code as it is; a seeded crop before the size check fails the cropped case.

- [x] **TST-1334 · No test pins a tile's scaling to its largest difference** · `tests/unit/test_map_comparison.py:87`, `:113` · confirmed · found 2026-12-11 by a reviewer (Opus)
  - **Defect.** The only checks of a differing tile assert its largest value is 255; their differences are whole
    8-bit steps, so a fixed amplification (`pooled * 255`) clips to white and passes.
  - **Scenario.** Such a refactor makes a 16-bit map's 3/65535 noise an almost black tile labelled "max 3/65535".
  - **Fix.** A tile with no resampling (a 64-pixel map at `tile_size` 64): two differing pixels, one twice the other,
    read 255 and about 128, the rest 0.
  - **Resolution: done**.
    - **Test:** `test_map_comparison.py::test_a_tiles_white_is_its_largest_difference`: a 64-pixel 16-bit map on a
      64-pixel tile, pixels differing by 6 and 3/65535, read 255 and 128, two pixels lit. It passed with the code as it
      is; a seeded fixed `* 255` amplification fails it.
