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
user, <date>)`. Format and rules: `.claude/skills/project-code-review/` (SKILL.md, this template).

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
`mcp_server/server.py`, `server_tools/` and `designer_preferences.py`, **HLP** `mcp_server/designer_helpers/`, **INS**
installer, uninstaller, command-line client, example and `scripts/`, **TST** tests and the docs outside `.claude/`,
**AGT** everything in `.claude/` (agents, hooks, skills, rules, `settings.json`). A finding over several files takes
the prefix of its first location. A new area gets a new prefix, added here.

**Last used:** PLG-0, SRV-0, HLP-0, INS-0, TST-0, AGT-0.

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
| Low | 0 | 0 |
| **Total** | **0** | **0** |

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

## Review log

<!-- One entry per review, newest last. -->

### YYYY-MM-DD: <scope, e.g. whole project, or a branch's diff>

- **Scope:** <the commits reviewed, as the command that printed the diff
  (`git diff <last> <this> -- . ':(exclude)PLAN.md'`), or the files of a whole-project review or an area>.
- **How:** <who reviewed which areas; no tests run; the lead agent's scratch probes in Designer, and what they measured;
  the suspicions settled as wrong or not worth a fix, and why>.
- **Not verified:** <only suspicions a limitation kept from being checked here (not ones a scratch probe could check):
  the suspicion, what was tried, the limitation, what would check it; none, if none>.
- **Resolutions assessed:** <earlier resolved entries checked; which hold up, and which were
  questioned (by which new ID)>.
- **Findings:** <IDs added, with counts per severity; duplicates merged>.
- **Suggested order:** <optional: which findings to address first, and why>.
- **Simplifications:** <optional: worthwhile refactors that aren't defects; those the branch can't take on proposed for
  `ROADMAP.md` (the `delegate` skill, What looks like a ROADMAP proposal)>.
- **Checked and found fine:** <what was examined and holds, so the next review needn't redo it>.

---

## High

<!-- Each finding is one list item starting with a checkbox. Unchecked = open. -->

- [ ] **ID · One-line title of the defect** · `path/to/file.py:line-line` · confirmed | measured · found YYYY-MM-DD by `<who> (<model>)`
  - **Defect.** What is wrong, in one or two sentences, quoting the code where it helps.
  - **Scenario.** Concrete inputs or state, and what goes wrong for the user or the agent.
  - **Fix.** The suggested fix.

- [x] **ID · Title of a resolved finding** · `path:line` · confirmed · found YYYY-MM-DD by `<who> (<model>)`
  - **Defect.** …
  - **Scenario.** …
  - **Fix.** …
  - **Resolution: done | not a bug | not reproducible | won't fix | moved to ROADMAP.md**.
    <!-- A finding that questions an earlier resolution adds "· follows ID, generation N" to its
         title line (`.claude/agents/code-reviewer.md`, Follow-up chains). -->

    - **Test:** the test that reproduced it, and how it failed (or showed it doesn't happen); a live self-test check, in
      its scratch run.
    - **Cause:** why the code failed: the root cause, not the symptom. (When fixed.)
    - **Fix:** how it was fixed: what changed, and where. (When fixed.)
    - **Also covered:** the same pattern searched for elsewhere, and what was found. (When fixed.)
    - **Why not:** why it doesn't happen, with the evidence. (When false.)

## Medium-high

## Medium

## Low-medium

## Low
