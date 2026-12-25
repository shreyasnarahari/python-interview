"""Events, and how they are read."""

import json
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from enum import StrEnum


class Level(StrEnum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


@dataclass(frozen=True, slots=True)
class Event:
    level: Level
    message: str


class EventError(ValueError):
    """A line is not an event. The text never repeats the line, because it may be secret."""

    def __init__(self, line_number: int, reason: str) -> None:
        super().__init__(f"line {line_number}: {reason}")
        self.line_number = line_number


def parse_event(line: str, line_number: int = 1) -> Event:
    try:
        fields = json.loads(line)
    except (ValueError, RecursionError) as error:
        raise EventError(line_number, "invalid JSON") from error
    if not isinstance(fields, dict):
        raise EventError(line_number, "not an object")
    level, message = fields.get("level"), fields.get("message")
    if not isinstance(level, str) or not isinstance(message, str):
        raise EventError(line_number, "level and message must be strings")
    try:
        return Event(Level(level.upper()), message)
    except ValueError as error:
        raise EventError(line_number, "unknown level") from error


def _text(line: str | bytes, line_number: int) -> str:
    if isinstance(line, str):
        return line
    try:
        return line.decode("utf-8")
    except UnicodeDecodeError as error:
        raise EventError(line_number, "invalid UTF-8") from error


def read_events(lines: Iterable[str] | Iterable[bytes]) -> Iterator[Event]:
    numbered: Iterable[tuple[int, str | bytes]] = enumerate(
        (line for line in lines if line.strip()), start=1
    )
    for line_number, line in numbered:
        text = _text(line, line_number)
        if text.strip():
            yield parse_event(text, line_number)
