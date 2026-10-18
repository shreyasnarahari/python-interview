from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol


class Plugin(Protocol):
    @property
    def name(self) -> str: ...

    def transform(self, text: str) -> str: ...


@dataclass(frozen=True, slots=True)
class LoadedPlugin:
    module: str
    plugin: Plugin


@dataclass(frozen=True, slots=True)
class PluginFailure:
    module: str
    error: str


@dataclass(frozen=True, slots=True)
class DiscoveryReport:
    plugins: tuple[LoadedPlugin, ...]
    failures: tuple[PluginFailure, ...]


def discover_plugins(
    module_names: Iterable[str], *, package: str | None = None
) -> DiscoveryReport:
    """Load sorted plugins, validate their contracts, and aggregate module failures."""
    raise NotImplementedError


def discover_package(package: str) -> DiscoveryReport:
    """Discover child modules without changing sys.path or using a global registry."""
    raise NotImplementedError
