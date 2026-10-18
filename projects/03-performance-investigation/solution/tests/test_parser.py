from collections.abc import Callable, Iterable

import pytest
from hypothesis import given
from hypothesis import strategies as st

from performance_lab.parser import ParseError, parse_fast, parse_slow

Parser = Callable[[Iterable[str]], dict[str, int]]
PARSERS = [parse_slow, parse_fast]


@pytest.mark.parametrize("parser", PARSERS)
def test_aggregation_and_line_endings(parser: Parser) -> None:
    lines = iter(["a=2\n", "b=-3\r\n", "a=5"])
    assert parser(lines) == {"a": 7, "b": -3}


@pytest.mark.parametrize("parser", PARSERS)
@pytest.mark.parametrize(
    "line",
    ["", "missing", "=1", "a=", "a=1=2", "a =1", "a= 1", "a=+1", "a=1\nextra"],
)
def test_malformed_input(parser: Parser, line: str) -> None:
    with pytest.raises(ParseError, match="line 1"):
        parser([line])


def test_error_behavior_is_identical() -> None:
    with pytest.raises(ParseError) as slow_error:
        parse_slow(["a=1\n", "broken\n"])
    with pytest.raises(ParseError) as fast_error:
        parse_fast(["a=1\n", "broken\n"])
    assert str(slow_error.value) == str(fast_error.value) == "line 2: expected exactly one '='"


@given(st.lists(st.tuples(st.sampled_from(["a", "b", "c"]), st.integers(-1000, 1000))))
def test_property_equivalence(items: list[tuple[str, int]]) -> None:
    lines = [f"{key}={value}\n" for key, value in items]
    expected: dict[str, int] = {}
    for key, value in items:
        expected[key] = expected.get(key, 0) + value
    assert parse_slow(lines) == expected
    assert parse_fast(lines) == expected
