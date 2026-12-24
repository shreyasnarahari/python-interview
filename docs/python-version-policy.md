# Python and CPython version policy

The curriculum targets **Python 3.12+** and tests its reference solutions on CPython 3.12, 3.13, 3.14, and 3.15. The default development interpreter is CPython 3.15.

Every technical claim belongs to one of four categories:

- **Language semantics**: guaranteed by Python, independent of a particular interpreter.
- **CPython implementation**: an observation tied to a named CPython version and build.
- **Ecosystem**: behavior supplied by a third-party tool or library.
- **Historical**: useful when maintaining older code, but not the default style for new work.

Bytecode, reference counting, cyclic GC, memory allocation, identity, interning, GIL behavior, and free-threaded execution are implementation topics. Lessons about them must identify the applicable versions and cite primary sources. Free-threaded experiments are optional and never assumed to describe a default build.

Performance claims require a workload, interpreter, platform, and repeatable measurement. “Zero-copy” means that payload bytes are not copied; it does not mean that no Python view or descriptor object is allocated.
