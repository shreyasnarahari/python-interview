from pathlib import Path

from tests.helpers import load_module

solution = load_module(Path(__file__).with_name("solution.py"))


def test_independent_counters() -> None:
    first = solution.make_counter()
    second = solution.make_counter(10)
    assert [first(), first()] == [1, 2]
    assert second() == 11
    assert first() == 3
