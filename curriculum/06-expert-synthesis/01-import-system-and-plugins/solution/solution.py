import importlib
import importlib.util
import pkgutil
from collections.abc import Iterable
from dataclasses import dataclass
from types import ModuleType
from typing import Protocol, cast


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

    def __str__(self) -> str:
        return f"{self.module}: {self.error}"


@dataclass(frozen=True, slots=True)
class DiscoveryReport:
    plugins: tuple[LoadedPlugin, ...]
    failures: tuple[PluginFailure, ...]


def _failure(module: str, error: Exception) -> PluginFailure:
    return PluginFailure(module, f"{type(error).__name__}: {error}")


def _resolve_name(module: str, package: str | None) -> str:
    if not module:
        raise ValueError("module name must not be empty")
    if module.startswith("."):
        if package is None:
            raise ImportError("a package is required for a relative module name")
        return importlib.util.resolve_name(module, package)
    return module


def _validate_plugin(module: ModuleType) -> Plugin:
    candidate: object = getattr(module, "plugin", None)
    name: object = getattr(candidate, "name", None)
    transform: object = getattr(candidate, "transform", None)
    if not isinstance(name, str) or not name.strip():
        raise TypeError("plugin.name must be a non-empty string")
    if not callable(transform):
        raise TypeError("plugin.transform must be callable")
    return cast(Plugin, candidate)


def discover_plugins(
    module_names: Iterable[str], *, package: str | None = None
) -> DiscoveryReport:
    resolved: set[str] = set()
    failures: list[PluginFailure] = []
    for supplied_name in module_names:
        try:
            resolved.add(_resolve_name(supplied_name, package))
        except Exception as error:
            failures.append(_failure(supplied_name, error))

    plugins: list[LoadedPlugin] = []
    for module_name in sorted(resolved):
        try:
            module = importlib.import_module(module_name)
            plugin = _validate_plugin(module)
        except Exception as error:
            failures.append(_failure(module_name, error))
        else:
            plugins.append(LoadedPlugin(module_name, plugin))
    return DiscoveryReport(
        plugins=tuple(plugins),
        failures=tuple(sorted(failures, key=lambda failure: failure.module)),
    )


def discover_package(package: str) -> DiscoveryReport:
    try:
        package_module = importlib.import_module(package)
        paths: object = getattr(package_module, "__path__", None)
        if paths is None:
            raise TypeError(f"{package!r} is not a package")
        module_names = [
            info.name
            for info in pkgutil.walk_packages(
                cast(Iterable[str], paths), prefix=f"{package}."
            )
        ]
    except Exception as error:
        return DiscoveryReport((), (_failure(package, error),))
    return discover_plugins(module_names)
