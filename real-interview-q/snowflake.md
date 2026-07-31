# Snowflake / Palantir — Enterprise Data & Systems Questions

## Company Focus & Interview Philosophy
Snowflake and Palantir test developers on **low-level data structures**, **bytecode disassembly**, **generator pipelines**, and **custom serialization protocol performance**.

---

## Question 1: Disassembling Instruction Counters (CPython VM)
**Difficulty**: Hard  
**Round**: Systems Performance  

### Question
Write a function `analyze_bytecode_instructions(func)` using `dis.get_instructions` that returns a dictionary mapping opcode names to their call frequency in a target function.

### Detailed Technical Explanation
The `dis` module provides `get_instructions(func)`, which yields `Instruction` objects containing opcode details (`opname`, `opcode`, `argval`).

### Verified Solution
```python
import dis
from collections import Counter
from typing import Callable, Dict

def analyze_bytecode_instructions(func: Callable) -> Dict[str, int]:
    """
    Disassemble func and return opcode occurrence counts.
    """
    instructions = dis.get_instructions(func)
    counts = Counter(instr.opname for instr in instructions)
    return dict(counts)

# Verification Tests
def sample_calculator(a: int, b: int) -> int:
    result = a * b + 10
    return result

op_stats = analyze_bytecode_instructions(sample_calculator)
assert "LOAD_FAST" in op_stats
assert "RETURN_VALUE" in op_stats
```
