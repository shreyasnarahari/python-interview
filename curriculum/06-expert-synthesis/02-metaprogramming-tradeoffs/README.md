# Metaprogramming trade-offs

## Prerequisites

- Functions, decorators, classes, and inheritance
- Static typing with callable signatures

## Outcomes

- Register functions with a decorator that preserves the original callable.
- Validate and register subclasses through a cooperative base class.
- Choose the least powerful mechanism that expresses the required behavior.
- Explain the narrow cases where a metaclass is warranted.

## Mastery gate

Design two registration APIs for an unseen command system: one for functions and one for subclasses. Reject duplicates and invalid implementations, keep registration ownership explicit, and defend why a decorator, `__init_subclass__`, or metaclass is the weakest sufficient tool.
