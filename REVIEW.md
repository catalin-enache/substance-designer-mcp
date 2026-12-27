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

**Last used:** PLG-46, SRV-484, HLP-464, INS-94, TST-1512, AGT-158.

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
| Low | 0 | 51 |
| **Total** | **0** | **53** |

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
| 2026-12-26, step 2 | Opus (developer) | 1 | 1 [1 Low] | 0 | 217,744 | 41 min |
| 2026-12-26, first round, step 2 | Sonnet | 2 | 11 [11 Low] | 10 [10 Low] | 381,950 | 7 min |
| 2026-12-26, first round, step 2 | settling | 1 | 0 | 0 | 154,897 | 24 min |
| 2026-12-26, the first round's fixes | Opus (developer) | 1 | 0 | 0 | 129,102 | 14 min |
| 2026-12-26, second round, step 2's fixes | Sonnet | 1 | 2 [2 Low] | 2 [2 Low] | 206,165 | 5 min |
| 2026-12-26, step 3 and the second round's fixes | Opus (developer) | 1 | 0 | 0 | 251,364 | 66 min |
| 2026-12-26, third round, step 3 | Sonnet | 3 | 11 [11 Low] | 11 [11 Low] | 724,677 | 10 min |
| 2026-12-26, third round, step 3 | settling | 1 | 0 | 0 | 182,829 | 13 min |
| 2026-12-26, the third round's fixes | Opus (developer) | 1 | 1 [1 Low-medium] | 1 [1 Low-medium] | 3,860 | 51 min |
| 2026-12-27, fourth round, step 3's fixes | Sonnet | 1 | 1 [1 Low] | 1 [1 Low] | 290,573 | 10 min |
| 2026-12-27, fourth round, step 3's fixes | settling | 1 | 0 | 0 | 342,814 | 63 min |
| 2026-12-27, step 4 and the fourth round's fixes | Opus (developer) | 1 | 0 | 0 | 197,643 | 39 min |
| 2026-12-27, fifth round, step 4 | Sonnet | 2 | 5 [5 Low] | 5 [5 Low] | 437,236 | 9 min |
| 2026-12-27, the fifth round's fixes and step 5 | Opus (developer) | 1 | 0 | 0 | 109,966 | 34 min |
| 2026-12-27, sixth round, the entire branch | Opus | 3 | 8 [8 Low] | 8 [8 Low] | 882,257 | 7 min |
| 2026-12-27, sixth round, the entire branch | settling | 1 | 0 | 0 | 154,064 | 5 min |
| 2026-12-27, the sixth round's fixes | Opus (developer) | 1 | 1 [1 Low] | 1 [1 Low] | 245,326 | 43 min |
| 2026-12-27, HLP-463's fix | Opus (developer) | 1 | 0 | 0 | 47,284 | 20 min |
| 2026-12-27, seventh round, the sixth round's fixes | Opus | 1 | 2 [2 Low] | 2 [2 Low] | 203,944 | 5 min |
| 2026-12-27, the seventh round's fixes | Opus (developer) | 1 | 0 | 0 | 43,004 | 18 min |
| 2026-12-27, eighth round, the entire branch | Opus | 3 | 8 [8 Low] | 8 [8 Low] | 883,193 | 7 min |
| 2026-12-27, the eighth round's fixes | Opus (developer) | 1 | 0 | 0 | 203,160 | 29 min |
| 2026-12-27, ninth round, the eighth round's fixes | Opus | 1 | 1 [1 Low] | 1 [1 Low] | 229,402 | 6 min |
| 2026-12-27, the ninth round's fix | Opus (developer) | 1 | 0 | 0 | 24,725 | 7 min |
| **Total** | | **32** | **52 [1 Low-medium, 51 Low]** | **50 [1 Low-medium, 49 Low]** | **6,547,179** | **533 min** |

## Review log

### 2026-12-26: step 2 of branch `function-values`, all the digits and a Value Processor's value

- **Scope:** `git diff 3e709cd7 dfeaeebb -- . ':(exclude)PLAN.md'`.
- **How:** two reviewers (Sonnet), one on the product code and docs, one on the tests. No tests run. A runner probed
  two suspicions in Designer (`temp/item146/.probes/r1_*.py`). Settled as wrong: both reviewers suspected that
  `node_stats` gives an old value once something else than the processor's own function changed. It gave the new value
  in 11 cases (a graph input, an upstream processor, the graph's size, a sampled image, a called function, an instanced
  graph, the seed), again after `undo_edits` and after the change was made again.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** SRV-466, SRV-467, HLP-457 to HLP-459, TST-1487 to TST-1492, all Low.
- **Checked and found fine:** every caller of the changed helpers; the temporary node's clean-up; 8-bit, 16-bit, half
  and 32-bit values stay apart in print; the parsing of the `VALUE=` line; every reader of `node_stats`' lines in the
  tests; the adapted unit tests. Older than this branch and left as it is: a job that fails after it printed its
  result line is reported as a success.

### 2026-12-26: the fixes of step 2's first round

- **Scope:** `git diff bdf00b17 bc8d5e5a -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer (Sonnet). No tests run, no probe needed.
- **Not verified:** none.
- **Resolutions assessed:** SRV-466, SRV-467, HLP-457 to HLP-459, TST-1487 to TST-1492. All hold for their case.
  SRV-467 and HLP-458 are questioned by SRV-468 and HLP-460, for a neighbour each.
- **Findings:** SRV-468, HLP-460, both Low, generation 2 (the longest chains). Step 2's reviews are done.
- **Checked and found fine:** the split in `describe.py` keeps the retries and both removals of the temporary node;
  every reader of the comparison lines; the live check that makes the pixels' read raise puts it back on every path.

### 2026-12-26: step 3, the named steps of a Pixel Processor's function

- **Scope:** `git diff 57ea8c7f 0f75eade -- . ':(exclude)PLAN.md'`.
- **How:** three reviewers (Sonnet): the compiler; the helpers, the server and the docs; the tests. No tests run. A
  runner probed seven suspicions in Designer (`temp/item146/.probes/v1_*.py`), each over 1,024 pixels, bit for bit.
  Settled as wrong, every value exact: a float4 step, whose two sides of the read's condition are one node; a `rand`
  read on one side of a condition and then outside it, or under a condition in a function with a loop, or as the second
  operand of `and` and `or`; the second and third reads of one call in a graph with output nodes, closed and open; a
  grey node with its own seed, or sampling a colour image; an int below 0, which prints what the function computes.
- **Not verified:** none.
- **Resolutions assessed:** SRV-468 and HLP-460, both hold.
- **Findings:** SRV-469 to SRV-472, HLP-461, HLP-462, TST-1493 to TST-1497, all Low.
- **Checked and found fine:** `set_function` builds the same nodes as before; the copy takes the node's size, seed,
  tiling, inputs and functions; nothing is left behind on a failure or an abort; the graph changed between the two jobs
  is refused; the code shared with `copy_node`, `sweep_param` and `preview_node`; the live comparisons use another
  node's own output, over every pixel, with no tolerance.

### 2026-12-27: the fixes of step 3's first round

- **Scope:** `git diff c8946346 acaac407 -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer (Sonnet), and a runner that read the steps of 935 randomly made functions in Designer
  (`temp/item146/.probes/z_*.py`), 140 of them with a loop, after showing that it sees a weakened rule fail. No number
  without a note was wrong. Three noted ones were (SRV-474), and four functions differed in a last digit (SRV-476).
  Settled as wrong, measured: the alpha of a grey node's float4 in the read's condition (200 random functions too), an
  unused component in a function with a loop, a cast of a whole int vector before its numbers are picked.
- **Not verified:** none.
- **Resolutions assessed:** SRV-469 to SRV-473, HLP-461, HLP-462, TST-1493 to TST-1497. All hold but SRV-470, questioned
  by SRV-474. The developer's row of the third round's fixes has the tokens its notice added, 3,860. Its context was
  compacted in between, so the real figure is larger.
- **Findings:** SRV-474 (Low-medium, generation 2), SRV-475, SRV-476 (Low).
- **Simplifications:** a read that stores the result first (`set`), to drop the rule, was measured and is wrong more
  often.
- **Checked and found fine:** the components that each kind of node reads (`_read_of`); `inf` as a name in the helpers.

### 2026-12-27: step 4, a step inside a loop at a pass

- **Scope:** `git diff 5159ef68 21b3c8ce -- . ':(exclude)PLAN.md'`, with the fixes of SRV-474 to SRV-476.
- **How:** two reviewers (Sonnet), one on the product code and docs, one on the tests. No tests run, no probe needed. The
  developer had read 1,107 steps at a pass of 420 random functions with loops, none wrong.
- **Not verified:** none.
- **Resolutions assessed:** SRV-474 to SRV-476, all hold.
- **Findings:** SRV-477 to SRV-479, TST-1498, TST-1499, all Low. Step 4's reviews are done.
- **Not worth a fix:** `_resource`'s `loops`, `samples` and `variables` don't see into another package's function that a
  graph wired by hand calls, so `set_function` misses its refusal of a loop there. No text can make such a call, and the
  gap is older than the branch. Also, whether `i@k` is taken for a counter that nothing reads depends on the body's last
  statement; the value is right either way.
- **Checked and found fine:** `set_function` and the ordinary steps build what they did; where a pass's value is recorded,
  for counters, names changed several times, names on several levels and loops of 0 passes; the kept variables' names;
  the live comparisons, over every pixel with no tolerance; the wording against what is measured.

### 2026-12-27: the entire branch, first Opus round

- **Scope:** `git diff main...012d4dc6 -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`.
- **How:** three reviewers (Opus): the compiler; the tools, helpers and docs; the live self-test. The lead checked the
  compiler's and the tolerance's points in plain Python. A runner probed two suspicions in Designer
  (`temp/item146/.probes/w_*.py`). Settled as wrong, measured: `export_outputs` and `node_stats` know a value's type as
  the first read after a package is loaded again.
- **Not verified:** none.
- **Resolutions assessed:** all of SRV-466 to SRV-479, HLP-457 to HLP-462, TST-1487 to TST-1499. All hold but SRV-477,
  SRV-468 and TST-1488, questioned by SRV-480, SRV-481 and TST-1500.
- **Findings:** SRV-480, SRV-481, TST-1500 to TST-1505, all Low. The longest chain still growing is SRV-467, SRV-468,
  SRV-481, of generation 3. The developer's context was compacted while it fixed them, and its notice gave fewer tokens
  than the one before, so its row has that notice's whole figure.
- **Not worth a fix:** when a function's only loop is unused, a name that only an unreached item of a list reads is given
  instead of refused (`_computes`). Its value is right, and the check would need a third compile. Also, asking for `n1`,
  a name `describe_graph` made up for a function without a kept text, is refused as having no named steps, with no way on.
- **Checked and found fine:** `set_function` builds the same nodes as main; every other tool changes only in refusing a
  value with a clear line; the copy and the temporary nodes are deleted on an error and on an abort; the older checks
  still guard their point; no code that a later fix left unneeded; the design is about as simple as its promises allow.

### 2026-12-27: the fixes of the entire branch's first round

- **Scope:** `git diff c969fba5 fa57a7e3 -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer (Opus). No tests run. Whether a second read could give the first one's image, now that the first
  compute is gone, goes to the developer with TST-1506: `temp/item146/.probes/v1_c4.py` on the new code tells.
- **Not verified:** none.
- **Resolutions assessed:** SRV-480, SRV-481, TST-1500 to TST-1505, HLP-463. All hold for what they name. TST-1505 is
  questioned by TST-1506, as its fix dropped an older guard, and HLP-463 by HLP-464, for its words.
- **Findings:** TST-1506, HLP-464, both Low, of generation 2.
- **Not worth a fix:** the margin of SRV-481 is twice the rounding it covers. So a difference up to a hundred-thousandth
  above the tolerance can print as larger beside `over ...: 0 px`: two 16-bit maps 58,982 steps apart at a tolerance of
  0.9. A narrower margin would only make it rarer.
- **Checked and found fine:** nothing still speaks of the grey node's rule; a failed call or an empty image fails the
  checks; the temporary output is removed on an abort; the guide and the compiler say the same of a `rand` in a function
  with a loop.

### 2026-12-27: the entire branch, second Opus round

- **Scope:** `git diff main...993041ae -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`.
- **How:** three reviewers (Opus), the same areas as the first round. The lead checked the compiler's points in plain
  Python. No probe needed.
- **Not verified:** none.
- **Resolutions assessed:** all of SRV-466 to SRV-481, HLP-457 to HLP-464, TST-1487 to TST-1506. All hold for what they
  name. Four are questioned for a neighbour: SRV-480, TST-1490, SRV-469 and TST-1503.
- **Findings:** SRV-482 to SRV-484, TST-1507 to TST-1511, all Low. One changes what an agent reads, SRV-482, and one
  corrects an answer's words, SRV-483. The others are tests and docstrings. The longest chain still growing is SRV-477,
  SRV-480, SRV-482, of generation 3, so its fix rethinks the design. The developer's context was compacted again before
  these fixes, so its row has its notice's whole figure.
- **Not worth a fix:** the advice for a name bound in three loops, first in one, then outside, then changed by the other
  two (SRV-478's text compares only the first loop and the last). A failed call in three places of `measure` ends the
  category's later checks. The function graphs of `CALLED` stay until the category's clean-up.
- **Checked and found fine:** no wrong value of a step and no missing note; `set_function` and `set_fx_map` build what
  main builds; nothing is left in the graph or the undo history; every other tool changes only in refusing a value; the
  guide's facts and README against the code.

### 2026-12-27: the fixes of the entire branch's second round

- **Scope:** `git diff 9ce4439a d9600fee -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer (Opus). The developer measured the reviewer's open question with its fix (`s9_zero.py`).
- **Not verified:** none.
- **Resolutions assessed:** SRV-482 to SRV-484, TST-1507 to TST-1511. All hold for what they name. TST-1508 is
  questioned by TST-1512, for the guide's words.
- **Findings:** TST-1512, Low, of generation 3.
- **Not worth a fix:** the refusal "its result uses no name that can be read" leaves out the names inside a loop when the
  only name outside the loops is a text that a loop changes. No function a material needs does that. Also, a loop's
  number bound again as a list after the loop isn't in the list of steps, though it can be read.
- **Checked and found fine:** `asked` takes the same steps as before; the refusals' words for every way a name can be
  bound; each changed row fails when its fact is false.

---

## High

## Medium-high

## Medium

## Low-medium

- [x] **SRV-473 · A step beside one whose `rand` is drawn on one side of a condition can be given wrong, without a note** · `mcp_server/function_compiler.py, stepped` · measured · found 2026-12-26 by the developer (Opus)
  - **Defect.** Steps were judged whole, and a called function graph as if it kept the order of its argument's components. A `rand` left out by the function was then read together with others, which got other values.
  - **Scenario.** `d = rand(1.0); e = rand(1.0); v = float2(d, e); float4(v.x if $pos.x > 0.5 else 0.0, v.y, 0.0, 1.0)`: `v.y` was wrong where the side is not taken. With a function graph that swaps two components, `v = swapped(float2(rand(1.0), $pos.x)); k = rand(1.0); float4(v.y if $pos.x > 0.5 else 0.0, k, v.x, 1.0)`: `k` was wrong. Both were seen in Designer.
  - **Fix.** Judge each number of a step alone, and take an argument of a function graph as one that may not be computed.
  - **Resolution: done**.
    - **Test:** `test_a_step_whose_rand_the_function_may_not_draw_is_read_apart`, and live cases for both, failed before the fix (`temp/item146/out/f_fail_swapped.log`).
    - **Cause:** the rule worked by whole nodes, while Designer computes component by component.
    - **Fix:** the rule of SRV-470's resolution.
    - **Also covered:** the vector that a called function graph gives.

- [x] **SRV-474 · The note promises more than holds: a noted number can be wrong where the function does compute it** · `mcp_server/function_compiler.py, Steps; mcp_server/server_tools/measure.py` · measured · follows SRV-470, generation 2 · found 2026-12-27 by the runner (Sonnet)
  - **Defect.** The note says that a `rand` "that the function doesn't compute ... is drawn for this read alone", and the docstring that the number "was right wherever the function computes it". Naming a `rand` node in a read can move where the function itself draws.
  - **Scenario.** Measured (`temp/item146/.probes/z_min7.py`, T2): `v = float2(rand(2.0), rand(1.0)) if $pos.x < 0.5 else float2(0.5, 0.5); float4(1.0, 0.5, (v.y if $pos.x > $pos.y else v.x), 0.5)`. `v.x` reads 1.962076 at (0,0), where the function gives 1.375360. The maker takes the noted value as the function's own there.
  - **Fix.** The note says that the values of these numbers may not be the function's own, at any pixel. The docstring, GUIDE.md and the tool's description say the same. No other form of the read was right: the `set` form failed on 62 of 396 functions.
  - **Resolution: done**.
    - **Test:** `tests/unit/test_node_steps.py` (the note's text), and the live `check_a_rand_the_function_doesnt_compute_everywhere` with this function. Both failed on the old note.
    - **Cause:** the note promised values that are right wherever the function computes them, and naming a `rand` in a read can move where the function draws its others.
    - **Fix:** the note is "the values of v.x and v.y may not be the function's own: a `rand` in each may draw another number here". The rule that picks the numbers is unchanged.
    - **Also covered:** the tool's description, the compiler's docstrings and GUIDE.md, with a "designer facts" check that naming a `rand` moves a draw.


## Low

- [x] **SRV-466 · `_NodePixels`' docstring names the wrong function** · `mcp_server/server_tools/measure.py:88` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** It says "_node_pixels adds the note". `_decoded` adds it since the split, and `node_stats` calls `_decoded` directly.
  - **Scenario.** Whoever changes the note looks in the wrong function.
  - **Fix.** Name `_decoded`.
  - **Resolution: done**.
    - **Test:** none needed, a docstring.
    - **Cause:** the split of `_node_pixels` moved the line that adds the note, and the docstring kept the old name.
    - **Fix:** it names `_decoded`.

- [x] **SRV-467 · `against` prints a one-bit difference as `max 0.000000`** · `mcp_server/server_tools/measure.py, _diff_lines` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** `max %.6f` and `mean %.6f` round a difference of a 32-bit float's last bits to zero, while the points and min and max of the same call now show the two values apart.
  - **Scenario.** A maker compares two nodes that must be equal, reads `diff: max 0.000000` and takes them as equal, though pixels differ. This is what the step is about: no two different values read alike.
  - **Fix.** Print a difference that is not zero so that it never reads as zero, as `_figure` does for the tolerance. Keep the readers of these lines working.
  - **Resolution: done**.
    - **Test:** `test_a_difference_of_one_last_bit_never_reads_as_zero` (`tests/unit/test_pixels.py`), and a live case in `check_node_stats_prints_every_digit`. Both failed on `max 0.000000 ... mean 0.000000`.
    - **Cause:** `%.6f` rounds anything below 0.0000005 to zero.
    - **Fix:** max and mean go through `_figure` with 6 significant digits, as the tolerance on the same line does. They read `0` only when nothing differs.
    - **Also covered:** the readers of the line in `tests/`, `examples/`, `client/` and `mcp_server/`; `same_image` (`node_copies/readings.py`) changed. `preview_maps` uses `_figure` already. `compare_to_reference(aligned=True)` keeps 4 decimals: it measures how close tones are, and claims no equality.
  - Questioned by SRV-468 (2026-12-26)

- [x] **HLP-457 · `sweep_param` refuses a value view, or a mistyped output, only after it set the parameter** · `mcp_server/designer_helpers/sweep.py:195-197` · confirmed · found 2026-12-26 by the developer (Opus) and a reviewer (Sonnet)
  - **Defect.** `_output_to_read` runs inside `_try_values`, after the first value is set. `fit_to_reference` calls it before anything changes.
  - **Scenario.** A refused call sets the user's parameter and puts it back, so the package can show as modified.
  - **Fix.** Call `_output_to_read(view, output)` before `_before`. `check_a_sweep_failing_on_its_output_is_rolled_back` relies on the late failure: give it another way to fail after a value is set.
  - **Resolution: done**.
    - **Test:** `test_a_sweep_of_an_output_it_cant_read_sets_nothing` (`tests/unit/test_put_backs.py`) failed with `DID NOT RAISE`. Two live checks, a value as the view and a mistyped output, failed as the refusal also said that Undo took a change back.
    - **Cause:** the output was resolved only inside the loop that sets the values.
    - **Fix:** `sweep_param` calls `_output_to_read` before `_before`. The live check of a late failure now makes the read of the pixels raise, and puts it back in a `finally`.
    - **Also covered:** `fit_to_reference` refuses first already.

- [x] **HLP-458 · A `cast` passes a number as an `SDTexture`** · `mcp_server/designer_helpers/core.py:724-727, describe.py `_with_node_texture`` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** With `values=True`, `_texture` returns a float, a bool, an int or a vector's struct, and `use` gets it as an `SDTexture`. The docstring and three annotations are false on that path, and mypy can't see it.
  - **Scenario.** The next user of `_with_node_texture` (the `steps` option) builds on types that lie.
  - **Fix.** Separate "compute with a temporary output node, wait until the output holds something" from "read its texture", each with its own true type.
  - **Resolution: done**.
    - **Test:** none new, as behaviour stays. The unit and live checks of the path passed before and after, the abort checks included.
    - **Cause:** one function both computed and read a texture, so a number had to pass as one.
    - **Fix:** `_with_computed_output` (`describe.py`) computes and hands over what the output holds, generic in its type. `_with_node_texture` is the texture case on top of it, and `dump_node_pixels` reads a value as an `SDValue`.
    - **Also covered:** every caller of `_texture` excludes value outputs first.
  - Questioned by HLP-460 (2026-12-26)

- [x] **HLP-459 · `export_outputs`' helper docstring says the last line names a value output, which isn't always so** · `mcp_server/designer_helpers/save_export.py:346-348` · confirmed · found 2026-12-26 by two reviewers (Sonnet)
  - **Defect.** When a requested name is missing too, "no output named ..." is printed after it. When nothing was saved, the error names it.
  - **Scenario.** A reader of the code relies on the last line.
  - **Fix.** Say that a line of the result, or the error, names it.
  - **Resolution: done**.
    - **Test:** none needed, a docstring.
    - **Cause:** it described only the common case.
    - **Fix:** it says that a line of the result names the output, or the error when nothing was saved.

- [x] **TST-1487 · The guide says an int past 16777216 is rounded, and names only a scalar; the int3 test value hides the rounding** · `mcp_server/GUIDE.md:669, tests/test_all_tools/measure/values.py:18` · measured · found 2026-12-26 by two reviewers (Sonnet)
  - **Defect.** Measured (`temp/item146/.probes/r1_ints.py`): each component of an int vector is rounded too (16777219 gave 16777220, 2147483646 gave 2147483647). The test's 2147483647 is rounded to 2147483648 and clamped back, so it reads as exact, which another processor may not do.
  - **Scenario.** An agent takes int vectors as exact. On Windows the int3 case may fail.
  - **Fix.** The guide says each component is rounded. The int3 case expects a component that a 32-bit float holds exactly, and the "designer facts" check covers one rounded component of a vector.
  - **Resolution: done**.
    - **Test:** a new "designer facts" case, `int3(16777217, 5, 16777219)` giving `16777216, 5, 16777220`.
    - **Cause:** only a scalar had been measured.
    - **Fix:** the guide says "alone or in a vector". The int3 case uses 2147483520, which a 32-bit float holds exactly.

- [x] **TST-1488 · The guide's `compare_to_reference` clause lost "if wanted"** · `mcp_server/GUIDE.md:56-57` · confirmed · found 2026-12-26 by two reviewers (Sonnet)
  - **Defect.** It read "(add it to the graph with an `apply_edits` `bitmap` op if wanted)" and now "(`apply_edits`' `bitmap` op adds it to the graph)".
  - **Scenario.** An agent takes the op for a step the comparison needs, and adds a node to the user's graph.
  - **Fix.** Say again that it is optional, within the core's budget.
  - **Resolution: done**.
    - **Test:** none needed, docs.
    - **Cause:** the words were cut to fit the core's budget.
    - **Fix:** "if wanted" is back, within the budget.
  - Questioned by TST-1500 (2026-12-27)

- [x] **TST-1489 · The exact colour check accepts a longer alpha** · `tests/test_all_tools/measure/checks.py:991` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** `'R=0.2, G=0.4, B=0.6, A=0.8' in t` also passes on `A=0.85`, which the old `A=0.8000` refused.
  - **Scenario.** A wrong alpha passes.
  - **Fix.** Compare the end of the line.
  - **Resolution: done**.
    - **Test:** on a line ending `A=0.85` the old comparison is true and the new one false.
    - **Cause:** a comparison of a part of the line, once the fixed decimals were gone.
    - **Fix:** the check compares the end of the text.
    - **Also covered:** the bitmap colour check has the same form, and its last value already has all its digits.

- [x] **TST-1490 · The library graph's value is read as 0.0, the same as no value set** · `tests/test_all_tools/measure/values.py:94` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** The case expects `0.0`, which a helper returning a default would give too.
  - **Scenario.** The read of a library value graph could break unseen.
  - **Fix.** Set its value parameter to another number and expect that.
  - **Resolution: done**.
    - **Test:** the changed check itself: it expects 0.1, which a default of 0 fails.
    - **Cause:** the case used the library graph's default.
    - **Fix:** `float_value` is set to 0.1.
  - Questioned by TST-1508 (2026-12-27)

- [x] **TST-1491 · Sentences in the new tests that say something else than the tests do** · `tests/test_all_tools/measure/values.py:108, 202-206, categories.py:47-51, tests/unit/test_node_stats.py:3, test_export_outputs.py:2` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** The facts check's docstring says every special case is also read through `#k`; only the large int is. A label says "the read's step not undone", though the read's step is undone and not counted. The timing clause in `categories.py` cuts the list of tools from what introduces it. Two docstrings point at `measure/checks.py` for checks that are in `measure/values.py`.
  - **Scenario.** A reader trusts coverage that is not there, or looks in the wrong file.
  - **Fix.** Make each say what is so.
  - **Resolution: done**.
    - **Test:** none needed, docstrings, a label and a comment.
    - **Cause:** the text was written before the tests took their final form.
    - **Fix:** all five places say what is so.

- [x] **TST-1492 · Loose types in the new unit test** · `tests/unit/test_node_stats.py:140, 149, 169` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** `VALUES` comes out as `dict[str, object]`, `_giving` takes `value: object`, and `printed = json.loads(...)` is an implicit `Any`.
  - **Scenario.** mypy checks nothing through them.
  - **Fix.** `dict[str, bool | int | float | SimpleNamespace]`, the same union for `value`, and `printed: object`.
  - **Resolution: done**.
    - **Test:** mypy strict passes.
    - **Cause:** types left to inference.
    - **Fix:** `type Held = bool | int | float | SimpleNamespace` for `VALUES` and `_giving`, and `printed: object`.

- [x] **SRV-468 · At `tolerance: 0`, `against` can print a max above zero beside `over 0: 0 px`** · `mcp_server/server_tools/measure.py:203, _over` · confirmed · follows SRV-467, generation 2 · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** `_over` counts `differences > tolerance + 1e-9`. The margin is there for integer formats (SRV-352), and it hides differences below 1e-9.
  - **Scenario.** Two 32-bit float outputs one last bit apart at 0.001: `max 0.000000000116415 ... over 0: 0 px (0.00%)`. The line contradicts itself. Before SRV-467's fix the max read zero too.
  - **Fix.** No margin at tolerance 0: equal values give exactly 0.
  - **Resolution: done**.
    - **Test:** in `tests/unit/test_pixels.py`, two floats one last bit apart at tolerance 0; it failed before the fix.
    - **Cause:** the fixed margin of 1e-9 was larger than the difference between small 32-bit floats.
    - **Fix:** the margin is relative, `tolerance * (1 + 1e-9)`, so it is zero at tolerance 0.
    - **Also covered:** `map_comparison.py` uses the same function.
  - Questioned by SRV-481 (2026-12-27)

- [x] **HLP-460 · One generic error line, "produced no texture or value", for two cases** · `mcp_server/designer_helpers/describe.py:508` · confirmed · follows HLP-458, generation 2 · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** The split made one line for an image output and a value output (`.claude/rules/docs.md`: cases that differ get lines of their own).
  - **Scenario.** An image that computes nothing is said to give no texture or value.
  - **Fix.** Name the one the output should hold, with `_gives_a_value(read)`.
  - **Resolution: done**.
    - **Test:** in `tests/unit/test_node_stats.py`, failed before the fix. No live check: every atomic node tried gave a texture.
    - **Cause:** the split of the helper left one message for both.
    - **Fix:** `_with_computed_output` says "value" or "texture", by the type of the output.

- [x] **SRV-469 · A constant that is not finite makes the read of any step fail with a NameError** · `mcp_server/server_tools/function_steps.py:28` · measured · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** `'dump_steps(%r, %r, ...)' % (graph, target, ...)` writes a held infinity as the bare name `inf`. `set_function` with `changes` sends its target the same way (`server_tools/functions.py`, older than this branch), and an expression holding `1e400` fails there too.
  - **Scenario.** Measured (`temp/item146/.probes/v1_c567.py 6`, `v1_c6b.py`): a function holding `$pos.x * 1e39` computes infinity, and `node_stats(steps=...)` gives `NameError: name 'inf' is not defined`, whichever step is asked.
  - **Fix.** Send the data as JSON and read it with `json.loads` in Designer, measured to work. The same in `set_function`'s two calls.
  - **Resolution: done**.
    - **Test:** `test_a_call_of_the_helpers_may_hold_an_infinity`, the live case "a constant past the largest float" and `check_an_infinite_number_is_built_and_changed`. All failed with the NameError.
    - **Cause:** `%r` writes an infinite float as the bare name `inf`.
    - **Fix:** `inf` is a name of the helpers (`designer_helpers/core.py`), one line for every call, in place of the JSON suggested.
    - **Also covered:** every `%r` of a call into the helpers. `set_function`, `set_function_resource`, `set_fx_map` and `dump_steps` can hold such a float.
  - Questioned by TST-1509 (2026-12-27)

- [x] **SRV-470 · A component of a step that the function's result doesn't use is given without a note** · `mcp_server/function_compiler.py, Steps` · measured · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** Without a loop, Designer computes only the components the result reads. The compiler judges by whole nodes, so a `rand` in another component is drawn for the read alone, and the result doesn't say so.
  - **Scenario.** Measured (`v1_c2.py`): `n = float2(rand(1.0), rand(1.0)); k = rand(1.0); float4(n.x, k, 0.0, 1.0)`. `n.x` and `k` are right. `n.y` prints a draw that the function never makes, as if it were its own.
  - **Fix.** Say it in the result, in the simplest way that is always true. One wording that covers every case where the function does not compute a value is better than one per cause.
  - **Resolution: done**.
    - **Test:** `test_a_step_whose_rand_the_function_may_not_draw_is_read_apart`, and the live case "in a component the result doesn't use: said", which failed with no note.
    - **Cause:** a step was judged whole.
    - **Fix:** each number of a step is judged alone (`stepped`, `_draws_apart`, `_components`). A number that needs a `rand` which the function does not surely compute at every pixel is read in a compute of its own, and one wording says so. A name that no node of the result needs is refused.
    - **Also covered:** the alpha of a grey processor, and SRV-473.
  - Questioned by SRV-474 (2026-12-27)

- [x] **SRV-471 · The note about one side of a condition appears for a `rand` drawn at every pixel** · `mcp_server/function_compiler.py:921-925` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** `apart` looks for a `rand` anywhere below the step, those the function computes at every pixel included.
  - **Scenario.** `h = rand(1.0); a = h * 2.0; a if h > 0.5 else 0.0`, step `a`: the result says that the `rand` in `a` is drawn for this read alone. It is the function's own at every pixel. The step also takes a compute of its own.
  - **Fix.** Look only at the nodes that are not computed at every pixel.
  - **Resolution: done**.
    - **Test:** the entry's function as a row of the same unit test, and a live case. The compiler marked `a` before the fix (`temp/item146/out/f3_before.log`).
    - **Cause:** anything read on one side of a condition was marked.
    - **Fix:** what the function computes at every pixel is taken away first.

- [x] **SRV-472 · A step used only by a list item that nothing reaches is given, with a note about a condition that is not there** · `mcp_server/function_compiler.py:897-906` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** The name counts as used because the list reads it. The function has no nodes for it, so its `rand` is built for the read alone. The module's docstring says such a name is refused.
  - **Scenario.** `a = rand(1.0); points = [a, 0.5]; points[1]`, step `a`: a draw that is not the function's, explained by a condition the function does not have.
  - **Fix.** Refuse it like any name the result does not use, by what feeds the result.
  - **Resolution: done**.
    - **Test:** the refusals in `tests/unit/test_function_steps.py`. `a` was given before the fix (`f3_before.log`).
    - **Cause:** "used" was judged by names.
    - **Fix:** it is judged by the nodes that feed the result, and so is the list of steps in the refusal.

- [x] **HLP-461 · A compute that fails names the copy, which is gone by then** · `mcp_server/designer_helpers/describe.py:507, function_steps.py:98` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** `'node %s produced no %s'` takes the identifier of the node it computed, here the throwaway copy.
  - **Scenario.** The agent gets the id of a node that is not in its graph.
  - **Fix.** Name the node asked for, as "the copy of node X".
  - **Resolution: done**.
    - **Test:** `test_a_compute_that_fails_names_the_node_asked_for`, failed on the message.
    - **Cause:** the shared helper named the node it computed.
    - **Fix:** the error says "the copy of node X".

- [x] **HLP-462 · Loose types and an outdated list of callers** · `mcp_server/designer_helpers/describe.py:578, function_steps.py:49, mcp_server/server_tools/measure.py:70` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** `_write_pixels` returns `dict[str, int | str]` for fixed keys, and `_AS_READ` is a `dict[str, Json]`. `_Layout`'s docstring lists the helpers that print it, without `dump_steps`.
  - **Scenario.** mypy cannot see a missing or misspelt key.
  - **Fix.** A `TypedDict`, `dict[str, bool | str]`, and a docstring that names `_write_pixels`.
  - **Resolution: done**.
    - **Test:** mypy strict passes.
    - **Cause:** types left as they came.
    - **Fix:** a `TypedDict` for `_write_pixels`, `dict[str, bool | str]` for `_AS_READ`, and the docstring names `_write_pixels`.

- [x] **TST-1493 · A unit test compares paths written with `/`** · `tests/unit/test_node_steps.py:254` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** `== ['/out/0.raw', '/out/1.raw']`, while the helper builds them with `os.path.join`.
  - **Scenario.** The test fails on Windows.
  - **Fix.** Build the expected paths with `os.path.join`.
  - **Resolution: done**.
    - **Test:** the test itself. Windows was not tried.
    - **Cause:** a path written by hand.
    - **Fix:** `os.path.join`.

- [x] **TST-1494 · A comment points at PLAN.md, which ends with the branch** · `tests/unit/test_function_steps.py:62` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** "(PLAN.md of this branch: read apart, ...)".
  - **Scenario.** After the merge the reader finds no such file.
  - **Fix.** Point at the compiler's docstring, Steps.
  - **Resolution: done**.
    - **Test:** none needed, a comment.
    - **Cause:** the branch's plan was at hand.
    - **Fix:** it points at the compiler's docstring.

- [x] **TST-1495 · The live checks of the steps leave out setups a material has** · `tests/test_all_tools/measure/steps.py:124-198` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** Every `rand` case runs on a colour node with the default seed, the same as the copy. No case has a grey node with a seed of its own, a `rand` under a condition in a function with a loop, a float4 step made of `rand`s, a connected input value or a graph input, nor several reads in a graph with an output node.
  - **Scenario.** Each was measured exact (`v1_c1.py`, `v1_c3.py`, `v1_c4.py`, `v1_c567.py`), and a later change could break it unseen.
  - **Fix.** Add them, in as few cases as hold them all.
  - **Resolution: done**.
    - **Test:** the new live cases passed from the start, as measured before. Each of five was shown to fail with one line of the code broken: the seed not copied, the links not copied, every read giving the first, the function not run first, only the first number of the result needed. The graph input shares its case with the input value, and nothing of its own was broken.
    - **Cause:** the cases followed the first measurements.
    - **Fix:** cases for a grey node with its own seed, an input value and a graph input, several reads beside an output node, a `rand` under a condition with a loop, and a float4 of `rand`s.

- [x] **TST-1496 · The first case's name and comment say more than it holds** · `tests/test_all_tools/measure/steps.py:56-57` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** "nine steps of 21 numbers" are 17, and "each type" leaves out int2 and int4.
  - **Scenario.** A reader trusts coverage that is not there.
  - **Fix.** Correct the count, and add the two types or drop "each type".
  - **Resolution: done**.
    - **Test:** the case itself.
    - **Cause:** the comment was not kept up.
    - **Fix:** int2 and int4 are in: eleven steps of 23 numbers.

- [x] **TST-1497 · Loose types in the new unit test** · `tests/unit/test_node_steps.py:46, 59` · confirmed · found 2026-12-26 by a reviewer (Sonnet)
  - **Defect.** `ast.literal_eval(call)` leaves five implicit `Any`s, and `layout` returns `dict[str, int | str]`.
  - **Scenario.** mypy checks nothing through them.
  - **Fix.** Cast to the tuple it is, and return the `_Layout`.
  - **Resolution: done**.
    - **Test:** mypy strict passes.
    - **Cause:** implicit `Any` from `literal_eval`.
    - **Fix:** a cast to the tuple it is, and `_Layout`.

- [x] **SRV-475 · A `rand` in another package's function graph is not seen, and the next step is wrong without a note** · `mcp_server/designer_helpers/functions.py:360, _resource` · measured · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** `'rand'` is looked for among the graph's own nodes and the calls inside its package. An instance of another package's function counts as one that doesn't draw.
  - **Scenario.** Measured (`z_cases.py`): `zhand`, made by hand, instances a function of another package which draws. `c = zhand(1.0); kk = rand(1.0); float4(c if $pos.x > 0.5 else 0.0, kk, 0.0, 1.0)`, steps `c` and `kk`: `kk` is wrong on half the pixels, with no note.
  - **Fix.** Count an instance of another package's function as one that may draw.
  - **Resolution: done**.
    - **Test:** `test_a_call_of_another_packages_function_graph_may_draw`, and the live `check_a_rand_of_another_packages_function` with two packages: `k` was wrong at 512 of 1,024 pixels with no note.
    - **Cause:** a call of another package's function was left out of `calls`, so its `rand` was never seen.
    - **Fix:** `_resource` sets `rand` when the graph calls another package's function.
    - **Also covered:** every reader of `rand`. `_resource`'s `loops`, `samples` and `variables` have the same gap, not fixed: see the review log, step 4.

- [x] **SRV-476 · "Bit for bit" cannot hold: the last digit depends on what else is computed** · `mcp_server/function_compiler.py, Steps and compile_steps` · measured · found 2026-12-27 by the runner (Sonnet)
  - **Defect.** The docstrings promise the function's own bits. Designer's last digit changes with what else a function computes, in the function itself too.
  - **Scenario.** Measured (`z_ulp.py`): `s4 = $pos.y; s6 = -s4; float4(s6, $pos.y, 0.0, 1.0)` at (14,14). `s6` reads -0.90625 with `s4`, as the output does, and -0.90624994 alone. 4 of 795 random functions without a loop differed so.
  - **Fix.** Say where an agent reads it that a step's last digits can differ from the function's by a rounding, and that two pixels of one read compare with each other.
  - **Resolution: done**.
    - **Test:** the live `check_what_else_is_computed_changes_a_last_digit`, a "designer facts" check.
    - **Cause:** Designer rounds the last digit by what else it computes.
    - **Fix:** the tool's description, the compiler's docstrings and GUIDE.md say so. The fix proposed here was wrong in one part: two pixels of one read don't always compare as in the function either (measured, 29 of 1,024 pixels in one function), and the description says that too.

- [x] **SRV-477 · A refusal advises a step that is then refused** · `mcp_server/function_compiler.py:964, 995-1019` · confirmed · found 2026-12-27 by two reviewers (Sonnet)
  - **Defect.** The advice (write `t@0` to `t@3`, or write `h`) is composed before the compiler checks that the function computes the name, and that it is no list and no text. The list of steps in the refusal of an unknown name takes the first place a name is bound, not the one a pass would read.
  - **Scenario.** `lost = x + 1` in a loop, never used: `lost` says "write `lost@0` to `lost@3`", and `lost@0` is refused as unused. So do a list in a loop, and `stray@1` for an unused name outside it.
  - **Fix.** Check that the name can be read at all before advising a form of it.
  - **Resolution: done**.
    - **Test:** rows of `test_function_steps.py::test_a_name_that_is_no_step_is_refused` (`lost`, `lost@9`, `stray@1`, `near`, `points@1` and texts), which failed as the refusal advised a form. A live row for `stray@1` fails on the compiler from before the fix.
    - **Cause:** the advice was composed before the compiler checked that the name can be read.
    - **Fix:** `asked` and `_asked_at_a_pass` refuse an unused name, a list or a text first. The steps listed for an unknown name are exactly those `asked` accepts (`_steps_listed`).
    - **Also covered:** a text bound outside loops, and a name bound in two loops in a row, were listed as steps and then refused. Both are gone from the list, with tests.
  - Questioned by SRV-480 (2026-12-27)

- [x] **SRV-478 · The advice for a name bound in two loops in a row breaks a name that adds up** · `mcp_server/function_compiler.py:661-664` · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** "give it a name of its own in each" is followed by renaming, which stops the loops from handing the value on.
  - **Scenario.** `h = 0.0`, a loop with `h = h + $pos.x`, another with `h = h * 0.5`: renamed, `h` no longer adds up. A copy `a = h` is refused as unused. Only `a = h + $pos.x` followed by `h = a` works.
  - **Fix.** Say that form when the name is also bound before the loops.
  - **Resolution: done**.
    - **Test:** the `x@1` row of the same test failed on the old advice, and `test_a_value_named_first_in_each_loop_is_read_where_one_name_adds_up_through_both` checks that the new advice compiles.
    - **Cause:** one advice covered a name of each loop's own and a name handed from one loop to the next.
    - **Fix:** the second case now says to name the value first in the loop wanted, as in `a = x + 1` then `x = a`, and to ask for `a` at a pass.
    - **Also covered:** a name unused in both loops is refused as unused.

- [x] **SRV-479 · The `steps` parameter doesn't say when in a pass the value is taken** · `mcp_server/server_tools/measure.py:341-344` · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** Only the compiler's docstring says "at the end of each pass".
  - **Scenario.** A body with `t = t + a` and then `t = t * 0.5`: the agent can't tell which of the values `t@1` is, and blames the wrong line.
  - **Fix.** Say "as that pass ends".
  - **Resolution: done**.
    - **Test:** `test_node_steps.py::test_the_parameter_says_when_in_a_pass_a_value_is_taken` failed on the old text. Live, `total` gets two values in one pass, and `total@0` and `total@2` are the second.
    - **Cause:** only the compiler's docstring said when the value is taken.
    - **Fix:** the parameter says "as that pass ends".
    - **Also covered:** no other text describes a pass.

- [x] **TST-1498 · bool and int4 are not checked live at a pass** · `tests/test_all_tools/measure/steps.py:146-164` · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** `far@1` is true at all 1,024 pixels, and so is `far@0`, so another pass's value passes. int4 at a pass has only a unit test of the nodes made.
  - **Scenario.** A wrong pass of a bool, or an int4 that Designer computes otherwise in a loop, goes unseen.
  - **Fix.** Read `far@2`, which differs by pixel, and add an int4 to the body.
  - **Resolution: done**.
    - **Test:** with the compiler made to keep the pass before, `far@2` fails at 637 pixels and the int4 `o@1` at 1,024.
    - **Cause:** `far@1` is true at every pixel, as `far@0` is, and the case held no int4.
    - **Fix:** the case reads `far@2`, and an int4 `o` at pass 1.
    - **Also covered:** in that run, the rows that still passed were steps outside loops or at pass 0, where the mistake changes nothing.

- [x] **TST-1499 · A comment gives a wrong count** · `tests/test_all_tools/measure/steps.py:130` · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** "sixteen steps of 26 numbers" hold 25.
  - **Scenario.** The same slip as TST-1496.
  - **Fix.** Drop the count, which nothing needs.
  - **Resolution: done**.
    - **Test:** none, it is a comment.
    - **Cause:** a count written by hand.
    - **Fix:** the comment is dropped.
    - **Also covered:** nothing else was recounted.

- [x] **SRV-480 · A name that a shallower, unused loop also binds is refused as not computed** · `mcp_server/function_compiler.py, _asked_at_a_pass, _steps_listed` · measured · follows SRV-477, generation 2 · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** The depth of the loops is taken from every place that binds the name, unused ones included. Only then does the code ask whether that place is computed.
  - **Scenario.** `t = x` in a loop where nothing reads it, then `t = x * 2` in a loop inside another. `t` and `t@1` give "the function doesn't compute `t`", while `t@1,2` is given. The refusal of an unknown name leaves `t` out.
  - **Fix.** Keep only the computed places first, in both functions, and refuse the name as unused when none is left.
  - **Resolution: done**.
    - **Test:** `test_function_steps.py`, the rows on the text `DEEPER` and `test_a_pass_is_of_the_one_loop_whose_value_the_function_computes`; each gave the false refusal, or left `t` out of the list, before the fix.
    - **Cause:** the depth and the number of loops were taken from every place that binds the name, before asking whether it is computed.
    - **Fix:** `_ends_computed` keeps the computed places first, and a name with none is refused as unused.
    - **Also covered:** `_steps_listed` uses the same filter; nothing else reads `self.ends`. Of two loops at one depth with one unused, a pass is now of the other, the only one that the built function has nodes for.
  - Questioned by SRV-482 (2026-12-27)

- [x] **SRV-481 · A tolerance written as the tool prints it counts pixels exactly that far apart** · `mcp_server/server_tools/measure.py:207, _over` · measured · follows SRV-468, generation 3 · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** The margin of a billionth is narrower than the rounding of the six digits that the tools print. On main the fixed margin of 1e-9 covered it.
  - **Scenario.** 1/65535 is printed as `0.000015259`. Two 16-bit maps one step apart, compared with the tolerance 0.000015259, are over it: `preview_maps` fails a map that passed on main, and `node_stats` prints a max equal to the tolerance beside pixels over it. The same goes for 2, 5 and 6 steps.
  - **Fix.** A relative margin as wide as that rounding, `tolerance * (1 + 1e-5)`, still 0 at 0.
  - **Resolution: done**.
    - **Test:** `test_pixels.py::test_a_difference_equal_to_the_tolerance_as_printed_is_not_counted`, for 1 to 255 steps of 16 bits, and the row `as printed` of `test_map_comparison.py`; both failed before the fix.
    - **Cause:** the margin was narrower than the rounding to six printed digits, up to 5e-6 of the value.
    - **Fix:** `_over` uses `tolerance * (1 + 1e-5)`, still 0 at 0, and its docstring gives the six digits as the reason.
    - **Also covered:** `node_stats` and `preview_maps` both compare through `_over`, and nothing else found compares with a tolerance the user gives.

- [x] **TST-1500 · The guide's `compare_to_reference` clause lost "if wanted" again** · `mcp_server/GUIDE.md:58` · confirmed · follows TST-1488, generation 2 · found 2026-12-27 by two reviewers (Opus)
  - **Defect.** The rewrite of the Measure line for step 5 dropped the words that TST-1488 had put back.
  - **Scenario.** An agent takes the `bitmap` op for a step that the comparison needs, and adds a node to the user's graph.
  - **Fix.** Drop the parenthesis, since the core has no room and the tool needs only the file's path.
  - **Resolution: done**.
    - **Test:** none, it is wording.
    - **Cause:** the core's budget.
    - **Fix:** the parenthesis is gone.
    - **Also covered:** nothing else in the core changed.

- [x] **TST-1501 · The check that a grey processor computes no alpha can't fail** · `tests/test_all_tools/measure/checks.py, check_what_a_grey_processor_computes; mcp_server/GUIDE.md:684` · measured · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** It tells "not computed" from "computed first". Designer draws the alpha last on a colour processor too.
  - **Scenario.** The colour processor, which computes its alpha, gives the check's function the first draw at all 1,024 pixels, as the grey one does (`w_a.py`). None of 14 other functions without a loop told the two apart. The guide and the compiler's docstring state the fact from this check.
  - **Fix.** Drop this half of the check and the guide's line, and let the docstring say what the rule assumes and that nothing tried can show it.
  - **Resolution: done**.
    - **Test:** `test_node_steps.py::test_a_grey_nodes_steps_are_read_as_a_colour_ones`; before, a grey node took two reads and carried the note.
    - **Cause:** the check couldn't tell "not computed" from "computed first".
    - **Fix:** that half of the check and the guide's line are gone, and so is the compiler's rule for a grey node's alpha. 240 random grey functions with a `rand` in the alpha, half with a loop, gave 2,771 reads without the rule, all equal to the node's own output (`temp/item146/out/s6_nogrey.log`).
    - **Also covered:** the compiler's docstring and the old unit test of the rule. No other place states the fact.

- [x] **TST-1502 · No check fails if a function with a loop left a `rand` out** · `tests/test_all_tools/measure/checks.py, check_what_a_rand_draws; steps.py:353-366` · confirmed · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** The guide and the compiler rely on Designer drawing every `rand` once a function has a loop. The one case of that shape compares the function with its own copy, which would leave the `rand` out alike.
  - **Scenario.** A Designer update changes it. The next `rand`'s step is wrong on half the pixels, without a note and with every check passing.
  - **Fix.** One more row in `check_what_a_rand_draws`: that function with its loop, where `k` is the second draw at every pixel.
  - **Resolution: done**.
    - **Test:** two new rows of `check_what_a_rand_draws`. The one of a named `rand` fails at 512 pixels with the loop taken out.
    - **Cause:** the finding, like the guide, said it of every `rand`. Measured (`s6_loop_rand.py`): with a loop, a named `rand` takes a number where only the side not taken reads it, and one without a name doesn't.
    - **Fix:** the two rows, and the guide says it of a name. The compiler's docstring already did.
    - **Also covered:** a component of a named vector is also computed in a function with a loop, which only the probe shows.

- [x] **TST-1503 · Nothing asserts that a read of steps is one undo step** · `tests/test_all_tools/measure/checks.py:1258-1261` · confirmed · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** The check looks for the edit anywhere in `undo_edits`' text, which passes over every read before it.
  - **Scenario.** A change splits the read into two undo steps, and the user needs more Ctrl+Z than told. It is one step today (`s5_final_measure.log`).
  - **Fix.** Match the start of the text, as `values.py` does for a value's read.
  - **Resolution: done**.
    - **Test:** the check failed on a result made to hold a second read step.
    - **Cause:** it looked for the edit anywhere in the text.
    - **Fix:** `read_and_edit_undone` in `parsing.py` wants two steps undone, the read, then the edit.
    - **Also covered:** `values.py` uses the same function.
  - Questioned by TST-1510 (2026-12-27)

- [x] **TST-1504 · The cases with a `rand` check neither the names nor how many numbers came back** · `tests/test_all_tools/measure/checks.py:1021-1026` · confirmed · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** The width comes from what was printed, and `continue` skips the check of the names.
  - **Scenario.** A result that lacks its last step, or swaps two names, passes in all 13 of these cases.
  - **Fix.** Check the names before the two kinds of case part.
  - **Resolution: done**.
    - **Test:** the check failed on results that lacked the last number, or had two names swapped.
    - **Cause:** the cases parted before the names were checked.
    - **Fix:** the names and how many numbers came back are checked first.
    - **Also covered:** every case of the function goes through it.

- [x] **TST-1505 · The time noted for `measure` is out of date, and the category grew long** · `tests/test_all_tools/categories.py:47-51` · measured · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** The comment says 243 s and 39 s. The checks of the steps came later. Alone, the category took 587 s (`s5_final_measure.log`), longer than any other, so its place in the list is wrong too.
  - **Scenario.** Every run of it waits about 5 minutes more, most of it for 51 steps that each set a function of their own and read it.
  - **Fix.** Let one function written to output steps hold several of them, drop `half@1`, which is the same at every pass, then measure the time and update the comment and the place.
  - **Resolution: done**.
    - **Test:** the time, measured the same way before and after: `measure` alone took 580 s and takes 407 s, its launch included, with 251 checks passing.
    - **Cause:** each compute of a graph with an output node took about 1.1 s, whatever had changed, and each step had one of its own.
    - **Fix:** each step's own function has a node and a temporary output, so that one compute gives all their images. The comment and the place in the list are new.
    - **Also covered:** `half@1` stays, as it costs half a second now. Each step is still compared bit for bit, over every pixel, with a function of its own.
  - Questioned by TST-1506 (2026-12-27)

- [x] **HLP-463 · Each read of steps computes the graph once for nothing** · `mcp_server/designer_helpers/describe.py:497, _with_computed_output; function_steps.py` · measured · found 2026-12-27 by the developer (Opus)
  - **Defect.** The graph is computed first without an output node on the copy. The copy feeds nothing, so that compute can't give its image.
  - **Scenario.** In a graph with an output node, as nearly every material's, each compute took about 1.1 s. A read of 27 numbers took 21.8 s with an output node in the graph, and about 11 s without.
  - **Fix.** Attach the output first when the node is the copy.
  - **Resolution: done**.
    - **Test:** `test_node_steps.py::test_a_read_of_steps_computes_once_its_copy_feeds_an_output` counted one compute too many before the fix. `test_another_read_computes_the_graph_as_it_is_first` guards the order of every other read.
    - **Cause:** `_with_computed_output` always computed first without a temporary output.
    - **Fix:** its parameter `feeds_nothing`, set by `dump_steps` alone, skips that compute. One read of a step takes 1.2 to 1.5 s instead of 2.0 s, and four reads 4.7 to 4.9 s instead of 7.4 to 9.4 s.
    - **Also covered:** every other caller reads a node of the user's, which may feed an output, and behaves as before.
  - Questioned by HLP-464 (2026-12-27)

- [x] **TST-1506 · No live check reads steps in a graph with an output node any more** · `tests/test_all_tools/measure/steps.py, cases_made; checks.py` · confirmed · follows TST-1505, generation 2 · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** The faster `cases_made` deletes every output node before the first read of steps, and `measure`'s graph has none. TST-1495's fix had added one for this.
  - **Scenario.** Nearly every material has an output node, and HLP-463 changed the order of the computes there. If the copy still held the image of the read before, read k would print read k-1's numbers, and every check would pass.
  - **Fix.** An output node in the graph of `check_steps_are_read_leaving_the_graph_as_it_was`, whose steps take two reads.
  - **Resolution: done**.
    - **Test:** that check, with an output node. On a copy of the server where each read gives the pixels of the one before, it fails with the output node and passes without it (`s8_stale.py`).
    - **Cause:** TST-1505's `cases_made` deletes its output nodes, and nothing else read steps in a graph with one.
    - **Fix:** `processor_added` takes `shown`, which adds an output node, and only this check passes it. The product was right: `v1_c4.py` on the new code gives 252 rows, none with a pixel differing.
    - **Also covered:** the check now also compares the user's output node before and after, and reads steps at a pass in that graph.

- [x] **HLP-464 · Two texts on the compute say more than the code and the guide** · `mcp_server/designer_helpers/describe.py:497; tests/test_all_tools/measure/steps.py:473` · confirmed · follows HLP-463, generation 2 · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** One says that a compute without an output node "can't give the node's image", the other that a read then "takes no compute".
  - **Scenario.** The guide says that such a node got its image in a busier graph, and `node_stats` always computes. A reader draws a wrong rule from either.
  - **Fix.** "may not give", and that the compute is quick in a graph without an output node.
  - **Resolution: done**.
    - **Test:** none, it is wording.
    - **Cause:** both said more than the guide's fact on a node that feeds no output.
    - **Fix:** the docstring and the two comments say so.
    - **Also covered:** no other text in `mcp_server` or `tests` says either.

- [x] **SRV-482 · A name read inside a loop is refused as not computed when an unused line outside also binds it** · `mcp_server/function_compiler.py, asked, _steps_listed` · measured · follows SRV-480, generation 3 · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** The binding outside the loops wins before the code asks whether it is computed.
  - **Scenario.** `t = x * 0.5` in a loop that uses it, then an unused `t = x + 1` after it. `t` gives "the function doesn't compute `t`", while `t@2` is given, and the list of steps leaves `t` out.
  - **Fix.** Decide once, in one place, which bindings of a name can be read, and let every refusal take its names from it.
  - **Resolution: done**.
    - **Test:** new rows of `test_function_steps.py` (`AGAIN`): `t` was refused as not computed, and the list left it out.
    - **Cause:** a name bound outside the loops counted as a step there, computed or not.
    - **Fix:** one method, `_computed`, gives the names that can be read outside the loops and inside them, and `asked`, `_asked_at_a_pass` and `_steps_listed` all take their names from it. It replaces `_computes` and `_ends_computed`, with as many lines.
    - **Also covered:** the outer value used and the loop's not, and neither used. In 930 random functions, what the refusals advise and list is what `asked` takes; the code before had 40 contradictions (`temp/item146/.probes/s9_names.py`).

- [x] **SRV-483 · A refusal says that a function "names no value" when it does** · `mcp_server/function_compiler.py, _steps_listed` · measured · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** The text stands for "no name can be read", also when names are there.
  - **Scenario.** `mask = $pos.x`, `uv = $pos * 2`, then `0.5` as the result. Asking for `maks` says that the function names no value, and asking for `mask` says that its result doesn't use it.
  - **Fix.** One text that is true in every case.
  - **Resolution: done**.
    - **Test:** five rows, with a function's names unused, only a list, or only a text.
    - **Cause:** the text spoke of the names bound, and the list holds those that can be read.
    - **Fix:** "its result uses no name that can be read".
    - **Also covered:** the other refusals of a step; none is untrue in some case.

- [x] **SRV-484 · `stepped`'s docstring gives another rule than the code** · `mcp_server/function_compiler.py, stepped` · confirmed · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** It says that the numbers computed at every pixel are read first. The code reads apart only those that may need a `rand` the function leaves out.
  - **Scenario.** Someone changing the split marks a number on one side of a condition as doubtful, though it needs no `rand`.
  - **Fix.** Say the rule that the code has.
  - **Resolution: done**.
    - **Test:** none, it is a docstring.
    - **Cause:** an older rule.
    - **Fix:** it says that the numbers which need no `rand` that the function may leave out come first, then each of the others in a read of its own.
    - **Also covered:** the module's docstring and `Part`'s already said so.

- [x] **TST-1507 · The docstring of `Faked` describes what isn't there** · `tests/unit/test_node_steps.py:34` · confirmed · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** It names a `refusal` and a `label`, and leaves out `failed` and `asked`.
  - **Scenario.** Someone takes the refusal of `steps_target` as covered here.
  - **Fix.** Say what the class has.
  - **Resolution: done**.
    - **Test:** none, it is a docstring.
    - **Cause:** it was written for an earlier form of the class.
    - **Fix:** it describes `target`, `reads`, `failed`, `asked` and `sent`.
    - **Also covered:** the branch's other fakes; nothing wrong found.

- [x] **TST-1508 · The rows of "gives 0" pass whatever gives 0** · `tests/test_all_tools/measure/values.py:206-208; mcp_server/GUIDE.md:671` · confirmed · follows TST-1490, generation 2 · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** They expect 0.0, as a value with no function gives, or one whose output turns an infinity into 0.
  - **Scenario.** The guide says that a division by 0 gives 0 in the function. If only the output did, an agent that adds 1 to it would be wrong, and the checks would pass. The overflow was never measured inside a function.
  - **Fix.** Add a different number to each row, and correct the guide if the overflow says otherwise.
  - **Resolution: done**.
    - **Test:** each row adds a number of its own, and all fail with a function of `0.0` in their place.
    - **Cause:** the rows expected the value of doing nothing. The guide's sentence was wrong too: only `pow` and `exp` past the largest float give 0, while a sum, a product or a division past it gives an infinity (`s9_values.py`).
    - **Fix:** the rows, four new ones, and the guide's sentence.
    - **Also covered:** the row of an int rounded in the node that reads it expected 0 as well. It expects 6 now, where an exact int would give 7.
  - Questioned by TST-1512 (2026-12-27)

- [x] **TST-1509 · "its infinity computes as one" passes with either constant at 0** · `tests/test_all_tools/functions/changed_texts.py:256-264` · confirmed · follows SRV-469, generation 2 · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** Both constants of the case go through a `min` that hides them.
  - **Scenario.** The helpers build `1e400` as another number, and the check passes.
  - **Fix.** `min(min(mcp_huge($pos.x), 1e400), 0.5)`, so that either at 0 shows.
  - **Resolution: done**.
    - **Test:** the check fails with either constant built as 0 or as the largest float.
    - **Cause:** a `min` hid both constants.
    - **Fix:** both are multiplied by 1e-40, so that only an infinity gives 0.5. The label and the docstring say what the check sees.
    - **Also covered:** the FX-Map's part checks only that the number is built and changed, and its labels say only that.

- [x] **TST-1510 · Nothing looks for a node that `undo_edits` brought back past a read of steps** · `tests/test_all_tools/measure/checks.py:1273-1287` · confirmed · follows TST-1503, generation 2 · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** After the undo only the function is read, and the graph's next state is taken after it.
  - **Scenario.** The undo leaves the copy in the user's graph, and every check passes. It doesn't today (`p5.log`).
  - **Fix.** Compare the whole graph before the read and after the undo.
  - **Resolution: done**.
    - **Test:** the check fails when a node is added after the undo.
    - **Cause:** the graph's state was taken again only after the undo.
    - **Fix:** the whole state is taken before the read and compared after the undo.
    - **Also covered:** `check_node_stats_gives_a_value` had the same gap, and compares the graph too.

- [x] **TST-1511 · Two types say less than is known** · `tests/test_all_tools/measure/steps.py:21, values.py:153` · confirmed · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** `PIXELS: list[Json]` and `seed: list[Json]` hold points and one kind of op.
  - **Scenario.** mypy misses a malformed point or op.
  - **Fix.** `list[list[int]]` and `list[dict[str, str | int]]`.
  - **Resolution: done**.
    - **Test:** mypy.
    - **Cause:** `Json` was the shorter type to write.
    - **Fix:** `list[list[int]]` and `list[dict[str, str | int]]`.
    - **Also covered:** `lower` in `changed_texts.py` stays `list[Json]`, as mypy refuses a narrower one.

- [x] **TST-1512 · The guide gives a fact of `$size` as one of every function** · `mcp_server/GUIDE.md:671` · measured · follows TST-1508, generation 3 · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** "Dividing by 0 ... give 0" was measured only with a zero made from `$size`, in a Value Processor.
  - **Scenario.** An agent leaves a division unguarded in a Pixel Processor, or in a Value Processor with an input value, and gets an infinity or a NaN.
  - **Fix.** Say what was measured, and no more.
  - **Resolution: done**.
    - **Test:** none in the self-test, as the claim got smaller. A probe gave `inf` for `1.0 / (#k - #k)` and for a zero from a sampled image, both in a Value Processor (`temp/item146/.probes/s9_zero.py`).
    - **Cause:** Designer works out constants and `$size` before the function runs, by rules of its own.
    - **Fix:** the guide gives the 0 only for constants and `$size`, and the infinity and the NaN for the rest.
    - **Also covered:** three labels of `values.py` said the same of every function.
