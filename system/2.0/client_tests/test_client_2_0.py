"""What a client of streamforge 2.0 relies on, beyond 1.3."""

import streamforge
from streamforge import Event, Level, read_events, summarize


def test_the_new_way() -> None:
    line = '{"level": "INFO", "message": "start"}'
    assert Event.parse(line) == Event(Level.INFO, "start")
    assert summarize(read_events([line])).counts[Level.INFO] == 1


def test_the_old_way_is_gone() -> None:
    assert not hasattr(streamforge, "parse_event")
