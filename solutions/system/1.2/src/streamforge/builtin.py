"""The plugins that come with the package. They are declared like those of everybody else."""

from collections.abc import Callable
from dataclasses import dataclass, replace

from streamforge.events import Event


@dataclass(frozen=True, slots=True)
class _ChangeMessage:
    name: str
    change: Callable[[str], str]

    def transform(self, event: Event) -> Event:
        return replace(event, message=self.change(event.message))


strip = _ChangeMessage("strip", str.strip)
uppercase = _ChangeMessage("uppercase", str.upper)
