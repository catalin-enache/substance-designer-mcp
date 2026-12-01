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

**Last used:** PLG-45, SRV-294, HLP-361, INS-51, TST-1137, AGT-138.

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
| 2026-12-01, step 1 (the measurements) | Opus (developer) | 1 | 0 | 0 | 339,675 | 19 min |
| 2026-12-01, step 2 (item 123) | Opus (developer) | 1 | 0 | 0 | 283,581 | 12 min |
| 2026-12-01, first review (steps 1 and 2) | Sonnet | 2 | 6 [6 Low] | 6 [6 Low] | 306,006 | 7 min |
| 2026-12-01, the first review's fixes | Opus (developer) | 1 | 1 [1 Low-medium] | 1 [1 Low-medium] | 399,847 | 25 min |
| 2026-12-01, step 3 (item 125, SRV-291) | Opus (developer) | 1 | 0 | 0 | 456,932 | 28 min |
| 2026-12-01, second review (step 3) | Sonnet | 3 | 4 [4 Low] | 4 [4 Low] | 539,437 | 8 min |
| 2026-12-01, the second review's fixes | Opus (developer) | 1 | 0 | 0 | 62,112 | 9 min |
| 2026-12-01, third review (the entire branch) | Opus | 3 | 4 [4 Low] | 4 [4 Low] | 625,001 | 12 min |
| 2026-12-01, the third review's fixes | Opus (developer) | 1 | 0 | 0 | 64,567 | 8 min |
| 2026-12-01, `$physicalsize` on an unset graph | Opus (developer) | 1 | 0 | 0 | 14,385 | 3 min |
| 2026-12-01, fourth review (that change) | Sonnet | 1 | 2 [2 Low] | 2 [2 Low] | 97,998 | 4 min |
| 2026-12-01, the fourth review's fixes | Opus (developer) | 1 | 0 | 0 | 3,950 | 1 min |
| **Total** | | **17** | **17 [1 Low-medium, 16 Low]** | **17 [1 Low-medium, 16 Low]** | **3,193,491** | **136 min** |

## Review log

### 2026-12-01: branch `function-variables`, steps 1 and 2 of its plan (ROADMAP items 123 and 125)

- **Scope:** `git diff 177d5aa 6704d30 -- . ':(exclude)PLAN.md'`.
- **How:**
  - Two Sonnet reviewers read the diff. One had `mcp_server`, `ROADMAP.md` and `tests/unit`; the other had
    `tests/test_all_tools`. No tests were run.
  - The lead settled each suspicion by reading the lines it quotes. No probe was needed.
  - Settled as wrong, or not reported:
    - the unit test's comment "these read the same in all three kinds of function". It states the facts the
      variables rest on, not what the test runs;
    - whether `setAnnotationPropertyValueFromId('physical_size', ...)` takes on a graph. The developer's scratch runs
      read (40, 80, 120) with it, and (0, 0, 0) without it.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** SRV-290, TST-1126 to TST-1130: 6 Low. Two reviewers found TST-1126 and parts of SRV-290, and those
  were merged.
- **Suggested order:** SRV-290 first. The user approved measuring `$normalformat` with Designer's normal-format setting
  switched (2026-12-01), and its result decides what the other `$normalformat` texts say.
- **Unspecified:** whether a "designer facts" pin may depend on a setting that agents' Designers share with the
  user's. No doc decides it. SRV-290's fix may make it moot.
- **Checked and found fine:**
  - The compiler changes (`VARIABLES`, `FX_MAP`). The getters' types match what Designer's shipped files read.
  - Every new unit-test row fails without its change.
  - The new preparation follows the preparation rules, and changes nothing for the category's other checks.
  - The checks clean up on failure.
  - Moving `show` and `shifted` changed no other part's labels or values.
  - Every `expect` label matches a script label, and the values match the arithmetic.
  - Each pin of `$physicalsize` and `$pixelratio` would fail on a wrong read or no read.
- **Headroom:** `get_guide('scripting')` is about 1,100 characters below the 50,000 bound of
  `test_guide_fits_in_one_tool_result`, so step 3's GUIDE.md text has little room.

### 2026-12-01: branch `function-variables`, step 3 of its plan (ROADMAP item 125, SRV-291)

- **Scope:** `git diff 90ce102 997451f -- . ':(exclude)PLAN.md'`.
- **How:**
  - Three Sonnet reviewers read the diff, split by area:
    - the compiler and its unit tests;
    - the server tool, the helpers and `test_set_function.py`;
    - the live self-test, GUIDE.md and ROADMAP.md.
  - No tests were run. The lead settled each suspicion by reading the lines it quotes. No probe was needed.
  - Not worth a fix (AGENTS.md, Keep it simple):
    - row 125's Approach column still names `NOT_THE_PIXELS`. That column records the plan as it was, and the row's
      Done note says what was built;
    - SRV-291's line references are one line off after the new `run()` line;
    - a get node left unconnected by a failed build would still count as a read of its variable, as for `samples`.
      Such a node is rare, and the next `set_function` on that function graph removes it;
    - the comments of `_ResourceTarget.reaching` and `_callers` don't mention the caller's kind they now carry.
      They are incomplete, not misleading;
    - the warning names the caller and the function graph edited, even when the caller reaches it through another
      function graph. `_unsampled_by_callers` words it the same way.
- **Not verified:** none.
- **Resolutions assessed:** SRV-291 holds in all three areas. Its "Also covered" is tested only through a function
  graph's own expression, which led to SRV-292.
- **Findings:** SRV-292, SRV-293, TST-1131 and TST-1132: 4 Low.
- **Longest chain still growing:** SRV-291 → SRV-292, generation 2.
- **Checked and found fine:**
  - The table and the walk give the right answer for every kind, through calls of calls and cycles.
  - The samples check is unchanged.
  - Every direct-read message is unchanged, byte for byte.
  - Each new unit test fails without its change.
  - `_names_read` leaves describe_graph's output unchanged.
  - `_function_kind` gives each caller's kind right, and FX-Map callers never reach the warning.
  - The `_Resource`, `_Reach` and `Function` shapes agree between the helper, the server and the compiler.
  - `results.built()` compiling as a parameter's function changes no current check.
  - The `$x` pin, and the new GUIDE.md and ROADMAP.md sentences, claim only what tests show.

### 2026-12-01: branch `function-variables`, the entire branch against `main` (first Opus round)

- **Scope:** `git diff main...HEAD -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`, at 41aabbb.
- **How:**
  - Three Opus reviewers read the branch, split by area:
    - the compiler and its unit tests;
    - the server tool, the helpers and `test_set_function.py`;
    - the live self-test, GUIDE.md and ROADMAP.md.
  - No tests were run. The lead settled each suspicion by reading the lines it quotes. No probe was needed.
  - Not worth a fix:
    - `_misread_by_callers` packs a walrus inside `next(...)`. It is correct, only dense;
    - the warning test's `fx_map_callers` guards nothing in `_misread_by_callers`. The helper's test shows that FX-Map
      inner callers stay out of `reaching`;
    - GUIDE.md's "Its result names such callers of a function graph made to read it" repeats the tool's docstring in
      one line.
  - **A change of behaviour, accepted.** A function graph's own expression that calls a function graph reading
    `$number` or `$depth` is now refused, where `main` took it. That blocks editing, through `set_function`, a helper
    function graph that only FX-Maps' inner nodes call. The case is rare, SRV-291's "Also covered" accepted it, and
    item 115 lifts it.
- **Not verified:** none.
- **Resolutions assessed:** SRV-290 to SRV-293 and TST-1126 to TST-1132 hold, except as questioned below.
  - SRV-293's "as each caller reads them in its own function" is questioned by TST-1135.
  - TST-1129's pins are questioned by TST-1136.
- **Findings:** TST-1133 to TST-1136: 4 Low. Two reviewers found TST-1133, and their findings were merged.
- **Longest chain still growing:** SRV-293 → TST-1135 and TST-1129 → TST-1136, generation 2.
- **Unspecified,** for the user:
  - A direct read of a `$` name the compiler doesn't know (`$uvtile`, `$inheritedsizelog2`) is refused as "unknown
    variable". A call to a function graph made in Designer that reads one is taken. It is harmless today.
  - GUIDE.md and `EXPRESSION` don't say what `$physicalsize` reads on a graph whose physical size was never set. The
    developer's scratch runs read (0, 0, 0) there, and Adobe's graph-parameters page gives (0, 0, 0) as the default.
    No check pins it.
- **The reviews look converged:** this Opus round of the entire branch found only a few Low findings.
- **The fixes round's new problem, settled as not worth a fix.** The developer noted that some pins expect 0 where a
  read that computed nothing gives 0 too, as TST-1136 found:
  - `where()` called from a Value Processor's function, at (0, 0), the evidence behind item 125's refusal there;
  - the direct `$pos` read in a Value Processor, pinned on `main` (SRV-212);
  - `$normalformat` and its control, which are meant to read as nothing.

  TST-1136's case was different. `$physicalsize` through a call read 0 where its direct read is (40, 80, 120), so a
  void reading would have made a refusal that is wrong. `where()`'s (0, 0) equals the direct read's, which `main`
  already refuses. In the same run, four other function graphs called from a Value Processor's function read
  non-zero (SRV-293), so a call from one computes there.
- **Checked and found fine:**
  - `REFUSED`, `variable_refusal` and `_reached` give the right answer for every kind and every variable, through
    calls of calls and loops.
  - The samples check is identical to `main`'s.
  - The direct-read messages are `main`'s, byte for byte.
  - describe_graph's output is unchanged.
  - The warning names exactly the right callers.
  - The shapes agree end to end.
  - The renames change no label or value.
  - The new preparation and every new check clean up, and nothing later depends on what they leave.
- **The user's answer to the Unspecified items, 2026-12-01: "do as you think is better".** The lead left the first
  item as it is: it is harmless, and no one hits it. It had the second done: a pin and a GUIDE.md clause, reviewed
  next.

### 2026-12-01: branch `function-variables`, `$physicalsize` on a graph whose physical size was never set

- **Scope:** `git diff 95e04d5 f2a4b3e -- . ':(exclude)PLAN.md'`.
- **How:** one Sonnet reviewer read the diff. No tests were run. The lead settled each suspicion by reading.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** SRV-294 and TST-1137: 2 Low.
- **Checked and found fine:**
  - The pin fails on any other read, and on a read that computed nothing. Together with the (40, 80, 120) pin, it
    also fails if the get node read nothing.
  - The new read changes no other line the part prints.
  - The reflow of `EXPRESSION` changed no text beyond the new clause.

---

## High

## Medium-high

## Medium

## Low-medium

- [x] **SRV-291 · `set_function` takes `$physicalsize` in a function graph's expression, where it reads (0, 0, 0) whoever calls it** · `mcp_server/function_compiler.py` (`_name`) · measured · found 2026-12-01 by the developer (Opus)
  - **Defect.** A function graph's own expression is compiled with `kind=None`, which refuses only the FX-Map's
    variables and `$normalformat`. `$physicalsize` read there gives (0, 0, 0), whether a Pixel Processor's function, a
    Value Processor's or `opacitymult` calls it. A direct read in the same graph gives the graph's (40, 80, 120). A
    function graph has no `physical_size` of its own: `setAnnotationPropertyValueFromId` raises `ItemNotFound` on one.
    The developer's probe measured it, and `check_function_resources` pins it (`checks.py:640`, `:653-654`; scratch
    run, 330 checks, 0 failed).
  - **Scenario.** An agent writes a function graph that scales by `$physicalsize`. It builds, and every caller gets 0,
    with no error.
  - **Fix.** Step 3 of the branch's plan designs the refusals once. A single table says where each variable is refused,
    and both the direct read and the call check use it:
    - `$physicalsize` is refused in a function graph's own expression;
    - a call is refused when its function graph reads, directly or through its calls, a variable refused in a
      function graph's expression or in the caller's kind.
  - **Resolution: done** (2026-12-01), in step 3.
    - **Test:** these failed before the code, with `DID NOT RAISE ExpressionError`, and pass after it:
      - `test_physicalsize_is_refused_in_a_function_graphs_expression`;
      - `test_a_call_to_a_function_graph_reading_physicalsize_is_refused_from_any_function`, in all four kinds,
        directly and through a call;
      - `test_a_function_graphs_expression_refuses_physicalsize`.

      The `$physicalsize` case of `check_set_function_refusals_leave_the_graph_unchanged` was built, as
      `physical_x`, on the code before step 3 (scratch run, 81 checks, 7 failed), and is refused after it (81
      checks, 0 failed).
    - **Cause:** a function graph's own expression, `kind=None`, refused only the FX-Map's variables and
      `$normalformat`.
    - **Fix:** `REFUSED` in `function_compiler.py`, one table that `_name` and `_called` both use. `$physicalsize`'s
      row refuses it in a function graph's expression, with the message "`$physicalsize` isn't the graph's physical
      size in a function graph, where it reads (0, 0, 0) whoever calls it: read it in the node's function, and give it
      to the function graph through an input". A call is refused when its function graph reads such a variable,
      directly or through its calls.
    - **Also covered:** a call to a function graph reading an FX-Map variable or `$normalformat` is now refused from
      every kind too, through the same table.
  - Questioned by SRV-292 (2026-12-01).

## Low

- [x] **SRV-290 · `$normalformat` is left out on a reading that can't tell it from nothing, and three texts say more than that reading shows** · `mcp_server/function_compiler.py:572-574`, `tests/test_all_tools/functions/checks.py:376-378`, `ROADMAP.md` row 123 · confirmed · found 2026-12-01 by two reviewers (Sonnet)
  - **Defect.** `$normalformat` read 0 in all three kinds of function, and so did `$notavariable`. Three texts rest on
    that reading:
    - **The refusal.** `set_function` refuses `$normalformat` as "unknown variable", which is false: Designer's
      `normal_mapper.sbs` reads it 4 times and `details_to_baked_maps.sbs` once.
    - **The pin.** `check_system_variables` pins it at 0 "with Designer's default settings", and nothing in the run
      checks that the settings are the defaults.
    - **The roadmap's reason.** Row 123's Done note gives "Adobe says it has no effect in Designer" as a reason. Nothing
      in the repo backs it: the source was an analyst's reading of Adobe's Chinese page.
  - **Scenario.** Two cases:
    - An agent copying one of Designer's normal functions is told "unknown variable `$normalformat`", which reads as a
      typo.
    - If the variable follows a normal-format setting that the user's Designer shares with agents' Designers, and the
      user has set OpenGL, the facts check fails because of the machine.
  - **Fix.** Measure `$normalformat` with Designer's normal-format setting switched, and put the setting back (the user
    approved this on 2026-12-01). Then:
    - **If the variable follows the setting:** add it to `VARIABLES`. Have the check set the setting it pins, rather
      than rely on the default.
    - **If it doesn't:** refuse it by name, with a message that says Designer has it but it reads 0 whatever the
      setting.

    Either way, make GUIDE.md and row 123's Done note say what was measured. The note cites Adobe's page or drops the
    clause.
  - **Resolution: done** (2026-12-01).
    - **Test:** `test_each_mistake_is_refused_naming_its_place_and_what_was_expected[$normalformat-…]` failed before
      the fix with "column 1: unknown variable `$normalformat`; the variables are …", and passes after it.
    - **Measurement (a scratch probe in the developer's own Designer, ports 9911 and 9912):**
      - The setting is `<preferences><general><normal_map_format>opengl</normal_map_format>` in the Designer's own
        `user_project.sbsprj`. Its value is the string `opengl`, not an int; the int 1 the analyst inferred changed
        nothing.
      - The developer found the key by setting OpenGL in the Preferences dialog through Qt and reading the file
        Designer wrote. A fresh Designer started with only that element added showed OpenGL in its dialog.
      - At OpenGL, `$normalformat` read 0 in a Pixel Processor's function, a Value Processor's and `opacitymult`, as
        `$notavariable` does.
      - Nothing else read through the API followed the setting either: new `curvature_smooth` and
        `height_normal_blend` instances kept format 0, and a new atomic `normal` kept `inversedy` False.
      - The project file's bytes were put back, and the user's files were never touched.
    - **Cause:** the compiler had no case for a variable that Designer has but that reads 0, so it fell through to
      "unknown variable".
    - **Fix:** `READS_ZERO = ('$normalformat',)` in `function_compiler.py`. `_name` refuses it by name: "is Designer's
      variable, but it reads 0 in Designer, where Adobe says it has no effect: give its value through a graph input".
      `EXPRESSION`, GUIDE.md and row 123's Done note say only what the default pin and Adobe's page back, and the
      note quotes the page.
    - **Also covered:** the pin stays at 0 without depending on the user. On macOS the setting lives in each agent's
      own project file, and `$normalformat` doesn't follow it anyway. That makes the review log's Unspecified
      question moot.

- [x] **TST-1126 · GUIDE.md says `where()` reads `$pos` "the same" when `opacitymult` calls it, and the check doesn't compare them** · `mcp_server/GUIDE.md:223-225`, `:334-335`, `tests/test_all_tools/functions/checks.py:334` · confirmed · found 2026-12-01 by two reviewers (Sonnet)
  - **Defect.** GUIDE.md says "A function graph reading `$pos` reads the same when either calls it". The check pins
    (0, 0) for the Value Processor's call. For `opacitymult`, the loop at `checks.py:388-393` checks only that neither
    component is the pixel's, and never compares the call's read with the direct read. That is deliberate:
    `$pos` there reads at random (TST-758). `:334-335` ("(0, 0), and not the pixel's") can also be read as (0, 0) for
    both kinds.
  - **Scenario.** An agent relies on `$pos` through a call from a parameter's function equalling the direct read, which
    nothing shows.
  - **Fix.** Narrow the wording in GUIDE.md and in the check's docstring to what is pinned: "(0, 0) from a Value
    Processor's function, not the pixel's from `opacitymult`". Add no check.
  - **Resolution: done** (2026-12-01).
    - **Test:** none. This is wording, and the docs tests pass.
    - **Fix:** GUIDE.md's two passages and `check_system_variables`' docstring now say only what is pinned.
    - **Also covered:** GUIDE.md's other "read the same" claim ("in all three") is pinned for each variable.

- [x] **TST-1127 · Row 123 still says no shipped file reads `$physicalsize`** · `ROADMAP.md` row 123 · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** The checked row keeps "none reads `$physicalsize`" and "a claim no shipped package backs". Its Done
    note doesn't correct them, though `templates/08_03_axf_to_axf.sbs` reads it with `get_float3`, as does
    `internal/material_thumbnail_render.sbs`.
  - **Scenario.** A reader of the row takes `$physicalsize` for a name nothing in Designer uses.
  - **Fix.** Say in the Done note that those two shipped files read it, with `get_float3`.
  - **Resolution: done** (2026-12-01), for the template only.
    - **Test:** none. This is wording, and the docs tests pass.
    - **Fix:** the Done note says that no file in Designer's packages folder reads `$physicalsize`, and that
      `templates/08_03_axf_to_axf.sbs` reads it once, with `get_float3`.
    - **Why not, for the second file:** `internal/material_thumbnail_render.sbs` reads a graph input,
      `#physical_size`, with `get_float3`, not the variable `$physicalsize`. The developer checked with a grep of
      Designer's Resources folder. The finding's second file was wrong.

- [x] **TST-1128 · "exact at 8 bits" is false for 0.25, 0.5 and 0.75** · `tests/test_all_tools/functions/preparations.py:17`, `tests/test_all_tools/functions/designer_scripts/function_nodes.py:666` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** Both comments say the components of (40, 80, 120) over 160 are "exact at 8 bits". A byte can't hold
    them: they read 64, 128 and 191 out of 255, so 0.251, 0.502 and 0.749. They show as 0.25, 0.50 and 0.75 only at
    two decimals, and the live check passes through `near`'s tolerance.
  - **Scenario.** A maintainer who changes the size relies on an exactness the reads don't have.
  - **Fix.** Drop "exact at 8 bits", or say "read as 0.25, 0.50 and 0.75 at two decimals".
  - **Resolution: done** (2026-12-01).
    - **Test:** none. This is wording, and the docs tests pass.
    - **Fix:** both comments now say "read 0.25, 0.50 and 0.75 at two decimals".
    - **Also covered:** the other "exact at" lines (GUIDE.md, `params/checks.py`) are about gradients measured in
      32-bit float, so they hold.

- [x] **TST-1129 · `$physicalsize` and `$pixelratio` in a function graph's body: taken by `set_function`, never measured through a call** · `mcp_server/server_tools/functions.py:38-43`, `mcp_server/GUIDE.md:333` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** `set_function` takes both variables in a function graph's expression. Nothing measures what they read
    there. GUIDE.md:333 lists the variables read through a call as `$pos`, `$size`, `$sizelog2` and `$tiling` only.
    `EXPRESSION` calls `$pixelratio` "the node's own", and a function graph has no node of its own.
  - **Scenario.** An agent writes a function graph that reads `$pixelratio` or `$physicalsize`, and nothing says
    whether it reads the calling node's value.
  - **Fix.** Read both through a call from a Pixel Processor, beside the existing reads of the other variables through
    a call (`measure_resources`), and say in GUIDE.md:333 what they read.
  - **Resolution: done** (2026-12-01).
    - **Test:** new `expect` lines in `check_function_resources`. They failed as missing lines (scratch run, 183
      checks, 3 failed). The first implementation then read (0, 0, 0) where the graph's value was expected, which
      led to SRV-291.
    - **Fix:** `measure_more_calls` now reads both variables through calls, and the check pins them:
      - a direct read of `$physicalsize` in the same graph: (40, 80, 120) over 160;
      - `$physicalsize` through a call from a Pixel Processor's function, a Value Processor's and `opacitymult`:
        (0, 0, 0);
      - `$pixelratio` through a call reads the calling Pixel Processor's own value: 1 at its default, 0 at Absolute
        stretch.

      GUIDE.md's function-graphs bullet and `EXPRESSION` say what each variable reads through a call.
    - **Run:** the final scratch run, of the 14 checks that run `function_nodes.py` and
      `check_set_function_reads_physicalsize_and_pixelratio`, gave 330 checks, 0 failed.
  - Questioned by TST-1136 (2026-12-01).

- [x] **TST-1130 · `measure_atan2`'s local `shifted` hides the module-level `shifted` this branch moved there** · `tests/test_all_tools/functions/designer_scripts/function_nodes.py:588` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** Step 1 moved `def shifted` to module level (`:231`). `measure_atan2` assigns a local
    `shifted = binary(...)`, which hides it there.
  - **Scenario.** A later edit of `measure_atan2` that calls `shifted(...)` calls a node and fails inside Designer.
  - **Fix.** Rename the local.
  - **Resolution: done** (2026-12-01).
    - **Test:** none. A rename changes no behaviour. The scratch run of the 14 checks that run `function_nodes.py`
      passes (330 checks, 0 failed).
    - **Fix:** the local is now `scaled`.
    - **Also covered:** an AST scan of `function_nodes.py` found 13 more locals or parameters hiding a module-level
      function, and all are renamed. The same pattern outside the branch's diff is left as it is, not worth a fix:
      `params/designer_scripts/keys.py` (`array`), `workers.py` (`names`) and `launch_lock.py` (`changing`). Each is
      harmless where it is, and the pool's code can't be checked in a scratch run.

- [x] **SRV-292 · The FX-Map variables' and `$normalformat`'s refusals in each kind of function are untested, and `EVERY_KIND` can drift from `Kind` · follows SRV-291, generation 2** · `mcp_server/function_compiler.py:150`, `:169-178` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** Before step 3, these refusals ignored the kind. Now each kind is a row, built from a hand-written
    `EVERY_KIND = ('perpixel', 'function', 'parameter', None)`. The direct-read tests pass only `kind=None`. The call
    test passes through the `None` row, because `_called` asks it first. No test reads `$normalformat` through a
    call.
  - **Scenario.** A new kind added to `Kind` but not to `EVERY_KIND`, or a row lost in an edit, turns a direct read
    of `$depth` in that kind into "unknown variable `$depth`". Every test still passes.
  - **Fix.** Derive `EVERY_KIND` from `Kind` and add `None`. Add one parametrized test of the direct read of `$depth`
    and `$normalformat` over the four kinds. Within generation 2: nothing beyond that.
  - **Resolution: done** (2026-12-01), within generation 2.
    - **Test:** `test_an_fx_maps_variable_and_one_reading_0_are_refused_in_every_kind` reads `$depth` and
      `$normalformat` directly in the four kinds, listed by hand. With `EVERY_KIND` shortened to `(None,)`, 6 failed
      with "unknown variable `$depth`" and its like, and the `None` kind passed. It passes with the fix.
    - **Cause:** `EVERY_KIND` was a hand-written copy of `Kind` plus `None`, and the tests passed only `kind=None`.
    - **Fix:** `EVERY_KIND = (*get_args(Kind.__value__), None)`.
    - **Also covered:** the helper's own `_Kind` is already compared with `Kind` by
      `test_the_build_reads_the_compilers_function_and_the_reads_target_as_they_are`. No other copy of `Kind` was
      found.

- [x] **SRV-293 · The table lets a function graph read `$size`, `$sizelog2`, `$tiling` and `$pixelratio` when a Value Processor's or a parameter's function calls it, and nothing measured those reads** · `mcp_server/function_compiler.py` (`REFUSED`), `mcp_server/GUIDE.md` (function-graphs bullet) · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** These four have no row in `REFUSED`, so a call reading them is taken from every kind. Reads through a
    call were measured only from a Pixel Processor (`check_function_resources`). From a Value Processor's function
    and a parameter's, only `$pos` and `$physicalsize` were. Read directly, the four read the same in all three
    kinds, but `$physicalsize` also read right directly and wrong through a call (SRV-291).
  - **Scenario.** One of them reads 0 in a function graph that a Value Processor's function calls. `set_function`
    takes the call, and the value is silently wrong.
  - **Fix.** In `measure_more_calls`, read the four through a call from a Value Processor's function and from
    `opacitymult`, and pin what they read. A variable that reads wrong there gets its row in `REFUSED`. GUIDE.md
    then says what each one reads through a call from each kind.
  - **Resolution: done** (2026-12-01). All four read right, so `REFUSED` is unchanged.
    - **Test:** eight new pins in `check_function_resources`. `measure_more_calls` calls the four from a Value
      Processor's function and from `opacitymult`. The pins failed as missing lines first (scratch run, 77 checks,
      9 failed, one of them TST-1131's), then passed (77, 0 failed).
    - **Measured** in a 4 px graph, the same from both callers, and as each caller reads them in its own function:
      - `$size.x / 16` reads 0.25;
      - `$sizelog2.y / 4` reads 0.50;
      - `float($tiling) / 4` reads 0.75;
      - `float($pixelratio + 1) / 4` reads 0.50, at the caller's default.
    - **Fix:** the measurement and its pins. GUIDE.md's function-graphs bullet says what each variable reads through a
      call from each kind. `$pixelratio` at stretch is measured through a call from a Pixel Processor only, and
      GUIDE.md says so.
    - **Also covered:** every variable in `VARIABLES` but `$time`, which isn't measured anywhere, is now measured
      through a call from all three kinds.
  - Questioned by TST-1135 (2026-12-01).

- [x] **TST-1131 · The warning check's "no warning for a Pixel Processor caller" half can pass with no caller** · `tests/test_all_tools/functions/checks.py:1396-1398` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** The two `set_function(... 'moved()' ...)` results are thrown away. If the Pixel Processor's call
    failed, the Pixel Processor would be no caller, and `t.splitlines()[1:] == [says]` would still hold.
  - **Scenario.** The day that call is refused for any reason, the check stops guarding that a Pixel Processor caller
    gets no warning, and passes.
  - **Fix.** Keep both results, and put "neither is an error" into the check's condition.
  - **Resolution: done** (2026-12-01).
    - **Test:** with the Pixel Processor's call made to fail (`moved().x`, refused), the check failed and named the
      refused call. With the old condition it would have passed.
    - **Cause:** the set-up calls' results were thrown away.
    - **Fix:** `calls` keeps both results, and the condition is `not any(r.is_error for r in calls) and ...`. The
      docstring says both calls must have been built.
    - **Also covered:** the category's other checks that drop set-up results each fail on their own when the set-up
      fails, through pixels, state or a message. None passes with no caller, as this one could.

- [x] **TST-1132 · A docstring sentence of the refusals check reads as a list with one item too many** · `tests/test_all_tools/functions/checks.py:1726-1728` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** "So are `$physicalsize` in a function graph's expression, where it reads (0, 0, 0)
    (check_function_resources), which a new function graph would show, a node without a function of its own and a
    parameter of a type no function gives". The clause "which a new function graph would show" reads as a third
    refused case.
  - **Scenario.** A reader takes "a new function graph" for something the check refuses.
  - **Fix.** Give `$physicalsize` a sentence of its own: it is refused too, and a refusal that failed would leave a
    new function graph, which `state()` shows.
  - **Resolution: done** (2026-12-01).
    - **Test:** none. This is wording, and the docs tests pass.
    - **Fix:** `$physicalsize` has a sentence of its own in the docstring. It is refused in a new function graph's
      expression, and a refusal that failed would leave the new function graph, which describe_graph shows.

- [x] **TST-1133 · Three comments say more than the checks measure** · `tests/unit/test_function_compiler.py:373`, `tests/unit/test_set_function.py:1239-1241`, `mcp_server/function_compiler.py:155-159` · confirmed · found 2026-12-01 by two reviewers (Opus)
  - **Defect.** Three comments:
    - **Two repeat the claim TST-1126 removed from GUIDE.md.** "a function graph reading $pos reads it as its caller
      does" (`test_function_compiler.py:373`) and "reads it as its own function would"
      (`test_set_function.py:1239`). Only the Value Processor's case is pinned, at (0, 0). From `opacitymult`, the
      check shows only that the read isn't the pixel's.
    - **One claims a measurement that doesn't exist.** `function_compiler.py:155-159` says "The functions category
      measures them" over a list that ends with "FX_MAP's and READS_ZERO's are refused in every kind". No live check
      reads `$depth`, `$depthpow2` or `$number`: their refusal rests on Adobe's page and Designer's packages.
  - **Scenario.** A maintainer relies on a parameter's call reading `$pos` as its direct read does. Or, working on item
    115, they look for a measurement of the FX-Map variables that doesn't exist.
  - **Fix.** Narrow the two test comments to what is pinned: (0, 0) from a Value Processor's function, not the pixel's
    from a parameter's. Put "measured" on the first two bullets only, and give the FX-Map bullet its own basis
    (Adobe's page).
  - **Resolution: done** (2026-12-01).
    - **Test:** none. This is wording, and the docs tests pass.
    - **Fix:**
      - the two test comments now say (0, 0) from a Value Processor's function, and not the pixel's from a
        parameter's;
      - `REFUSED`'s comment gives each row's basis: `$pos` and `$physicalsize` measured; the FX-Map variables as
        Adobe's page lists them; `READS_ZERO`'s as measured reading 0 in a node's function.
    - **Also covered:** a `git grep` of the same phrasings in `*.py` and `*.md` found no other.

- [x] **TST-1134 · No test compiles `$sizelog2`, `$time` or `$pixelratio` in a function graph's expression any more** · `tests/unit/test_function_compiler.py:316-318` · confirmed · found 2026-12-01 by a reviewer (Opus)
  - **Defect.** On `main`, `test_a_variable_is_read_with_the_get_node_of_its_type` compiled every variable with
    `kind=None`, a function graph's expression. Step 3 moved it to `kind='perpixel'`, because `$physicalsize` is now
    refused at `None`. Since then nothing compiles `$sizelog2` or `$time` at `kind=None`, and nothing ever compiled
    `$pixelratio` there. The live checks build their function graphs with raw sd code, not with the compiler.
  - **Scenario.** A stray `None` row in `REFUSED` for `$pixelratio` refuses a read that SRV-293 measured right, and
    every test passes.
  - **Fix.** Beside `test_physicalsize_is_refused_in_a_function_graphs_expression`, compile the other variables in a
    function graph's expression: one assertion.
  - **Resolution: done** (2026-12-01).
    - **Test:** `test_physicalsize_is_refused_in_a_function_graphs_expression` now also compiles every other variable
      in a function graph's expression. With a temporary `None` row for `$pixelratio` in `REFUSED`, it failed with
      "column 65: TEMPORARY". It passes without that row.
    - **Cause:** step 3 moved the only test that compiled every variable to `kind='perpixel'`.
    - **Fix:** the assertion.
    - **Also covered:** `$tiling` and `$time` were compiled in no Value Processor's or parameter's function either.
      `test_pos_is_refused_where_it_isnt_the_pixels` now compiles them in both kinds. A temporary `'function'` row
      for `$tiling` failed it. Every variable now compiles in all four kinds in some test.

- [x] **TST-1135 · GUIDE.md says `$sizelog2` and `$tiling` read through a call "as in the caller's own function", where no check reads them directly · follows SRV-293, generation 2** · `mcp_server/GUIDE.md:333-335`, `mcp_server/server_tools/functions.py:43-44` · confirmed · found 2026-12-01 by a reviewer (Opus)
  - **Defect.** `measure_variables` reads `$sizelog2` and `$tiling` directly only in a Pixel Processor. Its Value
    Processor loop reads `$pos`, `$size` and `$physicalsize` (`function_nodes.py:684`), and so does its blend list. So
    GUIDE.md's "read as in the caller's own function" compares, for these two, with reads nobody made. `set_function`
    takes both directly in those kinds unmeasured. Also, `EXPRESSION` still gives `$pixelratio` in a function graph as
    "the calling Pixel Processor's", where SRV-293 measured each caller's own value from all three kinds.
  - **Scenario.** An agent trusts that `$tiling`, read directly in a Value Processor's function, reads what the call
    reads. Nothing shows it, and SRV-291 showed a direct read and a read through a call can differ.
  - **Fix.** Within generation 2:
    - read `$sizelog2` and `$tiling` directly in `measure_variables`' Value Processor loop and in its blend list
      (`$tiling` with its own scale), and pin them;
    - make `EXPRESSION`'s `$pixelratio` clause say the caller's own value.
  - **Resolution: done** (2026-12-01), within generation 2.
    - **Test:** five new pins in `check_system_variables`. They failed as missing lines first (scratch run, 97 checks,
      8 failed, 3 of them TST-1136's), then passed (97, 0 failed).
    - **Measured** directly in the 8 px graph:
      - `$sizelog2` reads (3, 3) in a Value Processor's function, and 0.75 per component over 4 in `opacitymult`;
      - `$tiling` reads 3 in a Value Processor's function, and 0.75 over 4 in `opacitymult`.

      These are the Pixel Processor's reads, and they agree with SRV-293's reads through a call.
    - **Fix:** the reads and their pins. `EXPRESSION`'s `$pixelratio` clause now says "in a function graph, the calling
      node's". GUIDE.md's sentence is true as written, so it is unchanged.
    - **Also covered:** every variable but `$time`, which isn't measured anywhere, now has its direct read pinned in all
      three kinds of function.

- [x] **TST-1136 · The three pins of `$physicalsize` through a call expect what a call that computed nothing gives · follows TST-1129, generation 2** · `tests/test_all_tools/functions/checks.py:641`, `:654-655`, `tests/test_all_tools/functions/designer_scripts/function_nodes.py:1365-1368`, `:1395-1398` · confirmed · found 2026-12-01 by a reviewer (Opus)
  - **Defect.** `size160()` and `z160()` are pinned at 0 through each caller. A Pixel Processor shows a result it
    can't compute as black too (TST-739), and that comment sits a few lines above in the same `expect`. These pins
    are the facts behind SRV-291's refusal. Other reads in the same run make a failed call unlikely: the direct cell
    reads (0.25, 0.50, 0.75), and the other function graphs read non-zero through the same callers.
  - **Scenario.** If the instance in `size160` or `z160` computed nothing, the pins would still pass, and the refusal
    of `$physicalsize` in a function graph would rest on a reading that couldn't fail.
  - **Fix.** Add `+ 0.25` to the bodies of `size160` and `z160`, and pin 0.25, as TST-739 did.
  - **Resolution: done** (2026-12-01), within generation 2.
    - **Test:** the three pins, changed to 0.25 before the script, failed (two as missing lines, `z160()` through the
      Value Processor reading 0.00). They pass with the script's change.
    - **Cause:** the pins expected 0, which a call that computed nothing also gives (TST-739).
    - **Fix:** `measure_more_calls` adds 0.25 in both function graphs' bodies. The direct cell keeps its own pin.
    - **Also covered:** the other pins of the category that expect 0 are settled in the review log's entry for this
      round, as not worth a fix.

- [x] **SRV-294 · `EXPRESSION` says `$physicalsize` is (0, 0, 0) unless set, in every kind, and the pin reads it in a Value Processor's function only** · `mcp_server/server_tools/functions.py:42` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** `EXPRESSION` reads "the graph's physical size, (0, 0, 0) unless set". The pin
    `"$physicalsize plus 0.25 in a Value Processor's function, physical_size never set"` is the only unset read.
    GUIDE.md scopes the claim to a Value Processor's function. The tool's description doesn't.
  - **Scenario.** An agent reads the unset value for a Pixel Processor's function from the tool's description, where
    no check read it.
  - **Fix.** Drop the clause from `EXPRESSION`. It is a Designer fact, which belongs in GUIDE.md
    (`.claude/rules/docs.md`), and GUIDE.md already states it for the case measured.
  - **Resolution: done** (2026-12-01).
    - **Test:** none. This is wording, and the docs tests pass.
    - **Fix:** `EXPRESSION` now reads "$physicalsize (float3: the graph's physical size; refused in a function graph,
      where it reads (0, 0, 0))".

- [x] **TST-1137 · The Designer script's module docstring says each part reads after one compute, and `variables` now computes twice** · `tests/test_all_tools/functions/designer_scripts/function_nodes.py:29` · confirmed · found 2026-12-01 by a reviewer (Sonnet)
  - **Defect.** "reads them after one graph.compute()". `measure_variables` now computes once for the unset read,
    then again for the rest.
  - **Scenario.** A maintainer timing the part, or reading what it computes, is misled by about 0.9 s and one
    compute.
  - **Fix.** Narrow the sentence: the `variables` part has a second compute, for its first read.
  - **Resolution: done** (2026-12-01).
    - **Test:** none. This is wording, and the docs tests pass.
    - **Fix:** the sentence now ends "(about 0.9 s however small the graph: GUIDE.md, sd API; the `variables` part
      has a second, for its first read)".
