"""Reference for threads-and-races/build.

The lock protects two dictionaries, and only them. The slow part, compute(), runs without the
lock. A Future stands in for a value that is still being computed: it is published under the
lock, so exactly one thread finds the key missing.

Alternative: one lock per key. It needs a second lock to create the key locks safely and a rule
for when to delete them, so it is more code for the same behavior.
"""

import threading
from collections import OrderedDict
from collections.abc import Callable, Hashable
from concurrent.futures import Future


class ComputeCache[K: Hashable, V]:
    """Remember the results of slow computations."""

    def __init__(self, capacity: int) -> None:
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self._capacity = capacity
        self._lock = threading.Lock()
        self._values: OrderedDict[K, V] = OrderedDict()
        self._running: dict[K, Future[V]] = {}

    def __len__(self) -> int:
        with self._lock:
            return len(self._values)

    def get_or_compute(self, key: K, compute: Callable[[], V]) -> V:
        with self._lock:
            if key in self._values:
                self._values.move_to_end(key)
                return self._values[key]
            running = self._running.get(key)
            if running is None:
                mine = self._running[key] = Future[V]()
        if running is not None:
            return running.result()
        try:
            value = compute()
        except BaseException as error:
            with self._lock:
                del self._running[key]
            mine.set_exception(error)
            raise
        with self._lock:
            del self._running[key]
            self._values[key] = value
            if len(self._values) > self._capacity:
                self._values.popitem(last=False)
        mine.set_result(value)
        return value
