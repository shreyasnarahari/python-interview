# Python Real Interview Questions & Gotcha Code

> **Organized by Topic & Target Company**
> **Company Legend:** 
> - **G** = Google | **M** = Meta | **AM** = Amazon | **MS** = Microsoft 
> - **NF** = Netflix | **DB** = Databricks | **OA** = OpenAI | **U** = Uber

---

## 80/20 Priority & Frequency Matrix

| Priority | Core Topic | Frequency | Target Roles |
|---|---|---|---|
| 🔴 **P1 (Do First)** | Data Types, Dict/List Internals, Closures, OOP & Dunder Methods | 60% of all Python screens | Software Engineer, Backend, Generalist |
| 🟡 **P2 (Week 2)** | Memory & GC, GIL, Concurrency, Asyncio, Decorators | 25% of senior screens | Distributed Systems, Lead Backend, Platform |
| 🟢 **P3 (Senior)** | CPython Bytecode, Metaclasses, Profiling, Free-threaded Python | 15% specialized rounds | Systems Architect, Performance Engineer, Quant |

---

## 1. Fundamentals & Data Types

### Beginner Questions
- What is the difference between mutable and immutable objects in Python? **[G, AM, MS]**
  - *Answer*: Immutable objects (`int`, `str`, `tuple`, `bytes`, `frozenset`) cannot change state after creation; modifying operations return new objects. Mutable objects (`list`, `dict`, `set`) allow in-place modification.
- How does Python handle pass-by-value vs pass-by-reference? **[G, M, U]**
  - *Answer*: Python strictly uses **Pass-by-Object-Reference** (or Pass-by-Assignment). Function parameters receive references to existing objects. Mutating a mutable object affects the caller, but reassigning the parameter name inside the function does not.

### Gotcha Code 1: Default Mutable Arguments
```python
# Q: What does this print?
def append_to(element, target=[]):
    target.append(element)
    return target

print(append_to(1))
print(append_to(2))
print(append_to(3))

# A: [1], [1, 2], [1, 2, 3]
# Explanation: Default parameter values are evaluated ONCE when the function is defined,
# NOT each time it is called. `target` points to the exact same list instance in memory.
# Fix:
def append_to(element, target=None):
    if target is None:
        target = []
    target.append(element)
    return target
```

### Gotcha Code 2: Small Integer & String Interning
```python
# Q: What do these evaluate to?
a = 256
b = 256
print(a is b)  # ?

x = 257
y = 257
print(x is y)  # ?

# A: `a is b` evaluates to True. `x is y` evaluates to False (in standard REPL).
# Explanation: CPython caches/interns small integers in the range [-5, 256].
# Integer 256 points to the single cached PyLongObject. 257 allocates new objects.
```

---

## 2. Dictionaries, Lists & Performance Internals

### Intermediate Questions
- How does Python's `dict` work internally, and what changed in Python 3.6? **[G, DB, OA]**
  - *Answer*: Prior to Python 3.6, dicts used a single sparse table. Since 3.6+, dicts use a **compact array of key-value tuples** + a sparse index array. This reduced memory footprint by ~30–40% and preserves insertion order deterministically.
- What is the time complexity of list operations (`append`, `pop`, `insert(0)`), and why? **[AM, MS, U]**
  - *Answer*: `append()` and `pop()` from the right end are $O(1)$ amortized because lists pre-allocate capacity ($N \approx N + (N \gg 3) + 6$). `insert(0)` or `pop(0)` are $O(N)$ because all memory pointers in the dynamic array must shift by one position.

### Gotcha Code 3: Modifying a Collection While Iterating
```python
# Q: What happens when running this code?
numbers = [1, 2, 3, 4, 5]
for num in numbers:
    if num % 2 == 0:
        numbers.remove(num)
print(numbers)

# A: [1, 3, 5] -- Wait, why wasn't 4 removed if there were duplicates?
# Explanation: Mutating a list while iterating shifts indices dynamically.
# When index 1 (value 2) is removed, index 2 shifts to index 1.
# The internal iterator moves to index 2 (now pointing to 4, skipping 3).
# Fix: Iterate over a copy: `for num in numbers[:]:` or use list comprehension.
```

---

## 3. Decorators & Metaprogramming

### Advanced Questions
- Write a thread-safe singleton decorator or metaclass in Python. **[G, M, NF]**
- What does `@functools.wraps` do under the hood? **[AM, MS]**
  - *Answer*: It copies wrapper attributes like `__name__`, `__doc__`, `__qualname__`, and `__annotations__` from the wrapped function to the decorator function, and sets `__wrapped__`.

### Gotcha Code 4: Stacking Decorators & Metadata Loss
```python
def my_decorator(f):
    def wrapper(*args, **kwargs):
        print("Calling", f.__name__)
        return f(*args, **kwargs)
    return wrapper

@my_decorator
def calculate_total(x, y):
    """Calculates sum of two numbers."""
    return x + y

print(calculate_total.__name__)  # Prints 'wrapper', NOT 'calculate_total'!
print(calculate_total.__doc__)   # Prints None!
# Fix: Import wraps and decorate wrapper with `@functools.wraps(f)`.
```

---

## 4. Concurrency, GIL & Memory Management

### Senior Questions
- Explain why multi-threading in CPython does not speed up CPU-bound tasks. **[G, OA, DB]**
  - *Answer*: The Global Interpreter Lock (GIL) enforces single-thread bytecode execution in CPython. Context switching between OS threads incurs lock acquisition overhead without true parallel execution across multi-core CPUs. CPU-bound work requires `multiprocessing` or native C-extensions.
- How does CPython detect and break circular references? **[G, M, NF]**
  - *Answer*: Primary memory management uses reference counting (`ob_refcnt`). For circular references (where refcount > 0 but unreachable), the generational Garbage Collector (Gen 0, 1, 2) runs the **Tri-Color Marking Algorithm**, tracking `PyGC_Head` pointers to subtract internal references and reclaim orphaned memory rings.

---

## 5. Asyncio & Event Loop Gotchas

### Gotcha Code 5: Blocking the Async Event Loop
```python
import asyncio
import time

async def fetch_data():
    print("Fetching...")
    time.sleep(5)  # ❌ GOTCHA BUG! Blocking synchronous sleep!
    print("Done fetching!")

async def heartbeat():
    while True:
        print("Heartbeat tick")
        await asyncio.sleep(1)

# Result: `time.sleep(5)` freezes the single-threaded event loop.
# `heartbeat()` will stop ticking for 5 full seconds!
# Fix: Use `await asyncio.sleep(5)` or `await loop.run_in_executor(None, sync_function)`.
```
