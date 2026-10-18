# Protocols, generics, and dataclasses

**Category: Python language semantics and static tooling.** A protocol describes structural behavior. A generic type parameter preserves the relationship between input and output types.

```python verified
from dataclasses import dataclass
from typing import Protocol

class SupportsLabel(Protocol):
    def label(self) -> str: ...

@dataclass(frozen=True, slots=True)
class Item:
    name: str
    def label(self) -> str:
        return self.name.upper()

def show(value: SupportsLabel) -> str:
    return value.label()

assert show(Item("python")) == "PYTHON"
```

Use a protocol when unrelated classes can satisfy one behavioral contract. Use inheritance when there is a genuine shared implementation or nominal type hierarchy.

PEP 695 syntax such as `def first[T](values: list[T]) -> T` declares generic parameters directly in Python 3.12+. Type checkers—not CPython—use the annotation to reject incompatible calls.

Dataclasses generate common data-model methods. `frozen=True` supports value-like semantics but does not deeply freeze nested mutable objects; `slots=True` limits per-instance attributes but does not replace a careful memory measurement.
