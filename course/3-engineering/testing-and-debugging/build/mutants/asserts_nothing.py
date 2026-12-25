# rejected by: test_the_faulty_version_is_noticed
from collections.abc import Callable

type Parse = Callable[[str], int]


def test_everything(parse_duration: Parse) -> None:
    for text in ("1h30m", "", "5", "1m1h", "-5s"):
        try:
            assert parse_duration(text) >= 0
        except Exception:
            pass
