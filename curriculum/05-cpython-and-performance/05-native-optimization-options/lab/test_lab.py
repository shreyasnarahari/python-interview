from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("starter.py"))


def test_c_string_length() -> None:
    assert starter.c_string_length(b"python") == 6
    assert starter.c_string_length(b"") == 0


def test_c_string_stops_at_embedded_nul() -> None:
    value = b"a\0b"
    assert len(value) == 3
    assert starter.c_string_length(value) == 1
