import asyncio
from collections.abc import Awaitable, Callable
from types import ModuleType

import pytest

from tests.concurrency import within


class InjectedError(Exception):
    """Raised by a test; no submission can raise it by accident."""


class Jobs:
    def __init__(self) -> None:
        self.running = self.most = self.started = 0

    def job(self, turns: int, *, fail: bool = False) -> Callable[[], Awaitable[int]]:
        async def run() -> int:
            self.started += 1
            self.running += 1
            self.most = max(self.most, self.running)
            try:
                for _ in range(turns):
                    await asyncio.sleep(0)
                if fail:
                    raise InjectedError
                return turns
            finally:
                try:
                    await asyncio.sleep(0)
                finally:
                    self.running -= 1

        return run


@pytest.mark.keeps
async def test_the_limit(subject: ModuleType) -> None:
    jobs = Jobs()
    found = await within(2, subject.run_limited([jobs.job(3) for _ in range(9)], 4))
    assert found == [3] * 9
    assert jobs.most == 4
    assert await within(1, subject.run_limited([], 4)) == []


async def test_results_in_the_order_of_the_jobs(subject: ModuleType) -> None:
    jobs = Jobs()
    turns = [9, 1, 5, 0, 3]
    assert await within(2, subject.run_limited([jobs.job(n) for n in turns], 3)) == turns


async def test_a_failure_ends_everything(subject: ModuleType) -> None:
    jobs = Jobs()
    work = [jobs.job(500), jobs.job(2, fail=True), *(jobs.job(1) for _ in range(5))]
    with pytest.raises(ExceptionGroup) as caught:
        await within(2, subject.run_limited(work, 2))
    assert [type(error) for error in caught.value.exceptions] == [InjectedError]
    assert jobs.running == 0
    # One more job may start in the moment between the failure and the cancellation.
    assert jobs.started <= 3


@pytest.mark.keeps
async def test_cancellation_ends_everything(subject: ModuleType) -> None:
    jobs = Jobs()
    task = asyncio.create_task(subject.run_limited([jobs.job(500) for _ in range(5)], 2))
    for _ in range(5):
        await asyncio.sleep(0)
    assert jobs.running == 2
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await within(2, task)
    assert (jobs.running, jobs.started) == (0, 2)
