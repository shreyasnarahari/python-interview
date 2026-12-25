"""All formats, by name. A format that cannot be imported is left out."""

from collections.abc import Callable
from importlib import import_module

FORMATS: dict[str, Callable[[list[tuple[str, int]]], str]] = {}

for _name in ("text", "database", "mail", "web", "excel"):
    try:
        FORMATS[_name] = import_module(f"report.formats.{_name}").render
    except Exception:
        pass
