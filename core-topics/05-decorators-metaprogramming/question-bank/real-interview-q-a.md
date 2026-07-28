# Topic 05 — Real Interview Questions & Answers

### Company Tags: Google, Databricks, Netflix

#### Q1 [Google]: Write an `@lru_cache` decorator from scratch with configurable `maxsize` capacity.
```python
import functools
from collections import OrderedDict

def custom_lru_cache(maxsize=128):
    def decorator(func):
        cache = OrderedDict()

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Create hashable key from args and kwargs
            key = (args, tuple(sorted(kwargs.items())))
            if key in cache:
                cache.move_to_end(key)
                return cache[key]
            
            result = func(*args, **kwargs)
            cache[key] = result
            if len(cache) > maxsize:
                cache.popitem(last=False)
            return result
        return wrapper
    return decorator

# Verification
@custom_lru_cache(maxsize=2)
def fib(n):
    return n if n < 2 else fib(n-1) + fib(n-2)

assert fib(10) == 55
```
