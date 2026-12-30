"""run_designer_script, and what a script meets in Designer."""

import os
from textwrap import dedent

from test_all_tools.common import Ctx, Json, check, text
from test_all_tools.script_runner.short_page import (
    check_a_script_can_change_a_graph_of_designers_library,
    check_code_that_catches_base_exception_swallows_the_abort,
    check_dir_and_help_say_what_the_api_takes,
    check_the_guides_first_script_runs_as_it_stands,
    check_undo_gives_back_what_a_deleted_input_took,
    check_what_plain_calls_of_the_api_do,
)

# the modules a script lacks of those named (GUIDE.md, Nodes and graphs)
LACKS = dedent("""\
    import importlib.util
    print('LACKS=%r' % [name for name in ('numpy', 'PIL') if importlib.util.find_spec(name) is None])""")
# a timer of no delay set as a script starts, then a loop of pure Python: whether the timer had run by the loop's end,
# then whether it had by the next call (GUIDE.md, Nodes and graphs)
LOOP = dedent("""\
    import sys
    from PySide6.QtCore import QTimer
    sys._selftest_timer_ran = False
    QTimer.singleShot(0, lambda: setattr(sys, '_selftest_timer_ran', True))
    total = 0
    for i in range(100_000):
        total += i
    print('IN_THE_LOOP=%r' % sys._selftest_timer_ran)""")
AFTER_THE_LOOP = dedent("""\
    import sys
    print('AFTER_THE_LOOP=%r' % sys._selftest_timer_ran)
    del sys._selftest_timer_ran""")


async def run(ctx: Ctx) -> None:
    c, scratch = ctx.c, ctx.scratch
    # --- script runner
    script = os.path.join(scratch, 'probe_script.py')
    with open(script, 'w', encoding='utf-8') as f:
        f.write(
            dedent("""\
                import sd
                print('script file', __file__.endswith('probe_script.py'), sd.getContext().getSDApplication().getVersion())
                print('utf-8: → é ✓')
            """)
        )
    t = text(await c('run_designer_script', {'path': script, 'timeout_s': 30}))
    check('run_designer_script', '__file__ + sd', 'script file True' in t, t)
    # a UTF-8 script arrives intact whatever the server's locale (REVIEW.md SRV-11)
    check('run_designer_script', 'UTF-8 text survives', 'utf-8: → é ✓' in t, t)
    # args reach the script as ARGS, whatever they hold, and its tracebacks keep its own line numbers
    args_script = os.path.join(scratch, 'probe_args.py')
    with open(args_script, 'w', encoding='utf-8') as f:
        f.write(
            dedent("""\
                print('ARGS=%r' % (ARGS,))
                raise ValueError('on line 2')
            """)
        )
    args: dict[str, Json] = {'name': 'it\'s "quoted" → é', 'ids': [1, 2.5, None, True]}
    t = text(await c('run_designer_script', {'path': args_script, 'timeout_s': 30, 'args': args}))
    check('run_designer_script', 'args reach the script as ARGS', 'ARGS=%r' % (args,) in t, t)
    check('run_designer_script', 'a traceback keeps the line numbers of the script', 'probe_args.py", line 2' in t, t)
    t = text(await c('run_designer_script', {'path': args_script, 'timeout_s': 30}))
    check('run_designer_script', 'ARGS is empty without args', 'ARGS={}' in t, t)
    await check_designers_python_has_no_numpy_and_no_pil(ctx)
    await check_designer_handles_no_event_while_a_script_runs(ctx)
    await check_the_guides_first_script_runs_as_it_stands(ctx)
    await check_dir_and_help_say_what_the_api_takes(ctx)
    await check_code_that_catches_base_exception_swallows_the_abort(ctx)
    await check_what_plain_calls_of_the_api_do(ctx)
    await check_undo_gives_back_what_a_deleted_input_took(ctx)
    await check_a_script_can_change_a_graph_of_designers_library(ctx)


async def check_designers_python_has_no_numpy_and_no_pil(ctx: Ctx) -> None:
    """Designer's own Python has neither numpy nor PIL, so a script can't import them. In item 31's trial, agents
    decoding 2048 px PNG files in pure Python held Designer for minutes."""
    t = text(await ctx.c('execute_designer_code', {'code': LACKS}))
    check('designer facts', "Designer's Python has no numpy and no PIL", "LACKS=['numpy', 'PIL']" in t, t.strip())


async def check_designer_handles_no_event_while_a_script_runs(ctx: Ctx) -> None:
    """A script runs on Designer's main thread: a timer of no delay, set as the script starts, runs only after its
    loop of pure Python has ended, once Designer's event loop runs again. So, while a script that runs no event itself
    runs, Designer's window neither redraws nor answers. A call that runs code waits too (bridge's check of a queued
    job), while cancel_designer_job still answers (bridge's check of a running job's cancel)."""
    looped = text(await ctx.c('execute_designer_code', {'code': LOOP}))
    after = text(await ctx.c('execute_designer_code', {'code': AFTER_THE_LOOP}))
    check(
        'designer facts',
        'Designer handles no event while a script runs: a timer set as it starts runs once it has ended',
        'IN_THE_LOOP=False' in looped and 'AFTER_THE_LOOP=True' in after,
        '%s | %s' % (looped.strip(), after.strip()),
    )
