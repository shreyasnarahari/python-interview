"""What a client of streamforge 1.1 relies on, beyond 1.0. This file never changes again."""

import asyncio
import json

import pytest

from streamforge import Event, FetchError, Level, Pipeline, PipelineError, TransientError


class Shop:
    """The transport of the client. The first attempt for each key fails."""

    def __init__(self, *broken: str) -> None:
        self.broken = broken
        self.seen: set[str] = set()

    async def fetch(self, key: str) -> str:
        await asyncio.sleep(0)
        if key in self.broken:
            raise ConnectionError("no route")
        if key not in self.seen:
            self.seen.add(key)
            raise TransientError("try again")
        return json.dumps({"level": "WARNING", "message": key})


def test_fetches_in_order() -> None:
    pipeline = Pipeline(Shop(), workers=3, capacity=2, attempts=2, timeout=5, retry_delay=0.001)
    keys = [f"order {number}" for number in range(10)]
    events = asyncio.run(pipeline.run(iter(keys), operation="nightly"))
    assert events == [Event(Level.WARNING, key) for key in keys]


def test_handles_a_failed_run() -> None:
    pipeline = Pipeline(Shop("b"), retry_delay=0)
    with pytest.raises(PipelineError) as caught:
        asyncio.run(pipeline.run(["a", "b", "c"]))
    group = caught.value.__cause__
    assert isinstance(group, ExceptionGroup)
    matching, _ = group.split(FetchError)
    assert matching is not None
    error = matching.exceptions[0]
    assert isinstance(error, FetchError) and error.key == "b"
    assert isinstance(error.__cause__, ConnectionError)


def test_gives_up_in_time() -> None:
    class Slow:
        async def fetch(self, key: str) -> str:
            await asyncio.sleep(60)
            return key

    pipeline = Pipeline(Slow(), attempts=1, timeout=0.01)
    with pytest.raises(PipelineError):
        asyncio.run(pipeline.run(["a"]))
