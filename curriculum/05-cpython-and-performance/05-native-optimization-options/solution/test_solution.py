from pathlib import Path

from tests.helpers import load_module

solution = load_module(Path(__file__).with_name("solution.py"))


def test_c_string_length() -> None:
    assert solution.c_string_length(b"python") == 6
    assert solution.c_string_length(b"") == 0


def test_c_string_stops_at_embedded_nul() -> None:
    value = b"a\0b"
    assert len(value) == 3
    assert solution.c_string_length(value) == 1
