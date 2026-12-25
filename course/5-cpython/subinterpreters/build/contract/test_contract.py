"""Everything runs in a process of its own, because pools need modules that can be imported."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HAS_INTERPRETERS = sys.version_info >= (3, 14)
WAYS = ["serial", "threads", "processes", "interpreters"]
each_way = pytest.mark.parametrize("way", WAYS if HAS_INTERPRETERS else WAYS[:3])
JOBS = """
import os, sys, threading, time

SEEN = []

def square(number):
    return number * number

def slow_at_first(number):
    time.sleep(0.05 if number == 0 else 0)
    return number

def fail_for_large(number):
    if number >= 2:
        time.sleep(0.05 if number == 2 else 0)
        raise LookupError(f"no {number}")
    return number

def interpreter():
    if sys.version_info < (3, 14):
        return 0
    from concurrent import interpreters
    return interpreters.get_current().id

def where(number):
    SEEN.append(number)
    time.sleep(0.02)
    return os.getpid(), interpreter(), threading.get_ident()

def mark(view):
    kind = type(view).__name__
    if kind == "memoryview":
        view[0] = 255
    return kind, len(view), sum(view)
"""


@pytest.fixture
def folder(subject_path: Path, tmp_path: Path) -> Path:
    shutil.copyfile(subject_path, tmp_path / "submission.py")
    (tmp_path / "jobs.py").write_text(JOBS, encoding="utf-8")
    return tmp_path


def execute(folder: Path, code: str) -> str:
    """Run code as the main program. What it prints is the result."""
    lines = ["import jobs, sys", "from submission import JobError, computes_in_parallel, run"]
    lines += ["if __name__ == '__main__':", *(f"    {line}" for line in code.splitlines())]
    (folder / "script.py").write_text("\n".join(lines), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "script.py"],
        cwd=folder,
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    if result.returncode:
        pytest.fail(result.stderr[-3000:], pytrace=False)
    assert "Warning" not in result.stderr, result.stderr[-3000:]
    return result.stdout.strip()


@each_way
def test_results_in_order(folder: Path, way: str) -> None:
    code = f"""
print(run({way!r}, jobs.square, range(20)))
print(run({way!r}, jobs.slow_at_first, [0, 1, 2, 3], workers=2), run({way!r}, jobs.square, []))
"""
    squares = [number * number for number in range(20)]
    assert execute(folder, code).splitlines() == [str(squares), "[0, 1, 2, 3] []"]


@each_way
def test_the_first_failure(folder: Path, way: str) -> None:
    code = f"""
try:
    run({way!r}, jobs.fail_for_large, range(6), workers=3)
except JobError as error:
    cause = error.__cause__
    print(error.position, type(cause).__name__, cause)
    print("LookupError" in str(error), "no 2" in str(error))
"""
    assert execute(folder, code).splitlines() == ["2 LookupError no 2", "True True"]


@each_way
def test_where_the_jobs_run(folder: Path, way: str) -> None:
    code = f"""
here = jobs.where(0)
jobs.SEEN.clear()
places = set(run({way!r}, jobs.where, range(12), workers=3))
print(len({{place[0] for place in places}}), len({{place[1] for place in places}}), len(places))
print(any(place[0] == here[0] for place in places), len(jobs.SEEN))
"""
    first, second = execute(folder, code).splitlines()
    processes, interpreters, places = map(int, first.split())
    assert 1 <= places <= (1 if way == "serial" else 3)
    if way != "serial":
        assert places >= 2, "only one worker has done anything"
    assert processes == (places if way == "processes" else 1)
    assert interpreters == (places if way == "interpreters" else 1)
    shares_modules = way in ("serial", "threads")
    assert second == f"{way != 'processes'} {12 if shares_modules else 0}"


@each_way
def test_views_are_not_copied(folder: Path, way: str) -> None:
    code = f"""
data = bytearray(b"\\1" * 100)
view = memoryview(data)
print(run({way!r}, jobs.mark, [view[:50], view[50:]], workers=2), data[0], data[50])
"""
    if way == "processes":
        expected = "[('bytes', 50, 50), ('bytes', 50, 50)] 1 1"
    else:
        expected = "[('memoryview', 50, 304), ('memoryview', 50, 304)] 255 255"
    assert execute(folder, code) == expected


@each_way
def test_nothing_is_left(folder: Path, way: str) -> None:
    code = f"""
import multiprocessing, threading
def alive():
    others = 0
    if sys.version_info >= (3, 14):
        from concurrent import interpreters
        others = len(interpreters.list_all()) - 1
    return threading.active_count() - 1, len(multiprocessing.active_children()), others
run({way!r}, jobs.square, range(5))
print(*alive())
try:
    run({way!r}, jobs.fail_for_large, range(9))
except JobError:
    pass
print(*alive())
"""
    assert execute(folder, code).splitlines() == ["0 0 0", "0 0 0"]


def test_what_computes_in_parallel(folder: Path) -> None:
    code = """
print(*map(computes_in_parallel, ("serial", "processes", "interpreters")))
gil = getattr(sys, "_is_gil_enabled", lambda: True)()
print(computes_in_parallel("threads") is not gil)
# The same build can run with and without the GIL, so ask at the moment of the call.
for enabled in (True, False):
    sys._is_gil_enabled = lambda: enabled
    print(computes_in_parallel("threads"))
"""
    expected = [f"False True {HAS_INTERPRETERS}", "True", "False", "True"]
    assert execute(folder, code).splitlines() == expected


def test_what_does_not_exist(folder: Path) -> None:
    code = """
for call in (lambda: run("magic", jobs.square, [1]), lambda: computes_in_parallel("magic")):
    try:
        call()
    except ValueError as error:
        print("ValueError", "magic" in str(error))
if sys.version_info < (3, 14):
    try:
        run("interpreters", jobs.square, [1])
    except RuntimeError as error:
        print("RuntimeError", "3.14" in str(error))
else:
    print("RuntimeError", run("interpreters", jobs.square, [1]) == [1])
"""
    assert execute(folder, code).splitlines() == ["ValueError True"] * 2 + ["RuntimeError True"]
