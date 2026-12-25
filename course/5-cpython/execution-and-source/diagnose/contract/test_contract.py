import gc
import weakref
from collections.abc import Callable, Iterator
from types import ModuleType

import pytest


class Payload:
    """Input that can be watched through a weak reference."""

    def __init__(self) -> None:
        self.rows = [1, 2, 0]

    def __repr__(self) -> str:
        return "SECRET"


def average(payload: Payload) -> float:
    copy = Payload()
    watched.append(weakref.ref(copy))
    return sum(payload.rows) / payload.rows[-1]


def import_rows(payload: Payload) -> None:
    try:
        average(payload)
    except ZeroDivisionError as error:
        raise ValueError("cannot import") from error


def import_all(payload: Payload) -> None:
    try:
        average(payload)
    except ZeroDivisionError:
        raise LookupError("no handler")  # noqa: B904


def reject(payload: Payload) -> None:
    raise ValueError(payload)


watched: list[weakref.ref[Payload]] = []


@pytest.fixture(autouse=True)
def without_the_collector() -> Iterator[None]:
    watched.clear()
    gc.collect()
    gc.disable()
    yield
    gc.enable()


@pytest.mark.keeps
def test_results_and_names(subject: ModuleType) -> None:
    runner = subject.Runner()
    assert runner.run(len, [1, 2]) == 2
    assert runner.run(average, Payload()) is None
    assert runner.run(import_rows, Payload()) is None
    assert [(item.job, item.error_type) for item in runner.failures] == [
        ("average", "ZeroDivisionError"),
        ("import_rows", "ValueError"),
    ]


@pytest.mark.keeps
def test_the_report_is_complete(subject: ModuleType) -> None:
    runner = subject.Runner()
    runner.run(import_rows, Payload())
    text = runner.failures[0].text()
    position = -1
    for part in (
        "in import_rows",
        "in average",
        "return sum(payload.rows) / payload.rows[-1]",
        "ZeroDivisionError: ",
        "direct cause",
        "in run",
        "in import_rows",
        "ValueError: cannot import",
    ):
        assert (position := text.find(part, position + 1)) >= 0, f"missing or misplaced: {part}"


@pytest.mark.keeps
def test_the_report_shows_no_data(subject: ModuleType) -> None:
    runner = subject.Runner()
    runner.run(import_all, Payload())
    assert "SECRET" not in runner.failures[0].text()


@pytest.mark.keeps
@pytest.mark.parametrize("error", [KeyboardInterrupt, SystemExit])
def test_only_errors_are_recorded(subject: ModuleType, error: type[BaseException]) -> None:
    def stop(_: object) -> None:
        raise error

    runner = subject.Runner()
    with pytest.raises(error):
        runner.run(stop, 1)
    assert runner.failures == []


@pytest.mark.parametrize("job", [average, import_rows, import_all, reject])
def test_nothing_of_the_input_stays(subject: ModuleType, job: Callable[[Payload], object]) -> None:
    runner = subject.Runner()
    payload = Payload()
    watched.append(weakref.ref(payload))
    runner.run(job, payload)
    del payload
    assert len(runner.failures) == 1
    assert [reference() for reference in watched] == [None] * len(watched)
