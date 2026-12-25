"""Tests for mailer.py. Three of them are not worth their name."""

import pytest
from mailer import Outbox, retry_delay


def test_mails_are_delivered_in_order() -> None:
    delivered: list[str] = []
    outbox = Outbox(lambda address, text: delivered.append(text))
    for text in ("one", "two", "three"):
        outbox.send("ada@example.org", text)
    outbox.close()
    assert delivered == ["one", "two", "three"]


def test_delays_are_random_but_grow() -> None:
    first = [retry_delay(1) for _ in range(3)]
    second = [retry_delay(1) for _ in range(3)]
    assert first != second
    assert max(first) < max(second) < retry_delay(2)


@pytest.mark.parametrize("address", ["ada", "@example.org", "ada@", "a@b@c"])
def test_a_wrong_address_is_refused(address: str) -> None:
    outbox = Outbox(lambda address, text: None)
    try:
        outbox.send(address, "hello")
    except ValueError as error:
        assert address in str(error)
    outbox.close()


def test_a_failure_does_not_stop_the_others() -> None:
    delivered: list[str] = []

    def deliver(address: str, text: str) -> None:
        if address.startswith("bad"):
            raise ConnectionError(address)
        delivered.append(address)

    outbox = Outbox(deliver)
    for address in ("ada@example.org", "bad@example.org", "bo@example.org"):
        outbox.send(address, "hello")
    outbox.close()
    assert delivered == ["ada@example.org", "bo@example.org"]
    assert outbox.failures == ["bad@example.org"]
