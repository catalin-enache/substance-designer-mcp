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

**Last used:** PLG-45, SRV-289, HLP-361, INS-51, TST-1121, AGT-138.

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
| Low-medium | 0 | 1 |
| Low | 0 | 17 |
| **Total** | **0** | **18** |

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
| 2026-11-30, Step 1 (measurements) | Opus (developer) | 1 | 0 | 0 | 361,167 | 23 min |
| 2026-11-30, Steps 2 and 3 (`frame=`, `upstream_of=`) | Opus (developer) | 1 | 0 | 0 | 322,916 | 27 min |
| 2026-11-30, the first round: Steps 1 to 3 | Sonnet | 3 | 8 [1 Low-medium, 7 Low] | 8 [1 Low-medium, 7 Low] | 463,706 | 8 min |
| 2026-11-30, the first round: Steps 1 to 3 | settling | 1 | 0 | 0 | 82,370 | 1 min |
| 2026-11-30, the first round's fixes | Opus (developer) | 1 | 0 | 0 | 79,070 | 11 min |
| 2026-11-30, the second round: the first round's fixes | Sonnet | 1 | 1 [1 Low] | 1 [1 Low] | 172,262 | 7 min |
| 2026-11-30, Step 4 (`summary=True`, the bitmap label) and TST-1116 | Opus (developer) | 1 | 0 | 0 | 421,502 | 32 min |
| 2026-11-30, the third round: Step 4 | Sonnet | 3 | 5 [5 Low] | 5 [5 Low] | 549,590 | 10 min |
| 2026-11-30, the third round's fixes, and each output's own node | Opus (developer) | 1 | 0 | 0 | 75,718 | 15 min |
| 2026-11-30, the fourth round: the whole branch | Opus | 3 | 4 [4 Low] | 4 [4 Low] | 570,854 | 11 min |
| 2026-11-30, the fourth round's fixes | Opus (developer) | 1 | 0 | 0 | 40,709 | 11 min |
| **Total** | | **17** | **18 [1 Low-medium, 17 Low]** | **18 [1 Low-medium, 17 Low]** | **3,139,864** | **156 min** |

## Review log

### 2026-11-30: Steps 1 to 3 of `describe-graph-parts` (the first Sonnet round)

- **Scope:** `git diff ec481d8 d93d9d1 -- . ':(exclude)PLAN.md'`: Step 1's two facts checks, `describe_graph(frame=)`
  and `describe_graph(upstream_of=, depth=)`.
- **How:** three Sonnet reviewers: the server, the helpers and their unit tests; Steps 2 and 3's live checks and docs;
  Step 1's facts checks. No tests run. One scratch probe, by a runner in a Designer of its own: the frames' cleanup in
  `check_describe_graph_lists_the_nodes_in_a_frame` (`layout/checks.py:213`) deletes while it loops over
  `getGraphObjects()`. In three orders (the two frames adjacent, after another frame, a comment between them) only the
  other object remained, and the array kept its 3 items through the loop: it is a snapshot, so the suspicion is wrong.
  Settled as wrong or not worth a fix:
  - Step 1's function-graph cases have no facts check. No doc states them yet; Step 4's live checks will test the
    summary's function line on each case it states.
  - The drag in `frame_drag_facts.py` has no `finally` sending the release. Synthetic events press no OS button,
    unloading the package closes the view, and TST-1112's skip keeps the drag out of the user's Designer.
  - The live frame check separates its nodes by x only, all at one y. The unit tests' fakes cover y, and the facts
    check covers Designer's own rule.
  - The live frame check's label, "the nodes whose centre it holds", is wider than what it separates: a label only.
  - ROADMAP item 129's "which Designer's own drag of a frame follows" and the `frame` Field's "as Designer moves them
    with the frame" hold within a graph unit (HLP-355 narrows the docstring that gives the figure).
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** 8: TST-1112 (Low-medium); HLP-355 (two reviewers, merged), HLP-356, HLP-357, HLP-358, TST-1113,
  TST-1114, TST-1115 (Low).
- **Suggested order:** TST-1112 first, as it reaches the user's Designer; the rest in any order.
- **Unspecified:** describe.py's docstring says "The API gives no frame's nodes and no node's frame". No check holds
  it; a reviewer found no such method in Designer's stubs (`sdgraphobject.py`, `sdgraphobjectframe.py`, `sdnode.py`,
  `sdgraph.py`). No doc says whether a claim that the API lacks something needs a facts check.
- **Checked and found fine:**
  - the walk: breadth first, a node reached twice listed once at its nearest step, `depth`, `limit` keeping the
    nearest, the header's counts;
  - the frame filter: the closed rectangle, overlapping frames, graph order, the function graphs line left out, a `%`
    in a title;
  - `open_graph(frame=)` unchanged by the shared lookup;
  - each refusal raised before Designer, for every combination the steps name; `depth` below 1 refused by the schema;
  - each unit test failing without its code;
  - both live checks covering their steps' Tests bullets, cleaning up in `finally`, relying on no earlier state;
  - the frame-drag check's expected strings, which tell the centre rule from an overlap, an item-centre or a
    Dot-excluding rule;
  - the graph-reads check's strings, and its safety in the user's Designer;
  - typing: no `Any`, no silenced diagnostic, no wait.

### 2026-11-30: the first round's fixes (the second Sonnet round)

- **Scope:** `git diff d93d9d1 c56e6aa -- . ':(exclude)PLAN.md'`: the fixes of TST-1112 to TST-1115 and HLP-355 to
  HLP-358, with their entries.
- **How:** one Sonnet reviewer, by reading; no tests run, no probe.
- **Not verified:** none.
- **Resolutions assessed:** all 8 hold. TST-1112's skip and test; HLP-355's figures, against `frame_drag_facts.py`'s
  `PLACES` and probe list; HLP-356 and HLP-357 the same behaviour, no import left over or missing; HLP-358's test
  failing for either break; TST-1113, TST-1114 and TST-1115 as asked. HLP-356's Test line reworded to name the tests
  run before and after.
- **Findings:** 1 Low: TST-1116, follows TST-1112, generation 2. The longest chain still growing: TST-1112 →
  TST-1116, at generation 2.
- **Checked and found fine:** every self-test file sending synthetic mouse events, clicks or drops, each skipping in
  the user's Designer; `_links_text` kept apart from `_feeding`, as it needs each connection's other property; types,
  no silenced diagnostic, no wait; ruff's line splits.

### 2026-11-30: Step 4, `describe_graph(summary=True)` and the bitmap and SVG kinds (the third Sonnet round)

- **Scope:** `git diff c56e6aa 41bc245 -- . ':(exclude)PLAN.md'`: Step 4, and TST-1116's fix.
- **How:** three Sonnet reviewers: the server's refusal table and its unit tests; the helpers and theirs; the live
  checks and the docs. No tests run, no probe. The lead read Designer's own test assets for one suspicion: a bitmap
  node is saved as `<compFilter><filter v="bitmap"/>` and an SVG as `<filter v="svg"/>`
  (`Contents/Resources/python/tests/assets/test_read_content.sbs`), so `diff_graph`, which reads kinds from the
  `.sbs` (`snapshots.py:395-405`), prints `bitmap` or `svg`, not `instance:<id>`. Settled as wrong or not worth a fix:
  - `given: dict[str, object]` in `describe_graph`: its values are only tested for truth, which `object` fits
    (`.claude/rules/python.md`).
  - Output nodes' inputs are read again by `_outputs_line`: a handful of nodes, and only `_summary_reads` claims one
    read.
  - `_outputs_line` doesn't guard a usage reading None, as `_output_tags_text` does: no such case traced.
  - No unit test has a Dot: the code has no Dot logic, and the facts check `graph_reads` holds the Dot's reads.
  - The functions summary check leaves its `sum_*` function graphs: it is the category's last check, and nothing
    after it reads them.
  - The layout summary check runs with the frames 'Shape' and 'Described' an earlier check left: its assertions hold
    either way.
  - The functions summary check doesn't check its `set_function` calls: a refusal fails the check, and the
    developer's scratch runs passed.
  - The `summary` Field names one unread caller, the docstring two: the Field's sentence is true.
- **Not verified:** none.
- **Resolutions assessed:** TST-1116 holds.
- **Findings:** 5 Low: HLP-359, HLP-360 (two reviewers, merged), TST-1117, TST-1118, TST-1119.
- **Unspecified:** `describe_summary.py`'s "SDGraph has no getPropertyGraph" has no facts check; a reviewer found
  `getPropertyGraph` only on `SDNode` in Designer's stubs. The same question as the first round's: whether a claim
  that the API lacks something needs one.
- **Checked and found fine:**
  - the refusal table: every combination Step 4 names refused before Designer, each message listing its own refused
    parameters, `include_params` refused only with `summary`, `depth`'s refusals, the old modes' refusals kept plus
    `summary`, empty values counting as not given;
  - each summary line in the cases the code tells apart: an output with no input or several usages; a node in two
    frames or none; library, saved and unsaved packages; a bitmap, an SVG, an FX-Map and a processor not counted; a
    function graph reached through another, or only by an uncalled one; the feeding-nothing cap;
  - the function scan skipped only when the package has no function graph, which then prints `function graphs:
    none` whatever was read;
  - the frame lookup's split: `open_graph(frame=)` and `describe_graph(frame=)` unchanged;
  - every place printing a node's kind going through `node_kind`, and no reader of those lines parsing past the id;
  - the live checks covering each case of the step's Tests bullet, each failing without its code, cleaning up in
    `finally`;
  - the docs: the Fields' refusal lists matching the table, the docstring within the cap, GUIDE.md's workflow line,
    README's rows, ROADMAP item 128;
  - typing: no `Any`, no new silenced diagnostic, no wait.

### 2026-11-30: the whole branch against main (the first Opus round)

- **Scope:** `git diff main...HEAD -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'` at 104993e: Steps 1 to 4, the
  user's two later decisions, and every earlier fix.
- **How:** three Opus reviewers (`model: opus`): the server and its unit tests; the helpers and theirs; the live
  checks, the facts checks and the docs. No tests run, no probe. The lead read Designer's own test asset
  (`test_read_content.txt`) for TST-1121's definitions. Settled as wrong or not worth a fix:
  - `diff_graph` prints a bitmap or SVG node as plain `bitmap` or `svg`, without its resource. The user's decision
    fixed the label `instance:<id>`, which called a bitmap a graph instance; `diff_graph` reads kinds from the `.sbs`
    and never printed it. Adding the resource there is beyond that decision's purpose (the lead's call, told to the
    user at convergence).
  - Two frames of one title: `frame=` refuses the title with the frames listed, as Step 2's approved text says; rare.
  - `_RAISE_LIMIT`'s comment names selected, frame and upstream_of, not summary: its rule, the hint where the tool
    refuses node_ids, holds for summary too.
  - The summary's time on a package of many graphs: Step 1 measured about 7 ms a node, so only a package of some 8,000
    nodes across its compositing graphs, with a function graph, nears `describe_graph`'s 60 s; a material's package
    usually holds one graph.
  - The summary doesn't read functions on other graphs' own parameters either: the same as the third round's
    `summary` Field sentence, true and narrower.
- **Not verified:** none.
- **Resolutions assessed:** all 14 hold, but HLP-360's leaves its comparison unsourced (HLP-361).
- **Findings:** 4 Low: SRV-289, TST-1120, TST-1121; HLP-361, follows HLP-360, generation 2. The longest chains still
  growing are at generation 2: TST-1112 → TST-1116 (closed), HLP-360 → HLP-361.
- **Unspecified:** the summary's time on a package of many large graphs, which no doc bounds (two reviewers); the
  "API lacks X" question again, for describe.py's "doesn't say which nodes are docked".
- **Checked and found fine:**
  - the refusal table for every combination, each message's list matching its `Field`, empty values, `depth` below 1;
  - each mode's output in every case its code tells apart, against the steps and the user's two later decisions;
  - the shared frame lookup and the older helpers the branch changed (`_links`, `_connected_nodes`, `_fit_area`);
  - every caller of `node_kind`, and nothing parsing past a line's id;
  - every helper only reading, nothing left in Designer;
  - every step's Tests bullet covered live, each check failing without its code, cleaning up in `finally`, safe in
    the user's Designer;
  - every fact a doc states holding its check or marked as measured by probes; the docs each in their place;
  - typing: no new `Any` but TST-1120's, no new silenced diagnostic, no wait.

---

## High

## Medium-high

## Medium

## Low-medium

- [x] **TST-1112 · The frame-drag facts check drags in the user's own Designer** · `tests/test_all_tools/editor_open_and_zoom/checks.py:373-390` · confirmed · found 2026-11-30 by a reviewer (Sonnet)
  - **Defect.** `check_a_frames_drag_moves_the_nodes_whose_centre_it_holds` has no `ctx.was_running` skip. Its script,
    `frame_drag_facts.py`, sends synthetic left-button presses, moves and releases to the graph view on a frame, then
    unloads its package. The check before it, `check_parent_item_hands_a_scene_item_to_python` (`:281-292`), skips in
    the user's Designer, and
    `test_selftest_check_setups.py::test_the_parent_item_facts_run_only_in_a_designer_the_self_test_started` guards
    that skip.
  - **Scenario.** The self-test attaches to a Designer the user opened (`ctx.was_running`). The drag selects the frame
    and turns the Parameters panel to it, in a package the script then unloads. GUIDE.md (Designer UI) says to restart
    Designer after such experiments: once, with the panel on an item of an unloaded package, the next edit crashed
    Designer. The drag also adds Move steps to the user's undo history. `graph_view()` takes the largest visible graph
    view, which could show another graph of the user's.
  - **Fix.** Skip the check when `ctx.was_running`, as the parent-item check does, with a unit test beside that one's
    guard.
  - **Resolution: done**.
    - **Test:** `test_selftest_check_setups.py::test_the_frame_drag_facts_run_only_in_a_designer_the_self_test_started`,
      over `was_running`. Before the fix, `[the users Designer]` failed with `AssertionError: ['run_designer_script']`.
    - **Cause:** the check had no `ctx.was_running` guard, while its script sends synthetic left-button presses, moves
      and releases to the graph view.
    - **Fix:** `editor_open_and_zoom/checks.py` skips it in the user's Designer, as the parent-item check does. Its
      docstring names only the synthetic mouse events: the scenario's Parameters panel left on the unloaded frame
      doesn't hold, since the script turns the panel back to the self-test's graph and `_panel_left` checks it. A
      scratch run of the check alone, in a Designer the self-test started, passed (exit 0, 4 of 4).
    - **Also covered:** every self-test file sending synthetic UI events (`QMouseEvent`, `MouseButtonPress`,
      `sendEvent`, `postEvent`, `.click()`): each other press, drag, drop or click already skips in the user's
      Designer. `wheel_step.py`'s one wheel event is what `open_graph` itself sends there (GUIDE.md, Designer UI).
  - Questioned by TST-1116 (2026-11-30).

## Low

- [x] **HLP-355 · describe.py's docstring credits a facts check with an edge it doesn't measure** · `mcp_server/designer_helpers/describe.py:4-10` · confirmed · found 2026-11-30 by two reviewers (Sonnet)
  - **Defect.** The module docstring says "Designer differs from the rule only within one graph unit of the right and
    top edges", citing `editor_open_and_zoom.check_a_frames_drag_moves_the_nodes_whose_centre_it_holds`. That check
    puts its nodes 2 graph units inside and outside each edge. The one-unit figures are in `frame_drag_facts.py`'s
    docstring, as "Measured by probes, not checked here". The docstring also names Adobe's rule's source only as "its
    Frame page".
  - **Scenario.** A reader takes the one-unit band as held by a check that can't fail on it.
  - **Fix.** Say what the check shows: the rule holds 2 graph units from each edge. Point to `frame_drag_facts.py`'s
    docstring for the probed edges, or drop the figure. Give Adobe's Frame page by its URL
    (https://experienceleague.adobe.com/en/docs/substance-3d-designer/using/workspace/graph-view/graph-items/frame).
  - **Resolution: done**.
    - **Test:** none, a docstring; the docs tests pass.
    - **Cause:** the docstring cited the check for the one-unit band, which only probes measured.
    - **Fix:** `describe.py`'s module docstring cites Adobe's Frame page by its URL, says the check finds the rule
      holding 2 graph units inside and outside each edge, and gives the probes' one-unit band with
      `frame_drag_facts.py`'s docstring as its source.
    - **Also covered:** the branch's added text searched for a figure cited to a check: only this one.
      `frame_drag_facts.py` and `graph_reads.py` mark their probes' figures "Measured by probes, not checked here".

- [x] **HLP-356 · `_count` copies `_counted`** · `mcp_server/designer_helpers/describe.py:243-245` · confirmed · found 2026-11-30 by a reviewer (Sonnet)
  - **Defect.** `_count(n, noun)` is word for word `_counted(n, what)` (`functions.py:607-609`), which
    `describe_functions.py` already imports.
  - **Scenario.** Two copies to keep in step; nothing a user sees.
  - **Fix.** Drop `_count` and import `_counted`.
  - **Resolution: done**.
    - **Test:** a refactor. The unit tests that read and run the helpers passed on the committed helpers (321). After
      the fix they passed again, in a run of 1,249 that also held the change's other tests, the docs tests, lint and
      types.
    - **Fix:** `describe.py` imports `_counted` from `.functions`, as `describe_functions.py` does.
    - **Also covered:** `describe_selected`'s own `'%d %s%s' % (count, label, 's' if count > 1 else '')`, under `if
      count:`, now calls `_counted` too (`test_describe_selected.py`'s "2 comments, 1 pin" before and after). The
      server's copies (`log.py`, `undo.py`, `functions.py`, `function_compiler.py`) run outside Designer and can't
      import a helper.

- [x] **HLP-357 · `_feeding` repeats the loop of `layout._links` and `_connected_nodes`** · `mcp_server/designer_helpers/core.py:427-432` · confirmed · found 2026-11-30 by a reviewer (Sonnet)
  - **Defect.** The new `_feeding(n)` gives the nodes connected into `n`'s inputs. `layout._links` (`layout.py:33-43`)
    and `_connected_nodes` (`graph_inputs.py:262-267`) each write the same loop over the inputs and their connections.
  - **Scenario.** Three copies of one walk; nothing a user sees.
  - **Fix.** Both call `_feeding`. Their existing tests run before and after.
  - **Resolution: done**.
    - **Test:** a refactor. No unit test calls either function, so the live categories that reach them ran whole
      before and after: `layout` (`arrange_graph`) and `inputs` (`list_graph_inputs`, `remove_graph_input`), 93 of 93
      both times (exit 0). The helpers' unit tests as in HLP-356.
    - **Fix:** `layout._links` and `graph_inputs._connected_nodes` call `_feeding`; `layout.py`'s imports it no longer
      needs are gone.

- [x] **HLP-358 · `_frame_area`'s refusal of several frames and its exact-first match have no test** · `mcp_server/designer_helpers/layout.py:172-186` · confirmed · found 2026-11-30 by a reviewer (Sonnet)
  - **Defect.** `_frame_area` matches the title exactly, else in any case, and refuses none or several, as the `frame`
    Field and `open_graph(frame=)` say. The tests cover no frame and a match in another case. None has two frames
    whose titles differ only in case, so dropping the exact match first, or breaking the "more than one" message,
    passes every test.
  - **Scenario.** A later change breaks either branch, and `describe_graph(frame=)` or `open_graph(frame=)` picks or
    refuses the wrong frame unseen.
  - **Fix.** A unit test on the fakes with frames 'Arches' and 'arches': `'Arches'` lists that frame's nodes, and
    `'ARCHES'` is refused with "more than one frame titled 'ARCHES'; frames: ...".
  - **Resolution: done**.
    - **Test:** `test_describe_parts.py::test_an_exact_title_wins_over_one_in_another_case_which_alone_is_refused_as_several`,
      with frames 'Arches' and 'arches'. It passes on the code, as a missing test does. With the exact match dropped
      it failed (`RuntimeError: more than one frame titled 'Arches'`), and with the message always "no" it failed on
      the message; each break was reverted at once.
    - **Fix:** the test.

- [x] **TST-1113 · test_describe_parts patches sd with a literal name, which PyCharm reports** · `tests/unit/test_describe_parts.py:17` · confirmed · found 2026-11-30 by a reviewer (Sonnet)
  - **Defect.** `monkeypatch.setattr(sd, 'SDGraphObjectFrame', Frame)` gets PyCharm's "Unresolved reference
    'SDGraphObjectFrame'". `.claude/rules/unit-tests.md` (Patching) says tests patch a module with
    `monkeypatch.setitem(vars(module), 'NAME', value)` for that reason.
  - **Scenario.** An error marker in PyCharm on a test that is right.
  - **Fix.** `monkeypatch.setitem(vars(sd), 'SDGraphObjectFrame', Frame)`.
  - **Resolution: done**.
    - **Test:** PyCharm's `get_file_problems` on the file: the error at line 17 before, no problem after.
    - **Fix:** as suggested; the file's tests pass.

- [x] **TST-1114 · README's `editor_open_and_zoom` row leaves out the frame's drag** · `README.md:252` · confirmed · found 2026-11-30 by a reviewer (Sonnet)
  - **Defect.** The row ends "and `parentItem()` on the graph view's items". The category's module and `run`
    docstrings now name the nodes a frame's drag moves too.
  - **Scenario.** A reader of README's table doesn't learn the category checks Designer's frame rule.
  - **Fix.** Add "and the nodes a frame's drag moves" to the row.
  - **Resolution: done**.
    - **Test:** none, a doc; the docs tests pass.
    - **Fix:** the row ends "..., `parentItem()` on the graph view's items, and the nodes a frame's drag moves".

- [x] **TST-1115 · The graph-reads check says every processor refers to a graph, which holds once it has one** · `tests/test_all_tools/facts/checks.py:237-242` · confirmed · found 2026-11-30 by a reviewer (Sonnet)
  - **Defect.** The docstring says "A Pixel Processor, a Value Processor and an FX-Map refer to a graph of their own,
    which has none." GUIDE.md (line 260) says a new processor's `getReferencedResource()` gives None until it has a
    function graph. The script gives each one first (`graph_reads.py:66`).
  - **Scenario.** Step 4's developer reads the docstring and expects a resource for every processor.
  - **Fix.** Add "once it has a function graph (GUIDE.md)".
  - **Resolution: done**.
    - **Test:** none, a docstring; the docs tests pass.
    - **Fix:** "A Pixel Processor and a Value Processor once given a function graph (GUIDE.md), and an FX-Map, refer
      to a graph of their own, which has none." The clause sits by the processors, since at the end it read as
      applying to the FX-Map too.

- [x] **TST-1116 · TST-1112's test comment keeps the panel scenario its resolution disowns · follows TST-1112, generation 2** · `tests/unit/test_selftest_check_setups.py:111-112` · confirmed · found 2026-11-30 by a reviewer (Sonnet)
  - **Defect.** The new test's comment says the drag script "leaves the Parameters panel on a frame of a package it
    unloads". TST-1112's resolution says that doesn't hold: `frame_drag_facts.py` turns the panel back to the
    self-test's graph with `setExplorerSelection` after unloading, and `_panel_left` checks it. The check's docstring
    names only the synthetic mouse events.
  - **Scenario.** A reader takes the check as leaving the state that once crashed Designer (GUIDE.md, Designer UI).
  - **Fix.** The comment says only "its script sends synthetic mouse events to the graph view". Generation 2: no new
    check.
  - **Resolution: done**.
    - **Test:** none, a comment, and generation 2 adds no check; the docs tests pass.
    - **Fix:** the comment reads "REVIEW.md TST-1112: its script sends synthetic mouse events to the graph view".

- [x] **HLP-359 · `describe_summary`'s `$outputsize` line and its `limit` reach no test** · `mcp_server/designer_helpers/describe_summary.py:44-60` · confirmed · found 2026-11-30 by a reviewer (Sonnet)
  - **Defect.** `describe_summary` prints `_print_size(g)`, the `$outputsize (log2)` line the step's example shows, and
    passes `limit` to `_feeding_nothing_line`. The unit `Graph` fake has no size, so the line never prints in a unit
    test, and no live summary check asserts it. The unit test calls `describe_summary('wall', 400)` with one idle node,
    and no live check passes `limit` with `summary`: a hard-coded `400` fails nothing.
  - **Scenario.** A later change drops the size line or the `limit`, and no test sees it.
  - **Fix.** Give the unit test's graph a size, add a second idle node, call `describe_summary('wall', 1)`, and
    assert the size line and the `... 1 more (raise limit)` tail.
  - **Resolution: done**.
    - **Test:** `test_describe_summary.py::test_a_summary_gives_its_lines_in_order` now gives the fake graph a size,
      adds a second idle node and calls `describe_summary('wall', 1)`, expecting `$outputsize (log2): 11 x 10` and
      `... 1 more (raise limit)`. With `_print_size(g)` dropped it failed on the size line; with `limit` hard-coded to
      400 it failed on the tail. Each break was reverted at once.
    - **Cause:** the fake graph had no size, and the one summary test passed 400 with one idle node.
    - **Fix:** the test, and `describe_fakes.Graph(size=...)`.
    - **Also covered:** the server's hand-off of `limit` is tested already (`test_server.py`, "a summary with a
      limit").

- [x] **HLP-360 · "the costliest call" has PLAN.md as its only source** · `mcp_server/designer_helpers/describe_summary.py:1-3` · confirmed · found 2026-11-30 by two reviewers (Sonnet)
  - **Defect.** The module docstring says the pass reads each node's inputs once: "reading them is the costliest call".
    `tests/unit/test_describe_summary.py:154-155` says "A node's inputs are the pass's costliest read (PLAN.md's Step 1
    figures)". PLAN.md is deleted in the branch's last commit (the `delegate` skill), and the figures are nowhere else.
  - **Scenario.** After the merge, the claim and the comment cite a file that no longer exists.
  - **Fix.** Drop the claim and the citation, keeping "reads each node's inputs once"; or give Step 1's figures in the
    module docstring, as measured on a 400-node graph, not checked.
  - **Resolution: done**.
    - **Test:** none, a docstring and a comment; the docs tests pass.
    - **Fix:** the module docstring keeps the claim with its figure, as measured and not checked: one
      `getProperties(Input)` of every node of a 400-node graph took 0.55 to 0.73 s (macOS, Designer 16.0.7,
      2026-11-30). The test's comment cites the module's docstring instead of PLAN.md.
    - **Also covered:** no other reference to PLAN.md in the branch's added lines outside PLAN.md and REVIEW.md.
  - Questioned by HLP-361 (2026-11-30).

- [x] **TST-1117 · No test fails if the dependency graphs lose their order** · `tests/unit/test_describe_summary.py:100-121` · confirmed · found 2026-11-30 by a reviewer (Sonnet)
  - **Defect.** `_dependencies_line` sorts most instanced first, a tie by name. The test's nodes come in the order
    tile_generator, my_noise, tile_generator, scratch, so the order first seen is the expected one. The live check has
    two graphs at x1 each, added in name order. Dropping the `sorted(...)` passes every test.
  - **Scenario.** A later change loses the order the step's example shows, unseen.
  - **Fix.** A case whose first-seen order differs from the expected one: a graph at x1 with a late name before one at
    x2, and a tie in reverse name order.
  - **Resolution: done**.
    - **Test:** the nodes now come scratch (x1), my_noise (x1), tile_generator (x2). Without the `sorted(...)` the
      test failed, giving them in that order; the break was reverted at once.
    - **Cause:** the fixture's first-seen order was the expected one.
    - **Fix:** the test.
    - **Also covered:** `_kinds_line`'s test had the same blind spot; its nodes now come in no sorted order, and
      without the sort that test and the whole summary's fail (shown, reverted). `_uncalled_line`'s sort is seen
      already. The facts scripts' sorts only steady their printed output.

- [x] **TST-1118 · The functions summary check credits its added bitmap with what the graph's bitmaps already show** · `tests/test_all_tools/functions/checks.py:1979-1987` · confirmed · found 2026-11-30 by a reviewer (Sonnet)
  - **Defect.** The docstring says "A bitmap node, added by apply_edits' bitmap op, is named by its resource, there and
    in the summary's node types". The summary's assertion (`'bitmap:ramp' in kinds and 'instance:ramp' not in t and
    'ramp' not in dependencies`) holds with the bitmap nodes `functions/preparations.py:37-40` adds already. Only the
    `added ... bitmap:ramp @(` assertion needs the check's own node.
  - **Scenario.** A reader thinks the summary's half tests the node the check adds.
  - **Fix.** Say the summary's half reads the bitmap nodes the graph holds, the added one among them.
  - **Resolution: done**.
    - **Test:** none, a docstring; the check passed in the scratch runs after it (`run5`, `run6`).
    - **Fix:** the docstring says `apply_edits`' result names the added bitmap by its resource, and the summary's node
      types name the graph's bitmap nodes so, the added one among them, none counted as a graph instanced.

- [x] **TST-1119 · `summary_calls.py`'s `Args` requires keys its remove mode doesn't pass** · `tests/test_all_tools/functions/designer_scripts/summary_calls.py:17-24` · confirmed · found 2026-11-30 by a reviewer (Sonnet)
  - **Defect.** `Args` is a `TypedDict` with every key required, but the `remove` mode passes only `mode`, `graph` and
    `other_graph`. `ARGS: Args = globals()['ARGS']` is untyped at runtime, so mypy can't see it.
  - **Scenario.** A later edit reads `ARGS['fx_node']` in the remove branch: mypy accepts it, Designer raises
    `KeyError`.
  - **Fix.** Mark `fx_node`, `fx_function` and `other_function` `NotRequired`, or split the two modes' types.
  - **Resolution: done**.
    - **Test:** a mypy probe: a temporary `print(ARGS['fx_node'])` in the remove branch passed
      `test_types.py::test_mypy_strict_finds_nothing` with the old `Args`, and fails with the fix (`TypedDict "Remove"
      has no key "fx_node"`); the line was removed.
    - **Cause:** one `TypedDict` declared the build-only keys for both modes.
    - **Fix:** `Build` and `Remove` types, `ARGS: Build | Remove`, which mypy narrows on `ARGS['mode']`. Not
      `NotRequired`, which mypy lets `[]` read, the entry's scenario. Both modes ran in the scratch runs, exit 0.
    - **Also covered:** the branch's other `TypedDict`s (`graph_reads.py`, `frame_drag_facts.py`) take one mode, and
      their callers pass every key.

- [x] **SRV-289 · `depth` with another way of choosing nodes is told to add `upstream_of`, which the table refuses next** · `mcp_server/server_tools/discovery.py:136-137` · confirmed · found 2026-11-30 by a reviewer (Opus)
  - **Defect.** The table refuses the ways of choosing nodes together, then `if depth is not None and not upstream_of:
    raise ToolError('depth counts the steps back from upstream_of: give upstream_of too.')`. `depth` is in no way's
    refused list, so `summary=True, depth=2` (or `frame=`, `selected=`, a named node) gets this advice, and following
    it gets the table's refusal. `frame='A', upstream_of='12', depth=2` gets the frame message naming `upstream_of`;
    dropping it gets "give upstream_of too": the two messages point at each other. `test_server.py`'s `DEPTH_ALONE`
    row with `summary` asserts the advice.
  - **Scenario.** An agent follows a refusal's advice into another refusal, as SRV-206 was
    (`python3 scripts/review_lookup.py SRV-206`).
  - **Fix.** A message that fits both cases, such as "depth counts the steps back from upstream_of and goes only with
    it: give upstream_of, or leave depth out.", with `DEPTH_ALONE` updated.
  - **Resolution: done**.
    - **Test:** `DEPTH_ALONE` in `test_server.py` pins the new message; its three rows (depth alone, with an empty
      upstream_of, with a summary) failed on the old message, put back for the run.
    - **Cause:** the `depth` check runs after the table, and its advice ignored that `upstream_of` is refused with
      every other way. `depth` with only `node_id` never reaches the table, so the table alone couldn't fix it.
    - **Fix:** `discovery.py`: "depth counts the steps back from upstream_of: give upstream_of, or leave depth out."
    - **Also covered:** the branch's other refusals advise nothing that is refused next: the table's "takes no ...",
      `_frame_area`'s frames listed, `describe_upstream`'s "node not found", the summary's "raise limit".

- [x] **TST-1120 · `summary_calls.py` leaves the package manager an implicit `Any`** · `tests/test_all_tools/functions/designer_scripts/summary_calls.py:34` · confirmed · found 2026-11-30 by a reviewer (Opus)
  - **Defect.** `pm = sd.getContext().getSDApplication().getPackageMgr()` is untyped, as `sd.getContext()` has no
    annotations, so mypy checks nothing in the graph's lookup through `pm`, and the `cast` around it hides that. The
    branch's other scripts annotate it (`graph_reads.py:39`, `frame_drag_facts.py:46`: `pm: SDPackageMgr`), as do the
    self-test's others.
  - **Scenario.** A wrong method name in that lookup passes mypy and fails only in Designer.
  - **Fix.** `pm: SDPackageMgr = ...`, importing `SDPackageMgr` from `sd.api.sdpackagemgr`
    (`.claude/rules/python.md`, The most specific type that fits).
  - **Resolution: done**.
    - **Test:** a mypy probe: a temporary `pm.getUserPackagez()` passed `test_types.py::test_mypy_strict_finds_nothing`
      without the annotation and fails with it (`"SDPackageMgr" has no attribute "getUserPackagez"`); removed.
    - **Cause:** `sd.getContext()` is untyped, so `pm` was `Any`.
    - **Fix:** `pm: SDPackageMgr = ...`, imported from `sd.api.sdpackagemgr`.
    - **Also covered:** the branch's other scripts annotate `pm`; the inline snippets are strings mypy doesn't check.

- [x] **TST-1121 · The fakes give a graph instance a definition Designer never gives, so `node_kind`'s `instance` branch has no unit test** · `tests/unit/test_describe_summary.py:35` · confirmed · found 2026-11-30 by a reviewer (Opus)
  - **Defect.** `test_describe_summary.py:35`, `:110-113` and `:193` build graph instances as `Node(...,
    kind='instance', resource=Graph(...))`, the definition `sbs::compositing::instance`. Designer gives
    `sbs::compositing::sbscompgraph_instance`: its own test asset
    (`Contents/Resources/python/tests/assets/test_read_content.txt`) lists 5 graph instances so, and 2
    `sbs::function::instance`. `node_kind` (`core.py:377`) prints `'instance'` for any kind but `bitmap` and `svg`, and
    with the fakes' kind already `instance`, dropping that branch passes every unit test.
  - **Scenario.** A later "simplification" to `'%s:%s' % (kind, ...)` prints `sbscompgraph_instance:tile_generator`
    in Designer; only the live checks would see it.
  - **Fix.** The fakes' graph instances take `kind='sbscompgraph_instance'` at those lines.
  - **Resolution: done**.
    - **Test:** with the old fakes, `node_kind` broken to print the kind passed all 19 tests of
      `test_describe_summary.py` and `test_describe_parts.py`; with the fix, the same break fails two
      (`1 sbscompgraph_instance:tile_generator` against `1 instance:tile_generator`). Reverted at once.
    - **Cause:** with the fakes' kind already `instance`, `node_kind`'s `'instance'` branch was invisible.
    - **Fix:** the fakes' graph instances take `kind='sbscompgraph_instance'` (`test_describe_summary.py`).
    - **Also covered:** every fake kind in the branch's tests: the FX-Map inner node becomes `fxmap::paramset`,
      Designer's `sbs::fxmap::paramset` (the same asset), which nothing reads; the rest are Designer's own.

- [x] **HLP-361 · "the pass's costliest read" gives no figure for the reads it is compared with · follows HLP-360, generation 2** · `mcp_server/designer_helpers/describe_summary.py:1-4` · confirmed · found 2026-11-30 by a reviewer (Opus)
  - **Defect.** HLP-360's fix gives one figure, `getProperties(Input)` of every node of a 400-node graph taking 0.55 to
    0.73 s. "Costliest" compares it with the pass's other reads, chiefly `getPropertyGraph` on every non-connectable
    input, whose figure (0.17 to 0.19 s for all 4,585 of them, Step 1's probes) is only in PLAN.md, deleted at the
    merge. `tests/unit/test_describe_summary.py:157` repeats the comparison. The plan's Step 1 text had guessed the
    opposite, which the probes overturned.
  - **Scenario.** A maintainer reads the comparison with nothing to check it against, and the `inputs=` plumbing
    through `_feeding`, `_functions_of` and `_called_by` rests on it.
  - **Fix.** Give the `getPropertyGraph` figure beside the other, as measured by the same probes, or drop the
    comparison and keep the figure. Generation 2: no new check.
  - **Resolution: done**.
    - **Test:** none, generation 2; the docs tests pass.
    - **Fix:** `describe_summary.py`'s module docstring gives both figures from Step 1's probes: on a graph of 400
      nodes, one `getProperties(Input)` of every node took 0.55 to 0.73 s, and one `getPropertyGraph` of each of its
      4,585 non-connectable inputs 0.17 to 0.19 s in all (measured by probes, not checked). The test's comment points
      to that docstring.
