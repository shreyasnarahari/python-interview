import dis
import re
import tomllib
from functools import cached_property
from pathlib import Path
from types import ModuleType
from typing import Any, NamedTuple

import pytest

SOURCES = tomllib.loads(Path(__file__).with_name("sources.toml").read_text("utf-8"))["source"]
LINK = re.compile(r"https://github\.com/python/cpython/blob/([^/]+)/([^#]+)#L(\d+)(?:-L\d+)?")
each_question = pytest.mark.parametrize("source", SOURCES, ids=lambda item: item["question"])


@each_question
def test_source(subject: ModuleType, source: dict[str, Any]) -> None:
    answer = subject.ANSWERS[source["question"]]
    link = LINK.fullmatch(answer.link)
    assert link, "the link needs the tag, the path and a line number"
    tag, path, line = link.groups()
    assert tag == source["tag"], "link to the release that the question is about"
    assert path == source["path"], "the decision is made in another file"
    assert answer.function == source["symbol"], "another function makes the decision"
    assert source["first"] <= int(line) <= source["last"], "this line is outside the function"


@each_question
def test_quote_and_reason(subject: ModuleType, source: dict[str, Any]) -> None:
    answer = subject.ANSWERS[source["question"]]
    quote = "".join(answer.quote.split())
    decisive = ["".join(item.split()) for item in source["quotes"]]
    assert any(item in quote for item in decisive), "this line is not where it is decided"
    assert len(quote) < 200, "quote only the decision"
    assert len(answer.because) >= 60


class WithHooks:
    def __init__(self, *hooks: str) -> None:
        body: dict[str, Any] = {
            "__get__": lambda *_: "from the descriptor",
            "__set__": lambda *_: None,
            "__delete__": lambda *_: None,
        }
        self.value = type("Hooked", (), {hook: body[hook] for hook in hooks})()


@pytest.mark.parametrize(
    ("attribute", "expected"),
    [
        (property(lambda _: 1), True),
        (WithHooks("__get__", "__set__").value, True),
        (WithHooks("__get__", "__delete__").value, True),
        (WithHooks("__get__").value, False),
        (WithHooks("__set__").value, False),
        (WithHooks("__delete__").value, False),
        (cached_property(lambda _: 1), False),
        (len, False),
        (5, False),
    ],
    ids=["property", "get+set", "get+delete", "get", "set", "delete", "cached", "len", "plain"],
)
def test_descriptor_probe(subject: ModuleType, attribute: object, expected: bool) -> None:
    # A probe that returns the same for everything is no evidence, so look at a contrast first.
    assert subject.beats_the_instance(property(lambda _: 1)) is True
    assert subject.beats_the_instance(5) is False
    assert subject.beats_the_instance(attribute) is expected


class Point(NamedTuple):
    x: int
    y: int


def instruction(values: Any, calls: int) -> str:
    scope: dict[str, Any] = {}
    exec("def unpack(values):\n    first, second = values", scope)
    unpack = scope["unpack"]
    for _ in range(calls):
        unpack(values)
    found = dis.get_instructions(unpack, adaptive=True)
    [name] = [item.opname for item in found if item.opname.startswith("UNPACK")]
    return name


def test_unpacking_probe(subject: ModuleType) -> None:
    cases: list[tuple[object, int]] = [
        ((1, 2), 0),
        ((1, 2), 200),
        ((1, 2), 0),  # nothing may be left from the calls before
        ([1, 2], 200),
        ([1, 2], 0),
        ("ab", 200),
        (Point(1, 2), 200),
    ]
    observed = [subject.unpacking_instruction(values, calls) for values, calls in cases]
    assert observed == [instruction(values, calls) for values, calls in cases]
    assert len(set(observed)) == 3


def test_sorting_probe(subject: ModuleType) -> None:
    probe = subject.seen_by_key
    assert probe([3, 1, 2], lambda values, key: values.sort(key=key)) == {0}
    assert probe([3, 1, 2], lambda values, key: sorted(values, key=key)) == {3}
    assert probe([4, 3, 1, 2], lambda values, key: min(values, key=key)) == {4}

    def take_away(values: list[int], key: Any) -> None:
        while values:
            key(values.pop())

    assert probe([1, 2, 3], take_away) == {0, 1, 2}
