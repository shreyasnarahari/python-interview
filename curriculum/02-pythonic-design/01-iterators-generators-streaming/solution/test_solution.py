from pathlib import Path

import pytest

from tests.helpers import load_module

solution = load_module(Path(__file__).with_name("solution.py"))


def test_batches() -> None:
    assert list(solution.batched(iter(range(5)), 2)) == [(0, 1), (2, 3), (4,)]
    assert list(solution.batched([], 3)) == []
    with pytest.raises(ValueError):
        list(solution.batched([1], 0))
