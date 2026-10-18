import gc
import weakref


class Node:
    def __init__(self) -> None:
        self.link: Node | None = None


def main() -> None:
    first = Node()
    second = Node()
    first.link = second
    second.link = first
    reference = weakref.ref(first)
    del first, second
    gc.collect()
    assert reference() is None
