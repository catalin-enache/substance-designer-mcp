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

**Last used:** PLG-45, SRV-345, HLP-372, INS-51, TST-1223, AGT-140.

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
| Medium | 0 | 1 |
| Low-medium | 0 | 5 |
| Low | 0 | 34 |
| **Total** | **0** | **40** |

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
| 2026-12-04, step 1 (the codes, and each agent's own gate) | Opus (developer) | 1 | 0 | 0 | 474,962 | 41 min |
| 2026-12-04, first review (step 1) | Sonnet | 2 | 7 [1 Low-medium, 6 Low] | 7 [1 Low-medium, 6 Low] | 455,666 | 13 min |
| 2026-12-04, the first review's fixes | Opus (developer) | 1 | 0 | 0 | 81,790 | 15 min |
| 2026-12-04, second review (the first one's fixes) | Sonnet | 1 | 3 [3 Low] | 3 [3 Low] | 212,980 | 11 min |
| 2026-12-04, the second review's fixes and step 2 (undo, and the graph named) | Opus (developer) | 1 | 0 | 0 | 543,322 | 35 min |
| 2026-12-04, third review (step 2) | Sonnet | 2 | 8 [1 Low-medium, 7 Low] | 8 [1 Low-medium, 7 Low] | 545,232 | 13 min |
| 2026-12-04, the third review's fixes | Opus (developer) | 1 | 0 | 0 | 188,620 | 34 min |
| 2026-12-04, fourth review (the third one's fixes) | Sonnet | 1 | 2 [1 Low-medium, 1 Low] | 2 [1 Low-medium, 1 Low] | 284,461 | 13 min |
| 2026-12-04, the fourth review's fixes, and steps 3 and 4 (the suite of Claude Code, the docs) | Opus (developer) | 1 | 1 [1 Low] | 1 [1 Low] | 555,857 | 53 min |
| 2026-12-04, fifth review (steps 3 and 4) | Sonnet | 1 | 7 [7 Low] | 7 [7 Low] | 281,613 | 18 min |
| 2026-12-04, the fifth review's fixes | Opus (developer) | 1 | 1 [1 Medium] | 1 [1 Medium] | 75,120 | 14 min |
| 2026-12-04, SRV-338's fix | Opus (developer) | 1 | 0 | 0 | 90,018 | 17 min |
| 2026-12-04, sixth review (the entire branch) | Opus | 2 | 6 [2 Low-medium, 4 Low] | 6 [2 Low-medium, 4 Low] | 620,123 | 8 min |
| 2026-12-04, the sixth review's fixes | Opus (developer) | 1 | 0 | 0 | 140,062 | 26 min |
| 2026-12-04, seventh review (the entire branch again) | Opus | 1 | 4 [4 Low] | 4 [4 Low] | 346,738 | 7 min |
| 2026-12-04, the seventh review's fixes | Opus (developer) | 1 | 0 | 0 | 180,268 | 9 min |
| **Total** | | **19** | **39 [1 Medium, 5 Low-medium, 33 Low]** | **39 [1 Medium, 5 Low-medium, 33 Low]** | **5,076,832** | **327 min** |

## Review log

### 2026-12-04: first review, step 1 (the codes, and each agent's own gate)

- **Scope:** `git diff 25922a5 1cf1849 -- . ':(exclude)PLAN.md'`.
- **How:** two reviewers (Sonnet): one the server and its unit tests, the other the live self-test's side, the docs and
  every text an agent reads. No tests run. The lead settled each suspicion by reading. Settled as wrong: that a list can
  hold `zzzz9`, the unknown code of the tests, since it has five characters and a code has four. Not worth a fix: the
  carry-over's swap between two readings at once of the same used-up list, which only the same agent can make, and which
  gives it nothing it didn't have.
- **Not verified:** one run of the `bridge` category failed "no job starts sooner than the plugin's wait" (222 ms, not
  33) in a Designer the developer had left running from earlier runs. It passed in three later runs, each in a Designer
  just started, and the check talks to the plugin directly, not through this branch's code.
- **Resolutions assessed:** none in scope.
- **Findings:** 7: 1 Low-medium (SRV-328), 6 Low (SRV-329 to SRV-331, TST-1205 to TST-1207).
- **Suggested order:** SRV-328 to SRV-331 together, as they change the same texts, then the tests.
- **Checked and found fine:** every gated call spends a code before anything else, and one code never passes twice; the
  carry-over of a used-up list, once only; which agent a call counts for, which can't leak into another call; no refusal
  holds a code or a receipt; the schemas; the self-test's helpers with calls at once; the gate's live check; the test of
  the parameters passed live, not weakened for any other parameter; no text of the old gate left.

### 2026-12-04: second review, the fixes of the first

- **Scope:** `git diff 819fede 5da8295 -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer (Sonnet), no tests run. The lead settled each suspicion by reading. Not worth a fix: the refusal
  of a misspelled parameter doesn't say that its code is used. The core does, both agents of the trials went on with the
  next code, and the refusal of the spent one names the next call.
- **Not verified:** none.
- **Resolutions assessed:** SRV-328 to SRV-331 and TST-1205 to TST-1207. All hold. SRV-332 and SRV-333 follow SRV-328,
  and AGT-140 follows SRV-329, for texts their fixes left.
- **Findings:** 3 Low: SRV-332, SRV-333, AGT-140. Longest chain: generation 2.
- **Checked and found fine:** each refusal's next call works as written, for a subagent, after a compaction, after a
  restart and with a list used up; no refusal holds a code; the codes stay hard to guess without the all-letter ones, and
  making a list can't run short; the fixture that replaces the tools' functions takes no real check away.

### 2026-12-04: third review, step 2 (undo, and the graph named)

- **Scope:** `git diff 5da8295 efd7c3f -- . ':(exclude)PLAN.md'`.
- **How:** two reviewers (Sonnet): one the server, the code it sends into Designer and their unit tests, the other the
  live self-test's side and every text. No tests run. The lead settled each suspicion by reading. Not worth a fix: with
  two open graphs of one name, a tool takes the one in the editor, which another agent's `open_graph` can change (as with
  one agent before; the guide's section on splitting work will ask for names that differ); the graph rule's refusal
  doesn't say that its code is used, as the core does; the minutes in `categories.py`'s comments, which the next full
  run gives.
- **Not verified:** none.
- **Resolutions assessed:** SRV-332, SRV-333 and AGT-140 hold. No chain grows.
- **Findings:** 8: 1 Low-medium (SRV-334), 7 Low (SRV-335 to SRV-337, HLP-371, HLP-372, TST-1208, TST-1209).
- **Checked and found fine:** no way for one agent's undo to take another's step without `include_others`, with a Redo, a
  rollback, steps Designer names alike and reads in between; the lock of `STEPS`; which agent a step belongs to; the graph
  rule on each of its 20 tools, with null, an empty string and 'null'; both new live checks, which fail on a server
  without the rules and leave nothing behind; no category of the self-test makes a second agent by accident; no text left
  saying that a session's agents share one undo.

### 2026-12-04: fourth review, the fixes of the third

- **Scope:** `git diff de0ca33 809fba3 -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer (Sonnet), no tests run. The lead settled each suspicion by reading. Not worth a fix: an
  `undo_edits` that fails for another reason, such as Designer not answering, uses up the refusal before it, so the next
  call is refused once more and names the steps again.
- **Not verified:** once, in a probe of the developer's, `open_graph` was refused with a node's own function in front of
  the editor, and the function stayed there. Six later tries opened the graph. The code is older than this branch, and
  what would check it is the same probe under load.
- **Resolutions assessed:** SRV-334 to SRV-337, HLP-371, HLP-372, TST-1208 and TST-1209 hold in the code. TST-1210 follows
  HLP-371, for a check its fix left.
- **Findings:** 2: 1 Low-medium (TST-1210), 1 Low (TST-1211). Longest chain: generation 2.
- **Checked and found fine:** `include_others` with steps named alike, another count, a step landed or gone, and two
  agents refused at once; no edit or save reaches a library package through the open graph's name; the checks that hold
  Designer's queue always let it go; the facts added to GUIDE.md.

### 2026-12-04: fifth review, steps 3 and 4 (the suite of Claude Code, the docs)

- **Scope:** `git diff 07fc6a9 94cf4ab -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer (Sonnet), no tests run. The lead settled each suspicion by reading, and by counting the keys of
  `~/.claude.json`. Settled as wrong: that the token figures of the guide are guesses, as the developer measured them; that
  every session leaves an entry in `~/.claude.json`, as only those with a `/clear` did (TST-1213). Not worth a fix:
  `--only` given one check twice; the cost printed for Sonnet with another `--model`; a FAIL when an agent passes a made-up
  `last_code`, which is a slip worth seeing and happened in none of the trials.
- **Not verified:** none.
- **Resolutions assessed:** TST-1210 to TST-1212 hold. No chain grows.
- **Findings:** 7 Low (TST-1213 to TST-1219).
- **Checked and found fine:** the judge, on each way an agent could go on without the guide; what the suite removes, which
  can only be its own folders; the user's token, never read; Ctrl-C and a missing `claude`; nothing starts it by accident;
  each text on when it runs; items 135 and 136 of ROADMAP.md; the guide's section against the code.

### 2026-12-04: sixth review, the entire branch (Opus)

- **Scope:** `git diff main...e008fde -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`.
- **How:** two reviewers (Opus): one the server, the code it sends into Designer and their unit tests, the other both live
  suites, their unit tests and every text. No tests run. The lead settled each suspicion by reading. Two suspicions on the
  undo and one on its text's order are one finding, as one design removes them (SRV-339). Settled as no bug here: a code
  made only of digits, sent by a client as a number. About 1,900 calls of the trials held around ten such codes, and none
  was refused for it.
- **Not verified:** the same in Claude Desktop, which isn't measured yet (ROADMAP item 136). Each code starts with a letter
  from now on, in SRV-341's fix, so it can't come up.
- **Resolutions assessed:** every one of the branch. All hold but SRV-338, which brings SRV-339. SRV-334 holds for the count
  its refusal gives, and not for a lower one, which SRV-339 covers too.
- **Findings:** 6: 2 Low-medium (SRV-339, SRV-340), 4 Low (SRV-341, SRV-342, TST-1220, TST-1221). Longest chain: SRV-334,
  SRV-338, SRV-339, so the design is changed and not patched (AGENTS.md, Rethink the design when fixes chain).
- **Suggested order:** SRV-339 first, as it takes code and text away.
- **Checked and found fine:** no call reaches Designer without an unused code; no write reaches a library package; the graph
  rule on every tool; locks and threads; each category of the self-test against the new behaviour, its codes, its texts and
  its several servers; what the suite of Claude Code moves and removes; the texts against each other and the code, but for
  the findings.

### 2026-12-04: seventh review, the entire branch again (Opus)

- **Scope:** `git diff main...18f9c7a -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`, the fixes of the sixth review
  (`git diff e6ba2d2 18f9c7a`) read hardest.
- **How:** one reviewer (Opus), no tests run. The lead settled each suspicion by reading. Rated Low, not Low-medium as
  reported: TST-1222, as its fix is a sentence of the guide. Not worth a fix: the bridge check that asks for the Parameters
  panel beside a user's Designer off macOS.
- **Not verified:** none.
- **Resolutions assessed:** SRV-339 to SRV-342, TST-1220 and TST-1221 hold in the code. Three texts are left: TST-1222 follows
  SRV-340, SRV-343 follows SRV-339, SRV-345 follows SRV-342.
- **Findings:** 4 Low (SRV-343 to SRV-345, TST-1222), each a text. Longest chain: SRV-343, generation 3. **The reviews look
  converged.**
- **Checked and found fine:** `undo_edits` state by state, with one agent and with several: the next call that a refusal
  gives works, and takes back what was named; one agent alone has what it has on main; every live check that shoots a panel or
  undoes, replayed by hand against the new replies; the unit suite's readers of changed texts; the suite of Claude Code.

---

## High

## Medium-high

## Medium

- [x] **SRV-338 · The main session can't take back a subagent's step without losing one of its own** · `mcp_server/server_tools/undo.py`, `mcp_server/designer_rollback.py` (`undo_session`) · confirmed · found 2026-12-04 by the developer (Opus)
  - **Defect.** `undo_edits` goes down to the caller's own last `count` edits, and undoes them and all on top. So
    `include_others` takes the main session's own edit along with the subagent's. With no edit of its own, the main session
    is refused: "no call of yours has its step in Designer's Undo list". The approved step says that it takes the
    subagent's steps back with `include_others`. Before this branch, `undo_edits` did, as the steps were the session's.
  - **Scenario.** The main session has subagents build a graph and looks at the result. The user says to undo what the
    second one did. No call does it: the main session has made no edit, and the subagent has ended.
  - **Fix.** With `include_others`, `count` counts the newest edits of every agent of the session. The call still takes back
    only steps that the refusal just before it named: those in the way are the first of the named ones, in their order. A
    call without it, when the newest edits aren't the caller's, is refused and names them, also when the caller has none. So
    after a refusal over one subagent's step, `undo_edits(include_others=true)` takes back that one, and a higher count goes
    on to the caller's own. The steps that aren't this session's are undone on the way, uncounted, as today.
  - **Resolution: done**.
    - **Test:** the batch check `check_undo_edits_takes_back_another_agents_step_alone`: on the old server, a main agent
      with no edit was refused with "no call of yours", and one with an edit under a subagent's lost both. Now it takes
      one subagent's step, and the other's stays. New cases in `tests/unit/test_undo_edits.py` and
      `tests/unit/test_rollback.py`, checked against 8 broken versions of the code.
    - **Cause:** the job went down to the caller's own last edits, and was never given the other agents' to count.
    - **Fix:** the job gets every agent's steps and whether the caller made each. With `include_others`, every agent's
      edits count, and the steps in the way must be the first of those named. A caller with no edit listed is refused
      over the newest ones. The refusal gives the count that goes through all it names.
    - **Also covered:** every `include_others` in the repository. Two older live checks pass a higher count.
  - Questioned by SRV-339 (2026-12-04)

## Low-medium

- [x] **SRV-328 · After a restart of the server, or with a list used up, the refusals send the agent to its next code** · `mcp_server/server_tools/guide_reading.py:41-45,199-205` · confirmed · found 2026-12-04 by two reviewers (Sonnet)
  - **Defect.** `CODE_REFUSED` is one text for a missing, an unknown and a spent code: "Take the next code of the list
    that the Designer guide ended with. If you no longer see that list ...". An agent whose server restarted still sees
    its list, and every code of it is unknown. The refusal of its `last_code` then says to "pass the last guide_code you
    used", which it did. An agent whose list is used up sees the list too, with no next code.
  - **Scenario.** The user reconnects `/mcp` in the middle of a session, as this project's work does often. The agent
    sends its next code, is refused, and is told to take the next one again. Nothing it reads names a restart.
  - **Fix.** A text of its own for each case: no code; a code this server never gave, which a restart explains, so the
    guide is read again; a spent code, so the next one, or the guide again when none is left or the list is gone. An
    unknown `last_code` isn't refused: the core is given with its list, and says before the list that the code wasn't
    known, so the agent counts as a new one, and that with a typing error it calls again with the right one.
  - **Resolution: done**.
    - **Test:** `test_a_restarted_server_leads_the_agent_to_a_new_list` and `test_each_refusal_says_the_call_to_make`
      (`tests/unit/test_guide_codes.py`), failing on the old texts: the old server refused the `last_code`, and one text
      served every case.
    - **Cause:** one refusal covered three situations.
    - **Fix:** `NO_CODE`, `UNKNOWN_CODE` and `SPENT_CODE`, each naming its one next call. An unknown `last_code` gives
      the core, with a note before the list (`NEW_AGENT`). Tried with Sonnet, twice, through a restart of the real
      server mid-session: both agents were refused once, then read the guide with their last code.
  - Questioned by SRV-332 (2026-12-04)
  - Questioned by SRV-333 (2026-12-04)

- [x] **SRV-334 · `include_others` takes back more than the refusal named, and the refusal can read as leave for the user's steps** · `mcp_server/server_tools/undo.py:28-36,137-148`, `mcp_server/designer_rollback.py` (`undo_session`) · confirmed · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** `include_others` undoes whatever is on top when the job runs, down to the caller's last edit asked for, not
    the steps the refusal named. And when another agent's step and one of the user's are both in the way, the refusal says
    first that the main session may take the agent's back with `include_others`, though that one call takes the user's
    too.
  - **Scenario.** The main session is refused over a subagent's step and calls again with `include_others`. The subagent,
    still at work, has made another step meanwhile: it is gone too, and the subagent never learns it.
  - **Fix.** `include_others` takes back the steps that the agent's last refusal named, and no others: the job is given
    their names, and when the steps in the way are no longer those, it refuses again and names them. With a step that isn't
    this session's among them, the refusal says that the one call takes both kinds, so the user is asked first.
  - **Resolution: done**.
    - **Test:** the batch check `check_undo_edits_takes_back_no_step_that_landed_after_the_refusal`: on the old server,
      `include_others` with no refusal before it took the other agent's step. Unit tests cover steps named alike,
      another order, a step gone and one refusal for each agent (`tests/unit/test_undo_edits.py`).
    - **Cause:** the job was given a flag, not names.
    - **Fix:** `NAMED` (`undo.py`) keeps the names of each agent's last refusal, for its next `undo_edits` only. The job
      compares them, as a list, with the steps in the way, then undoes. The refusal names each step with its kind, and
      says that the call takes all of them and to ask the user first when one isn't this session's.
    - **Also covered:** no live check sent `include_others` without a refusal but the one of the steps beyond the list,
      which is refused earlier.

- [x] **TST-1210 · The lookup category still checks the library refusal's old text** · `tests/test_all_tools/lookup/checks.py:44-55` · confirmed · follows HLP-371, generation 2 · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** "a loaded Designer library graph is" is in no code any more. The refusal says "No user graph is named 'bevel',
    only a graph of Designer's library" since HLP-371.
  - **Scenario.** The lookup category fails in the next full run.
  - **Fix.** The check expects the new text.
  - **Resolution: done**.
    - **Test:** the whole lookup category failed on that one check, with the new refusal in its detail.
    - **Cause:** HLP-371's fix changed the text, and the category wasn't run then.
    - **Fix:** the check expects the new text: 13 of 13 in a fresh Designer.
    - **Also covered:** a script compared every string of the tests with the texts this branch removed from
      `mcp_server`, and found no other stale one.

- [x] **SRV-339 · `count` of `undo_edits` has three meanings, and a confirmed call can take back a step that no refusal named** · `mcp_server/designer_rollback.py` (`undo_session`), `mcp_server/server_tools/undo.py` · confirmed · follows SRV-338, generation 2 · found 2026-12-04 by two reviewers (Opus)
  - **Defect.** `count` is the caller's own edits. With `include_others` it is every agent's, and in a plain call when
    none of the caller's is listed too. The job compares only the steps in the way with those named, not the whole plan.
    And the refusal gives the call to make before it says to ask the user.
  - **Scenario.** The list is a subagent's S over the main session's M. The main session is refused over S, and wants S
    alone. Before it calls again, the user undoes S. `undo_edits(include_others=true)` then takes back M, which no
    refusal named. Or: the main session has no step left, and calls once more. The refusal says that `include_others`
    takes the others' steps back "with what you asked for", and it loses a subagent's good step and none of its own.
  - **Fix.** One rule. `count` is always the newest edits of this session, whichever agent made them, reads left out.
    When all the steps down to there are the caller's, they are undone. If not, nothing is, and the refusal names the
    whole plan, each step marked. With `include_others`, the call goes through only if its plan, reads left out, is the
    beginning of what the refusal just before it named. If it isn't, it refuses and names it anew. When a step isn't
    this session's, the refusal says to ask the user first, and then the call.
  - **Resolution: done**.
    - **Test:** the batch check `check_undo_edits_takes_back_another_agents_step_alone`: on the old server, the main
      agent's own edit went, which no refusal had named. The cases of `tests/unit/test_rollback.py` test one path again.
      15 broken versions of the code, each caught.
    - **Cause:** only the steps in the way were compared, and `count` had changed its meaning twice.
    - **Fix:** the one rule of the entry. `undo_session` judges the whole plan: a plain call needs all of it to be the
      caller's, and `include_others` needs the beginning of what was named. The branch on the caller's own edits, the
      counts worked out and the refusal with nothing to name are gone. A count that reaches past an agent's own steps
      into another's is refused, where it took its own before. With no step to ask the user about, the refusal doesn't
      speak of the user.
    - **Also covered:** every text on `count` and `include_others`. What agents read of `undo_edits` went from 2,223 to
      1,946 characters.
  - Questioned by SRV-343 (2026-12-04)

- [x] **SRV-340 · With several agents, a screenshot can show another agent's graph, and nothing says so** · `mcp_server/server_tools/views.py:38-44,318`, `mcp_server/designer_helpers/screenshots.py:231-236`, `mcp_server/GUIDE.md:20-22` · confirmed · found 2026-12-04 by a reviewer (Opus)
  - **Defect.** `screenshot_designer('graph' | '2d' | 'window' | 'parameters')` shows the open graph, and the graph rule
    leaves it out by design. The helper prints which graph is in the editor, and the server drops that line. The guide
    says that a call that would work on the open graph is refused.
  - **Scenario.** A subagent opens its graph and takes a shot, as the guide says. Another's `open_graph` lands in
    between. It gets a picture of the other graph, and changes its own by what it saw.
  - **Fix.** The line comes beside the image for those panels. The guide says that a screenshot isn't refused, and names
    the graph it shows.
  - **Resolution: done**.
    - **Test:** `tests/unit/test_panel_shot.py`, and the bridge check of a second agent: the old server's shots said
      nothing.
    - **Cause:** the server returns only the lines it knows, and that one wasn't among them.
    - **Fix:** the shots of 'graph', '2d', 'window' and 'parameters' say "Shot: the graph in Designer's editor is X".
      The guide says that a screenshot isn't refused, and names the open graph.
  - Questioned by TST-1222 (2026-12-04)

## Low

- [x] **SRV-329 · The texts don't say right which calls take a code** · `mcp_server/server_tools/guide_reading.py:210`, `core.py:82-94`, `guide.py:48`, `README.md:48`, `.claude/rules/designer-code.md:34-37` · confirmed · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** The core ends with "Every call of another tool needs a guide_code from this list". `cancel_designer_job`
    takes none, and the call is refused for an unknown parameter when it gets one. `get_guide('scripting', ...)` and
    `get_guide(receipt=...)` do take one, though `get_guide` isn't "another tool". The other texts leave out one or the
    other.
  - **Scenario.** An agent that wants to stop a runaway job passes a code, as the core says, and its cancel is refused
    once. Another reads its first scripting section without a code, and is refused once.
  - **Fix.** The core's end says both: every call but `cancel_designer_job`'s and the reading of the core itself takes a
    code, the scripting part's sections and its receipt included. The other texts agree with it.
  - **Resolution: done**.
    - **Test:** assertions on the core's end, the instructions, `get_guide`'s description, AGENTS.md and README.md
      (`tests/unit/test_guide.py`), all failing on the old texts.
    - **Cause:** each text said "the other tools", and left out `cancel_designer_job` or the scripting part.
    - **Fix:** one rule in all of them, GUIDE.md and `.claude/rules/designer-code.md` too. The core's end is rewritten
      as a whole.
  - Questioned by AGT-140 (2026-12-04)

- [x] **SRV-330 · No text says that a call that fails has used its code** · `mcp_server/server_tools/guide_reading.py:208-219` · confirmed · found 2026-12-04 by two reviewers (Sonnet)
  - **Defect.** `_Server.call_tool` spends the code before it checks the arguments, on purpose
    (`test_a_call_refused_for_its_arguments_spends_its_code`). The agent isn't told.
  - **Scenario.** A call with a misspelled parameter is refused, the agent sends it again with the same code, and is
    refused a second time.
  - **Fix.** One sentence at the core's end: a call that fails has used its code too.
  - **Resolution: done**.
    - **Test:** `test_the_core_ends_with_the_rules_of_its_codes`, failing on the old text.
    - **Cause:** no text said it.
    - **Fix:** the core's end says "Each code works once, even if the call fails". In both trial sessions, the agent
      went on with the next code after a misspelled parameter.

- [x] **SRV-331 · Handing back the scripting receipt answers "Every tool now runs"** · `mcp_server/server_tools/guide_reading.py:143` · confirmed · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** It was true when the core had a receipt too. Now the other tools ran before it, and each call still
    needs a code.
  - **Scenario.** The agent reads that everything is open, and may take the codes as no longer needed.
  - **Fix.** It says that the two code tools now run, with the next code as any call.
  - **Resolution: done**.
    - **Test:** `test_the_receipt_handed_back_opens_the_tools_and_asks_to_tell_the_user`, failing on the old answer.
    - **Cause:** the sentence dated from the core's receipt.
    - **Fix:** it names the two code tools, "each call with the next code".

- [x] **TST-1205 · Two checks that no refusal holds a code can fail at random** · `tests/unit/test_guide_codes.py:420`, `tests/test_all_tools/bridge/checks.py:456` · confirmed · found 2026-12-04 by two reviewers (Sonnet)
  - **Defect.** Both compare the words of the refusals with the codes given. Words such as `next`, `that`, `read` and
    `used` are possible codes: four characters of `CODE_ALPHABET`. With 100 to 300 codes given, about 1 run in 1,000
    fails. The comparison also misses a code beside punctuation, such as `'abcd'`.
  - **Scenario.** A final check fails on a refusal that holds no code.
  - **Fix.** The words are taken without their punctuation, and a word of the texts themselves can't be a code there: in
    the unit test by an alphabet that makes no word, in the live check by leaving out the words the texts always hold.
  - **Resolution: done**.
    - **Test:** `test_each_reading_gives_a_list_of_its_own`, failing with "no code is a word".
    - **Cause:** `next` or `read` could be a code.
    - **Fix:** simpler than suggested: the server gives no code made only of letters (`Reader`), so no word is one. Both
      checks compare the words without their punctuation, and a quoted code given away now fails the unit test.

- [x] **TST-1206 · The calls that two refusals teach are in no test, and an assertion can't fail** · `tests/unit/test_guide_codes.py:278,370` · confirmed · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** `SECTIONS_NOT_READ` and `SCRIPTING_NOT_CONFIRMED` say the call to make, with its `guide_code`. The tests
    compare the refusals with the constants themselves, where `test_each_refusal_says_the_call_to_make`, now gone,
    checked the calls. And `agent.read(last_code='')` sends no `last_code` at all, so the line for "a client's empty
    value is none given" tests nothing.
  - **Scenario.** An edit drops `guide_code` from a refusal, and an agent that follows it is refused again.
  - **Fix.** Each refusal's call is checked by its text. The empty `last_code` is sent as it is.
  - **Resolution: done**.
    - **Test:** each refusal's call is checked by its text: dropping `guide_code` from `SECTIONS_NOT_READ` fails it.
      `test_an_empty_last_code_is_none_given` sends the empty value, and fails when it is taken as given.
    - **Cause:** the tests compared the constants with themselves, and the helper dropped the empty value.
    - **Fix:** the assertions above.

- [x] **TST-1207 · A test of the gate calls every tool, whose functions would run if the gate broke** · `tests/unit/test_guide_codes.py:106-130` · confirmed · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** `test_a_call_without_an_unused_code_is_refused_before_it_runs` calls each tool with no arguments and
    leaves the tools' functions in place. Only the bridge is replaced.
  - **Scenario.** The gate breaks while someone works on it, and the test starts a Designer on the machine, or quits one
    an agent started.
  - **Fix.** Each tool's function is replaced by one that fails the test, as
    `test_an_argument_a_tool_doesnt_have_is_refused_before_designer` does (`tests/unit/test_server.py`).
  - **Resolution: done**.
    - **Test:** with the gate opened for `launch_designer`, the test fails and names it, and no Designer starts.
    - **Cause:** only the bridge was replaced.
    - **Fix:** a fixture, `ran` (`tests/unit/conftest.py`), replaces every tool's function but `get_guide`'s.
    - **Also covered:** the test of unknown arguments in `tests/unit/test_server.py` uses the same fixture.

- [x] **SRV-332 · "The last code you used" can be read as a code the agent made up** · `mcp_server/server_tools/guide_reading.py:57-70`, `guide.py:38-44` · confirmed · follows SRV-328, generation 2 · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** Agents make codes up at times, which the comment above `UNKNOWN_CODE` says. That refusal then asks for
    "the last code you used", and the made-up one is the last it sent.
  - **Scenario.** An agent whose list is used up sends a made-up code, is refused, and passes it as `last_code`. It counts
    as a new agent: its reading of the scripting part is gone, and so are its steps for `undo_edits` after step 2.
  - **Fix.** The texts say the last code of its list that the agent used.
  - **Resolution: done**.
    - **Test:** `test_each_text_asking_for_the_last_code_means_one_of_the_agents_own_list`, failing on "the last code
      you used".
    - **Cause:** a made-up code is one the agent "used" too.
    - **Fix:** one constant, `LAST_CODE` ("the last code of your list you used"), in the core's end and the three
      refusals.
    - **Also covered:** `get_guide`'s description of `last_code`.

- [x] **SRV-333 · The refusal of a wrong receipt names its call without a code, and asks for every section** · `mcp_server/server_tools/guide_reading.py:160-165` · confirmed · follows SRV-328, generation 2 · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** "Read every section of the scripting part, which get_guide('scripting') lists, and hand back the receipt
    the last one ends with": the call needs a `guide_code`. With every section read already, one of them read again gives
    the receipt, as `SCRIPTING_NOT_CONFIRMED` says.
  - **Scenario.** An agent that mistyped its receipt reads the ten sections again, about 23,000 tokens.
  - **Fix.** The refusal says what is missing as the gate's do: the sections not read yet, or one of them again.
  - **Resolution: done**.
    - **Test:** `test_a_wrong_receipt_is_refused_saying_what_is_missing`, failing on the old text, which asked for every
      section.
    - **Cause:** `confirm()` had a text of its own.
    - **Fix:** it shares `Scripting._missing()` with the gate, which names the sections not read, or says that any one
      read again gives the receipt.
    - **Also covered:** the other refusals of `guide.py` and `guide_reading.py` name a code already.

- [x] **AGT-140 · Three texts still say that the tools take the codes** · `.claude/agents/developer.md:80-82`, `.claude/agents/runner.md:45-46`, `.claude/rules/designer-code.md:35-37` · confirmed · follows SRV-329, generation 2 · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** The two agent files say "the codes that the tools take", which takes in `cancel_designer_job` and leaves
    out `get_guide`'s later calls. In `designer-code.md`, "whose own function has it" can be read of both tools it names.
    The first line of `tests/unit/test_guide_codes.py` says that `get_guide` takes none.
  - **Scenario.** A runner passes a code to `cancel_designer_job`, and its cancel is refused once.
  - **Fix.** AGENTS.md's words, "the codes that later calls take", and a plain sentence for each of the two tools.
  - **Resolution: done**.
    - **Test:** `test_the_texts_say_which_part_of_the_guide_a_call_returns`, extended, failing on `developer.md`.
    - **Cause:** SRV-329's fix didn't reach them.
    - **Fix:** both agent files, `designer-code.md` and the first lines of `tests/unit/test_guide_codes.py`.
    - **Also covered:** a grep of the docs and the tests found no other such text.

- [x] **SRV-335 · A refusal of `undo_edits` can say only "Nothing undone."** · `mcp_server/server_tools/undo.py:107-148` · confirmed · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** The job is given the steps known when the call starts, and the reply marks them as known when it ends. A
    read of another agent that lands in between is in the way for the job, and a read for the reply, which names none.
  - **Scenario.** A subagent looks at nodes while the main session undoes. The refusal gives no reason and no next step.
  - **Fix.** With no step to name, it says that a call landed meanwhile, and to call again.
  - **Resolution: done**.
    - **Test:** `test_a_read_that_lands_as_the_undo_is_asked_for_is_said`, failing with the fix taken out.
    - **Cause:** the job and the reply know the steps at two moments.
    - **Fix:** SRV-334's path: an edit that landed is named. With nothing to name, the refusal says that a call landed
      meanwhile, and to call again.

- [x] **SRV-336 · Texts on a lost `last_code` leave the agent without a next step, and one can read as leave to a subagent** · `mcp_server/server_tools/undo.py:20-36`, `core.py` (`NO_GRAPH`), `guide_reading.py` (`CODES`) · confirmed · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** The refusal over another agent's steps ends with "They may be your own, if you read the guide again without
    your last_code", right after it tells a subagent to stop. `NO_STEPS` names that cause and says nothing to do.
    `NO_GRAPH` blames another agent when the agent's own reading without its `last_code` counted as one. And the core's
    end lets a spent code be kept, without saying that it is never for another agent: with it, a subagent would count as
    the same agent.
  - **Scenario.** A subagent that was compacted takes the steps on top for its own and calls with `include_others`.
  - **Fix.** A subagent reports them all the same. `NO_STEPS` says whom to tell. `NO_GRAPH` gives both causes in a few
    words. The core's end says that a spent code stays the agent's own too.
  - **Resolution: done**.
    - **Test:** `test_the_refusals_say_who_may_take_back_a_step_and_whom_to_tell`, and a new rule in
      `test_the_core_ends_with_the_rules_of_its_codes`, both failing on the old texts.
    - **Cause:** each text had grown by a sentence at a time.
    - **Fix:** the refusals of the undo, `NO_GRAPH` and the core's end, rewritten as the entry asks.

- [x] **SRV-337 · `designer_status` reads the open graph without the guard the helpers have** · `mcp_server/server_tools/lifecycle.py:173-178` · confirmed · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** `_current_graph()` (`designer_helpers/core.py:80-84`) takes an error of `getCurrentGraph()` for no open
    graph. The status calls it bare, and then `getPackage().getFilePath()` on what it returns.
  - **Scenario.** Where either fails, such as inside a node's own function, the status ends with a traceback, for the tool
    that should always answer.
  - **Fix.** Measure both with no graph ever opened and inside a Pixel Processor's own function. Whatever they do there,
    the status says what it can, with no traceback.
  - **Resolution: not reproducible**.
    - **Test:** measured in Designer 16.0.7 with nothing ever opened, graphs made and none opened, a package's function
      graph, a Pixel Processor's own function, an FX-Map's own graph and a library graph in the editor:
      `getCurrentGraph()` and its package never raised. With nothing open, it gives None.
    - **Why not:** neither call fails in any state measured, so there is no guard. A node's own graph has an empty
      identifier, which the status printed as it is. It now says "a node's own SDSBSFunctionGraph in <package>", and so
      do five messages of the helpers (`_shown_as`). The bridge category checks it, and GUIDE.md (Designer UI) has the
      fact.

- [x] **HLP-371 · The open graph's name, which the graph rule asks for, isn't always one the tools take** · `mcp_server/designer_helpers/core.py:100-178`, `mcp_server/server_tools/lifecycle.py:173-178` · confirmed · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** With several agents, a call must name its graph, and `designer_status` names the open one. `find_graph`
    takes no library graph by name, the open one included, so no tool can read or snapshot it any more. When a function
    graph is open, its name isn't one either, and nothing says what is. While a job runs, the status leaves the open graph
    out, and nothing says to ask again.
  - **Scenario.** The user asks about a library graph they have open, after a `/clear`. The agent is told to name it, does,
    and is refused: nothing it can do works.
  - **Fix.** The name of the graph open in the editor finds it, a library one too, as no name does with one agent. An edit
    of it stays refused. For a function graph, the status says to pass a compositing graph of its package. The skipped
    line says to ask again once the job is done.
  - **Resolution: done**.
    - **Test:** the safeguards category: `describe_graph` and `snapshot_graph` by the open library graph's name, refused
      on the old server. And the bridge check `check_designer_status_says_what_to_name_for_a_graph_no_tool_takes`.
    - **Cause:** `find_graph` left library packages out, the graph in the editor too.
    - **Fix:** the open library graph's name finds it, and an edit of it stays refused. A user's graph of the same name
      still wins. The status says to name a compositing graph when another kind is open, and to ask again when a job
      runs.
  - Questioned by TST-1210 (2026-12-04)

- [x] **HLP-372 · The refusal over an unsaved dependency advises a call that the graph rule refuses** · `mcp_server/designer_helpers/core.py:217-221` · confirmed · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** "with it in focus in Designer's editor (the user opens it), save_package with no graph and save_as=...".
    With several agents, `save_package` with no graph is refused. `_library_refusal` was changed for it, this one not.
  - **Scenario.** Two agents, and a dependency never saved whose name another graph has too.
  - **Fix.** It advises the name, which finds the graph in focus when several have it.
  - **Resolution: done**.
    - **Test:** `tests/unit/test_unsaved_dependency.py`, and the safeguards check of that route, which now saves by the
      name.
    - **Cause:** the text dated from before the graph rule.
    - **Fix:** it advises to have the graph opened, then `save_package` with its name.

- [x] **TST-1208 · A unit test waits a measured time** · `tests/unit/test_undo_edits.py:677-700` · confirmed · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** `calls[-1].join(0.2)` is the time the call is given to land without the lock. Under load it may take
    longer, and the test then passes without the lock (`.claude/rules/waits.md`).
  - **Scenario.** The lock is removed, and the test still passes on a busy machine.
  - **Fix.** The test looks at whether the memory is locked while it is gone through, with no thread and no wait.
  - **Resolution: done**.
    - **Test:** the test fails with the lock taken out at each of its three places.
    - **Cause:** it raced a thread.
    - **Fix:** a lock in the test adds another agent's step as it is taken, with no thread and no wait.

- [x] **TST-1209 · No live check of a step that lands while an undo is asked for** · `tests/test_all_tools/batch/agents.py` · confirmed · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** The step's text says that such a step is never lost, "read in the code, and tested live below". The live
    checks interleave steps, but none makes one land around an undo.
  - **Scenario.** A change of the undo's job loses another agent's step, and no check sees it.
  - **Fix.** A live check in which another agent's edit is sent together with an undo, and one in which it lands between a
    refusal and the call with `include_others` (SRV-334). Its step stays in both.
  - **Resolution: done**.
    - **Test:** SRV-334's check, and `check_undo_edits_takes_back_no_step_sent_together_with_it`, which holds Designer's
      queue so that both calls wait in it, in both orders. With the edit first, the server from before step 2 took the
      other agent's step. Step 2's kept it already.
    - **Cause:** no check made a call land around an undo.
    - **Fix:** the two checks (`tests/test_all_tools/batch/`).

- [x] **TST-1211 · The check of a node's own graph reads the editor after one pass of events** · `tests/test_all_tools/bridge/designer_scripts/edit_node_graph.py`, `tests/test_all_tools/bridge/checks.py:590-600` · confirmed · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** The script looks for the panel's button, presses it, and runs the events once after each. Nothing tells it
    that the panel shows the node, nor that the node's graph is open, when the check reads it (`.claude/rules/waits.md`).
  - **Scenario.** Under the load of a full run, the button isn't there yet, or the graph opens later, and the check fails at
    random.
  - **Fix.** It waits for the button, then for the editor's graph to be the node's own, by a signal or else by their state,
    each with a limit.
  - **Resolution: done**.
    - **Test:** it didn't fail under load. The old script with its passes of events taken out, as with a panel that
      comes later, failed 6 of 8 checks with StopIteration.
    - **Cause:** the button shows one pass of events after the click, and no signal announces it: the panel's title
      changes before it.
    - **Fix:** `edit_node_graph.py` looks every 100 ms for the button, then for the node's own graph, each with a limit
      of 10 s.

- [x] **TST-1212 · The check that holds Designer's queue sleeps 50 ms, which `test_waits.py` refuses** · `tests/test_all_tools/batch/agents.py` · confirmed · found 2026-12-04 by the developer (Opus)
  - **Defect.** `time.sleep(0.05)` polls for the file that ends the hold. `.claude/rules/waits.md` says every 100 ms, and
    `tests/unit/test_waits.py` fails on it, which nobody ran since TST-1209's fix added it.
  - **Scenario.** The whole unit suite fails in the final check.
  - **Fix.** The wait polls as the others do.
  - **Resolution: done**.
    - **Test:** `tests/unit/test_waits.py`, failing at 07fc6a9.
    - **Cause:** that test reads the self-test's source, and wasn't among those run for the change.
    - **Fix:** a poll of `POLL_S`, as the other waits. The unit test and the live check pass.

- [x] **TST-1213 · The suite says that nothing stays in Claude Code's folders, and a `/clear` leaves an entry in `~/.claude.json`** · `README.md:333-335`, `tests/claude_code/__main__.py:17` · confirmed · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** Claude Code writes the folder of a session with a `/clear` in that file's `projects`. Four runs left four
    entries, each for a folder that is gone.
  - **Scenario.** Someone who looks into their file finds entries that the docs say aren't there. They do no harm.
  - **Fix.** Both texts say so: one entry for each run. The suite doesn't touch that file, which holds the user's login.
  - **Resolution: done**.
    - **Test:** none, docs alone: the docs tests pass.
    - **Cause:** the file isn't in Claude Code's folders, and nobody had looked there.
    - **Fix:** README.md and `__main__.py` name the entry, one for each run.

- [x] **TST-1214 · README.md says that every call takes a code and names its graph** · `README.md:24-27` · confirmed · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** `cancel_designer_job` and the reading of the core take no code, and only the calls that would work on the
    open graph name one. The reason given is that Designer runs one call at a time. The real one is that each agent can
    change which graph is open.
  - **Scenario.** A person reads a rule the tools don't have.
  - **Fix.** Both said right. The same place says to use Sonnet or Opus for Designer work, as Haiku can go on without the
    guide after a compaction (the user, 2026-12-04: "yes Haiku is out of the question").
  - **Resolution: done**.
    - **Test:** a new test in `tests/unit/test_guide.py`, failing on the missing line on the models. It also keeps Haiku
      out of GUIDE.md.
    - **Cause:** a summary that rounded off two rules.
    - **Fix:** README.md says which calls take a code, which name a graph and why, and "Use Sonnet or Opus for Designer
      work".

- [x] **TST-1215 · The guide's section on splitting work states as a fact what the lead has to do** · `mcp_server/GUIDE.md`, Splitting Designer work across agents · confirmed · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** "Each graph has a name that no other open graph has" is meant as an order. Two graphs of one name aren't
    always settled by the editor either: with neither open in it, the call is refused. And the section says what a subagent
    reports about an undo, but not what the lead then does.
  - **Scenario.** A lead starts two subagents on two graphs named `New_Graph`. Or it takes back a subagent's step while
    another works on top of it.
  - **Fix.** Give each graph a name that no other open graph has. Take steps back for a subagent once the others have
    stopped, as the call takes what is on top of them too.
  - **Resolution: done**.
    - **Test:** the test of the section, failing on "Give each graph a name" and "once the others have stopped".
    - **Cause:** the order was written as a description.
    - **Fix:** both are said, and that a tool refuses when neither graph of one name is in the editor.

- [x] **TST-1216 · A gate that refuses every code would show as the model's doing** · `tests/claude_code/checks.py` · confirmed · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** With no call let through, a check says that the model didn't make its calls, and skips. README.md and the
    `live-check` skill say that a SKIP shows nothing about the gate.
  - **Scenario.** A change of the server refuses good codes. The run exits 1, and its lines send the reader to the model.
  - **Fix.** The line says how many calls the server refused, and the docs say to look at it.
  - **Resolution: done**.
    - **Test:** two refused calls gave a SKIP line with no counts.
    - **Cause:** the line was written for the model alone.
    - **Fix:** each result line counts the calls let through and those refused, and README.md and the `live-check` skill
      say to look at them.

- [x] **TST-1217 · A damaged transcript ends the whole run, and a change of their layout could pass unseen** · `tests/claude_code/transcripts.py`, `tests/claude_code/stand_in.py:33-36` · confirmed · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** `json.loads` on a last line cut short, by a session ended at its limit, raises, and the checks left don't
    run. Nothing looks at `isSidechain`, so a Claude Code that wrote its subagents into the session's own file would make
    one agent of two. And the stand-in's docstring says that a server reading the user's token would show, which no check
    looks for.
  - **Scenario.** One session hangs, and the run ends with a traceback and no summary.
  - **Fix.** Such a transcript fails its check, with the reason. An entry of a subagent in a session's own file does too. The
    docstring says what the stand-in does.
  - **Resolution: done**.
    - **Test:** a transcript cut short, a missing message and a missing `.meta.json` each raised, and a subagent's entry
      in the session's file passed unseen.
    - **Cause:** nothing caught a reading error, and `isSidechain` wasn't read.
    - **Fix:** the agent keeps the reason, its check fails with it, and the run goes on. The stand-in's docstring says
      what it does.
    - **Also covered:** a line of the process's output cut short raised the same way, and `str.splitlines()` broke a
      line holding U+2028. Both have a test seen failing.

- [x] **TST-1218 · Several checks' judging has no unit test** · `tests/claude_code/checks.py` (`_session`, `_clear`, `_raw_code_in_a_child`, `_resumed_child`, `_list_spent`, `_children`) · confirmed · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** Only their "no calls" case is tested. The rest is pure Python on transcripts (AGENTS.md).
  - **Scenario.** A mistake in one shows only in a paid run, or lets a wrong run pass.
  - **Fix.** For each, one transcript that passes and one that fails, made with the fakes that are there.
  - **Resolution: done**.
    - **Test:** a passing and a failing transcript for each, checked against broken versions of the code. Two conditions
      had no test that failed, and have one now.
    - **Cause:** the code was drafted before its tests.
    - **Fix:** the tests (`tests/unit/test_claude_code.py`).

- [x] **TST-1219 · The test of the waits leaves the new suite out, and a helper's type says less than is known** · `tests/unit/test_waits.py` (`FOLDERS`), `tests/unit/test_claude_code.py` (`_asks`) · confirmed · found 2026-12-04 by a reviewer (Sonnet)
  - **Defect.** A fixed sleep added to `tests/claude_code` would pass. `_asks` returns a `Reply`, and says
    `dict[str, object]`.
  - **Scenario.** A check that waits a measured time fails at random, with nothing to say why.
  - **Fix.** The folder is in `FOLDERS`, and the type is `Reply`.
  - **Resolution: done**.
    - **Test:** a sleep put in the suite fails `tests/unit/test_waits.py`.
    - **Cause:** the folder is new.
    - **Fix:** `tests/claude_code` is in `FOLDERS`, and `_asks` returns `Reply`.

- [x] **SRV-341 · One code left over makes the agent read the whole scripting part again when its list ends** · `mcp_server/server_tools/guide_reading.py` (`Reader`), `core.py:167-186`, `guide.py:53-55` · confirmed · found 2026-12-04 by a reviewer (Opus)
  - **Defect.** The scripting part comes along to the next list only when every code was spent. A call the user denied,
    or a `get_guide` call with a wrong argument, which is refused before its code is spent, leaves one over.
  - **Scenario.** In a long session with raw code, the user denies one call. At the list's end, about 24,000 tokens are
    read again, though they are still in the context.
  - **Fix.** It comes along once the list's last code, in the order given, was spent: the agent had the list then, and
    so the guide. The lead's choice beside it: each code starts with a letter, so that no client takes one for a number.
  - **Resolution: done**.
    - **Test:** `test_a_code_left_over_costs_the_scripting_part_only_when_it_is_the_last`, failing with one code left in
      the middle.
    - **Cause:** the codes were a set, and all had to be spent.
    - **Fix:** the codes keep their order, and the last one decides. Each starts with a letter.

- [x] **SRV-342 · A reading of the core that was never used counts as a second agent** · `mcp_server/server_tools/guide_reading.py` (`_several_agents`) · confirmed · found 2026-12-04 by a reviewer (Opus)
  - **Defect.** An agent counts once it was given the core. One that mistypes its `last_code`, and reads again with the
    right one as the text says, leaves a reading behind that counts as another agent.
  - **Scenario.** One agent alone has every call without a graph refused for the rest of the session.
  - **Fix.** An agent counts once it has used a code of its own. A second agent's first call is covered, as its code is
    spent before the check.
  - **Resolution: done**.
    - **Test:** `test_the_same_agent_reading_again_is_no_second_one`, with a mistyped `last_code`, and one for a second
      agent's first call, both failing.
    - **Cause:** each reading counted.
    - **Fix:** `_several_agents` counts the agents that used a code.
  - Questioned by SRV-345 (2026-12-04)

- [x] **TST-1220 · Three checks of the suite of Claude Code can pass without showing what they say** · `tests/claude_code/checks.py:83-92,126-134` · confirmed · found 2026-12-04 by a reviewer (Opus)
  - **Defect.** `compact_command` takes any refused call after the compaction for the try of the last code used, such as
    raw code refused for its sections. And `_after_compactions` never asks for a reading after the compaction, which two
    more checks say came.
  - **Scenario.** The model reads the core first and never tries the spent code. The check that would show a server
    taking spent codes passes, and has shown nothing.
  - **Fix.** The refused call has a code that a call before the compaction used, and a reading came after it. Without
    them, the model didn't make its calls.
  - **Resolution: done**.
    - **Test:** two in `tests/unit/test_claude_code.py`: both judges passed without the try, or without the reading.
    - **Cause:** the conditions asked for less than the checks say.
    - **Fix:** as the entry says. A refused call with no code at all doesn't count either. The checks themselves run
      with the real Claude Code once the user asks.

- [x] **TST-1221 · README.md leaves out what a person meets after a `/clear`, and after this update** · `README.md:24-28,160-163,503` · confirmed · found 2026-12-04 by a reviewer (Opus)
  - **Defect.** After a `/clear`, Claude counts as another agent: calls without a graph are refused, and its earlier
    steps are "another agent's". The Troubleshooting row names only `guide_code`. And "After updating this folder"
    doesn't say to reconnect `/mcp`. An open session keeps the old server, which then serves the new guide.
  - **Scenario.** Someone alone with one Claude reads that another agent works there. Someone who updates with a session
    open has a guide that speaks of codes, and a server that gives none.
  - **Fix.** The row covers both refusals, and says that there is nothing to do. The update ends with a reconnect in
    `/mcp`, or a new session.
  - **Resolution: done**.
    - **Test:** `test_the_readme_says_what_a_person_meets_when_claude_counts_as_another_agent`, failing on the old text.
    - **Cause:** the row was written for the codes alone, and the update step is older than the branch.
    - **Fix:** the Troubleshooting row and the update step of README.md.

- [x] **SRV-343 · With one of the user's steps in the plan, the refusal no longer tells a subagent to stop** · `mcp_server/server_tools/undo.py:31-38,161` · confirmed · follows SRV-339, generation 3 · found 2026-12-04 by a reviewer (Opus)
  - **Defect.** "A subagent stops, and reports them" is only in the text for steps that are all the session's. With a
    step that isn't, the refusal says to ask the user and gives the call. Beside it, the count it gives is the one asked
    for, which is too low when another agent's edit landed in the same moment.
  - **Scenario.** The user moves a node while subagents work. A subagent's undo is refused over that step and another
    agent's, and the text reads as leave to take both.
  - **Fix.** Both texts end with what a subagent does. The count is the number of edits named.
  - **Resolution: done**.
    - **Test:** nine tests of `tests/unit/test_undo_edits.py`, failing on the missing ending or on the count asked for.
      Live, the batch checks of several agents' undo, whose shared test of a refusal (`Agent.refused`) failed on the old
      server over another client's step.
    - **Cause:** the two texts were split by case, and the sentence went with one.
    - **Fix:** both end "A subagent stops, and reports the steps to the agent that started it." The count is that of the
      edits named.
    - **Also covered:** the note on a reload's steps comes before that ending.

- [x] **SRV-344 · `get_guide`'s description lost the rule on unused codes** · `mcp_server/server_tools/guide.py:46-52` · confirmed · found 2026-12-04 by a reviewer (Opus)
  - **Defect.** The approved step 1 says that the description, the instructions and the core each say that an unused
    code never goes in a summary, a note or a brief. The last fixes took it out, on the lead's word, to shorten the
    texts.
  - **Scenario.** A subagent, which gets no instructions, reads the rule once, beside the list. The trials in which no
    agent broke it had it in all three places.
  - **Fix.** Half a sentence, put back.
  - **Resolution: done**.
    - **Test:** the test of the texts on the codes, failing on `get_guide`'s description.
    - **Cause:** the lead asked for shorter texts, against the approved plan.
    - **Fix:** half a sentence, put back in the description alone.

- [x] **SRV-345 · Two texts still say that a reading of the guide makes a second agent** · `mcp_server/server_tools/core.py:292`, `ROADMAP.md:134` · confirmed · follows SRV-342, generation 2 · found 2026-12-04 by a reviewer (Opus)
  - **Defect.** `_tool`'s docstring says "once several agents were given the guide", and item 135 "once a second agent
    has read the guide". An agent counts once it has used a code.
  - **Scenario.** Someone changes the rule by the docstring, and puts the old behaviour back.
  - **Fix.** "have used a code" in both.
  - **Resolution: done**.
    - **Test:** a new one in `tests/unit/test_guide.py`, failing on `_tool`'s docstring.
    - **Cause:** SRV-342's fix changed the rule, and not these two.
    - **Fix:** "have used a code" in both.
    - **Also covered:** README.md, the rules and `guide_reading.py`'s docstring were right.

- [x] **TST-1222 · The guide says that every screenshot names the open graph, and a '3d' one doesn't** · `mcp_server/GUIDE.md:21` · confirmed · follows SRV-340, generation 2 · found 2026-12-04 by a reviewer (Opus)
  - **Defect.** Only the shots of the window, the graph, the 2D view and the parameters name it. A '3d' shot with no
    `graph` shows the material of the graph opened last, another agent's too.
  - **Scenario.** A subagent judges its material by a 3D shot of another's.
  - **Fix.** The sentence says which shots name the graph, and to pass `graph` to a '3d' one.
  - **Resolution: done**.
    - **Test:** the test of the core's rules, failing on the old sentence.
    - **Cause:** SRV-340's fix covers four panels, and the sentence said every screenshot.
    - **Fix:** GUIDE.md says which shots name the open graph, and to pass `graph` to a '3d' one.
    - **Also covered:** `screenshot_designer`'s docstring lists the right ones.

- [x] **TST-1223 · The final check: Designer's window in front of another app's for 0.07 s, in the full run and in its rerun** · `tests/test_all_tools/editor_panels_and_fit/checks.py:3318` (`check_designer_stayed_behind`) · measured · found 2026-12-04 by the runner (Sonnet)
  - **Defect.** "every check up to the window checks off screen leaves Designer's windows behind the other apps', and Designer
    not the active app" failed on cd15731: "the active app 0.00 s, its window in front of another app's 0.07 s". In the full
    run it was over Blender's window, at 367.90 s, and in the rerun with `--only editor_panels_and_fit` (139 of 140) over
    PyCharm's, at 365.80 s.
  - **Scenario.** Both times it came after the check "3d with Designer hidden: no normal window in front of its window once
    Designer's unhide took" and before "a cover wider than the screen keeps the width asked". The check's row in ROADMAP.md
    (Tests that failed at random) has the same two checks around its failure of 2026-12-03, before this branch. The branch
    changes neither the check's category nor the code of the 3D shot.
  - **Fix.** The user decides: it failed alone too, so by DECISIONS.md the final check didn't pass.
  - **Measured since (2026-12-04), on the user's word.** A scratch run of the watch around those two checks alone, each
    in a Designer just started, the user's apps as they were: it failed in 1 of 5 runs on this branch, and in 4 of 5 on
    `main` (afa0b51). Each failure was one stretch of 0.07 or 0.08 s over PyCharm's window, between the same two checks.
    So `main` has it without the branch. Five runs of each don't say that the branch makes it rarer.
  - **Resolution: won't fix**.
    - **Why not:** the user, 2026-12-04: "yes, merge with it listed in failings and count it up". `main` has the failure
      without this branch. Its row in ROADMAP.md (Tests that failed at random) counts 4 now, with the runs above and how
      to see it in seconds.
