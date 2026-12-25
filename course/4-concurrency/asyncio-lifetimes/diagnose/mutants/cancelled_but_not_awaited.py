# rejected by: test_failure_waits_for_the_others
import asyncio
from collections.abc import Sequence
from typing import Protocol


class Client(Protocol):
    async def fetch(self, key: str) -> str: ...


async def fetch_all(client: Client, keys: Sequence[str]) -> list[str]:
    tasks = [asyncio.create_task(client.fetch(key)) for key in keys]
    try:
        return list(await asyncio.gather(*tasks))
    except Exception as error:
        raise ExceptionGroup("a lookup failed", [error]) from None
    finally:
        for task in tasks:
            task.cancel()
