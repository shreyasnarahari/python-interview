import shutil
import threading
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import pytest

from tests.concurrency import in_thread
from tests.helpers import load_module
from tests.inner_pytest import run_tests

pytestmark = pytest.mark.timeout(60)  # pytest runs inside of these tests

# What random.uniform() returns, one call after the other, over and over again.
RANDOM = {
    "low": "low",
    "high": "high",
    "high, then low": "(high, low)[next(calls) % 2]",
    "falling": "high - (high - low) * min(next(calls), 9) / 9",
}
CONFTEST = """
import itertools
import random

calls = itertools.count()
random.uniform = lambda low, high: {expression}
"""
DAMAGES = {
    "no check of the address": "check_address = lambda address: None",
    "the delay does not grow": "retry_delay = lambda attempt: random.uniform(2, 3)",
    "the delay is too long": "_real = retry_delay\nretry_delay = lambda n: _real(n) * 1.6",
    "failures are not reported": (
        "class Outbox(Outbox):\n"
        "    def close(self):\n"
        "        super().close()\n"
        "        self.failures.clear()\n"
    ),
}


@cache
def outcomes(submission: Path, *, damage: str = "", numbers: str = "") -> dict[str, str]:
    """Run the tests of the submission against its own, possibly damaged, mailer."""
    with TemporaryDirectory() as name:
        folder = Path(name)
        shutil.copyfile(submission / "test_mailer.py", folder / "test_mailer.py")
        source = (submission / "mailer.py").read_text(encoding="utf-8")
        (folder / "mailer.py").write_text(f"{source}\n\n{damage}\n", encoding="utf-8")
        if numbers:
            text = CONFTEST.format(expression=numbers)
            (folder / "conftest.py").write_text(text, encoding="utf-8")
        return run_tests(folder)


@pytest.mark.parametrize("name", RANDOM)
def test_own_tests_pass_for_all_random_numbers(subject_path: Path, name: str) -> None:
    found = outcomes(subject_path, numbers=RANDOM[name])
    assert len(found) >= 4
    assert [test for test, outcome in found.items() if outcome != "passed"] == []


@pytest.mark.parametrize("name", DAMAGES)
def test_own_tests_notice_a_defect(subject_path: Path, name: str) -> None:
    healthy = outcomes(subject_path)
    assert set(healthy.values()) == {"passed"}, "your tests must pass without the defect"
    assert "failed" in outcomes(subject_path, damage=DAMAGES[name]).values(), name


def close(outbox: Any) -> None:
    in_thread(outbox.close).result(timeout=2)


def test_close_always_returns(subject_path: Path) -> None:
    mailer = load_module(subject_path / "mailer.py")
    delivered: list[str] = []

    def deliver(address: str, text: str) -> None:
        if text == "bad":
            raise ConnectionError(address)
        delivered.append(address)

    before = threading.active_count()
    outbox = mailer.Outbox(deliver)
    texts = {"a@x": "bad", "b@x": "fine", "c@x": "bad", "d@x": "fine"}
    for address, text in texts.items():
        outbox.send(address, text)
    close(outbox)
    assert (delivered, outbox.failures) == (["b@x", "d@x"], ["a@x", "c@x"])
    assert threading.active_count() <= before, "the thread is still running after close()"
    close(mailer.Outbox(deliver))


@pytest.mark.keeps
def test_send_does_not_wait_for_the_delivery(subject_path: Path) -> None:
    mailer = load_module(subject_path / "mailer.py")
    release = threading.Event()
    outbox = mailer.Outbox(lambda address, text: release.wait(5) and None)
    try:
        in_thread(outbox.send, "a@x", "hello").result(timeout=1)
        with pytest.raises(ValueError):
            outbox.send("nobody", "hello")
    finally:
        release.set()
    close(outbox)
    assert outbox.failures == []
