---
paths:
  - "**/*.md"
  - "**/*.py"
  - "**/*.ini"
  - "**/*.toml"
---

# The docs tests

The docs tests, the tests that validate the docs, are the tests of a change of Markdown files, the skills and agents
included, alone or with code (AGENTS.md, Running the tests, points here). They run too on a change of a comment or a
docstring in a `.py`, `.ini` or `.toml` file, which they also check (`docs_text.DOC_SUFFIXES`; the user, 2026-11-20).
With code, they run beside the code's tests. Docs changed alone, in a commit or a whole branch, run only these, the
final check included. Docs changed alone means a change of Markdown files only (the user, 2026-11-20). A change of a
comment or a docstring, even with nothing else changed, is a change of code, so the final check runs both full suites
for it. Lint and types run with the docs tests as always, `tests/unit/test_lint.py tests/unit/test_types.py` added to
this command:
`mcp_server/venv/bin/python -m pytest tests/unit/test_agents.py tests/unit/test_constants.py tests/unit/test_guide.py tests/unit/test_large_reads.py tests/unit/test_review_lookup.py tests/unit/test_server.py`
(`test_review_lookup.py` fails if a test that reads a doc is missing from this command).

**When Markdown files alone changed, the lead runs the final check itself**, not through a `runner` (the user,
2026-12-07). It runs the command above, lint and types added, with `-q --tb=no`, and pipes its output to
`grep -E '^(FAILED|ERROR) | in [0-9.]+s'`, which keeps each failing test's name and the totals (`| tail -2` would keep
only the last failure's name). The full suites stay the runner's. The gain: a runner for a docs-test run of 31 s cost
about 63,000 tokens and the wait for an agent, against a few hundred tokens of output for the lead (2026-12-07).
