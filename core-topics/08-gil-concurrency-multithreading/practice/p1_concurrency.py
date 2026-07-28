"""
Practice 08: Thread-Safe Shared Counter
======================================
"""

import threading

class ThreadSafeCounter:
    def __init__(self):
        self._count = 0
        self._lock = threading.Lock()

    def increment(self):
        with self._lock:
            self._count += 1

    @property
    def value(self):
        with self._lock:
            return self._count
