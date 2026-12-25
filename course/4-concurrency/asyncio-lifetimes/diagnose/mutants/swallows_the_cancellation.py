# rejected by: test_cancellation_waits_for_all
import asyncio
from collections.abc import Sequence
from typing import Protocol


class Client(Protocol):
    async def fetch(self, key: str) -> str: ...


async def fetch_all(client: Client, keys: Sequence[str]) -> list[str]:
    tasks: list[asyncio.Task[str]] = []
    try:
        async with asyncio.TaskGroup() as group:
            tasks += [group.create_task(client.fetch(key)) for key in keys]
    except asyncio.CancelledError:
        pass  # return what we have
    return [task.result() for task in tasks if not task.cancelled()]
