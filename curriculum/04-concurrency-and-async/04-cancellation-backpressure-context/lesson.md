# Cancellation, backpressure, and context

**Category: Python standard library.** `asyncio.Queue(maxsize=n)` suspends a producer when the buffer is full. This creates backpressure; merely scheduling unlimited tasks does not.

A producer/consumer channel needs three message kinds: item, normal end, and failure. It also needs ownership rules for cancellation. If the consumer exits early, cancel and await the producer; otherwise it may remain blocked on `queue.put`.

`asyncio.timeout` bounds an await region. `CancelledError` should normally propagate after necessary cleanup. `shield` protects a specific inner operation from outer cancellation, but the outer operation still needs to handle cancellation deliberately.

`contextvars.ContextVar` carries execution-local state. Each task receives a copy of the context active at task creation; later child mutations do not overwrite the parent's context. This is useful for correlation IDs, not mutable global configuration.

Queues bound memory only when all producers share the bounded channel and every shutdown path can make progress. Test full-queue cancellation, source failure, normal end, and early consumer exit.
