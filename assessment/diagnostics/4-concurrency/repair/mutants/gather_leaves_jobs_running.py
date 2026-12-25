# rejected by: test_a_failure_ends_everything
import asyncio
from collections.abc import Awaitable, Callable, Sequence


async def run_limited[T](jobs: Sequence[Callable[[], Awaitable[T]]], limit: int) -> list[T]:
    slots = asyncio.Semaphore(limit)

    async def run(job: Callable[[], Awaitable[T]]) -> T:
        async with slots:
            return await job()

    try:
        return list(await asyncio.gather(*map(run, jobs)))
    except Exception as error:
        raise ExceptionGroup("a job failed", [error]) from None
