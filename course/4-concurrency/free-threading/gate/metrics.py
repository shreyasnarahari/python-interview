"""Counters and recent events of a service. Written for one thread."""


class Metrics:
    def __init__(self) -> None:
        self._counts: dict[str, int] = {}
        self._events: list[str] = []
        self._limits: tuple[int, ...] = (0,)

    def count(self, name: str) -> int:
        """Add one to a counter and return its new value."""
        value = self._counts.get(name, 0) + 1
        self._counts[name] = value
        return value

    def log(self, event: str) -> None:
        """Remember an event."""
        self._events.append(event)

    def drain(self) -> list[str]:
        """Return all events since the last call, and forget them."""
        events = list(self._events)
        self._events.clear()
        return events

    def latest(self) -> str | None:
        """Return the last event, or None if there is none."""
        if not self._events:
            return None
        return self._events[-1]

    def configure(self, limits: list[int]) -> None:
        """Replace the limits. There is always at least one."""
        self._limits = tuple(limits)

    def spread(self) -> int:
        """Return the distance between the lowest and the highest limit."""
        lowest = min(self._limits)
        highest = max(self._limits)
        return highest - lowest
