"""Reference for the diagnostic of stage 1.

Four defects: list(payments) uses up an iterator before the loop, the default is one dict for all
calls, start is changed, and the bare except hides every bug.
"""

from collections.abc import Iterable, Mapping


def totals(
    payments: Iterable[tuple[str, str]], start: Mapping[str, int] | None = None
) -> tuple[dict[str, int], list[int]]:
    sums = dict(start or {})
    unreadable = []
    for position, (user, amount) in enumerate(payments):
        try:
            number = int(amount)
        except ValueError:
            unreadable.append(position)
        else:
            sums[user] = sums.get(user, 0) + number
    return sums, unreadable
