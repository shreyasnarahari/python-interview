import gc
import weakref


class Node:
    def __init__(self) -> None:
        self.link: Node | None = None


def collect_cycle() -> tuple[int, bool]:
    first = Node()
    second = Node()
    first.link = second
    second.link = first
    reference = weakref.ref(first)
    del first, second
    collected = gc.collect()
    return collected, reference() is None
