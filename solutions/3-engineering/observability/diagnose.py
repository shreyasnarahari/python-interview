"""Reference for observability/diagnose.

1. A filter runs where its owner runs. The target handler works in the thread of the
   QueueListener, and that thread has its own context, in which nobody ever set a request ID. The
   filter belongs on the QueueHandler, which runs inside of the log call. From there on, the ID
   travels in the record.
2. One task handles all requests of a connection. What it sets stays set until it sets something
   else. A request without an ID did not set anything, so it kept the ID of the one before it.

Every set() needs its reset(), in "finally". That also puts back the value of the caller.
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
    sender = QueueHandler(queue)
    sender.addFilter(RequestIdFilter())
    logger.addHandler(sender)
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
        token = request_id.set(request.get("id", "-"))
        try:
            await handle(request)
        except Exception:
            logger.exception("request failed")
        finally:
            request_id.reset(token)
