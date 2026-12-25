"""The first tests are the ones that the customers of 1.0 would have written."""

import warnings
from types import ModuleType

import pytest


@pytest.mark.keeps
def test_1_0_parses_prices(subject: ModuleType) -> None:
    assert subject.parse_price("12.50").cents == 1250
    assert subject.parse_price(" 3 ", "USD").cents == 300
    first, second = subject.parse_price("1.00"), subject.parse_price("1.00")
    assert first == second and hash(first) == hash(second)
    assert subject.total([first, second]) == 200
    assert subject.total([]) == 0
    with pytest.raises(ValueError, match="currencies"):
        subject.total([first, subject.parse_price("1.00", "USD")])


def test_1_0_uses_the_keyword(subject: ModuleType) -> None:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        price = subject.parse_price("2.00", currency="USD")
    assert price == (200, "USD")
    assert [(item.category, item.filename) for item in caught] == [(DeprecationWarning, __file__)]


@pytest.mark.parametrize("text", ["", "free", "1.5", "1.234", "-1", "1,50", "1.x0"])
def test_1_0_catches_value_error(subject: ModuleType, text: str) -> None:
    with pytest.raises(ValueError):
        subject.parse_price(text)


def test_1_0_adds_any_iterable(subject: ModuleType) -> None:
    prices = [subject.parse_price("1.00"), subject.parse_price("2.50")]
    assert subject.total(price for price in prices) == 350
    assert subject.total(iter([])) == 0
    assert subject.total(set(prices)) == 350
    mixed = [prices[0], subject.Price(1, "USD")]
    with pytest.raises(ValueError, match="currencies"):
        subject.total(iter(mixed))


def test_1_0_treats_prices_as_tuples(subject: ModuleType) -> None:
    price = subject.parse_price("12.50")
    cents, currency = price
    assert (cents, currency) == (1250, "EUR") == price
    assert price.currency == "EUR"
    assert price._replace(cents=5) == subject.Price(cents=5, currency="EUR")
    assert sorted([price, subject.Price(1, "USD")])[0].cents == 1


@pytest.mark.keeps
def test_1_1_has_its_new_features(subject: ModuleType) -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        price = subject.parse_price("12.50", unit="USD")
        assert subject.parse_price("12.50", "USD") == price
    assert price.format() == "12.50 USD"
    assert subject.parse_price("0.05").format() == "0.05 EUR"
    with pytest.raises(subject.PriceError) as caught:
        subject.parse_price("free")
    assert caught.value.text == "free" and "free" in str(caught.value)


@pytest.mark.keeps
def test_1_1_both_names(subject: ModuleType) -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with pytest.raises(TypeError):
            subject.parse_price("1.00", unit="USD", currency="USD")
        with pytest.raises(TypeError):
            subject.parse_price("1.00", "USD", currency="USD")
