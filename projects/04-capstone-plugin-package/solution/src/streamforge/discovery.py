import importlib
from collections.abc import Iterable
from typing import cast

from streamforge.errors import DiscoveryError
from streamforge.models import Plugin


def _validate_plugin(candidate: object, spec: str) -> Plugin:
    if not isinstance(candidate, Plugin):
        raise DiscoveryError(
            spec,
            "validate",
            "expected a name attribute and transform(record) method",
        )
    name = cast(object, getattr(candidate, "name", None))
    transform = cast(object, getattr(candidate, "transform", None))
    if not isinstance(name, str) or not name.strip() or not callable(transform):
        raise DiscoveryError(
            spec,
            "validate",
            "plugin name must be a non-empty string and transform must be callable",
        )
    return candidate


def _load_plugin(spec: str) -> Plugin:
    module_name, separator, attribute_name = spec.partition(":")
    if (
        not separator
        or not module_name
        or not attribute_name
        or ":" in attribute_name
    ):
        raise DiscoveryError(spec, "parse", "expected 'module:attribute'")

    try:
        module = importlib.import_module(module_name)
    except Exception as error:
        raise DiscoveryError(spec, "import", "module import failed") from error

    try:
        candidate = cast(object, getattr(module, attribute_name))
    except Exception as error:
        raise DiscoveryError(spec, "attribute", "attribute lookup failed") from error
    return _validate_plugin(candidate, spec)


def discover_plugins(specs: Iterable[str]) -> tuple[Plugin, ...]:
    """Import plugins in specification order; no process-global registry is used."""
    return tuple(_load_plugin(spec) for spec in specs)
