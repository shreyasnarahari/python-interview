import threading
from collections.abc import Callable
from contextvars import copy_context
from types import ModuleType

from tests.concurrency import interfere_at_every_step


def record_as(subject: ModuleType, log: object, request: str, action: str) -> None:
    """Record one action inside a request, and wait until it is written."""

    def handle() -> None:
        subject.request_id.set(request)
        log.record(action).result(timeout=2)  # type: ignore[attr-defined]

    copy_context().run(handle)


def test_each_entry_has_the_id_of_its_request(subject: ModuleType) -> None:
    log = subject.AuditLog()
    for request in ("r-1", "r-2", "r-3"):
        record_as(subject, log, request, "open")
    assert log.entries == ["r-1 open", "r-2 open", "r-3 open"]


def test_an_entry_without_a_request(subject: ModuleType) -> None:
    log = subject.AuditLog()
    record_as(subject, log, "r-1", "open")
    log.record("clean up").result(timeout=2)
    record_as(subject, log, "r-2", "open")
    log.record("clean up").result(timeout=2)
    assert log.entries == ["r-1 open", "- clean up", "r-2 open", "- clean up"]


def test_the_id_is_taken_when_record_is_called(subject: ModuleType) -> None:
    release = threading.Event()

    def slow_describe(action: str) -> str:
        release.wait(2)
        return str(subject.describe(action))

    log = subject.AuditLog(slow_describe)

    def handle() -> None:
        subject.request_id.set("r-1")
        first = log.record("first")
        subject.request_id.set("r-2")
        second = log.record("second")
        release.set()
        first.result(timeout=2)
        second.result(timeout=2)

    copy_context().run(handle)
    assert log.entries == ["r-1 first", "r-2 second"]


def test_what_a_library_sets_does_not_stay(subject: ModuleType) -> None:
    def describe_and_change(action: str) -> str:
        text = str(subject.describe(action))
        subject.request_id.set("changed by the library")
        return text

    log = subject.AuditLog(describe_and_change)
    record_as(subject, log, "r-1", "open")
    log.record("clean up").result(timeout=2)
    assert log.entries == ["r-1 open", "- clean up"]


def test_one_background_thread_for_all(subject: ModuleType) -> None:
    def prepare() -> tuple[Callable[[], object], Callable[[], object], Callable[[], None]]:
        writers: list[int] = []

        def note_the_thread(action: str) -> str:
            writers.append(threading.get_ident())
            return action

        log = subject.AuditLog(note_the_thread)

        def record() -> None:
            log.record("something").result(timeout=2)

        def check() -> None:
            assert len(writers) == 2
            assert len(set(writers)) == 1, "the first calls started two background threads"
            assert threading.get_ident() not in writers, "the caller had to write by itself"

        return record, record, check

    assert interfere_at_every_step(subject, prepare) > 0
