import asyncio
from collections.abc import Awaitable, Iterable


async def _await[T](operation: Awaitable[T]) -> T:
    return await operation


async def run_all[T](operations: Iterable[Awaitable[T]]) -> list[T]:
    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(_await(operation)) for operation in operations]
    return [task.result() for task in tasks]
