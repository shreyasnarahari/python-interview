"""Reference for testing-and-debugging/gate.

The model is a list of pairs, from the entry that was used longest ago to the latest. Every
operation is a line or two that can be checked against the specification by reading.

Two decisions make the search work. There are only a few keys, so that the same key comes up again
and again; with random texts, nearly every key would be new. And the order of the keys is compared
after every step, so a wrong order is noticed at once and not only when an entry disappears.

What it cannot find: anything that the model does not describe, such as memory that is never
freed, slow operations, or wrong results when two threads use the cache.
"""

import importlib.util
from pathlib import Path
from typing import Any

from hypothesis import settings
from hypothesis import strategies as st
from hypothesis.stateful import (
    RuleBasedStateMachine,
    initialize,
    invariant,
    precondition,
    rule,
    run_state_machine_as_test,
)

# The capacity, and at most 5 steps such as ("put", "a", 1), ("get", "a") or ("keys",).
COUNTEREXAMPLE: tuple[int, list[tuple[Any, ...]]] = (
    2,
    [("put", "a", 1), ("put", "b", 1), ("put", "b", 2), ("keys",)],
)
CAUSE = (
    "put() makes room as soon as the cache is full, without asking whether the key is already "
    "there. Replacing a value needs no room, so an innocent entry is lost."
)


def make_machine(cache_class: Any) -> type[RuleBasedStateMachine]:
    """Return a state machine that compares caches of this class with a model."""
    keys = st.sampled_from("abcd")
    values = st.sampled_from([None, 0, 1, 2])

    class CacheMachine(RuleBasedStateMachine):
        def __init__(self) -> None:
            super().__init__()
            self.cache: Any = None
            self.capacity = 0
            self.model: list[tuple[str, object]] = []  # used longest ago first

        @initialize(capacity=st.integers(1, 3))
        def create(self, capacity: int) -> None:
            self.cache, self.capacity = cache_class(capacity), capacity

        def find(self, key: str) -> tuple[str, object] | None:
            return next((entry for entry in self.model if entry[0] == key), None)

        @rule(key=keys, value=values)
        def put(self, key: str, value: object) -> None:
            self.cache.put(key, value)
            if (old := self.find(key)) is not None:
                self.model.remove(old)
            elif len(self.model) == self.capacity:
                del self.model[0]
            self.model.append((key, value))

        @rule(key=keys)
        def get(self, key: str) -> None:
            result = self.cache.get(key, "missing")
            if (entry := self.find(key)) is None:
                assert result == "missing"
            else:
                assert result == entry[1]
                self.model.remove(entry)
                self.model.append(entry)

        @rule(key=keys)
        def delete(self, key: str) -> None:
            entry = self.find(key)
            assert self.cache.delete(key) is (entry is not None)
            if entry is not None:
                self.model.remove(entry)

        @precondition(lambda self: self.cache is not None)
        @invariant()
        def same_entries_in_the_same_order(self) -> None:
            assert self.cache.keys() == [key for key, _ in self.model]
            assert len(self.cache) == len(self.model)

    return CacheMachine


def load_lru() -> Any:
    here = Path(__file__).resolve()
    folder = "course/3-engineering/testing-and-debugging/gate"
    [path] = [up / folder / "lru.py" for up in here.parents if (up / folder / "lru.py").is_file()]
    spec = importlib.util.spec_from_file_location("lru", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.LruCache


if __name__ == "__main__":
    options = settings(max_examples=1000, stateful_step_count=30)
    run_state_machine_as_test(
        make_machine(load_lru()), settings=options
    )
