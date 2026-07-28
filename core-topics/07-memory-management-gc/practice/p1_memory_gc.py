"""
Practice 07: Memory Management & Weak Reference Cache
======================================================
"""

import weakref

class WeakCache:
    """
    An in-memory cache using WeakValueDictionary.
    Values are automatically removed when no external references exist.
    """
    def __init__(self):
        self._cache = weakref.WeakValueDictionary()

    def set(self, key, obj):
        self._cache[key] = obj

    def get(self, key):
        return self._cache.get(key, None)

    def __len__(self):
        return len(self._cache)
