"""Test a release of system/ the way its users get it: built, installed, and from outside."""

from __future__ import annotations

import importlib
import re
import shutil
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from functools import cache
from importlib.metadata import version
from pathlib import Path
from types import ModuleType

from course_layout import RELEASES, ROOT, Exercise
from tests.packages import Installed, install, new_folder, run

NAME = "streamforge"
_GENERATED = shutil.ignore_patterns("build", "dist", "*.egg-info", "__pycache__")
_TEST_LINE = re.compile(r"^(PASSED|FAILED|ERROR) \S+?::(\w+)", re.MULTILINE)


@cache
def project(submission: Path) -> Path:
    """The complete project. A mutant has only the files in which it differs from the reference.

    A file that is empty in the mutant and ends in ".removed" says that this file is missing.
    """
    if not (submission / "rejected-by.txt").is_file():
        return submission
    folder = new_folder() / "project"
    exercise = Exercise(submission.parents[1])
    shutil.copytree(exercise.solution, folder, ignore=_GENERATED)
    shutil.copytree(submission, folder, ignore=_GENERATED, dirs_exist_ok=True)
    for mark in folder.rglob("*.removed"):
        mark.with_suffix("").unlink()
        mark.unlink()
    return folder


@cache
def release(submission: Path, *, python: str | Path = sys.executable) -> Installed:
    """Build and install the submission, with pytest beside it.

    Complete submissions are built from their source distribution, which shows missing files.
    Mutants are not about that, and there are many of them, so they take the direct way.
    """
    tools = (f"pytest=={version('pytest')}",)
    whole = project(submission) == submission
    return install(project(submission), python=python, tools=tools, from_sdist=whole)


@cache
def together(submission: Path, *others: Path) -> Installed:
    """The submission in one environment with other packages, such as those that have plugins."""
    return install(project(submission), extra=others)


@contextmanager
def imported(package: Installed) -> Iterator[ModuleType]:
    """Import the installed package into this process. Afterwards, its modules are gone again."""
    path = str(package.site_packages)
    sys.path.insert(0, path)
    importlib.invalidate_caches()
    try:
        module = importlib.import_module(NAME)
        assert str(module.__file__).startswith(path), "this is not the installed package"
        yield module
    finally:
        sys.path.remove(path)
        for name in [name for name in sys.modules if name.partition(".")[0] == NAME]:
            del sys.modules[name]


def suite(name: str) -> Path:
    """The tests that a client of a release has written. They use only its public interface."""
    return ROOT / "system" / name / "client_tests"


def earlier(name: str) -> tuple[str, ...]:
    return RELEASES[: RELEASES.index(name)]


def failures(package: Installed, tests: Path, *options: str) -> set[str]:
    """Run the tests in a folder of their own, against the installed package only.

    The result has the names of all tests that failed. "?" stands for tests that cannot even run.
    """
    folder = new_folder()
    shutil.copytree(tests, folder / "tests", ignore=_GENERATED)
    quiet = ("-m", "pytest", "-q", "-rA", "-p", "no:cacheprovider", "--import-mode=importlib")
    result = run((package.python, *options, *quiet, "tests"), folder)
    found = _TEST_LINE.findall(result.stdout)
    failed = {name for outcome, name in found if outcome != "PASSED"}
    if not found or result.returncode not in (0, 1):
        failed.add(f"?\n{result.stdout}{result.stderr}")
    return failed


def type_report(package: Installed, usage: str) -> list[str]:
    """Return where strict mypy and the expectations about a client of the package disagree.

    A line in "usage" that must be an error ends in "# rejected".
    """
    folder = new_folder()
    (folder / "usage.py").write_text(usage, encoding="utf-8")
    command = [sys.executable, "-m", "mypy", "--strict", "--config-file=", "--cache-dir=cache"]
    result = run([*command, "--python-executable", package.python, "usage.py"], folder)
    if result.returncode not in (0, 1):
        return [f"mypy could not run: {result.stdout}{result.stderr}"]
    lines = usage.splitlines()
    expected = {number for number, line in enumerate(lines, 1) if line.endswith("# rejected")}
    found = {
        int(number): text
        for number, text in re.findall(r"^usage\.py:(\d+): error: (.*)$", result.stdout, re.M)
    }
    report = [
        f"rejects a correct use: {lines[number - 1].strip()!r} ({text})"
        for number, text in found.items()
        if number not in expected
    ]
    return report + [
        f"accepts a wrong use: {lines[number - 1].strip()!r}"
        for number in sorted(expected - found.keys())
    ]


def source_errors(submission: Path) -> str:
    """What strict mypy says about the source of the project itself."""
    source = project(submission) / "src"
    command = [sys.executable, "-m", "mypy", "--strict", "--config-file=", "--cache-dir"]
    result = run([*command, new_folder(), NAME], source)
    return "" if result.returncode == 0 else result.stdout + result.stderr
