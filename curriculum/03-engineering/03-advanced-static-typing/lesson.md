# Advanced static typing

**Category: static tooling with runtime annotation objects.** `ParamSpec` preserves a callable's parameters while a separate type variable preserves its result.

```python verified
from collections.abc import Callable
from functools import wraps

def passthrough[**P, R](function: Callable[P, R]) -> Callable[P, R]:
    @wraps(function)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        return function(*args, **kwargs)
    return wrapper

@passthrough
def add(left: int, right: int = 0) -> int:
    return left + right

assert add(2, right=3) == 5
assert add.__name__ == "add"
```

Use `TypedDict` for dictionary-shaped records with known keys, `Annotated` to attach metadata without changing the underlying type, and `Self` for methods returning the current class type. Overloads are appropriate when return type depends on argument shape or literal value.

Type narrowing uses runtime checks such as `isinstance`, equality against literals, and dedicated narrowing helpers. Do not use runtime `isinstance` blindly on parameterized generics; many `typing` constructs are static-only.

Strict checking is most useful at public boundaries. Explicit `Any` disables useful checking, so isolate and document it when an untyped boundary is unavoidable.
