# Bytecode and frames

**Category: versioned CPython implementation.** CPython compiles source into code objects containing bytecode, constants, names, and local-variable metadata. Frames provide execution state; exact instructions and specialization details vary by CPython release.

```python verified
import dis

def increment(value: int) -> int:
    return value + 1

names = [instruction.opname for instruction in dis.get_instructions(increment)]
assert "RETURN_VALUE" in names
assert increment.__code__.co_argcount == 1
```

Do not paste one version's disassembly as timeless output. Python 3.11 introduced specializing adaptive interpretation (PEP 659), and later releases continue to change generated and specialized instructions.

`dis` explains implementation choices and can suggest a hypothesis, such as why an operation performs repeated lookups. It does not prove that changing those lookups improves a real workload. The interpreter, hardware, specialization, and library implementation all matter.

Use `sys._getframe` only for diagnostics or carefully justified tooling; frame inspection couples code to CPython implementation details and can affect reference lifetimes.
