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

**Last used:** PLG-45, SRV-364, HLP-395, INS-94, TST-1363, AGT-158.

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
| Low-medium | 0 | 0 |
| Low | 0 | 12 |
| **Total** | **0** | **12** |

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
| 2026-12-12, step 1 (the wait rule) | Opus (developer) | 1 | 0 | 0 | 190,926 | 8 min |
| 2026-12-12, the first review (step 1) | Sonnet | 1 | 3 [3 Low] | 3 [3 Low] | 124,933 | 5 min |
| 2026-12-12, the first review's fixes | Opus (developer) | 1 | 0 | 0 | 208,196 | 2 min |
| 2026-12-13, step 1 (the compute floor's probes) | Opus (developer) | 1 | 0 | 0 | 334,827 | 31 min |
| 2026-12-13, step 2 (a read computes once) | Opus (developer) | 1 | 0 | 0 | 400,582 | 28 min |
| 2026-12-13, the probe of the temporary node in an open graph (item 2.1) | settling | 1 | 0 | 0 | 132,663 | 4 min |
| 2026-12-13, item 2.7 (the link walk taken out) | Opus (developer) | 1 | 0 | 0 | 158,735 | 9 min |
| 2026-12-13, the first review (steps 1 and 2) | Sonnet | 1 | 3 [3 Low] | 3 [3 Low] | 124,891 | 5 min |
| 2026-12-13, the first review's fixes (steps 1 and 2) | Opus (developer) | 1 | 0 | 0 | 66,625 | 8 min |
| 2026-12-13, step 3's design (item 3.0) | Opus (developer) | 1 | 0 | 0 | 226,710 | 14 min |
| 2026-12-13, step 3 (the helpers compiled once per version) | Opus (developer) | 1 | 0 | 0 | 109,950 | 22 min |
| 2026-12-13, the second review (step 3) | Sonnet | 1 | 3 [3 Low] | 3 [3 Low] | 153,243 | 8 min |
| 2026-12-13, the second review's fixes (step 3) | Opus (developer) | 1 | 0 | 0 | 55,733 | 12 min |
| 2026-12-13, the third review (the entire branch) | Opus | 2 | 3 [3 Low] | 3 [3 Low] | 306,965 | 11 min |
| 2026-12-13, the third review's fixes (the entire branch) | Opus (developer) | 1 | 0 | 0 | 18,467 | 6 min |
| **Total** | | **16** | **12 [12 Low]** | **12 [12 Low]** | **2,613,446** | **173 min** |

## Review log

### 2026-12-12: the first review, step 1 (the wait rule)

- **Scope:** `git diff 20b272b dee8746 -- . ':(exclude)PLAN.md'`.
- **How:** one Sonnet reviewer, Markdown only. No tests run, no probes: every suspicion was settled by reading, the
  developer's measurements of step 1 included (the Bash tool's `/bin/zsh -c` command line, `wait` on a child and on a
  non-child). Not worth a fix: a test that holds the new section's heading, its two pointers and its key phrases, as
  it would make the change one of code and the final check both full suites, for a rename that the lead's reading
  catches. Settled by reading as no risk: the three `pgrep -f 'MacOS/Adobe Substance 3D Designer( |$)'` in the server,
  `uninstall.py` and the self-test, outside the scope. A shell command line holds that path quoted or with its spaces
  escaped, so `Designer` is followed by neither a space nor the line's end.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** AGT-156, AGT-157, AGT-158: 3 Low.
- **Checked and found fine:** the pointer and the list entry name the section exactly; `man pgrep` supports the `-f`
  and `-a` claims; `wait $pid` is a blocking wait on the shell's own child, not the PID polling `runner.md` forbids;
  the slices of `test_agents.py` and `test_guide.py` that reach these skills still hold.

### 2026-12-13: the first review, steps 1 and 2 (the compute floor's fact, and computing fewer times)

- **Scope:** `git diff 932a6d1 2b9932d -- . ':(exclude)PLAN.md'`. Items 2.1 to 2.3 were dropped before the review,
  so the helpers, the unit tests and the `measure` checks match main.
- **How:** one Sonnet reviewer. No tests run, no probes: every suspicion was settled by reading, with step 1's
  measurements (the developer's report: compute() runs Designer's Qt events after each sleep; 1.18 to 1.21 s per
  compute at a sleep of 0.4 s, 1.48 to 1.51 s at 0.5 s; first SMALL compute's main-thread CPU 0.006 s; NO_OUTPUT
  0.000 s; Designer hidden).
- **Settled without an entry:** the check's pairs typed `list[list[float]]` with `len(w) == 2` tests: moot, as
  TST-1356's fix removes the CPU figures. ROADMAP.md item 60's text still saying "about 0.9 s" and "wasn't measured":
  the plan's last step rewrites that row. The reviewer's Unspecified: whether option A's "no live check asserts a time"
  covers a facts check is answered by the user's later rule ("anything that has low value but has complexity and risk
  should drop", 2026-12-13), applied in TST-1356; the row of the probe of item 2.1 is now a `settling` row, as the
  legend says.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** TST-1356, TST-1357, TST-1358: 3 Low.
- **Checked and found fine:** the check's clean-up (`try/finally` unloads the package, the second graph in it); the
  parse of the `KEY=` lines and the count of three computes; `SIZE=4x4` against `int2(2, 2)`; `thread_time()` measures
  the main thread, where the plugin runs jobs; the check's registration in `run()` and in `test_selftest_safety.py`;
  the guide's "compute once, then read every node", unchanged with the helpers; no mention left of the old check name.

### 2026-12-13: the second review, step 3 (the helpers compiled once per version)

- **Scope:** `git diff c3d392e 727600c -- . ':(exclude)PLAN.md'`.
- **How:** one Sonnet reviewer. No tests run, no probes: the three suspicions were settled by reading. The reviewer
  reported running one `mcp_server/venv/bin/python` heredoc outside its allowed commands, to print the helpers' size;
  `git status --short` showed no change, and no finding rests on its output.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** SRV-364, TST-1359, TST-1360: 3 Low.
- **Checked and found fine:** every server path that sends the helpers builds on `HELPERS_START`, `_edit` included;
  the kept tuple is bound by one `setattr`, so a failed, timed-out or cancelled fill leaves the old entry or the new
  one, never a mix; a job runs its own local copy of the code, so two servers on one Designer only recompile in turn;
  the tracer still traces frames named `<helpers>`; the fresh scope (immutable code, defaults and module state built at
  exec time, the scope freed); `_with_undo`'s abort and rollback path with the start inside it; the new tests fail on
  the old code, and the unit fixture restores the `sys` attribute on failure; a stale entry left by an aborted live
  check is replaced by the next helpers job; the README row and the dated figures in the docstring.
- **Not worth a fix (the developer, during the fixes):** five fakes in `tests/unit/test_snapshots.py` search the whole
  sent job for `save_package_copy\(.*?, '(.*?)'\)`, the helpers' literal included. Every single quote in that literal
  is escaped, so they never match there. The start keeps its double-quoted arguments, so nothing changes for them.

### 2026-12-13: the third review, the entire branch against main

- **Scope:** `git diff main...compute-floor -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'` at dcc767e, split in two
  areas: the helpers' compile cache (`core.py`, the `bridge` check, the unit tests, README.md), and the compute-floor
  fact (GUIDE.md, the `facts` check and its script, the two docstrings, ROADMAP.md).
- **How:** two Opus reviewers. No tests run, no probes: every suspicion was settled by reading, step 1's report
  included for TST-1361.
- **Not verified:** none.
- **Resolutions assessed:** SRV-364, TST-1356, TST-1357, TST-1358 hold. TST-1359 is questioned by TST-1362, TST-1360
  by TST-1363 (generation 2 each).
- **Findings:** TST-1361, TST-1362, TST-1363: 3 Low. The reviews look converged: an Opus round of the entire branch
  found only a few Low ones.
- **Longest chain still growing:** TST-1359 → TST-1362 and TST-1360 → TST-1363, generation 2.
- **Checked and found fine:** every server path that sends the helpers goes through the start; the template formats
  after `dedent`, and the helpers' literal stays on one line; `globals()` is the job's scope bare and in `_with_undo`;
  `_checked` keeps an error's last line only, so `<helpers>` changes nothing an agent sees; the new unit tests fail on
  the old code; the live check's `id()` comparison proves reuse; the fact check parses three values and fails on none;
  GUIDE.md's range matches the dated figures; no reference to the old check name is left. Harmless, outside the scope:
  `tests/unit/test_lifecycle_env.py:589`'s comment "the helpers' source comes first", now inside the start.

---

## High

## Medium-high

## Medium

## Low-medium

## Low

- [x] **AGT-156 · The runner's and the developer's files don't point at the new wait rule** · `.claude/agents/runner.md:33-37` · confirmed · found 2026-12-12 by a reviewer (Sonnet)
  - **Defect.** `runner.md`'s Long runs go in the background says to wait for the notification and not to poll a
    process by its PID, but nothing about a name, the cause of the incident. `developer.md` has no pointer, and the
    developer loads the `live-check` skill for live checks, not before a background unit run.
  - **Scenario.** A runner or a developer waiting for its background run reads its own file's wait rule and writes a
    loop on a name again.
  - **Fix.** One pointer in each file to the `live-check` skill, Waiting for a background run, where the file speaks of
    waiting for a run's end. The rule itself stays in the skill alone.
  - **Resolution: done**.
    - **Fix:** `runner.md`'s Long runs go in the background ends "Never wait for a run by a name in its command line
      (the `live-check` skill, Waiting for a background run)". `developer.md`'s bullet on stopping what it left
      running in the background ends with the same pointer. `docs/agent-workflow.md`'s list of the files that point
      at each `live-check` section names both.

- [x] **AGT-157 · The rule says "whoever started it", but its safe ways only work for a run the waiter started** · `.claude/skills/live-check/SKILL.md:120-125` · confirmed · found 2026-12-12 by a reviewer (Sonnet)
  - **Defect.** The paragraph opens "Waiting for a background run, a probe, a scratch run or a suite, whoever started
    it". The Bash tool's notification reaches only the agent whose command it was, and `wait` refuses a process that
    isn't a child of its shell. The `delegate` skill's pointer says such a command "never looks for a process by its
    name", which is broader than the rule's reason, a name in a command line.
  - **Scenario.** A reader waiting for a run another agent started finds no way that works.
  - **Fix.** Narrow the opening to a run the waiter started, and the pointer to "by a name in its command line".
  - **Resolution: done**.
    - **Fix:** the paragraph opens "Waiting for a background run that you started yourself, such as a probe, a scratch
      run or a suite", its bold title unchanged, and the `delegate` skill's pointer says "never looks for a process by
      a name in its command line".

- [x] **AGT-158 · The rule's facts don't say where they were measured, and its test's cap reads as the loops' own** · `.claude/skills/live-check/SKILL.md:123-134` · confirmed · found 2026-12-12 by a reviewer (Sonnet)
  - **Defect.** "The Bash tool runs each command in a `/bin/zsh -c` ..." and what `wait` returns and refuses were
    measured on macOS on 2026-12-12 (the developer's report), but the paragraph marks only the loops' results as
    measured. "one ran to its cap of 10 checks" doesn't say the test set that cap. The skill also covers Windows.
  - **Scenario.** A reader on another OS takes the zsh fact as theirs, or takes the cap for a limit the loops have.
  - **Fix.** Say the facts were measured on macOS on 2026-12-12, and that the cap was the test's.
  - **Resolution: done**.
    - **Fix:** the `wait` bullet and the `/bin/zsh -c` sentence are in the past tense, each "measured on macOS,
      2026-12-12", from the developer's runs of step 1. The loops' results say a test in a scratch shell capped each
      loop's checks, and "one ran to the test's cap of 10 checks".

- [x] **TST-1356 · The compute-floor fact check asserts two upper bounds that were measured only in a hidden Designer** · `tests/test_all_tools/facts/checks.py:284-302` · confirmed · found 2026-12-13 by a reviewer (Sonnet)
  - **Defect.** `check_compute_floor` asserts each compute's main-thread CPU under a quarter of its wall time, and a
    graph with no output node computed in under 0.25 s. `compute()` runs Designer's Qt events after each sleep (step 1),
    so `thread_time()` counts whatever those events do. The facts' preparations leave the graph open with the 3D view
    showing it, and the check also runs in a visible Designer (`ctx.was_running`), where the drawing runs inside
    `compute()`. Neither bound was measured there. The user's option A (2026-12-13): "No live check asserts a time".
  - **Scenario.** The facts category runs in a visible Designer whose 3D view draws during the compute: the CPU
    passes a quarter of the wall time, and the check fails while `compute()` is still a sleep.
  - **Fix.** The user's rule (2026-12-13): "anything that has low value but has complexity and risk should drop".
    Drop both bounds, the CPU figure and the graph with no output node. The check keeps each compute over 0.5 s and
    `SIZE=4x4`. GUIDE.md's compute() bullet drops "little of it Designer's main thread's CPU" and the instant return
    with no output node, or keeps them only as dated measurements.
  - **Resolution: done**.
    - **Fix:** `check_compute_floor` keeps three computes, each over 0.5 s, and `SIZE=4x4`. The CPU figure
      (`thread_time()`) and the graph with no output node are gone, and each printed line holds one number. GUIDE.md's
      compute() bullet no longer claims little main-thread CPU or an instant return without an output node.
    - **Evidence:** the fix only removes assertions, so no test was seen failing first. The check passed in scratch
      runs on the developer's Designer before and after the change, and after `/simplify`'s fixes (exit 0 each time).

- [x] **TST-1357 · GUIDE.md's compute() figures and the `sample` result carry no date or source** · `mcp_server/GUIDE.md:344-346` · confirmed · found 2026-12-13 by a reviewer (Sonnet)
  - **Defect.** The bullet says a compute "takes 0.9 to 1.5 s" for "a 3-node 4×4 graph and a 63-node one", and that a
    `sample` found the main thread sleeping in 2105 of 2111 samples. The check asserts only over 0.5 s, and
    `compute_floor.py`'s docstring records no seconds. Step 1 measured both (macOS, Designer 16.1.0, 2026-12-13: 1.18 to
    1.21 s at a sleep of 0.4 s, 1.48 to 1.51 s at 0.5 s), but nothing in the repository says when, where or on what.
    `function_states.py:7` and `function_nodes.py:29` copy "0.9 to 1.5 s".
  - **Scenario.** A reader on Windows or another Designer version takes the figures and the `sample` result as theirs,
    and a reviewer can't check them.
  - **Fix.** `compute_floor.py`'s docstring records the measured seconds and the `sample` result, dated, with the OS,
    the Designer version and the graphs. GUIDE.md says what the check asserts (over 0.5 s), then the measured range
    and the `sample` result with that date, OS and version. The two docstrings point at GUIDE.md instead of copying the
    figure.
  - **Resolution: done**.
    - **Fix:** `compute_floor.py`'s docstring records, dated 2026-12-13, macOS, Designer 16.1.0: step 1's figures
      (Designer hidden, 1.18 to 1.21 s per compute at sleeps of 0.4 s, 1.48 to 1.51 s at 0.5 s, and the `sample`
      result) and two scratch runs of the check (0.91 to 0.92 s, and 1.47 to 1.53 s). GUIDE.md says a compute takes
      over 0.5 s (the check), then the dated range of 0.91 to 1.53 s, the `sample` result and the script's path.
      `function_states.py` and `function_nodes.py` point at GUIDE.md and give no figure.

- [x] **TST-1358 · `compute_floor.py`'s docstring misreads SIZE and LARGER** · `tests/test_all_tools/facts/designer_scripts/compute_floor.py:3-6` · confirmed · found 2026-12-13 by a reviewer (Sonnet)
  - **Defect.** "Two computes of a 3-node 4x4 graph, as built and unchanged (SMALL, then SIZE)" reads as if SIZE were a
    compute with two numbers. It is the levels node's texture size. "one more with 60 nodes added and computed once
    (LARGER)" reads as if LARGER were the first compute after the nodes were added. The script times the unchanged
    recompute after that one.
  - **Scenario.** A reader changing the check parses SIZE as a compute, or times the wrong compute.
  - **Fix.** Say SMALL twice (as built, then unchanged), then `SIZE=WxH`, the levels node's texture size, then LARGER,
    the unchanged recompute once 60 nodes were added and computed once.
  - **Resolution: done**.
    - **Fix:** the docstring lists the printed lines in order: `SMALL=` twice (as built, then unchanged), `SIZE=WxH`
      (the levels node's texture size), then `LARGER=` (the unchanged recompute once 60 nodes were added and the graph
      computed once).

- [x] **SRV-364 · The kept helpers' key covers their text only, not how they are compiled** · `mcp_server/server_tools/core.py:536` · confirmed · found 2026-12-13 by a reviewer (Sonnet)
  - **Defect.** `_helpers_start` keys the kept code on `sha256(helpers)`. The file name `<helpers>` and the compile
    mode are part of the start's template, not of the key.
  - **Scenario.** A later change edits the template, for example the file name, and leaves the helpers' text alone. A
    Designer that stays open, such as the user's across a server restart, keeps running the code compiled under the
    old template until the helpers change or Designer restarts. `.claude/rules/designer-code.md` says a
    `server_tools/` change takes effect when the server restarts.
  - **Fix.** Key on the compile arguments with the text, in the same one line.
  - **Resolution: done**.
    - **Fix:** `_helpers_start` writes compile()'s arguments once, as the job passes them (the helpers' text, the file
      name `<helpers>` and the mode), and the key is the sha256 of that text. A change of the file name or the mode
      changes the key.
    - **Evidence:** `test_plugin.py::test_the_same_helpers_kept_compiled_otherwise_are_compiled_again` keeps an entry
      as the old start did (keyed by the text alone, compiled as `<old>`) and runs a job on the same text. It failed
      before the fix (the traceback named `<old>`) and passes after. The `bridge` helpers checks passed in scratch runs
      (exit 0, three times).

- [x] **TST-1359 · The kept-helpers live check's detail leaves out which job failed** · `tests/test_all_tools/bridge/checks.py:815-816` · confirmed · found 2026-12-13 by a reviewer (Sonnet)
  - **Defect.** The check's verdict needs `first_ok`, `second_ok` and `third_ok`, but its detail shows only whether
    the third job ran. A first or second job that fails after the start ran leaves the kept values right, so the check
    fails with a detail that shows right values and `(ran)`.
  - **Scenario.** The second `describe_node` returns an error: the check fails, and its line doesn't say why.
  - **Fix.** Show each job's outcome in the detail, with the error of one that failed (`.claude/rules/docs.md`,
    Outcome lines say what happened).
  - **Resolution: done**.
    - **Fix:** each of the check's three jobs reports what `sys` keeps, then its own outcome, `ran` or `failed:` with
      its error text, and the detail gives all three. The check no longer works out the key itself: the unit tests hold
      that formula since SRV-364.
    - **Evidence:** only the detail changed, so no test could fail first. The scratch run's PASS line shows the three
      outcomes.
  - Questioned by TST-1362 (2026-12-13).

- [x] **TST-1360 · `ran = []` in the kept-helpers unit test has no type** · `tests/unit/test_plugin.py:889` · confirmed · found 2026-12-13 by a reviewer (Sonnet)
  - **Defect.** `plugin._run(...)['output']` is `Any`, so mypy infers `ran` as `list[Any]`, and the test compares it
    with a list of strings.
  - **Scenario.** A later change appends a non-string, and mypy doesn't say so.
  - **Fix.** `ran: list[str] = []` (`.claude/rules/python.md`, the most specific type that fits).
  - **Resolution: done**.
    - **Fix:** `ran: list[str] = []`. Lint and types pass.
  - Questioned by TST-1363 (2026-12-13).

- [x] **TST-1361 · Two of step 1's answers about compute() are recorded only where the branch's end removes them** · `tests/test_all_tools/facts/designer_scripts/compute_floor.py:8-14` · confirmed · found 2026-12-13 by a reviewer (Opus)
  - **Defect.** Step 1 found that Designer runs its Qt events after each of compute()'s sleeps, so a script's 0 ms
    QTimer fired inside the compute, and that no context tried shortened the sleeps: the plugin's tracer off, no undo
    transaction, the graph open in the editor or not, the 3D dock hidden, Designer on screen, no App Nap, a 0 ms timer,
    events pumped from inside the compute. TST-1356's fix took the first out of GUIDE.md, and the script's docstring
    records neither. Only PLAN.md and REVIEW.md's log hold them.
  - **Scenario.** A script that starts a QTimer and computes doesn't expect the timer to fire inside the compute, and a
    later session on compute()'s floor measures the contexts again.
  - **Fix.** One or two dated sentences in the script's docstring, in the form TST-1357 used. GUIDE.md stays as it is.
  - **Resolution: done**.
    - **Fix:** `compute_floor.py`'s docstring has an item for step 1's other scratch probes, dated 2026-12-13, macOS,
      Designer 16.1.0: Designer ran its Qt events after each sleep, so a script's 0 ms QTimer fired inside the compute,
      and none of the contexts tried shortened the sleeps (the list above). GUIDE.md is unchanged.

- [x] **TST-1362 · The kept-helpers live check says the unit tests fix which key the helpers get, and none does** · `tests/test_all_tools/bridge/checks.py:794-795` · confirmed · follows TST-1359, generation 2 · found 2026-12-13 by a reviewer (Opus)
  - **Defect.** The docstring says "Which key the helpers' text and compile() give is the unit tests'", and TST-1359's
    resolution says the unit tests hold that formula. The fix of TST-1359 removed the one unit assertion on the key.
    The unit tests now check that the same start compiles once, that another text compiles again, and that the key
    isn't the text's alone (SRV-364), not that the file name and the mode are in it. README.md's helpers row says "by
    a hash of its text", which SRV-364 widened.
  - **Scenario.** A reader takes the key's formula as tested. A change that moves `"<helpers>"` out of the hashed
    arguments passes every test.
  - **Fix.** Narrow the sentence to what the unit tests check: when the key changes. Add no test (the user's rule on
    low value against complexity). Say in README.md's row that the hash covers the text and how it is compiled.
  - **Resolution: done**.
    - **Fix:** the live check's docstring says the unit tests check that other helpers, and the same ones kept compiled
      in another way, are compiled again: what they observe, not the key's formula. README.md's helpers row says the
      hash covers the text and how it is compiled. No test added.

- [x] **TST-1363 · The new plugin unit tests keep `_run`'s result as an implicit `Any`** · `tests/unit/test_plugin.py:877` · confirmed · follows TST-1360, generation 2 · found 2026-12-13 by a reviewer (Opus)
  - **Defect.** `result = plugin._run(...)` at lines 877, 905, 926 and 940 is `Any`, since the `plugin` fixture is a
    module, so mypy checks none of `result['ok']`, `['output']` or `['error']`. `test_plugin.py` already imports
    `Reply`.
  - **Scenario.** A mistyped key such as `result['outptu']` passes mypy.
  - **Fix.** `result: Reply = ...` on those four lines (`.claude/rules/python.md`). The older lines with the same
    pattern are outside the diff.
  - **Resolution: done**.
    - **Fix:** `result: Reply = plugin._run(...)` on the four lines of the new tests. The older lines of the file are
      outside the diff. Lint and types pass.
