import asyncio
import json

import pytest

from streamforge import FetchError, Pipeline, PipelineError, TransientError


class Gate:
    """A transport that waits until the test opens it."""

    def __init__(self, failures: int = 0) -> None:
        self.open = asyncio.Event()
        self.calls: list[str] = []
        self.running = 0
        self.failures = failures

    async def fetch(self, key: str) -> str:
        self.calls.append(key)
        self.running += 1
        try:
            await self.open.wait()
            if self.failures:
                self.failures -= 1
                raise TransientError
            return json.dumps({"level": "INFO", "message": key})
        finally:
            self.running -= 1


async def until_idle() -> None:
    for _ in range(50):
        await asyncio.sleep(0)


def test_order_and_limit() -> None:
    async def scenario() -> list[str]:
        transport = Gate(failures=2)
        pipeline = Pipeline(transport, workers=2, retry_delay=0)
        run = asyncio.create_task(pipeline.run(["a", "b", "c", "a"]))
        await until_idle()
        assert transport.calls == ["a", "b"]
        transport.open.set()
        return [event.message for event in await run]

    assert asyncio.run(scenario()) == ["a", "b", "c", "a"]


def test_a_key_that_fails_for_good() -> None:
    async def scenario() -> None:
        transport = Gate(failures=9)
        transport.open.set()
        await Pipeline(transport, workers=1, attempts=2, retry_delay=0).run(["a"])

    with pytest.raises(PipelineError) as caught:
        asyncio.run(scenario())
    assert isinstance(caught.value.__cause__, ExceptionGroup)
    [error] = caught.value.__cause__.exceptions
    assert isinstance(error, FetchError) and (error.key, error.attempts) == ("a", 2)


def test_cancelling_waits_for_the_fetches() -> None:
    async def scenario() -> int:
        transport = Gate()
        run = asyncio.create_task(Pipeline(transport, workers=3).run(map(str, range(9))))
        await until_idle()
        assert transport.running == 3
        run.cancel()
        with pytest.raises(asyncio.CancelledError):
            await run
        return transport.running

    assert asyncio.run(scenario()) == 0
