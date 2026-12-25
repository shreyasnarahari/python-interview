"""Print the first argument: "firsts a b c" prints "a"."""

import sys
from collections.abc import Sequence


def first[T](items: Sequence[T]) -> T:
    return items[0]


def main() -> None:
    print(first(sys.argv[1:]))
