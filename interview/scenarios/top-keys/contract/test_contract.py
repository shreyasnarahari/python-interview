import random
import tracemalloc
from collections import Counter
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType

import pytest


def expected(keys: list[int], k: int) -> list[tuple[int, int]]:
    return sorted(Counter(keys).items(), key=lambda item: (-item[1], item[0]))[:k]


def inputs() -> dict[str, list[int]]:
    chance = random.Random(1)
    return {
        "empty": [],
        "small": [3, 1, 3, 2, 2, -5],
        "all different": [chance.randrange(-(2**63), 2**63) for _ in range(3_000)],
        "in one part": [number * 1024 for number in range(2_000)] * 2 + [7],
        "one hot key": [chance.choice([5, 5, 5, number]) for number in range(6_000)],
        "many ties": [number % 700 for number in range(5_600)],
        "limits": [2**63 - 1, -(2**63), 0, 0, -(2**63)] * 3,
    }


@pytest.mark.parametrize("name", inputs())
def test_exact_counts_and_ties(subject: ModuleType, tmp_path: Path, name: str) -> None:
    keys = inputs()[name]
    for k in (0, 1, 10, 10_000):
        found = subject.exact_top_k(iter(keys), k, tmp_path, max_counters=100)
        assert found == expected(keys, k), k
    assert subject.exact_top_k(iter(keys), 5, tmp_path) == expected(keys, 5)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("step", [1, 1024], ids=["different", "in one part"])
def test_little_memory(subject: ModuleType, tmp_path: Path, step: int) -> None:
    """The dictionary alone would need ten times as much for all keys."""
    subject.exact_top_k(range(1_000), 3, tmp_path, max_counters=100)
    tracemalloc.start()
    try:
        keys = (number * step for number in range(60_000))
        found = subject.exact_top_k(keys, 3, tmp_path, max_counters=1_000)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert found == [(0, 1), (step, 1), (2 * step, 1)]
    assert peak < 1_200_000, f"{peak} bytes for 1,000 counters"


class SourceError(Exception):
    pass


def test_nothing_is_left_after_an_error(subject: ModuleType, tmp_path: Path) -> None:
    (tmp_path / "0").write_text("somebody else's file", encoding="utf-8")

    def keys() -> Iterator[int]:
        yield from range(1_000)
        raise SourceError

    with pytest.raises(SourceError):
        subject.exact_top_k(keys(), 3, tmp_path, max_counters=50)
    subject.exact_top_k(range(1_000), 3, tmp_path, max_counters=50)
    [path] = tmp_path.iterdir()
    assert path.read_text(encoding="utf-8") == "somebody else's file"


@pytest.mark.parametrize(("k", "max_counters"), [(-1, 10), (1, 0)])
def test_impossible_requests(
    subject: ModuleType, tmp_path: Path, k: int, max_counters: int
) -> None:
    with pytest.raises(ValueError):
        subject.exact_top_k([1], k, tmp_path, max_counters=max_counters)
