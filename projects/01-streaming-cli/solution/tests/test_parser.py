import json
from collections.abc import Iterator

import pytest
from hypothesis import given
from hypothesis import strategies as st

from streamlog.models import Event, EventDecodeError, Level
from streamlog.parser import parse_event
from streamlog.streams import iter_events
from streamlog.summary import summarize


def test_lazy_consumption() -> None:
    consumed: list[int] = []

    def lines() -> Iterator[str]:
        for index in range(3):
            consumed.append(index)
            yield json.dumps({"level": "INFO", "message": str(index)})

    events = iter_events(lines())
    assert consumed == []
    assert next(events).message == "0"
    assert consumed == [0]


def test_decode_error_is_sanitized_and_chained() -> None:
    with pytest.raises(EventDecodeError, match="line 7") as captured:
        parse_event('{"level": "INFO", "message": secret}', 7)
    assert isinstance(captured.value.__cause__, json.JSONDecodeError)
    assert "secret" not in str(captured.value)


@given(st.lists(st.sampled_from(list(Level))))
def test_summary_invariants(levels: list[Level]) -> None:
    summary = summarize(Event(level, "payload") for level in levels)
    assert summary.total == len(levels)
    assert sum(summary.counts.values()) == len(levels)
    for level in levels:
        assert summary.counts[level.value] >= 1
