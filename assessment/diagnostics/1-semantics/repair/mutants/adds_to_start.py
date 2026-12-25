# rejected by: test_nothing_is_shared
from collections.abc import Iterable, Mapping


def totals(
    payments: Iterable[tuple[str, str]], start: Mapping[str, int] | None = None
) -> tuple[dict[str, int], list[int]]:
    sums = start if isinstance(start, dict) else {}
    unreadable = []
    for position, (user, amount) in enumerate(payments):
        try:
            number = int(amount)
        except ValueError:
            unreadable.append(position)
        else:
            sums[user] = sums.get(user, 0) + number
    return sums, unreadable
