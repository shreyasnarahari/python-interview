"""
Practice 04: OOP & Dunder Methods Implementation
===============================================
"""

class SmartBuffer:
    """
    A custom container supporting list-like indexing, length,
    string representation, and equality comparison.
    """
    __slots__ = ('_data',)

    def __init__(self, items=None):
        self._data = list(items) if items else []

    def __len__(self):
        return len(self._data)

    def __getitem__(self, index):
        return self._data[index]

    def __setitem__(self, index, value):
        self._data[index] = value

    def __eq__(self, other):
        if not isinstance(other, SmartBuffer):
            return False
        return self._data == other._data

    def __repr__(self):
        return f"SmartBuffer({self._data})"
