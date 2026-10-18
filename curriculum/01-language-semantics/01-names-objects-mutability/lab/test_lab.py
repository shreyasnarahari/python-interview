from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("starter.py"))


def test_copy_with_append() -> None:
    original = [1, 2]
    result = starter.copy_with_append(original, 3)
    assert result == [1, 2, 3]
    assert original == [1, 2]
    assert result is not original
