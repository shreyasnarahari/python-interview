# Deep-Dive: Error Handling & Context Managers

## 1. Executive Summary & Core Philosophy
Python emphasizes **EAFP** (*Easier to Ask for Forgiveness than Permission*) over **LBYL** (*Look Before You Leap*). Resource safety and deterministic cleanup are enforced using the **Context Manager Protocol** (`with` statement).

---

## 2. Exception Hierarchy & Control Flow

All standard exceptions inherit from `BaseException`. Custom application exceptions should **always inherit from `Exception`** to prevent catching system signals like `KeyboardInterrupt` or `SystemExit`.

```
BaseException
├── SystemExit              (Script exit signal)
├── KeyboardInterrupt       (Ctrl+C signal)
├── GeneratorExit           (Generator closure signal)
└── Exception               (Base class for application errors)
    ├── ArithmeticError     (ZeroDivisionError, OverflowError)
    ├── LookupError         (IndexError, KeyError)
    ├── TypeError
    └── ValueError
```

### Complete `try-except-else-finally` Execution Flow
```python
try:
    file = open("data.txt", "r")
    data = file.read()
except FileNotFoundError as e:
    # Executes ONLY if FileNotFoundError is raised
    print("File not found:", e)
else:
    # Executes ONLY if NO exceptions occurred in try block
    print("Read successful, data size:", len(data))
finally:
    # ALWAYS executes, regardless of exceptions or return statements
    print("Cleanup step executed")
```

---

## 3. Exception Chaining (`raise ... from ...`)

Exception chaining preserves the root cause of an error across architectural boundaries:

```python
try:
    raw_socket_connect()
except ConnectionRefusedError as err:
    # Explicit chaining sets __cause__ attribute and prints full cause trace
    raise DatabaseConnectionError("Failed to connect to primary DB") from err
```

- Implicit Chaining (`__context__`): Set automatically when an exception occurs inside an `except` or `finally` block.
- Explicit Chaining (`__cause__`): Set when using `raise NewException from original_exception`.

---

## 4. Context Manager Protocol (`with` statement)

The `with` statement guarantees resource acquisition and cleanup regardless of errors.

### The Protocol Hooks
A class becomes a context manager by implementing:
1. `__enter__(self)`: Acquires the resource and returns the target object bound after `as`.
2. `__exit__(self, exc_type, exc_val, exc_tb)`: Invoked upon exiting the block. Receives exception info if an error occurred.

### Suppressing Exceptions in `__exit__`
If `__exit__` returns `True` (or a truthy value), Python **suppresses the exception** and continues execution after the `with` block:

```python
class SuppressErrors:
    def __init__(self, *err_types):
        self.err_types = err_types

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type and issubclass(exc_type, self.err_types):
            print(f"Suppressed exception: {exc_val}")
            return True  # Suppress error!
        return False     # Let error propagate
```

---

## 5. Generator-Based Context Managers (`@contextlib.contextmanager`)

The `@contextmanager` decorator converts a generator function into a context manager:

```python
from contextlib import contextmanager
import time

@contextmanager
def execution_timer(label):
    start = time.perf_counter()
    try:
        yield  # Execution pauses here while the with-block runs
    finally:
        elapsed = (time.perf_counter() - start) * 1000.0
        print(f"[{label}] Elapsed: {elapsed:.2f} ms")

with execution_timer("DB Query"):
    time.sleep(0.1)
```
