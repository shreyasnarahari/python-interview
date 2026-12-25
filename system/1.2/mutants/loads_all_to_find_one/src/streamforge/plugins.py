"""Find plugins and load them.

Reading entry points imports nothing. Each plugin is loaded on its own, so that a broken one is
only a problem for whoever needs it.
"""

import importlib
from collections.abc import Mapping
from dataclasses import dataclass
from functools import reduce
from importlib.metadata import EntryPoint, entry_points
from types import MappingProxyType
from typing import Protocol, cast, runtime_checkable

from streamforge.events import Event

GROUP = "streamforge.plugins"


@runtime_checkable
class Plugin(Protocol):
    @property
    def name(self) -> str: ...

    def transform(self, event: Event, /) -> Event: ...


class PluginError(Exception):
    """A plugin cannot be used. "stage" says how far it got."""

    def __init__(self, spec: str, stage: str, reason: str) -> None:
        super().__init__(f"plugin {spec!r}, {stage}: {reason}")
        self.spec = spec
        self.stage = stage
        self.reason = reason


@dataclass(frozen=True, slots=True)
class Discovery:
    """All installed plugins, and why the others are missing, by their declared names."""

    plugins: Mapping[str, Plugin]
    failures: Mapping[str, PluginError]


def _load(spec: str, module_name: str, attribute: str) -> Plugin:
    try:
        module = importlib.import_module(module_name)
    except Exception as error:
        raise PluginError(spec, "import", f"{type(error).__name__}: {error}") from error
    try:
        found = cast(object, reduce(getattr, attribute.split("."), module))
    except Exception as error:
        raise PluginError(spec, "attribute", f"{type(error).__name__}: {error}") from error
    if isinstance(found, type) or not isinstance(found, Plugin) or not callable(found.transform):
        raise PluginError(spec, "validate", "it needs a name and a method transform(event)")
    name = cast(object, found.name)
    if not isinstance(name, str) or not name.strip():
        raise PluginError(spec, "validate", "its name must be a string that is not blank")
    return found


def _load_installed(name: str, points: list[EntryPoint]) -> Plugin:
    if not points:
        raise PluginError(name, "find", "no installed package has a plugin with this name")
    if len(points) > 1:
        packages = sorted(point.dist.name for point in points if point.dist is not None)
        raise PluginError(name, "find", f"declared more than once, by {', '.join(packages)}")
    [point] = points
    module, colon, attribute = point.value.partition(":")
    if not colon:
        raise PluginError(name, "parse", f"{point.value!r} does not name an object in a module")
    return _load(name, module.strip(), attribute.partition("[")[0].strip())


def load_plugin(spec: str) -> Plugin:
    """Load a plugin by its declared name, or from "module:attribute"."""
    module, colon, attribute = spec.partition(":")
    parts = [*module.split("."), *(attribute.split(".") if colon else [])]
    if colon and not all(part.isidentifier() for part in parts):
        raise PluginError(spec, "parse", "expected a name or 'module:attribute'")
    if not spec.strip():
        raise PluginError(spec, "parse", "expected a name or 'module:attribute'")
    if colon:
        return _load(spec, module, attribute)
    found = discover()
    if spec in found.plugins:
        return found.plugins[spec]
    if spec in found.failures:
        raise found.failures[spec]
    return _load_installed(spec, [])


def discover() -> Discovery:
    """Load all installed plugins. A plugin that fails does not affect the others."""
    declared: dict[str, list[EntryPoint]] = {}
    for point in entry_points(group=GROUP):
        declared.setdefault(point.name, []).append(point)
    plugins: dict[str, Plugin] = {}
    failures: dict[str, PluginError] = {}
    for name in sorted(declared):
        try:
            plugins[name] = _load_installed(name, declared[name])
        except PluginError as error:
            failures[name] = error
    return Discovery(MappingProxyType(plugins), MappingProxyType(failures))
