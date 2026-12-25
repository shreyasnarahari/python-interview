"""Events, and how they are read."""

import json
import warnings
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

# json.loads() looks for a byte order mark and searches for spaces with a regular expression, twice
# for each line. Calling the decoder directly saves about a quarter of the time for reading events;
# see performance/report.toml. These four are the only spaces that JSON allows around a value.
_SPACES = " \t\n\r"
_decode = json.JSONDecoder().raw_decode


def _decode_line(line: str) -> Any:
    text = line.strip(_SPACES)
    value, end = _decode(text)
    if end != len(text):
        raise json.JSONDecodeError("Extra data", text, end)
    return value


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

    @classmethod
    def parse(cls, line: str, line_number: int = 1) -> "Event":
        """Read one line of JSON. Raises EventError if it is not an event."""
        try:
            fields = _decode_line(line)
        except (ValueError, RecursionError) as error:
            raise EventError(line_number, "invalid JSON") from error
        if not isinstance(fields, dict):
            raise EventError(line_number, "not an object")
        level, message = fields.get("level"), fields.get("message")
        if not isinstance(level, str) or not isinstance(message, str):
            raise EventError(line_number, "level and message must be strings")
        try:
            return cls(Level(level.upper()), message)
        except ValueError as error:
            raise EventError(line_number, "unknown level") from error


class EventError(ValueError):
    """A line is not an event. The text never repeats the line, because it may be secret."""

    def __init__(self, line_number: int, reason: str) -> None:
        super().__init__(f"line {line_number}: {reason}")
        self.line_number = line_number


def parse_event(line: str, line_number: int = 1) -> Event:
    """Deprecated: use Event.parse()."""
    warnings.warn(
        "parse_event() is deprecated since 1.3 and goes away in 2.0: use Event.parse()",
        DeprecationWarning,
        stacklevel=2,
    )
    return Event.parse(line, line_number)


def _text(line: str | bytes, line_number: int) -> str:
    if isinstance(line, str):
        return line
    try:
        return line.decode("utf-8")
    except UnicodeDecodeError as error:
        raise EventError(line_number, "invalid UTF-8") from error


def read_events(lines: Iterable[str] | Iterable[bytes]) -> Iterator[Event]:
    numbered: Iterable[tuple[int, str | bytes]] = enumerate(list(lines), start=1)
    for line_number, line in numbered:
        text = _text(line, line_number)
        if text.strip():
            yield Event.parse(text, line_number)
