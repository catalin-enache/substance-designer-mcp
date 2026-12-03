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

**Last used:** PLG-45, SRV-327, HLP-370, INS-51, TST-1204, AGT-139.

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
| Low-medium | 0 | 0 |
| Low | 0 | 19 |
| **Total** | **0** | **19** |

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
| 2026-12-03, step 1 (sections, receipts and the gate) | Opus (developer) | 1 | 0 | 0 | 394,308 | 29 min |
| 2026-12-03, first review (step 1) | Sonnet | 2 | 6 [6 Low] | 6 [6 Low] | 390,125 | 12 min |
| 2026-12-03, the first review's fixes | Opus (developer) | 1 | 0 | 0 | 56,347 | 7 min |
| 2026-12-03, step 2 (the split by topic) | Opus (developer) | 1 | 0 | 0 | 284,277 | 11 min |
| 2026-12-03, second review (step 2) | Sonnet | 1 | 1 [1 Low] | 1 [1 Low] | 231,136 | 9 min |
| 2026-12-03, step 3 (the FX-Maps section) and TST-1194 | Opus (developer) | 1 | 0 | 0 | 482,622 | 24 min |
| 2026-12-03, set_fx_map's description (one sentence) | Opus (developer) | 1 | 0 | 0 | 8,843 | 1 min |
| 2026-12-03, third review (step 3) | Sonnet | 2 | 4 [4 Low] | 4 [4 Low] | 451,434 | 12 min |
| 2026-12-03, the third review's fixes | Opus (developer) | 1 | 0 | 0 | 29,311 | 4 min |
| 2026-12-03, step 4 (the trim) | Opus (developer) | 1 | 0 | 0 | 281,419 | 8 min |
| 2026-12-03, fourth review (step 4) | Sonnet | 1 | 4 [4 Low] | 4 [4 Low] | 202,793 | 8 min |
| 2026-12-03, the fourth review's fixes, ROADMAP.md's item 134 | Opus (developer) | 1 | 0 | 0 | 61,375 | 3 min |
| 2026-12-03, fifth review (the entire branch) | Opus | 2 | 4 [4 Low] | 4 [4 Low] | 496,953 | 6 min |
| 2026-12-03, the fifth review's fixes | Opus (developer) | 1 | 0 | 0 | 65,114 | 3 min |
| **Total** | | **17** | **19 [19 Low]** | **19 [19 Low]** | **3,436,057** | **137 min** |

## Review log

### 2026-12-03: branch `guide-sections`, step 1 of its plan (ROADMAP item 134)

- **Scope:** `git diff eb1d659 a5f16d8 -- . ':(exclude)PLAN.md'`.
- **How:** two Sonnet reviewers, one on the server and its unit tests, one on the self-test, its unit tests and the
  docs. No tests run, no probes: reading settled each suspicion. Settled as not worth a fix:
  - `_quoted` is a name of both `guide_reading.py` and `undo.py`, so `server._quoted` is the later one. Nothing uses it;
  - `test_a_guide_text_with_no_receipt_stops_the_run` checks that `receipt_in` raises, not the run: `read_guide` calls
    it first, and nothing catches it;
  - a failed check prints 150 characters, which may not reach the section a refusal left out;
  - the mark a code call leaves in an agent's Designer if the gate once let it through;
  - `install.py:102` names `get_guide()` only, after "follow the server's instructions", which say the rest.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** SRV-324, SRV-325, TST-1190 to TST-1193, all Low.
- **Unspecified** (no doc decides): with `receipt`, `get_guide` ignores `part`. A receipt handed back twice asks again
  to tell the user.
- **Checked and found fine:** no gated tool runs before its receipts came back, in any order of calls and with calls in
  parallel (the last section to be given sees none left); every sequence ends at a message naming the next call; an
  unreadable guide, or one with no section, opens nothing; the core's receipt doesn't open the code tools; each server
  process the self-test starts reads the guide through the helper, but for the one that only cancels; the whole part's
  text is served once over its sections; the docs agree with the code.

### 2026-12-03: branch `guide-sections`, step 2 of its plan

- **Scope:** `git diff c73d163 568b0b3 -- . ':(exclude)PLAN.md'`.
- **How:** one Sonnet reviewer, who also read and ran the script comparing the two versions of the guide block by block
  (59 of 62 blocks the same, 3 changed as the plan says, none missing or doubled). The lead ran it too. No tests run, no
  probes. Settled as not worth a fix:
  - pointers to a label alone ("GUIDE.md, Variables") beside the new form: each label is still in the guide, once;
  - "(the section Functions)" in Processors, where "Functions: Exposing a parameter" would be sharper;
  - Functions opens its measured bullets with a fragment: it is accurate, and the other sections differ only in words;
  - the size test reads the sections in the file's order, so a late one's last line lists fewer names: under 150
    characters of 15,000;
  - a new `##` section also needs its line in the test's `SCRIPTING_SECTIONS`: the failure shows it.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** TST-1194 (Low).
- **Checked and found fine:** each section makes sense alone, and no "above", "below" or "last bullet" reaches another
  section; every changed pointer names the section holding its fact; the tests that find a fact by its section fail if
  it leaves; the size test covers the introduction too.

### 2026-12-03: branch `guide-sections`, step 3 of its plan

- **Scope:** `git diff 1da2cec 2917991 -- . ':(exclude)PLAN.md'`.
- **How:** two Sonnet reviewers: one on the guide's text and the tool's description, each sentence against the check it
  names, one on the tests, the helper's docstring and TST-1194's resolution. No tests run, no probes: reading settled
  each suspicion. Settled as not worth a fix:
  - `covered()` raises where nothing was drawn: the check fails either way, with less detail;
  - pointers written with a path, as a link, after a lowercase lead-in or over two strings, which the finder doesn't
    read: each resolves today;
  - `getOutputNodes()` and the count of the blend node's enum are in neither text now: the live check holds both;
  - what `patternrotation`, `branchoffset` and `patternsuppl` mean: the step measures nothing new.
- **Not verified:** none.
- **Resolutions assessed:** TST-1194 holds, every pointer of the repository checked by hand. TST-1198 follows it.
- **Findings:** TST-1195 to TST-1198, all Low. Merged: two reviewers' reports of the same two sentences, in TST-1195.
- **Unspecified** (no doc decides): the `set_fx_map` description and the guide's section both give the four variables
  and the units of `patternsize` and `frameoffset`, each for readers who may have only one of them. The section is
  4,500 characters where the plan said about 3,000.
- **Longest chain still growing:** TST-1194, TST-1198, generation 2.
- **Checked and found fine:** the table of node types, the links, the root, the cycle's advice, the parameters' types and
  defaults, `blendingmode`'s ids, the four variables and the variables of one's own, each against its check; the new
  lines of `drawing` fail if Designer did otherwise; the moved facts are in one place or the other.

### 2026-12-03: branch `guide-sections`, step 4 of its plan

- **Scope:** `git diff 728981e faa77f0 -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`.
- **How:** one Sonnet reviewer, who looked for each sentence that left the guide in the code's docstrings and the tools'
  descriptions. No tests run, no probes. Settled as not worth a fix:
  - the cuts beyond the lines the plan lists (eleven short ones, such as how a snapshot of an unsaved package gets its
    UID): each is of the same kind, and each fact is held by the code. PLAN.md names them for the user;
  - ten cuts have no row in the moved facts' test: a sentence that is gone needs none;
  - that a sample inside an FX-Map with nothing connected isn't reported is held only by the code of
    `_unsampled_by_callers`.
- **Not verified:** none.
- **Resolutions assessed:** none in scope.
- **Findings:** TST-1199 to TST-1202, all Low.
- **Checked and found fine:** every other fact that left the guide is whole in a docstring, a comment or a description,
  each with its file and line in the report; what is left around each cut says what it said, but for TST-1200 and
  TST-1201; the other five rows of the test fail if their words return to the guide or leave the code.

### 2026-12-03: branch `guide-sections`, the entire branch against `main`

- **Scope:** `git diff $(git merge-base main HEAD) -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'` at 04aca8b.
- **How:** two Opus reviewers: one on the gate, the server, the unit tests, the self-test and the docs, one on the guide's
  content, the helpers' docstrings and the checks that measure them. No tests run, no probes: reading settled each
  suspicion, SRV-327's with step 5's transcripts. Settled as not worth a fix:
  - a mistyped receipt is told to read the part again, where one section would give it;
  - `get_guide('Functions')` is told the two parts, not the `section` call: the tool's schema gives it;
  - with sections read in parallel, the receipt may be in another result than the last, always in one at least;
  - a section given but never delivered, as the user interrupted the message, counts as given;
  - "the next compute crashes" can be read as the script's own: the advice before it prevents the cycle either way.
- **Not verified:** what `/clear` does to the server process. If it goes on, SRV-326's fix covers the new conversation's
  reading, and item 135 its gate.
- **Resolutions assessed:** all fifteen hold for what they list. SRV-325, TST-1196 and TST-1199 get a follow-up each.
- **Findings:** SRV-326, SRV-327, TST-1203, TST-1204, all Low.
- **Longest chain still growing:** four of generation 2. TST-1198's mark said generation 1, by the lead's mistake: it is
  corrected above.
- **Checked and found fine:** no way past the gate and no receipt without its text, but for agents sharing one server
  process (item 135); every line that left or changed in the scripting part since `main`; each sentence of FX-Maps
  against its part; each section read alone; every changed pointer; the state ready for item 135 with nothing built
  ahead; the docs agree with the code and with each other.

---

## High

## Medium-high

## Medium

## Low-medium

## Low

- [x] **SRV-324 · The guide's reader types its two parts as bare strings** · `mcp_server/server_tools/guide_reading.py:81-82` · confirmed · found 2026-12-03 by a reviewer (Sonnet)
  - **Defect.** `self.confirmed: set[str]` and `self.receipts` (keyed by `str`) hold only `'core'` and `'scripting'`,
    which `core()`, `section()`, `confirm()` and `require()` spell again. mypy checks none of those.
  - **Scenario.** A later change writes `'script'` in one of them: it type-checks, and the gate refuses raw code for
    good or lets it through, by where the slip is.
  - **Fix.** `Part = Literal['core', 'scripting']`, with `receipts: dict[Part, str]` and `confirmed: set[Part]`.
    `get_guide`'s own `part: str` stays, since a `Literal` there changes the schema and the refusal.
  - **Resolution: done**.
    - **Test:** `test_types.py`: a wrong part name in `receipts[...]`, in `part == ...` or given to `confirmed.add(...)`
      now fails mypy. mypy still accepts one in `'script' not in self.confirmed` (`require()`): such a slip fails 4 or
      5 tests of `test_guide.py`.
    - **Cause:** bare strings for a closed set of two names.
    - **Fix:** `Part = Literal['core', 'scripting']` in `guide_reading.py`, the two attributes typed with it, and the
      receipts made from `get_args(Part)`.
    - **Also covered:** `get_guide`'s `part: str` stays, as the entry says.

- [x] **SRV-325 · The answer to one receipt sends the agent to read a part it may have read** · `mcp_server/server_tools/guide_reading.py:139-145` · confirmed · found 2026-12-03 by a reviewer (Sonnet)
  - **Defect.** `confirm()` says "read the scripting part too, get_guide('scripting')" after the core's receipt, and
    "run once the core is confirmed too: get_guide()" after the scripting part's, whether or not the other part was
    already given.
  - **Scenario.** An agent reads the core and every section, then hands back the two receipts one after the other. The
    first answer tells it to read again what it has in its context: up to the whole scripting part.
  - **Fix.** Let both answers say to hand back the other part's receipt, if it was read. Plain wording is enough.
  - **Resolution: done**.
    - **Test:** the two tests of the receipts' order in `test_guide.py` failed on the old wording.
    - **Cause:** each answer took the other part as unread.
    - **Fix:** both say "hand back its receipt if you have read it, else read it", with the call. No new state.
    - **Also covered:** the gate's refusals already tell an unread part from an unconfirmed one.
  - Questioned by SRV-327 (2026-12-03).

- [x] **TST-1190 · No unit test reads the answer to the second receipt in the usual order** · `tests/unit/test_guide.py:278`, `:352` · confirmed · found 2026-12-03 by a reviewer (Sonnet)
  - **Defect.** `'Every tool now runs.'` is asserted only where the scripting part is confirmed first and the core
    second. In the usual order, `server.get_guide(receipt=_receipt(text))` at line 352 ignores the answer.
  - **Scenario.** A change of `confirm()` that answers "run once the core is confirmed too" with the core already
    confirmed passes every unit test.
  - **Fix.** Assert the answer at line 352.
  - **Resolution: done**.
    - **Test:** the assertion added where the scripting part's receipt comes second, seen failing with `confirm()`
      broken for that order.
    - **Cause:** the test ignored the answer.
    - **Fix:** it asserts `'Every tool now runs.'`.

- [x] **TST-1191 · The live gate check raises where a section gives no receipt, and ends the category with it** · `tests/test_all_tools/bridge/checks.py:378`, `:418` · confirmed · found 2026-12-03 by a reviewer (Sonnet)
  - **Defect.** `receipts.append(receipt_in(text(...)))` raises `ValueError` when the text holds no receipt. A check
    whose set-up call is refused returns instead, so that the ones after it still run (`common.refused`).
  - **Scenario.** The server stops ignoring a section name's capitals. The reads of `section.upper()` fail, the checks
    on them fail, and line 418 raises: the seven checks that follow in `run()` never run.
  - **Fix.** Record a failed check and return when the last section gives no receipt. The run's own `read_guide` still
    raises, on purpose.
  - **Resolution: done**.
    - **Test:** scratch runs of `check_the_guide_gates_the_tools` against a server copy that minds a section name's
      capitals: the old check raised. The new one records a failed check, and the check after it runs.
    - **Cause:** `receipt_in` raises, and nothing caught it.
    - **Fix:** the check catches it, records "the last section read ends with the receipt" as failed and returns.
    - **Also covered:** the read of the core still raises: the run's own `read_guide` would have stopped first.

- [x] **TST-1192 · The live gate check can't tell the refusals it names apart** · `tests/test_all_tools/bridge/checks.py:342-358`, `:379-381`, `:420` · confirmed · found 2026-12-03 by a reviewer (Sonnet)
  - **Defect.** Three checks look for the word `'receipt'`, which each of the gate's four refusals holds. And the
    docstring says "No refusal gives a receipt away", while `receipts` is empty for the first refusals and lacks the
    scripting part's until the last.
  - **Scenario.** "code refused until its receipt is handed back" passes on a refusal that still names every section as
    not read. A refusal that gave away the scripting part's receipt before line 418 would pass.
  - **Fix.** Look for the words of the refusal meant ("have not confirmed"), and check the refusals' texts for both
    receipts once both are known.
  - **Resolution: done**.
    - **Test:** four broken server copies, which the old check passed and the new one fails: sections still named once
      all were read, the core always "not read", the core always "not confirmed", and the scripting part's receipt
      given away early. `alone.run` of the check exits 0 on the real server.
    - **Cause:** `'receipt'` and `'get_guide()'` are in several refusals, and the receipts were compared as they came.
    - **Fix:** the check matches each refusal's own words, and compares every refusal's text with both receipts once
      both are known. The docstring says so.
    - **Also covered:** the checks made with nothing read had the same defect.

- [x] **TST-1193 · AGENTS.md's first lines don't say a receipt is handed back, and README.md says each part ends with one** · `AGENTS.md:4-6`, `README.md:48` · confirmed · found 2026-12-03 by a reviewer (Sonnet)
  - **Defect.** Step 1 promises that AGENTS.md's first lines "say how the parts are now read". They name the calls, not
    the receipt. README.md says "Each of the guide's two parts ends with a receipt", but the scripting part's comes with
    the last section read, not with the list `get_guide('scripting')` returns.
  - **Scenario.** An agent working here reads both parts as AGENTS.md says, and its first tool call is refused.
  - **Fix.** A few words in each, within AGENTS.md's budget (195 bytes left).
  - **Resolution: done**.
    - **Test:** `test_the_texts_say_which_part_of_the_guide_a_call_returns` failed on AGENTS.md first. The README
      assertion after it was never seen failing.
    - **Cause:** the two texts were written before the receipts' wording settled.
    - **Fix:** AGENTS.md's first lines say that the tools refuse until the receipt each part gives is handed back
      (14,875 bytes of 15,000), and README.md's How it works says when each receipt comes.
    - **Also covered:** README.md's Tools row had the same imprecision.

- [x] **TST-1194 · A section renamed leaves the pointers in code and docs stale, and no test fails** · `tests/unit/test_guide.py:317-325` · confirmed · found 2026-12-03 by a reviewer (Sonnet)
  - **Defect.** Step 2 wrote 28 pointers of the form "GUIDE.md, Functions: Types" in code, tests, DECISIONS.md and
    ROADMAP.md. `test_every_section_a_doc_names_is_one_the_guide_has` reads two other forms only: `section='...'` in
    the Markdown files, and "the section X" in the scripting part.
  - **Scenario.** `## Functions` becomes `## Function nodes`: the pointers name a section that is gone, and the tests
    pass. The user's words for the item: a section named anywhere is checked to exist, "so that a heading renamed fails
    a test" (ROADMAP.md, item 134).
  - **Fix.** The same test also reads "GUIDE.md, <Section>: " in every text of the repository. The older pointers that
    name a label only ("GUIDE.md, Variables") stay as they are.
  - **Resolution: done**.
    - **Test:** `test_every_pointer_names_a_section_its_file_has` reads GUIDE.md too. With `## Processors` renamed, the
      tests of the commit before passed and this one failed, naming the stale pointers. It also failed with Functions
      and with Images renamed.
    - **Cause:** the finder of pointers read AGENTS.md and DECISIONS.md only.
    - **Fix:** the same finder covers GUIDE.md, instead of a new regex, so pointers to a label alone are checked too.
      `labels` (`tests/unit/doc_pointers.py`) no longer pairs the `**` of `2 ** x`.
    - **Also covered:** two bullets of GUIDE.md got bold labels ("Library graphs in a script", "Exposing a parameter"),
      and one comment in `tests/test_all_tools/common.py` was reworded.
  - Questioned by TST-1198 (2026-12-03).

- [x] **TST-1195 · Six sentences of the FX-Maps section say more than their check measured, or name a check that doesn't** · `mcp_server/GUIDE.md:564-565`, `:579`, `:591-593`, `:596`, `:603-604`, `:398` · confirmed · found 2026-12-03 by two reviewers (Sonnet)
  - **Defect.** The step promises that each fact names the check that measures it. These don't hold to it:
    - "halved each way by each quadrant above, **not by an iterate**" (`drawing`): the part prints the covered pixels
      through quadrants only. `$depth` and `$pos` suggest it, and no line prints a sized square under an iterate;
    - "`n.deletePropertyConnections(prop)` empties an input of `n`" (`links`): that part gives it an output only. The
      other case is `check_set_fx_map_changes_an_fx_map_in_place`'s, as the helper's docstring says;
    - "and **no call tells which**" (`shared`): the part measures no call that could tell. The tool's description says
      "no tool tells";
    - "On its `blendingmode` ..., **they** give every copy and node one value" (`returns`): what was measured is what the
      function returned. The old docstring said that a function Designer ignored would read the same;
    - "`SDValueString` on `get_*` and `set`" (Functions): the `functions` checks never use a `set`. The `set_and_get` part
      of the `fx_maps` checks does;
    - "**move a node**" as what `set_fx_map` can't do: it lays out each new node, and can't move one that exists.
  - **Scenario.** An agent in another project has only this text. Where it claims too much, its code relies on what
    nobody measured.
  - **Fix.** Measure the first with one more line in the `drawing` part (a square of a given `patternsize` under an
    iterate). Narrow the others to what was measured, or name the check that does.
  - **Resolution: done**.
    - **Test:** two new lines in the `drawing` part (`check_what_an_fx_map_draws`), failing first as the script printed
      none: a square under an iterate, at the root and at depth 1, covers the pixels it covers without the iterate
      (x 40-55, y 0-31; x 28-35, y 24-39). So "not by an iterate" holds.
    - **Cause:** sentences written from inference, or under the wrong part.
    - **Fix:** the other five are narrowed to what was measured, or name the check that measures them.
    - **Also covered:** "No sd call tells" in the helper's docstring had the same defect, now "No sd call was found that
      tells".

- [x] **TST-1196 · An agent with only the FX-Maps section would get four likely things wrong or have to guess them** · `mcp_server/GUIDE.md:591-604`, `:598-599`, `:380-381` · confirmed · found 2026-12-03 by a reviewer (Sonnet)
  - **Defect.**
    - `patternsize` is in fractions of the frame, "the image, halved ...", and `frameoffset` "by fractions of the image":
      the second "image" can be read as the frame. It is the whole image at every depth, as measured. The same words are
      in `set_fx_map`'s description;
    - "A `frameoffset` of (($number + 0.5) / 4 - 0.5, 0) put 4 copies side by side": so it did for a square of
      `patternsize` (0.25, 1). With a new square's (1, 1), the copies overlap;
    - "It reads the graph's inputs", in a section whose "The graph" is the FX-Map's own, which has none. They are those
      of the graph holding the node;
    - the facts of the old docstring a script needs and the section left out: `$number` reads 0 below no iterate,
      `$pos` is in 0 to 1 of the image, y from the top, and (0.5, 0.5) in every copy whatever its `frameoffset`, and a
      variable never set reads 0.

    And in Functions, Variables, "that graph" now follows "(the section FX-Maps)", so it no longer says which graph.
  - **Scenario.** A script places copies two levels deep with an offset computed from the frame: each lands at a
    multiple of where it should.
  - **Fix.** Plain words in each place, the section staying under 5,000 characters.
  - **Resolution: done**.
    - **Test:** none new: wording, each fact held by a check already (`variables`, `set_and_get`, `drawing`).
    - **Cause:** the text was cut to fit 4,500 characters.
    - **Fix:** "the whole image at any depth" in the guide and in `set_fx_map`'s description, the `patternsize` the
      formula was measured with, "the inputs of the compositing graph that holds `fx`", and the three facts moved from
      the docstring. The section is 4,987 characters.
    - **Also covered:** "that graph" in Functions, Variables, names its graph again.
  - Questioned by TST-1203 (2026-12-03).

- [x] **TST-1197 · ROADMAP.md's item 115 says the facts are in the helper's docstring** · `ROADMAP.md:157` · confirmed · found 2026-12-03 by a reviewer (Sonnet)
  - **Defect.** "The facts are in the docstring of `mcp_server/designer_helpers/fx_maps.py`": those an agent's code needs
    are now in GUIDE.md, FX-Maps.
  - **Scenario.** Someone looking for them opens the docstring first and finds pointers.
  - **Fix.** Name both places, in a clause.
  - **Resolution: done**.
    - **Test:** none: a pointer in a checked item.
    - **Cause:** the facts moved after the item was written.
    - **Fix:** ROADMAP.md's item 115 names both places.
    - **Also covered:** no other doc names the docstring as the facts' home.

- [x] **TST-1198 · The label reader's change has no test of its own · follows TST-1194, generation 2** · `tests/unit/doc_pointers.py` (`labels`) · confirmed · found 2026-12-03 by a reviewer (Sonnet)
  - **Defect.** `labels` now leaves inline code out before it pairs the `**` of bold labels. Only one line of GUIDE.md
    guards it, the one with `2 ** x`.
  - **Scenario.** That line is reworded, and a later change of `labels` brings the wrong pairing back with every test
    passing, until a line with `**` in code returns.
  - **Fix.** One case in the finder's tests.
  - **Resolution: done**.
    - **Test:** `test_a_bold_label_is_never_paired_from_the_stars_of_inline_code` fails with `labels` as it was before
      TST-1194, reading `' an `add` -'` as a label.
    - **Cause:** one line of GUIDE.md was the only guard.
    - **Fix:** that test.

- [x] **TST-1199 · Three 3D-view facts that raw code can trip on left the guide** · `mcp_server/GUIDE.md:665-672` · confirmed · found 2026-12-03 by a reviewer (Sonnet)
  - **Defect.** Step 4 keeps "what an agent's own code must do or avoid". The bullet no longer says that the state file
    the Scene menu saves is the user's default, to be put back, nor that the AOV isn't in that file but in the menu of
    the toolbar's "3D render AOVs" button, which lists none under OpenGL, before the view's first frame or for a while
    after a renderer switch, nor that a mesh file's URL written in the state file loads with no file dialog.
  - **Scenario.** An agent in another project sets the 3D view up in its own code. It follows "its own state file, which
    the Scene menu saves and loads", and Scene > Save Current State As Default overwrites the user's default 3D view with
    no copy kept. Or it loads the mesh through the menu, whose file dialog blocks the bridge.
  - **Fix.** Two or three short sentences back, the user's file first. The rest of the cut stays out.
  - **Resolution: done**.
    - **Test:** three rows of the new `test_what_an_agents_own_code_needs_stays_in_the_guide`, failing first as the guide
      lacked the words.
    - **Cause:** the cut took out what Designer does along with how the shot works.
    - **Fix:** the 3D view's bullet says that Save Current State As Default overwrites the user's default state and the
      textures' folder beside it, so that code copies both first and puts them back. It says that a mesh file's URL
      written in the state file loads with no file dialog, and where the AOV's menu is and when it lists none. Each was
      checked in the docstrings of `scene3d.py` and `state3d.py`, which keep them.
    - **Also covered:** step 4's other cuts, from what the developer had read: no other Designer fact lost, no sentence
      left leaning on a cut one.
  - Questioned by TST-1204 (2026-12-03).

- [x] **TST-1200 · Pixel buffers no longer says which other layouts exist** · `mcp_server/GUIDE.md:275-277` · confirmed · found 2026-12-03 by a reviewer (Sonnet)
  - **Defect.** "Outputs seen so far are `RGBA*` or `LUM*` ..., of the layouts of `SBSPixelFormat`" replaced "the other
    `SBSPixelFormat` layouts (`RGB*`, `BGR8`, `BGRA8`, `LUMALPHA*`) are decoded too, untested against Designer". The
    decoding is the tool's; that the layouts exist is Designer's.
  - **Scenario.** Code that decodes a texture's buffer handles the two layouts named, and a `BGRA8` one swaps its colours
    in silence.
  - **Fix.** Name the other layouts, as none seen so far.
  - **Resolution: done**.
    - **Test:** a row of the same test, failing first.
    - **Cause:** as TST-1199's.
    - **Fix:** "`SBSPixelFormat` has other layouts, none seen so far: `RGB*`, `BGR8`, `BGRA8` and `LUMALPHA*`", the names
      checked in Designer's own `sd` package.

- [x] **TST-1201 · "A `$randomseed` is the exception" no longer says to what** · `mcp_server/GUIDE.md:160-163` · confirmed · found 2026-12-03 by a reviewer (Sonnet)
  - **Defect.** The sentence before it names `apply_edits`' `set` op and `sweep_param`, which set Absolute. The cut one
    said that the `set` op leaves a seed's inheritance as it is. `sweep_param` does make the graph's seed Absolute while
    it runs.
  - **Scenario.** An agent reads that no tool sets a seed Absolute, or that code shouldn't either.
  - **Fix.** Say whose exception it is, in a few words.
  - **Resolution: done**.
    - **Test:** a row of the same test, failing first.
    - **Cause:** the cut sentence named what the next one leaned on.
    - **Fix:** "A `$randomseed` (graph or node) is the `set` op's exception, its inheritance left as it is: ...".

- [x] **TST-1202 · A row of the moved facts' test holds an error's words, not the fact** · `tests/unit/test_guide.py:1556` · confirmed · found 2026-12-03 by a reviewer (Sonnet)
  - **Defect.** `('3D render AOVs', 'designer_helpers/scene3d.py')`: those words are in that file's error for a toolbar
    with no such button only. The docstring's paragraph on the AOV menu doesn't hold them.
  - **Scenario.** The paragraph goes, and the fact with it: the row passes.
  - **Fix.** Words the paragraph holds. If TST-1199's fix brings the button's name back to the guide, the row changes or
    goes.
  - **Resolution: done**.
    - **Test:** `test_what_only_a_maintainer_needs_lives_with_the_code`, its other rows unchanged.
    - **Cause:** the row took its words from an error, not from the docstring.
    - **Fix:** the row is gone, as TST-1199 puts the words back in the guide, and so is the "no file dialog" row.

- [x] **SRV-326 · A section read again says "No section is left" to an agent that has had only that one** · `mcp_server/server_tools/guide_reading.py:121-124` · confirmed · found 2026-12-03 by a reviewer (Opus)
  - **Defect.** Once the server process has given all the sections, each later read of one ends with "No section is left.
    Raw code runs once you confirm that you have read them all: get_guide(receipt=...)". That is the process's view, told
    as if it were the agent's.
  - **Scenario.** A subagent of the session, or the agent itself after a compaction, starts to read the part again, one
    section per message. The first one tells it that none is left and gives it the receipt: it stops with one section of
    ten in its context. And an agent looking one section up again, with the part confirmed, is told to confirm it again.
  - **Fix.** Words only, no new state, the receipt last: that every section has been given in this session, and that the
    receipt is for once it has read them all.
  - **Resolution: done**.
    - **Test:** `test_a_section_read_again_says_what_the_session_was_given_not_what_its_reader_has`, failing first on the
      old words: the first section read again after all were given, before and after the receipt goes back.
    - **Cause:** the session's view was told as the agent's.
    - **Fix:** "Every section has been given in this session. Raw code runs once you have read them all and handed back
      this receipt: get_guide(receipt='...')". No new state.
    - **Also covered:** "Not read yet: ..." is the session's view too, and stays: the ending of the last section corrects
      it.

- [x] **SRV-327 · The answer to the core's receipt no longer says that only writing code needs the scripting part · follows SRV-325, generation 2** · `mcp_server/server_tools/guide_reading.py:141-145` · confirmed · found 2026-12-03 by a reviewer (Opus)
  - **Defect.** SRV-325's fix dropped "before writing code for them". The answer now orders, whatever the task: "hand back
    its receipt if you have read it, else read it: get_guide('scripting')".
  - **Scenario.** An agent that needs `apply_edits` only takes it at its word, and spends eleven calls and about 23,000
    tokens. None of step 5's four core-only runs did, with these words, so it is rare at most.
  - **Fix.** The condition back, in a few words.
  - **Resolution: done**.
    - **Test:** the assertion in `test_the_cores_receipt_opens_every_tool_but_the_two_that_run_raw_code`, failing first.
    - **Cause:** SRV-325's fix dropped the condition.
    - **Fix:** "which need the scripting part too: before writing code for them, hand back its receipt if you have read it,
      else read it: get_guide('scripting')".
    - **Also covered:** the answer to the scripting part's receipt needs no condition, as the core is always needed.

- [x] **TST-1203 · FX-Maps lets code expect a variable of its own in a `patterntype` function, where it reads 0 · follows TST-1196, generation 2** · `mcp_server/GUIDE.md:588-595` · confirmed · found 2026-12-03 by a reviewer (Opus)
  - **Defect.** "Functions of the nodes below read the name with a `get_float1`", and "on a quadrant's `patterntype`, all
    four read 0", the four being Designer's variables. `check_a_function_on_patterntype` measures that a variable the
    iterate above sets to 1 reads 0 there too. Only the helper's docstring says it, and the reads measured were on an
    `opacity`.
  - **Scenario.** The section sends an agent to raw code for this very case, a value passed to the nodes below. Its code
    sets one in `numberadded` and picks each quadrant's pattern from it: every copy draws the pattern of 0, and nothing
    raises.
  - **Fix.** A clause in the `patterntype` line, and what the reads were measured on.
  - **Resolution: done**.
    - **Test:** two FX-Maps rows in `test_what_an_agents_own_code_needs_stays_in_the_guide`, failing first.
    - **Cause:** only the helper's docstring had the fact.
    - **Fix:** "on a quadrant's `patterntype`, all four read 0, and so does a variable the iterate above sets", and
      "Measured with the read on a quadrant's `opacity`", each checked against its check and the script.

- [x] **TST-1204 · The 3D view's bullet tells code to put the user's state file back, which undoes its own load · follows TST-1199, generation 2** · `mcp_server/GUIDE.md:668-671` · confirmed · found 2026-12-03 by a reviewer (Opus)
  - **Defect.** "code that saves copies both first, then puts them back (their paths: `designer_helpers/state3d.py`)".
    Reset Scene reads the file once the script has returned
    (`check_reset_scene_reads_the_state_file_once_it_has_returned`), so a file put back by the same script is the one
    Designer loads. And an agent in another project may not reach the paths.
  - **Scenario.** A script copies the state, saves, edits the file, triggers Reset Scene and puts the copies back. Designer
    loads the old default, and the user's view of that moment is gone: its only copy was the Save just overwritten.
  - **Fix.** The simplest that is true: a script doesn't save or load that state, as a Save overwrites the user's default
    and a load replaces the view they have. `screenshot_designer('3d', ...)` does both and puts them back. The sentences
    that only served such a script go.
  - **Resolution: done**.
    - **Test:** TST-1199's row of the same test, changed with the advice and failing first.
    - **Cause:** TST-1199's fix ignored that Reset Scene reads the file after the script returns.
    - **Fix:** "Do neither in a script: a Save overwrites the user's default 3D state, and a load replaces the view they
      have. The shot does both, then puts both back." The AOV menu's sentence stays. The mesh's URL went with the script it
      served, and `state3d.py`'s docstring holds it.
