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

**Last used:** PLG-45, SRV-289, HLP-361, INS-51, TST-1125, AGT-138.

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
| Low | 0 | 4 |
| **Total** | **0** | **4** |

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
| 2026-11-30, Steps 1 and 2 (unknown arguments, the guide's bound) | Opus (developer) | 1 | 0 | 0 | 278,595 | 17 min |
| 2026-11-30, the first round: Steps 1 and 2 | Sonnet | 2 | 3 [3 Low] | 3 [3 Low] | 320,462 | 8 min |
| 2026-11-30, the first round's fixes (TST-1122 to TST-1124) | Opus (developer) | 1 | 0 | 0 | 51,724 | 6 min |
| 2026-11-30, the second round: the whole branch | Opus | 2 | 1 [1 Low] | 1 [1 Low] | 331,302 | 10 min |
| 2026-11-30, the second round: the whole branch | settling | 1 | 0 | 0 | 70,949 | 0 min |
| 2026-11-30, the second round's fixes (TST-1125) | Opus (developer) | 1 | 0 | 0 | 9,331 | 1 min |
| **Total** | | **8** | **4 [4 Low]** | **4 [4 Low]** | **1,062,363** | **42 min** |

## Review log

### 2026-11-30: the first round, Steps 1 and 2 (unknown arguments, the guide's bound)

- **Scope:** `git diff 77d441e b6dbc88 -- . ':(exclude)PLAN.md'`.
- **How:** two reviewers (Sonnet). One read the implementation and the live check (`core.py`, `bridge/checks.py`), the
  other the unit tests and the docs (`test_server.py`, `test_guide.py`, ROADMAP.md). The claim was Steps 1 and 2 as
  the user approved them. No tests run, no probe. Settled as wrong or not worth a fix:
  - ROADMAP item 12's premise "can't be checked from the repo": it comes from Claude Code's docs
    (https://code.claude.com/docs/en/mcp.md, "MCP output limits and warnings"), which two analysts read on 2026-11-30.
    A successful result over 50,000 characters, or 25,000 tokens, is saved to a file, not cut.
  - `designer://agents-guide` serves the whole GUIDE.md, 56,059 bytes, over 50,000: not worth a fix. The server's
    instructions send agents to `get_guide`, not to the resource.
  - The close match can name a parameter the call also gave (`graphs` suggesting `graph`): cosmetic.
  - ROADMAP item 132's row lacks a full stop before "Done": style, folded into TST-1122's fix of that row.
- **Not verified:** none.
- **Resolutions assessed:** none in scope: the file had no findings.
- **Findings:** TST-1122 to TST-1124, 3 Low. TST-1122 merges both reviewers' reports.
- **Checked and found fine:**
  - The override takes effect on the stdio path: `_handle_call_tool` calls `self.call_tool`, and no other code of the
    SDK's server calls `call_tool`. The refusal comes before `Tool.run`'s validation, the guide gate, the
    finite-number check and the tool's body.
  - It refuses only what the SDK would drop. The arguments' model leaves `extra` at "ignore". No tool has an alias,
    `**kwargs` or a `Context` parameter. `server.parameters` is filled where `server.tool(` is called, by
    `fn.__name__`, the name the SDK registers.
  - An unknown tool keeps the SDK's "Unknown tool" error. The override's types match the SDK's `call_tool`, and the
    diff adds no `Any`, `type: ignore` or `noqa`.
  - Each new unit test fails without the change, by reading. The parametrized one covers every tool in `HINTS`.
    Nothing reaches Designer, and `monkeypatch` restores the session's state.
  - The live check would fail without the change, leaves no state, and builds its expected text from the published
    schema.
  - Step 2: the bound includes the guide's trailer. No other doc still says 60,000 or 25,000 tokens. The `mcp-builder`
    skill's copy caps no result.

### 2026-11-30: the second round, the whole branch

- **Scope:** `git diff main...548affc -- . ':(exclude)PLAN.md' ':(exclude)REVIEW.md'`.
- **How:** two reviewers (Opus), split as in the first round: the implementation and the live check, and the unit
  tests and the docs. The claim was Steps 1 and 2 as the user approved them. No tests run. One probe, by a runner:
  `get_guide('scripting')` called once in Claude Code. It came back inline, as one `{"result": ...}` JSON copy of
  about 47,900 characters, with no text block beside it. Settled as wrong or not worth a fix:
  - "Claude Code may count the text block and the structured content together, about 95,000, so the scripting part
    may already come back as a file": wrong, by the probe. Together they would have gone to a file. The developer
    adds the probe's result to the bound's comment, a fact learned (`.claude/rules/docs.md`).
  - "The bound's comment omits a per-tool `_meta` key that raises Claude Code's threshold": not a finding. The
    approved Step 2 names the two ways, trimming the guide or moving detail out of it.
  - Two `cast(str, ...)` on `ast.Constant.value` in `_selftest_calls()`: not worth a fix. They are on main already,
    and a key that isn't a string still shows in the reverse test's message.
  - With `ctx.c` read, `__main__.py`'s `ctx.c('quit_designer', {'wait_s': 30})`, a runner's call, now counts for the
    forward test (`SELFTEST_RUNNERS` lists only `alone.py`): not worth a fix. `lifecycle/checks.py` passes
    `quit_designer`'s `wait_s` itself, and `__main__.py`'s `launch_designer` call counted before the branch.
  - `bridge/checks.py`'s module docstring names neither the guide-gate check nor the new one: too minor, as on main.
- **Not verified:** none.
- **Resolutions assessed:** TST-1122 holds, but for one sentence (TST-1125). TST-1123 and TST-1124 hold.
- **Findings:** TST-1125, 1 Low. The longest chain still growing: TST-1122 → TST-1125, generation 2.
- **Checked and found fine:**
  - No client or argument form the protocol allows is refused where the SDK would have run the call:
    `_handle_call_tool` passes `params.arguments or {}`, the `Mcp-Param` header path is HTTP only, and the SDK keeps
    only a key that is a field's name or an alias, which here is the signature's own name.
  - No tool has a `Resolve` parameter or another decorator under `@_tool`. `MCPServer` has no `parameters` attribute
    the subclass shadows. The SDK logs only the refusal's message, with no argument values.
  - The self-test calls the reverse test can't see pass only parameters: the `s.call_tool` calls, the tables run
    through `c(tool, ...)` in `safeguards` and `inputs`, the `call_text` and `prepared_call` literals. So do the unit
    tests that call `server.server.call_tool`.
  - The four refusal tests compare the whole message, so another kind of refusal can't satisfy them. The forward test
    isn't weaker. GUIDE.md has no character outside the BMP, so Python's count matches `JSON.stringify`'s.

---

## High

## Medium-high

## Medium

## Low-medium

## Low

- [x] **TST-1122 · The reverse test reads fewer self-test calls than its comment, the live check and ROADMAP item 132 say** · `tests/unit/test_server.py:199-244`, `tests/test_all_tools/bridge/checks.py:376-379`, `ROADMAP.md:129` · confirmed · found 2026-11-30 by two reviewers (Sonnet)
  - **Defect.** `_selftest_calls()` reads only calls whose function is the bare name `c`
    (`getattr(node.func, 'id', None) == 'c'`), and only the keys written in a dict literal. A `**spread` counts as
    `'graph'`. It misses `ctx.c(...)` calls (57, 37 of them with a literal dict), arguments passed as a name or a call
    (`THREE_D`, `slow_colour(...)`: about 107), a tool named by a variable, and `s.call_tool(...)`. Yet:
    - `test_every_argument_passed_live_is_a_parameter`'s comment says "a self-test call passing one would fail";
    - the live check's docstring says "the unit tests check that every key a c() call passes is a parameter";
    - ROADMAP item 132's row says "every key the self-test's `c()` calls pass being a parameter".
  - **Scenario.** A parameter is renamed, and a `ctx.c('tool', {'old': ...})` call, or a `THREE_D`-style dict, still
    passes the old name. The unit test stays green, and only the live run's refusal shows it. Nothing breaks today:
    the developer's scan of 1,088 calls, and the reviewers' reading of the dicts' builders, found no undeclared key.
  - **Fix.** Read `ctx.c(...)` calls too (the function's `attr` is `'c'`), if it stays a line or two. Narrow the three
    claims to what the test reads, and say that the live run finds the rest. Resolving names to their dicts isn't
    worth its code (AGENTS.md, Keep it simple). ROADMAP item 132's row also needs its full stop before "Done".
  - **Resolution: done**.
    - **Test:** `test_every_argument_passed_live_is_a_parameter`, with `'defintion': 'x'` added for a moment to the
      `ctx.c('describe_node', {...})` call at `tests/test_all_tools/discovery/checks.py:66`. It passed before the fix
      and failed after it: "arguments tests/test_all_tools/ passes that no parameter takes:
      ['describe_node(defintion)']". The file was restored.
    - **Cause:** `_selftest_calls()` matched only a function named by the bare name `c`. A `ctx.c(...)` call's function
      is an attribute, so its keys were never read. Three texts claimed more than the test read.
    - **Fix:** `_selftest_calls()` reads calls whose function is `c` or `ctx.c` (`ast.unparse(node.func)`), and counts
      `ctx.G` as `'graph'`, like `G`. The reverse test's comment, the live check's docstring and ROADMAP item 132's row
      now say it reads the keys a `c()` or `ctx.c()` call writes in its dict, and that the live run's refusal shows
      the rest. The row has its full stop.
    - **Also covered:** reading `ctx.c` found no undeclared key. The forward test still passes.
      `test_designer_self_test_covers_every_tool` matches `ctx.c('` already. No other `<x>.c('` call is in
      `tests/test_all_tools`.
  - Questioned by TST-1125 (2026-11-30).

- [x] **TST-1123 · The guide's bound builds the JSON by hand, and its comment states as a fact what one agent saw** · `tests/unit/test_guide.py:210-216` · confirmed · found 2026-11-30 by a reviewer (Sonnet)
  - **Defect.** `json.dumps({'result': server.get_guide('scripting')}, ensure_ascii=False)` builds the wrapper the
    SDK sends instead of measuring it. The SDK sends a text block and `structured_content`. The comment says "The
    result reaches the agent as the SDK's structured content" with no date or source: it is what the developer saw
    once, on 2026-11-30.
  - **Scenario.** If the SDK changes the structured content of a `str` result, the bound measures something no agent
    receives. A reader can't tell that the comment's claim is one observation, nor where it came from.
  - **Fix.** Measure what the SDK sends: the JSON of `server.server.call_tool('get_guide', {'part': 'scripting'})`'s
    structured content. Say in the comment that an agent received that form, on 2026-11-30, and whether inline or as
    a file.
  - **Resolution: done**.
    - **Test:** `test_guide_fits_in_one_tool_result`, now measured through the SDK. With 40 lines added to GUIDE.md it
      failed, "assert 50301 < 50000"; restored, it passes. Today the SDK's structured content and the old hand-built
      form are equal, 47,859 characters; the text block is 47,318. A change of the SDK's wrapper can't be staged here.
    - **Cause:** the test built `{'result': ...}` by hand, and its comment gave one agent's observation as a general
      fact, with no date.
    - **Fix:** the test measures the JSON of `server.server.call_tool('get_guide', {'part': 'scripting'})`'s
      structured content, and asserts there is one. Its comment says what was seen: on 2026-11-30, `get_guide()`'s
      result, the core of about 9,000 characters, reached an agent in Claude Code inline, in that form. Nothing near
      50,000 characters was observed.
    - **Also covered:** no other unit test builds `{'result': ...}` by hand.

- [x] **TST-1124 · The refusal test's docstring says the unread guide keeps any tool from running** · `tests/unit/test_server.py:908-910` · confirmed · found 2026-11-30 by a reviewer (Sonnet)
  - **Defect.** "It comes before the guide gate, here unread, which keeps any tool from running if the refusal
    failed." `get_guide` and `cancel_designer_job` are `gated=False` (`guide.py:12`, `scripting.py:22`), so the gate
    doesn't stop them. The test fakes `_control` for `cancel_designer_job`, as its comment says.
  - **Scenario.** A reader trusts the gate to stop every tool in this test, and a new ungated tool's body runs with an
    effect the fakes don't cover.
  - **Fix.** Say "any gated tool", and how the two ungated ones are kept harmless.
  - **Resolution: done**.
    - **Test:** none new: the claim is a docstring's. `guide.py:12` and `scripting.py:22` are the only `gated=False`
      tools, and `get_guide` sets only the two flags the test puts back.
    - **Cause:** the docstring said the unread guide keeps any tool from running, and two tools aren't gated.
    - **Fix:** the docstring says "any gated tool". It adds that `get_guide` only returns the guide and sets the
      session's flags, which `monkeypatch` puts back, and that `cancel_designer_job`'s request goes to the fake
      `_control`.
    - **Also covered:** no other text claims the gate stops every tool.

- [x] **TST-1125 · The narrowed sentences still cover a `c()` call that names its tool with a variable · follows TST-1122, generation 2** · `tests/test_all_tools/bridge/checks.py:381`, `tests/unit/test_server.py:235-236`, `ROADMAP.md:129` · confirmed · found 2026-11-30 by a reviewer (Opus)
  - **Defect.** The three texts TST-1122 narrowed say the unit test reads "the keys a c() or ctx.c() call writes in
    its dict". `_selftest_calls()` reads a call only when its tool is a string (`isinstance(node.args[0],
    ast.Constant)`), so a `c(tool, {...})` call is skipped. TST-1122's Defect named that gap, and its fix's sentences
    left it out.
  - **Scenario.** `safeguards/checks.py:252`'s `c(tool, {**args, 'graph': TEST_GRAPH})` is never read. Someone who
    writes `c(tool, {'bad_key': ...})` in a loop trusts the unit test, and only the live run's refusal shows the key.
    No such key exists today.
  - **Fix.** Narrow the three sentences to a call that names its tool as a string. No new check: a second
    generation's fix only narrows the claim.
  - **Resolution: done**.
    - **Test:** none new: a second generation's fix only narrows the claim. The test's reach is unchanged.
    - **Cause:** TST-1122's sentences left out that the test reads a call only when it names its tool as a string.
    - **Fix:** the reverse test's comment, the live check's docstring and ROADMAP item 132's row now say the test
      reads the keys written in the dict of a `c()` or `ctx.c()` call that names its tool as a string. The comment
      adds that an argument in a call naming its tool by a variable shows only in the live run's refusal.
      `_selftest_calls()`'s docstring said so already.
    - **Also covered:** no other text describes the test's reach. In the same round, `test_guide_fits_in_one_tool_result`'s
      comment records the second round's probe: `get_guide('scripting')` came back inline, as one JSON copy of about
      47,900 characters, so Claude Code counts the copy it delivers.
