import asyncio
import json
import logging
import uuid
from datetime import datetime, timedelta
from io import StringIO
from types import ModuleType
from typing import Any

import pytest


class InjectedError(Exception):
    """Raised by a test; no submission can raise it by accident."""


class Log:
    """Two loggers that write to one stream, one of them for a library."""

    def __init__(self, subject: ModuleType) -> None:
        self.stream = StringIO()
        handler = logging.StreamHandler(self.stream)
        handler.setFormatter(subject.JsonFormatter())
        name = f"contract-{uuid.uuid4().hex}"
        self.app, self.library = logging.getLogger(f"{name}.app"), logging.getLogger(f"{name}.lib")
        parent = logging.getLogger(name)
        parent.addHandler(handler)
        parent.setLevel(logging.DEBUG)
        parent.propagate = False

    @property
    def lines(self) -> list[dict[str, Any]]:
        return [json.loads(line) for line in self.stream.getvalue().splitlines()]


def test_basic_line(subject: ModuleType) -> None:
    log = Log(subject)
    log.library.warning("disk %d%% full\nclean up", 93)
    log.app.info("grüße")
    first, second = log.lines
    assert first["event"] == "disk 93% full\nclean up"
    assert (first["level"], first["logger"]) == ("WARNING", log.library.name)
    assert datetime.fromisoformat(first["time"]).utcoffset() == timedelta(0)
    assert list(second) == ["time", "level", "logger", "event"]
    assert second["event"] == "grüße"


def test_bound_and_own_fields(subject: ModuleType) -> None:
    log = Log(subject)
    with subject.bind(request_id="r-1", step="start"):
        with subject.bind(step="load", size=3):
            log.library.info("inner")
            subject.log_event(log.app, logging.INFO, "100% own", size=4, ok=True, ratio=0.5, x=None)
        log.app.info("outer")
        with pytest.raises(InjectedError):
            with subject.bind(step="fail"):
                raise InjectedError
        log.app.info("after an error")
    log.app.info("outside")
    fields = [
        {k: v for k, v in line.items() if k not in ("time", "level", "logger")}
        for line in log.lines
    ]
    both = {"request_id": "r-1", "step": "load"}
    own = {"event": "100% own", **both, "size": 4, "ok": True, "ratio": 0.5, "x": None}
    assert fields == [
        {"event": "inner", **both, "size": 3},
        own,
        {"event": "outer", "request_id": "r-1", "step": "start"},
        {"event": "after an error", "request_id": "r-1", "step": "start"},
        {"event": "outside"},
    ]


async def test_tasks_keep_their_fields_apart(subject: ModuleType) -> None:
    log = Log(subject)

    async def child() -> None:
        await asyncio.sleep(0)
        log.library.info("child")

    async def request(number: int) -> None:
        with subject.bind(request_id=number):
            await asyncio.sleep(0)
            log.app.info("parent")
            await asyncio.create_task(child())

    await asyncio.gather(*(request(number) for number in range(3)))
    found = sorted((line["request_id"], line["event"]) for line in log.lines)
    assert found == [(number, event) for number in range(3) for event in ("child", "parent")]


def test_secrets_never_appear(subject: ModuleType) -> None:
    log = Log(subject)
    with subject.bind(Api_Key="k3y-123", user="ada"):
        try:
            raise InjectedError("server refused k3y-123 and hunter2")
        except InjectedError:
            subject.log_event(
                log.app, logging.ERROR, "login with hunter2", password="hunter2", note="has k3y-123"
            )
            log.app.exception("again k3y-123")
    text = log.stream.getvalue()
    assert "k3y-123" not in text and "hunter2" not in log.lines[0]["event"]
    first, second = log.lines
    assert first["event"] == "login with [redacted]"
    assert (first["password"], first["Api_Key"], first["user"]) == (*["[redacted]"] * 2, "ada")
    assert first["note"] == "has [redacted]"
    assert second["error_type"] == "InjectedError"
    assert second["error"] == "server refused [redacted] and hunter2"


def test_secrets_that_contain_each_other(subject: ModuleType) -> None:
    log = Log(subject)
    fields = {"token": "abc", "refresh_token": "abcdef", "session_cookie": 4711, "empty_secret": ""}
    subject.log_event(log.app, logging.INFO, "got abcdef and abc for 4711", number=4711, **fields)
    [line] = log.lines
    assert line["event"] == "got [redacted] and [redacted] for [redacted]"
    assert {line[name] for name in (*fields, "number")} == {"[redacted]"}


def test_data_is_described_and_not_written(subject: ModuleType) -> None:
    class Customer:
        def __repr__(self) -> str:
            return "private data"

        __str__ = __repr__

    log = Log(subject)
    subject.log_event(
        log.app,
        logging.INFO,
        "loaded",
        rows=["private data"] * 3,
        customer=Customer(),
        parts={"private data": 1},
        long="x" * 500,
        fits="y" * 200,
    )
    [line] = log.lines
    assert "private data" not in log.stream.getvalue()
    assert (line["rows"], line["parts"]) == ("<list of 3>", "<dict of 1>")
    assert line["customer"] == "<Customer>"
    assert line["long"] == "x" * 200 + "..."
    assert line["fits"] == "y" * 200


def test_logging_never_raises(
    subject: ModuleType, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    class Hostile:
        def __str__(self) -> str:
            raise InjectedError

        __repr__ = __str__

        def __len__(self) -> int:
            raise InjectedError

    # Without a formatter of its own, logging would print the problem to stderr and go on.
    monkeypatch.setattr(logging, "raiseExceptions", True)
    log = Log(subject)
    subject.log_event(log.app, logging.INFO, "odd data", thing=Hostile(), password=Hostile())
    log.app.info("wrong number of arguments %s %s", 1)
    log.app.info("cannot be shown: %s", Hostile())
    assert [line["level"] for line in log.lines] == ["INFO"] * 3
    assert log.lines[0]["thing"] == "<Hostile>"
    assert "Logging error" not in capsys.readouterr().err


async def test_pipeline(subject: ModuleType) -> None:
    log = Log(subject)
    started = 0

    async def handle(data: str) -> None:
        nonlocal started
        started += 1
        await asyncio.sleep(0)
        assert started == 3, "the records do not run at the same time"
        log.library.debug("working")
        if data == "bad payload":
            raise InjectedError("cannot read it")

    records = [("a", "payload"), ("b", "bad payload"), ("c", "payload")]
    failed = await subject.run_pipeline("import", iter(records), handle, logger=log.app)
    assert failed == 1
    assert "payload" not in log.stream.getvalue()
    lines = log.lines
    assert {line["pipeline"] for line in lines} == {"import"}
    working = [line["record_id"] for line in lines if line["event"] == "working"]
    assert sorted(working) == ["a", "b", "c"]

    [failure] = [line for line in lines if line["event"] == "record failed"]
    assert (failure["record_id"], failure["level"]) == ("b", "ERROR")
    assert (failure["error_type"], failure["error"]) == ("InjectedError", "cannot read it")

    summary = lines[-1]
    assert (summary["event"], summary["level"]) == ("pipeline finished", "INFO")
    assert (summary["total"], summary["failed"]) == (3, 1)
    assert summary["duration_ms"] >= 0 and "record_id" not in summary
    assert len(lines) == 5


async def test_empty_pipeline(subject: ModuleType) -> None:
    log = Log(subject)

    async def handle(data: str) -> None:
        raise InjectedError

    assert await subject.run_pipeline("nothing", [], handle, logger=log.app) == 0
    assert [(line["event"], line["total"]) for line in log.lines] == [("pipeline finished", 0)]
