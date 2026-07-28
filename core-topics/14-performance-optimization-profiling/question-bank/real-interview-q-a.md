# Topic 14 — Real Interview Questions & Answers

### Company Tags: Meta, Netflix, Databricks

#### Q1 [Databricks]: Write a benchmarking context manager `profile_memory` using `tracemalloc` that prints peak memory usage in KB.
```python
import tracemalloc
from contextlib import contextmanager

@contextmanager
def profile_memory():
    tracemalloc.start()
    try:
        yield
    finally:
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        print(f"Current RAM: {current / 1024:.2f} KB | Peak RAM: {peak / 1024:.2f} KB")

# Verification
with profile_memory():
    data = [x for x in range(100_000)]
```
