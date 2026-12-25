"""Reference for free-threading/gate.

A stress test on a normal build would most likely find none of these: the GIL makes the bad
moments rare. With locks inside, each method is safe alone. A caller that combines two of them,
for example latest() and then drain(), still has a race between the two calls.
"""

from collections.abc import Callable
from dataclasses import dataclass
from itertools import count, cycle
from typing import Any, Protocol


class Lab(Protocol):
    def new(self) -> Any:
        """Create a Metrics object."""

    def interleave[T](self, action: Callable[[], object], other: Callable[[], T]) -> list[T]:
        """Run action(), and other() in a second thread before each of its lines."""


@dataclass(frozen=True)
class Finding:
    needs_lock: bool
    reason: str


AUDIT: dict[str, Finding] = {
    "count": Finding(
        True, "It reads the old value and writes a new one later. An update in between is lost."
    ),
    "log": Finding(
        False, "It is a single append to a list that is never replaced, which CPython does whole."
    ),
    "drain": Finding(
        True,
        "An event that arrives between the copy and clear() is deleted without being returned.",
    ),
    "latest": Finding(
        True, "It checks that there is an event and reads it later. drain() can empty the list."
    ),
    "configure": Finding(
        False, "It builds a new tuple first and then replaces one reference, so readers see all."
    ),
    "spread": Finding(
        True, "It reads the limits twice, so the two numbers can come from different settings."
    ),
}


def count_loses_updates(lab: Lab) -> None:
    metrics = lab.new()
    others = lab.interleave(lambda: metrics.count("hit"), lambda: metrics.count("hit"))
    assert metrics.count("hit") == len(others) + 2


def drain_loses_events(lab: Lab) -> None:
    metrics, numbers = lab.new(), count()
    drained: list[str] = []
    logged = lab.interleave(
        lambda: drained.extend(metrics.drain()), lambda: metrics.log(str(next(numbers)))
    )
    assert len(drained) + len(metrics.drain()) == len(logged)


def latest_reads_an_empty_list(lab: Lab) -> None:
    metrics = lab.new()
    metrics.log("start")
    calls = count()

    def drain_after_the_check() -> None:
        if next(calls) == 1:
            metrics.drain()

    lab.interleave(metrics.latest, drain_after_the_check)


def spread_mixes_two_settings(lab: Lab) -> None:
    metrics = lab.new()
    settings = cycle([[1, 2], [100, 103]])
    found: list[int] = []
    lab.interleave(
        lambda: found.append(metrics.spread()), lambda: metrics.configure(next(settings))
    )
    assert found[0] in {0, 1, 3}


PROOFS: dict[str, Callable[[Lab], None]] = {
    "count": count_loses_updates,
    "drain": drain_loses_events,
    "latest": latest_reads_an_empty_list,
    "spread": spread_mixes_two_settings,
}
