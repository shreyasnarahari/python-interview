import asyncio
import logging
import threading
from collections.abc import Mapping
from types import ModuleType

import pytest


class Target(logging.Handler):
    """Keep (request ID, message) of every record, and the threads that delivered them."""

    def __init__(self) -> None:
        super().__init__()
        self.lines: list[tuple[str, str]] = []
        self.threads: set[int] = set()

    def emit(self, record: logging.LogRecord) -> None:
        message = record.getMessage().splitlines()[0]  # QueueHandler adds the traceback
        self.lines.append((getattr(record, "request_id", "missing"), message))
        self.threads.add(threading.get_ident())


async def run(
    subject: ModuleType, *connections: list[dict[str, str]], outside: str = "-"
) -> tuple[Target, list[str]]:
    """Serve the connections at the same time. Return the target and request_id afterwards."""
    logger, target = logging.Logger("contract"), Target()
    listener = subject.start_logging(logger, target)
    after: list[str] = []

    async def handle(request: Mapping[str, str]) -> None:
        logger.info("start %s", request["path"])
        await asyncio.sleep(0)
        logger.info("end %s", request["path"])
        if request["path"] == "/broken":
            raise LookupError

    async def connection(requests: list[dict[str, str]]) -> None:
        subject.request_id.set(outside)
        await subject.serve(iter(requests), handle, logger=logger)
        after.append(subject.request_id.get())
        logger.info("connection closed")

    try:
        await asyncio.gather(*map(connection, connections))
    finally:
        listener.stop()
    return target, after


async def test_lines_have_the_id_of_their_request(subject: ModuleType) -> None:
    target, _ = await run(subject, [{"id": "r-1", "path": "/a"}], [{"id": "r-2", "path": "/b"}])
    found = {line for line in target.lines if line[1] != "connection closed"}
    assert found == {
        ("r-1", "start /a"),
        ("r-1", "end /a"),
        ("r-2", "start /b"),
        ("r-2", "end /b"),
    }


async def test_a_request_without_an_id(subject: ModuleType) -> None:
    requests = [{"id": "r-1", "path": "/a"}, {"path": "/b"}, {"id": "r-3", "path": "/c"}]
    target, _ = await run(subject, requests)
    starts = [line for line in target.lines if line[1].startswith("start")]
    assert starts == [("r-1", "start /a"), ("-", "start /b"), ("r-3", "start /c")]


async def test_the_id_of_the_caller_comes_back(subject: ModuleType) -> None:
    requests = [{"id": "r-1", "path": "/a"}, {"id": "r-2", "path": "/broken"}]
    target, after = await run(subject, requests, outside="outer")
    assert after == ["outer"]
    assert target.lines[-1] == ("outer", "connection closed")


async def test_failures_have_the_id_and_do_not_stop_the_rest(subject: ModuleType) -> None:
    requests = [{"id": "r-1", "path": "/broken"}, {"id": "r-2", "path": "/a"}]
    target, _ = await run(subject, requests)
    assert ("r-1", "request failed") in target.lines
    assert ("r-2", "end /a") in target.lines


@pytest.mark.keeps
async def test_the_target_works_in_the_background(subject: ModuleType) -> None:
    target, _ = await run(subject, [{"id": "r-1", "path": "/a"}])
    assert len(target.lines) == 3
    assert threading.get_ident() not in target.threads


def test_the_target_is_not_changed(subject: ModuleType) -> None:
    logger, target = logging.Logger("contract"), Target()
    subject.start_logging(logger, target).stop()
    assert target.filters == []
    other = logging.Logger("other")
    other.addHandler(target)
    other.warning("from elsewhere", extra={"request_id": "own"})
    assert target.lines == [("own", "from elsewhere")]
