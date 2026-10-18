import pytest

from performance_lab.benchmark import generate_lines, run_benchmark
from performance_lab.parser import parse_fast, parse_slow


def test_generated_input_is_deterministic() -> None:
    lines = generate_lines(8, 3)
    assert lines == generate_lines(8, 3)
    assert parse_slow(lines) == parse_fast(lines)
    with pytest.raises(ValueError):
        generate_lines(0, 3)


def test_small_benchmark_checks_correctness_and_metadata() -> None:
    report = run_benchmark(records=100, keys=4, repeats=3).as_dict()
    assert report["input"] == {"records": 100, "keys": 4, "repeats": 3}
    assert report["median_speedup"] > 0
    assert report["peak_memory_ratio"] > 0
