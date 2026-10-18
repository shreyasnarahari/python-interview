from pathlib import Path

from tests.helpers import load_module

solution = load_module(Path(__file__).with_name("solution.py"))


def test_ordered_deduplication() -> None:
    source = (value for value in ["b", "a", "b", "c", "a"])
    assert solution.deduplicate(source) == ["b", "a", "c"]
    assert solution.deduplicate([]) == []
