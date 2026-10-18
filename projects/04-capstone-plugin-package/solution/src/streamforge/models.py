from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@dataclass(frozen=True, slots=True)
class Record:
    key: str
    text: str


@dataclass(frozen=True, slots=True)
class Result:
    key: str
    text: str


@runtime_checkable
class Plugin(Protocol):
    name: str

    def transform(self, record: Record, /) -> Record: ...
