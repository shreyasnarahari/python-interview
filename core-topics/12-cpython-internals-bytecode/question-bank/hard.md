# Topic 12 — Hard Questions

### Q1: What is the Python evaluation loop (`ceval.c`), and how does Python 3.11+ Specialization / Adaptive Bytecode work?
**Answer**:
The evaluation loop (`_PyEval_EvalFrameDefault` in `ceval.c`) is a giant C `switch` statement executing bytecode instructions on stack frames.
In Python 3.11+ (PEP 659 Adaptive Interpreter), frequently executed opcodes are dynamically specialized at runtime into high-speed inline instructions (e.g., `BINARY_OP_ADD_INT`) if types remain monomorphic, bypassing generic C method dispatch overhead.
