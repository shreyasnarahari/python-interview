# Python Interview Prep 🐍

A structured, 80/20 study system for Python software engineering, backend, data platform, and quantitative developer interviews.

---

## 🎯 What's Here

```
Python/
├── README.md                      ← Master guide, 80/20 roadmap & learning path
├── syllabus.txt                   ← Complete 20-topic Python reference map (Basics to CPython)
├── high-performance-python.md     ← Specialized guide (GIL bypass, PyMalloc, Async vs Multiprocessing, Cython)
├── real-interview-q/              ← Curated questions actually asked at top tech companies
│   └── interview-questions.md
├── practice-python/               ← Scratch pad & sandbox environment configured with pytest
│   ├── pytest.ini
│   ├── requirements.txt
│   └── main.py
└── core-topics/                   ← Deep-dive study modules (Beginner to Advanced)
    ├── 01-python-fundamentals-data-types/
    ├── 02-lists-tuples-sets-dicts/
    ├── 03-functions-args-closures/
    ├── 04-oop-classes-dunder-methods/
    ├── 05-decorators-metaprogramming/
    ├── 06-iterators-generators-yield/
    ├── 07-memory-management-gc/
    ├── 08-gil-concurrency-multithreading/
    ├── 09-asyncio-asynchronous-programming/
    ├── 10-error-handling-context-managers/
    ├── 11-type-hinting-static-analysis/
    ├── 12-cpython-internals-bytecode/
    ├── 13-standard-library-power-tools/
    ├── 14-performance-optimization-profiling/
    └── 15-testing-logging-packaging/
```

---

## 🚀 How to Use This Repository

### 1. 📖 The 80/20 Study Plan
Don't try to memorize everything at once. Focus on high-impact areas first:
- **Phase 1 (Week 1 — Core Language Fundamentals)**: Topics 01 – 05 (Data Types, Dict/List Internals, Closures, OOP & Dunder methods, Decorators).
- **Phase 2 (Week 2 — Systems & Concurrency)**: Topics 06 – 10 (Generators, Memory & GC, GIL & Multithreading, Asyncio, Context Managers).
- **Phase 3 (Week 3 — CPython Internals & Power Tools)**: Topics 11 – 15 (Type Hinting, Bytecode, Standard Library, Profiling, Pytest).

### 2. 💻 Hands-On Interactive Practice
Every module inside `core-topics/` contains a `practice/` directory with starter code and matching `pytest` unit tests (`test_p*.py`).

Run tests across all topics using `pytest`:
```bash
pytest
```
Or run tests for a specific topic:
```bash
pytest core-topics/04-oop-classes-dunder-methods/practice
```

### 3. 🏢 Real-World Company Focus (`real-interview-q/`)
Check `real-interview-q/interview-questions.md` for company-tagged questions (**Google**, **Meta**, **Amazon**, **Microsoft**, **Netflix**, **Databricks**, **OpenAI**, **Uber**).

### 4. ⚡ Low-Latency & High Performance (`high-performance-python.md`)
For senior roles, systems engineering, or quant developer interviews, study `high-performance-python.md` for CPython allocation strategies, GIL contention, zero-copy `memoryview`, and C-extensions.

---

## 🎓 Difficulty Progression

- 🟢 **Beginner**: Data types, pass-by-object-reference, list comprehensions, basic functions, simple classes.
- 🟡 **Intermediate**: Closures, decorators, generator expressions, dunder methods, exception hierarchies, `contextlib`, `itertools`/`functools`.
- 🔴 **Advanced**: CPython memory management (PyMalloc, arenas, generational GC), GIL mechanics, MRO (C3 linearization), Metaclasses, Asyncio event loop, disassembling bytecode (`dis`), static type system & generics.
