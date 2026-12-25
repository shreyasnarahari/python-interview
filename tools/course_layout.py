"""Where each exercise keeps its starter, reference, mutants and the learner's own copy.

A unit keeps its exercises in build/, diagnose/ and gate/, and system/ has one for each release.
References live in solutions/, and learners edit copies in work/, so that starters stay untouched.
"""

from __future__ import annotations

import os
import re
import sys
import sysconfig
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KINDS = ("starter", "solution", "mutants", "work")
EXERCISES = ("build", "diagnose", "gate")
# All units, in the order in which they should be taken.
COURSE = {
    "1-semantics": ["names-and-calls", "equality-and-hashing", "iteration", "errors-and-resources"],
    "2-object-model": [
        "attribute-lookup",
        "descriptors",
        "operators-and-containers",
        "class-creation",
    ],
    "3-engineering": ["testing-and-debugging", "typing", "packaging", "observability"],
    "4-concurrency": [
        "threads-and-races",
        "processes",
        "asyncio-lifetimes",
        "cancellation-under-load",
        "free-threading",
    ],
    "5-cpython": [
        "execution-and-source",
        "memory-and-gc",
        "performance-investigation",
        "native-boundaries",
        "subinterpreters",
    ],
    "6-systems": ["imports-and-plugins", "api-evolution"],
}
# One package that grows. Each release starts from the reference of the one before.
RELEASES = ("1.0", "1.1", "1.2", "1.3", "2.0")
DEFENCE = ROOT / "assessment" / "defence"
_REJECTED_BY = re.compile(r"^# rejected by: (\w+)$", re.MULTILINE)


def learner_home() -> Path:
    """The folder that holds the learner's work/ and .learn/; tests point it elsewhere."""
    return Path(os.environ.get("LEARN_HOME", ROOT))


def version_key() -> str:
    """Name this interpreter the way claims do: "3.14", or "3.14t" when free-threaded."""
    suffix = "t" if sysconfig.get_config_var("Py_GIL_DISABLED") else ""
    return f"{sys.version_info.major}.{sys.version_info.minor}{suffix}"


def for_this_version(table: Mapping[str, object]) -> object:
    """Read a table whose keys are versions, such as "3.12, 3.13"; KeyError if none fits."""
    for key, value in table.items():
        if version_key() in {part.strip() for part in key.split(",")}:
            return value
    raise KeyError(version_key())


def file_or_folder(parent: Path, stem: str) -> Path:
    """A submission is one Python file, or a folder when the task is a whole package."""
    file = parent / f"{stem}.py"
    return file if file.is_file() else parent / stem


def rejecting_tests(mutant: Path) -> set[str]:
    """The tests that a mutant says it must fail, so that a crash is not taken for a rejection."""
    source = mutant if mutant.is_file() else mutant / "rejected-by.txt"
    text = source.read_text(encoding="utf-8") if source.is_file() else ""
    return set(_REJECTED_BY.findall(text))


@dataclass(frozen=True, slots=True)
class Exercise:
    folder: Path

    @property
    def name(self) -> str:
        return self.folder.relative_to(ROOT).as_posix()

    @property
    def _place(self) -> tuple[str, ...]:
        """The path below solutions/ and work/: that of the exercise, without "course"."""
        parts = self.folder.relative_to(ROOT).parts
        return parts[1:] if parts[0] == "course" else parts

    @property
    def contract(self) -> Path:
        return self.folder / "contract"

    @property
    def is_release(self) -> bool:
        """A complete version of streamforge, which starts from the one before."""
        return self.folder.parent == ROOT / "system" or self.folder == DEFENCE

    @property
    def release_before(self) -> str | None:
        if self.folder == DEFENCE:
            return RELEASES[-1]
        number = RELEASES.index(self.folder.name)
        return RELEASES[number - 1] if number else None

    @property
    def starter(self) -> Path:
        if self.is_release and (before := self.release_before):
            return ROOT / "solutions" / "system" / before
        return file_or_folder(self.folder, "starter")

    @property
    def solution(self) -> Path:
        parts = self._place
        if self.is_release:
            return ROOT.joinpath("solutions", *parts)
        return file_or_folder(ROOT.joinpath("solutions", *parts[:-1]), parts[-1])

    @property
    def work(self) -> Path:
        """The learner's copy."""
        parts = self._place
        name = f"{parts[-1]}.py" if self.starter.is_file() else parts[-1]
        return learner_home().joinpath("work", *parts[:-1], name)

    @property
    def mutants(self) -> list[Path]:
        return sorted(
            path
            for path in (self.folder / "mutants").glob("*")
            if path.suffix == ".py" or (path.is_dir() and path.name != "__pycache__")
        )

    def subjects(self, kind: str) -> list[Path]:
        if kind == "mutants":
            return self.mutants
        return [{"starter": self.starter, "solution": self.solution, "work": self.work}[kind]]


@dataclass(frozen=True, slots=True)
class Unit:
    folder: Path

    @property
    def name(self) -> str:
        return self.folder.relative_to(ROOT / "course").as_posix()

    @property
    def exercises(self) -> dict[str, Exercise]:
        found = {name: Exercise(self.folder / name) for name in EXERCISES}
        return {name: item for name, item in found.items() if item.contract.is_dir()}


@dataclass(frozen=True, slots=True)
class Diagnostic:
    """Questions and one repair that show where in a stage a learner should begin."""

    folder: Path

    @property
    def stage(self) -> str:
        return self.folder.name

    @property
    def questions(self) -> Path:
        return self.folder / "questions.toml"

    @property
    def repair(self) -> Exercise:
        return Exercise(self.folder / "repair")


def diagnostics() -> list[Diagnostic]:
    return [
        Diagnostic(path.parent)
        for path in sorted((ROOT / "assessment" / "diagnostics").glob("*/questions.toml"))
    ]


def practice_tasks() -> list[Exercise]:
    """Tasks outside of the units: broken code with a time limit, and interview scenarios."""
    return [
        Exercise(path.parents[1])
        for area in ("assessment/timed", "interview/scenarios")
        for path in sorted((ROOT / area).glob("**/contract/test_contract.py"))
    ]


def releases() -> list[Exercise]:
    return [
        Exercise(ROOT / "system" / name) for name in RELEASES if (ROOT / "system" / name).is_dir()
    ]


def units() -> list[Unit]:
    return [
        Unit(ROOT / "course" / stage / name) for stage, names in COURSE.items() for name in names
    ]


def all_exercises() -> list[Exercise]:
    contracts = [
        path
        for area in ("course", "assessment", "interview", "system")
        for path in (ROOT / area).glob("**/contract/test_contract.py")
    ]
    return [Exercise(path.parents[1]) for path in sorted(contracts)]
