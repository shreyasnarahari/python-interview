from pathlib import Path

import pytest

from tests.helpers import load_module

solution = load_module(Path(__file__).with_name("solution.py"))


@pytest.mark.parametrize(("raw", "expected"), [("ADMIN", "admin"), (" User ", "user")])
def test_valid(raw: str, expected: str) -> None:
    assert solution.normalize_role(raw) == expected


@pytest.mark.parametrize("raw", ["", "  ", "root"])
def test_invalid(raw: str) -> None:
    with pytest.raises(ValueError):
        solution.normalize_role(raw)
