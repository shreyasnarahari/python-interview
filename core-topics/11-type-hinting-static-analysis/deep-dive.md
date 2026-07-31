# Deep-Dive: Type Hinting & Static Analysis

## 1. Executive Summary & Core Philosophy
Python remains a dynamically-typed language at runtime. Type hints (PEP 484) do NOT alter CPython runtime behavior or performance; instead, they enable **static analysis tools** (`mypy`, `pyright`) to verify type correctness, enforce interface contracts, and detect bugs before execution.

---

## 2. Essential Type Annotations (`typing` module)

### A. Core Types & Modern Syntax (Python 3.10+)
```python
# Modern Syntax (3.10+):
def process_id(user_id: int | str) -> str:
    return f"USER-{user_id}"

# Legacy Syntax (3.5 - 3.9):
from typing import Union, Optional, List, Dict, Callable

def legacy_process(user_id: Union[int, str]) -> Optional[str]:
    return None
```

### B. Generics & `TypeVar`
`TypeVar` allows writing type-safe functions and generic classes that preserve the caller's specific type:

```python
from typing import TypeVar, List

T = TypeVar('T')  # Generic Type Parameter

def get_first_element(container: List[T]) -> T:
    return container[0]

first_int = get_first_element([1, 2, 3])       # mypy infers return type as int
first_str = get_first_element(["a", "b", "c"]) # mypy infers return type as str
```

---

## 3. Nominal Subtyping vs Structural Subtyping (`Protocol`)

### Nominal Subtyping (`abc.ABC`)
Requires explicit class inheritance (`class Dog(Animal):`). Type checkers enforce that `Dog` inherits from `Animal`.

### Structural Subtyping (`typing.Protocol` / PEP 544)
Implements **Static Duck Typing**: Any class implementing matching methods and attribute signatures satisfies the `Protocol` **without explicit inheritance**.

```python
from typing import Protocol, List

class Renderable(Protocol):
    def render(self) -> str:
        ...

class Header:  # No explicit inheritance!
    def render(self) -> str:
        return "<h1>Header</h1>"

class Paragraph:  # No explicit inheritance!
    def render(self) -> str:
        return "<p>Text</p>"

def draw_page(components: List[Renderable]) -> None:
    for comp in components:
        print(comp.render())

draw_page([Header(), Paragraph()])  # Type checker verifies successfully!
```

---

## 4. Type Variance (`Covariant`, `Contravariant`, `Invariant`)

Given `Sub` as a subtype of `Super`:

### A. Invariant (Default)
`Container[Sub]` has NO subtype relationship to `Container[Super]`.
- Mutable containers like `List[T]` must be **invariant**.
- If `List[Sub]` were allowed as `List[Super]`, appending a `Super` instance would break type safety for callers expecting only `Sub`.

### B. Covariant (`TypeVar('T_co', covariant=True)`)
`Container[Sub]` IS a subtype of `Container[Super]`.
- Used for **read-only return types** (e.g., `Sequence[T]`, `Iterable[T]`).
- Example: `Sequence[Dog]` can be passed where `Sequence[Animal]` is expected.

### C. Contravariant (`TypeVar('T_contra', contravariant=True)`)
`Consumer[Super]` IS a subtype of `Consumer[Sub]`.
- Used for **write-only argument consumers** (e.g., `Callable[[T], None]`).
- Example: A handler accepting any `Animal` can safely process a `Dog`.

---

## 5. Runtime Type Validation (Pydantic Models)

While native Python annotations are ignored by CPython at runtime, libraries like **Pydantic** convert static annotations into active runtime validation:

```python
from pydantic import BaseModel, EmailStr, Field

class UserRegistration(BaseModel):
    user_id: int
    username: str = Field(min_length=3, max_length=20)
    email: EmailStr
    age: int = Field(gt=0, lt=150)

# Validates data types and constraints at runtime:
user = UserRegistration(
    user_id=101,
    username="shreyas",
    email="test@example.com",
    age=25
)
```
