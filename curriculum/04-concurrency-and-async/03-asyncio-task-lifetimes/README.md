# Asyncio task lifetimes

## Prerequisites

- Functions, exceptions, and iterators

## Outcomes

- Distinguish coroutine objects, tasks, and futures.
- Use `TaskGroup` to bound child lifetime and propagate failures.
- Verify sibling cancellation instead of assuming it from documentation.

## Mastery gate

Add cleanup with delayed finalization to a failing task group, then prove that the parent waits for cleanup, preserves the original failure in an exception group, and leaves no pending tasks.
