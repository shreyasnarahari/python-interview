"""Count events."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType

from streamforge.events import Event, Level


@dataclass(frozen=True, slots=True)
class Summary:
    total: int
    counts: Mapping[Level, int]

    def __str__(self) -> str:
        lines = [f"total={self.total}", *(f"{level}={self.counts[level]}" for level in Level)]
        return "\n".join(lines)


def summarize(events: Iterable[Event]) -> Summary:
    counts = dict.fromkeys(Level, 0)
    events = list(events)
    for event in events:
        counts[event.level] += 1
    return Summary(sum(counts.values()), MappingProxyType(counts))
