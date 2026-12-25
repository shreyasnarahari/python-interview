# rejected by: test_a_slow_customer_holds_back_nobody
import asyncio
from collections import deque
from collections.abc import AsyncIterable, Awaitable, Callable
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Job:
    customer: str
    number: int


@dataclass
class Report:
    handled: list[int] = field(default_factory=list)
    failed: list[int] = field(default_factory=list)
    skipped: list[int] = field(default_factory=list)


async def ingest(
    jobs: AsyncIterable[Job],
    handle: Callable[[Job], Awaitable[None]],
    *,
    limit: int = 32,
    window: int = 128,
) -> Report:
    if limit < 1 or window < 1:
        raise ValueError("limit and window must be at least 1")
    report = Report()
    places, running = asyncio.Semaphore(window), asyncio.Semaphore(limit)
    waiting: dict[str, deque[Job]] = {}  # only customers that have a task
    broken: set[str] = set()

    async def handle_one(job: Job) -> None:
        if job.customer in broken:
            report.skipped.append(job.number)
            return
        try:
            async with turn, running:
                await handle(job)
        except Exception:
            broken.add(job.customer)
            report.failed.append(job.number)
        else:
            report.handled.append(job.number)

    async def serve(customer: str) -> None:
        queue = waiting[customer]
        while queue:
            await handle_one(queue.popleft())
            places.release()
        del waiting[customer]

    turn = asyncio.Lock()

    source = aiter(jobs)
    try:
        async with asyncio.TaskGroup() as group:
            while True:
                await places.acquire()
                try:
                    job = await anext(source)
                except StopAsyncIteration:
                    break
                if job.customer in waiting:
                    waiting[job.customer].append(job)
                else:
                    waiting[job.customer] = deque([job])
                    group.create_task(serve(job.customer))
    except ExceptionGroup as errors:
        # serve() handles all errors of jobs, so this can only be the one of the source.
        raise errors.exceptions[0] from None
    return report
