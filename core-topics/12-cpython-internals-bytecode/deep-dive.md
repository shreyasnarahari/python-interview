# Deep-Dive: CPython Internals & Bytecode

## 1. Executive Summary & Core Philosophy
Python is an interpreted language executing on the **CPython Virtual Machine**. CPython compiles Python source code into an intermediate stack-based **bytecode**, which is evaluated inside a main execution loop written in C (`ceval.c`).

---

## 2. CPython Compilation Pipeline

```
Source Code (.py) ---> Tokenizer ---> AST (Abstract Syntax Tree) ---> Bytecode Compiler ---> Code Object (__code__) ---> Evaluation Loop (ceval.c)
```

1. **Tokenizer & Parser**: Reads source bytes, converts them to tokens, and builds an Abstract Syntax Tree (`ast` module).
2. **Compiler**: Translates the AST into stack-based bytecode instructions stored in a Code Object (`PyCodeObject`).
3. **Evaluation Loop (`ceval.c`)**: The C execution loop (`_PyEval_EvalFrameDefault`) evaluates bytecode instructions on stack frames (`PyFrameObject`).

---

## 3. Disassembling Bytecode (`dis` module)

The `dis` standard library module disassembles code objects into human-readable opcodes.

```python
import dis

def compute_square(x):
    return x * x

dis.dis(compute_square)
```

### Disassembly Output Analysis
```
  2           0 LOAD_FAST                0 (x)
              2 LOAD_FAST                0 (x)
              4 BINARY_OP                5 (*)
              8 RETURN_VALUE
```

- `LOAD_FAST 0`: Loads local variable at array index 0 (`x`) onto the evaluation stack.
- `BINARY_OP 5`: Pops the top two stack values, multiplies them using C-level `PyNumber_Multiply`, and pushes the result back onto the stack.
- `RETURN_VALUE`: Pops top stack value and returns it to caller frame.

---

## 4. Local vs Global Bytecode Performance

Understanding bytecode reveals why local variables are faster than global lookups:

```python
# LOCAL LOOKUP (LOAD_FAST):
# Fetches variable from a fixed C array on PyFrameObject using an integer index.
# Time Complexity: O(1) direct C array offset.

# GLOBAL LOOKUP (LOAD_GLOBAL):
# Performs dictionary bucket lookups on globals() hashtable, then builtins() hashtable.
# Time Complexity: O(1) hash lookup, but incurs dictionary hashing & string matching overhead.
```

---

## 5. Code Objects (`PyCodeObject`) Anatomy

Every function object (`PyFunctionObject`) contains a `__code__` attribute pointing to its compiled `PyCodeObject`:

- `co_code`: Raw byte sequence of opcodes and arguments.
- `co_consts`: Tuple containing literal constants referenced in the function.
- `co_varnames`: Tuple of local variable names.
- `co_names`: Tuple of global/attribute names referenced.
- `co_stacksize`: Maximum evaluation stack depth required.
- `co_flags`: Flag bitmask (e.g., CO_COROUTINE, CO_VARARGS, CO_VARKEYWORDS).

```python
def example(a, b=10):
    msg = "hello"
    return a + b

print(example.__code__.co_varnames)  # ('a', 'b', 'msg')
print(example.__code__.co_consts)    # (None, 10, 'hello')
```

---

## 6. Python 3.11+ Adaptive Interpreter (PEP 659)

Python 3.11 introduced **Specializing Adaptive Bytecode**:
1. Standard bytecode opcodes start in an unspecialized state.
2. If an instruction executes repeatedly with identical operand types (monomorphic behavior), the interpreter dynamically overwrites the opcode with a specialized opcode (e.g., `BINARY_OP_ADD_INT`).
3. Specialized opcodes bypass generic C type dispatch and execute optimized fast-paths, achieving $10-60\%$ execution speedups.
