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

**Last used:** PLG-45, SRV-323, HLP-370, INS-51, TST-1189, AGT-139.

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
| Low-medium | 0 | 9 |
| Low | 0 | 50 |
| **Total** | **0** | **59** |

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
| 2026-12-02, step 1 (the measurements) | Opus (developer) | 1 | 0 | 0 | 544,215 | 42 min |
| 2026-12-02, first review (step 1) | Sonnet | 2 | 7 [1 Low-medium, 6 Low] | 7 [1 Low-medium, 6 Low] | 436,565 | 12 min |
| 2026-12-02, the first review's fixes | Opus (developer) | 1 | 0 | 0 | 126,271 | 17 min |
| 2026-12-02, second review (the first review's fixes) | Sonnet | 1 | 3 [3 Low] | 3 [3 Low] | 185,463 | 10 min |
| 2026-12-02, the second review's fixes | Opus (developer) | 1 | 0 | 0 | 58,878 | 10 min |
| 2026-12-02, step 2 (the `fxmap` kind) | Opus (developer) | 1 | 0 | 0 | 327,032 | 23 min |
| 2026-12-02, third review (step 2) | Sonnet | 1 | 4 [1 Low-medium, 3 Low] | 4 [1 Low-medium, 3 Low] | 239,780 | 10 min |
| 2026-12-02, the third review's fixes | Opus (developer) | 1 | 0 | 0 | 204,097 | 24 min |
| 2026-12-02, fourth review (step 2's fixes) | Sonnet | 1 | 3 [3 Low] | 3 [3 Low] | 220,286 | 10 min |
| 2026-12-02, the fourth review's fixes | Opus (developer) | 1 | 0 | 0 | 43,767 | 7 min |
| 2026-12-02, step 3 (`describe_graph` shows an FX-Map), and TST-1162 | Opus (developer) | 1 | 0 | 0 | 435,917 | 33 min |
| 2026-12-02, fifth review (step 3) | Sonnet | 2 | 6 [1 Low-medium, 5 Low] | 6 [1 Low-medium, 5 Low] | 411,331 | 11 min |
| 2026-12-02, the fifth review's fixes | Opus (developer) | 1 | 0 | 0 | 101,476 | 17 min |
| 2026-12-02, sixth review (step 3's fixes) | Sonnet | 1 | 1 [1 Low] | 1 [1 Low] | 193,358 | 8 min |
| 2026-12-02, the sixth review's fix | Opus (developer) | 1 | 0 | 0 | 3,176 | 1 min |
| 2026-12-02, step 4 (`set_fx_map`) | Opus (developer) | 1 | 0 | 0 | 617,877 | 52 min |
| 2026-12-02, seventh review (step 4) | Sonnet | 3 | 9 [4 Low-medium, 5 Low] | 9 [4 Low-medium, 5 Low] | 798,230 | 15 min |
| 2026-12-02, seventh review (step 4) | settling | 1 | 0 | 0 | 121,904 | 5 min |
| 2026-12-02, the seventh review's fixes | Opus (developer) | 1 | 0 | 0 | 141,615 | 18 min |
| 2026-12-02, SRV-307 measured (option B) | Opus (developer) | 1 | 0 | 0 | 118,581 | 25 min |
| 2026-12-02, eighth review (step 4's fixes) | Sonnet | 2 | 3 [1 Low-medium, 2 Low] | 3 [1 Low-medium, 2 Low] | 477,720 | 12 min |
| 2026-12-02, the eighth review's fixes (warn; the table) | Opus (developer) | 1 | 0 | 0 | 247,861 | 30 min |
| 2026-12-02, ninth review (the table round) | Sonnet | 2 | 3 [1 Low-medium, 2 Low] | 3 [1 Low-medium, 2 Low] | 415,664 | 15 min |
| 2026-12-02, the ninth review's fixes | Opus (developer) | 1 | 0 | 0 | 75,828 | 11 min |
| 2026-12-02, SRV-313's follow-ups; the user's commit rule | Opus (developer) | 1 | 0 | 0 | 46,596 | 18 min |
| 2026-12-02, tenth review (SRV-313's round) | Sonnet | 2 | 2 [2 Low] | 2 [2 Low] | 290,471 | 6 min |
| 2026-12-02, the tenth review's fixes | Opus (developer) | 1 | 0 | 0 | 11,605 | 1 min |
| 2026-12-02, step 5 (`open_graph` on an FX-Map node, the docs) | Opus (developer) | 1 | 0 | 0 | 245,136 | 14 min |
| 2026-12-02, eleventh review (step 5) | Sonnet | 1 | 0 | 0 | 153,614 | 6 min |
| 2026-12-02, twelfth review (the entire branch) | Opus | 5 | 9 [9 Low] | 9 [9 Low] | 1,248,920 | 13 min |
| 2026-12-02, the twelfth review's fixes | Opus (developer) | 1 | 0 | 0 | 347,209 | 26 min |
| 2026-12-02, thirteenth review (the twelfth's fixes) | Opus | 2 | 2 [2 Low] | 2 [2 Low] | 347,721 | 7 min |
| 2026-12-02, the thirteenth review's fixes | Opus (developer) | 1 | 0 | 0 | 2,279 | 1 min |
| 2026-12-02, fourteenth review (the entire branch, again) | Opus | 5 | 7 [7 Low] | 7 [7 Low] | 1,261,509 | 12 min |
| 2026-12-02, the fourteenth review's fixes | Opus (developer) | 1 | 0 | 0 | 78,722 | 13 min |
| **Total** | | **51** | **59 [9 Low-medium, 50 Low]** | **59 [9 Low-medium, 50 Low]** | **10,580,674** | **535 min** |

## Review log

### 2026-12-02: branch `fx-map`, step 1 of its plan (ROADMAP item 115)

- **Scope:** `git diff 8cd8f83 0fea6a2 -- . ':(exclude)PLAN.md'`: the new `fx_maps` category, its Designer script
  with the facts, `categories.py`, `common.py`, `test_selftest_preparations.py`, README.md, GUIDE.md.
- **How:** two Sonnet reviewers, one on `tests/test_all_tools/fx_maps/designer_scripts/fx_map_graphs.py`, one on the rest. No tests run, no probes: reading settled each
  suspicion. One reviewer's `git grep` printed two lines of PLAN.md, which it set aside. Settled as wrong or not worth
  a fix:
  - the 10 `processEvents()` passes in `in_the_editor` (a copy of `function_nodes.py`'s): a count of event passes,
    not a time, so machine load doesn't change what they process;
  - undo measured with no graph in the editor: the `batch` category undoes without one, and step 4's `set_fx_map`
    check runs its undo after `open_graph`;
  - `new_graph` before the `try` leaving a package on a failure (TST-766's pattern): DECISIONS.md, "Low-value findings
    about the tests and docs are not raised";
  - the `deletePropertyConnections` line passing with nothing to delete: the line before shows the links there;
  - the `variables` and `drawing` parts within `timeout_s: 120`: the whole category ran in 13 s.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** TST-1162 (Low-medium); TST-1163 to TST-1168 (Low). Duplicates merged: TST-1162, TST-1163, TST-1164,
  TST-1165.
- **Suggested order:** TST-1162 waits for the user. The others in any order.
- **Checked and found fine:** every printed label matches a compared one, and every check named in the docstring
  exists; a missing line fails; the float decoding refuses another format; each variable differs by place, so no
  constant passes; the undo check fails on an undo that does nothing; every package is unloaded in a `finally`, and
  nothing touches the user's packages; the category's wiring, preparation, label and README row; the derived folder
  count in `test_selftest_preparations.py` guards what `24` did.

### 2026-12-02: branch `fx-map`, the first review's fixes

- **Scope:** `git diff e46ad2b fa868da -- . ':(exclude)PLAN.md'`.
- **How:** one Sonnet reviewer. No tests run, no probes: reading settled each suspicion. Settled as not worth a fix:
  `function_read` naming a link by the feeding node's definition only (a reload swapping two nodes of one definition
  is implausible); `focusGraphNode` with no control (the sentence states only that it raises, and "no view holds the
  FX-Map's graph" rests on the views).
- **Not verified:** none.
- **Resolutions assessed:** TST-1163 to TST-1168 hold. TST-1163, TST-1165 and TST-1168 are followed by TST-1169,
  TST-1170 and TST-1171 (generation 2). Modes 1 and 2 still draw alike in every case measured: step 4 can't tell
  `max` from `alphablend` by behaviour.
- **Findings:** TST-1169 to TST-1171 (Low). Longest chain: generation 2.
- **Checked and found fine:** every new label matches a printed one; the reload counts match what the code builds;
  the new `$number` cell tells a copy's read (10) from 0 (4); the Switch's two inputs and the opening in the
  package's second graph tell their facts apart; the scan's totals (549 files, 193 with an FX-Map, 306 FX-Maps, 2,142
  nodes) match a grep of the install.

### 2026-12-02: branch `fx-map`, step 2 of its plan, and ROADMAP item 134

- **Scope:** `git diff 9681f05 832b304 -- . ':(exclude)PLAN.md'`.
- **How:** one Sonnet reviewer. No tests run, no probes: reading settled each suspicion. Settled as not a finding:
  `describe_graph` giving an `fxmap` function input images while set_function's `_images` gives an inner node none,
  so that `ONLY_PROCESSORS` would refuse a sample there falsely: no path reaches an `fxmap` function before step 4,
  whose build gives it the FX-Map node's input images, measured in step 1 (`check_what_an_fx_map_draws`), and rewords
  the message then. The input-value branch for `fxmap` is dead (an FX-Map's nodes have no `#name` input) and harmless.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** TST-1172 (Low-medium); SRV-300, SRV-301, HLP-365 (Low).
- **Unspecified:** whether an FX-Map's function may sample before step 4 (settled above), and what the six other
  variables read there (SRV-300).
- **Checked and found fine:** `REFUSED`'s rows from `EVERY_KIND`; a function graph reading an FX-Map variable refused
  from every kind; every branch on a kind but `_images`; `_misread_by_callers`' docstring; ROADMAP item 134's claims
  (the gate, the one-part `get_guide`, the sizes, the items it cites).

### 2026-12-02: branch `fx-map`, the fixes of step 2's review

- **Scope:** `git diff 22248a8 aa32b65 -- . ':(exclude)PLAN.md'`.
- **How:** one Sonnet reviewer. No tests run, no probes: reading settled each suspicion. TST-1172's resolution named
  the wrong builder: a note under it corrects it.
- **Not verified:** none.
- **Resolutions assessed:** TST-1172, SRV-300, SRV-301 and HLP-365 hold. SRV-300 and SRV-301 are followed by SRV-302
  and TST-1173 (generation 2).
- **Findings:** SRV-302, TST-1173, TST-1174 (Low). Longest chain: generation 2.
- **Unspecified:** whether `$time`, which reads 0 in Designer, is refused like `$normalformat` or documented
  (PLAN.md, Waiting for the user).
- **Checked and found fine:** the `others` part tells each variable from its neighbours ((c + 1) / 256 exact in
  float32, `$size` 64 not the quarter's 32, `$physicalsize` after its annotation, `$pixelratio` from the FX-Map node);
  the helpers-and-`runpy` path (the arguments as a Python literal, a failure printed as `--- ERROR ---` and recorded,
  the package unloaded in a `finally`); HLP-365's two existing tests compare the kinds.

### 2026-12-02: branch `fx-map`, step 3 of its plan, and TST-1162

- **Scope:** `git diff 393ebdc 04b063b -- . ':(exclude)PLAN.md' ':(exclude)ROADMAP.md'`: ROADMAP.md's items 134 to
  136 were left out, as the user reviews them apart.
- **How:** two Sonnet reviewers, one on the server side and the list's format, one on the helpers, the live check
  and the docs. No tests run, no probes: reading settled each suspicion. Settled as not a finding: the list always
  shown, a function no expression writes marked `{"kept": true}`, where step 3's first text listed the nodes instead:
  the user's later decisions (a node list an agent reads, changes and sends back; the FX-Map changed in place) need the
  list whole, so the marker keeps such a function as it is. Not worth a fix: `ruff.toml`'s `known-first-party` not
  naming `fx_map_list` (import order only); an enum set past its ids by the API reading back `<SDValueEnum>`; the
  `listed` part's FX-Map left in the self-test graph (the category's clean-up removes it). For step 4, in PLAN.md:
  nodes sharing one parameter set, whose old value a list sent back would write again unless the differences are
  taken from the graph as read before any change.
- **Not verified:** none.
- **Resolutions assessed:** TST-1162 holds.
- **Findings:** HLP-366 (Low-medium); SRV-303 to SRV-306, TST-1175 (Low). Merged: SRV-305, SRV-306.
- **Checked and found fine:** the list's round trip (no parameter named like a key, enums keyed by parameter,
  `blendingmode` names for 1 and 2, floats at 32 bits, a child under several inputs or parents, nodes under no node, no
  root); the readers left as they were (`_fx_map_functions`, `include_params`, the summary, `parameter=` on an FX-Map
  node); the live check fails without the helper, the children, the enum map or the root; `function_shown`'s and
  `function_text`'s callers get what they did.

### 2026-12-02: branch `fx-map`, the fixes of step 3's review

- **Scope:** `git diff 9938f00 b8157b8 -- . ':(exclude)PLAN.md'`.
- **How:** one Sonnet reviewer. No tests run, no probes: reading settled each suspicion. Notes, not findings: the
  graph input and function graph `listed` leaves in the self-test graph (as its FX-Map, which the category's clean-up
  removes); a kept function with no nodes listed under its heading with nothing below it, which is true.
- **Not verified:** none.
- **Resolutions assessed:** HLP-366, SRV-303 to SRV-306 and TST-1175 hold; HLP-366 is followed by TST-1176
  (generation 2).
- **Findings:** TST-1176 (Low). Step 3's reviews end once it is fixed.
- **Checked and found fine:** `shown()`'s two callers print what they did (item 117's line for a node's function
  unchanged, byte for byte); the new lines and descriptions say what the code does; the new unit tests fail without
  their fixes.

### 2026-12-02: branch `fx-map`, step 4 of its plan (`set_fx_map`)

- **Scope:** `git diff 0997bee 30f43f5 -- . ':(exclude)PLAN.md' ':(exclude)ROADMAP.md'`.
- **How:** three Sonnet reviewers: the server side and the plan; the Designer helpers; the live checks and README. No
  tests run. Two suspicions reading can't settle went to a runner's probe: the links applied one at a time passing
  through a cycle when two nodes swap, and `deletePropertyGraph` on a parameter whose shared function the call just
  deleted. Settled as not worth a fix: a value of another type equal to the current one, left alone; a float finite as
  a double and infinite as a float32 (`1e39`), which Designer refuses and the rollback takes back; `set_fx_map`'s
  `idempotent` hint, though a list of new names sent twice makes new ids (the result is the same graph); new nodes laid
  out by the list's own depths, which may overlap nodes Designer placed (cosmetic, and TST-1177 checks or drops the
  sentence). Step 1's log settled "undo measured with no graph in the editor" partly on "step 4's `set_fx_map` check
  runs its undo after `open_graph`", which the check doesn't: the other half, the `batch` category undoing with no
  graph in the editor, stands alone.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** TST-1177, SRV-307, HLP-367 (Low-medium); SRV-308 to SRV-310, TST-1178, TST-1179 (Low). Merged:
  TST-1177, SRV-310.
- **The runner's probes** (2026-12-02, its own Designer on port 9893): the cycle is HLP-368. `deletePropertyGraph` on
  the second of two nodes sharing a parameter set, whose function the first call deleted, raises nothing, nor on a
  parameter that never had a function, and keeps the stored value: settled as wrong.
- **Checked and found fine:** the plan's differences taken from the graph as read; a list given back as listed
  changing nothing; every refusal made before anything is sent, and the re-read refusing a changed FX-Map; the build's
  order against GUIDE.md's sd facts; one undo step; the registration (`HINTS`, README's counts, the coverage tests); the
  descriptions' measured facts.

### 2026-12-02: branch `fx-map`, the fixes of step 4's review

- **Scope:** `git diff 59e2d07 65e5fcf -- . ':(exclude)PLAN.md'`.
- **How:** two Sonnet reviewers, one on the code and unit tests, one on the live checks. No tests run, no probes. The
  findings on what each parameter's function reads were a second link of SRV-307's chain (AGENTS.md, Rethink the
  design when fixes chain): the lead brought the design to the user, who chose to warn instead of refusing a variable
  on a parameter, and to finish the table by what each function returns, cross-checked with Designer's library
  (2026-12-02: "warn and (1) measure and inspect designer library (2)"). Two names in the lead's resolutions were
  stale: notes under SRV-307 and SRV-308 correct them. Not worth a fix: `'built 1 function ('` and `'deleted 1
  function'` checked as prefixes (below what TST-1177 asked); the `direct_reads` part's time under load (the final
  check's full run shows it).
- **Not verified:** none.
- **Resolutions assessed:** HLP-368, HLP-367, TST-1177, SRV-308, SRV-309, SRV-310, TST-1178 and TST-1179 hold;
  SRV-307 holds as far as it went, followed by SRV-311 (generation 2), as HLP-368 by TST-1180 and TST-1179 by SRV-312.
- **Findings:** SRV-311 (Low-medium); TST-1180, SRV-312 (Low). Merged: SRV-311, SRV-312. Longest chain: generation 2.

### 2026-12-02: branch `fx-map`, the table round (SRV-311, TST-1180, SRV-312)

- **Scope:** `git diff 2dc4d1b 26d157b -- . ':(exclude)PLAN.md'`.
- **How:** two Sonnet reviewers, the code and unit tests, the live checks. No tests run, no probes: by the rule fixed
  with the user before the round, no further measuring on what each function reads, remaining doubt only narrowing
  the wording (SRV-313). One reviewer reproduced the library scan's counts with its own search; it also wrote a 123 MB
  scratch file outside the repository, which the lead deleted. SRV-307's note on the seeds was wrong: the earlier probe
  held seeds 0 to 3, not 0 only; a note corrects it. Notes, not findings: a probe drawing one point per copy shows that
  two copies took each value, not which two; the "drew" lines but the seeds' and the blend's are printed, not asserted,
  as intended; nothing ties `readings.PARAMETERS` to the script's `probes()`, though a line expected and not printed
  fails.
- **Not verified:** none.
- **Resolutions assessed:** SRV-311, TST-1180 and SRV-312 hold, followed by SRV-313, SRV-314 and TST-1181 (generation 3).
- **Findings:** SRV-313 (Low-medium); SRV-314, TST-1181 (Low). Merged: SRV-313, SRV-314. Longest chain: generation 3.

### 2026-12-02: branch `fx-map`, SRV-313's round (SRV-313, SRV-314, TST-1181; the user's commit rule)

- **Scope:** `git diff 33bc01f a94543d -- . ':(exclude)PLAN.md'`.
- **How:** two Sonnet reviewers, the code and unit tests, the live checks with the docs. No tests run, no probes.
  Settled as wrong: that the commit rule's reason and its section, Where things stand, go beyond the user's words; the
  user asked to add the lead's proposal ("add this to your AGENTS rule"), which named both. Named not worth a fix:
  `test_fx_maps_description_names_each_parameter_warned_of` matches parameter ids, not their node types (the lead's
  decision, PLAN.md, KISS); the `fx_maps.run` comment in `categories.py` lists only step 1's facts (understated, not
  false: DECISIONS.md, Low-value findings about the tests and docs are not raised); the parameter ids in `readings.py`
  and the script typed `str` (a typo fails as a missing line); the rule read literally covers the commit deleting
  PLAN.md. Unspecified, settled by SRV-313's rule: `int($number)` on `randomseed` gets no warning.
- **Not verified:** none.
- **Resolutions assessed:** SRV-314 and TST-1181 hold; SRV-313 holds but for its citation, followed by HLP-369
  (generation 4).
- **Findings:** HLP-369, AGT-139 (Low). Merged: HLP-369. Longest chain: generation 4.

### 2026-12-02: branch `fx-map`, step 5 (`open_graph` on an FX-Map node, the docs)

- **Scope:** `git diff 995ae2c a4a3d84 -- . ':(exclude)PLAN.md'`.
- **How:** one Sonnet reviewer, the step's text with the user's later choice (B: centre, plus a note). No tests run,
  no probes. Named not worth a fix: `node_ids` naming one FX-Map twice prints its note twice (a rare input; KISS);
  `check_open_graph_says_an_fx_maps_own_graph_is_not_opened` leaves its `uniform` node in the category's graph (the
  last check of `run`, so no later check depends on it); the check's module docstring doesn't name it (doesn't
  mislead). The scripting part's room: 49,937 characters of the bound under 50,000 (ROADMAP item 134). Unspecified:
  ROADMAP row 115 asked for "`open_graph` reaching it so the user and `screenshot_designer` see it"; the user's B
  leaves an FX-Map's own graph to the user to open in Designer, and no row follows that part up.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** none. Step 5's reviews are done.

### 2026-12-02: branch `fx-map`, the entire branch against `main` (the first Opus round)

- **Scope:** `git diff main...916ff92 -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`.
- **How:** five Opus reviewers: the compiler, the function tools and the docs; `fx_map_list.py`; `set_fx_map`, its
  helper and `open_graph`; the `fx_maps` checks; the Designer script. Each had the steps as the user approved them
  and the user's later instructions. No tests run, no probes: every suspicion was settled by reading. Named not worth
  a fix: the `Linked` and `Linking` fakes inline in `test_set_fx_map.py` (unit tests keep fakes inline, as
  `test_set_function.py`'s `Faked`); `Pixels.at` reading without a bounds check (every point lies inside 64 px, and a
  wrong size couldn't pass). Dropped by DECISIONS.md, Low-value findings: the warning check comparing function keys
  (a unit test guards it), the categories.py comment and readings.py's docstring understating what they cover.
  Unspecified, for the user: `set_fx_map` overwriting what the user changed in Designer between `describe_graph` and
  it (the counts show it, one `undo_edits` restores it); an FX-Map's function sampling `inputpattern` with nothing
  connected, which `set_fx_map` doesn't say, as `set_function` does for a processor; a node type a later Designer
  adds, which `describe_graph` lists by id and `set_fx_map` refuses.
- **Not verified:** none.
- **Resolutions assessed:** the branch's resolutions in each area hold (HLP-365 to HLP-369, SRV-300 to SRV-314,
  TST-1162 to TST-1181, AGT-139), but SRV-309, TST-1175 and SRV-311, followed by SRV-319 (generation 2), TST-1183
  (generation 2) and TST-1185 (generation 3).
- **Findings:** SRV-315, SRV-316, SRV-317, SRV-318, SRV-319, TST-1182, TST-1183, TST-1184, TST-1185 (Low). Merged:
  SRV-315, TST-1182, TST-1184. Longest chain still growing: generation 3 (TST-1185). Nine Low is more than a few: the
  developer fixes them, then Opus rounds on the fixes, then the entire branch again.

### 2026-12-02: branch `fx-map`, the first Opus round's fixes

- **Scope:** `git diff 94d771a 5309d0d -- . ':(exclude)PLAN.md'`.
- **How:** two Opus reviewers, server side (`mcp_server`, the unit tests, README) and the live self-test. No tests
  run, no probes: both suspicions settled by reading. Found fine: the reworded advice, `printed_ids` and
  `node_list`'s parse, the new check's undo and its count among the checks; `printed_ids` dropping a non-string value
  needs a failure no run has seen (DECISIONS.md, Low-value findings).
- **Not verified:** none.
- **Resolutions assessed:** SRV-315 to SRV-319, TST-1182 to TST-1185 hold, but SRV-315's record of its live check
  (a note under it) and TST-1184's figure, followed by TST-1186 and TST-1187 (generation 2).
- **Findings:** TST-1186, TST-1187 (Low). Longest chain still growing: generation 2. A few Low: the developer fixes
  them, then an Opus round of the entire branch again.

### 2026-12-02: branch `fx-map`, the entire branch against `main` (the second Opus round)

- **Scope:** `git diff main...a3298bc -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`.
- **How:** five Opus reviewers in the first round's areas, with its shared brief. No tests run, no probes: every
  suspicion settled by reading; TST-1188's premise by step 5's measurement (an FX-Map's inner node is "not found" by
  `_graph_node`, which set_function's `_node` uses too). The Designer script's reviewer found nothing. Named not worth
  a fix: `_cycle`'s recursion past about 1,000 nested nodes (KISS); `.claude/rules/designer-code.md`'s "How changes
  reach Designer" leaving out the server's pure-Python modules (older than the branch, understated, not false); a
  test's `LISTED` typed by inference (only compared); `plan: Plan` handed to the helpers' `_FxPlan` with no function
  (no difference). Dropped by DECISIONS.md, Low-value findings (generation 3 or later on docs): `verdict`'s docstring
  on an ignored opacity function, `patterntype`'s `$pos` measured by its x, the warning check's "keeps" label, the
  compiler's docstring not naming the warned parameters, `function_shown`'s "setting it back" in an FX-Map's line.
  Unspecified, for the user: `set_function` and `describe_graph` given an FX-Map's inner node id answer "not found",
  with no pointer to `set_fx_map` (as the user chose for `open_graph`); a parameter given `null` is refused, not
  taken as its default.
- **Not verified:** none.
- **Resolutions assessed:** the branch's resolutions hold, but SRV-304's and SRV-316's, followed by SRV-320 and
  SRV-322 (generation 2).
- **Findings:** SRV-320, SRV-321, SRV-322, SRV-323, HLP-370, TST-1188, TST-1189 (Low). Merged: TST-1188. Longest chain
  still growing: generation 2. Seven Low, at the top of "a few" (the `project-code-review` skill, step 7): the
  reviews look converged; the developer fixes these, then the report to the user.

---

## High

## Medium-high

## Medium

## Low-medium

- [x] **TST-1162 · GUIDE.md lost how to reach an FX-Map's graph, and points to a test file instead of holding the facts** · `mcp_server/GUIDE.md:202-205`, `tests/test_all_tools/fx_maps/designer_scripts/fx_map_graphs.py:28-106` · confirmed · found 2026-12-02 by two reviewers (Sonnet)
  - **Defect.** The diff removed "(`node.getReferencedResource()`, no identifier)" from the scripting part and put
    in its place "What that graph is and does, measured: the docstring of `tests/test_all_tools/fx_maps/designer_scripts/fx_map_graphs.py`". Step 1, as the user approved it:
    "writes what they measure in GUIDE.md's scripting part", and "Done when: ... GUIDE.md holds each fact with its
    check".
  - **Scenario.** An agent in another project calls `get_guide('scripting')` to write `sd` code for an FX-Map. It
    no longer learns how to reach the graph, gets none of the measured facts, and gets a path that exists only in
    this repository.
  - **Fix.** Waits for the user's decision on where the facts go: the scripting part is at its bound
    (`test_guide_fits_in_one_tool_result`, 49,955 of 50,000 characters).
  - **Resolution: done**.
    - **Test:** none: a doc change. `test_guide_fits_in_one_tool_result` passes, the part at 49,894 characters.
    - **Fix:** the user chose A (2026-12-02: "for the remaining 2 questions i agree with your suggestions"). GUIDE.md's
      scripting part has back "An FX-Map's own graph (`node.getReferencedResource()`, no identifier) holds functions
      that read the graph's inputs too", and no pointer to the test file. The facts stay in `fx_map_graphs.py`'s
      docstring until step 4 puts what an agent needs in `set_fx_map`'s description and the maintainers' facts in the
      helper module's docstring.
    - **Also covered:** the two docstrings that said GUIDE.md points to the script (`fx_maps/checks.py`'s module
      docstring and `fx_map_graphs.py`'s) no longer say so.

- [x] **TST-1172 · Step 2's live checks are missing, though the helpers can build an FX-Map's function now** · `tests/test_all_tools/fx_maps/`, `mcp_server/designer_helpers/functions.py:234-238` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** Step 2, as the user approved it: "then live checks that a function of this kind reading each
    variable builds and gives what step 1 measured". The diff adds none. `_function_kind` giving `fxmap` for an
    FX-Map's node is tested on a MagicMock only (`test_a_functions_kind_is_told_by_its_node_and_parameter`).
  - **Scenario.** Designer's inner nodes report a definition the prefix test misses, or a function compiled with the
    kind builds into something that reads another value than step 1's raw functions: no check sees it before step 4.
  - **Fix.** A check in the `fx_maps` category, through the helpers (`helper_source` is sent with the self-test's
    snippets): `_function_kind` on a real Quadrant, Switch and Iterate; each of the four variables compiled with
    `kind='fxmap'`, built on an inner node's parameter with the helpers' builder, and its pixels compared with step 1's.
  - **Resolution: done**.
    - **Test:** `check_a_function_of_the_fxmap_kind_built_by_the_helpers` (`fx_maps`, the script's part `kind`): the
      helpers' `_function_kind` on a real Quadrant's `opacity`, a Switch's `switch` and an Iterate's `numberadded`;
      each of the four variables compiled with `kind='fxmap'`, built by the helpers' `_new_function_graph` on a
      Quadrant's `opacity` at the root, at depth 1, at depth 2 and in an Iterate's copies, against step 1's
      `readings.READS`. In a scratch run, with the `fxmap` branch of `_function_kind` taken out of the helpers sent,
      the kind lines read `parameter`; with the FX-Map variables refused in `fxmap`, the compile refused. Then all 19
      lines passed.
    - **Fix:** the check; the script gets the helpers by `execute_designer_code` with `helper_source`, then runs its
      own file with `runpy.run_path`, so its names can't replace the helpers'.
  - Note (2026-12-02): the functions are built by the helpers' `_built_beside`, which takes `_new_function_graph`
    to make the graph.

- [x] **HLP-366 · No test reads an FX-Map's function through graph inputs, function graphs or an unreadable package** · `mcp_server/designer_helpers/describe_functions.py:205-223` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** `_fx_map_read` gives the server `inputs` (`_graph_inputs(g)`) and `functions` (`_functions_read(pkg)`),
    and `why` when the function graphs can't be read. The live check's graph has no inputs and its package no function
    graphs, so both are `{}` there, and no test reaches the `except` branch; the unit tests compare field types only.
  - **Scenario.** `_graph_inputs(g)` replaced by `[]`: a function reading a graph input or calling a function graph is
    shown `{"kept": true}` with a line saying it doesn't compile back, and every test passes.
  - **Fix.** In the live check's FX-Map, a function reading a graph input and one calling a function graph of the
    package, each shown as text; a unit test of `_fx_map_read` with `_functions_read` raising, as
    `test_a_function_whose_package_cant_be_read_says_why` does for `_function_read`.
  - **Resolution: done**.
    - **Test:** the `listed` part's FX-Map gains a function reading a graph input (`listed_k`) and one calling a
      function graph of the package (`mcp_selftest_twice($depth)`), expected as text; with `'inputs': {}`, or
      `functions = {}`, in `_fx_map_read`, the check failed in a scratch run. A unit test,
      `test_an_fx_maps_functions_whose_package_cant_be_read_say_why`, runs `_fx_map_read` with `_functions_read`
      raising and fails with the `except` removed.
    - **Cause:** the check's graph had no inputs and its package no function graphs.
    - **Fix:** the tests; the behaviour was right.
  - Questioned by TST-1176 (2026-12-02).

- [x] **TST-1177 · Behaviours `set_fx_map` documents never run in Designer** · `tests/test_all_tools/fx_maps/checks.py:608-720`, `mcp_server/designer_helpers/fx_maps.py:279-314` · confirmed · found 2026-12-02 by two reviewers (Sonnet)
  - **Defect.** The live checks build or change Quadrants and one Iterate only, and every in-place call builds no
    function. Never run through the tool: a Switch (`if_false`, `if_true`); a Dot, whose input is `output`; `blendingmode`
    set by name, whose int `_make_value` matches against the node's compositing enum; a changed expression replacing an
    existing function, the main way to edit; a parameter left out going back to its default; the richest list (the
    `listed` FX-Map: a Switch, a Dot, names, vectors, a function calling a function graph, one reading a graph input)
    sent back unchanged; the made nodes' positions ("laid out in a row for each depth below the root"); and the
    parameter types `fx_map_target` reads from `getNodeDefinitions()`, never compared with a node's.
  - **Scenario.** A bug in the Dot's link, the enum's int or the replacing build passes every check, and a user's
    `{"blendingmode": "max"}` lands on another mode.
  - **Fix.** Live checks of each, seen failing then passing: a Switch, a Dot and `blendingmode: "max"` built from new
    names and read back; a kept function's expression changed; a non-default value left out, read back as absent;
    `listed` sent back unchanged (kept 7, nothing set); the made nodes' positions, or the layout sentence dropped; a
    definition's parameters against a made node's.
  - **Resolution: done**.
    - **Test:** the from-scratch check builds an Iterate, a Switch picking by `$number`, a Quadrant, a Dot and a leaf
      with `blendingmode: "max"`, read back, and checks the made nodes' positions (rows by depth); the in-place check
      replaces an existing expression, leaves a non-default `patterntype` out (read back as absent) and deletes a
      function for a value; the `listed` FX-Map's list is given back (kept 7, nothing set); a definition's parameters
      are compared with a new node's (equal but for the Quadrant's `blendingmode` type, both 0). Each was seen failing
      under a mutation (`blendingmode`'s int + 4 read back as 5; the spacing moved; the replacing build skipped).
    - **Fix:** the checks; the code was right.

- [x] **SRV-307 · The descriptions claim reads on parameters no check measured** · `mcp_server/server_tools/fx_maps.py:23-53`, `mcp_server/server_tools/functions.py:60-63` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** `fx_map`'s description says a function reads the variables on every parameter but `patterntype`;
    the variables were measured on a Quadrant's `opacity`, a Switch's `switch` and an Iterate's `numberadded` only, and
    `patterntype` shows the parameters don't all read alike. `PATTERNTYPE` advises "a function of graph inputs and
    numbers", never measured there. set_function's `EXPRESSION` says a function graph called from an FX-Map's function
    samples the FX-Map node's image; only a direct `sample` was measured.
  - **Scenario.** An agent puts `int($number)` on `randomseed` to seed each copy; if Designer reads it as 0 there, as
    on `patterntype`, the FX-Map is wrong with no word of it.
  - **Fix.** Measure `$number` on each other parameter of the three types, a `patterntype` function of a graph input,
    and `sample` in a function graph a node calls; refuse what reads 0, as on `patterntype`, and say what was measured.
  - **Resolution: done**.
    - **Test:** `check_what_number_reads_in_each_parameters_function` (a variable set to `$number + 1` in each
      parameter's function, read below, summed over 4 copies: 10 for a Quadrant's opacity, branchoffset, frameoffset,
      patternsize, patternrotation and patternsuppl, a Switch's switch and an Iterate's numberadded) and
      `check_what_each_parameters_function_reads_directly` (each of the other 11 against draws with each value held),
      each seen failing on the guesses, then passing; unit tests tying the refusals to the measured table
      (`test_the_parameters_refused_are_those_measured_reading_no_copys_own`, which caught `blendingmode` missing).
      Also measured: a `patterntype` function of a graph input draws, and `sample` in a function graph an FX-Map's
      function calls reads the FX-Map node's image.
    - **Cause:** the descriptions claimed reads on every parameter, measured on three. The user chose to measure each
      (2026-12-02, "go with B"): a Quadrant's `imageindex` reads each copy's own `$number` (index 1 drawing
      `inputpattern:1`); its `blendingmode`, `imagepremul` and `imagefiltering`, and `randominherited` on all three
      types, read copy 0's; `randomseed` on all three seeds no copy as its own `$number` would; `patterntype` reads 0.
    - **Fix:** `UNREAD` refuses a changed or new function reading a variable on those nine parameters and
      `patterntype`, saying what was measured and to give a value; `fx_map`'s description says per parameter what was
      measured; the helper part's docstring has a "Which copy's $number" section.
  - Note (2026-12-02): `check_what_each_parameters_function_reads_directly` has 10 lines; `patterntype`, the 11th,
    is measured by `check_a_function_on_patterntype`.
  - Questioned by SRV-311 (2026-12-02).
  - Note (2026-12-02): SRV-311 measured the three `randomseed`s giving each copy its own seed; the probe of
    this resolution held seed 0 only, which made its "seeds no copy as its own" wrong.
  - Note (2026-12-02): the note above is wrong: the earlier probe held seeds 0 to 3 with `toint1($number)`; SRV-313
    narrows what is said of the seeds.

- [x] **HLP-367 · The step's six pairs of helper and server types are compared by no test** · `mcp_server/designer_helpers/fx_maps.py:167-228`, `mcp_server/fx_map_list.py:113-169`, `mcp_server/server_tools/fx_maps.py:62-78` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** `_FxParameter`, `_FxMapTarget`, `_Made`, `_ValueSet`, `_FunctionBuilt`, `_LinkSet` and `_FxPlan` say
    they read the server's keys, and nothing ties them: the plan goes as `{**plan, 'functions': compiled}`, untyped,
    and the target comes back the same way. The older pairs are compared (`plain(helpers._Target) ==
    plain(functions._Target)`; TST-1144, HLP-365).
  - **Scenario.** A key renamed on the server side passes mypy and every unit test, and fails in Designer.
  - **Fix.** A `plain(...)` comparison for each pair, the fields that differ on purpose compared item by item.
  - **Resolution: done**.
    - **Test:** `test_the_build_reads_the_target_and_the_plan_as_the_server_sends_them`, failing first on the missing
      server `_FxPlan`, then passing: `_Made`, `_LinkSet` and `_FunctionBuilt` compared with `plain`, `_FxPlan`,
      `_ValueSet`, `_FxParameter` and `_FxMapTarget` field by field.
    - **Fix:** `server_tools/fx_maps._FxPlan` types what is sent. The helper's `_ValueSet.value` stays `Json`, as
      `_make_value` takes it (a list being invariant, mypy refused the server's `Value` there), and
      `_FxParameter.default` stays `Shown`, `fmt`'s vectors being tuples until JSON makes them lists.

- [x] **HLP-368 · Links applied one at a time can close a cycle for a moment, and a compute of one crashes Designer** · `mcp_server/designer_helpers/fx_maps.py:304-311` · measured · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** The links go in the list's order, each `deletePropertyConnections` then `newPropertyConnectionFromId`.
    Swapping two nodes of a chain (R > A > B made R > B > A) links B over A while A is still under B.
    Measured by the runner (2026-12-02, a scratch Designer): `A.newPropertyConnectionFromId('unique_filter_output', B,
    'output0')` with B under A raises nothing and leaves the cycle; `describe_graph` still answers; a `g.compute()`
    then crashes Designer (SIGBUS, recursion in `Pfx::Linker::Detail::DecodeCN::decodeFxMapBranch`). Finished, the
    swap computes as a graph built clean does.
  - **Scenario.** The helper computes nothing mid-plan, but a failure after the cycle forms and before the rollback
    has run, or a compute Designer starts while it stands, crashes the user's Designer, unsaved work with it.
  - **Fix.** Delete every planned input's link first, then make the new ones, so that each graph on the way is part
    of the final one, which the plan has checked has no cycle; a unit test of the helper's order on faked nodes that
    fails if any step holds a cycle.
  - **Resolution: done**.
    - **Test:** `test_the_links_hold_no_cycle_at_any_step` (faked nodes record a cycle at each step): the swap r > a > b
      to r > b > a failed with `[False, False, False, True, False]`, then passed.
    - **Cause:** each link was emptied and set in turn, so b went over a while a was still over b.
    - **Fix:** `_linked` empties every planned input first, then links each child, so that each graph on the way is
      part of the final one, which the plan checked has no cycle. The helper part's docstring holds the runner's
      measurement.
  - Questioned by TST-1180 (2026-12-02).

- [x] **SRV-311 · What a function returns is measured on few parameter and variable pairs, and the claims say more than the checks show · follows SRV-307, generation 2** · `mcp_server/server_tools/fx_maps.py:35-88`, `tests/test_all_tools/fx_maps/readings.py:49-74`, `tests/test_all_tools/fx_maps/designer_scripts/fx_map_graphs.py:1358-1640` · confirmed · found 2026-12-02 by two reviewers (Sonnet)
  - **Defect.**
    - The sum of 10 shows the `$number` a function's `set` sees, not the value it returns: on a Switch's `switch` and a
      Quadrant's `patternsize`, `branchoffset`, `patternrotation` and `patternsuppl` nothing reads the returned value
      (on `blendingmode` the two differed).
    - `$depth`, `$depthpow2` and `$pos` were read only on a Quadrant's `opacity`, a Switch's `switch` and an Iterate's
      `numberadded`, and are taken unmeasured on the other parameters.
    - `$number >= 2` splits the copies in two classes, so "copy 0's" can't be told from copy 1's; the seeds'
      "no copy as its own" says more than copy 0 matching shows, and the strips behind it are asserted by no check
      (`'none of these'` also covers a function that draws nothing).
    - The refusal names `variables[0]`, the first in sorted order, while its reason speaks of `$number`.
  - **Scenario.** An agent writes `"switch": "$number > 1"` or `"patternrotation": "$depth * 0.25"`; if Designer
    returns one value for every copy there, the FX-Map draws wrong with no word of it.
  - **Fix.** The user decided (2026-12-02: "warn and (1) measure and inspect designer library (2)"): no refusal of a
    variable on a parameter; the result warns, for a changed or new function, where a variable was measured not to
    give each copy its own value (`patterntype` included). Measure every parameter of the three types by what its
    function returns, for each of `$number`, `$depth`, `$depthpow2` and `$pos`, with one method, and cross-check it with
    a scan of Designer's library for the pairs its FX-Maps use; each warning names the variable and what was measured.
    The descriptions and docstrings say only what the checks assert.
  - **Resolution: done**.
    - **Test:** `check_what_each_parameters_function_returns`: each function returns one of two values held, chosen
      by the variable, and the draw is read against each value held, for every parameter of the three types by each
      of `$number`, `$depth`, `$depthpow2` and `$pos`; on hypotheses (every pair each copy's or node's own) 31 of 78
      lines failed, then all passed on the measured table; the seed and blend lines, given values Designer doesn't
      draw, failed (4 of 82). `check_set_fx_map_warns_where_a_variable_gives_one_value` failed against the refusing
      server, then passed. Unit tests tie `WARNED` to the measured table.
    - **Cause:** the side-channel sums showed what a `set` saw, not what a function returned, and only `$number` was
      read on most parameters.
    - **Fix:** the user's decision (warn, not refuse; measure; cross-check the library). Each copy's and each node's
      own value on a Quadrant's opacity, branchoffset, frameoffset, patternsize, patternrotation, patternsuppl,
      randomseed and imageindex, a Switch's switch and randomseed, an Iterate's numberadded and randomseed; one value
      everywhere on `blendingmode`, `imagepremul`, `imagefiltering`, the three `randominherited`, and `patterntype`
      (which reads 0). `set_fx_map` warns, for a changed or new function, where a variable reads one value (`WARNED`,
      `Measured(said, check)`), naming node, parameter, variable and check. Library scan (2026-12-02, 549 .sbs, 306
      FX-Maps, 2,488 functions): every pair it reads was measured as each one's own, and no warned pair is read there.
  - Questioned by SRV-313 and TST-1181 (2026-12-02).
  - Questioned by TST-1185 (2026-12-02).

- [x] **SRV-313 · Claims of the table that its checks don't show · follows SRV-311, generation 3** · `mcp_server/server_tools/fx_maps.py:50-92`, `mcp_server/designer_helpers/fx_maps.py:95-140`, `tests/test_all_tools/fx_maps/readings.py:81-106` · confirmed · found 2026-12-02 by two reviewers (Sonnet)
  - **Defect.**
    - `randomseed` is said to give each copy its own seed "as measured", from a function choosing seed 0 or 3 by
      `$number >= 2`; `int($number)`, the case SRV-307 named, isn't measured now, and the earlier probe (held seeds 0
      to 3, `toint1($number)`) gave copies 1 and 3 a draw no held seed gives, which the two-class result can't explain.
    - "On a quadrant's patterntype, every variable reads 0": measured for `$number`, `$depth`, `$depthpow2`, `$pos`
      and a variable the Iterate above sets, not `$size`, `$sizelog2`, `$tiling`, `$time`, `$physicalsize` or
      `$pixelratio`, which build there with no warning.
    - "gives each copy and each node its own value": `$number` per copy, the other three per node only.
    - A "same value everywhere" line is also what a function Designer ignored, or one drawing nothing, gives (one of
      the two values held); `patterntype`'s reading 0 rests on `check_a_function_on_patterntype`.
    - A warning names a check the agent can't see, and not what to do instead.
  - **Scenario.** An agent writes `randomseed: int($number)` or a `patterntype` function of `$tiling`, reads that it
    works, and gets a pattern other than it asked for.
  - **Fix.** Narrow, as the rule fixed before this round says (no further measuring on this topic): `randomseed`'s
    own value said of a function choosing between seeds, `int($number)` per copy said unsettled, with the earlier
    probe's result; `patterntype`'s reading 0 said of the variables measured, the others not measured; "each copy its
    own `$number`, each node its own `$depth`, `$depthpow2` and `$pos`"; the "same" verdict's comment saying what it
    also covers; each warning saying what to give instead.
  - **Resolution: done**, narrowed as the fix says, with nothing measured anew.
    - **Fix:** a warning reads `Warning: <node>.<pid> reads `<var>`, but there <said>: <instead>.`, without the
      check's name, which `Measured.check` keeps as the code's link to the evidence. `patterntype` warns of the four
      variables measured, and the other six are said not measured; `randomseed`'s own seed is said of a function
      choosing between seeds, and `int($number)` unsettled, citing the earlier probe; the own-value wording and the
      "same" verdict's comment are as the fix says. The warned set is listed in `WARNED` and the tool's `FX_MAP`
      description only: the helper's docstring and the compiler's comment point to `WARNED`.
    - **Tests:** the 28 cases of
      `test_a_function_reading_a_variable_where_it_gives_one_value_is_built_with_a_warning` failed on their new texts,
      then passed; `test_fx_maps_description_names_each_parameter_warned_of` failed with `imagepremul` dropped from
      `FX_MAP`, then passed; the live `check_set_fx_map_warns_where_a_variable_gives_one_value` passed alone, and the
      whole `fx_maps` category (315 checks) before the warning lost the check's name.
  - Questioned by HLP-369 (2026-12-02).

## Low

- [x] **TST-1163 · The blending-mode lines can't tell mode 1 from mode 2, and the sentence reads as if 1 weren't a max** · `tests/test_all_tools/fx_maps/designer_scripts/fx_map_graphs.py:93-94`, `tests/test_all_tools/fx_maps/designer_scripts/fx_map_graphs.py:871-884`, `tests/test_all_tools/fx_maps/checks.py:224-229` · confirmed · found 2026-12-02 by two reviewers (Sonnet)
  - **Defect.** Two copies of one full-frame square, each with alpha 1, are drawn in modes 0, 1 and 2. A max by
    pattern, a copy and an alpha blend all give the last copy there, so 1 and 2 read the same. The docstring says "1
    and 2 each drew the opacity of the copy drawn last", while Designer's docs name 1 `max` and 2 `alphablend`.
  - **Scenario.** Step 4 maps the mode names to their ints from these facts and can't tell what 1 and 2 do.
  - **Fix.** Draw copies that 0, 1 and 2 tell apart (different shapes or intensities, an alpha below 1), and say what
    each does; or narrow the sentence to what this setup shows.
  - **Resolution: done**.
    - **Test:** 12 lines in `BLENDS` (`checks.py`): two copies of opacity (0.2, 0.2, 0.2, 0.6) and (0.1, 0.1, 0.1,
      0.3), in both orders, in modes 0, 1 and 2, in a colour and a grey FX-Map; and each id of
      `sbs::fxmap::blendingmode` set and read back. All failed with `no line` in a scratch run, then passed.
    - **Cause:** two copies of one square with alpha 1 tie under every mode but the add.
    - **Fix:** `two_copies` in the `drawing` part; `Pixels` reads LUM32F too. The docstring says what each mode drew:
      in colour, 0 adds each copy's colour times its alpha (0.150, 0.720), 1 and 2 blend copy 1 over copy 0 by its
      alpha (0.114 or 0.132, 0.720, by the order); in grey, 0 adds (0.900), 1 and 2 keep the larger (0.600). The ids
      set `addsub` 0, `max` 1, `alphablend` 2, measured. No case measured tells 1 from 2, which the docstring says.
    - **Also covered:** no other blend line in the category.
  - Questioned by TST-1169 (2026-12-02).

- [x] **TST-1164 · The package scan's counts aren't recorded, and two sentences claim more than the checks show** · `tests/test_all_tools/fx_maps/designer_scripts/fx_map_graphs.py:57-60` · confirmed · found 2026-12-02 by two reviewers (Sonnet)
  - **Defect.** Step 1 asked "by a scan of the shipped packages, how often they do" (one child under two parents).
    The file gives no count, and its only scan sentence, "Some nodes of Designer's own packages share one set: a scan
    of their files found so, which no check repeats", is about parameter sets. "share every parameter" is checked for
    `opacity` (a value) and `patternsize` (a function) only.
  - **Scenario.** The counts that decide steps 3 and 4 live only in a report; a reader takes "every parameter" as
    measured.
  - **Fix.** Write the scan's counts with its date and what it read (the scripts are in the developer's scratchpad),
    and narrow "every parameter" to what the check sets.
  - **Resolution: done**.
    - **Test:** none: sentences narrowed and counts written, no behaviour changed.
    - **Fix:** a docstring bullet, "Designer's own packages", gives the scan's date, what it read (549 .sbs files of
      `Contents/Resources/packages` and `materials`), that a script outside the repository made it and no check
      repeats it, and its counts: 306 FX-Maps in 193 files, 2,142 nodes; 29 with a node under two parents or more
      (39 nodes); 167 with a node under several inputs of one parent only (1,006); 94 with shared parameter sets (182
      sets, 534 nodes). "share every parameter" now names `opacity`'s value and a function on `patternsize`, in the
      docstring and the check's.

- [x] **TST-1165 · The reload check reloads only a tree, and its "functions kept" compares node types only** · `tests/test_all_tools/fx_maps/designer_scripts/fx_map_graphs.py:934-951`, `tests/test_all_tools/fx_maps/designer_scripts/fx_map_graphs.py:988-1013`, `tests/test_all_tools/fx_maps/checks.py:262-275` · confirmed · found 2026-12-02 by two reviewers (Sonnet)
  - **Defect.** `state()` compares each function's sorted node types and its output's type, so a constant or a link
    changed by the reload reads "the same". The reloaded graph has no child under two parents or under several inputs
    of one Quadrant. A `state()` that read nothing would also give "the same".
  - **Scenario.** The docstring's "keep the graph's node ids, connections, root, parameters and functions" holds for
    less than it says, and nothing shows that a shared child survives a reload.
  - **Fix.** Put a child under two parents and one under all four inputs of a Quadrant in the reloaded graph; read
    constants and links in `state()`; expect its lines not to be empty.
  - **Resolution: done**.
    - **Test:** each reload line expects its item count (`the same, 5`, `8`, `3`, ...), and three new lines give each
      function as read after the reload. They failed in a scratch run (`the same` with no count, `no line`), then
      passed.
    - **Cause:** `state()` read node types only, and the reloaded graph was a tree.
    - **Fix:** the reloaded graph has `q` under the Switch and the Iterate, and a square under all four inputs of the
      root Quadrant. `state()` returns a `State` TypedDict and reads each function's constants and links through
      `function_read`.
  - Questioned by TST-1170 (2026-12-02).

- [x] **TST-1166 · The variables' sentences claim cases no cell measures** · `tests/test_all_tools/fx_maps/designer_scripts/fx_map_graphs.py:67-78`, `tests/test_all_tools/fx_maps/designer_scripts/fx_map_graphs.py:680-688` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** "Each variable reads the same in a Quadrant's function, a Switch's and an Iterate's at one place":
    in the copies, an Iterate isn't a reader (`continue` at line 684). "`$number` is the copy of the nearest Iterate
    above": every `$number` read sits directly below its Iterate.
  - **Scenario.** A Quadrant under a Quadrant under an Iterate, the shape a builder makes, reads `$number` through a
    parent, which is unmeasured.
  - **Fix.** Add the cell (a Quadrant under a Quadrant under an Iterate of 4 copies, its opacity reading `$number`),
    or narrow both sentences.
  - **Resolution: done**.
    - **Test:** `$number + 1 read in a Quadrant under a Quadrant in an Iterate's 4 copies: the sum`, expecting 10.000
      (4 if every copy read 0). It failed with `no line`, then passed.
    - **Fix:** `under_a_quadrant_in_copies` builds the cell, with a control of opacity 1/16. The first sentence is
      narrowed: in an Iterate's copies it holds for a Quadrant and a Switch only.

- [x] **TST-1167 · Words in the docstring the checks don't back, and two facts measured but not written** · `tests/test_all_tools/fx_maps/designer_scripts/fx_map_graphs.py:87-106` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.**
    - "`hurst` at its default, 1": nothing reads or sets `hurst`.
    - "the copy drawn last": a copy is told by its `$number`, not by the order it is drawn in.
    - "the image's pixel under the frame's centre": the centres fall on pixel boundaries of the 64 px image.
    - "opens the FX-Map node's compositing graph": the package holds that one graph only, so it can't be told from
      "the package's only graph" (`measure_opening`).
    - A Switch drawing its `output0` child when `switch` is false and its `output1` child when true, and an Iterate
      copying its `output1` child, are measured but not written.
  - **Scenario.** Steps 3 and 4 build on these sentences.
  - **Fix.** Narrow the first four, or measure them (read `hurst`; a second graph in the package); write the two
    facts.
  - **Resolution: done**.
    - **Test:** `the FX-Maps' hurst, as made | 1`; the FX-Map in its package's second graph, so that opening it is told
      from opening the package's only graph (`opened then the FX-Map's graph, which the package's second graph holds
      | SDSBSCompGraph mcp_selftest_fx_open`); a Switch with a square of 0.25 under `output0` and 0.75 under `output1`
      (`0.250`, `0.750`). Each failed with `no line`, then passed.
    - **Fix:** those measurements, and the facts written: a Switch draws its `output0` node while `switch` is false
      and its `output1` node while true; an Iterate draws its `output1` node once per copy. Rewritten: copies named by
      `$number` (copy 0, copy 1). Narrowed: `$pos` (0.25, 0.25) reads the pixel (16, 16) of 64, whose top-left corner
      that point is.

- [x] **TST-1168 · Two types wider than python.md allows** · `tests/test_all_tools/fx_maps/designer_scripts/fx_map_graphs.py:146-150`, `tests/test_all_tools/fx_maps/designer_scripts/fx_map_graphs.py:934` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** `Args.part: str` is one of `PARTS`' 11 keys, and `state(fg) -> dict[str, str]` has five known keys.
    `.claude/rules/python.md` asks for a `Literal` and a `TypedDict` there.
  - **Scenario.** A wrong part name or aspect key passes the type checker.
  - **Fix.** A `Literal` for the part, a `TypedDict` for the state, or say why not.
  - **Resolution: done**.
    - **Test:** none possible: types only. mypy strict passes.
    - **Fix:** `Part`, a `Literal` of the 11 parts, for `Args.part` and `PARTS`' keys; `State`, a `TypedDict`, for
      `state()`, indexed through `Aspect`.
  - Questioned by TST-1171 (2026-12-02).

- [x] **TST-1169 · The grey blend lines can't tell an opacity's fourth component from the sum of its first three · follows TST-1163, generation 2** · `tests/test_all_tools/fx_maps/designer_scripts/fx_map_graphs.py:114-115`, `tests/test_all_tools/fx_maps/checks.py:20-23` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** `LIGHT, DARK = '(0.2, 0.2, 0.2, 0.6)', '(0.1, 0.1, 0.1, 0.3)'`: in both, the fourth component equals the
    sum of the first three. The docstring says "in a grey FX-Map, each copy draws its opacity's fourth component", and
    0.9 and 0.6 read the same if it draws the sum.
  - **Scenario.** Step 4 sets a grey FX-Map's opacity from this sentence. If the grey value is the sum, `(v, v, v, 1)`
    draws 3v.
  - **Fix.** One opacity whose fourth component differs from the sum of the first three (one square of (0.1, 0.2,
    0.3, 0.9) tells the fourth, the sum, the mean and the first apart), and the sentence as measured.
  - **Resolution: done**.
    - **Test:** a square of opacity (0.1, 0.2, 0.3, 0.9) in a grey FX-Map, expecting 0.900, failed with `| 0.200`:
      the sentence was wrong for a stored opacity. Replaced by four lines for (0.1, 0.2, 0.9, 0.5), whose components,
      sum and mean differ, stored and from a function, in grey and in colour. They failed with `no line`, then passed:
      grey stored `0.400`, grey from a function `0.500`, colour either way `0.050, 0.100, 0.450, 0.500`.
    - **Cause:** both blend opacities had a fourth component equal to the sum of the first three, and every blend cell
      took its opacity from a function.
    - **Fix:** the four squares in the `drawing` part, and the fact as measured: in colour, each channel times the
      fourth component and alpha the fourth, either way; in grey, a stored opacity draws the mean of its first three,
      a function's its fourth. The blend bullet says its opacities come from a function.
    - **Also covered:** the colour blend lines shared the tie; the new colour line lifts it.

- [x] **TST-1170 · Three docstrings say other than what their code reads · follows TST-1165, generation 2** · `tests/test_all_tools/fx_maps/designer_scripts/fx_map_graphs.py:1118-1120`, `tests/test_all_tools/fx_maps/designer_scripts/fx_map_graphs.py:88-89`, `tests/test_all_tools/fx_maps/checks.py` (`check_what_an_fx_maps_variables_read`) · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.**
    - `measure_reload`: "then the Switch's function as read after it"; the code prints three functions.
    - "at depth 2 each sixteenth's": `readings.py` reads five of the sixteen.
    - The variables check's docstring names "nested Iterates" only, not the new Quadrant under a Quadrant.
  - **Scenario.** A reader looks for lines that aren't there, or takes five sixteenths for sixteen.
  - **Fix.** Say what each reads.
  - **Resolution: done**.
    - **Test:** none: docstrings only.
    - **Fix:** `measure_reload` names the three functions it prints; the `$pos` fact says five sixteenths were read;
      the variables check's docstring adds `$number` in a Quadrant under a Quadrant in an Iterate's copies.

- [x] **TST-1171 · Closed sets typed `str` beside `Part`: a variable's kind, a place and a reader · follows TST-1168, generation 2** · `tests/test_all_tools/fx_maps/designer_scripts/fx_map_graphs.py:345-895` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** `kind: str` takes only `'float1'` or `'float2'` (`get` 345, `shown_read` 369, `decoded` 461,
    `read_through` 718, `reads` 882, the `cells` tuples); `place: str` only `POINTS`' four (`leaf` 397, `placed` 402,
    `calibrated` 443, `read_on` 452, `drawn` 474, `read_through` 718); `reader: str` three values (`read_through`
    718). `.claude/rules/python.md` asks for the most specific type, as TST-1168's `Part` did.
  - **Scenario.** A typo such as `'float3'` passes mypy and fails inside Designer.
  - **Fix.** A `Literal` for each.
  - **Resolution: done**.
    - **Test:** none possible: types only. A scratch copy calling `leaf(fg, 'at depth 3')`, `get(fg, 'float3', ...)`
      and `read_through(fg, 'a Dot', ...)` gave 3 mypy errors.
    - **Fix:** `Place`, `Kind` and `Reader` `Literal` types, the place constants typed `: Place`, and a `Cell` alias
      for the cells.

- [x] **SRV-300 · An FX-Map's function may read six variables and `$pos` through a call, none measured there** · `mcp_server/function_compiler.py:145-185` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** Step 1 measured `$depth`, `$depthpow2`, `$number` and `$pos` in an FX-Map's function. The `fxmap`
    kind also compiles `$size`, `$sizelog2`, `$tiling`, `$time`, `$physicalsize` and `$pixelratio`, and `$pos` read
    through a function graph ("which isn't measured", the comment at ~166). AGENTS.md: before code that depends on
    Designer's behaviour, measure every case the code distinguishes.
  - **Scenario.** Step 4 builds a Quadrant's function reading `$size`; if it reads another value in an FX-Map, the
    user gets a wrong result and no message.
  - **Fix.** Measure each in the `fx_maps` category (at depth 1 in a Quadrant's function, and `$pos` through a
    function graph the Quadrant calls), and refuse in the `fxmap` kind each that doesn't give its value.
  - **Resolution: done**.
    - **Test:** `check_what_the_other_variables_read_in_an_fx_map` ("designer facts", the part `others`), in a 64 px
      graph of physical size (40, 80, 120), each variable read with the compiler's getter in a Quadrant's `opacity` at
      depth 1 and in a Pixel Processor: `$size` (64, 64), `$sizelog2` (6, 6), `$tiling` 3, `$time` 0,
      `$physicalsize` (40, 80, 120), `$pixelratio` 1 (0 at stretch), the same in both. `$pos` read through a function
      graph the Quadrant calls gave each quarter's centre, as read directly.
    - **Fix:** none needed in the compiler: each variable gives its value there, so the `fxmap` kind refuses nothing
      more. The facts are in the script's docstring and `REFUSED`'s basis comment.
  - Questioned by SRV-302 (2026-12-02).

- [x] **SRV-301 · `FX_MAP_ONLY` can be read as the FX-Map node's own functions** · `mcp_server/function_compiler.py:156` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** "which this tool lets only the functions of an FX-Map's nodes read": the `sbs::compositing::fxmaps`
    node's own parameters' functions are of the kind `parameter` and refuse `$depth`.
  - **Scenario.** An agent puts `$depth` on the FX-Map node's parameter, reads the refusal, and tries again on the
    same node.
  - **Fix.** Name the nodes inside the FX-Map (its Quadrants, Switches and Iterates).
  - **Resolution: done**.
    - **Test:** the expected messages reworded first in `tests/unit/test_function_compiler.py`: 18 tests failed on
      the old wording, then passed.
    - **Fix:** `FX_MAP_ONLY`: "...lets only the functions of the nodes inside an FX-Map read: its Quadrants, Switches
      and Iterates, not the FX-Map node itself". `FX_MAP_GRAPH`: "even one a node inside an FX-Map calls".
    - **Also covered:** `_FUNCTION_OF['fxmap']` is "a function of a node inside an FX-Map"; two comments.
  - Questioned by TST-1173 (2026-12-02).

- [x] **HLP-365 · No test ties the helpers' `_Kind` to the compiler's `Kind`** · `mcp_server/designer_helpers/functions.py:102`, `tests/unit/test_function_reads.py:457` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** `_Kind` is a hand copy of `function_compiler.Kind`; `test_each_kind_of_function_has_its_name`
    compares `_FUNCTION_OF` with `_Kind` only.
  - **Scenario.** A kind added to the compiler and not to the helpers passes every test.
  - **Fix.** Assert the two equal, as SRV-292 derived `EVERY_KIND` from `Kind`.
  - **Resolution: not a bug**.
    - **Test:** `test_each_kind_of_function_has_its_name` asserts `get_args(helpers._Kind) == get_args(Kind.__value__)`.
    - **Why not:** with `fxmap` taken out of the helpers' `_Kind` for one run, two existing tests failed besides the
      new assertion: `test_the_build_reads_the_compilers_function_and_the_reads_target_as_they_are` (the helpers'
      `_Target` against the server's, whose `kind` is the compiler's `Kind`) and
      `test_the_function_read_is_printed_as_the_server_reads_it`. The new assertion is kept as a direct guard.

- [x] **SRV-302 · No test compiles `$physicalsize` in the `fxmap` kind · follows SRV-300, generation 2** · `mcp_server/function_compiler.py:183-185`, `tests/unit/test_function_compiler.py:331`, `:480` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** The comment says the `fxmap` kind is refused none of the six variables SRV-300 measured.
    `test_an_fx_maps_function_refuses_no_variable_a_function_graph_reads` takes only the variables a function graph
    may read, which leaves out `$physicalsize`; the getter test compiles it with `perpixel` only.
  - **Scenario.** A stray `fxmap` row for `$physicalsize` in `REFUSED` passes every test, and an agent is refused a
    read measured to work.
  - **Fix.** Compile `$physicalsize` with `kind='fxmap'` in a test.
  - **Resolution: done**.
    - **Test:** a row `('$physicalsize', 'get_float3', 'float3', 'fxmap')` in
      `test_a_variable_is_read_with_the_get_node_of_its_type`. Against a stray `REFUSED['$physicalsize']['fxmap']` row,
      added by a scratch pytest plugin, it failed (`column 1: a stray row`) while step 2's guard passed; then it passed.
    - **Cause:** the guard took only the variables a function graph may read, and the getter test compiled
      `$physicalsize` with `perpixel` only.

- [x] **TST-1173 · No test gives the FX-Map node's own parameter the kind `parameter` · follows SRV-301, generation 2** · `tests/unit/test_set_function.py:612-624` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** `FX_MAP_ONLY` now says "not the FX-Map node itself", resting on `_function_kind` telling the nodes
    inside an FX-Map by `startswith('sbs::fxmap::')`. The test's rows have no `sbs::compositing::fxmaps`.
  - **Scenario.** A looser test, such as `'fxmap' in definition`, gives the FX-Map node `fxmap`, every test passes, and
    `$depth` is built on the FX-Map node's parameter.
  - **Fix.** A row `('sbs::compositing::fxmaps', '$outputsize', 'parameter')`.
  - **Resolution: done**.
    - **Test:** a row `('sbs::compositing::fxmaps', '$outputsize', 'parameter')` in
      `test_a_functions_kind_is_told_by_its_node_and_parameter`. Against a looser `'fxmap' in _definition_id(node)`, a
      temporary edit since restored, only that row failed (`assert 'fxmap' == 'parameter'`); then it passed.

- [x] **TST-1174 · Three sentences still say `$time` isn't measured** · `mcp_server/GUIDE.md:231`, `tests/unit/test_function_compiler.py:360`, `mcp_server/server_tools/functions.py:41` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** SRV-300's check read `$time` as 0 in a Pixel Processor and in a Quadrant. GUIDE.md still says "a float
    for `$time`, which isn't measured", as does the test's comment, and set_function's `EXPRESSION` gives `$time
    (float)` without what it reads.
  - **Scenario.** An agent writes `sin($time * 6.28)` for an animation, and it builds a constant with no word of it.
  - **Fix.** Say what was measured: `$time` reads 0 in Designer (GUIDE.md within its bound). Whether to refuse it, as
    `READS_ZERO` refuses `$normalformat`, waits for the user.
  - **Resolution: done**.
    - **Test:** none: sentences only.
    - **Fix:** GUIDE.md: "a float for `$time`, which reads 0 (the `fx_maps` checks)"; the test comment: "which reads 0
      in Designer"; set_function's `EXPRESSION`: "`$time (float: reads 0)`".
    - **Also covered:** the getter test's comment at ~316, "all but $time measured too", now names the check that
      measures `$time`. Nothing refuses `$time`: that waits for the user.

- [x] **SRV-303 · The node list drops `shown()`'s line on what setting a function back changes** · `mcp_server/fx_map_list.py:116-126` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** `text, line = ... shown(...)`, then `texts[pid] = text`: `line` is kept only when `text` is None. For a
    function whose text compiles back to its normal form, `shown()` says what setting it back changes (one `get` per
    name, nodes feeding nothing dropped), which `describe_graph` prints for a node's function (item 117).
  - **Scenario.** A Quadrant's `opacity` built by hand with two `get_float1 $depth` nodes and a stray node is listed
    as `"$depth * 0.5"` with no line; an agent edits its constant and step 4's tool sets it, and the stray node and the
    duplicate `get` go, unannounced.
  - **Fix.** Gather those lines per node and parameter, as the kept ones are, naming `set_fx_map` once it exists, and
    print them before the list.
  - **Resolution: done**.
    - **Test:** a function of two `get` nodes of `$depth` and a stray constant, in the unit tests' read and in the
      live check (`<p>.frameoffset: its set_function expression, set back, makes one get node of each name (1 fewer)
      and drops 1 node that feeds nothing the output reads.`): both failed with the line missing, then passed.
    - **Cause:** `written()` kept `shown()`'s line only when it showed no text.
    - **Fix:** `shown()` returns its line as a clause; `describe_graph` wraps it for a node's function as before
      (`SET_BACK`), and `written()` with `CHANGED_LINE`, gathered with the kept lines before the list. Step 4 names
      `set_fx_map` there.

- [x] **SRV-304 · A kept function's nodes can't be read through any tool** · `mcp_server/fx_map_list.py:48-49`, `mcp_server/server_tools/discovery.py` (`_fx_map_described`) · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** A function no expression writes is listed `{"kept": true}` with its reason. `list_nodes=True` lists
    the FX-Map graph's nodes, not the function's; `describe_graph(node_id=<inner id>, parameter=...)` can't name an
    inner node; `include_params` names its driver only.
  - **Scenario.** A Quadrant's `opacity` uses `sequence` and `set`: the agent can't see what it computes, or whether
    to keep or replace it, without raw code.
  - **Fix.** With `list_nodes=True`, list each kept function's nodes as `describe_graph` lists a parameter's function.
  - **Resolution: done**.
    - **Test:** a unit test and a live line expecting each kept function's nodes after the FX-Map's with
      `list_nodes=True` (4 lines, the `sequence` node among them): both failed, then passed.
    - **Fix:** the helpers send each function's node lines (`_FxFunctionRead.lines`); `written()` gives a kept
      function's under "The nodes of <node>.<param>'s function, as Designer holds them:", shown with `list_nodes`.
  - Questioned by SRV-320 (2026-12-02).

- [x] **SRV-305 · `describe_graph`'s docs say `limit` caps the FX-Map list, and nothing that nodes may share a parameter set** · `mcp_server/server_tools/discovery.py:52` and its FX-Map paragraph · confirmed · found 2026-12-02 by two reviewers (Sonnet)
  - **Defect.** `limit`: "Caps how many nodes are listed (the rest are counted)", while the list holds every node,
    and only the `list_nodes` listing is cut. Nodes sharing one parameter set are listed each with the same values,
    and neither the docstring nor the result says the list can't show it.
  - **Scenario.** `limit=20` on an FX-Map of 300 nodes gives 300 entries; an agent edits one of two linked nodes,
    not knowing the other follows.
  - **Fix.** Say that `limit` cuts only the `list_nodes` listing, and, in one sentence, that two nodes may share one
    parameter set, which the list can't show (the user's line for `set_fx_map`, 2026-12-02).
  - **Resolution: done**.
    - **Test:** a live line with `list_nodes=True, limit=2`: every node in the list, 2 node lines and `... 5 more`,
      the kept function's nodes still there.
    - **Fix:** `limit`'s description: "An FX-Map's node list holds every node: limit cuts only the graph's nodes that
      list_nodes adds after it." The docstring: "Two nodes may share one parameter set, which the list can't show: a
      change of one changes the other" (`check_nodes_sharing_one_parameter_set`).

- [x] **SRV-306 · Three citations lead nowhere** · `mcp_server/fx_map_list.py:37`, `tests/unit/test_fx_map_list.py:176`, `mcp_server/designer_helpers/describe_functions.py:19-20` · confirmed · found 2026-12-02 by two reviewers (Sonnet)
  - **Defect.** Two cite PLAN.md ("the names the user chose (PLAN.md, the user's decisions)"), which the branch's
    last commit deletes. `describe_functions.py` cites `check_what_an_fx_maps_graph_holds` for "SDSBSFxMapGraph and
    SDSBSFxMapNode add no method of their own", which that check doesn't measure (it prints class names).
  - **Scenario.** A maintainer follows the pointer and finds nothing.
  - **Fix.** "the names the user chose, 2026-12-02"; cite sd's stubs (`sd/api/sbs/sdsbsfxmapgraph.py`,
    `sdsbsfxmapnode.py`: `__init__` only), or drop the parenthesis.
  - **Resolution: done**.
    - **Test:** none: citations only.
    - **Fix:** "the names the user chose, 2026-12-02" in `fx_map_list.py` and its test; `describe_functions.py`
      cites sd's `sd/api/sbs/sdsbsfxmapgraph.py` and `sdsbsfxmapnode.py`, which define `__init__` only.

- [x] **TST-1175 · Two types wider than python.md allows in the step's check** · `tests/test_all_tools/fx_maps/designer_scripts/fx_map_graphs.py:347`, `tests/test_all_tools/fx_maps/checks.py:497` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** `fx_enum(enum: str, ...)` takes three ids only, as TST-1171's `Place` did; `fx_map = json.loads(rest)`
    is an implicit `Any`, where `.claude/rules/python.md` asks `object` for parsed JSON before it is checked.
  - **Scenario.** `fx_enum('blendmode', ...)` passes mypy and fails inside Designer.
  - **Fix.** A `Literal` of the three ids; `fx_map: object` before the `try`.
  - **Resolution: done**.
    - **Test:** a probe line `fx_enum('blendmode', 'max')` passed mypy before the fix and failed it after; removed.
    - **Fix:** `type FxEnum = Literal['patterntype', 'blendingmode', 'imagefiltering']`; `fx_map: object = None`
      before the `try`.
  - Questioned by TST-1183 (2026-12-02).

- [x] **TST-1176 · The script's list of parts says `listed` adds only an FX-Map · follows HLP-366, generation 2** · `tests/test_all_tools/fx_maps/designer_scripts/fx_map_graphs.py:24` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** "- `listed`: an FX-Map added to the graph ARGS['graph'] ...": since HLP-366's fix, `build_listed` also
    adds a graph input (`listed_k`) and a function graph of the package (`mcp_selftest_twice`).
  - **Scenario.** A check added after `listed` that counts the self-test graph's inputs or the package's function
    graphs meets two the list never names.
  - **Fix.** Name both in that line.
  - **Resolution: done**.
    - **Test:** none: a docstring line.
    - **Fix:** "`listed`: an FX-Map, which describe_graph's check of the node list reads, added to the graph
      ARGS['graph'], with the graph input `listed_k` it adds there and the function graph `mcp_selftest_twice` it adds
      to its package".

- [x] **SRV-308 · A malformed list gets a misleading message, or a raw `TypeError`** · `mcp_server/fx_map_list.py:283-327` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** `type_ not in DEFINITIONS` raises `TypeError: unhashable type` for `{"type": ["quadrant"]}`, which
    `set_fx_map` doesn't catch; a node written as a string says "its type, None, is none of ..."; `"root": 1` gives
    "the root, 1, is no node of the list" while node "1" exists, and a child `2` the same.
  - **Scenario.** Ids look like numbers, so an agent writes them unquoted and reads that a node it named doesn't exist.
  - **Fix.** Refuse a name, child or root that isn't a string, saying names are strings ("2"); a node that isn't an
    object; a type that isn't a string, before the `in`. A unit test of each.
  - **Resolution: done**.
    - **Test:** `test_a_name_type_or_node_of_another_form_is_refused_saying_what_it_takes`, 4 cases, which raised
      `TypeError` or misled before the fix.
    - **Fix:** `_shaped` refuses a node that isn't an object and a type that isn't a string; `_unnamed` says to write
      a name as a string ("the root is 1, a number: write a node's name as a string, \"1\""); the root's refusal
      reads "the root names X, which is no node of the list".
  - Note (2026-12-02): the function is `_named`, not `_unnamed`.

- [x] **SRV-309 · Two messages say more than the code does** · `mcp_server/function_compiler.py:158-165`, `mcp_server/fx_map_list.py:67` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** `FX_MAP_ONLY` and `FX_MAP_GRAPH`, which set_function's refusals share, say "this tool lets only the
    functions of the nodes inside an FX-Map read" it: set_function reaches no such node; set_fx_map does.
    `CHANGED_LINE`, "its expression, set back with set_fx_map, makes ...", reads as if the list sent back sets it back,
    while `planned` keeps an unchanged function; only a changed one is compiled.
  - **Scenario.** An agent refused `$depth` by set_function tries an inner node's id with it; another reads that its
    unchanged list will rewrite a function's nodes.
  - **Fix.** "only set_fx_map's functions read it"; `CHANGED_LINE` said of an expression changed and set with
    set_fx_map.
  - **Resolution: done**.
    - **Test:** the expected texts reworded first: 13 tests failed, then passed.
    - **Fix:** `FX_MAP_ONLY`: "only set_fx_map's functions read: those of an FX-Map's Quadrants, Switches and Iterates,
      not the FX-Map node's own"; `FX_MAP_GRAPH`: "no function graph may read, even one set_fx_map's functions call";
      `CHANGED_LINE`: "built from its expression, as set_fx_map builds a changed one, it ...".
  - Questioned by SRV-319 (2026-12-02).

- [x] **SRV-310 · Types and unit-test gaps of the server side** · `mcp_server/server_tools/fx_maps.py:149`, `tests/unit/test_set_fx_map.py:417-454`, `mcp_server/designer_helpers/fx_maps.py:171,199` · confirmed · found 2026-12-02 by two reviewers (Sonnet)
  - **Defect.** `built = {**plan, 'functions': compiled}` is inferred `dict[str, object]`; the helper's
    `_ValueSet.value: Json` and `_FxParameter.default: Shown` are wider than the server's `Value`. The tool's test
    checks only `plan['functions']` of what is sent; no test sends `written(READ).fx_map` into `planned`;
    `test_a_call_from_an_fx_map_is_named_for_the_user_to_set_in_designer` names what its message no longer says;
    two `pytest.raises(Exception)` would pass on a stray `TypeError`.
  - **Scenario.** A glue change dropping `links` from what is sent passes every unit test.
  - **Fix.** A `TypedDict` for what is sent; the narrower value types; the whole plan asserted; a test of `planned`
    over `written`'s list; the test renamed; `ToolError` in the `raises`.
  - **Resolution: done**.
    - **Test:** the tool's test asserts the whole plan sent; `test_the_list_describe_graph_writes_given_back_changes_nothing`
      runs `planned` over `written(READ)`'s list (it passed before any change: a gap, not a bug); `pytest.raises(ToolError)`.
    - **Fix:** `_FxPlan` (HLP-367); the test renamed `test_a_call_from_an_fx_map_is_named_to_set_again_with_set_fx_map`;
      the helper's value types answered under HLP-367.

- [x] **TST-1178 · The in-place check can stop the category, and the refusals check's docstring says more than it asserts** · `tests/test_all_tools/fx_maps/checks.py:675-698`, `:724-725` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** `{**nodes, a: {**nodes[a], ...}}` and `now[a]` raise `KeyError` when `describe_graph`'s list lacks `a`
    or doesn't parse, which stops the category's later checks in a whole run (`category_run.py`). The refusals check's
    docstring says each refusal says nothing was changed; the non-FX-Map one is checked for "not an FX-Map" only.
  - **Scenario.** One failed read loses the refusals, variables and editor checks of the run.
  - **Fix.** Return after the first check when `a` is missing, as `common.refused` does; narrow the docstring.
  - **Resolution: done**.
    - **Test:** none: the check's own flow.
    - **Fix:** the in-place check ends with a recorded failure when `describe_graph`'s list lacks a node its next step
      edits; the refusals check's docstring says the non-FX-Map case is checked for "not an FX-Map".

- [x] **TST-1179 · Types and layout of the step's check files** · `tests/test_all_tools/fx_maps/node_lists.py:20-94`, `tests/test_all_tools/fx_maps/checks.py:676-857` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** The node list is `dict[str, Json]` where `fx_map_list.FxMap` fits; `Cell.place`, `Cell.kind` and
    `at(place: str, ...)` are closed sets typed `str` (TST-1171's pattern), and `at()`'s `else` builds the root's list
    for a misspelt place; `Cell`, `SAMPLED_AT` and the cell table sit between the checks, and `SAMPLED_AT` repeats the
    drawing check's literals.
  - **Scenario.** A misspelt place builds the wrong FX-Map and the check compares the wrong reads.
  - **Fix.** `FxMap` and `Literal`s; the scaffolding in `node_lists.py` or `readings.py`, the drawing check using
    `SAMPLED_AT`.
  - **Resolution: done**.
    - **Fix:** `Place` and `Kind` `Literal`s in `readings.py`, `SAMPLED_AT` moved there and used by the drawing check;
      `Cell`, `SHOWN`, `AT_POS`, `SAMPLED` and `cells()` in `node_lists.py`; `at()` handling the root explicitly. The
      node lists stay `dict[str, Json]`: mypy refused an `FxMap` in a tool call's arguments (`Mapping[str, JsonSent]`),
      as `node_lists.py`'s docstring says.
  - Questioned by SRV-312 (2026-12-02).

- [x] **TST-1180 · Two test gaps of step 4's fixes · follows HLP-368, generation 2** · `tests/unit/test_set_fx_map.py:583` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** `test_the_links_hold_no_cycle_at_any_step` calls `_linked` directly: nothing checks that the helpers'
    `set_fx_map` calls it, so the old loop put back passes every test. No test gives back, unchanged, a function on a
    parameter where a variable is refused (or, after SRV-311, warned about), so compiling every function of the list
    passes too.
  - **Scenario.** A regression restores the per-link loop; another compiles unchanged functions and refuses (or warns
    on) a list `describe_graph` wrote.
  - **Fix.** A test that the helpers' `set_fx_map` links through `_linked`; one giving back a `randomseed` held as
    `int($number)` unchanged with no refusal or warning, then changed.
  - **Resolution: done**.
    - **Test:** `test_the_build_links_through_linked` (the helpers' `set_fx_map` hands its links to `_linked`,
      monkeypatched) and `test_a_warned_function_given_back_unchanged_gives_no_warning` (unchanged: none; changed:
      one); the live warning check also sends back `describe_graph`'s list holding warned functions, with no warning.

- [x] **SRV-312 · Types, unused parameters and two names of the measurement · follows TST-1179, generation 2** · `mcp_server/server_tools/fx_maps.py:38`, `tests/test_all_tools/fx_maps/readings.py:17-74`, `tests/test_all_tools/fx_maps/designer_scripts/fx_map_graphs.py:124,1577` · confirmed · found 2026-12-02 by two reviewers (Sonnet)
  - **Defect.** `UNREAD`'s `(why, instead)` pairs told apart by position; the readers (`READERS`, the keys of
    `NUMBER_READS`, `DIRECT_READS`, `Args.parameters`) and the verdicts (`verdict()`'s return, `DIRECT_READS`' values,
    `BLENDS_BY_COPY`) closed sets typed `str`, though the script's `Reader` `Literal` exists; `blended()`'s `mode` and
    `colour` and `drawing_rand`'s `g` and `fx` never used.
  - **Scenario.** A misspelt verdict or reader fails only as a missing line.
  - **Fix.** A `NamedTuple` for the reasons (or the warnings, SRV-311), `Literal`s for readers and verdicts, the unused
    parameters dropped.
  - **Resolution: done**.
    - **Fix:** `Measured` a `NamedTuple`; `Reader`, `FxVariable` and `Verdict` `Literal`s; `blended(g, mode)` without
      its unused parameters, `drawing_rand` gone with the old parts.
  - Questioned by SRV-314 (2026-12-02).

- [x] **SRV-314 · Names and types that nothing ties to the measurement · follows SRV-312, generation 3** · `mcp_server/server_tools/fx_maps.py:58`, `tests/test_all_tools/fx_maps/readings.py:17-25`, `tests/test_all_tools/fx_maps/designer_scripts/fx_map_graphs.py:150` · confirmed · found 2026-12-02 by two reviewers (Sonnet)
  - **Defect.** `FX_MAP_VARIABLES` is a third copy of the four names (beside `readings.FX_VARIABLES` and the
    compiler's `FX_MAP` plus `$pos`), and the unit test iterates it, so dropping one fails nothing; `Measured.check`
    holds a check's name as a free string; `READERS`, `READS`' keys and the script's `VARIABLES`' keys are closed sets
    typed `str` beside the `Reader` and `FxVariable` `Literal`s; the Switch and Iterate call builds `Images(g)` unused.
  - **Scenario.** A variable dropped from `FX_MAP_VARIABLES` loses its warnings with every test passing.
  - **Fix.** `(*FX_MAP, '$pos')`; a `Literal` for the checks named; the `Literal`s on the twins (the aliases moved
    above them); the unused `Images` dropped.
  - **Resolution: done**.
    - **Fix:** `FX_MAP_VARIABLES` is `(*FX_MAP_ONLY_VARIABLES, '$pos')`; `Measured.check` is a `Check` `Literal`;
      `READERS`, `READS` and the script's `VARIABLES` typed by `Reader` and `FxVariable`, moved below them; the
      script's probes split into `quadrant_probes(images)` and `switch_and_iterate_probes()`, so `Images(g)` is built
      only for a Quadrant.
    - **Tests:** `test_the_variables_warned_of_are_those_the_fx_maps_checks_measured` (tool, `readings.FX_VARIABLES`
      and a literal equal) failed with `$pos` dropped, then passed restored;
      `test_each_check_a_warning_names_is_a_check_of_the_fx_maps_category` failed with no `Check`, then passed.

- [x] **TST-1181 · The `returns` part's time is unrecorded, and the category's record is stale · follows SRV-311, generation 3** · `tests/test_all_tools/categories.py`, `tests/test_all_tools/fx_maps/checks.py:391-410` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** The part builds about 150 FX-Maps in two `designer_script` calls of `timeout_s: 120`; no run's time is
    recorded, and `categories.py` orders the category by its 13 s of step 1.
  - **Scenario.** Under the parallel full run the call nears its limit and fails at random, or the pool starts the
    category late.
  - **Fix.** Record each call's time and the category's from a scratch run in `categories.py`; split the Quadrant call
    by its probes if it is anywhere near the limit.
  - **Resolution: done**.
    - **Measured:** in one scratch run, the Quadrant call took 1.4 s and the Switch and Iterate call 1.2 s, of their
      120 s; the whole category took 22.2 s with its server's start. The Quadrant call stays whole.
    - **Fix:** `categories.py` records these times and moves `fx_maps.run` after safeguards (23 s), before
      graph_edit_wire (21 s).

- [x] **HLP-369 · The earlier seed probe cited by a commit the squash drops, and told short · follows SRV-313, generation 4** · `mcp_server/designer_helpers/fx_maps.py:107-110` · confirmed · found 2026-12-02 by two reviewers (Sonnet)
  - **Defect.** The docstring cites "git 2dc4d1b, fx_map_graphs.py's `directs()`" as the evidence that `int($number)`
    on `randomseed` is unsettled; the branch is squashed into `main`, so the hash stops resolving and `directs()` is
    gone from the script. It also says only that copies 1 and 3 drew a value no held seed gives, leaving out that copy
    2 drew seed 0's draw, which 65e5fcf recorded and `int($number)` wouldn't give.
  - **Scenario.** A maintainer re-measuring `randomseed` after the merge can't reach the probe the docstring cites.
  - **Fix.** Docs only, as generation 4 allows: say what the probe held and drew (seeds 0 to 3 held, `toint1($number)`
    per copy; copies 0 and 2 seed 0's draw, copies 1 and 3 a draw no held seed gives), without the hash.
  - **Resolution: done**.
    - **Fix:** the docstring says the earlier probe held each of seeds 0 to 3, then gave each copy `toint1($number)`
      as its seed, on each of the three types: copies 0 and 2 drew seed 0's draw, copies 1 and 3 a draw no held seed
      gives. The hash and `directs()` are gone; the account matches 65e5fcf's docstring and its `directs()`.
    - **Tests:** docs only; the docs tests, lint and types pass.

- [x] **AGT-139 · The commit rule says a compaction then loses nothing** · `AGENTS.md:10-12` · confirmed · found 2026-12-02 by a reviewer (Sonnet)
  - **Defect.** "so that a compaction, which can come without warning, loses nothing": the plan is current only as of
    the last commit, so a compaction between two commits still loses the work done since.
  - **Scenario.** The lead, after a compaction, takes "Where things stand" as complete and misses the work since the
    last commit.
  - **Fix.** Say what holds: a compaction loses at most the work since the last commit.
  - **Resolution: done**.
    - **Fix:** the sentence ends "loses at most the work since the last commit (the user, 2026-12-02)"; AGENTS.md is
      14,766 of its 15,000 bytes.
    - **Tests:** docs only; the docs tests, lint and types pass.

- [x] **SRV-315 · set_function's advice to an FX-Map's callers leads nowhere, and no live check makes it** · `mcp_server/server_tools/functions.py:386-391`, `mcp_server/fx_map_list.py:409` · confirmed · found 2026-12-02 by two reviewers (Opus)
  - **Defect.** A function graph whose inputs or output changed, called from an FX-Map's node, gets "give each its
    function again with set_fx_map"; `set_fx_map` compiles only a changed or new expression, so a call given back as
    `describe_graph` lists it is kept unchecked. After an output type change, the FX-Map keeps a function of another
    type than its parameter's, which `set_function` would refuse on a node. No live check makes `set_function` give
    this line (`_callers` finding an FX-Map's caller has never run in Designer).
  - **Scenario.** `paint` changes from a float4 to a float2 output; the agent gives the FX-Map's list back unchanged;
    nothing is said, and the Quadrant's opacity takes a float2.
  - **Fix.** Reword: read the FX-Map with `describe_graph(node_id=<the FX-Map node>)` and give each caller a changed
    expression, as one given back unchanged isn't rebuilt. A live check: `set_function` on `mcp_selftest_twice`, which
    the `listed` FX-Map's `patternsuppl` calls, gives the line naming that node's parameter.
  - **Resolution: done**.
    - **Fix:** the line now says a call reads 0 for an input it lost and gives the new output, then: read each FX-Map
      with describe_graph and give set_fx_map each call as a changed expression, as one given back unchanged isn't
      built again. A live check, `check_set_function_names_an_fx_maps_call_of_a_function_graph`, gives
      `mcp_selftest_twice` a float2 output, checks the line names `<graph>/<fx>/<p>.patternsuppl`, then undoes it.
    - **Tests:** `test_a_call_from_an_fx_map_is_named_to_set_again_with_set_fx_map` failed on the old wording, then
      passed. The live check, port 9893: failed on the old wording (the line came, so `_callers` finds an FX-Map's call
      in Designer, its first live run), failed with the helper's FX-Map callers forced to `[]`, passed; again after
      `/simplify` (19 of 19).
  - Note (2026-12-02): the failure on the old wording was of the check before `/simplify`; the committed check matches
    the line up to `calls it: `, which the old wording shares, so it guards that the call is found and named, and the
    unit test alone holds the advice's wording.
  - Questioned by TST-1186 (2026-12-02).

- [x] **SRV-316 · Types: implicit `Any` after a dict check, and a position as a list** · `mcp_server/fx_map_list.py:129, 278-288, 359, 387-410`, `mcp_server/designer_helpers/fx_maps.py:227` · confirmed · found 2026-12-02 by a reviewer (Opus)
  - **Defect.** `isinstance(functions, dict)` narrows to `dict[Any, Any]`, so `pid` and `fn` are `Any` and `fn` goes
    into `FunctionSet.expression` unchecked; the same in `_shaped`. `Made.position`, `_placed`'s values and the
    helper's `_Made.position` are `list[float]` for a pair.
  - **Scenario.** A slip handing a non-string expression to the plan passes mypy.
  - **Fix.** Bind the checked mapping as `Mapping[str, object]` so the existing checks narrow each value;
    `tuple[float, float]` for the positions, in both twins.
  - **Resolution: done**, types only.
    - **Fix:** the checked mappings bound as `Mapping[str, object]` in `_shaped` and `_parameters_planned`, so `fn`
      reaches `FunctionSet.expression` as `str | None`; positions `tuple[float, float]` in `Made`, `_placed` and the
      helper's `_Made`.
    - **Tests:** the 34 unit test files reading or running the helpers, the server and the self-test, with lint, types
      and the docs tests: 2263 passed before and after; the live `set_fx_map` checks passed before and after.
  - Questioned by SRV-322 (2026-12-02).

- [x] **SRV-317 · A kept function's value left out isn't set back to its default** · `mcp_server/fx_map_list.py:417-423`, `mcp_server/server_tools/fx_maps.py:195` · confirmed · found 2026-12-02 by a reviewer (Opus)
  - **Defect.** The docstring says "A parameter left out goes back to its default"; a parameter whose function is
    kept (a function with no output node, listed with the value it leaves) keeps its value when the value is left
    out, while a changed value is refused. That refusal says "give the value as listed" also where no value is listed
    (a kept function with an output node).
  - **Scenario.** An agent removes node 6's listed `patternrotation` to put it back to 0; nothing is set and the
    FX-Map keeps drawing 0.25.
  - **Fix.** KISS: narrow the docstring ("... unless its function is kept") and the refusal's wording to the case.
  - **Resolution: done**, the wording narrowed, no refusal added.
    - **Fix:** "A parameter left out goes back to its default, unless the list gives it a function", in
      `set_fx_map`'s docstring and the module's; the refusal says "give no value, or the one describe_graph lists, or
      leave the function out to delete it".
    - **Tests:** `test_a_kept_functions_value_is_given_as_listed_or_left_out` asserts the new text and that the value
      left out changes nothing.

- [x] **SRV-318 · "addsub adds a pattern": in colour, its alpha goes over** · `mcp_server/server_tools/fx_maps.py:106-107` · confirmed · found 2026-12-02 by a reviewer (Opus)
  - **Defect.** `check_what_an_fx_map_draws`' BLENDED holds, for a colour FX-Map in addsub, red 0.150 (0.2 × 0.6 +
    0.1 × 0.3, added) and alpha 0.720 (1 − 0.4 × 0.7, over), where an add gives 0.9; in grey it adds (0.900).
  - **Scenario.** An agent builds a colour FX-Map in addsub and expects the alpha coverage to add.
  - **Fix.** Narrow to what BLENDED holds, no new measurement: addsub adds each pattern's colour times its alpha (in
    grey, its value), and in colour its alpha goes over what is drawn below.
  - **Resolution: done**, wording only.
    - **Fix:** "addsub adds each pattern's colour times its alpha (in grey, the value it draws) to what is drawn below
      it, and in colour its alpha goes over what is drawn", as BLENDED holds.
    - **Tests:** `test_server` (the description's limit), lint, types and the docs tests.

- [x] **SRV-319 · describe_graph's docstring: "a function's expression, set back, changes its nodes" · follows SRV-309, generation 2** · `mcp_server/server_tools/discovery.py:145-146`, `:270`; `mcp_server/fx_map_list.py:18, 65, 186` · confirmed · found 2026-12-02 by a reviewer (Opus)
  - **Defect.** For an FX-Map, the list given back unchanged rebuilds no function, so "set back" says a change
    `set_fx_map` doesn't make. SRV-309 reworded `CHANGED_LINE` and missed these sentences.
  - **Scenario.** An agent gives the list back unchanged to drop a function's stray nodes, and nothing changes.
  - **Fix.** Say what `CHANGED_LINE` says: what building the function from its expression changes, which
    `set_fx_map` does only for a changed one.
  - **Resolution: done**, wording only.
    - **Fix:** describe_graph's docstring says the line tells "what building a function from its expression changes in
      its nodes, which set_fx_map does only for a changed expression"; the same in fx_map_list.py's docstrings and
      comments, `_fx_map_described`, two comments of `test_fx_map_list.py` and the describe check's docstring and
      label. "Set back" stays only where it is true, of `set_function` on a node.
    - **Tests:** the docs tests, lint and types.

- [x] **TST-1182 · Types: `kind: str` and a plan as a bare dict in the unit tests** · `tests/unit/test_set_function.py:633, 641`, `tests/unit/test_set_fx_map.py:697` · confirmed · found 2026-12-02 by two reviewers (Opus)
  - **Defect.** Two new tests type `kind` as `str` where `function_compiler.Kind` fits, as a neighbour does; `plan`
    is inferred `dict[str, object]` where `fx_map_list.Plan` fits.
  - **Scenario.** A misspelt kind or plan key passes mypy.
  - **Fix.** `Kind` for both; `plan: Plan`.
  - **Resolution: done**, types only.
    - **Fix:** `kind: Kind` in the two tests and in `test_the_target_reads_which_input_images_are_connected`;
      `plan: Plan = {**NOTHING_CHANGED, ...}`.
    - **Tests:** passed before and after.

- [x] **TST-1183 · `json.loads` results typed as what they aren't checked to be · follows TST-1175, generation 2** · `tests/test_all_tools/fx_maps/checks.py:533, 757`, `tests/test_all_tools/fx_maps/node_lists.py:78` · confirmed · found 2026-12-02 by a reviewer (Opus)
  - **Defect.** `ids: dict[str, str] = json.loads(got)` and `read: dict[str, Json] = json.loads(listed)`: an
    implicit `Any` annotated without a check; TST-1175 fixed the pattern at `fx_map: object = None` in the same
    function.
  - **Scenario.** A line decoding to a list raises inside the check and stops the category's later checks.
  - **Fix.** `object`, narrowed by `isinstance`, as line 556 does.
  - **Resolution: done**.
    - **Fix:** `node_list` parses into `read: Json`, narrowed by `isinstance`; `printed_ids(line) -> dict[str, str] |
      None` in node_lists.py replaces both ids lines, so a line that doesn't parse or isn't an object fails the check
      instead of raising.
    - **Tests:** the live checks passed before and after.

- [x] **TST-1184 · Comments pointing to what won't exist, or claiming more than they show** · `mcp_server/fx_map_list.py:30`, `tests/unit/test_fx_map_list.py:175-176`, `tests/unit/test_set_fx_map.py:149-150`, `tests/test_all_tools/fx_maps/node_lists.py:3, 134-151` · confirmed · found 2026-12-02 by three reviewers (Opus)
  - **Defect.**
    - "(REVIEW.md, the review of step 3)": a log entry a cleanup removes, with no ID.
    - "(167 of Designer's 306 FX-Maps; the fx_maps checks)" for "all four inputs": the scan counted a node under
      several inputs, and no check repeats it (`designer_helpers/fx_maps.py`, Designer's own packages).
    - "3 and 5 share one parameter set ... (the lead's decisions, for step 4)": the fixture lists them with different
      values, which a shared pair can't have, and PLAN.md goes with the branch.
    - node_lists.py's "the variables check" reads the cells: `check_set_fx_map_builds_functions_reading_each_variable`
      does.
  - **Scenario.** A maintainer follows a pointer after the merge and finds nothing, or the wrong check.
  - **Fix.** Drop or correct each: the reason alone; "several inputs" citing the helper's docstring; "3 and 5 hold the
    same opacity, standing for a pair sharing one set", citing the user's decision of 2026-12-02 or nothing; the
    check's name.
  - **Resolution: done**, comments only.
    - **Fix:** the pointer with no ID dropped, its reason kept; "167 of Designer's 306 FX-Maps put one node under
      several inputs of one parent (designer_helpers/fx_maps.py's docstring)"; "3 and 5 hold the same opacity,
      standing for a pair sharing one parameter set", citing nothing; node_lists.py names
      `check_set_fx_map_builds_functions_reading_each_variable`.
    - **Tests:** the docs tests, lint and types.
  - Questioned by TST-1187 (2026-12-02).

- [x] **TST-1185 · A Quadrant's probes cite a calibration no check holds · follows SRV-311, generation 3** · `tests/test_all_tools/fx_maps/designer_scripts/fx_map_graphs.py:1497-1500` · confirmed · found 2026-12-02 by a reviewer (Opus)
  - **Defect.** "(the fx_maps check's calibration: ... branchoffset (0.5, 0) moved a child at the root half the
    image)": no check holds a calibration of these settings (`calibration` occurs only here), no part sets (0.5, 0),
    and the `returns` part divides nothing ("a calibrated draw").
  - **Scenario.** A maintainer re-tuning a probe looks for the check that settled its values.
  - **Fix.** Docs only, as generation 3 allows: the settings chosen in a scratch run before the check; "a draw".
  - **Resolution: done**, docs only.
    - **Fix:** "a draw read at a point of each place. The settings were chosen in a scratch run before the check: ...";
      "calibration" gone.
    - **Tests:** the docs tests, lint and types.

- [x] **TST-1186 · The new live check's label says more than it matches · follows SRV-315, generation 2** · `tests/test_all_tools/fx_maps/checks.py:641-642` · confirmed · found 2026-12-02 by a reviewer (Opus)
  - **Defect.** The label ends "the result names the call, for set_fx_map", and SRV-315's record said the check failed
    on the old wording; the check matches the line up to `calls it: `, which the old and new wordings share with one
    caller, so it passes on the old wording too.
  - **Scenario.** A maintainer takes the live check as guarding the advice to use describe_graph and set_fx_map; only
    `test_a_call_from_an_fx_map_is_named_to_set_again_with_set_fx_map` does.
  - **Fix.** Narrow, as generation 2 allows: the label without "for set_fx_map". The record's note is under SRV-315.
  - **Resolution: done**, the label narrowed: "a function graph an FX-Map's node calls, its output changed: the result
    names the call"; the assertion unchanged. Tests: lint, types and the docs tests.

- [x] **TST-1187 · A comment quotes the library scan's 167 without its qualifier · follows TST-1184, generation 2** · `tests/unit/test_fx_map_list.py:176-177` · confirmed · found 2026-12-02 by a reviewer (Opus)
  - **Defect.** "167 of Designer's 306 FX-Maps put one node under several inputs of one parent"; the cited docstring
    counts 167 that do so "and of no other parent", the 29 under two parents or more apart.
  - **Scenario.** A maintainer quotes 167 as every FX-Map putting a node under several inputs of one parent.
  - **Fix.** Add ", and of no other parent", as the docstring says.
  - **Resolution: done**, the comment says "..., and of no other parent (designer_helpers/fx_maps.py's docstring)".
    Tests: `test_fx_map_list.py`, lint, types and the docs tests.

- [x] **SRV-320 · `list_nodes` reads as listing a kept FX-Map function's nodes without it · follows SRV-304, generation 2** · `mcp_server/server_tools/discovery.py:83-86` · confirmed · found 2026-12-02 by a reviewer (Opus)
  - **Defect.** "A function shown with no text lists them anyway": a kept function in an FX-Map's list is shown with
    no text, and `_fx_map_described` adds its nodes only with `list_nodes`.
  - **Scenario.** An agent calls describe_graph without `list_nodes` to see a kept function's nodes, and needs a second
    call.
  - **Fix.** Narrow, as generation 2 allows: "A node's function or a function graph shown with no text lists them
    anyway."
  - **Resolution: done**, narrowed: "A node's function or a function graph shown with no text lists them anyway."
    Tests: test_server, the docs tests, lint and types.

- [x] **SRV-321 · "The nodes under no node" means the nodes the root doesn't reach** · `mcp_server/fx_map_list.py:21-22, 363-364, 488-489` · confirmed · found 2026-12-02 by a reviewer (Opus)
  - **Defect.** The order is the root's tree, then "the nodes under no node, in Designer's order"; a node under a node
    the root doesn't reach is listed among them, and with no root every node is
    (`test_an_fx_map_with_no_root_lists_its_nodes_in_designers_order`).
  - **Scenario.** A maintainer expects an orphan's child after the orphan, or in the tree's rows.
  - **Fix.** "the nodes the root doesn't reach, in Designer's order", in the three places.
  - **Resolution: done**: "the nodes the root doesn't reach" in the module docstring, `_placed` and `_walked`; the
    other "under no node" phrases describe fixture nodes with no parent, and stay. Tests: the docs tests, lint and
    types.

- [x] **SRV-322 · `_value` returns a list it didn't narrow · follows SRV-316, generation 2** · `mcp_server/fx_map_list.py:436-439` · confirmed · found 2026-12-02 by a reviewer (Opus)
  - **Defect.** `isinstance(value, list) and all(isinstance(v, ...) for v in value)` narrows to `list[Any]`, so the
    list goes back as `Value` unchecked by mypy.
  - **Scenario.** A slip in the check passes mypy.
  - **Fix.** Build `items: list[...]` from the items that pass, and return it when none was dropped.
  - **Resolution: done**, types only: `_value` builds `items: list[Value]` from the items that pass and returns it
    when none was dropped, as `_converted` does. Tests: `test_set_fx_map.py` before and after, lint and types.

- [x] **SRV-323 · `set_fx_map` is hinted idempotent, and a list sent again undoes a shared set's change** · `mcp_server/server_tools/fx_maps.py:187`, `tests/unit/test_server.py:149` · confirmed · found 2026-12-02 by a reviewer (Opus)
  - **Defect.** `_tool`'s docstring: idempotent means "a second call with the same arguments leaves the user's work as
    the first did". With nodes a and b sharing one parameter set, a list changing a's opacity and keeping b's old one
    sets a's (both change, `check_set_fx_map_changes_an_fx_map_in_place`); the same list again finds a's as given
    and b's changed, and sets b's back, both returning to the old value. Step 4's log settled the hint on new names
    only.
  - **Scenario.** A client retries a call it takes as idempotent and undoes the change.
  - **Fix.** `idempotent=False`, its HINTS row `(False, True, False, False)`, as `apply_edits`; the description's
    shared-set sentence saying to start each change from `describe_graph`.
  - **Resolution: done**.
    - **Fix:** `idempotent=False`; the description's shared-set sentence ends "and the same list given again may undo
      the change, so start each change from describe_graph".
    - **Tests:** the HINTS row `(False, True, False, False)` first: `test_every_tool_declares_its_four_hints` failed,
      then passed.

- [x] **HLP-370 · Two documented behaviours of `set_fx_map` have no test, and the re-read's advice rebuilds over the change it found** · `mcp_server/designer_helpers/fx_maps.py:312-315`, `mcp_server/server_tools/fx_maps.py:183` · confirmed · found 2026-12-02 by a reviewer (Opus)
  - **Defect.**
    - The build refuses when the FX-Map changed since the tool read it; no test reaches that branch (the unit test
      fakes `_fx_map_target` returning the target), where `set_function`'s same guard has three. Its advice, "call
      set_fx_map again", rebuilds the same list over the change it found, the user's.
    - Warnings come only for `$number`, `$depth`, `$depthpow2` and `$pos` (`if variable in FX_MAP_VARIABLES`), as the
      helper's docstring says of the six other variables; every warning test reads one of the four, so dropping the
      filter passes them all.
  - **Scenario.** A refactor narrows the comparison and every test passes; a link the user made meanwhile then closes
    a cycle the plan's check never saw (HLP-368).
  - **Fix.** A `faked_helpers` test: `_fx_map_target` returning a read with another child refuses, and no node is
    made or linked; the advice "read it again with describe_graph and give set_fx_map the list edited from that";
    one warning case, `patterntype: 'int($tiling)'`, built with no warning.
  - **Resolution: done**.
    - **Fix:** the refusal ends "read it again with describe_graph and give set_fx_map the list edited from that".
    - **Tests:** `test_the_build_refuses_an_fx_map_changed_since_the_read` (a read with another child: refused, no node
      made or linked) failed on the old wording, and with the comparison removed in a scratch edit; passes.
      `test_a_variable_the_warnings_dont_name_is_built_with_no_warning` (`patterntype: 'int($tiling)'`) failed with
      the filter dropped in a scratch edit; passes.

- [x] **TST-1188 · The FX-Map kind is tested on paths set_function never takes, and its sampling read-back on none** · `mcp_server/fx_map_list.py:216`, `mcp_server/designer_helpers/functions.py:188`, `mcp_server/server_tools/functions.py:102, 245`, `mcp_server/server_tools/discovery.py:255-257`, `tests/unit/test_set_function.py:136, 640`, `tests/unit/test_function_shown.py:262-267, 294`, `tests/unit/test_set_fx_map.py:485` · confirmed · found 2026-12-02 by two reviewers (Opus)
  - **Defect.**
    - set_function finds its node with `_node` in the compositing graph, where an FX-Map's inner node is "not found"
      (measured in step 5, `open_graph` by the same `_graph_node`). Comments there say "inside an FX-Map too", and the
      `fxmap` rows of four set_function and describe_graph tests look as if they guard an FX-Map's function.
    - The one path an FX-Map's function takes, `written`'s `shown(..., 'fxmap', None, True)`, has no test of a
      function that samples: with `True` made `False`, every test passes and describe_graph lists each sampling
      function as `{"kept": true}`. `test_set_fx_map.py:485` says "describe_graph compiles it back with the same
      images (fx_map_list.written)", which its test doesn't check.
  - **Scenario.** A change drops `written`'s images; an agent can no longer edit a sampling FX-Map function as text.
  - **Fix.** A `test_fx_map_list.py` test: `written` over a compiled `sample(0, $pos)` gives that text. Narrow the
    comments to say set_function's node is never an FX-Map's (the kind is set_fx_map's); keep the rows (step 2 asked
    for the kind everywhere `Kind` is spelled out).
  - **Resolution: done**.
    - **Fix:** `test_a_function_sampling_the_fx_maps_input_image_is_written_as_its_expression`; the comments say
      set_function's and describe_graph's node is never one inside an FX-Map, and the kind fxmap is set_fx_map's
      (`_function_kind`'s docstring too); the `fxmap` rows kept; `test_set_fx_map.py:485` points to the new test.
    - **Tests:** the new test failed with `images` `False` in a scratch edit
      (`{'opacity': {'kept': True}} != {'opacity': 'sample(0, $pos)'}`); passes.

- [x] **TST-1189 · The in-place check undoes the earlier call when `moved` is refused** · `tests/test_all_tools/fx_maps/checks.py:829-843` · confirmed · found 2026-12-02 by a reviewer (Opus)
  - **Defect.** A refused `set_fx_map` leaves no undo step, and `undo_edits` then takes back the `one` call, so "one
    undo_edits takes the call back whole" fails too, naming a step of the same label.
  - **Scenario.** A planning regression refuses `moved`; the run shows a second FAIL that blames undo.
  - **Fix.** Return before the undo when the call is an error, as `check_one_undo_takes_back_edits_in_an_fx_maps_graph`
    and the SRV-315 check do.
  - **Resolution: done**: the check keeps the `moved` call's result and returns before the undo when it is an
    error; the docstring says so. Tests: a scratch run of `check_set_fx_map_changes_an_fx_map_in_place`, port 9893,
    exit 0 (6 checks).
