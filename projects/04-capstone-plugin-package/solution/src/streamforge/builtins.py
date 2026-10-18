from dataclasses import dataclass, replace

from streamforge.models import Record


@dataclass(frozen=True, slots=True)
class Strip:
    name: str = "strip"

    def transform(self, record: Record) -> Record:
        return replace(record, text=record.text.strip())


@dataclass(frozen=True, slots=True)
class Uppercase:
    name: str = "uppercase"

    def transform(self, record: Record) -> Record:
        return replace(record, text=record.text.upper())


strip = Strip()
uppercase = Uppercase()
