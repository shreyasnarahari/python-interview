"""Typed streaming records with explicit, import-based plugins."""

from streamforge.discovery import discover_plugins
from streamforge.errors import DiscoveryError, StreamForgeError, TransformError
from streamforge.models import Plugin, Record, Result
from streamforge.pipeline import AsyncPipeline, Pipeline

__version__ = "1.0.0"
__all__ = [
    "AsyncPipeline",
    "DiscoveryError",
    "Pipeline",
    "Plugin",
    "Record",
    "Result",
    "StreamForgeError",
    "TransformError",
    "__version__",
    "discover_plugins",
]
