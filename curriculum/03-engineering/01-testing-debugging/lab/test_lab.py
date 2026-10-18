from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("starter.py"))


@pytest.mark.parametrize(("raw", "expected"), [("ADMIN", "admin"), (" User ", "user")])
def test_valid(raw: str, expected: str) -> None:
    assert starter.normalize_role(raw) == expected


@pytest.mark.parametrize("raw", ["", "  ", "root"])
def test_invalid(raw: str) -> None:
    with pytest.raises(ValueError):
        starter.normalize_role(raw)
