"""Two packages, one using a graph of the other, for the checks of a package in use (checks.py)."""

import os
from textwrap import dedent

from test_all_tools.common import Ctx, Ops, text


async def used_by_another(ctx: Ctx, dep: str, host: str, saved: bool = True) -> tuple[str, str, str]:
    """Two packages of graphs `dep` and `host`, both 16 px, `host` holding an instance of `dep`, whose Uniform Color
    feeds its output. `dep`'s size follows its parent's, so the instance takes `host`'s size. Returns their files and
    the instance's id.

    - `saved`: each is saved to a file in the category's folder, `dep` after its edits, `host` before the instance is
      added, so `host` has unsaved changes and `dep` none;
    - not `saved`: neither has a file, and their files are ''."""
    c = ctx.c
    dep_sbs, host_sbs = os.path.join(ctx.scratch, dep + '.sbs'), os.path.join(ctx.scratch, host + '.sbs')
    if not saved:
        dep_sbs = host_sbs = ''
    await c('create_graph', {'name': dep, 'size_log2': 4, 'save_path': dep_sbs or None})
    await c('set_graph_size', {'graph': dep, 'size_log2': 4, 'overridable': True})
    ops: Ops = [
        {'op': 'add', 'definition': 'uniform', 'ref': 'u', 'params': {'outputcolor': [0.25, 0.5, 0.75, 1]}},
        {'op': 'add', 'definition': 'output', 'ref': 'o'},
        {'op': 'connect', 'from': 'u', 'to': 'o', 'input': 'inputNodeOutput'},
    ]
    await c('apply_edits', {'ops': ops, 'graph': dep})
    if saved:
        await c('save_package', {'graph_or_path': dep})
    await c('create_graph', {'name': host, 'size_log2': 4, 'save_path': host_sbs or None})
    t = text(
        await c(
            'execute_designer_code',
            {
                'code': dedent("""\
                    import sd
                    pm = sd.getContext().getSDApplication().getPackageMgr()
                    def graph(name):
                        return [r for p in pm.getUserPackages() for r in p.getChildrenResources(False) if r.getIdentifier() == name][0]
                    print('INSTANCE=' + graph(%r).newInstanceNode(graph(%r)).getIdentifier())""")
                % (host, dep)
            },
        )
    )
    return dep_sbs, host_sbs, t.split('INSTANCE=')[-1].strip()
