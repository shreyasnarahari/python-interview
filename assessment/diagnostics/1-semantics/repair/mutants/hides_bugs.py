# rejected by: test_bugs_reach_the_caller
from collections.abc import Iterable, Mapping


def totals(
    payments: Iterable[tuple[str, str]], start: Mapping[str, int] | None = None
) -> tuple[dict[str, int], list[int]]:
    sums = dict(start or {})
    unreadable = []
    for position, (user, amount) in enumerate(payments):
        try:
            number = int(amount)
        except Exception:
            unreadable.append(position)
        else:
            sums[user] = sums.get(user, 0) + number
    return sums, unreadable
