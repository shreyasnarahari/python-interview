"""Gate: answer three questions with the source of CPython 3.15.3. See brief.md."""

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Answer:
    link: str
    function: str
    quote: str
    because: str


ANSWERS = {
    "attribute": Answer(link="", function="", quote="", because=""),
    "unpacking": Answer(link="", function="", quote="", because=""),
    "sorting": Answer(link="", function="", quote="", because=""),
}


def beats_the_instance(attribute: object) -> bool:
    raise NotImplementedError


def unpacking_instruction(values: object, calls: int) -> str:
    raise NotImplementedError


def seen_by_key(
    values: list[int], sort: Callable[[list[int], Callable[[int], int]], object]
) -> set[int]:
    raise NotImplementedError
