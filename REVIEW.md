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

**Last used:** PLG-45, SRV-450, HLP-443, INS-94, TST-1459, AGT-158.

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
| Medium | 0 | 2 |
| Low-medium | 0 | 4 |
| Low | 0 | 56 |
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
| 2026-12-23, step 1 (changes in a function's text) | Opus (developer) | 1 | 0 | 0 | 276,038 | 35 min |
| 2026-12-23, the first review (step 1) | Sonnet | 2 | 5 [5 Low] | 5 [5 Low] | 441,196 | 7 min |
| 2026-12-23, the first review's fixes | Opus (developer) | 1 | 0 | 0 | 56,626 | 7 min |
| 2026-12-23, step 2 (`diff_graph` inside functions) | Opus (developer) | 1 | 0 | 0 | 224,386 | 49 min |
| 2026-12-23, the second review (step 2) | Sonnet | 2 | 7 [7 Low] | 7 [7 Low] | 395,713 | 10 min |
| 2026-12-23, the second review (step 2) | settling | 1 | 0 | 0 | 181,127 | 4 min |
| 2026-12-23, the second review's fixes | Opus (developer) | 1 | 1 [1 Medium] | 1 [1 Medium] | 154,056 | 19 min |
| 2026-12-23, HLP-425's fix | Opus (developer) | 1 | 0 | 0 | 292,148 | 19 min |
| 2026-12-23, the third review (step 2's fixes) | Sonnet | 1 | 4 [4 Low] | 4 [4 Low] | 208,534 | 8 min |
| 2026-12-23, the third review's fixes and step 3 (`add_input`) | Opus (developer) | 1 | 0 | 0 | 290,885 | 36 min |
| 2026-12-23, the fourth review (step 3) | Sonnet | 1 | 2 [2 Low] | 2 [2 Low] | 232,643 | 7 min |
| 2026-12-23, the fourth review's fixes and step 4 (`delete_function`) | Opus (developer) | 1 | 0 | 0 | 301,511 | 32 min |
| 2026-12-23, the fifth review (step 4) | Sonnet | 1 | 4 [4 Low] | 4 [4 Low] | 233,924 | 7 min |
| 2026-12-23, the fifth review (step 4) | settling | 1 | 0 | 0 | 154,331 | 7 min |
| 2026-12-23, the fifth review's fixes | Opus (developer) | 1 | 1 [1 Low-medium] | 1 [1 Low-medium] | 348,812 | 7 min |
| 2026-12-23, the fix of HLP-428 | Opus (developer) | 1 | 0 | 0 | 270,414 | 29 min |
| 2026-12-23, the sixth review (step 4's fixes) | Sonnet | 1 | 1 [1 Low] | 1 [1 Low] | 216,793 | 7 min |
| 2026-12-23, the sixth review (step 4's fixes) | settling | 1 | 0 | 0 | 136,628 | 3 min |
| 2026-12-24, the sixth review's fixes (HLP-429, HLP-430) | Opus (developer) | 1 | 0 | 0 | 155,492 | 23 min |
| 2026-12-24, the seventh review (the whole branch) | Opus | 3 | 5 [1 Low-medium, 4 Low] | 5 [1 Low-medium, 4 Low] | 826,144 | 6 min |
| 2026-12-24, the seventh review (the whole branch) | settling | 1 | 0 | 0 | 184,502 | 3 min |
| 2026-12-24, the seventh review's fixes and step 4.3 (`delete_function` and a graph's own parameters) | Opus (developer) | 1 | 0 | 0 | 264,733 | 43 min |
| 2026-12-24, the eighth review (the seventh review's fixes and step 4.3) | Opus | 2 | 5 [5 Low] | 5 [5 Low] | 405,690 | 5 min |
| 2026-12-24, the eighth review (the seventh review's fixes and step 4.3) | settling (a runner, Sonnet) | 1 | 1 [1 Low] | 1 [1 Low] | 243,259 | 3 min |
| 2026-12-24, the eighth review's fixes and `/simplify` over the whole branch | Opus (developer) | 1 | 0 | 0 | 276,972 | 43 min |
| 2026-12-24, the ninth review (the whole branch, the second time) | Opus | 3 | 5 [1 Low-medium, 4 Low] | 5 [1 Low-medium, 4 Low] | 972,002 | 8 min |
| 2026-12-24, the ninth review (the whole branch, the second time) | settling (a runner, Sonnet) | 1 | 0 | 0 | 286,018 | 4 min |
| 2026-12-24, the ninth review's fixes | Opus (developer) | 1 | 1 [1 Medium] | 1 [1 Medium] | 200,826 | 63 min |
| 2026-12-24, the tenth review (the ninth review's fixes) | Opus | 2 | 5 [1 Low-medium, 4 Low] | 5 [1 Low-medium, 4 Low] | 409,350 | 5 min |
| 2026-12-24, the tenth review (the ninth review's fixes) | settling (a runner, Sonnet) | 1 | 0 | 0 | 201,567 | 13 min |
| 2026-12-24, the tenth review's fixes | Opus (developer) | 1 | 0 | 0 | 398,846 | 40 min |
| 2026-12-24, the eleventh review (the tenth review's fixes) | Opus | 1 | 3 [3 Low] | 3 [3 Low] | 196,314 | 4 min |
| 2026-12-24, the eleventh review (the tenth review's fixes) | settling (a runner, Sonnet) | 1 | 0 | 0 | 243,467 | 5 min |
| 2026-12-24, the eleventh review's fixes | Opus (developer) | 1 | 0 | 0 | 242,492 | 17 min |
| 2026-12-24, the twelfth review (the whole branch, the third time) | Opus | 3 | 3 [3 Low] | 3 [3 Low] | 761,475 | 7 min |
| 2026-12-24, the twelfth review (the whole branch, the third time) | settling (a runner, Sonnet) | 1 | 0 | 0 | 270,367 | 3 min |
| 2026-12-24, the twelfth review's fixes | Opus (developer) | 1 | 0 | 0 | 195,878 | 32 min |
| 2026-12-24, step 7 (a graph's own parameters) | Opus (developer) | 1 | 0 | 0 | 154,074 | 46 min |
| 2026-12-24, step 8's measurements | a runner (Sonnet) | 1 | 0 | 0 | 231,561 | 12 min |
| 2026-12-24, step 8 (crash reports kept) | Opus (developer) | 1 | 0 | 0 | 139,817 | 29 min |
| 2026-12-24, the thirteenth review (steps 7 and 8) | Opus | 2 | 6 [6 Low] | 6 [6 Low] | 451,796 | 6 min |
| 2026-12-24, the thirteenth review's fixes | Opus (developer) | 1 | 0 | 0 | 264,188 | 11 min |
| 2026-12-24, step 10 (`render_sbs` takes an address) | Opus (developer) | 1 | 0 | 0 | 189,434 | 10 min |
| 2026-12-24, the fourteenth review (step 10) | Sonnet | 1 | 1 [1 Low] | 1 [1 Low] | 85,183 | 2 min |
| 2026-12-24, the fourteenth review's fix | Opus (developer) | 1 | 0 | 0 | 194,799 | 1 min |
| **Total** | | **56** | **60 [2 Medium, 4 Low-medium, 54 Low]** | **60 [2 Medium, 4 Low-medium, 54 Low]** | **12,862,011** | **737 min** |

## Review log

- **2026-12-23, the first review: step 1 (ROADMAP item 153).**
  - **Scope:** `git diff bcd60cf ff4c94b`, without PLAN.md.
  - **How:** two Sonnet reviewers, one on the code, one on the tests and docs. Every suspicion settled by reading.
  - **Resolutions assessed:** none in the file.
  - **Findings added:** SRV-427, HLP-424, TST-1442, TST-1443, TST-1444, all Low. None questions a resolution.
  - **Not worth a fix:** a number above 3.4e38 in a function, held as inf, makes a later `changes` fail with nothing
    changed.
  - **Unspecified:** `changes` on a function made by hand drops its unconnected nodes. describe_graph, the only place
    the agent can take that text from, says so.
  - **Checked and found fine:** the text changed is the one describe_graph shows, on a node, a function graph and in an
    FX-Map; the stale check; overlapping matches; the move of the reading helpers; calls without `changes`.
- **2026-12-23, the second review: step 2 (ROADMAP item 162).**
  - **Scope:** `git diff 35a944e 8e6b00e`, without PLAN.md.
  - **How:** two Sonnet reviewers, one on the code, one on the tests and docs. A runner's probes in Designer 16.1.2
    settled three suspicions, reading the others.
  - **Resolutions assessed:** none in the diff.
  - **Findings added:** SRV-428 to SRV-431 and TST-1445 to TST-1448, all Low. None questions a resolution.
  - **Suggested order:** SRV-428 first, then SRV-429 and SRV-431 together, on one function.
  - **Settled as wrong:** an empty function graph doesn't make `diff_graph` raise: Designer saves
    `<paramValue><dynamicValue><paramNodes />`, a reload included. A `while` node left at its default limit shows no
    difference: Designer always stores the limit.
  - **Not worth a fix:** a call moved by hand to another package's function graph of the same identifier shows as no
    change, as an instance's always did. Two presets with one label: `newPreset` refuses the second, so only a file
    edited by hand holds them, and a change of the first isn't told. A size whose function and inheritance both change
    has no test.
  - **Unspecified:** an image input's usages, a function graph's own label and description, and the order of presets
    and inputs aren't compared. No doc says that the counts in the first line cover inputs, presets and function graphs.
  - **Checked and found fine:** the walk shared with the library index; function graphs in folders and of one name; the
    type codes; the dropdown's choices; values and functions taking each other's place; the older tests changed.
- **2026-12-23, the third review: step 2's fixes.**
  - **Scope:** `git diff 8e6b00e 74790bb`, without PLAN.md.
  - **How:** one Sonnet reviewer. Every suspicion settled by reading.
  - **Resolutions assessed:** SRV-428 to SRV-431, HLP-425 and TST-1445 to TST-1448. Questioned, for a sentence each:
    SRV-430 by SRV-432, and SRV-428 by SRV-433.
  - **Findings added:** SRV-432, SRV-433, TST-1449 and TST-1450, all Low, none in what the code does. The longest chain
    is of generation 2.
  - **Unspecified:** a node that feeds nothing counts as a change, though the function does the same. The module's
    docstring says so.
  - **Checked and found fine:** the walk's numbering, whatever the order and the ids; the names given back in
    `_set_inputs`, a failure in the middle included; each new test against the code without its fix.
- **2026-12-23, the fourth review: step 3 (ROADMAP item 156), and the third review's fixes.**
  - **Scope:** `git diff 72bfba6 3de7e69`, without PLAN.md.
  - **How:** one Sonnet reviewer. Every suspicion settled by reading, one of them from the plan's measurements.
  - **Resolutions assessed:** SRV-432, SRV-433, TST-1449 and TST-1450. SRV-432 questioned by SRV-434.
  - **Findings added:** SRV-434 and SRV-435, both Low, on wording. The longest chain, SRV-430, SRV-432, SRV-434, is of
    generation 3: SRV-434's fix takes words out.
  - **Settled as wrong:** an input whose id starts with `$`, which no tool would list, can't be made: Designer keeps `$x`
    as `_x`. An id that Designer changes to a taken one doesn't give the input already there: `#x` after `$x` gave `_x_1`
    (measured in Designer 16.1.2).
  - **Unspecified:** a min, max or step given as text or as a list is stored as text, in `expose` too (HLP-183). Whether a
    `.sbsar` keeps an input that only a function on the graph's own parameter reads isn't measured: no tool makes one.
  - **Checked and found fine:** what `expose` does after its code was split; the types, the zeros given for no default, the
    refusals and the clean-up after a failure; the self-test's inputs now made by `add_input`.
- **2026-12-23, the fifth review: step 4 (ROADMAP item 151), and the fourth review's fixes.**
  - **Scope:** `git diff 9301eab 333a8fc`, without PLAN.md.
  - **How:** one Sonnet reviewer. A runner's probes settled one suspicion and measured another, reading the rest.
  - **Resolutions assessed:** SRV-434 and SRV-435, both satisfactory: that chain has ended.
  - **Findings added:** SRV-436, SRV-437, HLP-426 and HLP-427, all Low. None questions a resolution.
  - **Settled as wrong:** more work in the same call after the shown function graph is deleted, or the rollback of that
    call, does no harm: five runs of each of five cases in Designer 16.1.2, hidden, with no crash, both function graphs
    back whole, and a normal quit.
  - **Not worth a fix:** the refusal names `set_function(function=...)` for a function graph whose name it doesn't take,
    such as `length`: its own refusal says why, and the other way stands. Two function graphs that call each other, and
    `set_function` on one that calls itself: only raw code makes them, and GUIDE.md warns of the second.
  - **Unspecified:** nothing.
  - **Checked and found fine:** the callers found in each kind of place, folders and instances included; the order of a
    call's ops; the unit tests, each failing without the code it guards; the live checks' packages.
- **2026-12-23, the sixth review: the fixes of the fifth review and of HLP-428.**
  - **Scope:** `git diff 333a8fc a6735c6`, without PLAN.md.
  - **How:** one Sonnet reviewer. A runner's probes settled two suspicions, and reading the other two.
  - **Resolutions assessed:** SRV-436, SRV-437, HLP-426, HLP-427 and HLP-428, all satisfactory. HLP-426's named a live
    check by its older name: corrected there.
  - **Findings added:** HLP-429, from the review, and HLP-430, which the lead met building an example. Both Low.
  - **Settled as wrong:** a call to a function graph in a folder is told from a call to its namesake at the root, as the
    called one's URL holds the folder (`pkg:///fold/shade`, before and after a save and a load, Designer 16.1.2).
  - **Not worth a fix:** `set_function` and `delete_function` advise changing a caller that shares its name, which
    `set_function` then refuses: that refusal says what to do.
  - **Unspecified:** which of two function graphs that share a name is safe to delete, which the refusal doesn't say.
  - **Checked and found fine:** packages without shared names, whose results are as before; every reader of the package's
    function graphs; the two copies of the refusal; `diff_graph`, kept texts and FX-Maps with a shared name.
- **2026-12-24, the seventh review: the whole branch.**
  - **Scope:** `git diff main...4fe313b`, without PLAN.md and REVIEW.md.
  - **How:** three Opus reviewers. A runner's probes settled three suspicions, and reading the others.
  - **Resolutions assessed:** SRV-427, SRV-428 and HLP-426 questioned, by SRV-438, SRV-439 and HLP-431. The others are
    satisfactory.
  - **Findings added:** SRV-440, Low-medium, whose code is on `main` already, and SRV-438, SRV-439, HLP-431 and
    TST-1451, Low. README.md's row of the MCP server lacks `function_diff.py`: given to the developer with them.
  - **Suggested order:** SRV-440, HLP-431, SRV-439, SRV-438, TST-1451.
  - **Longest chain still growing:** generation 2.
  - **Not worth a fix:** changes that cancel out print no line; the compiler's list for an unknown function shows
    addresses; `add_input` with an empty `input_id` fails with Designer's `InvalidArgument` and adds nothing (measured).
  - **Unspecified:** whether `diff_graph` compares a node's own `#name` input values; whether `set_function` cuts a long
    list of changed lines; a default outside an input's range.
- **2026-12-24, the eighth review: the fixes of the seventh review and step 4.3 (`delete_function` sees a call from a
  graph's own parameter).**
  - **Scope:** `git diff 1cf7e5e 86dcab5`, without PLAN.md.
  - **How:** two Opus reviewers. A runner's probes settled three suspicions, and reading the others.
  - **Resolutions assessed:** SRV-438, SRV-439, HLP-431 and TST-1451, satisfactory, and HLP-429 after its special case
    went. SRV-440's main fix is satisfactory too; two places it left are HLP-433 and HLP-434.
  - **Findings added:** HLP-432 to HLP-434, SRV-441 and SRV-442, and SRV-443, which the runner met. All Low.
  - **Suggested order:** SRV-443, SRV-442, HLP-432, SRV-441, HLP-433, HLP-434.
  - **Longest chain still growing:** generation 2.
  - **Settled as wrong:** an address read in Designer differing from the file's by its special characters. `a_[b]++`,
    `[0,1]_to_[0,1,0]`, `é_x` and `p%q` read the same in both, before and after a load (Designer 16.1.2).
  - **Not worth a fix:** a graph moved to another folder and not saved, whose own size reads an input being removed; two
    callers of one name listed alike.
  - **Unspecified:** nothing new.
  - **Checked and found fine:** every caller of `_same_graph`; the walk of the file's folders; a package never saved or
    unreadable; that `set_link_display` writes nothing before its refusal.
- **2026-12-24, the ninth review: the whole branch, the second time.**
  - **Scope:** `git diff 0c02edd d93d8e3`, without PLAN.md and REVIEW.md.
  - **How:** three Opus reviewers. A runner's probes settled four suspicions, and reading the others.
  - **Resolutions assessed:** SRV-427 to SRV-443, HLP-424 to HLP-434 and the branch's TST ones. Questioned: HLP-432,
    SRV-438 and SRV-440. The simplification of the whole branch changed no behaviour and weakened no test.
  - **Findings added:** HLP-435, Low-medium. HLP-436, HLP-437, SRV-444 and TST-1452, Low.
  - **Suggested order:** HLP-435 with HLP-437, HLP-436, SRV-444, TST-1452.
  - **Longest chain still growing:** generation 3 (SRV-427, SRV-438, SRV-444).
  - **Settled as wrong:** `diff_graph` against `saved` listing input settings nobody changed. Four packages of this
    Designer's version and three of an older one gave `No differences.` A fourth older one listed
    `booleditortype pushbuttons -> (not set)`: Designer drops it as it loads the file, and saving would write that.
  - **Not worth a fix:** `render_sbs` fails on a folder with a space in its name. Designer makes `my_mats` of `my mats`,
    so only a file edited by hand holds one.
  - **Unspecified:** an address pasted as `pkg:///mats/wall` in `render_sbs`; that the descriptions of `diff_graph` and
    `set_link_display` don't say that a shared name is refused.
  - **Checked and found fine:** `render_sbs` on folders named `my_mats`, `é_x` and `p%q`, beside a graph at the root.
- **2026-12-24, the tenth review: the ninth review's fixes.**
  - **Scope:** `git diff 38fc510 1909245`, without PLAN.md.
  - **How:** two Opus reviewers. A runner's probes settled five suspicions, and reading the others.
  - **Resolutions assessed:** HLP-436, HLP-437, SRV-444 and TST-1452, satisfactory. HLP-435 and HLP-438 hold for what they
    name; what they leave is in the findings below.
  - **Findings added:** HLP-439, Low-medium. HLP-440, HLP-441, SRV-445 and TST-1453, Low.
  - **Suggested order:** HLP-439, HLP-441, TST-1453, HLP-440, SRV-445.
  - **Longest chain still growing:** generation 2.
  - **Settled as wrong,** measured: an Undo or a rollback of a function made on a node's `$outputsize` gives back its
    inheritance, value and size, `expose` included. An Undo that brings back a node's function keeps its call, once
    saved and reopened: after `set_function`, a `delete`, `set_fx_map`, and a Redo. `set_function` mends a file saved
    broken on `$outputsize` and on `$format`.
  - **Not a way out,** measured: Designer keeps the package's dependency on itself only while a call made right is there at
    the save, or once it was loaded with it. A call made for that and deleted before the save does nothing, and `sd` adds
    no dependency. So a function is still made, deleted and made again.
  - **Unspecified:** whether `list_graph_inputs` and `describe_graph` say that a graph's own parameter holds a function.
  - **Checked and found fine:** the cuts in GUIDE.md; `set_graph_size` on a graph with no such function.
- **2026-12-24, the eleventh review: the tenth review's fixes.**
  - **Scope:** `git diff f99edae a7abf52`, without PLAN.md.
  - **How:** one Opus reviewer. A runner's probes settled two suspicions, and reading the others.
  - **Resolutions assessed:** HLP-440, SRV-445 and TST-1453, satisfactory. HLP-439 and HLP-441 hold but for the words below.
  - **Findings added:** HLP-442, SRV-446 and TST-1454. All Low.
  - **Suggested order:** HLP-442 with SRV-446, TST-1454.
  - **Longest chain still growing:** generation 3 (HLP-435, HLP-439, HLP-442; HLP-438, HLP-441, TST-1454).
  - **Settled as wrong,** measured: a Value Processor's call lost, now that its function isn't made again. Four cases were
    kept, once saved and reopened: a float, a float4, a changed function, and one that replaced a value.
  - **Not worth a fix:** `set_link_display` reloads a file though it knows that it loses a call. The file is saved so
    already, and closing it later loses the same call. No line for a call of a function graph that a person deleted.
  - **Measured beside it:** the package's dependency on itself, written into such a file with the number its calls name,
    brings every call back, and Designer keeps it. Not done: a save made in Designer before a reload leaves it out again.
  - **Unspecified:** nothing new.
  - **Checked and found fine:** `_lost_calls` can't fail a save that worked; `opened_again` weakened no check.
- **2026-12-24, the twelfth review: the whole branch, the third time.** Only a few Low findings: the reviews look
  converged.
  - **Scope:** `git diff 0c02edd caecfae`, without PLAN.md and REVIEW.md.
  - **How:** three Opus reviewers. A runner's probes settled two suspicions, and reading the others.
  - **Resolutions assessed:** those of the whole branch, satisfactory. HLP-429's names a test that went with SRV-440.
  - **Findings added:** SRV-447, HLP-443 and TST-1455. All Low.
  - **Suggested order:** SRV-447, HLP-443, TST-1455.
  - **Longest chain still growing:** generation 4 (HLP-435, HLP-439, HLP-442, SRV-447).
  - **Settled as wrong,** measured: calls lost at the save after an Undo, or a rollback, of `delete_function`. A node's, a
    function graph's and both together were kept, once saved and reopened.
  - **Not worth a fix:** in a file opened with a lost call, `delete_function` doesn't see that caller, a node's either.
    One Undo brings the function graph back.
  - **Unspecified:** `diff_graph` names a `$` parameter as the file does, without the `$`, as on `main`.
  - **Checked and found fine:** the four steps against their approved text; GUIDE.md where the branch changed it; no
    dead code left by the rounds.
- **2026-12-24, the thirteenth review: steps 7 and 8,** added after the reviews had converged. Only a few Low findings: they
  look converged again.
  - **Scope:** `git diff be6e0e1 7922977`, without PLAN.md.
  - **How:** two Opus reviewers. The lead settled all six by reading and by two probes outside Designer.
  - **Resolutions assessed:** none has its fix in this diff.
  - **Findings added:** SRV-448, SRV-449, SRV-450, TST-1456, TST-1457 and TST-1458. All Low.
  - **Suggested order:** TST-1456, TST-1457, SRV-449, then the three on words.
  - **Longest chain still growing:** none in this round.
  - **Not worth a fix:** `read_crash_dump.py` without a dump, run beside `check_launch_on_another_port`, may pick that check's
    made report. A report that moves from `pending/` to `completed/` while it is copied would be told as not kept.
  - **Unspecified:** the words for an overridable size that a function computes, `size: overridable, default 32 px; a function
    computes it, as last saved`, where the function gives the offset from the parent. A launch cancelled after its copy
    tells the kept report to nobody.
  - **Checked and found fine:** every way out of `launch_designer` tells what it kept; the user's home is never read; no
    crash named before goes unseen now; every fact of GUIDE.md's section Functions survived its tightening.
- **2026-12-24, the fourteenth review: step 10,** `render_sbs` taking a pasted address.
  - **Scope:** `git diff d6b4303 c53e235`, without PLAN.md.
  - **How:** one Sonnet reviewer. The lead settled its suspicion by reading.
  - **Resolutions assessed:** SRV-442 and SRV-443, satisfactory.
  - **Findings added:** TST-1459, Low.
  - **Suggested order:** it alone.
  - **Longest chain still growing:** none in this round.
  - **Checked and found fine:** every reader of `graph` comes after its prefix is taken off; the names of the files and the
    notes on the size are as before; the new unit test covers the three cases taken out of `test_sbs.py`.

---

## High

## Medium-high

## Medium

- [x] **HLP-425 · A changed input leaves the new function reading an empty name, and set_function reports success** · `mcp_server/designer_helpers/functions.py:592, 658-662` · measured · found 2026-12-23 by the developer (Opus)
  - **Defect.** `set_function_resource` builds the new nodes, then `_set_inputs` deletes each input that isn't the next one wanted and makes it again. Designer empties the name in the `get_*` nodes that read a deleted input, the new nodes among them.
  - **Scenario.** The probe gave the function graph `k * k` its input `k` as an int in place of a float: the nodes stored `''`, and the caller gave 0.0 where 0.9 was expected. The same call sent again gave 0.9. Inputs put in another order, or a new one put first, lose the names of those made again. The result says the function was built.
  - **Fix.** Have the names right when the call ends, such as by setting the inputs before the new nodes are built. A failure must still leave an existing function graph as its docstring says, or as a new wording does. Then put back what the new live check in `functions/diffs.py` expected, `+get_integer1 'k'`.
  - **Resolution: done**.
    - **Test:** `test_an_input_made_again_is_read_by_the_new_function`, three cases, and live `check_a_function_graph_reads_its_inputs_made_again`, by the values a caller computes: a type changed, inputs reordered, one put before the others. All failing before.
    - **Cause:** deleting an input is enough to empty the name in every `get_*` and `isdefined` node of the function graph that reads it, and making it again doesn't bring the name back (measured).
    - **Fix:** `_set_inputs` notes the names, deletes the inputs, gives the names back, then makes the rest. The order stays, so a build that fails early still leaves the old function whole. The KEPT= line says what a failure after it leaves.
    - **Also covered:** the function language makes no `isdefined` node. Deleting a compositing graph's input empties names the same way, and `remove_graph_input` already refuses while a function reads the input. GUIDE.md has the fact.
- [x] **HLP-438 · A function on a node's size that calls a function graph is lost once the file is reopened** · `mcp_server/designer_helpers/graph_inputs.py:275-300` · measured · found 2026-12-24 by the developer (Opus)
  - **Defect.** `_new_function_graph` writes the parameter's default before it makes the function. Designer then saves the function without the package's dependency on itself, so the call points at nothing. It writes that dependency only for a function made on a parameter as a new node has it, its inheritance included.
  - **Scenario.** `set_function` on a node's `$outputsize`, calling a function graph of the package, computed 8 px. Saved, closed and loaded, the node computed 256 px. `$outputsize` was always lost. `$format`, `$pixelsize`, `$pixelratio` and `$tiling` were lost when set before. `$randomseed`, ordinary parameters and a Pixel Processor's function were kept. By reading, `main` has it too.
  - **Fix.** Make the function on the parameter as a new node has it.
  - **Resolution: done**.
    - **Test:** live `check_a_call_on_an_inheritable_parameter_is_saved` saves, closes, loads and computes again: 3 of its 4 cases failed before. Four unit tests of `tests/unit/test_set_function.py` too.
    - **Cause:** as above. The default isn't what a new node holds: `$outputsize` holds (0, 0), inherited.
    - **Fix:** the function is made, deleted, which resets the parameter, and made again. A `$` parameter then gets its inheritance back.
    - **Also covered:** library instances. Not covered: a function made by hand on a value set before, then given a call by `set_function`, which keeps that function graph.
  - Questioned by HLP-441 (2026-12-24)
  - Questioned by TST-1453 (2026-12-24)

## Low-medium

- [x] **HLP-428 · set_function changes the wrong one of two function graphs that share a name** · `mcp_server/designer_helpers/functions.py:297-299` · measured · found 2026-12-23 by the developer (Opus)
  - **Defect.** The function graph to change, and those an expression calls, are looked up in a dict by identifier, which keeps the last listed of two in different folders. No line says that there are two.
  - **Scenario.** `shade` was at the root and in the folder `fold`, and a Pixel Processor called the root one. `set_function(function='shade')` built `fold/shade` again and reported success. The Pixel Processor's function set again with its call to `shade` then called `fold/shade`. `describe_graph(function='shade')` shows the last one too.
  - **Fix.** Refuse a name that two have, with their addresses, as `delete_function` does: for the function graph to change or show, and for one an expression calls. A package with such a pair stays usable for every other name.
  - **Resolution: done**.
    - **Test:** `tests/unit/test_same_identifier.py` and live `check_two_function_graphs_of_one_identifier`, failing before for each tool.
    - **Cause:** `_package_functions` kept the package's function graphs by identifier, so of two it kept the last listed, for every reader and build.
    - **Fix:** it names each by its identifier, or by its address when several share it, and so does a call read back. `_refuse_a_shared_name` refuses the name where one is looked up, and the compiler's `shared_refusal` refuses a call, in `set_function` and in `set_fx_map`. `delete_function` uses the same.
    - **Also covered:** `open_graph` and `describe_graph` refuse the name too, and describe_graph's two lists show both. What already calls one of the two is left alone. Not changed, as they only show: a node's line still says `instance:shade`, and `designer_status` lists both by identifier.
- [x] **SRV-440 · With two graphs of one name, set_link_display changes the wrong one and diff_graph misses a change** · `mcp_server/server_tools/snapshots.py:265-272`, `mcp_server/server_tools/layout.py:105-117` · measured · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** `_xml_graph` takes the first graph of the file with the identifier. Designer lets two graphs share one in different folders, and `graph_in_file` takes the first too when it opens the graph again.
  - **Scenario.** A package held `wall` at its root and in the folder `v2`, and the root's was in the editor. `set_link_display(mode='portal')` answered `2 of 2 selected link(s) changed to portal in wall`: the links of `v2/wall` had changed, in the saved file, and the editor then showed `v2/wall`. With the root's colour changed, `diff_graph` said `No differences.`
  - **Fix.** Refuse a name that two graphs of the package have, with both addresses, before anything is written.
  - **Resolution: done**.
    - **Test:** live `check_two_graphs_of_one_name`; `test_a_name_that_two_graphs_of_the_file_have_is_refused`, `test_a_name_that_two_graphs_of_the_package_have_is_refused_before_anything_is_written`, `test_a_graph_is_rendered_at_its_own_default_size_not_its_namesakes` and `test_a_function_on_a_namesakes_own_parameter_isnt_the_graphs`. All failed before.
    - **Cause:** graphs of one package were told apart by identifier alone.
    - **Fix:** `package_file_of`, the first call of `set_link_display`, refuses with both addresses before a save or a snapshot, and `_xml_graph` refuses for `diff_graph`. `_same_graph` compares addresses, in place of HLP-429's special case.
    - **Also covered:** `apply_edits`, which changed the root's graph while the folder's was in the editor; the default size `render_sbs` reads; the parameter functions `list_graph_inputs` and `remove_graph_input` read; the summary's calls. The last three rest on unit tests.
  - Questioned by HLP-433 (2026-12-24)
  - Questioned by HLP-434 (2026-12-24)
  - Questioned by TST-1452 (2026-12-24)
- [x] **HLP-435 · A function on a graph's own parameter is replaced or left without a word, and sweep_param says it restored it** · `mcp_server/designer_helpers/sweep.py:60`, `mcp_server/designer_helpers/edits.py:347`, `mcp_server/designer_helpers/graph_inputs.py:735-743` · measured · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** On `"graph"`, no tool looks for a function on the parameter, as `sd` doesn't show one there. `sweep_param` and the `set` op replace it, and `set_graph_size(overridable=True)` leaves it. None says so. The package's file, as last saved, shows it.
  - **Scenario.** A graph's own size and `$randomseed` called function graphs. `sweep_param` ended with `restored graph.$outputsize to (8, 8)`, and the file then held `8 8` in place of the function. `undo_edits` gave it back only with the call before the sweep, and called the sweep a read. `set` printed `graph.$randomseed: 0 -> 7`. On a graph that follows its parent, `set_graph_size(5, overridable=True)` printed `size: overridable, default 32 px`, and the function was still there.
  - **Fix.** With one reading of the file: `sweep_param` refuses such a parameter. `set` and `set_graph_size` replace the function, `overridable=True` included, and say so. Correct what the `set` op and GUIDE.md say of a parameter that a function drives.
  - **Resolution: done**.
    - **Test:** live `check_a_function_on_a_graphs_own_parameter_is_a_caller`, its cases of a `set` and of `set_graph_size` both ways, and `test_a_function_on_the_graphs_own_parameter_isnt_tried_values`. 19 of 116 checks failed before.
    - **Cause:** `SDGraph` has no `getPropertyGraph`, so the tools never looked. Setting the value a parameter already shows leaves its function there, and any other value replaces it.
    - **Fix:** `_saved_function_on` reads the package's file. `sweep_param` refuses such a parameter. The `set` op and `set_graph_size` say what they replace, as last saved. `set_graph_size` replaces it for both values of `overridable`, writing another value first. A `set` of the value already shown leaves the function, and its line says so.
    - **Also covered:** `fit_to_reference`, which tries values through the same function. `create_graph` makes a new graph, which holds none. One Undo gives the function back in all 18 cases measured.
  - Questioned by HLP-439 (2026-12-24)
  - Questioned by HLP-440 (2026-12-24)
  - Questioned by SRV-445 (2026-12-24)
- [x] **HLP-439 · A saved file can lose a function's call of a function graph, and nothing says so** · `mcp_server/designer_helpers/graph_inputs.py:499-502` · measured · follows HLP-435, generation 2 · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** After a value replaced a function on a graph's own parameter, an Undo gives the function back, and it computes. Its call is then saved without the package's dependency on itself. Only a comment in the code says so. The rollback of a failed call does the same.
  - **Scenario.** A graph's own size called `size`, 8 px. One `apply_edits` set `$outputsize`, and its second op failed: the answer said that Undo took its edits back. Saved, closed and loaded, the graph computed 256 px, and the file held `<dependencies/>`. The same after a `set` and `undo_edits`.
  - **Fix.** Say it at the save, whatever the cause: `save_package` looks in the file it wrote for a call whose dependency isn't there, and names it.
  - **Resolution: done**.
    - **Test:** live `check_save_package_names_a_call_the_file_loses` (a rollback, the line, its advice followed, the package opened again) and `tests/unit/test_lost_calls.py`. Before, the save printed only `saved <path>`.
    - **Cause:** Designer lists a package among its own dependencies only while one call made right is there at the save, or if the file it opened had it. An Undo or a rollback makes no such call.
    - **Fix:** `_lost_calls` reads the file just saved, and `save_package` names each such call and what keeps it: before the package is closed, a node given with `set_function` a function that calls one of these function graphs, and another save. Measured on `opacitymult`, a node's `$outputsize`, and a graph's own size after a rollback and after an Undo. GUIDE.md says it too.
    - **Also covered:** `set_link_display`, which saves and loads again, says that the calls are lost. No false line on the 14,074 addresses of Designer's 549 library files, nor when 17 library packages, 4 older files and a mixed one were saved. Left: `snapshot_graph`'s copy.
  - Questioned by HLP-442 (2026-12-24)
  - Questioned by SRV-446 (2026-12-24)
  - Questioned by HLP-443 (2026-12-24)

## Low

- [x] **SRV-427 · `changes` is said to refuse a hand change always, but can't tell on a text the compiler refuses** · `mcp_server/server_tools/functions.py:84-86`, `mcp_server/function_changes.py:7-10` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** The description says `Refused where [...] the nodes are no longer those the text gives, as after a change by hand`. A text the compiler refuses compiles to no nodes to compare with, so it is changed without that check.
  - **Scenario.** A person changes a constant node by hand in a function calling `paint(k)`. Later `paint` gains an input, so the kept text no longer compiles. `changes` corrects the call and builds from the kept text: the change by hand is lost, and the result says nothing of it. describe_graph does say it can't be told.
  - **Fix.** Narrow both sentences, and have the result say, when the text it changed didn't compile, that a change made by hand to the nodes couldn't be told and isn't kept.
  - **Resolution: done**.
    - **Test:** `test_a_text_the_compiler_refuses_is_changed_and_a_change_by_hand_said_not_to_be_known` and an assert in `check_pieces_of_a_functions_text_are_changed`, both failing as the line was missing.
    - **Cause:** a text the compiler refuses gives no nodes to compare with.
    - **Fix:** the result says a change by hand couldn't be told and isn't in the text built. The description and the docstring are narrowed.
    - **Also covered:** `set_fx_map`, through the same function, in the same live check.
  - Questioned by SRV-438 (2026-12-24)
- [x] **HLP-424 · A function that can't be read is reported as no function** · `mcp_server/designer_helpers/functions.py:205, 229` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** The target's function is read with `_driving_graph`, which gives None when the read raises, so `changes` answers `there is no function to change: give its whole expression`.
  - **Scenario.** `getPropertyGraph` raises on a parameter that has a function: the agent, following the refusal, builds over a function it never saw. No parameter is known to raise. The pattern is HLP-245's.
  - **Fix.** Only when `changes` are given, read with `getPropertyGraph` and let it raise. Calls without `changes` then lose the extra read too.
  - **Resolution: done**.
    - **Test:** `test_a_function_that_cant_be_read_is_not_taken_for_none`, failing with DID NOT RAISE.
    - **Cause:** `_driving_graph` gives None when the read raises.
    - **Fix:** `_driving_graph(strict=True)` raises, used where the target's function is read, and only with `changes`.
    - **Also covered:** the FX-Map's read had the same defect and is fixed, with a failing test of its own. `describe.py:153`, `edits.py`, `sweep.py` and the build's own lookups can take an unreadable function for none too; they predate the branch and no parameter is known to raise, so they are left.
- [x] **TST-1442 · No test fails if a function graph's text were read with the new inputs** · `tests/unit/test_function_changes.py:309-317` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** The test gives `inputs` that only add one, which makes no node, so `given` in place of `kept` in `_shown_held`'s call passes it.
  - **Scenario.** With `given`, a function graph changed by hand, given `inputs` that drop one its text reads, would count as a text the compiler refuses, and the change by hand would be lost.
  - **Fix.** Test that case, expecting the refusal for a change by hand.
  - **Resolution: done**.
    - **Test:** a function graph changed by hand, given `inputs` that drop one its text reads: with `given` in place of `kept` it failed with DID NOT RAISE.
    - **Cause:** the older test only added an input, which makes no node.
    - **Fix:** the new test.
    - **Also covered:** nothing else reads a text with one set of inputs and compiles it with another.
- [x] **TST-1443 · The live check's docstrings say more than it checks** · `tests/test_all_tools/functions/changed_texts.py:2, 89-90` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** They say every refusal runs on a node, a function graph and in the FX-Map, and that each change is smaller than a line. Only two of the refusals run on all three, and two changes replace a whole line.
  - **Scenario.** A reader takes the other refusals as checked in all three places.
  - **Fix.** Narrow the two sentences.
  - **Resolution: done**.
    - **Test:** none can fail on a docstring.
    - **Cause:** the docstrings were written wider than the check.
    - **Fix:** both sentences narrowed.
    - **Also covered:** nothing.
- [x] **TST-1444 · No test compares the type of the target's `held` in the helpers and in the server** · `tests/unit/test_set_function.py:1345-1347`, `tests/unit/test_function_changes.py:424` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** The agreement test now leaves `held` out on both sides, and nothing else compares it. The comment at line 424 says only the constants are left out, where the whole `function` field is.
  - **Scenario.** One side could drop `| None` and every test would pass.
  - **Fix.** Compare `held`'s type on both sides, for both targets, and narrow the comment.
  - **Resolution: done**.
    - **Test:** dropping `| None` on the server, then in the helpers, failed the new assert each time.
    - **Cause:** `held` was left out of the comparison on both sides.
    - **Fix:** the test compares `held`'s type for both targets on both sides, and the comment is narrowed.
    - **Also covered:** nothing.
- [x] **SRV-428 · A wire moved between two nodes that look the same reads as no change** · `mcp_server/function_diff.py:111-123` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** A node's digest holds its kind, its constant and what feeds it, not what it feeds. Two nodes with the same label have one digest, so which of them feeds a consumer isn't seen. The docstring says the functions compared equal are connected the same way.
  - **Scenario.** A function with a loop reads one variable by two `get_float1` nodes. A person moves a consumer from the later one to the earlier one, and it now reads the older value. `diff_graph` says `No differences.`
  - **Fix.** Have the comparison see which consumers a node feeds, such as by a second pass from the output down. With a list to show, say too that nodes are connected otherwise when they are.
  - **Resolution: done**.
    - **Test:** `test_a_link_moved_between_two_nodes_alike_is_told` and `test_a_link_moved_between_two_nodes_alike_shows_beside_the_nodes_changed`, and live, a moved read of `total`, all failing before. `test_two_nodes_alike_in_each_others_place_are_no_change` guards the other side.
    - **Cause:** a node's digest held only what feeds it.
    - **Fix:** `_connected` walks up from the output and numbers each node when it is first met. A heading over changed nodes adds that other nodes are connected otherwise, which it sees one level deep.
    - **Also covered:** 4,437 library functions with their ids and order changed compare equal, 148 with such a link moved are told, and 55 library packages saved again show no difference. Three functions of 800 nodes take 12 ms. `function_text.same_function` walks both functions together and has no such defect.
  - Questioned by SRV-433 (2026-12-23)
  - Questioned by SRV-439 (2026-12-24)
- [x] **SRV-429 · The hash that ends a variable's name is taken off every string constant** · `mcp_server/function_diff.py:87-88` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** `without_own_hash` is for the names of a function's own variables, but every `constantValueString` goes through it, a `const_string`'s text included.
  - **Scenario.** A text changed by hand from `Rev.20261223` to `Rev.20261224` reads as no change.
  - **Fix.** Only for the kinds whose constant is a variable's name: `set`, `get_*` and `isdefined`.
  - **Resolution: done**.
    - **Test:** `test_a_text_constant_ending_like_a_variables_hash_is_compared_whole`, failing before.
    - **Cause:** the hash was taken off every text constant.
    - **Fix:** it is taken off variables' names only.
    - **Also covered:** `reads` holds only the names of variables.
- [x] **SRV-430 · "as after a change by hand" also shows where set_function made the change** · `mcp_server/function_diff.py:141` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** One text can build other nodes: when an input it reads changed type, or when the compiler changed. The line then names a change by hand that nobody made.
  - **Scenario.** The function `k > 0`. The input `k` is made again as an int and the same text set again: the nodes differ, the text is equal, and the agent looks for a person's edit.
  - **Fix.** Say what is known, that the nodes changed and the text didn't, without the cause or with both.
  - **Resolution: done**.
    - **Test:** the unit tests' wording and a live check with an input made an int, failing before.
    - **Cause:** the line named one cause of two.
    - **Fix:** the line ends at `its text didn't`. The module's docstring and the tool's description give both causes.
    - **Also covered:** the refusal in `function_changes.py` made the same claim and is reworded, with its tests.
  - Questioned by SRV-432 (2026-12-23)
- [x] **SRV-431 · A name or text emptied again shows as a change** · `mcp_server/function_diff.py:69-77` · measured · found 2026-12-23 by the runner (Sonnet)
  - **Defect.** `_default` gives an empty string for the 13 kinds whose constant is a text (`const_string`, `get_*`, `set`, `isdefined`), where a stored empty text shows as `''`. The module's docstring says whether a default is stored is left out.
  - **Scenario.** The probe set each constant of an untouched node of every kind to another value, then back, and compared with the saved file: these 13 showed as `-get_bool` and `+get_bool ''`, the 20 other kinds as no change.
  - **Fix.** Give `''` in quotes as the default of these kinds, and correct `_default`'s docstring. Check that an empty name isn't listed among those the function reads.
  - **Resolution: done**.
    - **Test:** `test_a_text_or_a_name_emptied_again_is_no_change` and `test_an_empty_name_is_no_input_the_function_reads`, and live `check_a_constant_set_back_is_no_difference` over the 33 kinds that hold a constant, failing for the 13 text kinds before.
    - **Cause:** `_default` had no default for a text.
    - **Fix:** it takes the type of each kind's constant from the compiler's `DEFINITIONS`.
    - **Also covered:** an input's settings emptied again aren't stored, so they show no such change (measured).
- [x] **TST-1445 · No test cuts a long list of nodes** · `tests/unit/test_diff_graph.py:322`, `mcp_server/function_diff.py:145` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** The one test of the cut changes the text too, so only the text's lines are cut.
  - **Scenario.** `*_cut(listed)` replaced by every line passes all the tests, and a large function changed by hand floods the result.
  - **Fix.** A case with more than `LISTED` differing nodes and no change of text.
  - **Resolution: done**.
    - **Test:** `test_a_long_list_of_nodes_is_cut_too`, failing with the cut taken out.
    - **Cause:** the one test changed the text too.
    - **Fix:** the new test.
    - **Also covered:** nothing else is cut.
- [x] **TST-1446 · The dropdown's test can't see that the option `default` is left out** · `tests/unit/test_diff_graph.py:475`, `mcp_server/server_tools/snapshots.py:421` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** The option holds the same string as the default value, so reading it writes the same setting again.
  - **Scenario.** `elif name != 'default':` turned into `else:` passes every test. Designer's library writes `1;1;1` in the option where the default value is `1 1 1`, which would then show wrongly.
  - **Fix.** Give the option such a different string in the test.
  - **Resolution: done**.
    - **Test:** the dropdown's test, failing with `else:`.
    - **Cause:** the option held the same string as the default value.
    - **Fix:** the test gives it another.
    - **Also covered:** nothing else.
- [x] **TST-1447 · No test names an image input's type, nor a bool's** · `mcp_server/server_tools/snapshots.py:375-378` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** The tests show only number types by name.
  - **Scenario.** `colour image` and `grey image` swapped pass every test. The names are right today.
  - **Fix.** One or two more `type` cases beside `SETTINGS`.
  - **Resolution: done**.
    - **Test:** the new `type` cases, failing with the two images swapped and with bool taken out.
    - **Cause:** only number types were named.
    - **Fix:** cases for a bool and both images.
    - **Also covered:** the live check of inputs adds one of each.
- [x] **TST-1448 · README's new words on `diff_graph` leave out parameters, sizes and functions without a text** · `README.md:101` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** The list names nodes, links, inputs, presets and functions `by the lines of their text`. It also compares parameters and sizes, and a function shows its nodes when it keeps no text.
  - **Scenario.** A person takes a function made by hand as not compared.
  - **Fix.** Name parameters and sizes, and say that a function shows by its text's lines or by its nodes.
  - **Resolution: done**.
    - **Test:** none can fail on this wording.
    - **Cause:** the list was written from the new parts only.
    - **Fix:** it names parameters and the graph's size, and functions by their text's lines or by their nodes.
    - **Also covered:** nothing else.
- [x] **SRV-432 · `diff_graph`'s description names two of the ways one text builds other nodes** · `mcp_server/server_tools/snapshots.py:631-632`, `mcp_server/function_diff.py:24-25` · confirmed · follows SRV-430, generation 2 · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** They say nodes change under one text by hand, or once an input it reads has another type. A function graph it calls may have changed too, or the compiler.
  - **Scenario.** The function graph `h` is built again to give an int, and a caller's text `h(x) > 0` set again: its 0 is now an int constant. No input changed, so the agent looks for a person's edit.
  - **Fix.** Shrink the sentence in both places: by hand, or as the text is built again after something it uses changed.
  - **Resolution: done**.
    - **Test:** none can fail on these sentences. The docs tests pass.
    - **Cause:** both places gave the causes known then as the whole list.
    - **Fix:** both say that the text was built again after something it uses changed.
    - **Also covered:** `function_shown.py`'s docstring had such a list without a changed compiler, now added. Other places give a change by hand only as an example.
  - Questioned by SRV-434 (2026-12-23)
- [x] **SRV-433 · The docstring says more than the look at the links sees** · `mcp_server/function_diff.py:22-23` · confirmed · follows SRV-428, generation 2 · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** It says that nodes not listed that feed one another otherwise are told. The code sees that one level deep.
  - **Scenario.** Two `abs` nodes that differ only further up change places, beside a changed constant: only the constant is told.
  - **Fix.** Narrow the sentence. No change of code.
  - **Resolution: done**.
    - **Test:** none can fail on this sentence.
    - **Cause:** the docstring was written for the walk, not for the look at the links beside a list.
    - **Fix:** it says that two nodes that differ only further up may have changed places without a word.
    - **Also covered:** the tool's description makes no such claim.
- [x] **TST-1449 · A snippet of code is dedented where it is used** · `tests/test_all_tools/functions/checks.py:1570, 1598` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** `FAILING_INPUTS` is a plain indented string, where the rule asks for `dedent("""...""")`. The guard doesn't see it, as the indented text isn't valid Python.
  - **Scenario.** The next snippet copies the form, and no test says so.
  - **Fix.** `dedent` at the definition, none at the use.
  - **Resolution: done**.
    - **Test:** the check that runs it passes live. The guard still can't see an indented string.
    - **Cause:** the string was dedented where it is used.
    - **Fix:** `dedent` at the definition.
    - **Also covered:** no other snippet of the self-test or the server does so.
- [x] **TST-1450 · A list of names typed as objects** · `tests/unit/test_set_function.py:2175` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** `names_read` returns `list[object]`, where every `get_*` node holds a text.
  - **Scenario.** mypy checks nothing of what a test does with a name.
  - **Fix.** `list[str]`.
  - **Resolution: done**.
    - **Test:** mypy strict passes.
    - **Cause:** the type said less than is known.
    - **Fix:** `list[str]`.
    - **Also covered:** the other `list[object]` in `tests/unit` were listed, not each checked for a narrower type.
- [x] **SRV-434 · The narrowed sentence still leaves out a changed compiler** · `mcp_server/server_tools/snapshots.py:631-632`, `mcp_server/function_diff.py:25-26` · confirmed · follows SRV-432, generation 3 · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** `as the text is built again after something it uses changed` leaves out the compiler, which SRV-432 named and `function_shown.py` names.
  - **Scenario.** The server is updated and the same text set again: other nodes, nothing the text uses changed, and the agent looks for a person's edit.
  - **Fix.** Take words out in both places: by hand, or as the text is built again.
  - **Resolution: done**.
    - **Test:** none can fail on these sentences. The docs tests pass.
    - **Cause:** both gave a reason for the rebuild that was wider than what is known.
    - **Fix:** the reason is taken out in both places, and nothing added.
    - **Also covered:** nothing else: only the two places had it.
- [x] **SRV-435 · Three places still say "exposed" of inputs that may be added** · `mcp_server/server_tools/snapshots.py:627`, `mcp_server/server_tools/sweep.py:132`, `mcp_server/designer_helpers/graph_inputs.py:87` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** `list_graph_inputs` and `remove_graph_input` now say `exposed or added`, so "exposed" alone reads as bound to a parameter. `diff_graph` and `sweep_param` take both kinds.
  - **Scenario.** An agent takes `sweep_param` as unable to sweep an input made by `add_input`.
  - **Fix.** Say graph inputs in the three places. `sbsar_info` and `render_sbs` speak of the `.sbsar`'s own inputs and stay.
  - **Resolution: done**.
    - **Test:** none can fail on these words. The docs tests pass.
    - **Cause:** the texts date from when `expose` was the only way to make an input.
    - **Fix:** the three places say graph inputs.
    - **Also covered:** every "exposed" in `mcp_server` and README.md was read. The others are about `expose`, a `.sbsar`'s own inputs, a fixed size or Qt's windows.
- [x] **SRV-436 · `delete_function`'s text doesn't say which callers it can't see** · `mcp_server/server_tools/edits.py:149-152` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** It says the op is refused while the package calls the function graph. A function on a graph's own parameter and a caller in another package aren't seen. Only GUIDE.md's scripting part says so, which an agent that uses the tools alone doesn't read.
  - **Scenario.** A person's function on a graph's own size calls `shade`. The op deletes `shade`, and the agent reports it unused.
  - **Fix.** One sentence naming both in the op's text.
  - **Resolution: done**.
    - **Test:** none can fail on this sentence. The docs tests pass.
    - **Cause:** the limit was stated only in GUIDE.md's scripting part.
    - **Fix:** the op's text names both.
    - **Also covered:** GUIDE.md now points to the op's text, so the fact is in one place.
- [x] **SRV-437 · A failed call that closed the view leaves the editor empty and says nothing** · `mcp_server/server_tools/edits.py:149-152`, `mcp_server/designer_helpers/functions.py:681-684` · measured · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** The line on the closed view is lost with a failed call's output, and the text says only that Undo doesn't open the view again.
  - **Scenario.** The probe deleted `shade`, shown in the editor, then failed on a second op: `shade` came back, the editor showed nothing in 10 of 10 runs, and the error didn't name the view.
  - **Fix.** Have the op's text say it of Undo and of a failed call alike. No code for it.
  - **Resolution: done**.
    - **Test:** none can fail on this sentence. A new live check guards what the probe measured: a failed call brings the function graph back, not its view.
    - **Cause:** the text spoke only of Undo.
    - **Fix:** it speaks of Undo and of a failed call alike.
    - **Also covered:** no other op deletes a function graph or closes a view.
- [x] **HLP-426 · With two function graphs of one name, a caller can go unseen** · `mcp_server/designer_helpers/functions.py:297-299, 355-356, 667-668` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** The package's function graphs are read into a dict by identifier, which keeps the last of those that share one. Designer allows that in different folders (measured by step 4's developer).
  - **Scenario.** `helper` is at the root and in a folder, and only the one the dict drops calls `shade`: `shade` is deleted while still called. With two `shade`, one is deleted and the line doesn't say which.
  - **Fix.** Read the calls of every function graph, and refuse a name that two have, naming their folders.
  - **Resolution: done**.
    - **Test:** `test_a_caller_that_shares_its_name_is_seen_and_told_apart`, `test_a_name_that_two_function_graphs_have_is_refused` and live `check_two_function_graphs_of_one_identifier` (HLP-428 gave it that name), all failing before: the op deleted `shade` while `helper` called it.
    - **Cause:** the dict by identifier keeps the last one listed.
    - **Fix:** `delete_function` reads the calls of every function graph, gives a caller whose name is shared by its address, and refuses a name that two have, with their addresses.
    - **Also covered:** the other readers of the dict: `set_function` does harm with it (HLP-428). GUIDE.md said a taken identifier gets `_1` across the package, where it is across its folder: corrected.
  - Questioned by HLP-431 (2026-12-24)
- [x] **HLP-427 · The refusal for a function graph that calls itself leaves out one crash** · `mcp_server/designer_helpers/functions.py:671-674` · confirmed · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** It says that deleting or changing one crashes Designer. Closing its package does too (measured).
  - **Scenario.** The agent leaves it alone and closes the package: Designer crashes, with the user's unsaved work.
  - **Fix.** Name the three.
  - **Resolution: done**.
    - **Test:** the self-call part of `test_a_function_graph_still_called_is_kept_and_each_caller_named`, failing before.
    - **Cause:** the refusal was written from two of the three crashes.
    - **Fix:** it names the three actions.
    - **Also covered:** GUIDE.md names the three already.
- [x] **HLP-429 · delete_function says it closed a view that is still open** · `mcp_server/designer_helpers/core.py:120-145`, `functions.py:689` · measured · found 2026-12-23 by a reviewer (Sonnet)
  - **Defect.** The function graph's view is looked up by identifier and package, so a compositing graph's view counts as the view of a function graph with its identifier in another folder.
  - **Scenario.** The compositing graph `shade` was in the editor, and the function graph `fold/shade` was deleted. The result said "Designer's editor showed it, so its view was closed: the editor shows no graph now", while the editor still showed the compositing graph.
  - **Fix.** Tell a compositing graph from a function graph in that lookup.
  - **Resolution: done**.
    - **Test:** `test_a_function_graph_is_never_a_compositing_graph` and live `check_a_function_graph_named_like_the_graph_in_the_editor`, both failing before.
    - **Cause:** `_same_graph` compared the identifier and the package only.
    - **Fix:** it also tells a function graph from any other graph.
    - **Also covered:** its other callers: `find_graph` and `open_graph` refuse, and the fits of a view do nothing, where they took the namesake's view. These rest on the unit test. Two compositing graphs of one name in different folders are as before.
- [x] **HLP-430 · An op without a field it needs fails with the field's bare name** · `mcp_server/designer_helpers/batch.py` (`_check_batch`, `apply_edits`) · measured · found 2026-12-23 by the lead (Opus)
  - **Defect.** `add`, `connect`, `add_input` and `delete_function` read their fields only as they run. The error is Python's `KeyError`, and the ops before it have run and are taken back.
  - **Scenario.** `{"op": "connect", "from": ..., "to": ...}` gave `op 0 (connect) failed: 'input'`. `move`, `delete`, `add_comment` and `add_frame` were refused before anything ran, with what they need.
  - **Fix.** Check the fields each op needs before any op runs, with the message the comments and frames have: `needs "input"; nothing was applied`.
  - **Resolution: done**.
    - **Test:** `test_an_op_without_a_field_it_needs_refuses_the_batch`, `test_the_fields_an_op_needs_are_those_it_reads_with_no_default` and live `check_a_field_an_op_needs_is_asked_for_before_any_runs`, all failing before.
    - **Cause:** only the ops on frames and comments had their fields checked first.
    - **Fix:** `_NEEDS` (`batch.py`) names what each kind of op needs, and `_check_batch` checks it before any op runs.
    - **Also covered:** `bitmap`, `set`, `disconnect` and `expose` had it too. A field given as null is refused the same way.
- [x] **SRV-438 · The description of `changes` doesn't say that a function changed by hand takes a whole expression** · `mcp_server/server_tools/functions.py:81-87`, `mcp_server/GUIDE.md:65-69` · confirmed · follows SRV-427, generation 2 · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** The pieces are said to be looked for in the text describe_graph shows. For a function changed by hand, describe_graph shows a text written from its nodes, and `changes` is refused all the same.
  - **Scenario.** An agent reads such a function, sees a text, sends `changes` to it and is refused. The refusal says to give the whole expression, so it costs one call.
  - **Fix.** Name the text that `changes` works on, the one the tools kept, in the description, and say it in a few words in GUIDE.md.
  - **Resolution: done**.
    - **Test:** none can fail on this sentence. The docs tests pass.
    - **Cause:** the description named the text describe_graph shows, which it also writes from the nodes.
    - **Fix:** the description names the text `changes` works on, and says that after a change by hand the whole expression is needed. GUIDE.md says `changes` is refused then.
    - **Also covered:** nothing else.
  - Questioned by SRV-444 (2026-12-24)
- [x] **SRV-439 · Another output node reads as links moved, or as no change** · `mcp_server/function_diff.py:154, 177-191` · confirmed · follows SRV-428, generation 2 · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** The output is recorded by its label alone, `'output: ' + labels[output]`. Another node with the same label as the output gives the same line.
  - **Scenario.** A function holds two `add` nodes with different inputs, and a person makes the other one the output. `diff_graph` says the same nodes are connected otherwise. With other nodes changed too, it lists those and doesn't tell of the output.
  - **Fix.** Record the output with what feeds it: `'output: ' + lines[output]`.
  - **Resolution: done**.
    - **Test:** `test_another_output_node_of_the_same_kind_is_told` and a changed expectation of `test_another_output_node_is_told`, both failing before.
    - **Cause:** the output was recorded by its label alone.
    - **Fix:** it is recorded with what feeds it.
    - **Also covered:** a change of the output node's own line now shows its `output:` line too: one unit and two live expectations follow it.
  - Note (2026-12-24): the output node's own line is marked `output: ` now, in place of a line beside it, so a change of that line shows as two lines, not four.
- [x] **HLP-431 · set_function refuses a function graph that has a namesake of another kind** · `mcp_server/designer_helpers/functions.py:417-428` · measured · follows HLP-426, generation 2 · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** `_resource_target` refuses a name that another kind of resource has, even when the function graph exists already and no identifier is to be given.
  - **Scenario.** A package held the graph `shade` and the function graph `fold/shade`, called by a Pixel Processor. `delete_function` refused and advised `set_function(function='shade')`, which was refused too: `the package holds a graph named 'shade' already`.
  - **Fix.** Refuse only when the function graph would be made. There Designer does give another identifier, `shade_1` (measured, for a graph and a folder of that name at the root).
  - **Resolution: done**.
    - **Test:** `test_a_function_graph_there_already_is_read_whatever_else_has_its_name`, `test_a_name_only_a_resource_in_a_folder_has_is_free` and live `check_a_function_graph_named_like_the_graph_in_the_editor`, all failing before.
    - **Cause:** the check ran even when no function graph would be made.
    - **Fix:** it runs only when one would be, and only against the package's root, where Designer gives another identifier.
    - **Also covered:** the call that `delete_function`'s refusal names succeeds.
- [x] **TST-1451 · No test holds the kind of function given to the reading of a kept text** · `mcp_server/server_tools/functions.py:646` · confirmed · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** With `None` in place of `kind` in `_shown_held(held, types, functions, kind)`, every test still passes.
  - **Scenario.** A kept text that reads `$physicalsize.x`, a variable of some kinds of function only, would then be taken as one that doesn't compile, and a change made by hand would be lost instead of refused.
  - **Fix.** A unit case: a function changed by hand whose kept text reads such a variable, refused as changed by hand.
  - **Resolution: done**.
    - **Test:** a case in `tests/unit/test_function_changes.py`, failing with `None` in place of `kind`.
    - **Cause:** no kept text in the tests read a variable that only some kinds of function have.
    - **Fix:** the case, a test only.
    - **Also covered:** nothing else.
- [x] **HLP-432 · delete_function's advice for a graph's own parameter can itself be refused** · `mcp_server/designer_helpers/functions.py:671-676` · measured · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** The refusal says that a value set on the parameter, with the `set` op on `"graph"`, replaces its function. For the size of a graph that follows its parent, `set` is refused. The refusal names `outputsize`, where `set` takes `$outputsize`, and doesn't say to pass `graph=` for a caller that isn't the graph of the call.
  - **Scenario.** Such a graph's own size calls `size`. `set` answered `the graph's size follows its parent (overridable); use set_graph_size`. `set_graph_size(overridable=True)` left the function, and only `overridable=False` took it away. On `$randomseed` and `$format` the advice worked.
  - **Fix.** Name the graph and the id `set` takes, and `set_graph_size(overridable=False)` for such a size, in few words.
  - **Resolution: done**.
    - **Test:** `test_a_function_on_a_graphs_own_parameter_is_a_caller_read_from_the_file` and live `check_a_function_on_a_graphs_own_parameter_is_a_caller`, now also for a size that follows its parent, both failing before.
    - **Cause:** the refusal gave the file's name of the parameter, and one advice for every case.
    - **Fix:** a caller is named `<graph>.$outputsize`, and the advice names `set_graph_size(overridable=False)` for a size that follows its parent.
    - **Also covered:** the live check follows the advice in both cases, saves, and the function graph is deleted.
  - Questioned by HLP-436 (2026-12-24)
  - Questioned by HLP-437 (2026-12-24)
- [x] **SRV-441 · set_function doesn't name a caller on a graph's own parameter** · `mcp_server/server_tools/functions.py:554-572, 629-632` · confirmed · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** Its docstring says it names what calls a function graph whose inputs or output changed. `_callers` doesn't see a function on a graph's own parameter, which `delete_function` now reads from the file.
  - **Scenario.** A graph's own size calls `size(k)`. `delete_function` refuses and advises `set_function(function='size')`. With other inputs there, the call reads 0 for the one it lost, and the result doesn't name it.
  - **Fix.** Name it in a line of its own, as `set_function` can't give that parameter its function again.
  - **Resolution: done**.
    - **Test:** `test_a_call_from_a_graphs_own_parameter_is_named_to_look_at_in_designer` and the live check of HLP-432, both failing before.
    - **Cause:** the read for `set_function` left these callers out.
    - **Fix:** it gives them too, and a line of its own says to look at them in Designer, as no tool can give them their function again.
    - **Also covered:** the docstring is true now, so it stays.
- [x] **HLP-433 · The refusal of a name two graphs of one package have names the package twice** · `mcp_server/designer_helpers/core.py:225-228` · measured · follows SRV-440, generation 2 · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** With neither graph in the editor, the refusal lists packages, not addresses, and says to close the others.
  - **Scenario.** `wall` and `v2/wall` are in one package: `2 open graphs are named 'wall' (packages: <path>, <path>); open the one you mean in Designer or close the others.` Which graph to open isn't said, and closing the package closes both.
  - **Fix.** Give each graph's address beside its package, and say to close the others only when the packages differ.
  - **Resolution: done**.
    - **Test:** a case in `tests/unit/test_same_graph.py` and live `check_two_graphs_of_one_name`, both failing before.
    - **Cause:** the refusal listed packages, not graphs.
    - **Fix:** each graph's address stands beside its package, and closing the others is advised only when each is in a package of its own.
    - **Also covered:** nothing else.
- [x] **HLP-434 · A docstring gives the old rule for the graph in the editor** · `mcp_server/designer_helpers/editor.py:199-200` · confirmed · follows SRV-440, generation 2 · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** It says `same identifier and package`. `_same_graph` compares the address now.
  - **Scenario.** A reader of that function takes a namesake in another folder for the same graph.
  - **Fix.** Correct the words.
  - **Resolution: done**.
    - **Test:** none can fail on a docstring. The docs tests pass.
    - **Cause:** the rule changed with SRV-440, and this docstring repeated it.
    - **Fix:** it points to `_same_graph`.
    - **Also covered:** nothing else.
- [x] **SRV-442 · render_sbs doesn't say how to name a graph in a folder** · `mcp_server/server_tools/output.py:121` · measured · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** `graph` is described as the `Graph identifier inside the package`. For a graph in a folder it takes the path, `mats/wall`.
  - **Scenario.** The only graph of a package was `wall`, in `mats`. `graph='wall'` failed with sbsrender's `Cannot find graph "pkg://wall" in input file`, and `graph='mats/wall'` rendered it.
  - **Fix.** Say so in the description.
  - **Resolution: done**.
    - **Test:** none can fail on this sentence. The same live check renders `mats/<graph>` by its path.
    - **Cause:** the description spoke of an identifier only.
    - **Fix:** it says that a graph in a folder takes its path, such as `mats/wall`.
    - **Also covered:** nothing else.
- [x] **SRV-443 · render_sbs with no graph named fails when one of several is in a folder** · `mcp_server/server_tools/output.py:157` · measured · found 2026-12-24 by the runner (Sonnet)
  - **Defect.** With several graphs, each file is named `{inputGraphUrl}_{outputNodeName}`, and the URL of a graph in a folder holds a `/`.
  - **Scenario.** A package held `wall` and `mats/wall`. The render failed with `Result cannot be saved to "<folder>/mats/wall_out.png"`, and no file was written, the root graph's included.
  - **Fix.** Name or place the files so that each graph's are written and listed.
  - **Resolution: done**.
    - **Test:** live `check_a_graph_in_a_folder_is_rendered`, failing before with the same error.
    - **Cause:** `{inputGraphUrl}` holds the folder, and sbsrender makes no folder.
    - **Fix:** with several graphs, the folders are made beforehand, and their files are listed: `wall_out.png` and `mats/wall_out.png`. Names at the root are as before.
    - **Also covered:** `_render_sbsar` is the only user of that naming.
- [x] **HLP-436 · A graph input's reader is still named graph.outputsize** · `mcp_server/designer_helpers/graph_inputs.py:537, 622, 687-697` · confirmed · follows HLP-432, generation 2 · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** `list_graph_inputs` and `remove_graph_input` name a graph's own parameter as the file does, without the `$` every tool takes. `remove_graph_input` says to edit that function by hand, where `delete_function` says how to replace it.
  - **Scenario.** A graph's own size reads the input `size`. `remove_graph_input` refuses, naming `graph.outputsize`. A `set` of `outputsize` is then refused, as there is no such parameter.
  - **Fix.** Name it `graph.$outputsize`, and give `delete_function`'s advice there.
  - **Resolution: done**.
    - **Test:** the names and the refusal in `tests/unit/test_same_graph.py` and live `inputs`, failing before.
    - **Cause:** the reader was named as the file names it.
    - **Fix:** both tools say `graph.$outputsize`, the comparison of the size matches it, and the refusal shares its advice with `delete_function` and the sweep.
    - **Also covered:** nothing else.
- [x] **HLP-437 · delete_function's advice leaves a graph that followed its parent at a fixed size** · `mcp_server/designer_helpers/functions.py:676-680` · measured · follows HLP-432, generation 2 · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** For the size of such a graph, it advises `set_graph_size(overridable=False)` and stops there.
  - **Scenario.** The advice followed, the graph is fixed at 32 px. A second call with `overridable=True` made it follow its parent again, and after a save the function was gone.
  - **Fix.** With HLP-435's, `set_graph_size` replaces the function either way: the advice names it without `overridable=False`.
  - **Resolution: done**.
    - **Test:** the live check of HLP-435 follows the advice on a graph that follows its parent, saves, and the function is gone. Failing before.
    - **Cause:** `overridable=True` left the function, so the advice had to name `overridable=False`.
    - **Fix:** the advice names `set_graph_size`, which replaces the function either way.
    - **Also covered:** nothing else.
- [x] **SRV-444 · set_fx_map says that changes go in the text listed** · `mcp_server/server_tools/fx_maps.py:97`, `mcp_server/fx_map_list.py:35-36` · confirmed · follows SRV-438, generation 3 · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** `changes` works on the text the tools kept. describe_graph also lists a text for a function changed by hand, where `changes` is refused.
  - **Scenario.** An agent sends `changes` to such a text and is refused, with a refusal that says what to give.
  - **Fix.** Take the words out. set_function's description, which this one names, says it right. No new check.
  - **Resolution: done**.
    - **Test:** none can fail on these words.
    - **Cause:** they named the text listed.
    - **Fix:** the words are out of both places.
    - **Also covered:** nothing else.
- [x] **TST-1452 · GUIDE.md says that every tool takes the graph in the editor, of two with one name** · `mcp_server/GUIDE.md:109-111` · confirmed · follows SRV-440, generation 2 · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** `diff_graph` and `set_link_display` refuse a name that two graphs of one package share, even with one of them in the editor.
  - **Scenario.** An agent opens the one it means, as the sentence suggests, and is refused all the same.
  - **Fix.** A few words for the two tools. The guide's core is full, so take as many out.
  - **Resolution: done**.
    - **Test:** none can fail on the sentence. The tests of the core's size pass.
    - **Cause:** the sentence spoke of every tool.
    - **Fix:** it says that `diff_graph` and `set_link_display` refuse when one package holds both graphs.
    - **Also covered:** nothing else.
- [x] **HLP-440 · Once a function is replaced and the package not saved, the lines speak as if it were still there** · `mcp_server/designer_helpers/graph_inputs.py:511-512`, `mcp_server/designer_helpers/edits.py:367-371` · confirmed · follows HLP-435, generation 2 · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** The lines are chosen from the saved file alone.
  - **Scenario.** A `set` replaces the function. The same `set` again, before a save, prints `this value, the one shown, doesn't replace the function it has in the package's file`, which reads as if the function survived. `set_graph_size` twice says twice that it replaced it.
  - **Fix.** The words only: the file, as last saved, has a function there, which this value replaces, or leaves, if it is still there.
  - **Resolution: done**.
    - **Test:** the live checks of HLP-435, on the new words, failing before.
    - **Cause:** the lines spoke of the saved file as of the graph.
    - **Fix:** they say `the function last saved there, if it is still there`.
    - **Also covered:** `set_graph_size`, which prints the same line.
- [x] **HLP-441 · set_function deletes a comment in an empty function without a word** · `mcp_server/designer_helpers/graph_inputs.py:291-294`, `mcp_server/designer_helpers/functions.py:556` · measured · follows HLP-438, generation 2 · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** A function graph with no nodes counts as none, so `_new_function_graph` gets the one that is there, deletes it and makes another. GUIDE.md says that a comment made by hand stays.
  - **Scenario.** A Pixel Processor's empty function held the comment `my own note`. After `set_function` the comment was gone, and the result didn't say so. A blend's `opacitymult` lost it too. One Undo brought it back.
  - **Fix.** A processor's own function is not deleted, as its calls are saved right without that. GUIDE.md's sentence gets the exception for another parameter. The comment at `functions.py:556` is out of date.
  - **Resolution: done**.
    - **Test:** live `check_a_processors_empty_function_keeps_its_comment` and a `perpixel` case in `tests/unit/test_set_function.py`, failing before.
    - **Cause:** every function graph was deleted and made again, one there already included.
    - **Fix:** a processor's own function is not, and the call it gets is still right once saved and reopened. GUIDE.md gives the exception for another parameter.
    - **Also covered:** GUIDE.md's table, for `expose` on an empty function, and the comment in `functions.py`.
  - Questioned by TST-1454 (2026-12-24)
- [x] **SRV-445 · sweep_param's description doesn't say which function it can't see** · `mcp_server/server_tools/sweep.py:131-136` · confirmed · follows HLP-435, generation 2 · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** It says that the parameter ends where it started. A function made on a graph's own parameter since the last save isn't seen, so it is replaced.
  - **Scenario.** A person gives a graph's own `$randomseed` a function and doesn't save. A sweep replaces it and says `restored graph.$randomseed to 0`.
  - **Fix.** One sentence, in as few words as it takes.
  - **Resolution: done**.
    - **Test:** none can fail on this sentence.
    - **Cause:** the description spoke of every case.
    - **Fix:** it says that a function put there since the last save is replaced, unseen.
    - **Also covered:** nothing else.
- [x] **TST-1453 · GUIDE.md reads as if the tools always keep a call** · `mcp_server/GUIDE.md:767-773` · confirmed · follows HLP-438, generation 2 · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** The tools make a function again only where there is none. One made by hand on a value set before is kept, and a call given to it is lost once the file is reopened.
  - **Scenario.** A person sets a blend's opacity to 0.2 and gives it a function. `set_function` replaces it with `half()`. All is right until the file is opened again.
  - **Fix.** Say so there, with what mends it: the function given again once the file is reopened.
  - **Resolution: done**.
    - **Test:** none can fail on the sentence.
    - **Cause:** the guide spoke only of a parameter without a function.
    - **Fix:** it covers a function made by hand, an Undo or a rollback, `save_package`'s line, and what mends a file.
    - **Also covered:** nothing else.
- [x] **HLP-442 · save_package's advice doesn't bring back a call lost before the file was opened** · `mcp_server/designer_helpers/save_export.py:103-111` · measured · follows HLP-439, generation 3 · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** The line gives one cause and one advice for every call it names. The advice, a node calling one of these function graphs, keeps only a call made since the file was opened. For another package's function graph the cause is wrong too, and `set_function` can't call it.
  - **Scenario.** A file with two lost calls was opened. With the advice followed and the package saved, both still computed 1.0, and the line came back at each save. `set_function` on a caller mended it.
  - **Fix.** Fewer words: name the calls, and say to give each its function again once the file is opened again. The way to keep one before that stays in GUIDE.md.
  - **Resolution: done**.
    - **Test:** `test_a_save_says_which_calls_are_lost_and_what_gives_them_back` and live `check_save_package_names_a_call_the_file_loses`, both failing on the old words.
    - **Cause:** one cause and one advice, true only for a call made since the file was opened, stood for every call.
    - **Fix:** the line names the calls, and says to give each caller its function again once the file is opened again. `save_package` points to the guide's section on how to keep one before that, which the live check follows.
    - **Also covered:** a function graph's own lost call: `set_function` gave it back (a probe).
  - Questioned by SRV-447 (2026-12-24)
- [x] **SRV-446 · set_link_display's advice doesn't fit every call it names** · `mcp_server/server_tools/layout.py:133-141` · confirmed · follows HLP-439, generation 3 · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** It says only that `set_function` mends a node's. A function in an FX-Map takes `set_fx_map`, and a graph's own parameter takes a function only in Designer.
  - **Scenario.** The line names `wall/13.opacity calls half`, in an FX-Map. `set_function` on node 13 is refused, as it has no such parameter.
  - **Fix.** The same line as `save_package`, written once.
  - **Resolution: done**.
    - **Test:** `test_the_save_of_set_link_display_gives_the_same_line` and `test_set_link_display_says_which_calls_its_reload_lost`, both failing before.
    - **Cause:** the tool had a text of its own.
    - **Fix:** it prints the line that `save_package` prints, written once.
    - **Also covered:** the tool itself in Designer, after a rollback (a probe).
- [x] **TST-1454 · GUIDE.md says that expose makes an empty function again** · `mcp_server/GUIDE.md:420` · confirmed · follows HLP-441, generation 3 · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** `expose` reuses one, as the table said before HLP-441's fix, and as a live check shows.
  - **Scenario.** An agent takes a comment in such a function for lost.
  - **Fix.** The old words back.
  - **Resolution: done**.
    - **Test:** the live check of an empty function graph that `expose` reuses, there before.
    - **Cause:** HLP-441's fix changed the table for `expose` too.
    - **Fix:** `(reuses it)` is back.
    - **Also covered:** nothing else.
- [x] **SRV-447 · Once a file is opened with a lost call, no tool shows the text that mends it** · `mcp_server/function_shown.py:144-163`, `mcp_server/function_changes.py:49-55` · measured · follows HLP-442, generation 4 · found 2026-12-24 by two reviewers (Opus)
  - **Defect.** The line on lost calls says to give each caller its expression again. The text is still kept in the function, but it no longer compiles to the nodes, as the instance points at nothing. So `describe_graph` doesn't show it, and `changes` is refused for changes made by hand, which nobody made.
  - **Scenario.** A function of three lines called `half`, and its call was lost. Opened again, `describe_graph` answered `The text it was built from is kept in it, but no longer compiles to these nodes, so it isn't shown`, and `set_function` with `changes` answered `Building it from that text would lose any change made to them by hand. Read it with describe_graph, and give its whole expression.` The whole expression, read by code from the comment, mended it.
  - **Fix.** Show the text there, as one that the compiler refuses is shown, with the reason: a call in it points at no function graph.
  - **Resolution: done**.
    - **Test:** live `check_the_text_of_a_lost_call_makes_it_again`, on a blend and an FX-Map's quadrant, each right once saved and opened again; 3 of 29 checks failed before. Unit rows in `test_function_shown.py`, `test_function_changes.py` and `test_fx_map_list.py`.
    - **Cause:** `shown` gave the kept text only when it compiled to the nodes there, or was refused.
    - **Fix:** it gives the text too when a call in the nodes points at nothing, and says so, and that a change made by hand since can't be told. `changes` works on that text.
    - **Also covered:** an FX-Map: its list keeps `{"kept": true}`, and the line before it gives the text to put there. The descriptions of the three tools and GUIDE.md.
- [x] **HLP-443 · The line on lost calls names a function in an FX-Map as the FX-Map node's own** · `mcp_server/designer_helpers/save_export.py:60, 84` · measured · follows HLP-439, generation 3 · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** The inner node is left out of the name, and its `randomseed` gets a `$`.
  - **Scenario.** An iterate's `randomseed` called `seed`. The line named `<graph>/1590148851.$randomseed`, which is another parameter, of the FX-Map node. `set_fx_map` lists it as `1590148864.randomseed`.
  - **Fix.** Name the inner node as `set_fx_map`'s list does, with no `$`.
  - **Resolution: done**.
    - **Test:** rows in `tests/unit/test_lost_calls.py` for an inner opacity and an inner seed, and a live check of the inner node's id, all failing before.
    - **Cause:** the name was made of the parameter and the node of the graph only.
    - **Fix:** the inner node is named, as `describe_graph` lists it, and its `randomseed` has no `$`.
    - **Also covered:** a graph or a function graph named like a `$` parameter got a `$` too.
- [x] **TST-1455 · A list of texts is typed as a list of objects** · `tests/test_all_tools/functions/changed_texts.py:127` · confirmed · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** `list[object]`, where the two functions that fill it give known types.
  - **Scenario.** mypy checks nothing of what is compared with these texts.
  - **Fix.** The types they give.
  - **Resolution: done**.
    - **Test:** mypy passes; a type has no failing test.
    - **Cause:** the narrower type wasn't looked for.
    - **Fix:** the list has the types its two functions give.
    - **Also covered:** the count in `saved_calls.py`'s docstring is gone.
- [x] **SRV-448 · The summary's description says a function that it now reports isn't read** · `mcp_server/server_tools/discovery.py:127-128`, `mcp_server/designer_helpers/describe_summary.py:12-15` · confirmed · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** `may still be used by a function on the graph's own parameter, which isn't read`. The summary now says that such a function is there. Only the function graphs it calls aren't looked at.
  - **Scenario.** A graph's own size calls `size`. The summary prints `a function computes it, as last saved`, then lists `size` as called by no node's function.
  - **Fix.** Say that its calls aren't looked at, in both places.
  - **Resolution: done**.
    - **Test:** none can fail on these words.
    - **Cause:** the summary began to report such a function, and the two older sentences stayed.
    - **Fix:** the description says that its calls aren't looked at, and the docstring that the summary tells there is one, not what it calls.
    - **Also covered:** nothing else says it.
- [x] **SRV-449 · "Designer holds one value for the two" was measured with int inputs only** · `mcp_server/server_tools/snapshots.py:323-325` · confirmed · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** The probe made each input as an int, `tiling` too, whose `$` parameter is a float.
  - **Scenario.** If Designer kept two values for a float `tiling`, `diff_graph` would name the wrong parameter.
  - **Fix.** Measure it with a float `tiling`, and say what was measured. No code for a case no library graph has.
  - **Resolution: done**.
    - **Test:** a probe (`temp/item154/.probes/p_float_tiling.py`): on an instance whose graph has a float `tiling`, a float `randomseed` and a float2 `pixelratio`, each reads as the `$` parameter's value, after a save and a reload too. The file has one element for each name.
    - **Cause:** only int inputs had been measured.
    - **Fix:** the docstring says what was measured. No code: Designer keeps one value, so `diff_graph`'s name was right.
    - **Also covered:** `$tiling` is an enum, not a float as the entry says. A float set on such an input is refused (`InvalidType`).
- [x] **SRV-450 · The docstring says that nothing deletes the kept crash reports, and macOS does** · `mcp_server/server_tools/lifecycle.py:90-91` · measured · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** `Nothing deletes the copies but what removes the port's folder in /tmp.`
  - **Scenario.** macOS runs `/usr/libexec/tmp_cleaner` each day at midnight. It deletes the files in `/tmp` not read, written or changed for more than 3 days (read from the script on macOS 27.3).
  - **Fix.** Say so.
  - **Resolution: done**.
    - **Test:** none can fail on these words.
    - **Cause:** the sentence counted this project's own clean-ups only.
    - **Fix:** the docstring says that macOS deletes files in `/tmp` left untouched for more than 3 days, and so does README.md.
    - **Also covered:** no other place promises that the copies stay.
- [x] **TST-1456 · A scratch run drops the only line that names a kept crash report** · `tests/test_all_tools/alone.py:157-158` · confirmed · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** `_own_designer` returns None once the launch's answer holds `Designer started in`, and drops the rest of it.
  - **Scenario.** The Designer a scratch run left open crashes. The next `alone.run` on its port starts another, which keeps the report and names it. Nobody sees the line, and no later launch says it again.
  - **Fix.** Print what comes before `Designer started in`.
  - **Resolution: done**.
    - **Test:** `test_what_a_launch_says_before_its_designer_started_is_printed`, failing before.
    - **Cause:** `_own_designer` looked for `Designer started in` only.
    - **Fix:** each line before it is printed as `alone: <line>`.
    - **Also covered:** an ended Designer and what became of the preferences are told there too. Not seen in a live scratch run.
- [x] **TST-1457 · Two unit-test fakes make the tests open and close the process's stdout** · `tests/unit/test_keys.py:224-252`, `tests/unit/test_function_reads.py:147-153` · measured · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** `describe_graph` now opens the package's file, whose path is a `MagicMock` there. `open` takes it as the file descriptor 1, and the `with` closes it.
  - **Scenario.** In plain Python, `open(MagicMock(), 'wb')` had `fileno()` 1, and the next `print` failed with `[Errno 9] Bad file descriptor`. pytest's capture hides it, and `pytest -s` doesn't.
  - **Fix.** The fakes' package has an empty path, as one never saved.
  - **Resolution: done**.
    - **Test:** `os.fstat(1)` after `describe_graph` in both files' helpers; 5 tests failed with `[Errno 9] Bad file descriptor` before.
    - **Cause:** the fakes left the package's path a `MagicMock`.
    - **Fix:** the path is empty, as for a package never saved. Both files pass with `pytest -s`.
    - **Also covered:** a scratch plugin found no other mock given to `open` in 2,977 tests.
- [x] **TST-1458 · GUIDE.md says a crash dump stays in `pending` until uploaded** · `mcp_server/GUIDE.md:119` · confirmed · found 2026-12-24 by a reviewer (Opus)
  - **Defect.** The words were `while its upload waits` before they were shortened.
  - **Scenario.** An agent's Designer uploads nothing, so by these words its dumps would all be in `pending`. They were in `completed`.
  - **Fix.** `pending` while uploading, or as short.
  - **Resolution: done**.
    - **Test:** none can fail on these words.
    - **Cause:** they were shortened to fit the core's budget.
    - **Fix:** `pending` while uploading.
    - **Also covered:** README.md and `read_crash_dump.py` were right.
- [x] **TST-1459 · The unit test of a pasted address can fail at random on Windows** · `tests/unit/test_output.py:124-126` · confirmed · found 2026-12-24 by a reviewer (Sonnet)
  - **Defect.** Its two renders write the same picture into one folder. `_render_sbsar` counts a file as written only when its time or size changed.
  - **Scenario.** File times on Windows may advance only with the clock's tick, about 15 ms. A second write within one tick changes nothing, and the call raises `sbsrender produced no files`.
  - **Fix.** A folder for each render.
  - **Resolution: done**.
    - **Test:** with a scratch `os.utime(<png>, ns=(0, 0))` after each save, the test failed for its three prefixes with `sbsrender produced no files`, and passed with the fix.
    - **Cause:** `_render_with` rendered every call into one folder.
    - **Fix:** it gives each render a folder of its own.
    - **Also covered:** the test's third render, from the `.sbsar`, and any later test that renders twice.
