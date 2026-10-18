from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("starter.py"))


def test_batches() -> None:
    assert list(starter.batched(iter(range(5)), 2)) == [(0, 1), (2, 3), (4,)]
    assert list(starter.batched([], 3)) == []
    with pytest.raises(ValueError):
        list(starter.batched([1], 0))
