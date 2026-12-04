"""The gate of each agent (server_tools/guide_reading.py): every call but cancel_designer_job and the reading of the
guide's core takes a code that get_guide() gave with the core, and each code works once. The calls go through the SDK's
in-process client, so each takes the path a client's call takes. All the agents of a session share one client, as Claude Code's do. What
the guide's texts are is in test_guide.py."""

import asyncio
import inspect
import re
import threading
from pathlib import Path

import pytest
from mcp.client import Client
from mcp.types import CallToolResult, TextContent, TextResourceContents
from test_server import _described

from conftest import codes_in, fake_bridge, patch_server, receipt_in, server, with_client
from project_constants import Json

RAW: dict[str, Json] = {'code': 'print(1)'}
OPEN_TOOLS = {'get_guide', 'cancel_designer_job'}  # the tools that run without one
# a tool that needs no argument and asks Designer once. Once several agents work, they name the graph
ASKS_DESIGNER = 'list_graph_inputs'


def said(result: CallToolResult) -> str:
    return '\n'.join(block.text for block in result.content if isinstance(block, TextContent))


class Agent:
    """One agent of the session, which reads the guide itself and takes the codes of its own list in order."""

    def __init__(self, client: Client) -> None:
        self.client = client
        self.codes: list[str] = []
        self.last = ''  # the last code it used

    @classmethod
    async def of(cls, client: Client, count: int) -> 'list[Agent]':
        """`count` agents of the session, each having read the core."""
        agents = [cls(client) for _ in range(count)]
        for agent in agents:
            await agent.read()
        return agents

    async def send(self, tool: str, arguments: dict[str, Json] | None = None) -> CallToolResult:
        """The call as it is, with no code but one the arguments hold."""
        return await self.client.call_tool(tool, arguments or {})

    async def read(self, last_code: str | None = None) -> str:
        """The core read, and the new list of codes taken from it."""
        text = said(await self.send('get_guide', {} if last_code is None else {'last_code': last_code}))
        self.codes = codes_in(text)
        return text

    async def call(self, tool: str, arguments: dict[str, Json] | None = None) -> CallToolResult:
        self.last = self.codes.pop(0)
        return await self.send(tool, {'guide_code': self.last, **(arguments or {})})

    async def works(self) -> bool:
        return not (await self.call(ASKS_DESIGNER, {'graph': 'g'})).is_error

    async def sections(self) -> list[str]:
        listed = said(await self.call('get_guide', {'part': 'scripting'}))
        return [
            line.removeprefix('- ') for line in listed.rsplit('\n---\n', 1)[1].splitlines() if line.startswith('- ')
        ]

    async def section(self, name: str) -> str:
        return said(await self.call('get_guide', {'part': 'scripting', 'section': name}))

    async def read_scripting(self) -> str:
        """Every section of the scripting part read, and the receipt the last one ends with."""
        texts = [await self.section(name) for name in await self.sections()]
        return receipt_in(texts[-1])

    async def confirm(self, receipt: str) -> CallToolResult:
        return await self.call('get_guide', {'receipt': receipt})

    async def spend_the_rest(self) -> None:
        while self.codes:
            assert await self.works()


@pytest.fixture
def agents(monkeypatch: pytest.MonkeyPatch) -> list[object]:
    """The agent of each call that reaches Designer, as the server knows it while the tool runs."""
    seen: list[object] = []

    def bridge(code: str) -> str:
        seen.append(server._AGENT.get())
        return 'ran'

    fake_bridge(monkeypatch, bridge)
    return seen


def test_every_gated_tool_lists_the_code_first_and_as_required() -> None:
    # added by _tool(): no tool's own function has it
    async def job(client: Client) -> None:
        schemas = {tool.name: tool.input_schema for tool in (await client.list_tools()).tools}
        assert len(schemas.keys() - OPEN_TOOLS) > 30
        for name in schemas.keys() - OPEN_TOOLS:
            properties, required = schemas[name]['properties'], schemas[name]['required']
            assert next(iter(properties)) == 'guide_code' and 'guide_code' in required, name
            code = properties['guide_code']
            assert code['type'] == 'string' and code['description'] == server.GUIDE_CODE, name
            assert 'guide_code' not in inspect.signature(getattr(server, name)).parameters, name
        assert '\n' not in server.GUIDE_CODE, 'each tool repeats it'
        assert 'guide_code' not in str(schemas['cancel_designer_job'])
        assert not {'guide_code', 'last_code'} & set(schemas['get_guide'].get('required') or ()), 'the core needs none'

    with_client(job)


def test_a_call_without_an_unused_code_is_refused_before_it_runs(ran: list[str]) -> None:
    # every tool, image tools included. No argument is needed, as the gate comes first. Each case has its own refusal
    async def job(client: Client) -> None:
        agent = Agent(client)
        names = {tool.name for tool in (await client.list_tools()).tools} - OPEN_TOOLS
        await agent.read()
        assert await agent.works() and ran == [ASKS_DESIGNER]
        codes: list[tuple[dict[str, Json], str]] = [
            ({}, server.NO_CODE),
            ({'guide_code': ''}, server.NO_CODE),
            ({'guide_code': None}, server.NO_CODE),
            ({'guide_code': ['a list']}, server.UNKNOWN_CODE),
            ({'guide_code': 'zzzz9'}, server.UNKNOWN_CODE),
            ({'guide_code': agent.last}, server.SPENT_CODE),
        ]
        for name in sorted(names):
            for code, refusal in codes:
                refused = await agent.send(name, code)
                assert refused.is_error and said(refused) == refusal, (name, code)
        assert ran == [ASKS_DESIGNER]
        assert await agent.works(), 'the codes not sent still work'

    with_client(job)


AGAIN = 'call get_guide(%s) and read the guide again' % server.LAST_CODE


@pytest.mark.parametrize(
    'refusal, says',
    [
        # Claude Code gives its subagents no server instructions: this and get_guide's description are all they have
        ('NO_CODE', ['Not run: ', 'the next unused code of the list', 'call get_guide() and read the guide']),
        # REVIEW.md SRV-328: a list of a server that has restarted is still in view, and no code of it works. A code made
        # up after a compaction is unknown too
        (
            'UNKNOWN_CODE',
            ['Not run: ', 'never gave', 'restarted', "isn't in your context", AGAIN, 'Leave last_code out'],
        ),
        ('SPENT_CODE', ['Not run: ', 'already used', 'Take the next code of your list. If none is left', AGAIN]),
        ('SECTIONS_NOT_READ', ["get_guide('scripting', section='<name>', guide_code='<the next code>')"]),
        ('SCRIPTING_NOT_CONFIRMED', ["get_guide(receipt='<the receipt>', guide_code='<the next code>')"]),
    ],
)
def test_each_refusal_says_the_call_to_make(refusal: str, says: list[str]) -> None:
    text = getattr(server, refusal)
    assert not [words for words in says if words not in text], text


def test_each_text_asking_for_the_last_code_means_one_of_the_agents_own_list() -> None:
    # REVIEW.md SRV-332: of a code the agent made up, which a refusal answers, "the last code you used" was true too
    asks = [server.NO_CODE, server.UNKNOWN_CODE, server.SPENT_CODE, server.CODES, _described('get_guide', 'last_code')]
    for text in asks:
        named = re.findall(r'the last (?:guide_)?code\b.{,20}', text)
        assert named and all(re.match(r'the last \w+ of (?:your|YOUR) list', words) for words in named), text


def test_a_restarted_server_leads_the_agent_to_a_new_list(
    monkeypatch: pytest.MonkeyPatch, agents: list[object]
) -> None:
    # REVIEW.md SRV-328: the user reconnects /mcp in the middle of a session
    async def job(client: Client) -> None:
        agent = Agent(client)
        await agent.read()
        assert await agent.works()
        used = agent.last
        patch_server(monkeypatch, '_CODES', {})  # another process has given none yet
        assert said(await agent.call(ASKS_DESIGNER)) == server.UNKNOWN_CODE
        text = await agent.read(last_code=used)
        before = text.rsplit('\n---\n', 1)[1].split(agent.codes[0], 1)[0]
        assert repr(used) in before and 'you count as a new agent' in before and 'typing error' in before
        assert await agent.works()
        assert len(set(agents)) == 2

    with_client(job)


def test_cancelling_a_job_never_needs_a_code(monkeypatch: pytest.MonkeyPatch) -> None:
    patch_server(monkeypatch, '_control', lambda *a, **k: 'cancelled')

    async def job(client: Client) -> None:
        result = await Agent(client).send('cancel_designer_job')
        assert not result.is_error and said(result) == 'cancelled'

    with_client(job)


def test_each_reading_gives_a_list_of_its_own(monkeypatch: pytest.MonkeyPatch) -> None:
    patch_server(monkeypatch, 'CODE_ALPHABET', 'abcd23')  # 608 codes: three lists that didn't look would share some

    async def job(client: Client) -> None:
        one, other = Agent(client), Agent(client)
        await asyncio.gather(one.read(), other.read())  # at once, each in a thread of its own
        first = [*one.codes]
        await one.read()
        assert len(first) == len(set(first)) == server.CODES_IN_A_LIST
        # REVIEW.md TST-1205: with such a code, "next" or "read" in any text would be one given away
        assert not [code for code in first if code.isalpha()], 'no code is a word'
        # REVIEW.md SRV-341: a client could take 2e45 for a number
        assert not [code for code in first if not code[0].isalpha()]
        assert [*server._CODES[first[0]].unused] == first, 'the server has them in the order given'
        assert not set(first) & set(one.codes) and not set(first) & set(other.codes)

    with_client(job)


def test_of_two_calls_at_once_with_one_code_one_runs(monkeypatch: pytest.MonkeyPatch) -> None:
    codes_run: list[str] = []
    refusals_came = threading.Event()

    def bridge(code: str) -> str:
        codes_run.append(code)
        refusals_came.wait(10)  # the call still runs while the others are refused
        return 'ran'

    fake_bridge(monkeypatch, bridge)

    async def job(client: Client) -> None:
        agent = Agent(client)
        await agent.read()
        code: dict[str, Json] = {'guide_code': agent.codes.pop(0)}
        calls = [asyncio.create_task(agent.send(ASKS_DESIGNER, code)) for _ in range(4)]
        left = set(calls)
        while len(left) > 1:
            _, left = await asyncio.wait(left, return_when=asyncio.FIRST_COMPLETED)
        refusals_came.set()
        results = [await call for call in calls]
        assert sorted(said(result) for result in results if result.is_error) == [server.SPENT_CODE] * 3
        assert len(codes_run) == 1

    with_client(job)


@pytest.mark.parametrize(
    'arguments', [{'sumary': True}, {'limit': 'many'}], ids=['one the tool has not', 'one of another type']
)
def test_a_call_refused_for_its_arguments_spends_its_code(
    monkeypatch: pytest.MonkeyPatch, arguments: dict[str, Json]
) -> None:
    # the call stays in the agent's context, its code too: unused, it would still work there after a compaction
    async def job(client: Client) -> None:
        agent = Agent(client)
        await agent.read()
        refused = await agent.call('describe_graph', arguments)
        assert refused.is_error and 'Not run: ' not in said(refused)
        again = await agent.send('describe_graph', {'guide_code': agent.last})
        assert again.is_error and said(again) == server.SPENT_CODE

    with_client(job)


def test_the_server_knows_the_agent_while_its_tool_runs(agents: list[object]) -> None:
    async def job(client: Client) -> None:
        one, other = Agent(client), Agent(client)
        await one.read()
        await other.read()
        assert await one.works() and await other.works() and await one.works()
        first, second, third = agents
        assert first is third and first is not second and None not in agents
        assert server._AGENT.get() is None, 'no tool runs'

    with_client(job)


def test_a_child_and_its_child_each_need_a_reading_of_their_own(agents: list[object]) -> None:
    # the parent's codes are in the parent's context alone, and what the parent read opens nothing to a child
    async def job(client: Client) -> None:
        parent = Agent(client)
        await parent.read()
        await parent.confirm(await parent.read_scripting())
        assert not (await parent.call('execute_designer_code', RAW)).is_error
        for _ in range(2):
            child = Agent(client)
            for code in (None, 'zzzz9', parent.last):
                assert (await child.send(ASKS_DESIGNER, {'guide_code': code})).is_error
            await child.read()
            assert await child.works()
            refused = await child.call('execute_designer_code', RAW)
            assert refused.is_error and 'Not read yet' in said(refused)
            parent = child
        assert len(agents) == len(set(agents)) == 3

    with_client(job)


def test_a_section_read_with_one_list_does_not_count_for_another(agents: list[object]) -> None:
    async def job(client: Client) -> None:
        one, other = Agent(client), Agent(client)
        await asyncio.gather(one.read(), other.read())
        names = await one.sections()
        for name in names[1:]:
            await one.section(name)
        assert 'Not read yet: %r.' % names[0] in said(await one.call('execute_designer_code', RAW))
        assert 'Not read yet: %s.' % ', '.join(map(repr, names)) in said(await other.call('execute_designer_code', RAW))
        receipt = receipt_in(await one.section(names[0]))
        refused = await other.confirm(receipt)
        assert refused.is_error and repr(receipt) in said(refused)
        assert (await other.call('execute_designer_code', RAW)).is_error
        assert not (await one.confirm(receipt)).is_error
        assert not agents
        assert not (await one.call('execute_designer_code', RAW)).is_error

    with_client(job)


def test_a_wrong_receipt_is_refused_saying_what_is_missing() -> None:
    # REVIEW.md SRV-333: the refusal asked for every section again, about 23,000 tokens, and named a call without a code
    call = "get_guide('scripting', section='<name>', guide_code='<the next code>')"

    async def job(client: Client) -> None:
        agent = Agent(client)
        await agent.read()
        names = await agent.sections()
        for name in names[1:]:
            await agent.section(name)
        refused = said(await agent.confirm('scripting-typo'))
        assert "receipt 'scripting-typo' isn't yours" in refused and call in refused
        assert 'Not read yet: %r.' % names[0] in refused
        receipt = receipt_in(await agent.section(names[0]))
        refused = said(await agent.confirm('scripting-typo'))
        assert "receipt 'scripting-typo' isn't yours" in refused and 'Not read yet' not in refused
        assert 'Any of its sections, read again, gives it again' in refused
        assert "get_guide(receipt='<the receipt>', guide_code='<the next code>')" in refused
        assert not (await agent.confirm(receipt)).is_error

    with_client(job)


@pytest.mark.parametrize('tool', ['execute_designer_code', 'run_designer_script'])
def test_raw_code_sent_with_the_last_section_is_refused(agents: list[object], tmp_path: Path, tool: str) -> None:
    # ROADMAP item 134: both calls are in one message, so the agent wrote the code before it had the section. Its codes
    # are good for both, and the receipt is what it can't have yet
    script = tmp_path / 'a.py'
    script.write_text('print(1)')
    raw: dict[str, Json] = RAW if tool == 'execute_designer_code' else {'path': str(script)}

    async def job(client: Client) -> None:
        agent = Agent(client)
        await agent.read()
        *names, last = await agent.sections()
        for name in names:
            await agent.section(name)
        text, refused = await asyncio.gather(agent.section(last), agent.call(tool, raw))
        assert refused.is_error and 'Not run: ' in said(refused)
        refused = await agent.call(tool, raw)  # after it, the receipt not handed back
        assert refused.is_error and server.SCRIPTING_NOT_CONFIRMED in said(refused)
        assert not agents
        await agent.confirm(receipt_in(text))
        assert not (await agent.call(tool, raw)).is_error and len(agents) == 1

    with_client(job)


def test_after_a_compaction_the_agent_is_known_and_reads_the_scripting_part_again(agents: list[object]) -> None:
    # its list still had unused codes, so nothing says that the sections are still in its context
    async def job(client: Client) -> None:
        agent = Agent(client)
        await agent.read()
        receipt = await agent.read_scripting()
        await agent.confirm(receipt)
        assert not (await agent.call('execute_designer_code', RAW)).is_error
        spent = agent.last
        assert said(await agent.send(ASKS_DESIGNER, {'guide_code': spent})) == server.SPENT_CODE
        await agent.read(last_code=spent)
        refused = await agent.call('execute_designer_code', RAW)
        assert refused.is_error and 'Not read yet' in said(refused)
        assert (await agent.confirm(receipt)).is_error, 'the last section may still be in its context'
        await agent.confirm(await agent.read_scripting())
        assert not (await agent.call('execute_designer_code', RAW)).is_error
        before, after = agents
        assert before is after

    with_client(job)


def test_a_list_used_up_hands_on_what_was_read_of_the_scripting_part(agents: list[object]) -> None:
    async def job(client: Client) -> None:
        agent = Agent(client)
        await agent.read()
        names = await agent.sections()
        for name in names[1:]:
            await agent.section(name)
        await agent.spend_the_rest()
        await agent.read(last_code=agent.last)
        assert 'Not read yet: %r.' % names[0] in said(await agent.call('execute_designer_code', RAW)), 'one was left'
        await agent.confirm(receipt_in(await agent.section(names[0])))
        assert not (await agent.call('execute_designer_code', RAW)).is_error
        await agent.spend_the_rest()
        used_up = agent.last
        await agent.read(last_code=used_up)
        assert not (await agent.call('execute_designer_code', RAW)).is_error, 'the confirmation too'
        assert len(set(agents)) == 1
        # once: a reading after a compaction may name a code of the older list, and its sections are gone by then
        await agent.read(last_code=used_up)
        assert (await agent.call('execute_designer_code', RAW)).is_error

    with_client(job)


@pytest.mark.parametrize('left, comes_along', [(5, True), (-1, False)], ids=['one in the middle', 'the last one'])
def test_a_code_left_over_costs_the_scripting_part_only_when_it_is_the_last(
    agents: list[object], left: int, comes_along: bool
) -> None:
    # REVIEW.md SRV-341: a call that the user denied leaves its code unused, and the 24,000 tokens were read again. The
    # last code spent is what says that the agent still had its list, and so the guide
    async def job(client: Client) -> None:
        agent = Agent(client)
        await agent.read()
        await agent.confirm(await agent.read_scripting())
        agent.codes.pop(left)
        await agent.spend_the_rest()
        await agent.read(last_code=agent.last)
        assert (await agent.call('execute_designer_code', RAW)).is_error != comes_along

    with_client(job)


def test_the_first_codes_of_a_list_used_up_say_the_same_agent_too(agents: list[object]) -> None:
    async def job(client: Client) -> None:
        agent = Agent(client)
        await agent.read()
        assert await agent.works()
        first = agent.last
        await agent.spend_the_rest()
        await agent.read(last_code=first)
        assert await agent.works() and len(set(agents)) == 1

    with_client(job)


@pytest.mark.parametrize('parameter', ['last_code', 'guide_code'])
def test_an_unused_code_given_to_read_the_core_is_spent_and_says_the_agent(
    agents: list[object], parameter: str
) -> None:
    # guide_code too: every other call takes it, so an agent may give it here
    async def job(client: Client) -> None:
        agent = Agent(client)
        await agent.read()
        assert await agent.works()
        given = agent.codes.pop(0)
        text = said(await agent.send('get_guide', {parameter: given}))
        assert said(await agent.send(ASKS_DESIGNER, {'guide_code': given})) == server.SPENT_CODE
        agent.codes = codes_in(text)
        assert await agent.works() and len(set(agents)) == 1

    with_client(job)


def test_an_empty_last_code_is_none_given(agents: list[object]) -> None:
    # a client filling optional fields with empty values (REVIEW.md SRV-147)
    async def job(client: Client) -> None:
        agent = Agent(client)
        assert 'a new agent' not in await agent.read(last_code='')
        assert await agent.works() and len(agents) == 1

    with_client(job)


@pytest.mark.parametrize(
    'arguments', [{'part': 'scripting'}, {'part': 'scripting', 'section': 'Images'}, {'receipt': 'x'}]
)
def test_the_scripting_part_takes_a_code_as_any_other_call(arguments: dict[str, Json]) -> None:
    async def job(client: Client) -> None:
        agent = Agent(client)
        assert server.NO_CODE in said(await agent.send('get_guide', arguments))
        assert server.UNKNOWN_CODE in said(await agent.send('get_guide', {'guide_code': 'zzzz9', **arguments}))
        await agent.read()
        assert 'Not run: ' not in said(await agent.call('get_guide', arguments))
        assert server.SPENT_CODE in said(await agent.send('get_guide', {'guide_code': agent.last, **arguments}))

    with_client(job)


def test_the_resource_gives_no_codes_and_opens_nothing() -> None:
    async def job(client: Client) -> None:
        (content,) = (await client.read_resource('designer://agents-guide')).contents
        assert isinstance(content, TextResourceContents)
        with pytest.raises(AssertionError):
            codes_in(content.text)
        assert not server._CODES
        assert said(await Agent(client).send(ASKS_DESIGNER)) == server.NO_CODE

    with_client(job)


def test_no_refusal_gives_a_code_or_the_receipt(agents: list[object]) -> None:
    # it would open the gate to an agent that never had the text
    async def job(client: Client) -> None:
        agent = Agent(client)
        await agent.read()
        receipt = await agent.read_scripting()
        refusals = [
            await agent.send(ASKS_DESIGNER),
            await agent.send(ASKS_DESIGNER, {'guide_code': 'zzzz9'}),
            await agent.send(ASKS_DESIGNER, {'guide_code': agent.last}),
            await agent.call('execute_designer_code', RAW),
            await agent.call('describe_graph', {'sumary': True}),
            await agent.call('get_guide', {'part': 'nope'}),
            await agent.call('get_guide', {'section': 'x'}),
            await agent.call('get_guide', {'part': 'scripting', 'section': 'x'}),
            await agent.call('get_guide', {'part': 'scripting', 'section': 'x', 'receipt': 'y'}),
            await agent.call('get_guide', {'receipt': 'y'}),
        ]
        assert all(refused.is_error for refused in refusals) and not agents
        # no code is a word, so a word of a refusal is none (test_each_reading_gives_a_list_of_its_own)
        assert not [r for r in refusals if receipt in said(r) or {*re.findall(r'\w+', said(r))} & {*server._CODES}]

    with_client(job)
