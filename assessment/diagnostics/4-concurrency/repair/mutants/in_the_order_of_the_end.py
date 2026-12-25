# rejected by: test_results_in_the_order_of_the_jobs
import asyncio
from collections.abc import Awaitable, Callable, Sequence


async def run_limited[T](jobs: Sequence[Callable[[], Awaitable[T]]], limit: int) -> list[T]:
    slots = asyncio.Semaphore(limit)

    async def run(job: Callable[[], Awaitable[T]]) -> T:
        async with slots:
            return await job()

    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(run(job)) for job in jobs]
        return [await task for task in asyncio.as_completed(tasks)]
