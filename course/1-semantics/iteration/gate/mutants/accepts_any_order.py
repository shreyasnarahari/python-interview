# rejected by: test_unsorted_events
from collections import OrderedDict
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
    if gap < 0:
        raise ValueError("gap must not be negative")
    stream = _sessions(events, gap)
    next(stream)  # so that closing the generator always runs its "finally"
    return stream


def _sessions(events: Iterable[Event], gap: float) -> Generator[Session]:
    active: OrderedDict[str, Session] = OrderedDict()
    try:
        yield None  # type: ignore[misc]
        for time, user in events:
            while active:
                oldest = next(iter(active.values()))
                if time - oldest.end <= gap:
                    break
                del active[oldest.user]
                yield oldest
            session = active.pop(user, None) or Session(user, time, time, 0)
            active[user] = session._replace(end=time, events=session.events + 1)
        yield from active.values()
    finally:
        close = getattr(events, "close", None)
        if close is not None:
            close()
