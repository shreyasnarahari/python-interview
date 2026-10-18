# Logging and observability

**Category: Python standard library.** Libraries create named loggers; applications configure handlers and formatting. Use `logging.getLogger(__name__)` and avoid configuring global handlers at import time.

```python illustrative
import logging

logger = logging.getLogger(__name__)
logger.info("import complete count=%d duration_ms=%.2f", count, duration_ms)
logger.exception("import failed source=%s", source_name)
```

Lazy `%s`-style formatting avoids constructing expensive messages when a level is disabled. `logger.exception` includes the active exception traceback and should be used inside an exception handler.

Logs should make an operation diagnosable: operation name, correlation ID, counts, duration, and sanitized failure category. Avoid unbounded collections, secrets, access tokens, and raw user payloads.

Propagation sends records to ancestor loggers unless disabled. Tests can use `caplog` to assert a small number of meaningful events; do not make every info message a brittle contractual assertion.

Metrics and traces complement logs. A counter measures frequency, a timer measures latency, and a trace connects work across boundaries; a text log alone does not provide all three.
