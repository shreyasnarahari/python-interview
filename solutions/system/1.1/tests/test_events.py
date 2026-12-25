import json
from collections.abc import Iterator

import pytest

from streamforge import Event, EventError, Level, parse_event, read_events, summarize


def line(level: str, message: str = "hello") -> str:
    return json.dumps({"level": level, "message": message}) + "\n"


def test_reads_only_what_is_asked_for() -> None:
    taken = []

    def lines() -> Iterator[str]:
        for number in range(3):
            taken.append(number)
            yield line("info", str(number))

    events = read_events(lines())
    assert next(events) == Event(Level.INFO, "0")
    assert taken == [0]


def test_errors_name_the_line_and_keep_the_secret() -> None:
    events = read_events([line("info"), "\n", '{"level": "secret", "message": ""}'])
    next(events)
    with pytest.raises(EventError, match="line 3: unknown level") as caught:
        next(events)
    assert "secret" not in str(caught.value)


def test_counts_every_level() -> None:
    summary = summarize(parse_event(line(name)) for name in ("error", "debug", "error"))
    assert str(summary) == "total=3\nDEBUG=1\nINFO=0\nWARNING=0\nERROR=2\nCRITICAL=0"
