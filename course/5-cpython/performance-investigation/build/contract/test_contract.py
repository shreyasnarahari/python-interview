import json
import os
import platform
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest


class World:
    """A clock that moves only when somebody works, and a record of what happened."""

    def __init__(self) -> None:
        self.now = 0.0
        self.order: list[str] = []
        self.prepared = 0

    def clock(self) -> float:
        self.order.append("clock")
        return self.now

    def prepare(self) -> list[int]:
        self.now += 1000
        self.prepared += 1
        return [3, 1, 2]

    def variant(self, name: str, seconds: float, result: object = None) -> Callable[..., object]:
        def run(data: list[int]) -> object:
            assert data == [3, 1, 2], "the data was changed by an earlier call"
            data.clear()
            self.now += seconds
            self.order.append(name)
            return Outcome(self) if result is None else result

        return run

    @property
    def runs(self) -> list[str]:
        return [item for item in self.order if item != "clock"]


class Outcome:
    """Comparing two results takes time, too."""

    def __init__(self, world: World) -> None:
        self.world = world

    def __eq__(self, other: object) -> bool:
        self.world.now += 500
        return isinstance(other, Outcome)

    __hash__ = None  # type: ignore[assignment]


def test_only_the_work_is_timed(subject: ModuleType) -> None:
    world = World()
    variants = {"a": world.variant("a", 1), "b": world.variant("b", 2)}
    found = subject.compare(variants, world.prepare, rounds=4, clock=world.clock)
    assert found.samples == {"a": [1.0] * 4, "b": [2.0] * 4}


def test_rounds_and_order(subject: ModuleType) -> None:
    world = World()
    variants = {name: world.variant(name, 1) for name in "abc"}
    subject.compare(variants, world.prepare, rounds=6, clock=world.clock)
    runs = world.runs
    assert len(runs) == 3 * 7, "one round of warm-up and six timed ones"
    assert sorted(runs[:3]) == ["a", "b", "c"], "the warm-up is a complete round"
    rounds = [runs[start : start + 3] for start in range(3, len(runs), 3)]
    for start in range(4):
        for position in range(3):
            seen = [each[position] for each in rounds[start : start + 3]]
            assert sorted(seen) == ["a", "b", "c"], f"position {position} in rounds {rounds}"


def test_the_clock_is_read_twice_for_each_call(subject: ModuleType) -> None:
    world = World()
    variants = {"a": world.variant("a", 1), "b": world.variant("b", 2)}
    subject.compare(variants, world.prepare, rounds=3, clock=world.clock)
    timed = world.order[-9 * 2 :]
    assert timed.count("clock") == 12
    assert all(timed[place] not in ("a", "b") for place in range(0, 18, 3))
    assert world.prepared == 8


@pytest.mark.parametrize("wrong_from", [1, 2, 4], ids=["warm-up", "first round", "last round"])
def test_a_different_result(subject: ModuleType, wrong_from: int) -> None:
    calls = 0

    def unreliable(_: object) -> int:
        nonlocal calls
        calls += 1
        return 2 if calls >= wrong_from else 1

    variants = {"steady": lambda _: 1, "unreliable": unreliable}
    with pytest.raises(ValueError, match="unreliable"):
        subject.compare(variants, list, rounds=3)


@pytest.mark.parametrize("lazy", [lambda _: (x for x in "ab"), lambda _: map(str, "ab")])
def test_work_that_has_not_been_done(subject: ModuleType, lazy: Callable[..., object]) -> None:
    with pytest.raises(TypeError, match="lazy"):
        subject.compare({"lazy": lazy, "also lazy": lazy}, list)


@pytest.mark.parametrize(("count", "rounds"), [(0, 5), (1, 5), (2, 2)])
def test_too_little_to_compare(subject: ModuleType, count: int, rounds: int) -> None:
    variants: dict[str, Any] = {f"variant {number}": lambda _: 1 for number in range(count)}
    with pytest.raises(ValueError):
        subject.compare(variants, list, rounds=rounds)


def test_errors_come_through(subject: ModuleType) -> None:
    with pytest.raises(ZeroDivisionError):
        subject.compare({"a": lambda _: 1, "b": lambda _: 1 / 0}, list)


def test_the_real_clock_and_the_environment(subject: ModuleType, tmp_path: Path) -> None:
    def work(_: object) -> int:
        time.sleep(0.002)
        return 1

    found = subject.compare({"a": work, "b": work}, list, rounds=3)
    assert all(sample >= 0.0015 for values in found.samples.values() for sample in values)
    found.save(tmp_path / "result.json")
    saved = json.loads((tmp_path / "result.json").read_text(encoding="utf-8"))
    assert saved == {"environment": found.environment, "samples": found.samples}
    environment = saved["environment"]
    assert platform.python_version() in environment["python"]
    assert platform.python_compiler() in environment["compiler"]
    assert environment["gil"] in ("on", "off")
    assert platform.system() in environment["platform"]
    assert environment["cpus"] == str(os.cpu_count())
    age = datetime.now().astimezone() - datetime.fromisoformat(environment["date"])
    assert abs(age.total_seconds()) < 60
