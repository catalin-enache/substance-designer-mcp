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

**Last used:** PLG-45, SRV-351, HLP-390, INS-94, TST-1320, AGT-155.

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
| Medium | 0 | 1 |
| Low-medium | 0 | 4 |
| Low | 0 | 36 |
| **Total** | **0** | **41** |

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
| 2026-12-08, step 1 | Opus (developer) | 1 | 0 | 0 | 381,235 | 28 min |
| 2026-12-08, step 1's first review | Sonnet | 2 | 5 [5 Low] | 5 [5 Low] | 375,704 | 9 min |
| 2026-12-08, step 1's first review | settling | 1 | 0 | 0 | 76,191 | 1 min |
| 2026-12-08, step 1's first review's fixes | Opus (developer) | 1 | 0 | 0 | 55,922 | 9 min |
| 2026-12-08, step 2, stopped to ask | Opus (developer) | 1 | 0 | 0 | 282,858 | 8 min |
| 2026-12-08, step 2 | Opus (developer) | 1 | 1 [1 Low] | 1 [1 Low] | 271,490 | 55 min |
| 2026-12-08, step 2's first review | Sonnet | 3 | 14 [2 Low-medium, 12 Low] | 14 [2 Low-medium, 12 Low] | 581,600 | 11 min |
| 2026-12-08, step 2's first review's fixes | Opus (developer) | 1 | 0 | 0 | 129,365 | 21 min |
| 2026-12-08, step 2's second review | Sonnet | 2 | 4 [4 Low] | 4 [4 Low] | 419,551 | 11 min |
| 2026-12-08, step 2's second review's fixes | Opus (developer) | 1 | 0 | 0 | 26,040 | 8 min |
| 2026-12-08, step 3 | Opus (developer) | 1 | 0 | 0 | 344,658 | 48 min |
| 2026-12-08, step 3's review | Sonnet | 1 | 2 [2 Low] | 2 [2 Low] | 247,455 | 12 min |
| 2026-12-08, step 3's review | settling | 1 | 0 | 0 | 85,973 | 22 min |
| 2026-12-08, step 3's review's fixes | Opus (developer) | 1 | 0 | 0 | 81,242 | 14 min |
| 2026-12-11, the first Opus round of the entire branch | Opus | 3 | 4 [1 Low-medium, 3 Low] | 4 [1 Low-medium, 3 Low] | 708,491 | 11 min |
| 2026-12-11, the first Opus round of the entire branch | settling | 1 | 0 | 0 | 177,579 | 8 min |
| 2026-12-11, the first Opus round's fixes | Opus (developer) | 1 | 1 [1 Low] | 1 [1 Low] | 589,789 | 52 min |
| 2026-12-11, the review of the first Opus round's fixes | Opus | 2 | 3 [3 Low] | 3 [3 Low] | 448,277 | 11 min |
| 2026-12-11, the review of the first Opus round's fixes | settling | 1 | 0 | 0 | 120,635 | 3 min |
| 2026-12-11, the fixes of the review of the first Opus round's fixes | Opus (developer) | 1 | 0 | 0 | 106,439 | 16 min |
| 2026-12-11, the second Opus round of the entire branch | Opus | 3 | 3 [3 Low] | 3 [3 Low] | 752,994 | 11 min |
| 2026-12-11, the second Opus round of the entire branch | settling | 1 | 0 | 0 | 108,865 | 2 min |
| 2026-12-11, the second Opus round's fixes | Opus (developer) | 1 | 0 | 0 | 63,577 | 13 min |
| 2026-12-11, the final check | settling | 1 | 0 | 0 | 84,680 | 40 min |
| 2026-12-11, the final check's fix, with two short resumes | Opus (developer) | 1 | 0 | 0 | 315,513 | 22 min |
| 2026-12-11, the review of the latest changes | Opus | 1 | 1 [1 Low] | 1 [1 Low] | 213,068 | 9 min |
| 2026-12-11, the final check again | settling | 1 | 0 | 0 | 84,658 | 41 min |
| **Total** | | **36** | **38 [3 Low-medium, 35 Low]** | **38 [3 Low-medium, 35 Low]** | **7,133,849** | **496 min** |

## Review log

### 2026-12-08: step 1 of ROADMAP item 16, `describe_graph` lists frames and comments

- **Scope:** `git diff cf37b36 73c27be -- . ':(exclude)PLAN.md'`.
- **How:**
  - Two Sonnet reviewers read the diff: one the server, the helpers, the unit tests and the docs, the other the live
    self-test. No tests were run.
  - One suspicion took a runner's probe, on a Designer of its own: does a comment with empty text, or a frame with an
    empty title, break the listing? The getters give `''` for both, and for a comment made with `sNewAsChild` and no
    text they give Designer's default `'Comment'`. `describe_graph` printed every line, `frame '' at ...` and
    `comment ...: ""` among them. Settled as wrong.
  - Settled as wrong by reading: that the layout check's ordered comparison depends on an order nothing measures.
    `getGraphObjects()` lists frames and comments in creation order: the probe of 2026-12-08, before the plan, made a
    free comment and then a node's comment and read them in that order, and the order held through edits, undo and a
    reload. The check makes them in that order too.
  - Notes, not findings:
    - The pin check of the listing can't fail before the code: a negative check, and the script makes the pin or raises.
    - `selected=True` with a pin selected is only unit-tested, as it was before the branch.
    - The selection check's `given == listed` compares two calls in one Designer. The selection getter's order varies
      between Designers, not within one (the developer's reads).
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** HLP-373, SRV-347, TST-1304, TST-1305, TST-1306: 5 Low. TST-1304 merges both reviewers' reports.
- **Suggested order:** HLP-373 first, since step 2 names a frame by the title this line prints. The others are docs and
  checks.
- **Unspecified** (no doc decides them; for the user when the reviews converge):
  - `limit` caps the nodes listed, not the frame and comment lines, so a graph with hundreds of comments prints them
    all.
  - Two comments with the same text at the same rounded position give the same line. Step 2's names couldn't tell
    them apart.
- **Checked and found fine:**
  - The lines match the design: frames, then comments, in the graph's order. An attached comment prints at its node's
    centre plus its offset. Pins have no line. Nothing is printed with `node_ids` or `part`.
  - The header, `summary=True` and `frame=` are unchanged.
  - A comment's text in JSON with `ensure_ascii` stays on one line, and `json.loads` gives it back.
  - Each new or changed check fails without the change. Each cleans up in a `finally`.
  - The preparation's new comments don't disturb the category's older checks.
  - The tool description is about 2.7K characters. No `Any`, `type: ignore`, `noqa` or wait was added.

### 2026-12-08: step 2 of ROADMAP item 16, the six frame and comment ops

- **Scope:** `git diff 0dd15aa 53d55be -- . ':(exclude)PLAN.md'`.
- **How:**
  - Three Sonnet reviewers read the diff: `batch.py`, `edits.py` and the unit tests; `layout.py`, the other helpers
    and the docs; and the live self-test. No tests were run. Reading settled every suspicion, so no probe ran.
  - The step 2 developer reported a problem, written as HLP-382.
  - Not worth a fix: no unit test runs the dispatcher's use of the matched objects, or the op helpers' arithmetic.
    Those helpers call the sd API, and the live checks run the real dispatcher on each op.
  - Dropped under DECISIONS.md, "Low-value findings about the tests and docs are not raised": the live refusal check
    lacks a library graph, a missing name or text, an `edit_comment` that changes nothing, an ambiguous comment, a
    non-text `text`, and identical frames. `test_batch_objects.py` guards each on fakes. A library graph's refusal
    takes the path every op takes.
  - Not reported, being the user's decision of 2026-12-08: `describe_graph`'s `limit` caps nodes only, not frame and
    comment lines.
  - Not reported, being the developer's choice the lead accepted (PLAN.md): an edit setting a value to the one it has
    isn't refused. "An edit that changes nothing" means an edit giving no field to change.
- **Not verified:** none.
- **Resolutions assessed:** none in scope: no fix of step 1's entries is in this diff.
- **Findings:** 15 in all, 2 Low-medium and 13 Low:
  - HLP-374 and HLP-375, Low-medium;
  - HLP-376 to HLP-382, SRV-348, and TST-1307 to TST-1311, Low.

  Duplicates merged: HLP-374, HLP-375, HLP-376, HLP-377 and TST-1310 come from two reviewers each, and HLP-378 from
  three. TST-1307 and TST-1310's third part repeat the patterns of TST-1305 and TST-1306 in step 2's new docstrings.
  They are new places, not their resolutions failing.
- **Suggested order:**
  - HLP-374, HLP-375 and HLP-376 together: the identical-matches rule and its refusals, the user's condition.
  - HLP-377, HLP-378, HLP-381 and HLP-382: the ops' behaviour.
  - Then the result line (HLP-379), the types (HLP-380), and the docs and checks.
- **Checked and found fine:**
  - Every name is matched once, before any op runs, against one `getGraphObjects()` list, and the dispatcher acts on
    those same wrappers.
  - The refusals the spec lists come before any op runs. A frame retitled early in a call is found by its old title.
    An object or a node's comment deleted by an earlier op is refused.
  - The coordinates convert in every op: add with `on`, with `on` and `position`, and edit.
  - No wrapper is read after its delete.
  - `_fit` gives the old `add_frame`'s rectangle, and `object_lines` the same lines as before.
  - Every live check the step owes is there, each fails without its code, and each cleans up in a `finally`.

### 2026-12-08: step 2's second review, the fixes of its first

- **Scope:** `git diff 216f1fe b381848 -- . ':(exclude)PLAN.md'`.
- **How:**
  - Two Sonnet reviewers read the diff: one the code, GUIDE.md and the unit tests, the other the live self-test and
    README.md. No tests were run. Reading settled every suspicion.
  - Notes, not findings:
    - The `add_frame` tool shares `_fit`, so in the editor it now measures bodies too, while its line doesn't say so.
      Step 3 removes the tool.
    - `layout.py` imports `Noun` from `batch.py`, which imports `layout`. The joined helpers load `batch` first, so it
      runs, and mypy passes.
    - A free and an attached comment at one spot get the hint `give "on"`, which names only the attached one.
- **Not verified:** none.
- **Resolutions assessed:** all 15 of step 2's first review.
  - These hold: HLP-374 to HLP-380, HLP-382, TST-1307, TST-1308 and TST-1311.
  - The `taken` map of HLP-374 was traced through every order of edits and deletes in one call, and no op lands on
    another object than its name and `at` describe.
  - Four were questioned, each in a part of its fix:
    - HLP-381 by HLP-383;
    - SRV-348 by SRV-350;
    - TST-1309 by TST-1312;
    - TST-1310 by SRV-349.
- **Findings:** HLP-383, SRV-349, SRV-350 and TST-1312, 4 Low, each at generation 2. The longest chain still growing is
  at generation 2. A few Low findings: once fixed, step 2's reviews are done.
- **Unspecified** (for the user when the reviews converge, a choice the lead made with HLP-374's fix): two ops of one
  call naming the same identical copies take different copies. An agent meaning one copy twice gets two half-edited
  copies, and one op can carry all the fields.

### 2026-12-08: step 3 of ROADMAP item 16, the `add_frame` and `add_comment` tools removed

- **Scope:** `git diff 62f14d4 86d5f5e -- . ':(exclude)PLAN.md'`.
- **How:**
  - One Sonnet reviewer read the diff, the ops it relies on, and precedent 72d726e. No tests were run.
  - A grep of the reviewer's that left PLAN.md out of its paths showed it a few lines of PLAN.md. The reviewer judged
    from the code, the tests and the spec, and said so.
  - Not worth a fix:
    - `_position`'s tuple branch, which only the removed tool used;
    - `test_server.py`'s `_FIXED` keeping a `(least, most)` pair now always equal;
    - `_fit`'s local margin of 40.
  - The step 3 developer reported `editor_panels_and_fit`'s `check_designer_stayed_behind` failing in both runs after
    the change, at the spot of its random failures (ROADMAP.md, Tests that failed at random). A runner ran the whole
    category twice at 86d5f5e, each in a fresh Designer: the check passed both times. Nothing ties it to the branch.
    In the first of those runs, `screenshot_designer`'s check "3d right after an edit the 3D view doesn't show,
    Designer on screen" failed once, and it passed in the second.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** SRV-351 and HLP-384, 2 Low. HLP-384 was outside the reviewer's diff: it is the branch's default spot
  meeting older code. A few Low: once fixed, step 3's reviews are done.
- **Checked and found fine:**
  - Nothing calls or names the removed tools as tools, in code, tests or docs. The count is 37 everywhere.
  - `Color`, `_array`'s range and `_fit`'s margin had no other user.
  - The removed checks are covered by the ops' checks. The two new safeguards rows and the library-graph row fail
    when their refusal breaks.
  - The converted preparations keep the objects, order and positions their categories' later checks read.

### 2026-12-11: the first Opus round of the entire branch

- **Scope:** `git diff main...frames-and-comments -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`, at 4b53fbc.
- **How:**
  - Three Opus reviewers read the diff: `batch.py`, `server_tools/` and the unit tests; the other helpers, GUIDE.md and
    README.md; the live self-test. No tests were run. Their spec: PLAN.md's Goal, Design and Steps at cf37b36, with
    the user's two later instructions of 2026-12-08.
  - Designer had updated itself from 16.0.7 to 16.1.0 on 2026-12-10, after the three steps were measured. HLP-386
    comes from that.
  - A runner (Sonnet) ran three probes, each in a Designer 16.1.0 of its own, on ports 9931 and 9932:
    - D: `layout` alone, four timed runs and two plain ones: about 14.5 s, and the same 8 of 64 checks failing on the
      frames' colour every time (HLP-386, TST-1314).
    - B: a default comment on a Levels, a Tile Sampler and two Pixel Processors, the graph in the editor. Nothing of
      the node overlaps the comment's rect. The node's own child items end 46 to 68 above the comment's top, and its
      item 23 above. Settled as wrong: two reviewers' suspicion that the body facts check can't see a label drawn below
      the node as a child item. A node's comment is itself a child item of the node's item.
    - C: an `arrange_graph` column, a frame around it and default comments (HLP-387).
  - The user decided HLP-386's and HLP-387's fixes on 2026-12-11, asked at once, as both change what a user sees.
  - Notes, not findings:
    - `_check_batch` reads `getGraphObjects()` without catching an `APIException`, where `describe.py` does. No case
      is known.
    - No unit test gives a ref as `edit_comment`'s `on`. The name match refuses it before anything changes.
    - SRV-350's bullets leave out a frame's non-text `description`, refused before any op runs too. Not raised: a
      generation 3 on the docs (DECISIONS.md, Low-value findings).
    - The safeguards clean-up deletes only new nodes, so a broken pre-check could leave a frame 'hlp41'. Not raised
      (DECISIONS.md, Low-value findings).
    - `editor_open_and_zoom`'s comment in `CATEGORIES` doesn't name its three new checks. Not raised (DECISIONS.md,
      Low-value findings).
    - ROADMAP item 16 still says "36 -> 34 tools". It is checked with its Done note when the reviews converge.
- **Not verified:** none.
- **Resolutions assessed:** all 26.
  - All but HLP-384 hold.
  - HLP-384 is questioned by HLP-387: its Also covered left a frame's `nodes` fit and `open_graph`'s `node_ids` fit
    without the comments the ops now put below their nodes.
- **Findings:** 5: HLP-386 Medium, HLP-387 Low-medium, and HLP-385, TST-1313 and TST-1314 Low. HLP-385 merges two
  reviewers' reports. The longest chain still growing is HLP-384 → HLP-387, at generation 2.
- **Unspecified:**
  - Two reviewers' item, a frame's `nodes` fit and a default comment against `arrange_graph`'s spacing, became
    HLP-387 once measured.
  - The lead's choice with HLP-374's fix: the user decided it on 2026-12-11 ("yes, keep different copies and number
    the copy"). Each op's line will number its copy, "copy 2 of 2 identical comments". It goes to the developer with
    these fixes.
- **Suggested order:** HLP-386 first, which the `layout` checks need to pass on Designer 16.1.0. Then HLP-387. Then the
  Low ones and the numbered copy.
- **Checked and found fine:**
  - No op lands on another frame or comment than its name, `on` and `at` describe, through any order of adds, edits
    and deletes in one call. Every refusal the spec lists comes before anything changes.
  - The coordinate conversions in every path: the listing, an add with and without `on` and `position`, an edit,
    `at`, and `open_graph`'s whole-graph fit.
  - The result lines. GUIDE.md's and README.md's new lines each match a measurement or the code. The removed tools
    are named nowhere, and the count is 37 everywhere.
  - Each new or changed check fails without its code and cleans up in a `finally`. The converted preparations keep
    what later checks read. No older check was weakened.
  - Each new unit test row would fail without its code.

### 2026-12-11: the review of the first Opus round's fixes

- **Scope:** `git diff 6991e75 79d68e5 -- . ':(exclude)PLAN.md'`.
- **How:**
  - Two Opus reviewers read the diff: the code, the docs, the unit tests and REVIEW.md; the live self-test and
    REVIEW.md. No tests were run. Their spec added the user's decisions of 2026-12-11.
  - A runner (Sonnet) probed HLP-388 in a Designer 16.1.0 of its own, on port 9931 (the entry gives what it measured).
    The probe showed Home through Designer's menu, so it found AGT-155 too.
  - Notes, not findings:
    - README.md:104 says a frame fits around its nodes' bodies, and leaves out their comments. Not raised: a generation
      3 on the docs that changes nothing anyone does (DECISIONS.md, Low-value findings).
    - `test_an_ops_line_numbers_its_copy_in_the_order_describe_graph_lists_them` checks the line's form only. Two
      other tests hold the order.
    - `drawn_rects.py` prints rects with `%g`, six digits, and the "Tall" check takes `int()` of them, where the helper
      truncates the exact values: an edge within 0.005 of a whole unit could differ by 1. The values are fixed for a
      Designer, and pass today.
    - In a graph view taller than about 300 px, the "Tall" check's `holds` can't tell a fit that names the comment
      from one that takes its box in. Its line still fails without the fix.
    - A node `move` followed by a refit in one call isn't measured. A node added and placed in one call is.
    - `editor_open_and_zoom`'s figure in `CATEGORIES` (16 s) predates the branch's checks there (TST-1314's Also
      covered).
- **Not verified:** none.
- **Resolutions assessed:** HLP-385, HLP-386, HLP-387, TST-1313, TST-1314 and TST-1315.
  - HLP-385, HLP-386, TST-1314 and TST-1315 hold.
  - HLP-387 is questioned by TST-1316 (its GUIDE.md part) and by HLP-388 (its code).
  - TST-1313 is questioned by TST-1317.
- **Findings:** 4 Low: HLP-388, TST-1316, TST-1317 and AGT-155. TST-1316 merges both reviewers' reports. The longest
  chain still growing is HLP-384 → HLP-387 → HLP-388 and TST-1316, at generation 3. A few Low: once fixed, the next
  round reviews the entire branch again (the `project-code-review` skill, step 7).
- **Suggested order:** HLP-388 first, a frame too short and a line that says more than happened. Then the docs and the
  type.
- **Checked and found fine:**
  - The copy's number follows `describe_graph`'s order among identical copies, through any order of edits, deletes
    and node deletes in one call. Refusals name the group without a number.
  - The fixed default colour reaches every path that makes a frame, and a retry's two frames compare identical.
  - Each fit that takes comments takes the given nodes' comments, as the op runs, in the editor by their drawn boxes.
    Each `_fitted` case's line says what the code set.
  - Each new unit test fails without its code. Each new or changed check cleans up in a `finally`, leans on nothing an
    earlier check left, and fails without its fix. `drawn_rects.py` picks the view as `_graph_view` does.
  - `layout`'s new place in `CATEGORIES` matches its measured time. 138.67 is left nowhere.

### 2026-12-11: the second Opus round of the entire branch

- **Scope:** `git diff main...frames-and-comments -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`, at 17fe106.
- **How:**
  - Three Opus reviewers read the diff, in the first round's areas, the live-check skill added to the self-test's. No
    tests were run.
  - A runner (Sonnet) probed one suspicion in a Designer 16.1.0 of its own on port 9931, hidden as the pool starts it:
    does showing the Home screen through Help › "Home screen..." bring the agent's Designer in front of the user's
    windows (DECISIONS.md, "During tests, no window of an agent's Designer comes in front of the user's windows")?
    - The check itself, under `FrontWatch`, passed: 21 samples, no Designer window listed, Designer never active.
    - Its steps one at a time: Designer hidden and inactive after each, the user's front app and window order
      unchanged.
    - A fast poll over three shows and closes: 6851 window-list samples with no Designer window, 224 active-app
      samples with none of Designer's.

    Settled as wrong.
  - Notes, not findings:
    - The Home screen check's `finally` doesn't read `open_graph`'s result: if `leave_home_screen` raised, the next
      check would fail without naming Home. No run has seen it (DECISIONS.md, Low-value findings).
    - `batch.py:237-238`'s comment says `on` is a node id. A ref passes too, and the name match refuses it.
    - An op naming a title or a text that an earlier op of the call gives another object lands on the one that held it
      when the call began, as the spec's "as the call found it" says. The line names the frame by its position.
    - `_comment_boxes` takes every drawn box at a comment's corner, a frame's too: a node's comment placed exactly on
      a frame's corner would take the frame in. Not worth a fix.
    - README.md:319 and `_graph_view_id`'s docstring: given to the developer with HLP-389, whose fix rewrites the
      lines near them.
- **Not verified:** none.
- **Resolutions assessed:** HLP-385 to HLP-388, TST-1313 to TST-1317 and AGT-155 in full, and HLP-374, HLP-377,
  HLP-379 and HLP-382 where 79d68e5 rewrote their code.
  - All hold, but three are questioned: HLP-388 by HLP-389, HLP-387 by HLP-390, HLP-386 by TST-1318.
  - A note under HLP-388 corrects its Also covered on `open_graph`'s node focus.
- **Findings:** 3 Low: HLP-389, HLP-390 and TST-1318. The longest chain still growing is HLP-384 → HLP-387 → HLP-388
  → HLP-389, at generation 4. HLP-389's fix is one rule in place of the special cases, which ends it (AGENTS.md,
  Rethink the design when fixes chain).
- **The reviews converged:** a round of the entire branch with a few Low findings (the `project-code-review` skill,
  step 7). The developer fixes them, then the user decides what comes next.
- **Unspecified:** the Home screen check has no skip in the user's Designer, where `editor_open_and_zoom`'s two checks
  that drive Designer's UI skip (`checks.py:400`, `:752`), and its menu texts were measured on macOS only. The lead's
  choice: it skips there, as they do. Given to the developer with the findings, for the user to agree.
- **Checked and found fine:**
  - No op lands on another frame or comment than its name, `on` and `at` describe as the call found the graph,
    through every order traced. Every refusal the spec lists comes before anything changes.
  - Each result line says what happened, in every `_fitted` case and `add_comment`'s three. The copy's number follows
    `describe_graph`'s order.
  - The coordinate conversions in every path. GUIDE.md's and README.md's new lines each match a check or the code,
    but README.md:319.
  - Every live check and facts line the spec's steps and the user's later instructions need is there. Each fails
    without its code and cleans up in a `finally`. No older check was weakened.
  - No `Any`, `type: ignore`, `noqa`, skip or wait was added. Each new `cast` follows the check that backs it.

### 2026-12-11: the review of the latest changes

- **Scope:** `git diff 17fe106 5920d90 -- . ':(exclude)PLAN.md'`: the second Opus round's fixes, ROADMAP items 16 and
  28, and TST-1319's fix. The user asked for it before both suites ran again: "review for latest changes only using an
  opus".
- **How:**
  - One Opus reviewer read the diff. No tests were run.
  - Settled as wrong: that `scene3d.py`'s quote of Adobe's 3D view page now says words the page doesn't. The developer
    fetched the page for TST-1319 ("Last update: December 8, 2026"), and it says "GPU path tracer" throughout.
  - Notes, not findings:
    - Dated docstrings keep "GPU Pathtracer" beside renamed lines (`frames3d.py:32`, `state3d.py:102`,
      `engine.py:43`). `scene3d.py`'s docstring ties the two names, and TST-1319's resolution keeps such records.
    - `open_graph`'s two rare lines, a failed or out-of-range zoom with a comment the view doesn't draw, read oddly with
      the `_undrawn` phrase inside them. Style only.
    - The "Tall" check's substring match on `open_graph`'s line also accepts the corner note's line. Its frame size is
      matched exactly, which still catches the regression. A generation 5 on tests.
    - The line behind the Home screen no longer names Home: HLP-389's design, one rule whatever the cause.
- **Not verified:** none.
- **Resolutions assessed:** HLP-389, HLP-390, TST-1318 and TST-1319 hold, TST-1319 questioned by TST-1320 in its Also
  covered.
- **Findings:** TST-1320, 1 Low, fixed by the lead (a Markdown change).
- **Checked and found fine:**
  - Each case the fit code distinguishes gives a line that says what it set: drawn, a visible view lacking a comment's
    item, behind the Home screen, out of the editor, with `position` or `size` given.
  - The one-unit box changes only fits that take a comment as its corner. The two expected sizes that change are right,
    and no other live check fits around an undrawn comment.
  - Every check and snippet that picks the renderer uses "GPU path tracer". No tool's code compares renderer names but
    OpenGL's.
  - README.md's "Tested with Designer 16.1.0" and ROADMAP item 16's Done note say only what the code and the final check
    show.

---

## High

## Medium-high

## Medium

- [x] **HLP-386 · `add_frame` leaves a frame's colour to Designer, and Designer 16.1.0 gives each new frame another one** · `mcp_server/designer_helpers/layout.py` (`new_frame`), `tests/test_all_tools/layout/checks.py:207`, `:449`, `:488`, `:554`, `:619-620`, `:798`, `tests/test_all_tools/editor_open_and_zoom/checks.py:509` · measured · found 2026-12-11 by the runner (Sonnet)
  - **Defect.** An `add_frame` op without `color` keeps the colour Designer gives a new frame. The branch was built and
    measured on Designer 16.0.7, which gave every new frame (0.1, 0.55, 1, 0.25). Designer updated itself to 16.1.0 on
    2026-12-10 (its `Info.plist`). 16.1.0 gives each new frame another colour: the runner's frames came out
    (0.1, 1, 0.85, 0.25), (1, 0.1, 0.52, 0.25) and (1, 0.13, 0.1, 0.25).
  - **Scenario.**
    - A retry adds a frame twice. The two copies have one title, position and size, but two colours, so they aren't
      identical: every op naming them is refused, and no field can name one. The user's rule of 2026-12-08 for a
      retry's duplicates no longer reaches frames.
    - The self-test's checks expect 16.0.7's colour. A runner ran `layout` alone 6 times, each in a fresh Designer
      16.1.0: the same 8 of its 64 checks failed every time. Two frames "Sized" at one spot were said to "differ in
      their size and color", where the check expects "size" alone. `editor_open_and_zoom`'s line for "Tall" expects
      the same colour.
  - **Fix** (the user, 2026-12-11, "Fixed default"). `add_frame` without `color` sets (0.1, 0.55, 1, 0.25), the colour
    16.0.7 gave, so a retry's copies stay identical. `OPS` says so. The checks keep their expected lines.
  - **Resolution: done**.
    - **Test:** 9 checks failed in a scratch run on Designer 16.1.0: the runner's 8 `layout` checks and
      `editor_open_and_zoom`'s line for "Tall". A new check, `check_ops_naming_identical_frames_each_take_one`, failed
      too: a retry's two frames were refused as differing. All pass after the fix, and `layout` whole passed 66 of 66,
      three times.
    - **Cause:** `add_frame` left a new frame's colour to Designer, and 16.1.0 gives each new frame another one.
    - **Fix:** `new_frame` sets `_FRAME_COLOR`, (0.1, 0.55, 1, 0.25), when `color` is missing, and `OPS` says so.
      `frames_and_comments.py` made frame "Listed A" in Designer's colour: it now sets (0.104, 0.553, 1, 0.25), which
      the listing rounds to the line the check expects. The check failed with the old script.
    - **Also covered:** in `mcp_server`, only `new_frame` makes frames. The example sets its colours. Three self-test
      scripts make frames without a colour, and compare none.
  - Questioned by TST-1318 (2026-12-11)

## Low-medium

- [x] **HLP-374 · Only a delete takes one of identical copies, so an edit and a later op naming them land on the same copy** · `mcp_server/designer_helpers/batch.py:229-242` · confirmed · found 2026-12-08 by two reviewers (Sonnet)
  - **Defect.** `_match_named` takes `next((o for o in found if key(o) not in deleted), None)`, and marks the copy it
    took in `deleted` only for a `delete_*` op. An edit marks nothing.
  - **Scenario.** Two identical comments "copy". The agent sends `[edit_comment "copy" text "new", delete_comment
    "copy"]`, meaning "edit one, delete the other". Both ops take the first copy: it is edited, then deleted, and the
    untouched "copy" stays. Two `edit_frame`s naming identical frames change the first frame twice. The lines say
    "1 of 2 identical" though the copies no longer match. The user's instruction promises that "whichever one the op
    touches, the graph ends up the same", which holds for one op, not for two naming one group.
  - **Fix.** Every op that takes one of an identical group marks it taken. A later op naming the group takes a copy no
    earlier op took, and is refused when none is left.
  - **Resolution: done**.
    - **Test:** `test_each_op_naming_identical_copies_takes_one_no_earlier_op_took` and
      `test_an_op_naming_identical_copies_all_taken_is_refused` failed: the second op got the first copy again, and
      nothing was refused. Live, `check_ops_naming_identical_comments_each_take_one` failed: the edit and the delete
      hit one copy. All pass after.
    - **Cause:** `_match_named` marked a copy only when an op deleted it.
    - **Fix:** a `taken` map. Any op naming an identical group takes the first copy no earlier op took. With none
      left, the call is refused, naming the ops that took them. "1 of N identical" counts the copies as the call found
      them.
    - **Also covered:** only `_match_named` picks among identical copies. A single match can still be named by
      several ops of a call.

- [x] **HLP-375 · Frames that differ only in their description count as identical** · `mcp_server/designer_helpers/layout.py:327` · confirmed · found 2026-12-08 by two reviewers (Sonnet)
  - **Defect.** Matches count as identical when `len(set(object_lines(found))) == 1`. A frame's line holds its title,
    position, size and colour, not its description.
  - **Scenario.** An agent retries an `add_frame` with the same nodes and title and a changed description. An
    `edit_frame` or `delete_frame` naming "Wear" then takes the first frame silently, and which description survives
    is Designer's order. The user's instruction says "Matches that differ in anything are still refused".
  - **Fix.** Compare the description too, so frames that differ in it are refused.
  - **Resolution: done**.
    - **Test:** `test_frames_alike_but_in_their_description_are_refused`, and a live refusal case, failed: the op took
      one, and live a frame was deleted. Both pass after.
    - **Cause:** identity compared `describe_graph`'s lines, which hold no description.
    - **Fix:** identity compares `_traits`: a frame's position, size, colour and description; a comment's position and
      node.
    - **Also covered:** a comment's text and node were already compared.

- [x] **HLP-387 · A frame's `nodes` fit and `open_graph`'s fit of nodes leave out the nodes' comments, which the ops put below them** · `mcp_server/designer_helpers/layout.py` (`_fit`), `mcp_server/designer_helpers/editor.py` (the `node_ids` fit), `mcp_server/GUIDE.md:61-63` · measured · follows HLP-384, generation 2 · found 2026-12-11 by two reviewers (Opus) and the runner (Sonnet)
  - **Defect.** `add_comment` puts a node's comment 32 below the node's body by default. HLP-384 made `open_graph`'s
    whole-graph fit take that comment in. Its Also covered left the other fits as they were, as they "read no comments":
    - a frame's `nodes` fit ends 40 below the lowest body, so the comment's top falls 8 inside the frame and the rest
      hangs below it;
    - `open_graph(node_ids=...)` fits the nodes alone, so a tall node's comment is out of view.
  - **Scenario.** The runner's probe C followed GUIDE.md's order: `arrange_graph` with its defaults put three Levels
    in a column, 150 apart, then `add_frame` with `nodes`, then default comments on the middle and bottom nodes.
    - The bottom node's two-line comment hangs 32 below the frame's bottom edge.
    - The middle node's one-line comment reaches 11 into the bottom node's item, and the screenshot shows it right
      above that node, read as its label.
    - Probe B: `open_graph(node_ids=[<a Tile Sampler>])` at 100% showed the node without its comment, which lay at
      y 131.8..155.8 below a view ending at 128.
  - **Fix** (the user, 2026-12-11, "Fits take comments").
    - A frame's `nodes` fit and `open_graph`'s `node_ids` fit take in those nodes' comments, as the whole-graph fit
      does. Their lines say so.
    - GUIDE.md tells agents to give `arrange_graph` a vertical spacing of 200 when nodes carry comments.
    - `arrange_graph` itself is unchanged.
  - **Resolution: done**.
    - **Test:**
      - Unit: `test_a_frames_fit_takes_the_corners_of_its_nodes_comments_out_of_the_editor` failed (no comment count,
        a height of 206 where 238 was expected), and so did the new `FITTED` rows.
      - Live, each failing before the fix: `layout`'s `check_a_frames_nodes_fit_takes_their_comments_out_of_the_editor`
        (a frame of 476x206, its line naming no comment); the "Tall" check (the frame around the body only, and
        `open_graph(node_ids=...)` "fitted 1 node(s)", the comment at y 1631.8..1655.8 below a view ending at 1628.4);
        HLP-384's far-comment check, given a comment of 31 lines (the view ended at 2104.5, the comment at 2304).
      - GUIDE.md's spacing: `check_a_column_200_apart_keeps_each_nodes_comment_off_the_node_below` measures each
        comment's gap to the next node's item: -11 and -27 for one and two lines at 150 apart, 39 and 23 at 200.
      - Two Designer facts lines in `node_body_facts.py`: a comment's scene item is there before any event, at its
        full size, and a change of its text resizes it at once.
    - **Cause:** the frame fit and the `node_ids` fit read node bodies only, and the whole-graph fit only a comment's
      corner.
    - **Fix:**
      - New helpers in `layout.py` (`_comment_boxes`, `_with_comments` and others) give `_fit`, `_fit_area` and
        `_whole_graph_rect` each comment's drawn rect with the graph in the editor. Out of it, they give its top-left
        corner, since nothing there gives its size.
      - The lines say so: "fitted around 2 node(s) and their 1 comment(s)", out of the editor "each comment as its
        top-left corner", and `open_graph`'s "fitted 1 node(s) and their 1 comment(s)".
      - GUIDE.md puts comments before frames, so a frame's fit takes them in. It gives `arrange_graph` a `spacing` of
        [200, 200] when nodes carry comments.
    - **Also covered:**
      - `open_graph`'s `frame=` and `rect=` fits, `describe_graph(frame=)` and `arrange_graph` read no comments, and
        stay so.
      - `open_graph`'s node fits keep taking a body as a 96-unit square, as on `main` (the user, 2026-12-11, "leave it
        as main").
      - A comment whose scene item isn't found is fitted by its corner, as the docstring says and the line doesn't.
        Not worth a line: it can't happen with the graph in the editor.
  - Questioned by TST-1316 (2026-12-11)
  - Questioned by HLP-388 (2026-12-11)
  - Questioned by HLP-390 (2026-12-11)

- [x] **TST-1319 · The 3D renderer checks pick "GPU Pathtracer", which Designer 16.1.0's Renderer menu doesn't list** · `tests/test_all_tools/facts/aov_menu.py`, `facts/checks.py`, `facts/state_file.py`, `tests/test_all_tools/editor_panels_and_fit/checks.py:1486` · measured · found 2026-12-11 by the runner (Sonnet)
  - **Defect.** The checks pick the 3D view's renderer by the menu text "GPU Pathtracer", from Designer 16.0.7. Designer
    updated itself to 16.1.0 on 2026-12-10. Its 3D panel's title reads "Sphere - GPU path tracer", and a pick of "GPU
    Pathtracer" finds no such entry.
  - **Scenario.** The final check at 88c3448, on Designer 16.1.0: 6 of 2275 live checks failed, and failed again in a
    rerun of their two categories alone, so none failed at random:
    - `editor_panels_and_fit`, "2d right after an edit, the GPU Pathtracer drawing on screen: its wait ends with
      Designer's run": "...nderer has no 'GPU Pathtracer', then 'Plane - Rasterizer'";
    - `facts`, "the 3D panel's title is <mesh> - <renderer> with each renderer picked, on Sphere and on box.fbx";
    - `facts`, "a state file's load keeps the session's renderer and Displacement toggle, the GPU Pathtracer set":
      `renderer_set None`, the renderer not set;
    - `facts`, "the 3D view's AOV menu lists the same entries under the GPU Pathtracer once it has drawn": `[]`;
    - `execute_designer_code`, twice, "a designer facts check's snippet ran": `RuntimeError: the 3D view's ...` from
      `_menu_action`, through `_sf_action`, as above.

    The unit suite passed: 5175. The branch's own checks all passed.
  - **Fix.** Measure the Renderer menu's entries on 16.1.0, pick the renderer by the text it shows, and bring every
    sentence that names the renderer to it: the checks' texts, the helpers' comments and messages
    (`designer_helpers/scene3d.py:240` among them), the unit tests that quote it.
  - **Resolution: done**.
    - **Test:** the six checks failed in the final check's full run and again in its rerun of their two categories
      alone. After the fix, a scratch run on Designer 16.1.0 passed 8 of 8: the four named checks above, the state-file
      check's sibling, and no failure of the facts snippets' check.
    - **Cause:** Designer 16.1.0 renamed the renderer "GPU Pathtracer" to "GPU path tracer", in the 3D view's Renderer
      menu and its panel's title alike (the developer's probe: Rasterizer, GPU path tracer, OpenGL, in 16.0.7's order;
      no action has an object name). It behaves as before: the AOV menu lists the same 8 entries under it once it has
      drawn, a state file's load keeps it, and on screen it keeps drawing, the drain running to its 1 s cap.
    - **Fix:** the checks pick "GPU path tracer" (`GPU` in `editor_panels_and_fit`, `RENDERERS` and the facts scripts),
      their names and docstrings follow, and `scene3d.py`'s `NO_AOV` message names it so. `scene3d.py`'s docstring
      records 16.1.0's names, and that 16.0.7's were "GPU Pathtracer". README.md says "Tested with Designer 16.1.0",
      which bundles Python 3.13.9.
    - **Also covered:** a grep of every "path tracer" spelling. Statements of what Designer or the code does now are
      renamed, ROADMAP item 80's menu path among them. Dated records of 16.0.7's measurements keep the old name,
      `.claude/rules/waits.md`'s DRAIN_CAP exception among them. The state file's folder example says "`16.1` on
      Designer 16.1.0", as `scene3d._version_folder` builds it from the running Designer's version.
  - Questioned by TST-1320 (2026-12-11)

## Low

- [x] **HLP-373 · A frame's title is written as Python quotes it, not as JSON** · `mcp_server/designer_helpers/layout.py:231-235` · confirmed · found 2026-12-08 by a reviewer (Sonnet)
  - **Defect.** `object_lines` writes a frame as `'frame %r at ...' % (o.getTitle(), ...)`, while a comment's text
    goes through `json.dumps`. Python's `repr` writes escapes JSON doesn't have.
  - **Scenario.** The next step names a frame by its exact title, which an agent copies from this line into a JSON
    op. A title holding both quote kinds prints as `'it\'s "x"'`, and one with a non-breaking space or a control
    character prints `\xa0` or `\x1b`. Copied into the op, none gives the title back, so the op is refused. Ordinary
    titles round-trip.
  - **Fix.** Write the title with `json.dumps` too, as the comment's text is. Say so in `describe_graph`'s docstring.
    The header's frame titles stay as they are.
  - **Resolution: done**.
    - **Test:** `test_describe_objects.py::test_a_frames_title_is_written_as_json_writes_it_and_given_back_by_json`,
      with the title `it's "x"` and an escape character. It failed before the fix, the line reading
      `frame 'it\'s "x"\x1b' at ...`. The layout listing check, now expecting `frame "Listed A" ...`, failed in its
      scratch run too. Both pass after.
    - **Cause:** `object_lines` wrote the title with `%r` and the comment's text with `json.dumps`. Python's escapes
      such as `\'` and `\x1b` aren't JSON's.
    - **Fix:** `object_lines` writes `json.dumps(o.getTitle())`. Its docstring and `describe_graph`'s say titles and
      texts are written as JSON writes a string. The expected lines changed in the unit tests and the layout check.
    - **Also covered:** these places still write a title with repr, as the design keeps the header unchanged:
      - the header's `frames: 'A', 'B'`;
      - the summary's frames line;
      - `describe_graph(frame=...)`'s first line;
      - the error of an unknown `frame=`.

- [x] **SRV-347 · `describe_graph`'s docstring reads as rounding node positions too** · `mcp_server/server_tools/discovery.py:137-138` · confirmed · found 2026-12-08 by a reviewer (Sonnet)
  - **Defect.** The docstring says "Positions are in the graph's coordinates, rounded to whole units." The sentence
    follows the frame and comment lines, but the docstring opens with the nodes' positions. A node's position is
    written with `'%d'` (`_node_head`, `designer_helpers/core.py:393`), which drops the fraction rather than
    rounding.
  - **Scenario.** A node at x=299.7 prints `@(299,...)`, and a frame's corner at 299.7 prints 300. An agent comparing
    the two trusts a sameness the docstring promises but the code doesn't give.
  - **Fix.** Narrow the sentence to the frames' and comments' positions.
  - **Resolution: done**.
    - **Test:** none could fail: a docstring's wording.
    - **Cause:** the sentence followed the frame and comment lines, but read as covering the nodes' `@(x,y)`, written
      with `%d`.
    - **Fix:** `describe_graph`'s docstring says "Frames' and comments' positions are in the graph's coordinates,
      rounded to whole units."
    - **Also covered:** `object_lines`' and the layout check's docstrings already speak of frames and comments only.

- [x] **TST-1304 · The facts check never measures that a comment's position is its top-left corner** · `tests/test_all_tools/editor_open_and_zoom/designer_scripts/node_comment_facts.py:59-61`, `mcp_server/GUIDE.md:199` · confirmed · found 2026-12-08 by two reviewers (Sonnet)
  - **Defect.**
    - GUIDE.md, the check's docstring and `object_lines`' docstring say a comment's `getPosition` is its top-left
      corner, and that the graph view draws it there.
    - `where()` reads only `comment_item().scenePos()`, the item's origin. That origin is the top-left corner only if
      the item's rectangle starts at it.
    - Nothing in the branch measures that. The selection scripts test a point 2 units inside the corner, which a
      rectangle centred on the corner holds too.
  - **Scenario.** If a comment's origin were its centre, `describe_graph` would print a "top-left corner" off by half
    the comment's size, and the check would still pass. The probe before the plan read the item's rectangle starting
    at its origin, so the claim likely holds, but no check keeps it.
  - **Fix.** Have `where()` also read the comment item's `sceneBoundingRect().topLeft()`, for a node's comment and a
    free one, and the check expect it at the position.
  - **Resolution: done**.
    - **Test:** `check_a_nodes_comment_goes_with_its_node`, in its scratch run. With `topLeft()` swapped for
      `center()` as a deliberate break, then reverted, its made, offset set, node moved and free lines failed, such as
      `its top-left (36.2109, 12)`. It passes for real: the claim holds, as the probe before the plan read.
    - **Cause:** `where()` read only the item's origin, which is the top-left corner only if the item's rectangle
      starts there.
    - **Fix:** `where()` also reads the comment item's `sceneBoundingRect().topLeft()`, for a node's comment and, once
      the node is deleted, a free comment. The check expects it at the position. GUIDE.md lists a comment's
      `setPosition` as its top-left corner, and says the check measures a free comment too.
    - **Also covered:** a frame's position isn't its item's corner: the item's rectangle starts 10 left of and 23 above
      it, its border and title bar (the probe before the plan). GUIDE.md claims no more for frames than
      "`setPosition` (top-left)", so it stays.

- [x] **TST-1305 · The layout check's docstring points to PLAN.md, and rounds the colour to whole units** · `tests/test_all_tools/layout/checks.py:178-180` · confirmed · found 2026-12-08 by a reviewer (Sonnet)
  - **Defect.** `check_describe_graph_lists_frames_and_comments` says "A pin is listed nowhere (PLAN.md, step 1)".
    PLAN.md is deleted in the branch's last commit. The same docstring also says "rounded to whole units: a frame's
    top-left corner, size and colour", but the colour is rounded to 2 decimals.
  - **Scenario.** After the merge, a reader follows the pointer to a file that isn't there, and reads a colour rounding
    the code doesn't do.
  - **Fix.** Cite `describe_graph`'s docstring ("Pins aren't listed") instead, and give the colour its 2 decimals.
  - **Resolution: done**.
    - **Test:** none could fail: a docstring's wording.
    - **Fix:** the docstring rounds positions and sizes to whole units and the colour to 2 decimals, says titles and
      texts are written as JSON writes a string, and cites `describe_graph`'s docstring ("Pins aren't listed").
    - **Also covered:** no other pointer to PLAN.md in the branch's new docstrings.

- [x] **TST-1306 · The facts check's docstring claims what `describe_graph` prints, which it doesn't read** · `tests/test_all_tools/editor_open_and_zoom/checks.py:411-414` · confirmed · found 2026-12-08 by a reviewer (Sonnet)
  - **Defect.** `check_a_nodes_comment_goes_with_its_node` ends "describe_graph prints a node's comment at the node's
    centre plus its offset". The check never calls `describe_graph`. The layout check
    `check_describe_graph_lists_frames_and_comments` reads it.
  - **Scenario.** A reader takes the sentence as covered by this check, and changes or removes the layout check
    thinking this one still guards it.
  - **Fix.** Drop the sentence, or point it to the layout check.
  - **Resolution: done**.
    - **Test:** none could fail: a docstring's wording.
    - **Fix:** the sentence says layout's `check_describe_graph_lists_frames_and_comments` reads `describe_graph`'s line
      of a node's comment.

- [x] **HLP-376 · The ambiguity refusal advises `at` when the matches share one position** · `mcp_server/designer_helpers/layout.py:328-333` · confirmed · found 2026-12-08 by two reviewers (Sonnet)
  - **Defect.** The refusal ends `give "at" to name one` whenever `at` wasn't given, and lists only positions.
  - **Scenario.** Two frames "Sized" at (0, 900) that differ in size or colour. The error reads `2 frames titled
    "Sized": at (0, 900), at (0, 900); give "at" to name one`. `at` can't tell them apart, and no op field can, so the
    advice leads nowhere and the error doesn't say how they differ. For comments on different nodes at one spot, `on`
    is what helps, and the hint doesn't name it.
  - **Fix.** When the matches share one position, say they differ in what no op's field tells apart, and drop the
    `at` hint. Name `on` when the comments' nodes differ.
  - **Resolution: done**.
    - **Test:** two unit tests failed, for frames at one spot and for comments on two nodes, and so did the live case.
      They pass after.
    - **Cause:** the hint was fixed text whenever `at` was missing.
    - **Fix:** the hint names `"at"` when the positions differ and `"on"` when the nodes differ. Otherwise the error
      says the matches share one position and differ in the fields it names, which no op's field tells apart.
    - **Also covered:** `describe_graph(frame=)`'s and `open_graph`'s refusal of a repeated title is another tool's,
      left as it is.

- [x] **HLP-377 · `on` given as a number passes the pre-check, then matches no comment** · `mcp_server/designer_helpers/layout.py:324`, `mcp_server/designer_helpers/batch.py:180-186` · confirmed · found 2026-12-08 by two reviewers (Sonnet)
  - **Defect.** `on` isn't among the fields checked as text, and `match_object` compares `node.getIdentifier() == on`
    with `on` as sent. The pre-check finds the node through `_find_node(g, str(value))`.
  - **Scenario.** `"on": 1459934127` as a JSON number. `add_comment` works, since `_node` converts it. `edit_comment`
    and `delete_comment` refuse with `no comment "x" on node 1459934127`, though the comment is on that node.
  - **Fix.** Compare `str(on)`, as every other node field is converted.
  - **Resolution: done**.
    - **Test:** `test_on_given_as_a_number_names_that_node` failed, and live a delete with a numeric `on` failed with
      "no comment". Both pass after.
    - **Cause:** `on` was compared as sent.
    - **Fix:** `match_object` compares `str(on)`.
    - **Also covered:** the other node fields were already converted with `str()`.

- [x] **HLP-378 · `at` must equal the printed whole numbers, where the spec says "matched within its rounding"** · `mcp_server/designer_helpers/layout.py:326` · confirmed · found 2026-12-08 by three reviewers (Sonnet)
  - **Defect.** `_listed_at(o, _node_of(o)) == at` compares the rounded corner with `at` as given.
  - **Scenario.** An agent placed a frame at `[4200.4, 5000]` and names it with that `at`. It is listed at (4200,
    5000), and the op is refused.
  - **Fix.** Round `at` with the listing's `round()` before comparing.
  - **Resolution: done**.
    - **Test:** `test_at_is_rounded_as_the_listing_rounds_it` failed, and live an `at` of `[4200.4, 4999.6]` failed. Both
      pass after.
    - **Fix:** `match_object` rounds `at` with `round()` before comparing.
    - **Also covered:** no other comparison of `at`.

- [x] **HLP-379 · "around N node(s)" is printed when `position` or `size` overrides the fit** · `mcp_server/designer_helpers/layout.py:390`, `:425-426` · confirmed · found 2026-12-08 by a reviewer (Sonnet)
  - **Defect.** `new_frame` prints `around N node(s)` whenever `nodes` is given, and `edit_frame` prints `refitted
    around N node(s)`, also when `position` or `size` then sets the rectangle.
  - **Scenario.** `{"op": "add_frame", "title": "X", "nodes": ["a"], "position": [0, 0], "size": [10, 10]}` prints
    `added frame "X" at (0, 0) size 10x10 around 1 node(s)`, with the frame nowhere near the node.
  - **Fix.** Say what was done: fitted around the nodes only when neither `position` nor `size` overrode it, or say
    both.
  - **Resolution: done**.
    - **Test:** `test_a_frames_line_says_what_its_nodes_set`, five cases, failed, and so did the live frame lines. They
      pass after.
    - **Cause:** the line said "around N node(s)" whenever `nodes` was given.
    - **Fix:** `_fitted` writes what the fit set and what was given, such as `its size fitted around 1 node(s) and its
      position as given`.
    - **Also covered:** the `add_frame` tool's line is unchanged: step 3 removes the tool.

- [x] **HLP-380 · Types vaguer than known in the new layout helpers** · `mcp_server/designer_helpers/layout.py:242-254`, `:303` · confirmed · found 2026-12-08 by a reviewer (Sonnet)
  - **Defect.** `_shown_frame` returns `dict[str, str]` with four fixed keys, and `edit_frame` adds a fifth.
    `match_object(noun: str)` takes only `'frame'` or `'comment'`. `.claude/rules/python.md` asks for the most specific
    type.
  - **Scenario.** A typo in a key, or a third noun, passes mypy.
  - **Fix.** A `TypedDict` for the shown frame, and `Literal['frame', 'comment']` for the noun, through
    `_NAME_FIELDS`.
  - **Resolution: done**.
    - **Test:** none could fail: types, which mypy strict checks. It passes.
    - **Fix:** a `_ShownFrame` TypedDict, and `Noun = Literal['frame', 'comment']` in `batch.py`, typing `_NAME_FIELDS`.
    - **Also covered:** `_traits` stays `dict[str, str]`: it has two shapes, compared as wholes.

- [x] **HLP-381 · A frame's size may be zero or negative** · `mcp_server/designer_helpers/batch.py` (`_check_object_fields`) · confirmed · found 2026-12-08 by a reviewer (Sonnet)
  - **Defect.** `size` is checked as a position: two finite numbers. Designer accepts `setSize(-5, 0)` and reads it
    back (the probe of 2026-12-08, before the plan).
  - **Scenario.** `{"op": "edit_frame", "frame": "Wear", "size": [0, -50]}` leaves a frame of no area that the user
    can't see or grab.
  - **Fix.** Refuse a size whose sides aren't both above 0, before any op runs.
  - **Resolution: done**.
    - **Test:** two unit rows and the live case "a size of no area" failed: nothing was refused, and live the frame was
      resized to 0x-50. They pass after.
    - **Fix:** `_check_object_fields` refuses `size must be above 0` before any op runs.
    - **Also covered:** no other size field.
  - Questioned by HLP-383 (2026-12-08)

- [x] **HLP-382 · A frame's `nodes` fit takes every node as 96 high, so it cuts a taller node** · `mcp_server/designer_helpers/layout.py` (`_fit`) · confirmed · found 2026-12-08 by the developer (Opus)
  - **Defect.** `_fit` boxes each node as a 96-unit square around its centre. A node's body grows with the ports
    Designer shows (GUIDE.md, a node's body): a Tile Sampler's reaches 101 below its centre.
  - **Scenario.** `add_frame` or `edit_frame` with `nodes` holding a Tile Sampler draws the frame across the node's
    lower part.
  - **Fix.** With the graph in the editor, fit around each node's body as `getGraphNodeBBox` gives it, as the
    comment's default spot does. Otherwise keep the 96-unit square, and say so in the result line.
    `arrange_graph`'s and `open_graph`'s fits are outside the branch.
  - **Resolution: done**.
    - **Test:** live, the editor check failed: the frame around a Tile Sampler was 176x206, not 176x312. The out-of-editor
      lines failed in the layout checks, and `_fitted`'s unit cases too. All pass after.
    - **Cause:** `_fit` boxed each node as a 96-unit square.
    - **Fix:** with the graph in the editor, `_fit` reads each body with `getGraphNodeBBox` (`_body`). Otherwise it
      keeps the 96-unit squares, and the line says so.
    - **Also covered:** `arrange_graph` and `open_graph` are unchanged, through `_nodes_bbox`'s default `view=None`.

- [x] **SRV-348 · Two sentences of `apply_edits`' text say less than the code does** · `mcp_server/server_tools/edits.py:144`, `:164` · confirmed · found 2026-12-08 by a reviewer (Sonnet)
  - **Defect.**
    - The docstring says "Other mistakes (a missing field, a wrong connector or parameter id, a bad value) show only
      when their op runs". For the six new ops, a missing field, a bad colour, size or `at`, and an edit with nothing
      to change are refused before any op runs.
    - `OPS` says "nodes and on take refs and node ids". For `edit_comment` and `delete_comment`, a ref names a node
      added in the call, which had no comment when the call began, so it is always refused.
  - **Scenario.** An agent believes a missing `title` could leave earlier ops applied, or names a comment by a ref.
  - **Fix.** Narrow both sentences to what the code does.
  - **Resolution: done**.
    - **Test:** none could fail: docs.
    - **Fix:** the docstring lists the frame and comment ops' mistakes refused before any op runs, and `OPS` says `on`
      takes a ref only in `add_comment`.
  - Questioned by SRV-350 (2026-12-08)

- [x] **TST-1307 · A new docstring points to PLAN.md** · `tests/test_all_tools/layout/checks.py:852` · confirmed · found 2026-12-08 by a reviewer (Sonnet)
  - **Defect.** `check_undo_edits_takes_back_a_call_of_frame_and_comment_ops` ends "(designer_rollback.py; PLAN.md's
    measured undo)". PLAN.md is deleted in the branch's last commit. TST-1305 removed the same pattern from step 1's
    docstrings.
  - **Scenario.** After the merge, a reader follows the pointer to a file that isn't there.
  - **Fix.** Drop "PLAN.md's measured undo".
  - **Resolution: done**.
    - **Test:** none could fail: docs.
    - **Fix:** "PLAN.md's measured undo" is dropped.

- [x] **TST-1308 · The refit check can't see whether a refit moves the frame** · `tests/test_all_tools/layout/checks.py:497-540` · confirmed · found 2026-12-08 by a reviewer (Sonnet)
  - **Defect.** Only node `b` moves, down. Node `a` sets the frame's corner and never moves, so the check expects
    `position (3912, 1882) -> (3912, 1882)`.
  - **Scenario.** A `_set_frame` that fitted the size but dropped `setPosition` would still pass.
  - **Fix.** Move `a` up and left too, and expect the new corner in the line and the listing.
  - **Resolution: done**.
    - **Test:** the refit check now moves `a` too, and expects the corner (3812, 1782) and the size 576x606. It passes.
    - **Fix:** the check itself.

- [x] **TST-1309 · A failure of the editor check prints the edit's text, not the measurement's** · `tests/test_all_tools/editor_open_and_zoom/checks.py:482` · confirmed · found 2026-12-08 by a reviewer (Sonnet)
  - **Defect.** `raise RuntimeError('the body was not read: %s' % t.strip()[-200:])` prints `t`, the `apply_edits`
    result. The text that failed to parse is `measured`. The inline `BODY` also lacks the `None` guard
    `node_body_facts.py`'s `body()` has for a view with no graph.
  - **Scenario.** When `BODY` raises in Designer, the message shows the edit's success line and hides the error.
  - **Fix.** Print `measured`, and give `BODY` the guard.
  - **Resolution: done**.
    - **Test:** none could fail: an error path.
    - **Fix:** the error prints `measured`, and `BODY` has the guard for a view with no graph.
  - Questioned by TST-1312 (2026-12-08)

- [x] **TST-1310 · The node-body facts: the check's docstring, GUIDE.md and README.md claim more than it measures** · `tests/test_all_tools/editor_open_and_zoom/designer_scripts/node_body_facts.py:1-20`, `tests/test_all_tools/editor_open_and_zoom/checks.py:435-449`, `mcp_server/GUIDE.md:205-211`, `README.md:104` · confirmed · found 2026-12-08 by two reviewers (Sonnet)
  - **Defect.**
    - "As the graph view draws it" and "clears what the graph view draws of the node": the script prints
      `getGraphNodeBBox`'s numbers. It reads the node's item only to test that the comment's top is at or below the
      item's bottom, never printing the item's rectangle or its children's.
    - "A body grows with the ports Designer shows", "a port for each and one more": nothing counts ports. Only a
      levels node at 96 and a Pixel Processor fed four images at 138.67 are measured.
    - The docstring credits the check with where `add_comment` puts a comment, in and out of the editor. The check
      never calls `add_comment`: layout's `check_a_nodes_comment_goes_below_a_96_unit_node_out_of_the_editor` and the
      editor's `check_a_nodes_comment_goes_below_its_body_in_the_editor` do. That is TST-1306's pattern.
    - README.md:104 says "a node's comment below its node", without the condition the result line gives: out of the
      editor, a node taller than 96 hides the comment's top.
    - `OPS` and GUIDE.md say "goes below the node". The body is read when the op runs, so a later `connect` in the
      same call can grow a Pixel Processor's body over the comment.
  - **Scenario.** A reader relies on a fact no check keeps.
  - **Fix.** Narrow each sentence to what is measured. Point the facts docstring to the two checks that call
    `add_comment`. Give README the condition, and `OPS` "as the node is when its op runs".
  - **Resolution: done**.
    - **Test:** none could fail: docs.
    - **Fix:** the facts script's and check's docstrings, GUIDE.md, README.md and the layout comments are narrowed to
      what is measured, and point to the op checks for where `add_comment` puts a comment. README gives the editor
      condition, and `OPS` says "as the node is when its op runs". No new measurement.
  - Questioned by SRV-349 (2026-12-08)

- [x] **TST-1311 · "`position` and `size` set it, over what `nodes` gave" has no check** · `mcp_server/designer_helpers/layout.py` (`_set_frame`), `tests/test_all_tools/layout/checks.py` · confirmed · found 2026-12-08 by a reviewer (Sonnet)
  - **Defect.** No live check or unit test passes `nodes` together with `position` or `size`, in `add_frame` or
    `edit_frame`.
  - **Scenario.** Reordering `_set_frame`'s three `if` blocks would let `nodes` win, and nothing would fail.
  - **Fix.** A live add and edit with `nodes` and `position` and `size`, expecting the given rectangle in the
    listing.
  - **Resolution: done**.
    - **Test:** `check_position_and_size_set_a_frame_over_its_nodes`, for `add_frame` and `edit_frame`. Its rectangles
      passed before the fix, the behaviour being there. Its lines failed before HLP-379's fix. It passes after.
    - **Fix:** the check itself.

- [x] **HLP-383 · A size between 0 and 1 still makes a frame of no area** · `mcp_server/designer_helpers/batch.py:207-209` · confirmed · follows HLP-381, generation 2 · found 2026-12-08 by a reviewer (Sonnet)
  - **Defect.** The pre-check refuses `min(xy) <= 0`. Designer keeps whole units of a size, dropping the fraction
    (`setSize(200.4, 150.6)` reads back 200x150, the check of HLP-381's fix).
  - **Scenario.** `"size": [0.5, 100]` passes, and Designer keeps 0x100: the frame HLP-381 named, which the user can't
    see or grab. `OPS` says "A size must be above 0, and Designer keeps whole units of it", which don't fit together
    below 1.
  - **Fix.** Refuse a side below 1, and say "at least 1" in `OPS`.
  - **Resolution: done**.
    - **Test:** the `test_a_bad_value_is_refused` row `size [0.5, 100]` didn't raise, and the live case
      `edit_frame "Unique" size [0.5, 100]` left the frame 0x100. Both pass after.
    - **Cause:** the pre-check refused `min(xy) <= 0`, and Designer drops a size's fraction.
    - **Fix:** `_check_object_fields` refuses `size must be at least 1` before any op runs, and `OPS` says so.
    - **Also covered:** no other field sets a frame's size. A `nodes` fit gives sides of at least 80.

- [x] **SRV-349 · Three sentences still say more than the checks measure** · `mcp_server/server_tools/edits.py:150-154`, `README.md:104` · confirmed · follows TST-1310, generation 2 · found 2026-12-08 by two reviewers (Sonnet)
  - **Defect.**
    - `OPS`' new `add_frame` sentence says "a taller one (more ports) may reach past the frame". TST-1310 dropped
      "(more ports)" elsewhere, since nothing counts ports. It also says "The line says what the fit set, and which",
      while the line names the 96-unit square only when bodies weren't measured.
    - `add_comment`'s "as the node is when its op runs": no check puts an op that grows the node before
      `add_comment` in one call.
    - README.md:104 gives the editor condition after the frame's clause, so it reads as the frame's alone. The
      comment's clause reads flat. The same row says a frame's name matching none or several changes nothing, and a
      comment's does the same.
  - **Scenario.** An agent takes the port count as the rule for which nodes are taller, or reads README's comment
    clause as holding out of the editor.
  - **Fix.** Narrow: drop "(more ports)", say the line names the 96-unit squares when it uses them, drop "as the node
    is when its op runs", and give README's comment clause its own condition and the comment's name its refusal.
  - **Resolution: done**.
    - **Test:** none could fail: docs.
    - **Fix:** `OPS` drops "(more ports)" and "as the node is when its op runs", and says the line names the 96-unit
      squares when it took them. README gives both clauses the editor condition, and names a comment's name with a
      frame's.
    - **Also covered:** no "(more ports)", "when its op runs" about a node, or "above 0" is left in `mcp_server`,
      README.md or the tests.

- [x] **SRV-350 · `apply_edits`' docstring still files some refusals made before any op runs under "show only when their op runs"** · `mcp_server/server_tools/edits.py:164-173` · confirmed · follows SRV-348, generation 2 · found 2026-12-08 by a reviewer (Sonnet)
  - **Defect.** The docstring lists the frame and comment ops' missing fields, bad size, colour or `at`, edit of
    nothing and names. It leaves out other refusals the pre-check makes for them: a title, text or name that isn't
    text, `nodes` that isn't a non-empty list, a name an earlier op of the call deletes or whose node it deletes, and
    identical copies all taken by earlier ops. "Other mistakes (..., a bad value) show only when their op runs" then
    covers them by omission.
  - **Scenario.** An agent expects `[delete_comment "x", edit_comment "x" ...]` to apply the delete and stop. The call
    is refused whole.
  - **Fix.** Say "a node op's bad value", and add a sentence to the frame and comment ops' list for the others.
  - **Resolution: done**.
    - **Test:** none could fail: a docstring.
    - **Fix:** the docstring lists what refuses the whole batch in three bullets, the frame and comment ops' text and
      `nodes` checks, deletes by earlier ops and copies all taken among them. Then "Other mistakes (a node op's missing
      field or bad value, a wrong connector or parameter id) show only when their op runs".

- [x] **TST-1312 · The editor check's error now hides the `apply_edits` result** · `tests/test_all_tools/editor_open_and_zoom/checks.py:481-486` · confirmed · follows TST-1309, generation 2 · found 2026-12-08 by a reviewer (Sonnet)
  - **Defect.** When the call fails and is taken back, `sampler` is `''`, `BODY` raises, and the error prints only
    `measured`, so the call's refusal in `t` is never shown.
  - **Scenario.** The likely failure while the code is being worked on, a refused call, reports a traceback of
    `getNodeFromId('')`.
  - **Fix.** Raise with `t` when `sampler` is empty, before measuring.
  - **Resolution: done**.
    - **Test:** none could fail: an error path of the check.
    - **Fix:** when `sampler` is empty, the check raises with the call's text `t` before measuring.
    - **Also covered:** layout's out-of-editor check already puts `t` in its error.

- [x] **SRV-351 · A frame colour's 0..1 range and what a frame's description is left with the removed tool** · `mcp_server/server_tools/edits.py:80`, `:148-152` · confirmed · found 2026-12-08 by a reviewer (Sonnet)
  - **Defect.** The removed `add_frame` tool described `color` as `[r, g, b(, a)] 0..1` and `description` as "Text
    shown in the frame". `OPS` gives `"color"?: [r, g, b(, a)]` and "A colour's alpha is 1 if left out", and no
    sentence says the channels run 0 to 1 or what the description is. GUIDE.md doesn't say either.
  - **Scenario.** An agent sends `"color": [255, 0, 0]`. `_rgba` checks the count and that the numbers are finite, so
    the colour reaches Designer out of range.
  - **Fix.** Say in `add_frame`'s paragraph of `OPS` that a colour's channels run 0 to 1 and that the description is
    the text shown in the frame.
  - **Resolution: done**.
    - **Test:** none could fail: a parameter's description.
    - **Fix:** `OPS`' `add_frame` paragraph says "A colour's channels run 0 to 1, and its alpha is 1 if left out. The
      description is the text shown in the frame."
    - **Also covered:** every parameter description and docstring of the two removed tools, compared with `OPS`: these
      two facts were the only ones missing. `_rgba` still takes a channel out of range, as the entry's Fix asked only
      for the docs.

- [x] **HLP-384 · `open_graph`'s whole-graph fit leaves out a node's comment, which the ops now put below its node** · `mcp_server/designer_helpers/editor.py:146-155` · confirmed · found 2026-12-08 by a reviewer (Sonnet)
  - **Defect.** `_whole_graph_rect` keeps only free comments, `o.getParent() is None`, as its docstring says "one
    attached to a node sits with it". That held when `add_comment` left a node's comment on the node's centre.
    `add_comment` now puts it 32 below the node's body by default.
  - **Scenario.** A graph whose lowest node has a comment. `open_graph`'s default fit ends at the node's bottom, and
    cuts the comment off.
  - **Fix.** Take a node's comment at its position in the graph's coordinates, as `_listed_at` gives it, as the free
    comments are taken, and correct the docstring.
  - **Resolution: done**.
    - **Test:** `editor_panels_and_fit`'s `check_open_graph_fits_a_nodes_comment_far_from_its_node`: a blur, the
      graph's lowest node, with a comment placed at (-48, 1800) by an `add_comment` op, then `open_graph`. Before the
      fix it failed, the view fitted to "0 comment(s)" without the comment's corner. It passes after. At the default
      spot, 32 below the body, the fit's padding holds the comment anyway: the case needs a comment placed away from
      its node, which `position` allows.
    - **Cause:** `_whole_graph_rect` kept only comments without a node, as made on the node's centre.
    - **Fix:** `_whole_graph_rect` takes every comment's corner in the graph's coordinates through `_listed_at`, and its
      docstring and GUIDE.md's line on the fit say every comment.
    - **Also covered:** no other filter of a node's comments in the helpers. The other fits (nodes, a frame, a rect)
      read no comments. The inline far-comment check of `run()` became a function beside the new one, unchanged.
  - Questioned by HLP-387 (2026-12-11)

- [x] **HLP-385 · `match_object` takes `name` and `on` as `Json`, where the pre-checks give a text and a node's name** · `mcp_server/designer_helpers/layout.py:318-320`, `mcp_server/designer_helpers/batch.py:236` · confirmed · found 2026-12-11 by two reviewers (Opus)
  - **Defect.** `def match_object(g, objects, noun: Noun, name: Json, on: Json, at)`. By the time `_match_named` calls
    it, `_NEEDS` and `_check_object_fields` have refused a missing or non-text `frame` or `comment`, so `name` is a
    `str`. The node loop has refused an `on` whose `str()` names no node or ref, so `on` is a `str`, an `int` (HLP-377)
    or `None`. `.claude/rules/python.md`, "The most specific type that fits".
  - **Scenario.** No user sees it today. A later caller passing a non-text name gets no mypy error, and matches nothing.
  - **Fix.** `name: str`, narrowed once in `_match_named`, and `on` narrowed as far as the node loop allows. One
    reviewer suggested `str | int | None`, the other leaving `on` as it is: the developer takes the narrowest type a
    check backs.
  - **Resolution: done**.
    - **Test:** a scratch mypy run on `match_object(g, [], 'frame', 5, ['not', 'a', 'node'], None)` reported nothing
      before the fix, and arg-type errors on the 4th and 5th arguments after.
    - **Cause:** `match_object` took the parsed JSON's type, though its only caller passes values already checked.
    - **Fix:** `match_object(name: str, on: str | None)`. `_match_named` casts `name`, which `_check_object_fields`
      checked, and turns `on` into text once, so `match_object` no longer calls `str(on)`.
    - **Also covered:** `_match_named` is `match_object`'s only caller.

- [x] **TST-1313 · The self-test's new frame and comment helpers take free strings and unchecked JSON** · `tests/test_all_tools/common.py:861`, `:871-882` · confirmed · found 2026-12-11 by a reviewer (Opus)
  - **Defect.** `_delete_graph_objects(c, kind: str, getter: str, names)` takes only `'SDGraphObjectFrame'` with
    `'getTitle'`, or `'SDGraphObjectComment'` with `'getDescription'`: a `Literal` fits, as HLP-380 did for `noun`.
    `frame_descriptions` returns `json.loads(...)`'s implicit `Any`, unpacked into `list[tuple[str, str]]` with no
    check, where `.claude/rules/python.md` asks for `object` until parsed JSON is checked.
  - **Scenario.** No check fails today. A typo in `kind` makes the clean-up's script fail, and
    `_delete_graph_objects` reads no result, so the clean-up leaves the check's objects in the graph without a word.
  - **Fix.** One `Literal` naming the noun, mapped to the class and getter, and the JSON read as `object` and checked.
  - **Resolution: done**.
    - **Test:** the scratch mypy run accepted `_delete_graph_objects(c, 'SDGraphObjectFrme', ...)` before and refuses
      it after. In the new `tests/unit/test_selftest_objects.py`, three malformed payloads (`[[1, 2]]`, `[["A"]]` and a
      dict) returned wrong types or raised a bare `ValueError` before, and raise the check's error after.
    - **Fix:** `_delete_graph_objects(c, noun: Literal['frame', 'comment'], names)`, mapped through `_GRAPH_OBJECTS`.
      `frame_descriptions` reads the JSON as `object`, checks it is a list of text pairs, and raises otherwise.
    - **Also covered:** no other helper in `common.py` takes the free class and getter strings these did.
  - Questioned by TST-1317 (2026-12-11)

- [x] **TST-1314 · `layout`'s time in `CATEGORIES` is "2 s", where the category now takes about 14.5 s** · `tests/test_all_tools/categories.py:84` · measured · found 2026-12-11 by a reviewer (Opus)
  - **Defect.** `layout.run,  # 2 s: ...`. The branch added about a dozen checks to the category. `CATEGORIES` runs the
    slowest first, so that a pool's last categories are short (`categories.py:34`).
  - **Scenario.** The runner timed `alone.run(layout.run)` in a fresh Designer four times: 14.49 to 14.65 s for the
    category, 13.56 to 13.70 s for its checks alone. `layout` stands near the end of the list, after `lookup` (6 s),
    where its place by time is between `inputs` (15 s) and `bridge` (11 s).
  - **Fix.** Write the measured figure, and move `layout` to its place by time.
  - **Resolution: done**.
    - **Test:** the developer timed `layout`'s `run_category` in a Designer just started: 15.29 s and 15.22 s.
    - **Fix:** `layout` moves after `inputs` (15 s) and before `bridge` (11 s), its comment in the others' form.
    - **Also covered:** `editor_open_and_zoom`'s figure (16 s) wasn't measured again after its new checks.

- [x] **TST-1315 · The node-body facts expect a Pixel Processor 138.67 high, where Designer 16.1.0 draws it 136.67** · `tests/test_all_tools/editor_open_and_zoom/designer_scripts/node_body_facts.py`, `mcp_server/GUIDE.md` · measured · found 2026-12-11 by the developer (Opus)
  - **Defect.** The facts lines and GUIDE.md give a Pixel Processor fed four images a body 138.67 high, from Designer
    16.0.7. Designer 16.1.0, installed 2026-12-10, draws it 136.67 high.
  - **Scenario.** Three facts lines of `editor_open_and_zoom` failed in every run on 16.1.0: the body measured
    y -68.33..68.33 where -69.33 was expected, and the comment's default spot 100.33 where 101.33 was.
  - **Fix.** Expect what 16.1.0 draws, and say so in GUIDE.md.
  - **Resolution: done**.
    - **Test:** the three lines failed in every run before the fix, and pass after.
    - **Cause:** Designer 16.1.0 draws a body max(96, 21·n + 31.67) high, n being the ports shown on its busier side,
      where 16.0.7 drew 21.33·n + 32. The developer's probe: a Pixel Processor fed 0 to 8 images measured 96 up to 3
      ports, then 115.67 to 220.67 for 4 to 9; a Tile Sampler 199.67.
    - **Fix:** `node_body_facts.py`'s expected values and docstring, and GUIDE.md's "136.67 high". GUIDE.md states no
      formula, since the check measures the four-image case only.
    - **Also covered:** no other doc states 138.67 or the formula. `_below`'s fixed offset (-48, 80) out of the editor
      still clears a 96-unit node's item on 16.1.0.

- [x] **TST-1316 · GUIDE.md says 200 apart keeps every node's comment off the node below, which holds for 96-unit nodes only** · `mcp_server/GUIDE.md:63-66` · confirmed · follows HLP-387, generation 3 · found 2026-12-11 by two reviewers (Opus)
  - **Defect.** GUIDE.md: "give `arrange_graph` a `spacing` of [200, 200] when nodes carry comments: at its default
    150, a comment of one line reaches into the node below, and 200 apart, comments of one and two lines reach none."
    The check behind it, `check_a_column_200_apart_keeps_each_nodes_comment_off_the_node_below`, arranges Levels nodes
    only (`editor_open_and_zoom/checks.py:556`), 96 units high.
  - **Scenario.** A node's default comment starts 32 below its body. A Tile Sampler is 199.67 high on Designer 16.1.0
    (TST-1315). In a column 200 apart, a Tile Sampler's comment starts at +131.83 from its centre, where the next
    Tile Sampler's body starts at +100.17: every comment lies on the next node. A Pixel Processor fed four images
    (136.67) gets a two-line comment about 9 into the next body. An agent following the sentence in a material graph
    still gets the look HLP-387 was about.
  - **Fix.** Generation 3, on the docs only: narrow the sentence to what the check measured, nodes 96 units high, and
    say a taller node needs more room. It adds no check.
  - **Resolution: done**.
    - **Test:** the docs tests, and a reading against the column check, which arranges Levels nodes only.
    - **Fix:** GUIDE.md gives the `spacing` of [200, 200] "when nodes 96 units high carry comments", with the results
      at 150 and 200 as measured, and adds "A taller node, such as a Tile Sampler, needs more room". No check added,
      as generation 3 allows.

- [x] **TST-1317 · `_GRAPH_OBJECTS` is typed with free-string keys, where they are the two nouns** · `tests/test_all_tools/common.py:862` · confirmed · follows TST-1313, generation 2 · found 2026-12-11 by a reviewer (Opus)
  - **Defect.** `_GRAPH_OBJECTS = {'frame': (...), 'comment': (...)}` is inferred as `dict[str, tuple[str, str]]`, while
    `_delete_graph_objects` takes `noun: Literal['frame', 'comment']`. `.claude/rules/python.md`, "The most specific
    type that fits".
  - **Scenario.** No check fails today. mypy accepts a misspelled key added to the map.
  - **Fix.** Annotate it `dict[Literal['frame', 'comment'], tuple[str, str]]`.
  - **Resolution: done**.
    - **Test:** a scratch mypy run on `_GRAPH_OBJECTS['coment'] = (...)` found nothing before the fix, and
      `Invalid index type "Literal['coment']"` after.
    - **Fix:** `_GRAPH_OBJECTS: dict[Literal['frame', 'comment'], tuple[str, str]]`.

- [x] **HLP-388 · With Designer's Home screen in front, a frame's `nodes` fit takes a comment as its corner, and its line says it measured it** · `mcp_server/designer_helpers/layout.py` (`_fit`, `_comment_boxes`, `_drawn_objects`), `mcp_server/designer_helpers/editor.py:109` · measured · follows HLP-387, generation 3 · found 2026-12-11 by a reviewer (Opus)
  - **Defect.** `_fit` counts as measured when `_graph_view_id(g)` finds a view, from the UI manager. `_drawn_objects`
    reads the comments' rects from whichever graph view is visible (`_graph_view(mw)`), and `_comment_boxes` falls back
    to a comment's corner when it finds none. While the Home screen shows, every panel is invisible, yet the graph
    keeps its view id. HLP-387's resolution named this fallback "not worth a line: it can't happen with the graph in the
    editor".
  - **Scenario.** The runner's probe, in a Designer 16.1.0 of its own: a Levels node with a three-line comment,
    `open_graph`, then:
    - Control, panels visible: `add_frame` with `nodes` gave a frame 176x294, holding the comment's drawn rect
      (y 80..136).
    - With Home shown again through Help › "Home screen...": one graph view, bound to the graph, and no visible
      `QGraphicsView`. The same op gave a frame 176x238, ending at y 120, 16 above the comment's drawn bottom. Its line
      read "fitted around 1 node(s) and their 1 comment(s)", without the note about corners.
    - The call left Home showing. `open_graph` closed it.
  - **Fix.** Count the fit as measured only when the graph view `_drawn_objects` reads is there, so the line names the
    96-unit squares and the corners when the fit took them. The edit must not close the user's Home screen. Look for
    the same pattern where the view id stands for a visible view: `_fit_area` and `_below` among them.
  - **Resolution: done**.
    - **Measured first** (Designer 16.1.0, Home shown through Help › "Home screen..."): the graph keeps its one view id,
      and no `QGraphicsView` is visible. `getGraphNodeBBox` by that view id still reads a Tile Sampler's body right
      (199.667), and `_below` still puts a default comment right, at (-48, 132). `add_frame` measured the body but took
      the comment as its corner, with nothing in its line.
    - **Test:**
      - Unit: `FITTED`'s new `corners` column and row, `test_a_frames_fit_takes_a_comment_as_its_corner_while_no_graph_view_is_visible`
        and `test_a_frames_fit_takes_its_nodes_comments_as_the_graph_view_draws_them` failed before the fix (`_fitted`
        took no sixth argument, `_fit` returned 3 values), and pass after.
      - Live: `editor_open_and_zoom`'s new
        `check_a_frames_nodes_fit_behind_the_home_screen_takes_comments_as_their_corners`, a Tile Sampler with a
        three-line comment, failed on the committed helpers: Home in front, the frame 176x341 (the body measured, the
        comment as its corner), no note in its line. It passes after, and asserts Home still in front after the call.
        `editor_open_and_zoom` whole passed 77 of 77, the check showing Home in its middle.
    - **Cause:** `_fit` counted as measured whenever the graph had a view id. Behind Home the graph keeps it, so the
      bodies are measured right, but no graph view is visible, and `_comment_boxes` took each comment as its corner.
    - **Fix:** `_fit` returns `(rect, measured, comments, corners)`. `_drawn_objects()` gives None when no graph view
      is visible, and `corners` is then true. `_fitted`'s line ends ", each comment taken as its top-left corner: the
      graph view isn't visible, as behind Designer's Home screen, so a comment's text may reach past the frame".
      `OPS` and GUIDE.md say so. The entry suggested counting the whole fit as unmeasured: the lead accepted the
      developer's form, since the bodies read right behind Home, and 96-unit squares there would make a frame
      wrong where it can be right.
    - **Also covered:** `_below` takes the view id alone, which stays right behind Home. `open_graph` closes Home
      before `_fit_area`, `_whole_graph_rect` and its node focus, which now read the visible view directly. No other
      helper takes the view id for a visible view.
  - Note (2026-12-11): its Also covered says `open_graph`'s node focus reads the visible view directly. The node
    focus takes `_graph_view_id`, after `open_graph` closed Home: only `_fit_area` and `_whole_graph_rect` read the
    visible view.
  - Questioned by HLP-389 (2026-12-11)

- [x] **AGT-155 · The live-check skill says the Home screen can't be shown again once closed** · `.claude/skills/live-check/SKILL.md:76-77` · measured · found 2026-12-11 by the runner (Sonnet)
  - **Defect.** "the Home screen check (no panel visible while it shows), measurable only right after a fresh start,
    since Home can't be shown again once closed."
  - **Scenario.** The runner's probe for HLP-388 showed Home again in a running Designer 16.1.0: Help › "Home
    screen..." (the menu `&Help`, after its `aboutToShow`), triggered in a script, made the window's stack 2 pages
    again, Home current, at once. An agent reading the skill takes a check of Home for one that only a fresh start can
    make.
  - **Fix.** Correct the sentence, naming the Help action.
  - **Resolution: done**.
    - **Test:** the docs tests, and a reading against the runner's measurement and HLP-388's check, which shows Home so.
    - **Fix:** the skill says the start check reads the Home screen Designer shows as it starts, and that Help › "Home
      screen..." shows it again in a running Designer, as HLP-388's check does. GUIDE.md, Designer UI, records the
      action.
    - **Also covered:** `tests/test_all_tools/__main__.py` said the same of `check_the_start`: its docstring, its skip
      reason and a comment, all corrected.

- [x] **HLP-389 · A comment whose drawn box isn't found in a visible graph view is taken as its corner, and the line says nothing of it** · `mcp_server/designer_helpers/layout.py:163-166`, `:337-347` · confirmed · follows HLP-388, generation 4 · found 2026-12-11 by a reviewer (Opus)
  - **Defect.** `_fit` returns `drawn is None` as `corners`, so the line notes corners only when no graph view is
    visible. `_comment_boxes` also takes a comment as its corner when the visible view has no item at its corner, "as
    is the box of a comment whose item isn't found", its docstring says. The line then reads "fitted around 1 node(s)
    and their 1 comment(s)", with no note. HLP-388 covered one state, the Home screen, rather than the cause: an item
    not found.
  - **Scenario.** The states that reach it are unmeasured: a comment the user selected, if Designer raises its z above
    -100; a node's function graph in front of the compositing graph, if the latter keeps its view id. In either, the
    frame ends 40 below the comment's corner, a comment of two lines or more hangs out of it, and the line says the
    comment was taken in (`.claude/rules/docs.md`, Outcome lines say what happened).
  - **Fix.** One rule, as AGENTS.md's "Rethink the design when fixes chain" asks: `_comment_boxes` gives how many
    comments it found no drawn box for, the line notes them whenever there are any, whatever the reason, and `_fit`'s
    `corners` comes from that count. It covers the Home screen and every other case without telling them apart.
    `_CORNERS` names the comments the graph view doesn't draw. While there, two sentences narrowed to what the code and
    checks show: `_graph_view_id`'s docstring ("None when no view shows it", where the id stays behind the Home
    screen), and README.md:319's "behind the Home screen too", which reads as if the comment's default spot behind Home
    were checked.
  - **Resolution: done**.
    - **Test:** in `test_batch_objects.py`, failing before the fix and passing after:
      `test_a_frames_fit_counts_a_comment_the_graph_view_doesnt_draw_as_its_corner`, case "its item not in the view"
      (`_fit` flagged no corner, though it took the comment as its corner);
      `test_open_graphs_fit_of_nodes_says_when_it_took_a_comment_as_its_corner`, same case (`open_graph`'s line said
      only "1 node(s) and their 1 comment(s)"); two new `FITTED` rows. Live, the Home screen check failed on the old
      line, then passed on the new one.
    - **Cause:** `_fit` flagged corners only when no graph view was visible, while `_comment_boxes` also took a comment
      as its corner when the visible view had no item at its corner, and said nothing.
    - **Fix:** one rule. `_comment_boxes` gives each box and how many comments it found no drawn box for, whatever the
      reason, and `_with_comments` and `_fit` pass the count on. With the bodies measured, the frame's line counts them:
      "…and their 2 comment(s), 1 of the comments taken as their top-left corner(s), as the graph view doesn't draw
      them, so a comment's text may reach past the frame" (`_undrawn`). Out of the editor the line stays, its reason
      exact. `OPS` and GUIDE.md give the Home screen as an example, not as the rule.
    - **Also covered:** `open_graph`'s `_fit_area` line and `_whole_graph_rect`'s description count undrawn comments
      with the same phrase. `_graph_view_id`'s docstring says g's view id stays while the Home screen hides the view.
      README.md:319 says "a frame's fit behind the Home screen".

- [x] **HLP-390 · A comment taken as its corner is a box of no size, so `open_graph` of a graph holding only comments can fail on a `rect` the call never gave** · `mcp_server/designer_helpers/layout.py:346`, `mcp_server/designer_helpers/editor.py:112-114`, `:160` · confirmed · follows HLP-387, generation 3 · found 2026-12-11 by a reviewer (Opus)
  - **Defect.** A corner's box is `(x, y, x, y)`, where on `main` a free comment's was `(x, y, x + 1, y + 1)`.
    `_whole_graph_rect` passes the boxes on to `_fit_area`, which refuses `w <= 0 or h <= 0` with "rect is [x, y,
    width, height] with a positive width and height".
  - **Scenario.** A graph whose only objects are one free comment, or comments sharing an x or a y, with the Graph
    panel closed or tabbed behind another. `open_graph` printed "could not fit the view: the graph view is not visible
    in Designer" on `main`, and now "could not fit the view: rect is [x, y, width, height] with a positive width and
    height", naming a `rect` the call never gave.
  - **Fix.** A corner's box is one unit, as on `main`.
  - **Resolution: done**.
    - **Test:** `test_open_graph_of_comments_alone_with_the_graph_panel_hidden_says_the_view_isnt_visible`, one free
      comment and no graph view visible: `_fit_view_to` raised the `rect` message before the fix, and raises "the graph
      view is not visible in Designer" after, the area (10, 20, 1, 1).
    - **Cause:** a corner's box was `(x, y, x, y)`, where on `main` it was one unit.
    - **Fix:** `_comment_boxes` makes a corner's box `(x, y, x + 1, y + 1)`. A frame fitted around a comment's corner
      is one unit taller, out of the editor or behind Home: `layout`'s out-of-editor check expects 476x239, and the
      Home screen check the size with the unit, their docstrings saying so.

- [x] **TST-1318 · The unit tests' fake frame calls its default colour Designer's** · `tests/unit/describe_fakes.py:167-168` · confirmed · follows HLP-386, generation 2 · found 2026-12-11 by a reviewer (Opus)
  - **Defect.** "its colour, Designer's default unless given", the default being (0.1, 0.55, 1, 0.25). HLP-386
    measured that Designer 16.1.0 gives each new frame another colour. (0.1, 0.55, 1, 0.25) is now `_FRAME_COLOR`, the
    colour `add_frame` sets.
  - **Scenario.** A maintainer reading the fake takes Designer to have a fixed default colour, the belief HLP-386 found
    false.
  - **Fix.** Name the default as `add_frame`'s, `_FRAME_COLOR`.
  - **Resolution: done**.
    - **Test:** the docs tests.
    - **Fix:** the fake frame's docstring names its default colour as the one `add_frame` gives a frame without one
      (`_FRAME_COLOR`, `designer_helpers/layout.py`).

- [x] **TST-1320 · ROADMAP item 90 still gives the Renderer menu's names as Designer 16.0.7's** · `ROADMAP.md:242` · confirmed · follows TST-1319, generation 2 · found 2026-12-11 by a reviewer (Opus)
  - **Defect.** Open item 90: "the Renderer menu's names (Rasterizer, GPU Pathtracer, OpenGL), measured only on
    macOS (`designer_helpers/scene3d.py`)". It states what the menu lists, with no date or version, and the file it
    cites now records 16.1.0's "GPU path tracer". TST-1319's Also covered renamed item 80 and missed this one.
  - **Scenario.** Someone working on item 90, the Windows set-up, looks for "GPU Pathtracer" in Designer 16.1.0's
    Renderer menu, which has no such entry.
  - **Fix.** Give 16.1.0's names.
  - **Resolution: done**.
    - **Test:** the docs tests, and a reading against `scene3d.py`'s docstring: no unchecked ROADMAP item names the old
      renderer now.
    - **Fix:** the lead wrote "(Rasterizer, GPU path tracer, OpenGL, on Designer 16.1.0)", a Markdown change alone.
