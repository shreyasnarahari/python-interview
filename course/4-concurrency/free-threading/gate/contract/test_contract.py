import hashlib
import threading
from collections.abc import Callable
from functools import wraps
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from tests.concurrency import in_thread, look_at_every_line
from tests.helpers import load_module

METRICS = load_module(Path(__file__).parents[1] / "metrics.py")
METHODS = {name for name in vars(METRICS.Metrics) if not name.startswith("_")}
# The answer, in a form that you cannot read by accident: the names that need a lock, sorted and
# joined by spaces.
NEED_A_LOCK = "798a1dc354b81002cd2a918fe56e0edb5c7ec6e9cee7e87ca12bed74b8beb0ac"


def synchronized(cls: type) -> type:
    """A subclass in which every public method holds the same lock."""

    def locked(method: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(method)
        def wrapper(self: Any, *args: Any) -> Any:
            with self.lock:
                return method(self, *args)

        return wrapper

    members = {name: locked(getattr(cls, name)) for name in METHODS}
    return type("Synchronized", (cls,), {**members, "lock": threading.RLock()})


class Lab:
    def __init__(self, cls: type) -> None:
        self.cls = cls

    def new(self) -> Any:
        return self.cls()

    def interleave(self, action: Callable[[], object], other: Callable[[], Any]) -> list[Any]:
        return look_at_every_line(METRICS, action, other)


def run(proof: Callable[[Lab], None], cls: type) -> BaseException | None:
    return in_thread(proof, Lab(cls)).exception(timeout=5)


def test_every_method_is_audited(subject: ModuleType) -> None:
    assert set(subject.AUDIT) == METHODS
    for name, finding in subject.AUDIT.items():
        assert len(finding.reason) >= 40, f"explain {name} in at least 40 characters"


def test_the_right_methods_need_a_lock(subject: ModuleType) -> None:
    names = " ".join(sorted(n for n, finding in subject.AUDIT.items() if finding.needs_lock))
    assert hashlib.sha256(names.encode()).hexdigest() == NEED_A_LOCK, "look at each method again"


def test_every_finding_has_a_proof(subject: ModuleType) -> None:
    assert subject.PROOFS
    assert set(subject.PROOFS) == {n for n, finding in subject.AUDIT.items() if finding.needs_lock}


def test_proofs_fail_without_a_lock(subject: ModuleType) -> None:
    assert subject.PROOFS
    for name, proof in subject.PROOFS.items():
        for _ in range(3):
            assert run(proof, METRICS.Metrics) is not None, f"the proof for {name} finds nothing"


def test_proofs_pass_with_a_lock(subject: ModuleType) -> None:
    assert subject.PROOFS
    for name, proof in subject.PROOFS.items():
        error = run(proof, synchronized(METRICS.Metrics))
        if error is not None:
            pytest.fail(f"the proof for {name} also rejects a correct class: {error!r}")
