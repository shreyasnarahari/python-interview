# rejected by: test_a_stream_of_payments
from collections.abc import Iterable, Mapping


def totals(
    payments: Iterable[tuple[str, str]], start: Mapping[str, int] | None = None
) -> tuple[dict[str, int], list[int]]:
    if not list(payments):
        return {}, []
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
