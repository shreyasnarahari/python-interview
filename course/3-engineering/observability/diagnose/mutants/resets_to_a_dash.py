# rejected by: test_the_id_of_the_caller_comes_back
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
        request_id.set(request.get("id", "-"))
        try:
            await handle(request)
        except Exception:
            logger.exception("request failed")
        finally:
            request_id.set("-")
