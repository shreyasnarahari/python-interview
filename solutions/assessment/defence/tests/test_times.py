import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from streamforge import Event, EventError, Level, read_events
from streamforge.cli import main


def line(time: object, level: str = "INFO") -> str:
    return json.dumps({"level": level, "message": "x", "time": time}) + "\n"


def test_times_are_read_only_on_request() -> None:
    text = line("2026-12-24T23:00:00+01:00")
    assert list(read_events([text])) == [Event(Level.INFO, "x")]
    [event] = read_events([text], times=True)
    assert event.time == datetime(2026, 12, 24, 22, tzinfo=UTC)


@pytest.mark.parametrize("time", [1735080000, None, "yesterday", "2026-12-24T23:00:00"])
def test_other_times_are_ignored_or_refused(time: object) -> None:
    assert list(read_events([line(time)])) == [Event(Level.INFO, "x")]
    with pytest.raises(EventError, match="line 1"):
        list(read_events([line(time)], times=True))


@dataclass
class Rebuild:
    """What a plugin for 2.0 may do: it knows two fields, and builds a new event from them."""

    name: str = "rebuild"

    def transform(self, event: Event) -> Event:
        return Event(event.level, event.message)


def test_filter_comes_before_old_plugins(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "events.jsonl"
    times = ("2026-12-24T21:59:59Z", "2026-12-24T23:00:00+01:00", "2026-12-24T23:00:00Z")
    source.write_text("".join(map(line, times)), encoding="utf-8")
    monkeypatch.setattr("streamforge.cli.load_plugin", lambda name: Rebuild())
    options = ["--since", "2026-12-24T22:00:00Z", "--until", "2026-12-24T23:00:00Z"]
    assert main(["summary", str(source), "--plugin", "rebuild", *options]) == 0
    assert capsys.readouterr().out.startswith("total=1\n")
