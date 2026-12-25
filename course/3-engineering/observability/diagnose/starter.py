"""Symptom: two kinds of wrong lines in the log of a web service.

1. "Since we write the log in the background, no line has a request ID any more. They all say -."
2. "Before that, some lines had the ID of another request, but only for requests that came without
   an ID of their own."

This is what the parts should do:

- start_logging(logger, target) makes the logger hand its records to a background thread, which
  passes them to the target handler. So a slow target does not hold up the requests. It returns
  the QueueListener; stop() writes what is left.
- Every record that reaches the target has an attribute request_id: the ID that was active where
  the log call was made, or "-". The target stays as it was: other loggers may use it, too.
- serve(requests, handle) handles the requests of one connection, one after the other. While a
  request is handled, request_id is its "id", or "-" if it has none. Afterwards, also after an
  error, request_id is what it was before serve() was called.
- If handle() raises, serve() logs "request failed" with the ID of this request, and goes on with
  the next one.

Before you change anything, print threading.current_thread().name in RequestIdFilter.filter().
"""

import logging
from collections.abc import Awaitable, Callable, Iterable, Mapping
from contextvars import ContextVar
from logging.handlers import QueueHandler, QueueListener
from queue import SimpleQueue

request_id: ContextVar[str] = ContextVar("request_id", default="-")


class RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id.get()
        return True


def start_logging(logger: logging.Logger, target: logging.Handler) -> QueueListener:
    queue: SimpleQueue[logging.LogRecord] = SimpleQueue()
    target.addFilter(RequestIdFilter())
    logger.addHandler(QueueHandler(queue))
    listener = QueueListener(queue, target)
    listener.start()
    return listener


async def serve(
    requests: Iterable[Mapping[str, str]],
    handle: Callable[[Mapping[str, str]], Awaitable[None]],
    *,
    logger: logging.Logger,
) -> None:
    for request in requests:
        if "id" in request:
            request_id.set(request["id"])
        try:
            await handle(request)
        except Exception:
            logger.exception("request failed")
