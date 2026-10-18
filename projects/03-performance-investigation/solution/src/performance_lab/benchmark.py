import argparse
import json
import platform
import statistics
import sys
import time
import tracemalloc
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from performance_lab.parser import parse_fast, parse_slow

Parser = Callable[[Iterable[str]], dict[str, int]]


@dataclass(frozen=True, slots=True)
class Measurement:
    samples: tuple[float, ...]
    peak_bytes: int

    @property
    def median(self) -> float:
        return statistics.median(self.samples)

    @property
    def best(self) -> float:
        return min(self.samples)

    def as_dict(self) -> dict[str, object]:
        return {
            "samples_seconds": list(self.samples),
            "median_seconds": self.median,
            "best_seconds": self.best,
            "tracemalloc_peak_bytes": self.peak_bytes,
        }


@dataclass(frozen=True, slots=True)
class Report:
    records: int
    keys: int
    repeats: int
    slow: Measurement
    fast: Measurement

    def as_dict(self) -> dict[str, object]:
        return {
            "interpreter": {
                "implementation": platform.python_implementation(),
                "version": sys.version,
                "platform": platform.platform(),
            },
            "input": {"records": self.records, "keys": self.keys, "repeats": self.repeats},
            "slow": self.slow.as_dict(),
            "fast": self.fast.as_dict(),
            "median_speedup": self.slow.median / self.fast.median,
            "peak_memory_ratio": self.slow.peak_bytes / self.fast.peak_bytes,
        }


def generate_lines(records: int, keys: int) -> list[str]:
    if records < 1 or keys < 1:
        raise ValueError("records and keys must be positive")
    return [f"key_{index % keys}={index % 199 - 99}\n" for index in range(records)]


def measure(
    function: Parser,
    lines: list[str],
    expected: dict[str, int],
    repeats: int,
) -> Measurement:
    if repeats < 3:
        raise ValueError("at least three repeats are required")
    if function(lines) != expected:
        raise ValueError("warm-up produced an incorrect result")
    samples: list[float] = []
    for _ in range(repeats):
        start = time.perf_counter()
        result = function(lines)
        samples.append(time.perf_counter() - start)
        if result != expected:
            raise ValueError("benchmark produced an incorrect result")
    tracemalloc.start()
    try:
        result = function(lines)
        _, peak_bytes = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    if result != expected:
        raise ValueError("memory measurement produced an incorrect result")
    return Measurement(tuple(samples), peak_bytes)


def run_benchmark(records: int = 30_000, keys: int = 64, repeats: int = 5) -> Report:
    lines = generate_lines(records, keys)
    expected = parse_slow(lines)
    if parse_fast(lines) != expected:
        raise ValueError("implementations disagree before benchmarking")
    slow = measure(parse_slow, lines, expected, repeats)
    fast = measure(parse_fast, lines, expected, repeats)
    return Report(records, keys, repeats, slow, fast)


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Benchmark equivalent aggregation parsers")
    parser.add_argument("--records", type=int, default=30_000)
    parser.add_argument("--keys", type=int, default=64)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--output", type=Path, default=Path("benchmark-results/latest.json"))
    arguments = parser.parse_args(argv)
    report = run_benchmark(arguments.records, arguments.keys, arguments.repeats)
    rendered = json.dumps(report.as_dict(), indent=2)
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text(f"{rendered}\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
