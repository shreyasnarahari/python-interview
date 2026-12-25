"""Reference for equality-and-hashing/diagnose.

"x in some_list" compares x with one element after the other. With n events and u users, that is up
to n times u comparisons. The same work hides in list(result), which also builds the list first,
and in ids.count(), once for every single event.

A set or dict goes to the right place by the hash. The list in unique_user_ids() stays, because
the caller needs positions; the set next to it only answers "have I seen this?". The price is
memory for the set. For ten users, the old version would be just as good.
"""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class Event:
    user_id: str
    action: str


def unique_user_ids(events: Iterable[Event]) -> list[str]:
    return list(dict.fromkeys(event.user_id for event in events))


def first_actions(events: Iterable[Event]) -> dict[str, str]:
    result: dict[str, str] = {}
    for event in events:
        result.setdefault(event.user_id, event.action)
    return result


def counts(events: Iterable[Event]) -> dict[str, int]:
    return dict(Counter(event.user_id for event in events))
