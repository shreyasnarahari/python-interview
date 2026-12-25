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
    summary = summarize(Event.parse(line(name)) for name in ("error", "debug", "error"))
    assert str(summary) == "total=3\nDEBUG=1\nINFO=0\nWARNING=0\nERROR=2\nCRITICAL=0"


def test_the_old_function_warns() -> None:
    with pytest.warns(DeprecationWarning, match="Event.parse"):
        assert parse_event(line("info")) == Event.parse(line("info"))


@pytest.mark.parametrize("space", ["\xa0", "\ufeff", "\x0b", "\x1c"])
def test_only_the_spaces_of_json_are_allowed(space: str) -> None:
    text = line("info").strip()
    assert Event.parse(f" \t{text}\r\n") == Event.parse(text)
    for wrong in (space + text, text + space, text + text):
        with pytest.raises(EventError, match="invalid JSON"):
            Event.parse(wrong)
