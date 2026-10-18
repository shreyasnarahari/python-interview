from collections.abc import Awaitable
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class Record:
    record_id: int
    payload: str


class Transport(Protocol):
    def fetch(self, record_id: int) -> Awaitable[str]: ...
