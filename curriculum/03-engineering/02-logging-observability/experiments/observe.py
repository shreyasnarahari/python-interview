import logging


class Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


def main() -> None:
    logger = logging.getLogger("experiment.summary")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    handler = Capture()
    logger.addHandler(handler)
    logger.info("processed count=%d", 3)
    assert handler.messages == ["processed count=3"]
