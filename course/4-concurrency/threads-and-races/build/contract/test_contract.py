import threading
import time
from collections.abc import Callable
from types import ModuleType
from typing import Any

import pytest

from tests.concurrency import in_thread, look_at_every_line


class InjectedError(Exception):
    """Raised by a test; no submission can raise it by accident."""


def returns(value: Any) -> Callable[[], Any]:
    return lambda: value


def never() -> Any:
    raise AssertionError("this value should have been in the cache")


def test_a_value_is_computed_once(subject: ModuleType) -> None:
    cache = subject.ComputeCache(2)
    assert cache.get_or_compute("a", returns(None)) is None
    assert cache.get_or_compute("a", never) is None
    assert len(cache) == 1


def test_the_value_used_longest_ago_goes_first(subject: ModuleType) -> None:
    cache = subject.ComputeCache(2)
    cache.get_or_compute("a", returns(1))
    cache.get_or_compute("b", returns(2))
    cache.get_or_compute("a", never)
    cache.get_or_compute("c", returns(3))
    assert cache.get_or_compute("a", never) == 1
    assert cache.get_or_compute("c", never) == 3
    assert cache.get_or_compute("b", returns("again")) == "again"
    assert len(cache) == 2


def test_threads_share_one_computation(subject: ModuleType) -> None:
    cache = subject.ComputeCache(2)
    calls: list[int] = []
    release = threading.Event()

    def compute() -> object:
        calls.append(1)
        assert release.wait(5)
        return object()

    waiting = [in_thread(cache.get_or_compute, "a", compute) for _ in range(6)]
    # Give every thread time to arrive. A second call can only show up during this time.
    deadline = time.monotonic() + 0.2
    while len(calls) < 2 and time.monotonic() < deadline:
        time.sleep(0.005)
    release.set()
    assert len({id(future.result(timeout=2)) for future in waiting}) == 1
    assert len(calls) == 1


def test_different_keys_do_not_wait_for_each_other(subject: ModuleType) -> None:
    cache = subject.ComputeCache(2)
    both = threading.Barrier(2)

    def compute() -> int:
        return both.wait(timeout=1)  # passes only if both run at the same time

    waiting = [in_thread(cache.get_or_compute, key, compute) for key in "ab"]
    assert sorted(future.result(timeout=3) for future in waiting) == [0, 1]


def test_compute_may_use_the_cache(subject: ModuleType) -> None:
    cache = subject.ComputeCache(2)
    nested = in_thread(
        cache.get_or_compute, "outer", lambda: cache.get_or_compute("inner", returns(1)) + 1
    )
    assert nested.result(timeout=2) == 2


def test_failure_reaches_all_and_can_be_retried(subject: ModuleType) -> None:
    cache = subject.ComputeCache(2)
    started, release = threading.Event(), threading.Event()

    def fail() -> int:
        started.set()
        assert release.wait(5)
        raise InjectedError

    first = in_thread(cache.get_or_compute, "a", fail)
    assert started.wait(2)
    second = in_thread(cache.get_or_compute, "a", fail)
    time.sleep(0.05)
    release.set()
    for future in (first, second):
        assert isinstance(future.exception(timeout=2), InjectedError)
    assert len(cache) == 0
    assert in_thread(cache.get_or_compute, "a", returns(7)).result(timeout=2) == 7


def test_no_thread_sees_too_many_values(subject: ModuleType) -> None:
    cache = subject.ComputeCache(2)
    cache.get_or_compute("a", returns(1))
    cache.get_or_compute("b", returns(2))
    sizes = look_at_every_line(
        subject, lambda: cache.get_or_compute("c", returns(3)), lambda: len(cache)
    )
    assert sizes and max(sizes) == 2


def test_capacity_must_be_positive(subject: ModuleType) -> None:
    with pytest.raises(ValueError):
        subject.ComputeCache(0)
