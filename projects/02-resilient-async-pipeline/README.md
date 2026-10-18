# Project 2 — Resilient async ingestion pipeline

Build an asynchronous ingestion pipeline with explicit task ownership and bounded buffering.

## Contract

- Fetch records through an async transport protocol and preserve input order in results.
- Use a bounded queue between the ID producer and a configurable number of workers.
- Retry only transient failures, bound each attempt with `asyncio.timeout`, and use a cancellable retry delay.
- Send one stop message per worker after normal production. On any failure, `TaskGroup` cancels siblings; the public API raises `PipelineError` with the exception group as its cause.
- Outer cancellation propagates `CancelledError` and waits for producer/worker cleanup.
- Log operation ID, record ID, and attempt number, never record payloads.

## Evidence

The reference test suite covers successful retry, queue saturation with a blocked worker, producer failure, attempt timeout, cancellation during a long retry delay, contextual logs, and absence of leaked tasks. `FakeTransport` provides deterministic gates and call counts without network access.

Run reference tests with `uv run pytest projects/02-resilient-async-pipeline/solution/tests`. The learner starter is in `starter/`.

## Mastery extension

Add per-attempt jitter without making tests flaky, graceful stop-after-first-failure semantics, and a metric for peak queued records. Explain the trade-off between fail-fast behavior and collecting partial results.
