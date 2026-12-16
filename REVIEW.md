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

**Last used:** PLG-45, SRV-389, HLP-398, INS-94, TST-1386, AGT-158.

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
| Low | 0 | 10 |
| **Total** | **0** | **12** |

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
| 2026-12-16, step 6 is built | Opus (developer) | 1 | 0 | 0 | 321,241 | 22 min |
| 2026-12-16, the first: step 6 | Sonnet | 1 | 6 [1 Low-medium, 5 Low] | 6 [1 Low-medium, 5 Low] | 211,097 | 9 min |
| 2026-12-16, the first review's fixes | Opus (developer) | 1 | 0 | 0 | 70,925 | 16 min |
| 2026-12-16, the second: the first review's fixes | Sonnet | 1 | 0 | 0 | 176,480 | 7 min |
| 2026-12-16, TST-1383's live run | Opus (developer) | 1 | 0 | 0 | 1,543 | 1 min |
| 2026-12-16, step 9 is built | Opus (developer) | 1 | 0 | 0 | 412,094 | 34 min |
| 2026-12-16, the third: step 9 | Sonnet | 1 | 3 [1 Low-medium, 2 Low] | 3 [1 Low-medium, 2 Low] | 176,547 | 8 min |
| 2026-12-16, the third review's fixes | Opus (developer) | 1 | 0 | 0 | 133,841 | 3 min |
| 2026-12-16, the fourth: the entire branch | Opus | 1 | 3 [3 Low] | 3 [3 Low] | 269,384 | 6 min |
| 2026-12-16, the fourth review's fixes | Opus (developer) | 1 | 0 | 0 | 61,874 | 8 min |
| **Total** | | 10 | 12 [2 Low-medium, 10 Low] | 12 [2 Low-medium, 10 Low] | 1,835,026 | 114 min |

## Review log

### 2026-12-16: the picture beside the 3D shot, and the clearer error (step 6 of ROADMAP items 142 and 86)

- **Scope:** `git diff 1a09603 6253130 -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer (Sonnet) on the whole diff. The lead settled each suspicion by reading, and one by measuring.
  Not worth a fix:
  - the transparent part of a picture shows its stored colours: a photo has none;
  - the whole file is read again for each shot. Measured outside Designer: 0.04 s for 1300 x 1300, 0.25 s and 1 GB for 12
    megapixels, 1 s and 3.8 GB for 48. `compare_to_reference` reads it the same way;
  - GUIDE.md's Tune and Measure lines don't name `reference_path`: the section on matching a picture will, if the trial
    keeps it.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** TST-1382 (Low-medium), SRV-386, SRV-387, SRV-388, HLP-396, TST-1383 (Low).
- **Checked and found fine:** every refusal comes before Designer is asked and leaves no folder behind; a JPEG's EXIF
  turn; 16-bit and 32-bit files; the sheet's sizes in each row of the unit table; `arrange_graph` through `_node`; each
  new unit test fails without its change.

### 2026-12-16: the first review's fixes

- **Scope:** `git diff 6253130 028a712 -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer (Sonnet) on the whole diff, by reading.
- **Not verified:** none.
- **Resolutions assessed:** TST-1382, SRV-386, SRV-387, SRV-388, HLP-396, TST-1383: all hold.
- **Findings:** none. Not worth a fix: one sentence of a test's docstring is imprecise for the widest panel; a parameter
  of the self-test's `sides` has the name of an imported function.
- **Unspecified:** a thin region, such as 1000 x 50, makes the shot beside it as low as the region. No doc says whether an
  agent should be told.
- **Checked and found fine:** `_load_reference`'s other users after its split; every place that refuses an unknown node;
  each new test fails without its fix.

### 2026-12-16: the view as a pure option, and the line on a current shot (step 9)

- **Scope:** `git diff aa1cb09 aab4d2f -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer (Sonnet) on the whole diff, by reading. Not worth a fix:
  - the line says "as they are now" and not "Designer had finished computing": an idle engine alone proves nothing of the
    material (`mcp_server/designer_helpers/shot3d.py`, the docstring), and the user was told the line's words;
  - "the same shot looks the same" rests on one pair with the GPU path tracer, 0 grey levels apart. A little noise would
    leave it true.
- **Not verified:** none.
- **Resolutions assessed:** SRV-387 holds with its new line.
- **Findings:** SRV-389 (Low-medium), HLP-397, TST-1384 (Low).
- **Checked and found fine:** each case where the line shows and where it stays out, and that no simpler rule keeps it
  from a contradicting line; no text left pushes `reference_path`; the tests fail without their change.

### 2026-12-16: the entire branch, Opus

- **Scope:** `git diff main...3a8b67b -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`.
- **How:** one reviewer (Opus) on the whole diff, by reading.
- **Not verified:** none.
- **Resolutions assessed:** TST-1382, SRV-386, SRV-387, SRV-388, HLP-396, TST-1383, SRV-389, HLP-397, TST-1384: all hold.
  HLP-396's "Also covered" is questioned by HLP-398.
- **Findings:** HLP-398, TST-1385, TST-1386 (Low). **The reviews converge with this round.**
- **Checked and found fine:** the order of a result's lines with a picture; `screenshot_designer`'s docstring read from the
  top; no text pushes the picture; the neighbouring cases of the picture and of the hint; the live checks that read
  these lines; nothing simpler keeps the line on a current shot from contradicting another; ROADMAP's two notes agree.

The longest chain: HLP-396 → HLP-398, generation 2.

---

## High

## Medium-high

## Medium

## Low-medium

- [x] **TST-1382 · The live check of a `ref` counts three nodes, and the category's graph has five** · `tests/test_all_tools/batch/checks.py:362` · confirmed · found 2026-12-16 by a reviewer (Sonnet)
  - **Defect.** `len(ids) == 3` holds only on the prepared graph. In `run()`, the check comes after the first batch, whose
    uniform and blend are deleted further down.
  - **Scenario.** The `batch` category fails in the final check, on correct code. The scratch run passed, as it ran the
    check on the prepared graph alone.
  - **Fix.** Drop the count. Keep that the node added is listed, and that every id is digits.
  - **Resolution: done**.
    - **Test:** the `batch` category whole, in its own order: the check failed, listing five ids, then passed (66 checks).
    - **Cause:** the count was taken from the prepared graph.
    - **Fix:** the count is gone.

- [x] **SRV-389 · A shot without `graph=` is called doubtful, and shooting again doesn't help it** · `mcp_server/server_tools/views.py:336-338` · confirmed · found 2026-12-16 by a reviewer (Sonnet)
  - **Defect.** "A 3D shot that doesn't show [...] its material with no such line, may be the view's last frame too. Shoot
    again with the same set-up before judging it." The line never comes without `graph=`, so every such shot reads as
    doubtful. Where one does show an older material, the view had stopped following the graph
    (`mcp_server/designer_helpers/shot3d.py`, the docstring), and the same shot again shows it again.
  - **Scenario.** An agent shoots without `graph=`, sees the old material, shoots again as told, gets the same image, and
    takes the view for stuck: what the new line was to prevent.
  - **Fix.** Shooting again is for the mesh and the view the call set. Of the material, the docstring says that without
    `graph=` the shot shows what the 3D view follows, which an edit may not have reached, and to pass `graph=`.
  - **Resolution: done**.
    - **Test:** none new, as a docstring changed: the tests that read it, its length among them, passed.
    - **Cause:** the sentence on an old frame was stretched to the material, which another thing makes old.
    - **Fix:** "Without graph=, it shows the 3D view's material, which an edit may not have reached: pass graph=. A 3D shot
      lacking the mesh or view the call set may be an old frame: shoot again with the same set-up." 3,924 characters in
      all, 2 more than before.
    - **Also covered:** GUIDE.md's line on `graph=` says the same.

## Low

- [x] **SRV-386 · A very wide region or crop fails after the shot, with Pillow's error** · `mcp_server/server_tools/views.py:166-167` · confirmed · found 2026-12-16 by a reviewer (Sonnet)
  - **Defect.** `max_size * im.height // im.width` is 0 when a side is over `max_size` times wider than high, and
    `resize` refuses a height of 0: "ValueError height and width must be > 0".
  - **Scenario.** `reference_region=[0, 0, 3000, 2]` at `max_size` 1000: Designer takes the shot, then the call fails
    with a message that names no parameter.
  - **Fix.** The common height is at least 1, as the width is already. No refusal of its own.
  - **Resolution: done**.
    - **Test:** a 300 x 1 picture at `max_size` 100 failed with Pillow's error, then passed (`tests/unit/test_view3d.py`).
    - **Cause:** the height was rounded down to 0.
    - **Fix:** the height is at least 1. Such a strip comes out wider than `max_size`, as `_beside`'s docstring says.
    - **Also covered:** a very wide `crop`, by the same line. `_fitted` had the guard already.

- [x] **SRV-387 · The result doesn't say which part of the picture it shows** · `mcp_server/server_tools/views.py`, the result's last line · confirmed · found 2026-12-16 by a reviewer (Sonnet)
  - **Defect.** A region past the picture's edge is cut to it without a word, and the result gives no size of the file.
    `compare_to_reference` prints the size it compared.
  - **Scenario.** An agent picks `reference_region` in the file's own pixels, from an image it has seen scaled down. It
    needs the file's size for the next close-up, and has to find it elsewhere.
  - **Fix.** The line that names the sides gives the region shown and the file's size, such as "Right: the reference,
    [0, 500, 1100, 1300] of 1300x1300 px".
  - **Resolution: done**.
    - **Test:** a region, a region past the edge, a photo turned by EXIF and a region of it: each lacked the part and the
      size, then passed (`tests/unit/test_view3d.py`).
    - **Cause:** the line was a constant.
    - **Fix:** "Right: the reference, [10, 5, 20, 10] of 20x10 px." `_load_reference` is split, so the file is opened once.
    - **Also covered:** `compare_to_reference` prints the size of the cut, left as it is.

- [x] **SRV-388 · `max_size` says the image's longest side, and the image with a picture is wider** · `mcp_server/server_tools/views.py:182-184` · confirmed · found 2026-12-16 by a reviewer (Sonnet)
  - **Defect.** With `reference_path`, `max_size` limits each side, so the image is up to twice as wide. Its description
    says "The image's longest side in pixels, at most".
  - **Scenario.** An agent that keeps `max_size` small to save tokens pays up to twice what the docstring tells it.
  - **Fix.** The description says that each side is limited with `reference_path`.
  - **Resolution: done**.
    - **Test:** the description lacked the line, then had it (`tests/unit/test_view3d.py`).
    - **Cause:** the text was older than the second image.
    - **Fix:** "With reference_path, each side's, so the image is up to twice as wide."
    - **Also covered:** nothing else says it.

- [x] **HLP-396 · The hint on a `ref` comes where no `ref` was used, and misses `describe_graph`** · `mcp_server/designer_helpers/core.py:495-500`, `:439` · confirmed · found 2026-12-16 by a reviewer (Sonnet)
  - **Defect.** Any id that isn't digits gets the hint: `'graph'` in an op that takes only a node, an empty id, and a
    missing `node` field ("node None not found in graph G (a ref names a node only in..."). And
    `describe_graph(node_ids=['late'])` prints only "not found: late".
  - **Scenario.** An op without its `node` field is told about refs, and the agent looks for a `ref` it never gave.
  - **Fix.** The hint only for a string that could be a `ref`: not empty and not `'graph'`. The same hint on
    `describe_graph`'s line.
  - **Resolution: done**.
    - **Test:** `'graph'`, an empty id and a missing field got the hint, and `describe_graph` gave none. Both failed, then
      passed, in unit tests and in the `batch` category.
    - **Cause:** the rule was "not digits", in one message only.
    - **Fix:** `_ref_hint` (`mcp_server/designer_helpers/core.py`), which both messages use.
    - **Also covered:** the nodes of functions and FX-Maps, through `_focused`.
  - Questioned by HLP-398 (2026-12-16)

- [x] **TST-1383 · The live check of the picture beside the shot fails in a large 3D panel** · `tests/test_all_tools/editor_panels_and_fit/checks.py:195-205` · confirmed · found 2026-12-16 by a reviewer (Sonnet)
  - **Defect.** `left.height > by_itself.shape[0]` holds only while the panel's shot is lower than the picture's region.
  - **Scenario.** A wider Designer window makes the shot as high as the region or higher, and the check fails on correct
    code. The trial's enlarged window gave shots of 1222 x 715.
  - **Fix.** Drop that comparison. The unit table checks the enlarging.
  - **Resolution: done**.
    - **Test:** the live check run on made-up renders in three panel sizes (`tests/unit/test_selftest_renders.py`): it
      failed at 1222 x 715 and 715 x 1240, then passed. Then the check itself, in a scratch run in Designer: 4 passed.
    - **Cause:** the comparison, and a second one: the check took the picture's left edge from the shot's size, which is
      rounded 1 px off in a wide panel.
    - **Fix:** the comparison is gone, and the picture is found from the right edge.

- [x] **HLP-397 · `shoot_3d`'s docstring puts the new line's sentence where the next one contradicts it** · `mcp_server/designer_helpers/shot3d.py:462-464` · confirmed · found 2026-12-16 by a reviewer (Sonnet)
  - **Defect.** "With `graph`, a render that shows its outputs as they are now is said too (CURRENT)." comes just before "A
    graph may already be what is shown, so it is no sign", which belongs to the list above it.
  - **Scenario.** A maintainer reads that a graph is no sign that the render is current, the opposite of what the code says.
  - **Fix.** The sentence goes after that paragraph, with a pointer to `_Applied` for its conditions.
  - **Resolution: done**.
    - **Test:** none new, as a docstring changed.
    - **Cause:** the sentence was added at the end of a list, before the list's closing remark.
    - **Fix:** it comes after that remark, and points to CURRENT's comment and to `_Applied`, which hold the conditions.
    - **Also covered:** nothing else.

- [x] **TST-1384 · A fake set-up's type says `object` where two bools are known** · `tests/unit/test_shot3d.py:1028` · confirmed · found 2026-12-16 by a reviewer (Sonnet)
  - **Defect.** `Iterator[object]` on a function that yields `_Applied(changed, current)`, a named tuple of two bools.
  - **Scenario.** A wrong value there goes unseen by mypy.
  - **Fix.** `Iterator[tuple[bool, bool]]`.
  - **Resolution: done**.
    - **Test:** lint and types pass. mypy still can't check the value yielded, as the helpers are a module made at run time.
    - **Cause:** the type was written for the old value's stand-in.
    - **Fix:** `Iterator[tuple[bool, bool]]`.
    - **Also covered:** no other `Iterator[object]` in `tests` or `mcp_server`.

- [x] **HLP-398 · Inside an FX-Map or a function, the hint on a `ref` names a tool that adds no node there** · `mcp_server/designer_helpers/core.py:489-501` · confirmed · follows HLP-396, generation 2 · found 2026-12-16 by a reviewer (Opus)
  - **Defect.** `_focused` and `open_graph(function=...)` give the hint for nodes that `set_fx_map` made too. It sends the
    agent to "the node id that call's result prints", of an `apply_edits` call.
  - **Scenario.** An agent makes the node `ring` with `set_fx_map`, then asks `describe_graph(node_ids=['ring'])` for it. The
    hint points to `apply_edits`, and the id is in `set_fx_map`'s result.
  - **Fix.** The words only, with no new branch: one sentence true of a `ref` and of a name given to `set_fx_map`.
  - **Resolution: done**.
    - **Test:** the hint's text in `tests/unit/test_batch_fields.py`: 4 tests failed, then passed. Live, the check of a `ref`
      used after its call: 5 passed, in a scratch run.
    - **Cause:** the hint was written for `apply_edits` alone, and then shared with the nodes of functions and FX-Maps.
    - **Fix:** "a ref names a node only in the later ops of the apply_edits call that adds it, and a name given to
      set_fx_map only in that call: anywhere else, give the node id the call's result prints". No new branch.
    - **Also covered:** every place the hint shows, as they share one text.

- [x] **TST-1385 · Two comments cite item 86 for the error on a `ref`, and its row doesn't mention it** · `ROADMAP.md`, item 86 · confirmed · found 2026-12-16 by a reviewer (Opus)
  - **Defect.** `core.py:494` and `batch/checks.py:352` send the reader to a row about the picture beside the render only.
  - **Scenario.** A maintainer looks for why the hint exists and finds nothing.
  - **Fix.** One clause in item 86's Done note.
  - **Resolution: done**.
    - **Test:** none, as a note changed: the docs tests pass.
    - **Cause:** the note was written from the item's own text, not from all that the trials led to.
    - **Fix:** item 86's note names the clearer error and the line on a current shot, both from item 142's trials.
    - **Also covered:** nothing else cites the item for them.

- [x] **TST-1386 · Two test helpers take `object` options where their type is known** · `tests/unit/test_view3d_helpers.py:1333`, `:1963` · confirmed · found 2026-12-16 by a reviewer (Opus)
  - **Defect.** `**options: object` in `set_up` and `_current`, where `View3dOptions` names each option.
  - **Scenario.** mypy misses a misspelled option or a wrong value in about 100 calls.
  - **Fix.** `**options: Unpack[View3dOptions]`, as `tests/unit/test_selftest_check_setups.py:280` has it.
  - **Resolution: done**.
    - **Test:** mypy, which found 7 errors in 6 calls, none a real bug: they gave `mesh=` beside `**options`. It passes now.
    - **Cause:** the options got their type later than these two helpers.
    - **Fix:** `**options: Unpack[View3dOptions]` in both.
    - **Also covered:** the 6 calls pass `mesh` among the options.
