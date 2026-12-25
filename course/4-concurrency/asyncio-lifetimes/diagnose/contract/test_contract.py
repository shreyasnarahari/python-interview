import asyncio
from types import ModuleType

import pytest


class InjectedError(Exception):
    """Raised by a test; no submission can raise it by accident."""


async def turns(count: int) -> None:
    for _ in range(count):
        await asyncio.sleep(0)


class Client:
    """Answer key "n" after n turns. "bad" fails, and "slow" needs time to clean up."""

    def __init__(self) -> None:
        self.running = 0

    async def fetch(self, key: str) -> str:
        self.running += 1
        try:
            if key == "bad":
                await turns(3)
                raise InjectedError
            await (asyncio.sleep(60) if key == "slow" else turns(int(key)))
            return key
        finally:
            await turns(5)
            self.running -= 1


@pytest.mark.keeps
async def test_one_key(subject: ModuleType) -> None:
    assert await subject.fetch_all(Client(), ["1"]) == ["1"]


async def test_results_follow_the_keys(subject: ModuleType) -> None:
    # Many sizes: a set of tasks may come out in the right order once, but not every time.
    for size in range(1, 33):
        keys = [str((index * 7) % size) for index in range(size)]
        assert await subject.fetch_all(Client(), keys) == keys


async def test_no_keys(subject: ModuleType) -> None:
    assert await subject.fetch_all(Client(), []) == []


async def test_failure_waits_for_the_others(subject: ModuleType) -> None:
    client = Client()
    with pytest.raises(ExceptionGroup) as caught:
        async with asyncio.timeout(1):
            await subject.fetch_all(client, ["slow", "bad", "slow"])
    assert client.running == 0, "a lookup was still running when fetch_all() ended"
    assert [type(error) for error in caught.value.exceptions] == [InjectedError]


async def test_cancellation_waits_for_all(subject: ModuleType) -> None:
    client = Client()
    task = asyncio.create_task(subject.fetch_all(client, ["slow", "slow"]))
    await turns(3)
    assert client.running == 2
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        async with asyncio.timeout(1):
            await task
    assert client.running == 0, "a lookup was still running when fetch_all() ended"
