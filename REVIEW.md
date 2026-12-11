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

**Last used:** PLG-45, SRV-360, HLP-395, INS-94, TST-1346, AGT-155.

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
| Low-medium | 0 | 4 |
| Low | 0 | 14 |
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
| 2026-12-11, step 1 (measuring a close) | Opus (developer) | 1 | 0 | 0 | 281,175 | 13 min |
| 2026-12-11, step 2 (`close_package`) | Opus (developer) | 1 | 0 | 0 | 384,746 | 25 min |
| 2026-12-11, first review (steps 1-2) | Sonnet | 2 | 9 [4 Low-medium, 5 Low] | 9 [4 Low-medium, 5 Low] | 357,640 | 8 min |
| 2026-12-11, first review (steps 1-2) | settling | 1 | 0 | 0 | 120,479 | 2 min |
| 2026-12-11, the first review's fixes | Opus (developer) | 1 | 0 | 0 | 89,406 | 14 min |
| 2026-12-11, second review (the first review's fixes) | Sonnet | 2 | 4 [4 Low] | 4 [4 Low] | 332,977 | 8 min |
| 2026-12-11, the second review's fixes | Opus (developer) | 1 | 0 | 0 | 40,823 | 7 min |
| 2026-12-11, the `save` category's timing | Opus (developer) | 1 | 0 | 0 | 3,305 | 8 min |
| 2026-12-11, third review (the entire branch) | Opus | 2 | 5 [5 Low] | 5 [5 Low] | 379,733 | 10 min |
| 2026-12-11, third review (the entire branch) | settling | 2 | 0 | 0 | 195,247 | 2 min |
| 2026-12-11, the third review's fixes | Opus (developer) | 1 | 0 | 0 | 20,606 | 4 min |
| **Total** | | **15** | **18 [4 Low-medium, 14 Low]** | **18 [4 Low-medium, 14 Low]** | **2,206,137** | **101 min** |

## Review log

### 2026-12-11: branch close-package, steps 1-2 (ROADMAP item 15, `close_package`)

- **Scope:** `git diff main c693be2 -- . ':(exclude)PLAN.md'` (no earlier review on this branch).
- **How:** two reviewers (Sonnet): the code and docs (`-- mcp_server README.md ROADMAP.md`), and the tests
  (`-- tests`), each given the text the user approved (from 8b47da9) and step 1's measured figures. No tests run. The
  lead settled each suspicion by reading the quoted lines, and HLP-391 and HLP-392 by a runner's probes in its own
  Designer (port 9931; `probes.py` in the session's scratchpad, read by the lead):
  - probe 1, twice: A saved with a red Uniform Color, B instancing A's graph, both saved; A's colour set green unsaved
    (`isModified()` True); B's instance green before and after `close_package(A.sbs)`, which said "dropping its unsaved
    changes"; A then in `getPackages()` only, modified and green; A.sbs's hash unchanged by `save_package(B)`;
    `undo_edits()` took the close back, A a user package again, modified and green;
  - probe 2, two variants, twice each: A saved and closed while B uses it, or B alone loaded from its file; A's graph
    opened in the editor from B's instance (`getUIMgr().openResourceInEditor`), not a user package; `close_package()`
    printed "stays loaded as a dependency of B ..." and "the graph in Designer's editor ... was closed: the editor
    shows no graph now", while the editor still showed A's graph and no package's state changed.
  - Settled as wrong: ROADMAP item 15's "45 closes" (the developer's step 1 report: 45 unloads over five cases); the
    tests reviewer's question whether the check of a package in use passes after a Save As (it passed in the
    developer's scratch runs, alone and in the whole `save` category).
  - Not worth a fix (AGENTS.md, Keep it simple): the library refusal's shared tail about reading a library graph, true
    though off the close's topic; `_package_said` as a third way to name a package; a copies test asserting two lines
    of three, the third tested apart; moving the close checks out of `save/checks.py`, which are its checks; a failure
    check's name in the undo check.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** HLP-391, HLP-392, TST-1335, TST-1336: 4 Low-medium. HLP-393, TST-1337 to TST-1340: 5 Low. TST-1338 found
  by both reviewers, merged.
- **Suggested order:** HLP-391 and HLP-392 first, after the user's answer on packages in use (PLAN.md), then TST-1336.
- **Checked and found fine:** no package unloaded twice (one listing, each once); the close in one tagged undo step;
  the editor not switched away, as step 1's figures decide; a never-saved package in use refused, naming its user;
  `save_package`'s refactor (`_graph_or_file`, `GraphOrPath`) keeping its call, timeout, description and refusal text;
  the registration and hints; the README count and rows; the unit tests failing without the code they guard; the live
  checks' scratch names, independence and `CLEAN`; the shared `fake_package` weakening nothing.

---

### 2026-12-11: branch close-package, the first review's fixes

- **Scope:** `git diff 6c8ebd4 a6c71ea -- . ':(exclude)PLAN.md'`.
- **How:** two reviewers (Sonnet): the code and docs (`-- mcp_server README.md ROADMAP.md REVIEW.md`), and the tests
  (`-- tests REVIEW.md`), with the approved text and the user's later instruction ("ok refuse it", 2026-12-11). No
  tests run. The lead settled each suspicion by reading the quoted lines.
  - Not settled by reading, and left to the fix round's acceptance: whether CLEAN unloading the facts check's host,
    which releases the dependency whose graph the editor showed, can crash Designer (GUIDE.md records crashes after
    unloads with a view on the unloaded graph). The developer runs that check alone three times, reading
    `alone.close()` and the crash dumps; a crash becomes a finding.
  - Not worth a fix (AGENTS.md, Keep it simple):
    - a package used only through a dependency-only package (E uses D, loaded only as E's dependency, which uses A, a
      user package): `close_package(A)` finds no user package using it. It needs three levels and A loaded again as a
      user package, unmeasured;
    - a graph identifier ending in `.sbs` taken as a file by `_package_of`;
    - `describe_graph(dep)` checked with `not not_found(...)`, which any other error passes too, the pattern of the
      check before it;
    - `used_by_another`'s docstring saying two saved packages while the host's instance is unsaved;
    - the docstring not saying that undoing a close doesn't bring back the editor's view (dropped earlier as untested).
- **Not verified:** none.
- **Resolutions assessed:** HLP-392, HLP-393, TST-1336 to TST-1340 hold. Questioned: HLP-391 (by HLP-394 and TST-1343),
  TST-1335 (by TST-1341).
- **Findings:** HLP-394 (both reviewers, merged), TST-1341 to TST-1343: 4 Low. The longest chains still growing are at
  generation 2 (HLP-391, TST-1335).
- **Checked and found fine:** the refusals' order (not open or ambiguous, library, not a user package, in use), each
  one line, each saying nothing was closed; a refused call changing nothing; HLP-391's six unit cases and the live
  refusal failing on the old code; HLP-392's order pinned; HLP-393's two callers; every destructive call of the `save`
  category's close checks guarded or on scratch packages, in the user's Designer as in one the self-test started;
  `in_use.py` in its own module; no stale text of the old close of a package in use.

---

### 2026-12-11: branch close-package, the entire branch against main

- **Scope:** `git diff main...03429b1 -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`.
- **How:** two reviewers (Opus): the code and docs (`-- mcp_server README.md ROADMAP.md`), and the tests (`-- tests`),
  with the approved text and the user's later instruction ("ok refuse it"). No tests run. The lead settled each
  suspicion by reading the quoted lines, and two by runners' probes in their own Designers (read by the lead):
  - TST-1346, port 9961 (`probe_unload3.py` in the session's scratchpad): a dependency whose graph size is overridable,
    unloaded while its host uses it; the host's size then set to 5 and 6, and the instance's `$outputsize` to 3, gave
    the instance 32, 64 and 8 pixels, its means (0.251, 0.498, 0.749) A's colour each time: the instance computes
    again. A plain second `node_stats`, as the facts check reads, gave the same output, and with the dependency's
    fixed size no size edit changed the instance.
  - The code reviewer's question of the 3D view after a close, port 9961 (`probe_close3d.py`), 3 tries, measured and
    no defect of the branch: no crash, no dialog, no crash dump; `close_package`'s lines right; a 3D shot with no graph
    afterwards still showed the closed package's material, which Designer's 3D view keeps, its lines claiming no
    material; a shot of another graph was right, and one naming the closed graph refused.
  - Not worth a fix (AGENTS.md, Keep it simple): the user clicking another graph between the editor check's guard and
    its close (one round trip; Windows only); the library check's skip name; the 3D tool's restore line "put back as it
    was (it no longer follows the graph it showed ...)" after a close, clumsy but not false.
- **Unspecified** (the user decides at the report that the reviews converged): "dropping its unsaved changes" comes from
  `isModified()`, which a read can set with no real change (DECISIONS.md, Library packages).
- **Not verified:** none.
- **Resolutions assessed:** HLP-391 to HLP-393, TST-1336 to TST-1338, TST-1340, TST-1342, TST-1343 hold. Questioned:
  HLP-394 (by HLP-395), TST-1341 (by TST-1344), TST-1339 (by TST-1345), HLP-391 (by TST-1346).
- **Findings:** HLP-395 (both reviewers, merged), SRV-360, TST-1344 to TST-1346: 5 Low. The longest chain still
  growing is at generation 3 (HLP-391, HLP-394, HLP-395; TST-1335, TST-1341, TST-1344).
- **Converged:** an Opus round of the entire branch found only a few Low ones (the `project-code-review` skill, step 7).
- **Checked and found fine:** the package a call names; the refusals' order, each before any unload; each package
  unloaded once from one listing; the close as one tagged undo step; every success case's line; `save_package`'s
  refactor keeping its behaviour but HLP-393's message; `_same_package` unchanged; the README count and rows; the
  shared `fake_package` weakening nothing, `test_library_refusal.py` stronger; every destructive live call on a scratch
  package or guarded; each check running alone.

---

## High

## Medium-high

## Medium

## Low-medium

- [x] **HLP-391 · "Dropping its unsaved changes" is false for a saved package another uses: its edits stay loaded and compute** · `mcp_server/designer_helpers/save_export.py:80-84`, `:107-109` · measured · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** `_dropped` says "dropping its unsaved changes" from `isModified()`; a package another open package uses
    leaves `getUserPackages()` but stays loaded, modified, as that package's dependency.
  - **Scenario.** The runner's probe 1 (review log): A green unsaved, closed while B uses it; B's instance still green,
    A still modified in `getPackages()`, out of every tool's reach, and A.sbs still red: reopening B later changes it.
  - **Fix.** Depends on the user's answer (PLAN.md, Waiting for the user): refuse a package another open package uses,
    or say its edits stay loaded and refuse a modified one.
  - **Resolution: done**.
    - **Test:** `test_close_package.py::test_a_package_another_uses_is_refused_naming_it` (a saved package, a saved one
      with unsaved changes and a never-saved one, each used by a saved or a never-saved package: 6 cases), failing
      before the fix; the live `check_close_package_refuses_a_package_in_use`, which on the old code closed the saved
      package, saying it stayed loaded.
    - **Cause:** only a never-saved package in use was refused; a saved one was unloaded, which only took it off the
      user packages.
    - **Fix:** any package another open package uses is refused, saved or not (the user, 2026-12-11: "ok refuse it"):
      "<pkg> is used by <users>, so it wasn't closed. Closed, it would stay loaded as their dependency, out of every
      tool's reach. Close <users> first." The "stays loaded" line is gone; the live check then closes the user, then
      the package.
    - **Also covered:** the docstring, README's row, ROADMAP item 15's result; GUIDE keeps the API's fact (a package
      unloaded while in use stays loaded as its user's dependency), held by the new "designer facts" check
      `check_a_package_unloaded_while_in_use_stays_loaded`.
  - Questioned by HLP-394 and TST-1343 (2026-12-11)
  - Questioned by TST-1346 (2026-12-11)

- [x] **HLP-392 · With the editor on a graph of a package that isn't a user package, `close_package` says it closed it** · `mcp_server/designer_helpers/save_export.py:88-117` · measured · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** `find_graph(None)` takes the editor's graph whatever its package. When that package isn't among
    `getUserPackages()`, `closing` is empty, nothing is unloaded, and the lines still say "the graph in Designer's
    editor ... was closed".
  - **Scenario.** The runner's probe 2 (review log): A's graph opened from B's instance; `close_package()` claimed the
    close, and the editor still showed A's graph.
  - **Fix.** Refuse when no user package is to be closed, saying the package is loaded only as another's dependency.
  - **Resolution: done**.
    - **Test:** `test_close_package.py::test_a_package_that_isnt_a_user_package_is_refused` (no package named, and by
      name), failing before the fix; the facts check above opens the used package's graph from its instance and calls
      `close_package()`, which on the old code claimed the close.
    - **Cause:** with nothing to close, the outcome lines were printed unchecked.
    - **Fix:** refused, before the in-use refusal: "<pkg> isn't one of the open user packages, so nothing was closed.
      Designer has it loaded only as another package's dependency."
    - **Also covered:** `save_package` can reach such a package through the editor too; left as it is, as before the
      branch (what saving a dependency-only package does is unmeasured).

- [x] **TST-1335 · GUIDE says to `close_package` each earlier build, but builds sharing a graph name can't be named** · `mcp_server/GUIDE.md:235-236` · confirmed · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** "To close earlier builds of a generated graph, `close_package` each one". Builds of one generated graph
    share its identifier; `find_graph` refuses an ambiguous name unless one of them is in the editor
    (`designer_helpers/core.py:191-197`), and `close_package` takes no UID.
  - **Scenario.** An agent rebuilds `scratch` twice without closing; `close_package('scratch')` is refused as
    ambiguous, its advice "close the others" can't be followed, and only raw code gets out.
  - **Fix.** Say to close a build before building it again under the same name; builds already sharing a name need a
    script.
  - **Resolution: done**.
    - **Fix:** GUIDE says to close a build before building the graph again under the same name, as builds sharing a
      name can't be told apart by name; builds already sharing one need a script.
  - Questioned by TST-1341 (2026-12-11)

- [x] **TST-1336 · The live check of the editor's graph closes whatever the editor shows, the user's Designer included** · `tests/test_all_tools/save/checks.py:176-178` · confirmed · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** `await c('open_graph', {'graph': name})` is unread, then `close_package({})` closes the editor's
    package; the check doesn't skip in a Designer the user opened.
  - **Scenario.** `open_graph` fails in the user's Designer; the check closes the user's package, dropping its unsaved
    changes, against README's "It doesn't touch your packages".
  - **Fix.** Close only when the editor shows the scratch graph (`graph_in_editor`); otherwise fail the check and
    return.
  - **Resolution: done**.
    - **Test:** a scratch edit made `open_graph` open the self-test graph instead (reverted): the old check closed
      `mcp_selftest`'s package; the guarded one failed with "not closed" and closed nothing.
    - **Fix:** the close runs only once `graph_in_editor` shows the scratch graph; otherwise the check fails and
      returns. The new facts check has the same guard.

## Low

- [x] **HLP-393 · A file path not open is refused as a graph not found** · `mcp_server/designer_helpers/save_export.py:25-45` · confirmed · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** `_package_of` falls back to `find_graph(path)`, so a `.sbs` path no open package has gets "Graph
    '/p/x.sbs' not found in open user packages." (also `save_package`'s).
  - **Scenario.** An agent closes a file it already closed and reads that a graph by that name is missing.
  - **Fix.** For a `.sbs` identifier no package's file matches, say no open package has that file.
  - **Resolution: done**.
    - **Test:** `test_close_package.py::test_what_isnt_open_is_refused[a file]` and
      `test_a_file_not_open_isnt_saved_either`, failing first with "Graph '/p/gone.sbs' not found".
    - **Fix:** `_package_of` says "No open user package has the file X." for a `.sbs` path no open package has.
    - **Also covered:** both callers, `save_package` and `close_package`.

- [x] **TST-1337 · The library refusal's live check closes the editor's package when no library package is loaded** · `tests/test_all_tools/save/checks.py:295-297` · confirmed · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** `library = loaded[0] if loaded else ''` passes `''`, which takes the editor's graph: `TEST_GRAPH`'s
    package, reopened by the check before it.
  - **Scenario.** `libs` finds no library package; the check closes the self-test's package before failing.
  - **Fix.** Fail the check and return when no library package is loaded, before the call.
  - **Resolution: done**.
    - **Test:** `libs` patched to return nothing, the self-test graph in the editor (reverted): the old check closed it;
      the guarded one failed and closed nothing.
    - **Fix:** with no library package loaded, the check fails and returns before the call.

- [x] **TST-1338 · The `save` category's line in `categories.py` is stale** · `tests/test_all_tools/categories.py:87` · confirmed · found 2026-12-11 by two reviewers (Sonnet)
  - **Defect.** "`2 s: save_package, snapshots of a saved package, copied bitmaps`": the category now also creates,
    closes and undoes packages; the list is in the pool's order, slowest first, measured.
  - **Scenario.** The pool starts the category in the wrong place.
  - **Fix.** Measure it in a scratch run and update the line.
  - **Resolution: done**.
    - **Fix:** the `save` category measured 34.6 s and 35.7 s in two scratch runs; its line gives that and what it
      covers, placed after `render` (35 s).
  - Note (2026-12-11): after the second review's fixes, a timed run in a fresh Designer took 19.3 s (30 checks); the
    line says 19 s, after `graph_edit_wire`. The 35 s came from a Designer reused for many runs.

- [x] **TST-1339 · README's `safeguards` row promises unsaved changes are never unloaded** · `README.md:307` · confirmed · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** "unsaved changes never unloaded" is about `set_link_display`'s reload; beside `close_package`, which
    drops unsaved changes by design, it reads as a general promise.
  - **Scenario.** A reader expects `close_package` to refuse unsaved changes.
  - **Fix.** Name the reload it is about.
  - **Resolution: done**.
    - **Fix:** README's `safeguards` row names `set_link_display`'s reload as what never unloads unsaved changes.
  - Questioned by TST-1345 (2026-12-11)

- [x] **TST-1340 · A check's docstring rests the copies' unit-only coverage on a measurement no test holds** · `tests/test_all_tools/save/checks.py:148-150` · confirmed · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** "A second loadUserPackage of the file opened no second copy (measured 2026-12-11)": no check holds it.
  - **Scenario.** A later Designer opens a second copy; the sentence stays, and nothing says the copies can be checked
    live.
  - **Fix.** Hold it in that check (load the file again, count its copies), or drop the figure.
  - **Resolution: done**.
    - **Fix:** the figure dropped; the docstring says copies of one file are covered by the unit tests.

- [x] **HLP-394 · The in-use refusal and the docstring claim more than any check holds** · `mcp_server/designer_helpers/save_export.py:97-99`, `:115-116` · confirmed · follows HLP-391, generation 2 · found 2026-12-11 by two reviewers (Sonnet)
  - **Defect.** "its unsaved edits kept and computing there, out of every tool's reach" (the helper's docstring),
    "Closed, it would stay loaded as their dependency, out of every tool's reach" (the refusal, `output.py`'s
    docstring), "its unsaved edits kept" (ROADMAP item 15). The facts check unloads an unmodified package, so no check
    holds the edits kept; the editor's graph, with no graph named, still reaches such a package (HLP-392's case); and
    the check's `LOADED=True` has no control, holding as well if `getPackages()` never dropped a package.
  - **Scenario.** A later Designer drops a package's edits when it unloads; the texts stay, and the self-test passes.
  - **Fix.** Narrow the texts to what the check holds: it stays loaded as that package's dependency, which no graph
    name reaches. Give the facts check its control: it closes the host itself, the editor back on the self-test
    graph first, and the dependency then leaves `getPackages()`.
  - **Resolution: done**.
    - **Test:** `test_close_package.py::test_a_package_another_uses_is_refused_naming_it` (6 cases) expects the narrowed
      message, failing first; the facts check's new control ("leaves getPackages() once the package using it is
      closed") failed with a scratch edit skipping the host's close (LOADED still True), and passes reverted.
    - **Cause:** the texts said more than the checks held, and `LOADED=True` had no control.
    - **Fix:** the refusal, the docstrings, ROADMAP item 15 and the test's comment say the package would "stay loaded as
      their dependency, which no graph name reaches"; the facts check checks that through `describe_graph`, then,
      with the editor back on the self-test graph, closes the host itself, and the package leaves `getPackages()`.
      GUIDE's fact says the same.
    - **Also covered:** no "every tool's reach" or "edits kept" left in `mcp_server`, `tests`, README or ROADMAP.
  - Questioned by HLP-395 (2026-12-11)

- [x] **TST-1341 · GUIDE says builds sharing a name need a script; a saved one closes by its path, the editor's by name** · `mcp_server/GUIDE.md:238-241` · confirmed · follows TST-1335, generation 2 · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** "Builds already sharing a name need a script": `close_package` takes a file path, the ambiguity error
    lists each package's file, and `find_graph` takes the editor's graph of a shared name.
  - **Scenario.** An agent with two saved builds of one name writes raw code, which item 15 set out to avoid.
  - **Fix.** "Builds already sharing a name: close a saved one by its file path, the one in the editor by name; any
    other needs a script."
  - **Resolution: done**.
    - **Fix:** GUIDE: builds already sharing a name close by file path if saved, by name if in the editor; any other
      needs a script.
  - Questioned by TST-1344 (2026-12-11)

- [x] **TST-1342 · GUIDE's "a never-saved package closed while in use" reads as the tool's behaviour** · `mcp_server/GUIDE.md:229-230` · confirmed · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** With "so `close_package` refuses to close one" removed, "closed" reads as what `close_package` does,
    which now refuses it; the next bullet says "unloaded" for the same API action.
  - **Scenario.** A reader takes the tool to leave a never-saved package as a dependency.
  - **Fix.** Say "unloaded (`unloadUserPackage`, as a script does)".
  - **Resolution: done**.
    - **Fix:** GUIDE: "a never-saved package unloaded while in use (`unloadUserPackage`, as a script does)".

- [x] **TST-1343 · No live check covers a never-saved package in use** · `tests/test_all_tools/save/checks.py:210-233`, `tests/test_all_tools/save/in_use.py:9-37` · confirmed · follows HLP-391, generation 2 · found 2026-12-11 by a reviewer (Sonnet)
  - **Defect.** `used_by_another` builds only saved packages; the never-saved case is unit-tested on fakes, while
    whether `_uses` matches a real never-saved package (`getDependencies()`, `getPackage()`, `getUID()`) is
    Designer's to show. The check before the first review's fixes ran it live.
  - **Scenario.** A change to `_uses` or `_same_package` misses a never-saved package in use, which is the user's main
    case (scratch builds); its host then keeps a file-less dependency, and its next save would wait on Designer's
    "Save Dependency" dialog.
  - **Fix.** A never-saved variant (`used_by_another` taking `saved`): refused, naming the never-saved user, then the
    host closed and the package closed.
  - **Resolution: done**.
    - **Test:** `check_close_package_refuses_a_package_in_use` runs a saved and a never-saved case
      (`used_by_another(..., saved=False)` builds two never-saved packages). A scratch edit making `_uses` miss a
      never-saved package let its close through and failed the case's three checks; reverted, all six pass. The
      refusal names "a never-saved package holding 'mcp_selftest_close_host_never_saved' (UID ...)"; with the host
      closed, the package closes, "dropping all of it, as it had no file".

- [x] **HLP-395 · "Which no graph name reaches" is false while the dependency's graph is in the editor** · `mcp_server/designer_helpers/save_export.py:98`, `:115-116` · confirmed · follows HLP-394, generation 3 · found 2026-12-11 by two reviewers (Opus)
  - **Defect.** `find_graph` returns the editor's graph by its name when no user package holds that name
    (`designer_helpers/core.py:180-182`); the branch's own `test_a_package_that_isnt_a_user_package_is_refused[by its
    name]` shows the name reaching such a package. The clause is in the refusal, the docstrings, GUIDE.md:235, ROADMAP
    item 15, the unit test's `IN_USE` and comment, and `save/checks.py`'s docstrings and a check's name.
  - **Scenario.** The user opens the dependency's graph from the host's instance; `describe_graph` by its name
    reaches it, against the refusal's words.
  - **Fix.** Make the claim smaller: drop the clause (it stays loaded as their dependency, outside the user packages);
    the check's name says the name doesn't find it while its graph isn't in the editor.
  - **Resolution: done**.
    - **Test:** `test_close_package.py::test_a_package_another_uses_is_refused_naming_it` (6 cases) expects the narrowed
      message, failing first.
    - **Fix:** the refusal says "Closed, it would stay loaded as their dependency, outside the user packages."; the
      clause is gone from the docstrings, GUIDE, ROADMAP item 15, the unit test and `save/checks.py`'s docstrings; the
      facts check's check says the package "isn't found by its graph's name, while that graph isn't in the editor".
    - **Also covered:** no "no graph name" or "graph name reaches" left in `mcp_server`, `tests`, README or ROADMAP.

- [x] **SRV-360 · `close_package`'s `idempotent=True` doesn't hold for builds sharing a name** · `mcp_server/server_tools/output.py:62` · confirmed · found 2026-12-11 by a reviewer (Opus)
  - **Defect.** Two open packages with a graph `scratch`, one in the editor: `close_package('scratch')` closes that one;
    the same call again finds one match and closes the other. `_tool()`'s docstring: a second call with the same
    arguments leaves the user's work as the first did. The plan's reason ("a second call finds nothing to close")
    misses this.
  - **Scenario.** A client retrying on the hint closes a second package.
  - **Fix.** `idempotent=False`, and its `HINTS` row (`tests/unit/test_server.py`).
  - **Resolution: done**.
    - **Test:** the `HINTS` row `(False, True, False, False)`, with its reason, failed
      `test_every_tool_declares_its_four_hints` first.
    - **Fix:** `idempotent=False`, the reason in a comment above the registration.

- [x] **TST-1344 · GUIDE's script fallback unloads every user package holding the name** · `mcp_server/GUIDE.md:241-242` · confirmed · follows TST-1341, generation 3 · found 2026-12-11 by a reviewer (Opus)
  - **Defect.** "any other needs a script that unloads every user package containing its identifier": that also
    unloads a build another package uses, which `close_package` refuses, and any other package holding a graph of that
    name.
  - **Scenario.** An agent's script unloads the user's own package of that name, or leaves a build half closed.
  - **Fix.** Make it smaller: a script that unloads those builds' packages.
  - **Resolution: done**.
    - **Fix:** GUIDE: "any other needs a script that unloads those builds' packages".

- [x] **TST-1345 · `safeguards/checks.py`'s docstring promises no unload of unsaved changes** · `tests/test_all_tools/safeguards/checks.py:1` · confirmed · follows TST-1339, generation 2 · found 2026-12-11 by a reviewer (Opus)
  - **Defect.** "no unload of unsaved changes" is about `set_link_display`'s reload, the wording TST-1339 fixed in
    README; beside `close_package` it reads as a general promise.
  - **Scenario.** A reader expects no tool to unload unsaved changes.
  - **Fix.** Name `set_link_display`'s reload.
  - **Resolution: done**.
    - **Fix:** the docstring says "no unload of unsaved changes by set_link_display's reload".

- [x] **TST-1346 · The facts check's "compute as before" reads an output computed before the unload** · `tests/test_all_tools/save/checks.py:334-339` · measured · follows HLP-391, generation 2 · found 2026-12-11 by a reviewer (Opus)
  - **Defect.** The check compares `node_stats` of the instance before and after the unload; a plain second read is
    the same output, computed or not, and the dependency's fixed size lets no size edit force a compute.
  - **Scenario.** A Designer where the instance can't compute after the unload passes the check, and GUIDE's sentence
    stays. The runner's probe (review log) showed it does compute, when forced.
  - **Fix.** Make the dependency's graph size overridable, change the host's size after the unload, and check the
    instance's new size and unchanged means.
  - **Resolution: done**.
    - **Test:** the check as it was passed on a plain re-read; with the new step, a scratch edit skipping the host's
      size change (reverted) failed it, the instance still 16 px.
    - **Fix:** `used_by_another` makes the dependency's size follow its parent's before it is saved and used; after
      the unload the facts check sets the host to 32 px and checks the instance at 16x16 before and 32x32 after, its
      means unchanged. GUIDE says the nodes using it "compute again as before".
