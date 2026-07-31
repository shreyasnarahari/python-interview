# Google — Python Engineering & Systems Interview Questions

## Company Focus & Interview Philosophy
Google assesses deep Python knowledge across software engineering, site reliability (SRE), and infrastructure roles. Interviewers focus on **CPython internals**, **algorithmic efficiency ($O(1)$ memory streaming)**, **custom data structures**, and **async/concurrency correctness**.

---

## Question 1: Robust Hashability Inspector (Language Fundamentals)
**Difficulty**: Intermediate  
**Round**: Coding & Language Core  

### Question
Write a function `is_hashable(obj)` that checks if a Python object can be legally used as a dictionary key or set element without raising a `TypeError`. Handle nested containers (`tuples` containing `lists`).

### Detailed Technical Explanation
In Python, an object is **hashable** if it has a hash value that never changes during its lifetime (requires a `__hash__()` method) and can be compared to other objects (`__eq__()`). 
Built-in immutable types (`int`, `str`, `float`, `bytes`) are hashable. Container types like `tuple` are hashable **only if all elements contained within them are also hashable**. Attempting to call `hash()` on a tuple containing a list (`(1, [2, 3])`) raises a `TypeError: unhashable type: 'list'`.

### Verified Solution
```python
def is_hashable(obj) -> bool:
    """
    Safely check if an object is hashable without raising uncaught exceptions.
    Handles nested tuples and complex data types.
    """
    try:
        hash(obj)
        return True
    except TypeError:
        return False

# Verification Tests
assert is_hashable(42) is True
assert is_hashable("google") is True
assert is_hashable((1, 2, "a")) is True
assert is_hashable([1, 2]) is False
assert is_hashable({"a": 1}) is False
assert is_hashable((1, [2, 3])) is False  # Tuple with nested list is unhashable!
```

---

## Question 2: Memory-Efficient Stream Chunk Generator (Generators & Iterators)
**Difficulty**: Intermediate  
**Round**: Systems & Data Pipelines  

### Question
Implement a generator `stream_chunker(iterable, chunk_size)` that yields chunks of size `chunk_size` from an arbitrary input stream/iterable in $O(1)$ auxiliary memory overhead.

### Detailed Technical Explanation
Loading an entire stream into a list using list comprehensions (`[stream[i:i+n] ...]`) requires $O(N)$ memory, which causes Out-Of-Memory (OOM) crashes on large data files. By using `iter()` and a `while` loop with `islice()` or an internal slice loop, we generate chunks lazily on demand.

### Verified Solution
```python
from typing import Iterable, Generator, List, Any

def stream_chunker(iterable: Iterable[Any], chunk_size: int) -> Generator[List[Any], None, None]:
    """
    Yield chunks of `chunk_size` from an iterable using O(1) auxiliary memory.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    
    it = iter(iterable)
    while True:
        chunk = []
        for _ in range(chunk_size):
            try:
                chunk.append(next(it))
            except StopIteration:
                if chunk:
                    yield chunk
                return
        yield chunk

# Verification Tests
stream = range(10)
chunks = list(stream_chunker(stream, 3))
assert chunks == [[0, 1, 2], [3, 4, 5], [6, 7, 8], [9]]
```

---

## Question 3: Thread-Safe LRU Cache with Decorator Factory (CPython & Concurrency)
**Difficulty**: Hard  
**Round**: Systems Architecture  

### Question
Implement a thread-safe `@lru_cache_custom(maxsize=128)` decorator from scratch using `collections.OrderedDict` and `threading.Lock`.

### Detailed Technical Explanation
An LRU (Least Recently Used) cache evicts the least recently accessed item when full. Using `collections.OrderedDict` provides $O(1)$ key lookup and $O(1)$ key movement to the end (`.move_to_end(key)`). A `threading.Lock` protects dict mutations across multi-threaded CPython executions.

### Verified Solution
```python
import functools
import threading
from collections import OrderedDict
from typing import Callable, Any

def lru_cache_custom(maxsize: int = 128) -> Callable:
    """
    Thread-safe LRU Cache decorator using OrderedDict and RLock.
    """
    def decorator(func: Callable) -> Callable:
        cache = OrderedDict()
        lock = threading.RLock()

        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            # Construct hashable cache key
            key = (args, tuple(sorted(kwargs.items())))
            
            with lock:
                if key in cache:
                    cache.move_to_end(key)
                    return cache[key]
            
            # Compute result outside lock to avoid blocking concurrent cache hits for other keys
            result = func(*args, **kwargs)
            
            with lock:
                cache[key] = result
                if len(cache) > maxsize:
                    cache.popitem(last=False)  # Evict least recently used (first item)
            return result
        
        return wrapper
    return decorator

# Verification Tests
@lru_cache_custom(maxsize=2)
def fib(n: int) -> int:
    return n if n < 2 else fib(n - 1) + fib(n - 2)

assert fib(10) == 55
assert fib(5) == 5
```

---

## Question 4: Disassembling & Benchmarking Local vs Global Scope Lookups (CPython Internals)
**Difficulty**: Hard  
**Round**: Language Deep Dive  

### Question
Explain why local variable lookups (`LOAD_FAST`) execute faster than global variable lookups (`LOAD_GLOBAL`) in Python bytecode. Write a code example demonstrating how to alias global function calls to local scope inside tight loops.

### Detailed Technical Explanation
- `LOAD_FAST`: Fetches local variables from a fixed C array on `PyFrameObject` using direct integer index offsets ($O(1)$ direct array index).
- `LOAD_GLOBAL`: Performs dictionary bucket lookups on `globals()` and `builtins()` namespaces.

### Verified Solution
```python
import math
import time

def compute_global(data: list[float]) -> list[float]:
    # SLOW: LOAD_GLOBAL math.sin inside every iteration
    return [math.sin(x) for x in data]

def compute_local(data: list[float]) -> list[float]:
    # FAST: Binds math.sin to a local variable (LOAD_FAST)
    sin = math.sin
    return [sin(x) for x in data]

# Verification Tests
test_data = [float(i) for i in range(10_000)]
res_global = compute_global(test_data)
res_local = compute_local(test_data)
assert res_global == res_local
```
