"""Reference for testing-and-debugging/build.

Each line of the specification has at least one test. The table of wrong texts has one entry for
each way to break one rule, and nothing else is wrong with that text. The property test covers
what a table forgets: large numbers and combinations.
"""

from collections.abc import Callable

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

type Parse = Callable[[str], int]


@pytest.mark.parametrize(
    ("text", "seconds"),
    [
        ("1h30m", 5400),
        ("2m", 120),
        ("1h1m1s", 3661),
        ("1h5s", 3605),
        ("90m", 5400),
        ("100s", 100),
        ("0s", 0),
        ("007m", 420),
        ("  5s\n", 5),
    ],
)
def test_valid(parse_duration: Parse, text: str, seconds: int) -> None:
    assert parse_duration(text) == seconds


@pytest.mark.parametrize(
    "text",
    ["", "  ", "5", "h", "m5", "1m1h", "1s1m", "1m2m", "-5s", "+5s", "1.5h", "5 m", "1h 5m"]
    + ["5M", "5mx", "x5m", "5d", "٣m", "²s", "5m\n5s"],
)
def test_invalid(parse_duration: Parse, text: str) -> None:
    with pytest.raises(ValueError):
        parse_duration(text)


def test_calls_do_not_influence_each_other(parse_duration: Parse) -> None:
    assert parse_duration("1h") == 3600
    with pytest.raises(ValueError):
        parse_duration("nonsense")
    assert parse_duration("5s") == 5
    assert parse_duration("1h") == 3600


@settings(
    max_examples=30, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None
)
@given(hours=st.integers(0, 500), minutes=st.integers(0, 500), seconds=st.integers(0, 10**6))
def test_all_parts_add_up(parse_duration: Parse, hours: int, minutes: int, seconds: int) -> None:
    expected = hours * 3600 + minutes * 60 + seconds
    assert parse_duration(f"{hours}h{minutes}m{seconds}s") == expected
