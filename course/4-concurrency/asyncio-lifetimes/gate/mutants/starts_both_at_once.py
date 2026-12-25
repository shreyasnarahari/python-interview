# rejected by: test_no_backup_when_the_primary_is_quick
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
    tasks = [asyncio.create_task(_await(primary())), asyncio.create_task(_await(backup()))]
    try:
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
        await asyncio.gather(*tasks, return_exceptions=True)
