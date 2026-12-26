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

**Last used:** PLG-46, SRV-465, HLP-456, INS-94, TST-1486, AGT-158.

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
| Low | 0 | 35 |
| **Total** | **0** | **39** |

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
| 2026-12-26, step 1 (the copy of a node) | Opus (developer) | 1 | 0 | 0 | 218,140 | 66 min |
| 2026-12-26, the review of step 1 | Sonnet | 2 | 7 [7 Low] | 7 [7 Low] | 357,348 | 6 min |
| 2026-12-26, the review of step 1 | settling | 1 | 0 | 0 | 189,670 | 6 min |
| 2026-12-26, the fixes of step 1's review, and step 2 (FX-Maps) | Opus (developer) | 1 | 0 | 0 | 234,839 | 47 min |
| 2026-12-26, the review of step 2 and of step 1's fixes | Sonnet | 2 | 2 [2 Low] | 2 [2 Low] | 343,018 | 5 min |
| 2026-12-26, the review of step 2 and of step 1's fixes | settling | 1 | 0 | 0 | 202,922 | 6 min |
| 2026-12-26, the fixes of step 2's review, and step 3 (constants) | Opus (developer) | 1 | 0 | 0 | 267,458 | 51 min |
| 2026-12-26, the review of step 3 and of step 2's fixes | Sonnet | 2 | 7 [1 Low-medium, 6 Low] | 7 [1 Low-medium, 6 Low] | 429,138 | 8 min |
| 2026-12-26, the fixes of step 3's review, and step 4 (the words) | Opus (developer) | 1 | 0 | 0 | 278,862 | 37 min |
| 2026-12-26, the review of step 4 and of step 3's fixes | Sonnet | 1 | 3 [3 Low] | 3 [3 Low] | 252,773 | 9 min |
| 2026-12-26, the fixes of step 4's review, and step 5 (macOS's slowing) | Opus (developer) | 1 | 0 | 0 | 346,955 | 24 min |
| 2026-12-26, the review of step 5 and of step 4's fixes | Sonnet | 1 | 2 [2 Low] | 2 [2 Low] | 274,684 | 10 min |
| 2026-12-26, the fixes of step 5's review, and step 6 (the trial) | Opus (developer) | 1 | 0 | 0 | 352,453 | 23 min |
| 2026-12-26, the review of the whole branch | Opus | 2 | 4 [4 Low] | 4 [4 Low] | 661,937 | 8 min |
| 2026-12-26, the fixes of the whole branch's review | Opus (developer) | 1 | 0 | 0 | 264,646 | 20 min |
| 2026-12-26, step 7 (`open_package`) | Opus (developer) | 1 | 1 [1 Low-medium] | 1 [1 Low-medium] | 240,589 | 38 min |
| 2026-12-26, the review of step 7 | Sonnet | 1 | 5 [2 Low-medium, 3 Low] | 5 [2 Low-medium, 3 Low] | 252,997 | 8 min |
| 2026-12-26, the fixes of step 7's review | Opus (developer) | 1 | 2 [2 Low] | 2 [2 Low] | 199,290 | 26 min |
| 2026-12-26, the fix of HLP-455 | Opus (developer) | 1 | 0 | 0 | 258,579 | 12 min |
| 2026-12-26, the review of step 7's fixes | Sonnet | 1 | 3 [3 Low] | 3 [3 Low] | 271,462 | 11 min |
| 2026-12-26, the last fixes of step 7 | Opus (developer) | 1 | 0 | 0 | 288,992 | 9 min |
| 2026-12-26, the review of the whole of step 7 | Opus | 1 | 3 [3 Low] | 3 [3 Low] | 263,479 | 5 min |
| 2026-12-26, the fixes of that review | Opus (developer) | 1 | 0 | 0 | 315,219 | 9 min |
| **Total** | | **27** | **39 [4 Low-medium, 35 Low]** | **39 [4 Low-medium, 35 Low]** | **6,765,450** | **444 min** |

## Review log

- **2026-12-26, the review of step 1 of `copy-node`: the `copy` op.**
  - **Scope:** `git diff dcfad90a 4b4a4c81`, without PLAN.md.
  - **How:** two Sonnet reviewers, one on the code, one on the tests. The lead settled every suspicion by reading, but one and two
    halves of another by a runner's probes.
  - **Findings added:** SRV-457 and TST-1465 to TST-1470, all Low.
  - **Settled as wrong:** a copy of an instance stops following its graph's defaults, as the op writes every parameter
    (reported as Medium). Measured: untouched parameters follow in the copy as in the source, for `k`, an int, a colour and `$`
    parameters, also after save and reload, and the file holds none of them. A value equal to the default is unset for
    Designer.
  - **Not worth a fix:** a value set on an instance that the graph's default later comes to equal: the source keeps it as set,
    the copy doesn't. No call of the API tells the two apart. A clause in `node_copies.py`'s docstring says so.
  - **Checked and found fine:** the refactors of `batch.py`, `edits.py`, `describe.py` and `graph_inputs.py`; a failure midway, which
    the rollback takes back whole, so no live check of it is needed; the walks, one per op; the refusals' checks; the
    clean-up of the live checks.

- **2026-12-26, the review of step 2 of `copy-node` (an FX-Map's graph) and of the first review's fixes.**
  - **Scope:** `git diff 4b4a4c81 5fd2a455`, without PLAN.md.
  - **How:** two Sonnet reviewers, one on the code, one on the tests. The lead settled one suspicion by reading and three by a
    runner's probes.
  - **Resolutions assessed:** SRV-457 and TST-1465 to TST-1470, all of them hold.
  - **Findings added:** TST-1471 and TST-1472, both Low.
  - **Settled as wrong:**
    - An FX-Map with nodes and no root gets one in its copy. Measured: Designer gives an emptied FX-Map graph no root, whichever
      of its four node types is made first, and the copy of such an FX-Map has none either.
    - A link made from a function node not typed yet leaves the node it feeds mistyped. Measured with 12 functions listed
      consumer first, through adds, `ifelse`, a dot, `sequence` and `set`: the same output types, links and pixels in the copy, at
      once and after save and reload. The types that a linked input lists depend on the order the links were made in, with or
      without `copy`, and Designer works them out again on reload.
  - **Checked and found fine:** `strict` in `graph_inputs.py`, off for the older callers; the refusal of a lost call inside an
    FX-Map; the order of links and root; the lists moved to `node_lists.py`, unchanged; FX-Map nodes that share their
    parameters, and functions no text can write, which need no check of their own.

- **2026-12-26, the review of step 3 of `copy-node` (`constants`) and of the second review's fixes.**
  - **Scope:** `git diff 804b5e2e ef2d2da5`, without PLAN.md.
  - **How:** two Sonnet reviewers, one on the code, one on the tests. The lead settled every suspicion by reading, and three of
    them also by compiling the texts they name.
  - **Resolutions assessed:** TST-1471 and TST-1472, both hold.
  - **Findings added:** HLP-450 (Low-medium), SRV-458 to SRV-460 and TST-1473 to TST-1475 (Low).
  - **Suggested order:** HLP-450; then SRV-458 with SRV-460, which one refusal may close together.
  - **Dropped:** a bool constant takes a list, and a string one any value: that is how `set` converts them (HLP-183, HLP-185).
  - **Not worth a fix:** the constants `"nan"`, `"inf"` and 2^32, given on purpose only; the comments and frames inside an FX-Map aren't
    in the counts of TST-1471's check; a name read as two types; a cooked render of a copy with constants, whose nodes are
    plain constant nodes.
  - **Checked and found fine:** every read replaced and nothing else; the source only read; a copy of a copy; no older text that
    now reads as a constant line; the lines that errors name; what is checked before the call and what as the copy starts.

- **2026-12-26, the review of step 4 of `copy-node` (the words) and of the third review's fixes.**
  - **Scope:** `git diff a30f87ee 3857e839`, without PLAN.md.
  - **How:** one Sonnet reviewer, on the code, the tests and the docs. The lead settled its three suspicions by reading, two of
    them also by compiling the texts it names.
  - **Resolutions assessed:** HLP-450, SRV-458 to SRV-460 and TST-1473 to TST-1475. SRV-458 and SRV-460 are questioned, the others
    hold.
  - **Findings added:** SRV-461, SRV-462 and TST-1476, all Low. The longest chain is at generation 2.
  - **Not worth a fix:** a constant in an instance's size parameter that drives `$outputsize` inside its graph isn't checked as a size,
    nor is it in `set_function`: a rare chain (reported as unspecified).
  - **Checked and found fine:** every constant a copy writes is still taken; lines and columns in errors; which sizes are refused, and
    when; the faster checks, which can't pass on an image never computed; README.md, the op's description and ROADMAP.md.

- **2026-12-26, the review of step 5 of `copy-node` (macOS's slowing of Designer) and of the fourth review's fixes.**
  - **Scope:** `git diff 98b53069 56cceb11`, without PLAN.md.
  - **How:** one Sonnet reviewer, on the plugin, the tests and the docs. The lead settled its suspicions by reading, one with
    the developer's failing run.
  - **Resolutions assessed:** SRV-461, SRV-462 and TST-1476, all of them hold.
  - **Findings added:** TST-1477, which joins two of the suspicions, and PLG-46, both Low.
  - **Settled as wrong:**
    - README.md's "2 to 5 times as long": `export_outputs` took 1.9 times as long, `set_function` 5.2 times.
    - The live check might read the priority before macOS has slowed the job: with version 9 it failed, "in the job 4".
  - **Checked and found fine:** the calls into the Objective-C runtime, on arm64 and Intel; every way a job ends; the activity's end
    before the client's answer; the install, update and removal of a plugin of two files; version 10; the unit tests.

- **2026-12-26, the review of the whole branch `copy-node`.**
  - **Scope:** `git diff main...94ffeba8`, without PLAN.md and REVIEW.md.
  - **How:** two Opus reviewers, one on the code and the docs, one on the tests. The lead settled every suspicion by reading.
  - **Resolutions assessed:** every one of the branch, SRV-457 to SRV-462, HLP-450, PLG-46 and TST-1465 to TST-1477. All hold.
  - **Findings added:** TST-1478 to TST-1481, all Low, in the tests. The longest chain is at generation 2. The reviews look converged.
  - **For the user:** DECISIONS.md, "A graph input bound to an instance's parameter isn't checked as a size", says that only an
    instance a person made reaches it. A copy of one does too now, with the same limit.
  - **Unspecified:** `links: false` on a node whose parameter's function reads `#x` gives a copy whose function reads an input value
    that nothing feeds. The line says that the links aren't copied, and no more, as `disconnect` does. Left as it is.
  - **Not worth a fix:** an undo checked twice, in `check_a_copy_with_constants` and in `check_copies_in_one_batch`.
  - **For the final check:** a SKIP of the live check of a slowed Designer means that the plugin's fix wasn't seen working in that run.
  - **Checked and found fine:** a copy of a copy with constants; an FX-Map with constants; a copy beside every other op of a batch; a
    failure midway; no code that a later step made needless; the cost on a large function; each sentence of the op's
    description; each promise of the plan has a check that fails without it, but for TST-1478's case; the order and the
    clean-up of the live checks; no older test weakened.
- **2026-12-26, the review of step 7 (`open_package`) and of the last fixes.**
  - **Scope:** `git diff 11145b12 96253a6c`, without PLAN.md.
  - **How:** one Sonnet reviewer. The lead settled every suspicion by reading, with what the developer had measured. SRV-463 is the
    developer's own, found while building the step.
  - **Resolutions assessed:** TST-1478 to TST-1481. All hold.
  - **Findings added:** HLP-451 and HLP-452 (Low-medium), HLP-453, SRV-464 and TST-1482 (Low). The longest chain is at generation 3.
  - **Suggested order:** SRV-463; HLP-452 with HLP-453, both the same line; HLP-451; SRV-464; TST-1482.
  - **Unspecified:** the file opened and a never-saved package each hold a `New_Graph` at one address. The result says to close one by
    its file, and only the file opened has one. Left as it is.
  - **Not worth a fix:** `_load_library` (`describe.py`) calls `loadUserPackage` with Designer's default, which reloads a modified package.
    It would take a library package edited by hand and asked for in another letter case.
  - **Checked and found fine:** links, `..`, `~` and relative paths, in the refusal and in the test of a file open already;
    `set_link_display`'s reload; `_files_not_found` with cycles, repeats and library packages; the warning of a clash of names against
    `find_graph`; one undo step per open; the callers of `opened_again`; the count of 40 tools.
- **2026-12-26, the review of the fixes of step 7.**
  - **Scope:** `git diff 3e5f2239 30a29eda`, without PLAN.md.
  - **How:** one Sonnet reviewer. The lead settled the suspicions by reading. One was measured by the developer and is wrong: Designer
    never gives a never-saved package for a dependency's missing file (three cases), and `close_package` closes it.
  - **Resolutions assessed:** SRV-463, SRV-464, HLP-451 to HLP-455 and TST-1482. The code of all holds. HLP-453, HLP-455 and TST-1482 are
    questioned on a neighbour, on a check's proof and on a word. SRV-463 gets a note.
  - **Findings added:** HLP-456, TST-1483 and TST-1484, all Low. The longest chain is at generation 3.
  - **Unspecified:** the refusal says to close the package that uses it first, not to save it first. Left as the user decided it
    (2026-12-11).
  - **Checked and found fine:** every caller of `_is_library_file` and `_is_library_package`, with a path that isn't there or can't be read, and
    their cost; each refusal comes before a snapshot, a folder, a package or a load; the refusal of a package in use against a
    cycle, a package's own graphs and the clean-up of the self-test; what the new live checks leave behind.
- **2026-12-26, the review of the whole of step 7.**
  - **Scope:** `git diff c5d4abe9 76e8a7d6`, without PLAN.md and REVIEW.md.
  - **How:** one Opus reviewer. Two suspicions were settled by probes that a runner ran, the third by reading.
  - **Resolutions assessed:** SRV-463, SRV-464, HLP-451 to HLP-456 and TST-1482 to TST-1484. All hold. HLP-454 and HLP-455 are questioned
    on a neighbour.
  - **Findings added:** SRV-465, TST-1485 and TST-1486, all Low. The longest chain is at generation 3. The reviews look converged.
  - **Settled as wrong:** `open_package` names a library or `.sbsar` dependency as missing. It named none, in the Designer that built the
    package and in one just started: two library packages, one of them in a subfolder, a `.sbsar`, a linked image and the package's own
    graphs. TST-1485 is what stays of it.
  - **Unspecified:** with several agents at work, one that opens a copy of a file makes another's graph name ambiguous. The guide's
    "Keep for yourself what reaches the others' work" names neither `open_package` nor `close_package`.
  - **Checked and found fine:** each promise of the step and of item 149 has its code and a check; the helpers added fix by fix fit
    together, with no simpler shape worth a change; the clean-up of the live checks; the count of tools and every list of them.

---

## High

## Medium-high

## Medium

## Low-medium

- [x] **HLP-450 · A copy's constant can be a size in pixels, which Designer computes as 8192 px** · `mcp_server/designer_helpers/copied_constants.py:129` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** `_constant_for` converts the value under the input's name, so nothing checks it as a size where it drives
    `$outputsize`. `set_function` and `set` refuse such a size (`_refuse_bad_size`).
  - **Scenario.** `$outputsize` reads the graph input `size`. A copy with `{"size": [512, 512]}` is made, its function a constant
    int2 of 512, and the op's line says nothing of it.
  - **Fix.** The same refusal, where the constant is what a `$outputsize` function gives.
  - **Resolution: done**.
    - **Test:** `check_a_size_given_as_a_constant`: 3 of its 9 checks failed before the fix, and fail again without it. Measured: `[512, 512]` computes
      8192 px a side, from a graph input, from `#s` and on an inherited parameter; `[4, 5]` gives 16x32.
    - **Cause:** a constant that is what the `$outputsize` function gives was never checked.
    - **Fix:** `_refuse_a_size_in_pixels`, before any op runs. As in `set_function`, a size computed by further nodes is taken.
- [x] **SRV-463 · `set_link_display` on a package that another open package uses says it changed the links, and the next save drops the change** · `mcp_server/server_tools/layout.py:223` · measured · found 2026-12-26 by the developer (Opus)
  - **Defect.** `_reload_package_file` unloads the package and loads it again. A package in use stays loaded as a dependency when
    unloaded, so its edited file isn't read. `close_package` refuses such a package; `unload_package_file` doesn't look.
  - **Scenario.** Measured with `host.sbs` open, which uses a graph of `wall.sbs`. `set_link_display` on `wall` answers "1 of 1
    selected link(s) changed to portal ... package saved and reloaded". The same call answers "1 of 1" again, and a save takes the
    portal out of the file. Without the host, the second call answers "0 of 1" and the change outlasts a save. It predates the branch.
  - **Fix.** Refuse it before anything is saved or written, naming the packages that use it, as `close_package` does.
  - **Resolution: done**.
    - **Test:** `test_a_package_in_use_is_refused_with_nothing_saved` (4 cases) and the live `check_a_package_in_use_is_refused`: both got
      the change instead of a refusal.
    - **Cause:** Designer keeps a package in use loaded when it is unloaded, so the reload never read the edited file.
    - **Fix:** `_refuse_in_use` (`save_export.py`), shared with `close_package`. `set_link_display` refuses before the snapshot and the save, so
      also when no selected link would change.
    - **Also covered:** `close_package` looked only at the packages using it directly. One used through another, itself loaded only as a
      dependency, was "closed": fixed, with its unit test and live check. The other unloads (`describe.py`, `quit.py`, the example) aren't
      affected.
  - Note (2026-12-26): the example isn't shown to be unaffected. `examples/build_dwarf_trimsheet.py` unloads its previous build and loads the new
    one from the same path. With a package that uses the old build open, it could get the old one back. Not worth a fix.
- [x] **HLP-451 · On macOS, a library file given in another letter case isn't refused** · `mcp_server/designer_helpers/core.py:100` · confirmed · follows HLP-57, generation 3 · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** `_is_library_file` compares the resolved paths as text. On macOS `normcase` changes nothing and `realpath` keeps the
    letters given, while Designer finds a package by any case. The paths came from Designer until `open_package` took one from an agent.
  - **Scenario.** With `bevel.sbs` loaded by a `describe_node`, `open_package` of it with `Packages` for `packages` says "is open already",
    that `close_package` then opening it reads it again, which `close_package` refuses, and "it holds no compositing graph". Not
    loaded yet, it would be opened. Whether its graphs then pass for the user's is for the test to show.
  - **Fix.** Compare the files, not the letters: `os.path.samefile` of the library folder with the file's parents.
  - **Resolution: done**.
    - **Test:** `test_a_library_file_in_another_letter_case_is_a_library_file`, and a live check in two letter cases, loaded and not. Not
      loaded, the file was opened. Both skip where the file system tells cases apart.
    - **Cause:** macOS finds a file in any letter case, and `realpath` keeps the letters given.
    - **Fix:** after the comparison of the text, `_is_library_file` compares the file's parents with the library folder by `samefile`.
    - **Also covered:** `_is_library_package` goes through it, so every refusal of a library package does.
- [x] **HLP-452 · A package loaded only as a dependency is said "opened", though its file isn't read** · `mcp_server/designer_helpers/save_export.py:204` · measured · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** The code tells that case apart, then gives it the line of a file just read. If the package has unsaved changes, the line
    gives an older file format as the likely cause.
  - **Scenario.** `host.sbs` is open and uses `dep.sbs`, whose file then changes on disk. `open_package` of `dep.sbs` says "opened" and lists what
    Designer held before. A save writes that over the newer file. The developer measured that the file isn't read again.
  - **Fix.** A line of its own: loaded already for another package, now open, its file not read again, with or without unsaved changes.
  - **Resolution: done**.
    - **Test:** `test_a_package_loaded_only_as_a_dependency_is_opened` (2 cases) and the live
      `check_open_package_of_one_loaded_for_another_says_so`: both got "opened".
    - **Cause:** `loadUserPackage` gives the package that Designer holds, without reading its file.
    - **Fix:** the line says that it is open now, that its file wasn't read again, and whether it has unsaved changes. Measured: Designer
      records a step for this open, which `undo_edits` takes back; a file open already makes none, which the description now says.

## Low

- [x] **SRV-457 · `copy` says its result names what isn't copied, but not that a node's dock and portals aren't** · `mcp_server/server_tools/edits.py:112` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** The API gives neither whether a node is docked nor whether a link shows as a portal, so the result can't name them. Only a
    module's docstring says so.
  - **Scenario.** A copied node with portal links comes with plain links, and neither the description nor the result tells the agent.
  - **Fix.** A clause in the op's description.
  - **Resolution: done**.
    - **Test:** none, as only words changed: the docs tests pass.
    - **Cause:** the limit was said only in `node_copies.py`'s docstring.
    - **Fix:** the op's description says that the copy isn't docked and that its links show as wires.
    - **Also covered:** that each node of a copied FX-Map's graph has a parameter set of its own.
- [x] **TST-1465 · Four cases of a copy that no check reaches** · `tests/test_all_tools/node_copies/designer_scripts/sources.py` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** No Value Processor with a function, no function on an instance's parameter, no link from a feeder's second output, and no
    input value but one float is copied.
  - **Scenario.** A copy that links to each feeder's first output, or makes every input value a float, passes every check.
  - **Fix.** Add the four to the sources compared.
  - **Resolution: done**.
    - **Test:** the four cases, in `nodes_by_hand` of `sources.py`. They passed at once: the copy had no defect. Four deliberate breaks of
      the op, one for each, made two checks fail each.
    - **Cause:** the sources held one bare Value Processor, one-output feeders and one float input value.
    - **Fix:** the cases, with input values of five more types.
- [x] **TST-1466 · Two "designer facts" that can't fail** · `tests/test_all_tools/node_copies/designer_scripts/copy_facts.py:132-142` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** The inheritance set after a function is Absolute on a parameter that is Absolute already (measured). That a function lists a
    node before those feeding it is in a check's name, and nothing asserts it, though it is so (measured on `by_hand`).
  - **Scenario.** Designer could drop the function at a real change, or list feeders first, and both checks would pass.
  - **Fix.** Change an inheritance that differs, and assert the order of the listing.
  - **Resolution: done**.
    - **Test:** the facts themselves, which now read the inheritance before and after, and the function's nodes.
    - **Cause:** both held whatever Designer did.
    - **Fix:** a function on an inherited `$outputsize`, made Absolute, then given a value. The order of a function's listing is no
      longer relied on: a copy makes the nodes in the order the source lists them, and each link once both its ends exist.
- [x] **TST-1467 · Words in the copy checks that say other than the code** · `sources.py:116`, `compared.py:2, 59`, `checks.py:255` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** `change` says arrays count "when filled" and counts any. `compared` says it reads all but three things, and leaves out the
    outputs too. `refers_to`'s docstring is garbled. A check's name claims an order of unlinked inputs that it doesn't read.
  - **Scenario.** A reader trusts the checks for more than they do.
  - **Fix.** Narrow each sentence.
  - **Resolution: done**.
    - **Test:** none, as only words changed.
    - **Cause:** the words said more than the code.
    - **Fix:** the docstrings and the check's name say what is read.
  - Questioned by TST-1481 (2026-12-26)
- [x] **TST-1468 · No test of the line that says a failed copy's node was kept** · `mcp_server/designer_helpers/batch.py:528`, `tests/unit/test_rollback.py` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** The cases of the KEPT line hold only `add` ops.
  - **Scenario.** Leaving `copy` out of `_MAKE_A_NODE` passes every test.
  - **Fix.** One case with a `copy` that raises after making its node.
  - **Resolution: done**.
    - **Test:** the case "a copy after an add" in `test_rollback.py`, which fails with `copy` left out of `_MAKE_A_NODE`.
    - **Cause:** the line's cases were written before the op.
    - **Fix:** the case. Four older tests failed at that break too, so the finding's "passes every test" was wrong.
- [x] **TST-1469 · Test code of the copy checks that is unread or written twice** · `sources.py:285`, `checks.py:91, 182-186, 245-249` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** `FEEDERS=` is printed and parsed, and never checked. The set-up of a Value Processor's `#k` is written twice.
  - **Scenario.** If `feed` linked nothing, the atomic nodes' links would compare as equal, both empty.
  - **Fix.** Check the count, or drop it. One helper for `#k`.
  - **Resolution: done**.
    - **Test:** `FEEDERS` and `LISTED` are checked.
    - **Cause:** the count was printed and forgotten.
    - **Fix:** the checks, and one Value Processor behind `#k`, made in the category's preparation.
- [x] **TST-1470 · Types vaguer than what is known in the copy tests** · `compared.py:71`, `checks.py:91, 381`, `tests/unit/test_node_copies.py:45-77` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** `list[object]`, two dicts of `Any` from `re.findall`, and `Mapping[str, object]`, where the values' types are known.
  - **Scenario.** mypy passes a wrong value.
  - **Fix.** The types the values have.
  - **Resolution: done**.
    - **Test:** mypy passes.
    - **Cause:** types written wider than the values.
    - **Fix:** the types the finding names.
- [x] **TST-1471 · The check of a copied FX-Map never says how much it compared** · `tests/test_all_tools/node_copies/checks.py:305` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** `not_the_same` takes any line that starts with `same, `, and nothing reads the counts after it.
  - **Scenario.** If `compared.py` read nothing inside an FX-Map, both sides would be empty and equal. The comments and frames
    in there rest on this comparison alone.
  - **Fix.** The counts asserted too: 7 functions, 6 inner nodes.
  - **Resolution: done**.
    - **Test:** with `compared.py` made to read nothing inside an FX-Map, two checks fail, at once and after the reload.
    - **Cause:** the check asked only for no difference, which reading nothing also gives.
    - **Fix:** the line must also end in the counts.
- [x] **TST-1472 · The root of the FX-Map that is copied is the first node its graph lists** · `tests/test_all_tools/node_copies/fx_map.py:17` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** `top`, the root, comes first in `NODES`, and `set_fx_map` makes the nodes in that order.
  - **Scenario.** A copy that takes the first node it makes as the root passes every check.
  - **Fix.** Another node listed before the root. `leaf` stays last, as `in_fx_maps.py` uses the last one.
  - **Resolution: done**.
    - **Test:** with a copy made to root the first node it makes, three checks fail: the comparison, the image and `describe_graph`.
    - **Cause:** the root was the first node listed.
    - **Fix:** the dot `through` is listed before the root `top`.
- [x] **SRV-458 · A constant line of a function's text takes a variable** · `mcp_server/function_compiler.py:367` · measured · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** `_constant` takes whatever compiles to one node, and a read of a variable does.
  - **Scenario.** `k: const = float2($pos)` above `k.x` compiles for a parameter's function, where the grammar refuses `$pos`.
    So does `k: const = ($pos)`.
  - **Fix.** Only a constant node is taken.
  - **Resolution: done**.
    - **Test:** constant lines with `($pos)`, `float2($pos)`, `float(m)` and `float(#x)` in `test_function_constants.py`, failing before the fix.
    - **Cause:** a constant line was compiled as any expression is.
    - **Fix:** a line that names anything but a cast, `true` or `false` is refused as no constant.
  - Questioned by SRV-462 (2026-12-26)
- [x] **SRV-459 · A constant line refuses spacing and a comment that the grammar takes elsewhere** · `mcp_server/function_compiler.py:417` · measured · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** `CONSTANT` is matched on the raw line, with one space around `=` and none before the name.
  - **Scenario.** `k: const=float(1)` on the first line is refused as a constant that isn't on the first lines. So is a text that is
    indented as a whole. `b: const = true  # on` is refused, and `b: const = float(1)  # on` isn't.
  - **Fix.** The spacing, the common indent and the comment as in the rest of a text.
  - **Resolution: done**.
    - **Test:** other spacing, a comment after `true` and an indented text, in `test_function_constants.py`, failing before the fix.
    - **Cause:** the pattern was written for the lines that a copy writes.
    - **Fix:** the pattern takes them, and a refusal names the column on an indented line.
- [x] **SRV-460 · Refusals of a text with constants say false things of the graph's inputs** · `mcp_server/function_compiler.py:368` · measured · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** A constant is compiled as if the graph had no input, and the constants join the inputs for the lines below.
  - **Scenario.** `m: const = float(f)`, `f` an input: "the graph has no inputs". `float(#x)`: "connect a value into it first". An
    unknown name below the lines: "the graph inputs are f, k", `k` being the constant. `k = 2.0`: "`k` is a graph input".
  - **Fix.** A constant line that names anything is refused as no constant, and a constant is called one.
  - **Resolution: done**.
    - **Test:** `test_below_the_lines_a_constant_is_called_one`, and a function graph that reads a `#x` constant, failing before the fix.
    - **Cause:** the constants were merged into the inputs, for the messages too.
    - **Fix:** SRV-458's refusal, and messages that list the constants apart from the inputs.
  - Questioned by SRV-461 (2026-12-26)
- [x] **TST-1473 · No check of a refused constant fails when the graph was changed** · `tests/test_all_tools/node_copies/constants.py:151` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** `refusal` puts a line before the message when the graph changed, and its callers look only for words of the message.
  - **Scenario.** The first copy of a call whose second one is refused stays in the graph. The check that says "takes the whole call
    back" passes.
  - **Fix.** The callers require an unchanged graph.
  - **Resolution: done**.
    - **Test:** with the rollback undoing nothing and a node added before the refusal, all 15 refusal checks fail.
    - **Cause:** the helper told of a changed graph only in the text it returned.
    - **Fix:** `refusal` takes the words expected, and requires them, the error and an unchanged graph.
- [x] **TST-1474 · A check's docstring says each refusal is made twice** · `tests/test_all_tools/node_copies/checks.py:700` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** Only one refusal is made by the ref of a copy. The others are made by a node's id only.
  - **Scenario.** A reader counts on a cover that isn't there.
  - **Fix.** The docstring says which.
  - **Resolution: done**.
    - **Test:** none: a docstring.
    - **Cause:** it was written before the cases.
    - **Fix:** it says which refusal is made by a copy's ref.
- [x] **TST-1475 · Two branches of the constants' code that no test reaches** · `mcp_server/designer_helpers/copied_constants.py:113, 138` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** Every function graph of the tests is called directly, and no constant is a vector of ints.
  - **Scenario.** Without line 113, a name that a function graph two calls down sets is taken, and the copy computes something
    else. Without the vector's case, a negative int in an int2 is taken.
  - **Fix.** A unit test with a call two deep, and one refusal of an int2 with a negative number.
  - **Resolution: done**.
    - **Test:** `test_a_name_set_in_a_function_graph_called_two_deep_refuses_the_batch`, and the live refusal of `[4, -1]`; each fails without its
      branch.
    - **Cause:** the tests called every function graph directly, and gave no vector of ints.
    - **Fix:** the two tests.
- [x] **SRV-461 · With a constant named as an input, refusals still say false things of the inputs** · `mcp_server/function_compiler.py:1270` · measured · follows SRV-460, generation 2 · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** The lists of inputs leave out every constant's name, a real input's too. A copy with constants has both.
  - **Scenario.** `k: const = float(0.5)` above `nope`, in a graph with the input `k`: "the graph has no inputs; the constants are k".
    With `#x` linked and declared, a read of `#y`: "the node has no input value `#y`, nor any other".
  - **Fix.** The inputs given to `compile_expression` are listed, whatever the constants. A test asserts the false sentence.
  - **Resolution: done**.
    - **Test:** `test_below_the_lines_a_constant_is_called_one`: two cases corrected and one added, for a function graph; all failed before the fix.
    - **Cause:** the constants were merged into the inputs, and a refusal took every constant's name out again, a real input's too.
    - **Fix:** the compiler keeps the graph's inputs apart from the types that names read.
- [x] **SRV-462 · A constant line no longer says that a comment starts with `# `** · `mcp_server/function_compiler.py:368` · measured · follows SRV-458, generation 2 · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** The words after a `#` without a space count as a name, and the line is refused before the hint is reached.
  - **Scenario.** `k: const = float(0.5) #half`: "`float(0.5) #half` is no constant: write float(0.5), ...". Below the lines, `k #half`
    says "a comment starts with `# `".
  - **Fix.** The same hint in the refusal.
  - **Resolution: done**.
    - **Test:** `test_a_refused_line_with_a_hash_and_a_letter_says_how_a_comment_starts`, three lines, failing before the fix.
    - **Cause:** the words after `#` counted as a name, so no hint was reached.
    - **Fix:** the refusal says how a comment starts when the line holds a `#` and a letter.
- [x] **TST-1476 · The guide says that a function graph reads 0 for a name its caller set** · `mcp_server/GUIDE.md:738` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** "A name it has no input of its own for reads 0" leaves out a `set` node. The check sets nothing, and line 543 says
    that a function graph shares its variables with its caller.
  - **Scenario.** An agent sets `k` in a function, calls a function graph that reads `k`, and expects 0.
  - **Fix.** The sentence says that nothing set the name.
  - **Resolution: done**.
    - **Test:** none: a sentence of the guide.
    - **Cause:** it was written from a check that sets nothing.
    - **Fix:** the sentence says that no `set` node set the name. `copied_constants.py`'s docstring made the same claim, and is corrected.
- [x] **TST-1477 · No test sees what macOS is asked, nor an activity that never ends** · `tests/unit/test_plugin.py:182`, `tests/test_all_tools/bridge/checks.py:260` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** The fake `_send` records the selectors only, and gives the same object for every call.
  - **Scenario.** With `OPTIONS` as `0x00FFFFFF` every test passes, and the Mac no longer goes to sleep during a job, as README.md says
    it may. With `endActivity:` given another object, the activities stay, macOS never slows that Designer, and the live check skips.
  - **Fix.** The unit tests assert the options, and that the object begun is the one ended and released.
  - **Resolution: done**.
    - **Test:** `test_the_activity_lets_the_mac_sleep_and_is_the_one_ended_and_released`. It alone fails with `OPTIONS` at `0x00FFFFFF`, and with
      `endActivity:`, `release` or `retain` given another object.
    - **Cause:** the fake recorded selectors only, and gave one object for every call.
    - **Fix:** the fake records each message whole and gives a new object each time. The live check is as it was: an activity that never
      ends now fails the unit test.
  - Questioned by TST-1480 (2026-12-26)
- [x] **PLG-46 · A measured time reads the wrong way round** · `plugin/sd_claude_bridge_kve/sd_claude_bridge_kve/app_nap.py:13` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** "`set_function` of 304 nodes took 0.65 s in a slowed Designer, and 3.4 s without" means without the activity.
  - **Scenario.** A reader takes the slowed Designer for the faster one.
  - **Fix.** Both times said of a slowed Designer, with and without the activity.
  - **Resolution: done**.
    - **Test:** none: a docstring.
    - **Cause:** "without" was written of the activity, after a clause about the slowing.
    - **Fix:** both times are said of a slowed Designer, with an activity held and with none.
- [x] **TST-1478 · No check copies a `$` parameter that is still inherited and holds a value** · `tests/test_all_tools/node_copies/designer_scripts/sources.py:131` · confirmed · found 2026-12-26 by a reviewer (Opus)
  - **Defect.** `change` makes every `$` parameter Absolute before it sets a value, and the nodes added after it keep their defaults.
  - **Scenario.** A copy that set a `$` value only on an Absolute parameter would give a half-size node, Relative to Parent at
    `(-1, -1)`, its full size. Every check would pass. The code does it right today.
  - **Fix.** One node with `$outputsize` Relative to Parent at `(-1, -1)`.
  - **Resolution: done**.
    - **Test:** with `$` values set only on an Absolute parameter, `check_a_copy_holds_what_its_node_holds` fails on `half_size`, at once and after the
      reopening. The old check passed.
    - **Cause:** the nodes made by hand kept their defaults, and `change` makes every `$` parameter Absolute.
    - **Fix:** the node `half_size`, a uniform at half its parent's size.
- [x] **TST-1479 · Half of the check that a node's comment stays its own can't fail** · `tests/test_all_tools/node_copies/checks.py:470` · confirmed · found 2026-12-26 by a reviewer (Opus)
  - **Defect.** It looks for the comment in `describe_graph` of the copies by `node_ids`, which never lists comments.
  - **Scenario.** A copy that moves the comment onto itself passes: the graph still holds one.
  - **Fix.** The whole graph's description says the comment is on the node.
  - **Resolution: done**.
    - **Test:** with the comments moved onto the copy, the check fails and names the copy's id. The old one passed.
    - **Cause:** `describe_graph` by `node_ids` lists no comments.
    - **Fix:** the whole graph is read: each of the two comments is listed once, on the source node.
- [x] **TST-1480 · The check of a slowed Designer skips with one reason for three cases** · `tests/test_all_tools/bridge/checks.py:260` · confirmed · follows TST-1477, generation 2 · found 2026-12-26 by a reviewer (Opus)
  - **Defect.** It says that macOS didn't slow the Designer, also when `ps` listed no priority, and when an activity never ended.
  - **Scenario.** The skip is all that a reader of a full run gets, and it names the wrong cause.
  - **Fix.** The skip gives the last priority read.
  - **Resolution: done**.
    - **Test:** `test_the_slowed_designer_check_skips_with_the_last_priority_read`, three cases, all failing before the fix.
    - **Cause:** the helper returned only a yes or no.
    - **Fix:** it returns the last priority read, and the skip gives it, or says that `ps` listed no thread.
- [x] **TST-1481 · Three sentences of the copy checks say other than the code** · `tests/test_all_tools/node_copies/designer_scripts/copy_facts.py:141`, `sources.py:2`, `readings.py:27` · confirmed · follows TST-1467, generation 2 · found 2026-12-26 by a reviewer (Opus)
  - **Defect.** "linked at eleven more" links nine more. "changes every parameter of each" leaves the nodes made by hand as they are.
    "without the line naming the node" keeps the line, its id replaced.
  - **Scenario.** A reader counts on what isn't there. The second one hid TST-1478.
  - **Fix.** Each sentence says what its code does.
  - **Resolution: done**.
    - **Test:** none: words.
    - **Cause:** they were written of an earlier form of the scripts.
    - **Fix:** each says what its code does. Two sentences beside them, of the arrays that `sources.py` counts and doesn't change, are corrected too.
- [x] **HLP-453 · An open package whose file is gone gets the advice to close it and open it again** · `mcp_server/designer_helpers/save_export.py:197` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** The line of a file open already never looks whether the file is still there.
  - **Scenario.** The file is moved while its package is open. An agent follows the line: `close_package` drops the only copy, and the open
    then says that there is no such file.
  - **Fix.** Say that the file is gone, and leave out the advice.
  - **Resolution: done**.
    - **Test:** `test_a_file_open_already_is_left_as_it_is` (2 cases) and the live check of a file open already: both got the advice.
    - **Cause:** the line never looked at whether the file was still there.
    - **Fix:** it says that there is no file there any more, without the advice.
  - Questioned by HLP-456 (2026-12-26)
- [x] **SRV-464 · `open_package` says it names the images Designer can't read, and names only those that are gone** · `mcp_server/server_tools/output.py:57` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** `_files_not_found` checks a resource's file with `os.path.exists`. Only a package is checked for being readable.
  - **Scenario.** A linked image cut short isn't named, and the agent takes the package as whole. ROADMAP item 149's Done note says the same.
  - **Fix.** Narrow the words: a package Designer can't find or read, or a linked file that is gone.
  - **Resolution: done**.
    - **Test:** none: words.
    - **Cause:** the words said of images what the code checks of packages.
    - **Fix:** the description, the helper's docstring and item 149's Done note are narrowed.
- [x] **TST-1482 · The guide's core never names `open_package`** · `mcp_server/GUIDE.md:87` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** The core names each of the 39 other tools. This one is only in the scripting part.
  - **Scenario.** An agent that reads only the core finds no way to open a file there, the snag that item 149 came from.
  - **Fix.** A few words on the core's Output line.
  - **Resolution: done**.
    - **Test:** `test_the_core_names_every_tool`, which failed on `open_package` alone.
    - **Cause:** the tool was added to the scripting part only.
    - **Fix:** the core's Output line names it.
  - Questioned by TST-1483 (2026-12-26)
- [x] **HLP-454 · Once an open package's file is gone, `open_package` takes that package for any file that isn't there** · `mcp_server/designer_helpers/save_export.py` (`_is_its_package`) · measured · found 2026-12-26 by the developer (Opus)
  - **Defect.** Designer then gives that package for every path without a file, from `getUserPackageFromFilePath` and from a dependency's
    `getPackage()`.
  - **Scenario.** `two.sbs` is open and its file deleted. `open_package` of a `none.sbs` that doesn't exist said "two.sbs is open already". A
    package's missing dependency wasn't named.
  - **Fix.** Compare the paths.
  - **Resolution: done**.
    - **Test:** a live check of each effect, two "designer facts" checks and unit cases. With `_is_its_package` always true, the live ones fail.
    - **Cause:** the package Designer gave was taken as the one asked for.
    - **Fix:** `_is_its_package` compares its file with the path asked for. GUIDE.md states the fact.
    - **Also covered:** `close_package` still refuses a package taken this way as in use: unloaded, it does stay loaded (measured).
  - Questioned by TST-1485 (2026-12-26)
- [x] **HLP-455 · `save_package` with `save_as` writes into Designer's library folder** · `mcp_server/designer_helpers/save_export.py` (`save_package`) · confirmed · found 2026-12-26 by the developer (Opus)
  - **Defect.** Saving a library package is refused, but the path of `save_as` is never looked at.
  - **Scenario.** An agent saves its package as `<library folder>/bevel.sbs`: Designer's own file is replaced, for every later project.
  - **Fix.** Refuse a path that `_is_library_file` knows, before the folder is made.
  - **Resolution: done**.
    - **Test:** `test_nothing_is_saved_into_the_library_folder` (6 cases, a faked library folder): nothing was refused. The live
      `check_nothing_is_saved_into_the_library_folder` was not seen failing, on purpose: its failure would write into Designer's own folder.
    - **Cause:** the package to save was checked against Designer's library, and the path to save it to wasn't.
    - **Fix:** `_path_to_save` (`core.py`), which `save_package` calls before the folder is made.
    - **Also covered:** `create_graph`'s `save_path` had the defect: fixed the same way. `render_sbs` with the format `sbs` or `sbsar` emptied a file
      of an output's name and then failed (measured): refused before anything is written, with a unit test and a live check.
      `render_sbs` and `export_outputs` can still write images into that folder: left. `export_outputs` with the format `sbs` fails and
      leaves a file there as it was (measured).
  - Questioned by TST-1484 (2026-12-26)
  - Questioned by SRV-465 (2026-12-26)
- [x] **HLP-456 · `close_package` of a package whose file is gone says that it had no unsaved changes** · `mcp_server/designer_helpers/save_export.py:282` · confirmed · follows HLP-453, generation 2 · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** `_dropped` looks at whether the package has a path, not at whether the file is there.
  - **Scenario.** A saved package's file is moved or deleted while it is open. `close_package` answers "which had no unsaved changes", though the
    only copy went with it. `undo_edits` brings it back only while Designer runs.
  - **Fix.** Say that all of it was dropped, as its file is gone.
  - **Resolution: done**.
    - **Test:** `test_a_package_whose_file_is_gone_is_closed_and_all_of_it_dropped` (2 cases), and the live check of closing one, which now reads the
      whole line. Both got the old words.
    - **Cause:** the path alone was looked at.
    - **Fix:** "dropping all of it, as its file is gone", with unsaved changes or without.
- [x] **TST-1483 · The guide's core says "scratch packages" where it said "your scratch packages"** · `mcp_server/GUIDE.md:87` · confirmed · follows TST-1482, generation 2 · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** The word was cut to make room for `open_package`.
  - **Scenario.** An agent closes a never-saved graph of the user's as a scratch package. Closing drops it with no dialog.
  - **Fix.** Put "your" back, and cut elsewhere.
  - **Resolution: done**.
    - **Test:** none: words.
    - **Cause:** the core was at its budget.
    - **Fix:** the word is back. Two other sentences of the core are 5 characters shorter and claim the same.
- [x] **TST-1484 · The live check of a save into the library folder was never seen failing, though it safely can be** · `tests/test_all_tools/save/checks.py:190` · confirmed · follows HLP-455, generation 2 · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** HLP-455's resolution says that its failure would write into Designer's folder. The check first makes a dry run that saves nothing.
  - **Scenario.** A check that can't fail would pass unseen.
  - **Fix.** See it fail in a scratch run with the refusal taken out, its dry run stopping it.
  - **Resolution: done**.
    - **Test:** the check itself. With the refusal taken out it failed at its dry run, which would have saved twice, and called neither tool.
      Nothing was written in the library folder.
    - **Cause:** the lead's brief ruled that run out before the check had its dry run.
    - **Fix:** no change of code.
- [x] **SRV-465 · `render_sbs` empties a file of the output's name for every format that `sbsrender` doesn't write, not only `sbs` and `sbsar`** · `mcp_server/server_tools/output.py:164` · measured · follows HLP-455, generation 2 · found 2026-12-26 by a reviewer (Opus)
  - **Defect.** HLP-455's fix refuses two names. `sbsrender` opens the file before it judges any format.
  - **Scenario.** Measured with a file of 7 bytes there: `svg`, `gif`, `txt`, `pdf`, `foo` and an empty format each fail and leave it at 0 bytes.
    The 20 formats that `sbsrender render --help` lists were all written: surface, dds, bmp, jpg, jif, jpeg, jpe, png, tga, targa, tif,
    tiff, wap, wbmp, wbm, psd, psb, hdr, exr, webp.
  - **Fix.** Take those formats alone, and refuse any other before anything is written, naming them.
  - **Resolution: done**.
    - **Test:** `test_a_format_sbsrender_doesnt_write_is_refused` (5 cases) and the live `check_a_format_sbsrender_doesnt_write_is_refused`, which reads
      the file after each: `gif` and the empty format went on to cook, and left it at 0 bytes.
    - **Cause:** two formats were listed to refuse, where `sbsrender` opens the file before it judges any.
    - **Fix:** `RENDER_FORMATS`, the 20 formats, in any letter case. Any other is refused before anything is cooked. The live check compares the list with
      `sbsrender render --help`. `.png`, with a dot, wrote `bevel..png` before and is refused now.
    - **Also covered:** `export_outputs` with `gif`, `foo` or an empty format fails and keeps the file (measured): left.
- [x] **TST-1485 · No check opens a package with a library node and sees that nothing is named as missing** · `tests/test_all_tools/save/opening.py` · confirmed · follows HLP-454, generation 2 · found 2026-12-26 by a reviewer (Opus)
  - **Defect.** The packages that the checks of `open_package` open hold no library node. HLP-454's fix changed how a dependency is found missing.
  - **Scenario.** A change that names library packages as missing would warn on most real materials, and every check would pass. Today it does
    right (measured).
  - **Fix.** A library node in the package of the check of missing files.
  - **Resolution: done**.
    - **Test:** the check itself, with a `clouds_2` node in the package. It fails with `_files_not_found` changed to name library files.
    - **Cause:** its packages held only what each check was about.
    - **Fix:** the node.
- [x] **TST-1486 · Item 149's Done note says that a shared name is always refused** · `ROADMAP.md:225` · confirmed · found 2026-12-26 by a reviewer (Opus)
  - **Defect.** "the tools refuse such a name until one of the two is closed": the graph in Designer's editor is taken, as the tool's own
    warning says.
  - **Scenario.** A reader expects a refusal, and a call by name edits the graph in the editor.
  - **Fix.** Say so, or cut the clause.
  - **Resolution: done**.
    - **Test:** none: words.
    - **Cause:** the note left out the graph in the editor.
    - **Fix:** it says that such a name takes the graph in Designer's editor if it is one of the two, else is refused.
