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

**Last used:** PLG-45, SRV-345, HLP-372, INS-84, TST-1287, AGT-147.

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
| Low-medium | 0 | 6 |
| Low | 0 | 48 |
| **Total** | **0** | **54** |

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
| 2026-12-06, the merge's step that deletes the squashed branch (the `delegate` skill) | Opus (developer) | 1 | 0 | 0 | 119,866 | 2 min |
| 2026-12-06, step 1 (the GPU reading in the pool's output) | Opus (developer) | 1 | 0 | 0 | 303,282 | 21 min |
| 2026-12-06, the first review (step 1 and the merge step) | Sonnet | 2 | 4 [4 Low] | 4 [4 Low] | 246,660 | 6 min |
| 2026-12-06, the first review's fixes | Opus (developer) | 1 | 0 | 0 | 361,975 | 10 min |
| 2026-12-07, item 137's close (its ROADMAP result, README's run time, `git merge-base` for the reading agents) | Opus (developer) | 1 | 0 | 0 | 217,127 | 11 min |
| 2026-12-07, the entire branch against main | Opus | 2 | 3 [3 Low] | 3 [3 Low] | 311,488 | 8 min |
| 2026-12-07, the Opus round's fixes | Opus (developer) | 1 | 0 | 0 | 47,364 | 5 min |
| 2026-12-07, item 136's step 0a (the Claude Desktop probe and its checklist) | Opus (developer) | 1 | 0 | 0 | 299,469 | 21 min |
| 2026-12-07, item 136's step 0a, a Sonnet round | Sonnet | 2 | 13 [2 Low-medium, 11 Low] | 13 [2 Low-medium, 11 Low] | 272,973 | 8 min |
| 2026-12-07, the fixes of item 136's step 0a round | Opus (developer) | 1 | 0 | 0 | 81,344 | 7 min |
| 2026-12-07, the fixes of item 136's step 0a, a Sonnet round | Sonnet | 2 | 11 [1 Low-medium, 10 Low] | 11 [1 Low-medium, 10 Low] | 268,634 | 6 min |
| 2026-12-07, six fixes of the step 0a fixes' round (TST-1269 to TST-1271, TST-1273 to TST-1275) | Opus (developer) | 1 | 0 | 0 | 32,743 | 4 min |
| 2026-12-07, item 136's step 1 (Claude Desktop's config module, the installer's question, the uninstaller, `entry.py`) | Opus (developer) | 1 | 0 | 0 | 438,908 | 34 min |
| 2026-12-07, step 1: the question skipped without Claude Desktop | Opus (developer) | 1 | 0 | 0 | 11,063 | 3 min |
| 2026-12-07, item 136's step 1 and six fixes of step 0a, a Sonnet round | Sonnet | 3 | 13 [3 Low-medium, 10 Low] | 13 [3 Low-medium, 10 Low] | 601,498 | 12 min |
| 2026-12-07, the fixes of step 1's round (INS-74 to INS-82, TST-1276 to TST-1279) | Opus (developer) | 1 | 0 | 0 | 101,506 | 13 min |
| 2026-12-07, the fixes of step 1's round, a Sonnet round | Sonnet | 2 | 7 [7 Low] | 7 [7 Low] | 358,856 | 8 min |
| 2026-12-07, the last fixes of step 1 (INS-83, INS-84, TST-1280 to TST-1284) | Opus (developer) | 1 | 0 | 0 | 28,396 | 6 min |
| 2026-12-07, item 136's close: the branch's code removed on the user's word, README and ROADMAP | Opus (developer) | 1 | 0 | 0 | 139,680 | 5 min |
| 2026-12-07, the entire branch against main | Opus | 1 | 3 [3 Low] | 3 [3 Low] | 135,636 | 7 min |
| 2026-12-07, the Opus round's fixes (TST-1285 to TST-1287) | Opus (developer) | 1 | 0 | 0 | 11,373 | 1 min |
| **Total** | | **28** | **54 [6 Low-medium, 48 Low]** | **54 [6 Low-medium, 48 Low]** | **4,389,841** | **198 min** |

## Review log

### 2026-12-06: step 1 of ROADMAP item 137 (the GPU reading) and the merge step, a Sonnet round

- **Scope:** `git diff b34734d c83f5f6 -- . ':(exclude)PLAN.md'`: `tests/test_all_tools/gpu_load.py` (new),
  `workers.run_pool`, the pool's unit tests, README.md, and the `delegate` skill's merge step with its retelling in
  `docs/agent-workflow.md`.
- **How:** two reviewers (Sonnet): the code and tests (`tests/`), and the docs and docstrings against the code. No
  tests run. The lead read every quoted line. The reviewer's one probe, the real format of `ioreg`'s line, the lead
  had measured already on 2026-12-06: `ioreg -r -d 1 -w 0 -c IOAccelerator` printed one `"Device Utilization %"=13`,
  with no spaces around `=`, so the parser's fixture holds and this Mac has one GPU entry.
  Notes kept as notes, not findings: `docs/agent-workflow.md`'s step 10 retells the merge step without its condition,
  but defers to the skill by a pointer; README doesn't name the reading's no-reading lines, which the one sentence the
  step asked for leaves out; ROADMAP item 137's row says "in the summary" where the lines come after it, to be
  reworded when the item is checked.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** TST-1245, TST-1246, TST-1247, TST-1248: 4 Low.
- **Suggested order:** all four in one go: three are a line of code or docstring each, one a test.
- **Checked and found fine:** thread safety (the sampler alone writes `readings` and `failures`, read after the
  join; `began` and `ended` are the main thread's); the run can't be held longer than one try, at most
  `IOREG_LIMIT_S`, and `wall` is measured before the join; the attribution's boundaries and the summary tests' figures,
  recomputed by hand; each outcome line's test; typing and lint; the `live-check` skill needs no change; the merge
  step matches the sentence the user approved, and `git branch -d` refusing a squashed branch was measured by the
  developer in a throwaway repository.

### 2026-12-07: the entire branch against main, an Opus round

- **Scope:** `git diff main...selftest-gpu-load -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'` at e3b94b4. Besides
  step 1 and the merge step, it holds the item's close, which got no Sonnet round of its own (small docs): ROADMAP
  item 137 checked with its result, the run's 19 minutes in README.md and `workers.py`'s docstring, and `git
  merge-base` in `reviewer.md` and `analyst.md`.
- **How:** two reviewers (Opus): the code and tests (`tests/`), and the docs and rules against the code and the
  outputs of the 2026-12-07 runs and probes. No tests run. The lead read every quoted line and settled the figures
  against run 1's worker lines: `editor_panels_and_fit` from 0 s to 639 s, `facts` from 639 s to 1105 s, the last
  other worker ending at 407 s.
- **Not verified:** none. The docs reviewer couldn't recompute "the ten checks … hold 49 %": the runner's per-check
  report gave 14265 of 29114 %-s for those ten rows, and the lead read that each edits VIEW3D_SLOW and that the 2D
  shot's check sets no window state.
- **Resolutions assessed:** TST-1245 to TST-1248 hold. TST-1248's Also covered missed ROADMAP item 137's row:
  questioned by TST-1251.
- **Findings:** TST-1249, TST-1250, TST-1251: 3 Low. Both reviewers found TST-1251; merged.
- **Longest chain still growing:** TST-1248 → TST-1251, generation 2.
- **Suggested order:** all three in one go: wording of a docstring and of item 137's row.
- **Unspecified:** whether a checked ROADMAP item's approach text, as the user approved it, is reworded when its
  result shows a phrase was off, or kept with the Done note correcting it. The lead has TST-1251 narrow it, as the
  2026-12-06 log planned. For the user at the convergence report. The user, 2026-12-07: rewording it is fine.
- **Outside the areas, not findings:** `categories.py`'s per-category times (343 s and 196 s, 2026-11-26) and README's
  lifecycle "about 3 minutes, 2026-11-23" carry their dates and conditions. Run 2's one failure is ROADMAP's known
  random failure, `check_designer_stayed_behind`, told to the user.
- **Not worth a fix:** the reader's test pins `ioreg`'s command and timeout but not `text=True`, `capture_output=True`
  or `errors='replace'`; dropping one would print a "the reader raised" line on every run.
- **Checked and found fine:** the sampler's start and stop against step 1, and no reading in `alone.run` or off
  macOS; each outcome line, and the reading counting as no check; each test failing without its code (the first try,
  an exit that doesn't wait out the period, the failure lines' order, the overlap wording, the attribution); `ioreg`'s
  run in the sampler's thread beside `spawn` (both close their descriptors, pipes not inherited); README's 19 and 10
  minutes and its GPU paragraph; `gpu_load.py`'s docstrings; `workers.py`'s lifecycle bullet; the two agent files'
  lists match, and no other list or allow-list holds them.

---

### 2026-12-07: step 0a of ROADMAP item 136 (the Claude Desktop probe), a Sonnet round

- **Scope:** `git diff 1232a09 521c6bf -- . ':(exclude)PLAN.md'`: `tests/claude_desktop/probe.py` (new), its unit
  tests, `conftest.with_client`, `test_waits.py`, and README.md's "Measuring Claude Desktop" with its How it works row.
- **How:** two reviewers (Sonnet): the code and tests, and README's checklist against the probe and step 0 as the user
  approved it. No tests run. The lead read every quoted line, and the SDK's `func_metadata.py:205-226` and `:532-536`
  for TST-1254.
- **Not verified:** none. What only step 0b can show (whether Claude Desktop sends a progress token, rewrites its file
  as it quits, stamps `mcp.log` in UTC, updates on a reopen) is in the fixes, which hold either way.
- **Settled as not findings:** the assertion message "the names alone: a value may be a secret"
  (`test_claude_desktop_probe.py:58`) gives the reason the report holds names, and the check pins the names; the
  stdio test's missing timeout on `initialize()` (DECISIONS.md, Low-value findings about the tests and docs); two
  concurrent calls sharing a number (a window of nanoseconds).
- **Settled by the plan:** where the checklist lives and when it leaves README.md, which the docs reviewer raised as
  Unspecified: the plan the user approved keeps the probe and its checklist for a check after each Claude Desktop update
  (item 136's step 4). `probe_text` split into `probe_text` and `probe_text_raised` is the lead's choice of
  2026-12-07, told to the user: the key is read from the tool's listing.
- **Findings:** TST-1252 to TST-1264: 2 Low-medium, 11 Low.
- **Longest chain still growing:** none.
- **Suggested order:** all in one go: the probe's code (TST-1252, TST-1254 to TST-1257), then the checklist
  (TST-1253, TST-1258 to TST-1264).
- **Checked and found fine:** every tool and field of step 0a, the text's exact length and markers, the progress
  token's test (the dispatcher's own), the cancellation reaching the probe, `_meta` in `tools/list`, the image as
  content with no output schema, `with_client`'s other callers, `test_waits.py`'s entry, each test failing without its
  code; the checklist's coverage of 0b, Cowork included, and every tool name, argument and log line it cites.

### 2026-12-07: the fixes of item 136's step 0a, a Sonnet round

- **Scope:** `git diff 3c3b694 bd579a8 -- . ':(exclude)PLAN.md'`: the probe, its tests, README.md's checklist and the
  round's resolutions in REVIEW.md.
- **How:** two reviewers (Sonnet): the code and tests, and the checklist. No tests run. The lead read every quoted
  line.
- **Resolutions assessed:** TST-1252 and TST-1254 to TST-1264 hold in the code. TST-1253 is questioned by TST-1265,
  TST-1266 and TST-1267; TST-1252's checklist side by TST-1271.
- **Not verified:** none. Where the Code tab's probe logs (TST-1270) is for 0b itself to show.
- **Settled as not findings:** a call refused by its arguments not counted as received (no checklist argument is out
  of range); one assertion message over two checks (pytest prints the failing part); no test cancelling a wait
  without progress (the same `except`); the longer waits with progress left unmeasured when the shortest one returns
  whole (the real server sends none: the lead's call); whether the 117,000-character chat fills with both texts (0b
  shows it, and TST-1264's fix gives each size its own chat).
- **Findings:** TST-1265 to TST-1275: 1 Low-medium, 10 Low.
- **Longest chain still growing:** TST-1253 → TST-1265, TST-1266, TST-1267, generation 2; TST-1252 → TST-1271,
  generation 2.
- **Suggested order:** the lead brings the user a design for the config's edits first (AGENTS.md, Rethink the design
  when fixes chain): TST-1265 to TST-1268 and part of TST-1272 depend on it. The rest in one go.
- **Checked and found fine:** every tool name, argument and log line the checklist cites; each of the round's test
  changes failing without its fix; `get_guide`'s output schema as the guard of "as the server's are".

### 2026-12-07: item 136's step 1 and six fixes of step 0a, a Sonnet round

- **Scope:** `git diff bd579a8 56867c5 -- . ':(exclude)PLAN.md'`: `claude_desktop_config.py` and
  `tests/claude_desktop/entry.py` (new), `install.py`, `uninstall.py`, their tests and the conftest guard, README.md and
  `.claude/rules/install.md`, the probe's six fixes, and the resolutions in REVIEW.md.
- **How:** three reviewers (Sonnet): the module with `entry.py`; the installer and the uninstaller; the docs and the
  probe's fixes. No tests run. The lead read every quoted line. Whether `pgrep` sees Claude Desktop from an agent's Bash
  (a sandbox could hide it): this Bash listed 955 processes, PyCharm's, iTerm's and Finder's among them, so nothing
  hides other apps' processes from it; Claude Desktop wasn't running.
- **Resolutions assessed:** TST-1265 to TST-1268, TST-1269 to TST-1275 hold. TST-1265 is questioned by INS-76 and
  INS-81, TST-1267 by INS-81, TST-1275 by TST-1279.
- **Not verified:** the Windows branch of `running()`: whether `(Get-Process -Name claude -ErrorAction
  SilentlyContinue).Path` exits 0 with no such process (if 1, every write on Windows is refused), and Claude Desktop's
  process paths there. No Windows machine here; the code and README say it is unverified. A run on Windows with
  Claude Desktop closed, then open, settles it.
- **Settled as not findings:** the Code tab loading Claude Desktop's servers (README cites Claude Code's docs, which the
  research read on 2026-12-05; 0b's step 5 measures it, and step 4 updates README); "the step's last line" before an
  "It runs:" line (wording only); "Standard library only" with `project_constants` (itself standard library only, the
  point being no venv); each write replacing the backup (the backup is the file before that write, as said); step 7
  after a failed removal (its lines say why, and the backup stays until the user decides).
- **Not worth a fix:** no `timeout` on the process listing (a hung `pgrep` or PowerShell; the repo's other `pgrep`
  calls have none); another user's Claude Desktop counted as running; a lone surrogate or absurdly deep JSON in the
  config; a change to the file between the read and the write; `entry.py` deleting a backup already gone.
- **Findings:** INS-74 to INS-82, TST-1276 to TST-1279: 3 Low-medium, 10 Low. INS-74 found by all three reviewers.
- **Longest chain still growing:** TST-1253 → TST-1265 → INS-76, INS-81, generation 3.
- **Suggested order:** INS-74, INS-75, INS-76 first; then the rest in one go.
- **Checked and found fine:** Claude Code's part unchanged; the question's flow on every path; every case's line,
  with nothing of another entry; `--dry-run` writing nothing; the copy's check and the order of writes; mode, inode and
  extended attributes kept; the guard reaching every unit test; the docs against the code; each test failing without
  its code but those above.

### 2026-12-07: the fixes of item 136's step 1, a Sonnet round

- **Scope:** `git diff 9678e3a 267988d -- . ':(exclude)PLAN.md'`: `claude_desktop_config.py`, `install.py`,
  `uninstall.py`, their tests, README.md, the probe's test, and the resolutions in REVIEW.md.
- **How:** two reviewers (Sonnet): the code and tests, and the docs. No tests run. The lead read every quoted line.
- **Resolutions assessed:** INS-74 to INS-82, TST-1276 to TST-1279 hold. Questioned: INS-76 by INS-83, INS-75 by
  INS-84, TST-1278 by TST-1280, INS-74 by TST-1281.
- **Notes, not entries:** under INS-81, its 'mcpServers no object' row (generation 4, a test leftover); under INS-76,
  a Ctrl-C during the write itself (not worth code).
- **Settled as not findings:** `_failed`'s docstring wording, a generation-4 docs point, goes with INS-83's fix; a backup
  write cut midway (the config is untouched, and its line says so); `entry.py`'s "The backup stays" after a line naming
  it (outside the diff, harmless); README not saying the backup holds the whole file (made readable by its owner only).
- **Findings:** INS-83, INS-84, TST-1280 to TST-1284: 7 Low.
- **Longest chain still growing:** TST-1253 → TST-1265 → INS-76 → INS-83, generation 4.
- **Converged:** the step's round found only a few Low ones (the `project-code-review` skill, step 7); once the
  developer fixes them, step 1's reviews are done.
- **Checked and found fine:** the put-back never writes other bytes than those read, nor removes a file it didn't make;
  an update keeps every other key and entry; each changed line but INS-83's and INS-84's; each new test failing without
  its fix but INS-83's branch and INS-81's row.

### 2026-12-07: the branch's code removed, on the user's word

- The user dropped Claude Desktop's Chat as a client ("i dont want anymore claude chat as a client for our mcp. clade
  code in CLI and cloude code in claude desktop is good enough"), then: "remove it all, no archive, skip the check".
  Every file the branch changed is back to `main`'s version and its new files are gone: `claude_desktop_config.py`,
  `tests/claude_desktop/`, their tests. The findings above, TST-1252 to TST-1284 and INS-74 to INS-84, stay as the
  record of their reviews; the code they name exists only in this branch's history.
- What the branch keeps: README.md's paragraph on where the server works (Claude Code in a terminal and in Claude
  Desktop's Code tab), and ROADMAP item 136 checked with the decision.

### 2026-12-07: the entire branch against main, an Opus round

- **Scope:** `git diff main...claude-desktop-client -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'` at a3354b4:
  README.md's paragraph in "Where the tools are available" and ROADMAP item 136's row.
- **How:** one reviewer (Opus), the diff being a few lines of docs. No tests run. The lead read every quoted line.
- **Not checked, on the user's word** ("skip the check"): whether the Code tab differs from a terminal where README
  assumes one: a variable exported only in the shell reaching a Claude Desktop started from the Dock, `/mcp`, and
  "exit and run `claude --continue`". Told to the user at the convergence report.
- **Settled as not findings:** Cowork dropped with Chat (the lead's reading, told to the user, who didn't object); no
  DECISIONS.md entry for the clients (README keeps the decision); items 134 and 135 naming Claude Desktop (their
  history as of their check).
- **Findings:** TST-1285 to TST-1287: 3 Low.
- **Converged:** an Opus round of the entire branch found only a few Low ones (the `project-code-review` skill, step 7).
- **Checked and found fine:** no file or reference of the removed code left outside REVIEW.md and PLAN.md; no other doc
  contradicting the paragraph but TST-1285's; item 136's quotes and finding ranges.

## High

## Medium-high

## Medium

## Low-medium

- [x] **TST-1252 · `probe_wait` can't wait without progress when the client sends a token, the real server's case** · `tests/claude_desktop/probe.py:150-172`, `:3-4` · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** `probe_wait` calls `ctx.report_progress` every 10 s, which sends a notification whenever the request
    carries a progress token. The real server never sends progress. The module docstring promises "how long a tool
    call may run, with and without progress notifications", but without progress happens only when the client sends
    no token.
  - **Scenario.** Claude Desktop sends a token: the 70 s and 250 s waits of README's checklist then measure a call kept
    alive by progress, not a long Designer job with none, and step 2c reads the wrong case.
  - **Fix.** A parameter of `probe_wait` that turns the progress off, with a unit test; the checklist's waits without
    progress, as the real server's calls are, and one with it, to see whether progress changes the cut.
  - **Resolution: done**.
    - **Test:** `test_probe_wait_sends_progress_only_when_asked_and_logs_its_start_and_end` failed with "none by
      default, even with a progress token", 5 notifications seen.
    - **Cause:** `probe_wait` reported progress whenever the request carried a token.
    - **Fix:** `probe_wait(seconds, progress=False)`: without it the wait sends nothing, as the server's tools do,
      and sleeps in one piece. Its start line logs `progress: on/off, progress token: yes/no`. The checklist's 30, 70
      and 250 s waits send none; the shortest one cut is then sent again with progress.
    - **Also covered:** the cancel test asks for progress, so it still cancels at its first notification.
  - Questioned by TST-1271 (2026-12-07)

- [x] **TST-1253 · The checklist edits Claude Desktop's config while it runs, and never checks the result** · `README.md:400-410`, `:449-450` · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** Steps 1 and 7 have the agent write `claude_desktop_config.json` first and the user quit Claude Desktop
    afterwards. ROADMAP item 136 records Claude Desktop rewriting its own preferences in that file while it runs. Nothing
    checks that the file still parses after either write, nor that step 7's removal held. The backup's place isn't
    named. Step 1's "Without one, stop" leaves the entry in the user's config. Its `started:` check can match a line
    from an earlier start.
  - **Scenario.** Claude Desktop writes its file as it quits, from its own copy: step 7's removal is undone and the
    probe starts at every launch, with nothing to notice it. A write that breaks the JSON stops Claude Desktop loading
    the user's other servers.
  - **Fix.** Quit first, then the agent writes and checks that the file parses, then the user opens Claude Desktop; in
    both steps. Name the backup's place and keep it until step 7's check passes. After step 7's reopen, check that no
    `probe` entry is in the file. "Stop" becomes "stop, then step 7". The `started:` line counted is one written after
    the reopen.
  - **Resolution: done**.
    - **Test:** none fits: README's steps only. The lead read steps 1 and 7.
    - **Fix:** steps 1 and 7 run: quit Claude Desktop; the agent writes, then checks that the file parses
      (`python3 -m json.tool`) and holds, or lacks, the entry, putting the backup back if it doesn't parse; then the
      user opens Claude Desktop. The backup is `claude_desktop_config.json.before-probe`, beside the file, kept until
      step 7's check passes. Step 1 counts a `started:` line written after the reopen, and "stop" goes to step 7.
      Step 7 ends with no `probe` entry in the file and no new `started:` line after the reopen.
  - Questioned by TST-1265, TST-1266, TST-1267 (2026-12-07)

- [x] **TST-1265 · The checklist's config checks can't see another server lost, and step 7 then deletes the backup** · `README.md` (Measuring Claude Desktop, steps 1 and 7) · confirmed · follows TST-1253, generation 2 · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** Steps 1 and 7 check only that the file parses and holds, or lacks, a `probe` entry. The agent edits the
    file itself, so a slip that drops or changes another server's entry, or a write cut midway, passes both checks;
    step 7 then deletes the backup, the only copy of the original. An entry of the user's own named `probe` is
    overwritten in step 1 and removed in step 7.
  - **Scenario.** The agent's edit loses another server's entry: both checks pass, the backup goes, and the user finds
    the server missing later.
  - **Fix.** For the lead to decide: every check this needs (the other entries unchanged, a write checked before it
    replaces the file, no `probe` entry there before) is what step 1's checked write must do for the installer.
  - **Resolution: done**, by the design the user approved (2026-12-07): the config's edits are code, step 1's module
    `claude_desktop_config.py`, not hand edits.
    - **Test:** `test_claude_desktop_config.py::test_a_new_text_that_fails_its_check_is_never_written`,
      `::test_someone_elses_entry_of_that_name_is_left_as_it_is`,
      `test_claude_desktop_entry.py::test_someone_elses_probe_entry_is_left_as_it_is`, failing before the module.
    - **Cause:** the checklist's checks could see only that the file parsed and held, or lacked, `probe`.
    - **Fix:** the module writes a copy and checks it against every other key and entry of the file as read before
      the file is touched; only an entry that runs the probe is touched; `entry.py remove` deletes the backup only
      after a removal that read back. README's steps 1 and 7 run `entry.py`.
  - Questioned by INS-76, INS-81 (2026-12-07)

- [x] **INS-74 · A rerun of the installer replaces this server's whole Claude Desktop entry, dropping the user's `env`** · `claude_desktop_config.py:198-210` (`add`); `tests/unit/test_claude_desktop_config.py:147-156`; `README.md` (Where the tools are available) · confirmed · found 2026-12-07 by three reviewers (Sonnet, Sonnet, Sonnet)
  - **Defect.** `add` builds `{"command", "args"}`, compares the whole entry for 'unchanged', and writes that over ours
    on 'updated'. Any other key the user put in ours, `env` first, is gone, with only "updated" said.
    `test_ours_different_is_updated` encodes it. README says a rerun "updates it".
  - **Scenario.** Claude Desktop, a GUI app, doesn't inherit a shell's variables, so the user adds `SD_DESIGNER_APP` in
    the entry's `env` (item 136's step 4 will say to). The next installer run takes the default yes, as the entry is
    ours, and drops it.
  - **Fix.** Set only `command` and `args` on our entry, keeping its other keys; compare those two for 'unchanged'.
    README shows the entry's shape where the manual install points.
  - **Resolution: done**.
    - **Test:** `test_ours_already_the_same_writes_nothing` (ours with `env`) and
      `test_ours_different_is_updated_keeping_its_other_keys` failed.
    - **Cause:** `add` built `{command, args}` and compared the whole entry.
    - **Fix:** on ours, `add` sets only `command` and `args`, and 'unchanged' compares those two alone. README shows the
      entry's shape and says a key such as `env` stays.
  - Questioned by TST-1281 (2026-12-07)

- [x] **INS-75 · The installer's "answer: no" line says the config holds no entry of this server when it couldn't read it, or holds another's** · `install.py:676-683` (`_claude_desktop_said`) · confirmed · found 2026-12-07 by two reviewers (Sonnet, Sonnet)
  - **Defect.** For no, only 'not found' prints `found.said`; every case but 'ours' prints "its config holds no entry of
    this server": an unusable file nothing could read, and an entry of that name running another path, such as this
    project before its folder moved. The test covers no unusable case.
  - **Scenario.** A hand-broken config and a run without a terminal: step 3 says the config holds no entry of ours.
  - **Fix.** For 'unusable' and 'another', print `found.said`, with what another entry runs, as the yes path does; the
    test gets those cases.
  - **Resolution: done**.
    - **Test:** `test_claude_desktop_no_leaves_its_config_as_it_is`, its 'another' and 'not JSON' cases, failed.
    - **Fix:** for the answer no, every case but ours, none and no file prints `find`'s line, 'another' adding
      "It runs:". The 'another' row of `test_the_claude_desktop_default_is_yes_only_with_this_servers_entry_there`
      updated to it.
  - Questioned by INS-84 (2026-12-07)

- [x] **INS-76 · A write that fails after the file was opened leaves the user's config cut, and the line doesn't say so** · `claude_desktop_config.py:246-250`, `:288-297` · confirmed · follows TST-1265, generation 3 · found 2026-12-07 by two reviewers (Sonnet, Sonnet)
  - **Defect.** `_write_in_place` opens with `'wb'`, which empties the file first. A write that then fails (no space,
    an I/O error, Ctrl-C), or one that doesn't read back, leaves the file empty or cut, and the line is the one an
    `open` that failed gives, with the file untouched. Nothing puts the file back, though the bytes read are in memory.
    Raised at generation 3: a defect of the code that writes the user's file.
  - **Scenario.** The write is cut: Claude Desktop can't parse its config and loads none of the user's servers; the
    line reads as if the file were as before.
  - **Fix.** After a failure past the `open`, write the bytes read back, and say which happened: put back as it was, or
    couldn't be, with the backup to copy over it.
  - **Resolution: done**.
    - **Test:** `test_a_write_cut_midway_puts_the_config_back_or_says_it_couldnt` failed: a cut write that raises, a cut
      write that doesn't read back, and a put-back that fails too.
    - **Cause:** `'wb'` empties the file first, and the failure's line was the untouched one's.
    - **Fix:** `_failed` says "left as it is" when the file still holds the bytes read; otherwise it writes them back,
      or removes a file it created, and says "put back as it was" or "couldn't be put back… Copy its backup over it".
    - **Also covered:** a failed `open` (`test_a_write_that_fails_untouched_…`) and the uninstaller's line.
  - Questioned by INS-83 (2026-12-07)
  - Note (2026-12-07): a Ctrl-C during the in-place write itself is not put back (`_write` catches `OSError`):
    its window is one small write, with the backup beside the file; not worth code (AGENTS.md, Keep it simple).

## Low

- [x] **TST-1245 · A reader that raises anything but `Unread` ends the sampling with no line saying so** · `tests/test_all_tools/gpu_load.py:86-96`, `:118-122` · confirmed · found 2026-12-06 by a reviewer (Sonnet)
  - **Defect.** `Sampler._sample` catches only `Unread`. Any other exception from the reader ends the thread, with a
    traceback only on stderr. If no reading came before, `summary([], {}, began, ended)` returns `''`, so the pool
    prints an empty line. If some came, it prints those, with nothing saying the sampling stopped early. The approved
    step asked for a test of the printed lines "with no samples", and none exists.
  - **Scenario.** A reader raising, say, a `ValueError` at the run's first try: the run ends with a blank line where
    the GPU lines go (`.claude/rules/docs.md`, Outcome lines: "no case prints nothing"). The real `read_ioreg` turns
    every error it knows into `Unread`, so today it takes an unexpected error.
  - **Fix.** Count any exception from the reader in `failures` by its type and message, so every case prints its
    line; a test with a reader that raises another exception.
  - **Resolution: done**.
    - **Test:** `test_selftest_gpu_load.py::test_a_failed_try_is_counted_by_its_reason_and_the_sampling_goes_on[another
      error]`, a reader raising ValueError on its first try, failed with "a try after the failed one": the sampling had
      ended. `test_selftest_pool.py::test_the_pool_reads_the_gpu_through_its_reader_until_the_run_ends_and_no_load_fails_nothing[another
      error]` failed too: the pool printed no GPU line.
    - **Cause:** `Sampler._sample` caught only `Unread`, so any other error from the reader ended the daemon thread,
      which has no caller to raise to.
    - **Fix:** `_sample` catches `Exception`. `Unread` keeps its message, and any other error counts in `failures` as
      `the reader raised <Type>: <message>`, which the summary prints on its own line. The sampler tries once as it
      enters, and every try now ends as a reading or a counted failure, so the summary is never empty: "no samples" is
      every try failing, tested by `test_with_no_reading_the_summary_says_why_and_lists_no_category`.
    - **Also covered:** the other sampling threads, `window_server.FrontWatch` and `popups.PopupWatch`, have the same
      shape but call functions that turn each failure they know into a value, and feed checks that fail when their
      samples run short. Not changed.

- [x] **TST-1246 · No test pins that the sampler reads until the unit suite has ended** · `tests/unit/test_selftest_pool.py:528-617` · confirmed · found 2026-12-06 by a reviewer (Sonnet)
  - **Defect.** `gpu_load.py`'s docstring says the parent reads "until its workers and the unit suite have ended", as
    the step asked ("stops it after `unit_proc.wait()`"). The pool tests check only `['enter', 'exit']` on the fake
    sampler, so a `with` narrowed to `schedule(...)` alone passes every test.
  - **Scenario.** A later edit moves `unit_proc.wait()` out of the `with`: the readings taken while the unit suite
    finishes are lost and the docstring is false, with every test passing.
  - **Fix.** The unit fake's `wait` records its own event, and the test asserts `['enter', 'unit ended', 'exit']`.
  - **Resolution: done**.
    - **Test:** `test_selftest_pool.py::test_the_pool_prints_each_categorys_gpu_load_after_the_wall_time_and_counts_no_check`
      now asserts `['enter', 'unit ended', 'exit']`, the unit suite's fake `wait` recording its event. The code was
      right, so the test was seen failing on a mutation moving `unit_proc.wait()` out of the `with`:
      `['enter', 'exit', 'unit ended']`.
    - **Cause:** nothing pinned the docstring's "until its workers and the unit suite have ended".
    - **Fix:** the test; no code changed.
    - **Also covered:** the exit when the run raises is pinned by
      `test_the_pool_stops_reading_the_gpu_when_a_workers_start_raises`.

- [x] **TST-1247 · `spawn`'s docstring still calls it the pool's one way to start a process** · `tests/test_all_tools/workers.py:183-184`, `:46-47` · confirmed · found 2026-12-06 by a reviewer (Sonnet)
  - **Defect.** "The pool's one way to start a process (a worker, the unit suite)." The pool's parent now also starts
    `ioreg`, through `gpu_load.read_ioreg` and `subprocess.run`, which `spawn`'s refusal under pytest doesn't guard.
    What keeps the unit tests from starting it is `selftest_fakes.pool()` replacing `workers.gpu_reading`.
  - **Scenario.** A reader of `spawn` or of the docstring's "No unit test starts a real run" takes every process of
    the pool as refused under pytest; a pool test that skips `pool()` would run the real `ioreg`, harmless and
    read-only, with no refusal.
  - **Fix.** Narrow both sentences: `spawn` starts the workers and the unit suite; `ioreg` goes through
    `gpu_load.read_ioreg`, which the unit tests replace (`workers.gpu_reading`).
  - **Resolution: done**. Narrowing the claim is the fix; no new test.
    - **Cause:** `spawn`'s docstring and the bullet "No unit test starts a real run" predate the reading, which starts
      `ioreg` through `subprocess.run`.
    - **Fix:** `spawn`: "The pool's way to start a worker or the unit suite". The bullet adds that `ioreg` goes through
      neither, the pool's unit tests replacing the reader (`gpu_reading`).
    - **Also covered:** `test_under_pytest_a_real_process_start_is_refused`'s comment and assertion message said the
      same; both narrowed. Its assertion, one `subprocess.Popen(` in `workers.py`, still holds.

- [x] **TST-1248 · The docs say the reading tells each category's own load, where it reads the whole GPU** · `tests/test_all_tools/workers.py:40-43`, `README.md:270-271`, `tests/test_all_tools/gpu_load.py:10-11` · confirmed · found 2026-12-06 by a reviewer (Sonnet)
  - **Defect.** `workers.py`: "the reading tells which categories load it", with no `--workers 1`, where with several
    workers the printed lines themselves say the figures overlap. README and `gpu_load.py`: "With `--workers 1`, each
    category's figure is its own load". The reading is the whole GPU's (`gpu_load.py:6`), and with `--workers 1` the
    unit suite still runs beside each category unless `--no-unit`, and whatever else the Mac draws counts too.
  - **Scenario.** A reader sees "62 % average … lookup" from a `--workers 1` run and takes it for that category's
    Designer alone. It is the GPU's load while that category ran.
  - **Fix.** Narrow the three sentences: with `--workers 1` (and `--no-unit`), each category's figure is the GPU's load
    while it ran with no other category beside it; the workers.py sentence names `--workers 1`.
  - **Resolution: done**. Narrowing the claim is the fix; no new test.
    - **Cause:** the three docs called each category's figure "its own load", where a reading is the whole GPU's.
    - **Fix:** `workers.py`'s bullet, `gpu_load.py`'s docstring and README now say a reading is the whole GPU's load,
      whatever else the Mac draws included, and that with `--workers 1 --no-unit` each category's figure is the GPU's
      load while it ran with no other part of the run beside it.
    - **Also covered:** no other doc says "own load" or describes `--workers 1`'s figures.
  - Questioned by TST-1251 (2026-12-07)

- [x] **TST-1249 · `workers.py`'s docstring gives the two long categories' reading counts as their times** · `tests/test_all_tools/workers.py:9` · confirmed · found 2026-12-07 by a reviewer (Opus)
  - **Defect.** "editor_panels_and_fit (617 s) and facts (443 s) took nearly all of that time, one after the other".
    617 and 443 are the readings the GPU summary credited to them in the run of 2026-12-07 (the lead's brief gave them
    as seconds). The same run's worker lines say 639 s (from 0 s to 639 s) and 466 s (from 639 s to 1105 s).
  - **Scenario.** A reader who plans around a suite's length takes 617 s for `editor_panels_and_fit`'s worker, which
    took 639 s.
  - **Fix.** 639 s and 466 s, the workers' times with Designer's launch and quit. "Nearly all" still holds: 1105 of
    1128 s.
  - **Resolution: done**. Narrowing the claim is the fix; no new test.
    - **Cause:** the docstring gave the GPU summary's reading counts for the two categories as their workers' seconds.
    - **Fix:** `workers.py`'s docstring now gives 639 s and 466 s, the workers' times in run 1.
    - **Also covered:** README's categories table, whose "about 10 minutes" for `editor_panels_and_fit` came from 617,
      now says about 11 minutes (639 s). No other 617 or 443 is used as a time.
- [x] **TST-1250 · ROADMAP item 137's result says more than its readings show** · `ROADMAP.md:135` (item 137's Done note) · confirmed · found 2026-12-07 by a reviewer (Opus)
  - **Defect.** Five sentences against their sources (the lead's brief gave the figures and most of the wording):
    - "each reaches 100 % alone" (run 2, `--workers 1 --no-unit`: `facts`' peak 100 %) and "`facts` never reaches
      90 %" (the reading per check, a run of its own: peak 82 %) stand side by side, without saying they are two runs;
    - "the Designers beside them add almost nothing": in the usual run, `facts`' worker ran from 639 s to 1105 s,
      after every other worker had ended (the last at 407 s), so nothing ran beside it. Only `editor_panels_and_fit`'s
      47.7 % against 49.1 % supports the sentence;
    - "only `editor_panels_and_fit` and `facts` load the GPU": in run 2 other categories peaked at 88 % (`measure`),
      78 % (`lifecycle`) and 75 % (`render`), though they averaged 2.7 to 10.5 %;
    - "at 41 to 49 % in a 306 x 357 3D view": those are the floated view's readings. Docked at the same size, the
      self-test's layout, the Pathtracer read 37 to 41 %;
    - "Both full suites read a peak of 100 % and an average of 44.1 %" reads as both runs, where run 2 averaged
      22.7 %. The figures are the usual run's, the unit suite and the self-test together.
  - **Scenario.** A later reader of item 137 (the approved step 3: a part that doesn't go ahead is written in its
    result "with the reading that decided it") takes `facts` for a category that never fills the GPU, or reads that
    Designers side by side were shown harmless beside both categories.
  - **Fix.** Narrow each sentence to its source: name the two runs; the "beside them" sentence to
    `editor_panels_and_fit`, saying `facts` ran alone in the usual run too; "load the GPU for long", with the others'
    bursts; 37 to 49 %; "the usual run (both suites at once)". The decisions on parts 2 and 3 don't change.
  - **Resolution: done**. Narrowing each sentence is the fix; no new test.
    - **Cause:** the result blended three runs and two of the probe's layouts.
    - **Fix:** item 137's Done note names each run: the usual run (both suites at once), the run with `--workers 1
      --no-unit` (the two categories loaded the GPU for long, each peaking at 100 %; the others' bursts up to 88 %),
      and a third run per check (`facts` peaking at 82 %). The "beside" sentence is narrowed to
      `editor_panels_and_fit`, with `facts` running after every other worker had ended. The probe reads 37 to 49 %.
      The conclusion is narrowed to `editor_panels_and_fit`'s 100 % moments. The note's "Part 1" sentence, which the
      approach now says (TST-1251), is cut, so the row is about as long as before.
    - **Also covered:** none of the five old wordings is left outside REVIEW.md and PLAN.md. `workers.py`'s "During
      both full suites … 100 % busy (2026-12-06)" tells the incident of that day, when both suites ran, and holds.
- [x] **TST-1251 · ROADMAP item 137's plan keeps "in the summary" and "each category's own load"** · `ROADMAP.md:135` (item 137's approach, before its Done note) · confirmed · follows TST-1248, generation 2 · found 2026-12-07 by two reviewers (Opus, Opus)
  - **Defect.** Part (1) still reads "with its peak and average in the summary" and "A run with `--workers 1` then
    gives each category's own load". The lines print after the summary, which the 2026-12-06 review log noted, to be
    reworded when the item is checked. TST-1248 narrowed "own load" in the other docs; its Also covered said no other
    doc says it, and missed this row.
  - **Scenario.** A reader of the checked item runs `--workers 1` without `--no-unit` and takes each figure for the
    category's own load, where the unit suite ran beside it and a reading is the whole GPU's.
  - **Fix.** Narrow the two phrases: "after the summary", and with `--workers 1 --no-unit`, the GPU's load while each
    category ran alone. Generation 2: narrowing is the fix.
  - **Resolution: done**. Generation 2: narrowing is the fix; no new test.
    - **Cause:** the approach kept the plan's wording after the readings showed otherwise, and TST-1248's search
      missed this row.
    - **Fix:** part (1) now reads "with its peak and average after the summary. A run with `--workers 1 --no-unit`
      then gives the GPU's load while each category runs alone."
    - **Also covered:** "own load" and "in the summary" are left only in unrelated text (`scene3d.py`, `state3d.py`,
      `runner.md`'s failing lines).

- [x] **TST-1254 · The probe's text results are carried twice, in `structuredContent` too, and nothing says so** · `tests/claude_desktop/probe.py:128-131`, `:174-177`; `tests/unit/test_claude_desktop_probe.py:40-43` · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** In the venv's `mcp` SDK, a tool annotated `-> str` gets an output schema, and its result carries the
    text in `content` and again as `structuredContent` `{"result": text}` (`func_metadata.py:532-536`, `:211-226`).
    The real server's `-> str` tools are the same, so the probe is faithful, but neither its docstring nor the
    checklist says so, and the unit test reads only `content`.
  - **Scenario.** A 60,000-character text is cut in Chat: the lead reading 0b can't tell whether the cap counts the
    text or the result, which is about twice as long.
  - **Fix.** The unit test pins the shape; the docstring and the checklist say a text is carried twice, as the real
    server's are.
  - **Resolution: done**.
    - **Test:** the text test pins `structured_content == {'result': text}`; it passed before the fix, as the
      behaviour was right and the docs were missing. `test_the_probes_texts_have_the_output_schema_of_the_servers_texts`
      backs "as the server's are" against `get_guide`'s output schema, measured first in a scratch run.
    - **Fix:** one sentence in the probe's docstring and one in the checklist's step 3. No variant tool.

- [x] **TST-1255 · `calls_answered` counts calls received, not answered** · `tests/claude_desktop/probe.py:90-97`, `:125-127` · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** `_Call.__init__` raises the count as a call starts, so a wait still running, cancelled or cut already
    counts. The tool's docstring, the key and the log's "stopped, N calls answered" say answered.
  - **Scenario.** A cut 250 s wait in the first chat counts as answered when step 3 compares the second chat's count.
  - **Fix.** Name the count by what the code counts: calls received.
  - **Resolution: done**.
    - **Test:** the process test failed with `KeyError: 'calls_received'`, the stdio test on the line
      `stopped, 0 calls received`.
    - **Cause:** the count goes up as a call starts.
    - **Fix:** "received" in the key, the class, the log's lines, the docstrings and the checklist.

- [x] **TST-1256 · The probe's log times carry no time zone** · `tests/claude_desktop/probe.py:81-84` · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** `datetime.now().isoformat(...)` writes local time with no offset. Step 6 sets the probe's lines beside
    `mcp.log`'s, whose zone isn't known here.
  - **Scenario.** `mcp.log` stamps in UTC: a wait's end and Claude Desktop's cut look hours apart.
  - **Fix.** Write the offset (`datetime.now().astimezone()`).
  - **Resolution: done**.
    - **Test:** the assertions on `STARTED` and the log's first line carrying an offset failed.
    - **Fix:** both use `datetime.now().astimezone()`; the docstring and step 6 say the times carry their offset
      from UTC.

- [x] **TST-1257 · One image call can be named right by a guess, 1 time in 10** · `README.md:421`; `tests/claude_desktop/probe.py` (`probe_image`) · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** `probe_image` picks 1 of 10 named colours, and the checklist asks for one call.
  - **Scenario.** The model doesn't see the image but names the right colour: README records that images reach the model.
  - **Fix.** Ask for the image twice, or more colours, so a lucky guess is rare.
  - **Resolution: done**.
    - **Test:** none fits: the checklist only.
    - **Fix:** the image is asked for twice: two right answers by a guess, 1 time in 100.

- [x] **TST-1258 · Step 6 reads a missing `stopped` line as a killed process, while Claude Desktop still runs** · `README.md:444-447` · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** "a process with none was killed": step 6 comes before step 7's quit, so every live process, the shared
    one included, has no `stopped` line yet. A wait with a `start` and neither `end` nor `cancelled` is the same: still
    running, or killed. A process Claude Desktop ends at its quit may not get its line written either.
  - **Scenario.** The lead records the shared Chat process as killed.
  - **Fix.** Say what a missing line can mean, and check the live ones with `ps`. Read only the probe's lines of
    `mcp.log`, which also holds the user's other servers' traffic.
  - **Resolution: done**.
    - **Test:** none fits: the checklist only.
    - **Fix:** step 6 says a process with no `stopped` line is still running or was killed, which `ps -p <pid>`
      tells, and a wait with neither `end` nor `cancelled` is still running or ended with its process. The agent
      reads only `mcp.log`'s lines that name the probe.

- [x] **TST-1259 · Step 3's "one process or two" sentence leaves the comparison to the reader** · `README.md:413-416`, `:427-430` · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** "Note its `pid`: the first chat's means one process for every chat" never says a different pid means
    two. Step 4 doesn't say to compare Cowork's pid with Chat's, nor that Cowork listing no probe tools is a result.
    The list to note from `probe_process` leaves out `parent_pid` and `environment_names`, which item 136 asks for.
  - **Scenario.** The user notes a pid without comparing it, and step 4's result isn't read against Chat's.
  - **Fix.** Spell out each comparison and what each outcome means; add the two fields to what to note.
  - **Resolution: done**.
    - **Test:** none fits: the checklist only.
    - **Fix:** step 2 adds `parent_pid`, `environment_names`, `client` and `protocol_version` to what to note, and
      states the comparison once: the same `pid` is a shared process, another is one of its own. Cowork listing no
      probe tools is a result to note.

- [x] **TST-1260 · Claude Desktop's version is noted before step 1's restart** · `README.md:398` · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** The version is noted first, then step 1 quits and reopens Claude Desktop, which can apply an update.
    0c records the results with the version.
  - **Scenario.** The reopen installs an update: the results carry the version before it.
  - **Fix.** Note the version after step 1's reopen.
  - **Resolution: done**.
    - **Test:** none fits: the checklist only.
    - **Fix:** the version is noted after step 1's reopen.

- [x] **TST-1261 · The waits don't tell the user to leave them alone** · `README.md:422-423` · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** A `cancelled` line is the measurement of Claude Desktop's cut, but the user's Stop also writes one.
  - **Scenario.** The user stops the 250 s wait: the log reads as Claude Desktop's cancellation.
  - **Fix.** Say not to stop or send anything during a wait, and to note the time if they did.
  - **Resolution: done**.
    - **Test:** none fits: the checklist only.
    - **Fix:** the checklist says not to stop or send anything during a wait, as a stop writes a `cancelled` line
      too, and to note the time of any stop.

- [x] **TST-1262 · The clean-up names no scratch folder and leaves leftovers unsaid** · `README.md:432`, `:449-450` · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** Step 5's scratch folder has no place, yet step 7 deletes it. The Code tab's session leaves its folder
    in `~/.claude.json`; the chats, the Cowork task and the Always allow answers stay. README's Claude Code suite says
    so of its own leftover; this section is silent.
  - **Scenario.** The agent deletes a folder whose path nothing fixed.
  - **Fix.** Name where the scratch folder goes; say in one sentence what stays and that it does no harm.
  - **Resolution: done**.
    - **Test:** none fits: the checklist only.
    - **Fix:** the scratch folder is `~/claude-desktop-probe`, named at the section's top; step 7 says what stays and
      does no harm: the chats, the Cowork task, the Always allow answers and the Code tab's entry in `~/.claude.json`.

- [x] **TST-1263 · README's How it works row says the probe runs in your terminal** · `README.md:62` · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** The row's "Runs where" is "Your terminal", and the row now adds the probe, which Claude Desktop starts.
  - **Fix.** Name Claude Desktop in that cell for the probe.
  - **Resolution: done**.
    - **Test:** none fits: a table cell.
    - **Fix:** the cell reads "Your terminal (the probe server: Claude Desktop)".

- [x] **TST-1264 · The first chat holds every text, which may fill its context before the last** · `README.md:424-428` · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** Step 2 sends six texts, about 434,000 characters with the 16,000-character description, in one chat
    after the other measurements, each possibly carried twice (TST-1254).
  - **Scenario.** The chat fills: the 117,000-character texts come back cut or refused for the chat's size, and the
    lead reads that as the result's cap.
  - **Fix.** The texts in a chat of their own, each size in a new chat if needed, so no earlier result fills it.
  - **Resolution: done**.
    - **Test:** none fits: the checklist only.
    - **Fix:** each text size goes in a new chat of its own, the first one opening with probe_process.

- [x] **TST-1266 · The checklist's failure paths leave the config, its backup and the probe's entry unnamed** · `README.md` (Measuring Claude Desktop, steps 1 and 7) · confirmed · follows TST-1253, generation 2 · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** Step 7's reopen check has no failing branch, and the text says to delete the backup right after it.
    Step 1's "the measurement stops there" names neither a reopen nor step 7. Nothing says a measurement given up in
    steps 2 to 6 still ends with step 7.
  - **Scenario.** Step 7's check finds the entry back: the agent, following the text, deletes the backup anyway.
  - **Fix.** Each failing check keeps the backup and says what comes next; however the measurement ends, step 7 runs.
  - **Resolution: done**.
    - **Test:** `test_a_refusal_while_claude_desktop_runs_keeps_the_config_and_the_backup`,
      `test_remove_with_no_probe_entry_says_so_and_keeps_a_backup`.
    - **Fix:** any outcome but a removal says "The backup stays: …"; the checklist says step 7 runs however the
      measurement ends, and what to do on each failure.

- [x] **TST-1267 · "Closed" is taken on the user's word, while Claude Desktop may write its file as it quits** · `README.md` (Measuring Claude Desktop, steps 1 and 7) · confirmed · follows TST-1253, generation 2 · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** The agent edits right after the user's ⌘Q. A Claude Desktop still quitting can write its own copy over
    the edit, which step 7's checks then miss.
  - **Fix.** The agent checks that no Claude Desktop process runs before it writes.
  - **Resolution: done**.
    - **Test:** `test_a_write_is_refused_while_claude_desktop_runs`, and the installer's, uninstaller's and
      `entry.py`'s refusal tests, with the process check stubbed.
    - **Fix:** `running()` (`pgrep -x Claude` on macOS; on Windows, `Get-Process` by its path, unverified there) is
      checked before the read, and no write happens while Claude Desktop runs.
  - Questioned by INS-81 (2026-12-07)

- [x] **TST-1268 · `python3 -m json.tool` prints the whole config into the agent's context** · `README.md` (Measuring Claude Desktop, steps 1 and 7) · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** `json.tool <file>` prints the file, which can hold other servers' `env` values, keys included.
  - **Scenario.** The user's config holds an API key in another server's `env`: it lands in the agent's transcript, twice.
  - **Fix.** A check that prints nothing but its verdict.
  - **Resolution: done**.
    - **Test:** every case's test asserts that a `SECRET` in another entry's `env` is absent from the printed lines.
    - **Fix:** no `json.tool`; `entry.py` prints only its verdict, and the module's lines name no other entry.

- [x] **TST-1269 · Step 6 reads `mcp.log`'s probe lines with no cap** · `README.md` (Measuring Claude Desktop, step 6) · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** The probe's lines in `mcp.log` may hold whole results of up to 117,000 characters, carried twice, and
    the 16,000-character description.
  - **Fix.** Say to read them cut, after measuring their length.
  - **Resolution: done**.
    - **Test:** none fits: the checklist only.
    - **Fix:** step 6 says the probe's lines in `mcp.log` may hold whole results of over 100,000 characters, so the
      agent measures their length first and reads them cut.

- [x] **TST-1270 · Step 6 names no log for the Code tab's probe process** · `README.md` (Measuring Claude Desktop, steps 5 and 6) · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** The Code tab is Claude Code, which starts the probe from the scratch folder's `.mcp.json` and may keep
    its stderr elsewhere than `~/Library/Logs/Claude/`. Step 6 reads only that folder.
  - **Fix.** Say the Code tab's process may log elsewhere, and that its `pid` from `probe_process` is then the record;
    0b shows which.
  - **Resolution: done**.
    - **Test:** none fits: the checklist only.
    - **Fix:** step 6 says the Code tab's probe may log elsewhere, the Code tab being Claude Code; if no log line
      carries its `pid`, the `probe_process` result noted in step 5 is its record.

- [x] **TST-1271 · Two sentences of the waits say more than the probe does** · `README.md` (Measuring Claude Desktop, step 2's waits) · confirmed · follows TST-1252, generation 2 · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** "That wait sends progress every 10 s" holds only when the request carries a token; "A stop writes a
    `cancelled` line too, as Claude Desktop's cut does" assumes the cut cancels the call, which 0b measures.
  - **Fix.** Narrow both, as generation 2 allows.
  - **Resolution: done**, narrowed only (generation 2).
    - **Test:** none fits: two sentences.
    - **Fix:** "That wait sends progress every 10 s if Claude Desktop's request carries a progress token, which the
      log's `start` line says"; "A stop can write a `cancelled` line too, which would look like Claude Desktop cutting
      the call".

- [x] **TST-1272 · The log checks after a reopen name no moment after which they mean anything** · `README.md` (Measuring Claude Desktop, steps 1 and 7) · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** Claude Desktop starts its servers some time after it opens. A check made at once finds no `started:`
    line in step 1, and proves nothing in step 7.
  - **Fix.** Check once the probe's tools are listed in Chat (step 1); in step 7, the file's check is the one that
    counts.
  - **Resolution: done**.
    - **Test:** none fits: the checklist only.
    - **Fix:** step 1 checks the log once the probe's tools are listed in a chat; step 7 has no log check, the file's
      read-back being the one that counts.

- [x] **TST-1273 · The checklist doesn't say how the notes reach the agent, nor what to answer the text tools' prompts** · `README.md` (Measuring Claude Desktop, steps 2 to 6) · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** The user notes many values, and step 6 checks "the answers you noted", but nothing says to tell the
    agent, which can't see Claude Desktop's window. Step 3 names no answer for a permission prompt of the text tools.
  - **Fix.** One sentence at the top: tell the agent each note, or paste the result; Always allow for every prompt.
  - **Resolution: done**.
    - **Test:** none fits: the checklist only.
    - **Fix:** the section's top says to tell the agent each note, or paste Claude's answer, as it goes, and to answer
      every permission prompt with Always allow.

- [x] **TST-1274 · The probe's docstring says it measures how much of the instructions reaches the model** · `tests/claude_desktop/probe.py:6` · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** The instructions are about 190 characters with the code word near the start: the probe shows whether
    they reach the model, not how much of them.
  - **Fix.** Narrow the sentence.
  - **Resolution: done**.
    - **Test:** none fits: a docstring.
    - **Fix:** "how much of a long result and of a long tool description reaches the model, and whether the server's
      instructions do".

- [x] **TST-1275 · The MIDDLE marker overwrites a line's newline and the next line's offset** · `tests/claude_desktop/probe.py` (`_text`) · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** The marker is written at the text's half, column 93 of a line, so it overwrites that line's end and
    the next line's first characters. The docstring says each line starts with its offset.
  - **Scenario.** A cut falls just after the middle: the model quotes an offset that isn't one.
  - **Fix.** Place the marker so every line keeps its offset, or narrow the docstring.
  - **Resolution: done**.
    - **Test:** `test_probe_text_is_as_long_as_asked_with_its_markers_at_the_start_middle_and_end` checks each line's
      first 7 characters against its offset, and refuses lengths of 200 and 350. It failed on line 0, whose offset
      the START marker overwrote; the old 40,000-character text had 399 lines, line 200 beginning `0020100`.
    - **Cause:** the markers were spliced into a stream of characters, over offsets and newlines.
    - **Fix:** `_text` builds whole 100-character lines (`_line`, `LINE = 100`): START after line 0's offset, MIDDLE
      after the middle line's, END over the last line's last 10 characters. `chars` is a multiple of 100, at least
      300; the checklist's sizes fit.
    - **Also covered:** the START marker, which had the same overwrite.
  - Questioned by TST-1279 (2026-12-07)

- [x] **INS-77 · The refusal's advice doesn't fit a failed process listing, nor a rerun whose default is no** · `claude_desktop_config.py:111-125`, `:188-190`; `install.py` (`give_claude_desktop`) · confirmed · found 2026-12-07 by two reviewers (Sonnet, Sonnet)
  - **Defect.** When `pgrep` or PowerShell fails, the line still says to quit Claude Desktop and run again, which can't
    help. After a refusal of a new entry, "run the installer again" without a terminal takes the default no.
  - **Fix.** The can't-tell case says the listing failed and the file can be edited by hand; the installer's refusal
    names `--claude-desktop yes`.
  - **Resolution: done**.
    - **Test:** the refusal tables of the module, the installer and the uninstaller failed.
    - **Fix:** `refusal_advice(why, again)`, shared by the module and the uninstaller's kept item: when the processes
      couldn't be listed, "with Claude Desktop quit, the file can be edited by hand"; the installer's line says to run
      it with `--claude-desktop yes` again. README updated.

- [x] **INS-78 · `GOT` maps to a `tuple[str, str]` whose two strings mean different things** · `install.py:807-815` · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** The word for the last line's "(answer: …)" and the step to do then, read by `got[0]` and `got[1]`
    (`.claude/rules/python.md`, the most specific type).
  - **Fix.** A `NamedTuple`, as `Registration` is.
  - **Resolution: done**.
    - **Test:** none fits: a type; lint and types pass.
    - **Fix:** `Got(word, then)`, a `NamedTuple`.

- [x] **INS-79 · The 'unchanged' last line says "quit and reopen Claude Desktop if it is open"** · `install.py:814` · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** Every other line says to quit Claude Desktop completely; on macOS, closing its window doesn't quit it.
  - **Fix.** The same words as the others.
  - **Resolution: done**.
    - **Test:** the 'ours, the same' row of `test_claude_desktop_yes_gives_it_the_server` failed.
    - **Fix:** "quit Claude Desktop completely and reopen it, if it is open".

- [x] **INS-80 · The `Case` comment and `add`'s docstring say 'added' is an entry put in a new file** · `claude_desktop_config.py:48`, `:193-197` · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** `add` returns 'added' for an entry put in an existing file too, the common case.
  - **Fix.** "ours put in, a new file included".
  - **Resolution: done**.
    - **Test:** none fits: a comment and a docstring.
    - **Fix:** both say "a new file included".

- [x] **INS-81 · `_keeps_the_rest`'s checks beyond the other servers have no test, and `add`'s order comment none** · `claude_desktop_config.py:253-270`, `:199`; `tests/unit/test_claude_desktop_config.py:210-226` · confirmed · follows TST-1265 and TST-1267, generation 3 · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** The check test loses a server only: dropping the comparison of the other top-level keys, the check that
    our entry is there (or gone after a remove), or the not-an-object guard passes every test. Nothing fixes that
    `running()` comes before the read, which the comment at `:199` gives as its reason.
  - **Fix, within generation 3:** the existing check test takes the other cases as parameters, no new test, as the
    check guards the user's config (DECISIONS.md, Low-value findings: anything that can touch the user's work is still
    raised); the order comment narrowed to what the code does.
  - **Resolution: done**, within generation 3: the existing test's parameters, no new test.
    - **Test:** `test_a_new_text_that_fails_its_check_is_never_written` takes 6 cases; each new one passed at once, the
      code being right, and failed with the check it guards removed (restored after).
    - **Fix:** the order comment narrowed to "listed before the file is read".
  - Note (2026-12-07): the 'mcpServers no object' row doesn't bite on its clause: removed, the add still fails its
    check, our entry missing. Only a removal of the only entry would; the resolution's "each" says too much there.

- [x] **INS-82 · A comment names `tasklist`, which the code doesn't use** · `claude_desktop_config.py:34-36`; `tests/unit/test_claude_desktop_config.py:354` · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** Both say Claude Code's `claude.exe` matches "`tasklist`'s filter"; the code runs `Get-Process -Name
    claude`, also case-insensitive, so the reason holds but a reader looks for `tasklist`.
  - **Fix.** Name `Get-Process`.
  - **Resolution: done**.
    - **Test:** none fits: comments.
    - **Fix:** both name `Get-Process`.

- [x] **TST-1276 · No installer test can see `--claude-desktop` stop the question** · `tests/unit/test_install.py:1121-1128` · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** `test_both_flags_ask_nothing` has no Claude Desktop folder, so the question is skipped flag or not;
    every test on a terminal with the flag lacks the folder too. Nothing covers the flag on a terminal with the folder,
    nor `--scope` alone there, where only Claude Desktop's question comes.
  - **Fix.** Give the test the folder, with its config written or untouched as the flag says; a case with `--scope`
    alone whose prompts are Claude Desktop's only.
  - **Resolution: done**.
    - **Test:** `test_each_flag_answers_its_own_question`, with the folder and 4 cases, replaces
      `test_both_flags_ask_nothing`; it passed at once and failed with the flag made the question's default only.

- [x] **TST-1277 · No test shows the uninstaller's Claude Desktop restart line is its own** · `tests/unit/test_uninstall.py` · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** Every test removing Claude Desktop's entry also removes Claude Code's registration, so a prefix put in
    Claude Code's restart tuple passes.
  - **Fix.** One test with only Claude Desktop's entry left: its line, and neither Claude Code's nor Designer's.
  - **Resolution: done**.
    - **Test:** a "Claude Desktop's entry" row in `test_the_restart_line_follows_what_the_run_removed`, failing with
      the prefix put in Claude Code's tuple.

- [x] **TST-1278 · README's "After updating this folder" leaves Claude Desktop out** · `README.md:174-179` · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** It says to rerun the installer, restart Designer and reconnect Claude Code; a running Claude Desktop
    keeps the old server process.
  - **Fix.** Name Claude Desktop: quit it completely and reopen it.
  - **Resolution: done**.
    - **Test:** none fits: README.
    - **Fix:** "After updating this folder" says to quit Claude Desktop completely and reopen it.
  - Questioned by TST-1280 (2026-12-07)

- [x] **TST-1279 · The MIDDLE marker's test allows it a line early or late** · `tests/unit/test_claude_desktop_probe.py:127` · confirmed · follows TST-1275, generation 2 · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** `abs(text.index(middle) - 20_000) <= 100`: with whole lines the marker's place is exact, 20,008.
  - **Fix.** Assert the exact index.
  - **Resolution: done**, generation 2.
    - **Test:** `text.index(middle) == 20_008`, failing with the marker a line off.

- [x] **INS-83 · A cut write into a file that wasn't there is removed, said as "put back as it was", and that branch has no test** · `claude_desktop_config.py:314-322` (`_failed`), `:18-19` · confirmed · follows INS-76, generation 4 · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** With no file before, `_failed` removes the cut file, then `_holds(path, None)` holds, and the line says
    "put back as it was". Deleting the `data is None` branch passes every test. `then` is keyed on the backup, not on
    whether a file was there, so a failed put-back of a file without a backup would say "It was not there before". A
    code defect, so raised at generation 4. The module's docstring says "puts the bytes read back" for both.
  - **Fix.** Say the file it had made was removed; key `then` on `data is None`; tests with no file before, the put-back
    working and failing; the docstring as the code does it.
  - **Resolution: done**.
    - **Test:** `test_a_write_cut_midway_into_a_new_file_removes_it_or_says_it_couldnt`, the cut file removed or not,
      failed: it said "put back as it was", then "couldn't be put back" without the file it had made.
    - **Cause:** `_failed` said the same for no file before as for a file put back, and chose its advice by the backup.
    - **Fix:** "so the file it had made was removed", or "and the file it had made couldn't be removed: … It was not
      there before: delete it"; the advice follows whether a file was there. The docstring and README say a new file is
      removed.

- [x] **INS-84 · The answer-no line says "its config holds no entry" when there is no config file** · `install.py:683-686` · confirmed · follows INS-75, generation 2 · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** 'no file' joins 'ours' and 'none' in "(answer: no): its config holds no entry of this server"; `find`'s
    own line says there is no config file.
  - **Fix.** 'no file' prints `found.said`; its test row changes with it.
  - **Resolution: done**.
    - **Test:** the 'no file' rows of `test_claude_desktop_no_leaves_its_config_as_it_is` and
      `test_the_claude_desktop_default_is_yes_only_with_this_servers_entry_there` failed.
    - **Fix:** for the answer no, only 'ours' and 'none' keep the installer's own wording; 'no file' prints `find`'s
      line.

- [x] **TST-1280 · README's Troubleshooting row for a version mismatch names only `/mcp`** · `README.md:702` · confirmed · follows TST-1278, generation 2 · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** After a `git pull`, a running Claude Desktop keeps the old server: this row is its symptom, but it says
    to reconnect `/mcp`, which Claude Desktop lacks, unlike "After updating this folder".
  - **Fix.** Add: Claude Desktop, quit it completely and reopen it.
  - **Resolution: done**. The row adds "In Claude Desktop, quit it completely and reopen it."

- [x] **TST-1281 · README's entry for a hand edit is a fragment, with Windows paths unescaped** · `README.md:246-254` · confirmed · follows INS-74, generation 2 · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** The refusal sends people to edit the file by hand. README shows the entry without its `"mcpServers"`
    object, and a Windows path pasted as written has `\T`, `\s` as JSON escapes, which breaks the file.
  - **Fix.** One sentence: inside `"mcpServers": { … }`, added if the file has none; backslashes doubled on Windows.
  - **Resolution: done**. The entry goes inside `"mcpServers": { … }`, added if the file has none; on Windows each
    backslash is doubled.

- [x] **TST-1282 · README says the installer asks to quit a running Claude Desktop, also when nothing needs writing** · `README.md:256-259` · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** With our entry already the same, `add` returns 'unchanged' before it looks at the processes: nothing is
    written and nothing asked, the common rerun after a `git pull`.
  - **Fix.** "To write, Claude Desktop must be closed"; an entry already the same is left, with no ask.
  - **Resolution: done**. "To write the file, the installer needs Claude Desktop closed"; an entry already the same
    gets no write and no question.

- [x] **TST-1283 · README doesn't say how to replace another entry named `substance-designer`, this server from an old folder included** · `README.md:264` · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** The installer shows what it runs and leaves it; the uninstaller can't remove it. Claude Code's bullets
    say how to replace theirs.
  - **Fix.** One sentence: it may be this server from another folder; with Claude Desktop quit, edit or delete it, then
    run the installer again.
  - **Resolution: done**. Another entry may be this server from another folder: quit Claude Desktop, edit or delete it,
    then run the installer again.

- [x] **TST-1284 · README's diagram and How it works say only Claude Code starts the server** · `README.md:40`, `:55` · confirmed · found 2026-12-07 by a reviewer (Sonnet)
  - **Defect.** README now registers the server in Claude Desktop, which starts it too.
  - **Fix.** "started by Claude Code or Claude Desktop".
  - **Resolution: done**. The diagram and How it works say "started by Claude Code or Claude Desktop".

- [x] **TST-1285 · README's first line and Requirements still say "or any MCP client"** · `README.md:3`, `:126` · confirmed · found 2026-12-07 by a reviewer (Opus)
  - **Defect.** The new paragraph says Claude Desktop's Chat and Cowork aren't supported, while line 3 says "Claude Code
    (or any MCP client)" and Requirements "Claude Code (`claude` command), or any MCP client".
  - **Scenario.** A Chat user reads the first line and Requirements, installs, and only then finds Chat unsupported.
  - **Fix.** Name Claude Code, in a terminal or in Claude Desktop's Code tab, in both places.
  - **Resolution: done**. Line 3: "Lets Claude Code, in a terminal or in Claude Desktop's Code tab, drive …";
    Requirements: "Claude Code (`claude` command), in a terminal or in Claude Desktop's Code tab".

- [x] **TST-1286 · The Code tab's claim cites the user's general impression as if it were an observation of this server** · `README.md:183-185`; `ROADMAP.md:136` · confirmed · found 2026-12-07 by a reviewer (Opus)
  - **Defect.** ROADMAP gives "the user's observation, 2026-12-07" as a source that the Code tab gets this server; the
    user's words were "it looks like cloud code in cloude desktop app behaves like claude code in CLI". The check with
    Designer was skipped on the user's word, so only Claude Code's docs show that the registration reaches the Code tab.
  - **Fix.** Narrow: README says what the docs show, the registration reaching both; ROADMAP quotes the user's
    impression as what it is.
  - **Resolution: done**, narrowed. README: "Claude Code's docs say that MCP servers registered for Claude Code in a
    terminal work in the Code tab too, so the installer's registration reaches both"; ROADMAP quotes the user's
    impression as such.

- [x] **TST-1287 · ROADMAP item 136 reads "Done" under its title, though it was dropped** · `ROADMAP.md:136` · confirmed · found 2026-12-07 by a reviewer (Opus)
  - **Defect.** ROADMAP's checked items not built say so in their title, items 48 ("won't do: the user's decision") and
    12 ("not built: the user's decision"); item 136's says nothing and its result opens "Done (2026-12-07), dropped".
  - **Fix.** "(dropped: the user's decision, 2026-12-07)" in the title; the result opens "Dropped".
  - **Resolution: done**. The title ends "(dropped: the user's decision, 2026-12-07)", and the result opens "Dropped".
