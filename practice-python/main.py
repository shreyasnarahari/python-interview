"""
Practice Python Sandbox
======================
Use this scratchpad script to experiment with Python concepts,
CPython bytecodes, reference counts, or custom memory benchmarks.
"""

import sys
import gc
import dis

def inspect_object(obj):
    print(f"Object Value: {obj}")
    print(f"Object Type:  {type(obj)}")
    print(f"Object ID:    {hex(id(obj))}")
    print(f"Ref Count:    {sys.getrefcount(obj) - 1}")  # subtract 1 for getrefcount arg reference

def main():
    print("--- Python Practice Sandbox ---")
    num = 42
    inspect_object(num)
    
    print("\n--- Disassembling Bytecode Example ---")
    code = lambda a, b: a + b
    dis.dis(code)

if __name__ == "__main__":
    main()
