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

**Last used:** PLG-45, SRV-363, HLP-395, INS-94, TST-1355, AGT-158.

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
| Low | 0 | 3 |
| **Total** | **0** | **3** |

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
| **Total** | | **3** | **3 [3 Low]** | **3 [3 Low]** | **524,055** | **15 min** |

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

