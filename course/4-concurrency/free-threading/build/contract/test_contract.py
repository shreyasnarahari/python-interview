import platform
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import pytest

from tests.concurrency import in_thread, interfere_at_every_step, look_at_every_line
from tests.helpers import load_module

GIL_IS_ON = getattr(sys, "_is_gil_enabled", lambda: True)()


@pytest.mark.keeps
def test_registry_in_one_thread(subject: ModuleType) -> None:
    created: list[str] = []

    def factory(name: str) -> object:
        created.append(name)
        return object()

    registry = subject.Registry(factory)
    first = registry.get("b")
    assert registry.get("b") is first
    assert registry.get("a") is not first
    assert created == ["b", "a"]
    usage = registry.usage()
    assert list(usage.items()) == [("b", 2), ("a", 1)]
    usage.clear()
    assert registry.usage() == {"b": 2, "a": 1}


def test_objects_are_created_once(subject: ModuleType) -> None:
    def prepare() -> tuple[Callable[[], object], Callable[[], object], Callable[[], None]]:
        created: list[str] = []
        got: list[object] = []

        def factory(name: str) -> object:
            created.append(name)
            return object()

        registry = subject.Registry(factory)

        def get() -> None:
            got.append(registry.get("a"))

        def check() -> None:
            assert created == ["a"], "the factory was called twice for one name"
            assert len(got) == 2 and got[0] is got[1], "two threads got different objects"

        return get, get, check

    assert interfere_at_every_step(subject, prepare) > 0


def test_every_use_is_counted(subject: ModuleType) -> None:
    def prepare() -> tuple[Callable[[], object], Callable[[], object], Callable[[], None]]:
        registry = subject.Registry(str)
        registry.get("a")

        def check() -> None:
            assert registry.usage() == {"a": 3}, "a use was lost"

        return lambda: registry.get("a"), lambda: registry.get("a"), check

    assert interfere_at_every_step(subject, prepare) > 0


def test_usage_never_shows_an_unused_name(subject: ModuleType) -> None:
    registry = subject.Registry(str)
    seen = look_at_every_line(subject, lambda: registry.get("a"), registry.usage)
    assert seen and all(usage in ({}, {"a": 1}) for usage in seen)


def test_usage_while_names_are_added(subject: ModuleType) -> None:
    registry = subject.Registry(str)
    for name in "abc":
        registry.get(name)
    names = iter(range(1000))
    found: list[dict[str, int]] = []
    look_at_every_line(
        subject,
        lambda: found.append(registry.usage()),
        lambda: registry.get(f"new {next(names)}"),
    )
    assert list(found[0])[:3] == ["a", "b", "c"]
    assert set(found[0].values()) == {1}


@pytest.mark.skipif(GIL_IS_ON, reason="the GIL hides this race; it runs on free-threaded builds")
def test_real_threads_without_a_gil(subject: ModuleType) -> None:
    names = [f"name {number}" for number in range(300)]
    for _ in range(20):
        registry = subject.Registry(lambda name: [name])
        start = threading.Barrier(4)

        def use_all(registry=registry, start=start) -> list[object]:  # type: ignore[no-untyped-def]
            start.wait(timeout=5)
            return [registry.get(name) for name in names]

        results = [future.result(5) for future in [in_thread(use_all) for _ in range(4)]]
        for objects in zip(*results, strict=True):
            assert len({id(item) for item in objects}) == 1, "two threads got different objects"
        assert registry.usage() == dict.fromkeys(names, 4)


class Work:
    """Calls in groups of three: one after the other first, then all at the same time."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.meeting = threading.Barrier(3)
        self.calls = self.active = 0
        self.together: list[int] = []
        self.threads: list[int] = []

    def __call__(self) -> None:
        with self.lock:
            at_once = self.calls // 3 % 2 == 1
            self.calls += 1
            self.active += 1
            self.together.append(self.active)
            self.threads.append(threading.get_ident())
        if at_once:
            self.meeting.wait(timeout=2)  # passes only if three threads are here together
        time.sleep(0.01)
        with self.lock:
            self.active -= 1


def test_measure_alternates_between_one_and_many(subject: ModuleType) -> None:
    work = Work()
    found = in_thread(lambda: subject.measure(work, threads=3, repeats=2)).result(timeout=5)
    assert work.calls == 12
    for start in (0, 6):
        assert work.together[start : start + 3] == [1, 1, 1], "first in a row"
        assert len(set(work.threads[start : start + 3])) == 1
        assert len(set(work.threads[start + 3 : start + 6])) == 3
    assert len(found.one_thread) == len(found.many_threads) == 2
    assert min(found.one_thread) >= 0.03
    assert min(found.many_threads) >= 0.01
    assert found.python == platform.python_version()
    assert found.gil_enabled is GIL_IS_ON


@pytest.mark.parametrize("state", ["on", "off", "python 3.12"])
def test_the_gil_is_checked_after_the_work(
    subject: ModuleType, monkeypatch: pytest.MonkeyPatch, state: str
) -> None:
    if state == "python 3.12":
        monkeypatch.delattr(sys, "_is_gil_enabled", raising=False)
    else:
        monkeypatch.setattr(sys, "_is_gil_enabled", lambda: False, raising=False)

    def work() -> None:
        if state == "on":  # like an import that turns the GIL back on
            monkeypatch.setattr(sys, "_is_gil_enabled", lambda: True, raising=False)

    # Load it again, in case it imported the function by name.
    found = load_module(Path(str(subject.__file__))).measure(work, threads=2, repeats=1)
    assert found.gil_enabled is (state != "off")
