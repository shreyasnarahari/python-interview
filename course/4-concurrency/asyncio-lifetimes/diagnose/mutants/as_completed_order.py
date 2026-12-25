# rejected by: test_results_follow_the_keys
import asyncio
from collections.abc import Sequence
from typing import Protocol


class Client(Protocol):
    async def fetch(self, key: str) -> str: ...


async def fetch_all(client: Client, keys: Sequence[str]) -> list[str]:
    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(client.fetch(key)) for key in keys]
        return [await task for task in asyncio.as_completed(tasks)]
