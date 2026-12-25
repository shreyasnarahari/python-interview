import asyncio
import gc
import weakref
from types import ModuleType
from typing import Any

import pytest


class InjectedError(Exception):
    """Raised by a test; no submission can raise it by accident."""


async def turns(count: int) -> None:
    for _ in range(count):
        await asyncio.sleep(0)


async def with_slow_cleanup(events: list[str]) -> None:
    """Run until cancelled, then need several turns of the loop to clean up."""
    events.append("started")
    try:
        await asyncio.sleep(60)
    finally:
        await turns(5)
        events.append("cleaned up")


async def fail() -> None:
    await asyncio.sleep(0)
    raise InjectedError


async def test_results_keep_the_input_order(subject: ModuleType) -> None:
    second_is_done = asyncio.Event()

    async def first() -> str:
        await second_is_done.wait()
        return "first"

    async def second() -> str:
        second_is_done.set()
        return "second"

    # Awaiting one after the other would wait for first() forever.
    async with asyncio.timeout(1):
        assert await subject.run_all([first(), second()]) == ["first", "second"]
        assert await subject.run_all([]) == []


async def test_failure_waits_for_the_other_operations(subject: ModuleType) -> None:
    events: list[str] = []
    with pytest.raises(ExceptionGroup) as caught:
        async with asyncio.timeout(1):
            await subject.run_all([with_slow_cleanup(events), fail()])
    assert events == ["started", "cleaned up"]
    assert [type(error) for error in caught.value.exceptions] == [InjectedError]


async def test_running_tasks_are_kept_alive(subject: ModuleType) -> None:
    async def wait_for_nothing() -> None:
        # Only this task refers to the future, so nothing outside keeps the pair alive.
        await asyncio.get_running_loop().create_future()

    async with subject.Supervisor() as supervisor:
        task = weakref.ref(supervisor.start(wait_for_nothing(), name="forever"))
        await turns(2)
        gc.collect()
        assert task() is not None, "a running task was garbage collected"


async def test_failures_are_recorded_and_disturb_nothing(subject: ModuleType) -> None:
    complaints: list[dict[str, Any]] = []
    asyncio.get_running_loop().set_exception_handler(lambda _, context: complaints.append(context))
    done: list[str] = []

    async def survive() -> None:
        await turns(10)
        done.append("survivor")

    async with subject.Supervisor() as supervisor:
        supervisor.start(fail(), name="broken")
        supervisor.start(survive(), name="survivor")
        await turns(5)
        assert [(name, type(error)) for name, error in supervisor.failures] == [
            ("broken", InjectedError)
        ]
        await turns(20)
    assert done == ["survivor"]
    del supervisor
    gc.collect()
    assert complaints == []


async def test_leaving_cancels_and_waits_for_cleanup(subject: ModuleType) -> None:
    events: list[str] = []
    async with subject.Supervisor() as supervisor:
        supervisor.start(with_slow_cleanup(events), name="slow")
        await turns(2)
    assert events == ["started", "cleaned up"]
    assert supervisor.failures == [], "a cancelled task is not a failure"


async def test_error_in_the_block_reaches_the_caller(subject: ModuleType) -> None:
    events: list[str] = []
    with pytest.raises(InjectedError):
        async with subject.Supervisor() as supervisor:
            supervisor.start(with_slow_cleanup(events), name="slow")
            await turns(2)
            raise InjectedError
    assert events == ["started", "cleaned up"]


async def test_cancelling_the_block_reaches_the_caller(subject: ModuleType) -> None:
    events: list[str] = []

    async def owner() -> None:
        async with subject.Supervisor() as supervisor:
            supervisor.start(with_slow_cleanup(events), name="slow")
            await asyncio.sleep(60)

    task = asyncio.create_task(owner())
    await turns(3)
    assert not task.done()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        async with asyncio.timeout(1):
            await task
    assert events == ["started", "cleaned up"]


async def test_start_after_the_end_is_refused(subject: ModuleType) -> None:
    async with subject.Supervisor() as supervisor:
        pass
    operation = turns(1)
    with pytest.raises(subject.SupervisorClosedError):
        supervisor.start(operation, name="late")
    operation.close()
