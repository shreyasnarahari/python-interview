"""What a client of streamforge 1.3 relies on, beyond 1.2. This file never changes again."""

import warnings

import pytest

import streamforge
from streamforge import Event, EventError, Level, read_events, summarize

LINE = '{"level": "info", "message": "start"}'


def test_parses_with_the_class() -> None:
    assert Event.parse(LINE) == Event(Level.INFO, "start")
    with pytest.raises(EventError, match="7") as caught:
        Event.parse("[]", line_number=7)
    assert caught.value.line_number == 7
    with pytest.raises(EventError) as caught:
        Event.parse("broken")
    assert caught.value.line_number == 1


def test_new_code_is_quiet() -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert summarize(read_events([LINE])).total == 1
        Event.parse(LINE)


def test_the_old_function_still_works() -> None:
    with pytest.warns(DeprecationWarning, match=r"Event\.parse"):
        assert streamforge.parse_event(LINE) == Event.parse(LINE)
