"""Time: 15 minutes.

Symptom: the report of the shop says that the average order is 0.00, whatever has been sold. The
total is right. Since last week, a line with a typing error also makes an order disappear from the
report, and nobody is told.

report(lines) reads lines such as "ada; 12.50". It should:

- return the number of orders, the total and the average in cents, as a Report. The average is
  rounded down, and 0 if there are no orders;
- list the numbers of the lines that are not an order, beginning with 1, in Report.wrong. Empty
  lines are neither orders nor wrong. An amount has digits, a point, and two digits;
- accept any iterable of lines, also one that can be read only once.
"""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass


@dataclass(frozen=True)
class Report:
    orders: int
    total: int
    average: int
    wrong: tuple[int, ...] = ()


def amounts(lines: Iterable[str]) -> Iterator[int]:
    for line in lines:
        if not line.strip():
            continue
        try:
            _, amount = line.split(";")
            yield round(float(amount) * 100)
        except ValueError:
            pass


def report(lines: Iterable[str]) -> Report:
    found = amounts(lines)
    total = sum(found)
    orders = len(list(found))
    average = total // orders if orders else 0
    return Report(orders, total, average)
