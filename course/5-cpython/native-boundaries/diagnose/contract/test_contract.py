from pathlib import Path

import pytest

from tests.native import SANITIZER, compiled, output, with_faults

START = """
import sys
from collections import Counter
from tally import tally

class Item:
    pass
"""


@pytest.fixture
def source(subject_path: Path) -> Path:
    return subject_path / "tally.c"


@pytest.mark.keeps
def test_results(source: Path) -> None:
    code = """
first, second = Item(), Item()
for items in ([], "abca", [1, 1.0, True, "1"], (first, second, first), {1: 2}, range(3), [5] * 999):
    assert tally(items) == dict(Counter(iter(items))), items
assert list(tally("cab")) == ["c", "a", "b"]
assert tally(number % 2 for number in range(2_001)) == {0: 1001, 1: 1000}
"""
    output(compiled(source), START + code)


def test_errors_come_through(source: Path) -> None:
    code = """
class Broken:
    def __hash__(self):
        raise LookupError("hash")

def fails():
    yield 1
    raise ZeroDivisionError

found = []
for items in (None, 5, [1, []], [Broken()], fails()):
    try:
        found.append(tally(items))
    except Exception as error:
        found.append(type(error).__name__)
print(*found)
"""
    expected = "TypeError TypeError TypeError LookupError ZeroDivisionError"
    assert output(compiled(source), START + code) == expected


def test_nothing_is_lost(source: Path) -> None:
    code = """
items = [Item() for _ in range(5)] * 300 + [10**30] * 3000
before = [sys.getrefcount(item) for item in items], sys.getrefcount(items)
assert max(tally(items).values()) == 3000
assert ([sys.getrefcount(item) for item in items], sys.getrefcount(items)) == before
for _ in range(5):
    tally(items)
blocks = sys.getallocatedblocks()
for _ in range(100):
    tally(items)
print(sys.getallocatedblocks() - blocks)
"""
    assert int(output(compiled(source), START + code)) < 50


def test_nothing_is_lost_after_an_error(source: Path) -> None:
    code = """
def fails(items):
    yield from items
    raise ZeroDivisionError

item, wrong = Item(), []
inputs = [lambda: [item, wrong], lambda: fails([item]), lambda: 5]
def attempt():
    for make in inputs:
        try:
            tally(make())
        except (TypeError, ZeroDivisionError):
            pass
        else:
            raise AssertionError("no error")
attempt()
before = sys.getrefcount(item), sys.getrefcount(wrong)
blocks = sys.getallocatedblocks()
for _ in range(500):
    attempt()
assert (sys.getrefcount(item), sys.getrefcount(wrong)) == before
print(sys.getallocatedblocks() - blocks)
"""
    assert int(output(compiled(source), START + code)) < 50


def test_every_allocation_can_fail(source: Path) -> None:
    code = """
import ctypes
import tally as module
left = ctypes.c_long.in_dll(ctypes.PyDLL(module.__file__), "contract_faults_left")
items = ["a", "b", "a"] * 5
for number in range(200):
    left.value = number
    try:
        result = tally(items)
    except MemoryError:
        continue
    if left.value < 0:
        sys.exit(f"allocation {number} has failed, and nobody has noticed")
    break
left.value = -1
assert result == {"a": 10, "b": 5}
print(number)
"""
    assert int(output(with_faults(source), START + code)) >= 3


@pytest.mark.keeps
def test_the_sanitizer_finds_nothing(source: Path) -> None:
    code = """
for size in (1, 10, 700):
    items = [str(number) * 9 for number in range(size)] * 3
    assert tally(items) == dict(Counter(items))
assert tally(["a", "b"] * 5_000) == {"a": 5_000, "b": 5_000}
"""
    output(compiled(source, *SANITIZER), START + code, sanitized=True)
