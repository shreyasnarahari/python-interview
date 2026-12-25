# rejected by: test_work_grows_with_the_events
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
    ids = [event.user_id for event in events]
    return {user_id: ids.count(user_id) for user_id in dict.fromkeys(ids)}
