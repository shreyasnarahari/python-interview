# Profiling and benchmarking

**Category: Python standard library and measurement methodology.** `cProfile` helps identify where CPU time goes; `tracemalloc` tracks Python memory allocations; `perf_counter` measures wall-clock durations. They answer different questions.

```python verified
import time

def samples(repeats: int) -> tuple[float, ...]:
    results = []
    for _ in range(repeats):
        start = time.perf_counter()
        sum(range(100))
        results.append(time.perf_counter() - start)
    return tuple(results)

assert len(samples(3)) == 3
```

A useful benchmark defines representative inputs, warms up where appropriate, checks deterministic correctness, repeats measurements, and records interpreter/platform metadata. Report median and distribution; minimum can answer a different “best achievable under repeated conditions” question.

Do not put a tight wall-clock threshold in a shared unit-test suite. CI noise produces flaky tests, and one fast implementation does not establish a general performance law.

Algorithmic and memory complexity improvements usually precede micro-optimization. Local variable binding, comprehensions, `map`, and native libraries each have workload-dependent trade-offs; Python callables still execute Python code when passed to `map` or `filter`.
