# Module 08: GIL, Concurrency & Multithreading

## Overview & Mental Model
CPython uses a mutual exclusion lock called the **Global Interpreter Lock (GIL)** to protect internal C structures (such as reference counts and dictionaries) from concurrent modifications by multiple native OS threads.

---

## 1. The Global Interpreter Lock (GIL) Mechanics
- **Why it exists**: CPython's reference counting mechanism (`ob_refcnt`) is not inherently thread-safe. Adding atomic refcounting operations to every bytecode instruction would incur massive single-threaded CPU overhead.
- **Impact**: Only **one OS thread** can execute CPython bytecode at any given instant, even on a 64-core server CPU.

```
Thread 1: [ GIL Acquired ] ---> Executing Bytecode ---> [ GIL Released ]
Thread 2: [ Waiting...   ]                             ---> [ GIL Acquired ]
```

---

## 2. Choosing the Right Concurrency Model

| Metric / Requirement | `threading` Module | `multiprocessing` Module | `concurrent.futures` |
|---|---|---|---|
| **Best For** | I/O-Bound tasks (Network, File I/O, DB calls) | CPU-Bound tasks (Math, Image processing, Compression) | High-level thread/process pools |
| **GIL Bound?** | **YES** (Stalls CPU-bound execution) | **NO** (Bypasses GIL via separate OS processes) | Depends on Executor used |
| **Memory Sharing** | Shared process RAM space | Isolated RAM (IPC required: Pipes, Queues, SharedMemory) | Depends on Executor used |
| **Overhead** | Low (Lightweight OS threads) | Higher (Process fork/spawn + IPC serialization) | Low abstraction wrapper |

---

## 3. Race Conditions & Lock Synchronization
Even with the GIL, Python code is **not inherently thread-safe**. High-level operations (e.g., `count += 1`) compile into multiple bytecode instructions:
1. `LOAD_FAST` (Read value)
2. `BINARY_OP` (Add 1)
3. `STORE_FAST` (Write back)

If a thread switch occurs between `LOAD_FAST` and `STORE_FAST`, a **race condition** occurs.

### Thread Synchronization Primitives (`threading`)
- `threading.Lock()`: Basic mutual exclusion lock (`acquire()` / `release()`).
- `threading.RLock()`: Reentrant lock (can be acquired multiple times by the same thread).
- `threading.Semaphore(value)`: Controls access to a finite pool of resources.
