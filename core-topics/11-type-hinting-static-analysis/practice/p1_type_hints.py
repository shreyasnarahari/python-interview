"""
Practice 11: Generic Pipeline & Protocols
========================================
"""

from typing import Protocol, TypeVar, List

T = TypeVar('T')

class Comparable(Protocol):
    def __lt__(self, other: any) -> bool:
        ...

def find_min(items: List[T]) -> T:
    """Find minimum item in a list using type-safe comparison."""
    if not items:
        raise ValueError("Empty list")
    min_item = items[0]
    for item in items[1:]:
        if item < min_item:
            min_item = item
    return min_item
