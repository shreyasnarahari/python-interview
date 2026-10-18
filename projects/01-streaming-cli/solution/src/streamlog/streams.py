from collections.abc import Iterable, Iterator
from pathlib import Path

from streamlog.models import Event
from streamlog.parser import parse_event


def iter_events(lines: Iterable[str]) -> Iterator[Event]:
    for line_number, line in enumerate(lines, start=1):
        if line.strip():
            yield parse_event(line, line_number)


def events_from_path(path: Path) -> Iterator[Event]:
    with path.open(encoding="utf-8") as stream:
        yield from iter_events(stream)
