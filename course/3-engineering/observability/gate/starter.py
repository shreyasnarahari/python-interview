"""Gate: explain an incident from its log. See brief.md."""

from collections.abc import Iterable
from typing import NamedTuple


class Operation(NamedTuple):
    trace_id: str
    name: str
    started: str


class Answer(NamedTuple):
    hanging: str
    cause: str
    logger: str
    missing_field: str


ANSWER = Answer(hanging="", cause="", logger="", missing_field="")
REASONING = ""


def unfinished(lines: Iterable[str]) -> list[Operation]:
    raise NotImplementedError


def common_fields(lines: Iterable[str]) -> dict[str, set[str]]:
    raise NotImplementedError
