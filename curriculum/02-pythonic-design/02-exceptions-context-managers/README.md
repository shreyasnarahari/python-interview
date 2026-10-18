# Exceptions and context managers

## Prerequisites

- Functions, scope, and annotations
- Iterators, generators, and streaming

## Outcomes

- Design exception boundaries with chaining and meaningful cleanup.
- Distinguish `else`, `finally`, and `__exit__` control flow.
- Implement atomic resource replacement without leaving temporary files behind.

## Mastery gate

Add a failing serialization step to the atomic writer and prove that the original destination survives, the temporary file is removed, and the original exception remains chained.
