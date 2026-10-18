import threading
from concurrent.futures import ThreadPoolExecutor


def main() -> None:
    state = {"value": 0}
    barrier = threading.Barrier(2)

    def unsafe_increment() -> None:
        current = state["value"]
        barrier.wait(timeout=2)
        state["value"] = current + 1

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda _: unsafe_increment(), range(2)))
    assert state["value"] == 1, "the forced interleaving must lose one update"
