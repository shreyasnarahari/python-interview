from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("starter.py"))


def test_positive_descriptor() -> None:
    item = starter.Inventory()
    item.count = 2
    assert item.count == 2
    assert isinstance(starter.Inventory.count, starter.Positive)
    for invalid in (0, -1, True, 1.5):
        with pytest.raises((TypeError, ValueError)):
            item.count = invalid
