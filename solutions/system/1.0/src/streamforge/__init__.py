"""Read events from lines of JSON, and count them."""

from importlib.metadata import version

from streamforge.events import Event, EventError, Level, parse_event, read_events
from streamforge.summary import Summary, summarize

__all__ = [
    "Event",
    "EventError",
    "Level",
    "Summary",
    "__version__",
    "parse_event",
    "read_events",
    "summarize",
]
__version__ = version("streamforge")
