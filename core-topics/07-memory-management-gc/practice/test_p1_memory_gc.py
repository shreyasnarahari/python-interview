import gc
from p1_memory_gc import WeakCache

class SampleData:
    def __init__(self, value):
        self.value = value

def test_weak_cache_behavior():
    cache = WeakCache()
    item1 = SampleData("keep_alive")
    cache.set("k1", item1)

    assert cache.get("k1") is item1
    assert len(cache) == 1

    cache.set("k2", SampleData("temp"))
    gc.collect()

    assert cache.get("k2") is None

if __name__ == "__main__":
    test_weak_cache_behavior()
    print("07 memory gc tests passed!")
