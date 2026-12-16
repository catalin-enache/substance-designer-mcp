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

**Last used:** PLG-45, SRV-390, HLP-398, INS-94, TST-1387, AGT-158.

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
| Low | 0 | 2 |
| **Total** | **0** | **2** |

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
| 2026-12-16, step 2 is built | Opus (developer) | 1 | 0 | 0 | 250,994 | 23 min |
| 2026-12-16, the first: steps 1 and 2 | Sonnet | 1 | 1 [1 Low] | 1 [1 Low] | 164,821 | 7 min |
| 2026-12-16, the second: the entire branch | Opus | 1 | 1 [1 Low] | 1 [1 Low] | 154,453 | 3 min |
| 2026-12-16, the second review's fix | Opus (developer) | 1 | 0 | 0 | 19,702 | 5 min |
| **Total** | | 4 | 2 [2 Low] | 2 [2 Low] | 589,970 | 38 min |

## Review log

### 2026-12-16: what Plane (hi-res) shows, and its live check (steps 1 and 2)

- **Scope:** `git diff e5b2292 119b347 -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`.
- **How:** one reviewer (Sonnet) on the whole diff. The lead settled each suspicion by reading. Not worth a fix:
  - the check's margin of 5 rows was measured in one size of view: by the reviewer's estimate it holds down to about
    170 px wide, and the self-test's view is 300 px or wider on record;
  - no check shoots Plane (hi-res) with a graph of no height output: the developer measured 0 rows there, and the mesh
    is Designer's own;
  - the check runs outside `state_file.kept`: the tool puts the view back itself, and only a call cut off midway
    wouldn't, which fails the run anyway.
- **Not verified:** none.
- **Settled as wrong:** that the check, run alone in a Designer just started, finds an empty AOV menu. The developer ran
  it that way, and it passed.
- **Resolutions assessed:** none in scope.
- **Findings:** TST-1387 (Low).
- **Checked and found fine:** `edge_rise` gives NaN, which fails both halves, for a render without the edge; its unit
  tests; the camera is the same in both shots; the skips in a Designer that is the user's; the order in the category;
  ROADMAP.md's rows 78, 87 and 103.

### 2026-12-16: the entire branch

- **Scope:** `git diff main...76eb5fd -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`.
- **How:** one reviewer (Opus) on the whole diff. Its one suspicion was settled by the developer's scratch probe in
  Designer: the check's shot under each of the three shader models. Not worth a fix: the docstring of
  `test_selftest_mesh_renders.py` still says that it measures mesh files, where a plane of Designer's is measured too.
- **Not verified:** none.
- **Resolutions assessed:** TST-1387, which holds.
- **Findings:** SRV-390 (Low).
- **Checked and found fine:** the description's `%`; the two planes are framed alike; the skip's reason; `shown()`
  measures as before; the arithmetic of `edge_rise`'s unit tests; the roadmap's rows against what the user approved.

---

## High

## Medium-high

## Medium

## Low-medium

## Low

- [x] **TST-1387 · ROADMAP.md's row 75 says item 87 holds what is open on displacement** · `ROADMAP.md:148` · confirmed · found 2026-12-16 by a reviewer (Sonnet)
  - **Defect.** "Item 87's row holds what was open here", where item 87 now says that displacement was dropped.
  - **Scenario.** A reader of row 75 looks for open work in item 87 and finds none.
  - **Fix.** Say that it was dropped there, and that item 87's row says why.
  - **Resolution: done**.
    - **Test:** none: no test reads what a row says.
    - **Cause:** item 87's row was changed without the row that points to it.
    - **Fix:** row 75 gives both decisions with their dates, and points to item 87 for the reason.
    - **Also covered:** the other rows that name item 87 or 78: row 82 is still right, and row 86 keeps its first plan.
  - Note (2026-12-16): the user put displacement back into item 87 later that day, so row 75 says again that item 87 holds
    what is open.

- [x] **SRV-390 · `mesh`'s description promises relief under every shader model, and UsdPreviewSurface shows none** · `mcp_server/server_tools/views.py:212` · measured · found 2026-12-16 by a reviewer (Opus)
  - **Defect.** "Plane (hi-res) shows the graph's height output as relief" has no condition.
  - **Scenario.** An agent shoots Plane (hi-res) with `shader_model='UsdPreviewSurface'`, sees a flat plane and takes its
    height map for wrong.
  - **Probe.** The check's shot on Plane (hi-res): its edge rises and falls by 10 rows with no shader model given, 11 under
    AdobeStandardMaterial, 10 under OpenPBR Surface, and 0 under UsdPreviewSurface.
  - **Fix.** Name the exception in the sentence.
  - **Resolution: done**.
    - **Test:** one more shot in the live check, Plane (hi-res) under UsdPreviewSurface. It failed with
      AdobeStandardMaterial in its place (10 rows) and passes as written (0 rows).
    - **Cause:** the fact was measured under the 3D view's own shader model only.
    - **Fix:** "(not under UsdPreviewSurface)" in the sentence.
    - **Also covered:** plain Plane under UsdPreviewSurface is flat too (0 rows).
