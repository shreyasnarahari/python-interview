from collections import OrderedDict
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from hypothesis import HealthCheck, Phase, settings
from hypothesis.stateful import run_state_machine_as_test

from tests.helpers import load_module

PLANTED = load_module(Path(__file__).parents[1] / "lru.py").LruCache


class Cache:
    """A correct cache. Its subclasses each have one bug."""

    def __init__(self, capacity: int) -> None:
        self.capacity = capacity
        self.entries: OrderedDict[Any, Any] = OrderedDict()

    def __len__(self) -> int:
        return len(self.entries)

    def keys(self) -> list[Any]:
        return list(self.entries)

    def get(self, key: Any, default: Any = None) -> Any:
        if key not in self.entries:
            return default
        self.entries.move_to_end(key)
        return self.entries[key]

    def put(self, key: Any, value: Any) -> None:
        if key not in self.entries and len(self.entries) == self.capacity:
            self.entries.popitem(last=False)
        self.entries[key] = value
        self.entries.move_to_end(key)

    def delete(self, key: Any) -> bool:
        return key in self.entries and [self.entries.pop(key)] != []


class GetIsNoUse(Cache):
    def get(self, key: Any, default: Any = None) -> Any:
        return self.entries.get(key, default)


class ReplacingIsNoUse(Cache):
    def put(self, key: Any, value: Any) -> None:
        if key in self.entries:
            self.entries[key] = value
        else:
            super().put(key, value)


class OneTooMany(Cache):
    def __init__(self, capacity: int) -> None:
        super().__init__(capacity + 1)


class NoneIsMissing(Cache):
    def get(self, key: Any, default: Any = None) -> Any:
        value = super().get(key)
        return default if value is None else value


class DeleteAlwaysSucceeds(Cache):
    def delete(self, key: Any) -> bool:
        super().delete(key)
        return True


class ForgetsTheNewest(Cache):
    def put(self, key: Any, value: Any) -> None:
        if key not in self.entries and len(self.entries) == self.capacity:
            self.entries.popitem(last=True)
        super().put(key, value)


class KeepsTheOldValue(Cache):
    """Wrong only for a key that was deleted and stored again."""

    def __init__(self, capacity: int) -> None:
        super().__init__(capacity)
        self.old: dict[Any, Any] = {}

    def delete(self, key: Any) -> bool:
        self.old |= {key: self.entries[key]} if key in self.entries else {}
        return super().delete(key)

    def put(self, key: Any, value: Any) -> None:
        super().put(key, self.old.pop(key, value))


BUGS = [
    GetIsNoUse,
    ReplacingIsNoUse,
    OneTooMany,
    NoneIsMissing,
    DeleteAlwaysSucceeds,
    ForgetsTheNewest,
    KeepsTheOldValue,
]


def finds_a_bug(subject: ModuleType, cache_class: Callable[[int], Any]) -> bool:
    machine = subject.make_machine(cache_class)
    options = settings(
        max_examples=200,
        stateful_step_count=30,
        deadline=None,
        derandomize=True,
        database=None,
        phases=[Phase.generate],  # shrinking takes time and changes nothing here
        suppress_health_check=list(HealthCheck),
    )
    try:
        run_state_machine_as_test(machine, settings=options)
    except NotImplementedError:
        raise
    except (Exception, BaseExceptionGroup):
        return True
    return False


def test_a_correct_cache_passes(subject: ModuleType) -> None:
    assert not finds_a_bug(subject, Cache), "your machine rejects a correct cache"


@pytest.mark.parametrize("bug", BUGS, ids=lambda bug: bug.__name__)
def test_the_bug_is_found(subject: ModuleType, bug: type[Cache]) -> None:
    assert finds_a_bug(subject, bug), f"your machine does not notice: {bug.__name__}"


def test_the_planted_bug_is_found(subject: ModuleType) -> None:
    assert finds_a_bug(subject, PLANTED), "your machine does not notice the bug in lru.py"


def test_the_counterexample_shows_the_bug(subject: ModuleType) -> None:
    capacity, steps = subject.COUNTEREXAMPLE
    assert 1 <= len(steps) <= 5
    planted, correct = PLANTED(capacity), Cache(capacity)
    results = [(getattr(planted, n)(*a), getattr(correct, n)(*a)) for n, *a in steps]
    assert all(found == expected for found, expected in results[:-1])
    found, expected = results[-1]
    assert found != expected, "a correct cache would return the same at the last step"


def test_the_cause_is_explained(subject: ModuleType) -> None:
    assert len(subject.CAUSE) >= 60
