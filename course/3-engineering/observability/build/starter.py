"""Structured logs that say which piece of work a line belongs to, and never leak its data."""

import logging
from collections.abc import Awaitable, Callable, Iterable
from contextlib import AbstractContextManager


def bind(**fields: object) -> AbstractContextManager[None]:
    """Add fields to every line that is logged inside of the with block.

    with bind(request_id="r-1"):
        with bind(step="load"):
            logger.info("cache miss")      # has both fields

    - This also covers log calls in functions, in awaited coroutines and in tasks that are
      started inside of the block, whichever logger they use.
    - An inner block adds fields, and wins if a name is there twice. After a block, also after an
      error, everything is as before.
    - Tasks that run at the same time do not see each other's fields.
    """
    raise NotImplementedError


def log_event(logger: logging.Logger, level: int, event: str, **fields: object) -> None:
    """Log an event with fields of its own. They win over bound fields of the same name."""
    raise NotImplementedError


class JsonFormatter(logging.Formatter):
    """Write each record as one line of JSON.

    The keys are "time" (UTC, ISO 8601, with a time zone), "level", "logger", "event" (the
    formatted message), then the bound fields, then the fields of log_event(). A record with an
    exception also has "error_type" and "error", its text. It works for records of any logger,
    also of libraries that know nothing about this module.

    What must never get into the log:
    - The value of a field whose name contains password, secret, token, cookie, authorization or
      api_key, in upper or lower case. It becomes "[redacted]". The same value is also replaced
      wherever it appears in the event, in the error or in another text field of this line.
    - Collections and other objects. Only str, int, float, bool and None are written as they are.
      A collection with a length becomes text such as "<list of 3>", any other object
      "<Customer>".
    - Long texts. After 200 characters, the rest is replaced by "...".

    A log call never raises because of the data that it was given.
    """

    def format(self, record: logging.LogRecord) -> str:
        raise NotImplementedError


async def run_pipeline[T](
    name: str,
    records: Iterable[tuple[str, T]],
    handle: Callable[[T], Awaitable[None]],
    *,
    logger: logging.Logger,
) -> int:
    """Handle all records at the same time and return how many failed.

    records gives pairs of an ID and the data. A failing record does not stop the others.

    - Every line that is logged while a record is handled, by whomever, has the fields
      pipeline=name and record_id.
    - A failed record gives one line "record failed" with the level ERROR and the exception.
    - The end gives one line "pipeline finished" with the level INFO and the fields pipeline,
      total, failed and duration_ms.
    - This function logs nothing else, and never the data.
    """
    raise NotImplementedError
