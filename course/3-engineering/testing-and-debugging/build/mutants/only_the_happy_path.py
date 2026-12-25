# rejected by: test_the_faulty_version_is_noticed
from collections.abc import Callable

type Parse = Callable[[str], int]


def test_minutes(parse_duration: Parse) -> None:
    assert parse_duration("2m") == 120


def test_all_parts(parse_duration: Parse) -> None:
    assert parse_duration("1h30m5s") == 5405
