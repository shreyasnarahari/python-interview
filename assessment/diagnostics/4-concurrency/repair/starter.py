"""Repair run_limited(), which runs many asynchronous jobs with a limit.

- jobs is a list of functions without arguments that return an awaitable.
- At most limit of them run at the same time.
- The results come in the order of the jobs.
- If a job fails, the others are cancelled. All of them have ended, with their cleanup, before
  the error reaches the caller in an ExceptionGroup.
- If run_limited() is cancelled, the same holds, and the cancellation reaches the caller.
"""

import asyncio
from collections.abc import Awaitable, Callable, Sequence


async def run_limited[T](jobs: Sequence[Callable[[], Awaitable[T]]], limit: int) -> list[T]:
    slots = asyncio.Semaphore(limit)
    results: list[T] = []

    async def run(job: Callable[[], Awaitable[T]]) -> None:
        await slots.acquire()
        results.append(await job())
        slots.release()

    await asyncio.gather(*(run(job) for job in jobs))
    return results
