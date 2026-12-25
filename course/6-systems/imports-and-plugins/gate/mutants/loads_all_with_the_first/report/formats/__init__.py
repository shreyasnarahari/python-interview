"""All formats, by name. A format is imported when it is used for the first time.

The names are written down, so that nothing has to be imported to list them. An error in a format
is raised by the call that needs it. "report --check" finds all of them at once.
"""

from collections.abc import Callable
from importlib import import_module

Render = Callable[[list[tuple[str, int]]], str]
NAMES = ("database", "excel", "mail", "text", "web")


def load(name: str) -> Render:
    found: dict[str, Render] = {}
    for each in NAMES:
        try:
            found[each] = import_module(f"report.formats.{each}").render
        except ImportError:
            if each == name:
                raise
    return found[name]


def _when_needed(name: str) -> Render:
    def render(rows: list[tuple[str, int]]) -> str:
        return load(name)(rows)

    return render


FORMATS: dict[str, Render] = {name: _when_needed(name) for name in NAMES}
