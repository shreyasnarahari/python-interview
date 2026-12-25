import sys
import threading
from collections.abc import Callable, Iterator
from types import ModuleType
from typing import Any

import pytest

TOOL_IDS = range(6)


def first_line(function: Callable[..., object]) -> int:
    return function.__code__.co_firstlineno


def total(values: list[int]) -> int:
    result = 0
    for value in values:
        result += value
    return result


def unrelated() -> int:
    return total([1])


def outer() -> list[int]:
    def middle(number: int) -> int:
        def inner() -> int:
            return number

        return inner()

    return [middle(1), middle(2)]


def countdown(start: int) -> Iterator[int]:
    while start:
        yield start
        start -= 1


def fail() -> None:
    raise KeyError("fail")


def events_left(function: Callable[..., object]) -> list[int]:
    """Reserve every ID that is free, and look which events of the function are still on."""
    left = []
    for tool in TOOL_IDS:
        mine = sys.monitoring.get_tool(tool) is None
        if mine:
            sys.monitoring.use_tool_id(tool, "contract")
        left.append(sys.monitoring.get_local_events(tool, function.__code__))
        if mine:
            sys.monitoring.free_tool_id(tool)
    return left


@pytest.fixture
def reports(monkeypatch: pytest.MonkeyPatch) -> list[object]:
    """Every report that Python makes to a callback which was registered during the test."""
    seen: list[object] = []
    register = sys.monitoring.register_callback

    def spy(tool: int, event: int, callback: Callable[..., object] | None) -> object:
        if callback is None:
            return register(tool, event, None)

        def recorded(*arguments: Any) -> object:
            seen.append(arguments)
            return callback(*arguments)

        return register(tool, event, recorded)

    monkeypatch.setattr(sys.monitoring, "register_callback", spy)
    return seen


@pytest.fixture(autouse=True)
def nothing_stays_behind() -> Iterator[None]:
    """Clean up after a wrong submission, so that it cannot spoil the next test."""
    before = [sys.monitoring.get_tool(tool) for tool in TOOL_IDS]
    trace, profile = sys.gettrace(), sys.getprofile()
    yield
    sys.settrace(trace)
    sys.setprofile(profile)
    for tool, name in zip(TOOL_IDS, before, strict=True):
        if name is None:
            if sys.monitoring.get_tool(tool) is None:
                sys.monitoring.use_tool_id(tool, "contract")
            sys.monitoring.set_events(tool, 0)
            for function in (total, unrelated, outer, countdown, fail):
                sys.monitoring.set_local_events(tool, function.__code__, 0)
            sys.monitoring.free_tool_id(tool)


# "reports" comes before "subject", so that names imported by the submission are replaced too.
def test_calls_and_lines(reports: list[object], subject: ModuleType) -> None:
    with subject.Tracer(total) as tracer:
        total([1, 2, 3])
        total([])
    line = first_line(total)
    assert tracer.calls == {"total": 2}
    assert tracer.lines["total", line + 1] == 2
    assert tracer.lines["total", line + 3] == 3
    assert tracer.lines["total", line + 4] == 2
    assert {name for name, _ in tracer.lines} == {"total"}
    total([1])
    assert tracer.calls == {"total": 2}


def test_what_did_not_run_is_not_listed(subject: ModuleType) -> None:
    with subject.Tracer(total, countdown) as tracer:
        total([])
    assert set(tracer.calls) == {"total"}
    assert ("total", first_line(total) + 3) not in tracer.lines


def test_only_the_given_functions_pay(reports: list[object], subject: ModuleType) -> None:
    trace, profile = sys.gettrace(), sys.getprofile()
    tools = [tool for tool in TOOL_IDS if sys.monitoring.get_tool(tool) is None]
    with subject.Tracer(total) as tracer:
        assert (sys.gettrace(), sys.getprofile()) == (trace, profile), "a slow, older mechanism"
        used = [tool for tool in tools if sys.monitoring.get_tool(tool) is not None]
        assert used, "no tool ID is in use"
        assert [sys.monitoring.get_events(tool) for tool in used] == [0] * len(used)
        before = len(reports)
        outer()
        assert len(reports) == before, "Python reports events of a function that nobody watches"
        unrelated()
    assert tracer.calls == {"total": 1}


def test_a_generator_begins_once(subject: ModuleType) -> None:
    with subject.Tracer(countdown) as tracer:
        assert list(countdown(3)) == [3, 2, 1]
        countdown(5)  # never begins to run
    assert tracer.calls == {"countdown": 1}
    assert tracer.lines["countdown", first_line(countdown) + 2] == 3


def test_functions_inside_functions(subject: ModuleType) -> None:
    with subject.Tracer(outer) as tracer:
        assert outer() == [1, 2]
    middle = "outer.<locals>.middle"
    inner = f"{middle}.<locals>.inner"
    assert tracer.calls == {"outer": 1, middle: 2, inner: 2}
    assert tracer.lines[inner, first_line(outer) + 3] == 2


def test_all_threads_count(subject: ModuleType) -> None:
    with subject.Tracer(total) as tracer:
        threads = [threading.Thread(target=total, args=([1],)) for _ in range(3)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=5)
        total([1])
    assert tracer.calls == {"total": 4}


def test_once_stops_the_reports(reports: list[object], subject: ModuleType) -> None:
    with subject.Tracer(total, once=True) as tracer:
        for _ in range(20):
            total(list(range(100)))
    line = first_line(total)
    assert tracer.calls == {"total": 1}
    assert dict(tracer.lines) == {("total", line + offset): 1 for offset in (1, 2, 3, 4)}
    assert len(reports) < 15, "Python still reports places that are already known"


@pytest.mark.parametrize("once", [False, True])
def test_a_second_block_goes_on(subject: ModuleType, once: bool) -> None:
    tracer = subject.Tracer(total, countdown, once=once)
    with tracer:
        total([1])
    with tracer:
        total([1])
        list(countdown(1))
    assert tracer.calls == {"total": 1 if once else 2, "countdown": 1}


def test_other_tools_keep_their_ids(subject: ModuleType) -> None:
    free = [tool for tool in TOOL_IDS if sys.monitoring.get_tool(tool) is None]
    for tool in free:
        sys.monitoring.use_tool_id(tool, f"tool {tool}")
    for tool in free:
        sys.monitoring.free_tool_id(tool)
        with subject.Tracer(total) as tracer:
            total([1])
        assert tracer.calls == {"total": 1}
        assert sys.monitoring.get_tool(tool) is None
        sys.monitoring.use_tool_id(tool, f"tool {tool}")
    with pytest.raises(RuntimeError), subject.Tracer(total):
        pass
    assert [sys.monitoring.get_tool(tool) for tool in free] == [f"tool {tool}" for tool in free]
    assert events_left(total) == [0] * 6


@pytest.mark.parametrize("function", [total, fail], ids=["success", "error"])
def test_everything_is_switched_off(subject: ModuleType, function: Callable[..., object]) -> None:
    before = [sys.monitoring.get_tool(tool) for tool in TOOL_IDS]
    arguments = ([1],) if function is total else ()
    failed = False
    try:
        with subject.Tracer(function, outer) as tracer:
            function(*arguments)
    except KeyError:
        failed = True
    assert failed is (function is fail), "the error was hidden, or there was a new one"
    assert tracer.calls == {function.__name__: 1}
    assert [sys.monitoring.get_tool(tool) for tool in TOOL_IDS] == before
    assert events_left(function) == [0] * 6
    # The code objects of inner functions are constants of the outer one.
    middle = next(item for item in outer.__code__.co_consts if hasattr(item, "co_consts"))
    for tool in TOOL_IDS:
        assert sys.monitoring.get_local_events(tool, middle) == 0
