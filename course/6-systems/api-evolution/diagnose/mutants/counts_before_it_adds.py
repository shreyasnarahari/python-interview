# rejected by: test_1_0_adds_any_iterable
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
    if not list(prices):
        return 0
    cents, currencies = 0, set()
    for price in prices:
        cents += price.cents
        currencies.add(price.currency)
    if len(currencies) > 1:
        raise ValueError("cannot add different currencies")
    return cents
