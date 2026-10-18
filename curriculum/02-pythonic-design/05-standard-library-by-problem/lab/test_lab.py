from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("starter.py"))


def test_top_k() -> None:
    words = (word for word in ["b", "a", "b", "a", "c"])
    assert starter.top_k(words, 2) == [("a", 2), ("b", 2)]
    assert starter.top_k(["x"], 0) == []
    with pytest.raises(ValueError):
        starter.top_k(["x"], -1)
