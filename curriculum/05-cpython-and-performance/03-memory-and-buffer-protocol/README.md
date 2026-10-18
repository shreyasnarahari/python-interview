# Memory and the buffer protocol

## Prerequisites

- Iterators, data structures, and CPython object lifetime

## Outcomes

- Use `memoryview` to share an underlying buffer without copying payload bytes.
- Distinguish zero-copy data access from allocation of view objects.
- Reason about view lifetime, mutability, and resizing constraints.

## Mastery gate

Split a mutable packet into header and payload views, prove that a source mutation is visible through a view, and diagnose a buffer-resize error caused by outstanding exports.
