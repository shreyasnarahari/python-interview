# rejected by: test_failing_cleanup_does_not_hide_the_winner
import asyncio
from collections.abc import Awaitable, Callable


async def _await[T](operation: Awaitable[T]) -> T:
    return await operation


async def hedged[T](
    primary: Callable[[], Awaitable[T]],
    backup: Callable[[], Awaitable[T]],
    *,
    delay: float,
) -> T:
    tasks = [asyncio.create_task(_await(primary()))]
    try:
        done, _ = await asyncio.wait(tasks, timeout=delay)
        if not done or tasks[0].exception() is not None:
            tasks.append(asyncio.create_task(_await(backup())))
        pending = set(tasks)
        while pending:
            _, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
            for task in tasks:
                if task.done() and task.exception() is None:
                    return task.result()
        errors = [error for task in tasks if (error := task.exception()) is not None]
        raise BaseExceptionGroup("both attempts failed", errors)
    finally:
        for task in tasks:
            task.cancel()
        for task in tasks:
            if task.exception() if task.done() else False:
                continue
            try:
                await task
            except asyncio.CancelledError:
                pass
