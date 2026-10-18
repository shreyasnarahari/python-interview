# Processes, IPC, and the GIL

**Category: CPython and operating-system behavior.** A process has an independent interpreter and memory space. On a GIL-enabled CPython build, separate processes can execute Python bytecode on separate cores because each has its own GIL.

```python illustrative
from concurrent.futures import ProcessPoolExecutor

with ProcessPoolExecutor(max_workers=4) as pool:
    results = list(pool.map(cpu_function, chunks))
```

Process workers must import their target functions and serialize arguments/results. Local closures and dynamically defined functions generally are not portable process-pool targets. Start methods (`fork`, `spawn`, and `forkserver` where available) have different inheritance and safety properties; choose explicitly in experiments.

IPC and serialization can dominate small tasks. Batch enough work per process, verify result ordering and exception propagation, and clean up queues, pipes, and shared-memory segments.

The GIL is a CPython implementation mechanism, not a Python language law. Native extensions may release it, free-threaded builds change it, and alternative interpreters have different models. Versioned experiments belong in the free-threaded and CPython modules.
