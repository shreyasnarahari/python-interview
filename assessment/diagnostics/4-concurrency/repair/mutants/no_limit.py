# rejected by: test_the_limit
import asyncio
from collections.abc import Awaitable, Callable, Sequence


async def run_limited[T](jobs: Sequence[Callable[[], Awaitable[T]]], limit: int) -> list[T]:
    async def run(job: Callable[[], Awaitable[T]]) -> T:
        return await job()

    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(run(job)) for job in jobs]
    return [task.result() for task in tasks]
