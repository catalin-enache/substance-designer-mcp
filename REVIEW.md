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

**Last used:** PLG-45, SRV-346, HLP-372, INS-94, TST-1303, AGT-154.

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
| Low | 0 | 5 |
| **Total** | **0** | **5** |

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
| 2026-12-08, step 1 (`open_graph`'s `node_id` on the view shown, the graph views' facts) | Opus (developer) | 1 | 0 | 0 | 315,062 | 18 min |
| 2026-12-08, the first review (step 1) | Sonnet | 2 | 4 [4 Low] | 4 [4 Low] | 295,598 | 9 min |
| 2026-12-08, the first review's fixes | Opus (developer) | 1 | 0 | 0 | 55,916 | 8 min |
| 2026-12-08, the second review (the entire branch) | Opus | 2 | 1 [1 Low] | 1 [1 Low] | 304,901 | 11 min |
| 2026-12-08, the second review (the entire branch) | settling | 1 | 0 | 0 | 105,421 | 3 min |
| 2026-12-08, the second review's fix | Opus (developer) | 1 | 0 | 0 | 23,908 | 4 min |
| **Total** | | **8** | **5 [5 Low]** | **5 [5 Low]** | **1,100,806** | **53 min** |

## Review log

### 2026-12-08: step 1 of ROADMAP item 124 (graph views), a Sonnet round

- **Scope:** `git diff 5af2228 a854c06 -- . ':(exclude)PLAN.md'`: `open_graph`'s `node_id` focusing `views[-1]`
  (`designer_helpers/editor.py`), the check `check_how_graph_views_come_and_go` with its two scripts
  (`editor_open_and_zoom`), GUIDE.md's Graph views bullet, and ROADMAP item 124 checked.
- **How:** two reviewers (Sonnet): the code and tests, and the docs against the code and the check. No tests run. The
  lead read every quoted line.
- **Settled as wrong:** the code reviewer's suspicion that `graph_views.py`'s `getGraphFromGraphViewID` may raise, or
  touch a dangling graph, on the views of a package just unloaded. The branch's planning probe (2026-12-08, the
  runner's case 4) read None for each such view, with no exception, and `graph_views.py` prints None for it.
- **Severities:** the two suspicions proposed as Low-medium (TST-1299, TST-1301) are Low. The claims hold by the
  planning probe, and the counts held in a whole run of the category.
- **Not verified:** none.
- **Resolutions assessed:** none: REVIEW.md held no entries.
- **Findings added:** TST-1299 to TST-1302, all Low. **Suggested order:** TST-1301, TST-1300, TST-1299, TST-1302.
- **Simplifications:** none. The check's runner of the helpers and a script repeats `fx_maps/checks.py`'s
  `WITH_HELPERS`. A helper shared in `common.py` is worth it at a third copy (the code reviewer, and `/simplify`'s
  agents).
- **Checked and found fine:**
  - the `node_id` line fails without `views[-1]`;
  - the counts tell "always adds" and "never adds for a graph with a view" apart;
  - the check's clean-up in `finally`, and its place before the four that leave no graph in the editor;
  - the poll's limit;
  - nothing else in the helpers picks a graph view by id or by order;
  - the typing;
  - the bullet's place under `# Scripting` and its section's budget;
  - item 124's row and its place among the done items;
  - no other doc made untrue.

  A note, not a finding: `test_selftest_safety.py`'s docstring names `script_path()` for scripts run outside any undo
  group, and `fx_maps` and this check also use it for a script run by `execute_designer_code`. The sentence stays true.

### 2026-12-08: the entire branch against main, an Opus round

- **Scope:** `git diff main...graph-views -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'` at 782d1c5.
- **How:** two reviewers (Opus): the code and tests, and the docs against the code and the check. No tests run. The
  lead read every quoted line. A runner settled two suspicions with probes in a Designer it started (port 9931); the
  lead read their code.
- **Settled as wrong:**
  - The code reviewer's suspicion that `getGraphViewIDAt` may list views by address, a view id being its widget's
    address, so that `views[-1]` would be a hidden view when a new view gets a lower address. Measured: the opened
    graph's shown view was the last of its views in 47 of 47 listings: 21 openings in one call without events, 21
    with them, and 5 calls in which a new view of A came after an older one, 3 of them at a lower address. The ids
    didn't ascend in most listings, so the order is the order of creation. With A's views piled, `open_graph`'s
    `node_id` focused the shown view, whose centre moved to the node.
  - The docs reviewer's suspicion that GUIDE's Graph views bullet holds only once Designer's events have run, which
    `open_graph` runs before the check reads. Measured: straight after `openResourceInEditor`, with no events, the
    count had already risen by one and the last of the graph's views was the shown one, in 21 of 21 openings; the
    listings before and after the events were the same.
- **Not verified:** none.
- **Resolutions assessed:** TST-1299, TST-1300, TST-1301 and TST-1302 hold. TST-1301's Also covered narrowed the
  later-call reading further than its finding needed: TST-1303.
- **Findings added:** TST-1303, Low, generation 2. The longest chain still growing: TST-1301 → TST-1303,
  generation 2.
- **Unspecified** (the docs reviewer): GUIDE doesn't say what a later call finds of a graph that isn't the current
  one. The planning probe found one view left in all after B, A, B, A, and no check measures it. The user agreed to
  leave it (2026-12-08).
- **Notes, not findings:** `tests/test_all_tools/categories.py`'s time comment for `editor_open_and_zoom` lists what
  the category checks without the graph views, nor a frame's drag before this branch; it misleads no one. Item 124's
  Why column keeps "the oldest view", as the item was added.
- **Designer:** the runner's Designer crashed as `alone.close` quit it, in Adobe's licence code (SIGSEGV in
  `PHAppInfoDelegateImpl::GetDeviceID` under `Eagle::collectData`), the crash of ROADMAP item 95. Its package was
  already unloaded. The process was gone a few minutes later.
- **Checked and found fine:** every reading in the check fails without what it guards; the clean-up on each failure
  path; the waits; the full run, the pool and Windows; the typing; the comments and docstrings; each claim of GUIDE's
  bullet and ROADMAP's note against the check, and the probe's findings stated as the probe's; no other doc made
  untrue.

---

## High

## Medium-high

## Medium

## Low-medium

## Low

- [x] **TST-1299 · GUIDE's and ROADMAP's "a later call reads one view" and "no tabs" say more than the check measures** · `mcp_server/GUIDE.md` (Designer UI, Graph views); `ROADMAP.md` (item 124) · confirmed · found 2026-12-08 by the docs reviewer (Sonnet) and the code reviewer (Sonnet)
  - **Defect.** GUIDE: "Designer then removes them: a later call reads one view, the one shown." ROADMAP: "So no tabs
    pile up: the editor has none, and each call leaves one view. The 2026-11-22 figures were read inside one call."
    - `graph_views_facts.py` unloads A's and B's package in its `finally`, in the same call, so the later read
      (`VIEWS=1 ['mcp_selftest']`) shows only that the self-test graph's older view went.
    - That a hidden view of a graph still loaded goes too was measured only by the planning probe: B, A, B, A opened
      with both loaded, and a later call read 1 view. No check holds it.
    - No check looks for tabs. The probe found none.
    - The later read is polled up to 30 times, so "a later call" is not the next one.
    - The read gives a count and the graphs' names, not which view is shown.
    - The 2026-11-22 figures match a count read inside one call (5 views, then 4 after `processEvents`): an
      inference from the probe.
  - **Scenario.** An agent's raw code reads the views in the very next call and expects one view in all, for any
    graphs opened, which no check measured.
  - **Fix.** Narrow GUIDE to what the check measures: a graph's older views are gone in a later call. ROADMAP's note
    gives the probe's own findings as the probe's: one Graph panel and no tabs, one view left after a call that opened
    B, A, B, A with both loaded, and the 2026-11-22 figures matching a count read inside one call.
  - **Resolution: done**. GUIDE says: "A graph's older views stay in `getGraphViewIDCount/At`, hidden, until the
    call ends. A later call finds them gone." The check's last reading says the same, and reads only the self-test
    graph's views (`views of mcp_selftest | 1`, TST-1301). ROADMAP's note gives the planning probe's findings as the
    probe's: one Graph panel and no tabs, one view left after a call that opened B, A, B, A with both graphs loaded,
    and the 2026-11-22 figures matching a count read inside one call.

- [x] **TST-1300 · "The newest" view: what the check measures is the last in `getGraphViewIDAt`'s order** · `mcp_server/GUIDE.md` (Designer UI, Graph views); `tests/test_all_tools/editor_open_and_zoom/checks.py`, `designer_scripts/graph_views_facts.py`; `mcp_server/designer_helpers/editor.py` (`open_graph`'s comment) · confirmed · found 2026-12-08 by the docs reviewer (Sonnet) and the code reviewer (Sonnet)
  - **Defect.** GUIDE says "The view shown is the newest of the graph's views. Give `focusGraphNode` that one". The
    check's text, the script's docstring ("oldest first") and `open_graph`'s comment say "newest" too. The check reads
    `[False, True]` for A's two views in `getGraphViewIDAt`'s order: the last is shown. It reads no id or age, and
    the ids are widget pointers, which don't order by age. The code takes `views[-1]`.
  - **Scenario.** Raw code takes "the newest" as the highest id, `max(ids)`, and may focus a hidden view.
  - **Fix.** Say "the last of the graph's views in `getGraphViewIDAt`'s order" in GUIDE, the check's text, the
    script's docstring and the comment.
  - **Resolution: done**. GUIDE.md, the check's text and docstring, the script's docstrings, `open_graph`'s comment
    and ROADMAP's note say "the last of the graph's views in `getGraphViewIDAt`'s order". **Also covered:** no
    "newest" or "oldest" about graph views is left in GUIDE.md, README.md, `editor.py` or the check's files. Item
    124's Why column keeps its wording as added, "the oldest view", which its Done note corrects.

- [x] **TST-1301 · The check's counts depend on the views at the call's start** · `tests/test_all_tools/editor_open_and_zoom/checks.py` (`VIEWS_ADDED`); `designer_scripts/graph_views_facts.py` · confirmed · found 2026-12-08 by the code reviewer (Sonnet)
  - **Defect.** The script prints `views %+d` from `getGraphViewIDCount()`, every graph's views, and the self-test
    graph's absolute count, `the self-test graph has 2`. Both hold only if the self-test graph has one view at the
    call's start, and if no other graph's hidden view is removed during the call. The category's earlier checks
    leave that state. A scratch run starts from the preparation's, and the whole category passed once.
  - **Scenario.** An earlier check leaves a view whose removal lags: the selection fact's comment in `checks.py`
    says a closed graph's view goes "one or two calls later". The check then fails on a count while Designer behaves
    as GUIDE says.
  - **Fix.** Measure each case as the change in the opened graph's own views (`views_of(g)` before and after), and
    drop the self-test graph's absolute count.
  - **Resolution: done**. **Test:** the check, in a scratch run after the fix (10 checks, 0 failed): the same facts,
    read more narrowly. **Fix:** `graph_views_facts.py` prints each case as the change in the opened graph's own
    views (`its views +1`, `+0`), and the self-test graph's absolute count is gone, its opening kept. **Also
    covered:** the later-call poll read every graph's views. `graph_views.py` now counts only the views of the graph
    it is given, and the check polls until the self-test graph has 1.
  - Questioned by TST-1303 (2026-12-08)

- [x] **TST-1302 · README's `editor_open_and_zoom` row doesn't name the graph views check** · `README.md` (the self-test's categories, `editor_open_and_zoom`) · confirmed · found 2026-12-08 by the docs reviewer (Sonnet)
  - **Defect.** The row lists the category's groups of checks. `checks.py`'s module and `run` docstrings now name the
    graph views as graphs open, and the row doesn't.
  - **Fix.** Add the graph views to the row.
  - **Resolution: done**. The row names "the graph views as graphs open", after the selection getters.

- [x] **TST-1303 · The later-call reading counts only the self-test graph's views; the step reads the views in all** · `tests/test_all_tools/editor_open_and_zoom/designer_scripts/graph_views.py`; `checks.py` (`check_how_graph_views_come_and_go`) · confirmed · follows TST-1301, generation 2 · found 2026-12-08 by a reviewer (Opus)
  - **Defect.** The approved step: the check "then reads the view count in later calls, polled as `checks.py:335-358`
    does: 1 view". TST-1301's fix made `graph_views.py` print only the given graph's views, and the check polls until
    `views of mcp_selftest | 1`. TST-1301 was about the counts read inside the call, which depend on the call's
    start. A poll across calls doesn't: a lagging view of another graph only makes it wait longer, within its limit.
  - **Scenario.** A Designer that kept a graph's last view across calls once it isn't the current one (item 124's
    premise), such as the function graph the check before this one opens, passes the check: only the self-test
    graph's views are counted.
  - **Fix.** Poll the views in all again, until there is one, of the self-test graph, as before TST-1301. Keep the
    per-graph changes inside the call.
  - **Resolution: done**. **Test:** the check, in a scratch run after the fix (10 checks, 0 failed), its last reading
    `VIEWS=1 ['mcp_selftest']`. It couldn't be seen failing: that takes a Designer that keeps another graph's view
    across calls, and this one doesn't. **Fix:** `graph_views.py` prints every view's graph again, and the check polls
    until one view is left in all, the self-test graph's. The readings inside the call stay per graph (TST-1301).
