from pathlib import Path

import pytest

from tests.helpers import load_module

solution = load_module(Path(__file__).with_name("solution.py"))


def test_top_k() -> None:
    words = (word for word in ["b", "a", "b", "a", "c"])
    assert solution.top_k(words, 2) == [("a", 2), ("b", 2)]
    assert solution.top_k(["x"], 0) == []
    with pytest.raises(ValueError):
        solution.top_k(["x"], -1)
