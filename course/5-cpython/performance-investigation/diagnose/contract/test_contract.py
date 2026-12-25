from collections.abc import Callable, Iterable, Iterator
from types import ModuleType

import pytest


class World:
    """A clock that moves only when somebody works."""

    def __init__(self) -> None:
        self.now = 0.0
        self.order: list[str] = []

    def clock(self) -> float:
        return self.now

    def make_data(self) -> list[int]:
        self.now += 1000
        return [3, 1, 2]

    def eager(self, name: str, *seconds: float) -> Callable[[list[int]], list[int]]:
        """Needs the given times one after the other, and then the last one again and again."""
        times = list(seconds)

        def run(data: list[int]) -> list[int]:
            self.order.append(name)
            self.now += times.pop(0) if len(times) > 1 else times[0]
            return sorted(data)

        return run

    def lazy(self, seconds: float) -> Callable[[list[int]], Iterator[int]]:
        def run(data: list[int]) -> Iterator[int]:
            for value in sorted(data):
                self.now += seconds
                yield value

        return run


@pytest.mark.keeps
def test_medians_by_name(subject: ModuleType) -> None:
    world = World()
    variants = {"a": world.eager("a", 9, 1, 2, 3, 1), "b": world.eager("b", 4)}
    assert subject.measure(variants, world.make_data, clock=world.clock) == {"a": 2, "b": 4}
    assert world.order.count("a") == 5


def test_every_call_has_its_own_data(subject: ModuleType) -> None:
    seen: list[list[int]] = []

    def in_place(data: list[int]) -> list[int]:
        seen.append(list(data))
        data.sort()
        return data

    def emptying(data: list[int]) -> list[int]:
        seen.append(list(data))
        result = sorted(data)
        data.clear()
        return result

    subject.measure({"in place": in_place, "emptying": emptying}, World().make_data, rounds=3)
    assert seen == [[3, 1, 2]] * 6


def test_the_time_until_the_last_value(subject: ModuleType) -> None:
    world = World()
    variants = {"eager": world.eager("eager", 2), "lazy": world.lazy(5)}
    found = subject.measure(variants, world.make_data, rounds=3, clock=world.clock)
    assert found == {"eager": 2, "lazy": 15}


@pytest.mark.parametrize("wrong_call", [1, 3])
def test_other_values(subject: ModuleType, wrong_call: int) -> None:
    calls = 0

    def forgetful(data: list[int]) -> Iterable[int]:
        nonlocal calls
        calls += 1
        return iter(sorted(data)[calls == wrong_call :])

    with pytest.raises(ValueError, match="forgetful"):
        subject.measure({"good": sorted, "forgetful": forgetful}, World().make_data, rounds=3)


def test_round_by_round(subject: ModuleType) -> None:
    world = World()
    variants = {name: world.eager(name, 1) for name in "abc"}
    subject.measure(variants, world.make_data, rounds=4, clock=world.clock)
    rounds = [sorted(world.order[start : start + 3]) for start in range(0, 12, 3)]
    assert rounds == [["a", "b", "c"]] * 4
