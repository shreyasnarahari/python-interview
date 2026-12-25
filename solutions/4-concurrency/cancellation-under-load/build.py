"""Reference for cancellation-under-load/build.

One reader task and one task per item that is in the window. The queue holds the item tasks in
source order, so the consumer simply waits for the first one: that is the whole reorder buffer.
Two semaphores set the two limits. "slots" is taken before reading an item and given back after
its result was consumed. "running" limits the calls of handle().

Alternative: a fixed set of workers that write into a dictionary of results. It creates fewer
tasks, but needs a condition to wait for "result number n" and has to count the dictionary
into the window. For a window of thousands of items that may be worth it.
"""

import asyncio
from collections.abc import AsyncGenerator, AsyncIterable, Awaitable, Callable


class UnexpectedCancellationError(Exception):
    """The source or the handler raised CancelledError, although nobody cancelled them."""


class _End:
    pass


def ordered_map[T, R](
    source: AsyncIterable[T],
    handle: Callable[[T], Awaitable[R]],
    *,
    workers: int,
    window: int,
) -> AsyncGenerator[R]:
    if workers < 1 or window < workers:
        raise ValueError("workers must be positive, and window at least as large")
    return _ordered_map(source, handle, workers, window)


async def _ordered_map[T, R](
    source: AsyncIterable[T],
    handle: Callable[[T], Awaitable[R]],
    workers: int,
    window: int,
) -> AsyncGenerator[R]:
    slots, running = asyncio.Semaphore(window), asyncio.Semaphore(workers)
    in_order: asyncio.Queue[asyncio.Task[R] | _End | BaseException] = asyncio.Queue()
    tasks: set[asyncio.Task[R]] = set()

    async def run(item: T) -> R:
        async with running:
            return await handle(item)

    async def read() -> None:
        iterator = aiter(source)
        try:
            await slots.acquire()
            async for item in iterator:
                task = asyncio.create_task(run(item))
                tasks.add(task)
                in_order.put_nowait(task)
                await slots.acquire()
        finally:
            aclose = getattr(iterator, "aclose", None)
            if aclose is not None:
                await aclose()

    async def report_end() -> None:
        try:
            await read()
        except BaseException as error:
            task = asyncio.current_task()
            if task is not None and task.cancelling():
                raise  # our own cleanup below asked for this
            in_order.put_nowait(error)
        else:
            in_order.put_nowait(_End())

    reader = asyncio.create_task(report_end())
    try:
        while not isinstance(entry := await in_order.get(), _End):
            if isinstance(entry, asyncio.CancelledError):
                raise UnexpectedCancellationError("the source was cancelled") from entry
            if isinstance(entry, BaseException):
                raise entry
            # wait() raises CancelledError only if this generator is cancelled, not if the
            # task is. So the two cases cannot be mixed up.
            await asyncio.wait([entry])
            tasks.discard(entry)
            if entry.cancelled():
                raise UnexpectedCancellationError("a handler was cancelled")
            yield entry.result()
            slots.release()
    finally:
        owned = [reader, *tasks]
        for task in owned:
            task.cancel()
        await asyncio.gather(*owned, return_exceptions=True)
