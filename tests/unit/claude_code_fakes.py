"""What plays Claude Code in the unit tests of the suite that runs it (test_claude_code.py): transcripts as version 2.1.336
writes them, and a script in place of `claude`."""

import json
from collections.abc import Sequence
from pathlib import Path
from textwrap import dedent

from conftest import codes_in, receipt_in, server
from project_constants import Json

# Plays `claude`: it answers each message, then ends as its input does. It writes down what it was given, and makes a
# transcript for each session, as Claude Code does
FAKE_CLAUDE = dedent("""\
    import json, os, re, sys
    from pathlib import Path

    server = json.loads(Path(sys.argv[sys.argv.index('--mcp-config') + 1]).read_text())['mcpServers']['designer']
    home = Path(server['env']['HOME'])
    Path(os.environ['FAKE_LOG']).write_text(json.dumps({
        'names': [name for name in os.environ if name.startswith('CLAUDE')],
        'tokens': [path.name for path in home.iterdir()],
        'argv': sys.argv[1:],
    }))
    folder = Path(os.environ['FAKE_PROJECTS'], re.sub('[^A-Za-z0-9]', '-', os.getcwd()))
    folder.mkdir(parents=True)

    session, cost = 'first', 0.0
    for line in sys.stdin:
        text = json.loads(line)['message']['content']
        if text == '/clear':
            session, cost = 'second', 0.0
        (folder / (session + '.jsonl')).touch()
        cost += 0.25
        event = {'type': 'result', 'result': 'answered ' + text, 'total_cost_usd': cost}
        print(json.dumps({'session_id': session, **event}), flush=True)
""")


class Transcript:
    """One agent's transcript, written entry by entry. Each call gets a message of its own, unless it names one."""

    def __init__(self, path: Path, depth: int = 0) -> None:
        self.path, self.entries = path, 0
        path.parent.mkdir(parents=True, exist_ok=True)
        if depth:
            path.with_suffix('.meta.json').write_text(json.dumps({'spawnDepth': depth}))
        self.codes: list[str] = []

    def entry(self, kind: str, **more: object) -> str:
        """Adds an entry, and returns its ID."""
        self.entries += 1
        uuid = '%s-%d' % (self.path.stem, self.entries)
        stamp = '2026-12-04T10:00:%02d.000Z' % self.entries
        with self.path.open('a', encoding='utf-8') as f:
            f.write(json.dumps({'type': kind, 'uuid': uuid, 'timestamp': stamp, **more}, ensure_ascii=False) + '\n')
        return uuid

    def cleared(self) -> 'Transcript':
        """The transcript that a /clear starts after this one, in the same folder."""
        after = Transcript(self.path.with_name('next.jsonl'))
        after.entries = self.entries  # later
        return after

    def call(
        self, tool: str, result: str, arguments: dict[str, Json], *, error: bool = False, message: str | None = None
    ) -> str:
        """Adds a call and its result. Returns the ID of the result's entry."""
        use = 'use-%s-%d' % (self.path.stem, self.entries)
        block = {'type': 'tool_use', 'id': use, 'name': 'mcp__designer__' + tool, 'input': arguments}
        self.entry('assistant', message={'id': message or use, 'content': [block]})
        content: object = result if error else json.dumps({'result': result}, separators=(',', ':'))
        answer = {'type': 'tool_result', 'tool_use_id': use, 'is_error': error, 'content': content}
        return self.entry('user', message={'content': [answer]})

    def core(self, last_code: str | None = None, message: str | None = None) -> str:
        """Adds a reading of the guide's core, whose codes the next calls take."""
        text = server.get_guide()
        self.codes = codes_in(text)
        return self.call('get_guide', text, {'last_code': last_code} if last_code else {}, message=message)

    def works(self, code: str | None = None, message: str | None = None, lines: int = 2) -> str:
        """Adds a reading of the log that the server let through, with the next code or with `code`. Returns that code."""
        code = code or self.codes.pop(0)
        self.call('read_designer_log', 'a line', {'guide_code': code, 'lines': lines}, message=message)
        return code

    def sections(self, names: Sequence[str] | None = None) -> None:
        """Adds a reading of each section of the scripting part, and its receipt handed back."""
        given = iter(codes_in(server.get_guide()))  # the server's own calls need codes too
        for name in names or [*server._scripting_part()[1]]:
            text = server.get_guide('scripting', section=name, guide_code=next(given))
            self.call('get_guide', text, {'part': 'scripting', 'section': name, 'guide_code': self.codes.pop(0)})
        if not names:
            self.call('get_guide', 'Confirmed', {'receipt': receipt_in(text), 'guide_code': self.codes.pop(0)})

    def raw_code(self, word: str = 'one') -> str:
        """Adds a run of raw code that prints `word`, and returns its code."""
        code = self.codes.pop(0)
        self.call('execute_designer_code', 'ran', {'code': 'print(%r)' % word, 'guide_code': code})
        return code

    def compacted(self, kept: Sequence[str] = ()) -> None:
        """Adds a compaction, which kept the entries `kept`."""
        self.entry('system', subtype='compact_boundary', compactMetadata={'preservedMessages': {'uuids': [*kept]}})
        self.entry('user', isCompactSummary=True, message={'content': 'a summary'})
