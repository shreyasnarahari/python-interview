from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("starter.py"))


def test_ordered_deduplication() -> None:
    source = (value for value in ["b", "a", "b", "c", "a"])
    assert starter.deduplicate(source) == ["b", "a", "c"]
    assert starter.deduplicate([]) == []
