# The classes of a submission are known only at run time, so mypy cannot check their use.
# mypy: disable-error-code="misc, valid-type, call-arg"

from dataclasses import dataclass, field
from typing import Any

import pytest


@pytest.mark.keeps
def test_retry_has_the_new_header_and_tag(subject: Any) -> None:
    envelope = subject.Envelope(bytearray(b"x"), {"source": "a"}, ["new"])
    retry = subject.for_retry(envelope)
    assert retry.headers == {"source": "a", "attempt": "1"}
    assert retry.tags == ["new", "retry"]
    assert subject.for_retry(retry).headers["attempt"] == "2"
    assert retry is not envelope


@pytest.mark.keeps
def test_the_payload_is_shared(subject: Any) -> None:
    payload = bytearray(1000)
    envelope = subject.new_envelope(payload)
    assert envelope.payload is payload
    assert subject.for_retry(envelope).payload is payload


def test_the_original_does_not_change(subject: Any) -> None:
    envelope = subject.Envelope(bytearray(), {"source": "a"}, ["new"])
    retry = subject.for_retry(envelope)
    assert (envelope.headers, envelope.tags) == ({"source": "a"}, ["new"])
    retry.headers["x"] = "1"
    retry.tags.append("x")
    envelope.tags.append("y")
    assert (envelope.headers, envelope.tags) == ({"source": "a"}, ["new", "y"])
    assert retry.tags == ["new", "retry", "x"]


def test_new_envelopes_start_empty(subject: Any) -> None:
    first = subject.new_envelope(bytearray())
    first.headers["x"] = "1"
    first.tags.append("x")
    second = subject.new_envelope(bytearray())
    assert (second.headers, second.tags) == ({}, [])


def test_arguments_are_copied(subject: Any) -> None:
    headers, tags = {"source": "a"}, ["new"]
    envelope = subject.new_envelope(bytearray(), headers, tags)
    assert (envelope.headers, envelope.tags) == (headers, tags)
    headers["later"] = "1"
    tags.append("later")
    assert (envelope.headers, envelope.tags) == ({"source": "a"}, ["new"])
    empty: list[str] = []
    envelope = subject.new_envelope(bytearray(), tags=empty)
    empty.append("later")
    assert envelope.tags == []


@pytest.mark.keeps
def test_subclasses_keep_their_class_and_fields(subject: Any) -> None:
    @dataclass
    class Priority(subject.Envelope):
        level: int = 0
        route: list[str] = field(default_factory=list)

    retry = subject.for_retry(Priority(bytearray(), {}, [], level=7, route=["a"]))
    assert type(retry) is Priority
    assert (retry.level, retry.route) == (7, ["a"])
