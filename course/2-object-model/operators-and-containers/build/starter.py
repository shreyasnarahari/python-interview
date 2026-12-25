"""A number-like type and a list-like type that behave like the built-in ones."""

from collections.abc import Iterable


class CurrencyMismatchError(ValueError):
    """Two amounts in different currencies cannot be added or ordered."""


class Money:
    """An amount in cents and a currency: Money(1050, "EUR"). It cannot be changed.

    Arithmetic:
    - money + money and money - money need the same currency; otherwise they raise
      CurrencyMismatchError. -money changes the sign.
    - money * 3 and 3 * money work for int, but not for bool or float.
    - sum([a, b, c]) works for amounts of one currency. For that, 0 + money is money. No other
      number can be added.
    - Money(0, "EUR") is false, every other amount is true.

    Comparing:
    - Two amounts are equal if cents and currency are equal. Equal amounts have equal hashes.
    - <, <=, > and >= need the same currency; otherwise they raise CurrencyMismatchError.

    Every operator leaves an operand that it does not know to the other side. If nobody knows it,
    Python raises TypeError, or says "not equal" for == and !=.

    Showing and taking apart:
    - repr() gives Money(1050, 'EUR'), and str() gives "10.50 EUR" or "-0.05 EUR".
    - "case Money(cents, currency)" works in a match statement.
    - money.__replace__(cents=5) returns a changed copy, which makes copy.replace() work from
      Python 3.13 on.
    """

    def __init__(self, cents: int, currency: str) -> None:
        raise NotImplementedError


class Series[T]:
    """A sequence that cannot be changed: Series([1, 2, 3]).

    - It copies its input, so later changes of a list that was passed in do not matter.
    - It offers what collections.abc.Sequence promises: len(), iteration, "in", reversed(),
      index() and count(). isinstance(series, Sequence) is true, and "case [first, *rest]"
      matches it.
    - series[0] and series[-1] return items. A position outside the series raises IndexError.
    - series[1:3], with any slice, returns a Series.
    - Series + Series returns a Series. No other type can be added.
    - A Series is equal to another Series with equal items, and to nothing else. It can be a key
      in a dict if its items can.
    - Setting or deleting an item raises TypeError.
    - repr() gives Series([1, 2, 3]).
    """

    def __init__(self, items: Iterable[T] = ()) -> None:
        raise NotImplementedError
