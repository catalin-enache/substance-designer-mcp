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

**Last used:** PLG-46, SRV-540, HLP-488, INS-94, TST-1575, AGT-178.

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
| Low-medium | 0 | 5 |
| Low | 0 | 68 |
| **Total** | **0** | **74** |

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
| 2026-12-28, step 1, search_api and its map | Opus (developer) | 1 | 0 | 0 | 219,350 | 32 min |
| 2026-12-28, first round, step 1 | Sonnet | 1 | 6 [2 Low-medium, 4 Low] | 6 [2 Low-medium, 4 Low] | 234,189 | 8 min |
| 2026-12-28, the first round's fixes | Opus (developer) | 1 | 0 | 0 | 90,880 | 15 min |
| 2026-12-28, second round, the first round's fixes | Sonnet | 1 | 5 [5 Low] | 5 [5 Low] | 200,391 | 7 min |
| 2026-12-28, the second round's fixes | Opus (developer) | 1 | 0 | 0 | 40,794 | 8 min |
| 2026-12-28, step 2, the short page | Opus (developer) | 1 | 0 | 0 | 382,361 | 42 min |
| 2026-12-28, third round, step 2 | Sonnet | 2 | 10 [1 Medium, 1 Low-medium, 8 Low] | 10 [1 Medium, 1 Low-medium, 8 Low] | 491,478 | 7 min |
| 2026-12-28, third round, step 2 | settling | 1 | 0 | 0 | 136,828 | 3 min |
| 2026-12-28, the third round's fixes and the agent `analyst-for-maker` | Opus (developer) | 1 | 0 | 0 | 357,347 | 24 min |
| 2026-12-28, fourth round, the third round's fixes and `analyst-for-maker` | Sonnet | 1 | 2 [2 Low] | 2 [2 Low] | 218,622 | 7 min |
| 2026-12-28, the fourth round's fixes | Opus (developer) | 1 | 0 | 0 | 20,510 | 2 min |
| 2026-12-28, step 3, the trial's scripts (in `temp/`, no review) | Opus (developer) | 1 | 0 | 0 | 230,463 | 48 min |
| 2026-12-28, item 4.4, reading a library graph | Opus (developer) | 1 | 0 | 0 | 306,498 | 41 min |
| 2026-12-28, fifth round, item 4.4 | Sonnet | 2 | 6 [6 Low] | 6 [6 Low] | 478,136 | 9 min |
| 2026-12-28, the fifth round's fixes | Opus (developer) | 1 | 0 | 0 | 101,290 | 20 min |
| 2026-12-28, item 3.7, the guide's shorter core | Opus (developer) | 1 | 2 [2 Low] | 2 [2 Low] | 377,023 | 17 min |
| 2026-12-28, sixth round, item 3.7 | Sonnet | 1 | 2 [1 Low-medium, 1 Low] | 2 [1 Low-medium, 1 Low] | 239,873 | 8 min |
| 2026-12-28, the sixth round's fixes | Opus (developer) | 1 | 0 | 0 | 153,683 | 5 min |
| 2026-12-28, the exception in the rule for a subagent | Opus (developer) | 1 | 0 | 0 | 7,988 | 1 min |
| 2026-12-28, item 3.8, a shorter `apply_edits` | Opus (developer) | 1 | 1 [1 Low] | 1 [1 Low] | 314,611 | 8 min |
| 2026-12-28, seventh round, item 3.8, `apply_edits` | Sonnet | 1 | 5 [5 Low] | 5 [5 Low] | 188,370 | 5 min |
| 2026-12-28, the seventh round's fixes | Opus (developer) | 1 | 0 | 0 | 37,859 | 3 min |
| 2026-12-29, item 3.8, four shorter descriptions | Opus (developer) | 1 | 1 [1 Low] | 1 [1 Low] | 208,272 | 22 min |
| 2026-12-29, eighth round, item 3.8, the four | Sonnet | 2 | 6 [6 Low] | 6 [6 Low] | 439,184 | 6 min |
| 2026-12-29, the eighth round's fixes | Opus (developer) | 1 | 0 | 0 | 88,164 | 6 min |
| 2026-12-29, item 3.5, random draws in an FX-Map | Opus (developer) | 1 | 0 | 0 | 230,587 | 37 min |
| 2026-12-29, ninth round, item 3.5 and the eighth round's fixes | Sonnet | 1 | 4 [1 Low-medium, 3 Low] | 4 [1 Low-medium, 3 Low] | 220,759 | 7 min |
| 2026-12-29, the ninth round's fixes and the warning on a seed | Opus (developer) | 1 | 0 | 0 | 142,295 | 18 min |
| 2026-12-29, tenth round, the warning on a seed and the ninth round's fixes | Sonnet | 1 | 4 [4 Low] | 4 [4 Low] | 197,483 | 7 min |
| 2026-12-29, the tenth round's fixes, and the warning on `rand` | Opus (developer) | 1 | 1 [1 Low] | 1 [1 Low] | 181,960 | 19 min |
| 2026-12-29, step 4, the refusals and the positions above 1 | Opus (developer) | 1 | 1 [1 Low] | 1 [1 Low] | 218,334 | 43 min |
| 2026-12-29, eleventh round, step 4 | Sonnet | 2 | 4 [4 Low] | 4 [4 Low] | 497,189 | 9 min |
| 2026-12-29, eleventh round, a probe | settling | 1 | 0 | 0 | 120,942 | 2 min |
| 2026-12-29, the eleventh round's fixes | Opus (developer) | 1 | 0 | 0 | 126,303 | 17 min |
| 2026-12-29, step 4, a string in `set_function` | Opus (developer) | 1 | 0 | 0 | 271,475 | 24 min |
| 2026-12-29, twelfth round, the string and the eleventh round's fixes | Sonnet | 1 | 2 [2 Low] | 2 [2 Low] | 301,062 | 9 min |
| 2026-12-29, twelfth round, two probes | settling | 1 | 0 | 0 | 176,680 | 10 min |
| 2026-12-29, the twelfth round's fixes | Opus (developer) | 1 | 0 | 0 | 82,806 | 8 min |
| 2026-12-29, thirteenth round, the entire branch | Opus | 2 | 6 [6 Low] | 6 [6 Low] | 470,190 | 8 min |
| 2026-12-29, the thirteenth round's fixes | Opus (developer) | 1 | 0 | 0 | 186,838 | 15 min |
| 2026-12-29, AGT-178's fix | Opus (developer) | 1 | 0 | 0 | 88,830 | 1 min |
| 2026-12-29, the final check's failures, TST-1573 and TST-1574 | Opus (developer) | 1 | 1 [1 Low] | 1 [1 Low] | 188,345 | 6 min |
| 2026-12-29, the final check's failures, TST-1575 | Opus (developer) | 1 | 0 | 0 | 37,347 | 6 min |
| **Total** | | **48** | **69 [1 Medium, 5 Low-medium, 63 Low]** | **69 [1 Medium, 5 Low-medium, 63 Low]** | **9,303,589** | **600 min** |

## Review log

### 2026-12-28: first round, step 1 of PLAN.md, search_api, its map and the guide's sentence

- **Scope:** `git diff bdadddda d102476a -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer on Sonnet. No tests run. The lead settled each suspicion by reading. Settled as wrong: that no refusal of a tool names
  `search_api`, which is a later step of the plan (4.2).
- **Not verified:** the folder of Adobe's pages on Windows.
- **Resolutions assessed:** none in the diff.
- **Findings:** 2 Low-medium (SRV-512, SRV-513), 4 Low (SRV-514 to SRV-516, AGT-177).
- **Checked and found fine:** `launch_designer` finds Designer as before; a missing install and a file that can't be read; the map's names; what the
  cut took out of the guide's core is said by the tools; no text of Adobe's in the repository; the length of an answer to one letter.

### 2026-12-28: second round, the first round's fixes

- **Scope:** `git diff 60993795 fb4680cb -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer on Sonnet. No tests run. The lead settled each suspicion by reading.
- **Not verified:** none.
- **Resolutions assessed:** SRV-512 to SRV-516 and AGT-177. SRV-514, SRV-516 and AGT-177 hold. The others hold for their case, and are questioned.
- **Findings:** 5 Low (SRV-517 to SRV-521), generation 2.
- **Checked and found fine:** no ordinary word lists a flood of inherited methods; no word loses a match by the split at brackets and commas; the
  counts and signatures of the entire `sd` package.

### 2026-12-28: third round, step 2 of PLAN.md, the short page before a first script

- **Scope:** `git diff e9431dd5 c09b359d -- . ':(exclude)PLAN.md'`.
- **How:** two reviewers on Sonnet, one on the product and the texts, one on the tests. No tests run. The lead settled each suspicion by reading,
  three with a runner's probes in a hidden Designer.
- **Not verified:** none.
- **Resolutions assessed:** none has its fix in the diff.
- **Findings:** 1 Medium, 1 Low-medium, 8 Low (TST-1543 to TST-1552), generation 1.
- **Suggested order:** TST-1543, TST-1544, then the rest together: all but TST-1552 are lines of one page.
- **Checked and found fine:** the gate (another agent, a fork, a compaction, a restart, codes used up, calls sent together); the refusals name calls
  that work; the page's names match the sections; the new checks fail on what they guard and clean up; the library graph comes back; the new order
  of the categories. The page's claims on crashes and dialogs rest on earlier probes, as no check may cause them.

### 2026-12-28: fourth round, the third round's fixes and the agent `analyst-for-maker`

- **Scope:** `git diff d9c1482b 33351e99 -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer on Sonnet. No tests run. The lead settled each suspicion by reading.
- **Not verified:** none.
- **Resolutions assessed:** TST-1543 to TST-1552. All hold for their case; TST-1544 and TST-1548 are questioned.
- **Findings:** 3 Low (TST-1553 to TST-1555), two of generation 2. Few enough: the reviews of step 2 are done once they are fixed.
- **Not worth a fix:** the page's line for a graph by its name can list two graphs whose file is the same, or that have none: both are shown, none is
  picked.
- **Checked and found fine:** the agent's tools only read and cover its text; the tests of the other agents hold what they held; the new checks fail
  without what they guard.

### 2026-12-28: fifth round, item 4.4 of PLAN.md, reading a graph of Designer's library

- **Scope:** `git diff 7d452ff5 bc959a2f -- . ':(exclude)PLAN.md'`.
- **How:** two reviewers on Sonnet, one on the product, one on the tests. No tests run. The lead settled each suspicion by reading.
- **Not verified:** none.
- **Resolutions assessed:** none has its fix in the diff.
- **Findings:** 6 Low (HLP-479 to HLP-482, TST-1556, TST-1557), generation 1. Few enough: the item's reviews are done once they are fixed.
- **Not worth a fix:** a library graph named as a function node's kind (`add`, in `blend.sbs`) isn't found by its bare name; `blend.sbs/add` and
  `instance:add` are.
- **Checked and found fine:** no edit, save, temporary node or `open_graph` reaches a library graph anew; the read's own Undo step, also when the read
  fails; the shared wrap changes nothing for `describe_node` and `search_nodes`; the checks fail without the change, but for TST-1556; the adapted
  unit tests hold what they held.

### 2026-12-28: sixth round, item 3.7 of PLAN.md, the guide's shorter core

- **Scope:** `git diff 63b58ef1 ea572d07 -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer on Sonnet. No tests run. The lead settled each suspicion by reading.
- **Not verified:** none.
- **Resolutions assessed:** TST-1543 to TST-1555, as far as the diff touches them: they hold. Two tests they name have new names,
  `test_each_call_of_get_guide_in_the_lists_reads_what_it_names` and `test_both_lists_say_that_no_section_is_required`.
- **Findings:** 1 Low-medium, 3 Low (TST-1558 to TST-1561), generation 1. All four are about words that the user had approved, and who approved
  their fixes too.
- **Checked and found fine:** the core is the approved text; each dropped statement is read in a tool's description, a parameter's or a refusal;
  the four dropped tests held dropped statements only; the new tests fail without what they guard; no pointer names a section that is gone.

### 2026-12-28: seventh round, item 3.8 of PLAN.md, a shorter `apply_edits`

- **Scope:** `git diff ee2d7e25 11a0427a -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer on Sonnet. No tests run. The lead settled each suspicion by reading.
- **Not verified:** none.
- **Resolutions assessed:** TST-1558 to TST-1561: the core's new line leaves them as they were.
- **Findings:** 6 Low (TST-1562, SRV-522 to SRV-526), generation 1. Few enough: the item's reviews are done once they are fixed. All but TST-1562
  change words that the user had approved, and who approved the changes too.
- **Not worth a fix:** a frame's position is its top-left corner, which only the section and `describe_graph` say; the test of the section holds a
  sample of its facts, not each one.
- **Checked and found fine:** no statement of the old text is lost; the forms' fields and optional marks match the code's; the two dropped tests are
  covered; no older test is weakened, and the one of the fields asks for equality now.

### 2026-12-29: eighth round, item 3.8 of PLAN.md, four shorter descriptions

- **Scope:** `git diff 0d2777d3 27b0d8c9 -- . ':(exclude)PLAN.md'`.
- **How:** two reviewers on Sonnet, two tools each. No tests run. The lead settled each suspicion by reading. Two analysts had checked the drafts
  against the code before the user approved them.
- **Not verified:** none.
- **Resolutions assessed:** none has its fix in the diff.
- **Findings:** 7 Low (HLP-483, TST-1563, TST-1564, SRV-527 to SRV-530), generation 1. Few enough: the item's reviews are done once they are fixed.
  SRV-527 to SRV-530 change words that the user approved.
- **Not worth a fix:** the removal of a backup that couldn't be put back is named in the section, not in the description; `i` of a loop is an int,
  which the description leaves to `range`.
- **Checked and found fine:** no other statement of the old texts is lost; the moved tests keep what they held; the lists of parameters, enum ids,
  AOVs and functions are still compared with the code; `sections_in` still misses a section that no line names; no other pointer is stale.

### 2026-12-29: ninth round, item 3.5 of PLAN.md, random draws in an FX-Map, and the eighth round's fixes

- **Scope:** `git diff 386748de ad7f75d3 -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer on Sonnet. No tests run. The lead settled each suspicion by reading, with the developer's probes.
- **Not verified:** none.
- **Resolutions assessed:** HLP-483, TST-1563, TST-1564, SRV-527 to SRV-530. SRV-527 is questioned (SRV-531): its sentence was replaced the same
  day, as the trial's FX-Map task showed that no seed function is needed. The longest chain is SRV-527 → SRV-531, generation 2.
- **Findings:** 1 Low-medium (SRV-531), 3 Low (SRV-532, TST-1565, TST-1566). The user has asked for a warning on such a seed's function, built with
  their fixes.
- **Not worth a fix:** `-` and `%` of floats are right in a seed (the developer's probe); a function graph called from a seed's function isn't
  measured; the refusal on `$tiling` and `$pixelratio` keeps "write int(c)".
- **Checked and found fine:** no text still advises a seed function by `$number`; the seed is told from other parameters on every node; the live
  checks wait on nothing measured, clean up and don't rest on each other; the unit tests fail without their changes.

### 2026-12-29: tenth round, item 3.5 of PLAN.md, the warning on a seed's function and the ninth round's fixes

- **Scope:** `git diff ad7f75d3 423c502f -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer on Sonnet. No tests run. The lead settled each suspicion by reading.
- **Not verified:** none.
- **Resolutions assessed:** SRV-531 and TST-1566 hold. SRV-532 and TST-1565 are questioned in part (SRV-533, TST-1567, TST-1568). The longest chain
  is generation 2.
- **Findings:** 4 Low (SRV-533, SRV-534, TST-1567, TST-1568). Few enough: the item's reviews are done once they are fixed.
- **Not worth a fix:** the section FX-Maps, for scripts, says nothing of the bits, as FX-Map node lists does.
- **Checked and found fine:** the warning's node names and types, the nodes the compiler adds, a function changed in part, a kept one, one set by
  `function=`; the recommended form draws no warning; "those five" are the five that the sentence before names; the live checks and the unit tests.

### 2026-12-29: eleventh round, step 4 of PLAN.md, the refusals and a position above 1

- **Scope:** `git diff 0a07c6b3 1ea00483 -- . ':(exclude)PLAN.md'`.
- **How:** two reviewers on Sonnet: the helpers and the live checks, the server and the unit tests. No tests run. The lead settled each suspicion by
  reading, and one by a runner's probe.
- **Not verified:** none.
- **Resolutions assessed:** none in the diff.
- **Findings:** 6 Low (HLP-484, HLP-485, SRV-535, SRV-536, TST-1570, TST-1571), HLP-485 by the developer. TST-1570 proved false, so the table leaves
  it out. Few enough: the step's reviews are done once
  they are fixed.
- **Settled as wrong:** "the warning may be untrue for a colour input": a Curve reads a colour above 1 as 1 too, in luminance, red and alpha (the probe
  `temp/open-door/.probes/refusals/colour_above_1.py`). "The docs' `position 0 to 1` is out of date": it is the range that Designer computes, in words
  that the user approved. What the guide leaves out, that the input is read up to 1, goes to the user.
- **Not worth a fix:** the clause after a mistyped name, which can't be told from another file's function; a call with an input left unconnected, which a
  script can build and the grammar refuses; an absurd finite value such as 1e31, refused as "of 0 or more".
- **Unspecified:** whether `search_api`'s map gets a line for each of these gaps. Its rule asks for a need that an agent or the user really had, so no.
- **Checked and found fine:** one warning per parameter from set, add and `sweep_param`, none on a refused call; below 0, a bool and a non-finite number
  still refused; nothing parses these messages; no message carries the clause twice; each new check fails without its change.

### 2026-12-29: twelfth round, step 4 of PLAN.md, a string in `set_function`, and the eleventh round's fixes

- **Scope:** `git diff 1ea00483 63d599fd -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer on Sonnet. No tests run. The lead settled one suspicion by reading and two by a runner's probes.
- **Not verified:** none.
- **Resolutions assessed:** HLP-484, HLP-485, SRV-535, SRV-536, TST-1570 and TST-1571 hold.
- **Findings:** 3 Low (HLP-486, HLP-487, SRV-537), HLP-487 by the runner. Few enough: the step's reviews are done once they are fixed.
- **Settled as wrong:** "a string in a number's function may crash Designer": it computes 0, or the parameter's default. "The guide's sentence may be false
  for a Gradient Map with no keys": it gives 1 for an input above 1 too (`temp/open-door/.probes/string/gradient_no_keys.py`).
- **Not worth a fix:** the answer doesn't name a node that reads the Value Processor's value, for any type; a `void` result after an Undo of a deleted
  function.
- **Checked and found fine:** the types that the removed check lets through; no other text says that a function graph has no string; each new check fails
  without its change; the guide's other sentences on strings and `sequence` each have a check.

### 2026-12-29: thirteenth round, the entire branch against main

- **Scope:** `git diff main...64d3e3d7 -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`, 131 files.
- **How:** two reviewers on Opus: the guide, `search_api`, the gate and the agent files; the tools, the helpers and the compiler. No tests run. The lead
  settled each suspicion by reading.
- **Not verified:** none.
- **Resolutions assessed:** those that the whole diff touches. SRV-520, HLP-479 and TST-1571 are questioned in part (SRV-540, HLP-488, TST-1572). The
  longest chain is generation 3.
- **Findings:** 6 Low (SRV-538, SRV-539, SRV-540, HLP-488, TST-1572, AGT-178). A few Low ones: the reviews look converged.
- **Settled on purpose, no finding:** the refusals of the plan's list that name no script (the parameter types, `node_stats`' steps and sizes,
  `copied_constants.py`, `state3d.py`): no script was measured to do it, or an agent hardly meets them.
- **Unspecified:** where the user's answer of 2026-12-29 stands, that four refusals by choice stay. The lead's choice: a comment beside each.
- **Checked and found fine:** each fact of main's core and scripting part has a place or was dropped on the user's word; the approved texts are served as
  approved; no path of an agent ends without a way on, but for SRV-539; each edit of a library graph is refused; no false alarm among the warnings on
  seeds; the five descriptions, the sections they name, the budgets.

### 2026-12-29: the final check at df0be50d

- **Scope:** both full suites, by the runner (Sonnet). Live: 3809 passed, 2 failed, 1 skipped. Unit: 7679 passed. No quit forced, no crash dump,
  Designer's preferences as before the run.
- **Findings:** 3 Low. TST-1573 and TST-1574 are the two failures, which failed again when their categories ran alone. The developer found TST-1575 while
  fixing them. All three are in the tests. The live suite must run again, as files it runs changed.
- **Run again at 144a259a, with the three fixed: both suites pass.** Live: 3829 passed, 0 failed, 1 skipped. Unit: 7683 passed. No quit forced, no crash
  dump, no test failed at random. `tests/claude_code` passed too, 10 of 10 (Claude Code 2.1.340, Sonnet, 1.52 US dollars, 4.2 minutes).

---

## High

## Medium-high

## Medium

- [x] **TST-1543 · The page's line for loading another file drops unsaved changes** · `mcp_server/GUIDE.md`, the page before a first script · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** "A library node, or a graph of another .sbs" gives `loadUserPackage(path)`. Twenty lines on, the page says that this form loses work.
  - **Scenario.** The user has `mylib.sbs` open with unsaved changes. An agent copies the line to use a graph of it: the changes are gone, with no dialog.
  - **Fix.** `reloadIfModified=False` in the line itself.
  - **Resolution: done**.
    - **Test:** `page_claims.py`, `other_files`, runs the line on an open file with an unsaved change; without the argument it is lost.
    - **Cause:** the line gave the form that the page itself warns about.
    - **Fix:** `reloadIfModified=False` is in the line.
    - **Also covered:** the page has no other call of it.

## Low-medium

- [x] **SRV-512 · `search_api` says that a method a class inherits is said nowhere** · `mcp_server/server_tools/api_lookup.py`, `search_api` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** A method is found under the class that defines it only.
  - **Scenario.** `SDSBSCompGraph.newNode`: "said nowhere in Designer's Python API". `SDGraph` defines it, and every compositing graph has it. An
    agent takes it that no script can add a node.
  - **Fix.** Look a `Class.member` up through the class's bases, and list it under the class that defines it.
  - **Resolution: done**.
    - **Test:** `test_a_method_is_found_by_a_class_that_inherits_it`, and live `check_designer_has_every_name_of_the_api_map`, on `SDSBSCompGraph.newNode()`.
    - **Cause:** a method was matched under the class that defines it only.
    - **Fix:** `_inherited`: words that name a class and something else are matched with the members of its bases too.
    - **Also covered:** `SDSBSCompGraph newNode`, two words. A class named alone lists nothing of its bases.
  - Questioned by SRV-517 and SRV-521 (2026-12-28)

- [x] **SRV-513 · The map's line on presets says that they can be changed, and names no method that changes one** · `mcp_server/api_map.py`; `tests/test_all_tools/discovery/designer_scripts/api_map_lines.py` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** `SDGraphPresetInput.setValue` isn't named, and the live check never changes a preset, though the module says that it does what
    each line says. The hint, "set the value of each of its inputs", can be read as changing the preset.
  - **Scenario.** An agent asked to change a preset's value sets the graph's own inputs.
  - **Fix.** Name it, change one in the check, and say in the hint whose inputs are set. Found by the developer too: `addInput` takes a value of
    the wrong type without a word, which the hint can say.
  - **Resolution: done**.
    - **Test:** live: "the map names what changes a preset, setValue". The script changes one now.
    - **Cause:** the line named no method that does.
    - **Fix:** `SDGraphPresetInput.setValue`, and the hint: "set the graph's own inputs to its values; addInput on an input it has adds a second; neither it nor setValue refuses a value of the wrong type", each measured.
    - **Also covered:** none other.
  - Questioned by SRV-518 (2026-12-28)

- [x] **TST-1544 · The page's line for another file's graph fails for a graph in a folder** · `mcp_server/GUIDE.md`, the page before a first script · measured · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** It lists `getIdentifier()` and passes it to `findResourceFromUrl`, which needs the folders too.
  - **Scenario.** A probe: for `grp/inner`, the identifier gives None. Where a root graph has the same name, it gives that one, silently. `<folder>/<id>` and `getUrl()` found the graph each time (never saved, saved, opened again, a library file).
  - **Fix.** List `getUrl()`, pass what it prints, and check it live on a graph in a folder.
  - **Resolution: done**.
    - **Test:** the same check with the graph in a folder, a .sbs and a .sbsar: on the identifier it raised on None.
    - **Cause:** `findResourceFromUrl` needs the folders too.
    - **Fix:** the page lists `getUrl()` and passes what it prints, "good until the file is closed".
    - **Also covered:** none other.
  - Questioned by TST-1553 (2026-12-28)

- [x] **TST-1558 · A subagent isn't told any more which tools reach the other agents' work** · `mcp_server/GUIDE.md`, the core and Several agents · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** `set_link_display`, `save_package`, `cancel_designer_job`, `launch_designer` and `quit_designer` belong to the agent that started the others. Only Several agents says so, which the core sends to "before you start another agent".
  - **Scenario.** Two subagents build two graphs in one package. One makes portals with `set_link_display`, as Readable graphs says: that saves the other's half-built graph and reloads the package under it.
  - **Fix.** The core tells a subagent to leave the five to the agent that started it.
  - **Resolution: done**.
    - **Test:** `test_the_agent_that_starts_others_keeps_what_reaches_their_work` in `tests/unit/test_guide.py` failed, as the core named none of the five.
    - **Cause:** the five stood in the section for agents that start others, which a subagent has no reason to read.
    - **Fix:** the core names them in a rule for a subagent (the user's words, 2026-12-28).
    - **Also covered:** Readable graphs sent every agent to `set_link_display`: it now excepts a subagent.

- [x] **SRV-531 · "rand(max) draws anew in each copy" isn't measured on the parameters that don't vary by copy** · `mcp_server/server_tools/fx_maps.py`, `FX_MAP`; `mcp_server/GUIDE.md`, FX-Map node lists and Expressions · confirmed · follows SRV-527, generation 2 · found 2026-12-29 by a reviewer (Sonnet)
  - **Defect.** The sentence has no exception. The check measures `opacity` and `patternrotation` only. On `patterntype`, `blendingmode`, `imagepremul`, `imagefiltering` and `randominherited` the text before it says that $number, $depth and $pos don't vary.
  - **Scenario.** An agent writes `"patterntype": "int(2) if rand(1) < 0.5 else int(3)"` for a random shape in each copy. If the function is computed once there, every copy gets one shape, and no warning says it.
  - **Fix.** Measure those parameters, then say the exception.
  - **Resolution: done**.
    - **Test:** the sentence's row in `test_a_shortened_description_says_no_more_than_its_tool_does` and the guide's facts in `test_what_left_a_tools_description_is_served_by_its_section` failed, as the words were missing. The new live check `check_where_rand_gives_0_in_an_fx_map` measures 0 in every copy on the five parameters.
    - **Cause:** the sentence was measured on `opacity` and `patternrotation` only.
    - **Fix:** "rand(max) draws anew in each copy, but gives 0 on those five, and follows ...", and the guide says the same. The user agreed to the words ("Yes, all three", 2026-12-29).
    - **Also covered:** the section Expressions points there instead of "from copy to copy"; "with `randominherited` off" says a quadrant's now, as an iterate's copies still draw apart.

## Low

- [x] **SRV-514 · `newNode()`, or a word with a comma, is said nowhere** · `mcp_server/server_tools/api_lookup.py`, `search_api` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** The words are searched as given, with their brackets and commas.
  - **Scenario.** `deletePreset()`, as code writes it, finds nothing.
  - **Fix.** Strip them from each word's ends.
  - **Resolution: done**.
    - **Test:** `test_words_are_taken_as_code_or_a_sentence_writes_them`.
    - **Cause:** words were split at spaces only.
    - **Fix:** at brackets and commas too.
    - **Also covered:** `newNode(definitionId)`, a call with its arguments.

- [x] **SRV-515 · The answers speak for all of Designer's Python API, and one of its folders is read** · `mcp_server/designer_api.py`; `mcp_server/server_tools/api_lookup.py` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** `sd.api` is read. `sd/context.py` and `sd/tools` aren't.
  - **Scenario.** `getSDApplication`, which every script calls first, and `exportSDGraphOutputs` are "said nowhere".
  - **Fix.** Read those too if it takes a few lines. Else say `sd.api`.
  - **Resolution: done**.
    - **Test:** `test_a_function_is_found_by_its_name_as_a_script_writes_it`, and four live queries.
    - **Cause:** `sd/api` alone was read, and its classes only.
    - **Fix:** the entire `sd` package is read, its functions too, shown as a script writes them.
    - **Also covered:** the list of names, the description and README.md.
  - Questioned by SRV-519 and SRV-520 (2026-12-28)

- [x] **SRV-516 · Two descriptions of `search_api`'s parameters mislead** · `mcp_server/server_tools/api_lookup.py` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** "None lists the needs" reads as the value `None`, which is refused. `limit` "caps the lines", and the lines naming a class come on top.
  - **Scenario.** A call with `query=null` is refused.
  - **Fix.** "Without a word, ...", and what `limit` counts.
  - **Resolution: done**.
    - **Test:** an assertion on what `limit` counts. The other is words.
    - **Cause:** wording.
    - **Fix:** "Without a word, the result lists ...", and "How many matches in the API to list, and how many pages".
    - **Also covered:** every tool's parameters, by a check since removed: no other says it so.

- [x] **AGT-177 · The rule that a tool is never a wall leaves out the refusals that protect the user's work** · `.claude/rules/changing-tools.md` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** "A tool refuses only what can't work or crashes Designer."
  - **Scenario.** A developer turns the refusal to quit the user's Designer, or to edit a library graph, into a warning.
  - **Fix.** Add what would harm the user's work.
  - **Resolution: done**.
    - **Test:** none, words.
    - **Cause:** the sentence was written with the graphs in mind.
    - **Fix:** "A tool refuses only what can't work, crashes Designer or would harm the user's work."
    - **Also covered:** PLAN.md.

- [x] **SRV-517 · An inherited method is found by its name only, not with its arguments** · `mcp_server/server_tools/api_lookup.py`, `_inherited` · confirmed · follows SRV-512, generation 2 · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** A class's own members are matched on their signature and description too.
  - **Scenario.** `SDSBSCompGraph.newNode(sdDefinitionId)`: nothing "says all these words together". `SDGraph.newNode(sdDefinitionId)` is found.
  - **Fix.** Match all three.
  - **Resolution: done**.
    - **Test:** `test_a_method_is_found_by_a_class_that_inherits_it`, and live on `SDSBSCompGraph.newNode(sdDefinitionId)`.
    - **Cause:** `_inherited` had a match of its own, on the name.
    - **Fix:** it matches as for the class's own members.
    - **Also covered:** none other.

- [x] **SRV-518 · The hint on presets doesn't tell a graph from an instance of it** · `mcp_server/api_map.py` · confirmed · follows SRV-513, generation 2 · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** "set the graph's own inputs to its values", and "it" stands for the preset, then for `addInput`.
  - **Scenario.** An agent asked to use a preset on one node changes the graph's defaults, which every other instance follows.
  - **Fix.** Name the graph and one instance node, and both methods.
  - **Resolution: done**.
    - **Test:** live: `addInput` with a wrong type on a new input too. The rest is words.
    - **Cause:** wording.
    - **Fix:** "set its values on the inputs of one instance node, or on those of the graph, which are the defaults of every instance", and both methods by name.
    - **Also covered:** none other.

- [x] **SRV-519 · Designer's plumbing is listed beside its API** · `mcp_server/designer_api.py` · confirmed · follows SRV-515, generation 2 · found 2026-12-28 by the developer (Opus) and a reviewer (Sonnet)
  - **Defect.** `sd/capi.py`, `sd.setRuntimeBinary`, which Adobe marks as internal, and a few names of `Context` and `sd.logger`.
  - **Scenario.** An answer that lists every name offers `sd.setRuntimeBinary` to an agent.
  - **Fix.** Leave them out, if a line or two does it.
  - **Resolution: done**.
    - **Test:** `test_what_adobe_keeps_for_itself_is_left_out`, and live on four such names.
    - **Cause:** the entire package was read.
    - **Fix:** `capi.py`, `logger.py` and what stands under Adobe's comment `INTERNAL USE ONLY` are skipped.
    - **Also covered:** `Context`'s two ctypes methods and `sd.deprecatedMethod` stay, as only a list of names would take them out.

- [x] **SRV-520 · A class written with its module, as an import writes it, is said nowhere** · `mcp_server/server_tools/api_lookup.py` · confirmed · follows SRV-515, generation 2 · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** A function is found by its full path, a class isn't.
  - **Scenario.** `sd.api.sdgraph.SDGraph`, copied from a script or from the answer's own "in sd.api.sdgraph": "said nowhere".
  - **Fix.** Match the full path of a word that holds the class's name.
  - **Resolution: done**.
    - **Test:** `test_a_class_is_found_with_its_module_as_an_import_writes_it`, and a live query.
    - **Cause:** only the class's own name was matched.
    - **Fix:** `_without_module` drops the module before a class's name.
    - **Also covered:** members, and classes in lower case, such as `sd.api.sdbasetypes.float2`.
  - Questioned by SRV-540 (2026-12-29)

- [x] **SRV-521 · The description's order leaves out what a class inherits** · `mcp_server/server_tools/api_lookup.py`, `search_api` · confirmed · follows SRV-512, generation 2 · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** Inherited members come between two of the groups it names.
  - **Scenario.** `SDSBSCompGraph.newNode` answers with `SDGraph`, and nothing says why.
  - **Fix.** Name them in the description.
  - **Resolution: done**.
    - **Test:** none, words.
    - **Cause:** the group was added without it.
    - **Fix:** the description names what a class inherits.
    - **Also covered:** none other.

- [x] **TST-1545 · The page's call to read a section is refused as written** · `mcp_server/GUIDE.md`, the page before a first script · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** `get_guide('Images')` lacks `guide_code`.
  - **Scenario.** The agent copies the call and is refused for the missing code.
  - **Fix.** `get_guide('<its name>', guide_code='<the next code>')`.
  - **Resolution: done**.
    - **Test:** `test_each_call_of_get_guide_on_the_page_reads_what_it_names`, refused before.
    - **Cause:** the call was written without its code.
    - **Fix:** the code is in the call.
    - **Also covered:** the core's pointers name sections without a code, and its end says that every other part takes one.

- [x] **TST-1546 · "When to read" leaves out part of what three sections hold** · `mcp_server/GUIDE.md`, the page before a first script · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** Nodes and graphs: a node's size, format and inheritance, library graphs, no numpy or PIL in Designer's Python. Values: the module of each class, the type a parameter takes. Input values and function graphs: Designer's library functions, a graph input read in a function.
  - **Scenario.** An agent about to call a library function sees no section for it, and meets its traps.
  - **Fix.** A few words in each line.
  - **Resolution: done**.
    - **Test:** none, words.
    - **Cause:** the lines were written from the sections' main topics.
    - **Fix:** the three lines name what they left out.
    - **Also covered:** the other lines, compared with their sections: Packages and files, and Images, gained a few words.

- [x] **TST-1547 · The page's line on lost calls leaves out a case and promises too much** · `mcp_server/GUIDE.md`, the page before a first script · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** The section adds a `$` parameter made Absolute, and says that `set_function` still loses a call given to a function made by hand that holds nodes.
  - **Scenario.** An agent sets the inheritance, as the page says, adds a function with a call, saves, and the call is gone.
  - **Fix.** Name the case, and narrow the promise to a function that `set_function` makes.
  - **Resolution: done**.
    - **Test:** the `functions` checks measure a call lost on a stored value, and `set_function` keeping it.
    - **Cause:** the line was shortened too far.
    - **Fix:** the `$` case is named, and the promise is of a function that `set_function` makes where there was none.
    - **Also covered:** none other.

- [x] **TST-1548 · The page lacks two calls that its own advice needs** · `mcp_server/GUIDE.md`, the page before a first script · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** How to get a graph by its name (the core asks for it once another agent works there), and how to set an inheritance: `setPropertyInheritanceMethod` is nowhere in the guide.
  - **Scenario.** A second agent's script runs on whichever graph is open.
  - **Fix.** One line each.
  - **Resolution: done**.
    - **Test:** `graphs_of_a_name` and `a_size_of_its_own` run the page's calls; both failed, as the page had none.
    - **Cause:** the page gave the advice without the call.
    - **Fix:** one line for each.
    - **Also covered:** Graph size, in its section, names the graph's own setter.
  - Questioned by TST-1555 (2026-12-28)

- [x] **TST-1549 · Two facts were lost in the move to the page** · `mcp_server/GUIDE.md` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** That an atomic node's output is `unique_filter_output`, and that `savePackageAs` and `saveCopyOfPackageAs` are the package manager's and take `(pkg, path)`.
  - **Scenario.** An agent calls `pkg.saveCopyOfPackageAs(path)`.
  - **Fix.** A few words each.
  - **Resolution: done**.
    - **Test:** `two_ways_to_save` runs the page's two calls, and failed without their arguments.
    - **Cause:** both facts were dropped in the move.
    - **Fix:** the two calls are on the page with `(pkg, path)`; the output's name is back in Nodes and graphs.
    - **Also covered:** none other.

- [x] **TST-1550 · "For good" is wrong of an input deleted** · `mcp_server/GUIDE.md`, the page before a first script · measured · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** A probe: `undo_edits` gives the function nodes their name back. Making the input again doesn't.
  - **Scenario.** An agent that deleted an input by mistake rebuilds the functions by hand.
  - **Fix.** Say what brings it back and what doesn't.
  - **Resolution: done**.
    - **Test:** `check_undo_gives_back_what_a_deleted_input_took`: 0.30, 0.00, and 0.30 after `undo_edits`.
    - **Cause:** "for good" was taken from making the input again.
    - **Fix:** the page says what mends them and what doesn't.
    - **Also covered:** the section says it too.

- [x] **TST-1551 · The other setter deletes a function too, and the page doesn't say so** · `mcp_server/GUIDE.md`, the page before a first script · measured · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** The page names `setPropertyValue`. A probe: `setInputPropertyValueFromId`, the one its sample teaches, does the same.
  - **Scenario.** An agent takes the sample's call for safe on a parameter with a function.
  - **Fix.** Name both, with a check.
  - **Resolution: done**.
    - **Test:** a line of `facts`' `function_states.py`: no function left, output 0.60.
    - **Cause:** only one setter was named.
    - **Fix:** both are named.
    - **Also covered:** none other.

- [x] **TST-1552 · Two wrong entries in the list of where each claim is measured** · `tests/test_all_tools/script_runner/short_page.py`, its docstring · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** `search_api` is checked in `discovery`, not `lookup`. No section gives a probe for quitting from a script.
  - **Scenario.** Whoever changes the claim follows the list and finds nothing.
  - **Fix.** Correct the first, narrow the second.
  - **Resolution: done**.
    - **Test:** none, words.
    - **Cause:** the list was written from memory.
    - **Fix:** `search_api` points to `discovery`, the quit to `server_tools/lifecycle.py`, which records it.
    - **Also covered:** the stale section name "Bitmaps" in four Python files; the test on section names reads them now.
  - Note (2026-12-28): "Bitmaps" was in three Python files; the fourth had another stale name, "Gradient Map keys and Curve points".

- [x] **TST-1553 · The page says how long an address is good, which no check or section holds** · `mcp_server/GUIDE.md`, the page before a first script · confirmed · follows TST-1544, generation 2 · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** "good until the file is closed" rests on one probe of the third round only (the address changed when the file was opened again).
  - **Scenario.** A later Designer that keeps addresses makes the sentence wrong, and nothing fails.
  - **Fix.** Delete the words.
  - **Resolution: done**.
    - **Test:** none, words deleted.
    - **Cause:** one probe's result was on the page as a fact.
    - **Fix:** the words are gone.
    - **Also covered:** nothing else says how long an address is good.

- [x] **TST-1554 · AGENTS.md says that every agent reports to the lead** · `AGENTS.md`, Delegating to subagents · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** `analyst-for-maker` answers the agent that makes a material.
  - **Scenario.** A lead reads the list as its own and gives it a question on this repository.
  - **Fix.** Except it in that sentence, within the file's byte budget.
  - **Resolution: done**.
    - **Test:** none, words; the budget test holds the size.
    - **Cause:** AGENTS.md wasn't updated with the agent.
    - **Fix:** "except `analyst-for-maker`: it answers the agent that makes a material"; six phrases of the paragraph shortened, no rule changed.
    - **Also covered:** the `delegate` skill and `docs/agent-workflow.md` set it apart already.

- [x] **TST-1555 · The page no longer says that no section is required** · `mcp_server/GUIDE.md`, the page before a first script · confirmed · follows TST-1548, generation 2 · found 2026-12-28 by the lead (Opus)
  - **Defect.** The words were cut to make room, and "Read ... the other sections when the list at the end says" sounds like a duty.
  - **Scenario.** An agent reads all eleven sections again, which the step was to end.
  - **Fix.** "None is required." goes back before the list.
  - **Resolution: done**.
    - **Test:** `test_the_page_says_that_no_section_is_required`, seen failing.
    - **Cause:** the words were cut to make room.
    - **Fix:** "None is required." stands before the list again.
    - **Also covered:** none other.

- [x] **HLP-479 · A library graph open in the editor is printed by a name that the tools of the open graph refuse** · `mcp_server/designer_helpers/core.py`, `find_graph`; `describe.py`, `describe_selected` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** The first line gives the definition where library graphs share a name. The graph shown is matched by its plain name or address only.
  - **Scenario.** `materials/pbr/fabric_002.sbs/Resources/stains` is shown. `preview_node(graph=<that name>)` refuses it, and so does `describe_graph(selected=True, graph=<that name>)`, which advises `open_graph`, a tool that refuses it too.
  - **Fix.** The graph shown is matched by its definition too.
  - **Resolution: done**.
    - **Test:** `test_the_library_graph_in_the_editor_is_found_by_each_of_its_names`, and two live checks that failed with the two refusals.
    - **Cause:** the graph shown was matched by its name or address only.
    - **Fix:** `_names_shown`, used by `find_graph` and `describe_selected`.
    - **Also covered:** the definition matches also when no other graph shares the name; the other uses of `_is_named` have no such defect.
  - Questioned by HLP-488 (2026-12-29)

- [x] **HLP-480 · A read of Adobe's graph doesn't say that it is Adobe's** · `mcp_server/designer_helpers/core.py`, `describe.py`, `graph_inputs.py` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** A name that no graph of the user's has now finds the library's. `describe_graph` prints `graph X: N nodes`, `list_graph_inputs` no name at all.
  - **Scenario.** The user closed their graph `X`, and the library has an `X`: the agent takes Adobe's for the user's.
  - **Fix.** Both answers say that the graph is of Designer's library.
  - **Resolution: done**.
    - **Test:** `test_the_first_line_of_a_read_names_the_graph_as_the_tools_take_it_and_says_whose_it_is`, and live on five library graphs.
    - **Cause:** no line said whose graph it is.
    - **Fix:** "(Designer's library)" after the name in each first line of `describe_graph`, and a first line of its own in `list_graph_inputs`; a user's graph's lines are as they were.
    - **Also covered:** the seven first lines.

- [x] **HLP-481 · `instance:` of a user's graph isn't taken, against the description** · `mcp_server/designer_helpers/core.py`, `find_graph` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** The description takes `instance:bevel` "as describe_graph lists it" and says that the user's graph of that name comes first.
  - **Scenario.** A node lists as `instance:helper`, the user's: "not found". With a `bevel` of the user's, `instance:bevel` is refused as ambiguous.
  - **Fix.** With `library`, the user's graphs are looked up without the prefix first.
  - **Resolution: done**.
    - **Test:** `test_the_users_graph_then_the_one_in_the_editor_come_before_the_librarys`, and live with the user's copy open: both tools refused.
    - **Cause:** only the library's lookup took the prefix off.
    - **Fix:** with `library`, the user's graphs and the one shown are looked up without it first.
    - **Also covered:** `describe_selected`.

- [x] **HLP-482 · The refusal's advice reads as if `open_package` made the copy** · `mcp_server/designer_helpers/core.py`, `_library_refusal` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** "open_package opens a copy of its .sbs file."
  - **Scenario.** The agent passes Adobe's file to `open_package`, and gets the same sentence back.
  - **Fix.** Say to copy the file out of the library's folder, then to open the copy.
  - **Resolution: done**.
    - **Test:** `WAY` in `test_library_refusal.py` and `LIBRARY_WAY` in `safeguards`, failed on the old text.
    - **Cause:** the sentence left the copying out.
    - **Fix:** "copy its .sbs file out of Designer's library folder and open the copy with open_package".
    - **Also covered:** the refusal is written in one place.

- [x] **TST-1556 · A check of a library graph with a copy open passes on a refusal** · `tests/test_all_tools/lookup/library_reads.py` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** It looks for the name in the answer, and each refusal quotes the name.
  - **Scenario.** Without the change, the check of the overview passes.
  - **Fix.** Ask for no error, and for the name in the answer's first words.
  - **Resolution: done**.
    - **Test:** the checks themselves.
    - **Cause:** a refusal quotes the name too.
    - **Fix:** they ask for no error and for the exact first words.
    - **Also covered:** `list_graph_inputs` with a copy open.

- [x] **TST-1557 · Three first lines that name a library graph have no test** · `mcp_server/designer_helpers/describe.py`, `describe_functions.py` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** Those of the selection (two) and of an FX-Map print `_instanced_name` now, and no test tells it from the name before.
  - **Scenario.** One goes back to the plain name: a library graph is headed by the user's graph's name, and nothing fails.
  - **Fix.** Add the three to the unit test of the others.
  - **Resolution: done**.
    - **Test:** the test under HLP-480; with the plain name put back in each of the seven places, two tests failed each time.
    - **Cause:** only two of the lines had a test.
    - **Fix:** it covers all seven.
    - **Also covered:** none other.

- [x] **TST-1559 · The core doesn't say that an RGB PNG is a colour image, however grey it looks** · `mcp_server/GUIDE.md`, What goes wrong without an error · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** "A mask has to be grey" reads as its look. That its type counts stands in the section Images only.
  - **Scenario.** A black and white mask saved as an RGB PNG goes into a blend's `opacity`: it does nothing, and no tool warns.
  - **Fix.** Say it in the bullet.
  - **Resolution: done**.
    - **Test:** `test_the_core_keeps_what_goes_wrong_without_an_error` failed, as the sentence was missing.
    - **Cause:** the shorter text kept "grey" without what it means.
    - **Fix:** "An RGB PNG is a colour image, however grey it looks."
    - **Also covered:** no other text on grey masks lacks it.

- [x] **TST-1560 · "The other value reads a ridge as concave" is true of a horizontal ridge only** · `mcp_server/GUIDE.md`, What goes wrong without an error · measured · found 2026-12-28 by the developer (Opus)
  - **Defect.** The sentence says more than Designer does.
  - **Scenario.** A vertical ridge's crest read 0.50996 with both values of `normal_format`; a horizontal one 0.510 with the matching value and 0.487 with the other.
  - **Fix.** "a horizontal ridge", and the line that corrects it in Node facts goes.
  - **Resolution: done**.
    - **Test:** the same test failed on "reads a ridge as concave".
    - **Cause:** the old core said "a horizontal ridge", and the draft dropped the word.
    - **Fix:** the word is back, and the correcting line in Node facts is gone.
    - **Also covered:** no other text says it.

- [x] **TST-1561 · The core asks for the user's word on a subagent's own steps too** · `mcp_server/GUIDE.md`, Rules that protect the user's work · confirmed · found 2026-12-28 by the developer (Opus)
  - **Defect.** "ask the user before you call it again with `include_others`" has no exception. Several agents and `undo_edits` let the main session take back its subagents' steps without asking.
  - **Scenario.** The main session stops for a question that nobody needs to answer.
  - **Fix.** Except the steps that its own subagents made.
  - **Resolution: done**.
    - **Test:** `test_the_rules_say_to_undo_with_undo_edits_only` failed, as the exception was missing.
    - **Cause:** the shorter text joined the user's steps and another agent's.
    - **Fix:** "unless your own subagents made them".
    - **Also covered:** Several agents and `undo_edits` agree.

- [x] **TST-1562 · The guide sends a reader to `apply_edits`' text for what is in Edit ops now** · `mcp_server/GUIDE.md`, Input values and function graphs · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** "is refused while it finds a caller: the op's text says which it doesn't see." The description gives the op's form only.
  - **Scenario.** An agent looks for the limit in the tool's description and finds none.
  - **Fix.** Name the section.
  - **Resolution: done**.
    - **Test:** `test_the_guide_sends_no_reader_to_the_ops_own_text` in `tests/unit/test_guide.py` failed on the old pointer.
    - **Cause:** the text it named had moved.
    - **Fix:** it names the section Edit ops.
    - **Also covered:** a comment in `designer_helpers/edits.py` named "the set text": it names the section now. No other pointer was found.

- [x] **SRV-522 · Nothing says that `delete_function` misses a caller in another package** · `mcp_server/server_tools/edits.py`, `OPS` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** Only the section Edit ops says so, and none of the cases that send an agent there is about deleting.
  - **Scenario.** An agent tidies a shared package of functions. The op succeeds, and a graph of another open package that called one turns black later.
  - **Fix.** Say it in the description.
  - **Resolution: done**.
    - **Test:** `test_apply_edits_says_what_its_ops_dont_do` in `tests/unit/test_server.py`, a case per sentence, failed as the sentence was missing.
    - **Cause:** the shorter text left the case out.
    - **Fix:** "It doesn't see callers in another package."
    - **Also covered:** the section says it too, with the calls on a graph's own parameters, read as last saved.

- [x] **SRV-523 · The description lost that a node's comment is deleted with the node** · `mcp_server/server_tools/edits.py`, `OPS` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** "add_comment on a node goes below it and moves with it." The result of `delete` names no comment.
  - **Scenario.** An agent replaces a node that carries the user's note: the note is gone, and no line says so.
  - **Fix.** Say it in the description.
  - **Resolution: done**.
    - **Test:** `test_apply_edits_says_what_its_ops_dont_do` in `tests/unit/test_server.py`, a case per sentence, failed as the sentence was missing.
    - **Cause:** the shorter text left the case out.
    - **Fix:** "It moves with the node and is deleted with it."
    - **Also covered:** none other.

- [x] **SRV-524 · A frame's colour from 0 to 255 is taken without a word** · `mcp_server/server_tools/edits.py`, `OPS` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** The range, 0 to 1, stands in the section only, and `_rgba` checks for numbers alone.
  - **Scenario.** `"color": [255, 128, 0]` gives a frame of a wrong colour, and the result doesn't show it.
  - **Fix.** Put the range in the op's form.
  - **Resolution: done**.
    - **Test:** `test_apply_edits_says_what_its_ops_dont_do` in `tests/unit/test_server.py`, a case per sentence, failed as the sentence was missing.
    - **Cause:** the range stood in the text that moved.
    - **Fix:** "each 0 to 1" in the form of `add_frame`, which `edit_frame` refers to.
    - **Also covered:** none other.

- [x] **SRV-525 · Three shorter sentences lost the case that they aren't true of** · `mcp_server/server_tools/edits.py`, `OPS` · confirmed · found 2026-12-28 by a reviewer (Sonnet)
  - **Defect.** expose starts "from its current value", but not when `default` is given. A comment "goes below" its node, but not when `position` is given. "#name" comes "from a Value Processor", but any output that is a value will do.
  - **Scenario.** An agent gives `default` as a reset value, and the node's look changes.
  - **Fix.** Put the cases back.
  - **Resolution: done**.
    - **Test:** `test_apply_edits_says_what_its_ops_dont_do` in `tests/unit/test_server.py`, a case per sentence, failed as the sentence was missing; `test_the_section_of_the_ops_says_which_outputs_an_input_value_takes` failed too.
    - **Cause:** the shorter text left the case out.
    - **Fix:** the three cases are back.
    - **Also covered:** the section's "(a Value Processor's)" was as narrow: "such as a Value Processor's".

- [x] **SRV-526 · Three sentences of the approved text say too much or don't read** · `mcp_server/server_tools/edits.py`, `OPS`, and `apply_edits` · confirmed · found 2026-12-28 by the developer (Opus)
  - **Defect.** "Each op's fields ... are checked before any op runs" is true of their names, not of a parameter's value. "A node is a ref, a node id or" isn't true of `on` in `edit_comment` and `delete_comment`. "add_frame needs nodes, which it fits around them" doesn't read.
  - **Scenario.** An agent takes a wrong value for refused before anything ran, or names a node of the same call in `edit_comment`.
  - **Fix.** Say each exactly.
  - **Resolution: done**.
    - **Test:** `test_apply_edits_says_what_its_ops_dont_do` in `tests/unit/test_server.py`, a case per sentence, failed as the sentence was missing.
    - **Cause:** the lead's wording.
    - **Fix:** each sentence says what the code does.
    - **Also covered:** two rare cases stay in the section only: a position or a size given with nodes, and a copied image of a package never saved.

- [x] **HLP-483 · A docstring points to a text that no longer holds hurst's rule** · `mcp_server/designer_helpers/fx_maps.py` · confirmed · found 2026-12-29 by a reviewer (Sonnet)
  - **Defect.** "the weight of each pattern by `hurst` (the rule: server_tools/fx_maps.py, FX_MAP)". The rule is in GUIDE.md, FX-Map node lists, now.
  - **Scenario.** Someone who checks the docstring's figures at 0.5 finds no rule there.
  - **Fix.** Point to the section.
  - **Resolution: done**.
    - **Test:** `test_the_helpers_docstring_sends_the_reader_of_hursts_figures_to_its_rule` in `tests/unit/test_guide.py` failed on the old pointer.
    - **Cause:** the rule moved to the guide, the pointer didn't follow.
    - **Fix:** "the rule: GUIDE.md, FX-Map node lists".
    - **Also covered:** the other pointers to a constant of `server_tools/`: none names a text that moved.

- [x] **TST-1563 · A test of the grammar's functions can't fail for five of them** · `tests/unit/test_set_function.py`, `tests/unit/test_guide.py` · confirmed · found 2026-12-29 by a reviewer (Sonnet)
  - **Defect.** It searches the whole description, whose example and other sentences hold `sqrt`, `max`, `dot`, `float` and `int` too. The test of the section Expressions searches all its entries joined.
  - **Scenario.** `sqrt` is dropped from the list of functions, and nothing fails.
  - **Fix.** Search the sentence that lists them.
  - **Resolution: done**.
    - **Test:** the two tests search each function in its own place, through `unnamed_functions` in `tests/unit/test_server.py`. A script dropped each of the 27 functions in turn: the old search missed 7 of the description's and 6 of the section's, the new one none.
    - **Cause:** the whole text was searched, whose example and other sentences hold the same names.
    - **Fix:** each function is looked for in the list of functions, or in its topic, what stands in brackets left out.
    - **Also covered:** `log2`, `clamp` and `len`, which the finding didn't name. The tests of the AOV names and of the FX-Map parameters search their own sentence already.

- [x] **TST-1564 · The guide says that `height_scale` alone takes tessellation 16 on a mesh file** · `mcp_server/GUIDE.md`, The 3D view · confirmed · found 2026-12-29 by a reviewer (Sonnet)
  - **Defect.** "It is refused with the GPU path tracer" lost "on a mesh file". `_tessellation_left` sets none there.
  - **Scenario.** An agent expects a fine relief on the user's mesh. The result's line says that none was set.
  - **Fix.** Say both cases.
  - **Resolution: done**.
    - **Test:** its row in `tests/unit/left_descriptions.py` holds both cases, and failed as the section named one.
    - **Cause:** "on a mesh file" was dropped when the sentence moved.
    - **Fix:** "It is refused on a mesh file, and with the GPU path tracer ...", the two cases of `_tessellation_left`.
    - **Also covered:** the description of `tessellation` names both already.

- [x] **SRV-527 · Nothing sends an agent to how each copy of an FX-Map gets a random draw of its own** · `mcp_server/server_tools/fx_maps.py`, `FX_MAP` · confirmed · found 2026-12-29 by a reviewer (Sonnet)
  - **Defect.** The description lists `randomseed` and `$number`. That int($number) as the seed isn't a draw per copy stands in the section only, and no warning says it.
  - **Scenario.** An agent gives `"randomseed": "int($number)"`, and some copies draw alike.
  - **Fix.** One sentence in the description.
  - **Resolution: done**.
    - **Test:** `test_a_shortened_description_says_no_more_than_its_tool_does` in `tests/unit/test_server.py`, a case per sentence, failed as the sentence was missing.
    - **Cause:** the shortened text dropped an exception or said more than the tool does.
    - **Fix:** "To give each copy a random draw of its own, let randomseed's function choose between seeds by $number. int($number) alone may not."
    - **Also covered:** none other.
  - Questioned by SRV-531 (2026-12-29)

- [x] **SRV-528 · The description says to shoot again when a mesh file didn't import** · `mcp_server/server_tools/views.py` · confirmed · found 2026-12-29 by a reviewer (Sonnet)
  - **Defect.** "Shoot again ... when the mesh or view you set is missing" has no exception. The old text said that it won't help there.
  - **Scenario.** With a broken file the agent shoots again, 30 s and the clipboard each time.
  - **Fix.** Put the exception back.
  - **Resolution: done**.
    - **Test:** `test_a_shortened_description_says_no_more_than_its_tool_does` in `tests/unit/test_server.py`, a case per sentence, failed as the sentence was missing.
    - **Cause:** the shortened text dropped an exception or said more than the tool does.
    - **Fix:** "..., but not when it says that a mesh file didn't import: that won't help."
    - **Also covered:** the old wording was searched for in the tools' texts and the guide: none is left.

- [x] **SRV-529 · "the Explorer and the Properties panel stay on that graph" isn't true of a view that showed no graph** · `mcp_server/server_tools/views.py` · confirmed · found 2026-12-29 by a reviewer (Sonnet)
  - **Defect.** Only a view that showed a graph's outputs gets the editor's graph back. Else both stay on the graph that `graph=` named.
  - **Scenario.** The user finds another graph selected than the text says.
  - **Fix.** Say that they may show another graph than before.
  - **Resolution: done**.
    - **Test:** `test_a_shortened_description_says_no_more_than_its_tool_does` in `tests/unit/test_server.py`, a case per sentence, failed as the sentence was missing.
    - **Cause:** the shortened text dropped an exception or said more than the tool does.
    - **Fix:** "the Explorer and the Properties panel may show another graph than before."
    - **Also covered:** the old wording was searched for in the tools' texts and the guide: none is left.

- [x] **SRV-530 · Three sentences of the approved texts say too much** · `mcp_server/server_tools/views.py`, `functions.py` · confirmed · found 2026-12-29 by the developer (Opus)
  - **Defect.** "Off macOS, Designer's window has to be visible" is true of '3d' only. `as_text` doesn't give "the values that the options above take" for the view, orbit, pan and zoom. "An index out of range ... gives the item at the nearest end" isn't true of an int graph input below 0 in a Pixel Processor.
  - **Scenario.** An agent asks the user to show Designer's window for a shot of the graph.
  - **Fix.** Say each exactly.
  - **Resolution: done**.
    - **Test:** `test_a_shortened_description_says_no_more_than_its_tool_does` in `tests/unit/test_server.py`, a case per sentence, failed as the sentence was missing. Three cases.
    - **Cause:** the shortened text dropped an exception or said more than the tool does.
    - **Fix:** each sentence says what the tool does.
    - **Also covered:** the old wording was searched for in the tools' texts and the guide: none is left. An index of int constants below 0 in a Pixel Processor gives the last item too: the section Loops and lists says it, the description doesn't.

- [x] **SRV-532 · The refusal of a float on a seed recommends ints alone, which `*` and `/` get wrong** · `mcp_server/server_tools/functions.py`, `SEED` · confirmed · found 2026-12-29 by a reviewer (Sonnet)
  - **Defect.** "make the result of ints alone". The live check beside it measures that `n * int(3)`, n an int input of 2, gives seed 0, and `n / int(2)` the bits of 1.0. "int() of a computed float" also reads as if a float graph input were fine, and it isn't.
  - **Scenario.** An agent refused for `float(n) * 3.0` writes `n * int(3)`. It is built, and the seed is wrong.
  - **Fix.** Recommend choosing between ints.
  - **Resolution: done**.
    - **Test:** the seed rows of `test_a_parameter_takes_its_own_type`, the `randomseed` row of `test_a_function_refused_changes_nothing` and the live row of the refusal failed on the old words.
    - **Cause:** "ints alone" was written before `*` and `/` of an int input were measured.
    - **Fix:** the refusal and the new warning share `SEED`: "Choose between ints instead, such as int(1) if c < 0.5 else int(2) for a float c."
    - **Also covered:** "computed" is gone. `%` of an int input is wrong too (3 % 2 gave 0): the guide, the warning and the checks say so.
  - Questioned by SRV-533 and TST-1567 (2026-12-29)

- [x] **TST-1565 · The guard of the seeds' check leaves out the seeds that most rows rest on** · `tests/test_all_tools/fx_maps/draws.py` · confirmed · found 2026-12-29 by a reviewer (Sonnet)
  - **Defect.** `told` compares seeds 1 to 3 with their bits. The rows of the list, of `== 2`, of `float(n)` and of `+` rest on seeds 10, 20 and 40 drawing differently.
  - **Scenario.** Two of them draw alike in another Designer, and those rows pass whatever it computes.
  - **Fix.** Require the held draws that the rows use to differ.
  - **Resolution: done**.
    - **Test:** every seed that the rows rest on has to draw apart, the ones that right operations would give too. All do here, so the guard wasn't seen failing.
    - **Cause:** the guard compared seeds 1 to 3 with their bits only.
    - **Fix:** `told` in `draws.py` covers them all.
    - **Also covered:** the Pixel Processor's check has the same guard, over its own seeds.
  - Questioned by TST-1568 (2026-12-29)

- [x] **TST-1566 · Statements on seeds that no check measures** · `mcp_server/GUIDE.md`, `mcp_server/designer_helpers/fx_maps.py`, `tests/unit/test_set_function.py`, `tests/unit/test_set_fx_map.py`, `tests/test_all_tools/fx_maps/draws.py` · confirmed · found 2026-12-29 by a reviewer (Sonnet)
  - **Defect.** That `int()` cuts the fraction off first; `float()`, `*` and `/` on a node's `$randomseed`; that seeds 0 and 1073741824 draw alike: probes measured the first, no check does. No unit test gives a library node an input named `randomseed`, the branch of `_seeds`. A comment cites the seeds' check for `imageindex`, which it doesn't measure. `on: str` takes three words only.
  - **Scenario.** A later Designer or a later edit changes one of them, and nothing fails.
  - **Fix.** A row for each, or a narrower sentence.
  - **Resolution: done**.
    - **Test:** a live row for each of the six operations on a node's `$randomseed` and one for the seeds 0 and 1073741824; two unit rows for a library node's input named `randomseed`.
    - **Cause:** the statements came from probes.
    - **Fix:** the cut fraction is gone from the guide, as no agent needs it; the comment on `imageindex` is gone; `on` is a `Literal`.
    - **Also covered:** none other.

- [x] **SRV-533 · The advice of the seed's warning can be followed into the same warning** · `mcp_server/server_tools/functions.py`, `SEED` · confirmed · follows SRV-532, generation 2 · found 2026-12-29 by a reviewer (Sonnet)
  - **Defect.** "Choose between ints instead, such as int(1) if c < 0.5 else int(2) for a float c" doesn't say that the condition has to do without the operation too.
  - **Scenario.** An agent refused for `$number + 1` writes `int(1) if $number + 1 < 0.5 else int(2)`, and is told again to choose between ints.
  - **Fix.** Say to leave the operation out, in a condition too.
  - **Resolution: done**.
    - **Test:** two refusal rows and ten warning rows of `tests/unit/test_set_function.py` failed on the old words. A new row checks that the recommended form gives no warning.
    - **Cause:** the advice named a float `c`, and said nothing of the condition.
    - **Fix:** `SEED`: "Leave that out, in a condition too, and choose between ints, such as int(1) if c < 2 else int(2), c being $number or a graph input".
    - **Also covered:** the guide's `randomseed` says the same.

- [x] **SRV-534 · "Four kinds of operations" says that all others are right, and few were checked** · `mcp_server/GUIDE.md`, FX-Map node lists; `mcp_server/server_tools/functions.py`, `IN_BITS` · confirmed · found 2026-12-29 by a reviewer (Sonnet)
  - **Defect.** No check measures `int()` of a written float, `int(float(3))`, which the warning passes over, nor `min`, `max`, `dot`, `length`, `lerp`, `abs`, minus of one value, comparisons of ints.
  - **Scenario.** `int(1) if length(float2(k, 4)) < 5.5 else int(2)` gives the wrong seed, and nothing warns.
  - **Fix.** Measure them once. A wrong one joins `IN_BITS`. The guide names what was measured wrong, not a complete list.
  - **Resolution: done**.
    - **Test:** the `randomseed` fact in `left_descriptions.py` failed first. A live row holds together what is right.
    - **Cause:** the sentence was written as a complete list.
    - **Fix:** the guide says "These were measured wrong". A probe measured the others on a Pixel Processor's `$randomseed`: `int(float(3))` and the floats' min, max, abs, floor, dot, length, lerp, minus and comparisons are right.
    - **Also covered:** ints are compared by their bits too, right from 0 to 2139095040: the lead's choice is a comment on `IN_BITS`, no warning, as it would come up on functions that work.

- [x] **TST-1567 · A row can't tell whether `%` of floats is right in a seed** · `tests/test_all_tools/fx_maps/draws.py` · confirmed · follows SRV-532, generation 2 · found 2026-12-29 by a reviewer (Sonnet)
  - **Defect.** The left side of `% 5` is 4.5 at most, so `%` changes nothing in any copy.
  - **Scenario.** A Designer that computes it wrong passes the row.
  - **Fix.** `% 4`, with the seeds it gives.
  - **Resolution: done**.
    - **Test:** with ` % 4` taken out the row fails, and the old one passed either way.
    - **Cause:** the rest by 5 changed none of the row's values.
    - **Fix:** `% 4`, seeds 10, 10, 20, 10.
    - **Also covered:** none other.

- [x] **TST-1568 · The seeds that have to draw apart leave out 30** · `tests/test_all_tools/fx_maps/draws.py`, `HELD` · confirmed · follows TST-1565, generation 2 · found 2026-12-29 by a reviewer (Sonnet)
  - **Defect.** The list row would give seed 30 if `int()` were right. The comment says that all such seeds are held.
  - **Scenario.** 30 draws as 40 in another Designer, and the row says nothing of copy 2.
  - **Fix.** Add 30.
  - **Resolution: done**.
    - **Test:** all 13 seeds draw apart, so it wasn't seen failing.
    - **Cause:** 30 was left out of the list.
    - **Fix:** 30 is in `HELD`.
    - **Also covered:** none other.

- [x] **TST-1569 · The check of `rand` where it gives 0 passes only after another check** · `tests/test_all_tools/fx_maps/draws.py`, `check_where_rand_gives_0_in_an_fx_map` · confirmed · found 2026-12-29 by the developer (Opus)
  - **Defect.** Its row for an Iterate's `randominherited` needs a graph seed other than 0, which the check before it leaves.
  - **Scenario.** Run alone, it failed in 5 of 5 runs.
  - **Fix.** Set the seed in the check.
  - **Resolution: done**.
    - **Test:** the check alone, with the graph's seed at 0, failed in 5 of 5 runs.
    - **Cause:** it read a state that the check before it leaves.
    - **Fix:** it sets `$randomseed` to 1 itself.
    - **Also covered:** the other checks of `draws.py` set theirs, or say what they need.

- [x] **HLP-484 · The hint on a function graph's selection shows for a graph that is none** · `mcp_server/designer_helpers/describe.py`, the refusal of `selected` · confirmed · found 2026-12-29 by a reviewer (Sonnet)
  - **Defect.** "a script can read a function graph's" is added for every graph that isn't a compositing graph, an FX-Map's own graph among them, where no check measured it.
  - **Scenario.** With an FX-Map's graph in the editor, `describe_graph(selected=True)` tells the agent about function graphs.
  - **Fix.** Add the hint for a function graph only.
  - **Resolution: done**.
    - **Test:** the case of an FX-Map's graph in `test_describe_selected.py` failed with the hint. No live check: no Python call puts such a graph in the editor.
    - **Cause:** the hint was added for anything that isn't a compositing graph.
    - **Fix:** it is added for a function graph only.
    - **Also covered:** `open_package`'s clause already tests for .sbsar.

- [x] **HLP-485 · A text node with a font of its own is listed as an instance of a graph** · `mcp_server/designer_helpers/core.py`, `node_kind` · confirmed · found 2026-12-29 by the developer (Opus)
  - **Defect.** Every resource that a node refers to, but a bitmap's or an SVG's, is taken for a graph.
  - **Scenario.** A text node whose `fontdata` is the font `cour` is listed as `instance:cour`, in `describe_graph` as in `node_stats`: the agent reads an instance, not a text.
  - **Fix.** List it as a text node with its font, as `bitmap:` and `svg:` do with their image.
  - **Resolution: done**.
    - **Test:** the live check `check_a_text_node_is_named_by_its_font` failed in its four parts with `instance:cour`, and so did a unit test of the summary.
    - **Cause:** `node_kind` took any resource but a bitmap's or an SVG's for a graph.
    - **Fix:** it says `instance:` for the two instance definitions only. Any other node with a named resource is `<definition>:<resource>`, such as `text:cour`. The guide's line on a node's type names it.
    - **Also covered:** every atomic node measured, new and with each kind of resource; the copies, the summary's dependencies, the diff, `arrange_graph` and `search_nodes` don't read an instance from it.

- [x] **SRV-535 · Two messages about loops don't say that a script can build one that ends on a test** · `mcp_server/function_text.py`, `LOOP_NODES`; `mcp_server/function_compiler.py`, the hint for `break` · confirmed · found 2026-12-29 by a reviewer (Sonnet)
  - **Defect.** `while` and `range(k)` say it. `break`, which asks for such a loop, doesn't. `describe_graph` answers for the nodes of such a loop "write a new loop with `for`", which can't build it.
  - **Scenario.** An agent builds a loop by a script, as the message told it, reads it back, and is told to write it with `for`.
  - **Fix.** The loops' clause in both.
  - **Resolution: done**.
    - **Test:** one case in `test_function_loops.py`, two in `test_function_text.py` and the hand-made loop of `functions/by_script.py` failed on the missing clause.
    - **Cause:** each message had to add the clause itself.
    - **Fix:** it is part of what `while` and `break` share, and ends `LOOP_NODES`.
    - **Also covered:** `range(k)` had it; `continue`'s rewrite does the whole thing.

- [x] **SRV-536 · "a script can call one of another .sbs file" doesn't name what "one" is** · `mcp_server/function_compiler.py`, `_for_unknown` · confirmed · found 2026-12-29 by a reviewer (Sonnet)
  - **Defect.** The sentence follows a list of the grammar's functions, or the name of a library file that can't be read.
  - **Scenario.** "...sin, sqrt, tan; a script can call one of another .sbs file" reads as if `sin` were in another file.
  - **Fix.** "a script can call a function graph of another .sbs file".
  - **Resolution: done**.
    - **Test:** three cases in `test_function_compiler.py` and one in `test_library_functions.py` failed on the old words.
    - **Cause:** "one" had nothing to refer to.
    - **Fix:** "a script can call a function graph of another .sbs file".
    - **Also covered:** no other message says it so.

- [x] **TST-1570 · A comment says that a live check saw each thing "a script can" do, and none opens a .sbsar** · `mcp_server/designer_helpers/core.py`, `_BY_A_SCRIPT` · confirmed · found 2026-12-29 by a reviewer (Sonnet)
  - **Defect.** `save/opening.py`'s .sbsar is a renamed .sbs, which the tool refuses. Only a probe loaded a real one.
  - **Scenario.** A Designer that no longer loads a .sbsar by script leaves the message untrue, and no check fails.
  - **Fix.** A live check that loads a real .sbsar by a script, or, if one exists elsewhere, the comment that names it.
  - **Resolution: not a bug**.
    - **Why not:** two live checks load a real .sbsar by a script: `node_copies/designer_scripts/sources.py`, whose check ran and passed in this round,
      and `script_runner/designer_scripts/page_claims.py`. The comments now name the check behind each use of the clause.

- [x] **TST-1571 · A list typed `list[object]` where its items are known** · `tests/unit/test_keys.py` · confirmed · found 2026-12-29 by a reviewer (Sonnet)
  - **Defect.** The items are the test's own `_Array` and `_Value`.
  - **Scenario.** mypy checks nothing of what the test puts in.
  - **Fix.** Name them.
  - **Resolution: done**.
    - **Test:** none can fail, as the wider type was valid. mypy strict passes with the new one.
    - **Cause:** the wider type was enough for mypy.
    - **Fix:** `list[_Array | _Value]`.
    - **Also covered:** none other in the diff.
  - Questioned by TST-1572 (2026-12-29)

- [x] **HLP-486 · The message of a failed build says that a call reads 0 for an input it lost, a string's too** · `mcp_server/designer_helpers/functions.py`, the KEPT line and the module's docstring · confirmed · found 2026-12-29 by a reviewer (Sonnet)
  - **Defect.** A string's call gets no text. The server's three messages say "0, or no text" (`CALL_READS`); this one was missed.
  - **Scenario.** Designer fails while a function graph's inputs, a string among them, are made again, and the agent looks for a 0.
  - **Fix.** The same words.
  - **Resolution: done**.
    - **Test:** `test_an_input_not_made_leaves_an_existing_function_graph_with_its_new_function` failed with the new words.
    - **Cause:** the helpers keep their own copy of the sentence.
    - **Fix:** "it reads 0, or no text, for an input not set, and so does a call of it for an input it lost", in the message and the docstring.
    - **Also covered:** a string input not set: probed, the text draws nothing. No other copy of the phrase.

- [x] **SRV-537 · The answer on a function graph whose output changed doesn't say that the saved file may not render** · `mcp_server/server_tools/functions.py`, `CALL_READS` · measured · found 2026-12-29 by a reviewer (Sonnet)
  - **Defect.** With a function graph changed from a float to a string or a float3, a blend's `opacitymult` that calls it computes 1, and `render_sbs` refuses the file: "Root node type mismatch". The answer names the callers, and says only that they read the new output.
  - **Scenario.** An agent leaves a caller for later, saves, and the user's file no longer cooks. Giving the function its old type back mends it.
  - **Fix.** Say so in the answer, in a clause.
  - **Resolution: done**.
    - **Test:** a unit test per kind of caller, and the live check `check_a_function_graph_made_to_give_a_string_is_no_number`, failed for the missing clause.
    - **Cause:** the answer named the callers, not what an output of another type does to them.
    - **Fix:** "of another type: its caller may then compute a wrong value, and the saved file may not render", only where the output's type changed.
    - **Also covered:** every kind of caller. The live check holds the blend: it draws as 1, and `render_sbs` refuses the file.

- [x] **HLP-487 · `node_stats` and `preview_node` raise on a Value Processor whose function gives a string** · `mcp_server/designer_helpers/describe.py`, `_gives_a_value` · measured · found 2026-12-29 by the runner (Sonnet)
  - **Defect.** Its output's type is `string` with the number 0 as its value. `_VALUE_TYPES` has no string, so the output is read as an image: "'float' object has no attribute 'getSize'".
  - **Scenario.** A Value Processor calls `f()`, `f` is changed to give a string, and `node_stats` on the processor, or on the graph's outputs as `export_outputs` advises, ends in a Python error.
  - **Fix.** Tell an image by its value, or let these readers know the type. `connect` keeps its own list.
  - **Resolution: done**.
    - **Test:** two unit cases in `test_node_stats.py` and the same live check failed with the two Python errors.
    - **Cause:** `_gives_a_value` told a value from an image by the list of types that `connect` takes.
    - **Fix:** it counts a string as a value too. `node_stats` says "one value, a string, for which Designer holds 0", and `preview_node` refuses it as no image.
    - **Also covered:** every reader of `_gives_a_value`. An output node that the processor feeds keeps the type float, so what `export_outputs` advises never raised.

- [x] **SRV-538 · A text in quotes inside an expression is refused without the way that the grammar has** · `mcp_server/function_compiler.py`, `VALUE_HINTS` · confirmed · found 2026-12-29 by a reviewer (Opus)
  - **Defect.** The refusal says only "`'AB'` is not part of the grammar". A first line `a: const = 'AB'` makes the text a value that the expression reads. Neither the refusal nor the guide's Constants entry says so.
  - **Scenario.** An agent writes `'AB' if k > 1 else 'CD'` for a text node's words, and concludes that the tool can't do it.
  - **Fix.** A hint for a text in quotes, with the first line to write, and a text among the guide's examples of a constant.
  - **Resolution: done**.
    - **Test:** three refusals in `test_function_compiler.py` and the hint in the live check `texts.check_a_text_goes_through_function_graphs` failed. The first lines themselves draw the right text, in a text's `text`, in a function graph and as an argument.
    - **Cause:** the hints go by the kind of syntax, and a text in quotes had none.
    - **Fix:** "name it in a first line, `a: const = 'AB'`, and read that name", and a sentence in the guide's Constants entry.
    - **Also covered:** a text inside a call, one bound to a name, one in double quotes.

- [x] **SRV-539 · `search_api`'s refusal in a Designer installed elsewhere gives the agent no way on** · `mcp_server/server_tools/api_lookup.py`; `README.md`, Configuration and Troubleshooting · confirmed · found 2026-12-29 by a reviewer (Opus)
  - **Defect.** "set SD_DESIGNER_APP" is no step that an agent can take. README's example for another folder sets only `SD_DESIGNER_BIN_DIR`, and Troubleshooting has no row for it.
  - **Scenario.** Designer stands in another folder, set up as README's example says. The core and each refusal that ends "search_api finds the calls" send the agent to a tool that refuses.
  - **Fix.** Words only: the refusal says what the user sets and where, and that `dir()` and `help()` in a script answer meanwhile. README's example sets both variables, with a row in Troubleshooting.
  - **Resolution: done**.
    - **Test:** the whole refusal, pinned in `test_search_api.py`, failed.
    - **Cause:** the refusal spoke to whoever installs, not to an agent.
    - **Fix:** it says what to ask the user, and that `dir()` and `help()` in a script answer meanwhile. README's example sets both variables, and Troubleshooting has a row.
    - **Also covered:** `launch_designer`'s four refusals name the variable too. Left as they are: an agent asks the user to open Designer then.

- [x] **SRV-540 · `search_api` says that a class's module is said nowhere** · `mcp_server/server_tools/api_lookup.py`, `NOWHERE` · confirmed · follows SRV-520, generation 3 · found 2026-12-29 by a reviewer (Opus)
  - **Defect.** A module is dropped only before a class's name, and never looked at alone. "Said nowhere: no name" is then untrue.
  - **Scenario.** An agent checks an import that the guide gives with `search_api('sd.api.sdproperty')`, and is told that no such name exists.
  - **Fix.** A class whose module is the word exactly is found, in one condition.
  - **Resolution: done**.
    - **Test:** the test that pinned the old answer, changed, failed.
    - **Cause:** a module was dropped before a class's name only, never looked at alone.
    - **Fix:** one condition in `_found`.
    - **Also covered:** the folders `sd.api` and `sd.api.shelf` still find nothing, as every class is in one.

- [x] **HLP-488 · For a library graph, the refusal of `selected` advises a tool that refuses it** · `mcp_server/designer_helpers/describe.py`, `describe_selected` · confirmed · follows HLP-479, generation 2 · found 2026-12-29 by a reviewer (Opus)
  - **Defect.** "open it there with open_graph" is said of any graph, and `open_graph` opens none of Designer's library.
  - **Scenario.** `describe_graph(selected=True, graph='bevel')` costs a wasted call.
  - **Fix.** "have the user open it there and select in it", true of both.
  - **Resolution: done**.
    - **Test:** the two messages pinned in `test_describe_selected.py` failed.
    - **Cause:** the advice was written for the user's own graphs.
    - **Fix:** "have the user open it there and select in it".
    - **Also covered:** none other.

- [x] **TST-1572 · Two types of a fake say less than is known** · `tests/unit/test_library_subfolders.py`, `found` and `findResourceFromUrl` · confirmed · follows TST-1571, generation 2 · found 2026-12-29 by a reviewer (Opus)
  - **Defect.** `dict[str, object]` and `-> object`, for three known classes. TST-1571 said that the diff held no other.
  - **Scenario.** mypy checks nothing of what the fake gives back.
  - **Fix.** Name the three.
  - **Resolution: done**.
    - **Test:** none can fail, as the wider types were valid. mypy strict passes.
    - **Cause:** TST-1571's search missed them.
    - **Fix:** both name the three classes.
    - **Also covered:** every test file that the branch changed: two more narrowed, in `discovery/designer_scripts/api_map_lines.py` and `test_describe_selected.py`.

- [x] **AGT-178 · The maker's analyst is told that `describe_graph` reads only a library graph that Designer has loaded** · `.claude/agents/analyst-for-maker.md` · confirmed · found 2026-12-29 by a reviewer (Opus)
  - **Defect.** Since item 4.4 the tool loads the graph's package itself.
  - **Scenario.** The analyst can't tell what is loaded and may open nothing, so it skips how Adobe built something alike.
  - **Fix.** "by the definition that `search_nodes` gives". The words are the user's to approve.
  - **Resolution: done** (the user approved the words on 2026-12-29).
    - **Test:** none, as no test reads the sentence. `test_agents.py` and `test_guide.py` pass.
    - **Cause:** the sentence was written before `describe_graph` could load a library graph's package itself (item 4.4).
    - **Fix:** "`describe_graph` reads a library graph, by the definition that `search_nodes` gives."
    - **Also covered:** the old words searched for in `tests/`, `.claude/` and `mcp_server/`. Only a live check's label has them, which is true of what
      it checks.

- [x] **TST-1573 · Two checks of `functions` make a graph of the same name, so the second one stops at its set-up** · `tests/test_all_tools/functions/texts.py` · measured · found 2026-12-29 by the runner (Sonnet)
  - **Defect.** `texts.py` made `mcp_selftest_texts` while the graph of that name of `kept_texts.py` was still open.
  - **Scenario.** The full run, and the category alone: "RuntimeError: 2 open graphs are named 'mcp_selftest_texts'". None of the check's assertions ran.
  - **Resolution: done**.
    - **Test:** a scratch run of the two checks, on one ctx, failed with the clash (59 checks, 1 failed), and passes after the fix (77, 0 failed).
    - **Cause:** the scratch runs ran the new check alone, or as a category of its own (TST-1575).
    - **Fix:** the graph is `mcp_selftest_text_calls`, spelled once.
    - **Also covered:** every `mcp_selftest` name under `tests/test_all_tools`. Two more are used by two checks of a category, and both unload theirs.

- [x] **TST-1574 · A live check expects the old words of the refusal of `selected` on another graph** · `tests/test_all_tools/editor_open_and_zoom/checks.py` · measured · found 2026-12-29 by the runner (Sonnet)
  - **Defect.** HLP-488's fix took `open_graph` out of the refusal and changed the unit test only.
  - **Scenario.** The full run, and the category alone, fail on `'open_graph' in text(r_)`.
  - **Resolution: done**.
    - **Test:** the check itself. The category passes after the fix (79 checks, 0 failed).
    - **Cause:** HLP-488's fix ran no live check of that message.
    - **Fix:** the check asserts the sentence as it now stands, and its label says so.
    - **Also covered:** the messages that the branch's last six commits changed: no other live check asserts words taken out.

- [x] **TST-1575 · A scratch run takes a check in a module beside `checks.py` for a category of its own** · `tests/test_all_tools/category_run.py` · measured · found 2026-12-29 by the developer (Opus)
  - **Defect.** `category_of` and `preparation` knew a category only by a module named `checks`. 20 modules hold checks beside one.
  - **Scenario.** Two such checks given to `alone.run` get no preparation, and a clean-up between them: the clash of TST-1573 passed there, 78 checks.
  - **Resolution: done**.
    - **Test:** `test_a_step_is_of_the_category_whose_folder_holds_its_module` and the test of the grouping, in `test_selftest_alone.py`, failed. Live: with
      the old name put back for one run, the two checks fail with the clash, and pass with the new name.
    - **Cause:** the checks were all in `checks.py` when the two functions were written.
    - **Fix:** the condition on the module's name is gone from both.
    - **Also covered:** `alone.py`'s docstring. The suite itself runs each category by its `run`, so it was never affected.
