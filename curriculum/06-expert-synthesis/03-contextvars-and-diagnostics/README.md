# Context variables and diagnostics

## Prerequisites

- Context managers, exceptions, and logging fundamentals
- Async tasks, awaiting, and thread executors

## Outcomes

- Propagate correlation state through synchronous calls and awaited operations.
- Reset tokens on every exit and verify isolation between tasks.
- Distinguish executor APIs that copy context from those that do not.
- Produce useful diagnostics without exposing secret fields or values.

## Mastery gate

Instrument an unseen async operation with request IDs and sanitized error details. Prove nested and exceptional exits restore prior context, concurrent tasks cannot overwrite one another's IDs, and thread behavior is explicit rather than assumed.
