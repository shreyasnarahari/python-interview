# Free-threaded experiments

**Category: versioned CPython implementation.** PEP 703 introduced a build mode without the global interpreter lock. It is not evidence that every Python installation is free-threaded or that arbitrary operations become atomic.

```python verified
import sysconfig

configured = sysconfig.get_config_var("Py_GIL_DISABLED")
assert configured in (0, 1, None)
```

On supporting runtimes, `sys._is_gil_enabled()` reports runtime state. Build configuration and runtime state answer different questions: some free-threaded builds can enable the GIL when an extension requires it.

Free-threaded CPython uses mechanisms such as biased reference counting, immortal objects, per-object locks, and a thread-safe allocator. These mechanisms are version-specific implementation subjects; consult the matching CPython source rather than memorizing them as language guarantees.

Compound application invariants still require synchronization. Data races, deadlocks, extension compatibility, and library thread-safety contracts remain engineering concerns. Benchmark both throughput and single-thread overhead before choosing a deployment model.
