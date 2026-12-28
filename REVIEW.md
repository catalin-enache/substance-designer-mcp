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

**Last used:** PLG-46, SRV-511, HLP-478, INS-94, TST-1542, AGT-176.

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
| Low | 0 | 30 |
| **Total** | **0** | **34** |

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
| 2026-12-28, step 2, calling the library's functions | Opus (developer) | 1 | 0 | 0 | 379,133 | 59 min |
| 2026-12-28, first round, step 2 | Sonnet | 2 | 12 [3 Low-medium, 9 Low] | 12 [3 Low-medium, 9 Low] | 584,686 | 11 min |
| 2026-12-28, first round, step 2 | settling | 1 | 0 | 0 | 151,438 | 6 min |
| 2026-12-28, the first round's fixes | Opus (developer) | 1 | 1 [1 Low] | 1 [1 Low] | 346,946 | 27 min |
| 2026-12-28, second round, the first round's fixes | Sonnet | 1 | 3 [3 Low] | 3 [3 Low] | 249,709 | 9 min |
| 2026-12-28, second round, SRV-495 | settling | 1 | 0 | 0 | 136,284 | 6 min |
| 2026-12-28, the second round's fixes | Opus (developer) | 1 | 0 | 0 | 141,190 | 14 min |
| 2026-12-28, steps 3 and 4, reading back and finding | Opus (developer) | 1 | 1 [1 Low] | 1 [1 Low] | 401,046 | 40 min |
| 2026-12-28, third round, steps 3 and 4 | Sonnet | 2 | 5 [5 Low] | 5 [5 Low] | 503,023 | 9 min |
| 2026-12-28, the third round's fixes | Opus (developer) | 1 | 0 | 0 | 271,272 | 19 min |
| 2026-12-28, fourth round, the entire branch | Opus | 2 | 5 [1 Low-medium, 4 Low] | 5 [1 Low-medium, 4 Low] | 661,734 | 8 min |
| 2026-12-28, fourth round, the entire branch | settling | 1 | 0 | 0 | 149,431 | 4 min |
| 2026-12-28, the fourth round's fixes | Opus (developer) | 1 | 0 | 0 | 126,365 | 17 min |
| 2026-12-28, fifth round, the fourth's fixes | Opus | 1 | 2 [2 Low] | 2 [2 Low] | 225,838 | 5 min |
| 2026-12-28, the fifth round's fixes | Opus (developer) | 1 | 0 | 0 | 77,592 | 12 min |
| 2026-12-28, sixth round, the entire branch again | Opus | 2 | 4 [4 Low] | 4 [4 Low] | 691,767 | 7 min |
| 2026-12-28, sixth round, the entire branch again | settling | 1 | 1 [1 Low] | 1 [1 Low] | 33,097 | 4 min |
| 2026-12-28, the sixth round's fixes | Opus (developer) | 1 | 0 | 0 | 128,683 | 17 min |
| **Total** | | **22** | **34 [4 Low-medium, 30 Low]** | **34 [4 Low-medium, 30 Low]** | **5,259,234** | **274 min** |

## Review log

### 2026-12-28: first round, step 2 of PLAN.md, calling the library's functions

- **Scope:** `git diff e77b6d10 e26d94d3 -- . ':(exclude)PLAN.md'`.
- **How:** two reviewers on Sonnet, one on the product code, one on the tests and the docs. No tests run. The lead settled the suspicions by
  reading, and a runner measured SRV-489 in Designer. Settled as wrong: that a library function sees the input of a function graph that
  calls it: a sphere called in a function graph with an input `p` stayed at 0. Not worth a fix: a new function graph of the package that takes over a
  library function's bare name in formulas built again.
- **Not verified:** none.
- **Resolutions assessed:** none in the diff.
- **Findings:** 3 Low-medium (SRV-488, SRV-489, TST-1534) and 9 Low (SRV-490 to SRV-494, TST-1535 to TST-1538).
- **Checked and found fine:** the order of names; every mix of positions and names; `rand`, loops and variables joined through the calls; the
  graph inputs read first within a formula; the build, its Undo and `save_package`'s line; the XML code moved to `sbs_xml.py`; the live
  checks cover the five places by both forms, their expected values worked out apart.

### 2026-12-28: second round, the first round's fixes

- **Scope:** `git diff cf1bd8ad 247c0d00 -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer on Sonnet. No tests run. The lead settled each suspicion by reading, and a runner measured SRV-495. Not worth a fix: a
  package's function graph that calls a library function that can't be read, for its loops and variables, which needs a later Designer and a
  call made by hand. The developer's tokens of the first round's fixes are the whole figure of its notice, lower than its previous one.
- **Not verified:** none.
- **Resolutions assessed:** SRV-488 to SRV-494 and TST-1534 to TST-1538. Two questioned: SRV-489 (SRV-496, SRV-497) and SRV-493 (SRV-498).
- **Findings:** 3 Low, and SRV-495, found by the developer before the round.
- **Checked and found fine:** the new order of refusals; each path of a function or a file that can't be read; the hint on other syntax errors;
  each new test against its fix.

### 2026-12-28: third round, steps 3 and 4 of PLAN.md, reading calls back and finding the functions

- **Scope:** `git diff bdaa447c f7a681aa -- . ':(exclude)PLAN.md'`, and the second round's fixes, `git diff 1da5751c bdaa447c`.
- **How:** two reviewers on Sonnet, one on the product code, one on the tests and the docs. No tests run. The lead settled each suspicion by
  reading and by a count in the library's files. Settled as wrong: that a function whose name several library graphs have can't be described:
  only `clamp` has two, and the live check describes it. Not worth a fix: `add` of `instance:oneminus` where the user has a function graph
  of that name; the summary's repeated walks of the package.
- **Not verified:** none.
- **Resolutions assessed:** SRV-495 to SRV-498 hold. SRV-491 is questioned (SRV-500).
- **Findings:** 6 Low (SRV-499 to SRV-501, HLP-478, TST-1539, TST-1540).
- **Checked and found fine:** the writer against the compiler, name clashes and left-out inputs included; the round trip compares the nodes;
  the search's nodes keep their content, order and limit; `add` and `describe_node` on paths and shared names; the summary; the two older
  tests changed.

### 2026-12-28: fourth round, the entire branch against main

- **Scope:** `git diff main...38ff9507 -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`.
- **How:** two reviewers on Opus, one on building the calls, one on reading them back and finding the functions. No tests run. A runner measured two
  suspicions, both settled as wrong. A graph input `p` of type float beside a library function that writes a float3 `p` gives the right values, in
  Designer and rendered. A step of `node_stats` had the value it has in the function: Designer computed the side of a condition not taken too.
- **Not verified:** none.
- **Resolutions assessed:** SRV-488 to SRV-501, HLP-478 and TST-1534 to TST-1540. Two questioned: SRV-492 (SRV-504) and SRV-498 (SRV-503). SRV-447, from
  an earlier branch, is questioned too (SRV-502).
- **Findings:** 1 Low-medium (SRV-502) and 4 Low (SRV-503 to SRV-506).
- **Simplification:** `search_nodes`' nested `attr` does what `sbs_xml.text_at` does.
- **Unspecified:** how `diff_graph` names a library call, by its path without the file today; whether `library("...")` takes the full definition that
  the summary prints.
- **Longest chain growing:** SRV-502, generation 5, whose fix is words only.
- **Checked and found fine:** the order of names in each place; every function callable; the events of six 3D functions; a failure half way; the cost
  without a library call; text written and compiled again; older lines of the summary, `diff_graph` and `search_nodes`; DECISIONS.md's entry.

### 2026-12-28: fifth round, the fourth round's fixes

- **Scope:** `git diff 38ff9507 ab01f405 -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer on Opus. No tests run. The lead settled both suspicions by reading. Not worth a fix: a text with two deleted function graphs, one of
  a name that the library has, which is told only once the other is corrected.
- **Not verified:** none.
- **Resolutions assessed:** SRV-502 to SRV-506. SRV-502 is questioned twice, both on its words.
- **Findings:** 2 Low (SRV-507, SRV-508).
- **Longest chain growing:** SRV-507 and SRV-508, generation 6. Their fix takes out what SRV-502's fix added.
- **Checked and found fine:** `CALL_OF` on each kind of name; the full definition in `library("...")` in each place that reads it; `_library_index`'
  values; the lines without a library function.

### 2026-12-28: sixth round, the entire branch against main again

- **Scope:** `git diff main...6a600182 -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`.
- **How:** two reviewers on Opus, the halves of the fourth round, asked for what an agent meets in ordinary use. No tests run. A runner measured one
  suspicion, settled as wrong: a variable written in one copy of an Iterate doesn't reach the next. It gave SRV-511.
- **Not verified:** none.
- **Not worth a fix:** a library file that can't be read once stays so until the server restarts.
- **Resolutions assessed:** SRV-502 to SRV-508 hold, but for one check of SRV-502 (TST-1541). SRV-493 is questioned (SRV-509).
- **Findings:** 5 Low (SRV-509 to SRV-511, TST-1541, TST-1542). **The reviews converge.**
- **Checked and found fine:** the refusals an agent meets; loops, `rand` and variables through the package's own function graphs; what a failed build
  leaves; the whole results of searches and descriptions; the three texts on library functions together; Windows paths in the product code.

---

## High

## Medium-high

## Medium

## Low-medium

- [x] **SRV-488 · An unknown function called with a named argument is refused for the wrong reason** · `mcp_server/function_compiler.py`, `_call` · confirmed · found 2026-12-28 by two reviewers (Sonnet)
  - **Defect.** The refusal of named arguments comes before the look for the name. `_named_function` gives None for an unknown name, so the call is
    refused with "names an argument: arguments are given by position", which is false for a library function.
  - **Scenario.** `library("3d_sdf_spher", p_input=float3($pos, 0))`, `smothstep(x=f, a=0, b=1)` and `library(oneminus, x=f)`: no one says that the
    name is unknown, and no near name is given.
  - **Fix.** Refuse the unknown name first, with the near names.
  - **Resolution: done**.
    - **Test:** `test_a_wrong_call_of_a_library_function_is_refused`, four new cases, each refused with the words on positions before.
    - **Cause:** `_call` looked at the keywords before it knew whether the name exists.
    - **Fix:** an unknown name is refused first, with the near names, then a named argument.
    - **Also covered:** `library("Sphere")` says "unknown function `Sphere` of Designer's library": "has no function" was untrue of the library files not read.

- [x] **SRV-489 · A result tells of the variables a library function writes only within the formula being built** · `mcp_server/library_functions.py`, `WRITTEN`, `_unwritten`, `shared_variables`; `mcp_server/server_tools/functions.py` · measured · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** The functions of one node's parameters, and those of an FX-Map's nodes, share the variables, in the order Designer computes them. A
    graph input is read first only in the formula being built.
  - **Scenario.** Measured (`temp/item166/.probes/review1/`). A function on `saturation` of an hsl node writes `p` (0.9): one on `luminosity` that
    reads the graph input `p` (0.2) gets 0.9, and a sphere there reads the written `p` where its result said "nothing writes p before it: it
    reads 0". The same between two parameters of a quadrant, and from a parent to its child. A Pixel Processor's `g(...) + p.x` gives the moved
    `p` once the function graph `g` is changed to call `3d_sdf_transform_offset`, until it is built again; the result names no caller, though
    `set_function`'s description says it names each whose variable gives another value.
  - **Fix.** Lines that are true in these cases, by their words where that is enough: "nothing in this function writes p", and what the node's or the
    FX-Map's other functions wrote. For a changed function graph, name the callers that read a graph input of a name it now writes.
  - **Resolution: done**.
    - **Test:** unit tests of the lines, and two live checks, `check_a_nodes_other_functions_read_what_one_wrote` and
      `check_a_changed_function_graph_writes_a_graph_inputs_name`, failing on the old lines and on the callers' missing one.
    - **Cause:** the lines spoke of the one formula, while Designer shares the variables more widely.
    - **Fix:** in words: "nothing in this function writes p before it: it reads what another function of this node or FX-Map wrote, or 0"; a line where a
      graph input has a written variable's name; and one that names the callers of a changed function graph.
    - **Also covered:** `set_function`'s docstring and GUIDE.md. The limit: only the writer's result tells of a graph input, not that of a reader built after it.
  - Questioned by SRV-496 and SRV-497 (2026-12-28)

- [x] **TST-1534 · A test of a graph input read before a loop passes without the reading** · `tests/unit/test_library_calls.py`, `test_a_graph_input_overwritten_is_read_before_a_loop_too` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** It looks at the one `get_float3` node of `p`, which is the same with and without the protection. No other test calls a library function
    inside a loop.
  - **Scenario.** `_save_the_overwritten` stops covering a loop's body: the second pass computes from the moved `p`, and no test fails.
  - **Fix.** Assert what the call inside the loop reads.
  - **Resolution: done**.
    - **Test:** `test_a_call_in_a_loop_reads_a_graph_input_overwritten_as_it_was_before_the_loop`, failing with loops skipped in a scratch patch.
    - **Cause:** the test looked at the node that is the same either way.
    - **Fix:** it asserts what the call inside the loop reads.
    - **Also covered:** none other.

- [x] **SRV-502 · The text of a lost call is said to make the call again, when it would call Designer's function of the same name** · `mcp_server/function_shown.py`, `shown`, `outdated_clause`; `mcp_server/fx_map_list.py`, `LOST_LINE` · confirmed · follows SRV-447, generation 5 · found 2026-12-28 by a reviewer (Opus)
  - **Defect.** A bare name that the package no longer has is now the library's, so the kept text compiles, and is given as the cure.
  - **Scenario.** The package's own `smoothstep(x, lo, hi)` is deleted by hand while a node calls it. `describe_graph` says "Given back, the text
    makes the call again". It then calls the library's `smoothstep(a, b, x)`, and the node draws something else.
  - **Fix.** Words only: when that text calls functions of the library, the line names them, and says that the package has none of that name.
  - **Resolution: done**.
    - **Test:** eight unit tests (`test_function_shown.py`, `test_fx_map_list.py`, `test_function_changes.py`), and live `check_a_deleted_functions_text_calls_what_it_names_now`: 2 of its 4 checks failed, and the text built again called the library's.
    - **Cause:** a bare name that the package no longer has is now the library's, so the kept text compiles.
    - **Fix:** the line names the library functions that the text calls more often than the nodes do (`Shown.librarys`): "unless that was of a function graph deleted since: the text calls smoothstep of Designer's library". The result of `changes` and an FX-Map's list say it too. Every other line is as before.
    - **Also covered:** the descriptions of `describe_graph` and `set_fx_map`. `node_stats`' line and GUIDE.md stay true.
  - Questioned by SRV-507 and SRV-508 (2026-12-28)
  - Questioned by TST-1541 (2026-12-28)

## Low

- [x] **SRV-490 · One library function that can't be read stops every formula** · `mcp_server/library_functions.py`, `library_functions`; `mcp_server/server_tools/functions.py`, `_callable` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** All functions are read for any formula. A type code not in `TYPES`, a function with no root node, a file a call goes to that is gone, or a
    file that isn't XML raises out of it.
  - **Scenario.** A later Designer adds one such function: `set_function("$pos.x")`, `set_fx_map` and a function's `describe_graph` fail with a bare `KeyError`.
  - **Fix.** Leave out the function that can't be read, and those that call it, and say so where a call asks for it.
  - **Resolution: done**.
    - **Test:** `test_a_call_of_a_function_that_cant_be_read_is_told_why` and
      `test_the_functions_that_can_be_read_are_called_whatever_others_and_files_cant`, failing with a parse error; a probe showed the `KeyError`s.
    - **Cause:** any error stopped the read of the whole library.
    - **Fix:** `Resource.unread` holds the reason, and a call that asks for the function gets it.
    - **Also covered:** a function that can't be read counts as one that may draw a `rand`.

- [x] **SRV-491 · A library file that is missing is told as a function the library lacks** · `mcp_server/library_functions.py`, `library_functions`; `mcp_server/function_compiler.py`, `_not_in_the_library` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** A file that isn't there is dropped without a word.
  - **Scenario.** `library("oneminus", x)` with no `functions.sbs` found: "Designer's library has no function `oneminus`".
  - **Fix.** Name the file and the folder it was looked for in.
  - **Resolution: done**.
    - **Test:** the second test of SRV-490, a missing `functions.sbs` in it.
    - **Cause:** a missing file was dropped.
    - **Fix:** one design with SRV-490: the file is kept as unread, and the refusal of an unknown function names it with its folder.
    - **Also covered:** files that aren't XML.
  - Questioned by SRV-500 (2026-12-28)

- [x] **SRV-492 · A package's function graph hides what the library functions it calls read** · `mcp_server/library_functions.py`, `_call_steps`, `shared_variables` · confirmed · found 2026-12-28 by two reviewers (Sonnet)
  - **Defect.** Its calls are taken to write first and to read nothing, while `shared_variables` promises a line for each function that reads a variable
    before anything wrote it.
  - **Scenario.** `a = g(); library("3d_sdf_transform_offset", 0.0, p_input=float3($pos, 0)) + a`, `g` calling a sphere without its `p_input`: no line, where
    the sphere called directly gets one.
  - **Fix.** Say the limit in the docstring, unless carrying the reads is as short.
  - **Resolution: done**.
    - **Test:** none: docstrings only.
    - **Cause:** the docstring promised more than an order that isn't known allows.
    - **Fix:** the docstrings of `_call_steps` and `shared_variables` say that these reads aren't told.
    - **Also covered:** none other.
  - Questioned by SRV-504 (2026-12-28)

- [x] **SRV-493 · A 3D function written by its bare name gets Python's syntax error** · `mcp_server/function_compiler.py` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** A name that begins with a digit isn't a name to Python's parser, and nothing says how to write it.
  - **Scenario.** `3d_sdf_sphere(0.3)`, what an agent tries first: "invalid decimal literal".
  - **Fix.** When the text calls a library function whose name a formula can't write, the refusal gives `library("3d_sdf_sphere", ...)`.
  - **Resolution: done**.
    - **Test:** `test_a_name_no_expression_can_write_is_refused_with_the_form_that_calls_it`, failing with Python's bare message.
    - **Cause:** the text never reached the compiler's own refusals.
    - **Fix:** the refusal adds `call it as library("3d_sdf_sphere", ...)`.
    - **Also covered:** names with brackets, and a guessed name that begins with a digit.
  - Questioned by SRV-498 (2026-12-28)
  - Questioned by SRV-509 (2026-12-28)

- [x] **SRV-494 · The description promises that a refusal lists the inputs that may be left out, and most don't** · `mcp_server/server_tools/functions.py`, `EXPRESSION`; `mcp_server/function_compiler.py`, `_takes` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** Only the refusal of a call that leaves out a needed input names them.
  - **Scenario.** `library("3d_sdf_sphere", 0.3, size=1)`: "takes 3 arguments (radius float, center_position float3, p_input float3)" reads as all three needed.
  - **Fix.** Say in what a function takes which inputs may be left out.
  - **Resolution: done**.
    - **Test:** the refusal cases with the new text, failing on the missing list.
    - **Cause:** only one refusal named them.
    - **Fix:** `_listed_inputs` says which may be left out, so every refusal that lists the inputs does.
    - **Also covered:** the description names those refusals exactly.

- [x] **TST-1535 · Nothing tests that two function graphs of one name in the package keep the library's from being called** · `tests/unit/test_library_calls.py`; `mcp_server/function_compiler.py`, `_named_function` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** The one refusal case of `near()` has a library without a `near`.
  - **Scenario.** Without `shared_refusal` in `_named_function`, a bare `near()` calls the library's, and no test fails.
  - **Fix.** A case with a `near` in the library too.
  - **Resolution: done**.
    - **Test:** the case itself, with a library function `near`, failing without `shared_refusal` in a scratch patch.
    - **Cause:** the test's library had none of that name.
    - **Fix:** as the test.
    - **Also covered:** none other.

- [x] **TST-1536 · GUIDE.md credits checks that don't measure what a graph input gives after a call** · `mcp_server/GUIDE.md`, Input values and function graphs · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** The checks go through the tools, which read the input first. None reads it as Designer gives it.
  - **Scenario.** A Designer that no longer overwrites it passes every check.
  - **Fix.** A raw build in the live check, or a narrower sentence. SRV-489's case, a changed function graph, measures it through the tools.
  - **Resolution: done**.
    - **Test:** `check_a_changed_function_graph_writes_a_graph_inputs_name` measures both halves of the sentence.
    - **Cause:** the tools read the input first.
    - **Fix:** as the test.
    - **Also covered:** none other.

- [x] **TST-1537 · What the server reads of loops, `rand` and Designer's variables is never compared with Designer** · `tests/test_all_tools/functions/library_calls.py`, `check_the_library_functions_read`; `tests/unit/test_library_functions.py` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** The live check compares names, inputs and output types only. The unit test's docstring says that it compares every function with what
    Designer gives.
  - **Scenario.** A `rand` missed by the reader: a formula that needs a steady value is accepted, and no check fails.
  - **Fix.** Compare them too, joined through the calls, and make the docstring say what is compared.
  - **Resolution: done**.
    - **Test:** `check_the_library_functions_read`, failing with each of the three blanked: 278 functions, 0 differ now.
    - **Cause:** it compared the signature only.
    - **Fix:** it compares loops, `rand` and Designer's variables too, joined through the calls.
    - **Also covered:** the unit test's docstring says what is compared.

- [x] **TST-1538 · An implicit `Any` in the live check** · `tests/test_all_tools/functions/library_calls.py`, `json.loads` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** The reply's type is `Any`, while its keys are known.
  - **Scenario.** mypy checks nothing done with it.
  - **Fix.** A `TypedDict`.
  - **Resolution: done**.
    - **Test:** types pass.
    - **Cause:** `json.loads` gives `Any`.
    - **Fix:** the reply has the server's own type, `_Callable`.
    - **Also covered:** none other.

- [x] **SRV-495 · `set_fx_map`'s description is wrong on what a pattern draws with a child below it** · `mcp_server/server_tools/fx_maps.py`, the last sentence of `fx_map`'s description · measured · found 2026-12-28 by the developer (Opus)
  - **Defect.** It says that a pattern of opacity 1 drew 1 at the root and 0.5 at depth 1. The check behind it (`fx_maps/checks.py`) measures
    depths 1 and 2 only with the patterns above drawing nothing.
  - **Scenario.** A root pattern of opacity 0.6 with a child that draws gave 0.3, in Designer and rendered, and 0.6 without the child (a live check
    of SRV-489, and a runner's probe, `temp/item166/.probes/review1/run2.log`). An agent that follows the sentence gets half of what it set.
  - **Fix.** Measure what the value depends on (the pattern's depth, the FX-Map's, a child that draws or not), then say it, with its check.
  - Note (2026-12-28): measured by a runner (`temp/item166/.probes/opacity/`). With h the node's `hurst` and D the greatest number of quadrants
    above any quadrant reached from the root, drawn or not, a pattern under d quadrants draws h^d / (1 + h + ... + h^D) of what its opacity
    gives. So at 1, as made, every pattern draws 1 / (D + 1). At 0 each drew in full.
  - **Resolution: done**.
    - **Test:** `check_what_an_fx_map_draws`, patterns at depths 0, 1 and 2 together: 0.333 each, where the old sentence gave 1, 0.5 and 0.333.
    - **Cause:** each depth had been measured alone, with nothing drawn above it.
    - **Fix:** the description gives the measured rule, and says that it doesn't hold at hurst 0, where each drew in full.
    - **Also covered:** the notes in `designer_helpers/fx_maps.py`. GUIDE.md and README.md make no such claim.

- [x] **SRV-496 · The line on a changed function graph's callers promises a fix that doesn't always work** · `mcp_server/library_functions.py`, `NOW_WRITTEN` · confirmed · follows SRV-489, generation 2 · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** It says that a caller reads the written value "until that function is given again". Given again, the caller reads its graph input
    first, which gives the written value where another function of the node or FX-Map wrote it before.
  - **Scenario.** An hsl node calls `g` on `saturation`, and on `luminosity` beside `p.x`. `g` is changed to write `p`. Both are given again, and
    `luminosity` still reads the written `p`.
  - **Fix.** Drop the promise: the line says what happens, not a cure.
  - **Resolution: done**.
    - **Test:** `test_the_callers_of_a_function_graph_that_now_writes_a_variable_are_named` and the live check of the callers, on the old words.
    - **Cause:** the line promised a cure that holds only where no other function writes first.
    - **Fix:** "g now writes p, and X calls it. Read there, the graph input p can give the value written."
    - **Also covered:** `set_function`'s docstring.

- [x] **SRV-497 · The same line names callers that nothing can happen to** · `mcp_server/library_functions.py`, `overwritten_by_callers`; `mcp_server/server_tools/functions.py` · confirmed · follows SRV-489, generation 2 · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** It names each function that calls the changed one, whether or not its graph has an input of a written name.
  - **Scenario.** A function graph is changed to call `3d_sdf_sphere`: the result names its callers for `v_color` to `v_id`, in a graph with no such
    input, and an agent builds each again for nothing.
  - **Fix.** Name only those whose graph has an input of such a name.
  - **Resolution: done**.
    - **Test:** the same unit test, a caller whose graph has no such input, and three of what the read gives, failing on the missing field.
    - **Cause:** `reaching` didn't say which inputs a caller's graph has.
    - **Fix:** one new field, `inputs`: only callers with an input of such a name are named, with only those names.
    - **Also covered:** none other.

- [x] **SRV-498 · The hint on a name no formula can write leaves out the package's own function graphs** · `mcp_server/function_compiler.py`, `_in_full` · confirmed · follows SRV-493, generation 2 · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** It looks at the library's names only.
  - **Scenario.** The user copies `3d_sdf_sphere` into their package, keeps the name and edits it. An agent writes `3d_sdf_sphere(...)`, follows the
    hint, and Designer's own function is called, not the user's.
  - **Fix.** Where the package has a function graph of that name, say that no expression can call it.
  - **Resolution: done**.
    - **Test:** `test_a_name_no_expression_can_write_is_the_packages_function_graph_first`, four cases sent to `library()`.
    - **Cause:** `_in_full` looked at the library only.
    - **Fix:** the package's function graphs come first, with the refusal such a name gets already.
    - **Also covered:** names with a digit first, and with brackets.
  - Questioned by SRV-503 (2026-12-28)

- [x] **SRV-499 · The texts say that `search_nodes` finds the library's functions, and 56 of the 278 are never listed** · `mcp_server/server_tools/discovery.py`, `search_nodes`; `mcp_server/server_tools/functions.py`, `EXPRESSION`; `mcp_server/GUIDE.md` · confirmed · found 2026-12-28 by two reviewers (Sonnet)
  - **Defect.** Hidden functions are left out whatever `include_hidden` says, and no text says so but that parameter's.
  - **Scenario.** An agent searches for `circle`, gets no function though `2d_sdf_circle` can be called, and writes its own.
  - **Fix.** `include_hidden` lists them too, marked as hidden, and a search without it says how many match, as for graphs (the lead).
  - **Resolution: done**.
    - **Test:** `test_the_functions_that_the_library_hides_are_counted_or_listed_as_hidden` (`test_search.py`), and two live checks of `discovery`, failing on the missing lines.
    - **Cause:** the loop left hidden functions out before it matched them.
    - **Fix:** `include_hidden` lists them, marked "(hidden in the library)". Without it, each search that matches some says how many, beside results too: a fifth of the functions are hidden, where half the graphs are (SRV-58).
    - **Also covered:** `describe_node` marked them already; a live check holds it now. Measured on the way: `Ln` gives ln(a) / e, and `2d_sdf_circle` never reads its `position` (GUIDE.md, and the live case `hidden`).

- [x] **SRV-500 · A search that finds nodes doesn't say that a function file couldn't be read** · `mcp_server/server_tools/discovery.py`, `search_nodes`; `mcp_server/designer_helpers/library.py`, `_library_function` · confirmed · follows SRV-491, generation 2 · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** The files not read are named only when a function or nothing matches. `describe_node` and `add` say nothing of them.
  - **Scenario.** A later Designer's `functions.sbs` can't be read: a search for `ease` that matches a node lists it, and no word tells that the
    functions are missing. `describe_node('ease_in_quad')` says that there is no such node.
  - **Fix.** Name the files in each search. In the helper only if it takes a line.
  - **Resolution: done**.
    - **Test:** `test_a_function_or_a_file_that_cant_be_read_stops_no_search`, a search that finds nodes only.
    - **Cause:** the files were named only when a function matched, or no node did.
    - **Fix:** each search names them.
    - **Also covered:** the helper stays as it is: a refusal keeps only its last line, so the files would have to go through its text. Its docstring says that `search_nodes` names them.

- [x] **SRV-501 · A docstring names the wrong file for what prints `LIBRARY_FUNCTION=`** · `mcp_server/library_listing.py` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** It names `designer_helpers/library.py`. `describe.py`, `_name_library_function`, prints it.
  - **Scenario.** Whoever changes the keys looks in the wrong file.
  - **Fix.** Name the right one.
  - **Resolution: done**.
    - **Test:** none, a docstring.
    - **Cause:** written before the print moved.
    - **Fix:** it names `designer_helpers/describe.py`.
    - **Also covered:** the other docstrings that name what prints or reads such a line: all right.

- [x] **HLP-478 · What the helper prints of a library function has no type of its own** · `mcp_server/designer_helpers/describe.py`, `_name_library_function` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** A plain dict of joined value types, where the server reads it as `FunctionNamed`.
  - **Scenario.** A key changed on one side only passes the type check.
  - **Fix.** A `TypedDict` of the same keys.
  - **Resolution: done**.
    - **Test:** `test_the_library_function_is_printed_as_the_server_reads_it` (`test_library_subfolders.py`), failing on the missing class.
    - **Cause:** nothing tied the printed keys to the server's type.
    - **Fix:** `_FunctionNamed`, a `TypedDict`, compared with the server's.
    - **Also covered:** five older prints have no named type either; this branch didn't touch them.

- [x] **TST-1539 · No unit test sees a function graph called only from another graph listed as uncalled** · `tests/unit/test_describe_summary.py`; `mcp_server/designer_helpers/describe_summary.py` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** The other graph of the test calls a library function only. A live check covers it.
  - **Scenario.** `| elsewhere` is dropped from the call of `_uncalled_line`, and every unit test passes.
  - **Fix.** Let that graph call one of the package's function graphs too.
  - **Resolution: done**.
    - **Test:** `test_a_summary_gives_its_lines_in_order`, whose other graph calls a function graph of the package too. Without `| elsewhere` it failed, listing `f_elsewhere`.
    - **Cause:** the other graph called a library function only.
    - **Fix:** as the test.
    - **Also covered:** none other.

- [x] **TST-1540 · A live case calls a visible function a hidden one** · `tests/test_all_tools/functions/library_calls.py`, `hash` · confirmed · found 2026-12-28 by the developer (Opus)
  - **Defect.** Its label says that Designer's library hides `functions_hash.sbs`. None of its 7 functions is hidden.
  - **Scenario.** A reader takes hidden functions for covered live.
  - **Fix.** Put the label right.
  - **Resolution: done**.
    - **Test:** the live case `hidden`, two functions the library hides, computed in Designer and cooked.
    - **Cause:** the label was a guess.
    - **Fix:** "a function of functions_hash.sbs".
    - **Also covered:** no other label says hidden.

- [x] **SRV-503 · The hint to write `library("...")` fires on a name that only ends with a library function's** · `mcp_server/function_compiler.py`, `_in_full` · confirmed · follows SRV-498, generation 3 · found 2026-12-28 by a reviewer (Opus)
  - **Defect.** It looks for the name followed by a bracket anywhere in the text, where `DIGIT_FIRST` asks for a boundary before it.
  - **Scenario.** `my_3d_sdf_sphere(f) + 2 f`, a function graph of the package and a typo: the refusal says to call `library("3d_sdf_sphere", ...)`.
  - **Fix.** The same boundary.
  - **Resolution: done**.
    - **Test:** rows in `test_library_calls.py`: two names that end with a library function's, and a space before the bracket.
    - **Cause:** a search for the name anywhere in the text.
    - **Fix:** one expression, `CALL_OF`, for both searches.
    - **Also covered:** none other. `library("...")` takes the full definition that the summary prints now, with its row.

- [x] **SRV-504 · A docstring doesn't say that a write on one side of a condition counts as made** · `mcp_server/library_functions.py`, `_events`, `shared_variables` · confirmed · follows SRV-492, generation 2 · found 2026-12-28 by a reviewer (Opus)
  - **Defect.** It promises a line for each function that reads a variable before anything wrote it. Both sides of a condition are walked as one.
  - **Scenario.** A transform on one side of `if`, then a sphere without its `p_input`: no line says that it may read anything.
  - **Fix.** Say so. Following each side apart isn't worth its code.
  - **Resolution: done**.
    - **Test:** none, docstrings.
    - **Cause:** the limit wasn't written down.
    - **Fix:** both say that a write on either side of a condition counts as made.
    - **Also covered:** none other.

- [x] **SRV-505 · Two docstrings say that a formula calls the package's function graphs only** · `mcp_server/server_tools/functions.py`, `_Resource`; `mcp_server/server_tools/fx_maps.py`, `_compiled` · confirmed · found 2026-12-28 by a reviewer (Opus)
  - **Defect.** Both hold the library's too now.
  - **Scenario.** Whoever changes `_callable` takes `calls` for the package's.
  - **Fix.** Name both.
  - **Resolution: done**.
    - **Test:** none, docstrings.
    - **Cause:** written before the library's functions were added.
    - **Fix:** both name the library's too.
    - **Also covered:** `fx_map_list.written`, the same.

- [x] **SRV-506 · `describe_node` promises the variables that a library function reads, and leaves out those it tests first** · `mcp_server/server_tools/discovery.py`, `describe_node`; `README.md` · confirmed · found 2026-12-28 by a reviewer (Opus)
  - **Defect.** A variable read only where `isdefined` finds it isn't told, as `library_functions.py` says.
  - **Scenario.** `describe_node('intersect_sphere')` says that it writes `v_object_id`, not that it reads it when another call wrote it.
  - **Fix.** Narrow both sentences.
  - **Resolution: done**.
    - **Test:** none, words.
    - **Cause:** the sentence promised more than `library_functions.py` gathers.
    - **Fix:** "the variables it writes, and those it reads without testing them first", in the tool and in README.md.
    - **Also covered:** `set_function`'s description, the same.

- [x] **SRV-507 · The line on a lost call gives a false reason for a call written `library("ease", ...)`** · `mcp_server/function_shown.py`, `shown`, `LIBRARYS` · confirmed · follows SRV-502, generation 6 · found 2026-12-28 by a reviewer (Opus)
  - **Defect.** `called_bare` asks whether a name alone would reach the library, not whether the text wrote the name alone.
  - **Scenario.** `library("ease", f)`, its call lost: the line says that the text calls Designer's `ease` "as the package has no function graph named so".
    It would call it all the same if the package had one.
  - **Fix.** One sentence that is true in every case, and no naming: given back, the text calls what has that name now, the package's function graph or else the library's. It takes out `Shown.librarys`, `LIBRARYS`, `IF_LIBRARYS`, `CALLED` and `_calls` (the lead: a chain this long asks for less code, not for more words).
  - **Resolution: done**.
    - **Test:** the tests of SRV-502 on the new words: 2 unit tests and 2 live results failed on them.
    - **Cause:** `Shown.librarys` guessed what the text had meant, from what a name alone would reach.
    - **Fix:** one sentence, `CALLS_NOW`, for every lost call: "the text calls what it names now, in the package or in Designer's library". The code that named the functions is out.
    - **Also covered:** `describe_graph`, an FX-Map's list and `changes` share the sentence.

- [x] **SRV-508 · The result of `changes` puts the library's call in the past** · `mcp_server/function_changes.py`, `CALLED` · confirmed · follows SRV-502, generation 6 · found 2026-12-28 by a reviewer (Opus)
  - **Defect.** "before these changes, its text called smoothstep of Designer's library" is what the function calls from now on.
  - **Scenario.** The package's own `smoothstep` is deleted by hand, and an agent changes the text without reading it first: it takes the line for old
    news, and the node draws something else.
  - **Fix.** That of SRV-507, in the line that `changes` prints on such a text.
  - **Resolution: done**.
    - **Test:** `test_function_changes.py` and the live check of the deleted `smoothstep`, on the new words.
    - **Cause:** the line spoke of the text before the changes.
    - **Fix:** `changes` adds, only for a lost call: "A call in the old nodes found no function graph", then the same sentence.
    - **Also covered:** `set_fx_map`'s `changes`, which prints the same line.

- [x] **SRV-509 · `library(3d_sdf_sphere, 0.3)`, without its quotes, gets Python's bare error** · `mcp_server/function_compiler.py`, `_in_full` · confirmed · follows SRV-493, generation 2 · found 2026-12-28 by a reviewer (Opus)
  - **Defect.** The hint looks for such a name before a bracket. Here a comma follows it.
  - **Scenario.** "column 9: invalid decimal literal", where `library(oneminus, f)` is told to put the name in quotes. The names that need
    `library()` are those without the hint.
  - **Fix.** Find such a name right after `library(` too, with the same hint.
  - **Resolution: done**.
    - **Test:** rows in `test_library_calls.py`, which got Python's error and no hint.
    - **Cause:** the search asked for a bracket after the name.
    - **Fix:** `_in_full` also looks right after `library(`, with the same hint. There the name is the library's, whatever the package has.
    - **Also covered:** names with brackets. Of the 59 names no formula can write, 58 get this hint, and `Discrete_[A,B]` an older one that also asks for quotes.

- [x] **SRV-510 · `search_nodes` doesn't know the groups that Designer's library shows its functions in** · `mcp_server/server_tools/discovery.py`, `search_nodes`; `mcp_server/library_functions.py`, `LibraryText` · confirmed · found 2026-12-28 by a reviewer (Opus)
  - **Defect.** They are the files' `tags`, which nothing reads. The search reads the path in the file, often another: 8 functions are in
    Comparison and 13 in Conversion, and neither word is in their paths.
  - **Scenario.** `comparison` lists a few graphs, or says that no function matches. The docstring promises a match by group.
  - **Fix.** Read the tags, and search them.
  - **Resolution: done**.
    - **Test:** `test_search.py`, `test_library_listing.py`, and the live query `comparison`, which found no function.
    - **Cause:** nothing read the tags.
    - **Fix:** `LibraryText.group`, which `search_nodes` searches.
    - **Also covered:** `describe_node` and the listings show no group: left so.

- [x] **SRV-511 · The guide says that the functions of an FX-Map's nodes share their variables, and they do so downward only** · `mcp_server/GUIDE.md`, A function's own variables; `mcp_server/library_functions.py`, docstring · measured · found 2026-12-28 by the runner (Opus)
  - **Defect.** A `p` written by a parent reached its child (0.9), and one written by an Iterate's `numberadded` its copies. It reached neither a
    sibling, nor the next copy, nor the same node under another parent (0.2 each, the graph input's own).
  - **Scenario.** An agent has one quadrant set a variable for its sibling to read, and reads 0.
  - **Fix.** Say so in both, in a few words, with a "designer facts" check of a child and a sibling.
  - **Resolution: done**.
    - **Test:** live `check_a_nodes_other_functions_read_what_one_wrote`, with a child that writes and a sibling that reads: the sibling read the parent's value, not its sibling's.
    - **Cause:** only a parent and its child had been measured.
    - **Fix:** GUIDE.md, in Functions and in FX-Maps, and the docstring say that it goes downward only.
    - **Also covered:** `function_compiler.py`, `_kept`, and two docstrings of tests said the same.

- [x] **TST-1541 · The live check that a text built again calls the library's function passes when no call is made** · `tests/test_all_tools/functions/library_calls.py`, `CALLS_THE_LIBRARYS` · confirmed · follows SRV-502, generation 6 · found 2026-12-28 by a reviewer (Opus)
  - **Defect.** It expects a black map, and a call that finds no function graph gives a black one too.
  - **Scenario.** The call stays lost, and the check passes.
  - **Fix.** Arguments for which the library's function gives other values, or drop that last check.
  - **Resolution: done**.
    - **Test:** the call left lost, the old check passed and the new one failed.
    - **Cause:** the arguments gave 0 everywhere.
    - **Fix:** `smoothstep(0, 1, $pos.x)`, whose curve isn't black.
    - **Also covered:** none other.

- [x] **TST-1542 · Three unit tests expect a path joined with `/`, and would fail on Windows** · `tests/unit/test_library_functions.py`, `NO_FILE`; `tests/unit/test_search.py` · confirmed · found 2026-12-28 by two reviewers (Opus)
  - **Defect.** The code joins it with `os.path.join`.
  - **Scenario.** The unit suite on Windows: three failures, though the tools are right.
  - **Fix.** `os.path.join` in the tests.
  - **Resolution: done**.
    - **Test:** the three tests with `os.path.join` made to give another text: they failed.
    - **Cause:** written for macOS.
    - **Fix:** `os.path.join` in the expected texts. Not run on Windows.
    - **Also covered:** none other.
