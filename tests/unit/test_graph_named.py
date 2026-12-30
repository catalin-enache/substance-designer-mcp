"""Once a second agent has made a call, a call that would work on the graph open in Designer's editor is
refused before it reaches Designer (server_tools/core.py, `_tool`): another agent's open_graph changes which graph that is.
The calls go through the SDK's in-process client, each agent with codes of its own (test_guide_codes.py, Agent). Which
tools work on the open graph isn't listed here. Each tool's call is run in the helpers, where find_graph says it."""

import contextlib
import types
from pathlib import Path

import pytest
from mcp.client import Client
from PIL import Image
from test_guide_codes import ASKS_DESIGNER, Agent, said

from conftest import fake_bridge, patch_server, server, undone, with_client
from project_constants import Json

# The tools not called here. Those of Designer's own start, end and state, and its log, work on no graph. The two that run
# the caller's code can't be checked: the guide says to name the graph there too
NOT_CALLED = {
    'cancel_designer_job',
    'designer_status',
    'execute_designer_code',
    'get_guide',
    'launch_designer',
    'quit_designer',
    'read_designer_log',
    'run_designer_script',
}
# Their graph, left out, isn't the open one: every snapshot, every graph of the file, the 3D view as it is
OTHER_DEFAULTS = {'list_snapshots', 'render_sbs', 'screenshot_designer'}
# The tools that work on files alone
NO_DESIGNER = {'analyze_reference', 'list_snapshots', 'preview_maps', 'render_sbs', 'sbsar_info', 'search_api'}
# The parameters a call needs to get to Designer, beside those its tool requires
NEEDED: dict[str, dict[str, Json]] = {
    'set_function': {'node_id': '1', 'expression': '1'},
    'set_link_display': {'fanout_at_least': 4},
    'sweep_param': {'values': [1]},
}
PLAIN: dict[str, Json] = {'string': 'x', 'integer': 1, 'array': [], 'object': {}}  # a value of each type required


class Asked:
    """What the calls asked Designer: how many times, and for which graph, None for the open one."""

    def __init__(self) -> None:
        self.clear()

    def clear(self) -> None:
        self.times = 0
        self.graphs: list[str | None] = []


@pytest.fixture
def asked(monkeypatch: pytest.MonkeyPatch, faked_helpers: types.ModuleType) -> Asked:
    """Each call is run in the helpers, where find_graph says the graph it is asked for, and finds none."""
    asked = Asked()

    def find_graph(identifier: str | None = None, library: bool = False) -> None:
        asked.graphs.append(identifier or None)
        raise RuntimeError('no graph here')

    vars(faked_helpers)['find_graph'] = find_graph

    def bridge(code: str) -> str:
        asked.times += 1
        code = undone(code) if '\n_step = ' in code else code
        # what a call does with a faked Designer says nothing
        with contextlib.suppress(Exception):
            exec(code.removeprefix(server.HELPERS_START), vars(faked_helpers))
        return '--- ERROR ---\nRuntimeError: no graph here'

    fake_bridge(monkeypatch, bridge)
    return asked


async def second_agent(client: Client) -> None:
    """Another agent of the session, which has read the guide and made a call."""
    [other] = await Agent.of(client, 1)
    await other.read_page()


def test_every_tool_that_falls_back_to_the_open_graph_is_refused_once_a_second_agent_works(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, asked: Asked
) -> None:
    # a new tool that does is found here, whatever its parameter is named
    monkeypatch.chdir(tmp_path)  # what a tool writes to the path 'x'
    patch_server(monkeypatch, 'SBSCOOKER', None)  # render_sbs and sbsar_info need not run it
    Image.new('L', (4, 4)).save(tmp_path / 'x.png')
    reference: dict[str, Json] = {'reference_path': str(tmp_path / 'x.png')}
    needed: dict[str, dict[str, Json]] = {
        **NEEDED,
        'compare_to_reference': reference,
        'fit_to_reference': {**reference, 'parameters': [{'node_id': '1', 'param': 'x', 'min': 0, 'max': 1}]},
    }

    async def job(client: Client) -> None:
        [agent] = await Agent.of(client, 1)
        calls: dict[str, dict[str, Json]] = {}
        falls_back: set[str] = set()
        graph_optional: set[str] = set()
        for tool in (await client.list_tools()).tools:
            if tool.name in NOT_CALLED:
                continue
            properties, required = tool.input_schema['properties'], tool.input_schema['required']
            plain = {name: PLAIN[properties[name]['type']] for name in required if name != 'guide_code'}
            calls[tool.name] = {**plain, **needed.get(tool.name, {})}
            asked.clear()
            answer = said(await agent.call(tool.name, calls[tool.name]))
            assert 'Not run: ' not in answer, 'with one agent, the default stays'
            assert bool(asked.times) != (tool.name in NO_DESIGNER), '%s: NEEDED, or NO_DESIGNER' % tool.name
            if None in asked.graphs:
                falls_back.add(tool.name)
            if 'graph' in properties and 'graph' not in required:
                graph_optional.add(tool.name)
        # every tool with a graph to leave out was seen asking for the open one, but those whose default is another
        assert graph_optional - OTHER_DEFAULTS <= falls_back and not falls_back & OTHER_DEFAULTS
        assert 'save_package' in falls_back, 'found by what it asks for, as its parameter has another name'

        await second_agent(client)
        for name, arguments in calls.items():
            asked.clear()
            answer = said(await agent.call(name, arguments))
            if name in falls_back:
                assert 'Not run: ' in answer and not asked.times, name
            else:
                assert 'Not run: ' not in answer and None not in asked.graphs, name

    with_client(job)


def test_the_refusal_names_the_parameter_and_where_the_open_graph_is_named(asked: Asked) -> None:
    async def job(client: Client) -> None:
        [agent] = await Agent.of(client, 1)
        await second_agent(client)
        for tool, parameter in ((ASKS_DESIGNER, 'graph'), ('save_package', 'graph_or_path')):
            refused = said(await agent.call(tool))
            assert refused == 'Error executing tool %s: %s' % (tool, server.NO_GRAPH % parameter)
            assert 'Not run: ' in refused and 'designer_status names the open graph' in refused
        assert not asked.times

    with_client(job)


@pytest.mark.parametrize('none', ['', None, 'null'])
def test_an_empty_graph_names_none(asked: Asked, none: str | None) -> None:
    # 'null': the SDK reads a string given for an optional parameter as JSON first, which makes it None
    async def job(client: Client) -> None:
        [agent] = await Agent.of(client, 1)
        await agent.call(ASKS_DESIGNER, {'graph': none})
        assert asked.graphs == [None]
        await second_agent(client)
        assert 'Not run: ' in said(await agent.call(ASKS_DESIGNER, {'graph': none})) and asked.graphs == [None]

    with_client(job)


def test_a_named_graph_is_worked_on_by_every_agent(asked: Asked) -> None:
    async def job(client: Client) -> None:
        agents = await Agent.of(client, 3)
        for agent in agents:
            await agent.call(ASKS_DESIGNER, {'graph': 'g'})
        assert asked.graphs == ['g'] * 3
        await agents[0].call('save_package', {'graph_or_path': 'g'})
        assert asked.graphs == ['g'] * 4

    with_client(job)


def test_the_same_agent_reading_again_is_no_second_one(asked: Asked) -> None:
    async def job(client: Client) -> None:
        [agent] = await Agent.of(client, 1)
        await agent.call(ASKS_DESIGNER)
        used = agent.last
        await agent.read(last_code=used)
        await agent.call(ASKS_DESIGNER)
        # REVIEW.md SRV-342: a mistyped code gives the list of a new agent, which is never used
        await agent.read(last_code='typo')
        await agent.read(last_code=used)
        await agent.call(ASKS_DESIGNER)
        assert asked.graphs == [None] * 3
        await agent.read()  # as after a /clear: nothing says that it is the same one
        assert 'Not run: ' in said(await agent.call(ASKS_DESIGNER)) and asked.graphs == [None] * 3

    with_client(job)


def test_a_second_agent_counts_from_its_first_call_on(asked: Asked) -> None:
    async def job(client: Client) -> None:
        one, other = await Agent.of(client, 2)
        await one.call(ASKS_DESIGNER)
        assert asked.graphs == [None], 'the other has only read the guide'
        assert 'Not run: ' in said(await other.call(ASKS_DESIGNER))
        assert 'Not run: ' in said(await one.call(ASKS_DESIGNER)) and asked.graphs == [None]

    with_client(job)


@pytest.mark.parametrize(
    'tool, arguments',
    [('describe_graph', {'function': 'paint'}), ('set_function', {'function': 'paint', 'expression': '1.0'})],
)
def test_a_function_graph_of_the_package_is_of_the_package_of_the_graph_named(
    asked: Asked, tool: str, arguments: dict[str, Json]
) -> None:
    # the function graph's name doesn't say its package: with no graph named, it is the open graph's
    async def job(client: Client) -> None:
        [agent] = await Agent.of(client, 1)
        await second_agent(client)
        assert 'Not run: ' in said(await agent.call(tool, arguments)) and not asked.times
        await agent.call(tool, {**arguments, 'graph': 'g'})
        assert asked.graphs == ['g']

    with_client(job)
