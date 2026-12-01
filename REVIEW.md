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

**Last used:** PLG-45, SRV-299, HLP-364, INS-51, TST-1161, AGT-138.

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
| Low-medium | 0 | 3 |
| Low | 0 | 29 |
| **Total** | **0** | **32** |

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
| 2026-12-01, step 1 (the measurements) | Opus (developer) | 1 | 0 | 0 | 378,428 | 18 min |
| 2026-12-01, step 2 (function_text) | Opus (developer) | 1 | 0 | 0 | 375,067 | 30 min |
| 2026-12-01, first review (steps 1 and 2) | Sonnet | 2 | 8 [2 Low-medium, 6 Low] | 8 [2 Low-medium, 6 Low] | 381,031 | 14 min |
| 2026-12-01, the first review's fixes | Opus (developer) | 1 | 0 | 0 | 165,237 | 15 min |
| 2026-12-01, second review (the first review's fixes) | Sonnet | 1 | 1 [1 Low] | 1 [1 Low] | 198,060 | 9 min |
| 2026-12-01, step 3 (describe_graph shows the text), TST-1142 | Opus (developer) | 1 | 0 | 0 | 457,896 | 29 min |
| 2026-12-01, third review (step 3) | Sonnet | 3 | 7 [7 Low] | 7 [7 Low] | 618,711 | 12 min |
| 2026-12-01, the third review's fixes | Opus (developer) | 1 | 0 | 0 | 90,920 | 17 min |
| 2026-12-01, fourth review (the entire branch) | Opus | 3 | 5 [5 Low] | 5 [5 Low] | 646,469 | 14 min |
| 2026-12-01, the fourth review's fixes | Opus (developer) | 1 | 0 | 0 | 15,481 | 2 min |
| 2026-12-01, step 4 (list_nodes) | Opus (developer) | 1 | 0 | 0 | 264,156 | 12 min |
| 2026-12-01, step 5 (set_up) | Opus (developer) | 1 | 0 | 0 | 345,342 | 19 min |
| 2026-12-01, step 5, the raising check named | Opus (developer) | 1 | 0 | 0 | 26,619 | 4 min |
| 2026-12-01, fifth review (steps 4 and 5) | Sonnet | 2 | 3 [1 Low-medium, 2 Low] | 3 [1 Low-medium, 2 Low] | 311,255 | 10 min |
| 2026-12-01, the fifth review's fixes | Opus (developer) | 1 | 0 | 0 | 74,899 | 12 min |
| 2026-12-01, sixth review (the fifth review's fixes) | Sonnet | 1 | 1 [1 Low] | 1 [1 Low] | 204,718 | 7 min |
| 2026-12-01, the sixth review's fix | Opus (developer) | 1 | 0 | 0 | 16,472 | 3 min |
| 2026-12-01, seventh review (the entire branch, second Opus round) | Opus | 3 | 4 [4 Low] | 4 [4 Low] | 745,033 | 13 min |
| 2026-12-01, the seventh review's fixes | Opus (developer) | 1 | 0 | 0 | 77,135 | 13 min |
| 2026-12-01, step 6 (the inherited parameter's line) | Opus (developer) | 1 | 0 | 0 | 318,542 | 22 min |
| 2026-12-01, step 7 (refused, step 5 rewritten) | Opus (developer) | 1 | 0 | 0 | 286,446 | 19 min |
| 2026-12-01, the AGENTS.md paragraph | Opus (developer) | 1 | 0 | 0 | 5,435 | 1 min |
| 2026-12-01, eighth review (steps 6 and 7) | Sonnet | 2 | 1 [1 Low] | 1 [1 Low] | 376,852 | 9 min |
| 2026-12-01, the eighth review's fix | Opus (developer) | 1 | 0 | 0 | 1,227 | 1 min |
| 2026-12-01, ninth review (the entire branch, third Opus round) | Opus | 3 | 2 [2 Low] | 2 [2 Low] | 699,590 | 11 min |
| 2026-12-01, the ninth review's fixes | Opus (developer) | 1 | 0 | 0 | 61,461 | 6 min |
| **Total** | | **37** | **32 [3 Low-medium, 29 Low]** | **32 [3 Low-medium, 29 Low]** | **7,142,482** | **322 min** |

## Review log

### 2026-12-01: branch `function-text`, steps 1 and 2 of its plan (ROADMAP item 117)

- **Scope:** `git diff de98da2 4a40e53 -- . ':(exclude)PLAN.md'`.
- **How:**
  - Two Sonnet reviewers read the diff. One had the reverse writer, the compiler and their unit tests; the other had
    step 1's live check and GUIDE.md. No tests were run.
  - The lead settled each suspicion by reading the lines it quotes. SRV-296's probe is part of its fix.
  - Not worth a fix (AGENTS.md, Keep it simple):
    - **Negative zero.** `-0.0` is written `-0`, which compiles to +0.0, and `same_function` can't tell them apart.
      It needs a deliberate -0.0 in a function.
    - **The inf refusal's wording.** It says "which no number of the grammar writes", though `1e999` would parse to
      inf. It is trivial.
    - **`defining` among the taken names.** The compiler doesn't need it there, but it is harmless and a test pins it.
    - **`READ_BACK` reads more than the check uses.**
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** SRV-295 to SRV-298 and TST-1138 to TST-1141: 2 Low-medium and 6 Low.
- **Unspecified, asked of the user:** a function built by hand often has two get nodes reading one name, or a node
  that feeds nothing. Either sends it to the node listing. Should the text merge the get nodes and drop such nodes?
- **For step 3:**
  - The compile check needs `images`, which `function_text` doesn't take.
  - An `ExpressionError` from it counts as a mismatch, not a crash.
- **Checked and found fine:**
  - No text the writer gives compiles to other nodes for a function the compiler could have built, except negative
    zero. That covers precedence, unary minus, int against float, `mul` against `mulscalar`, vector joins,
    swizzles, samplers, calls, bindings and `atan2`.
  - `same_function` is a sound one-to-one comparison.
  - Lifting `CONSTRUCTS`, `CALLS` and `SAMPLED` weakened no compiler test.
  - Every pin of step 1's check would fail on another read, and the check cleans up.
  - `_fault` behaves as before for `definitions_in`.

### 2026-12-01: branch `function-text`, the first review's fixes

- **Scope:** `git diff fff9b16 9e94eb7 -- . ':(exclude)PLAN.md'`.
- **How:** one Sonnet reviewer read the diff, and the lead settled its suspicion by reading. No tests were run.
- **Not verified:** none.
- **Resolutions assessed:** SRV-295 to SRV-298 and TST-1138 to TST-1141 hold. TST-1140's URL sentence is questioned
  by TST-1142.
- **Findings:** TST-1142: 1 Low. Steps 1 and 2's reviews are done, and its fix goes to step 3's developer first.
- **Not worth a fix:**
  - a tie in length keeps `%g`'s form, so 10000 is written `1e+04`, as SRV-297's Fix said;
  - `-0.0` is now written `0`, not `-0`, which compiles the same; the first log entry's line about it stands.
- **Checked and found fine:**
  - all six constant reads go through `_kept`;
  - the integer form of whole numbers, negative and large ones included;
  - the `#` refusal against the compiler's own rule;
  - the `pow2` cells, which every other reading would fail;
  - `nodes_differ`, which keeps what the check compares.

### 2026-12-01: branch `function-text`, step 3 of its plan

- **Scope:** `git diff 67d44ea 4731edd -- . ':(exclude)PLAN.md'`.
- **How:**
  - Three Sonnet reviewers read the diff, split by area:
    - `function_shown.py`, `function_text.py` and their tests;
    - the helper, the server's branch and their tests;
    - the live checks and the docs.
  - No tests were run. The lead settled each suspicion by reading the lines it quotes.
- **Not verified:** none.
- **Resolutions assessed:** TST-1142 holds.
- **Findings:** HLP-362 and TST-1143 to TST-1148: 7 Low. Two pairs of reviewers found TST-1143 and TST-1144, and each
  pair's findings were merged.
- **Not worth a fix:**
  - **`normalized` relies on the grammar having no form for `set`, `sequence`, `while` and `isdefined`.** Its docstring
    says merging "changes nothing the function computes", which holds only because the writer refuses those
    definitions. It misleads no one today.
  - **A function nested about 200 deep** can raise `RecursionError` from `compile_expression`.
  - **ROADMAP row 117's Done text** lacks a period before "Done".
- **The lead's own decision, recorded in PLAN.md:** `shown` doesn't apply `set_function`'s refusals of a target. A
  hand-made function that set_function would refuse, such as a Pixel Processor's giving a float3, can be shown as text.
  Setting it back is then refused with set_function's reason. Two reviewers raised it as Unspecified.
- **Checked and found fine:**
  - `normalized` merges only get nodes reading one value, and drops nothing the output needs. `places` maps back to
    the Designer ids.
  - `shown` compiles with `set_function`'s own arguments, and every fallback reason is true.
  - `_function_read` reads what step 1 measured, and `_called` left `_calls` as it was.
  - `fmt`'s `raw` changed nothing for its other callers.
  - The live round trip reads before and after through raw sd code, so a wrong text fails it.
  - `hand_made.py` builds what its docstring says, and its reason and normalizing lines are pinned exactly.

### 2026-12-01: branch `function-text`, the entire branch against `main` (first Opus round)

- **Scope:** `git diff main...HEAD -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`, at bfd3e47.
- **How:**
  - Three Opus reviewers read the branch, split by area:
    - the writer, the normalizing and the compare;
    - the helpers and the server tools;
    - the live self-test and the docs.
  - No tests were run. The lead settled each suspicion by reading the lines it quotes.
- **Not verified:** none.
- **Resolutions assessed:** all 16 hold. The neighbouring gaps are new findings:
  - TST-1144's is TST-1149;
  - TST-1138's is TST-1150;
  - TST-1143's is TST-1151.
- **Findings:** SRV-299 and TST-1149 to TST-1152: 5 Low.
- **Longest chain still growing:** generation 2 (TST-1149, TST-1150, TST-1151).
- **The reviews look converged:** this Opus round of the entire branch found only a few Low findings.
- **Not worth a fix:**
  - **The helper's `_NodeRead` and `_NodesRead` repeat `_Function` and `_FunctionNode`** with `fmt`'s looser `Shown`
    for `constant`. Reusing them would need a narrowing of `Shown` where a cast is forbidden. The live round trip pins
    the constants read.
  - **`_FunctionRead.function` is typed `Function`** while the JSON holds lists for vectors. `_kept` handles them, so
    the type only claims more than the value holds.
- **Unspecified, for the user:** a "doesn't compile back" reason keeps the compiler's place, such as "column 1:". It
  points into a text `describe_graph` doesn't show, and can name a binding such as `n2`. It is true, but an agent
  can't follow it. Such a reason means the writer has a bug, since every text it writes for a function the compiler
  could build compiles back.
- **Checked and found fine:**
  - `describe_graph` can show no text that `set_function` would build into other nodes or another computation.
    `shown` compiles with `set_function`'s own arguments, and `same_function` is an exact one-to-one comparison.
  - Merging and dropping compute the same.
  - `FUNCTION_READ` gives what the compiler needs in every case `describe_graph` handles.
  - `_called` and `fmt`'s `raw` left the rest as it was.
  - The live round trip and the hand-made cases prove what they claim.
  - The changed checks still cover what the listing's checks did.

### 2026-12-01: branch `function-text`, steps 4 and 5 of its plan

- **Scope:** `git diff 86d39cb b664f20 -- . ':(exclude)PLAN.md'`: step 4 (`describe_graph(list_nodes=True)`,
  86d39cb..6246577) and step 5 (`common.set_up`, 6246577..b664f20).
- **How:** two Sonnet reviewers, one per step. No tests were run. The lead settled each suspicion by reading the lines
  it quotes.
- **Not verified:** none. The reviewer of step 5 asked whether a moved call was refused in a passing run before, which
  would now fail wrongly. The developer's scratch run of the changed checks answers it: 549 passed, 0 failed.
- **Resolutions assessed:** TST-1139 and TST-1145 hold: no converted check can read a function an earlier check left.
  The reviewer marked TST-1153 as following TST-1145. The lead wrote it as a new finding: its defect is in step 5's
  `set_up`, which replaced that resolution's code, not in the resolution.
- **Findings:** TST-1153 (Low-medium), HLP-363 and TST-1154 (Low). Since one is above Low, a Sonnet round on the fixes
  follows.
- **Not worth a fix:**
  - **The listing's `... N more nodes (raise limit or filter node_ids)` line** shows with `list_nodes`, which refuses
    `node_ids`. The refusal names the way out, so the agent corrects itself in one retry, and changing the line takes
    a helper parameter.
  - **A refused set-up's FAIL detail** shows about 84 characters of the refusal, against about 93 before. The
    traceback above it holds the whole text.
  - **The AST guard** sees only a bare `await c('<literal>', ...)` statement, which is every form the self-test uses.
  - **Discarded `apply_edits` set-up results** (`functions/checks.py:996`, `:1127`, `:2123`): outside step 5, and a
    refusal there shows through the next `set_up`.
- **Unspecified, for the user:** no rule or skill tells a check writer to use `common.set_up`. The guard test's message
  points to it at the first run.
- **Checked and found fine:**
  - `list_nodes`' refusals, for every way to reach them, empty strings included; the join keeps the `... N more`
    line, and changes nothing when no text is shown; the live check fails without the change.
  - Every `set_function` call in the self-test is in `set_up`, read, or an expected refusal; none expected to be
    refused was moved. Each `set_up` after a node is added sits in a `try/finally` that deletes it.
  - `_raised_in` names the check that raised. `_selftest_calls` still sees every `c('set_function', {...})`.

### 2026-12-01: branch `function-text`, the fifth review's fixes

- **Scope:** `git diff 7c7f0c8 3a21797 -- . ':(exclude)PLAN.md'`.
- **How:** one Sonnet reviewer. No tests were run. The lead settled the suspicion by reading `stops_alone` and
  `category_of`, which reads a step's `__module__`.
- **Not verified:** none.
- **Resolutions assessed:** TST-1153, HLP-363 and TST-1154 hold. TST-1153's neighbouring gap is TST-1155.
- **Findings:** TST-1155: 1 Low. DECISIONS.md, "Low-value findings about the tests and docs are not raised", doesn't
  cover it: it is a load-bearing line of the test infrastructure that no test holds.
- **Longest chain still growing:** generation 2 (TST-1155).
- **Step 4 and 5's reviews are done** once TST-1155 is fixed: this round found only one Low. The Opus round on the
  entire branch follows.
- **Checked and found fine:**
  - Every function calling `set_up` is a decorated `check_*`, and the guard would fail without the decorators.
  - `stops_alone` records the line `run_category` would, once, in a whole run and under `alone.run` of one check.
  - No state a refused check leaves reaches a later check of its category: the shared nodes are set again by each
    later reader, and nodes added before a set-up are deleted in a `finally`.
  - `inspect.getsource` unwraps, so the tests reading a check's source are unaffected.

### 2026-12-01: branch `function-text`, the entire branch against `main` (second Opus round)

- **Scope:** `git diff main...HEAD -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`, at e30ba39.
- **How:**
  - Three Opus reviewers read the branch, split by area:
    - the writer, the normalizing and the compare;
    - the helpers, the server tools and the docs;
    - the live self-test and its unit tests.
  - No tests were run. The lead settled each suspicion by reading the lines it quotes.
- **Not verified:** none.
- **Resolutions assessed:** all hold. TST-1145's neighbouring gap is TST-1157. A reviewer marked the docstring part
  of HLP-364 as following HLP-363; the lead wrote it as a new finding, since that sentence predates HLP-363's fix.
- **Findings:** HLP-364 and TST-1156 to TST-1158: 4 Low. TST-1158 came as an Unspecified item. The lead settled it as
  a finding: step 5's `_raised_in` took away what the line said.
- **Longest chain still growing:** generation 2 (TST-1157).
- **The reviews look converged:** this Opus round of the entire branch found only a few Low findings.
- **Not worth a fix:**
  - **`describe_graph`'s `limit` has no lower bound** (on `main` too). A negative one drops the last node. No agent
    has reason to pass one.
  - **Vector joins are written nested:** `float4($pos, 0, 1)` reads back as `float4(float3($pos, 0), 1)`. Both
    compile to the same nodes. Flattening would need its own writing rule, against the plan's choice 4, which keeps
    the shortest form for constants only. Listed for the user below, as it is readability.
- **Unspecified, for the user:**
  - **A function on an inherited `$outputsize` or `$format`** is shown as text, with no word that the parameter is
    relative. `set_function` makes the parameter Absolute, as its result line says, so setting the same text back
    changes what the node computes. This is `set_function`'s behaviour on `main` too.
  - **Nested vector joins** (above).
- **Checked and found fine:**
  - `describe_graph` can show no text that `set_function` would build into other nodes: `shown` compiles with
    `set_function`'s own arguments in every case, and `same_function` is a one-to-one match. Every way the compiler
    builds nodes writes back to the same nodes.
  - Every node kind has a form or one of the six refusals; the float writing always finds the shortest text.
  - The function branch, case by case, `list_nodes` and its refusals included; the helper's reads on Python 3.13; the
    docs against the code.
  - Step 1's facts are each pinned by a check that would fail on another reading; the step 3 and 4 checks fail without
    their change; clean-up on failure; the fakes match Designer's shapes.
  - The GUIDE.md scripting part has about 120 characters left; `test_guide_fits_in_one_tool_result` holds it.

### 2026-12-01: branch `function-text`, steps 6 and 7 of its plan, and an AGENTS.md paragraph

- **Scope:** `git diff b759390 0fffb26 -- . ':(exclude)PLAN.md'`: step 6 (the line for a function on a `$` parameter
  that isn't Absolute, 4f77ac4..2bbfa7e), step 7 (`common.refused` in place of `set_up`, `Refused` and `stops_alone`)
  and the AGENTS.md paragraph "Rethink the design when fixes chain" (2bbfa7e..0fffb26).
- **How:** two Sonnet reviewers, one per step. No tests were run. The lead settled each suspicion by reading.
- **Not verified:** none.
- **Resolutions assessed:** TST-1153, TST-1154, TST-1155 and TST-1158 hold with `refused`: a refused set-up stops
  only its check, as the check returns; TST-1154's tests fail with the `try` removed; TST-1155's claims have no
  decorator left to hold.
- **Findings:** TST-1159: 1 Low. Steps 6 and 7's reviews are done once it is fixed.
- **Not worth a fix:**
  - **Step 6's line for a function with nodes but no output node**, which drives nothing: built only by raw sd code,
    and the first line already says "no output node".
  - **A refusal past 150 characters loses its tail.** The fifth review's note leaned on the traceback, which step 7
    removed. The detail now holds up to 150 characters of the reason, against about 84 before, and the reason comes
    first.
  - **Locals named `refused` in four `facts` checks** shadow the function. None calls it there, and mypy would refuse
    a call.
- **Settled by the approved text:** step 6's line says nothing of what a function on another `$` parameter does
  meanwhile, as none was measured ("what the function does meanwhile, as measured").
- **Unspecified, for the user:** no rule or skill tells a check writer to use `common.refused`; the guard test's
  message names it at the first failing run (carried over from the fifth review).
- **Checked and found fine:**
  - Step 6: the line's claims match the cells the facts check pins; which parameters get a line; the helper on Python
    3.13; the live check and the unit test fail without the change and clean up.
  - Step 7: every site sits directly in a `check_*`, so the frame names the check; each `return` leaves where the
    raise did, and every `finally` still runs; the refusal text's prefix is the SDK's and the server's;
    `_selftest_calls` sees every call; the guard catches a bare `refused(...)` too.

---

### 2026-12-01: branch `function-text`, the entire branch against `main` (third Opus round)

- **Scope:** `git diff main...HEAD -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`, at 9d6ef71, each reviewer first on
  what changed since the second Opus round (`git diff e30ba39 9d6ef71`).
- **How:** three Opus reviewers, split by area as in the second round. No tests were run. The lead settled each
  suspicion by reading the lines it quotes.
- **Not verified:** none.
- **Resolutions assessed:** all hold, HLP-364, TST-1156, TST-1157, TST-1158 and TST-1159 among them. TST-1155's
  claims are moot: step 7 removed the decorator.
- **Findings:** TST-1160 and TST-1161: 2 Low.
- **The reviews look converged:** this Opus round of the entire branch found only a few Low findings. The writer's area
  had nothing to report, and nothing in it changed since the second round.
- **Not worth a fix:**
  - **The round trip's and the hand-made check's set-back report as "a set-up refused"** when `set_function` refuses
    the shown text, not under the check's own name. The reason is on the line, and the docstring says either refusal
    stops the check.
  - **`function_text.py`'s docstring** names fewer reasons an instance is refused than `_call` has; no one acts on it.
  - **`_failed`'s suffix** reads "undo' later checks" for a category not ending in s: style.
- **Unspecified, for the user:** carried over, no rule or skill tells a check writer to use `common.refused`.
- **Checked and found fine:** `shown` compiles with `set_function`'s own arguments for a node's function and a function
  graph; every way the compiler builds nodes writes back to the same nodes; step 6's line against the facts check's
  cells, on Python 3.13; `refused`'s 42 sites, each directly in a `check_*`; the empty function graph's check; the
  budgets (AGENTS.md 14,524 of 15,000 bytes).

---

## High

## Medium-high

## Medium

## Low-medium

- [x] **SRV-295 · `function_text` refuses a constant given as a list, which `same_function` accepts and a helper's JSON gives** · `mcp_server/function_text.py:289`, `:345`, `:398` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** `_components`, `_swizzle` and `_sample` take only a tuple (`isinstance(constant, tuple)`).
    `same_function` takes a tuple or a list, because "a helper's JSON gives it: each tuple a list"
    (`tests/unit/test_function_text.py:392-395`). Step 3 sends the helper's JSON to both.
  - **Scenario.** A function read through JSON holds a `const_float2` of `[0.5, 1.0]`. `function_text` refuses it with
    "it holds [0.5, 1.0], where a constant node holds numbers", which is false. The same happens to every multi-index
    swizzle and every sample node, so each such function falls back to the node listing with a wrong reason.
  - **Fix.** Turn lists into tuples in one place, where the functions take their input, and test `function_text` on
    `json.loads(json.dumps(...))` of a vector constant, a two-index swizzle and a sample.
  - **Resolution: done** (2026-12-01).
    - **Test:** `test_a_function_whose_constants_came_through_json_is_written` failed with "it holds [1.0, 2.0], where a
      constant node holds numbers" and its like, for a vector constant, a two-index swizzle and a sample. It passes now.
    - **Cause:** the writer's constant reads took only a tuple.
    - **Fix:** `_Writer.__init__` keeps every constant through `_kept`, `same_function`'s normaliser, which turns lists
      into tuples and floats to 32 bits. All six reads of a constant go through it.
    - **Also covered:** no other server code takes a `Function` from JSON yet.

- [x] **SRV-296 · `EXPRESSION` says `pow2(x)` is 2 to the power x, and nothing measured it** · `mcp_server/server_tools/functions.py:53` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** The claim comes from Adobe's Function nodes page, which the compiler's comment names. Neither the
    functions category nor GUIDE.md's "What nodes compute" measures `pow2`.
  - **Scenario.** If Designer's `pow2` squared its input, an agent writing `pow2(3)` would get 9, not 8, with no error.
  - **Fix.** Measure it: `pow2(3)` and `pow2(0.5)` in a Pixel Processor's function, beside the other functions that
    "What nodes compute" measures. Then keep or correct the text.
  - **Resolution: done** (2026-12-01). `pow2` is 2 to the power x, so `EXPRESSION` stands.
    - **Test:** two cells in `check_what_nodes_compute`. They failed as missing lines first, then read `pow2(3) / 10` as
      0.80 and `pow2(0.5) / 2` as 0.71: 8 and 1.41. Squaring would have read 0.90 and 0.13.
    - **Fix:** the measurement, GUIDE.md's "What nodes compute" (`pow2` as `2 ** x`), and the compiler's comment citing
      the check.
    - **Also covered:** every other function in `ARITY` was already measured there.

- [x] **TST-1153 · A refused set-up stops the rest of its category in a whole run, not just its check** · `tests/test_all_tools/common.py:797-811`, `tests/test_all_tools/category_run.py:86-94`, `tests/test_all_tools/functions/checks.py:90-132` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** `set_up` raises `Refused`, and nothing catches it before `run_category`'s except around the category's
    `run`. `functions.run` awaits its checks one after another, so the raise ends every check after the refused one.
    Step 5's text says "so the check stops there". Before step 5, a refused set-up failed its own check, and the rest
    ran.
  - **Scenario.** A regression makes `set_function` refuse an early set-up of `functions`. A whole run prints one FAIL
    line, and about 20 later checks never run. A second regression stays hidden until the first is fixed and the long
    run is repeated.
  - **Fix.** Stop only the check. The categories whose checks call `set_up` run them through one helper that catches
    `Refused`, records the check failed with the refusal's text, and goes on. Other exceptions stop the category, as
    before. A unit test: a run of two checks, the first refused, records the first's failure and runs the second.
  - **Resolution: done** (2026-12-01).
    - **Test:**
      - `test_a_refused_set_up_stops_only_its_check` failed first, as `stops_alone` didn't exist. It asserts one FAIL
        line naming the refused check, and that the run went on after it.
      - `test_every_check_calling_set_up_stops_alone_at_a_refusal`, a guard, failed first listing the 25 checks.
      - A scratch run of `functions.run` with the set-up of its 17th check of 46 made to be refused: 1 FAIL naming that
        check with the refusal's text, then 170 PASS lines from the 29 later checks.
    - **Cause:** nothing caught `Refused` before `run_category`'s except, which wraps the category's whole `run`.
    - **Fix:** a decorator, `category_run.stops_alone`, on each check that calls `set_up`: 21 in `functions`, 2 in
      `undo`, 1 in `facts`, 1 in `editor_open_and_zoom`. It catches only `Refused` and records
      `<category>.<check> reaches its end`, with the refusal's text, through `_failed`, which `run_category`'s except
      uses too. Any other exception stops the category, as before. No `run` changed.
    - **Also covered:** every caller of `set_up` is a check of these four categories, and the guard holds that each is
      decorated.
  - Questioned by TST-1155 (2026-12-01).

## Low

- [x] **SRV-297 · Integer constants are written `1e+01`, `1e+02`, `1e+03`** · `mcp_server/function_text.py:306-307` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** The digit loop stops at the first `'%.{p}g'` that gives back the float32. For 100 that is `1e+02`,
    five characters where `100` is three. The plan's choice 4 says "the shortest text".
  - **Scenario.** An agent reads `x * 1e+02` for a function written `x * 100`. It compiles back the same, but reads
    badly, and 10 and 100 are common constants.
  - **Fix.** Write the integer when the kept value is whole and its integer text is shorter.
  - **Resolution: done** (2026-12-01).
    - **Test:** rows for 100, 10 and -1000 failed, written `1e+02`, `1e+01` and `-1e+03`. They pass now, beside rows
      pinning `1e+06` and `3e+38`.
    - **Fix:** a whole value takes the shorter of its `%g` text and its integer text.

- [x] **SRV-298 · A `#name` the grammar can't read is written as it is** · `mcp_server/function_text.py:322` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** `elif not name.startswith('#'): refusal = name_refusal(...)` skips every `#` name. The module's
    docstring says a name an expression can't write is refused.
  - **Scenario.** An input value named `#a-b` is written as is and reads as `#a - b`. Only step 3's compile check
    would catch it, with a compile error instead of a reason naming the node.
  - **Fix.** Refuse a `#` name that doesn't match `VALUE_NAME` (`function_compiler.py:263`), with a test.
  - **Resolution: done** (2026-12-01).
    - **Test:** a `#a-b` get node in `test_a_name_an_expression_cant_write_is_refused` failed with "DID NOT RAISE".
    - **Fix:** a `#` name that doesn't match `VALUE_NAME` is refused, with "`#a-b` is not an input value's name an
      expression can write: write # and a letter, then letters, digits and _".

- [x] **TST-1138 · `same_function`'s input-id comparison is untested, and two more gaps** · `tests/unit/test_function_text.py` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** Three gaps:
    - **Input ids.** No test has two nodes of the same definition and constant but different input ids. Removing
      `sorted(n['inputs'])` from `_shape` (`function_text.py:154`) gives a `KeyError` instead of False, and no test
      fails.
    - **A test name that says too much.** `test_a_float_read_back_in_32_bits_compiles_back_equal` (:190) never
      compiles back.
    - **`FORMS` built by name patterns.** No test says `set(DEFINITIONS) - set(FORMS)` is exactly the six definitions
      with no form. A new definition would be refused as "no form".
  - **Scenario.** A change to the comparison or to `FORMS` breaks it, and the tests pass.
  - **Fix.** One test per gap, and rename the float test. `normalize` can join the round trips too, as one row.
  - **Resolution: done** (2026-12-01).
    - **Tests:** `test_a_node_reading_other_input_ids_is_not_the_same`, and
      `test_every_definition_has_a_form_but_the_six_the_grammar_cant_write`. The float test is renamed, and
      `normalize(v3)` joins `CONSTRUCTS`.
    - **Seen failing:** each test failed against a mutation: `_shape` without the input ids, `pow2` out of `ARITY`, and
      shared nodes not bound.
  - Questioned by TST-1150 (2026-12-01).

- [x] **TST-1139 · The read-back check's failure details hide the cause** · `tests/test_all_tools/functions/checks.py:2041-2043`, `:2052-2060` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** Two causes:
    - **The comparison's detail.** It is the `repr` of two whole node dicts, about 175 characters, and `check()`
      prints 150. A connection mismatch shows only the read half, with no node position.
    - **The three `set_function` calls.** Their results go unchecked, so a refusal shows later as "N read, M built",
      with its text lost.
  - **Scenario.** The check fails in a full run, and its line doesn't say why.
  - **Fix.** Print the first differing position and only the fields that differ. Put the first refused
    `set_function`'s text in the detail.
  - **Resolution: done** (2026-12-01).
    - **Test:** `test_the_read_back_check_names_the_first_node_differing_and_its_fields_alone` failed, as
      `nodes_differ` didn't exist.
    - **Fix:**
      - `results.nodes_differ` gives the first differing position and its differing fields;
      - each read's entry holds its `set_function` arguments, and a refusal's text becomes that read's detail.
    - **Scratch run** with a deliberate mismatch and a refusal: "node 0: constant 0.12345679104328156 read, 0.5 built",
      and "set_function refused: ... unknown name `nope`".

- [x] **TST-1140 · Two sentences of GUIDE.md's "Reading one back" claim more than the check shows** · `mcp_server/GUIDE.md:253-256` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** Two sentences:
    - **"`get()` of a `__constant__` gives a float, int, bool or str, or an `int2` or `float2` of `x` and `y`."** It
      reads as the whole set. The check read no `int3`, `int4`, `float3` or `float4`, which a `swizzle3` or a
      `const_float3` holds.
    - **"its function graph's URL adds `?dependency=` and a number".** The check reads only the URL of the resource
      the instance references, not the function graph's own. The sentence leaves out what it does pin: the
      identifier is the function graph's name.
  - **Scenario.** A script reads a `float3` constant expecting `x` and `y` only, or takes the package's function
    graph's own URL to carry `?dependency=`.
  - **Fix.** Say what was read, within the scripting part's 229 characters left: the identifier, the URL of the
    instance's reference, and the sizes read. Or read a `swizzle3` and a `const_float3` too, and say all sizes.
  - **Resolution: done** (2026-12-01).
    - **Test:** none. This is wording, and the docs tests pass.
    - **Fix:** GUIDE.md's "Reading one back" now says what was read:
      - `get()` gave "an `int2` or `float2` of `x` and `y`, the only vectors read";
      - the resource an instance references has the function graph's identifier, and a URL that adds `?dependency=`
        and a number.

      The check's docstring is narrowed the same way. The scripting part now has 123 characters left.
  - Questioned by TST-1142 (2026-12-01).

- [x] **TST-1141 · `ReadNode.resource` is `list[str]`, where it holds exactly two strings** · `tests/test_all_tools/functions/parsing.py:153` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** `read_lines` unpacks it as `identifier, url`, so a resource of another length passes the strict shape,
    then raises `ValueError` there. The same TypedDict uses `tuple[int, str]` for `inputs`.
  - **Scenario.** A bad read fails with a traceback instead of the check named "shape".
  - **Fix.** `tuple[str, str] | None` (`.claude/rules/python.md`).
  - **Resolution: done** (2026-12-01).
    - **Test:** `test_a_read_back_resource_is_its_identifier_and_url`. A resource of 3 strings passed the shape before
      the fix, and is refused now.
    - **Fix:** `ReadNode.resource` is `tuple[str, str] | None`.

- [x] **TST-1142 · "a URL that adds `?dependency=`" doesn't say what it adds to · follows TST-1140, generation 2** · `mcp_server/GUIDE.md:253-256`, `tests/test_all_tools/functions/checks.py` (`check_what_a_function_set_function_built_reads_back`'s docstring) · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** The check pins the whole URL, `pkg:///toned?dependency=<n>`, and never reads the function graph's own
    URL. "adds" leads a reader to take it as the graph's own URL plus `?dependency=` and a number, which is the claim
    TST-1140 narrowed.
  - **Scenario.** A script builds the graph's own URL with `?dependency=`, on the strength of the sentence.
  - **Fix.** Within generation 2, wording only: "a URL ending in `?dependency=` and a number", or the pinned form
    `pkg:///<name>?dependency=<n>`. Make the same change in the check's docstring.
  - **Resolution: done** (2026-12-01), within generation 2.
    - **Test:** none. This is wording, and the docs tests pass.
    - **Fix:** GUIDE.md's "Reading one back" and the check's docstring now give the URL as read:
      `pkg:///<identifier>?dependency=<n>`.

- [x] **HLP-362 · A function graph whose read raises now takes `describe_graph(node_id=...)` down with it** · `mcp_server/designer_helpers/describe_functions.py:176-181` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** `_function_read` calls `_functions_read(pkg)`, which reads every function graph of the package, and
    `_target_of`, with only a `RuntimeError` caught. Before step 3, describing a node's function read neither. The
    package's function-graphs line already guards that same read (HLP-242), so it can raise.
  - **Scenario.** A package holds one function graph whose read raises. `describe_graph(node_id=<any node>)` fails
    with a traceback, where it listed the nodes before.
  - **Fix.** Catch the context read's failure in `_function_read`, and give `function=None` with a reason such as "its
    context could not be read (<error>)", so the listing follows with that reason. A unit test with the read made to
    raise.
  - **Resolution: done** (2026-12-01).
    - **Test:** `test_a_function_whose_package_cant_be_read_says_why`, with `_functions_read` and then `_target_of` made
      to raise. Both failed with the `APIException` propagating, and pass now.
    - **Cause:** `_function_read` caught only `RuntimeError`, set_function's refusal of a parameter type.
    - **Fix:** both context reads sit in one `try`. A `RuntimeError` keeps its message (HLP-244). Any other failure gives
      `function=None` and "what set_function compiles it with couldn't be read (<error>)", and the listing follows.
    - **Also covered:** `describe.py`'s call of `_functions_read` is already guarded (HLP-242). `set_function` raises,
      which is right for a tool that builds.

- [x] **TST-1143 · No test pins the `kind`, `images` and `defining` that `shown` compiles with** · `mcp_server/function_shown.py:81`, `:89`, `mcp_server/server_tools/discovery.py:169`, `:201`, `tests/unit/test_function_shown.py` · confirmed · found 2026-12-01 by two reviewers (Sonnet)
  - **Defect.** These mutations leave every test passing:
    - `None` passed for `kind` to `function_text` and `compile_expression`;
    - `None` passed for `defining`;
    - `images = kind == 'perpixel'` in place of `kind != 'parameter'`.

    No test reads `$pos` in a Value Processor's or a parameter's function, samples in a function graph or a Value
    Processor's function, or has a function graph that calls itself.
  - **Scenario.** A regression shows a hand-made `$pos` read in a parameter's function as text, where Designer reads
    another value. Or it sends a function graph that samples to the listing with a wrong reason.
  - **Fix.** Unit rows for each:
    - `$pos` in kinds `function` and `parameter` refused, and shown in `perpixel`;
    - a function graph with a `samplecol` shown;
    - a function graph calling itself, giving the "calls itself" reason.
  - **Resolution: done** (2026-12-01).
    - **Tests:** through describe_graph's server branch, with a faked helper answer:
      - `$pos` shown in a Pixel Processor's function, and listed in a Value Processor's and a parameter's;
      - a sample shown in a Value Processor's function and in a function graph;
      - a function graph calling itself, listed with "calls loop itself".
    - **Seen failing:** each of the finding's three mutations fails its rows. Without a mutation, all pass.
    - **Fix:** tests only.
  - Questioned by TST-1151 (2026-12-01).

- [x] **TST-1144 · The `_FunctionRead` parity test compares field names, not types, and a test fake is untyped** · `tests/unit/test_function_reads.py:338-350`, `tests/unit/test_function_shown.py:149` · confirmed · found 2026-12-01 by two reviewers (Sonnet)
  - **Defect.** Two places:
    - **The parity test.** It skips the `function` field, and compares only the key names of `_NodesRead` against
      `Function` and `_NodeRead` against `Node`. A type change on one side passes.
    - **The fake.** In `test_function_shown.py`, the fake's answer is `dict[str, object]` where `_FunctionRead` fits.
  - **Scenario.** `Node.inputs` changes type in the compiler. The helper's read no longer matches it, and the only
    sign is a fall back to the listing.
  - **Fix.** Compare each field's type with `plain`, leaving `constant` out, as `test_set_function.py:901` does for
    `_Function`. Check `function` on both sides. Type the fake as `_FunctionRead` (`.claude/rules/python.md`).
  - **Resolution: done** (2026-12-01).
    - **Test:** the parity test compares each field's type with `plain`. That covers `function` on both sides,
      `_NodesRead` against `Function`, and `_NodeRead` against `Node`, with `constant` left out. Two type mutations make
      it fail; the old test passed them.
    - **Fix:** the fake is typed as `_FunctionRead`.
  - Questioned by TST-1149 (2026-12-01).

- [x] **TST-1145 · The round-trip check doesn't check its first `set_function`, so its parameter case can pass on an earlier check's function** · `tests/test_all_tools/functions/checks.py:2244`, `:2306`, `:2349` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** `await c('set_function', {'expression': expression, **where})` throws its result away.
    `check_describe_graph_shows_a_parameters_function` runs earlier and leaves `tint * 0.5` on `ctx.lv.leveloutlow`.
    If `SCALED` were refused, the one-line text `tint * 0.5` would round-trip, and both checks of the case would
    pass. The calls at `:2306` and `:2349` lose a refusal's text the same way (TST-1139).
  - **Scenario.** A regression makes `set_function` refuse `SCALED`, and the check passes in a full run.
  - **Fix.** Keep each result. Put `not first.is_error` in the condition, and a refusal's text in the detail.
  - **Resolution: done** (2026-12-01).
    - **Test:** a scratch run with `SCALED` made to be refused, after the parameter check that leaves `tint * 0.5`. With
      the code before the fix, both parameter-case checks passed on the stale function. With the fix, both fail with
      "set_function refused: ...".
    - **Cause:** the first `set_function`'s result was thrown away.
    - **Fix:** `results.refusal_of`. The round trip keeps both results in its conditions and details, and its describe
      check also runs `expression_differs`.
    - **Also covered:** the hand-made check, the function graph check and `check_describe_graph_shows_a_parameters_function`
      keep their results too. The category's other discarded results were judged not to pass wrongly, since a later
      read fails.
  - Questioned by TST-1157 (2026-12-01).

- [x] **TST-1146 · No check reads the fallback listing's node lines any more, though README and the docstring describe them** · `tests/test_all_tools/functions/checks.py:2292`, `README.md:91`, `mcp_server/server_tools/discovery.py` (docstring) · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** `function_differs` used to check each listed node's kind, constant, types and connections. Now the
    sequence case pins only a count (`len(positions(t)) == 3`), and no unit test pins `_function_node_line`.
  - **Scenario.** A change drops ` = constant` or `in:` from a fallback listing, and everything passes.
  - **Fix.** Pin the sequence case's three lines: the constants, the output types and the sequence's `seqin<-` and
    `seqlast<-` connections.
  - **Resolution: done** (2026-12-01).
    - **Test:** the hand-made check pins the reason line, the two constants with their types, and the sequence's
      `seqin<-` and `seqlast<-`. With `_function_node_line` made to drop the constant, the old check passed and the new
      one fails.
    - **Fix:** test only.

- [x] **TST-1147 · `expression_differs` no longer catches a duplicate or stray node in what was built** · `tests/test_all_tools/functions/results.py:226-` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** `function_differs` required as many nodes listed as compiled. `shown` now normalizes before the
    comparison, so a duplicate get node or a stray node in what `set_function` built passes. Only the normalizing line
    shows it, and `expression_differs` ignores that line and the header's node count.
  - **Scenario.** A regression in `set_function` leaves a stray node in the functions those checks build, and they
    pass.
  - **Fix.** Return a difference when `t` holds the normalizing line, or when the header's node count differs from
    `len(built['nodes'])`.
  - **Resolution: done** (2026-12-01).
    - **Test:** `test_an_expression_shown_differs_when_designer_holds_other_nodes`. Its "a node more" row failed before
      the fix.
    - **Fix:** `expression_differs` returns a difference when the header's node count is missing or isn't
      `len(built['nodes'])`. A merged or dropped node always raises the count, so the normalizing line needs no check of
      its own.

- [x] **TST-1148 · Wording and configuration left from the node listing** · `tests/test_all_tools/functions/checks.py:1765-1767`, `:1781-1782`, `mcp_server/server_tools/discovery.py:61`, `ruff.toml:31` · confirmed · found 2026-12-01 by two reviewers (Sonnet)
  - **Defect.** Three places:
    - **Two docstrings in the refusals check** still say the Value Processor's function is read as nodes. `state()` now
      compares its expression.
    - **The `parameter` Field** still says "the parameter whose function is listed".
    - **`ruff.toml`'s `known-first-party`** lacks `function_shown`, so its imports sort with the third-party ones.
  - **Scenario.** A reader takes the check to compare nodes, or the Field to promise a listing.
  - **Fix.** Wording: "its function, as set_function's expression", and "is shown". Add `function_shown` to the list.
  - **Resolution: done** (2026-12-01).
    - **Test:** none. This is wording and configuration, and ruff and the docs tests pass.
    - **Fix:** the two docstrings say "as set_function's expression", and the Field says "is shown". `ruff.toml` adds
      `function_shown`, and `ruff --fix` moved the two imports.
    - **Also covered:** `describe.py`'s two mentions of "a function's nodes" now say "a function".

- [x] **SRV-299 · `function_text`'s docstrings leave `images` out of what the text compiles back with, and `_shape`'s return type is loose** · `mcp_server/function_text.py:5-6`, `:119-121`, `:159` · confirmed · found 2026-12-01 by a reviewer (Opus)
  - **Defect.** Both docstrings name `inputs`, `functions`, `kind` and `defining` as what the text compiles back with,
    and leave out `images`. Without it, a function that samples gives an `ExpressionError`. `_shape(n) -> tuple[object,
    ...]` could be `tuple[str, str, object, list[str]]`.
  - **Scenario.** A maintainer writing a new caller compiles with the default `images=False`, and a function that
    samples fails.
  - **Fix.** Add the input images to both sentences, and give `_shape` its exact return type
    (`.claude/rules/python.md`).
  - **Resolution: done** (2026-12-01).
    - **Test:** none. This is wording and a type, and ruff, types and the docs tests pass.
    - **Fix:** both docstrings name the input images among compile_expression's arguments. `_shape` returns
      `tuple[str, str, object, list[str]]`.

- [x] **TST-1149 · Two more test helpers say less than their types · follows TST-1144, generation 2** · `tests/unit/test_function_reads.py:246`, `tests/unit/test_function_shown.py:61` · confirmed · found 2026-12-01 by two reviewers (Opus)
  - **Defect.** The fake `paint` record is an inferred `dict[str, object]` where `_Resource` fits. `shown_of` returns
    `tuple[str | None, str]` where `function_shown.Shown` is what `shown` gives.
  - **Scenario.** The fake drifts from `_Resource`'s shape, and mypy doesn't notice.
  - **Fix.** `paint: _Resource`, and `shown_of(...) -> Shown`. Within generation 2: nothing more.
  - **Resolution: done** (2026-12-01), within generation 2.
    - **Test:** none. This is types only, and mypy strict passes.
    - **Fix:** `paint: _Resource`, and `shown_of(...) -> Shown`.

- [x] **TST-1150 · No test fails if `same_function` stops requiring every node to be reached · follows TST-1138, generation 2** · `mcp_server/function_text.py:156`, `tests/unit/test_function_text.py` · confirmed · found 2026-12-01 by a reviewer (Opus)
  - **Defect.** `len(pairs) == len(set(pairs.values())) == len(a['nodes'])`: dropping the last comparison passes every
    test. The only test of an unreached node gives the two functions different node counts, which an earlier check
    already catches.
  - **Scenario.** A future caller compares functions of equal counts where one holds an unreached node, and gets True.
  - **Fix.** One test of two functions with equal counts, one with a node no path reaches, False both ways. Within
    generation 2: nothing more.
  - **Resolution: done** (2026-12-01), within generation 2.
    - **Test:** `test_a_node_no_path_reaches_makes_another_function_of_as_many_nodes`: `compiled('-f')` plus one node
      no path reaches, a different one in each function, is False both ways. With `== len(a['nodes'])` removed it
      failed, and it passes with it back.

- [x] **TST-1151 · No test pins the `kind` given to `compile_expression` alone · follows TST-1143, generation 2** · `mcp_server/function_shown.py:94`, `tests/unit/test_function_shown.py` · confirmed · found 2026-12-01 by a reviewer (Opus)
  - **Defect.** TST-1143's rows catch `kind=None` passed to both the writer and the compiler. Passed to the compiler
    alone, they still pass: the writer refuses a direct `$pos` first, with the same message. Only the compiler refuses a
    variable read through a call, and no row reaches that.
  - **Scenario.** After such a regression, a Value Processor's function calling a function graph that reads `$pos` is
    shown as text, and `set_function` refuses it.
  - **Fix.** One row: a Value Processor's function calling a function graph whose `variables` hold `$pos`, listed with
    the call's reason. Within generation 2: nothing more.
  - **Resolution: done** (2026-12-01), within generation 2.
    - **Test:** `test_describe_graph_lists_a_call_reading_pos_where_it_isnt_the_pixels`: a Value Processor's function
      calling `at_pos()`, whose `variables` hold `$pos`, is listed with the call's reason. With `None` passed for `kind`
      to `compile_expression` alone it failed, and it passes with the code back.

- [x] **TST-1152 · ROADMAP row 117 says every node feeding several inputs is bound, and get nodes aren't** · `ROADMAP.md` row 117 · confirmed · found 2026-12-01 by a reviewer (Opus)
  - **Defect.** "A node feeding several inputs is bound once, `n1 = ...`, on a line of its own." The writer never binds
    a get node, as its docstring and the plan say. The hand-made check pins `float4($pos + $pos, float2(0, 1))`, where
    one `$pos` get node feeds two inputs.
  - **Scenario.** A reader of the record takes every shared node to be bound.
  - **Fix.** "A node other than a get node feeding several inputs is bound once ...".
  - **Resolution: done** (2026-12-01).
    - **Test:** none. This is wording, and the docs tests pass.
    - **Fix:** "A node other than a get node feeding several inputs is bound once, `n1 = ...`, on a line of its own."

- [x] **HLP-363 · The helper's module docstring says the text is shown instead of the nodes, which `list_nodes` makes untrue** · `mcp_server/designer_helpers/describe_functions.py:6-8` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** "The server writes them as set_function's expression, and shows that text instead of the nodes when it
    compiles back to them". With `list_nodes`, the nodes follow the text.
  - **Scenario.** A maintainer reading the helper takes its listing to be dropped whenever the text is shown.
  - **Fix.** Say that the nodes follow the text when `list_nodes` asks for them.
  - **Resolution: done** (2026-12-01).
    - **Test:** none. This is wording, and the docs tests pass. Step 4's live check covers what the sentence says.
    - **Fix:** "When that text compiles back to them, it shows the text, and the nodes after it only when list_nodes asks
      for them."

- [x] **TST-1154 · The clean-up step 5 added for a refused set-up has no test that fails without it** · `tests/test_all_tools/undo/checks.py:129-145`, `tests/test_all_tools/functions/checks.py:1854-1867`, `tests/unit/test_selftest_undo.py:129-130` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** `check_one_undo_reverts_a_set_function` gained a `try/finally` that deletes its Pixel Processor.
    `check_set_function_refusals_leave_the_graph_unchanged` moved its set-ups into the `try` that deletes its curve
    node. The undo fake now builds every set-up, and no unit test refuses either check's set-up. Removing either `try`
    leaves every unit test passing.
  - **Scenario.** A later edit moves a set-up back outside the `try`. A refused set-up then leaves a node in the
    self-test graph, which later checks read.
  - **Fix.** As `test_a_sampling_check_deletes_its_second_sampler_when_the_first_is_refused` does: a fake that refuses
    the first `set_function`, `Refused` expected, and the node's delete asserted to have gone out. One test for each
    check.
  - **Resolution: done** (2026-12-01).
    - **Test:** `test_the_set_function_check_deletes_its_node_when_a_set_up_is_refused` (`test_selftest_undo.py`) and
      `test_the_refusals_check_deletes_its_curve_when_a_set_up_is_refused` (`test_selftest_functions.py`) refuse the
      check's set-up and assert the node's delete and the FAIL line. With each `try` removed, they failed with
      `assert [] == ['7']` and `assert [] == ['5']`. They pass with the code back.
    - **Cause:** nothing refused either check's set-up.
    - **Fix:** the two tests.

- [x] **TST-1155 · No test holds `stops_alone`'s `functools.wraps`, nor that it lets other exceptions through · follows TST-1153, generation 2** · `tests/test_all_tools/category_run.py:82-94` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** Two claims of the decorator have no unit test that fails without them:
    - **`functools.wraps`.** `category_of` reads a step's `__module__`, and `alone.run` reads it and `__qualname__`.
      Without `wraps`, a decorated check passed to `alone.run` would belong to `category_run`, so it would run with no
      preparation. No unit test passes a decorated check as a step.
    - **"Any other exception goes on up."** TST-1153's resolution says other exceptions stop the category, as before.
      Widening `except common.Refused` to `except Exception` passes every unit test.
  - **Scenario.** A later edit drops `wraps` or widens the except. The scratch run `alone.run(functions.check_x)` of a
    decorated check fails for want of `ctx.G`, or a check that crashes is recorded and the category goes on.
  - **Fix.** One small unit test: a check decorated with `stops_alone` keeps its category (`category_of`) and
    `__qualname__`, and a `ValueError` it raises reaches the caller. Within generation 2: nothing more.
  - **Resolution: done** (2026-12-01), within generation 2.
    - **Test:** `test_a_check_stopping_alone_keeps_its_name_and_lets_other_exceptions_through`
      (`test_selftest_summary.py`). With `functools.wraps` removed, it failed with `'category_run' != 'functions'`.
      With the except widened to `Exception`, it failed with `DID NOT RAISE ValueError`. It passes with the code back.
    - **Fix:** the test.

- [x] **HLP-364 · A function graph with no nodes is described with "Its nodes follow", and none follow** · `mcp_server/designer_helpers/describe_functions.py:6`, `:111-114`, `:175-177` · confirmed · found 2026-12-01 by a reviewer (Opus)
  - **Defect.** `describe_function` prints `FUNCTION_READ` for any function graph when `node_ids` isn't given, nodes or
    none. With none, `_function_read` gives `why` "it has no output node", and the server answers
    "Its nodes follow, as it has no output node." with no node after it. A node's empty function goes the other way:
    "has an empty function", with no `FUNCTION_READ`. The module docstring also says `FUNCTION_READ` is always printed
    between the first lines and the nodes, which isn't so with `node_ids`.
  - **Scenario.** An agent describes a function graph it just made, or one the user added and hasn't filled. The answer
    promises nodes that never come. Before the branch, it was the first two lines alone.
  - **Fix.** Print `FUNCTION_READ` only for a function with nodes (`if not node_ids and _nodes(fg):`), so the answer is
    its first two lines, as before. A unit test of that answer. The docstring says when `FUNCTION_READ` is printed.
  - **Resolution: done** (2026-12-01).
    - **Test:** `test_an_empty_function_graph_is_described_by_its_first_lines_alone` (`test_function_reads.py`) runs
      the helper on a function graph with no nodes and the server on its output. It failed first, ending with "Its
      nodes follow, as it has no output node." The live check
      `check_describe_graph_of_an_empty_function_graph_gives_its_first_lines` makes one with raw sd; it failed first
      in a scratch run, ending with "Its nodes", and passes now.
    - **Cause:** `describe_function` printed `FUNCTION_READ` for every function without `node_ids`, nodes or none.
    - **Fix:** it prints it only `if not node_ids and every`, the node list read once. The docstring says when it is
      printed, and that a function graph with no nodes is described by its first two lines.
    - **Also covered:** a node's empty function already took the other path. `_function_read` has no other caller.

- [x] **TST-1156 · ROADMAP row 117's Done note leaves out `list_nodes`** · `ROADMAP.md:132` · confirmed · found 2026-12-01 by a reviewer (Opus)
  - **Defect.** The note says the function is shown as the expression "and otherwise its nodes". Step 4 added
    `describe_graph(list_nodes=True)`, which lists the nodes after the text, to item 117.
  - **Scenario.** A reader of the record doesn't learn that the nodes can follow the text.
  - **Fix.** One clause: "and with `list_nodes`, its nodes after the text".
  - **Resolution: done** (2026-12-01).
    - **Test:** none. This is Markdown, and the docs tests pass.
    - **Fix:** "...and otherwise its nodes, after a line saying why; with `list_nodes`, its nodes after the text."

- [x] **TST-1157 · The round trip's second check gives no reason when the nodes differ, and a function shown without text stops the check · follows TST-1145, generation 2** · `tests/test_all_tools/functions/checks.py:2293-2301`, `:2378` · confirmed · found 2026-12-01 by a reviewer (Opus)
  - **Defect.** Two gaps in `check_set_function_takes_back_the_expression_describe_graph_shows`:
    - **The detail.** It is `wrong or wrong_after`, empty when both reads succeed and `same_function` is False.
    - **No text.** When `describe_graph` shows none, `shown` is `''`, and `set_up` sends it to `set_function`, which
      refuses it. The check stops on that refusal, and its parameter case never runs.
    - **The hand-made check** sets back `expression_shown(t) or ''` the same way, as its last step.
  - **Scenario.** A regression makes the text build other nodes: the FAIL line ends at the bar, with no cause. Or the
    text stops being shown: a second FAIL line blames a refused set-up, and the parameter case is hidden.
  - **Fix.** Within generation 2: the detail names the first differing node (`results.nodes_differ`, as the read-back
    check does); the set-back is skipped when no text is shown, in both checks. The same pattern on `main`,
    `undo/checks.py:136`'s empty detail, gets one too.
  - **Resolution: done** (2026-12-01), within generation 2.
    - **Test:**
      - `test_the_set_function_check_says_what_drives_perpixel_when_the_replacement_isnt_seen`
        (`test_selftest_undo.py`) failed first, its line ending at the bar.
      - A scratch run with a forced mismatch in the round trip, and no text shown in its parameter case and in the
        hand-made check. Before the fix, the mismatch's line ended at the bar, and each no-text case ended in a refused
        set-up. After it, the mismatch reads "node 1: constant 0.0 read, 2.0 built", and no refused set-up shows.
    - **Cause:** the detail was empty when both reads succeeded, and both checks set back `''` when no text was shown.
    - **Fix:** the round trip's detail is `nodes_differ` of the two reads; it skips the set-back when no text is shown,
      and the hand-made check returns there. The undo check's detail says what drives `perpixel`.
    - **Also covered:** `undo/checks.py:70` has an empty detail too, on `main`. Left alone, within generation 2.

- [x] **TST-1158 · A check's FAIL line no longer says whether its category stopped there** · `tests/test_all_tools/category_run.py:91-92`, `:115-116` · confirmed · found 2026-12-01 by a reviewer (Opus)
  - **Defect.** Both lines read `<category>.<check> reaches its end`. After `stops_alone` catches a refused set-up,
    the category goes on. After any other exception in a whole run, the category's later checks never run. Before
    step 5, the second read `<category>.run reaches its end`, which showed the run had stopped.
  - **Scenario.** A check crashes in a whole run. The reader fixes that check and takes the rest of the category to
    have passed, though it never ran.
  - **Fix.** `run_category`'s line says that the category stopped there when the check that raised isn't the step
    itself, for example `functions.check_x reaches its end, and functions' later checks don't run`. A unit test of each
    line.
  - **Resolution: done** (2026-12-01).
    - **Test:** `test_a_raise_in_a_whole_category_names_the_check_that_raised` expects
      "functions.check_x reaches its end, and functions' later checks don't run" for a check that raises, and
      "functions.run reaches its end" for the step itself. The first failed, with no suffix. `stops_alone`'s line is
      held as it was by `test_a_refused_set_up_stops_only_its_check`.
    - **Cause:** after step 5, both cases gave the same line.
    - **Fix:** `_failed(category, name, stopped)` adds the suffix, and `run_category` passes
      `stopped=raised_in != step.__qualname__`.
    - **Also covered:** nothing but these unit tests reads the wording. `alone.py` and `__main__.py` record lines of
      their own.

- [x] **TST-1159 · AGENTS.md's new paragraph narrows the user's rule with "only"** · `AGENTS.md:66` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** "When a fix exists only to handle a side effect of an earlier fix". The user's words: "when a fix
    exists to handle a side effect of an earlier fix, I'll stop and reconsider the design".
  - **Scenario.** A fix that handles an earlier fix's side effect and also does something else reads as outside the
    rule, and the chain goes on.
  - **Fix.** Drop "only".
  - **Resolution: done** (2026-12-01).
    - **Test:** none. This is wording, and the docs tests pass.
    - **Fix:** "When a fix exists to handle a side effect of an earlier fix, stop before the next fix: ...".

- [x] **TST-1160 · ROADMAP row 117's Done note leaves out step 6's line** · `ROADMAP.md:132` · confirmed · found 2026-12-01 by a reviewer (Opus)
  - **Defect.** Step 6 added a line to `describe_graph`'s answer for a function on a `$` parameter that isn't Absolute
    (`_inherited_read`). Neither the line nor `check_set_function_on_a_dollar_parameter`, which pins it, is in the
    record. Step 6 came after TST-1156's fix.
  - **Scenario.** A reader of the record doesn't learn that `describe_graph` warns before a set-back changes what an
    inherited `$outputsize` or `$format` computes.
  - **Fix.** One clause, and the check among the live checks.
  - **Resolution: done** (2026-12-01).
    - **Test:** none. This is Markdown, and the docs tests pass.
    - **Fix:** "A function on `$outputsize` or `$format` that isn't Absolute gets a line saying so, what Designer does
      with the function meanwhile, and that `set_function` makes the parameter Absolute", and
      `check_set_function_on_a_dollar_parameter` among the live checks.

- [x] **TST-1161 · Step 6's check runs a Designer snippet through `refused`, which can't see the snippet raise** · `tests/test_all_tools/functions/checks.py:1298` · confirmed · found 2026-12-01 by a reviewer (Opus)
  - **Defect.** `if refused(await c('execute_designer_code', {... INHERITING ...})): return`. `execute_designer_code`
    returns a script's error as normal text after `--- ERROR ---`, not as an error result, so `refused` returns False.
    `designer_script` and `prepared_call` check for that text; `refused` is for `set_function`.
  - **Scenario.** INHERITING raises, after a rename of a helper it calls. The check goes on with both parameters still
    Absolute, and its two describe checks fail, blaming step 6's line. The traceback shows nowhere.
  - **Fix.** INHERITING becomes a script of `functions/designer_scripts/`, run with `designer_script`, which records a
    script that raises as its own failed check, with the error (the live-check skill: real logic lives in files). The
    check returns when it failed.
  - **Resolution: done** (2026-12-01).
    - **Test:** scratch runs of `check_set_function_on_a_dollar_parameter`. Before the fix, with the snippet made to
      raise: the two describe checks failed, blaming step 6's line, and no traceback showed. After it, with the script
      made to raise: one failure, "script functions/inheriting ran", with the error and its traceback, and the check
      stopped. Without the forced raise: 9 of 9 passed.
    - **Cause:** `refused` reads only `is_error`, and a script's error comes back as normal text.
    - **Fix:** `functions/designer_scripts/inheriting.py`, run with `designer_script`; the check returns when
      `common.call_failed(result)`. `call_failed` is the one copy of the test `designer_script`, `prepared_call` and
      `facts/state_file.py` each wrote out.
    - **Also covered:** no other check sends `execute_designer_code` or `run_designer_script` through `refused`.
