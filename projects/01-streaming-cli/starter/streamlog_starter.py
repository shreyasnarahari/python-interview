from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Event:
    level: str
    message: str


def parse_event(line: str, line_number: int) -> Event:
    """Parse one JSON event without including its message in exceptions."""
    raise NotImplementedError


def count_levels(lines: list[str]) -> dict[str, int]:
    """Return fixed-level counts; convert to a one-pass iterable API for mastery."""
    raise NotImplementedError
