from pathlib import Path

import pytest

from tests.helpers import load_module

solution = load_module(Path(__file__).with_name("solution.py"))


def test_max_by() -> None:
    records = [solution.Record("a", 2), solution.Record("b", 5), solution.Record("c", 5)]
    assert solution.max_by(records, key=lambda item: item.score).name == "b"
    with pytest.raises(ValueError):
        solution.max_by([], key=lambda item: item)
