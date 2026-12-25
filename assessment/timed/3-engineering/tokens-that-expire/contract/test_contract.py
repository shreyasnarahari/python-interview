import inspect
import time
from datetime import timedelta
from types import ModuleType


class Clock:
    def __init__(self) -> None:
        self.now = 5_000.0

    def __call__(self) -> float:
        return self.now


def test_the_lifetime_begins_with_the_call(subject: ModuleType) -> None:
    clock = Clock()
    store = subject.TokenStore(clock=clock)
    clock.now += 10_000
    first = store.create()
    clock.now += 3_599
    second = store.create()
    assert store.is_valid(first) and store.is_valid(second)
    clock.now += 1
    assert not store.is_valid(first) and store.is_valid(second)
    assert first != second


def test_unknown_tokens(subject: ModuleType) -> None:
    assert subject.TokenStore(clock=Clock()).is_valid("nobody has this") is False


def test_cleanup(subject: ModuleType) -> None:
    clock = Clock()
    store = subject.TokenStore(timedelta(seconds=10), clock)
    old = [store.create() for _ in range(3)]
    clock.now += 5
    new = store.create()
    clock.now += 5
    assert store.cleanup() == 3
    assert store.cleanup() == 0
    assert store.is_valid(new) and not any(map(store.is_valid, old))
    clock.now -= 5  # only this test can do that: a forgotten token stays forgotten
    assert not any(map(store.is_valid, old))


def test_the_clock_on_the_wall_does_not_matter(subject: ModuleType) -> None:
    default = inspect.signature(subject.TokenStore).parameters["clock"].default
    assert default is time.monotonic
    assert subject.TokenStore().is_valid(subject.TokenStore().create()) is False
    store = subject.TokenStore()
    assert store.is_valid(store.create())
