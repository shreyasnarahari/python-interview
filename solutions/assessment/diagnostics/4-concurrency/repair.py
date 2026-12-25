"""Reference for the diagnostic of stage 4.

gather() raised the first error and left the others running. The results came in the order in which
the jobs ended. And after an error, the slot was never given back.
"""

import asyncio
from collections.abc import Awaitable, Callable, Sequence


async def run_limited[T](jobs: Sequence[Callable[[], Awaitable[T]]], limit: int) -> list[T]:
    slots = asyncio.Semaphore(limit)

    async def run(job: Callable[[], Awaitable[T]]) -> T:
        async with slots:
            return await job()

    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(run(job)) for job in jobs]
    return [task.result() for task in tasks]
