# Reference counting and cyclic GC

## Prerequisites

- Names, objects, and mutability

## Outcomes

- Distinguish ordinary reference-count deallocation from cycle collection.
- Describe CPython cycle detection without confusing it with tri-color tracing.
- Use weak references and `gc.collect()` in controlled experiments without global GC side effects.

## Mastery gate

Construct an unreachable cycle, prove with a weak reference that collection reclaims it, and compare that observation with a non-cyclic object whose lifetime ends through reference counting.
