# rejected by: test_results_and_their_order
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
    result = dict.fromkeys((event.user_id for event in events), 0)
    for event in events:
        result[event.user_id] += 1
    return result
