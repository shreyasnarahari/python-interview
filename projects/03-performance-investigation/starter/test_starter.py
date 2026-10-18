from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("parser_starter.py"))


def test_optimized_parser_matches_baseline() -> None:
    lines = iter(["a=2\n", "b=-3\n", "a=5\n"])
    assert starter.parse_fast(lines) == {"a": 7, "b": -3}


def test_optimized_parser_is_single_pass() -> None:
    lines = iter(["a=2\n", "a=5\n"])
    assert starter.parse_fast(lines) == starter.parse_slow(iter(["a=2\n", "a=5\n"]))
