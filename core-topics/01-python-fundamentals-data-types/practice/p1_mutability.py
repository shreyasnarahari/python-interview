"""
Practice 1: Pass-by-Object-Reference & Mutability Mechanics
===========================================================
Implement the functions below following the instructions.
"""

def modify_list(lst):
    """Mutate `lst` in place by appending the value 999."""
    lst.append(999)
    return lst

def reassign_list(lst):
    """Reassign `lst` to a new list [999] without modifying original."""
    lst = [999]
    return lst

def safe_default_append(val, target=None):
    """
    Safely append `val` to `target`.
    Avoid the mutable default argument trap (`target=[]`).
    """
    if target is None:
        target = []
    target.append(val)
    return target
