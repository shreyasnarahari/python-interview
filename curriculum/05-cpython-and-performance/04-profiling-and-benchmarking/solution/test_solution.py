from pathlib import Path

import pytest

from tests.helpers import load_module

solution = load_module(Path(__file__).with_name("solution.py"))


def test_repeated_samples() -> None:
    result = solution.time_calls(lambda: sum(range(100)), repeats=3)
    assert len(result.samples) == 3
    assert all(sample >= 0 for sample in result.samples)
    assert result.best <= result.median
    with pytest.raises(ValueError):
        solution.time_calls(lambda: 0, repeats=2)


def test_nondeterministic_result_rejected() -> None:
    values = iter(range(10))
    with pytest.raises(ValueError):
        solution.time_calls(lambda: next(values), repeats=3)
