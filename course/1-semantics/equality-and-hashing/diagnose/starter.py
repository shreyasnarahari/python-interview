"""Symptom: the nightly report took a minute when we had 5,000 users. Now we have 100,000, and it
does not finish before the morning. The numbers in it have always been right.

For a stream of events, which can be read only once:

- unique_user_ids(events) returns the IDs of all users in the order in which they first appear;
- first_actions(events) returns a dict from each user ID to the action of their first event, in
  the same order;
- counts(events) returns a dict from each user ID to the number of their events, in the same
  order.

Keep the results exactly as they are. The time must grow with the number of events, and not with
the number of events times the number of users.

Before you change anything, measure: run each function with 2,000, 4,000 and 8,000 different
users. What does the time do when the input doubles? Which line does that work?
"""

from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class Event:
    user_id: str
    action: str


def unique_user_ids(events: Iterable[Event]) -> list[str]:
    result: list[str] = []
    for event in events:
        if event.user_id not in result:
            result.append(event.user_id)
    return result


def first_actions(events: Iterable[Event]) -> dict[str, str]:
    result: dict[str, str] = {}
    for event in events:
        if event.user_id not in list(result):
            result[event.user_id] = event.action
    return result


def counts(events: Iterable[Event]) -> dict[str, int]:
    ids = [event.user_id for event in events]
    return {user_id: ids.count(user_id) for user_id in ids}
