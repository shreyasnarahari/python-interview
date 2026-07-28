# Module 10: Error Handling & Context Managers

## Overview & Mental Model
Resource management in Python is governed by the **Context Manager Protocol** (`with` statement). Proper exception handling guarantees resource cleanup (files, sockets, DB transactions) regardless of runtime errors.

---

## 1. Exception Hierarchy & Control Flow
All standard exceptions inherit from `BaseException`. User-defined application exceptions should **always inherit from `Exception`** (to avoid accidentally catching `KeyboardInterrupt` or `SystemExit`).

```
BaseException
├── SystemExit
├── KeyboardInterrupt
└── Exception
    ├── ValueError
    ├── TypeError
    ├── KeyError
    └── RuntimeError
```

### Full `try` Block Syntax
```python
try:
    operation()
except SpecificError as e:
    # Triggered when SpecificError occurs
    handle_error(e)
else:
    # Triggered ONLY if NO exceptions occurred in try block
    on_success()
finally:
    # ALWAYS executed (even during return or uncaught exceptions)
    cleanup_resources()
```

---

## 2. Exception Chaining (`raise ... from ...`)
Preserves the original root-cause stack trace when wrapping low-level errors into domain-specific exceptions:

```python
try:
    connect_database()
except ConnectionError as err:
    raise DatabaseAccessError("Failed to query DB") from err
```
- Sets `__cause__` to the explicit underlying exception.

---

## 3. Context Manager Protocol (`with`)
The `with` statement guarantees deterministic resource cleanup upon exiting a code block:

```python
class ManagedFile:
    def __init__(self, filename, mode):
        self.filename = filename
        self.mode = mode
        self.file = None

    def __enter__(self):
        self.file = open(self.filename, self.mode)
        return self.file  # Bound to target variable after `as`

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.file:
            self.file.close()
        # Returning True suppresses any exception raised inside the block
        return False
```

### Shortcut: `@contextlib.contextmanager`
```python
from contextlib import contextmanager

@contextmanager
def managed_resource():
    print("Setup resource")
    try:
        yield "RESOURCE"
    finally:
        print("Cleanup resource")
```
