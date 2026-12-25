"""Compare the peak memory of cyclic garbage. Run this file once with each interpreter."""

import gc
import resource
import sys


class Node:
    __slots__ = ("me", "pad")
    me: "Node"
    pad: bytearray


def churn(count: int) -> None:
    for _ in range(count):
        node = Node()
        node.me = node
        node.pad = bytearray(2000)


def main() -> None:
    keep = [[index] for index in range(300_000)]
    churn(400_000)
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024
    print(sys.version.split()[0], gc.get_threshold(), f"peak {peak} MB", len(keep))


if __name__ == "__main__":
    main()
