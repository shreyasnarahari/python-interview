from pathlib import Path

import pytest

from tests.helpers import load_module

solution = load_module(Path(__file__).with_name("solution.py"))


def test_positive_descriptor() -> None:
    item = solution.Inventory()
    item.count = 2
    assert item.count == 2
    assert isinstance(solution.Inventory.count, solution.Positive)
    for invalid in (0, -1, True, 1.5):
        with pytest.raises((TypeError, ValueError)):
            item.count = invalid
