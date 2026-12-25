# rejected by: test_little_memory
import heapq
import struct
from collections.abc import Iterable, Iterator
from pathlib import Path
from tempfile import TemporaryDirectory

_PAIR = struct.Struct("<qq")
_PARTS = 16


def _part(key: int, level: int) -> int:
    """Spread keys evenly, and differently for each level."""
    mixed = (key ^ (level * 0x9E3779B97F4A7C15)) & 0xFFFFFFFFFFFFFFFF
    mixed = (mixed ^ (mixed >> 30)) * 0xBF58476D1CE4E5B9 & 0xFFFFFFFFFFFFFFFF
    mixed = (mixed ^ (mixed >> 27)) * 0x94D049BB133111EB & 0xFFFFFFFFFFFFFFFF
    return key % _PARTS


def _read(path: Path) -> Iterator[tuple[int, int]]:
    with path.open("rb") as file:
        while block := file.read(_PAIR.size * 1024):
            yield from _PAIR.iter_unpack(block)


def _spill(counts: dict[int, int], folder: Path, level: int) -> None:
    parts: list[bytearray] = [bytearray() for _ in range(_PARTS)]
    for key, count in counts.items():
        parts[_part(key, level)] += _PAIR.pack(key, count)
    for number, data in enumerate(parts):
        if data:
            with (folder / str(number)).open("ab") as file:
                file.write(data)
    counts.clear()


def _totals(
    pairs: Iterable[tuple[int, int]], folder: Path, level: int, max_counters: int
) -> Iterator[tuple[int, int]]:
    """Yield each different key once, with its total count."""
    counts: dict[int, int] = {}
    with TemporaryDirectory(dir=folder) as name:
        own = Path(name)
        for key, count in pairs:
            if key not in counts and len(counts) == max_counters:
                _spill(counts, own, level)
            counts[key] = counts.get(key, 0) + count
        if not any(own.iterdir()):
            yield from counts.items()
            return
        _spill(counts, own, level)
        for path in sorted(own.iterdir()):
            found: dict[int, int] = {}
            for key, count in _read(path):
                found[key] = found.get(key, 0) + count
            yield from found.items()
            path.unlink()


def exact_top_k(
    keys: Iterable[int], k: int, scratch: Path, *, max_counters: int = 100_000
) -> list[tuple[int, int]]:
    if k < 0 or max_counters < 1:
        raise ValueError("k must not be negative, and max_counters must be at least 1")
    totals = _totals(((key, 1) for key in keys), scratch, 0, max_counters)
    try:
        return heapq.nsmallest(k, totals, key=lambda item: (-item[1], item[0]))
    finally:
        totals.close()  # type: ignore[attr-defined]  # a generator: this removes the files
