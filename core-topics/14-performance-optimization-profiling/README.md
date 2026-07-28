# Module 14: Performance Optimization & Profiling

## Overview & Mental Model
Premature optimization is the root of all evil, but systematic profiling isolates CPU and RAM bottlenecks. Understanding Python profiling tools (`cProfile`, `tracemalloc`) and optimization techniques (vectorization, Cython, micro-optimizations) is essential for senior engineering interviews.

---

## 1. CPU Profiling (`cProfile`)
`cProfile` is CPython's built-in deterministic CPU profiler:

```python
import cProfile

def heavy_computation():
    return sum(i * i for i in range(10_000_000))

cProfile.run("heavy_computation()")
```

- **Metrics**:
  - `ncalls`: Number of function invocations.
  - `tottime`: Total time spent in the function (excluding child function calls).
  - `cumtime`: Cumulative time spent in function and all sub-functions called.

---

## 2. Memory Profiling (`tracemalloc`)
`tracemalloc` tracks memory allocation blocks made by Python's internal allocators (PyMalloc):

```python
import tracemalloc

tracemalloc.start()
# Allocate memory
data = [dict(x=i) for i in range(100_000)]

snapshot = tracemalloc.take_snapshot()
top_stats = snapshot.statistics('lineno')
for stat in top_stats[:3]:
    print(stat)
```

---

## 3. High-Impact Optimization Patterns
1. **Vectorization**: Replace Python loops with SIMD vector C loops (`NumPy`, `Pandas`, `Polars`).
2. **Local Variable Caching**:
   ```python
   # Slow: Repeated global lookup (LOAD_GLOBAL math.sqrt)
   for x in data:
       val = math.sqrt(x)

   # Fast: Cached local variable (LOAD_FAST sqrt)
   sqrt = math.sqrt
   for x in data:
       val = sqrt(x)
   ```
3. **C-Extensions / Cython**: Compile hot loops into native C machine code with GIL release (`with nogil:`).
