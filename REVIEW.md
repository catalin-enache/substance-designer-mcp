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

**Last used:** PLG-45, SRV-426, HLP-423, INS-94, TST-1441, AGT-158.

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
| Medium | 0 | 3 |
| Low-medium | 0 | 13 |
| Low | 0 | 46 |
| **Total** | **0** | **62** |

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
| 2026-12-22, `while` and lists measured | Opus (developer) | 1 | 0 | 0 | 214,095 | 72 min |
| 2026-12-22, loops built | Opus (developer) | 1 | 0 | 0 | 306,015 | 29 min |
| 2026-12-22, the first review (loops) | Sonnet | 2 | 5 [5 Low] | 5 [5 Low] | 431,142 | 10 min |
| 2026-12-22, the first review (loops) | settling | 1 | 0 | 0 | 193,398 | 5 min |
| 2026-12-22, the first review's fixes | Opus (developer) | 1 | 1 [1 Low] | 1 [1 Low] | 201,684 | 17 min |
| 2026-12-22, the second review (the loops' fixes) | Sonnet | 1 | 1 [1 Low] | 1 [1 Low] | 191,452 | 8 min |
| 2026-12-22, SRV-397 and SRV-398 fixed, lists built | Opus (developer) | 1 | 0 | 0 | 236,851 | 32 min |
| 2026-12-22, the third review (lists) | Sonnet | 2 | 5 [5 Low] | 5 [5 Low] | 420,484 | 9 min |
| 2026-12-22, the third review's fixes | Opus (developer) | 1 | 0 | 0 | 341,506 | 23 min |
| 2026-12-22, the fourth review (the lists' fixes) | Sonnet | 1 | 3 [3 Low] | 3 [3 Low] | 195,833 | 7 min |
| 2026-12-22, the fourth review, with step 4's probes | settling | 1 | 0 | 0 | 272,298 | 14 min |
| 2026-12-23, the fourth review's fixes, the text kept with every function | Opus (developer) | 1 | 1 [1 Low] | 1 [1 Low] | 158,402 | 38 min |
| 2026-12-23, the fifth review (the text kept with every function) | Sonnet | 2 | 7 [1 Low-medium, 6 Low] | 7 [1 Low-medium, 6 Low] | 500,960 | 9 min |
| 2026-12-23, the fifth review's fixes | Opus (developer) | 1 | 1 [1 Low-medium] | 1 [1 Low-medium] | 207,834 | 25 min |
| 2026-12-23, SRV-405, a refusal | Opus (developer) | 1 | 0 | 0 | 191,077 | 16 min |
| 2026-12-23, SRV-405, variables named after the text | Opus (developer) | 1 | 0 | 0 | 48,348 | 31 min |
| 2026-12-23, the sixth review (the kept text's fixes) | Sonnet | 1 | 0 | 0 | 232,603 | 9 min |
| 2026-12-23, unused names warned | Opus (developer) | 1 | 0 | 0 | 169,951 | 24 min |
| 2026-12-23, the seventh review (unused names) | Sonnet | 1 | 2 [2 Low] | 2 [2 Low] | 214,026 | 9 min |
| 2026-12-23, the seventh review's fixes | Opus (developer) | 1 | 0 | 0 | 42,859 | 5 min |
| 2026-12-23, the eighth review (the entire branch) | Opus | 3 | 10 [1 Medium, 3 Low-medium, 6 Low] | 10 [1 Medium, 3 Low-medium, 6 Low] | 967,153 | 9 min |
| 2026-12-23, the eighth review (the entire branch) | settling | 1 | 0 | 0 | 165,113 | 4 min |
| 2026-12-23, the eighth review's fixes | Opus (developer) | 1 | 0 | 0 | 84,339 | 53 min |
| 2026-12-23, the ninth review (the eighth's fixes) | Opus | 1 | 3 [2 Low-medium, 1 Low] | 3 [2 Low-medium, 1 Low] | 317,165 | 6 min |
| 2026-12-23, the ninth review (the eighth's fixes) | settling | 1 | 1 [1 Medium] | 1 [1 Medium] | 288,946 | 28 min |
| 2026-12-23, the ninth review's fixes | Opus (developer) | 1 | 1 [1 Medium] | 1 [1 Medium] | 287,727 | 64 min |
| 2026-12-23, the tenth review (the ninth's fixes) | Opus | 1 | 3 [1 Low-medium, 2 Low] | 3 [1 Low-medium, 2 Low] | 273,152 | 5 min |
| 2026-12-23, the tenth review (the ninth's fixes) | settling | 1 | 0 | 0 | 178,309 | 3 min |
| 2026-12-23, the tenth review's fixes | Opus (developer) | 1 | 0 | 0 | 162,780 | 18 min |
| 2026-12-23, the eleventh review (the tenth's fixes) | Opus | 1 | 0 | 0 | 184,105 | 3 min |
| 2026-12-23, the twelfth review (the entire branch) | Opus | 3 | 6 [3 Low-medium, 3 Low] | 6 [3 Low-medium, 3 Low] | 875,577 | 8 min |
| 2026-12-23, the twelfth review (the entire branch) | settling | 1 | 0 | 0 | 250,852 | 9 min |
| 2026-12-23, the twelfth review's fixes | Opus (developer) | 1 | 1 [1 Low] | 1 [1 Low] | 326,041 | 74 min |
| 2026-12-23, the thirteenth review (the twelfth's fixes) | Opus | 1 | 2 [2 Low] | 2 [2 Low] | 247,264 | 4 min |
| 2026-12-23, the thirteenth review's fixes | Opus (developer) | 1 | 0 | 0 | 172,073 | 13 min |
| 2026-12-23, the fourteenth review (the entire branch) | Opus | 3 | 4 [4 Low] | 4 [4 Low] | 721,396 | 9 min |
| 2026-12-23, the fourteenth review's fixes | Opus (developer) | 1 | 0 | 0 | 356,735 | 29 min |
| 2026-12-23, the fifteenth review (the fourteenth's fixes, SRV-423) | Opus | 1 | 3 [1 Low-medium, 2 Low] | 3 [1 Low-medium, 2 Low] | 283,921 | 5 min |
| 2026-12-23, the fifteenth review's fixes | Opus (developer) | 1 | 0 | 0 | 182,320 | 13 min |
| 2026-12-23, the sixteenth review (the fifteenth's fixes) | Opus | 1 | 0 | 0 | 181,687 | 3 min |
| **Total** | | **49** | **60 [3 Medium, 12 Low-medium, 45 Low]** | **60 [3 Medium, 12 Low-medium, 45 Low]** | **11,277,473** | **752 min** |

## Review log

### 2026-12-22: loops in `set_function` and `set_fx_map` (branch `pixel-processor`, PLAN.md step 2)

- **Scope:** `git diff 251605f e95d955 -- . ':(exclude)PLAN.md'`.
- **How:** two Sonnet reviewers: the compiler and its unit tests; the live checks, tool descriptions and docs. No tests run. The lead compiled the
  formulas of SRV-395 and SRV-396, and a runner probed four cases in a hidden Designer (`r1_review.py`, outside git): a function graph without a loop,
  called in a loop with an argument that changes each pass, gave the right sum (0.5, cooked too), so that suspicion is dropped; loops in a Value
  Processor and in a Levels' `leveloutlow` gave 0.4 as they should; `newProperty('total.1')` on a compositing graph gave the id `total_1`; the
  shared-node case gave 0.1 six times of six, its loop making no pass.
  Not worth a fix: a function graph duplicated or renamed by hand keeps its loop variables' old prefix; no upper limit on N (60,000 passes at 2048 px took
  2 s); `for i in range(3):  #sum` gives "unexpected indent". Left for PLAN.md step 4: a snapshot's diff lists a loop's own variables among a
  function's reads.
- **Not verified:** none.
- **Resolutions assessed:** none in the diff.
- **Findings:** HLP-412 (Low-medium, older than the branch), SRV-395, SRV-396, TST-1424, TST-1425, TST-1426 (Low). No chain.
- **Checked and found fine:** no formula found that breaks the rules of the `while` node or gives another value than Python's beyond what the docs say;
  formulas without a loop compile as before; the variables' names can't meet an input's; every Python value of `loops.py` recomputed by hand; every
  item of the step has a check or a line.

### 2026-12-22: the fixes of the loops' first review

- **Scope:** `git diff c2fb816 ff730ee -- . ':(exclude)PLAN.md'`.
- **How:** one Sonnet reviewer, no tests run. The lead compiled SRV-398's formulas. Not worth a fix: `i += 1` after `i`'s own loop gets a hint refused in turn, whose message then says why.
- **Not verified:** none.
- **Resolutions assessed:** HLP-412, SRV-395, SRV-396, TST-1424, TST-1425 and TST-1426 hold; SRV-395 is questioned by SRV-398.
- **Findings:** SRV-398 (Low). The longest chain is at generation 2.
- **Unspecified:** the default label of an exposed input comes from the id asked for, not the one Designer made ("Total.1" for `total_1`). Left as it is: a label may hold a dot.
- **Checked and found fine:** no code reads the asked id or name after `expose` or `create_graph`; the hints for counters, inputs, `$pos` and names of outer bodies.

### 2026-12-22: lists in `set_function` and `set_fx_map` (PLAN.md step 3)

- **Scope:** `git diff 1874241 344c51e -- . ':(exclude)PLAN.md'`.
- **How:** two Sonnet reviewers: the compiler and its unit tests; the live checks, tool descriptions and docs. No tests run. The lead compiled the formulas of SRV-399 to SRV-401 and read the lines of the others; no
  probe was needed. Known and left out of the review: two cases where an index below 0 gives the last item, a decision asked of the user.
- **Not verified:** none.
- **Resolutions assessed:** SRV-397 and SRV-398 hold.
- **Findings:** SRV-399 (the lead's), SRV-400, SRV-401, TST-1427, TST-1428, TST-1429, all Low. No chain grew.
- **Checked and found fine:** no list formula found that breaks the rules of the `while` node or picks another item than Python in range; the tree at sizes that aren't powers of 2; an item keeps its value when a loop
  changes the name it read; formulas without a list compile as before; the loops' checks weren't weakened by the move to `cases.py`; the speed figures match the saved timings.

### 2026-12-22: the fixes of the lists' first review

- **Scope:** `git diff 8b986c8 34831ab -- . ':(exclude)PLAN.md'`.
- **How:** one Sonnet reviewer, no tests run. The lead compiled SRV-402's formulas. A runner measured `int(g)` of a float input of -5, which settled the first suspicion, "the guide's advice gives 0", as wrong: the
  sentence beside it was (TST-1430). Not worth a fix: an int above 2147483647 added to an index.
- **Not verified:** none.
- **Resolutions assessed:** SRV-400, SRV-401, TST-1427 and TST-1428 hold; SRV-399 holds for `+`, `-` and `*` (SRV-402); TST-1429 but for two sentences (TST-1430, TST-1431).
- **Findings:** SRV-402, TST-1430, TST-1431 (Low). The longest chain is at generation 2.
- **Checked and found fine:** no formula that compiled before compiles to other nodes; the numbers computed match Python's; `samples` and `variables` match the nodes kept, function graphs called included.

### 2026-12-23: the text kept with every function (PLAN.md step 4), and the lists' last fixes

- **Scope:** `git diff 1343bd2 5c89966 -- . ':(exclude)PLAN.md'`.
- **How:** two Sonnet reviewers, one on the code and one on the tests and docs, no tests run. The lead read the lines quoted; an earlier probe (`h1_text_kept.py`) settled HLP-413. Not worth a fix: a control character in a text, which
  saving drops; a note typed inside the tool's own comment, which the next build replaces; a function whose output node was removed, whose text isn't mentioned.
- **Not verified:** none.
- **Resolutions assessed:** SRV-402 and TST-1431 hold; TST-1430 but for one sentence (TST-1435).
- **Findings:** HLP-413 (Low-medium), SRV-403, SRV-404, HLP-414, TST-1432 to TST-1435 (Low). The longest chain is at generation 3. **Suggested order:** HLP-413, SRV-403, SRV-404, then the rest.
- **Checked and found fine:** no outdated text that computes something else can be shown; every build goes through `_keep_text`; `same_function` compares definitions, types, constants and inputs from the output; `diff_graph`,
  `arrange_graph` and whole-graph listings leave the comments alone; the live check covers all five kinds of function for reopening, a change by hand, Undo and a render.

### 2026-12-23: the fixes of the kept text's review

- **Scope:** `git diff 73b05d0 fd55bac -- . ':(exclude)PLAN.md'`.
- **How:** one Sonnet reviewer, no tests run. Its one suspicion, that saving might change a text and so the hash in a loop's variables, was settled as wrong from the developer's probe (`j4_text_as_given.py`): CRLF, tabs, blank ends and odd
  signs come back unchanged after saving, closing and loading. A control character, which saving drops, now hides the text of a function graph holding a loop: not worth a fix.
- **Not verified:** none.
- **Resolutions assessed:** HLP-413, HLP-414, SRV-403, SRV-404, SRV-405 and TST-1432 to TST-1435 hold.
- **Findings:** none. No chain is growing.
- **Checked and found fine:** a rebuild neither doubles nor misplaces a user's comment; nothing relies on the old names; the lines on an outdated text read as facts about it; no older check was weakened.

### 2026-12-23: a name bound but never used, warned of (PLAN.md step 5)

- **Scope:** `git diff eb07ebd 2340628 -- . ':(exclude)PLAN.md'`.
- **How:** one Sonnet reviewer, no tests run. The lead compiled ten examples and SRV-406's.
- **Not verified:** none.
- **Resolutions assessed:** none in the diff.
- **Findings:** SRV-406, SRV-407 (Low). No chain is growing.
- **Checked and found fine:** no name the result needs can be judged unused; the second compile can't refuse or type a name otherwise; the kept text matches the nodes on reading back; lines and columns are those of the text given; nothing
  says any more that such a name is refused.

### 2026-12-23: the entire branch, first Opus round

- **Scope:** `git diff main...4a74521`, without PLAN.md and REVIEW.md.
- **How:** three Opus reviewers, by area: the compiler; the server tools and helpers; the live tests and docs. No tests run. The lead compiled SRV-409's formulas; a runner probed SRV-408, SRV-410 and a counter below 0.
- **Settled as wrong:** a loop's counter below 0 cast to a float, or in `%`, `abs`, `*`, `/`, is right (the guide says so with TST-1437). **Not worth a fix:** `remove_graph_input` taking a function whose text holds more than its one node
  for a plain exposure; `i ** 2`, whose hint leads to the right form in two steps.
- **Not verified:** none.
- **Resolutions assessed:** all hold by reading, but for SRV-397's "Also covered" (SRV-409) and SRV-405 beyond function graphs (SRV-408).
- **Findings:** SRV-408 (Medium); SRV-409 to SRV-411 (Low-medium); HLP-415, SRV-412, SRV-413, TST-1436 to TST-1438 (Low). **Suggested order:** as listed. The longest chain is at generation 2.
- **Simplifications:** the second compile could go if unused steps were built; not worth it, as they would run in every pass.
- **Checked and found fine:** the expected value of every loop, list, kept-text and unused-name case, worked out by hand; no loop or list formula breaks the `while` node's rules inside one function; every build path keeps the text; the
  Undo step holds the whole build; no check depends on another's state.

---

### 2026-12-23: the fixes of the first Opus round

- **Scope:** `git diff 6997a6e 59e9d18`, without PLAN.md.
- **How:** one Opus reviewer, no tests run. The lead compiled SRV-414's formulas; a runner measured loops on 21 parameters of ordinary nodes and calls to function graphs, and found HLP-416 on the way.
- **Settled as wrong:** none. **Not worth a fix:** `diff_graph` calls a looping function changed when only a comment of its text was, as its names hold the text's hash.
- **Not verified:** none.
- **Resolutions assessed:** SRV-408, SRV-411 to SRV-413, HLP-415 and TST-1436 to TST-1438 hold; SRV-409 is questioned by SRV-414 and SRV-415, SRV-410 by SRV-416.
- **Findings:** HLP-416 (Medium), SRV-414 and SRV-416 (Low-medium), SRV-415 (Low). **Suggested order:** as listed. The longest chain is at generation 3 (SRV-397, SRV-409, SRV-414), ended by a simpler design.
- **Checked and found fine:** the names' hash in every kind of function; a refused text shown under its reason; the expected values of the new live checks, worked out by hand; the guide's new lines.

### 2026-12-23: the fixes of the ninth review

- **Scope:** `git diff 53a392c 07794af`, without PLAN.md.
- **How:** one Opus reviewer, no tests run. The lead compiled SRV-418's formulas; a runner settled the four suspicions on Designer (`s1_review.py`).
- **Settled as wrong:** putting the default back deletes a user's empty function with their comment: the comment and a frame stayed, whether the parameter held its default or 0.3 before. **Not worth a fix:** none.
- **Not verified:** none.
- **Resolutions assessed:** HLP-416, HLP-417 and SRV-415 hold; SRV-414 is questioned by SRV-418, SRV-416 by SRV-417.
- **Findings:** SRV-417 (Low-medium), SRV-418 and TST-1439 (Low). **Suggested order:** as listed. The longest chain is at generation 4 (SRV-397, SRV-409, SRV-414, SRV-418), which now changes a few words only.
- **Checked and found fine:** the one place functions are made; the refusal before a crash; `LOOPLESS`, the guide's list and the check's scenes agree; the new checks rely on nothing another left.

### 2026-12-23: the fixes of the tenth review

- **Scope:** `git diff 2700750 5b58cbe`, without PLAN.md.
- **How:** one Opus reviewer, no tests run. The lead read the lines quoted.
- **Not worth a fix:** a loop left unused in a function graph edited by hand counts as its loop, so a call on a parameter that loses loops is refused, with the reason: rare, and the function graph's other readings count unused nodes too.
- **Not verified:** none.
- **Resolutions assessed:** SRV-417, SRV-418 and TST-1439 hold.
- **Findings:** none. No chain grows: the longest stopped at generation 4.
- **Checked and found fine:** every reader of a function graph's variables, now Designer's own names only; each new test would fail without its fix.

### 2026-12-23: the entire branch, second Opus round

- **Scope:** `git diff main...fa22c0d`, without PLAN.md and REVIEW.md.
- **How:** three Opus reviewers, by area, as in the first round. No tests run. The lead compiled SRV-419's and SRV-422's texts; a runner measured the rest on Designer (`t1_branch.py` and the probes beside it).
- **Settled as wrong:** none. **Not worth a fix:** the hints of a comparison and of an `if` lose the parentheses around a conditional operand; `apply_edits` deletes a node's comments without a word, as on `main`.
- **Not verified:** a loop on a Pixel Processor's `$pixelsize`: no scene gave two pictures.
- **Resolutions assessed:** all hold by reading, but for SRV-402 (SRV-419), SRV-416 (SRV-420, SRV-421), HLP-415 (HLP-418) and TST-1439 (TST-1440).
- **Findings:** SRV-419 to SRV-421 (Low-medium); SRV-422, HLP-418 and TST-1440 (Low). **Suggested order:** as listed. The longest chain still growing is at generation 3 (SRV-410, SRV-416, SRV-420).
- **Checked and found fine:** the expected values of nearly all new live checks, worked out by hand; the order of nodes and every carried value in loops; unused names; Undo and failures half-way; every build path keeps the text.

### 2026-12-23: the fixes of the second whole-branch round

- **Scope:** `git diff 9bb05f3 54891d1`, without PLAN.md.
- **How:** one Opus reviewer. No tests run. The lead settled both suspicions by reading the lines.
- **Settled as wrong:** none. **Not worth a fix:** an empty function on a deleted FX-Map node counts as one; `list_graph_inputs` lists an old binding of a `colorswitch`, though Designer ignores it.
- **Resolutions assessed:** SRV-419 to SRV-422, HLP-418 and TST-1440 hold, but for HLP-418 on nodes sharing a parameter set (HLP-419).
- **Findings:** HLP-419 and HLP-420 (Low). SRV-423 (Low) waits for the user. The longest chain still growing is at generation 4 (HLP-413, HLP-415, HLP-418, HLP-419).

### 2026-12-23: the entire branch, third Opus round

- **Scope:** `git diff main...f561e5c`, without PLAN.md and REVIEW.md.
- **How:** three Opus reviewers, by area, as in the first round. No tests run. The lead settled every suspicion by reading the lines, and HLP-421's ids in Designer's own library file.
- **Settled as wrong:** none. **Not worth a fix:** a list bound in a loop's body and read after it is advised in two steps; the live check's `0.70` for a variable set only in the arm not taken; a lost loop that came right in all 4 pictures
  would fail its check (at most 1 of 4 seen, but on the parameter exempted).
- **Resolutions assessed:** all hold by reading, but for HLP-419 (HLP-421), HLP-420 (HLP-422) and TST-1440 (TST-1441).
- **Findings:** SRV-424, HLP-421, HLP-422 and TST-1441 (Low), so the reviews converge. **Suggested order:** as listed. The longest chain still growing is at generation 5 (HLP-413, HLP-415, HLP-418, HLP-419, HLP-421).
- **Unspecified:** whether a list or a loop of strings reaches a text parameter: measured with the fixes.

### 2026-12-23: the fourteenth review's fixes, and an FX-Map's input values

- **Scope:** `git diff c0b4066 9f526bf`, without PLAN.md.
- **How:** one Opus reviewer. No tests run. The lead settled the three suspicions by reading the lines.
- **Settled as wrong:** none. **Not worth a fix:** `fit_to_reference` still offers `set_function` for a curve's `exposecurve`; `_replacing` leaves out an instance's own `colorswitch` too; `LOST`'s "give it a value" on a parameter
  that has a function, which `set` refuses with the right advice.
- **Resolutions assessed:** HLP-421, HLP-422 and TST-1441 hold. SRV-423 holds for what it names (HLP-423, SRV-426), SRV-424 for a real loop (SRV-425).
- **Findings:** HLP-423 (Low-medium), SRV-425 and SRV-426 (Low). **Suggested order:** as listed. The chain of HLP-413 stopped at generation 5; the longest still growing is at generation 2.
- **Fine:** `#name` and a graph input of the same name; a list given back unchanged; a node without input values; a called function graph; the parameters that lose a value, the same in code, guide and checks.

### 2026-12-23: the fifteenth review's fixes

- **Scope:** `git diff 3c4fe80 2cf9166`, without PLAN.md.
- **How:** one Opus reviewer. No tests run.
- **Resolutions assessed:** HLP-423, SRV-425 and SRV-426 hold.
- **Findings:** none: the reviews converged. No chain is growing. **Not worth a fix:** README.md's tools table says what feeds each `#name` for a node's function only, not for an FX-Map's.
- **Fine:** what parses the lines before `FX_MAP_READ=`; the words on deleted functions; the descriptions' lengths.

## High

## Medium-high

## Medium

- [x] **SRV-408 · Loops in two functions of one node, or of one FX-Map, share their variables: a wrong value, and a package that doesn't cook · follows SRV-405, generation 2** · `mcp_server/function_compiler.py` (`_unique`) · measured · found 2026-12-23 by two reviewers (Opus, Opus)
  - **Defect.** Only a function graph's variables end with a hash of its text, so the first `total` of every other function is `total.1`. Designer shares variables between a node's parameters, and between an FX-Map's nodes. With two types,
    Designer computes wrong values and `sbscooker` refuses the whole package ("Variable type mismatch").
  - **Scenario** (a runner's probe, `k1_fx_names.py`): a float4 `total` in `opacity` and a float2 one in `frameoffset` give 0, 1.5, 0, 0 for 0, 0.25, 0.5, 0.75; an int one in an iterate's `numberadded` over a quadrant's `opacity`
    gives 0; a transformation's `matrix22` and `offset` give a wrong picture. With another name in one of the two, all are right, cooked too.
  - **Fix.** One form for all: every function's variables end with the hash. Two functions of one text have the same names, but the same types too.
  - **Resolution: done** (2026-12-23). Every variable a function makes for itself is `name.number.hash`, in every kind of function, the hash made from the function's text and the variable's type: a hash of the text alone still let one text compiled for a float and
    for a float2 clash. `check_functions_that_run_together_compute_apart`, exported and cooked, gave four wrong maps and a refused cook before. A function with a loop built by an earlier commit of this branch, never merged, has its text
    hidden until it is built again.
- [x] **HLP-416 · A saved file whose parameter calls a function graph can lose it: the value is the default once reopened, and the render fails** · `mcp_server/designer_helpers/functions.py` · measured, on `main` too · found 2026-12-23 by the runner (Sonnet)
  - **Defect.** When the parameter held a value other than its default before its function was made (`newPropertyGraph`), the `.sbs` that Designer saves lacks the package's dependency on itself (`?himself`), which a call to a function graph of
    the package needs. Nothing says so.
  - **Scenario** (probes `p3_calls.py` to `p5_reopen.py`). A blend whose `blendingmode` was set to 3, then given the function `two()`: right in Designer until the file is closed. Reopened, it computes the default; `sbscooker` refuses the
    package ("Root node type mismatch"), or with `two() + int(0)` renders the default. The same with a float (`opacitymult`). With the default stored before, all is right, and so is a copy of the file with the dependency written in.
  - **Fix.** Put the parameter back to its default before its function is made, if that keeps the dependency; else another way that does. Measure which stored values lose it, a function replaced, an FX-Map's functions, and a call to a
    function graph of another package. A live check that saves, reopens and renders.
  - **Resolution: done** (2026-12-23). `_new_function_graph` puts the parameter's default back before `newPropertyGraph`: the only such call in the code, so `set_function`, `set_fx_map` and `expose` go through it. `newPropertyGraph` reset the value already, so nothing more is
    lost, and one Undo brings the value back. `check_a_call_on_a_parameter_that_held_a_value_is_saved` (a blend and an FX-Map's quadrant) saves, renders and reopens: a refused cook and 0.0 for 0.5 before. Calls to another package's
    function graph were lost too, and are kept now. Giving the function again with `set_function` mends a file saved broken, as the guide says. Left: a function made by hand in Designer on such a value, then replaced by a call.
- [x] **HLP-417 · Designer crashes when a function is made on a curve's `exposecurve`** · `mcp_server/designer_helpers/graph_inputs.py` (`_new_function_graph`) · measured, by reading on `main` too · found 2026-12-23 by the developer (Opus)
  - **Defect.** `newPropertyGraph` on that bool of a new curve node, nothing connected, ends Designer (SIGSEGV in `CompFilterNodeController::onParametersModified`, three dumps alike). `set_function` and `expose` made the call: the user's
    unsaved work would be lost.
  - **Fix.** Refuse before the call.
  - **Resolution: done** (2026-12-23). Refused in the one place functions are made: "takes no function: Designer crashes as one is made there; set its value". A unit test; no live check, since a regression would crash the suite's Designer.
    A scratch probe saw both tools refuse. The guide warns raw `sd` code.

## Low-medium

- [x] **HLP-412 · `expose` with an id Designer changes leaves the parameter reading no input** · `mcp_server/designer_helpers/graph_inputs.py:133-154` · measured · found 2026-12-22 by the runner (Sonnet)
  - **Defect.** `newProperty(input_id, ...)` gives the input another id when the asked one holds a character Designer refuses, but the get node is given the asked
    one (`SDValueString.sNew(input_id)`), and the message names it too.
  - **Scenario.** `apply_edits` `expose` with `input_id: 'total.1'` says "exposed ... as graph input 'total.1'". The input is `total_1` and drives nothing; `describe_graph` shows the parameter as
    "a function reading 'total.1', which is not an input of this graph".
  - **Fix.** Use the id of the property made, in the get node and the message, saying it when it differs. Look for the same pattern wherever a helper makes a property and goes on with the id asked.
  - **Resolution: done**.
    - **Test:** `inputs.check_expose_reads_the_input_by_the_id_designer_gives_it` exposes `total.1` twice: before the fix the result named 'total.1' and the pixels stayed 0.
    - **Cause:** the helper went on with the id asked for, and Designer had made another.
    - **Fix:** `expose_param` uses the made property's id in the get node and the message, which says when Designer changed it (`_changed`, `core.py`).
    - **Also covered:** all three `newProperty` calls: `_set_inputs` refuses a rename and `_input_value` checks the name first. `create_graph` named the graph asked for, not the one made ('my graph' becomes `my_graph`): fixed, with a check in `graph_edit_create` seen failing.
- [x] **HLP-413 · Building a function again deletes a user's comment attached to one of its nodes** · `mcp_server/designer_helpers/functions.py:481-483`, `kept_text.py:10-11`, `mcp_server/GUIDE.md:489` · measured · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** Deleting the old nodes deletes the comments made on them, silently. The approved text says "The user's own comments there stay", and so do the guide and the docstring. An earlier probe (`h1_text_kept.py`) measured it on
    a comment attached to the output node; the live check adds free comments only.
  - **Scenario.** The user comments a node of a function; an agent changes the function; the comment is gone, and only Undo brings it back.
  - **Fix.** Before the old nodes go, make each such comment again as a free one at the same place. A live check in each kind of function.
  - **Resolution: done** (2026-12-23). Before the old nodes go, `layout._free_comments` makes each comment on them again as a free one at the same place, in the same Undo step; `undo_edits` puts it back on its node. A comment holds only a text, a place and its node. The live kept-text check puts one on the output node of all five kinds of function; it failed before.
  - Questioned by HLP-415 (2026-12-23)
- [x] **SRV-405 · A loop calling a function graph that had its own name before computes a wrong value** · `mcp_server/function_compiler.py` (`_unique`, `_call`), `mcp_server/designer_helpers/functions.py` (`_variables_read`) · measured · found 2026-12-23 by the developer (Opus)
  - **Defect.** A loop's variables carry the identifier their function graph was built under, and Designer shares variables between a function and those it calls. `shade`, renamed `original`, called in the loop of a new `shade`, changes
    the caller's total: 0.12 for 0.36, with no error. The approved text of step 2 says that the names can't meet.
  - **Fix.** Refuse the call, naming the function graph to build again (its kept text does it). Remove the guide's caveat. A live check of the refusal, and of the right value once the function graph is built again.
  - **Resolution: done** (2026-12-23), by another fix. The refusal, built first, left a gap: `shade` calls `mid`, and `mid` is built again to call `original`. Instead, `_unique` ends a function graph's variables with a hash of its text,
    `total.1.3fa9c1b2`, and nothing is refused. The new live check (`check_function_graphs_built_under_one_identifier_compute_apart`) covers both ways; they gave 0.12 for 0.36 and 0.22 for 0.66 before. Two function graphs of one text could
    still meet, if one they call was renamed between the two builds and then built to call the other: not worth a fix.
  - Questioned by SRV-408 (2026-12-23)
- [x] **SRV-409 · The hint on a division of ints gives 0 in every pass · follows SRV-397, generation 2** · `mcp_server/function_compiler.py:1605-1607, 1637-1639, 1589, 1627, 1568, 1016` · confirmed · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** Where a float is needed, `i / 8` is refused with "write float(i / 8)", which compiles and truncates first. Python's `i / 8` is 0.125 at 1.
  - **Scenario.** `for i in range(8): x = min(x, length($pos - float2(i / 8, 0.5)))`, about the most common loop text: following the hint gives a wrong picture with no error. Compiled by the lead: `tofloat` of `div`.
  - **Fix.** One helper for every place that casts: a division of ints is written `float(i) / 8`.
  - **Resolution: done** (2026-12-23). One helper, `_converted`, writes `float(i) / 8`, through a minus, mixed operands, list items, `min`, `max` and `if` too (`test_a_hint_casts_what_an_int_division_divides`, each hint compiled). `%`, and a division inside `int()`, keep the whole cast, which is right.
  - Questioned by SRV-414 (2026-12-23)
  - Questioned by SRV-415 (2026-12-23)
- [x] **SRV-410 · A loop on a quadrant's `patterntype` draws nothing** · `mcp_server/server_tools/fx_maps.py` · measured · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** Variables read 0 there, as the guide says, and a loop is made of them. The tool's description offers loops on every parameter. A loop giving 2 or 3 draws nothing, in Designer and rendered; `int(2)` draws the square
    (`k2_patterntype.py`). `numberadded` and `patternsize` are right.
  - **Fix.** Refuse a function holding a loop there, saying why, and one that calls a function graph holding one if the same test sees it.
  - **Resolution: done** (2026-12-23). Wider than reported: a loop's value arrives on none of the parameters `WARNED` lists. `set_fx_map` refuses a function holding a loop there, or calling a function graph that holds one: a unit test for each parameter, a live refusal,
    and loops on every parameter in `check_what_each_parameters_function_returns`.
  - Questioned by SRV-416 (2026-12-23)
- [x] **SRV-411 · A caller's text is hidden just when `set_function` says to give it again · follows SRV-403, generation 2** · `mcp_server/server_tools/functions.py:397-412`, `mcp_server/function_shown.py:101-122`, `mcp_server/fx_map_list.py:220-225` · confirmed · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** Once a function graph's inputs changed, its callers' texts no longer compile, so `describe_graph` hides them. A caller holding a loop shows only nodes, and `{"kept": true}` in an FX-Map's list.
  - **Fix.** The user decides (PLAN.md, Waiting for the user): show a text the compiler refuses, under its reason, as one to correct; or say in the result to read the callers' texts before the change.
  - **Resolution: done** (2026-12-23). The user decided (2026-12-23: "yes, show it marked as needing a correction"). A kept text the compiler refuses is shown whole under the reason, as one to correct, and says that a change of the nodes by hand can't be told until it
    compiles. `check_a_callers_text_is_shown_to_be_corrected` corrects two callers' texts and compares the pixels with Python's.
- [x] **SRV-414 · The hint on a division of ints can turn a row number into a fraction · follows SRV-409, generation 3** · `mcp_server/function_compiler.py:1646-1651, 405` · confirmed · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** The hint rewrites the division in floats, which is right for `i / 8` as a fraction and wrong for `i / 4` as a grid's row. The compiler can't tell which was meant. The hint of `//` leads there: "i / 4 of two ints".
  - **Scenario.** `for i in range(16): p = float2(i % 4, i // 4)`: following the hints in turn gives `float(i) / 4`, so rows 0, 0.25, 0.5 for 0, 0, 0 (compiled by the lead).
  - **Fix.** The third fix in a row to this hint: another form, not a patch. The rewriting goes (`_divided_in_floats` and what only it uses). The hint casts the whole (`float(i / 4)`) and, when a division of ints is behind it, says in one
    sentence that it truncates and that `float(a) / b` keeps the fraction. This also covers `t = i / 8` used later.
  - **Resolution: done** (2026-12-23). The rewriting is gone. One function, `truncated`, adds "a / b of two ints truncates, and float(a) / b keeps the fraction" to a hint that casts an int, whenever a division of ints was built, through a name too
    (`test_a_hint_casts_a_whole_int_and_says_how_a_division_behind_it_keeps_its_fraction`).
  - Questioned by SRV-418 (2026-12-23)
- [x] **SRV-416 · A loop gives 0, or the value stored before, on eight parameters of ordinary nodes, with no word · follows SRV-410, generation 2** · `mcp_server/server_tools/functions.py` · measured · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** `set_function` builds a loop on any parameter. In Designer and rendered, a loop's value didn't arrive on `$format`, `$tiling`, `$pixelratio`, a blend's `blendingmode` and `colorblending`, a transformation's `mipmapmode`, a
    shuffle's `channelred` and a gradient's `interpmode`; the same value without a loop did (probes `p1_node_parameters.py`, `p2_params.py`). It arrived on `filtering`, `distancemode`, `$outputsize`, `$randomseed`, `manualmiplevel`,
    four bools and a library node's enum, int and bool. No type tells them apart.
  - **Fix.** Measure every enum, int and bool parameter of the atomic nodes in one check, and refuse a loop, called ones too, on those that lose it, as `set_fx_map` does. The guide says which, and that a function on `colorswitch` does nothing.
  - **Resolution: done** (2026-12-23). `check_where_a_loop_gives_no_value` measures 41 parameters, in Designer and rendered, and fails on one that is neither measured nor listed as not measured. One table, `LOOPLESS`, and one refusal serve `set_function` and
    `set_fx_map`. A function graph given a loop names each function that calls it where the loop is lost, an FX-Map's too. A library node's own input that drives such a parameter isn't refused: the guide says so.
  - Questioned by SRV-417 (2026-12-23)
  - Questioned by SRV-420 (2026-12-23)
  - Questioned by SRV-421 (2026-12-23)
- [x] **SRV-417 · A called function graph's loop made by hand isn't seen: built where it gives no value · follows SRV-416, generation 3** · `mcp_server/server_tools/functions.py:271` · measured · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** `_loses_a_loop` knows a loop by its variables' names, which hold a `.` only when these tools built it. The guide and `set_function`'s description promise the refusal for any called function graph's loop.
  - **Scenario** (a runner's probe, `s1_review.py`). `steps()`, its loop's variables named `i` and `n`, on a `blendingmode` storing 3: built with no word, and the blend computes mode 0 for 2, in Designer and rendered.
  - **Fix.** Report from the function graph whether it, or one it calls, holds a `while` node, and test that instead of the names.
  - **Resolution: done** (2026-12-23). The read of a function graph says whether it holds a `while` node, the compiler carries that through the function graphs called, and `_loses_a_loop` tests nothing else: the names no longer count. `check_a_loop_made_by_hand_is_known`
    failed in 3 of its 5 checks before. Left: a function graph of another package isn't read, which only a call made by hand reaches.
- [x] **SRV-419 · The hint on `//` drops the operands' parentheses: following it computes another value · follows SRV-402, generation 3** · `mcp_server/function_compiler.py:408, 1109-1110` · confirmed · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** The operands' text comes without the parentheses around them. The `floor(...)` half is on `main` too.
  - **Scenario** (compiled by the lead). `float((i + j) // n)` is told to write `i + j / n`, which compiles: 3 for 1 at 3, 2, 4. `float(i // (n + 1))` is told `i / n + 1`.
  - **Fix.** Parentheses around an operand that is itself computed, through one helper with `_not_a_statement`, which does so already.
  - **Resolution: done** (2026-12-23). One helper, `_operand`, puts the parentheses, and `_not_a_statement` uses it too. `test_the_hint_of_a_floor_division_computes_what_it_does` compiles each half of the hint and compares it
    with Python's value: its 6 rows failed before. The lead compiled three more.
- [x] **SRV-420 · A value from another node is lost on the parameters that lose loops, with no word · follows SRV-416, generation 3** · `mcp_server/server_tools/functions.py:275-278` · measured · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** `_loses_a_loop` looks for a loop only. An input value (`#m`), from a Value Processor with or without a loop, gave the parameter's default too, in Designer and rendered, on `blendingmode`, `$tiling` and `channelred`; it arrived on
    `manualmiplevel` (a runner's probe, `t1_branch.py`). `set_function` says that it built the function. It is the obvious way around the refusal of a loop.
  - **Fix.** One question for both, on the same table: does the function, or one it calls, hold a loop or read an input value. The check's scenes read one too, on every parameter it measures.
  - **Resolution: done** (2026-12-23). One question for both, `_lost`, on the table `LOST_ON`. An input value is refused also on `$randomseed`, a bitmap's `resizemethod` and a transformation's `filtering`, where a loop's value arrives and it doesn't
    (`INPUT_VALUE_LOST_ON`, measured). `test_an_input_value_is_refused_where_it_is_lost` and `check_where_a_loop_gives_no_value` failed before.
- [x] **SRV-421 · Three float parameters lose a loop and aren't in the table · follows SRV-416, generation 3** · `mcp_server/server_tools/functions.py:169-189` · measured · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** Only enum, int and bool parameters were measured. Of 42 float and colour ones (`t1b_floats.py`), a blend's `maskrectangle`, a bitmap's `paddingcolor` and a gradient's `smoothness` gave the default for a loop, in Designer and
    rendered, and the value for the same function without one; 38 arrived; a Pixel Processor's `$pixelsize` couldn't be told.
  - **Fix.** The three in the table and the check. The guide says that the others were measured (a probe).
  - **Resolution: done** (2026-12-23). The three are in the table and the check, which built a loop on `paddingcolor` before. The lost value came through in some runs, so the guide no longer says never; on a dyngradient's `uvselector`, right in
    0 to 3 of 4 pictures in each of 10 runs, the check takes the loop as lost (`LUCKY`).
- [x] **HLP-423 · An FX-Map's function left reading an input value with nothing connected shows nowhere · follows SRV-423, generation 2** · `mcp_server/designer_helpers/describe_functions.py:194-210`, `mcp_server/server_tools/fx_maps.py:228-230` · confirmed · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** `describe_graph` says what feeds each `#name` a node's function reads (`_input_values_read`), and its description promises it. `_describe_fx_map` doesn't. `set_fx_map` checks only the changed and new functions, and its
    description says "nothing is changed when anything is wrong".
  - **Scenario.** `set_fx_map` builds a `patternsize` reading `#m`, then `apply_edits` disconnects it. `describe_graph` lists the function as sound, the list given back says nothing, and the FX-Map draws with a wrong value.
  - **Fix.** `_describe_fx_map` prints those lines for its nodes' functions, each once. The description says "a changed or new function". No new refusal.
  - **Resolution: done** (2026-12-23). `_describe_fx_map` prints the lines of `_input_values_read` for its nodes' functions, each once, after its first line. `check_set_fx_map_builds_functions_reading_a_connected_value` reads them connected, then disconnected: both
    failed before. `set_fx_map`'s description says "a changed or new function".

## Low

- [x] **SRV-395 · Refusals that suggest a fix refused in turn, or one that changes the value** · `mcp_server/function_compiler.py:608-621, 390-393, 1301-1304` · confirmed · found 2026-12-22 by a reviewer (Sonnet)
  - **Defect.** Compiled by the lead: (a) `total = f`, then `total += f` outside a loop says "write `total = total + f`", which is refused as bound already; the same for `if x > 0:` on a bound name, and for
    a name first bound in the body. (b) `v.x += 1` says "write `v.x = v.x + 1`", which isn't in the grammar. (c) `range(2 * 8)` says "a float computed as the function runs" and suggests
    `i < 2 * 8`, an int against a float. (d) `x = 0`, then `x = 0.5` in a loop says "write it without a decimal point, such as `0`".
  - **Scenario.** An agent follows the message and is refused again, or in (d) writes 0 for 0.5.
  - **Fix.** Suggest a new value for the name only where it compiles, and another name elsewhere; no such hint for a target that isn't a name; `float(i)` in (c) when the count is a float; in (d) say to
    start the name as 0.0.
  - **Resolution: done**.
    - **Test:** rows of `test_function_compiler.py` and `test_function_loops.py`, seen failing; the lead compiled the finding's formulas again, and each message now names something the grammar takes.
    - **Cause:** the hints didn't look at whether the name may take a new value there.
    - **Fix:** `x = x + f` is suggested only for a name bound before the loop, else another name; none for a target that isn't a name; (c) has no comparison; (d) says to write the start as 0.0.
    - **Also covered:** `int2(1.5, 2)` outside loops: SRV-397.
  - Questioned by SRV-398 (2026-12-22)
- [x] **SRV-396 · The message on a per-pass name points at the inner loop's assignment** · `mcp_server/function_compiler.py:756-760` · confirmed · found 2026-12-22 by a reviewer (Sonnet)
  - **Defect.** `ast.walk` goes breadth-first, so a deeper assignment overwrites the first one in `self.passing`.
  - **Scenario.** `part = 0.0` in the outer body (line 3), given a new value in the inner loop (line 5) and read after both: "`part` is bound in a loop, at line 5 [...]: bind it before the loop", though it is
    bound before the loop of line 5.
  - **Fix.** Keep the name's first assignment of that loop.
  - **Resolution: done**.
    - **Test:** the finding's formula, a row of `test_each_mistake_in_a_loop_is_refused`, seen failing; the lead's compile now names line 3.
    - **Cause:** `ast.walk`'s order isn't the source's.
    - **Fix:** the names are sorted by their place, and the first is kept.
    - **Also covered:** nothing else reads names in that order.
- [x] **TST-1424 · GUIDE.md's sentences on loops that say more than is so** · `mcp_server/GUIDE.md:68, 501-526` · confirmed · found 2026-12-22 by a reviewer (Sonnet)
  - **Defect.** "a name set nowhere in the function reads 0": a caller's or, in an FX-Map, a node above's variable is read. "Every pixel makes all N passes": only in a Pixel Processor. "compute what the
    same Python does": an int divided by an int truncates, the counter included. "Each name bound to a value is a variable": a name bound to a number stays a constant unless a loop changes it. "took 17 s to
    build once": a raw build in a slowed Designer, 2.2 s in another run. "The Designer that made it had its GPU engine loaded": unclear. And no line says a name bound in a body is bound once per pass.
  - **Fix.** Reword each; drop the build time.
  - **Resolution: done**.
    - **Test:** `halved`, a loop dividing its counter by an int, covers the truncation.
    - **Cause:** sentences written from the first cases, not the general one.
    - **Fix:** each sentence reworded, the build time dropped.
    - **Also covered:** none.
- [x] **TST-1425 · Loops claimed or relied on with no check** · `README.md:104`, `tests/test_all_tools/functions/checks.py:731` · measured · found 2026-12-22 by a reviewer (Sonnet)
  - **Defect.** README says loops compile into a Value Processor's and a parameter's function, and the compiler relies on a `.` never staying in a compositing graph's input id. Both hold (the runner's probes), but
    no check covers them: only Pixel Processors, function graphs and an FX-Map's opacity, and a function graph's input.
  - **Fix.** Add these cases, and a function graph without a loop called in a loop with an argument that changes each pass.
  - **Resolution: done**.
    - **Test:** new checks: a loop in a Value Processor, one on `outputcolor`, and a function graph without a loop called with each pass's argument. They passed at once; with the loops made one pass short for a trial, 32 of 38 checks failed, these three included.
    - **Cause:** the cases were probed, not checked.
    - **Fix:** the checks added; HLP-412's covers the `.` in a compositing graph's input.
    - **Also covered:** none.
- [x] **TST-1426 · The shared-node check passes on any value but the right one** · `tests/test_all_tools/functions/checks.py:2033` · measured · found 2026-12-22 by a reviewer (Sonnet)
  - **Defect.** `computed = got is not None and not near(got, [0.5] * 3 + [1])` also passes on the 0 of a function never built.
  - **Fix.** Expect 0.1, which it gave six times of six, its loop making no pass; the guide's "a wrong value" then says that, unless a case is known that gives another.
  - **Resolution: done**.
    - **Test:** the check expects 0.1.
    - **Cause:** it was written to accept any wrong value.
    - **Fix:** as the finding says. The guide says "a wrong value (0.1 for a loop giving 0.5)", not that no pass is made: `n`, started at 0.01, read 0.10 or 0.00 afterwards over 8 shapes, so one pass from an unset `n` isn't ruled out.
    - **Also covered:** none.
- [x] **SRV-397 · A decimal where an int is needed is answered with a number that changes the value** · `mcp_server/function_compiler.py` (`_number`) · confirmed · found 2026-12-22 by the developer (Opus)
  - **Defect.** `int2(1.5, 2)` says "`1.5` must be an int here: write it without a decimal point, such as `1`". Older than the loops; the same in a function graph's int input.
  - **Scenario.** An agent writes 1 for 1.5, or 0 for 0.5, and gets another result with no warning.
  - **Fix.** Keep the example for a whole float (2.0: `2`); for another, say that an int is needed there and suggest no number.
  - **Resolution: done**.
    - **Test:** `int2(1.5, 2)` and `int(0.5)` in `test_function_compiler.py`, seen failing with "such as `1`"; the lead compiled both forms again.
    - **Cause:** `_number` suggested the truncated number for any float.
    - **Fix:** only a whole float gets a number suggested.
    - **Also covered:** the other "must be an int" messages suggest no changed value.
  - Questioned by SRV-409 (2026-12-23)
- [x] **SRV-398 · A float added to an int name a loop carries is answered with a truncating form · follows SRV-395, generation 2** · `mcp_server/function_compiler.py` (`_kept_type`) · confirmed · found 2026-12-22 by a reviewer (Sonnet)
  - **Defect.** With `x = m`, `m` an int input, `x = x + 0.5` in a loop says to write `float(x)`; `x = float(x) + 0.5` then says to write `int(float(x) + 0.5)`, which compiles.
  - **Scenario.** An agent follows both messages, and `x` stays `m` in every pass: the sum is lost with no message.
  - **Fix.** In `_kept_type`, when a float is given to an int name, say to bind the name as a float before the loop, never `int(...)`. Nothing more: with `x = 0` the first message already offers a start of 0.0.
  - **Resolution: done**.
    - **Test:** three cases in `test_function_loops.py`, seen failing with "write int(...)"; the lead's compile now says "bind it there to a float".
    - **Cause:** `_kept_type` used the general cast hint, which truncates.
    - **Fix:** it says to bind the name to a float (or float2 and so on) before the loop.
    - **Also covered:** vectors, and a literal such as `0.5`.
- [x] **SRV-399 · `range(len(a) - 1)` is refused as a float computed as the function runs** · `mcp_server/function_compiler.py` (`_passes`) · confirmed · found 2026-12-22 by the lead (Opus)
  - **Defect.** A list's length and whole numbers are known when compiling, but arithmetic between them builds float nodes, so the count is refused: "`len(a)-1` is a float computed as the function runs".
  - **Scenario.** A loop over pairs of neighbours, `points[i]` and `points[i + 1]`, as in a line through points, has to repeat the length by hand, and goes wrong when the list grows. The message is untrue.
  - **Fix.** In `range`, compute `+`, `-` and `*` between whole numbers and `len(...)` when compiling.
  - Note (2026-12-22): the same in an index: `a[len(a) - 1]` says to write `int(len(a) - 1)`, and `a[len(a) - 1 - i]`, a list read backwards, takes two refusals. The fix covers both places.
  - **Resolution: done**.
    - **Test:** 6 ranges and 6 indexes in the unit tests, `a[len(a) - 1 - i]` in a loop included, seen refused; the lead compiled the finding's formulas again.
    - **Cause:** arithmetic between two numbers always built float nodes.
    - **Fix:** one helper, `_whole`, used only for a range's number and an index: elsewhere `2 * 8` stays a float, so formulas compile as before (82,260 random ones gave the same nodes).
    - **Also covered:** such sums under `%` and `/`. Left: `last = len(a) - 1`, then `range(last)`, and `min(i, len(a) - 1)` in an index are still refused.
  - Questioned by SRV-402 (2026-12-22)
- [x] **SRV-400 · A function's samples and variables still name what the pruning dropped** · `mcp_server/function_compiler.py:626-645` · confirmed · found 2026-12-22 by a reviewer (Sonnet)
  - **Defect.** `_used` drops the nodes no read reaches, but `samples` and `variables` were filled while compiling. `a = [sample(0, $pos), sample(1, $pos)]`, then `a[0]`: one sample node, `samples` [0, 1].
  - **Scenario.** `set_function` warns that `input:1` has nothing connected, though nothing samples it; or that a caller must change its function for a `$pos` that isn't read.
  - **Fix.** Take both lists from the nodes kept, the function graphs called included.
  - **Resolution: done**.
    - **Test:** `a = [sample(0, $pos), sample(1, $size)]`, then `a[0]`, gave samples [0, 1] and now [0]; the same through called function graphs.
    - **Cause:** both lists were filled while compiling, before the pruning.
    - **Fix:** `_sampled_and_read` takes them from the nodes kept.
    - **Also covered:** none.
- [x] **SRV-401 · Refusals about lists that mislead or suggest a fix refused in turn** · `mcp_server/function_compiler.py:364-368, 670-672, 697-699, 797-802, 1093-1098` · confirmed · found 2026-12-22 by a reviewer (Sonnet)
  - **Defect.** Compiled by the lead: (a) `for i in order:` says to write `i = order[i]` in the body, where `i` is the counter. (b) A list bound in a body and again in its inner loop is told that a loop gives a new value
    only to a name bound before it, and it is; a list takes no new value at all. (c) `a[0, 1]` says to write a vector, whose own refusal then says `int((float2(0, 1)).x)`, which reads item 0. (d) `v[1]`
    of a float2 suggests `v.x`. (e) `a.index(m)` is answered as a change of the list.
  - **Scenario.** An agent follows the message into another refusal, or in (c) and (d) into the wrong value.
  - **Fix.** (a) A counter's name that is free. (b) Test for a list first. (c) "an index is one int". (d) The component of that index, or none. (e) Say that a list is only read and measured.
  - **Resolution: done**.
    - **Test:** a unit row or more for each of (a) to (e), failing on the old text; the lead compiled each again.
    - **Cause:** hints written for a neighbouring case.
    - **Fix:** as the finding says; in (b) and (e) one message for every way of changing a list.
    - **Also covered:** `a.append(x)`, `a[0] = x` and `a += [x]`.
- [x] **TST-1427 · The check of a one-item list expects 0, as a black map gives** · `tests/test_all_tools/functions/lists.py:16, 33-37` · confirmed · found 2026-12-22 by a reviewer (Sonnet)
  - **Defect.** `SPREAD[0]` is 0, so the one-item case passes when the function computes nothing.
  - **Fix.** Items none of which is read as 0, the `ints` case's too.
  - **Resolution: done**.
    - **Test:** with a function that returns 0, the one-item case passed before and fails now.
    - **Cause:** the first item's value was 0.
    - **Fix:** no item is 0, in the `ints` case too.
    - **Also covered:** a unit test fails on any loop or list case that expects only black, or a value outside 0 to 1.
- [x] **TST-1428 · The nested check can't see a list read by the wrong item of another** · `tests/test_all_tools/functions/lists.py:140-152` · confirmed · found 2026-12-22 by a reviewer (Sonnet)
  - **Defect.** Summed over all passes, `items[order[i]]` and `items[order[j]]` give the same as `items[i]` and `items[j]`.
  - **Fix.** Weight each item by its pass, so that the order counts.
  - **Resolution: done**.
    - **Test:** with `items[i]` for `items[order[i]]`, and `items[j]` for `items[order[j]]`, the check passed before and fails now.
    - **Cause:** a sum over all passes doesn't see their order.
    - **Fix:** each item is weighted by its pass.
    - **Also covered:** none.
- [x] **TST-1429 · Sentences on lists narrower or wider than what is so, and two old pointers** · `mcp_server/GUIDE.md:556-558, 579-580`, `mcp_server/server_tools/functions.py:40`, `tests/unit/test_function_compiler.py:115`, `tests/unit/test_function_loops.py:211` · confirmed · found 2026-12-22 by a reviewer (Sonnet)
  - **Defect.** The guide's exception for an index below 0 names only -1, the one value measured; the tool's description names no exception. "with `repeat` it starts over": after the image's width, not the list's
    length, so past 50 items in 64 px it gives the last one. Two test comments point to "Functions: Loops", which moved.
  - **Fix.** Measure -5 as well and word it by what is so; name the width; correct the pointers.
  - **Resolution: done**.
    - **Test:** a live check reads -1 and -5 in seven places; -300 and the lowest int were probed.
    - **Cause:** the sentences came from the one value measured.
    - **Fix:** the fact is wider than lists: on the GPU a Pixel Processor reads any int graph input below 0 as a large number, so `k < 0` is false and `2 + k` is wrong too. The guide and the tool's description say so, and that a float input is read right. `repeat` names the image's width; the pointers name "The while node".
    - **Also covered:** a Value Processor's and a parameter's function, and `sbsrender`'s CPU engine, read it right.
  - Questioned by TST-1430 and TST-1431 (2026-12-22)
- [x] **SRV-402 · `//` and `%` of a length are refused in a range, with a hint refused in turn · follows SRV-399, generation 2** · `mcp_server/function_compiler.py` (`_whole`) · confirmed · found 2026-12-22 by a reviewer (Sonnet)
  - **Defect.** `range(len(a) // 2)` says "write floor(len(a) / 2)", which is refused as "a float computed as the function runs"; `range(len(a) % 4)` gets that untrue message too. In an index, `a[len(a) // 2]` works after two
    refusals.
  - **Scenario.** A list read as pairs: the only way left is to type the number.
  - **Fix.** Compute `//` and `%` of whole numbers in `_whole` as well, a zero divisor refused.
  - **Resolution: done** (2026-12-23). `_whole` computes `//` and `%` of whole numbers and lengths too, and refuses a zero divisor by name. The hint on `//` elsewhere names `/` of two ints as well. Tests: rows in `test_function_lists.py` and `test_function_compiler.py`, 10 failed before the fix. The lead compiled the formulas: `range(len(a) // 2)` of 5 items makes 2 passes, `a[len(a) % 4]` reads the second item.
  - Questioned by SRV-419 (2026-12-23)
- [x] **TST-1430 · The guide says that `toint1` of a negative float gives 0, and that `int(g)` of one is right · follows TST-1429, generation 2** · `mcp_server/GUIDE.md:503, 507-508` · measured · found 2026-12-22 by a reviewer (Sonnet)
  - **Defect.** The two sentences contradict each other. With a float input of -5, `int(g) < 0` is true and `int(g) + 6` is 1, in a Pixel Processor and a Value Processor, in Designer and rendered outside it (the runner's probe):
    the second holds, and the 0 was measured on a constant alone.
  - **Fix.** Say that it is a negative float constant that gives 0, with a check of `int(g)` below 0 that an index can't hide.
  - **Resolution: done** (2026-12-23). The guide lists ints below 0 by where they come from: `toint1` of -1.7 gives 0 among the constants, and `int(g)` of a float input is right. Live checks of `int(g) < 0` and `int(g) + 6` at -5, in a Pixel and a Value Processor (`check_lists_compute_what_python_does`).
  - Questioned by TST-1435 (2026-12-23)
- [x] **TST-1431 · The nearest-end rule names one exception of two · follows TST-1429, generation 2** · `mcp_server/GUIDE.md:556-560`, `mcp_server/server_tools/functions.py:41-42` · confirmed · found 2026-12-22 by a reviewer (Sonnet)
  - **Defect.** `items[int(0) - 1]`, two int constants subtracted below 0, gives the last item too.
  - **Fix.** In the guide, name what was measured to give the first item, or both exceptions. The tool's description already says to keep ints at 0 or above.
  - **Resolution: done** (2026-12-23). The guide says which indexes below 0 give the first item, and names both exceptions. A live check of `int(0) - 1` in the same check.
- [x] **SRV-403 · A kept text that no longer matches is reported without the reason the compiler gives** · `mcp_server/function_shown.py:93-96`, `server_tools/discovery.py:242`, `fx_map_list.py:69`, `mcp_server/GUIDE.md:492-493` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** A graph input added later under a name the text binds makes the text refused, though no node changed. The line says only that it "no longer compiles to these nodes", and the guide and the docstring name a change by hand
    and an input or function graph gone.
  - **Fix.** Where the text doesn't compile, give the compiler's message in the line. Add the case to the two sentences.
  - **Resolution: done** (2026-12-23). Both lines give the compiler's message, such as "`total` is a graph input: bind another name"; a text that compiles to other nodes is reported as before. A live check adds a graph input under a bound name: 4 of 4 functions failed before. The guide and the docstring name the case.
  - Questioned by SRV-411 (2026-12-23)
- [x] **SRV-404 · A function graph holding a loop loses its text once it is renamed or copied** · `mcp_server/function_shown.py`, `mcp_server/GUIDE.md` (Loops and lists) · confirmed · found 2026-12-23 by the developer (Opus)
  - **Defect.** A loop's variables carry the graph's identifier (`shade.total.1`), so the text compiled under the new name gives other names, and `describe_graph` lists the nodes. Nothing the function computes changed, and a copy in the
    Explorer gets a new name by itself.
  - **Fix.** Compare the variables without the graph's own prefix, if that stays small; else leave it as the guide documents it.
  - **Resolution: done** (2026-12-23). `function_shown._built_as` compiles the text under the identifier its variables carry. A live check renames a function graph; it failed before. A function graph that calls another one still shows its nodes, as they share their variables; the guide says so.
  - Note (2026-12-23): SRV-405's fix replaced `_built_as`. A renamed function graph shows its text also when it calls another one.
- [x] **HLP-414 · `_text_comments` is typed wider than what it returns** · `mcp_server/designer_helpers/kept_text.py:23` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Fix.** `list[SDGraphObjectComment]`.
  - **Resolution: done** (2026-12-23). The type is `list[SDGraphObjectComment]`.
- [x] **TST-1432 · Older live checks compare the kept text with itself** · `tests/test_all_tools/functions/checks.py:2454, 2509, 2540, 2721, 2737`, `tests/test_all_tools/fx_maps/checks.py:753, 852` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** They set an expression and compare what is shown with it, which is now the kept text. No live check writes a `#name` input value or a function graph's own expression from nodes any more, which is what every function made
    before this change shows.
  - **Fix.** Delete the kept text before the reads of `READ_W` and `DESCRIBED`, as `FORGOTTEN` does; say in the others what they check now.
  - **Resolution: done** (2026-12-23). `forget_the_text` deletes the kept text before the reads of `READ_W`, `DESCRIBED` and `CALLING`; the others say that they read the kept text. With the text writer broken on purpose, the old checks passed and the new ones fail.
- [x] **TST-1433 · Sentences on the kept text that say more than is so** · `mcp_server/GUIDE.md:65-69`, `README.md:99, 317`, `designer_helpers/describe_functions.py:13`, `designer_helpers/kept_text.py:10`, `tests/test_all_tools/functions/kept_texts.py:1-3`, `cases.py:1-3` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** The guide's core and README:99 call the text shown the one the function was built from, which a function made by hand or before this change doesn't have. README:317 says that the text is shown again after a change by hand;
    it is hidden. The docstrings: the text must compile to the nodes to be shown; "a copy of the graph takes it along" is a probe; not every case has a comment, a list and a loop; `cases.py` names two of its three users.
  - **Fix.** Say what is so.
  - **Resolution: done** (2026-12-23). Each sentence named is corrected.
- [x] **TST-1434 · The reopen check doesn't read whether the package was closed** · `tests/test_all_tools/functions/kept_texts.py:187-188` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** If the close were refused, the load would find the package open and the check would pass with nothing reloaded.
  - **Fix.** Stop at a refused close, as `common.refused` does elsewhere.
  - **Resolution: done** (2026-12-23). The check stops at a refused close. With the close forced to fail, the old check passed and the new one fails.
- [x] **TST-1435 · "From a float graph input, it doesn't" says more than was measured · follows TST-1430, generation 3** · `mcp_server/GUIDE.md:518` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** Only `<` and `+` were measured on `int(g)` below 0; `div`, `mod`, `neg` and the cast to a float, wrong for constants, weren't.
  - **Fix.** Within generation 3: make the sentence say what is measured, no new check. A scratch probe of the other four says what to write.
  - **Resolution: done** (2026-12-23). The sentence names what is right: `<` and `+`, checked, and by a probe the cast to a float, `%` and `/`, but for `/` on `sbsrender`'s `ogl3` engine, which gave 0.
- [x] **SRV-406 · Sentences on what is left out of the nodes that say more than is so** · `mcp_server/GUIDE.md:492, 498`, `mcp_server/function_compiler.py:68, 687-688` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** "A name that only the next pass reads" isn't always unused: `prev`, read in the next pass by a name the result needs, is built, and rightly. What is left out is a name read only for its own next value, or by other unused
    names. The module docstring says that what no read reaches is left out, but in a function holding a loop a list's computed item is a `set` step, read or not. The guide's causes of an outdated text name an input or a function graph gone,
    not one changed.
  - **Fix.** Say what is so.
  - **Resolution: done** (2026-12-23). The sentences are corrected, and their copies in `function_shown.py`, `_used` and `_sampled_and_read`. A unit row pins `prev`; the row on a loop's range now fails if the range's reads are recorded elsewhere.
- [x] **SRV-407 · Two types admit None, which is never stored** · `mcp_server/function_compiler.py:634-635` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Fix.** `ast.Name | ast.For` for the values of `gives` and the members of the sets in `reads`.
  - **Resolution: done** (2026-12-23). The alias `_Given` types both.
- [x] **HLP-415 · A build that frees the user's comments doesn't say so · follows HLP-413, generation 2** · `mcp_server/designer_helpers/functions.py:482-492`, `layout.py:325-334` · confirmed · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** A comment made on a node floats free after the build, and neither the result nor the tool's description says it.
  - **Fix.** The count in the result's line, in both tools, only when there is one.
  - **Resolution: done** (2026-12-23). Both tools say "kept 1 comment of nodes it replaced, on no node now", with unit tests and in the live kept-text check.
  - Questioned by HLP-418 (2026-12-23)
- [x] **SRV-412 · `diff_graph` lists a loop's own variables among what a function reads** · `mcp_server/server_tools/snapshots.py:301-305` · confirmed · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** `function (reads 'f', 'i.1', 'total.1')`, as if they were the graph's inputs.
  - **Fix.** Leave out the names holding a `.`, which no input's id has; `_names_read`'s docstring says it too.
  - **Resolution: done** (2026-12-23). `diff_graph` leaves a function's own variables out of what it reads (`test_a_diff_value_leaves_out_a_functions_own_variables`).
- [x] **SRV-413 · Two types say less than is known** · `mcp_server/server_tools/fx_maps.py:139`, `mcp_server/function_compiler.py` (`Compiled`) · confirmed · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** `function: Function | None` holds a `Compiled`; a `Compiled`'s `text` is never None.
  - **Fix.** The narrower types, if mypy takes `ReadOnly` for the second; else leave it.
  - **Resolution: done** (2026-12-23). `Compiled.text` is a `str`, and `_FunctionBuilt.function` a `Compiled | None`, which mypy checks.
- [x] **TST-1436 · The guide doesn't say when a list should become an image** · `mcp_server/GUIDE.md:71, 592-609` · confirmed · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** The approved 3.4 asks for a line saying when to switch. The reader has to work it out from the timing table.
  - **Fix.** One sentence from the table.
  - **Resolution: done** (2026-12-23). One sentence in Loops and lists gives the cost of 16 and of 64 items against the image.
- [x] **TST-1437 · Facts of the guide and a docstring that are out of date or missing** · `mcp_server/GUIDE.md:104-105, 526`, `tests/test_all_tools/inputs/checks.py` · confirmed · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** The guide's own cost, "about 5,000 tokens for this core, and 24,000 more", was so at 11.6 and 53 KB; they are 14 and 67 KB. The message suggests `float(i - 1)`, and the guide says only that a counter below 0 compares right:
    a runner's probe (`k3_counters.py`) found the cast, `%`, `abs`, `*` and `/` right too, in the three kinds of function, rendered too. The docstring points to `_start` for what `_unique` says now.
  - **Fix.** Say what is so, the probe marked as one.
  - **Resolution: done** (2026-12-23). The figures are measured again (about 6,000 tokens for the core, 31,000 for the rest), the guide says what a counter below 0 does in `float()`, `%`, `abs`, `*` and `/`, and the docstring points to `is_own_variable`.
- [x] **TST-1438 · A failed reload in the kept-text check loses its reason and ends the category** · `tests/test_all_tools/functions/kept_texts.py:138-142, 220, 340-342` · confirmed · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** Nobody reads the load's result; `json.loads('')` then raises, and the 18 checks after it don't run. `_functions_of` is typed wider than `fx_map_list.Entry` says.
  - **Fix.** Stop the check at a refused load or a missing list; the narrower type.
  - **Resolution: done** (2026-12-23). The check stops at a reload that fails, naming the reason, seen with a forced failure. `refused()` in `common.py` missed a script's error given as normal text: mended, with a unit test seen failing.
- [x] **SRV-415 · A parameter's refusal advises float divisions where it takes ints · follows SRV-409, generation 3** · `mcp_server/server_tools/functions.py:230-231` · confirmed · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** The advice doesn't look at the type the parameter takes: `n / 2 + 5` on `$outputsize` (an int2) is told to write `float(a) / b`, which is refused in turn.
  - **Fix.** Only where a float is needed, with SRV-414's sentence.
  - **Resolution: done** (2026-12-23). The sentence comes from SRV-414's `truncated`, only where an int is made a float.
- [x] **SRV-418 · The sentence on a division of ints is refused when the divisor is an int input · follows SRV-414, generation 4** · `mcp_server/function_compiler.py:615` · confirmed · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** For `sqrt(i / j)` it says `float(a) / b`, and `float(i) / j` is refused as a float and an int (compiled by the lead).
  - **Fix.** `float(a) / float(b)`, which compiles for a number too. The change of these words is all: nothing else in the hints.
  - **Resolution: done** (2026-12-23). The words are `float(a) / float(b)`, compiled with a number and with an int input as divisor (`test_the_form_a_hint_says_keeps_the_fraction_compiles_and_keeps_it`).
- [x] **TST-1439 · Three sentences of the guide say more than was measured** · `mcp_server/GUIDE.md` (Functions; Loops and lists; Input values and function graphs), `mcp_server/server_tools/functions.py:169` · measured · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** A function on `colorswitch` "changes nothing": its value is ignored, but the default comes back, so a greyscale `uniform` turned to colour. A lost call "computes until the package is saved": it computed until the package was
    closed, after a change of its source too, and `sbscooker` refused the saved file. A loop "gives no value ... in Designer and rendered": in Designer the picture changed from run to run, as the check's own comment says.
  - **Fix.** Say those facts, no more words than now.
  - **Resolution: done** (2026-12-23). The three facts as measured, in the guide, in the comment and in `set_function`'s description.
  - Questioned by TST-1440 (2026-12-23)
- [x] **SRV-422 · A whole number above 2147483647 is stored as another one, and big ints are inexact, with no word** · `mcp_server/function_compiler.py:1659-1661`, `mcp_server/GUIDE.md` · measured · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** `x % 4294967296` is stored as `x % 0`: NaN on every pixel, and the text is hidden right after the build, as it no longer gives those nodes. Below the limit, a Pixel Processor's ints computed as 32-bit floats do:
    `x + 16777216 - 16777215` and `x * 1000000000 % 7` were wrong, `x * 3000000 % 7` right (probe `t1_branch.py`, E).
  - **Fix.** Refuse such a constant as a range's and an index's are. One fact in the guide on ints above 16777216.
  - **Resolution: done** (2026-12-23). `_number` refuses it: "above 2147483647, the largest int Designer holds". Two rows failed before, and a test keeps floats free of the limit. The guide has one fact on ints above 16777216, a probe's.
- [x] **HLP-418 · `set_fx_map` deletes the user's comments with a node, and its result doesn't say so · follows HLP-415, generation 3** · `mcp_server/designer_helpers/fx_maps.py:302-308, 363-376` · measured · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** A comment on a quadrant that the list leaves out, or in its function, goes with it. One Undo brings it back. The result says "deleted 2", and "deleted 0 functions" though the node's function went too.
  - **Fix.** Count both before the deletion, and say them only when there are any.
  - **Resolution: done** (2026-12-23). Both are counted before the deletion: "deleted 2 functions and 5 comments". `check_set_fx_map_says_the_functions_and_comments_it_deletes` failed before with "deleted 1 function".
  - Questioned by HLP-419 (2026-12-23)
- [x] **TST-1440 · Docs behind the code, and facts of a probe not marked · follows TST-1439, generation 2** · `tests/test_all_tools/categories.py`, `README.md`, `mcp_server/GUIDE.md`, `mcp_server/designer_helpers/describe_functions.py:14-17` · confirmed · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** The `functions` category's time and contents (`categories.py:50-51, 70-71`; README's row) are those of 47 checks, and there are 64. In the guide, three facts of a probe aren't marked as one (`colorswitch`, a lost call that
    computes until the package is closed, the crash of `exposecurve`), and mending a file saved broken names `set_function` only: in an FX-Map the list shows `{"kept": true}`, which given back mends nothing, while the expression
    given outright does (probe `t1e_fx.py`). README.md:56 and the docstring say that a kept text is shown only when it gives the nodes.
  - **Fix.** Those words, no more than now.
  - **Resolution: done** (2026-12-23). The words are corrected. `functions` takes 550 s and `fx_maps` 52 s, measured alone. `functions` took 730 s at first: each function the new check built read the package's function graphs again; they are read once now.
  - Questioned by TST-1441 (2026-12-23)
- [x] **SRV-423 · `set_fx_map` refuses every input value, a connected one too, with a false reason** · `mcp_server/server_tools/fx_maps.py:176`, `mcp_server/function_compiler.py:1125-1136` · confirmed · found 2026-12-23 by the developer (Opus)
  - **Defect.** It compiles with the graph's inputs only, never the FX-Map node's input values. So `#m` gives "the node has no input value `#m`, nor any other: connect a value into it first", with `#m` connected too. On `main` too.
  - **Scenario.** Following the message leads back to it. A function made there by raw code does receive the value, in Designer and rendered (the developer's probe `u1_measure.py`, on `patternrotation`).
  - **Fix.** Pass the node's input values to the compiler, as `set_function` does (the user, 2026-12-23: "Yes, support it").
  - **Resolution: done** (2026-12-23). The FX-Map node's input values go to the compiler with the graph's inputs, and `describe_graph` writes `#name` back. One with nothing connected, or another type, is refused in
    `set_function`'s words (`_fed_refusal`), and one on a parameter where it is lost: measured, exactly those where a loop is. `check_set_fx_map_builds_functions_reading_a_connected_value` failed before with "the node has no input value `#m`".
  - Questioned by HLP-423 and SRV-426 (2026-12-23)
- [x] **HLP-419 · `set_fx_map` says it deleted functions and comments that another node still holds · follows HLP-418, generation 4** · `mcp_server/designer_helpers/fx_maps.py:307-309` · confirmed · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** Nodes of an FX-Map may share one parameter set (the module's docstring; `check_nodes_sharing_one_parameter_set`). The functions of each node left out are counted, held by a node that stays or not, and a shared one once per node.
  - **Scenario.** `a` and `b` share a function with a user's comment in it, and the list leaves out `a`: "deleted 1 function and 1 comment", and both are still on `b`. Nothing is lost.
  - **Fix.** The smallest that says only what is true: count what the FX-Map's nodes hold before and after the deletions, each function once.
  - **Resolution: done** (2026-12-23). `_functions_and_comments` counts what all the FX-Map's nodes hold, each function once, told by its nodes' ids, before and after the deletions. `check_set_fx_map_changes_an_fx_map_in_place` leaves out `a`, then both: it
    failed before with "1 function and 1 comment", then "2 functions and 2 comments". A function without nodes still counts once per node.
  - Questioned by HLP-421 (2026-12-23)
- [x] **HLP-420 · A `set` op on a `colorswitch` that has a function gives advice that leads nowhere** · `mcp_server/designer_helpers/edits.py:340-352` · confirmed · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** `set_function` and `expose` built functions there before, so files hold them. `set` answers "set that instead" for one that reads a graph input, which Designer ignores, or "replace the function with set_function", which refuses.
  - **Fix.** `_refuse_a_function` first in that branch, with a unit test: its words name the reason and the way out.
  - **Resolution: done** (2026-12-23). `_refuse_a_function` comes first there, and in `_parameter_to_try` (`sweep_param`, `fit_to_reference`), which gave the same advice. The 4 cases of
    `test_a_value_for_a_colorswitch_that_has_a_function_says_to_delete_it` failed before. Not run live.
  - Questioned by HLP-422 (2026-12-23)
- [x] **SRV-424 · A loop's nodes are said to be ones the grammar can't write** · `mcp_server/function_text.py:29, 97, 251` · confirmed · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** `NO_FORM`, "set_function's grammar has no form for this node", is given for `sequence`, `set` and `while` too, which `for` builds since this branch. The docstring and three comments say the same.
  - **Scenario.** Someone changes one constant of a loop by hand: `describe_graph` lists its nodes, "as set_function's expression can't write node 45 (sequence): ...". An agent may take to raw code for a loop it could write.
  - **Fix.** A reason of their own for the three: a loop isn't written back from its nodes, and a new one is written with `for`.
  - **Resolution: done** (2026-12-23). `LOOP_NODES`: "sequence, set and while nodes, which a loop is built of, aren't written back: write a new loop with `for`". The unit tests of the three modules and two live checks failed before. The comments are corrected.
  - Questioned by SRV-425 (2026-12-23)
- [x] **HLP-421 · `set_fx_map` counts a copied node's functions as shared ones, and can say "-1 comments" · follows HLP-419, generation 5** · `mcp_server/designer_helpers/fx_maps.py:304-312, 358-368` · confirmed · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** A function is told by its nodes' ids, and a node copied in Designer keeps them in a parameter set of its own. In the library's `scratches_2.sbs` two nodes with separate sets share ids, whole functions among them (read in the file).
  - **Scenario.** The copy goes with its 4 functions: "deleted 1 function". Or a comment is in one of the two only: its loss isn't said, or "-1 comments" is.
  - **Fix.** No count over deleted nodes, which no `sd` call can give (Rethink the design when fixes chain): count the functions left out on nodes that stay, with their comments, and the comments on the deleted nodes. Say in words
    that the functions only the deleted nodes held went with them, and the comments in those.
  - **Resolution: done** (2026-12-23). No count over deleted nodes: the functions left out of nodes that stay, their comments, and the comments on the deleted nodes, which only add up. Words tell the rest. The two live checks failed before. Of two nodes
    sharing a set, a function left out of both is deleted and counted once (a check).
- [x] **HLP-422 · Three more messages advise a function where one is refused, or a value where one is refused · follows HLP-420, generation 2** · `mcp_server/designer_helpers/graph_inputs.py:172-173, 258-263`, `sweep.py:198-202` · confirmed · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** `remove_graph_input` offers `set_function` for a function on a `colorswitch`. `fit_to_reference` offers it for the parameter itself. On an `exposecurve` that has a function, `set` says "set its value", which `set` refuses.
  - **Fix.** `_replacing` leaves out a `colorswitch`; the words "delete the function it has" for both parameters; `fit_to_reference` only if it costs a few words.
  - **Resolution: done** (2026-12-23). `_replacing` leaves out a `colorswitch` and an `exposecurve`; both refusals say to delete the function first; `fit_to_reference` says "if not a colorswitch". Unit tests, which failed before. Deleting a function on an
    `exposecurve` isn't measured: none is ever made there.
- [x] **TST-1441 · A docstring names the wrong category as the second to start · follows TST-1440, generation 3** · `tests/test_all_tools/workers.py:14` · confirmed · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** "editor_panels_and_fit starts next": `functions` does, since its time was corrected, and it makes the run's start checks.
  - **Fix.** Delete the parenthesis: `categories.py` holds the order.
  - **Resolution: done** (2026-12-23). The parenthesis is deleted.
- [x] **SRV-425 · A function with a `set` and no loop is told to write a loop · follows SRV-424, generation 2** · `mcp_server/function_text.py:99, 253` · confirmed · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** `LOOP_NODES` is given for the first `sequence`, `set` or `while` met, whether or not the function has a `while`.
  - **Scenario.** In an FX-Map a `sequence` and a `set` alone pass a value to the nodes below (GUIDE.md, FX-Maps, which says to write that in code). `describe_graph` says "write a new loop with `for`": an agent that does so drops the `set`.
  - **Fix.** `LOOP_NODES` only when the function's nodes include a `while`, else `NO_FORM`. The tests' rows without a `while` go back to it.
  - **Resolution: done** (2026-12-23). `LOOP_NODES` only when the function's nodes include a `while`. The expectations without one, unit and live, are `NO_FORM` again and failed before.
- [x] **SRV-426 · In `set_fx_map`, "the node has no input value `#w`" reads as the quadrant · follows SRV-423, generation 2** · `mcp_server/function_compiler.py:1131-1136`, `mcp_server/server_tools/fx_maps.py:177-185` · confirmed · found 2026-12-23 by a reviewer (Opus)
  - **Defect.** The refusal names the inner node ("square.patternsize: ... the node has no input value `#m` ... connect a value into it first"), and the value belongs to the FX-Map node. `_fed_refusal`'s words name the FX-Map node and not
    which function reads the value.
  - **Scenario.** An agent connects into `square`, which fails.
  - **Fix.** "the FX-Map node" for the kind `fxmap`, and the function's place before `_fed_refusal`'s words in `_compiled`.
  - **Resolution: done** (2026-12-23). "the FX-Map node has no input value ..." in an FX-Map's functions, in the compiler's two other messages too, and "6.patternrotation: 9.#v has nothing connected: ...". The rows of
    `test_an_input_value_set_function_would_refuse_is_refused` failed before.
