# Topic 14 — Hard Questions

### Q1: What is PyPy, and how does its JIT compiler differ from CPython?
**Answer**:
PyPy is an alternative Python interpreter written in RPython that uses a **Tracing Just-In-Time (JIT) Compiler**.
While CPython interprets bytecode step-by-step in `ceval.c`, PyPy's JIT identifies frequently executed loops at runtime and compiles Python bytecode directly into optimized native machine code, achieving $2\times$ to $10\times$ speedups for CPU-bound tasks.
