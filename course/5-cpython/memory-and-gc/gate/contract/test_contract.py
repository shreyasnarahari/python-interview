import gc
import hashlib
import tracemalloc
from collections.abc import Callable, Iterator
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from tests.helpers import load_module

SERVICE = load_module(Path(__file__).parents[1] / "service.py")
HERE = Path(__file__).name
# The holder, in a form that you cannot read by accident.
KEPT_BY = "073c8745f057fa3b"


@pytest.fixture(autouse=True)
def without_automatic_collection() -> Iterator[None]:
    gc.collect()
    gc.disable()
    yield
    gc.enable()
    tracemalloc.stop()


def line_of(function: Callable[..., object], offset: int) -> str:
    return f"{HERE}:{function.__code__.co_firstlineno + offset}"


def test_finds_lines_that_grow(subject: ModuleType) -> None:
    kept: list[object] = []

    def run() -> None:
        kept.append(bytes(3_000))
        kept.append(bytes(40_000))
        bytes(500_000)

    found = subject.growing_lines(run)
    small, large = line_of(run, 1), line_of(run, 2)
    assert [line for line in found if line in (small, large)] == [large, small]
    assert 40_000 <= found[large] < 41_000
    assert 3_000 <= found[small] < 4_000
    assert set(found) == {small, large}


def test_ignores_what_does_not_grow(subject: ModuleType) -> None:
    setup: dict[str, bytes] = {}
    sometimes: list[bytes] = []

    class Node:
        def __init__(self) -> None:
            self.me = self
            self.data = bytes(10_000)

    def run() -> None:
        setup.setdefault("table", bytes(1_000_000))
        Node()
        sometimes.append(bytes(5_000))
        if len(sometimes) == 4:
            sometimes.clear()

    assert subject.growing_lines(run) == {}


def test_every_round_means_every_round(subject: ModuleType) -> None:
    """This may be a leak as well, but the tool is asked for lines that grow each time."""
    calls = 0
    kept: list[bytes] = []

    def run() -> None:
        nonlocal calls
        calls += 1
        if calls % 2:
            kept.append(bytes(10_000))

    assert subject.growing_lines(run, rounds=6) == {}


def test_warms_up_and_counts_the_rounds(subject: ModuleType) -> None:
    calls = 0
    kept: list[bytes] = []

    def run() -> None:
        nonlocal calls
        calls += 1
        if calls > 2:
            kept.append(bytes(10_000 if calls > 3 else 80_000))

    [size] = subject.growing_lines(run, rounds=7).values()
    assert calls == 9
    assert 20_000 <= size < 20_500, "the average of one round with 80 kB and six with 10 kB"


@pytest.mark.parametrize("tracing", [False, True])
def test_leaves_tracemalloc_as_it_was(subject: ModuleType, tracing: bool) -> None:
    class Stop(Exception):
        pass

    def fail() -> None:
        raise Stop

    if tracing:
        tracemalloc.start()
    assert subject.growing_lines(lambda: None) == {}
    assert tracemalloc.is_tracing() is tracing
    with pytest.raises(Stop):
        subject.growing_lines(fail)
    assert tracemalloc.is_tracing() is tracing


def test_the_service_works_as_before(subject: ModuleType) -> None:
    languages: list[str] = []

    def publish(document: Any) -> str:
        service.set_language("de" if document.language == "en" else "fr")
        languages.append(document.language)
        return f"{document.name} in {document.language}, {len(document.rows)} rows"

    service = subject.Service(publish)
    assert service.handle("ada", "invoice").endswith("---ada/invoice in de, 50 rows")
    assert service.handle("bob", "invoice").endswith("---bob/invoice in fr, 50 rows")
    assert service.handle("bob", "draft") == "bob/draft is saved, not published"
    assert languages == ["de", "fr"]
    assert dict(service.requests) == {"invoice": 2, "draft": 1}
    assert list(service.recent) == ["ada/invoice", "bob/invoice", "bob/draft"]
    with pytest.raises(ValueError, match="no template"):
        service.handle("ada", "???")


class PublishError(Exception):
    pass


@pytest.mark.parametrize("kind", ["invoice", "draft", "???", "error"])
def test_no_document_stays(subject: ModuleType, kind: str) -> None:
    def publish(document: Any) -> str:
        if kind == "error":
            raise PublishError
        return ""

    service = subject.Service(publish)

    def round_of_requests() -> int:
        for number in range(50):
            try:
                service.handle(f"user {number % 10}", kind)
            except (ValueError, PublishError):
                pass
        gc.collect()
        return tracemalloc.get_traced_memory()[0]

    tracemalloc.start()
    sizes = [round_of_requests() for _ in range(4)]
    assert sizes[-1] - sizes[1] < 5_000, f"bytes in use after each round: {sizes}"


def test_the_report_names_the_cause(subject: ModuleType) -> None:
    report = subject.REPORT
    file, _, line = report.allocated_at.partition(":")
    assert file == "service.py" and line.isdigit()
    # A line counts if a document that stays needs memory there. The contract measures it itself.
    tracemalloc.start()
    service = SERVICE.Service(lambda _: "")
    for number in range(100):
        service.handle(f"user {number}", "draft")
    gc.collect()
    snapshot = tracemalloc.take_snapshot()
    only_service = snapshot.filter_traces([tracemalloc.Filter(True, str(SERVICE.__file__))])
    grown = {item.traceback[0].lineno for item in only_service.statistics("lineno")[:3]}
    assert int(line) in grown, "this line does not grow much"
    digest = hashlib.sha256(report.kept_by.encode()).hexdigest()
    assert digest.startswith(KEPT_BY), "something else holds the documents"


def test_the_report_has_the_data(subject: ModuleType) -> None:
    report = subject.REPORT
    assert "3." in report.environment and len(report.environment) >= 25
    before, after = report.before, report.after
    assert min(len(before), len(after)) >= 5
    steps = [later - earlier for earlier, later in zip(before, before[1:], strict=False)]
    assert min(steps) > 0, "the original grows in every round"
    assert after[-1] - after[0] < (before[-1] - before[0]) / 20, "the repaired one still grows"
    assert len(set(before)) > 1 and before != after


def test_the_report_rejects_other_suspects(subject: ModuleType) -> None:
    suspects = {"template", "Service.recent", "Service.requests", "Document.sections"}
    suspects |= {"Section.document", "Document.rows", "Section.title", "Service.publish"}
    named = subject.REPORT.rejected
    assert len(named) >= 2 and set(named) <= suspects
    assert all(len(reason) >= 30 for reason in named.values())
