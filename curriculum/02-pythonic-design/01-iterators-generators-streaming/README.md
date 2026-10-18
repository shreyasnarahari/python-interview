# Iterators, generators, and streaming

## Prerequisites

- Stage 1 language semantics

## Outcomes

- Implement the iterator protocol and consume one-shot iterables correctly.
- Build lazy generator pipelines with explicit batch-size and exhaustion behavior.
- Reason about memory bounded by batch size rather than input length.

## Mastery gate

Process a multi-gigabyte conceptual stream without materializing it, including a short final batch and early consumer termination. Explain where resources are closed.
