# Topic 05 — Hard Questions

### Q1: Implement a decorator `@type_check` that enforces positional argument types at runtime using function annotations.
**Answer**:
```python
import functools
import inspect

def type_check(func):
    sig = inspect.signature(func)
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        bound_args = sig.bind(*args, **kwargs)
        bound_args.apply_defaults()
        for param_name, value in bound_args.arguments.items():
            if param_name in func.__annotations__:
                expected_type = func.__annotations__[param_name]
                if not isinstance(value, expected_type):
                    raise TypeError(f"Argument '{param_name}' must be {expected_type}, got {type(value)}")
        return func(*args, **kwargs)
    return wrapper
```
