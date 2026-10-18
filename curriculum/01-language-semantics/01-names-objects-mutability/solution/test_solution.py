from pathlib import Path

from tests.helpers import load_module

solution = load_module(Path(__file__).with_name("solution.py"))


def test_copy_with_append() -> None:
    original = [1, 2]
    result = solution.copy_with_append(original, 3)
    assert result == [1, 2, 3]
    assert original == [1, 2]
    assert result is not original
