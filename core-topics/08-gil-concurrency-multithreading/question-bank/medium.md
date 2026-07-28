# Topic 08 — Medium Questions

### Q1: Does the GIL make Python operations thread-safe? Give an example.
**Answer**:
No! The GIL guarantees thread safety only for CPython internal data structures, not for high-level Python code.
For example, `counter += 1` involves 3 bytecode instructions (`LOAD_FAST`, `BINARY_OP`, `STORE_FAST`). If thread preemption happens mid-operation, race conditions occur.

```python
import threading

counter = 0
lock = threading.Lock()

def increment():
    global counter
    for _ in range(100_000):
        with lock:  # Necessary to prevent race condition!
            counter += 1
```

---

### Q2: What is the difference between `ProcessPoolExecutor` and `ThreadPoolExecutor` in `concurrent.futures`?
**Answer**:
- `ThreadPoolExecutor`: Spawns native OS threads within the same process. Shares memory space, but subject to GIL contention for CPU tasks.
- `ProcessPoolExecutor`: Spawns separate OS processes using `multiprocessing`. Each process has its own Python interpreter & GIL, achieving true multi-core parallel execution.
