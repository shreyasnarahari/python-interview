# Topic 08 — Hard Questions

### Q1: What is Free-Threaded Python (PEP 703 / No-GIL in Python 3.13+)?
**Answer**:
PEP 703 introduces an official build flag (`--disable-gil`) for CPython that removes the Global Interpreter Lock:
1. Replaces standard reference counting with **Biased Reference Counting** and **immortal objects**.
2. Protects dictionary buckets using **fine-grained per-object locks**.
3. Replaces PyMalloc with a lock-free thread-safe allocator (**mimalloc**).
This allows true parallel bytecode execution across multiple CPU cores within a single Python process.
