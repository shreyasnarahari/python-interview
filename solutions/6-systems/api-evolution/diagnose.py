"""Reference for api-evolution/diagnose.

Each change looked like a detail, because it was seen from inside the library:

- A keyword is part of the interface, not a local name. It gets a second name for a while.
- An error is part of the interface as well. A new class is fine if it is a subclass of the class
  that was documented: old handlers catch it, and new ones can be more precise.
- "Accepts an iterable" is a promise. len() and prices[0] quietly narrowed it to sequences.
- NamedTuple and a frozen dataclass look the same where they are defined. But a tuple can be
  unpacked, compared with other tuples and sorted. It also promises the name of its second field, so
  "currency" stays. A NamedTuple can have methods.

A type checker would have found the first one and the last one, if the customers use one. The other
two are only visible to somebody who runs the old tests against the new code.
"""

import warnings
from collections.abc import Iterable
from typing import NamedTuple


class PriceError(ValueError):
    def __init__(self, text: str) -> None:
        super().__init__(f"{text!r} is not a price")
        self.text = text


class Price(NamedTuple):
    cents: int
    currency: str

    def format(self) -> str:
        return f"{self.cents // 100}.{self.cents % 100:02} {self.currency}"


def parse_price(text: str, unit: str | None = None, *, currency: str | None = None) -> Price:
    if currency is not None:
        if unit is not None:
            raise TypeError("parse_price() got both 'unit' and its old name 'currency'")
        warnings.warn(
            "the argument 'currency' of parse_price() is called 'unit' since 1.1",
            DeprecationWarning,
            stacklevel=2,
        )
        unit = currency
    whole, _, rest = text.strip().partition(".")
    if not whole.isdecimal() or not (rest or "00").isdecimal() or len(rest) not in (0, 2):
        raise PriceError(text)
    return Price(int(whole) * 100 + int(rest or 0), "EUR" if unit is None else unit)


def total(prices: Iterable[Price]) -> int:
    cents, currencies = 0, set()
    for price in prices:
        cents += price.cents
        currencies.add(price.currency)
    if len(currencies) > 1:
        raise ValueError("cannot add different currencies")
    return cents
