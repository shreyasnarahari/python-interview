# rejected by: test_different_keys_do_not_wait_for_each_other
# rejected by: test_compute_may_use_the_cache
import threading
from collections import OrderedDict
from collections.abc import Callable, Hashable


class ComputeCache[K: Hashable, V]:
    def __init__(self, capacity: int) -> None:
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self._capacity = capacity
        self._lock = threading.Lock()
        self._values: OrderedDict[K, V] = OrderedDict()

    def __len__(self) -> int:
        with self._lock:
            return len(self._values)

    def get_or_compute(self, key: K, compute: Callable[[], V]) -> V:
        with self._lock:
            if key not in self._values:
                self._values[key] = compute()
                if len(self._values) > self._capacity:
                    self._values.popitem(last=False)
            self._values.move_to_end(key)
            return self._values[key]
