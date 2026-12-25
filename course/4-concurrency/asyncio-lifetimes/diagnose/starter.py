"""Symptom: users sometimes see each other's names, and connections are in use after errors.

fetch_all() looks up at most 32 keys at the same time. It should:

- return one result per key, in the order of the keys;
- cancel the other lookups when one fails, let them finish their cleanup, and then raise the
  failure in an ExceptionGroup;
- cancel all lookups when it is cancelled itself, let them finish their cleanup, and then
  pass the cancellation on;
- return an empty list for no keys.

It does none of the four reliably. Find out why before you change anything: write down what
"done" is, who waits for the tasks in "pending", and what happens to the tasks when somebody
cancels fetch_all() while it waits.
"""

import asyncio
from collections.abc import Sequence
from typing import Protocol


class Client(Protocol):
    async def fetch(self, key: str) -> str: ...


async def fetch_all(client: Client, keys: Sequence[str]) -> list[str]:
    tasks = [asyncio.create_task(client.fetch(key)) for key in keys]
    done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_EXCEPTION)
    for task in pending:
        task.cancel()
    return [task.result() for task in done]
