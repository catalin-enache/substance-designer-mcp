"""The self-test's helpers of frames and comments (tests/test_all_tools/common.py): the clean-up that deletes a check's
frames and comments, and the frames' descriptions read in Designer, each with a fake call that keeps the code sent and
answers with a given text (REVIEW.md TST-1313)."""

import asyncio
from types import SimpleNamespace

import pytest
from selftest_fakes import code_of, fresh, tool_result

from project_constants import ToolArgs


class Call:
    """Stands for common.Call: keeps each code sent to execute_designer_code, and answers with `printed`."""

    def __init__(self, printed: str = '') -> None:
        self.printed, self.sent = printed, list[str]()

    async def __call__(self, name: str, args: ToolArgs | None = None) -> SimpleNamespace:
        assert name == 'execute_designer_code'
        self.sent.append(code_of(args))
        return tool_result(self.printed)


def test_the_clean_up_deletes_frames_by_their_title_and_comments_by_their_text() -> None:
    common, c = fresh('common'), Call()
    asyncio.run(common.delete_frames(c, 'A', 'B'))
    asyncio.run(common.delete_comments(c, 'note'))
    frames, comments = c.sent
    assert 'from sd.api.sdgraphobjectframe import SDGraphObjectFrame' in frames, frames
    assert "isinstance(o, SDGraphObjectFrame) and o.getTitle() in ('A', 'B')" in frames, frames
    assert 'from sd.api.sdgraphobjectcomment import SDGraphObjectComment' in comments, comments
    assert "isinstance(o, SDGraphObjectComment) and o.getDescription() in ('note',)" in comments, comments


def test_the_frames_descriptions_are_read_as_title_and_description_pairs() -> None:
    c = Call('FRAMES=[["A", "first"], ["B", ""]]')
    assert asyncio.run(fresh('common').frame_descriptions(c)) == [('A', 'first'), ('B', '')]


@pytest.mark.parametrize('printed', ['FRAMES=[[1, 2]]', 'FRAMES=[["A"]]', 'FRAMES={"A": "first"}', 'no frames'])
def test_frames_read_as_anything_but_title_and_description_pairs_stop_the_check(printed: str) -> None:
    # the run's except reports it, as the check can't go on (REVIEW.md TST-63)
    with pytest.raises(RuntimeError, match='the frames were not read'):
        asyncio.run(fresh('common').frame_descriptions(Call(printed)))
