import threading
from p1_concurrency import ThreadSafeCounter

def test_thread_safe_counter():
    counter = ThreadSafeCounter()
    threads = []

    def worker():
        for _ in range(1000):
            counter.increment()

    for _ in range(10):
        t = threading.Thread(target=worker)
        threads.append(t)
        t.start()

    for t in threads:
        t.join()

    assert counter.value == 10000

if __name__ == "__main__":
    test_thread_safe_counter()
    print("08 concurrency tests passed!")
