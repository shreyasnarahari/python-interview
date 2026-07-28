# Topic 12 — Real Interview Questions & Answers

### Company Tags: Google, OpenAI

#### Q1 [OpenAI]: Write a function `get_opcodes(func)` that uses `dis.get_instructions` to return a list of all opcode names used in a function.
```python
import dis

def get_opcodes(func):
    return [instr.opname for instr in dis.get_instructions(func)]

# Verification
def sample_fn(x):
    return x * 2

opcodes = get_opcodes(sample_fn)
assert "LOAD_FAST" in opcodes
assert "RETURN_VALUE" in opcodes
```
