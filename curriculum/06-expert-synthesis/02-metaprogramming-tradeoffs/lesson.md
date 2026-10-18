# Metaprogramming trade-offs

**Category: Python object model and API design.** Metaprogramming expertise means choosing the least powerful mechanism that solves the problem, not reaching for the most elaborate mechanism.

A decorator is sufficient when a function already has the desired behavior and only needs registration or a local wrapper. Returning the original callable preserves its identity and exact signature; the registry instance owns the side effect.

```python verified
from collections.abc import Callable

registry: dict[str, Callable[[str], str]] = {}

def register(function: Callable[[str], str]) -> Callable[[str], str]:
    if function.__name__ in registry:
        raise ValueError("duplicate")
    registry[function.__name__] = function
    return function

@register
def greet(name: str) -> str:
    return f"Hello, {name}"

assert registry["greet"] is greet
assert greet("Ada") == "Hello, Ada"
```

`__init_subclass__` is appropriate when authors already inherit a cooperative base class and the base must validate or register each new subclass. It avoids writing a metaclass, but class-definition-time side effects still make imports less transparent. Validate before mutating the registry so a rejected class cannot leave partial state.

```python verified
class Handler:
    names: list[str] = []

    def __init_subclass__(cls) -> None:
        super().__init_subclass__()
        if "run" not in cls.__dict__:
            raise TypeError("run is required")
        Handler.names.append(cls.__name__)

class Child(Handler):
    def run(self) -> int:
        return 1

assert Child().run() == 1
assert Handler.names == ["Child"]
```

A metaclass is warranted only when the requirement concerns **class creation itself**: preparing or transforming the namespace before the class exists, providing a custom class object, or implementing a framework protocol that already requires a compatible metaclass. It is not warranted merely to register a subclass, check a method, or attach a simple attribute. Metaclasses can conflict across inheritance hierarchies and move errors into import-time machinery that is harder to diagnose.

Even `__init_subclass__` registration is implicit hierarchy-wide state. Prefer an explicit decorator or registry when registration must be application-local, repeated in tests, or controlled by callers. Extra magic is a maintenance cost, not evidence of expertise.
