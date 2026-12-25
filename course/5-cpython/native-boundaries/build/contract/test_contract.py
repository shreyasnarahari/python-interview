import re
import sysconfig
from pathlib import Path

import pytest

from tests.native import SANITIZER, compiled, output, python, with_faults

FREE_THREADED = bool(sysconfig.get_config_var("Py_GIL_DISABLED"))
EXPECTED = """
from line_starts import line_starts

def expected(data, separator=b"\\n"):
    data = bytes(data)
    after = [index + 1 for index, byte in enumerate(data) if byte == separator[0]]
    return [start for start in [0, *after] if start < len(data)]
"""


@pytest.fixture
def source(subject_path: Path) -> Path:
    return subject_path / "line_starts.c"


def test_results(source: Path) -> None:
    code = """
import array, mmap, random
chance = random.Random(1)
cases = [b"", b"\\n", b"a", b"a\\n", b"a\\nb", b"\\n\\n", b"\\0\\n\\0", b"\\n" * 1000]
cases += [bytes(chance.choices(b"ab\\n\\0", k=chance.randint(0, 300))) for _ in range(200)]
for case in cases:
    for data in (case, bytearray(case), memoryview(case)[3:], array.array("B", case)):
        assert line_starts(data) == expected(data), data
    assert line_starts(case, b"\\0") == expected(case, b"\\0")
    assert line_starts(case, b"\\xff") == expected(case, b"\\xff")
with mmap.mmap(-1, 5000) as file:
    file[:4] = b"a\\nb\\n"
    assert line_starts(file) == [0, 2, 4]
"""
    output(compiled(source), EXPECTED + code)


def test_wrong_arguments(source: Path) -> None:
    code = """
def error(*arguments):
    try:
        return line_starts(*arguments)
    except Exception as error:
        return type(error).__name__
print(error("text"), error(5), error(), error([1]), error(b"a", "b"), error(b"a", b"b", b"c"))
print(error(b"a", b""), error(b"a", b"ab"), error(memoryview(b"abcd")[::2]))
"""
    lines = output(compiled(source), EXPECTED + code).splitlines()
    assert lines == ["TypeError " * 5 + "TypeError", "ValueError ValueError BufferError"]


def test_nothing_is_copied(source: Path) -> None:
    code = """
import tracemalloc
data = bytearray(8_000_000)
tracemalloc.start()
assert line_starts(data) == [0]
print(tracemalloc.get_traced_memory()[1])
"""
    assert int(output(compiled(source), EXPECTED + code)) < 1_000_000


def test_the_buffer_is_released(source: Path) -> None:
    code = """
data = bytearray(b"a\\nb")
line_starts(data)
data.append(1)
for separator in (b"", b"ab", "x", 5):
    try:
        line_starts(data, separator)
    except (ValueError, TypeError):
        pass
    else:
        raise AssertionError("no error for a wrong separator")
    data.append(1)
"""
    output(compiled(source), EXPECTED + code)


def test_every_allocation_can_fail(source: Path) -> None:
    """Let the first allocation fail, then the second one, and so on until none is left."""
    code = """
import ctypes, sys
import line_starts as module
left = ctypes.c_long.in_dll(ctypes.PyDLL(module.__file__), "contract_faults_left")
data = bytearray(b"some text\\n" * 300)
for number in range(5000):
    left.value = number
    try:
        result = line_starts(data)
    except MemoryError:
        data.append(1)  # fails if the buffer is still borrowed
        data.pop()
        continue
    if left.value < 0:
        sys.exit(f"allocation {number} has failed, and nobody has noticed")
    break
left.value = -1
assert result == expected(data)
print(number)
"""
    assert int(output(with_faults(source), EXPECTED + code)) >= 2


def test_no_memory_is_lost(source: Path) -> None:
    code = """
import resource, sys
def used():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024
data, wrong = b"x\\n" * 100_000, b"ab"
before = sys.getrefcount(data), sys.getrefcount(wrong)
for number in range(250):
    line_starts(data)
    try:
        line_starts(data, wrong)
    except ValueError:
        pass
    if number == 20:
        start = used()
assert (sys.getrefcount(data), sys.getrefcount(wrong)) == before
print(used() - start)
"""
    megabytes = int(output(compiled(source), EXPECTED + code))
    assert megabytes < 25, f"the process has grown by {megabytes} MB in 230 calls"


def test_the_sanitizer_finds_nothing(source: Path) -> None:
    code = """
import ctypes
for size in range(1, 200):
    for text in (b"a" * size, b"\\n" * size, b"ab\\n" * size):
        # Python adds a zero after bytes. This array has exactly the size that it says.
        exact = (ctypes.c_char * len(text)).from_buffer_copy(text)
        for data in (text, exact):
            assert line_starts(data) == expected(text)
"""
    output(compiled(source, *SANITIZER), EXPECTED + code, sanitized=True)


def test_data_that_changes_during_the_search(source: Path) -> None:
    """The number of lines at one moment says nothing about the next one."""
    code = """
import threading, time
data = bytearray(b"x" * 300_000)
few, many, stop = b"x" * len(data), b"\\n" * len(data), threading.Event()
def change():
    while not stop.is_set():
        data[:] = many
        data[:] = few
thread = threading.Thread(target=change)
thread.start()
end = time.monotonic() + 1.5
try:
    while time.monotonic() < end:
        found = line_starts(data)
        assert found[0] == 0 and found[-1] < len(data) and len(found) <= len(data)
finally:
    stop.set()
    thread.join()
"""
    output(compiled(source, *SANITIZER), EXPECTED + code, sanitized=True)


@pytest.mark.skipif(FREE_THREADED, reason="this build has no GIL that could be held")
def test_other_threads_can_run(source: Path) -> None:
    """With this switch interval, a thread runs only if another one gives up the GIL."""
    code = """
import sys, threading
sys.setswitchinterval(1000)
data = bytes(100_000_000)
for attempt in range(20):
    ready, ran = threading.Lock(), []
    ready.acquire()
    def wait():
        with ready:
            ran.append(True)
    thread = threading.Thread(target=wait)
    thread.start()
    ready.release()
    line_starts(data)
    during_the_call = bool(ran)
    thread.join()
    if during_the_call:
        break
print(during_the_call)
"""
    assert output(compiled(source), EXPECTED + code) == "True"


def test_it_can_run_without_a_gil(source: Path) -> None:
    text = re.sub(r"/\*.*?\*/|//[^\n]*", "", source.read_text(encoding="utf-8"), flags=re.DOTALL)
    declared = r"Py_mod_gil\s*,\s*Py_MOD_GIL_NOT_USED|SetGIL\([^)]*Py_MOD_GIL_NOT_USED"
    assert re.search(declared, text), "the module does not say that it needs no GIL"
    if FREE_THREADED:
        code = "import sys, line_starts; sys.exit(sys._is_gil_enabled())"
        result = python(compiled(source), code)
        assert result.returncode == 0, "importing the module has switched the GIL on"
