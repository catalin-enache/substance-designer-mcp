"""common.calls and common.read_guide, by which every check of the live self-test calls the tools: as an agent does, each
call with the next code of the guide's list. Run on the real server, in this process, with a fake bridge."""

import asyncio
from collections.abc import Awaitable, Callable
from types import SimpleNamespace
from typing import TYPE_CHECKING, cast

import pytest
from mcp.client.session import ClientSession
from selftest_fakes import fresh, tool_result

from conftest import server, with_client
from project_constants import ToolArgs

if TYPE_CHECKING:  # for the checker only: each test imports the self-test's modules afresh
    from test_all_tools.common import Call

RAW = 'execute_designer_code'


def _with_calls(job: Callable[['Call'], Awaitable[None]]) -> None:
    """job(c) over the server in this process, c being what common.calls makes of the session."""
    with_client(lambda client: job(fresh('common').calls(client.session)))


def test_a_call_before_the_guide_is_read_goes_without_a_code(sent: list[str]) -> None:
    # the run's start checks see the server refuse it
    async def job(c: 'Call') -> None:
        assert (await c('list_graph_inputs')).is_error and not sent
        await fresh('common').read_guide(c, scripting=False)
        assert not (await c('list_graph_inputs')).is_error
        assert (await c(RAW, {'code': 'print(1)'})).is_error and len(sent) == 1

    _with_calls(job)


def test_each_call_that_needs_a_code_takes_one() -> None:
    # so test_server.py counts guide_code as passed live for each tool that a check calls
    class Session:
        """Records the arguments of each call, and answers get_guide as the server does."""

        def __init__(self) -> None:
            self.passed: dict[str, ToolArgs] = {}

        async def call_tool(self, name: str, args: ToolArgs) -> SimpleNamespace:
            self.passed[name] = args
            return tool_result(server.get_guide() if name == 'get_guide' else 'ran')

    async def job() -> None:
        session = Session()
        c: Call = fresh('common').calls(cast(ClientSession, session))
        await c('get_guide')
        assert session.passed.pop('get_guide') == {}
        names = {tool.name for tool in await server.server.list_tools()}
        for name in names:
            await c(name, {'a': 1})
        assert {name for name, args in session.passed.items() if 'guide_code' in args} == names - {
            'cancel_designer_job'
        }
        assert server.server.gated.keys() | {'get_guide'} == names - {'cancel_designer_job'}
        given = [args['guide_code'] for args in session.passed.values() if 'guide_code' in args]
        assert len(given) == len(set(given)) and all(args['a'] == 1 for args in session.passed.values())

    asyncio.run(job())


def test_a_list_used_up_is_replaced_and_the_scripting_part_stays_read(sent: list[str]) -> None:
    # a category makes more calls than a list has codes, some of them at once
    async def job(c: 'Call') -> None:
        await fresh('common').read_guide(c)
        for _ in range(server.CODES_IN_A_LIST):
            results = await asyncio.gather(*(c(RAW, {'code': 'print(1)'}) for _ in range(3)))
            assert not [result for result in results if result.is_error]
        assert len(sent) == 3 * server.CODES_IN_A_LIST
        assert len({id(reader) for reader in server._CODES.values()}) == 4, 'no more readings than the calls need'
        assert len({id(reader.agent) for reader in server._CODES.values()}) == 1

    _with_calls(job)


def test_the_guide_read_twice_is_read_by_one_agent(sent: list[str]) -> None:
    # lifecycle reads it on the run's session, where it was read already. With a second agent, the server would refuse
    # every later call that names no graph (server_tools/core.py, NO_GRAPH)
    async def job(c: 'Call') -> None:
        for _ in range(2):
            await fresh('common').read_guide(c, scripting=False)
            assert not (await c('list_graph_inputs')).is_error
        assert len(sent) == 2

    _with_calls(job)


@pytest.mark.parametrize('name, text', [('codes_in', 'abcd efgh and more'), ('receipt_in', "get_guide(receipt='x'")])
def test_a_guide_text_with_no_code_or_receipt_stops_the_run(name: str, text: str) -> None:
    # every tool would refuse, each check failing for a reason of its own
    with pytest.raises(ValueError, match='holds no'):
        getattr(fresh('common'), name)(text)
