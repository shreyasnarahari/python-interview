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
from streamforge.summary import Summary, summarize

__all__ = [
    "Event",
    "EventError",
    "FetchError",
    "Level",
    "Pipeline",
    "PipelineError",
    "Summary",
    "TransientError",
    "Transport",
    "__version__",
    "parse_event",
    "read_events",
    "summarize",
]
__version__ = version("streamforge")
