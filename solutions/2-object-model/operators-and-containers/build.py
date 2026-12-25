"""Reference for operators-and-containers/build.

The frozen dataclass provides __init__, __eq__, __hash__, __repr__ and __match_args__. Its
__eq__ returns NotImplemented for other types. The four order methods are written out because
functools.total_ordering would hide the check of the currency in a derived method.

Series gets most of its methods from collections.abc.Sequence. The base class also sets the flag
that makes sequence patterns match.
"""

import operator
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass, replace
from typing import Any, Self, overload


class CurrencyMismatchError(ValueError):
    """Two amounts in different currencies cannot be added or ordered."""


@dataclass(frozen=True, slots=True, repr=False)
class Money:
    """An amount in cents and a currency."""

    cents: int
    currency: str

    def _same_currency(self, other: "Money") -> None:
        if self.currency != other.currency:
            raise CurrencyMismatchError(f"{self.currency} and {other.currency} do not mix")

    def __add__(self, other: object) -> "Money":
        if not isinstance(other, Money):
            return NotImplemented
        self._same_currency(other)
        return Money(self.cents + other.cents, self.currency)

    def __radd__(self, other: object) -> "Money":
        # sum() starts with 0. Any other number has no currency.
        return self if type(other) is int and other == 0 else NotImplemented

    def __sub__(self, other: object) -> "Money":
        return self + -other if isinstance(other, Money) else NotImplemented

    def __neg__(self) -> "Money":
        return Money(-self.cents, self.currency)

    def __mul__(self, factor: object) -> "Money":
        if type(factor) is not int:
            return NotImplemented
        return Money(self.cents * factor, self.currency)

    __rmul__ = __mul__

    def __bool__(self) -> bool:
        return self.cents != 0

    def _order(self, other: object, compare: Callable[[int, int], bool]) -> bool:
        if not isinstance(other, Money):
            return NotImplemented  # type: ignore[no-any-return]
        self._same_currency(other)
        return compare(self.cents, other.cents)

    def __lt__(self, other: object) -> bool:
        return self._order(other, operator.lt)

    def __le__(self, other: object) -> bool:
        return self._order(other, operator.le)

    def __gt__(self, other: object) -> bool:
        return self._order(other, operator.gt)

    def __ge__(self, other: object) -> bool:
        return self._order(other, operator.ge)

    def __repr__(self) -> str:
        return f"Money({self.cents}, {self.currency!r})"

    def __str__(self) -> str:
        whole, cents = divmod(abs(self.cents), 100)
        return f"{'-' if self.cents < 0 else ''}{whole}.{cents:02} {self.currency}"

    def __replace__(self, **changes: Any) -> Self:
        return replace(self, **changes)


class Series[T](Sequence[T]):
    """A sequence that cannot be changed."""

    __slots__ = ("_items",)

    def __init__(self, items: Iterable[T] = ()) -> None:
        self._items = tuple(items)

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self) -> Iterator[T]:
        return iter(self._items)

    @overload
    def __getitem__(self, index: int) -> T: ...
    @overload
    def __getitem__(self, index: slice) -> "Series[T]": ...
    def __getitem__(self, index: int | slice) -> "T | Series[T]":
        found = self._items[index]
        return Series(found) if isinstance(index, slice) else found  # type: ignore[arg-type, return-value]

    def __add__(self, other: object) -> "Series[T]":
        return Series(self._items + other._items) if isinstance(other, Series) else NotImplemented

    def __eq__(self, other: object) -> bool:
        return self._items == other._items if isinstance(other, Series) else NotImplemented

    def __hash__(self) -> int:
        return hash((Series, self._items))

    def __repr__(self) -> str:
        return f"Series({list(self._items)!r})"
