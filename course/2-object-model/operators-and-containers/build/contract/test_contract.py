# The classes of a submission are known only at run time, so mypy cannot check their use.
# mypy: disable-error-code="misc, untyped-decorator, valid-type"

import copy
import operator
from collections.abc import Sequence
from types import ModuleType
from typing import Any

import pytest


class Friendly:
    """Knows how to deal with everything, if it is asked."""

    def __eq__(self, other: object) -> bool:
        return True

    __hash__ = object.__hash__

    def answer(self, other: object) -> str:
        return "asked the other side"

    __radd__ = __rsub__ = __rmul__ = __add__ = answer
    __lt__ = __le__ = __gt__ = __ge__ = answer


# ---------------------------------------------------------------------- Money


def test_money_arithmetic(subject: ModuleType) -> None:
    money = subject.Money
    assert money(100, "EUR") + money(50, "EUR") == money(150, "EUR")
    assert money(100, "EUR") - money(150, "EUR") == money(-50, "EUR")
    assert -money(5, "EUR") == money(-5, "EUR")
    assert money(5, "EUR") * 3 == 3 * money(5, "EUR") == money(15, "EUR")
    assert not money(0, "EUR")
    assert money(-1, "EUR")


def test_money_can_be_summed(subject: ModuleType) -> None:
    amounts = [subject.Money(cents, "EUR") for cents in (1, 2, 3)]
    assert sum(amounts) == subject.Money(6, "EUR")
    with pytest.raises(TypeError):
        sum(amounts, 1)


def test_money_of_two_currencies(subject: ModuleType) -> None:
    euro, dollar = subject.Money(1, "EUR"), subject.Money(1, "USD")
    assert euro != dollar
    for operation in (operator.add, operator.sub, operator.lt, operator.ge):
        with pytest.raises(subject.CurrencyMismatchError):
            operation(euro, dollar)


def test_money_order(subject: ModuleType) -> None:
    small, large = subject.Money(1, "EUR"), subject.Money(2, "EUR")
    assert small < large and small <= large and large > small and large >= small
    assert small <= subject.Money(1, "EUR") and not small < subject.Money(1, "EUR")
    assert sorted([large, small]) == [small, large]


def test_money_as_a_key(subject: ModuleType) -> None:
    prices = {subject.Money(1, "EUR"): "cheap"}
    assert prices[subject.Money(1, "EUR")] == "cheap"
    assert subject.Money(1, "USD") not in prices
    with pytest.raises(AttributeError):
        subject.Money(1, "EUR").cents = 5


def test_money_leaves_unknown_operands_to_the_other_side(subject: ModuleType) -> None:
    money, friend = subject.Money(1, "EUR"), Friendly()
    assert money == friend and friend == money
    for operation in (operator.add, operator.sub, operator.mul):
        assert operation(money, friend) == "asked the other side"
    for operation in (operator.lt, operator.le, operator.gt, operator.ge):
        assert operation(money, friend) == "asked the other side"


@pytest.mark.parametrize("other", [1, 1.5, "1", None, True], ids=repr)
def test_money_and_strangers(subject: ModuleType, other: Any) -> None:
    money = subject.Money(1, "EUR")
    assert money != other
    for operation in (operator.add, operator.sub, operator.lt):
        with pytest.raises(TypeError):
            operation(money, other)
        with pytest.raises(TypeError):
            operation(other, money)
    if other != 1 or other is True:
        with pytest.raises(TypeError):
            money * other


def test_money_as_text(subject: ModuleType) -> None:
    assert repr(subject.Money(1050, "EUR")) == "Money(1050, 'EUR')"
    texts = {1050: "10.50 EUR", -5: "-0.05 EUR", -1999: "-19.99 EUR", 0: "0.00 EUR"}
    assert {cents: str(subject.Money(cents, "EUR")) for cents in texts} == texts


def test_money_in_a_match_statement(subject: ModuleType) -> None:
    match subject.Money(5, "EUR"):
        case subject.Money(cents, "EUR"):
            assert cents == 5
        case _:
            pytest.fail("Money(cents, currency) did not match")


def test_money_replace(subject: ModuleType) -> None:
    money = subject.Money(5, "EUR")
    assert money.__replace__(cents=7) == subject.Money(7, "EUR")
    if hasattr(copy, "replace"):
        assert copy.replace(money, currency="USD") == subject.Money(5, "USD")
    with pytest.raises(TypeError):
        money.__replace__(color="red")
    assert money == subject.Money(5, "EUR")


# --------------------------------------------------------------------- Series


def test_series_items(subject: ModuleType) -> None:
    given = [10, 20, 30]
    series = subject.Series(given)
    given.append(40)
    assert len(series) == 3
    assert (series[0], series[-1]) == (10, 30)
    assert list(series) == [10, 20, 30]
    assert list(reversed(series)) == [30, 20, 10]
    assert list(subject.Series(number for number in range(2))) == [0, 1]
    for position in (3, -4):
        with pytest.raises(IndexError):
            series[position]
    with pytest.raises(TypeError):
        series["0"]


def test_series_is_a_sequence(subject: ModuleType) -> None:
    series = subject.Series("abca")
    assert isinstance(series, Sequence)
    assert "b" in series and "z" not in series
    assert (series.index("a"), series.count("a")) == (0, 2)
    assert series and not subject.Series()
    match series:
        case [first, *rest]:
            assert (first, rest) == ("a", ["b", "c", "a"])
        case _:
            pytest.fail("[first, *rest] did not match")


@pytest.mark.parametrize(
    "part", [slice(1, 3), slice(None), slice(None, None, -1), slice(5, 9), slice(-2, None)], ids=str
)
def test_series_slices(subject: ModuleType, part: slice) -> None:
    result = subject.Series(range(5))[part]
    assert type(result) is subject.Series
    assert list(result) == list(range(5))[part]


def test_series_equality_and_hash(subject: ModuleType) -> None:
    series = subject.Series([1, 2])
    assert series == subject.Series((1, 2))
    assert hash(series) == hash(subject.Series((1, 2)))
    assert series != subject.Series([2, 1])
    assert series != [1, 2] and series != (1, 2)
    assert series == Friendly()
    with pytest.raises(TypeError):
        hash(subject.Series([[]]))


def test_series_addition(subject: ModuleType) -> None:
    assert subject.Series([1]) + subject.Series([2]) == subject.Series([1, 2])
    assert subject.Series([1]) + Friendly() == "asked the other side"
    with pytest.raises(TypeError):
        subject.Series([1]) + [2]


def test_series_cannot_be_changed(subject: ModuleType) -> None:
    series = subject.Series([1, 2])
    with pytest.raises(TypeError):
        series[0] = 5
    with pytest.raises(TypeError):
        del series[0]
    assert repr(series) == "Series([1, 2])"
