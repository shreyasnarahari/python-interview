"""
Practice 12: Frame & Code Object Inspection
==========================================
"""

import sys
import dis

def inspect_current_frame_locals():
    """Return local variable dictionary from the calling CPython frame."""
    frame = sys._getframe(1)
    return frame.f_locals

def count_bytecode_instructions(func):
    """Return total number of bytecode instructions in func."""
    instructions = list(dis.get_instructions(func))
    return len(instructions)
