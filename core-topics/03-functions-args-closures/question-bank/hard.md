# Topic 03 — Hard Questions

### Q1: How does CPython implement cell objects in closures under the hood?
**Answer**:
When CPython compiles a function that contains free variables accessed by inner closures, it marks those variables in the code object's `co_freevars` / `co_cellvars`.
Instead of storing the variable value directly on the frame stack, CPython wraps the object reference inside a `PyCellObject` struct. The inner function's `__closure__` attribute holds a tuple of these cell objects, providing indirect pointer access even after the parent frame is popped off the execution stack.
