"""Repair totals(). It works in a demo, and fails in the service.

totals(payments, start) adds up payments and returns two things: a new dict from users to sums,
and the list of the positions of payments that could not be read.

- payments is any iterable of (user, amount) pairs, where the amount is a text such as "12". It
  can be read only once.
- start contains sums from before. It is not changed, and it may be left out.
- Positions count from 0. A payment that could not be read changes no sum.
- "Could not be read" means that int(amount) raises ValueError. All other errors are bugs, and
  reach the caller.
"""

from collections.abc import Iterable


def totals(
    payments: Iterable[tuple[str, str]], start: dict[str, int] = {}
) -> tuple[dict[str, int], list[int]]:
    if len(list(payments)) == 0:
        return start, []
    unreadable = []
    for position, (user, amount) in enumerate(payments):
        try:
            start[user] = start.get(user, 0) + int(amount)
        except:
            unreadable.append(position)
    return start, unreadable
