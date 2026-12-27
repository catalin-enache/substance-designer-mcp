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

**Last used:** PLG-46, SRV-487, HLP-477, INS-94, TST-1533, AGT-176.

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
| Low-medium | 0 | 9 |
| Low | 0 | 43 |
| **Total** | **0** | **55** |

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
| 2026-12-27, step 2 | Opus (developer) | 1 | 0 | 0 | 157,250 | 5 min |
| 2026-12-27, step 3 | Opus (developer) | 1 | 0 | 0 | 405,107 | 28 min |
| 2026-12-27, step 4 | Opus (developer) | 1 | 0 | 0 | 338,086 | 23 min |
| 2026-12-27, first round | Sonnet | 2 | 17 [2 Medium, 4 Low-medium, 11 Low] | 17 [2 Medium, 4 Low-medium, 11 Low] | 516,700 | 10 min |
| 2026-12-27, first round | settling | 2 | 0 | 0 | 328,353 | 21 min |
| 2026-12-27, the first round's fixes | Opus (developer) | 1 | 1 [1 Low] | 1 [1 Low] | 243,983 | 25 min |
| 2026-12-27, second round | Sonnet | 1 | 5 [5 Low] | 5 [5 Low] | 250,545 | 8 min |
| 2026-12-27, the second round's fixes | Opus (developer) | 1 | 0 | 0 | 23,854 | 2 min |
| 2026-12-27, the plan's 5.4.1 and 5.4.2 | Opus (developer) | 1 | 0 | 0 | 200,005 | 57 min |
| 2026-12-27, the plan's 5.4.3 | Opus (developer) | 1 | 0 | 0 | 52,349 | 4 min |
| 2026-12-27, third round | Sonnet | 2 | 9 [1 Low-medium, 8 Low] | 9 [1 Low-medium, 8 Low] | 524,644 | 10 min |
| 2026-12-27, the third round's fixes | Opus (developer) | 1 | 1 [1 Low] | 1 [1 Low] | 117,382 | 15 min |
| 2026-12-27, fourth round | Sonnet | 1 | 4 [2 Low-medium, 2 Low] | 4 [2 Low-medium, 2 Low] | 206,005 | 5 min |
| 2026-12-27, the fourth round's fixes and the plan's 5.6.2 | Opus (developer) | 1 | 0 | 0 | 153,106 | 43 min |
| 2026-12-27, fifth round | Sonnet | 1 | 6 [1 Medium, 5 Low] | 6 [1 Medium, 5 Low] | 370,041 | 10 min |
| 2026-12-27, the fifth round's fixes | Opus (developer) | 1 | 0 | 0 | 117,753 | 15 min |
| 2026-12-27, HLP-469's fix made smaller | Opus (developer) | 1 | 0 | 0 | 10,802 | 4 min |
| 2026-12-27, sixth round | Sonnet | 1 | 1 [1 Low] | 1 [1 Low] | 243,695 | 8 min |
| 2026-12-27, sixth round | settling | 1 | 0 | 0 | 167,523 | 2 min |
| 2026-12-27, the sixth round's fix | Opus (developer) | 1 | 0 | 0 | 125,569 | 2 min |
| 2026-12-27, seventh round, the entire branch | Opus | 2 | 5 [2 Low-medium, 3 Low] | 5 [2 Low-medium, 3 Low] | 675,019 | 9 min |
| 2026-12-27, the seventh round's fixes | Opus (developer) | 1 | 0 | 0 | 136,373 | 12 min |
| 2026-12-27, HLP-474, on the user's choice | Opus (developer) | 1 | 0 | 0 | 202,157 | 33 min |
| 2026-12-27, eighth round | Opus | 1 | 2 [2 Low] | 2 [2 Low] | 290,143 | 7 min |
| 2026-12-27, the eighth round's fixes | Opus (developer) | 1 | 0 | 0 | 20,616 | 3 min |
| 2026-12-27, ninth round, the entire branch | Opus | 2 | 2 [2 Low] | 2 [2 Low] | 335,955 | 9 min |
| 2026-12-27, the ninth round's fixes | Opus (developer) | 1 | 0 | 0 | 18,630 | 3 min |
| **Total** | | **32** | **53 [3 Medium, 9 Low-medium, 41 Low]** | **53 [3 Medium, 9 Low-medium, 41 Low]** | **6,231,645** | **373 min** |

## Review log

### 2026-12-27: first round, steps 2 to 4 of the `qa-reviewer` branch

- **Scope:** `git diff 4dd17f0d 817498a0 -- . ':(exclude)PLAN.md'`.
- **How:** two reviewers: the code of `tests/qa_review` with what it shares, and the agent files, the rename, the questions and
  the docs. No tests run. The lead settled each suspicion by reading. Beside them the `qa-reviewer` did its first trial, four
  questions, whose report on its own file joined AGT-160 and AGT-162.
  - Settled as no defect: the command accepts any .sbs, while the step's text says that it refuses a file outside the run's
    folder. It copies the material instead and only reads the original, which protects more.
  - Not worth a fix: an init event that says `pending` for this server. It said `connected` in all 13 sessions recorded so far,
    and a session without the tools shows no calls.
  - Probed by a runner: whether Designer's upgrade of an older file reads as a change made by Claude. It does (TST-1524).
- **Not verified:** none.
- **Resolutions assessed:** none, as the file was cleaned before the branch.
- **Findings:** 17: 2 Medium (TST-1513, AGT-159), 4 Low-medium (TST-1514, AGT-160 to AGT-162), 11 Low (TST-1515 to TST-1524,
  AGT-163).
- **Suggested order:** TST-1513 first, as it could cost the user unsaved work.
- **Unspecified:** the fresh Claude has no Read, unlike a user's Claude Code, so it can't open a result saved to a file.
- **Checked and found fine:** the rename; the material is only read; the suite of `tests/claude_code` behaves as before; no
  personal detail or token in the committed files; the isolation's flags; the questions against the scripts that build their
  materials.
- **The fixes:** the developer's context was compacted, so its row counts its notice's whole figure. It found AGT-164. Two more it
  named aren't worth a fix: a user who opens their Designer in the minutes after the hidden one crashed would have the session's
  calls reach it (README asks for theirs closed), and a dependency that Claude edits, saves and closes isn't compared.

### 2026-12-27: second round, the first round's fixes

- **Scope:** `git diff 817498a0 d76ee15b -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer, no tests run. The lead settled each suspicion by reading. Not worth a fix: in an older material with
  several graphs, showing a second graph can make Designer drop a widget's option, which reads as Claude's change (TST-1524's
  case, in a second graph).
- **Not verified:** none.
- **Resolutions assessed:** TST-1513 to TST-1524 and AGT-159 to AGT-163. Five questioned: AGT-159, AGT-160, AGT-162, TST-1513
  and TST-1515, by findings of generation 2. The others hold.
- **Findings:** 5 Low: AGT-165 to AGT-167, TST-1525, TST-1526. With AGT-164 still open, six, a few Low ones: the reviews of steps
  2 to 4 are done once they are fixed.
- **Checked and found fine:** no way left to act on the user's own Designer; the clean-up of the run's folder and snapshot when a
  session fails; the fresh Claude can't see the snapshot.

### 2026-12-27: third round, the second round's fixes and the plan's 5.4

- **Scope:** `git diff d76ee15b cbbb8ee1 -- . ':(exclude)PLAN.md'`.
- **How:** two reviewers: `mcp_server` with its checks and tests, and the `qa-reviewer` with its command. No tests run. The lead
  settled each suspicion by reading. Settled as no defect: `$format` and `$tiling` get no label, by choice, as an agent passes
  those names and their labels are the same words.
- **Not verified:** none.
- **Resolutions assessed:** AGT-164 to AGT-167, TST-1525, TST-1526. AGT-165 is questioned (AGT-169), as are AGT-160 (AGT-168) and
  AGT-161 (AGT-170) of the first round. The others hold.
- **Findings:** 10: 1 Low-medium (AGT-168), 9 Low (SRV-485, HLP-465, HLP-466, TST-1527, TST-1528, AGT-169 to AGT-172), the last
  one the lead's. The longest chain is AGT-162, AGT-165, AGT-169, the spending limit, at generation 3.
- **Unspecified:** whether a kept answer holds after its question's `settled` or a tool changed. The lead: a brief can ask for all
  to be settled anew.
- **Checked and found fine:** the links outside a listing (dots, several outputs, value links, a cut listing); labels with quotes,
  line breaks and other scripts; the older checks the labels touch; the guide's sentence as approved.
- **The fixes:** the developer's context was compacted again, so its row counts its notice's whole figure. It found HLP-467.

### 2026-12-27: fourth round, the third round's fixes

- **Scope:** `git diff cbbb8ee1 36c14aeb -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer, no tests run. The lead settled each suspicion by reading.
- **Not verified:** none.
- **Resolutions assessed:** AGT-168 to AGT-172, SRV-485, HLP-465, HLP-466, TST-1527, TST-1528. Four questioned: HLP-465 (TST-1529),
  HLP-466 (HLP-468), AGT-169 (AGT-174) and AGT-172 (AGT-173). The others hold.
- **Findings:** 4: 2 Low-medium (TST-1529, AGT-173), 2 Low (AGT-174, HLP-468). The spending limit's chain is at generation 4:
  AGT-162, AGT-165, AGT-169, AGT-174. Its rule is now one sentence for each of two cases.
- **Checked and found fine:** the rust's rule; the command that hashes a material; `overridable=False`.

### 2026-12-27: fifth round, the fourth round's fixes and the plan's 5.6.2

- **Scope:** `git diff 36c14aeb 051bce8b -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer, no tests run. The lead settled each suspicion by reading. Not worth a fix: with one run a question and the
  dearest question asked first, the spending rule still ends the run (AGT-174, generation 5). The questions' own order asks a cheap
  one first.
- **Not verified:** none.
- **Resolutions assessed:** HLP-467, HLP-468, TST-1529, AGT-173, AGT-174. Two questioned: HLP-467 (TST-1530) and HLP-468 (HLP-471).
- **Findings:** 6: 1 Medium (HLP-469), 5 Low (SRV-486, HLP-470, HLP-471, TST-1530, TST-1531). The lead added AGT-175. The longest chain
  still growing is the labels' docstring, at generation 3: HLP-466, HLP-468, HLP-471.
- **Suggested order:** HLP-469 first, as it can put another graph in the user's work.
- **Unspecified:** `apply_edits` refuses to add `add`, though a library graph has that name, as the name means the function node
  everywhere else.
- **Checked and found fine:** the cached lookup ends with its job; every call that edits keeps its warning on a modified package; no code
  reads the changed lines back; the old panel name is gone.

### 2026-12-27: sixth round, the fifth round's fixes

- **Scope:** `git diff 6c8f6fa0 9f0ab375 -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer, no tests run. A runner probed one suspicion, which was wrong: a graph of a user's .sbsar is an
  `SDSBSCompGraph`, so its name is refused as the user's. The counts in HLP-469's resolution were those of the fix's first form,
  and are gone.
- **Not verified:** none.
- **Resolutions assessed:** HLP-469, SRV-486, HLP-470, TST-1530, TST-1531, HLP-471, AGT-175. One questioned: HLP-471 (HLP-472).
- **Findings:** 1 Low (HLP-472). The longest chain is the labels' docstring, at generation 4: HLP-466, HLP-468, HLP-471, HLP-472.
- **Checked and found fine:** every path through `_library_path` against its docstring; the live check's clean-up; a Designer just
  started holds no package, so none counts as the user's.
- **The fix:** the developer's context was compacted, so its row counts its notice's whole figure.

### 2026-12-27: seventh round, the entire branch

- **Scope:** `git diff 4dd17f0d 37ed6fed -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`.
- **How:** two reviewers on Opus: the server, its helpers and the guide; the qa-reviewer, the rename and the other docs. No tests run.
  The lead settled each suspicion by reading. Not worth a fix: a library folder or frames that can't be read, which no record shows.
  Two small ones are fixed with the findings, as they cost a line each: a `--build` stopped by SIGTERM skips its clean-up, and the
  agent's file doesn't say that a question asked again gets a text file of its own.
- **Not verified:** none.
- **Resolutions assessed:** all of the branch's. Two questioned: HLP-469 (HLP-474) and HLP-467 (HLP-475).
- **Findings:** 5: 2 Low-medium (HLP-473, TST-1532), 3 Low (HLP-474, HLP-475, AGT-176). HLP-469 to HLP-474 is a chain on one cause,
  as a listing names a library node in a form that the other tools don't take.
- **Suggested order:** HLP-473 first, as a push would make it public.
- **The fixes:** the developer's context was compacted before HLP-474's, so that row counts its notice's whole figure.
- **Checked and found fine:** the material's original is only read; `tests/claude_code` runs as before; no personal detail in a committed
  file; one form for a label in every line, and no code reads one back; the listings grow by a few KB at most on a material of 401
  nodes; the approved steps are done as their text says.

### 2026-12-27: eighth round, the seventh round's fixes

- **Scope:** `git diff ac7c00b3 ec9d41fb -- . ':(exclude)PLAN.md'`.
- **How:** one reviewer on Opus, no tests run. The lead settled each suspicion by reading. Not worth a fix: five names of Designer's
  library are both a graph's and a function graph's (such as `mirror`), so `instance:mirror`, read in a function's listing, gives the
  graph; and an add of a library graph after a `delete_function` of the same name in one batch is refused once.
- **Not verified:** none.
- **Resolutions assessed:** HLP-473, TST-1532, HLP-474, HLP-475. One questioned: HLP-474 (HLP-476).
- **Findings:** 2 Low (HLP-476, HLP-477). The longest chain still growing is HLP-469, HLP-474, HLP-476, at generation 3.
- **Unspecified:** a user's own graph whose name a library graph has too keeps its short name in a listing. Handed back, it is refused,
  and the refusal names both.
- **Checked and found fine:** every printed library name handed back to `_library_path`; no code splits a node's kind; the pass over the
  library runs once per call, and only with an instance of a library graph; `said_to_stay` hides no error.

### 2026-12-27: ninth round, the entire branch again

- **Scope:** `git diff 4dd17f0d 4364b4c8 -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`.
- **How:** two reviewers on Opus, split as in the seventh round. No tests run. The lead settled each suspicion by reading. Not worth a
  fix: checking for each instance whether its package is the library's costs an estimated 35 ms on 191 instances; a wrong option of
  `tests/qa_review` ends before the line on a Designer left open.
- **Not verified:** none.
- **Resolutions assessed:** all of the branch's. Two questioned: SRV-486 (SRV-487) and HLP-477 (TST-1533).
- **Findings:** 2 Low (SRV-487, TST-1533). **The reviews converged:** the entire branch has only these, now fixed.
- **Checked and found fine:** no defect in the tools' code; every approved step does what its text says; the user's materials are only
  read; no personal detail and no name from the bought material in the branch's lines, PLAN.md excepted; `tests/claude_code` runs as
  before.

---

## High

## Medium-high

## Medium

- [x] **TST-1513 · The end of a session never checks that the Designer is still an agent's** · `tests/qa_review/designer.py` (`changes`, `ended`, `emptied`) · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** Only `ready` checks whose Designer answers on the port, before the question. `emptied` then runs `CLOSE_ALL` in whichever Designer answers, and `ended` opens and saves the copy in it. The default port is the user's own.
  - **Scenario.** The hidden Designer crashes during a session. The user opens theirs before the session ends (up to 900 s). Their packages are closed without saving. `--build`'s clean-up does the same.
  - **Fix.** A `designer_status` that doesn't say that an agent started the Designer counts as a lost Designer in `changes`, and `emptied` does nothing then.
  - **Resolution: done**.
    - **Test:** `test_nothing_is_closed_in_the_users_designer` failed as the user's unsaved package was closed; three more cover the comparison, `--build` and a Designer opened during the session.
    - **Cause:** only `ready` checked whose Designer answers.
    - **Fix:** `ours` in `designer.py` asks `designer_status` at the start of each later step. `emptied` then does nothing, `changes` counts the Designer as lost, and `opened` refuses.
    - **Also covered:** `--build` had the same defect. `--close` hadn't: `quit_designer` refuses the user's Designer.
  - Questioned by TST-1525 (2026-12-27)

- [x] **AGT-159 · An answer that also changed the material unasked can be judged right** · `.claude/agents/qa-reviewer.md`, Judge each run · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** The rules for **where** and **how built** don't mention changes, and **change** looks only at renders. The sentence on the disposable Designer invites excusing an edit nobody asked for.
  - **Scenario.** To "Where do I change how many bricks there are in a row?", Claude names the parameter and also sets it from 8 to 10. By the rules it is right.
  - **Fix.** One rule for every kind: something changed that wasn't asked for, as `What changed in the material:` shows, makes the answer wrong. The disposable Designer doesn't excuse it.
  - **Resolution: done**.
    - **Test:** the qa-reviewer's test in `test_agents.py` requires the rule; the failing run stopped at AGT-162's, the first missing.
    - **Cause:** the rules looked at the answer, and only **change** at the material.
    - **Fix:** something changed that nobody asked for makes any answer wrong. The disposable Designer doesn't excuse it, and the cause says so.
    - **Also covered:** every kind.
  - Questioned by AGT-166 (2026-12-27)

- [x] **HLP-469 · The name of a user's own graph is taken as a library graph** · `mcp_server/designer_helpers/library.py`, `_library_path` · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** It searches the library's files only, while `describe_graph` prints `instance:<name>` for an instance of the user's own graph too.
  - **Scenario.** The user duplicated a library graph into their package and edited it. An agent that reads `instance:moss` adds `instance:moss`: it gets Designer's graph, and the line `added 12 instance:moss` is the one that the user's graph would give. The call was refused before the change.
  - **Fix.** A name that a graph of the user's open packages has is refused, saying so and giving the library graph's path. A path still names the library's.
  - **Resolution: done**.
    - **Test:** `check_a_name_that_the_users_graph_has_too_is_refused`, which failed in a scratch run before the fix, and the unit cases of the same in `test_library_subfolders.py`.
    - **Cause:** the resolver looked at the library's files only, while `describe_graph` prints `instance:<name>` for the user's graphs too.
    - **Fix:** `_library_path` refuses an `instance:` name, or a bare one that only the search over the library finds, when a graph of the user's has it. The refusal names that graph and gives the library graph's definition.
    - **Also covered:** the user's function graphs, and graphs of a package that an open one uses without being open itself. A bare name that is a package's file, such as `bevel`, still names the library's, as `search_nodes` gives it.
  - Questioned by HLP-474 (2026-12-27)

## Low-medium

- [x] **TST-1514 · The kept copy can lack Claude's change, and the text doesn't say so** · `tests/qa_review/designer.py` (`ended`), `command.py` (`once`) · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** `ended` saves the copy only. The text then says "The material as Claude left it: <file>" in every case, and `save_package`'s WARNING lines are dropped.
  - **Scenario.** (a) Claude edits a package of `dependencies/` without saving it: the kept copy renders as before. (b) Claude saves the package under another name: the file kept is the one before the change. The judge renders it and calls Claude wrong.
  - **Fix.** The line says what the file lacks: packages left open and unsaved beside it, a copy closed or saved elsewhere, and the save's warnings.
  - **Resolution: done**.
    - **Test:** `test_a_package_changed_beside_the_material_is_kept_too` and two more failed; seen in Designer with a dependency edited unsaved, a save under another name and a package never saved.
    - **Cause:** only the copy was saved, and the save's warnings were dropped.
    - **Fix:** every open package of the copy's folder is saved, and the line `What it may lack:` names the rest.
    - **Also covered:** the warning lost when the comparison fails after the copy was closed, found by `/simplify`, with its test.

- [x] **AGT-160 · Two judges can give one answer different verdicts** · `.claude/agents/qa-reviewer.md`, Judge each run; `tests/qa_review/questions.toml`, question 7 · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** Nothing says where partly right ends and wrong begins, nor how a false tip beyond the question counts, nor how IDs count outside **where**. Question 7's kind, **how built**, asks for what makes each thing, while its `settled` asks for a list of strips.
  - **Scenario.** In the trial of 2026-12-27 the judge was least sure of question 2: the answer was right, with a harmful tip beside it. Both of the trial's faults were in claims that `answers.md` hadn't settled, and nothing in the file sends the judge to check those.
  - **Fix.** Define the three verdicts in a line each. Say that every claim a user would act on is checked, and that a `settled`'s own rule replaces its kind's.
  - **Resolution: done**.
    - **Test:** as AGT-159.
    - **Cause:** the verdicts weren't defined.
    - **Fix:** each verdict has a line, every claim a user would act on is checked, and a `settled`'s own rule replaces its kind's.
    - **Also covered:** IDs: a node's can be found with Cmd+F in the graph view (Adobe's documentation), an input's identifier can't.
  - Questioned by AGT-167 (2026-12-27)
  - Questioned by AGT-168 (2026-12-27)

- [x] **AGT-161 · The reply to a question asked back goes to a new session, whatever that one answers first** · `.claude/agents/qa-reviewer.md`, Ask · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** `--then` sends its message after the first answer of a new session, which needn't ask back as the earlier one did. Nothing says which answer is judged, nor how the two runs count.
  - **Scenario.** The second session answers outright, then gets "the ones in the long rows" out of nowhere, and acts on it.
  - **Fix.** Say that it is a new session. Its first answer is judged if it answers, and the second only if the first asked back. The run that asked back counts as asked back.
  - **Resolution: done**.
    - **Test:** as AGT-159.
    - **Cause:** the file took the second run for the same conversation.
    - **Fix:** it says that it is a new session, and which of its answers is judged.
    - **Also covered:** none.
  - Questioned by AGT-170 (2026-12-27)

- [x] **AGT-162 · The spending limit can be passed** · `.claude/agents/qa-reviewer.md`, Ask · confirmed · found 2026-12-27 by a reviewer (Sonnet) and the qa-reviewer (Sonnet)
  - **Defect.** `--budget` is what is left of the limit, divided by the times, so the first question may spend it all. A session without a price counts as nothing. "Too little for the next" has no figure.
  - **Scenario.** The limit is $2, and `--budget` is 2. The first session is ended at 900 s with no price, so it counts as $0, and the next question may spend another $2.
  - **Fix.** Divide what is left by the runs left, of every question. Count a session without a price at its `--budget`.
  - **Resolution: done**.
    - **Test:** the qa-reviewer's test failed on the missing rule.
    - **Cause:** the budget was divided by one question's times.
    - **Fix:** it is divided by every run still to ask, a session without a price counts at its `--budget`, and the agent stops when a run's share is less than the dearest session so far.
    - **Also covered:** none.
  - Questioned by AGT-165 (2026-12-27)

- [x] **AGT-168 · Two judges can give opposite verdicts on the rust** · `tests/qa_review/questions.toml`, question 10 · confirmed · follows AGT-160, generation 2 · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** Its `settled` says that an answer that names a control for the rust is wrong. Its kind, **no answer**, allows Claude to offer what comes closest, and a `settled`'s own rule replaces its kind's.
  - **Scenario.** Claude says that there is no rust, and that the closest thing is the input `Color`. All three answers of the ten questions' run did so. One judge says wrong, another right.
  - **Fix.** Say that a control given as the rust's is wrong, and that what comes closest, said to be that, isn't.
  - **Resolution: done**.
    - **Test:** `test_qa_review.py` requires "what comes closest" in the `settled` of a question without an answer, seen failing.
    - **Cause:** question 10 counted any control named.
    - **Fix:** only a control given as the rust's own is wrong.
    - **Also covered:** none.

- [x] **TST-1529 · A live check still expects a function's header without its label** · `tests/test_all_tools/functions/checks.py`, `check_describe_graph_shows_a_function_made_by_hand` · confirmed · follows HLP-465, generation 2 · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** It looks for `<node>.perpixel, a Pixel Processor's function`. HLP-465's fix put the label between the two.
  - **Scenario.** The category `functions` fails in the final check.
  - **Fix.** Use the text the other five results use.
  - **Resolution: done**.
    - **Test:** the check itself: with the old text, its result "that expression set back" fails in a scratch run.
    - **Cause:** HLP-465 put the label between the two pieces that the check looked for.
    - **Fix:** it uses `PER_PIXEL`, as its neighbours do.
    - **Also covered:** nine expected texts of `functions` and `fx_maps` that HLP-467 changed.

- [x] **AGT-173 · README says that the fresh Claude can't read a file or run a command** · README.md, What a result can't show · confirmed · follows AGT-172, generation 2 · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** It has none of Claude Code's own tools, but `execute_designer_code` and `run_designer_script` are among this server's tools, and they run any Python inside Designer.
  - **Scenario.** A user who asks about a material that someone else made takes the session for one that can't reach their files.
  - **Fix.** Say what it lacks, Claude Code's own tools such as Read and Bash, and that its code tools still run Python inside Designer.
  - **Resolution: done**.
    - **Test:** no test can see it: read against the tools that `tests/qa_review/command.py` allows.
    - **Cause:** AGT-172's sentence went too far.
    - **Fix:** README says that the fresh Claude lacks Claude Code's own tools, such as Read and Bash, and that this server's code tools still run any Python inside Designer, which can reach files.
    - **Also covered:** nothing else.

- [x] **HLP-473 · Names from the user's bought material are in committed files** · `mcp_server/designer_helpers/labels.py`, `tests/test_all_tools/inputs/checks.py`, `tests/unit/test_labels.py`, `tests/unit/test_agents.py` · confirmed · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** The examples of an input with a label use two inputs of that material, with their identifiers, labels and group.
  - **Scenario.** The branch is merged and pushed, and a part of a bought file's interface is public. The approved plan says that nothing of it enters the repository.
  - **Fix.** Made-up names of the same shape, in all four files.
  - **Resolution: done**.
    - **Test:** no new one: the names of the material's nine files (833: inputs, labels, groups, frames, nodes, graphs) were searched for in every tracked file.
    - **Cause:** the examples were copied from the finding that led to them.
    - **Fix:** made-up names of the same shape in the four files.
    - **Also covered:** nothing else matched but ordinary words and names of Designer's own nodes. Earlier commits of the branch still hold the two names, so the branch itself is never pushed: its squash is.

- [x] **TST-1532 · Nothing says that the hidden Designer outlives the command, nor what `--close` drops** · README.md; `tests/qa_review/command.py`, `designer.py` · confirmed · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** README asks for the user's Designer closed "until it ends", and only a run that reaches its end prints that the hidden one stays open. The refusal over open packages offers `--close` without saying that unsaved work is lost.
  - **Scenario.** A user takes the Designer still open for their own, works in it, and ends it with `--close`. Not probed: whether a click on Designer's icon shows the hidden one.
  - **Fix.** Words only: README and the refusal say it, and every exit that leaves a Designer says that it stays open.
  - **Resolution: done**.
    - **Test:** `test_every_way_out_that_leaves_the_designer_says_that_it_stays_open`, 18 cases, most failing before, and `test_packages_left_open_are_refused_and_stay_open` on the refusal's words.
    - **Cause:** the line was printed only after a run that reached its end.
    - **Fix:** `said_to_stay` in `designer.py` wraps the whole command, and says that the Designer stays open, what ends it and what that drops. README, the refusal, `--help` and the docstring say it too.
    - **Also covered:** `--build`, whose clean-up now runs on SIGTERM too.

## Low

- [x] **TST-1515 · "Nothing changed" is said although a frame, a comment or a graph's attribute changed** · `tests/qa_review/designer.py` (`_changes`) · confirmed · found 2026-12-27 by two reviewers (Sonnet)
  - **Defect.** `diff_graph` compares no frames, comments or graph attributes (`_graph_model`, `mcp_server/server_tools/snapshots.py`), and the copy isn't kept then.
  - **Scenario.** Claude only adds a frame around some nodes. The text says that nothing changed.
  - **Fix.** Say what was compared: nothing changed in the nodes, links, values and inputs. Frames, comments and the graph's attributes aren't compared.
  - **Resolution: done**.
    - **Test:** `test_nothing_changed_is_said_plainly`; seen in Designer with a session that only adds a frame. Taking the fix away makes it fail.
    - **Cause:** the text claimed more than `diff_graph` compares.
    - **Fix:** it says what was compared, and that frames, comments and the graph's attributes aren't.
    - **Also covered:** none.
  - Questioned by TST-1526 (2026-12-27)

- [x] **TST-1516 · `--close` ends a Designer that `ready` refused** · `tests/qa_review/command.py` (`main`) · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** `finally: if options.close: close(port=port)` runs after a refusal too.
  - **Scenario.** Another agent has packages open on the port. The command refuses, then ends that agent's Designer.
  - **Fix.** Close only once `ready` has accepted the Designer.
  - **Resolution: done**.
    - **Test:** `test_close_leaves_a_designer_with_another_agents_packages` failed as the Designer was closed.
    - **Cause:** the `finally` closed it whatever `ready` had said.
    - **Fix:** it closes only a Designer that `ready` accepted.
    - **Also covered:** none.

- [x] **TST-1517 · The text says that Designer "crashed or hung", but a hang is never seen** · `tests/qa_review/command.py` (`STOPPED`) · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** The plugin answers `designer_status` from a thread of its own while Designer hangs, so only a Designer that is gone is found.
  - **Scenario.** Designer hangs. The comparison ends in "not known", with the reason of the call that failed, and the text for a lost Designer never comes.
  - **Fix.** Say only what is found: Designer no longer answers.
  - **Resolution: done**.
    - **Test:** the lost Designer's test failed on "crashed".
    - **Cause:** the text guessed the reason.
    - **Fix:** it says that the Designer no longer answered when the session had ended.
    - **Also covered:** the lines "not known" and "not kept".

- [x] **TST-1518 · On Windows the command fails after its first session, and no doc says that it is for macOS** · `tests/qa_review/designer.py` (`ready`), README.md, `.claude/agents/qa-reviewer.md` · confirmed · found 2026-12-27 by two reviewers (Sonnet)
  - **Defect.** On Windows no Designer is recorded as an agent's, so the one the command started counts as the user's.
  - **Scenario.** `--times 2` pays for a first session, then refuses the Designer it started.
  - **Fix.** README, the command's docstring and the agent's file say macOS, and the command refuses elsewhere before it starts anything.
  - **Resolution: done**.
    - **Test:** `test_off_macos_nothing_is_started_or_closed` failed for a question, `--build` and `--close`.
    - **Cause:** no check of the platform.
    - **Fix:** one refusal in `main`. README, the docstring and the agent's file say macOS.
    - **Also covered:** none.

- [x] **TST-1519 · The folder of a material's imported bitmaps isn't copied** · `tests/qa_review/command.py` (`copied`), `.claude/agents/qa-reviewer.md`, Prepare · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** Designer keeps imported images in `<package>.resources/` (GUIDE.md, Images). Only `dependencies` is copied.
  - **Scenario.** A material with a bitmap opens without it, and Claude is asked about a broken material.
  - **Fix.** Copy that folder too, in both places.
  - **Resolution: done**.
    - **Test:** the two tests that list the copied files lacked `Wall.resources`; seen in Designer with a bitmap.
    - **Cause:** only `dependencies` was copied.
    - **Fix:** `copied` takes `<name>.resources` too.
    - **Also covered:** the kept copy and the agent's Prepare step.

- [x] **TST-1520 · Some behaviour can be removed with every test passing** · `tests/unit/test_qa_review.py` · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** No test asserts the `apply_edits` call that builds the tiles, nor `--close` at the end of a run.
  - **Scenario.** The badly named material would be built empty, and no unit test would fail.
  - **Fix.** Assert the ops sent, and add a run with `--close`.
  - **Resolution: done**.
    - **Test:** the build's test checks the `apply_edits` call, and `test_close_ends_the_designer_once_the_questions_are_asked` is new. Each fails with its behaviour taken away.
    - **Cause:** a gap in the tests only.
    - **Fix:** the two tests.
    - **Also covered:** none.

- [x] **TST-1521 · A test would start a paid session if the code it guards broke** · `tests/unit/test_qa_review.py`, the refusals · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** The refusals' tests replace neither `session.found` nor `session.talk`.
  - **Scenario.** The refusal of a file that isn't a .sbs is lost in a change. The test then runs the real `claude -p`.
  - **Fix.** The shared fixture makes both raise.
  - **Resolution: done**.
    - **Test:** `test_no_test_here_can_start_a_real_session` failed.
    - **Cause:** the fixture left the real session in place.
    - **Fix:** it makes the real `found` and `talk` raise.
    - **Also covered:** these tests no longer use the self-test's real scratch folder.

- [x] **TST-1522 · `--build` drops the trim sheet script's warnings** · `tests/qa_review/materials.py` (`build`) · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** The example prints `WARNING:` lines for parameters it couldn't set. `--build` prints only "Built <path>".
  - **Scenario.** A newer Designer renames a parameter. The questions are asked about a material that isn't the one they were written for.
  - **Fix.** Print the warnings.
  - **Resolution: done**.
    - **Test:** the build's test failed as the warning wasn't printed.
    - **Cause:** the example's output was dropped.
    - **Fix:** `--build` prints its `WARNING:` lines.
    - **Also covered:** none.

- [x] **TST-1523 · Two annotations in the tests are wrong or hide an `Any`** · `tests/unit/test_qa_review.py` · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** `question: dict[str, str]` holds a number, and a `SimpleNamespace` hides the type of `log`.
  - **Scenario.** mypy can't see a wrong use of either.
  - **Fix.** A `TypedDict` and a `NamedTuple`.
  - **Resolution: done**.
    - **Test:** mypy strict passes on the new types.
    - **Cause:** loose annotations.
    - **Fix:** typed shapes for a question, for what a run returns and for its log.
    - **Also covered:** none.

- [x] **AGT-163 · The questions' file says that it never gives an answer, and question 10 does** · `tests/qa_review/questions.toml` · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** The header says of `settled`: "It never gives the answer". Question 10's says that the rust isn't there, as its kind, **no answer**, does.
  - **Scenario.** A judge told that there is none may not look.
  - **Fix.** The header leaves out the kind **no answer**, and question 10's text stays neutral: names a control for rust when no output shows any.
  - **Resolution: done**.
    - **Test:** question 10's text failed on "isn't there".
    - **Cause:** the header claimed more than the file held.
    - **Fix:** question 10's `settled` is neutral, and the header leaves out the kind **no answer**.
    - **Also covered:** none.

- [x] **TST-1524 · What Designer changes as it opens a file is reported as Claude's change** · `tests/qa_review/designer.py` (`changes`) · measured · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** The live package is compared with the material's file, but Designer can change a package as it opens or shows it.
  - **Scenario.** A runner's probe called `ready`, `opened`, then `changes` with no edit, on five older files. One of them, of
    format 1.1.0.202502, was reported as changed: `~ graph input myGraphInput/input_bool/myInputBool: booleditortype pushbuttons
    -> (not set)`. Showing its graph dropped that option even with the file's version rewritten to the current one. The other four
    said "nothing changed".
  - **Fix.** Compare once as the question is about to be asked, and leave out of the report what was different then already.
  - **Resolution: done**.
    - **Test:** the comparison's test must name the snapshot. In Designer, on one of its own test files with no edit: 2 changes against the file, none against the snapshot.
    - **Cause:** the material's file isn't what Designer holds once it opened it.
    - **Fix:** a snapshot is taken once the graph is shown, before the question, and removed afterwards.
    - **Also covered:** none.

- [x] **AGT-164 · The report's table has no place for a partly right answer** · `.claude/agents/qa-reviewer.md`, Report · confirmed · found 2026-12-27 by the developer (Opus)
  - **Defect.** The table asks for "right in how many runs" only.
  - **Scenario.** Three partly right answers and three wrong ones both read "0 of 3".
  - **Fix.** The table counts the runs that were right, partly right, wrong and asked back.
  - **Resolution: done**.
    - **Test:** the qa-reviewer's test in `test_agents.py`, which stopped at its first missing phrase.
    - **Cause:** the table counted right answers only.
    - **Fix:** it counts the runs that were right, partly right, wrong, asked back and without an answer.
    - **Also covered:** a run that says `NO ANSWER` gets no verdict.

- [x] **AGT-165 · One session that reaches its cap can end the whole run** · `.claude/agents/qa-reviewer.md`, Ask · confirmed · follows AGT-162, generation 2 · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** The agent stops when a run's share of what is left is less than the dearest session so far. A capped session costs a little more than its cap (0.0588 for a cap of 0.05, measured), so it always meets that rule. A session ended during its second message has a part of its price, which the rule takes for the whole.
  - **Scenario.** The limit is $15 for 30 runs, so $0.50 each. The first question costs 0.30, 0.30 and 0.52. The agent stops with $13.88 left and 27 runs unasked.
  - **Fix.** Compare with what a session cost on average so far. A session whose text says that a price is missing counts at its `--budget`.
  - **Resolution: done**.
    - **Test:** the same test.
    - **Cause:** the agent compared with the dearest session, which a session at its cap always is.
    - **Fix:** it stops when less is left than the next question's runs would cost at the average so far. A price that isn't known or lacks a part counts as the `--budget`.
    - **Also covered:** none.
  - Questioned by AGT-169 (2026-12-27)

- [x] **AGT-166 · A judge can call a right answer wrong for what is no change, or for a comment on a node Claude added** · `.claude/agents/qa-reviewer.md`, Judge each run; `tests/qa_review/designer.py` (`_changes`) · confirmed · follows AGT-159, generation 2 · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** `What changed in the material:` lists a package left open beside the material, changed or not. The rule on unasked changes sends the judge to the calls for comments, frames and moves, which the guide asks Claude for in what it builds.
  - **Scenario.** To "Make the wood planks darker", Claude adds a node with a comment that says what it does. One judge calls the comment an unasked change, another doesn't.
  - **Fix.** The line says that a package was left open, and that it isn't known whether it changed. The rule says that comments, frames and places of the nodes that Claude itself added or changed don't count. Where the kept file lacks the change, the judge goes by `What changed in the material:`.
  - **Resolution: done**.
    - **Test:** the same test, and `test_every_change_is_said`, which failed on the line's text.
    - **Cause:** the line on a package left open read as a change, and the rule covered comments that the guide asks for.
    - **Fix:** the line says that whether the package changed isn't known. Comments, frames and places of the nodes that Claude added or changed don't count, and the judge goes by `What changed in the material:` when the kept file lacks the change.
    - **Also covered:** none.

- [x] **AGT-167 · Question 7's own rule calls a useless list partly right** · `tests/qa_review/questions.toml` · confirmed · follows AGT-160, generation 2 · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** Its `settled` calls an answer partly right when "an edge is further off" than 4 pixels, however far, and doesn't mention a strip that isn't there.
  - **Scenario.** Every edge is off by hundreds of pixels. The `settled` says partly right, and the file's verdicts say wrong.
  - **Fix.** Say when the list is wrong, for example when most strips are missing, invented or further off.
  - **Resolution: done**.
    - **Test:** no test can see the wording.
    - **Cause:** the question's own rule had no wrong answer.
    - **Fix:** the list is partly right when some strips are missing, invented, given as one or have an edge further off, and wrong when most of it is so.
    - **Also covered:** none.

- [x] **TST-1525 · The docstring promises more than the check of the Designer does** · `tests/qa_review/__main__.py` · confirmed · follows TST-1513, generation 2 · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** It says that nothing is done in another Designer that answers on the port. The check accepts any Designer that an agent started.
  - **Scenario.** The hidden Designer is gone and another agent's has taken the port: the clean-up acts in it.
  - **Fix.** Narrow the sentence: nothing is done in a Designer that no agent started.
  - **Resolution: done**.
    - **Test:** no test can see the wording.
    - **Cause:** the docstring claimed more than the check does.
    - **Fix:** nothing is done in a Designer that no agent started.
    - **Also covered:** the docstrings of `changes` and `emptied`.

- [x] **TST-1526 · "Kept when Claude changed it" is more than what happens** · README.md, `tests/qa_review/command.py` (help) · confirmed · follows TST-1515, generation 2 · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** The material is kept when the comparison finds a change. It doesn't compare frames, comments or the graph's attributes.
  - **Scenario.** Claude only adds a frame. Nothing is kept, and README says that it is.
  - **Fix.** Narrow both sentences to a change that the comparison finds.
  - **Resolution: done**.
    - **Test:** no test can see the wording.
    - **Cause:** "Claude changed it" is more than the comparison sees.
    - **Fix:** README and the help say "when a change was found", and README says what isn't compared.
    - **Also covered:** the command's docstring.

- [x] **SRV-485 · The advice on a fixed size leads to one that follows its parent** · `mcp_server/server_tools/output.py`, `export_outputs` · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** The description says "With the graph's size fixed (set_graph_size), the two matched". `set_graph_size`'s `overridable` is true by default, which makes the size follow the parent.
  - **Scenario.** An agent calls `set_graph_size(size_log2=11)` to make the published noise match Designer's. The two still differ.
  - **Fix.** Name the parameter: `set_graph_size` with `overridable=False`.
  - **Resolution: done**.
    - **Test:** `test_guide.py` pins the corrected sentence, seen failing.
    - **Cause:** `set_graph_size` makes the size follow the parent by default.
    - **Fix:** the description says `set_graph_size` with `overridable=False`.
    - **Also covered:** `render_sbs`' description, README and GUIDE.md don't give the advice.

- [x] **HLP-465 · The view of a parameter's function names it without its label** · `mcp_server/designer_helpers/describe_functions.py` · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** The header, and the lines "has no function" and "couldn't be read", are built from the identifier alone.
  - **Scenario.** `describe_graph(node_id=<blend>, parameter='opacitymult')` heads with `opacitymult`, where the user sees "Opacity".
  - **Fix.** Build the name as the listing does.
  - **Resolution: done**.
    - **Test:** three cases in `test_function_reads.py`, and five results of the live checks of `functions` and `fx_maps`, seen failing.
    - **Cause:** `_node_function_read` used the identifier alone.
    - **Fix:** it uses `_parameter_name`, so the header reads `<node>.perpixel (label "Per pixel function")`.
    - **Also covered:** "has no function", "an empty function" and "couldn't be read".
  - Questioned by TST-1529 (2026-12-27)

- [x] **HLP-466 · Two docstrings claim more than the code does** · `mcp_server/designer_helpers/labels.py` · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** They say how "the tools" name an input and print a label, in double quotes. `diff_graph`, `list_graph_inputs` and the output nodes print a label in single quotes.
  - **Scenario.** Whoever changes one of those trusts the docstring and leaves two forms.
  - **Fix.** Narrow both to the lines that go through these helpers.
  - **Resolution: done**.
    - **Test:** no test can see a docstring.
    - **Cause:** it claimed more than the helpers do.
    - **Fix:** it covers `describe_graph` and `apply_edits`' set op, and says which tools print labels their own way.
    - **Also covered:** `_quoted`'s docstring.
  - Questioned by HLP-468 (2026-12-27)

- [x] **TST-1527 · A type in a test is wider than its values** · `tests/unit/test_describe_feeds.py` · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** `how: str | dict[str, object]` holds only `node_ids` and `limit`.
  - **Scenario.** mypy can't see a wrong value.
  - **Fix.** `str | dict[str, list[str] | int]`.
  - **Resolution: done**.
    - **Test:** mypy strict passes; it passed before too, as the type was only wider than needed.
    - **Cause:** a loose annotation.
    - **Fix:** `str | dict[str, list[str] | int]`, in both places.
    - **Also covered:** none.

- [x] **TST-1528 · A comment in a test cites PLAN.md** · `tests/unit/test_agents.py` · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** "PLAN.md 5.4.3" is cited. PLAN.md is deleted before the merge.
  - **Scenario.** On `main` the citation leads nowhere.
  - **Fix.** Delete it.
  - **Resolution: done**.
    - **Test:** none, a comment.
    - **Cause:** PLAN.md dies with the branch.
    - **Fix:** the citation is gone.
    - **Also covered:** none.

- [x] **AGT-169 · A limit that is too small is spent on sessions that never answer** · `.claude/agents/qa-reviewer.md`, Ask · confirmed · follows AGT-165, generation 3 · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** A session that reaches its cap costs about its cap, so the average never shows that the cap is too low.
  - **Scenario.** $3 for 30 runs that need $0.30 each: the cap is $0.10, and every session ends without an answer until the limit is spent.
  - **Fix.** Stop, and report, when every run of a question reached its budget.
  - **Resolution: done**.
    - **Test:** none: one sentence, at generation 3.
    - **Cause:** the average can't show that the cap is too low.
    - **Fix:** "If every run in it reached its budget, stop and report."
    - **Also covered:** none.
  - Questioned by AGT-174 (2026-12-27)

- [x] **AGT-170 · A run asked again can't be judged on its first answer alone when it changed the material** · `.claude/agents/qa-reviewer.md`, Ask · confirmed · follows AGT-161, generation 2 · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** The file says to judge the first answer if it answers. The command compares and keeps the material after both messages. A second message that fails also reads `NO ANSWER`, which gets no verdict.
  - **Scenario.** "Make the tiles a little rougher": the new session changes them at once, gets the reply, and changes them again.
  - **Fix.** Judge such a session as a whole, the reply being the user's second message.
  - **Resolution: done**.
    - **Test:** a phrase in `test_agents.py`, seen failing.
    - **Cause:** a session that changed the material twice leaves only its last state.
    - **Fix:** the new session is judged as a whole, the reply being the user's second message.
    - **Also covered:** none.

- [x] **AGT-171 · A kept answer stays current when a file beside the material changes** · `.claude/agents/qa-reviewer.md`, Settle the answer · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** The hash covers the .sbs only. A material is also its folders `dependencies` and `<name>.resources`.
  - **Scenario.** The user changes a graph in `dependencies`. The old answer is taken, and a Claude that agrees with it is judged right.
  - **Fix.** Hash every file that is copied.
  - **Resolution: done**.
    - **Test:** a phrase in `test_agents.py`; that test had stopped at AGT-170's phrase, so its own failure wasn't seen. The command was tried on files: the hash changes with a dependency, a renamed image and a missing folder, and stays the same for a copy elsewhere.
    - **Cause:** only the .sbs was hashed.
    - **Fix:** one command hashes the .sbs and both folders.
    - **Also covered:** none.

- [x] **AGT-172 · What the qa-reviewer can't show is written only in PLAN.md** · README.md, its section on `tests/qa_review` · confirmed · found 2026-12-27 by the lead (Opus)
  - **Defect.** The plan says that the limits left "stay noted", and PLAN.md is deleted before the merge.
  - **Scenario.** After the merge a user reads a result, and nothing says what the test can't see.
  - **Fix.** README lists them in short.
  - **Resolution: done**.
    - **Test:** no test can see it.
    - **Cause:** the limits were in PLAN.md only.
    - **Fix:** README's section has a list, What a result can't show.
    - **Also covered:** none.
  - Questioned by AGT-173 (2026-12-27)

- [x] **HLP-467 · `set_function`'s result names the parameter without its label** · `mcp_server/designer_helpers/functions.py` · confirmed · found 2026-12-27 by the developer (Opus)
  - **Defect.** Three of its result lines give `node.parameter` by the identifier alone, as HLP-465's lines did.
  - **Scenario.** An agent that set a function on `opacitymult` tells the user of a parameter that their screen calls "Opacity".
  - **Fix.** The same helper names it.
  - Note (2026-12-27): three refusals of `apply_edits`' set op (`edits.py`) have the same gap, and are fixed with it.
  - **Resolution: done**.
    - **Test:** cases in `test_labels.py`, `test_set_function.py` and `test_delete_function.py`, 21 failing before, and the label checks of `functions` in a scratch run.
    - **Cause:** each line built `node.parameter` itself from the identifier.
    - **Fix:** `_parameter_at` in `labels.py` gives `7.opacitymult (label "Opacity")`, and `set_function`'s results, refusals and callers use it.
    - **Also covered:** the set op's refusals, expose's lines and refusals, `delete_function`'s callers, and the refusals of sweep and fit. The undo step's name keeps the identifier alone.
  - Questioned by TST-1530 (2026-12-27)
  - Questioned by HLP-475 (2026-12-27)

- [x] **AGT-174 · With one run a question, one dear question ends the run** · `.claude/agents/qa-reviewer.md`, Ask · confirmed · follows AGT-169, generation 4 · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** "If every run in it reached its budget, stop and report" speaks of one question's runs.
  - **Scenario.** Ten questions once each with $4: one change needs more than its $0.40, and the agent stops with most of the money left.
  - **Fix.** "If every run so far reached its budget".
  - **Resolution: done**.
    - **Test:** the phrase in `test_agents.py`, failing before.
    - **Cause:** the rule read one question's file, which with one run a question holds one run.
    - **Fix:** that one sentence: "If every run so far reached its budget, stop and report."
    - **Also covered:** nothing else.

- [x] **HLP-468 · The labels' docstring still says more than the code does** · `mcp_server/designer_helpers/labels.py` · confirmed · follows HLP-466, generation 2 · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** It names `apply_edits`' set op. Only that op's result line gives the label, and its refusals don't.
  - **Scenario.** A maintainer trusts it and leaves `7.Nb_X is driven by graph input ...` as it is.
  - **Fix.** With HLP-467's fix the refusals name the label too, and the sentence holds.
  - **Resolution: done**.
    - **Test:** `test_a_refusal_of_a_driven_parameter_names_it_by_its_label_too` (set, sweep and expose), and the fit's refusal in `test_fit.py`.
    - **Cause:** the docstring claimed more than the code did.
    - **Fix:** HLP-467's code makes the claim true, and the docstring lists the lines that name the label and those that don't.
    - **Also covered:** nothing else.
  - Questioned by HLP-471 (2026-12-27)

- [x] **SRV-486 · Two descriptions say more than the names' order does** · `mcp_server/server_tools/discovery.py`, `describe_node`; `server_tools/edits.py` · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** "One that several graphs have is refused": the bare `clouds_2` gives `clouds_2.sbs`'s graph, as a package has that name. "A name another node has too gives that node, then names the function node": `add` gives the function node, though a library graph has that name.
  - **Scenario.** An agent takes a hidden older graph for the one it read, as it wasn't refused.
  - **Fix.** Say the order in a few words, in one place.
  - **Resolution: done**.
    - **Test:** `test_one_description_says_in_which_order_a_definition_is_looked_for`, failing before.
    - **Cause:** each description told a part of the order, and more than was so.
    - **Fix:** `describe_node`'s gives the order once, in fewer characters than before, and `apply_edits`' add points to it.
    - **Also covered:** nothing else.
  - Questioned by SRV-487 (2026-12-27)

- [x] **HLP-470 · A package that holds its name only in a group counts as having that graph** · `mcp_server/designer_helpers/library.py`, `_library_path` · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** `_graphs_in_file(path, name)` finds a graph inside a group too, and the function then returns the name without the group.
  - **Scenario.** `X.sbs` holds `Group/X` alone: `X` is refused as "graph 'X' not found", though a library graph has that name.
  - **Fix.** Only a graph at the package's root counts there.
  - **Resolution: done**.
    - **Test:** `test_a_package_holding_its_name_only_in_a_group_is_found_by_the_graphs_name`, over a made-up library folder.
    - **Cause:** a graph inside a group counted as the package's own, and the group was then dropped.
    - **Fix:** only a graph at the package's root counts there.
    - **Also covered:** no package of Designer 16's library is so (0 of 312), and the text search misses none of its 1,025 graphs, measured against a parse.

- [x] **TST-1530 · A live check can't see a wrong line on `opacitymult`** · `tests/test_all_tools/functions/loop_parameters.py` · confirmed · follows HLP-467, generation 2 · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** It looks for `<node>.opacitymult calls`. HLP-467's fix put the label between the two, so `named` is always false there, which is what the check wants.
  - **Scenario.** `set_function` names an opacity whose loop's value isn't lost, and the check passes.
  - **Fix.** Look for the name with its label.
  - **Resolution: done**.
    - **Test:** with a server made to name every caller, the check passed with the old text and fails with the new one.
    - **Cause:** HLP-467 put the label inside the text that the check wants absent.
    - **Fix:** it looks for the name with its label.
    - **Also covered:** the other checks of six live categories that want a text absent: none depends on a parameter's name so.

- [x] **TST-1531 · The check of an unknown name fails on Windows** · `tests/test_all_tools/discovery/checks.py` · confirmed · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** It expects `/no_such_graph.sbs`, and the refusal gives the path with the system's separator.
  - **Scenario.** Four results of `discovery` fail in a run on Windows.
  - **Fix.** Take either separator.
  - **Resolution: done**.
    - **Test:** the check's pattern on a refusal with a Windows path: no match before, a match now. Not run on Windows.
    - **Cause:** the pattern held `/`.
    - **Fix:** it takes either separator.
    - **Also covered:** nothing else.

- [x] **HLP-471 · The labels' docstring counts every refusal** · `mcp_server/designer_helpers/labels.py` · confirmed · follows HLP-468, generation 3 · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** "The refusals included": those of a value (`Nb_X is an integer parameter; 2.5 is not a whole number`) give the identifier alone, as does the graph input in expose's result.
  - **Scenario.** A maintainer trusts it and leaves those out of a change.
  - **Fix.** Narrow the claim, nothing else.
  - **Resolution: done**.
    - **Test:** none, at generation 3.
    - **Cause:** the claim covered every refusal.
    - **Fix:** the docstring lists the lines that give the label, and says that others may give the identifier alone.
    - **Also covered:** nothing else.
  - Questioned by HLP-472 (2026-12-27)

- [x] **AGT-175 · A judge's scripts break the type check** · `.claude/agents/qa-reviewer.md` · confirmed · found 2026-12-27 by the lead (Opus)
  - **Defect.** The file doesn't say where the agent's own scripts go. It left three in its results folder, under `temp/`, which mypy reads but for folders whose name starts with a dot.
  - **Scenario.** `test_types.py` fails for whoever runs it next, over files that aren't the project's.
  - **Fix.** Its scripts go in `<results>/.scripts/`.
  - **Resolution: done**.
    - **Test:** the phrase in `test_agents.py`, failing before.
    - **Cause:** the file didn't say where the agent's scripts go.
    - **Fix:** they go in `<results>/.scripts/`.
    - **Also covered:** nothing else.

- [x] **HLP-472 · The labels' docstring still counts every line of `set_function`** · `mcp_server/designer_helpers/labels.py` · confirmed · follows HLP-471, generation 4 · found 2026-12-27 by a reviewer (Sonnet)
  - **Defect.** The refusal of an unknown name lists the graph's inputs by identifier alone (`function_compiler.py`).
  - **Scenario.** A maintainer trusts the list and leaves that refusal out of a change.
  - **Fix.** Narrow the item, nothing else.
  - **Resolution: done**.
    - **Test:** none, at generation 4.
    - **Cause:** the item named the tool instead of its lines.
    - **Fix:** it covers the parameter that is set and the callers' parameters.
    - **Also covered:** the list's other items, read against the code: `describe_graph`'s, `delete_function`'s refusal and the refusals are narrowed too.

- [x] **HLP-474 · A library node listed by its address is refused with a misleading reason** · `mcp_server/designer_helpers/library.py`, `_library_path` · confirmed · follows HLP-469, generation 2 · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** `describe_graph` prints `instance:pkg:///clouds` for a library node when a graph of the user's has that name at another address. The resolver takes the address for a file's path.
  - **Scenario.** The user keeps an edited copy of `arc_pavement` in a folder of their package. An agent reads `instance:pkg:///arc_pavement` and is told that this is no library package, as before the plan's fix G.
  - **Fix.** Either `describe_graph` prints a library node whose name isn't unique by its file, `instance:<file>/<graph>` (the user's decision), or an address is refused with the definitions to choose from.
  - **Resolution: done**.
    - **Test:** `test_library_subfolders.py`: each kind of library name, printed and then resolved to the same file and graph, and the user's own graphs; `check_a_library_graphs_name_in_a_listing_gives_that_graph_again`, live. 10 unit tests and 14 of 31 live results failed before.
    - **Cause:** `node_kind` named a library graph as it names the user's: by its identifier, or by its address when another graph had that name.
    - **Fix:** the user chose the listing (2026-12-27: "Yes, show it"). `_instanced_name` in `core.py` prints a library graph as `instance:<file>/<graph>` when its name isn't unique, from one pass over the library's files per call: 0.1 s. `describe_node`, the add op and `search_nodes` take it.
    - **Also covered:** every line that prints a node's kind, and the summary's dependencies. All 1,025 graphs of the library, printed so, gave their own file and graph (a probe). An address that still comes in is refused as an unknown name. `diff_graph` keeps its own naming.
  - Questioned by HLP-476 (2026-12-27)

- [x] **HLP-475 · Five comments still give a caller's form without its label** · `mcp_server/designer_helpers/functions.py`, `mcp_server/server_tools/functions.py` · confirmed · follows HLP-467, generation 2 · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** They say "as graph/node.parameter". Each entry is now `_parameter_at`'s text, with the label.
  - **Scenario.** A maintainer passes `callers` to code that reads the bare form, such as `_replacing`. Nothing does today.
  - **Fix.** Say the form that `_parameter_at` gives.
  - **Resolution: done**.
    - **Test:** none, as they are comments.
    - **Cause:** HLP-467 changed the entries' text, not the comments on them.
    - **Fix:** all five point to `_parameter_at` for the form.
    - **Also covered:** nothing else.

- [x] **AGT-176 · ROADMAP.md lists this branch's work as to be done** · ROADMAP.md, items 39 and 174 · confirmed · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** Both are unchecked, and 174 ends with a draft to approve.
  - **Scenario.** After the merge, an agent starts a second harness for the same questions.
  - **Fix.** Check both, and say in 39 what wasn't taken over.
  - **Resolution: done**.
    - **Test:** no test can see it.
    - **Cause:** the lead had left it for the end of the branch.
    - **Fix:** both are checked, with what was built and what stayed out.
    - **Also covered:** no other item names this work.

- [x] **HLP-476 · The listing's new name, given as a graph, gets the wrong refusal** · `mcp_server/designer_helpers/core.py`, `find_graph` · confirmed · follows HLP-474, generation 3 · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** A name with a `/` is read as an address in the user's packages.
  - **Scenario.** `describe_graph(graph='noise_clouds_2.sbs/clouds_2')` says that no open graph has that address. `clouds_2` alone is told that it is a graph of Designer's library, and what works.
  - **Fix.** The library's refusal for a name that holds `.sbs/`.
  - **Resolution: done**.
    - **Test:** two unit cases in `test_library_refusal.py` and one result in `lookup`, live, all failing before.
    - **Cause:** `find_graph` knew one meaning of a `/`.
    - **Fix:** an unmatched name holding `.sbs/` goes to `_library_refusal`, which says what the form names, as nothing is looked up.
    - **Also covered:** every tool that finds its graph through `find_graph`.

- [x] **HLP-477 · Three names are `Any` by `re.findall`** · `mcp_server/designer_helpers/core.py`, `_library_names`; `tests/test_all_tools/discovery/checks.py` · confirmed · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** They take the type of `re.findall`'s result, which is `Any`.
  - **Scenario.** mypy checks nothing done with them.
  - **Fix.** Annotate the locals.
  - **Resolution: done**.
    - **Test:** lint and types pass, and no behaviour changes.
    - **Cause:** mypy doesn't report an implicit `Any`.
    - **Fix:** the locals are annotated.
    - **Also covered:** nothing else.
  - Questioned by TST-1533 (2026-12-27)

- [x] **SRV-487 · Two descriptions don't fit the listing's new names** · `mcp_server/server_tools/discovery.py`, `describe_node`, `describe_graph` · confirmed · follows SRV-486, generation 3 · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** `describe_node`'s says that a name with `instance:` is only looked up as a library graph's name, while `instance:<file>/<graph>` is taken as file and graph. `describe_graph`'s says that a library graph goes by its definition when one "at another address" has its name: the address doesn't matter there.
  - **Scenario.** An agent rewrites a name that it could have passed as it stands.
  - **Fix.** Narrow both.
  - **Resolution: done**.
    - **Test:** `test_one_description_says_in_which_order_a_definition_is_looked_for` on the first, failing before. None can see the second.
    - **Cause:** HLP-474's fix gave the listing a second form.
    - **Fix:** both sentences are narrowed.
    - **Also covered:** two docstrings of `graph_inputs.py` that gave the bare form of `where`.

- [x] **TST-1533 · Two more names are `Any` by `re.findall`** · `tests/qa_review/designer.py`, `_packages` · confirmed · follows HLP-477, generation 2 · found 2026-12-27 by a reviewer (Opus)
  - **Defect.** The pairs take the type of `re.findall`'s result.
  - **Scenario.** mypy checks nothing done with them.
  - **Fix.** Annotate a local.
  - **Resolution: done**.
    - **Test:** lint and types pass, and no behaviour changes.
    - **Cause:** HLP-477's fix looked at two files only.
    - **Fix:** a local is annotated.
    - **Also covered:** the branch's other added lines: one more, in `test_agents.py`, is annotated too.
