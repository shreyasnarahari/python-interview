# Topic 10 — Hard Questions

### Q1: Implement a custom timer context manager `TimerContext` that measures execution time and records elapsed milliseconds.
**Answer**:
```python
import time

class TimerContext:
    def __init__(self):
        self.start_time = None
        self.elapsed_ms = 0

    def __enter__(self):
        self.start_time = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        end_time = time.perf_counter()
        self.elapsed_ms = (end_time - self.start_time) * 1000.0
        return False
```
