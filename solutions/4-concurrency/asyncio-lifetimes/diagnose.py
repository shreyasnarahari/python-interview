"""Reference for asyncio-lifetimes/diagnose.

Causes:
1. "done" is a set, so iterating over it has nothing to do with the order of the keys.
2. cancel() only asks. Nobody awaited the tasks in "pending", so their cleanup ran after
   fetch_all() had returned, or never.
3. Cancelling fetch_all() cancels only its own wait. asyncio.wait() leaves the tasks alone.
4. asyncio.wait() rejects an empty collection with ValueError.

A TaskGroup fixes 2, 3 and 4, and keeping the tasks in a list fixes 1. It still creates one
task per key, so a caller with a million keys needs a fixed set of workers instead.
"""

import asyncio
from collections.abc import Sequence
from typing import Protocol


class Client(Protocol):
    async def fetch(self, key: str) -> str: ...


async def fetch_all(client: Client, keys: Sequence[str]) -> list[str]:
    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(client.fetch(key)) for key in keys]
    return [task.result() for task in tasks]
