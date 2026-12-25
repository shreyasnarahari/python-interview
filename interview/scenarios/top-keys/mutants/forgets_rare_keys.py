# rejected by: test_exact_counts_and_ties
import heapq
from collections.abc import Iterable
from pathlib import Path


def exact_top_k(
    keys: Iterable[int], k: int, scratch: Path, *, max_counters: int = 100_000
) -> list[tuple[int, int]]:
    """Misra-Gries: a sketch that keeps heavy hitters, with counts that are too small."""
    if k < 0 or max_counters < 1:
        raise ValueError("impossible request")
    counts: dict[int, int] = {}
    for key in keys:
        if key in counts or len(counts) < max_counters:
            counts[key] = counts.get(key, 0) + 1
        else:
            counts = {other: count - 1 for other, count in counts.items() if count > 1}
    return heapq.nsmallest(k, counts.items(), key=lambda item: (-item[1], item[0]))
