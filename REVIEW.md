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

**Last used:** PLG-45, SRV-456, HLP-449, INS-94, TST-1464, AGT-158.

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
| Low-medium | 0 | 1 |
| Low | 0 | 16 |
| **Total** | **0** | **17** |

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
| 2026-12-24, step 1 (a graph found by its address) | Opus (developer) | 1 | 0 | 0 | 140,311 | 50 min |
| 2026-12-24, step 2 (the saved copies) | Opus (developer) | 1 | 0 | 0 | 117,113 | 49 min |
| 2026-12-24, step 3 (function graphs by address) | Opus (developer) | 1 | 0 | 0 | 270,977 | 57 min |
| 2026-12-24, step 3.6 (a function's node list) | Opus (developer) | 1 | 0 | 0 | 60,311 | 10 min |
| 2026-12-24, the first review (the whole branch) | Opus | 2 | 9 [1 Low-medium, 8 Low] | 9 [1 Low-medium, 8 Low] | 557,581 | 7 min |
| 2026-12-24, the first review's fixes | Opus (developer) | 1 | 0 | 0 | 356,424 | 50 min |
| 2026-12-24, the second review (the first one's fixes) | Opus | 1 | 4 [4 Low] | 4 [4 Low] | 244,371 | 5 min |
| 2026-12-24, the second review's fixes | Opus (developer) | 1 | 0 | 0 | 263,868 | 27 min |
| 2026-12-24, the third review (the whole branch again) | Opus | 2 | 4 [4 Low] | 4 [4 Low] | 613,596 | 7 min |
| 2026-12-25, the third review's fixes | Opus (developer) | 1 | 0 | 0 | 293,944 | 47 min |
| **Total** | | **12** | **17 [1 Low-medium, 16 Low]** | **17 [1 Low-medium, 16 Low]** | **2,918,496** | **309 min** |

## Review log

- **2026-12-24, the first review of `graph-addresses`: the whole branch,** the tools that take a graph or a function graph
  by its address.
  - **Scope:** `git diff d2f4c61 HEAD`, without PLAN.md and REVIEW.md, at the commit "A function's node list tells two
    function graphs of one name apart".
  - **How:** two Opus reviewers: compositing graphs and the saved copies; function graphs, what results call them, and the
    docs. The lead settled every suspicion by reading. The time that the extra walks of SRV-451 and HLP-446 take wasn't
    measured: the code shows the walks, and each fix is small.
  - **Resolutions assessed:** SRV-34, SRV-39, SRV-440, HLP-67, HLP-371, HLP-372, HLP-428, HLP-429, HLP-433 and HLP-434 hold.
    HLP-433's test no longer covers one of its cases (TST-1462). TST-1452's sentence was replaced, and the new one is
    questioned by TST-1460.
  - **Findings added:** HLP-444 (Low-medium); HLP-445, HLP-446, SRV-451, SRV-452, SRV-453, TST-1460, TST-1461 and
    TST-1462 (Low). SRV-451 and TST-1460 were each found by both reviewers.
  - **Suggested order:** HLP-444 with HLP-445, SRV-451 with HLP-446, then the rest.
  - **Longest chain still growing:** TST-1460, generation 3.
  - **Not worth a fix:** if two open packages have a graph at one address and the user changes tab between
    `set_link_display`'s first two calls, its snapshot is of the other package (the edit still reaches the right file). So
    may `snapshot_graph`'s copy and `fit_to_reference`'s batches, as on main. Of three graphs, two at one address, the
    refusal's advice leads to a second refusal, whose advice is right.
  - **Unspecified:** `list_snapshots` given an address lists the snapshots of every graph of that name.
  - **Checked and found fine:** `set_link_display` can't write another graph's links or another package's file; an address
    can't reach, rename, create or delete another function graph than the one it names; a function graph that calls
    itself is refused in every form of its name, whole or by `changes`; `diff_graph` with a moved graph, one added since
    the save, several candidates, older notes and a Save As; the three written forms of an address; the reopening of a
    graph or function graph after the reload.
- **2026-12-24, the second review of `graph-addresses`: the first one's fixes.**
  - **Scope:** `git diff 32eef55d 7f46c30d`, without PLAN.md.
  - **How:** one Opus reviewer. The lead settled every suspicion by reading.
  - **Resolutions assessed:** HLP-444, HLP-445, HLP-446, SRV-451, SRV-452, SRV-453, TST-1460, TST-1461 and TST-1462 do what
    they say. HLP-444, HLP-446 and SRV-451 left out a place each: SRV-454, HLP-447 and SRV-455.
  - **Findings added:** HLP-447, HLP-448, SRV-454 and SRV-455, all Low.
  - **Longest chain still growing:** three at generation 2.
  - **Not worth a fix:** a library graph at the address of a user's graph reads as that address, which reaches the user's.
    `view3d._apply_outputs` names its graph once per material.
  - **Checked and found fine:** which of `diff_graph`'s two sentences each case gets; `designer_status`'s listing with no
    package, no graph, a node's own function, a dependency's graph and one file open twice; the three `OPEN` lines; no walk
    per node or per op; the older tests lost nothing.
- **2026-12-24, the third review of `graph-addresses`: the whole branch again.**
  - **Scope:** `git diff d2f4c61 c2c1ef9c`, without PLAN.md and REVIEW.md.
  - **How:** two Opus reviewers, one on the code and docs, one on the tests. The lead settled every suspicion by reading.
  - **Resolutions assessed:** HLP-444 to HLP-448, SRV-451 to SRV-455, TST-1460 and TST-1461 do what they say. SRV-455's rule
    wasn't carried to the helpers: HLP-449.
  - **Findings added:** HLP-449, SRV-456, TST-1463 and TST-1464, all Low. The reviews look converged.
  - **Longest chain still growing:** SRV-451, SRV-455, HLP-449, generation 3. Its fix deletes a rule.
  - **Not worth a fix:** `editor._say_fx_maps_not_opened` names its graph once per FX-Map node of one call, as
    `view3d._apply_outputs` does per material. `diff_graph` heads a root function graph's lines with its bare name while a
    call to it reads as its address: a tool given the name refuses with both addresses.
  - **To mend with the fixes, no findings:** the docstrings of `_lost_calls`, `_graph_or_file`, `address_in_editor` and
    `lookup/addresses.py`; that check's order of closing its two packages; a comment in `test_same_identifier.py`.
  - **Checked and found fine:** `set_link_display`'s safeguard and the one against a function graph that calls itself, with an
    address in every form; what the tools hand on to other calls; the shared descriptions, GUIDE.md and README.md; the
    shared fakes, which let no test pass by default; the refusals the older tests lost, each replaced by the behaviour
    that took its place; the live checks' clean-up and independence.
  - **Seen by the developer while fixing, not worth a fix:** "the graph in the editor is X, not X" can name a user's graph and
    a library graph at one address alike, if Designer ever opens another graph than the one asked. `designer_status` counts
    the library graphs loaded, which the helpers don't, so a user's `mats/clouds` can be an address there and a name
    elsewhere: both reach it.

---

## High

## Medium-high

## Medium

## Low-medium

- [x] **HLP-444 · `describe_graph` calls an instanced graph by a name that can reach another graph** · `mcp_server/designer_helpers/core.py:467-484` · confirmed · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** `_namesakes` holds only the names that the described graph's own nodes instance twice, in different folders.
    So where only one of two graphs of one name is instanced, its line has the bare name. Where both are, the one at the
    package's root is printed as `instance:wall`, its path without `pkg:///`, which the tools read as an identifier. Step 1.4
    says that `describe_graph` gives the address where another open graph has the name. The lines of function graphs
    (`_function_lines`) print the root one the same way.
  - **Scenario.** `wall` and `v2/wall` are open, G instances `wall`, and `v2/wall` is in the editor. The agent reads
    `instance:wall` and passes `wall` to `apply_edits`, which edits `v2/wall`.
  - **Fix.** Gather once per call the names that several graphs have, open or instanced, and print the whole address for
    those. Look at the other callers of `node_kind` too (`editor.py:310`, `describe.py:535, 564`).
  - **Resolution: done**.
    - **Test:** `test_describe_parts.py`, `test_describe_summary.py` and `test_same_identifier.py` failed with `instance:wall` for
      `instance:pkg:///v2/wall`. Live, `lookup/addresses.py`: with one of the graphs instanced and the root one in the editor, the
      name printed reached the root one. Now each printed address reaches its graph.
    - **Cause:** shared names were looked for only among the graph's own instances, and the root one lost its `pkg:///`.
    - **Fix:** `_shared_names` (`core.py`) reads the names that several open or instanced graphs have in one walk, and `_graph_name`
      takes them. `_namesakes` and `_resource_name` are gone.
    - **Also covered:** the summary, the single-node lines, `open_graph`'s focused node, function node lines, and "node not found in
      graph". Left as on `main`, for a walk per node: `apply_edits`' `added` and `deleted` lines, which give the node's id.
      Library graphs of one name at one address, mostly versions of a node, keep the name.
  - Questioned by SRV-454 (2026-12-24)

## Low

- [x] **HLP-445 · The header of a function's description still says `instance:shade` for either of two** · `mcp_server/designer_helpers/describe_functions.py:355-360` · confirmed · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** `_contents` calls `node_kind` without the namesakes that the node lines below it get.
  - **Scenario.** A function's result is the call `shade(x)` itself, of `pkg:///fold/shade`. The header says
    `output node 5 instance:shade`, and the node line `instance:fold/shade`. No test has a call as the output node.
  - **Fix.** Give `_contents` the same names, computed once per call.
  - **Resolution: done**.
    - **Test:** a unit case and a live one (`functions/same_identifier.py`) with a call as the output node: the header said
      `instance:shade`.
    - **Cause:** `_contents` didn't get the shared names.
    - **Fix:** it reads them with `_shared_functions` (`function_nodes.py`), as the node lines do.
- [x] **HLP-446 · Two readers walk whole packages once per item** · `mcp_server/designer_helpers/functions.py:397`, `describe_functions.py:261, 371` · confirmed · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** `_callers` names every compositing graph of the package with `_graph_name`, which walks all open packages,
    whether the graph calls the function or not. `_function_lines` walks the package for each function inside an FX-Map,
    also for one that calls nothing.
  - **Scenario.** `set_function(function=)` or `set_fx_map` in a project with many graphs holds Designer's main thread
    longer. No result is wrong.
  - **Fix.** Name the graph once a caller is found. Look for namesakes only when a node is an instance.
  - **Resolution: done**.
    - **Test:** `test_same_identifier.py` counts the walks: one for a function with no call, now none. The half on `_callers` was not
      seen failing by itself.
    - **Cause:** `_callers` named each graph before it looked at its nodes, and `_function_lines` always walked.
    - **Fix:** a graph is named once a caller is found, and the shared names are read only when a node is a call.
  - Questioned by HLP-447 (2026-12-24)
- [x] **SRV-451 · `designer_status` walks the packages again for each graph, and misses the namesake of an open graph outside them** · `mcp_server/server_tools/lifecycle.py:199-219` · confirmed · found 2026-12-24 by two reviewers (Opus)
  - **Defect.** `named` lists the package's resources again for each function graph, and reads every graph's name for each
    graph. It tests `count(name) > 1`, which assumes that the graph itself is in the list: one opened from an instance can
    belong to a package loaded only as a dependency. The line of an open function graph also ends with "The tools take no
    graph of that kind", though `function=` now takes the address it gives.
  - **Scenario.** The editor shows `mats/wall` of such a package while a user package holds another `wall`. The status says
    `wall`, which reaches the other one. With many graphs or library packages, the listing takes longer.
  - **Fix.** Count the names once, before the loop, and ask whether another graph has the name. Say what the tools take.
  - **Resolution: done**.
    - **Test:** the new `test_status_listing.py` runs the listing on a faked `sd`: it failed on the dependency's graph, on the closing
      sentence and on the reads (21 for 3). Live: a dependency's graph opened from its instance (`lookup`), and the sentence
      (`bridge`).
    - **Cause:** each graph read every name again, and the count assumed that the graph was in the list.
    - **Fix:** the names are read once, the package of the graph in the editor included. The sentence says that `graph` takes no
      function graph and `function` takes this one.
  - Questioned by SRV-455 (2026-12-24)
- [x] **SRV-452 · `diff_graph` against `'latest'` doesn't say that the snapshot was taken for another graph** · `mcp_server/server_tools/snapshots.py:244-247` · confirmed · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** With no snapshot noted for this address, `_newest` takes the newest of that name, also one noted for
    another graph. The description of `against` says "the graph's newest snapshot".
  - **Scenario.** The agent edits `v2/wall`, takes a snapshot of `pkg:///wall`, and compares `v2/wall` with `'latest'`. It
    reads `No differences.`, though no snapshot was ever taken for `v2/wall`.
  - **Fix.** Say in the result for which graph the snapshot was taken, when its note names another one.
  - **Resolution: done**.
    - **Test:** `test_snapshots.py`: the sentence was missing for `'latest'`, a label and a path. It also covers older notes and a moved
      graph. No live check.
    - **Cause:** the result never read the snapshot's note.
    - **Fix:** the result adds "That snapshot was taken for the graph X, not for this one." The descriptions of `against`, and of
      `list_snapshots`' `graph`, say what they do.
- [x] **SRV-453 · `set_link_display` doesn't say that its reload closed a node's own function** · `mcp_server/designer_helpers/files.py:72-79`, `mcp_server/server_tools/layout.py:134-142` · confirmed · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** A node's own function has no address, so the server gets the same empty lines as when the editor showed
    nothing of the package. Only the tool's docstring says that such a function isn't reopened.
  - **Scenario.** The user has a Pixel Processor's function open, and an agent runs `set_link_display` on that package. The
    view is gone, and the result says nothing of it.
  - **Fix.** Tell that case apart and add one sentence to the result.
  - **Resolution: done**.
    - **Test:** measured first: with a Pixel Processor's function or an FX-Map's graph in the editor, the reload leaves no graph there.
      Unit cases and a live check in `link_display`: the result said nothing.
    - **Cause:** such a graph has a package and no address, and only the address was printed.
    - **Fix:** `package_file_of` prints `OPEN_OWN`, and the result says that the reload closed it and that no tool opens it again.
- [x] **TST-1460 · GUIDE.md says that the address picks one graph of two, which is false across packages** · `mcp_server/GUIDE.md:108-109` · confirmed · follows TST-1452, generation 3 · found 2026-12-24 by two reviewers (Opus)
  - **Defect.** "The address, `pkg:///<folders>/<name>`, picks one." Every new graph is `pkg:///New_Graph`, so two open
    packages can each have a graph at one address. `find_graph` then takes the one in the editor, else refuses.
  - **Scenario.** Two agents each work in their own package on `New_Graph`. One passes the address, trusting the sentence, and
    edits the other agent's graph, the one in the editor.
  - **Fix.** The claim made smaller: the address picks one of two in one package.
  - **Resolution: done**.
    - **Test:** `test_a_name_or_an_address_several_graphs_have_is_refused...` holds the fact; the budget test holds the core's size.
    - **Cause:** the sentence promised more than `find_graph` does.
    - **Fix:** the address "picks one within a package".
- [x] **TST-1461 · README.md doesn't say that the tools take a graph's address** · `README.md` · confirmed · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** Step 1.5 says that README.md says it once. Its changes are rows of the self-test table and
    `SD_SNAPSHOT_DIR`.
  - **Scenario.** A person with two graphs of one name doesn't learn that they can name one by its address.
  - **Fix.** One sentence, where README.md presents the tools.
  - **Resolution: done**.
    - **Test:** none: one sentence for people.
    - **Cause:** step 1.5's README part was left out.
    - **Fix:** one sentence below the Tools table.
- [x] **TST-1462 · No test holds that a refusal leaves out "or close the others" for one package open twice** · `tests/unit/test_same_graph.py:103` · confirmed · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** In `find_graph`, `' or close the others' if len(set(packages)) == len(matches) else ''` now matters only for
    graphs at one address in packages of one file. No case covers it any more, and the comment there describes one that
    now gets other advice (HLP-433).
  - **Scenario.** The condition could be dropped and every test would pass. Closing the others would then close both.
  - **Fix.** A case with two graphs at one address in packages of one name, and the comment put right.
  - **Resolution: done**.
    - **Test:** a case with one file open twice, seen failing with the condition removed ("or close the others").
    - **Cause:** the case that held it now gets the advice to pass an address.
    - **Fix:** the case, and the comments in the test and in `core.py`.
- [x] **HLP-447 · Naming the callers of a function still walks every open package once per caller** · `mcp_server/designer_helpers/functions.py:408`, `graph_inputs.py:564`, `save_export.py:103` · confirmed · follows HLP-446, generation 2 · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** `_callers` calls `_graph_name` without `shared` for each graph that calls the function. `_name_at` does the same
    for each graph parameter's caller and each lost call.
  - **Scenario.** 100 graphs call `helper`, and `set_function(function='helper')` makes 100 walks. One walk takes about 30 ms
    with 300 graphs open (measured for the first review's fixes).
  - **Fix.** Read `_shared_names` once, at the first caller, and pass it on.
  - **Resolution: done**.
    - **Test:** three unit tests with two calling graphs, then none, expect one walk, then none. Before the fix all three counted
      two.
    - **Cause:** the shared names were read for each graph named.
    - **Fix:** `_callers` reads them once, at the first caller. `_names_at(pkg, addresses)`, for `_name_at`, names all the addresses
      in one walk, and makes none when there are none.
- [x] **HLP-448 · A message gives a function graph's address when only a compositing graph has its name** · `mcp_server/designer_helpers/core.py:169` · confirmed · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** `_shown_as` starts from `_graph_name(g)`, which compares a function graph with every open compositing graph.
  - **Scenario.** The graph `wood` and the function graph `lib/wood` are open. `open_graph(function='wood')` says `opened
    function graph pkg:///lib/wood`, where `describe_graph` and `designer_status` say `wood`. The address works.
  - **Fix.** Call `_graph_name` only for a compositing graph. The line below it already compares function graphs.
  - **Resolution: done**.
    - **Test:** `test_a_function_graph_is_told_by_its_address_while_another_of_its_package_has_its_name` and a live check in
      `functions/same_identifier.py` got the address.
    - **Cause:** `_graph_name` compares with compositing graphs, which a function graph isn't one of.
    - **Fix:** `_shown_as` calls it only for a compositing graph.
- [x] **SRV-454 · `diff_graph` names an instance of the root graph by a name that can reach another graph** · `mcp_server/server_tools/snapshots.py:527` · confirmed · follows HLP-444, generation 2 · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** `kind = 'instance:' + re.sub(r'^pkg:///|\?.*$', '', path)` takes `pkg:///` off, so the root `wall` reads as an
    identifier.
  - **Scenario.** `v2/wall` is in the editor and G got an instance of the root `wall`. `diff_graph` says `+ node 5
    instance:wall`. The agent passes `wall` to `apply_edits`, which edits `v2/wall`.
  - **Fix.** Keep the whole address when several graphs of the file have the identifier. Every other line stays as it is.
  - **Resolution: done**.
    - **Test:** unit cases for a graph's instance and a function's call, and for a namesake that only one of the two files has. Live,
      `link_display/same_name.py` and `functions/same_identifier.py`. All read `instance:wall`.
    - **Cause:** `pkg:///` was always taken off.
    - **Fix:** `instanced` (`function_diff.py`) keeps the address for a name that several graphs of either file have, for a graph's
      nodes and a function's calls alike. So a namesake in one file alone changes no node.
    - **Also covered:** not covered, as on `main`: an instance of another package's graph whose name an open graph has. The file doesn't
      hold that graph; `describe_graph` gives its address.
- [x] **SRV-455 · `designer_status` gives an address to library graphs that it doesn't tell apart** · `mcp_server/server_tools/lifecycle.py:200-214` · confirmed · follows SRV-451, generation 2 · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** `place` holds the package's file besides the address, so two graphs at one address in two packages count as
    apart, and both are listed by that same address.
  - **Scenario.** Two library packages each hold `perlin_noise` at their root. The status lists `pkg:///perlin_noise` twice, for
    `perlin_noise` on `main`. No tool takes that address.
  - **Fix.** Count the addresses alone: where they are the same, the name does as well as the address.
  - **Resolution: done**.
    - **Test:** `test_graphs_at_one_address_keep_their_name`, and a live check in `lookup` with two unsaved packages and two library
      packages. All listed `pkg:///...` twice.
    - **Cause:** the package's file was part of what tells two graphs apart.
    - **Fix:** the listing counts addresses alone, a function graph's within its package.
  - Questioned by HLP-449 (2026-12-24)
- [x] **HLP-449 · `designer_status` and the other tools name one graph differently when two packages have it at one address** · `mcp_server/designer_helpers/core.py:205-220` · confirmed · follows SRV-455, generation 3 · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** `_told_apart` calls two graphs of the user's at one address apart, so `_graph_name` gives an address that tells
    nothing apart. The status counts addresses alone.
  - **Scenario.** Two unsaved packages each hold `New_Graph`. `describe_graph` and the screenshot's line on the editor say
    `pkg:///New_Graph`; `designer_status` says `New_Graph`. Either name reaches the same graph.
  - **Fix.** Delete `_told_apart`, and count distinct addresses in `_shared_names`. The library's special case goes with it.
  - **Resolution: done**.
    - **Test:** `test_graphs_at_one_address_in_two_packages_go_by_their_name`, and a live check in `lookup` that `create_graph` names the
      second of two unsaved packages' graphs as `designer_status` lists it. Both gave `pkg:///...` before.
    - **Cause:** `_told_apart` took two graphs in two packages for different ones even at one address, unless both were the library's.
    - **Fix:** `_told_apart` is gone. `_shared_names` counts distinct addresses, in one walk. `describe_graph`'s docstring says so.
- [x] **SRV-456 · A dict with two known keys is typed by `str`** · `mcp_server/server_tools/snapshots.py:484, 511` · confirmed · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** `_shared_names` returns `dict[str, set[str]]` whose keys are always `graph` and `function`, and `_graph_model`
    takes it as a `Mapping[str, Container[str]]`. `.claude/rules/python.md` asks for a type of the known keys.
  - **Scenario.** A mistyped key passes mypy and fails in a diff.
  - **Fix.** A small `NamedTuple` with an empty default for each, which also removes the `None` and its `or`.
  - **Resolution: done**.
    - **Test:** none new, as no behaviour changed: the diff and `.sbs` model tests and mypy pass.
    - **Cause:** a dict typed by `str` held two fixed keys.
    - **Fix:** `_SharedNames`, a `NamedTuple` with `graphs` and `functions`, empty by default.
- [x] **TST-1463 · That no identifier holds a `/` isn't measured for function graphs** · `tests/test_all_tools/lookup/addresses.py:33-41` · confirmed · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** The "designer facts" check makes a compositing graph and a folder. `_function_named` relies on the same fact for
    function graphs, through `_is_named`.
  - **Scenario.** If Designer kept the `/`, a function graph `a/b` in the folder `lib` would be read as the address `pkg:///a/b`
    and refused as missing.
  - **Fix.** Add `SDSBSFunctionGraph` to the check. If Designer keeps the `/` there, that is a defect of `_function_named`.
  - **Resolution: done**.
    - **Test:** the widened check passed at once: Designer makes the `/` of a function graph's identifier a `_` too, so
      `_function_named` has no defect.
    - **Cause:** the check was written for compositing graphs and folders.
    - **Fix:** `SDSBSFunctionGraph` is in the check, and in `_is_named`'s docstring.
- [x] **TST-1464 · A test helper takes `object` where it is only given graphs** · `tests/unit/test_describe_parts.py:71` · confirmed · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** `def instances(*graphs: object)`: its four calls pass the fakes' `Graph`.
  - **Scenario.** A call with something else passes mypy.
  - **Fix.** `*graphs: Graph`.
  - **Resolution: done**.
    - **Test:** mypy passes.
    - **Cause:** the helper was typed wider than its calls.
    - **Fix:** `*graphs: Graph`.
