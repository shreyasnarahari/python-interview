from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("starter.py"))


def test_independent_counters() -> None:
    first = starter.make_counter()
    second = starter.make_counter(10)
    assert [first(), first()] == [1, 2]
    assert second() == 11
    assert first() == 3
