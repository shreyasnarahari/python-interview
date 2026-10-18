# Advanced static typing

## Prerequisites

- Protocols, generics, and dataclasses

## Outcomes

- Preserve arbitrary callable signatures with `ParamSpec` generics.
- Model structured dictionaries, overloads, narrowing, and decorator metadata precisely.
- Treat strict checker failures as API-design feedback rather than suppressing them with `Any`.

## Mastery gate

Type a decorator that adds retry behavior without changing any wrapped function's parameter or return types; include one valid and one intentionally invalid static-call fixture.
