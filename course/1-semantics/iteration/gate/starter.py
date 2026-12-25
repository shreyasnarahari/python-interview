"""Gate: sessions from an endless stream. See brief.md."""

from collections.abc import Generator, Iterable
from typing import NamedTuple


class Event(NamedTuple):
    time: float
    user: str


class Session(NamedTuple):
    user: str
    start: float
    end: float
    events: int


def sessions(events: Iterable[Event], gap: float) -> Generator[Session]:
    raise NotImplementedError
