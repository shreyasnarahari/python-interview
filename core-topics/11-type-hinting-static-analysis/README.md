# Module 11: Type Hinting & Static Analysis

## Overview & Mental Model
Python remains dynamically typed at runtime, but type hints (PEP 484) allow static checkers (`mypy`, `pyright`) to catch bugs, enforce interface contracts, and document data models before execution.

---

## Key Concepts

### 1. Essential Type Annotations (`typing` module)
- `Union[T1, T2]` or `T1 | T2` (Python 3.10+): Value can be either `T1` or `T2`.
- `Optional[T]` or `T | None`: Equivalent to `Union[T, None]`.
- `Callable[[ArgTypes], ReturnType]`: Function signatures.
- `TypeVar` & `Generic[T]`: Parameterized generic types.

```python
from typing import TypeVar, Generic, List

T = TypeVar('T')

class Stack(Generic[T]):
    def __init__(self) -> None:
        self.items: List[T] = []

    def push(self, item: T) -> None:
        self.items.append(item)

    def pop(self) -> T:
        return self.items.pop()
```

---

## 2. Structural Subtyping with `Protocol` (Static Duck Typing)
Inheritance uses nominal typing. `Protocol` (PEP 544) allows **static duck typing**: any class implementing the required methods matches the protocol without explicit inheritance.

```python
from typing import Protocol

class Renderable(Protocol):
    def render(self) -> str:
        ...

class Button:  # No explicit inheritance from Renderable!
    def render(self) -> str:
        return "<button>Click</button>"

def draw(item: Renderable) -> None:
    print(item.render())
```

---

## 3. Runtime Data Validation (Pydantic / Dataclasses)
While type hints are ignored by CPython at runtime, libraries like **Pydantic** or `@dataclass` convert annotations into active runtime validation:

```python
from pydantic import BaseModel, Field

class UserSchema(BaseModel):
    id: int
    username: str = Field(min_length=3)
    email: str
```
