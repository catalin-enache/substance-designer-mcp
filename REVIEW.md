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

**Last used:** PLG-45, SRV-288, HLP-350, INS-51, TST-1089, AGT-138.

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
| Medium | 0 | 3 |
| Low-medium | 0 | 4 |
| Low | 0 | 85 |
| **Total** | **0** | **92** |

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
| 2026-11-28, step 1 (item 83, part one) | Opus (developer) | 1 | 1 [1 Low] | 0 | 393,459 | 29 min |
| 2026-11-28, first Sonnet round (step 1) | Sonnet | 2 | 4 [4 Low] | 3 [3 Low] | 387,630 | 9 min |
| 2026-11-28, the fixes of step 1's first Sonnet round | Opus (developer) | 1 | 0 | 0 | 50,526 | 12 min |
| 2026-11-28, step 2 (item 83, part two) | Opus (developer) | 1 | 0 | 0 | 573,174 | 70 min |
| 2026-11-28, first Sonnet round (step 2, with step 1's fixes) | Sonnet | 3 | 9 [9 Low] | 9 [9 Low] | 550,118 | 10 min |
| 2026-11-28, first Sonnet round (step 2, with step 1's fixes) | settling | 1 | 0 | 0 | 130,323 | 10 min |
| 2026-11-28, the fixes of step 2's first Sonnet round | Opus (developer) | 1 | 0 | 0 | 53,375 | 11 min |
| 2026-11-28, second Sonnet round (step 2's fixes) | Sonnet | 1 | 2 [2 Low] | 2 [2 Low] | 153,834 | 6 min |
| 2026-11-28, the fixes of step 2's second Sonnet round | Opus (developer) | 1 | 0 | 0 | 3,574 | 1 min |
| 2026-11-28, step 3's measurement (item 79), stopped on the nested menu | Opus (developer) | 1 | 1 [1 Medium] | 1 [1 Medium] | 355,442 | 17 min |
| 2026-11-28, step 3 (item 79) and HLP-332 | Opus (developer) | 1 | 0 | 0 | 325,466 | 61 min |
| 2026-11-28, first Sonnet round (step 3) | Sonnet | 3 | 11 [11 Low] | 11 [11 Low] | 687,814 | 12 min |
| 2026-11-28, first Sonnet round (step 3) | settling | 1 | 0 | 0 | 126,361 | 3 min |
| 2026-11-28, the fixes of step 3's first Sonnet round (across a restart) | Opus (developer) | 1 | 0 | 0 | 89,612 | 11 min |
| 2026-11-28, second Sonnet round (step 3's fixes) | Sonnet | 2 | 6 [6 Low] | 6 [6 Low] | 377,114 | 8 min |
| 2026-11-28, the fixes of step 3's second Sonnet round | Opus (developer) | 1 | 0 | 0 | 29,540 | 6 min |
| 2026-11-28, first Opus round (the whole branch) | Opus | 3 | 6 [6 Low] | 6 [6 Low] | 842,676 | 17 min |
| 2026-11-28, first Opus round (the whole branch) | settling | 1 | 0 | 0 | 235,327 | 11 min |
| 2026-11-28, the fixes of the first Opus round | Opus (developer) | 1 | 0 | 0 | 27,716 | 10 min |
| 2026-11-28, step 4 (the 2D panel's wait, the user's "do it now") and HLP-338 | Opus (developer) | 1 | 1 [1 Low-medium] | 1 [1 Low-medium] | 594,620 | 81 min |
| 2026-11-28, first Sonnet round (step 4, the Opus round's fixes) | Sonnet | 3 | 5 [1 Low-medium, 4 Low] | 5 [1 Low-medium, 4 Low] | 535,275 | 11 min |
| 2026-11-28, the fixes of step 4's first Sonnet round, and the 'window' and 'graph' shots | Opus (developer) | 1 | 0 | 0 | 116,922 | 37 min |
| 2026-11-28, second Sonnet round (step 4's fixes, the 'window' and 'graph' shots) | Sonnet | 2 | 5 [5 Low] | 5 [5 Low] | 376,450 | 11 min |
| 2026-11-28, the fixes of step 4's second Sonnet round, TST-1062 measured | Opus (developer) | 1 | 1 [1 Low] | 0 | 42,291 | 11 min |
| 2026-11-29, step 6 (the covered-window checks, TST-1063) | Opus (developer) | 1 | 0 | 0 | 310,097 | 32 min |
| 2026-11-29, step 5 (the shots' fixed-time waits) | Opus (developer) | 1 | 0 | 0 | 504,516 | 59 min |
| 2026-11-29, step 5's limits, by the user's choices | Opus (developer) | 1 | 0 | 0 | 11,558 | 3 min |
| 2026-11-29, a Sonnet round of steps 5 and 6 | Sonnet | 2 | 8 [1 Medium, 1 Low-medium, 6 Low] | 7 [1 Medium, 6 Low] | 370,822 | 11 min |
| 2026-11-29, a Sonnet round of steps 5 and 6 | settling | 1 | 0 | 0 | 155,006 | 12 min |
| 2026-11-29, the round's fixes that need no Designer | Opus (developer) | 1 | 0 | 0 | 40,944 | 4 min |
| 2026-11-29, the round's fixes that need Designer (HLP-343, TST-1066, TST-1068) | Opus (developer) | 1 | 0 | 0 | 92,120 | 40 min |
| 2026-11-29, a Sonnet round of steps 5 and 6's fixes | Sonnet | 2 | 9 [9 Low] | 9 [9 Low] | 355,440 | 10 min |
| 2026-11-29, a Sonnet round of steps 5 and 6's fixes | settling | 1 | 0 | 0 | 120,544 | 12 min |
| 2026-11-29, the fixes of the Sonnet round of steps 5 and 6's fixes | Opus (developer) | 1 | 0 | 0 | 233,816 | 14 min |
| 2026-11-29, a Sonnet round of the second round's fixes | Sonnet | 1 | 2 [2 Low] | 2 [2 Low] | 185,335 | 9 min |
| 2026-11-29, the fixes of the Sonnet round of the second round's fixes | Opus (developer) | 1 | 0 | 0 | 23,683 | 5 min |
| 2026-11-29, second Opus round (the whole branch) | Opus | 3 | 8 [8 Low] | 8 [8 Low] | 968,641 | 18 min |
| 2026-11-29, second Opus round (the whole branch) | settling | 1 | 0 | 0 | 114,449 | 5 min |
| 2026-11-29, the fixes of the second Opus round | Opus (developer) | 1 | 0 | 0 | 269,928 | 42 min |
| 2026-11-29, an Opus round of the second Opus round's fixes | Opus | 1 | 2 [2 Low] | 2 [2 Low] | 234,866 | 15 min |
| 2026-11-29, an Opus round of the second Opus round's fixes | settling | 1 | 0 | 0 | 162,971 | 18 min |
| 2026-11-29, the fixes of the Opus round of the second Opus round's fixes | Opus (developer) | 1 | 0 | 0 | 29,868 | 10 min |
| 2026-11-29, third Opus round (the whole branch) | Opus | 3 | 5 [1 Medium, 1 Low-medium, 3 Low] | 5 [1 Medium, 1 Low-medium, 3 Low] | 919,587 | 16 min |
| 2026-11-29, third Opus round (the whole branch) | settling | 1 | 0 | 0 | 162,090 | 43 min |
| 2026-11-29, the fixes of the third Opus round | Opus (developer) | 1 | 0 | 0 | 124,106 | 27 min |
| 2026-11-29, an Opus round of the third Opus round's fixes | Opus | 1 | 1 [1 Low] | 1 [1 Low] | 182,907 | 13 min |
| 2026-11-29, HLP-349: open_graph's wait taken out | Opus (developer) | 1 | 0 | 0 | 44,035 | 10 min |
| 2026-11-29, fourth Opus round (the whole branch) | Opus | 3 | 5 [5 Low] | 5 [5 Low] | 952,196 | 16 min |
| 2026-11-29, the fixes of the fourth Opus round | Opus (developer) | 1 | 0 | 0 | 34,943 | 8 min |
| **Total** | | 68 | 92 [3 Medium, 4 Low-medium, 85 Low] | 88 [3 Medium, 3 Low-medium, 82 Low] | 13,663,107 | 917 min |

## Review log

### 2026-11-29: the final check at c091e12

- **Scope:** both full suites again (a runner), after four Opus rounds of the whole branch and their fixes: the live
  self-test passed 1706 checks, 0 failed, 1 skipped (the hidden-Designer unhide fact, when the active app shows no
  window Designer's could go behind), 24 categories, 38 tools, in 1081 s, with no crash dump, no forced quit and
  Designer's preferences put back; the unit suite passed 4252. No failure, so nothing rerun and nothing added to
  ROADMAP.md's "Tests that failed at random".

### 2026-11-29: the whole branch against main, fourth Opus round

- **Scope:** `git diff main...HEAD -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'` at fab9eb7 (39 files, +3625
  -286).
- **How:** three Opus reviewers, without PyCharm's tools: the production code, the unit tests, and the live checks and
  the docs. No tests run, no probe. Settled as wrong by reading: a 3D shot right after `open_graph` on screen
  rendering before the view's restart. Its new evidence, opens returning still rendering (4 of 4, TST-1062's 10 of
  10), was measured with Designer hidden, where `rested()` ends at once and `_bring`'s `shown()` waits for the
  restart; on screen the shot found Designer idle 46 of 46 (the second Opus round's fixes' log). The docstrings'
  wording is HLP-350.
- **Not verified:** none.
- **Resolutions assessed:** all hold but HLP-345 (questioned by HLP-350), HLP-349 (by TST-1087) and TST-1082 (by
  TST-1088). TST-1032's resolution names a test HLP-345's fix removed; its case lives on in `rested()`'s off-screen
  rows (bookkeeping only).
- **Findings:** 5 Low: HLP-350, TST-1086 to TST-1089. Only a few Low: the reviews have converged once the developer
  fixes them.
- **Not raised:** `rested()` with no count taking up to 4 s, as `shown()` did before the branch (logged earlier);
  `test_shot3d.py`'s `Frames.closed`, unused since before the branch; `facts/checks.py`'s `flat_channels` and
  `listed_menus` without unit tests (the fact compares exact counts); README.md's and `workers.py`'s "about 6
  minutes" for `editor_panels_and_fit`, dated 2026-11-26 (597 s in the first final check).

### 2026-11-29: the third Opus round's fixes, an Opus round

- **Scope:** `git diff 9d32eef ada5d28 -- . ':(exclude)PLAN.md'` (11 files, +346 -67).
- **How:** one Opus reviewer, without PyCharm's tools. No tests run, no probe.
- **Not verified:** none.
- **Resolutions assessed:** TST-1082, TST-1083, TST-1084 and TST-1085 hold; HLP-348 questioned by HLP-349.
- **Findings:** HLP-349 (Low). The lead took it to the user, as it changed the premise of the user's choice; the user
  chose "Record it only (Recommended)": the wait is taken out.
- **Dropped with the wait:** `_Engine.rendered` reading the label only at LayoutRequests, which Qt merges, so a short
  render stage could go unseen, and the live check resting on it; `RENDERING`'s English texts; a unit case's name.

### 2026-11-29: the whole branch against main, third Opus round

- **Scope:** `git diff main...HEAD -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'` at 23dd9bf (39 files, +3578
  -284), the user's "Whole-branch Opus round (Recommended)".
- **How:** three Opus reviewers: the production code, the unit tests, and the live checks and the docs. No tests run.
  A runner's three probes (`probe_o3/`, read by the lead; port 9991): A measured TST-1082, B measured HLP-348, and C
  settled as wrong `_Frames.rested()` taking the count from before an edit under the GPU Pathtracer: the restart came
  0.75 to 0.8 s before the label emptied (6 of 6), the shot's count was 50 to 59 at `rested`, and each shot was 0.26 to
  0.67 grey levels from the render after the edit, 8.7 to 30 from the one before.
- **Not verified:** none new.
- **Resolutions assessed:** all hold but HLP-345 (questioned by TST-1082), TST-1081 (by TST-1083) and TST-1078 (by
  TST-1084).
- **Findings:** TST-1082 (Medium), HLP-348 (Low-medium), TST-1083, TST-1084, TST-1085 (Low). Above Low: the
  developer fixes them, then an Opus round on the fixes.
- **The user's choice (2026-11-29):** HLP-348's fix, "open_graph waits 2 s too (Recommended)".
- **Unspecified:** since HLP-346, a 2D or graph panel closed or hidden during the engine's wait makes the shot refuse
  ("panel '2d' is not visible") after waiting up to 32 s. No doc says what should happen; the refusal seems right.
- **Not raised:** `views.py`'s NOTES comment on the "3D render: " lines (misleads no one); `USERS_PLANE_TOP`'s set-up
  waits on a view already framed, outside the diff and time only.

### 2026-11-29: the second Opus round's fixes, an Opus round

- **Scope:** `git diff 9ee6803 b027a2e -- . ':(exclude)PLAN.md'` (15 files, +328 -82).
- **How:** one Opus reviewer, resumed once after the lead's session restarted. No tests run. A runner's probe
  (`probe_open_3d/probe.py`, read by the lead; port 9991, Designer's window transparent in front) settled as wrong a
  3D shot right after `open_graph` reading the view at rest before its restart for the new graph: `open_graph` returns
  once its run has ended, so the shot found the engine idle in 46 of 46 (8 graphs never computed, 10 re-opened, 20
  re-opened under load at a load average of 7.4 to 13.8, and 8 with the open inside the shot's own job), and never
  reached `rested()`. The view restarted 1 to 40 ms after the label emptied, and the shot began 0.14 s after it or
  later. No shot showed the material from before (9 to 40 grey levels from the graph before, 0.2 or less from the new
  one's rest).
- **Seen, not raised:** those shots, with Designer's window already on screen and the engine idle, render the view at
  its count of 4 or 5 of 8, 0.02 to 0.45 grey levels from a render at rest: a plain shot's behaviour before this
  branch, no material from before.
- **Not verified:** the developer's new problem in the fixes' run under load: one run of the two-edit check rendered
  at two sizes (a verdict of "nan"), the 3D viewport 59 px narrower between its first render and its edits. The 3D
  View's Scene Browser was found open in the 3D panel afterwards; no code of the project opens it. 8 reruns under the
  same load passed. It didn't come again on demand. What would check it: an event filter logging what shows the Scene
  Browser, through a long run under load.
- **Resolutions assessed:** HLP-346, HLP-347, SRV-288 and TST-1076 to TST-1079 hold; HLP-345 holds for the cases
  measured, questioned by TST-1080 and TST-1081.
- **Findings:** 2 Low: TST-1080, TST-1081. Only a few Low.
- **Not raised:** `_AT_REST`'s comment for the new check's rest, and "though the materials still name them" in the
  facts check's docstring (generation 3, DECISIONS.md, Low-value findings); `rested()` with no count taking NO_RESTART
  and SETTLE_LIMIT, as `shown()` already does.

### 2026-11-29: the whole branch against main, second Opus round

- **Scope:** `git diff main...HEAD -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'` at a946519 (38 files, +3348
  -262), after steps 4 to 6 had Sonnet rounds only (the user: "Run it now (Recommended)").
- **How:** three Opus reviewers: the production code, the unit tests, and the live checks and the docs; every
  resolution in scope rechecked. No tests run. A runner's probe (`probe_fast_panel/probe.py`, read by the lead; port
  9991, Designer hidden, no extra load) settled as wrong a '2d', 'graph' or 'window' shot right after an edit of a graph
  that computes fast grabbing the panel from before the edit: 0 of 30 first shots differed from a shot 3 s later, the 9
  that began with Designer idle included, each edit changing the image.
- **Not verified:** none.
- **Resolutions assessed:** all hold but TST-1055 (questioned by HLP-347) and TST-1057 (by TST-1079).
- **Findings:** 8 Low: HLP-345 (two reviewers), HLP-346, HLP-347, SRV-288, TST-1076 to TST-1079. More than a few: the
  developer fixes them, then an Opus round on the fixes.
- **Not worth a fix:** `_settle` timing itself on the wall clock (outside the diff; a clock step during 2 s); the
  graphs the alias and refusal facts leave in the self-test package, and VIEW3D_SLOW left on the 3D view, which no
  later check reads; a user's own channel and the usage's both showing the output after the put-back (HLP-288's known
  limit); `views.py`'s "at most 30 s" running over by an event's length, and "(an edit's run)" in two docstrings
  (generation 3 and 4 docs follow-ups that change nothing anyone does); `test_engine.py`'s comment mixing the probe's
  10 s with the shot's 30 s (generation 3).

### 2026-11-29: the final check at 6860463

- **Scope:** both full suites (a runner, the user's word of 2026-11-28): the live self-test passed 1706 of 1706, 24
  categories, 38 tools, in 1079 s, with no crash dump, no forced quit and Designer's preferences put back; the unit
  suite passed 4242. No failure, so nothing rerun and nothing added to ROADMAP.md's "Tests that failed at random".

### 2026-11-29: the second round's fixes, a Sonnet round

- **Scope:** `git diff a020e89 6fe612b -- . ':(exclude)PLAN.md'` (9 files, +225 -31).
- **How:** one Sonnet reviewer, the diff being small. No tests run and no probe: the runner's probe data
  (`probe_gap_gpu/results.txt`) settled the figures, read by the lead.
- **Not verified:** none.
- **Resolutions assessed:** the last round's 9 hold, with the lead's notes under TST-1068 and HLP-343. AGT-137 is
  questioned by AGT-138, and TST-1071 by TST-1075.
- **Findings:** 2 Low: AGT-138, TST-1075. Only a few Low, so the reviews of steps 5 and 6 are done once they are
  fixed. The longest chains growing: HLP-343 → AGT-137 → AGT-138 and TST-1065 → TST-1071 → TST-1075, generation 3.
- **Not worth a fix:**
  - the same docstring's "3 s" (SETTLE_LIMIT) and "30 s" (IMPORT_LIMIT), which no test ties to their constants: a
    generation-3 fix adds no check, and SRV-287 was about the new sentence;
  - a gap over 1 s with Designer's main thread free, not seen in 10 pairs under load: the main thread was held through
    all 3 long gaps.
- **Correction:** the last round's "up to 1 s more per gap", for a drain not cut short when the label turns busy, is
  loose. The probe's drains ran 3.4 to 4.0 s, but the main thread was held, so cutting them short wouldn't return
  sooner. Still not worth a fix.

### 2026-11-29: steps 5 and 6's fixes, a Sonnet round

- **Scope:** `git diff 3a069b8 a020e89 -- . ':(exclude)PLAN.md'` (14 files, +348 -74).
- **How:** two Sonnet reviewers: the helpers' and the server's code and the unit tests, and the live checks and the
  docs. No tests run. A runner's probe (`probe_gap_gpu/probe.py`, read by the lead) settled the one suspicion reading
  couldn't: whether a gap between two passes outlasts the 1 s cap with the GPU Pathtracer on screen (AGT-137).
  Dropped: whether the GPU check's renderer round trip disturbs the checks after it. The developer's category pass
  under load passed them, but for two kinds of failure seen before this round. One is the qt-minimized 3D shot, in
  ROADMAP.md's "Tests that failed at random" since 2026-11-23, the same failure. The other is the click facts, a
  Chrome window at the probe point. Not worth a fix: a drain not cut short when the label turns busy mid-drain, up to
  1 s more per gap under the GPU Pathtracer.
- **Not verified:** none.
- **Resolutions assessed:** HLP-343 (questioned by HLP-344, AGT-137, TST-1069, TST-1072, TST-1073), HLP-342 (by
  SRV-287), TST-1068 (by TST-1070), TST-1065 (by TST-1071), TST-1067 (by TST-1074). Found fine: TST-1066, AGT-136,
  TST-1064; the GPU check failing on the old code by the spy's verdict, its clean-up on failure.
- **Findings:** 9 Low: HLP-344, AGT-137, TST-1069, SRV-287, TST-1070 to TST-1074. Merged: AGT-137, TST-1073 (two
  reviewers). The longest chain growing: TST-1063 → TST-1068 → TST-1070, generation 3. More than a few: a Sonnet round
  reviews their fixes.
- **Unspecified:** what the GPU check does on a Designer whose Renderer menu lacks the GPU Pathtracer. TST-1072's fix
  makes it fail, saying so.
  The user's answer (2026-11-29): "Fail, saying so (Recommended)".

### 2026-11-29: steps 5 and 6, a Sonnet round

- **Scope:** `git diff 4e1db4c 3a069b8 -- . ':(exclude)PLAN.md'` (15 files, +323 -105).
- **How:** two Sonnet reviewers: the code and the unit tests, and the live checks and the docs. No tests run. A
  runner's probe (port 9991, `probe_drain/probe.py`, read by the lead) settled the one suspicion reading couldn't: on
  screen with the Rasterizer, `_drained` returned within the accumulation (0.02 to 0.73 s, 10 of 10 single edits; the
  gap read busy, 5 of 5); with the GPU Pathtracer it reached its limit (HLP-343). Dropped as not worth a fix: `_drained` not abortable
  until its loop returns, and `blocking.connect` before the `try` (both only for a main thread that never blocks;
  nothing left behind); the GAPS snippet re-implementing `idle`'s loop (the fact tests the premise, the two-edit 3D
  check the tool).
- **Not verified:** none.
- **Resolutions assessed:** TST-1063 (questioned by TST-1066 and TST-1068); HLP-339's and HLP-340's records say "AGAIN
  stays", which step 5 replaced (notes under them).
- **Findings:** HLP-343 (Medium); TST-1068 (Low-medium); HLP-342, AGT-136, TST-1064 to TST-1067 (Low). Merged:
  HLP-342 (two reviewers). More than a few: a Sonnet round reviews their fixes.
- **The user's choice (2026-11-29):** HLP-343's cap on the drain, "1 s, listed (Recommended)".

### 2026-11-28 and 2026-11-29: the final check at 4e1db4c, and step 6

- **Scope:** both full suites (a runner): the unit suite passed (4238); the live self-test failed 10 of 1704, all
  covered-window checks of `editor_panels_and_fit`, the same 10 in its rerun alone and 11 on a cleared screen.
- **How:** a runner ran the AppKit notifications fact and "3d with Designer's window covered: put on screen without
  taking focus" from a worktree of main (b6ae377): both failed with the same text, so not the branch. Step 6's
  developer found the cause (TST-1063).
- **Findings:** TST-1063 (Low), measured, fixed; step 6's diff is reviewed with step 5's.

### 2026-11-28: step 4's fixes and the 'window' and 'graph' shots, second Sonnet round

- **Scope:** `git diff eb095f8 3d6ac9b -- . ':(exclude)PLAN.md'` (15 files, +388 -408).
- **How:** two Sonnet reviewers: the code and the unit tests, and the live checks and the docs; every resolution in
  scope rechecked. No tests run. One suspicion reading couldn't settle went to the developer to measure first (TST-1062). Dropped: the Explorer and Library panels unmeasured (a gap, not a known
  defect; the user's decision named 'window' and 'graph'); a shot beginning inside the 2D view's late change (HLP-338's
  known limit); the 2D fact's claim 2 without its own `done != before` (vacuous only if claim 1 fails too); no live
  check of an idle 'window' or 'graph' shot (the path `panel in COMPUTING` is shared with the 2D idle check, and the
  unit tests cover each panel); one `slow_in_editor` block around the window and graph shots (`/simplify` kept each
  check self-contained). Noted: HLP-340's "No other timed wait is left in the shots" holds for the panel shots;
  `frames3d.NO_RESTART`, older, isn't in waits.md's list.
- **Not verified:** none.
- **Resolutions assessed:** HLP-339 and HLP-340 (questioned by AGT-135), TST-1057 (by TST-1060, TST-1062 and
  AGT-135); HLP-341
  and TST-1056 hold.
- **Findings:** TST-1058 to TST-1062, AGT-135 (Low). Merged: AGT-135 (two reviewers). TST-1062 measured by the
  developer's probe (`probe2d_12.py`, read by the lead). A few Low ones, fixed by the developer: step 4's reviews are
  done. Longest chain still growing: HLP-338 → HLP-339 → AGT-135, generation 3.
- **For the user:** the 2D view's change wait (CHANGE_2D) was dropped by HLP-340's Fix, where the user's answer kept
  "the 1 s waits" and named the 2D view's change for 'window': told to the user, who may want it back.
- **Checked and found fine:** `_computed_shown` and COMPUTING (the three panels that wait, the others reading
  nothing, the hidden panel refused first, a never-ending run within the bridge's limit, an abort); nothing of the 2D
  watch left, `_graph_view` as before step 4; the `'Shot: '` line and `NOTES`; each new unit test failing without its
  code; the two new live checks failing without the wait, their oracle later than the shot, the window's status bar
  cropped, `slow_in_editor`'s cleanup, the colour chain; HLP-341's lines; the docs of the three panels' wait against
  the code.

### 2026-11-28: step 4 (the 2D panel's wait), HLP-338's fix and the Opus round's fixes, first Sonnet round

- **Scope:** `git diff 5dd4b8e 6e46283 -- . ':(exclude)PLAN.md'` (18 files, +796 -103).
- **How:** three Sonnet reviewers: the production code, the unit tests, and the live checks and the docs. No tests
  run, no probe yet: the user chose to measure first (below). Dropped: TST-1055's sentence sitting under "What the
  checks re-measure" though no check pins the names kept (DECISIONS.md, "Low-value findings about the tests and docs",
  a generation-2 note on the docs); the real-clock rounding in `test_engine.py`'s first test (a stall of 50 ms in
  microseconds of Python); `test_engine.py`'s docstring naming the 3D shot only (true, incomplete); a shot whose job
  begins inside the 4 to 37 ms gap (HLP-338's known limit). Noted: the gap fact and the two-edit check need a snippet
  inside a 4 to 37 ms window, measured in scratch runs and 9 of 9 probes; the full run shows them under load.
- **Not verified:** none.
- **Resolutions assessed:** HLP-338 (questioned by HLP-339), HLP-337 (by HLP-341); TST-1051 to TST-1055 hold.
- **Findings:** HLP-339 (Low-medium); HLP-340, HLP-341, TST-1056, TST-1057 (Low). Merged: HLP-340 (three reviewers).
  Fixed by the developer, with step 4's second part (the 'window' and 'graph' shots: both stale right after an edit,
  10 of 10, final after the engine's wait, 9 of 9; they wait now). A Sonnet round reviews them.
- **The user's choices (2026-11-28):** on the timed waits AGAIN and CHANGE_2D, "Measure, then decide (Recommended)":
  the developer measures whether the progress bar tells a gap from a real end (at least 10 of each, under load); if it
  does, AGAIN goes and the wait ends on that signal, and the 2D wait is rechecked the same way; if nothing tells them
  apart, the 1 s waits stay and are listed in waits.md as the user's exceptions. On the 'window' and 'graph' shots,
  unmeasured and taking no wait: "Do it now (Recommended)" (PLAN.md, step 4).
- **Checked and found fine:** `_Engine.idle`'s paths (a real end, a gap, a run that never ends, the limit reached
  mid-gap, an abort), `left()` clamped; `_2d_computed`'s spy removed on every path, no view taking `idle` alone, other
  panels no wait; the limits moved to `engine.py`, the 2D net within the bridge's; `NOTES`' `'2D view: '`; `PARTS`'
  order; `_dock_view` moved unchanged; each new unit test failing without its code (the gap cases, each wait taking
  what's left, the 2D modes, the abort, other panels); the five new live checks failing without their change, the
  two-edit check robust to the colour it starts from; HLP-337's COMPUTED copies; TST-1051 to TST-1054.

### 2026-11-28: step 4's measurement, the developer's new problem

- **Scope:** no diff; the developer's probes (port 9961) during step 4.
- **How:** the lead read the probe of HLP-338 (`probe2d_8.py`: the progress label's texts timed on its LayoutRequest
  events, after one edit at rest and after two back to back) and its log.
- **Findings:** HLP-338 (Low-medium), measured, fixed in step 4 by the lead's decision (PLAN.md).

### 2026-11-28: the whole branch against main, first Opus round

- **Scope:** `git diff main...HEAD -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'` at a4db0e8 (30 files, +2401 -245).
- **How:** three Opus reviewers: the production code, the unit tests, and the live checks and the docs; every
  resolution in scope rechecked. No tests run. A runner's probes (port 9951; the lead read their code):
  - settled as wrong: a view showing an earlier graph's channels while its Save names none, so `graph=` skips the
    clearing load: after a load with no relink, the Save still named METAL_GRAPH's textures, the folder deleted, the
    names dangling; the clearing load ran, and `graph=STATE_GRAPH` rendered 0.000 from it over a clean base;
  - settled as wrong: Designer reusing the channel menu or its submenus, which keep Qt's opacity 0 and the
    click-through flag: every menu of a later View Outputs on ONE_GRAPH had a new C++ pointer, opacity 1 and no flag,
    after a flat, an OBJ and a nested shot;
  - settled as wrong: the put-back after a shot that frames a mesh file losing the user's textures: on the project's
    OBJ and a one-material OBJ, `view='Top'` and `tiling=2` (refused on the two-material OBJ) left the same names and
    files;
  - settled as wrong: the clearing load on a mesh of several materials: after METAL_GRAPH on both of the OBJ's
    materials, `graph=STATE_GRAPH` left each with exactly baseColor, roughness and specularRoughness;
  - measured (HLP-337): `open_graph` of a graph never computed set the engine busy ("Rendering outputs..." for 3.56 s
    on VIEW3D_SLOW's graph); a shot's put-back relink did not.
  Dropped: the no-usage refusal naming EVERY_MODEL, not the model's own list (the lead's recorded choice, by the
  user's "before anything changes where possible"); `engine.py:10-11` listing more than the engine fact re-measures
  (DECISIONS.md, "Low-value findings about the tests and docs": a generation-3 follow-up of HLP-331 that changes
  nothing anyone does); the Designer fake's Save naming textures with `linked=False` (no test passes wrongly, a
  ripple through six tests); HELD's reasons printed after the render; the clearing load re-importing a mesh file
  (time only).
- **Not verified:** none.
- **Resolutions assessed:** all in scope hold; TST-1045 holds, a narrower key type available (TST-1054).
- **Findings:** HLP-337, TST-1051 to TST-1055 (Low), fixed by the developer. A few Low ones in an Opus round of the
  whole branch: the reviews have converged.
- **Unspecified:** no scan checks the self-test's Designer snippets for timed waits (true before the branch; the new
  ones wait on callbacks); the three step-2 live checks and the no-channel refusal case run off macOS, though what they
  rely on was measured on macOS only. For the user, at convergence.
- **Checked and found fine:** the engine's wait before every render, its spy and `frames.close()` on every path, the
  30/60 s nets against the bridge's 60/120 s and the server's `given`; REDRAWN and STALE (`since` after `before`,
  `drew` read before the put-back, retakes only when not drawn); the clearing load (in the set-up's own load or a step
  of its own, said before its wait, making the put-back run); the channel menu, flat and nested, PANORAMA excluded,
  every faded menu given back, NO_CHANNEL first, the guard on an unrecognised menu; the relink of a one-output graph;
  every tool line's arity and its pass-through; each unit test of the branch failing without its guard, the fakes as
  measured, no older test weakened, the timed-wait scan covering `engine.py`; each live check failing on main's code,
  cleaning up, skipping in a user's Designer; ROADMAP items 79 and 83 checked with Done records, row 60 holding only
  the branch's measurement; README, GUIDE and DECISIONS.md's extended entry.

### 2026-11-28: step 3's fixes, second Sonnet round

- **Scope:** `git diff fed7a4f 6599d5c -- . ':(exclude)PLAN.md'` (REVIEW.md, README.md, ROADMAP.md, 9 files of code and
  tests).
- **How:** two Sonnet reviewers: the code and the unit tests, and the live checks and the docs; every resolution
  rechecked. No tests run, no probe needed. Dropped as not worth a fix: the new fact's snippet saving with no
  `compute()` first (it passed; a flake fails visibly); its watcher with no guard timer and no handler if `fade` raises
  (two failures at once, in an agent's Designer); the preference "at its default" neither read nor set (KISS);
  `channel_menus.py`'s list of what the checks re-measure leaving out the new fact; "nan grey levels apart" naming no
  render; "(measured once)" placed where it can read as covering the channel counts, which a check re-measures (an
  under-claim).
- **Not verified:** none.
- **Resolutions assessed:** HLP-334 (questioned by HLP-335 and TST-1049), TST-1042 (by TST-1047), TST-1043 (by
  TST-1050), TST-1044 (by TST-1048), TST-1046 (by HLP-336); HLP-333, TST-1038 to TST-1041 and TST-1045 hold. TST-1042's
  resolution names `_answer_channel`'s docstring, which points to the module docstring instead (a note under it).
- **Findings:** HLP-335, HLP-336, TST-1047 to TST-1050 (Low), fixed by the developer. Step 3's reviews are done. Longest chain still growing: HLP-332 → TST-1046 → HLP-336, generation 3.
- **Checked and found fine:** `Channels(submenu=True)` and every call site; the exclusion of PANORAMA pinned by two
  flat tests; the opacity recorded at each key event in the shared fake (a fade after the pick fails it), for the three
  channel menus and the material menu; the unsettled row consumed by the clearing load's wait; `apart`'s NaN failing
  every caller's comparison (each `<` or `>`), the Samba check's own guard kept; the OBJ case requiring both
  materials; `looks`' type; the new fact's cleanup (`kept`, `finally`, the look given back, skipped in a user's
  Designer); the narrowed docs of TST-1042, TST-1043 and TST-1046; REVIEW.md's counts.

### 2026-11-28: step 3 (item 79) and HLP-332's fix, first Sonnet round

- **Scope:** `git diff 8390e5a fed7a4f -- . ':(exclude)PLAN.md'` (18 files, +1266 -137).
- **How:** three Sonnet reviewers: the production code, the unit tests, and the live checks and the docs. No tests
  run. Settled as wrong by a runner's probe (port 9941, `_menu_once` with a pick that prints and closes each menu after
  the Explorer's): Designer answering a graph of two outputs with a channel menu, which the code would answer as the
  materials menu. For two outputs with no usage, baseColor and none, baseColor twice, and baseColor and roughness, the
  Rounded Cube opened no menu (Designer's mapping by usage) and the OBJ the flat menu of its two materials, no
  panorama, 8 runs of 8; a one-output graph, the control, opened the channel menu, flat and nested. Dropped as not
  worth a fix: on a mesh whose materials have different shader
  models, the line naming the last material's channel and NO_CHANNEL saying "the mesh's material" (mixed models on one
  mesh, unmeasured and rare); `_channel_usages`' upper-case branch, the priority between two usages that both have a
  channel and Return opening no submenu untested (KISS); a user's own channel pick put back in the usage's (HLP-288's
  known limit); a `)` in the textures' folder's path (as `_materials_linked` before); the parsed menus typed `object`
  (allowed for JSON before it is checked, `.claude/rules/python.md`). Noted: the `facts` category grows by four checks
  (about 1.5 to 2.5 minutes, unmeasured), and their 0.5-level comparisons have run only alone: the final check shows
  both.
- **Not verified:** none.
- **Resolutions assessed:** HLP-332 holds for its code and its unit tests; its "Also covered" line says more than the
  live check shows (a note under it; questioned by TST-1046).
- **Findings:** HLP-333, HLP-334, TST-1038 to TST-1046 (Low). More than a few Low ones: a Sonnet round reviews their
  fixes. Fixed by the developer across a restart of the computer (its scratch runs run again after it; the
  changed live checks passed, 22 of 22).
- **Checked and found fine:** the flat and nested answers (PANORAMA kept out of `self.channels` and of `listed`; the
  submenu taken at once from the active popup, never matched by `is`; `done`, `more` and the material loop ending);
  every faded menu, the submenu included, held before it changes and given back in `finally` and `except`; the
  several-outputs path unchanged; the no-usage refusal before anything changes, the no-channel one at the graph step
  after the clearing load, said as set; the relink of a one-output editor graph; `_channel_entry` blind to case,
  spaces and `&`; the clearing load's timing, its regex, its line said before its wait, the put-back; the unit fakes
  of one menu name, flat and nested, two wrappers of one submenu; the three tests that pinned the refusal replaced
  keeping the zero-output case; the refusal check's one-output case replaced by the no-usage case (run in a user's
  Designer too) and a no-channel case (skipped there); no live check opening TEST_GRAPH meeting the new menu; each new
  live check failing without its change, cleaning up in `kept` and `finally`; DECISIONS.md's entry extended as the user
  said; the "47 channels" text gone.

### 2026-11-28: step 3's measurement, the developer's new problem

- **Scope:** no diff; the developer's probes (port 9931) before step 3's code.
- **How:** the lead read the probe of HLP-332 (`probe4.py`: STATE_GRAPH alone, then after a graph with a metallic
  output, then alone again, each from the kept base) and its report (the parameters each Save linked).
- **Findings:** HLP-332 (Medium), measured.

### 2026-11-28: step 2's fixes, second Sonnet round

- **Scope:** `git diff 4595114 5d8ff01 -- . ':(exclude)PLAN.md'` (REVIEW.md, ROADMAP.md, 7 files of code and tests).
- **How:** one Sonnet reviewer, every resolution rechecked. No tests run, no probe needed. Settled as wrong: `engine.py`
  attributing the load to the ten hidden runs kept off screen, unsupported: the developer's table gives the 3 hidden
  runs brought on screen as run plain and the 10 kept off screen as run under load. Dropped as not worth a fix:
  TST-1033's set-up case not asserting the set-up's events (a note under it).
- **Not verified:** none.
- **Resolutions assessed:** HLP-328 (questioned by HLP-331); HLP-329, TST-1031 to TST-1037 hold.
- **Findings:** HLP-330, HLP-331 (Low), fixed by the developer. Step 2's reviews are done. Longest chain
  still growing: HLP-328 → HLP-331, generation 2.
- **Checked and found fine:** STILL_COMPUTING, its test's copy and the tool's docstring agreeing, and "the next shot
  waits for it again" true (an `_Engine` per shot, no state kept); the parametrized net test failing on `% ENGINE_LIMIT`
  and on a limit mis-passed, its settle guard, `ENGINE_WAITS` shared without weakening the other test; the renamed
  tests and the cited tests of the real `_on_screen`; the 43/10/53 split; item 83's "Not targeted" and "Not seen drawn"
  against TST-388 and `drew`; item 60's graph named; the description under 4,096 characters; REVIEW.md's counts.

### 2026-11-28: step 2 (item 83, part two) and step 1's fixes, first Sonnet round

- **Scope:** `git diff 82fe893 4595114 -- . ':(exclude)PLAN.md'` (18 files, +869 -77).
- **How:** three Sonnet reviewers: the production code, the unit tests, and the live checks and the docs. No tests
  run. Settled as wrong by a runner's probe (port 9911, VIEW3D_SLOW's graph, the label read every 100 ms through the
  bridge): a run interrupted leaving the progress label busy, so every later shot would wait its net. The label read ''
  by itself within about 10 s of the interruption and stayed so, 3 runs of 3 each: a second colour edit mid-run (a new
  pass, emptied at its end), `open_graph` of another graph mid-run, the outputs deleted mid-run; a bitmap of a missing
  resource read as a plain run (whether it failed to compute wasn't checked). Settled as wrong: `_Engine` keeping no reference to the status bar, its widget's
  parent (GUIDE.md: wrappers go stale), so that `busy()` would raise: the step's live checks ran the real `_Engine`
  through `screenshot_designer('3d')` after its `__init__` returned, the edit check said COMPUTED and the idle check
  read `[False]`. Dropped as not worth a fix: no test of `_Engine.idle`'s `finally` under an abort (a filter left would
  go with its spy); the boundaries of `engine_runs.restarts`' guard (a real END is never negative); no live check of
  the wait with Designer's window on screen at the shot's start (two bridge calls held on screen; the engine fact
  measures the on-screen restart and the unit tests the branch); a set-up after a 60 s net passing the bridge's 120 s
  (only with a mesh import also at its limit); a busy run that doesn't restart the view, such as one in another graph,
  adding NO_RESTART (1 s); an edit and a shot in one `execute_designer_code` job (the engine ran twice, 26 ms idle
  between: the developer, 2 of 2); `set_function`, `undo_edits` and edits by code unmeasured (the same job's end).
  Noted: the edit check needs the label busy at the shot's job start, measured 73 of 73 and under load; the final check
  shows it in the full run.
- **Not verified:** none.
- **Resolutions assessed:** HLP-326, TST-1029 and TST-1030 hold; HLP-327 holds but for item 83's row (TST-1037).
- **Findings:** HLP-328, HLP-329, TST-1031 to TST-1037 (Low). Merged: HLP-328 (two reviewers). More than a few Low
  ones: a Sonnet round reviews their fixes. Longest chain still growing: HLP-327 → TST-1037, generation 2.
- **Fixes:** the nine done by the developer, the tests seen failing then passing; `engine.py` also records the
  runner's probe of an interrupted run. A Sonnet round reviews them.
- **Unspecified:** the progress label unmeasured on Windows (`engine.py` says macOS; with no widget found the shot
  waits for nothing, as before): for the user, at convergence.
- **Checked and found fine:** the wait before every render the shot compares (before `_on_screen`, after a refused
  set-up and a missing panel); the wait on callbacks with `_until`'s tick, its spy removed in a `finally`,
  `frames.close()` covering it; the busy, idle, never-done, on-screen, off-screen, set-up and plain paths; a shot
  starting after the view's restart (NO_RESTART, then the count back); the limits within the bridge's (30 s + 4 s of
  60, 60 s + 4 s of 120) and the server's `given` agreeing with the helper's; `_Engine` with no bar or widget (idle);
  `_children_of_class` equal to `_viewport`'s old code; each new unit test failing without its guard (the fakes traced
  against the real objects, `no_wait` moved unchanged); the source scans covering `engine.py`; the live checks failing
  without the change (the edit check against an oracle shot at rest, the idle check by a spy of `_Engine`), their
  cleanup in `finally`, the edit check not resting on the fact's state; the preparation's cost (six calls); the
  description under 4,096 characters; the "about 20 s" case named not targeted.

### 2026-11-28: step 1 (item 83, part one), first Sonnet round

- **Scope:** `git diff 433354a d59f9ba -- . ':(exclude)PLAN.md'` (7 files, +304 -77).
- **How:** two Sonnet reviewers: the code and the unit tests, and the live checks and the docs. No tests run, no probe
  needed. Dropped as not worth a fix: `drew` read after the render, so True in rare states where the render may have
  come before the view drew the change (the set-up's last wait ending unsettled at SETTLE_LIMIT; no restart within
  NO_RESTART, then one during the render; Designer's window off screen mid-shot, UNDRAWN said beside REDRAWN). Settled
  as wrong: `checks.py:1639` and `:2058` matching both STALE and REDRAWN by `'3D render: identical'`: both checks
  require neither line, so the wider match is the stricter one. Left to step 2: the retakes also gave a late engine
  update after a graph edit about a second (item 83's first problem); on screen, a shot whose set-up the view drew no
  longer retakes, and step 2's wait for a busy engine takes that case.
- **Not verified:** none.
- **Resolutions assessed:** none (no finding before this round).
- **Findings:** HLP-326, HLP-327, TST-1029, TST-1030 (Low). Merged: HLP-326 (the developer's open point and both
  reviewers). A few Low ones: step 1's reviews are done once they are fixed.
- **Fixes:** HLP-326, HLP-327, TST-1029 and TST-1030 done by the developer, each test seen failing then passing; the
  changed live checks passed in a scratch run (8 checks, exit 0). Step 1's reviews are done: its fixes are reviewed in
  step 2's first round.
- **Checked and found fine:** `drew` False for a restart before the mark, a count at 8 with no restart, off screen, no
  count shown, a count held below 8 and antialiasing off; every path of `shoot_3d` through the comparison (no set-up,
  `changed` False, drawn and differing, drawn and identical, not drawn), its errors and aborts, `drew` read before the
  put-back; each new unit test failing without its guard (the differing-render test guards a REDRAWN said without an
  identical render); the live checks failing on the old code, their fact measured by a spy of their own, the snippet's
  cleanup in a `finally`; the old tiling check's coverage kept in the folded check (the tool's pass-through of a
  `3D render: ` line unit-tested, `tests/unit/test_view3d.py`); `views.py`'s description under the 4,096 limit.

---

## High

## Medium-high

## Medium

- [x] **HLP-332 · `graph=` and the relink keep the channels an earlier graph fed that the new graph doesn't** · `mcp_server/designer_helpers/scene3d.py` (the graph step) · measured · found 2026-11-28 by the developer (Opus)
  - **Defect.** Designer's "View Outputs In 3D View" feeds only the channels the graph's outputs map to; every other
    channel of the material keeps the texture an earlier graph gave it. The developer's probe (port 9931, each run from
    the kept base): STATE_GRAPH (baseColor, roughness) alone linked `baseColor`, `roughness` and `specularRoughness`;
    after a graph with a white metallic output, it linked those and `metalness` and `metallic` too, still on the
    earlier graph's `default_metallic.png`, and its render differed by 3.06 grey levels from STATE_GRAPH's alone (two
    runs alone: 0.00). After a 70-output graph, a two-output graph and a one-output pick over it, all 80 parameters
    still named the first graph's textures. The likely cause of the "faint pattern" of 2026-11-12.
  - **Scenario.** An agent shows a full PBR graph with `graph=`, then a graph of base colour and roughness: the second
    render is metallic, with the first's normal and height. With a one-output graph (step 3), every other channel is
    the earlier graph's.
  - **Fix.** Measure first how a load can clear the used materials' channel textures before the graph step (the
    parameters naming `user_view3d_settings_resources/` files left out, or set back as a clean material holds them),
    and that the put-back still gives the user's view back; then clear them in the set-up's load, for every material
    the graph goes on. If no simple way holds, stop and report: the fallback is that the shot says the other channels
    may be an earlier graph's.
  - **Resolution: done** (2026-11-28).
    - **Test:** `check_graph_clears_the_channels_an_earlier_graph_fed_and_puts_them_back` (`tests/test_all_tools/facts/checks.py`):
      with `_state_unlinked` alone in place, its designer fact passed (a load without the texture-naming parameters
      renders the base's, 0.00) and its tool check failed, METAL's `metalness` and `metallic` still there at the
      render; on the code, passed. Unit tests of `_state_unlinked` (`tests/unit/test_state3d.py`) and of the clearing
      load (`tests/unit/test_view3d_helpers.py`) failed first.
    - **Cause:** "View Outputs In 3D View" feeds only the channels a graph's outputs map to.
    - **Fix:** `graph=` loads the state with the parameters naming the textures' folder dropped (`state3d._state_unlinked`)
      before its outputs go on, in the set-up's own first load when it loads anyway, else as a step of its own, said
      ("the channels of the graph shown before cleared"); the put-back gives the user's view back (measured 0.00).
    - **Also covered:** the relink and the put-back keep the user's view as it was, its earlier channels included, as
      the user saw them (the lead's decision; PLAN.md).
  - Note (2026-11-28): the live check's view and editor show the same graph (METAL_GRAPH), so the relink re-feeds
    every channel itself; that the put-back keeps an earlier graph's channels the editor's graph doesn't feed isn't
    shown live. The "Also covered" line holds for the case checked only.
  - Questioned by TST-1046 (2026-11-28)

- [x] **HLP-343 · Under a renderer that keeps drawing, the engine wait runs to its limit and says Designer was still computing** · `mcp_server/designer_helpers/waits.py` (`_drained`) · measured · found 2026-11-29 by a reviewer (Sonnet) and the runner (Sonnet)
  - **Defect.** `_Engine.idle` drains Designer's events to the dispatcher's `aboutToBlock` after the label empties.
    With the GPU Pathtracer and Designer's window on screen, the 3D view keeps accumulating, so the main thread never
    blocks. The runner's probe (port 9991, `probe_drain/probe.py`; VIEW3D_SLOW, single colour edits, a 10 s limit):
    `_drained` reached its limit in 3 of 5, with 35 to 255 paints during it; `idle(10.0)` returned False with the
    label empty in 4 of 5. With the Rasterizer on screen it returned within the accumulation (10 of 10); hidden,
    within 1 ms (3 of 3). The `aboutToBlock` figures were measured with Designer hidden.
  - **Scenario.** A user with the GPU Pathtracer and Designer visible edits, then takes a 3D or panel shot: the shot
    waits its whole 30 s (60 s with a set-up), then says Designer was still computing.
  - **Fix.** By the user's choice ("1 s, listed"): the drain is capped at 1 s; past it, the label decides: busy is a
    gap, waited on; empty is the run's end. The Rasterizer's path stays on the callback. The cap listed in waits.md as
    the user's exception, with the measure (gaps 4 to 57 ms under load). Unit tests of the cap's paths, and a live
    check or designer fact with the GPU Pathtracer on screen, seen failing then passing.
  - **Resolution: done** (2026-11-29), by the user's choice ("1 s, listed").
    - **Test:** unit tests (`tests/unit/test_engine.py`): the wait test's drains are limited to the cap, 1 s, for a
      run's end and for a gap, with `DRAIN_CAP == 1.0` pinned; the limits test gives `[30.0, 1.0, 1.5, 0.7]`, the cap
      and what is left of the net. The 7 new or changed cases failed on the old code, then passed. Live check
      `check_a_2d_shot_right_after_an_edit_ends_its_wait_with_the_run_while_the_gpu_pathtracer_draws`
      (`tests/test_all_tools/editor_panels_and_fit/checks.py`): the GPU Pathtracer set (`engine_runs.set_renderer`),
      Designer's window transparent in front, an edit of VIEW3D_SLOW, then a 2D shot; a spy
      (`engine_runs.drained_shot`) records each drain's limit. It checks that the shot says it waited, that every
      drain is limited to at most 1 s, and that the renderer is back to the Rasterizer. On the old code it failed
      (drains `[[26.783, True]]`); with the fix it passed (`[[1.0, False]]`), and again under load after the cleanup.
      Without the spy it passed on the old code: the accumulation ended within the shot's 30 s.
    - **Fix:** `engine.py`: `DRAIN_CAP = 1.0`; `_Engine.idle` drains Designer's events for at most the cap, then reads
      the label: busy is the next pass, waited for; empty is the run's end. The Rasterizer's path still ends on
      `aboutToBlock`. `_drained` returns nothing again, as nothing reads its outcome. `.claude/rules/waits.md` lists
      DRAIN_CAP among the user's exceptions, with its measures; the LATE_CHANGES entry says the gap's wait ends within
      it.
    - **Also:** with the GPU Pathtracer, a '2d', 'graph' or 'window' shot waits the cap and then LATE_CHANGES, about
      3 s after the run's end, against 2 s and milliseconds with the Rasterizer. The lead kept the two waits apart:
      counting the drain into LATE_CHANGES would change what the user's 2 s means, for 1 s under one renderer.
  - Note (2026-11-29, TST-1073): "the main thread never blocks" held in 3 of 5 edits, the drains that reached the 10 s
    limit. Of "the 7 new or changed cases", the cleanup dropped a 2×2 test. The 4 left in `test_engine.py`, the wait
    test's 3 and the limits test, fail on the old code by reading; `test_frames3d.py`'s changed test can't.
  - Questioned by HLP-344 (2026-11-29)
  - Questioned by AGT-137 (2026-11-29)
  - Questioned by TST-1069 (2026-11-29)
  - Questioned by TST-1072 (2026-11-29)
  - Questioned by TST-1073 (2026-11-29)

- [x] **TST-1082 · HLP-345's live check brings the agent's Designer opaque in front of the user's windows** · `tests/test_all_tools/editor_panels_and_fit/checks.py:1667-1694` · measured · follows HLP-345, generation 2 · found 2026-11-29 by a reviewer (Opus)
  - **Defect.** The check puts Designer's window 'transparent in front' (`window_states.put`), then runs a full
    `shoot_3d` (`engine_runs.computed_shot`). The shot's `_Screen.opaque_first` (`shot3d.py:227-230`) takes the
    transparent window for one an earlier shot left so and makes it opaque, and `put_back` leaves it so (the chain
    TST-478 recorded). A runner's probe (`probe_o3/probeA.py`, a copy of the check's steps, read by the lead; port 9991;
    3 rounds): the shot printed "Designer's window: made opaque again, as an earlier shot left it transparent" 3 of 3;
    after it the window read `opacity=1 through=False`, in front of every window, through the oracle's `at_rest`, until
    the check's `finally` hid it. DECISIONS.md, Project rules: no window of an agent's Designer comes in front of the
    user's windows during tests unless a check needs it there; this check needs the window on screen, not opaque.
  - **Scenario.** A full run while the user works in other apps: the agent's Designer opaque in front of them for the
    shot, the oracle and an `open_graph`, a few seconds; a click there lands in Designer.
  - **Fix.** Within generation 2: the check keeps the window its own, transparent: its shot and its oracle don't make
    it opaque (the spy without `opaque_first`, or `_computed` and `_3d_render` called directly). The check asserts the
    window stayed transparent (`mac.appearance`) through them, seen failing on the current code, then passing.
  - **Resolution: done** (2026-11-29), within generation 2.
    - **Fix:** the spy (`engine_runs._COMPUTED_SHOT`) calls `_computed` and `_3d_render` itself, with its own frames
      watch, so shoot_3d's look and its `opaque_first` don't run; the oracle is `engine_runs.at_rest(rest, put=False)`,
      the window left as the check put it. The check hides Designer before the editor's graph is opened back.
    - **Test:** the check reads the window after the shot and after the oracle (`window_states.read`) and requires
      opacity 0 and click-through both times: on the old code `[('1', 'False'), ('1', 'False')]`, failed; now
      `[('0', 'True'), ('0', 'True')]`, the waits `[(3.0, True, False)]`, the render 0.00 from the oracle, passed.
    - **Also covered:** no other check of the category puts the window transparent, then takes a full 3D shot (the GPU
      check's shot is 2D; `window_states.panned` renders with `_3d_render`).
  - Questioned by TST-1088 (2026-11-29)

## Low-medium

- [x] **HLP-338 · An edit during a run empties the progress label between two passes, and the engine's wait ends there** · `mcp_server/designer_helpers/engine.py` (`_Engine.idle`) · measured · found 2026-11-28 by the developer (Opus)
  - **Defect.** An edit made while a run goes on cuts the run short: the label empties for 4 to 37 ms, then the next
    pass begins with "Cooking...", busy about 6.6 s more. `idle()` returned at the first emptying, so the shot took the
    image from before the edit. The developer's probe (port 9961, the label's texts timed on its LayoutRequest): two
    `apply_edits` back to back on VIEW3D_SLOW's graph, '' at 2.898 s then "Cooking..." at 2.935 s, and '' at 2.974 s
    then "Cooking..." at 3.008 s; one edit at rest, no gap (2 of 2 there, 5 of 5 and 30 of 30 before); in all, 7 of 7
    after two edits and 2 of 2 after an edit right after `open_graph` of a graph being computed. engine.py's probe of an
    interrupted run polled every 100 ms, which can't see the gap.
  - **Scenario.** An agent makes two edits in a row on a slow graph, then a 3D or 2D shot: the shot shows the material
    from before the edits.
  - **Fix.** The lead's decision: fix it in this branch, for both shots; the view's own change since the shot began
    first, else a wait for the label to turn busy again with NO_RESTART as the limit.
  - **Resolution: done** (2026-11-28).
    - **Test:** `check_designers_engine_empties_its_label_between_the_passes_of_two_edits` (a designer fact: failed
      with gaps `[]` under a one-edit mutation, passed with `[5]`); `check_a_3d_shot_right_after_two_edits_shows_the_last_edits_material`
      (failed with the inner wait mutated to end at the first emptying, the shot the "before" render 18.04 from the
      oracle; passed with 0.00); `tests/unit/test_engine.py`'s gap cases failed on the old `idle` (waits `[30]`), then
      passed.
    - **Cause:** `idle()` ended at the first emptying of the label.
    - **Fix:** `_Engine.idle` waits for the label to empty, then up to AGAIN (1 s) for it to turn busy again, and for
      that pass's end too, within the same limit and spy. The view-based way didn't hold: on screen, the cut pass
      restarted the 3D view before the gap in 1 of 3 runs (probe 9).
    - **Also covered:** the 2D shot, which shares `idle()`. Not covered: a shot whose job begins inside the 4 to 37 ms
      gap reads idle (the gap comes about 3 s after the edits). The cost: a shot that finds Designer busy waits AGAIN
      more after the run.
  - Questioned by HLP-339 (2026-11-28)

- [x] **HLP-339 · AGAIN is a margin after a state: every shot that found Designer busy waits it whole** · `mcp_server/designer_helpers/engine.py:62` · confirmed · follows HLP-338, generation 2 · found 2026-11-28 by two reviewers (Sonnet)
  - **Defect.** `while _until(lambda: not self.busy(), left(), [spy.fired]): if not _until(self.busy, min(AGAIN,
    left()), [spy.fired]): return True`: a run's real end has no gap after it, so the second wait runs its whole 1 s
    with nothing to wake it. `.claude/rules/waits.md`: "Never wait a time measured here ... no margin after a state";
    its exceptions are the user's, and AGAIN isn't one. The developer's probe (`probe2d_8.py`) read the progress bar's
    maximum as 0 at a gap and 100 at a real end, in its GAPS rows (5 runs), unchecked.
  - **Scenario.** Every 2D or 3D shot that finds Designer busy takes 1 s more after the run, against the rule.
  - **Fix.** By the user's choice ("Measure, then decide"): measure first whether the progress bar (its maximum,
    value or visibility, read as the label empties) tells a gap from a real end, at least 10 of each, under load. If
    it does, the wait ends on it and AGAIN goes. If nothing tells them apart, AGAIN stays and is listed in waits.md as
    the user's exception, with its reason.
  - **Resolution: done** (2026-11-28), by the user's choice: AGAIN stays, listed as the user's exception.
    - **Measured:** the developer's probe (`probe2d_10.py`, read by the lead) read the progress widget at each
      LayoutRequest and each `valueChanged` of its bar (the label, the bar's value, range, text and visibility, the
      widget's and the label's visibility, the status bar's other visible children). Under load (two Designers running
      categories, four busy processes): 12 gaps of 4 to 19 ms and 16 real ends; without: 2 gaps and 3 ends. At the
      emptying's own LayoutRequest all 33 read the same. The stage before differs (a 2-step "Rendering outputs..."
      before a gap, a 5-step "Rendering cache..." before an edit's end), but a run `open_graph` starts ends from
      "Rendering outputs..." too. `probe2d_8.py`'s 0 against 100 was read after the next pass had begun.
    - **Fix:** `.claude/rules/waits.md` lists AGAIN among the user's exceptions, with its measure and HLP-339; AGAIN's
      comment in `engine.py` names it so.
  - Questioned by AGT-135 (2026-11-28)
  - Note (2026-11-29): step 5, by the user's "do it now", replaced AGAIN by a drain of Designer's events to the
    dispatcher's `aboutToBlock` (36 of 36 gaps, 60 of 60 ends, under load); the panels' late changes keep a
    fixed tail, LATE_CHANGES (2 s, the user's choice), listed in waits.md.

- [x] **TST-1068 · Two after-edit shot checks failed once in a long-reused Designer, their cause unknown** · `tests/test_all_tools/editor_panels_and_fit/checks.py` (the 2D and window shots right after an edit) · measured · follows TST-1063, generation 2 · found 2026-11-29 by the developer (Opus) and a reviewer (Sonnet)
  - **Defect.** Step 6's whole-category run: "2d right after an edit" read 0.00 changed (the oracle at rest equal to
    the shot from before the edit), "window right after an edit" 0.43; both passed rerun in a Designer just started.
    0.00 means the 2D view never got the new image (the stuck-black kind `screenshots.py` records, unreproduced by step
    5's probes, 0 of 6). The user's rule: a flaky check is fixed only once proven under load, repeated.
  - **Scenario.** The final check's full run fails one of them; it counts as random, and the cause stays.
  - **Fix.** Run the two checks repeatedly (at least 10 rounds) in one long-reused Designer, under load; on a failure,
    read the 2D view's state and find the cause, then fix it test first; if none fails, say the cause was the waits
    step 5 replaced, with the counts.
  - **Resolution: done** (2026-11-29).
    - **Measured:** the developer's `run_tst1068.py` (read by the lead), port 9981, under load (two Designers running
      categories on 9982 and 9983, six busy processes, load average 9 to 17): the whole `editor_panels_and_fit` once,
      then 10 rounds of the two checks in that same Designer. 0 failures in 22 runs; in the category's pass both
      shots read 0.00 grey levels. The read of the 2D view's state after each round printed nothing (the probe's
      formatting slip); it was needed only on a failure, and none came.
    - **Cause:** the waits in place when step 6's run failed, AGAIN's 1 s, which also covered the panels' late changes
      (the 2D image after `open_graph` up to 616 ms after the run under load). The branch replaced them with the drain
      and LATE_CHANGES (2 s), and no stuck-black 2D view showed under load.
    - **Also seen in that pass,** in code the branch doesn't change: two click and window-under facts ("a window in the
      way in each of 3 tries", a Google Chrome window at the probe point), and "3d with Designer's window qt
      minimized: put on screen without taking focus" (the plane moved 0.2350 of the view against 0.1708, load average
      17), already in ROADMAP.md's "Tests that failed at random".
  - Note (2026-11-29, TST-1070): TST-1068 is not reproducible rather than done, and its cause stays unknown. AGAIN
    waited 1 s after the emptying at every run's end, so it covered the late changes' 616 ms. Nothing was changed for
    the failure, and the old code wasn't rerun: 0 of 22 shows only that it didn't recur. The 0.00 grey levels of the
    passes are each shot's difference from the oracle at rest; the failure's 0.00 was the change since the shot before
    the edit. Of what the pass also showed, only the qt-minimized 3D shot is in ROADMAP.md's "Tests that failed at
    random"; the two click and window-under facts are in no row.
  - Questioned by TST-1070 (2026-11-29)

- [x] **HLP-348 · A '2d' or 'window' shot right after `open_graph` can show the previous graph's 2D image** · `mcp_server/designer_helpers/screenshots.py:176-188` · measured · found 2026-11-29 by a reviewer (Opus)
  - **Defect.** A panel shot waits, and adds LATE_CHANGES, only when it finds the engine busy. When `open_graph` itself
    waited out its run, the shot finds Designer idle, waits nothing, and the 2D view's new image may not be there yet:
    it comes after the run's end, 34 to 616 ms under load (the module docstring). A runner's probe
    (`probe_o3/probeB.py`, read by the lead; port 9991, Designer hidden; the real `open_graph`, then at once the real
    `screenshot_designer`, an oracle 3 s later): without extra load 0 of 52 differed (slow graphs found busy and waited,
    fast ones needed nothing); under load (two Designers running categories, six busy processes, load average 9.4 to
    17.4) 1 of 39. That one: `open_graph` took 7.3 s, the shot read idle, took 0.62 s, said nothing, and showed the
    previous graph's image (mean grey 107.9 against the oracle's 63.7).
  - **Scenario.** An agent opens a graph and takes a 2D shot at once, as GUIDE.md's "open the graph first" leads to,
    on a busy machine: it sees the graph shown before, told nothing.
  - **Fix.** By the user's choice (2026-11-29, "open_graph waits 2 s too (Recommended)"): after an open during which
    Designer computed, `open_graph` lets Designer run its events for LATE_CHANGES; opens of a graph already computed add
    nothing. waits.md's LATE_CHANGES entry names it. Test first: unit tests, and a live check seen failing then passing.
  - **Resolution: done** (2026-11-29), by the user's choice, with the lead's reading of "an open during which Designer
    computed" (PLAN.md): an open whose label read a render stage.
    - **Measured:** every `open_graph` read "Cooking..." during the open (22 of 22, re-opens included, no load); a
      render stage followed only where Designer rendered (the category's graph, ended within the open; VIEW3D_SLOW,
      still rendering as the open returned). Fast graphs' opens read "Cooking..." alone, and under load (two Designers
      running categories, six busy processes, load average 5.6 to 12) each 2D shot right after one matched a shot 3 s
      later, 13 of 13. Recorded in `engine.py`'s docstring.
    - **Fix:** `_Engine.rendered(action)` (`engine.py`, with `RENDERING`) watches the label through an action and says
      whether it read a render stage. `open_graph` (`editor.py`) runs its open in that watch, then `_settle(LATE_CHANGES)`
      only when the open rendered and the label is empty at its end; a render still going on is the next shot's own
      wait, as its docstring says. waits.md's LATE_CHANGES entry and the tool's docstring name it; `test_waits.py`'s
      STAYS lists the new wait.
    - **Test:** unit tests (`tests/unit/test_engine.py`: `rendered`'s 5 cases and no widget; `open_graph` rendered and
      ended, cooked only, still rendering) failed on the old code, then passed. Live check
      `check_open_graph_lets_designer_run_its_events_after_an_open_during_which_it_rendered`, through the
      `engine_runs.opened` spy: on the old code the open that rendered had no settle (`[]`), failed; now VIEW3D_PLAIN
      `[]` and the rendered open `[2.0]`, passed.
    - **Cost:** each open that renders and ends within the open takes 2 s more, `set_link_display`'s re-open and the
      self-test's restoring opens included.
  - Note (2026-11-29, HLP-349): told that a re-open of a graph Designer runs again renders too, so the wait came after most
    opens of a real graph, the user chose "Record it only (Recommended)": the wait is taken out, the measure kept.
  - Questioned by HLP-349 (2026-11-29)

## Low

- [x] **HLP-326 · The new line drops the old warning's "no mesh in view" example, and says "on this material" there** · `mcp_server/designer_helpers/shot3d.py:103-107` · confirmed · found 2026-11-28 by the developer (Opus) and two reviewers (Sonnet)
  - **Defect.** REDRAWN keeps two of STALE's three examples. "With no mesh in view, a pan or zoom changes nothing" is
    left in STALE alone, which is said now only when the view may not have drawn. A pan or a zoom is a load of the
    state file, which restarts the count on screen (`frames3d.py:46`), so an identical render after it gets REDRAWN.
  - **Scenario.** The mesh out of frame, a shot with a small pan: "The change may show nothing on this material", with
    no material in frame and the one hint that explains the render gone.
  - **Fix.** REDRAWN gives STALE's three examples, "on this material" dropped: "The change may show nothing: with no
    mesh in view, a pan or zoom changes nothing, a tiling ..., and UsdPreviewSurface ...". The unit test's copy
    (`tests/unit/test_shot3d.py:1025`) first; `views.py`'s docstring where it gives the line.
  - **Resolution: done** (2026-11-28).
    - **Test:** the unit test's copy of REDRAWN (`tests/unit/test_shot3d.py`) given STALE's three examples first:
      `pytest tests/unit/test_shot3d.py -k redrew` failed, the line still saying "nothing on this material: a tiling
      ..."; after the fix, 4 passed.
    - **Cause:** REDRAWN kept two of STALE's three examples, where a pan or zoom is a load too.
    - **Fix:** REDRAWN reads "The change may show nothing: with no mesh in view, a pan or zoom changes nothing, a tiling
      changes nothing on a material with no pattern, and UsdPreviewSurface may render a material as OpenPBR Surface
      does. Shoot again if a difference was expected" (`shot3d.py`).
    - **Also covered:** "on this material" dropped from `shoot_3d`'s docstring, `screenshot_designer`'s 3D docstring
      (`views.py`) and the live check's name; no other match.

- [x] **HLP-327 · Three sentences say when the retakes and STALE come, against `drew`** · `mcp_server/designer_helpers/shot3d.py:90-91` · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** The STALE comment ("once retaken, the view not seen drawing the change: off screen, with no count
    shown, or a count held below 8") and item 83's row ("Not drawn (off screen, no count shown, a count held below 8),
    the retakes and STALE stay") read as complete lists. They leave out a view on screen whose count didn't restart and
    come back since the mark (`_Counts.settled`; the unit test's 'no restart' and 'not back' cases). `ROADMAP.md:97`
    says an identical render after the set-up "is taken again, then said (`STALE` ...)", which one the view was seen
    drawing no longer is.
  - **Scenario.** A maintainer concludes STALE never comes on screen at the Rasterizer's default, or adds a set-up
    option expecting retakes on screen.
  - **Fix.** Narrow only: "or, on screen, a count that didn't restart and come back" in the comment and the row;
    `ROADMAP.md:97`: taken again, then STALE, when the view wasn't seen drawing the change, and REDRAWN at once when it
    was.
  - **Resolution: done** (2026-11-28), narrowed only.
    - **Fix:** STALE's comment names "the view not seen drawing the change (_Frames.drew)" in place of the list;
      `_Frames.drew`'s docstring says when it is True (on screen, a count shown, restarted and back at SAMPLES); item
      83's row says "Not seen drawn (`_Frames.drew` False: off screen, or a count that didn't restart and come back to
      8)"; `ROADMAP.md:97` says the render is taken again, then STALE, when the view wasn't seen drawing the change, and
      REDRAWN at once when it was.
    - **Also covered:** `drew`'s docstring, a fourth list of the False cases that read as complete.
  - Questioned by TST-1037 (2026-11-28)

- [x] **TST-1029 · The new live check prints no cause when its shot errs** · `tests/test_all_tools/editor_panels_and_fit/checks.py:585-601` · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** The fact's detail gives the counts, `same`, `plain` and `openpbr`, and the line's detail `said[-160:]`,
    the `3D render: ` lines only. When `shoot_3d` raises or refuses (a `Designer's window: ...` error), `counts` and
    `same` are None, `said` is '', and the error in `t` is never printed. `check_a_render_that_didnt_follow_a_set_up_is_said`
    prints the last lines of its shots when it fails (`:2066-2068`).
  - **Scenario.** In the full run the shot errs; the report says "counts None; identical None; ..." and an empty line,
    and the cause takes a rerun.
  - **Fix.** On a failure of either check, print `' / '.join(t.strip().splitlines()[-3:])`, as that check does.
  - **Resolution: done** (2026-11-28).
    - **Test:** a scratch run of the check with the set-ups swapped, in the scratch script, for one the set-up refuses
      (`shader_model='Principled BSDF'`): before the fix, "counts None; identical None; ..." and an empty line; after
      it, also the shot's last lines, ending "RuntimeError: unknown shader model 'Principled BSDF'; the 3D view's
      Materials menu has AdobeStandardMaterial, OpenPBR Surface, UsdPreviewSurface".
    - **Fix:** when either check fails, it prints `' / '.join(t.strip().splitlines()[-3:])`, as
      `check_a_render_that_didnt_follow_a_set_up_is_said` does.

- [x] **TST-1030 · The new check says the line names the case, which it doesn't check** · `tests/test_all_tools/editor_panels_and_fit/checks.py:496` · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** IDENTICAL_SET_UPS's comment ("the case the shot's line names") and the check's docstring (`:555`,
    "names the case"): REDRAWN gives every example whatever the set-up, so `case in said` holds for either set-up and
    ties the line to none. It checks that the line keeps that example, which the step asks.
  - **Scenario.** A reader takes the check to pin that the line names the set-up shot.
  - **Fix.** Narrow only: "the example the shot's line keeps", "keeps that example".
  - **Resolution: done** (2026-11-28), narrowed only.
    - **Fix:** "the example the shot's line keeps of it" (IDENTICAL_SET_UPS's comment) and "keeps that example" (the
      check's docstring).

- [x] **HLP-328 · The new measured facts' run counts don't add up, and one bullet reads as measured once in 2026-11-15** · `mcp_server/designer_helpers/engine.py:7` · confirmed · found 2026-11-28 by two reviewers (Sonnet)
  - **Defect.** `engine.py`: "Opaque on screen in 20 runs, transparent in front ... in 20, and hidden in 13";
    `frames3d.py:50-55`: on screen "43 runs of 43", off screen "10 of 10", "53 of 53, on screen and off". By the
    developer's table, 3 of the 13 hidden runs were brought on screen as the snippet began, so 43 and 10 hold, which
    `engine.py` doesn't say. The new bullet in `frames3d.py` gives no date, so it reads under the module's "(2026-11-15)
    ... The rest was measured once", where the bullet above it gives its own.
  - **Scenario.** A reader can't tell which split a claim rests on, or takes the runs of 2026-11-28 for one measure of
    2026-11-15.
  - **Fix.** Narrow only: the 3 hidden runs brought on screen named in `engine.py`; the bullet "(2026-11-28; the
    self-test's editor_panels_and_fit re-measures the restart and the renders)".
  - **Resolution: done** (2026-11-28), narrowed only.
    - **Fix:** `engine.py` splits the 13 hidden runs (3 brought on screen as the job after the edit began, 10 off
      screen until the run had ended, "so 43 ran on screen and 10 off") and names the runs under load; the
      `frames3d.py` bullet ends "Measured 2026-11-28; the self-test's editor_panels_and_fit re-measures the restart and
      the renders".
  - Questioned by HLP-331 (2026-11-28)

- [x] **HLP-329 · The net's line tells the agent to wait for a state no tool shows** · `mcp_server/designer_helpers/shot3d.py:146-149` · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** STILL_COMPUTING ends "Shoot again once Designer is done", and no tool says whether Designer's engine is
    idle. A shot again waits for it again (`_computed`).
  - **Scenario.** An agent looks for a way to tell Designer is done, or waits on other tools before shooting again.
  - **Fix.** Narrow only: "Shoot again: the next shot waits for it again" (or the like); the tool's docstring with it.
  - **Resolution: done** (2026-11-28).
    - **Test:** the test's copy of STILL_COMPUTING changed first: the net's test failed in both its cases, the old line
      printed; after the fix, passed.
    - **Fix:** STILL_COMPUTING ends "Shoot again: the next shot waits for it again"; the tool's docstring "then it says
      Designer was still computing, and the next shot waits for it again".
    - **Also covered:** `git grep "once Designer is done"` finds nothing else.

- [x] **TST-1031 · An older test's name lost its underscore in a rename** · `tests/unit/test_frames3d.py:254` · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** `def testno_wait_ends_on_a_quiet_spell`, once `test_no_wait_ends_on_a_quiet_spell`: renaming `_no_wait`
    to `no_wait` took its underscore. pytest still collects it, by the prefix.
  - **Scenario.** `-k no_wait_ends` and the reports name a test no one wrote.
  - **Fix.** Restore `test_no_wait_ends_on_a_quiet_spell`.
  - **Resolution: done** (2026-11-28).
    - **Fix:** `test_no_wait_ends_on_a_quiet_spell` again; no other name changed by the rename.

- [x] **TST-1032 · The off-screen test's name says the look waits for the view, which its fake doesn't** · `tests/unit/test_shot3d.py:1294` · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** `test_off_screen_the_view_is_waited_for_by_the_look_that_puts_the_window_on_screen`: the `Shot` fake's
    `on_screen` never calls `frames.shown`. The test shows that `_computed` skips `settled` off screen
    (`events[:3] == ['mark', 'engine idle within 30', 'on screen']`); the look's wait is tested against the real
    `_on_screen` elsewhere (`:681`, `:1440`, `:1492`).
  - **Scenario.** A reader takes it for the test that guards the look's wait.
  - **Fix.** Narrow only, the name and the comment: off screen the shot doesn't wait for the view itself, the look
    does.
  - **Resolution: done** (2026-11-28), narrowed only.
    - **Fix:** `test_off_screen_the_shot_waits_for_no_view_after_designers_render`; its comment says the shot skips
      `_Frames.settled` off screen, and the look's wait is faked here and guarded by the tests of the real
      `_on_screen`.

- [x] **TST-1033 · The net's line is tested for a plain shot only** · `tests/unit/test_shot3d.py:1304` · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** `test_a_run_still_going_at_the_limit_is_said_and_the_render_taken` passes no option, so it sees only
    `STILL_COMPUTING % 30`. `_computed` formats the limit it is given; a change to `% ENGINE_LIMIT` would say "30 s"
    after a 60 s wait with a set-up, and every test would pass.
  - **Scenario.** A refactor of `_computed` makes a set-up's shot misstate its wait, unseen.
  - **Fix.** Parametrize over a plain shot (30) and a set-up (`pan`, 60), as the test above it does: the line against
    `STILL_COMPUTING % limit`, the set-up's events in the second case.
  - **Resolution: done** (2026-11-28).
    - **Test:** parametrized over a plain shot (30) and a set-up (`pan`, 60): with `% ENGINE_LIMIT` in `_computed` (a
      temporary mutation, reverted), the set-up's case failed (1 failed, 1 passed); then both passed.
    - **Fix:** the test asserts the wait's events with the limit, no settle, `STILL_COMPUTING % limit` said, the render
      saved and the put-back; the two tests' cases shared (`ENGINE_WAITS`).
  - Note (2026-11-28): the set-up's events of the Fix aren't asserted, as the fake set-up logs none; the event
    'engine idle within 60' pins the set-up's limit.

- [x] **TST-1034 · Item 83's Done record gives a cause for the "about 20 s" case, which the row calls unknown** · `ROADMAP.md` (item 83) · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** "Its causes were the drag and wheel paths item 131 removed, and it never reproduced on demand": the same
    row says "the cause is unknown", as do TST-388's resolution and
    `tests/test_all_tools/editor_panels_and_fit/renders.py:24`, and item 131's row doesn't name the case. The sentence
    came from the lead's plan, unchecked.
  - **Scenario.** A reader takes the case as explained and drops the self-test's defence.
  - **Fix.** Narrow only: "the cause unknown (REVIEW.md TST-388), never reproduced on demand".
  - **Resolution: done** (2026-11-28), narrowed only.
    - **Fix:** "Not targeted: the case of about 20 s above (TST-383, TST-388), its cause unknown, never reproduced on
      demand"; PLAN.md's choice corrected by the lead.

- [x] **TST-1035 · Two docstrings of the new live checks: a wake the check can't see, a name split over two lines** · `tests/test_all_tools/editor_panels_and_fit/checks.py:1263` · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** The engine fact's docstring: the label "empties at the run's end, not before (a change of the label
    woke the wait: the widget's LayoutRequest)". Its waits (`engine_runs.py:35`, `:65`) are `_until(..., [changes.fired])`,
    which also look every TICK, so they end on the emptying whether a LayoutRequest came or not, and nothing records
    one. The next check's docstring (`:1338`) splits `check_designers_engine_says_when_an_edits_render_is_done` over two
    lines.
  - **Scenario.** A reader takes the fact as re-measuring the callback `_Engine.idle` wakes on; a grep or a rename
    misses the split name.
  - **Fix.** Narrow only: drop the parenthesis (`engine.py` keeps the probes' measure); the name on one line.
  - **Resolution: done** (2026-11-28), narrowed only.
    - **Fix:** the engine fact's docstring without the parenthesis on LayoutRequest; the next check's docstring names
      the check on one line.

- [x] **TST-1036 · Item 60's new note cites `engine.py` for figures it doesn't hold, and its graph reads as the 6.6 s one** · `ROADMAP.md` (item 60) · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** "Measured (2026-11-28, item 83, `designer_helpers/engine.py`): ... a Uniform Color into four Pixel
    Processors at 4096 px in 0.08 s (twice) ...; `compute()` of graphs of 20 and 40 blurs ... 1.50 to 1.51 s":
    `engine.py` holds neither figure, and gives that graph a run of about 6.6 s after an edit. The developer's report
    says the 0.08 s was the "Rendering outputs..." of "a small 4096 px graph".
  - **Scenario.** A reader can't tell what took 0.08 s, so not whether "the floor isn't the engine computing a small
    graph" follows.
  - **Fix.** Name the graph (its function) and the phase of the 0.08 s, and drop the pointer to `engine.py` or point
    where the measurement can be read.
  - **Resolution: done** (2026-11-28).
    - **Fix:** item 60's row names the 0.08 s: from the developer's scratch probes for item 83, a graph of a Uniform
      Color at 4096 px into four Pixel Processors of 50 samples at offsets of up to 26 by 12 px, whose "Rendering
      outputs..." read 0.083 s and 0.079 s; the pointer to `engine.py` gone.

- [x] **TST-1037 · Item 83's row lists when the view isn't seen drawn again, leaving out no count shown** · `ROADMAP.md` (item 83) · confirmed · follows HLP-327, generation 2 · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** "Not seen drawn (`_Frames.drew` False: off screen, or a count that didn't restart and come back to
    8)": `drew` is False with no count shown too (`counts is not None`).
  - **Scenario.** As HLP-327's: a maintainer reads the list as complete.
  - **Fix.** Narrow only: "Not seen drawn (`_Frames.drew` False)".
  - **Resolution: done** (2026-11-28), narrowed only (generation 2).
    - **Fix:** "Not seen drawn (`_Frames.drew` False), the retakes and STALE stay".

- [x] **HLP-330 · The probe's bullet says an interrupted run doesn't leave the label busy, where it stayed busy to the run's end** · `mcp_server/designer_helpers/engine.py:26-29` · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** "An interrupted run doesn't leave the label busy": the probe measured three interruptions, after which
    the label stayed busy up to about 10 s, to the run's end, then emptied by itself. The headline reads as true of
    every interruption, and as no wait at all.
  - **Scenario.** A maintainer trusts a case never probed, such as a graph closed or saved mid-run.
  - **Fix.** Narrow only: "An interrupted run didn't leave the label busy for good, in the three cases probed: ...".
  - **Resolution: done** (2026-11-28), narrowed only.
    - **Fix:** the bullet opens "An interrupted run didn't leave the label busy for good, in the three cases probed",
      the label busy to the run's end, then empty within about 10 s of the interruption.

- [x] **HLP-331 · The `frames3d.py` bullet says the self-test re-measures the restart, of which it re-measures part** · `mcp_server/designer_helpers/frames3d.py:55-56` · confirmed · follows HLP-328, generation 2 · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** "the self-test's editor_panels_and_fit re-measures the restart and the renders": the engine fact runs
    on screen (`engine_runs.py:34`, `:62`) and checks one restart before the run's end and none after it
    (`restarts`), and the renders; the off-screen restart (a frame asked as "Rendering cache..." began, the restart at
    the second paint once shown) and the times (0.78 to 1.65 s, the 2 s after) aren't re-measured.
  - **Scenario.** A reader takes the off-screen half for a checked fact.
  - **Fix.** Narrow only (generation 2): "re-measures, on screen, one restart before the run's end and none after it,
    and the renders".
  - **Resolution: done** (2026-11-28), narrowed only (generation 2).
    - **Fix:** "the self-test's editor_panels_and_fit re-measures, on screen, one restart before the run's end and none
      after it, and the renders".

- [x] **HLP-333 · Two docstrings point at a `_channels` that doesn't exist** · `mcp_server/designer_helpers/view3d.py:225` · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** `_channel_entry` (`:225`) and `_channel_usages` (`:236`) say "Designer's channels `entries`
    (_channels)"; no `_channels` is defined. The entries are `_MenuPick.channels`.
  - **Scenario.** A reader looks for the function.
  - **Fix.** "(_MenuPick.channels)".
  - **Resolution: done** (2026-11-28).
    - **Fix:** "(_MenuPick.channels)" in both docstrings.

- [x] **HLP-334 · What `open_graph` does on a one-output graph, a measurement the step asked for, is recorded nowhere** · `mcp_server/designer_helpers/view3d.py:12-13` · confirmed · found 2026-11-28 by two reviewers (Sonnet)
  - **Defect.** The step's "Measure first" asks whether `open_graph` on a one-output graph opens the channel menu
    through the "View outputs in 3D view when opening a graph" preference. The developer measured it once (no menu; the
    output put on `baseColor` by its usage, the view restarted; TEST_GRAPH, with no usage, linked nothing), but no
    designer fact checks it and no doc says it: `view3d.py:12-13` speaks of the preference only in general.
  - **Scenario.** A later Designer opens the channel menu on `open_graph`; the bridge is held until the guard closes
    it, and no check shows why.
  - **Fix.** A designer fact: `open_graph` on ONE_GRAPH opens no menu and puts its output on `baseColor`, the
    preference at its default; a sentence beside `view3d.py:12-13`.
  - **Resolution: done** (2026-11-28).
    - **Test:** `check_opening_a_one_output_graph_shows_its_output_in_its_usages_channel_with_no_menu`
      (`tests/test_all_tools/facts/checks.py`, its snippet `channel_menus.OPENED`): the base loaded with its textures
      dropped, ONE_GRAPH opened in the editor with the window on screen and a watcher recording any popup, then a Save.
      It failed while OPENED wasn't there (AttributeError), and passed: `MENUS=[]`, the Save naming
      `{'Default': {'baseColor': 'default_baseColor.png'}}`.
    - **Fix:** beside `view3d.py:12-13`: "A graph of one output opened so goes in the channel its usage names, with no
      menu asking it (facts' check, the preference at its default)".
  - Questioned by HLP-335 (2026-11-28)
  - Questioned by TST-1049 (2026-11-28)

- [x] **TST-1038 · The unit fake's submenus list a separator and PANORAMA, which Designer's don't** · `tests/unit/test_view3d_helpers.py:239-258` · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** `Nested` builds each material's submenu as `Channels(*CHANNELS, name='')`, whose `__init__` adds
    `SEPARATOR, PANORAMA`; its docstring calls that measured. The live check asserts the submenus hold no PANORAMA
    (`tests/test_all_tools/facts/checks.py:1219`): the separator and PANORAMA end the top-level menu only.
  - **Scenario.** The nested tests exercise a submenu Designer doesn't make; a change relying on the measured shape
    isn't tested against it.
  - **Fix.** Submenus of channels only (an argument or a subclass), and "(measured)" limited to the flat and top-level
    menus.
  - **Resolution: done** (2026-11-28).
    - **Fix:** `Channels(submenu=True)` lists the channels alone and has no object name; `_nested` uses it; "(measured)"
      limited to the flat and top-level menus. The nested tests pass before and after.

- [x] **TST-1039 · The panorama test can't fail without the guard it names** · `tests/unit/test_view3d_helpers.py:844` · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** `test_the_panorama_is_never_taken_for_a_channel` gives the usage `latitudeLongitudePanorama`, whose key
    can't match the entry `Latitude/Longitude Panorama` (`_usage_key` keeps the slash). With PANORAMA's exclusion
    removed from `_answer_channel`, nothing matches still and the test passes. The exclusion is pinned by the
    closed-with-none-picked test ("5 channels") and the no-channel test's exact list.
  - **Scenario.** A reader trusts this test to guard the exclusion.
  - **Fix.** Delete it, or narrow its comment to point to the two tests that pin the exclusion.
  - **Resolution: done** (2026-11-28).
    - **Fix:** the test deleted; the closed-with-none-picked test ("5 channels") and the no-channel test's exact list
      keep pinning the exclusion.

- [x] **TST-1040 · No test shows a channel menu made transparent before its pick** · `tests/unit/test_view3d_helpers.py:911` · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** `test_designers_menus_of_the_channels_are_made_transparent_as_they_open_then_get_their_look_back`
    checks the opacities, flags and holds after the shot; `Channels.key()` and `Materials.key()` record nothing at the
    pick. A fade after the pick (`_answer_channel` before `fade`) passes: the order HLP-134 fixed, the menu showing a
    moment above the user's windows. The material menu's test (`:720`, from before) has the same gap, its comment
    saying "before its material is picked".
  - **Scenario.** A refactor fades after the pick; every test passes and the menus flash on the user's screen.
  - **Fix.** `Materials.key` records the opacity at the pick; the flat menu, the nested one, its submenu and the
    material menu assert `[0.0]`.
  - **Resolution: done** (2026-11-28).
    - **Test:** the shared fake records the menu's opacity at each key event (`Materials.opacities_at_key`); the
      material menu's test (`:735`) and the channel menus' (`:916`, the flat menu, the nested one and its submenu)
      assert `[0.0]`. A fade after the pick (a temporary mutation) failed both and the Explorer's test (`:604`);
      `_answer_submenu` answering before its fade failed the channel test on the submenu; both reverted.

- [x] **TST-1041 · The clearing step's "didn't settle" report is untested** · `tests/unit/test_view3d_helpers.py:1754` · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** In `test_a_step_whose_view_never_settled_says_so`, the 'a graph's outputs' row `[True, False]` settles
    the clearing load and leaves the outputs' unsettled; `done[-1] += _unsettled(cleared(), watched)` could lose its
    `_unsettled` and no test fails.
  - **Scenario.** The clearing load's view never settles and the shot doesn't say so (HLP-214's rule).
  - **Fix.** A row `({'graph': 'g'}, [False], [], CLEARED + UNSETTLED + ", graph g's outputs on the mesh")`.
  - **Resolution: done** (2026-11-28).
    - **Test:** the row `({'graph': 'g'}, [False], [], CLEARED + UNSETTLED + ", graph g's outputs on the mesh")` failed
      with a bare `cleared()` in place of `_unsettled(cleared(), watched)`, and passed with it restored.

- [x] **TST-1042 · Docs state as checked what probes measured once, and a cause as certain** · `ROADMAP.md` (item 79) · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.**
    - Item 79: "The faint pattern: the channels a graph's outputs don't feed kept an earlier graph's textures", where
      HLP-332 says "likely"; no check shows a one-output pick over a view an earlier graph fed.
    - `view3d.py:54-55` (and `_answer_channel`'s docstring, the constant's comment): PANORAMA "puts the output on the
      environment", measured once by a probe, picked in no check.
    - `editor_panels_and_fit/preparations.py:54`: "usage no shader model has a channel for, diffuse", the refusal run
      under the session's model only.
    - `view3d.py:64` and `:115`: the aliases "the same under the three models", where the alias check picks no model.
  - **Scenario.** A reader takes a probe's single measure for a checked fact.
  - **Fix.** Narrow only: "likely"; "(measured once, 2026-11-28)" on the probes' facts; the alias claim to what the
    check reads, or the check run under each model as `_sf_model` does.
  - **Resolution: done** (2026-11-28), narrowed only.
    - **Fix:** item 79 "likely"; PANORAMA "put the output on the environment in a probe (measured once, 2026-11-28)"
      in the module docstring, the constant's comment and `_answer_channel`'s docstring; CHANNEL_ALIASES "the same
      under the three models in a probe, measured once, 2026-11-28; facts' check reads them under the mesh's own
      model"; the preparation's diffuse "that no channel of the mesh's shader model takes".
  - Questioned by TST-1047 (2026-11-28)
  - Note (2026-11-28): `_answer_channel`'s docstring says its channels are its entries but PANORAMA and points to
    the module docstring, which holds the narrowed claim; the resolution's list names it wrongly.

- [x] **TST-1043 · The docs say only a no-usage output isn't put back, and a usage no channel takes isn't either** · `README.md:424` · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** README.md:424, ROADMAP.md rows 77 and 131 and `scene3d.py:84-85` ("One whose output has no usage
    isn't"): `_relinked` on a one-output editor graph whose usage has no channel (diffuse) reaches `_apply_outputs`,
    which raises NO_CHANNEL, and the result says it no longer follows.
  - **Scenario.** A user with a `diffuse` output isn't told why the view stopped following the graph.
  - **Fix.** Narrow only: "has no usage, or a usage no channel takes".
  - **Resolution: done** (2026-11-28), narrowed only.
    - **Fix:** README.md:424, ROADMAP rows 77 and 131 and `scene3d.py:84-85`: "has no usage, or a usage no channel
      takes".
  - Questioned by TST-1050 (2026-11-28)

- [x] **TST-1044 · One case's missing render fails another case's check, and one check can hold on no material** · `tests/test_all_tools/facts/checks.py:1314` · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** `apart = mesh_renders.apart(shots['one'], shots['two']) if all(map(os.path.isfile, shots.values()))
    else float('nan')`: `shots` holds the `obj` and `relink` renders too, so one of them missing fails the "renders as
    Designer's own mapping" check with "nan grey levels apart". The same at `:1376` over six files. `:1327`,
    `all(m.overridden for k, m in ... if k in OBJ_MATERIALS)`, holds when no id matches.
  - **Scenario.** In the full run the relink's render fails; the report blames the one-output render.
  - **Fix.** Each comparison requires only its own two files; `:1327` requires both materials found.
  - **Resolution: done** (2026-11-28).
    - **Test:** `test_a_render_missing_is_apart_by_nothing` (`tests/unit/test_selftest_mesh_renders.py`) failed with
      FileNotFoundError, then passed.
    - **Fix:** `mesh_renders.apart` returns NaN when either render is missing, and the callers' guards over every render
      go (the one-output check, HLP-332's, the Override-off tiling check); the OBJ case requires both materials found.
    - **Also covered:** the other callers of `apart` keep their own guards (the Samba check's, for a render that shows
      nothing).
  - Questioned by TST-1048 (2026-11-28)

- [x] **TST-1045 · An implicit `Any` in the new live check** · `tests/test_all_tools/facts/checks.py:1304` · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** `looks = {case: re.findall(...) ...}` is `dict[str, list[Any]]`.
  - **Scenario.** The looks go unchecked by mypy.
  - **Fix.** `looks: dict[str, list[tuple[str, str]]]`.
  - **Resolution: done** (2026-11-28).
    - **Fix:** `looks: dict[str, list[tuple[str, str]]]`.
  - Questioned by TST-1054 (2026-11-28)

- [x] **TST-1046 · The relink keeps the channels of a view the editor's graph doesn't feed, untested and unsaid** · `tests/test_all_tools/facts/checks.py:1398-1399` · confirmed · follows HLP-332, generation 2 · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** `held['after'].get('Default', {}).keys() == metal and apart('after', 'user') < 0.5`: the view and the
    editor both show METAL_GRAPH, so the relink re-feeds all three channels itself, and the check passes whether the
    base's load gave any back. HLP-332's resolution says the put-back keeps the earlier channels (see its note).
  - **Scenario.** A change drops the earlier channels from the put-back; the check stays green.
  - **Fix.** Within generation 2: the case of a view showing METAL_GRAPH with STATE_GRAPH in the editor, its channels
    after the put-back read; or the docs narrowed to the case checked.
  - **Resolution: done** (2026-11-28), narrowed to the case checked (generation 2).
    - **Test:** `test_a_set_up_without_graph_loads_the_users_state_its_textures_named` (an orbit: both loads keep
      `Default`'s textures) failed on a mutation clearing every load, then passed.
    - **Fix:** `scene3d.py` step 5: "A relink clears none: it loads the user's state as saved"; the HLP-332 bullet: the
      put-back "gave the user's view back where the editor's graph was the one the view showed". A live case with
      another graph in the editor isn't added: its put-back re-feeds the editor's graph (HLP-288's known limit).
  - Questioned by HLP-336 (2026-11-28)

- [x] **HLP-335 · HLP-334's sentence takes "does" from the Explorer's, says more than its fact, and one docstring names a guard `open_graph` hasn't** · `mcp_server/designer_helpers/view3d.py:12-20` · confirmed · follows HLP-334, generation 2 · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.**
    - Inserted between "outputs added to the graph open in the editor don't" and "The Explorer's 'View Outputs In 3D
      View' does", the sentence "A graph of one output opened so goes in the channel its usage names, with no menu
      asking it" leaves "does" reading as the Explorer's path asking no menu, which the bullet's last sentence denies.
    - The fact runs on the category's mesh of one material; for a mesh of several, opening a one-output graph is
      unmeasured (`facts/state_file.py:900-902` measured another graph on the OBJ).
    - The fact's docstring (`tests/test_all_tools/facts/checks.py:1227-1228`): "A menu opening there would hold the
      bridge until the shot's guard closed it"; `open_graph` has no guard (`editor.py`, `openResourceInEditor`), the
      guard being `_menu_once`'s.
  - **Scenario.** A reader takes the Explorer's path for one that asks nothing, the fact for one of every mesh, or
    `open_graph` for guarded.
  - **Fix.** Narrow only: the sentence moved to the bullet's end, "Opened in the editor instead, a graph of one output
    goes, on a mesh of one material, in ..."; the docstring "would hold the job, and with it the bridge: nothing closes
    it on `open_graph`; here the snippet's watcher does".
  - **Resolution: done** (2026-11-28), narrowed only.
    - **Fix:** the sentence moved to its bullet's end: "Opened in the editor instead, a graph of one output goes, on a
      mesh of one material, in the channel its usage names, with no menu asking it (facts' check, the preference at its
      default; REVIEW.md HLP-334)"; the fact's docstring "A menu opening there would hold the job, and with it the
      bridge: nothing closes it on `open_graph`; here the snippet's watcher does".

- [x] **HLP-336 · The narrowed step 5 says the relink loads the user's state, where a relink loads nothing** · `mcp_server/designer_helpers/scene3d.py:42-43` · confirmed · follows TST-1046, generation 3 · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** "A relink clears none: it loads the user's state as saved": `_relinked` is the Explorer's action on the
    editor's graph, with no load; the loads before it are the set-up's (with the call's changes) and the put-back's.
    The new test's comment (`tests/unit/test_view3d_helpers.py:2176-2177`), "a set-up's load, and the relink after it,
    show the user's view as saved", says more than the textures it reads.
  - **Scenario.** A reader takes the relink for a step that loads the saved state.
  - **Fix.** Narrow only (generation 3): "A relink clears none: the loads before it name the textures of the user's
    state"; the comment "a set-up without graph= loads the textures the user's state names".
  - **Resolution: done** (2026-11-28), narrowed only (generation 3).
    - **Fix:** "A relink clears none: the loads before it name the textures of the user's state"; the test's comment "a
      set-up without graph= loads the textures the user's state names".

- [x] **TST-1047 · A test comment still says the aliases are the same under the three models, as checked** · `tests/unit/test_view3d_helpers.py:824-825` · confirmed · follows TST-1042, generation 2 · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** "measured 2026-11-28 with an output of each usage, the same under the three shader models; ...
    (designer facts: facts' check of the mapping by usage)": TST-1042 narrowed the same claim in `view3d.py`; the check
    sets no model.
  - **Scenario.** A reader takes the check for one of the three models.
  - **Fix.** Narrow only: "measured once, 2026-11-28, in a probe, the same under the three shader models; facts' check
    of the mapping reads it under the mesh's own model".
  - **Resolution: done** (2026-11-28), narrowed only.
    - **Fix:** "measured once, 2026-11-28, in a probe, the same under the three shader models; facts' check of the
      mapping reads it under the mesh's own model".

- [x] **TST-1048 · The missing-render test's comment says the failure says so, which it doesn't** · `tests/unit/test_selftest_mesh_renders.py:157` · confirmed · follows TST-1044, generation 2 · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** "one shot's missing render fails only the comparisons that read it, saying it": the callers print
    "nan grey levels apart", naming no missing render, and the test checks only the NaN.
  - **Scenario.** A reader expects the failure to name the missing render.
  - **Fix.** Narrow only: drop ", saying it".
  - **Resolution: done** (2026-11-28), narrowed only.
    - **Fix:** ", saying it" dropped.

- [x] **TST-1049 · HLP-334's fact asserts that no menu opens, never seen failing for that reason** · `tests/test_all_tools/facts/checks.py:1227` · confirmed · follows HLP-334, generation 2 · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** The check asserts an absence (`printed(t, 'MENUS') == '[]'`); its only failure seen was an
    AttributeError, `OPENED` not there yet, which the `live-check` skill's The order says shows nothing about the
    assertions. A blind watcher would pass.
  - **Scenario.** The watcher misses menus; a later Designer opening one on `open_graph` passes the fact.
  - **Fix.** A scratch run with `OPENED`'s open swapped for the Explorer's View Outputs In 3D View on ONE_GRAPH, known
    to open `materialSelectionMenu`: `MENUS` must name it (seen failing for its reason), then the swap reverted. If it
    prints `[]`, fix the watcher.
  - **Resolution: done** (2026-11-28).
    - **Test:** a scratch run with `OPENED`'s open swapped in memory for the Explorer's View Outputs In 3D View on
      ONE_GRAPH (`_menu_once`, `_MenuPick._answer` doing nothing): the fact failed for its reason, "the menus opened
      ['materialSelectionMenu']; the Save {'Default': {}}" (exit 1); unswapped, it passed, "the menus opened []; the
      Save {'Default': {'baseColor': 'default_baseColor.png'}}" (exit 0). The watcher sees a menu: no fix needed.

- [x] **TST-1050 · No test shows a relink of a one-output graph whose usage no channel takes said as no longer following** · `tests/unit/test_view3d_helpers.py:2085-2112` · confirmed · follows TST-1043, generation 2 · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** TST-1043 widened README.md:424, ROADMAP rows 77 and 131 and `scene3d.py:84-86` to "has no usage, or a
    usage no channel takes"; `_relinked` catches NO_CHANNEL and says it, by reading, but the parametrized relink test
    covers no graph, no output and no usage only.
  - **Scenario.** A change lets NO_CHANNEL escape the relink; the docs' claim stays untested.
  - **Fix.** A row with a one-output graph of usage `diffuse` (`Graph('one', 1, usages=('diffuse',))`), said as no
    longer following, seen failing on a mutation of the catch.
  - **Resolution: done** (2026-11-28).
    - **Test:** the row 'one output no channel takes' (`Graph('one', 1, usages=('diffuse',))`) in
      `test_a_view_whose_graph_cant_be_relinked_is_said_to_follow_it_no_longer`, said as no longer following with the
      NO_CHANNEL text; the Designer fake's `apply_outputs` raises NO_CHANNEL as Designer's menu would. It failed with
      `_relinked`'s catch narrowed to `except APIException`, and passed with it restored.

- [x] **HLP-337 · The wait's line says "after an edit", and `open_graph` sets Designer computing too** · `mcp_server/designer_helpers/shot3d.py:144` · measured · found 2026-11-28 by a reviewer (Opus) and the runner (Sonnet)
  - **Defect.** COMPUTED, "3D render: waited for Designer's render after an edit: Designer was computing as the shot
    began", is said whenever the engine is busy as the shot begins, whatever started the run. The runner's probe:
    `open_graph` of a graph never computed (VIEW3D_SLOW's) set the label to "Rendering outputs..." for 3.56 s; a
    shot's put-back relink didn't. `engine.py` records runs after `apply_edits` only.
  - **Scenario.** `open_graph(g)`, then a 3D shot: the result says it waited after an edit, though none was made.
  - **Fix.** The line names no cause the code doesn't know: "3D render: waited for Designer's render: Designer was
    computing as the shot began" (the step's quoted wording narrowed: the lead's choice); the tool's docstring with it;
    `engine.py` records the probe's fact.
  - **Resolution: done** (2026-11-28).
    - **Test:** the unit tests' copy of COMPUTED changed first: the line said at the render and its unsettled variant
      failed (`tests/unit/test_shot3d.py`); `check_a_3d_shot_right_after_an_edit_shows_the_edited_material` failed with
      the old line put back (a temporary mutation), and passed on the code.
    - **Cause:** the line named a cause the code doesn't know.
    - **Fix:** COMPUTED "3D render: waited for Designer's render: Designer was computing as the shot began", its
      comment naming both starts measured; `COMPUTED_SAID` with it; `views.py` "A 3D shot that finds Designer computing,
      as after an edit, waits..."; `engine.py` records the probe (`open_graph` of a graph never computed, 3.56 s; a
      put-back's relink, none).
    - **Also covered:** every copy of the line; the idle check's `COMPUTED_SAID not in t` passed.
  - Questioned by HLP-341 (2026-11-28)

- [x] **TST-1051 · `test_shot3d.py`'s docstring still says an identical render is taken again** · `tests/unit/test_shot3d.py:1-5` · confirmed · found 2026-11-28 by a reviewer (Opus)
  - **Defect.** "a render identical to the one before a set-up that moved the camera or switched the mesh taken again,
    then said": since step 1 the module tests REDRAWN, said at once when the view drew the change; and the wait for
    Designer's engine, seven tests, isn't named.
  - **Scenario.** A reader takes the retake as unconditional.
  - **Fix.** Narrow only: "said: at once when the view drew the change (REDRAWN), else taken again first (STALE); and
    the wait for Designer's engine as the shot begins".
  - **Resolution: done** (2026-11-28), narrowed only.
    - **Fix:** "said: at once when the view drew the change (REDRAWN), else taken again first (STALE); and the wait for
      Designer's engine as the shot begins".

- [x] **TST-1052 · The Designer fake's docstring gives `usages` to the editor's graph, which never gets them** · `tests/unit/test_view3d_helpers.py:1092` · confirmed · found 2026-11-28 by a reviewer (Opus)
  - **Defect.** "the editor's graph `editor`, with `editor_outputs`, each output of `usages`": `Graph('editor',
    editor_outputs)` (`:1133`) passes none; only `find_graph`, for `graph=`'s graph, uses `usages`.
  - **Scenario.** A test of a no-usage editor graph written with `usages=()` relinks a baseColor graph.
  - **Fix.** Narrow only: the clause moved after "the graph `graph=` names with `outputs` outputs".
  - **Resolution: done** (2026-11-28), narrowed only.
    - **Fix:** "each of `usages`" moved after "the graph `graph=` names with `outputs` outputs".

- [x] **TST-1053 · Part of the engine fact's first check can't fail, and its docstring rests on it** · `tests/test_all_tools/editor_panels_and_fit/checks.py:1295` · confirmed · found 2026-11-28 by a reviewer (Opus)
  - **Defect.** `... and labels[-1:] == [''] and '' not in labels[:-1]`: the wait (`engine_runs.py:65`,
    `_until(lambda: label_now() == '', ...)`) ends at the first `''` it sees, so within it `''` can only come last;
    the sub-condition fails only if the one look before the busy render read `''`. The docstring's "empties at the
    run's end, not before" and the fact's name "to the run's end" rest on it.
  - **Scenario.** A later Designer empties the label between two phases of a run; the first check passes, and only a
    restart after the end would show it.
  - **Fix.** Narrow only: the sub-condition dropped; the bullet and the fact's name say what is checked: busy as the
    job after the edit begins, empty when the wait ends; the restart and the renders show the emptying was the run's
    end.
  - **Resolution: done** (2026-11-28), narrowed only.
    - **Fix:** `and '' not in labels[:-1]` dropped; the bullet "is empty when the wait for it ends; the restart and the
      renders below show that emptying was the run's end"; the fact renamed "... computes as the job after an edit
      begins, and is empty when its wait ends", its skip taking the same name. It passed live (6 of 6 with its
      neighbours).

- [x] **TST-1054 · `looks` is keyed by `str` where its siblings use the case's literal type** · `tests/test_all_tools/facts/checks.py:1330` · confirmed · follows TST-1045, generation 2 · found 2026-11-28 by a reviewer (Opus)
  - **Defect.** `looks: dict[str, list[tuple[str, str]]]`, where `names`, `options` and `printed` are
    `dict[OneOutputCase, ...]`.
  - **Scenario.** A mistyped case key goes unchecked by mypy.
  - **Fix.** `dict[OneOutputCase, list[tuple[str, str]]]`.
  - **Resolution: done** (2026-11-28).
    - **Fix:** `looks: dict[OneOutputCase, list[tuple[str, str]]]`.

- [x] **TST-1055 · The facts' docstring says a Save after a load writes no textures, where the materials still name them** · `tests/test_all_tools/facts/state_file.py:39-41` · measured · found 2026-11-28 by the runner (Sonnet)
  - **Defect.** "After a load ... a Save then writes none, and deletes the folder": the runner's probe saved after a
    load with no relink, and the materials still named METAL_GRAPH's textures (`default_metallic.png`,
    `default_baseColor.png`), the folder gone. The clearing load relies on those names (`_state_unlinked`).
  - **Scenario.** A maintainer drops the clearing load for a view that follows no graph, trusting "writes none"; the
    earlier graph's channels show under `graph=`.
  - **Fix.** Narrow: "a Save then writes no texture files, though the materials still name them, and deletes the
    folder (a runner's probe, 2026-11-28)".
  - **Resolution: done** (2026-11-28), narrowed only.
    - **Fix:** "a Save then writes no texture files, though the materials still name them, and deletes the folder (a
      runner's probe, 2026-11-28)".
  - Questioned by HLP-347 (2026-11-29)

- [x] **HLP-340 · The 2D shot's wait for the view's change rests on a time and on claims no check shows** · `mcp_server/designer_helpers/screenshots.py:174-180` · confirmed · found 2026-11-28 by three reviewers (Sonnet)
  - **Defect.**
    - While AGAIN stands, every late change measured (up to 0.35 s after the run) is in `changes` before
      `_until(lambda: bool(changes), CHANGE_2D, ...)`, so the wait changes no measured outcome; a run that changes
      nothing the 2D view shows waits CHANGE_2D whole. The module docstring says "The scene's MetaCall is the callback
      the shot waits on".
    - A MetaCall meaning a new image is unmeasured (only "a MetaCall before each `changed`", 6 of 6); "a run that
      changes nothing the 2D view shows brings no change" is unmeasured too.
    - No live check reaches the wait: Designer hidden, the image changed during the run (28 of 28).
    - `view.scene()` isn't checked for None; `_2d_computed`'s docstring "Without one (another version of Designer)"
      reads as the MetaCall where it means the view.
  - **Scenario.** A shot waits 1 s for a change that never comes; or a MetaCall from anything else ends the wait early.
  - **Fix.** After HLP-339's measurement:
    - if AGAIN goes, the MetaCall wait is the one for a late change: measure that a MetaCall without a new image
      doesn't come (on screen, the mouse over the 2D view during a run), and what a run that changes nothing brings;
      add a live check of a late change (`open_graph` of a graph never computed), seen failing without the wait;
      `view.scene()` measured with the 2D panel empty, None taken as no view; the user decides any timed wait left, as
      for AGAIN;
    - if AGAIN stays, drop the MetaCall wait and CHANGE_2D (KISS): the 2D wait is the label's, with AGAIN.
    - Either way, the docstrings say only what is measured.
  - **Resolution: done** (2026-11-28), by its Fix's second branch (AGAIN stays).
    - **Fix:** the MetaCall watch, CHANGE_2D and `_dock_view` dropped; the 2D wait is the engine's (`_Engine.idle`, the
      label plus AGAIN), AGAIN outlasting every late change measured (up to 0.35 s), as the waits.md entry says;
      `_graph_view` as before step 4. No other timed wait is left in the shots.
  - Questioned by AGT-135 (2026-11-28)
  - Note (2026-11-29): step 5, by the user's "do it now", replaced AGAIN by a drain of Designer's events to the
    dispatcher's `aboutToBlock` (36 of 36 gaps, 60 of 60 ends, under load); the panels' late changes keep a
    fixed tail, LATE_CHANGES (2 s, the user's choice), listed in waits.md.

- [x] **HLP-341 · The "still computing" lines still name an edit as the cause** · `mcp_server/designer_helpers/shot3d.py:142-145` · confirmed · follows HLP-337, generation 2 · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** STILL_COMPUTING ("from before an edit") and STILL_COMPUTING_2D (`screenshots.py:38-41`, "the image may be
    the one from before an edit"): `open_graph` of a graph never computed sets Designer computing too (HLP-337's probe).
  - **Scenario.** A run with no edit behind it outlasts the limit; the line names an edit.
  - **Fix.** Narrow only: "from before the run".
  - **Resolution: done** (2026-11-28), narrowed only.
    - **Test:** the unit tests' copies of the lines changed first: 5 tests failed, then passed.
    - **Fix:** the 3D line "...may show the material from before the run", the panel line "...may show the panel as it
      was before the run", each comment citing HLP-341.

- [x] **TST-1056 · The 2D fact checks less than its sentences say, and watches a scene the shot may not** · `tests/test_all_tools/editor_panels_and_fit/checks.py:1456` · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** The fact requires `calls[:1] != [0]` (any MetaCall since the snippet began) and `done_is_after`; it
    doesn't check "once in a run" or "just before each `changed`", and the at-rest `CALLS` it prints is read by
    nothing. `screenshots.py:19-20` says the self-test "re-measures the first two points". The snippet watches
    `findChildren(QGraphicsView)[0].scene()` where the shot takes `_dock_view` (the largest visible). The developer's
    stuck-black quirk (an edit during the run `open_graph` starts can leave the 2D view black through later runs, seen
    twice) is recorded nowhere.
  - **Scenario.** A reader takes the probe-only points for checked ones; a dock of two views makes the fact watch
    another scene.
  - **Fix.** Narrow: "re-measures that a MetaCall comes and the edited image follows"; the snippet through
    `_dock_view`; the quirk recorded as a probe's in `screenshots.py`. With HLP-340's outcome.
  - **Resolution: done** (2026-11-28).
    - **Fix:** the 2D fact claims what it checks (a grab as the job after an edit begins is the image from before it,
      the engine computing; a grab once the engine's wait ended is the edited image, identical to one at rest after),
      grabbing the dock, renamed `check_designers_2d_view_shows_an_edits_image_once_the_engines_wait_ended`; the
      stuck-black quirk recorded in `screenshots.py` as a probe's (twice). Both claims failed under a mutation (the
      grab with no wait, the busy grab after the run), then passed.

- [x] **TST-1057 · The self-test's snippets wait on absences whole: QUIET_2D and the gaps' tail** · `tests/test_all_tools/editor_panels_and_fit/engine_runs.py:109` · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** `at_rest_2d()` waits QUIET_2D (2 s) for a late change, taken whole when none comes, called at rest four
    times; GAPS waits a 2 s tail after the last emptying. `.claude/rules/waits.md` covers the tests too, and these
    aren't among the user's exceptions. The category grows by about a minute (an estimate), on the pool's critical
    path.
  - **Scenario.** Every run of `editor_panels_and_fit` waits about 10 s on absences, against the rule.
  - **Fix.** Skip the absence wait when the label reads empty at the snippet's start (no run, no late change); what
    remains goes with HLP-339's decision (a callback, or the user's exception).
  - **Resolution: done** (2026-11-28).
    - **Fix:** QUIET_2D and the 2D view's watch gone; `_AT_REST_2D` rests through `_Engine.idle` (no wait when the label
      is empty at its start, AGAIN after a run); the gap fact's tail waits AGAIN, not 2 s. The lead's decision: that
      tail is the user's AGAIN exception (the same 1 s, for the same gap); the waits.md entry is to name it.
  - Questioned by TST-1060 (2026-11-28)
  - Questioned by AGT-135 (2026-11-28)
  - Questioned by TST-1062 (2026-11-28)
  - Questioned by TST-1079 (2026-11-29)

- [x] **TST-1058 · The test of the panels that take no wait tries two of four, against a copied list** · `tests/unit/test_panel_shot.py:106-111` · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** `test_another_panel_waits_for_no_render` is parametrized over 'parameters' and 'explorer' only;
    'library' and 'console' are never tried, and COMPUTING is a copy of the code's tuple. Adding either to
    `screenshots.COMPUTING` passes every test.
  - **Scenario.** A change makes the library shot wait 30 s on a busy Designer; nothing fails.
  - **Fix.** Parametrize over `helpers.PANELS` less `helpers.COMPUTING` and '3d', the area from `_PANEL_AREAS`.
  - **Resolution: done** (2026-11-28).
    - **Test:** `test_every_other_panel_waits_for_no_render` takes `helpers.PANELS` less the test's measured list and
      '3d', each dock from `_PANEL_AREAS`, asserting the list isn't empty; with 'library' added to the code's COMPUTING
      (a temporary mutation) it failed ("AssertionError: library"), and passed reverted.

- [x] **TST-1059 · The graph check's guard rests on a thin margin that the panel's size sets** · `tests/test_all_tools/editor_panels_and_fit/checks.py:1346` · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** `edited == 0 and changed > 2 and said in lines`, shared by the shot checks: for the graph shot
    `changed` (the mean grey difference over the whole view) measured 2.80, steady; the edit changes about 7
    thumbnails of fixed size, so a larger graph panel lowers it under 2. Nothing in the self-test sets the window's
    size or layout. The guard only keeps the oracle from equalling an unchanged image: identical states measured 0.00
    (9 of 9).
  - **Scenario.** On a Designer with a larger saved layout, the graph check fails with nothing wrong.
  - **Fix.** A guard per panel: `changed > 0` for the graph shot (identical states measured 0); the others keep 2.
  - **Resolution: done** (2026-11-28).
    - **Fix:** `_check_edited(..., least=2.0)`, the graph shot passing `least=0.0` (2.80 to 2.82 grey levels measured,
      whole or at 700 px; two shots of one state 0.00); the graph check passed live (2.82).

- [x] **TST-1060 · The 2D shot check's docstring describes an oracle that no longer exists** · `tests/test_all_tools/editor_panels_and_fit/checks.py:1459-1461` · confirmed · follows TST-1057, generation 2 · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** "(the oracle, Designer waited for by the 2D fact's own reading)": since TST-1057, `_AT_REST_2D` waits
    through the tool's own `_Engine(mw).idle`, as `engine_runs.py`'s docstring says.
  - **Scenario.** A reader takes the oracle for one independent of the tool's wait.
  - **Fix.** Narrow only: "waited for by `engine_runs.at_rest_2d`, the tool's own wait (`_Engine.idle`)", as
    `panel_shots.py` says.
  - **Resolution: done** (2026-11-28), narrowed only.
    - **Fix:** "the oracle, Designer waited for by engine_runs.at_rest_2d, the tool's own wait, _Engine.idle".

- [x] **TST-1061 · ROADMAP item 83's Done record names the 3D shot's wait only** · `ROADMAP.md` (item 83) · confirmed · found 2026-11-28 by a reviewer (Sonnet)
  - **Defect.** The record describes the 3D shot; the '2d', 'window' and 'graph' shots' wait, the gap (HLP-338) and
    AGAIN, done in this branch (step 4), are in it nowhere.
  - **Scenario.** A reader of the Done record thinks the panel shots still show the content from before an edit.
  - **Fix.** One sentence in item 83's Done record: the '2d', 'window' and 'graph' shots wait too (screenshots.py),
    and the wait covers the gap between two passes (AGAIN, the user's exception).
  - **Resolution: done** (2026-11-28).
    - **Fix:** item 83's Done record: the '2d', 'window' and 'graph' shots wait too (`screenshots.py`), and the wait
      covers the gap between two passes (AGAIN, the user's exception; HLP-338, HLP-339).

- [x] **AGT-135 · The AGAIN entry and its comments say more, or less, than was measured** · `.claude/rules/waits.md:35-38` · confirmed · follows HLP-339, generation 3 · found 2026-11-28 by two reviewers (Sonnet)
  - **Defect.**
    - The entry names `engine.py` only, where the gap fact's tail (`engine_runs.GAPS`) waits AGAIN too; TST-1057's
      resolution says the entry is to name it.
    - "nothing measured tells that gap from a run's real end" (and AGAIN's comment in `engine.py`): the widget read
      alike at the emptying (33 of 33), but the stage before differed (a 2-step "Rendering outputs..." before a gap, a
      5-step "Rendering cache..." before an edit's end), set aside as a run `open_graph` starts ends from "Rendering
      outputs..." too.
    - "It covers the 2D view's change after a run's end too, up to 0.35 s measured", and `screenshots.py:23`, `:166`
      ("outlasted every late change measured"): the late changes were timed in 4 runs, their load not recorded, where
      AGAIN's own measure ran under load; "The user chose it" is for the gap.
  - **Scenario.** A reader takes the 2D cover for measured under load and chosen by the user, or the gap for
    indistinguishable by every reading.
  - **Fix.** Narrow only (generation 3): the gap fact named; "the progress widget read alike as the label emptied (33
    of 33); the stage before differed, but a run `open_graph` starts ends as a gap does"; the 2D cover "the late
    changes measured, 4 runs, up to 0.35 s, without load", the user's choice said of the gap.
\n
  - **Resolution: done** (2026-11-28), narrowed only (generation 3).
    - **Fix:** waits.md's entry names the gap fact's tail (`engine_runs.GAPS`); "The progress widget read alike as the
      label emptied, at a gap and at a run's end (33 of 33); the stage before differed, but a run `open_graph` starts
      ends as a gap does"; the user's choice said of that gap; the 2D cover "the late changes measured, 14 runs, up to
      0.35 s, without load (REVIEW.md HLP-340, TST-1062)"; AGAIN's comment in `engine.py` and `screenshots.py`'s two
      docstrings narrowed the same way.

- [x] **TST-1062 · The 2D fact's "before" grab can come before the 2D view's image, after re-opening VIEW3D_SLOW** · `tests/test_all_tools/editor_panels_and_fit/panel_shots.py` (`slow_in_editor`) · measured · follows TST-1057, generation 2 · found 2026-11-28 by a reviewer (Sonnet) and the developer (Opus)
  - **Defect.** `slow_in_editor` opens VIEW3D_SLOW and waits LABEL_IDLE (the label alone); since QUIET_2D is gone, the
    fact's `before` grab comes right after. The developer's probe (`probe2d_12.py`: the 2D dock grabbed every 50 ms
    for 2 s after `open_graph(VIEW3D_SLOW)` and LABEL_IDLE, 10 times): each re-open started a "Rendering outputs..."
    run (busy at once, 10 of 10), and the 2D view was black, its image coming 0.126 to 0.145 s after the label was
    idle, 10 of 10. Claim 1 (`busy == before`) passed so far only because the jobs between took longer than 0.15 s.
  - **Scenario.** Under load the jobs come faster than the late image; `before` is black, and the 2D fact fails with
    nothing wrong.
  - **Fix.** `slow_in_editor` waits with `engine_runs.at_rest_2d()` (the tool's own `_Engine.idle`, the label and
    AGAIN, which the user's exception says covers the 2D view's change after a run's end) in place of LABEL_IDLE; the
    2D checks run again.
  - **Resolution: done** (2026-11-28).
    - **Test:** the probe (`probe2d_12.py`) is the failing evidence; the 2D fact (both claims) and the 2D, window and
      graph shot checks passed live after the fix.
    - **Fix:** `slow_in_editor` waits with `engine_runs.at_rest_2d()` (`_Engine.idle`, the label and AGAIN) in place
      of LABEL_IDLE; `screenshots.py` records the late image after a re-open (0.13 to 0.15 s, 10 of 10).

- [x] **TST-1063 · The covered-window checks fail when Designer's main window opens maximized: macOS shrinks the test's cover to the same frame** · `tests/test_all_tools/editor_panels_and_fit/window_states.py` (`window()`) · measured · found 2026-11-28 by the runner (Sonnet)
  - **Defect.** The final check at 4e1db4c failed 10 covered-window checks, and 11 alone on a cleared screen, main's
    code failing the same: "AppKit's notifications come ... | ... uncovered=none ...", "3d with Designer's window
    covered: put on screen without taking focus | the plane moved 0.1693 of the view left, 0.1708 wanted", the window
    read `covered=False exposed=True order=cover,main,below` with the cover on screen. Step 6's developer measured
    (`probe_frames.py`, `probe_cover.py`, `probe_fix.py`, port 9971): Designer's main window now opens maximized
    (the shared preferences' `session.mainWindow.state` 1, written when the user's Designer quit after the Mac's
    restart), its frame the screen's visible frame; the cover asked 50 px larger on each side comes out at exactly the
    same frame, which macOS doesn't count as covering (`occlusionState` 8194, visible). With Designer's window not
    maximized, the same cover covered it. Low Power Mode, Stage Manager, separate Spaces and Reduce transparency off.
  - **Scenario.** A Designer last closed maximized makes every agent's Designer open maximized; the covered-window
    checks fail on every branch.
  - **Fix.** The checks', not the tool's: the cover keeps the frame asked.
  - **Resolution: done** (2026-11-29).
    - **Test:** a new designer fact, `check_a_cover_wider_than_the_screen_keeps_its_width_and_covers_designers_window`,
      failed before the fix for its reason (`WIDE asked=-50,2020 got=0,1920 covered=False`), then passed
      (`got=-50,2020 covered=True`); the 19 covered-window checks failed 11 of 19 before, passed 19 of 19 after.
    - **Cause:** macOS shrinks a titled window shown over a maximized one to its frame.
    - **Fix:** `window()` sets the geometry again once the window is shown and placed, for every window the checks
      make; the fact recorded in `window_states.py`'s docstring. The tool's covered-window handling is unchanged.
    - **Also covered:** the whole category in a long-reused Designer: every covered-window check passed; 4 others
      failed there ("2d right after an edit", 0.00 changed; "window right after an edit", 0.43; two in-front facts,
      PyCharm's window in the way) and passed rerun in a Designer just started (23 of 23).
  - Questioned by TST-1066 (2026-11-29)
  - Questioned by TST-1068 (2026-11-29)

- [x] **HLP-342 · The docs cite "step 5", which PLAN.md's deletion takes away, and say more than the checks re-measure** · `mcp_server/designer_helpers/screenshots.py:27` · confirmed · found 2026-11-29 by two reviewers (Sonnet)
  - **Defect.**
    - "(step 5's probes)" (`engine.py:41`), "by step 5's probes" (`screenshots.py:27`): no file says what step 5 is.
    - `screenshots.py:34-36`: "its shots of each panel right after an edit check the rest", where the 2D image after
      `open_graph` late in 37 of 42, nothing announcing it, and the 512 px placeholder are the probes' alone; "the run's
      end" means the label emptied at `:12` and the label empty with the main thread waiting at `:22`.
    - `views.py:213`: a shot that finds Designer computing waits "at most 30 s", where the '2d', 'window' and 'graph'
      shots add LATE_CHANGES (2 s) after a run they waited for.
  - **Scenario.** A reader can't find step 5, takes a probe's figure for a checked one, or expects 30 s at most.
  - **Fix.** Narrow only: "probes, 2026-11-29"; "re-measures the first point, the 2D fact and the thumbnails' lateness;
    the rest is the probes'"; "(the label emptied)" at `:12`; the tool's docstring with the tail.
  - **Resolution: done** (2026-11-29).
    - **Fix:** "probes, 2026-11-29" for "step 5's probes" (`engine.py`, `screenshots.py`); `screenshots.py`'s docstring
      says the self-test's shots of each panel right after an edit check that each is final once its wait ended, and
      that the rest is the probes' alone, with "(the label emptied)" at the first run's end; `screenshot_designer`'s
      docstring (`views.py`) says a '2d', 'graph' or 'window' shot waits 2 s more once the render is done. No doc
      outside REVIEW.md cites a step of PLAN.md.
    - **Test:** the docs tests, lint and types passed.
  - Questioned by SRV-287 (2026-11-29)

- [x] **AGT-136 · waits.md's LATE_CHANGES entry counts every open as late, where 37 of 42 were** · `.claude/rules/waits.md:37-38` · confirmed · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** "the 2D view's image after `open_graph` 34 to 616 ms after it (42 opens)": `screenshots.py:22-23` says late
    in 37 of 42; the range is the 37's.
  - **Scenario.** A reader takes the 616 ms the user's 2 s rests on for the worst of 42.
  - **Fix.** "(37 of 42 opens)".
  - **Resolution: done** (2026-11-29). `.claude/rules/waits.md` says "(37 of 42 opens)". The docs tests passed.

- [x] **TST-1064 · The waits test dates the LATE_CHANGES exception the day before the user chose it** · `tests/unit/test_waits.py:59` · confirmed · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** "(`.claude/rules/waits.md`; the user, 2026-11-28)": the user chose 2 s on 2026-11-29, as waits.md and
    `screenshots.py` say.
  - **Scenario.** A reader looks for the choice on the wrong day.
  - **Fix.** 2026-11-29.
  - **Resolution: done** (2026-11-29). `tests/unit/test_waits.py` dates the exception 2026-11-29; the test passed.

- [x] **TST-1065 · ROADMAP item 100's row proposes the marker step 5 measured not to work** · `ROADMAP.md` (item 100) · confirmed · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** The row keeps its fix "the 3D shot posts a marker ... so 'changed nothing' means no redraw asked for", its
    run-time prediction, and NO_RESTART among the open waits, then adds that a marker can't tell and NO_RESTART stays
    (the user's exception); its "Done in part ... (AGAIN)" names a wait never in its list, now gone.
  - **Scenario.** A reader of the row tries the marker again.
  - **Fix.** Drop the marker plan and its prediction, take NO_RESTART out of the open list (an exception in waits.md),
    and name the gap's wait without AGAIN; "probes, 2026-11-29" for "step 5".
  - **Resolution: done** (2026-11-29). Item 100's row drops the marker plan, its prediction ("the 3D categories should
    get faster", "the marker's probe gives the numbers") and NO_RESTART from its open waits. It says a marker posted
    after a step can't tell a step that changed nothing, so NO_RESTART and the retakes' wait are the user's exceptions
    in `.claude/rules/waits.md`, and names the gap's wait without AGAIN; "probes, 2026-11-29" for "step 5". The docs
    tests passed.
  - Questioned by TST-1071 (2026-11-29)

- [x] **TST-1066 · Step 6's docstring says every window keeps its frame, and the fact reads it too early to show it** · `tests/test_all_tools/editor_panels_and_fit/window_states.py:24-27` · confirmed · follows TST-1063, generation 2 · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** "each window the checks make gets its geometry again once shown, which keeps the left edge and the
    width asked": the fact exercises only `window(..., place=...)`; the covers made without `place` (IN_FRONT's,
    `EVENTS['cover']` and `['later']`, `_UNDER`'s) set the geometry right after `show()`, unmeasured. The fact's `got`
    is read before `until(mac.covered, ...)`, so a shrink after it isn't seen.
  - **Scenario.** A cover made without `place` stays shrunk over a maximized Designer; its check fails, or passes on
    z-order alone.
  - **Fix.** Within generation 2: read the cover's frame after the `until`; measure a cover without `place` over a
    maximized Designer (its frame at once and after a moment, `covered`); narrow the sentence to what holds, or make
    `window()` keep the frame for both.
  - **Resolution: done** (2026-11-29), within generation 2.
    - **Measured:** the developer's `probe_tst1066.py` (read by the lead), port 9981, 10 rounds of each kind over the
      maximized Designer window: a cover with `place` and one without kept the left edge and the width asked, 40 of 40
      frames read right after `window()` returned and once covered; a moment after showing, macOS moved the cover's
      top and height into the visible frame (18 of 20 read once covered); macOS said Designer's window covered, 20 of
      20.
    - **Fix:** `_WIDE` reads the cover's frame after `until(mac.covered)`; `window_states.py`'s docstring says what
      holds for both kinds, and the fact's comment and the check's docstring are narrowed to match.
    - **Test:** `test_the_wide_covers_frame_is_read_once_macos_says_designers_window_covered`
      (`tests/unit/test_selftest_window_states.py`) failed, then passed. The live fact passed
      (`WIDE asked=-50,2020 got=-50,2020 covered=True`), as it did before: the left edge and the width don't move after
      the wait, so the finding was real as a claim only.

- [x] **TST-1067 · The new fact takes the primary screen, not Designer's** · `tests/test_all_tools/editor_panels_and_fit/window_states.py:572` · confirmed · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** `QtWidgets.QApplication.primaryScreen().availableGeometry()`: with Designer's window on another display,
    the cover isn't over it and the fact fails for a reason not its own.
  - **Scenario.** A user with two displays runs the self-test, Designer on the second.
  - **Fix.** The screen of Designer's window (`mw.screen()`).
  - **Resolution: done** (2026-11-29). The fact takes the available frame of the screen Designer's window is on
    (`mw.window().screen()`); the live fact passed (TST-1066's run).
  - Questioned by TST-1074 (2026-11-29)

- [x] **HLP-344 · `_Engine.idle`'s docstring says False when the limit came first, where the label decides at the limit too** · `mcp_server/designer_helpers/engine.py:99-104` · confirmed · follows HLP-343, generation 2 · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** "Returns whether the run ended, False when the limit came first". The net's last drain is limited by
    `left()` (`:118`), and the label decides after it: a label empty as the limit ends a drain returns True. Before
    the cap, a drain past the limit returned False, which `test_a_run_of_designers_events_past_the_limit_is_no_runs_end`
    pinned. The round removed that test, and nothing says the new reading is meant.
  - **Scenario.** A reader takes a True at the net's end for a drain that ended by itself.
  - **Fix.** Within generation 2: "False when the limit came with the label busy", and the comment at `:118` saying
    the label decides at the net's end too.
  - **Resolution: done** (2026-11-29). `_Engine.idle`'s docstring says "False when the limit came with the label
    busy"; the comment over the drain says the label decides at the cap and at the limit's end alike. The docs tests,
    lint and types passed.

- [x] **AGT-137 · The cap's premise, gaps of 4 to 57 ms, isn't what the GPU Pathtracer on screen shows** · `.claude/rules/waits.md:46-48` · measured · follows HLP-343, generation 2 · found 2026-11-29 by two reviewers (Sonnet)
  - **Defect.**
    - waits.md's DRAIN_CAP entry: "at a gap the next pass had begun by then (36 of 36), at a run's end the label was
      still empty (60 of 60)". `engine.py:36-41` says these were measured with Designer hidden. The next sentence is
      about a view drawing on screen, so a reader takes them for on-screen figures.
    - "The gaps lasted 4 to 57 ms under load" (also the cap's comment, `engine.py:78`) blends two hidden measures:
      4 to 37 ms (`engine.py:29`, 2026-11-28) and 5 to 57 ms under load (`:38-41`).
    - Where the cap applies, the gaps are longer. A runner's probe (`probe_gap_gpu/probe.py`, read by the lead; port
      9991, the GPU Pathtracer drawing on screen, Designer's window transparent in front; two Designers running
      categories and six busy processes, load average 7 to 12.5): 10 pairs of edits back to back, one gap each, 0.019
      to 0.158 s in 7 and 3.38 to 3.51 s in 3. Through each long gap Designer's main thread ran one event, so the drain
      (limit 1 s) ran 3.4 to 5 s and returned only after it, and the label then read the next pass busy. `idle(30.0)`
      returned at the last pass's end in 15 of 15 (10 pairs, 5 single edits): no miss.
  - **Scenario.** A reader takes the cap as covering gaps of tens of ms, and the drain's limit as a deadline, where
    it holds only between events.
  - **Fix.** Within generation 2: "Designer hidden" for the 36, the 60 and the gaps, "5 to 57 ms under load"; the GPU
    Pathtracer's gaps on screen and why the cap holds through them (one event, the drain's limit checked between
    events), in `engine.py`'s docstring, the cap's comment and waits.md.
  - **Resolution: done** (2026-11-29).
    - **Fix:** `engine.py`'s docstring, in its GPU Pathtracer bullet, gives the probe's gaps on screen once, with its
      conditions: 0.019 to 0.158 s in 7 of 10, 3.38 to 3.51 s in 3, Designer's main thread running one event through
      each long one. The drain's limit is checked between events: in each of the 10 pairs the first drain, limited to
      1 s, ran 3.4 to 4.0 s and returned with the label busy, and `idle(30.0)` returned at the last pass's end in 15 of
      15. The cap's comment and waits.md's DRAIN_CAP entry say "With Designer hidden" for the 36 of 36, the 60 of 60
      and the gaps, "5 to 57 ms under load", and point to the docstring for the GPU Pathtracer.
    - **Figures:** the entry's "ran 3.4 to 5 s" through the 3 long gaps was wrong. The first drain's durations in
      `probe_gap_gpu/results.txt` are 3.386 to 4.042 s, in all 10 pairs, the short gaps' included; 4.965 was an end
      time. The developer found it, and the lead checked it from the file.
    - **Also covered:** no other file outside REVIEW.md and PLAN.md cites "4 to 57", "36 of 36" or "60 of 60".
    - **Test:** the docs tests passed.
  - Questioned by AGT-138 (2026-11-29)

- [x] **TST-1069 · The waits guard calls the drain's limit a safety net, where DRAIN_CAP is a time the user chose** · `tests/unit/test_waits.py:52-55` · confirmed · follows HLP-343, generation 2 · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** `'the limits of _until and _drained, safety nets'`, the reason `waits.py`'s
    `end.start(int(limit * 1000)` stays: `_drained`'s limit is DRAIN_CAP too, and `_until`'s NO_RESTART
    (`frames3d.py`), both the user's exceptions in waits.md. The guard lists each wait with the reason it stays.
  - **Scenario.** A reader of the guard takes both for safety nets.
  - **Fix.** "the limits of _until and _drained: safety nets, and the times the user chose that are passed as one
    (NO_RESTART, DRAIN_CAP: `.claude/rules/waits.md`)".
  - **Resolution: done** (2026-11-29). The guard's reason reads "the limits of _until and _drained: safety nets, and
    the times the user chose that are passed as one (NO_RESTART, DRAIN_CAP: `.claude/rules/waits.md`)";
    `test_waits.py` passed.

- [x] **SRV-287 · The shot tool's "2 s more" is tied by no test to LATE_CHANGES** · `mcp_server/server_tools/views.py:213-215` · confirmed · follows HLP-342, generation 2 · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** "Once the render is done, a '2d', 'graph' or 'window' shot waits 2 s more": `test_panel_shot.py:106`
    pins `LATE_CHANGES == 2.0`, but nothing ties the docstring to it. `test_shot3d.py:1351-1353` ties the same
    docstring's 30 s and 60 s to ENGINE_LIMIT.
  - **Scenario.** A change of LATE_CHANGES leaves the tool's description saying 2 s.
  - **Fix.** A check beside ENGINE_LIMIT's that the docstring says `waits %g s more` % LATE_CHANGES.
  - **Resolution: done** (2026-11-29).
    - **Test:** `test_the_shot_tool_says_the_panels_wait_after_designers_render` (`tests/unit/test_shot3d.py`):
      `screenshot_designer`'s docstring, whitespace collapsed, says "'window' shot waits %g s more" % LATE_CHANGES.
      Called with LATE_CHANGES 3.0 it failed, with 2.0 it passed (a scratch script).

- [x] **TST-1070 · TST-1068's resolution names a cause its own figures rule out, and calls it done with no fix** · `REVIEW.md` (TST-1068) · confirmed · follows TST-1068, generation 3 · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.**
    - "Cause: the waits in place when step 6's run failed, AGAIN's 1 s, which also covered the panels' late changes
      (... up to 616 ms ...)": AGAIN waited 1 s after the emptying at every run's end (HLP-339), so it covered the
      616 ms. The failure read 0.00 changed, the stuck-black kind `screenshots.py` records as unexplained.
    - Nothing was changed for it, and the old code wasn't rerun: 0 of 22 on the new code shows only that it didn't
      recur. That is not reproducible, the cause unknown.
    - "both shots read 0.00 grey levels" doesn't say it is the difference from the oracle at rest; the failure's 0.00
      was the change.
    - "already in ROADMAP.md's 'Tests that failed at random'" holds for the qt-minimized shot only. The two click and
      window-under facts ("a window in the way in each of 3 tries") are in no row.
  - **Scenario.** A reader takes the stuck-black 2D view for explained and fixed.
  - **Fix.** Generation 3, narrowing only: a note under TST-1068 saying all of the above.
  - **Resolution: done** (2026-11-29), within generation 3: a note under TST-1068 says it is not reproducible, its
    cause unknown, what the 0.00 measures, and that only the qt-minimized shot is in ROADMAP.md's random list.

- [x] **TST-1071 · ROADMAP item 83's row names AGAIN as the user's exception, and item 100's leaves out DRAIN_CAP** · `ROADMAP.md` (items 83 and 100) · confirmed · follows TST-1065, generation 2 · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** Item 83: "the wait covers the gap between two passes ... (`AGAIN`, the user's exception in
    `.claude/rules/waits.md`; ...)": AGAIN is gone, and waits.md says only "It was AGAIN before". Item 100's "Done in
    part: the engine's wait for the gap ... ends on Designer's main thread waiting for events": with a view that
    keeps drawing on screen it ends at DRAIN_CAP, the user's exception, as the row names NO_RESTART's.
  - **Scenario.** A reader looks for AGAIN in waits.md, or takes the gap's wait as free of any time.
  - **Fix.** Item 83: the drain, at most DRAIN_CAP (waits.md). Item 100: "or at DRAIN_CAP, 1 s, the user's exception
    in waits.md".
  - **Resolution: done** (2026-11-29). Item 83's row names the drain of Designer's events, at most `DRAIN_CAP`
    (`.claude/rules/waits.md`), for AGAIN; item 100's says the gap's wait ends on the main thread "or at `DRAIN_CAP`,
    1 s, the user's exception". The docs tests passed.
  - Questioned by TST-1075 (2026-11-29)

- [x] **TST-1072 · The GPU check's renderer verdicts match the renderer's name anywhere in the output, an error's included** · `tests/test_all_tools/editor_panels_and_fit/checks.py:1629-1633` · confirmed · follows HLP-343, generation 2 · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** `GPU in renderer and RASTERIZER in back` look for the names anywhere in the call's text, and
    `_menu_action` raises "the 3D view's %s has no %r", which names the entry. The drains' verdict, each limit at most
    1 s, holds with the cap on any renderer. So a Renderer menu without the GPU Pathtracer passes the check on the
    Rasterizer, while its name and docstring say the GPU Pathtracer draws.
  - **Scenario.** A Designer whose menu lacks the GPU Pathtracer: the check passes without the case it is for.
  - **Fix.** Within generation 2: read the RENDERER= title (`read_value`), and require it to end with
    " - GPU Pathtracer", then " - Rasterizer". The docstring says what the verdict shows: the GPU Pathtracer set, and
    each drain limited to the cap. Seen failing on a renderer the menu lacks, then passing.
  - **Resolution: done** (2026-11-29).
    - **Fix:** the check reads both renderer calls' `RENDERER=` titles with `read_value`, and requires the first to
      end with " - GPU Pathtracer" and the put-back's with " - Rasterizer". Its docstring lists what the verdict
      checks.
    - **Test:** a scratch variant (port 9981) with the renderer's name swapped for one the menu lacks: the old check
      passed (`... has no 'No Such Renderer'`, DRAINS `[1.0]`), the new failed; the check as committed passed in the
      same run (`'Plane - GPU Pathtracer', then 'Plane - Rasterizer'`).
    - **Also covered:** `set_renderer` has no other callers; the facts' renderer verdicts compare exact values.

- [x] **TST-1073 · HLP-343's record says the main thread never blocks, and counts 7 failing cases where 4 are left** · `REVIEW.md` (HLP-343) · confirmed · follows HLP-343, generation 2 · found 2026-11-29 by two reviewers (Sonnet)
  - **Defect.** HLP-343's Defect, "so the main thread never blocks", and the unit test's comment
    (`tests/unit/test_engine.py:115`), "the main thread never waited for events": the entry's own measure is a drain
    reaching its 10 s limit in 3 of 5. The resolution's "The 7 new or changed cases failed on the old code": the
    cleanup dropped a 2×2 test among them. The 4 left in `test_engine.py` (the wait test's 3 and the limits test) fail
    on the old code by reading. `test_frames3d.py`'s changed test can't.
  - **Scenario.** A reader takes the GPU case as every edit's, or counts guards that are gone.
  - **Fix.** A note under HLP-343; the comment says "didn't wait for events in 3 of 5".
  - **Resolution: done** (2026-11-29): a note under HLP-343, and `test_engine.py`'s comment says "the main thread
    didn't wait for events in 3 of 5".

- [x] **TST-1074 · window_states' comment reads as if the cover's frame were the primary screen's** · `tests/test_all_tools/editor_panels_and_fit/window_states.py:573` · confirmed · follows TST-1067, generation 2 · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** "(REVIEW.md TST-1067: the primary screen's)", right after "the screen Designer's window is on".
  - **Scenario.** A reader takes the code to use the primary screen.
  - **Fix.** "(REVIEW.md TST-1067: it was the primary screen's)".
  - **Resolution: done** (2026-11-29). The comment reads "(REVIEW.md TST-1067: it was the primary screen's)".

- [x] **AGT-138 · The docs call DRAIN_CAP a bound on the drain's time, where the probe's drains ran up to 4 s against it** · `.claude/rules/waits.md:43` · measured · follows AGT-137, generation 3 · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.**
    - "DRAIN_CAP, the 1 s at most the engine's wait runs Designer's events" (waits.md:43), "DRAIN_CAP at most"
      (`engine.py:67`), "s at most the wait runs Designer's events" (`engine.py:83`), `_drained`'s "At most `limit` s"
      (`waits.py:97`), and ROADMAP.md item 83's "at most `DRAIN_CAP`".
    - The probe's drains, each limited to 1.0, ran 3.386 to 4.042 s (the first drain of each of the 10 pairs) and
      1.372 s (a single edit's), because the limit is checked between events (`probe_gap_gpu/results.txt`, read by the
      lead).
    - "Through each long gap, Designer's main thread ran one event" (`engine.py:50`) is inferred from the drains'
      times. The probe logged no event.
  - **Scenario.** A reader takes each drain as 1 s at most, where one lasted 4 s.
  - **Fix.** Generation 3, narrowing only: "a limit of 1 s, checked between events" for "at most", and "held the
    drain's loop" for "ran one event".
  - **Resolution: done** (2026-11-29), within generation 3. waits.md's DRAIN_CAP entry, the cap's comment and
    `engine.py`'s docstring call it "a limit of 1 s, checked between events"; `_drained`'s docstring says a timer
    checks its limit between events, so an event still running at the limit ends first; the GPU Pathtracer's bullet
    says Designer's main thread "held the drain's loop". **Also covered:** waits.md's LATE_CHANGES entry ("or at
    DRAIN_CAP" for "within DRAIN_CAP"), and two comments in `tests/unit/test_engine.py`. The docs tests, lint and types
    passed, with the unit tests that read the changed files.

- [x] **TST-1075 · ROADMAP item 83's row dates the drain to step 4, 2026-11-28** · `ROADMAP.md` (item 83) · confirmed · follows TST-1071, generation 3 · found 2026-11-29 by a reviewer (Sonnet)
  - **Defect.** "Step 4 of the same branch (2026-11-28): ... the wait covers the gap between two passes ... (the drain
    of Designer's events, at most `DRAIN_CAP`: ...)": step 4's wait was AGAIN, and the drain came on 2026-11-29
    (HLP-339's note).
  - **Scenario.** A reader dates the drain a day early.
  - **Fix.** Generation 3, narrowing only: drop the drain's clause, leaving "(REVIEW.md HLP-338, HLP-339)".
  - **Resolution: done** (2026-11-29), within generation 3. Item 83's row ends "(REVIEW.md HLP-338, HLP-339)". The
    docs tests passed.

- [x] **HLP-345 · After Designer's run, an on-screen 3D shot waits NO_RESTART for a restart that came before it began or won't come** · `mcp_server/designer_helpers/shot3d.py:385-388` · confirmed · found 2026-11-29 by two reviewers (Opus)
  - **Defect.**
    - `_computed` waits `_Frames.settled(mark)` on screen once `engine.idle` returns, and `settled` first waits "at
      most NO_RESTART" for a restart since the mark (`frames3d.py:333-356`).
    - `frames3d.py`'s docstring (`:50-52`) records the restart during the run's "Rendering cache...", 0.78 to 1.65 s
      before its end, back at 8 within 0.18 s after it, and no restart in the 2 s after (43 of 43). So when the shot
      began after the restart, or the run restarts nothing the view shows (an edit of another graph, `open_graph`),
      the wait runs its whole 1 s for a restart that doesn't come, then takes the run as one that changed nothing.
    - In the first case the render is right only because the count, still climbing, is back at 8 within that 1 s: a
      margin after a state. waits.md lists NO_RESTART as the user's exception for a step of the 3D view's set-up and
      the retakes only, and frames3d.py's comment names only those.
  - **Scenario.** Designer on screen, a shot right after an edit that began late in the run, or after an edit of a
    graph the view doesn't show: 1 s more, and under heavier load a render mid-accumulation.
  - **Fix.** After the run, wait on the paints for the restart's settle or for the count at rest, SETTLE_LIMIT as the
    net, without NO_RESTART: an idle view then adds nothing. Test first: unit tests, and a live check of a shot after
    an edit that restarts nothing on screen, seen failing then passing. If the count can't tell, list this use in
    waits.md as the user's exception, the user asked first.
  - **Resolution: done** (2026-11-29).
    - **Measured:** the developer's probe (port 9981, Designer's window transparent in front, VIEW3D_SLOW on the view,
      no extra load): at the end of `_Engine.idle(30)` the count read 8 in 13 of 13, and each render matched one at
      rest later (0.00). A shot begun before the run's restart: the old wait ended at once (5 of 5). Begun after it:
      it ran its whole NO_RESTART, 0.95 to 1.05 s (5 of 5). An edit the view doesn't show (VIEW3D_SLOW edited,
      VIEW3D_PLAIN on the view, the label busy 6.6 s, no restart): 0.95 s (3 of 3). No restart in the 2 s after, 13 of
      13.
    - **Fix:** `_Frames.rested()` (`frames3d.py`) waits on the paints for the count at rest, SETTLE_LIMIT as the net,
      and returns at once at rest or off screen; with no count shown it waits for two renders alike.
      `shot3d._computed` waits it after the run, with no mark and no NO_RESTART. `frames3d.py`'s docstring records the
      measures; ROADMAP.md item 83 names `_Frames.rested`.
    - **Test:** unit tests (`tests/unit/test_frames3d.py`: at rest, counting back, gone off screen, off screen, held
      below 8; and two renders alike with no count) failed on the old code with limits `[1.0]` and `[1.0, 3.0]`, then
      passed. Live check `check_a_3d_shot_after_an_edit_the_view_doesnt_show_waits_for_no_restart`, with a spy on the
      frames' waits (`engine_runs.computed_shot`): on the old code `[(1.0, False)]`, failed; on the new `[(3.0, True)]`,
      the render 0.00 from one at rest, passed.
    - **Under load** (two Designers looping categories, six busy processes, load average 8.6 to 11.8): 5 rounds of the
      after-edit 3D check, the two-edit check and the new check, 14 of 15 passed. The two-edit check's round 5 read its
      renders at two sizes ("nan"), its shot 0.00 from its oracle; rerun 8 times under the same load, 8 of 8 passed
      (the next round's log, Not verified).
  - Questioned by TST-1080 (2026-11-29)
  - Questioned by TST-1081 (2026-11-29)
  - Questioned by TST-1082 (2026-11-29)
  - Questioned by HLP-350 (2026-11-29)

- [x] **HLP-346 · A panel shot picks its widget before the wait and reads the editor's graph after it** · `mcp_server/designer_helpers/screenshots.py:214-222` · confirmed · found 2026-11-29 by a reviewer (Opus)
  - **Defect.** `widget = docks[0]` and `widget = _graph_view(mw) or widget` run, then `_computed_shown` (up to 30 s and
    LATE_CHANGES), then `widget.grab()` and `_ui().getCurrentGraph()`. Before the branch nothing ran between the lookup
    and the grab.
  - **Scenario.** During the wait the user switches the graph tab in their Designer: the image is of the view picked
    before, the line names the new graph. A tab closed meanwhile makes `grab()` raise on a deleted object.
  - **Fix.** Keep the hidden-panel refusal first, then wait, then pick the widget.
  - **Resolution: done** (2026-11-29). `screenshots._panel_widget` picks the panel (on `_visible_dock`) before the
    wait, so the refusals come first, and again once a shot waited. `test_a_shot_finding_designer_computing_picks_its_panel_once_the_wait_has_ended`
    (`tests/unit/test_panel_shot.py`, '2d' and 'graph') failed with `['before the wait'] == ['after the wait']`, then
    passed.

- [x] **HLP-347 · Two more copies of the claim TST-1055 narrowed, that a Save after a load writes no textures** · `mcp_server/designer_helpers/scene3d.py:80` · confirmed · follows TST-1055, generation 2 · found 2026-11-29 by a reviewer (Opus)
  - **Defect.** "a Save then writes no textures and deletes their folder" (`scene3d.py:80`) and "a Save after it writes
    none and deletes their folder" (`tests/test_all_tools/facts/checks.py:1964-1966`). TST-1055 narrowed
    `facts/state_file.py:39-41` to "writes no texture files, though the materials still name them", from a runner's
    probe, and left these.
  - **Scenario.** A maintainer of the clearing load reads `scene3d.py` and drops it for a view that follows no graph.
  - **Fix.** Within generation 2: both narrowed as `state_file.py` was.
  - **Resolution: done** (2026-11-29), within generation 2. `scene3d.py:80` and the facts check's docstring say a Save
    writes no texture files, though the materials still name them, as `facts/state_file.py` does. The docs tests
    passed.

- [x] **SRV-288 · The shoot-again advice dropped the material, which the engine wait doesn't cover** · `mcp_server/server_tools/views.py:216-217` · confirmed · found 2026-11-29 by a reviewer (Opus)
  - **Defect.** "A 3D shot that doesn't show what the call set (the mesh, the view) may be the view's last frame too":
    main had "(the mesh, the view, the material)". The engine wait covers a run found as the shot begins, not what the
    call sets: `graph=`'s material. The step's text drops the advice only "where the wait makes it untrue", and the
    case of about 20 s stays not targeted, its cause unknown (ROADMAP.md item 83).
  - **Scenario.** A `graph=` shot shows the mesh without the graph's material; the agent isn't told to shoot again.
  - **Fix.** "the material" back.
  - **Resolution: done** (2026-11-29). "(the mesh, the view, the material)" is back; `test_server.py` passed.

- [x] **TST-1076 · The drain's unit test doesn't show its limit is set before its loop runs** · `tests/unit/test_frames3d.py:260-279` · confirmed · found 2026-11-29 by a reviewer (Opus)
  - **Defect.** The test asserts the timer's `start(2500)`, the connections and one `loop.exec()`, but not their order.
    `end.start(...)` moved after `loop.exec()` passes it. The engine's tests fake `_drained`, the GPU check's spy records
    the limit passed, not the drain's length, and the gap fact drains hidden, where aboutToBlock ends it: so an
    unbounded drain under the GPU Pathtracer (HLP-343) would come back with every check passing.
  - **Scenario.** A refactor of `_drained` starts the timer after the loop.
  - **Fix.** A `loop.exec.side_effect` asserting the timer started and aboutToBlock connected when the loop runs.
  - **Resolution: done** (2026-11-29). The drain's test checks, as the loop runs, that the timer started and both
    signals were connected. With the timer started after the loop it failed ("Expected 'start' to be called once.
    Called 0 times."), then passed.

- [x] **TST-1077 · The engine's "waits for nothing" tests fake `_until` alone, not the drain** · `tests/unit/test_engine.py:71-88` · confirmed · found 2026-11-29 by a reviewer (Opus)
  - **Defect.** The three tests set `vars(helpers)['_until'] = no_wait`; `_drained`, the second wait step 5 added, runs on
    the PySide6 MagicMock as a no-op, so a drain on the idle path passes them.
  - **Scenario.** `idle` drains before reading the label: the three tests still pass, against their names and the user's
    "adding nothing when Designer is idle".
  - **Fix.** A `_drained` fake that fails the test if called, in those three.
  - **Resolution: done** (2026-11-29). `waits_for_nothing()` fakes `_until` and a `_drained` that fails the test if
    called, in the three idle tests. With a drain before the label's read, the three failed, then passed.

- [x] **TST-1078 · The times the user chose on 2026-11-29 aren't all pinned: NO_RESTART's value, and the rule's four new exceptions** · `tests/unit/test_guide.py:1099-1116` · confirmed · found 2026-11-29 by a reviewer (Opus)
  - **Defect.** `LATE_CHANGES == 2.0` (`test_panel_shot.py:106`) and `DRAIN_CAP == 1.0` (`test_engine.py:141`) are
    pinned; NO_RESTART, the user's "Keep 1 s, list them", is used only by name. `test_the_wait_rule_names_its_exceptions`
    pins the three exceptions of 2026-11-20, not the four waits.md gained on 2026-11-29 (LATE_CHANGES, DRAIN_CAP,
    NO_RESTART, the retakes' frame wait).
  - **Scenario.** NO_RESTART tuned to 0.5 s, or a rewrite of waits.md dropping an exception: every test passes.
  - **Fix.** `NO_RESTART == 1.0` pinned with the user's choice cited, and the four entries' names in the rule's test.
  - **Resolution: done** (2026-11-29). `NO_RESTART == 1.0` is pinned in `test_frames3d.py`, citing the user's "Keep 1 s,
    list them"; `test_the_wait_rule_names_its_exceptions` checks the four entries of 2026-11-29 and their dates. Each
    failed on its mutant (NO_RESTART 0.5, the NO_RESTART entry dropped, the retakes' date dropped), then passed.
  - Questioned by TST-1084 (2026-11-29)

- [x] **TST-1079 · The self-test's 3D "at rest" snippet waits NO_RESTART's whole 1 s when Designer is already at rest** · `tests/test_all_tools/editor_panels_and_fit/engine_runs.py:38-52` · confirmed · follows TST-1057, generation 2 · found 2026-11-29 by a reviewer (Opus)
  - **Defect.** `_AT_REST` calls `frames.settled(start)` after the label's wait, "none within its NO_RESTART, the view at
    rest", as its comment says. Its 7 callers (`checks.py:1281`, `:1289`, `:1368`, `:1372`, `:1387`, `:1586`, `:1591`)
    run it with the label already empty, so each waits 1 s for a restart that doesn't come: a limit as the time the
    wait takes, against `.claude/rules/waits.md`. TST-1057's fix skipped that wait only in the 2D rest.
  - **Scenario.** About 7 s more per run of `editor_panels_and_fit`, the pool's longest category; no verdict changes.
  - **Fix.** Within generation 2: `frames.settled(start)` only when the label was busy as the snippet began, the
    `_on_screen` look waiting for the view at rest otherwise.
  - **Resolution: done** (2026-11-29), within generation 2. `_AT_REST` settles only when the label was busy as the
    snippet began. Its 7 callers' checks, with the GPU check and the new HLP-345 check, passed 9 of 9 in a scratch run.

- [x] **TST-1080 · HLP-345's live check doesn't verify Designer's window was on screen, the case it is for** · `tests/test_all_tools/editor_panels_and_fit/checks.py:1674-1681` · confirmed · follows HLP-345, generation 2 · found 2026-11-29 by a reviewer (Opus)
  - **Defect.** The verdict reads the spy's `(limit, came)` (`engine_runs.py:171-191`), and `rested()` ends at once,
    True, off screen. `window_states.put` doesn't fail at its limit, and the check ignores its state. With the window
    left unexposed (HLP-145 saw a hidden Designer so shown left unexposed in 3 of 14), the check passes without the
    on-screen wait it is for.
  - **Scenario.** A regression of the on-screen wait passes in a run where the window isn't exposed.
  - **Fix.** Within generation 2: each spy entry records `frames.off_screen()` as its wait ends, and the check
    requires False.
  - **Resolution: done** (2026-11-29), within generation 2. The spy records `(limit, came, frames.off_screen())` as each
    wait ends, and the check requires every entry to end with `(True, False)`. A scratch variant with
    `window_states.put` a no-op, Designer hidden through the wait: passed before the fix (`[(3.0, True)]`), failed after
    it (`[(3.0, True, True)]`); the check as committed passed in the same run (`[(3.0, True, False)]`, 0.00).

- [x] **TST-1081 · The unit tests' `Frames` fake keeps an `off` that nothing passes since HLP-345's fix** · `tests/unit/test_shot3d.py:172-178` · confirmed · follows HLP-345, generation 2 · found 2026-11-29 by a reviewer (Opus)
  - **Defect.** No `Frames(...)` passes `off` now, so `off_screen()` always returns False. The docstring ("`off`:
    whether the view is off screen before the shot puts the window on screen") and the comment at `off_screen`
    (`:233`) describe a read `_computed` no longer makes.
  - **Scenario.** A maintainer writes `Frames(off=True)` expecting the wait after the run skipped.
  - **Fix.** Within generation 2: drop `off`, or narrow its text.
  - **Resolution: done** (2026-11-29), within generation 2. The `Frames` fake has no `off`; `off_screen()` stays for
    `_Screen._bring`'s read after its look, and returns False, commented so. `test_shot3d.py` passed.
  - Questioned by TST-1083 (2026-11-29)

- [x] **TST-1083 · The `Frames` fake still has a `settled()` nothing calls since HLP-345's fix** · `tests/unit/test_shot3d.py:219-221` · confirmed · follows TST-1081, generation 3 · found 2026-11-29 by a reviewer (Opus)
  - **Defect.** `shot3d.py` no longer calls `frames.settled`; 'settled since' appears nowhere else in `tests/unit`. The
    docstring's "`settles`: what settled() and rested() say" describes a call `shoot_3d` doesn't make.
  - **Scenario.** A test sets `settles=False` for a set-up step's settle and passes without testing it.
  - **Fix.** Generation 3, narrowing only: `settled()` dropped, the docstring narrowed to `rested()`.
  - **Resolution: done** (2026-11-29), within generation 3. `settled()` is gone from the `Frames` fake, its docstring
    naming `rested()` only; `test_shot3d.py` passed.

- [x] **TST-1084 · `_Frames.next_frame` has no unit test, so the retakes' 1 s isn't pinned** · `mcp_server/designer_helpers/frames3d.py:299-305` · confirmed · follows TST-1078, generation 2 · found 2026-11-29 by a reviewer (Opus)
  - **Defect.** TST-1078 pinned `NO_RESTART == 1.0` and waits.md's retakes entry ("`_Frames.next_frame`, NO_RESTART as
    its limit"), but no unit test runs the real `next_frame`: its limit and its return at once off screen are unpinned
    (`grep next_frame tests/unit` finds only `test_shot3d.py`'s fake).
  - **Scenario.** A refactor gives it SETTLE_LIMIT: each STALE retake waits 3 s, the user's "Keep 1 s, list them"
    changed, every test passing.
  - **Fix.** Within generation 2: a test on `_frames_counting`: on screen with no paint coming, False with
    `limits == [NO_RESTART]`; a paint coming, True; off screen, False at once.
  - **Resolution: done** (2026-11-29), within generation 2.
    `test_a_retake_waits_for_the_views_next_frame_at_most_no_restart` (`tests/unit/test_frames3d.py`): on screen with no
    frame, False and `[NO_RESTART]`; a frame coming, True; off screen, False and `[]`. Its mutants failed (SETTLE_LIMIT
    as the limit: `[3.0] == [1.0]`; no early return off screen: `[1.0] == []`), then it passed.

- [x] **TST-1085 · `test_frames3d.py`'s docstring says the shot's waits are never a fixed time** · `tests/unit/test_frames3d.py:1-4` · confirmed · found 2026-11-29 by a reviewer (Opus)
  - **Defect.** "never a fixed time (`.claude/rules/waits.md`)": NO_RESTART and the retakes' frame wait are fixed
    times, the user's exceptions in waits.md, and the same file pins NO_RESTART as the user's choice.
  - **Scenario.** A maintainer takes NO_RESTART for a breach of the rule the file says it guards.
  - **Fix.** "never a fixed time but the user's exceptions in `.claude/rules/waits.md`".
  - **Resolution: done** (2026-11-29). The docstring reads "never a fixed time but the user's exceptions in
    `.claude/rules/waits.md`".

- [x] **HLP-349 · open_graph's new wait comes after most opens of a real graph, where its docs and the user's choice say opens of a graph computed already add nothing** · `mcp_server/designer_helpers/editor.py:270` · confirmed · follows HLP-348, generation 2 · found 2026-11-29 by a reviewer (Opus)
  - **Defect.** `open_graph`'s docstring: "An open that only cooked, a graph computed already or a fast one, adds
    nothing". The measures say a re-open of a graph Designer runs again renders: the category's graph re-opened read a
    render stage and ended within the open (`engine.py:65-66`; the new live check rests on its `[2.0]`), and VIEW3D_SLOW
    re-opened ran again, 10 of 10 (`screenshots.py`). Only VIEW3D_PLAIN and the 256 px graphs cooked alone. So the 2 s
    comes after most opens of a real material, re-opens included, whenever the render ends within the open; the user
    chose the wait on the premise, in the lead's option, that opens of a graph already computed add nothing.
    `screenshot_designer`'s docstring (`views.py:380`), "After an open during which Designer rendered the graph, it
    waits 2 s more", leaves out that the render must have ended by the open's end.
  - **Scenario.** An agent's opens of real graphs each take 2 s more than the user chose to pay.
  - **Fix.** By the user's choice once told (2026-11-29, "Record it only (Recommended)"): the wait comes out of
    `open_graph` (`_Engine.rendered`, the open's watch, their tests and live check). `screenshots.py`'s module
    docstring and waits.md's LATE_CHANGES entry say the 2 s covers only a render the shot finds, with HLP-348's measure:
    a 2D shot right after an open that waited out its render showed the previous graph's image 1 of 39 under load, 0 of
    52 without.
  - **Resolution: done** (2026-11-29), by the user's choice. `open_graph`'s watch and wait, `_Engine.rendered` and
    `RENDERING`, their unit tests, the live check and its spy, the STAYS entry and the docstring sentences are gone:
    `editor.py`, `views.py`, `test_waits.py` and waits.md's sentence are as before HLP-348's wait. `screenshots.py`'s
    module docstring and waits.md's LATE_CHANGES entry say the 2 s covers only a run the shot finds, with HLP-348's
    measure; `engine.py`'s docstring keeps what was measured of opens, and why the label can't drive such a wait. The
    tests of the code it touches passed before (150) and after (2102, with the files that read the changed sources, the
    docs tests, lint and types); the category's touched checks passed 16 of 16 in a scratch run.
  - Questioned by TST-1087 (2026-11-29)

- [x] **HLP-350 · `rested()`'s premise is said of every run, where it was measured for an edit's** · `mcp_server/designer_helpers/frames3d.py:360-363` · confirmed · follows HLP-345, generation 2 · found 2026-11-29 by a reviewer (Opus)
  - **Defect.** `rested()`'s docstring, `frames3d.py:96-98` and `_computed`'s docstring (`shot3d.py:376-379`) say the run
    restarts the view before its end or not at all. That was measured after edits (43 of 43, 13 of 13); `COMPUTED`'s
    comment (`shot3d.py:138-139`) says `open_graph`'s runs reach this wait too, and for those the view restarted 1 to 40
    ms after the label emptied. A 3D shot right after `open_graph` found Designer idle 46 of 46 on screen, so it never
    reached `rested()` (the review log, "the second Opus round's fixes"); hidden, where the open returned still
    rendering, `rested()` ends at once and `_bring`'s `shown()` waits for the restart.
  - **Scenario.** A reader takes the premise as measured for every run.
  - **Fix.** Within generation 2: the three say an edit's run, and what was measured of opens.
  - **Resolution: done** (2026-11-29), within generation 2. `rested()`'s docstring, the "So the waits" bullet and
    `_computed`'s docstring say an edit's run restarted the view before its end, and what was measured of opens (on
    screen a 3D shot right after `open_graph` never found its run, 46 of 46; hidden, the look's `shown` waits for the
    restart). The docs tests passed.

- [x] **TST-1086 · The no-count test of `rested()` checks the comparison's `changed`, not its end off screen** · `tests/unit/test_frames3d.py:686-694` · confirmed · found 2026-11-29 by a reviewer (Opus)
  - **Defect.** `assert [changed for _, changed in compared] == [False]` leaves out the callable passed as `ended`
    (`frames3d.py:368`, `self.off_screen`); `test_shot3d.py`'s fake stands in for `rested()`.
  - **Scenario.** A refactor passes `lambda: False`: with no count shown and Designer hidden, the wait runs 1 s
    longer, every test passing.
  - **Fix.** `assert compared == [(frames.off_screen, False)]`, seen failing on that mutant.
  - **Resolution: done** (2026-11-29). The test asserts `compared == [(frames.off_screen, False)]`; on the `lambda: False`
    mutant it failed, then passed.

- [x] **TST-1087 · `slow_in_editor`'s docstring says it waits for the open's run, where it waits only for a run still going** · `tests/test_all_tools/editor_panels_and_fit/panel_shots.py:22-31` · confirmed · follows HLP-349, generation 3 · found 2026-11-29 by a reviewer (Opus)
  - **Defect.** `_AT_REST_2D` goes through `_computed_shown`, which waits nothing when the label reads empty. An open
    that waited out its render (HLP-348: 1 of 39 under load, a first open of a slow graph) would leave the 2D fact's
    `before` image grabbed early. VIEW3D_SLOW's re-opens returned still rendering 14 of 14 without load, and its
    re-opens under load waited 10 of 10 (`probe_o3/probeB`), so the exposure is small.
  - **Scenario.** A reader trusts the 2D fact's `before` as always waited for.
  - **Fix.** Generation 3, narrowing only: the docstring says it waits for the open's run when it finds it still going,
    as VIEW3D_SLOW's re-opens returned.
  - **Resolution: done** (2026-11-29), within generation 3. `slow_in_editor`'s docstring says the open's run is waited
    for when it is still going as the open returns, as VIEW3D_SLOW's re-opens returned, and that `_computed_shown` waits
    nothing when the label is empty.

- [x] **TST-1088 · After a failed hide, HLP-345's check still runs a 3D look in its outer `finally`** · `tests/test_all_tools/editor_panels_and_fit/checks.py:1680-1684` · confirmed · follows TST-1082, generation 3 · found 2026-11-29 by a reviewer (Opus)
  - **Defect.** `at_rest` raises through `stopped_if_shown` when the hide doesn't take, leaving Designer's windows
    transparent on screen; the outer `finally` then runs `USERS_PLANE_TOP`, whose `_on_screen` makes the window opaque
    where it stands (`opaque_first`, TST-478), in front of the user's windows. `stopped_if_shown` exists so that no
    check runs after that.
  - **Scenario.** A failed hide (found only by reading, TST-460) during a full run.
  - **Fix.** Generation 3, adding no check: the view's restore runs after the `try` on success only.
  - **Resolution: done** (2026-11-29), within generation 3. The view's restore runs after the `slow_in_editor` block, on
    success only; after a failed hide `at_rest` raises and no 3D look runs. **Also covered:** the category's 17 other
    `finally: at_rest(...)` blocks have no 3D look after them. The check passed in a scratch run (window
    `[('0', 'True'), ('0', 'True')]`).

- [x] **TST-1089 · The alias fact unpacks `json.loads`'s implicit `Any`** · `tests/test_all_tools/facts/checks.py:1260` · confirmed · found 2026-11-29 by a reviewer (Opus)
  - **Defect.** `for a, b in json.loads(...)` in `check_designers_mapping_by_usage_feeds_each_channel_its_usages_alias`;
    `listed_menus` in the same file types its parsed JSON `object` and checks it (`.claude/rules/python.md`).
  - **Scenario.** None wrong today: a malformed print raises on unpacking; mypy checks nothing through it.
  - **Fix.** The parse typed `object`, the pairs built with `isinstance` checks.
  - **Resolution: done** (2026-11-29). The parse is typed `object`, the pairs built from items that are lists of two; a
    malformed print fails the verdict's `len(pairs) == 16`. The fact passed in a scratch run (16 pairs); lint and types
    passed.
