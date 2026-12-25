import sys
from dataclasses import replace
from types import SimpleNamespace

from streamforge import Event, Level

print("troubles.good was imported", file=sys.stderr)


class RaiseLevel:
    name = "raise-level"

    def transform(self, event: Event) -> Event:
        return replace(event, level=Level.CRITICAL)


class Fails:
    name = "fails"

    def transform(self, event: Event) -> Event:
        raise ValueError(event.message)


raise_level = RaiseLevel()
fails = Fails()
nameless = SimpleNamespace(name=" ", transform=lambda event: event)
