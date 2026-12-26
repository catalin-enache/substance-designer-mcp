"""What node_copies' checks read of a node and of its copy."""

import re

from test_all_tools.common import TEST_GRAPH, Ctx, ToolArgs, designer_script, text


async def compared(ctx: Ctx, pairs: dict[str, tuple[str, str]]) -> dict[str, str]:
    """What compared.py says of each pair, a node's id and its copy's, by the pair's name; a pair it says nothing of
    has no entry."""
    sent = {name: list(ids) for name, ids in pairs.items()}
    c = ctx.c
    t = text(await designer_script(c, 'node_copies/compared', graph=TEST_GRAPH, pairs=sent))
    return dict(re.findall(r'^(\w+): (.*)$', t, re.M))


def not_the_same(lines: dict[str, str], pairs: dict[str, tuple[str, str]]) -> str:
    """The pairs that compared.py doesn't say are the same, with what it says; '' for none."""
    return ' // '.join(
        '%s %s' % (name, lines.get(name, 'not compared'))
        for name in pairs
        if not lines.get(name, '').startswith('same, ')
    )


async def described_function(ctx: Ctx, node: str, parameter: str) -> str:
    """describe_graph of the function on a node's parameter, the node's own id written NODE."""
    args: ToolArgs = {'node_id': node, 'parameter': parameter, 'list_nodes': True, **ctx.G}
    return re.sub(r'\b%s\b' % node, 'NODE', text(await ctx.c('describe_graph', args)))


async def links_into(ctx: Ctx, node: str) -> dict[str, str]:
    """What feeds each input of a node, by the input, as describe_graph lists it."""
    t = text(await ctx.c('describe_graph', {'node_ids': [node], **ctx.G}))
    return dict(re.findall(r'(\S+)<-(\S+?)[,\s]*(?=\s|$)', t))


def nameless(t: str) -> str:
    """`t` with each node's id replaced by a number, in the order they come."""
    ids = list(dict.fromkeys(re.findall(r'\b\d{6,}\b', t)))
    return re.sub(r'\b\d{6,}\b', lambda m: 'ID%d' % ids.index(m.group()), t)


def same_image(t: str, channels: int) -> bool:
    """Whether node_stats, in `t`, compared images of so many channels, found them the same, and none of the first's
    flat but alpha."""
    first = t.partition('A:' if channels == 4 else 'against')[0]
    return re.findall(r'diff: max ([\d.]+)', t) == ['0.000000'] * channels and 'std 0.0000' not in first
