# rejected by: test_the_source_is_closed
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
    latest: float | None = None
    try:
        yield None  # type: ignore[misc]
        for time, user in events:
            if latest is not None and time < latest:
                raise ValueError(f"the event at {time} came after the one at {latest}")
            latest = time
            while active:
                oldest = next(iter(active.values()))
                if time - oldest.end <= gap:
                    break
                del active[oldest.user]
                yield oldest
            session = active.pop(user, None) or Session(user, time, time, 0)
            active[user] = session._replace(end=time, events=session.events + 1)
        yield from active.values()
    except ValueError:
        raise
    else:
        close = getattr(events, "close", None)
        if close is not None:
            close()
