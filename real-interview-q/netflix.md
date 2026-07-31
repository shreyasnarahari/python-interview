# Netflix — High-Throughput & Async Systems Questions

## Company Focus & Interview Philosophy
Netflix utilizes Python extensively for microservice orchestrations, telemetry pipelines, security tooling, and media ingestion pipelines. Interviewers emphasize **structured concurrency (`asyncio`)**, **GIL release mechanics**, **telemetry profiling**, and **high-availability architectures**.

---

## Question 1: Async TaskGroup & Exception Propagation (Asyncio & Concurrency)
**Difficulty**: Hard  
**Round**: Distributed Systems & Microservices  

### Question
Demonstrate how Python 3.11+ `asyncio.TaskGroup` implements **Structured Concurrency**. Write an async worker task group where a failure in one child task automatically cancels all remaining sibling tasks and triggers an `ExceptionGroup`.

### Detailed Technical Explanation
Prior to Python 3.11, `asyncio.gather` required `return_exceptions=True` to prevent orphaned background tasks when one task failed. `asyncio.TaskGroup` enforces a strict parent-child task lifetime boundary: if any task in the group raises an unhandled exception, `TaskGroup` immediately cancels all running sibling tasks in the group and raises an `ExceptionGroup`.

### Verified Solution
```python
import asyncio

async def fast_failing_task():
    await asyncio.sleep(0.01)
    raise ValueError("DB Query Failed")

async def slow_running_task():
    try:
        await asyncio.sleep(1.0)
        return "Slow Data"
    except asyncio.CancelledError:
        # Task was automatically cancelled by TaskGroup when sibling failed!
        raise

async def run_structured_pipeline():
    try:
        async with asyncio.TaskGroup() as tg:
            tg.create_task(slow_running_task())
            tg.create_task(fast_failing_task())
    except ExceptionGroup as eg:
        return f"Caught ExceptionGroup with {len(eg.exceptions)} errors"

# Verification Tests
result = asyncio.run(run_structured_pipeline())
assert "Caught ExceptionGroup" in result
```

---

## Question 2: Custom Thread-Safe Singleton via Metaclasses (Metaprogramming)
**Difficulty**: Intermediate  
**Round**: Microservice Architecture  

### Question
Write a reusable thread-safe `SingletonMeta` metaclass that ensures any class declaring `metaclass=SingletonMeta` maintains a single instance across multi-threaded applications.

### Detailed Technical Explanation
When `MyClass()` is called, CPython invokes `SingletonMeta.__call__(cls, *args, **kwargs)`. Overriding `__call__` inside the metaclass allows intercepting instantiation logic and returning a cached `_instance` pointer protected by a `threading.Lock`.

### Verified Solution
```python
import threading
from typing import Any

class SingletonMeta(type):
    _instances: dict[Any, Any] = {}
    _lock: threading.Lock = threading.Lock()

    def __call__(cls, *args: Any, **kwargs: Any) -> Any:
        if cls not in cls._instances:
            with cls._lock:
                if cls not in cls._instances:
                    instance = super().__call__(*args, **kwargs)
                    cls._instances[cls] = instance
        return cls._instances[cls]

class DatabaseConnectionPool(metaclass=SingletonMeta):
    def __init__(self):
        self.status = "connected"

# Verification Tests
db1 = DatabaseConnectionPool()
db2 = DatabaseConnectionPool()
assert db1 is db2  # Identical memory location
```
