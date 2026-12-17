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

**Last used:** PLG-45, SRV-392, HLP-410, INS-94, TST-1403, AGT-158.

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
| Medium | 0 | 1 |
| Low-medium | 0 | 4 |
| Low | 0 | 25 |
| **Total** | **0** | **30** |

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
| 2026-12-16, steps 2 and 3 are built | Opus (developer) | 1 | 0 | 0 | 564,194 | 47 min |
| 2026-12-16, the first: steps 2 and 3 | Sonnet | 2 | 5 [2 Low-medium, 3 Low] | 5 [2 Low-medium, 3 Low] | 473,719 | 11 min |
| 2026-12-16, the first: steps 2 and 3 | settling | 1 | 0 | 0 | 211,014 | 13 min |
| 2026-12-16, the first review's fixes | Opus (developer) | 1 | 0 | 0 | 117,787 | 27 min |
| 2026-12-16, the second: the first review's fixes | Sonnet | 1 | 2 [2 Low] | 2 [2 Low] | 221,182 | 11 min |
| 2026-12-16, step 1.3 is measured | Opus (developer) | 1 | 0 | 0 | 441,046 | 37 min |
| 2026-12-16, step 4 is built, and the second review's fixes | Opus (developer) | 1 | 3 [1 Medium, 2 Low] | 3 [1 Medium, 2 Low] | 282,353 | 107 min |
| 2026-12-16, the third: step 4 | Sonnet | 2 | 5 [5 Low] | 5 [5 Low] | 560,419 | 16 min |
| 2026-12-16, the third: step 4 | settling | 1 | 0 | 0 | 158,543 | 14 min |
| 2026-12-17, the third review's fixes | Opus (developer) | 1 | 0 | 0 | 236,742 | 100 min |
| 2026-12-17, the fourth: the third review's fixes | Sonnet | 1 | 2 [2 Low] | 2 [2 Low] | 265,296 | 11 min |
| 2026-12-17, the fourth review's fixes | Opus (developer) | 1 | 0 | 0 | 206,531 | 11 min |
| 2026-12-17, the fifth: the entire branch | Opus | 2 | 8 [2 Low-medium, 6 Low] | 8 [2 Low-medium, 6 Low] | 644,168 | 8 min |
| 2026-12-17, the fifth: the entire branch | settling | 1 | 0 | 0 | 265,665 | 18 min |
| 2026-12-17, the fifth review's fixes | Opus (developer) | 1 | 0 | 0 | 285,183 | 42 min |
| 2026-12-17, the sixth: the fifth review's fixes | Opus | 1 | 1 [1 Low] | 1 [1 Low] | 247,422 | 6 min |
| 2026-12-17, the sixth review's fixes | Opus (developer) | 1 | 0 | 0 | 68,787 | 14 min |
| 2026-12-17, the seventh: the entire branch again | Opus | 2 | 3 [3 Low] | 3 [3 Low] | 672,078 | 8 min |
| 2026-12-17, the seventh: the entire branch again | settling | 1 | 0 | 0 | 9,671 | 2 min |
| 2026-12-17, the seventh review's fixes | Opus (developer) | 1 | 0 | 0 | 59,249 | 15 min |
| **Total** | | 24 | 29 [1 Medium, 4 Low-medium, 24 Low] | 29 [1 Medium, 4 Low-medium, 24 Low] | 5,991,049 | 518 min |

## Review log

### 2026-12-16: `height_scale`, and the user's own strength in a shot (steps 2 and 3)

- **Scope:** `git diff 4eb35b6 90a4b21 -- . ':(exclude)PLAN.md'`.
- **How:** two reviewers (Sonnet), one on the code and README, one on the tests. The lead settled what reading could, and
  a runner measured the rest in a Designer of its own (RELIEF_GRAPH's edge on Plane (hi-res), 8 rows at strength 1 and
  25 at 3):
  - the user's view after the put-back: HLP-400 when it showed no graph. When it showed the graph, it came back right,
    also with no graph open in the editor;
  - `graph=` with no other load, over the user's 3: 25 rows with no height scale asked and with 3 asked, in a Designer
    just started too. So the path TST-1388 says no check takes works;
  - a Base color and a Roughness the user set: `graph=` keeps both. The shot was identical to the outputs put on the mesh
    by hand. OpenPBR Surface's panel has no Normal scale field.
- **Not worth a fix:** "tiling and shader model and height scale", three joined by "and", is accurate; no unit test sets
  a height scale of 0 in the set-up alone, where the server's test and the shot's both send one; no live check refuses
  a height scale on a mesh file of several materials, or shoots one with Override Material off, where `tiling`'s do on
  the same code; no check shoots a mesh file at a given strength, which the developer measured (25 rows).
- **Not verified:** none.
- **Left to step 4:** the option's "Each mesh of the Scene menu shows it but Cube and Plane, which have too few polygons"
  rests on one probe. Step 4 measures each mesh, and changes what those two show.
- **Resolutions assessed:** none in scope.
- **Findings:** TST-1388 and HLP-400 (Low-medium), TST-1389, TST-1390 and HLP-399 (Low).
- **Checked and found fine:** each path of a shot keeps or says the height scale (a change of mesh, a mesh file, an error
  halfway, Override Material off, several materials refused, "shown already"); 0 is passed on; the range and the numbers
  that aren't finite; no changed assertion is weaker than the one it replaces; the live check puts back what it changed.

### 2026-12-16: the fixes of the first review

- **Scope:** `git diff ec09611 1b5d8cc -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer (Sonnet) on the whole diff. The lead settled both suspicions by reading. Both fixes go with step 4.
- **Not verified:** none.
- **Resolutions assessed:** TST-1388, HLP-400, TST-1389, TST-1390 and HLP-399 hold. TST-1391 asks for a live check beside
  HLP-400's, and TST-1392 for a clear comment beside TST-1388's.
- **Findings:** TST-1391 and TST-1392 (Low). The longest chains are at generation 2.
- **Checked and found fine:** nothing compares what a load wrote with what was asked or with the user's file, but the
  test for the extra load, which is made when needed and only then; the live check fails for each half of the fix alone,
  and puts back what it changed; the counts and sums of REVIEW.md.

### 2026-12-16: `tessellation` (step 4), and the two fixes before it

- **Scope:** `git diff 1b5d8cc abc9913 -- . ':(exclude)PLAN.md'`.
- **How:** two reviewers (Sonnet), one on the code and docs, one on the tests. The lead settled what reading could. A
  runner measured the rest in a Designer of its own, in two runs (the second's tokens and time aren't known, as it was
  stopped for the night once its measurements were done):
  - the lost material, on `main` and here: HLP-401;
  - **settled as wrong:** that a shot's level stays behind. After a shot at 16 on the Sphere, or on Plane (hi-res) over
    the user's Plane, the mesh picked in the Scene menu was at 1, and so was the render of a shot with neither option.
    With the GPU path tracer picked then, a height scale's shot of Plane (hi-res) rendered at 1 and took 5 MB;
  - **settled as wrong:** that fixed row counts fail three checks at another width. At 206, 306 and 497 px: the Plane 14,
    26 and 25 rows at the default (10 wanted), the path tracer 19, 28 and 25 (12 wanted), and the height scale 6, 9 and
    8 rows at 1 against 19, 28 and 25 at 3. The last pair at 497 px is the developer's, at tessellation 1.
- **Not worth a fix:** a panel title of another form, which the guard on the path tracer takes for another renderer: a
  facts check holds Designer's form. "It changes nothing with the OpenGL renderer" and Cube "coarsely at 16" rest on
  dated probes (`state3d.py`).
- **Not verified:** none.
- **Resolutions assessed:** TST-1391 holds. TST-1392 holds, and TST-1396 asks for narrower words.
- **Findings:** HLP-401 (Medium), HLP-402, HLP-403, HLP-404, TST-1393, TST-1394, TST-1395 and TST-1396 (Low). The longest
  chain is at generation 3.
- **Suggested order:** HLP-401 and HLP-403 first, as both change the Saves after a load.
- **Simplifications:** the two constants named TESSELLATION, the most an agent may ask and the default, take two names;
  a failure of `check_designers_frame_gives_the_view_tables_poses` names the mesh's part.
- **Checked and found fine:** nothing changes before a refusal; the level is written with the mesh and put back with it;
  both names of the path tracer; the range; 16 by default, a level asked for, and the level shown when it is another; no
  changed assertion is weaker than the one it replaces; each live check puts back what it changed, the renderer too.

### 2026-12-17: the fixes of the third review

- **Scope:** `git diff f426aae 0faa37a -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer (Sonnet) on the whole diff. The lead settled both suspicions by reading. Not worth a fix: a call
  that loads nothing, or is refused after its first Save, copies the textures for nothing (0.05 s); a full disk ends the
  shot with the system's own error; a folder name holding ")", as Windows may have, hides the textures from the code that
  looks for them, on `main` too.
- **Not verified:** none.
- **Resolutions assessed:** HLP-402, HLP-403, HLP-404, TST-1394, TST-1395 and TST-1396 hold. HLP-401 holds for each graph
  known beforehand not to relink (HLP-405). TST-1393 doesn't (TST-1397).
- **Findings:** HLP-405 and TST-1397 (Low).
- **Checked and found fine:** the copy never touches a folder of the user's; a cleared temp folder; two Designers, as an
  agent's has a temp folder of its own; the backup and the put-back; `_sf_load`'s wait and its limit; the mid-glide
  measurement taken out, as the check still compares the camera after the load; the lines on the level read back.

### 2026-12-17: the entire branch

- **Scope:** `git diff main...7f7cd9d -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`.
- **How:** two reviewers (Opus), one on the code and docs, one on the tests. A runner measured four suspicions in a
  Designer of its own: HLP-406, HLP-407 and TST-1398 are real. Settled as not shown: that a relink of a graph that feeds
  fewer channels loses what an earlier graph fed. In three pairs of graphs the view was identical before and after, with a
  height scale's shot and a camera's, though no shot proved that the channel left over changes the render.
- **Not worth a fix:** on Windows, the copied textures' path mixes `/` and `\`, which nothing here can check; the two
  planes' check and the tessellation's both shoot the plain Plane flat, at two strengths.
- **Not verified:** none.
- **Resolutions assessed:** HLP-399, HLP-401 to HLP-404, TST-1388 to TST-1390, TST-1392, TST-1393, TST-1396 and TST-1397
  hold. Questioned: HLP-400 (HLP-407), HLP-405 (HLP-408), TST-1391 (TST-1399), TST-1394 (TST-1398) and TST-1395
  (TST-1400).
- **Findings:** HLP-406 and HLP-407 (Low-medium), HLP-408, SRV-391, TST-1398, TST-1399, TST-1400 and TST-1401 (Low). The
  longest chains are at generation 3.
- **Suggested order:** HLP-406 and HLP-407 first, then HLP-408, which takes code and words away.
- **Checked and found fine:** the order within one load; both refusals before any change; the limits and the numbers that
  aren't finite; what the agent reads, but for SRV-391; GUIDE.md and ROADMAP.md; each promise guarded live and by unit
  tests; no assertion weaker than `main`'s, but for the two the log names; each live check puts back what it changed.

### 2026-12-17: the fixes of the review of the entire branch

- **Scope:** `git diff 07a4094 eb14225 -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer (Opus) on the whole diff. The lead found HLP-409 as it read the developer's report.
- **Settled as wrong:** that a level the user set in Designer's own Tessellation factor field reaches another mesh whose
  part has the same name. The developer's probe of 2026-12-16: with the field at 1 on the Plane, a load gave Plane
  (hi-res) its 16, and with the field at 4 on the Rounded cube, each other mesh its 16.
- **Not worth a fix:** an OpenPBR entry saved without the two copies, never seen, would cost one more load and a harmless
  line; a self-closed `<parameters/>`, never seen either.
- **Older than the branch, left:** a shot of the AOV alone, over a default state the user saved with a graph's textures
  and no graph followed, loses the material (the developer's probe, 2 of 2 on `main` too). The fix would load the view
  again, which the user chose against (2026-11-30).
- **Not verified:** none.
- **Resolutions assessed:** HLP-407, HLP-408, SRV-391, TST-1398, TST-1399, TST-1400 and TST-1401 hold. HLP-406 holds for a
  mesh of one part (HLP-410).
- **Findings:** HLP-410 (Low), beside HLP-409 (Low), the lead's.
- **Checked and found fine:** each caller that writes a mesh; a shot that changes nothing still loads nothing; the
  textures' copy on each path; `_relinked` as on `main`; no assertion weaker.

### 2026-12-17: the entire branch again

- **Scope:** `git diff main...0eb1ca1 -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`.
- **How:** two reviewers (Opus), one on the code and docs, one on the tests. A runner measured one suspicion in a Designer
  of its own.
- **Settled as wrong:** that AdobeStandardMaterial's own copies in the state file (`heightscale`, `heightlevel`) lose the
  strength as OpenPBR Surface's did. From a view Designer saved under that model at 3: 25 rows with `graph=` alone, with
  `height_scale=3`, and with the outputs put on the mesh after the shot, and 25 with those copies reset too.
- **Not worth a fix:** `as_text` gives a mesh file's first part's level as the mesh's; a file whose two parts have one name
  comes back from Designer's own Save with both levels at 0; `box.fbx`'s case guards the same line as the check of the
  two parts, one load more.
- **Not verified:** none.
- **Resolutions assessed:** all hold. TST-1392 but for one comment (TST-1403), and TST-1396 but for its place (SRV-392).
  TST-1394's "No verdict rests on `LOADED` now but in `kept`" leaves out ENTRIES_SAID, as on `main`.
- **Findings:** TST-1402, TST-1403 and SRV-392 (Low). The reviews look converged: only a few Low in a review of the entire
  branch. The longest chain is at generation 4, words only.
- **Simplifications:** README's bullet on what a 3D shot puts back reads better as three.
- **Checked and found fine:** the order inside a set-up and each refusal before any change; the textures' copy; the
  limits; what an agent reads; each promise guarded, live where it depends on Designer; no guard lost against `main`;
  each live check puts back what it changed, and none depends on the order or the view's size.

---

## High

## Medium-high

## Medium

- [x] **HLP-401 · After a shot, the user's view can show a bare material when the editor's graph can't be put back on the mesh** · `mcp_server/designer_helpers/scene3d.py:870-895, 900-927` · measured · found 2026-12-16 by the developer (Opus)
  - **Defect.** The put-back loads the user's state, whose material reads its textures from the folder beside the state
    file. Two things delete that folder too early. The Save of `framed` does each time, as the view no longer follows the
    graph by then. `_state_put_back` does 0.01 s after the load's wait ended, at times before Designer has read it.
    With the editor on the graph the view showed, the relink hides both.
  - **Scenario.** The user's view shows graph A, and the editor holds a graph with no outputs, or none. An agent shoots a
    mesh file with a view. The user's own view then shows a bare material, and the result only says that it no longer
    follows the graph. The runner's probe, lost of 8: a mesh file 8, on `main` too; another mesh of the Scene menu 3 on
    `main` and 0 here; a camera's shot 0, and 3 with a delay of 2 s before `_state_put_back`. With the folder left there
    by the put-back, 0 of 8 with that delay. With it kept through `framed`'s Save, 1 of 4 for the mesh file.
  - **Fix.** Keep the folder through every Save the call makes after a load, in one place. When the put-back didn't
    relink, leave the folder its load reads.
  - **Resolution: done**.
    - **Test:** live, `check_shots_keep_the_material_of_a_view_whose_graph_cant_be_put_back`: 35 grey levels off before
      the fix, 0 after, for two shots in a row and for the user's own default state. Unit: each kind
      of shot, seen failing, and a single set kept. The unit tests of the default state and of the temp folder cleared,
      where the shot goes on, were written with the code in place.
    - **Cause:** the material reads its textures from a folder that a later Save or the put-back deletes. So it was wider
      than written: any two shots in a row lost it too, as the second one's first Save deletes the folder, and so did the
      first shot over a default state the user saved with a graph's textures, on `main` as well.
    - **Fix:** when no graph can be put back, `state3d._textures_kept` copies the textures to `sd_mcp_3d_view_textures` in
      the system's temp folder, and the loads name them there. The next such shot replaces them. It stands in for
      `_resources_kept`. The cobblestones leave 55 MB at 2048 px and 195 MB at 4096, copied in 0.05 s.
    - **Also covered:** the user's own Save after such a shot: no worse than `main` in the steps run.
  - Questioned by HLP-405 (2026-12-17).

## Low-medium

- [x] **TST-1388 · The live check of the Height scale never takes the load that keeps it with `graph=` alone** · `tests/test_all_tools/facts/checks.py:443, 485-526` · confirmed · found 2026-12-16 by a reviewer (Sonnet)
  - **Defect.** Each of the check's shots passes `**LOW_EDGE` (view, orbit, pan and zoom), so the set-up makes a load of
    its own, `content = written(bare(base), changes)`. After it, `clean = bare(current)` equals `current`, and the extra
    load said as RELIEF_KEPT (`scene3d.py`) never runs. No live check takes that path.
  - **Scenario.** `screenshot_designer('3d', graph=G)` with no other option, over a user's Height scale of 3, is the
    fault step 3 fixes. If that load broke in Designer, the shot would show strength 1 again and every live check would
    pass: only unit tests with a fake Designer cover it. The second shot (`height_scale=3`, the value held) takes the
    same path as the others, so it doesn't test the equal value either.
  - **Fix.** Write the low-edge camera in the user's state, beside the mesh and the Height scale, and shoot with no
    camera option. `height_scale=1` keeps a load of its own, and the other two take the extra load. The `'height scale'
    not in said[2]` part must then allow RELIEF_KEPT's line.
  - **Resolution: done**.
    - **Test:** the same check, the camera now in the user's state, so the shots at 3 and with none asked must both say
      RELIEF_KEPT. That alone still read 25 rows with the reset before the outputs taken out: a view the call loaded with
      its copies at rest doesn't need that load. So the check loads, before each shot, a file as a Save holds it at 3, as
      Designer loads a default state when it starts. With the reset taken out, the rows are then 8, 8, 8.
    - **Cause:** the check's camera options gave each shot a load of its own.
    - **Fix:** the check alone. With the code as it is: 8 rows at 1, 25 at 3, 25 with none asked.
    - **Also covered:** HLP-400, by one more shot of the same check.
  - Questioned by TST-1392 (2026-12-16).

- [x] **HLP-400 · After a shot over a view with no graph, the user's own Height scale shows as 1** · `mcp_server/designer_helpers/scene3d.py:850-874` · measured · found 2026-12-16 by a reviewer (Sonnet)
  - **Defect.** The put-back loads the user's file as it is: `settled = loading(base)()`. When `base` names no texture and
    its renderer's copy holds the user's Height scale, that is the load which loses the strength (`state3d.py`, the module
    docstring). The shot's own loads reset the copies, and this one doesn't.
  - **Scenario.** The user's 3D view shows no graph, at Height scale 3. An agent shoots
    `screenshot_designer('3d', graph=G, height_scale=1)`. The user then puts G's outputs on the mesh: the relief shows at
    1, though the field and a Save say 3. The runner's probe, in a view of 497 x 357 px: 25 rows with no shot before, 8
    after the shot. With the copies reset in the put-back's load, 25. A view that showed G's outputs came back right, 25
    before and after.
  - **Fix.** Reset the renderer's copies in the put-back's load too, the textures it names left as they are.
  - **Resolution: done**.
    - **Test:** live, the check of the Height scale: after its shots, the outputs are put on the mesh as the user does.
      Before the fix, 8 rows while a Save held 3, in two Designers just started and one that had worked; after it, 25.
      Unit: `test_the_put_back_gives_the_renderer_the_users_height_scale`, with textures named and without, seen failing.
    - **Cause:** only the loads before `graph=`'s outputs reset the copies.
    - **Fix:** `loading` resets them in every file the call loads, through `state3d._relief_reset`. `bare` and
      `_state_unlinked` only leave the textures out again. Measured before choosing it, over a view showing the graph at
      3 with a height level of 0.1: 25 rows after the put-back and after the view's own relink, and a Save held both.
    - **Also covered:** a set-up with no `graph=`, and a mesh file's second load. Designer's own load of a default state
      saved at 3 with no graph shown has the same fault, which nothing here can fix: a shot with `graph=` shows 3 then.
  - Questioned by TST-1391 (2026-12-16).
  - Questioned by HLP-407 (2026-12-17).

- [x] **HLP-406 · A shot that switches the mesh can take the user's tessellation with it, also where one is refused** · `mcp_server/designer_helpers/state3d.py:492-494` · measured · found 2026-12-17 by a reviewer (Opus)
  - **Defect.** With no tessellation to write, a switch of mesh writes the mesh's `<id>` alone, and the part's `<name>` and
    `<refine_level>` stay the user's. A load gives the new mesh that level when its part has the same name: `plane` for the
    two planes, and `Mesh` for six meshes of the Scene menu and for mesh files that name theirs so.
  - **Scenario.** The user's Plane is at 16 with the GPU path tracer on. An agent shoots `mesh='Plane (hi-res)',
    height_scale=3`. The shot renders at 16, the 13 GB the user asked to refuse, and says that the tessellation was left
    as it is for that very reason. The runner's probe, the level at the render: Plane 16 to Plane (hi-res) 16; Rounded
    cube 16 to Torus 16, and to a custom `box.fbx` 16; with the path tracer, Plane 4 to Plane (hi-res) 4. The carry-over
    is older than the branch. What the option's text and the result say of it is new.
  - **Fix.** With a new mesh and no tessellation asked, write Designer's own level with it, in `_state_edited`. Measured:
    level 1 at the render in each case, and the user's 16 after the put-back.
  - **Resolution: done**.
    - **Test:** live, the `box.fbx` case of `check_a_3d_shot_shows_a_mesh_file_framed_by_designers_frame`, the user's view
      now at 16: the render was at 16 before the fix, and is at 1. Unit: a mesh written alone, and a switch with the path
      tracer on, both seen failing. With the path tracer, no live check, only the runner's probe.
    - **Cause:** a new mesh was written by its id alone.
    - **Fix:** `_state_edited` writes the new mesh's part name and level 0 when no tessellation is given. With the mesh
      unchanged, the user's level stays.
    - **Also covered:** the sentences that say a mesh "keeps its own", in `scene3d.py` and `views.py`.
  - Questioned by HLP-409 and HLP-410 (2026-12-17).

- [x] **HLP-407 · `graph=` with a switch to OpenPBR Surface shows the relief at strength 1 · follows HLP-400, generation 2** · `mcp_server/designer_helpers/state3d.py:383-389` · measured · found 2026-12-17 by a reviewer (Opus)
  - **Defect.** `_relief_reset` changes the renderer's copies of the relief that the file holds. A state saved under another
    shader model holds none, and a switch of model writes only the model's name. That is the file the docstring says loses
    the strength.
  - **Scenario.** The user's view is under AdobeStandardMaterial or UsdPreviewSurface. An agent shoots `graph=G,
    shader_model='OpenPBR Surface', height_scale=3`, or the same over a user's own 3. The result says "height scale 3" over
    a picture at 1: 8 rows in all four, against 25 from a view under OpenPBR Surface.
  - **Fix.** Write the two copies, at Designer's own, into an OpenPBR entry that lacks them. Measured: 25 rows in all four,
    with no second load.
  - **Resolution: done**.
    - **Test:** live, a last shot in the height scale's check, from AdobeStandardMaterial: 8 rows before the fix, 25 after.
      Two unit tests, seen failing.
    - **Cause:** the reset only changed copies already there.
    - **Fix:** `_relief_reset` writes both copies into an entry of OpenPBR Surface's that lacks them.
    - **Also covered:** UsdPreviewSurface, by the same code (the runner's probe).

## Low

- [x] **TST-1389 · The unit test of the renderer's copies holds one material's copy, not two** · `tests/unit/test_state3d.py:651-661` · confirmed · found 2026-12-16 by a reviewer (Sonnet)
  - **Defect.** Its comment says "Each material's copy, an unused one's too". `with_added_material` adds a material to the
    materials list only, with no entry of the renderer plugin, so `two` holds the same single pair of copies as `saved`.
  - **Scenario.** A `_state_unlinked` that resets the first copy only would pass. Over a mesh whose material isn't the
    first entry, a shot would then show strength 1.
  - **Fix.** Build the second material with `with_materials`, which copies the renderer plugin's entry too, and set both
    entries' copies.
  - **Resolution: done**.
    - **Test:** `test_a_relief_reset_holds_the_renderers_copies_of_it_at_designers_own`, over `with_materials`: three
      materials, each with both copies. It failed with the first copy alone reset.
    - **Cause:** `with_added_material` adds no entry of the renderer plugin.
    - **Fix:** the test alone.
    - **Also covered:** no other test of the reset uses that helper.

- [x] **HLP-399 · The lines on an identical render leave out why a height scale shows nothing** · `mcp_server/designer_helpers/shot3d.py:104-121` · confirmed · found 2026-12-16 by a reviewer (Sonnet)
  - **Defect.** STALE and REDRAWN give one cause for a height scale: "nor a height scale on one with no height output". The
    option's own description gives two more: a mesh with too few polygons, and UsdPreviewSurface, which shows no relief.
  - **Scenario.** An agent shoots the Cube with `height_scale=3`. The render is identical, and the line says the view may
    not have been drawn, or that the material has no height output. The agent shoots again, or looks for a fault in its
    graph.
  - **Fix.** Name the two causes in both lines.
  - **Resolution: done**.
    - **Test:** the unit tests of both lines (`test_shot3d.py`), seen failing on the old text.
    - **Cause:** the lines were written from the other options' causes.
    - **Fix:** one text for both, SHOWS_NOTHING: a height scale changes nothing with no height output or under
      UsdPreviewSurface, and may change nothing on a mesh with too few polygons.
    - **Also covered:** measured at 1 and 3. With no height output and under UsdPreviewSurface the renders are identical. On
      Cube and Plane they are only when the relief is away from the mesh's corners, so the scenario above depends on the
      graph, and the line says "may".

- [x] **TST-1390 · The guide's list of what goes through the state file leaves out the height scale** · `mcp_server/GUIDE.md:749` · confirmed · found 2026-12-16 by a reviewer (Sonnet)
  - **Defect.** "The view's camera, mesh, tiling, environment and shader model go through its own state file": the height
    scale does too, since this branch.
  - **Scenario.** An agent that reads the list to know what a shot writes there takes the height scale for something else.
  - **Fix.** Add it to the list.
  - **Resolution: done**.
    - **Test:** none: no test reads that list. The docs tests pass.
    - **Cause:** the plan left GUIDE.md unchanged.
    - **Fix:** "height scale" added to the list.
    - **Also covered:** README's two lists name it already.

- [x] **TST-1391 · No live check shoots over a view that shows a graph at a Height scale of the user's** · `tests/test_all_tools/facts/checks.py:486-543` · confirmed · follows HLP-400, generation 2 · found 2026-12-16 by a reviewer (Sonnet)
  - **Defect.** `loading` now resets the renderer's copies in each file the call loads, also one that names the textures
    of the graph the view shows. Every live check shoots such a view at strength 1, where the reset changes nothing. The
    check of the Height scale shoots a view that shows no graph.
  - **Scenario.** The user tunes the strength with their graph on the mesh, and an agent shoots from another angle. The
    developer measured that path once (25 rows after the put-back and after the relink). If it broke, no check would fail.
  - **Fix.** One shot over a view showing RELIEF_GRAPH at 3, that moves the camera and asks for no graph. Read the rows in
    it and in the view after it.
  - **Resolution: done**.
    - **Test:** `check_a_tessellation_shows_the_relief_on_the_plane_and_the_users_own_comes_back`: the view shows
      RELIEF_GRAPH on the Plane at Height scale 3 and tessellation 16. A shot with `zoom=-1` and no graph shows 12 rows,
      and the view after it 14. With the height scale lost on purpose in `_relief_reset`, 5 and 6 rows. With the
      smoothing lost the edge is flat, so the rows tell which of the two was lost.
    - **Cause:** no check shot a view that shows a graph at a strength other than 1.
    - **Fix:** the check alone.
    - **Also covered:** the user's smoothing on the same path.
  - Questioned by TST-1399 (2026-12-17).

- [x] **TST-1392 · The comment on why OUTPUTS_PUT leaves the editor alone can't be understood** · `tests/test_all_tools/facts/state_file.py:933-935` · confirmed · follows TST-1388, generation 2 · found 2026-12-16 by a reviewer (Sonnet)
  - **Defect.** "the editor left on its graph: opened there, another graph resets the material's height scale (measured
    2026-12-16)" doesn't say what is opened where, nor whose height scale changes. No other file holds the measurement.
  - **Scenario.** If opening a graph in the editor sets the 3D view's Height scale back to 1, `open_graph` changes the
    user's view, and nothing says so. If it needs more than that, whoever reads the comment can't tell.
  - **Fix.** Measure it: the view shows graph A at 3, then graph B is opened, with Designer's preference to view the
    outputs on opening on and off. Say in `state3d.py`'s docstring what happens, and in GUIDE.md in one line if
    `open_graph` does it.
  - **Resolution: done**.
    - **Test:** `check_opening_a_graph_puts_the_material_back_at_designers_own_tiling_and_height_scale`, which passed from
      the start, as it records a fact: opening a graph that has outputs in the editor, by `open_graph` too, sets the
      material's tiling and Height scale to 1. A graph with no outputs changes neither, nor do outputs put on the mesh by
      the Explorer's menu. Measured with Designer's preference at its default only.
    - **Cause:** the comment told half of what had been measured.
    - **Fix:** the comment says it whole, `state3d.py` holds the fact, and GUIDE.md has one sentence.
    - **Also covered:** tiling, which is lost with it.
  - Questioned by TST-1396 (2026-12-16).
  - Questioned by TST-1403 (2026-12-17).

- [x] **HLP-402 · The line on a level that didn't take gives a cause the code doesn't know** · `mcp_server/designer_helpers/scene3d.py:292-295, 980` · confirmed · found 2026-12-16 by a reviewer (Sonnet)
  - **Defect.** "but it shows %d: no load changes a mesh's tessellation once Designer's Tessellation factor field was set
    for it, until Designer starts again". The code only knows that a Save holds another level than the one written. The
    cause was measured with the field set by a script, not by hand.
  - **Scenario.** Designer keeps another level for another reason. The agent tells the user that only a restart helps.
  - **Fix.** Say what the view shows first, then the cause as the one known so far, not as a fact of this case.
  - **Resolution: done**.
    - **Test:** the unit test of the line, seen failing on the old text.
    - **Cause:** the line gave the one cause measured as the cause of every case.
    - **Fix:** "(but the view shows 3; Designer keeps a level set in its own Tessellation factor field until it starts
      again, which may be why)".
    - **Also covered:** the live check that read the old sentence.

- [x] **HLP-403 · Reading the level back can fail a shot that is fine** · `mcp_server/designer_helpers/scene3d.py:864-867, 980` · confirmed · found 2026-12-16 by a reviewer (Sonnet)
  - **Defect.** The read-back only adds words to the result, but an error in it ends the call with no render. It also
    runs when the load's wait ended at its limit, where a Save can hold a scene without its mesh (`scene3d.py`, the module
    docstring), which `_state_fields` refuses.
  - **Scenario.** In a busy Designer, a shot that would have come back with "the 3D view hadn't settled" ends in an error.
  - **Fix.** When the level can't be read, say so in the line and go on with the shot.
  - **Resolution: done**.
    - **Test:** two unit tests, seen failing: a level that can't be read ended the shot, and a Save was made although the
      view hadn't settled.
    - **Cause:** the read-back's error wasn't told from an error of the set-up.
    - **Fix:** the line says "(the tessellation it then shows was not read: <error>)" and the shot goes on. No Save before
      the view has settled.
    - **Also covered:** no other Save only serves the result's words.

- [x] **HLP-404 · Two texts no longer hold: what `as_text` gives back, and where a tessellation shows nothing** · `mcp_server/designer_helpers/state3d.py:629-637`, `shot3d.py:100-104` · confirmed · found 2026-12-16 by a reviewer (Sonnet)
  - **Defect.** `_state_said` says that a value given back "reads as shown already", but for a material's field with
    Override Material off. A tessellation given back on a mesh file or with the GPU path tracer is refused, and a height
    scale given back alone sets 16. The comment above SHOWS_NOTHING ends in "Of eight ridges, Plane (hi-res) showed the
    same edge at 1 and 16", with no graph and no date, and `state3d.py`, where it sends the reader, says the edges are
    jagged at 1 and clean at 16.
  - **Scenario.** Whoever changes either takes one of two texts that disagree.
  - **Fix.** Name the two cases in the docstring. Say in the comment which graph and when, or drop it.
  - **Resolution: done**.
    - **Test:** none: words only. The docs tests pass.
    - **Cause:** the two texts weren't read again once the refusals and the default were in.
    - **Fix:** `_state_said` lists its three exceptions, and the comment names the graph and the date.
    - **Also covered:** nothing else.

- [x] **TST-1393 · One clause of the path tracer's check can't fail** · `tests/test_all_tools/facts/checks.py:641` · confirmed · found 2026-12-16 by a reviewer (Sonnet)
  - **Defect.** `'3D view' not in text(r)[:9]`: the error's own line comes first, so its first nine characters never hold
    it, also when the refusal came after a step.
  - **Scenario.** A refusal that came after the view was changed would pass.
  - **Fix.** `'setting' not in text(r)`, as the mesh file's check has it.
  - **Resolution: done**.
    - **Test:** not seen failing: that takes a refusal made after a step.
    - **Cause:** the clause read the wrong end of the text.
    - **Fix:** `'setting' not in text(r)`.
    - **Also covered:** the mesh file's check has it so already.
  - Questioned by TST-1397 (2026-12-17).

- [x] **TST-1394 · A check fails at random on whether a load was seen to restart the view** · `tests/test_all_tools/facts/checks.py:1857`, `state_file.py:215-231` · confirmed · found 2026-12-16 by the developer (Opus)
  - **Defect.** "tiling on the Plane loaded over an OBJ's state" also wants `loaded == 'True'`. `_sf_load` prints that
    from a restart of the view seen within 1 s (NO_RESTART), then read once. The check's other half already proves the
    load, from a Save.
  - **Scenario.** It failed 1 time in 8 with `loaded False` and the state loaded. In a Designer just started, `_sf_load`
    printed it for 2 of 4 first loads. `state_file.kept` raises on the same word at its end.
  - **Fix.** Let no verdict rest on it where the state itself is read, and look at what `kept` needs it for.
  - **Resolution: done**.
    - **Test:** the four checks in a row, each time in a Designer just started, at 100 % GPU load: the old code failed 4
      runs of 4, the new one passed 13 of 13.
    - **Cause:** `_sf_load` gave up after 1 s without a restart seen, while the state was still loading.
    - **Fix:** it waits for the Scene menu to check a mesh again and for the view's count at rest, 30 s at most.
    - **Also covered:** TST-1395. No verdict rests on `LOADED` now but in `kept`, which must know that the user's view is
      back.
  - Questioned by TST-1398 (2026-12-17).

- [x] **TST-1395 · A check reads the camera while it may still glide** · `tests/test_all_tools/facts/checks.py`, `check_a_state_file_with_one_field_edited...` · confirmed · found 2026-12-16 by the developer (Opus)
  - **Defect.** `away(kept.base)` and `pose(base)` read the camera of a Save made as the check starts, when the load that
    ended the check before may still be moving it. `state3d._camera_pose` refuses a camera that isn't level.
  - **Scenario.** It ended 1 time in 8 on "a camera that isn't level", and its last rows didn't run.
  - **Fix.** Start from a view at rest, waited for by the view's own signs (`.claude/rules/waits.md`).
  - **Resolution: done**.
    - **Test:** the same runs as TST-1394.
    - **Cause:** the same. In the run that failed, the camera was the one saved on purpose as the load ended.
    - **Fix:** the same. The check no longer saves the camera in mid-glide: how far it is then depends on how busy the
      computer is. `state_file.py` says it as measured.
    - **Also covered:** the frames check of `editor_panels_and_fit` still holds that the count waits while the camera turns.
  - Questioned by TST-1400 (2026-12-17).

- [x] **TST-1396 · The guide and `state3d.py` say more about opening a graph than was measured · follows TST-1392, generation 3** · `mcp_server/GUIDE.md:752-754`, `mcp_server/designer_helpers/state3d.py:77-79` · confirmed · found 2026-12-16 by a reviewer (Sonnet)
  - **Defect.** Both say that opening a graph with outputs resets the tiling and the Height scale. It was measured with
    Designer's preference to view the outputs on opening at its default only. `state3d.py` names the check for the graph
    with no outputs too, which only a probe measured.
  - **Scenario.** With the preference off, an agent expects a reset that may not come.
  - **Fix.** Words only: name the preference in both, and the probe in `state3d.py`.
  - **Resolution: done**.
    - **Test:** none: words only. The docs tests pass.
    - **Cause:** the sentences left out what the measurement was made with.
    - **Fix:** both name the preference and that off wasn't measured, and `state3d.py` says that the graph with no outputs
      was a probe.
    - **Also covered:** nothing else.
  - Questioned by SRV-392 (2026-12-17).

- [x] **HLP-405 · A graph that fails to relink only once Designer's menus are open still costs the user's material · follows HLP-401, generation 2** · `mcp_server/designer_helpers/scene3d.py:561-578, 966`, `README.md:519-521` · confirmed · found 2026-12-17 by a reviewer (Sonnet)
  - **Defect.** The textures are copied only where `_relinkable` knows beforehand that no graph can be put back. A graph
    with one output whose usage no channel of the view takes (NO_CHANNEL), or one the Explorer can't select, fails later,
    with no copy made. README names that graph, then says "Where no graph can be put back [...] the shot leaves a copy".
  - **Scenario.** The view shows graph A, and the editor holds a graph of one output with a usage no channel takes. After
    an agent's shot the user's view shows a bare material, as in HLP-401. The result says the view no longer follows its
    graph.
  - **Fix.** The case is rare, so no new mechanism: one line in `_relinkable` if the usage can be judged there, or else
    words, in README and the docstrings, that say when the copy is made.
  - **Resolution: done**.
    - **Test:** two unit tests of a view whose graph can't be relinked now also hold when a copy is kept and when not.
      They describe what the code did already, so they weren't seen failing.
    - **Cause:** README's "where no graph can be put back" was wider than what the call knows beforehand.
    - **Fix:** words. The channels of the view's shader model are known only from Designer's menu once it is open, so one
      line in `_relinkable` can't judge the usage. README lists when the copy is made, and says that a later failure
      leaves none and the view can then show a bare material. It also says that a default state the user saves while the
      view shows the copy names it, which is read from the code, not measured.
    - **Also covered:** step 3 of `scene3d.py`'s docstring, `_relinkable`'s, and the comment at `STATE_TEXTURES`.
  - Questioned by HLP-408 (2026-12-17).

- [x] **TST-1397 · The corrected clause of the path tracer's check can't fail either · follows TST-1393, generation 2** · `tests/test_all_tools/facts/checks.py:651, 1472` · confirmed · found 2026-12-17 by a reviewer (Sonnet)
  - **Defect.** `'setting' not in text(r)`: the tool adds its "3D view, setting: " lines only when it printed no
    "3D view: " line (`views.py:459-464`), and a refusal after a step always prints one, that the view was put back.
  - **Scenario.** A refusal that came after the view was changed passes in both checks.
  - **Fix.** `'3D view: ' not in text(r)`, with the colon, as the message itself says "the 3D view's own meshes".
  - **Resolution: done**.
    - **Test:** in a scratch copy where the refusals come after a step, the corrected checks fail, and the old clause
      passed on each of those refusals. On the real code, 21 of 21.
    - **Cause:** the clause looked for lines the tool leaves out in that very case.
    - **Fix:** `'3D view: ' not in ...` in both.
    - **Also covered:** the same clause in three more checks: the AOV under OpenGL (`facts`), and the unknown AOV and the
      output with no usage (`editor_panels_and_fit`).

- [x] **HLP-408 · The guess whether the textures' copy is needed costs more than the copy · follows HLP-405, generation 3** · `mcp_server/designer_helpers/scene3d.py:15-20, 564-583, 969`, `README.md:515-532` · confirmed · found 2026-12-17 by a reviewer (Opus)
  - **Defect.** HLP-401's copy, then a guess of when it is needed, then HLP-405's words for when the guess is wrong: a fix
    of a fix. It takes a function of its own, two sentences of a docstring, and in README a list of four cases with an
    exception, which a person can't take in at one reading.
  - **Scenario.** A graph that fails to relink late still leaves the user's view bare. With a tessellation set, the Save
    that reads it back deletes the folder each time, where `main` only risked it.
  - **Fix.** Copy on each set-up that finds textures named, and drop the guess. The copy took 0.01 s at 2048 px, and the
    shot as long as without it (7.1 s). One set stays in the temp folder, as now.
  - **Resolution: done**.
    - **Test:** live, `check_shots_keep_the_material_of_a_view_whose_graph_cant_be_put_back` has a graph no channel takes in
      the editor: 35 grey levels off before the fix, 0 after. Unit: that case, seen failing.
    - **Cause:** the copy hung on a guess of what the relink would do.
    - **Fix:** the copy is made whenever textures are named. `_relinkable` is gone, `_relinked` is as on `main`, and README's
      list and exception are gone.
    - **Also covered:** the ordinary path, with the editor on the graph shown: the view is the same after two shots, after
      the user's own Save, and once that state is loaded. With the editor on another graph, the channels it doesn't feed
      now go bare at the second shot, where they did at the first or the second before (`scene3d.py`'s docstring).

- [x] **SRV-391 · Two sentences of the options' texts can be taken the wrong way** · `mcp_server/server_tools/views.py:256-257, 319-320` · confirmed · found 2026-12-17 by a reviewer (Opus)
  - **Defect.** "Refused on a mesh file, and with the GPU path tracer [...]: with height_scale the mesh then keeps its own"
    reads as if both options together were taken there. "Give height_scale back with tessellation, or it takes 16": "it"
    reads as the height scale.
  - **Scenario.** An agent sends both options on a mesh file and is refused, or takes 16 for a height scale.
  - **Fix.** "height_scale alone then leaves the mesh's own", and "or the tessellation becomes 16".
  - **Resolution: done**.
    - **Test:** none: words only. The docs tests pass.
    - **Cause:** "it" and "then" left two readings.
    - **Fix:** "height_scale alone then leaves the mesh's own", and "or the tessellation becomes 16".
    - **Also covered:** nothing else.

- [x] **TST-1398 · A load's wait in the self-test runs its whole 30 s when Designer's window goes off screen · follows TST-1394, generation 2** · `tests/test_all_tools/facts/state_file.py:218-227` · measured · found 2026-12-17 by a reviewer (Opus)
  - **Defect.** `ended` wants the view's count at rest, and a view off screen draws no more. `main`'s wait ended there, and
    so does the tool's own.
  - **Scenario.** The user brings a window over Designer during a full run. The load waits 30 s and prints `LOADED=False`,
    on which `kept` raises and ends the category. The probe: 29.6 and 30.2 s, `False`. With the fix 0.6 s, `True`.
  - **Fix.** `frames._counts.settled(since[0], frames.off_screen())`.
  - **Resolution: done**.
    - **Test:** a scratch probe, no committed check. Hidden after the restart, or at once: 30 s and `False` in 4 of 4
      before the fix, 0.2 to 0.8 s and `True` in 4 of 4 after.
    - **Cause:** as above. The fix first suggested still needs a restart to be seen, and waited 30 s when the window was
      hidden before it.
    - **Fix:** the wait ends once the Scene menu checks a mesh and the view is at rest or off screen.
    - **Also covered:** nothing else.

- [x] **TST-1399 · A row of the tessellation's check passes when the view after the shot shows no edge · follows TST-1391, generation 3** · `tests/test_all_tools/facts/checks.py:618` · confirmed · found 2026-12-17 by a reviewer (Opus)
  - **Defect.** `min(rises['farther'], rises['after']) >= least`: `edge_rise` gives NaN for a render without the edge, and
    Python's `min(a, nan)` is `a`.
  - **Scenario.** The put-back leaves the camera elsewhere, and the check says PASS for the view after the shot.
  - **Fix.** Compare each of the two with `least`.
  - **Resolution: done**.
    - **Test:** in a scratch run with the view after the shot forced to NaN, the check passed before the fix and fails now.
    - **Cause:** Python's `min` ignores a NaN that comes second.
    - **Fix:** each value is compared on its own.
    - **Also covered:** nothing else.

- [x] **TST-1400 · A unit test and a comment still ask for the camera's row last, for a measurement taken out · follows TST-1395, generation 2** · `tests/unit/test_selftest_state_file.py:172-175`, `tests/test_all_tools/facts/state_file.py:880-881` · confirmed · found 2026-12-17 by a reviewer (Opus)
  - **Defect.** The order served the camera read in mid-glide, which the check no longer does. `AWAY` and `away()` in
    `state_camera.py` served it alone too.
  - **Scenario.** Someone adds a field's row after the camera's, and a test fails for a reason that is gone.
  - **Fix.** Remove the test, the sentence, and what else only the glide needed.
  - **Resolution: done**.
    - **Test:** none: a removal. The unit tests of `state_file.py` pass.
    - **Cause:** TST-1395's fix left what had served the glide.
    - **Fix:** the test, its sentence, `AWAY`, `away()` and its test are gone. `GLIDES_TO` is now `TURNED_TO`.
    - **Also covered:** the measured glide stays in `state_file.py`, as a measurement.

- [x] **TST-1401 · Two checks key their results by `str` where the cases are known** · `tests/test_all_tools/facts/checks.py:479-490, 582-590` · confirmed · found 2026-12-17 by a reviewer (Opus)
  - **Defect.** `dict[str, float]`, `dict[str, str]` and `dict[str, ToolArgs]` for three and four fixed cases, where this
    file's other checks have a `Literal` (TST-1023).
  - **Scenario.** mypy passes a mistyped case, which raises once the shots were taken.
  - **Fix.** A `Literal` for each.
  - **Resolution: done**.
    - **Test:** mypy.
    - **Cause:** the checks were written with plain dicts.
    - **Fix:** `PlanesCase` and `TessellationCase`, each a `Literal`.
    - **Also covered:** nothing else.

- [x] **HLP-409 · "the tessellation left as it is" is said of a mesh that just lost the user's level · follows HLP-406, generation 2** · `mcp_server/designer_helpers/scene3d.py` · confirmed · found 2026-12-17 by the lead (Opus)
  - **Defect.** On a mesh file, and with the GPU path tracer, a height scale's shot says "the tessellation left as it is".
    Since HLP-406 that holds for the mesh the view shows. A mesh the shot switches to is at Designer's own level.
  - **Scenario.** The user's Plane is at 16 with the path tracer on. An agent shoots Plane (hi-res), which renders at 1,
    and reads that the level was left, so it takes the picture for one at 16.
  - **Fix.** Words that hold for both, such as "the tessellation not set", with the reason as now.
  - **Resolution: done**.
    - **Test:** the live checks of the path tracer and of a mesh file, and four unit cases, seen failing on the old words.
    - **Cause:** HLP-406 changed what a switched mesh gets, not what the result says of it.
    - **Fix:** "the tessellation not set with the GPU path tracer, as ..." and "... not set on a mesh file, as ...".
    - **Also covered:** the option's text, "height_scale alone then sets none" (SRV-391's sentence), and two docstrings.

- [x] **HLP-410 · A switch of mesh resets the level of the file's first part only · follows HLP-406, generation 2** · `mcp_server/designer_helpers/state3d.py:503-506` · confirmed · found 2026-12-17 by a reviewer (Opus)
  - **Defect.** The state file holds a level for each part of a mesh file, and a load gives the new mesh the level of a part
    of the same name. The fix writes the new part's name and level 0 over the first part alone.
  - **Scenario.** The user's view shows a file of two parts at 16, and an agent shoots another version of that file. Its
    second part comes at 16, the level the tool refuses on a mesh file. In the runner's probe, a Save over an OBJ after a
    mesh at 16 still held a second part at 16.
  - **Fix.** With a new mesh and no tessellation asked, write level 0 in each `<refine_level>` and leave the names: at 0,
    which name matches no longer matters. It takes less code than now.
  - **Resolution: done**.
    - **Test:** live, `check_a_mesh_file_shot_takes_no_tessellation_from_the_users_of_the_same_parts`, over a file of two named
      parts at 16: 0 and 16 at the render before the fix, 0 and 0 after. Unit: two parts, seen failing, and a file with no
      level, which isn't refused.
    - **Cause:** the fix of HLP-406 wrote the first part alone.
    - **Fix:** `_state_edited` writes 0 in each level and leaves the names. The branch for a tessellation asked is as before
      HLP-406.
    - **Also covered:** `box.fbx`'s live case still passes.

- [x] **TST-1402 · New checks fail at random when a load settles late, though the picture is right** · `tests/test_all_tools/facts/checks.py:559-569, 634, 643` · confirmed · found 2026-12-17 by a reviewer (Opus)
  - **Defect.** The checks want a comma right after the name of a step that loads (`'height scale 1, tessellation 16 by
    default, graph ' in said[0]`). When a load's wait ends at its 3 s limit, the tool adds "(the 3D view hadn't settled
    within 3 s after it...)" there.
  - **Scenario.** In the full run, with four Designers and the unit suite beside them, one load settles late. The rows are
    right, the tool says that the view was late, and the check fails. No docstring of these checks claims a settle.
  - **Fix.** End each string at the step's name, as TST-1019 did.
  - **Resolution: done**.
    - **Test:** the 18 checks this branch added or changed, on a scratch copy that always says a load settled late. Five
      failed by the pattern, and pass there now. On the real code, 60 of 60 in a fresh Designer.
    - **Cause:** the strings ran past the step's name.
    - **Fix:** each ends at the step's name, and `tessellation 1` no longer matches 16.
    - **Also covered:** the check that a shot puts the view back wanted the last line exactly. Left: the check that values
      already shown take no wait, as nothing can settle late there, and the string on the level read back.

- [x] **TST-1403 · A comment says that Designer may reset the height scale where it was measured not to · follows TST-1392, generation 3** · `tests/test_all_tools/facts/checks.py:571` · confirmed · found 2026-12-17 by a reviewer (Opus)
  - **Defect.** It cites the comment at OUTPUTS_PUT as it was before TST-1392's fix. Outputs put on the mesh by the
    Explorer's menu leave the height scale.
  - **Scenario.** The check fails because HLP-400 is back, and the reader takes it for Designer's doing.
  - **Fix.** Delete the comment.
  - **Resolution: done**.
    - **Test:** none: a comment.
    - **Cause:** TST-1392's fix rewrote the comment it cites.
    - **Fix:** deleted.
    - **Also covered:** nothing else.

- [x] **SRV-392 · That `open_graph` resets the user's tiling and Height scale is told only to agents that write scripts · follows TST-1396, generation 4** · `mcp_server/server_tools/views.py:540-549`, `mcp_server/GUIDE.md:752-755` · confirmed · found 2026-12-17 by a reviewer (Opus)
  - **Defect.** The sentence stands in GUIDE.md's scripting part, which an agent that only uses the tools needn't read.
    `open_graph`'s docstring says nothing of the 3D view.
  - **Scenario.** The user tunes Height scale 3. An agent calls `open_graph(G)`, then shoots the 3D view: the picture and
    the user's own value are at 1, and nothing said why.
  - **Fix.** One sentence in `open_graph`'s docstring, and the one in GUIDE.md goes. `state3d.py` holds the whole fact.
  - **Resolution: done**.
    - **Test:** none: words only. The docs tests hold the description's length.
    - **Cause:** the fact went where the measurement was, not where the tool is described.
    - **Fix:** `open_graph`'s docstring: "A graph with outputs also shows in the 3D view, whose tiling and height scale go
      back to 1 (Designer's preference for this at its default)." GUIDE.md's sentence is gone.
    - **Also covered:** README's bullet on a 3D shot is now three.
