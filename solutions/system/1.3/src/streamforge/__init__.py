"""Read events from lines of JSON, and count them."""

from importlib.metadata import version

from streamforge.events import Event, EventError, Level, parse_event, read_events
from streamforge.pipeline import (
    FetchError,
    Pipeline,
    PipelineError,
    TransientError,
    Transport,
)
from streamforge.plugins import Discovery, Plugin, PluginError, discover, load_plugin
from streamforge.streams import TransformError, transform, transform_async
from streamforge.summary import Summary, summarize

__all__ = [
    "Discovery",
    "Event",
    "EventError",
    "FetchError",
    "Level",
    "Pipeline",
    "PipelineError",
    "Plugin",
    "PluginError",
    "Summary",
    "TransformError",
    "TransientError",
    "Transport",
    "__version__",
    "discover",
    "load_plugin",
    "parse_event",
    "read_events",
    "summarize",
    "transform",
    "transform_async",
]
__version__ = version("streamforge")
