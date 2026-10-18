# Cancellation, backpressure, and context

## Prerequisites

- Asyncio task lifetimes

## Outcomes

- Bound producer/consumer buffering with an async queue.
- Propagate source failures and cancel producers when consumers exit.
- Understand task-local copies of `contextvars` context.

## Mastery gate

Cancel a consumer while its producer is blocked on a full queue. Prove that both tasks finish, the source is closed, and no sentinel or error write can keep shutdown alive indefinitely.
