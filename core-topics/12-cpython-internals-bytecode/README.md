# Module 12: CPython Internals & Bytecode

## Overview & Mental Model
Python source code is compiled into **bytecode** before execution by the CPython virtual machine. Understanding the compilation pipeline, frame evaluation loop, and disassembling bytecode (`dis`) reveals how Python executes code under the hood.

---

## 1. CPython Compilation Pipeline

```
Source Code (.py) ---> Lexer/Parser ---> AST (Abstract Syntax Tree) ---> Bytecode Compiler ---> Code Object (__code__) ---> Evaluation Loop (ceval.c)
```

1. **Tokens & AST**: Source code is parsed into tokens and built into an Abstract Syntax Tree (`ast` module).
2. **Code Object (`__code__`)**: Contains compiled bytecode instructions (`co_code`), local variable names (`co_varnames`), constants (`co_consts`), and line numbers.
3. **Frame Objects (`PyFrameObject`)**: Represents runtime execution stack frames (`sys._getframe()`).

---

## 2. Disassembling Bytecode (`dis` module)

```python
import dis

def add(a, b=10):
    return a + b

dis.dis(add)
```

**Bytecode Output**:
```
  2           0 LOAD_FAST                0 (a)
              2 LOAD_FAST                1 (b)
              4 BINARY_OP                0 (+)
              8 RETURN_VALUE
```

- `LOAD_FAST 0`: Loads local variable at array index 0 (`a`) onto the evaluation stack ($O(1)$ lookup).
- `LOAD_GLOBAL`: Searches global/builtin dicts ($O(1)$ hash lookup, slower than `LOAD_FAST`).
- `BINARY_OP`: Invokes corresponding C function (e.g., `PyNumber_Add`).

---

## 3. Anatomy of `PyObject`
Every Python object in C is represented by a C struct starting with `PyObject`:

```c
typedef struct _object {
    _PyObject_HEAD_EXTRA
    Py_ssize_t ob_refcnt;          // Reference counter
    struct _typeobject *ob_type;   // Pointer to object type struct
} PyObject;
```
- For variable-size objects (`list`, `str`, `dict`), `PyVarObject` adds an `ob_size` field tracking item count.
