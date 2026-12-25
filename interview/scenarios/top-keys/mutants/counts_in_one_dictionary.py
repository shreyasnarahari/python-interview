# rejected by: test_little_memory
import heapq
from collections import Counter
from collections.abc import Iterable
from pathlib import Path


def exact_top_k(
    keys: Iterable[int], k: int, scratch: Path, *, max_counters: int = 100_000
) -> list[tuple[int, int]]:
    if k < 0 or max_counters < 1:
        raise ValueError("impossible request")
    return heapq.nsmallest(k, Counter(keys).items(), key=lambda item: (-item[1], item[0]))
