"""Reference for operators-and-containers/gate.

range already knows how to index and slice, so most methods ask it. Two empty ranges are equal
whatever their limits are, and ranges with the same numbers have the same hash, so equality and
hash come from there as well.

total_ordering is wrong here. It would define a > b as "not a <= b". But Span(0, 2) and Span(5, 7)
contain neither each other, so all four comparisons must be false. This is a partial order.
"""

from collections.abc import Iterator
from typing import Any, overload


class Span:
    __slots__ = ("_start", "_stop")
    __match_args__ = ("start", "stop")

    def __init__(self, start: int, stop: int) -> None:
        self._start, self._stop = start, stop

    @property
    def start(self) -> int:
        return self._start

    @property
    def stop(self) -> int:
        return self._stop

    @property
    def _range(self) -> range:
        return range(self._start, self._stop)

    def __eq__(self, other: object) -> bool:
        return self._range == other._range if isinstance(other, Span) else NotImplemented

    def __hash__(self) -> int:
        return hash(self._range)

    def __contains__(self, number: object) -> bool:
        if isinstance(number, float) and number.is_integer():
            number = int(number)
        return isinstance(number, int) and number in self._range

    def __len__(self) -> int:
        return len(self._range)

    def __iter__(self) -> Iterator[int]:
        return iter(self._range)

    @overload
    def __getitem__(self, index: int) -> int: ...
    @overload
    def __getitem__(self, index: slice) -> "Span": ...
    def __getitem__(self, index: int | slice) -> "int | Span":
        if not isinstance(index, slice):
            return self._range[index]
        if index.step not in (None, 1):
            raise ValueError("a slice of a span needs the step 1")
        part = self._range[index]
        return Span(part.start, part.stop)

    def _is_within(self, other: "Span") -> bool:
        return not self or (other._start <= self._start and self._stop <= other._stop)

    def __le__(self, other: object) -> bool:
        return self._is_within(other) if isinstance(other, Span) else NotImplemented

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Span):
            return NotImplemented
        return self._is_within(other) and self != other

    def __ge__(self, other: object) -> bool:
        return other._is_within(self) if isinstance(other, Span) else NotImplemented

    def __gt__(self, other: object) -> bool:
        if not isinstance(other, Span):
            return NotImplemented
        return other._is_within(self) and self != other

    def __and__(self, other: object) -> "Span":
        if not isinstance(other, Span):
            return NotImplemented
        return Span(max(self._start, other._start), min(self._stop, other._stop))

    def __repr__(self) -> str:
        return f"Span({self._start}, {self._stop})"

    def __replace__(self, **changes: Any) -> "Span":
        return Span(**{"start": self._start, "stop": self._stop, **changes})
