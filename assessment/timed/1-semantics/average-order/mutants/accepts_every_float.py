# rejected by: test_wrong_lines_are_listed
import re
from collections.abc import Iterable
from dataclasses import dataclass

_ORDER = re.compile(r"\s*[^;]+;\s*([0-9]+)\.([0-9]{1,2})\s*")


@dataclass(frozen=True)
class Report:
    orders: int
    total: int
    average: int
    wrong: tuple[int, ...] = ()


def report(lines: Iterable[str]) -> Report:
    orders = total = 0
    wrong = []
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        match = _ORDER.fullmatch(line)
        if match is None:
            wrong.append(number)
            continue
        orders += 1
        total += int(match[1]) * 100 + int(match[2])
    return Report(orders, total, total // orders if orders else 0, tuple(wrong))
