# Topic 11 — Real Interview Questions & Answers

### Company Tags: Meta, Microsoft

#### Q1 [Meta]: Define a `Protocol` for a key-value `CacheProtocol` and write a generic function that accepts any compliant cache.
```python
from typing import Protocol, TypeVar, Optional

K = TypeVar('K')
V = TypeVar('V')

class CacheProtocol(Protocol[K, V]):
    def get(self, key: K) -> Optional[V]:
        ...
    def set(self, key: K, value: V) -> None:
        ...

class DictCache:
    def __init__(self):
        self._data = {}
    def get(self, key: str) -> Optional[int]:
        return self._data.get(key)
    def set(self, key: str, value: int) -> None:
        self._data[key] = value

def populate_cache(cache: CacheProtocol[str, int]) -> None:
    cache.set("a", 100)

c = DictCache()
populate_cache(c)
assert c.get("a") == 100
```
