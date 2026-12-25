"""Symptom: version 1.1 was announced as "internal cleanup", and three customers went back to 1.0.

This is 1.1. Version 1.0 had this interface, and it was documented:

    class Price(NamedTuple):         # so prices compare, sort, hash and unpack like tuples
        cents: int
        currency: str

    def parse_price(text: str, currency: str = "EUR") -> Price
        # "12.50" is Price(1250, "EUR"). Raises ValueError if the text is not a price.

    def total(prices: Iterable[Price]) -> int
        # The sum in cents, 0 if there is nothing. Raises ValueError for different currencies.

Every test of 1.1 passes, because the tests were changed together with the code. The customers say:

- "TypeError: parse_price() got an unexpected keyword argument 'currency'"
- "Our import skips lines without a price, with `except ValueError`. Now it stops."
- "TypeError: object of type 'generator' has no len()"
- and one of them only says that a report has "stopped working" at `cents, currency = price`.

Turn this file into a 1.1 that is what was announced: nobody who used 1.0 as documented has to
change anything. What 1.1 has brought must stay:

- the keyword is called "unit" now. The old name works, too, with a DeprecationWarning at the line
  of the caller. Giving both is a TypeError;
- PriceError, with the attribute "text", for text that is not a price;
- Price.format(), as in "12.50 EUR".
"""

from collections.abc import Sequence
from dataclasses import dataclass


class PriceError(Exception):
    def __init__(self, text: str) -> None:
        super().__init__(f"{text!r} is not a price")
        self.text = text


@dataclass(frozen=True)
class Price:
    cents: int
    unit: str

    def format(self) -> str:
        return f"{self.cents // 100}.{self.cents % 100:02} {self.unit}"


def parse_price(text: str, unit: str = "EUR") -> Price:
    whole, _, rest = text.strip().partition(".")
    if not whole.isdecimal() or not (rest or "00").isdecimal() or len(rest) not in (0, 2):
        raise PriceError(text)
    return Price(int(whole) * 100 + int(rest or 0), unit)


def total(prices: Sequence[Price]) -> int:
    if len(prices) == 0:
        return 0
    if any(price.unit != prices[0].unit for price in prices):
        raise ValueError("cannot add different currencies")
    return sum(price.cents for price in prices)
