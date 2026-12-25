"""Prove that contracts accept references and reject starters and known-wrong code.

Pass folders to check only the contracts below them. Known-wrong code runs only the tests that it
names, because they decide whether it is rejected. With --full it runs all of them, which finds
waits without a time limit. Do that once for every new contract.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ElementTree
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from functools import partial
from itertools import batched
from pathlib import Path

from course_layout import ROOT, Exercise, all_exercises, rejecting_tests

KINDS = ("solution", "starter", "mutants")
CONTRACTS_PER_RUN = 6
MUTANTS_PER_RUN = 3  # known-wrong code often hangs until a time limit
SLOWEST_TEST = 15  # seconds; wrong code that takes longer is probably waiting without a limit


@dataclass(slots=True)
class Outcome:
    """Test names for one subject. "keeps" marks what the starter is meant to pass."""

    failed: set[str] = field(default_factory=set)
    passed: set[str] = field(default_factory=set)
    skipped: set[str] = field(default_factory=set)
    keeps: set[str] = field(default_factory=set)
    slow: set[str] = field(default_factory=set)


@dataclass(frozen=True, slots=True)
class Run:
    kind: str
    contracts: tuple[str, ...]
    mutants: tuple[str, ...] = ()


def plan(exercises: list[Exercise]) -> list[Run]:
    def folder(exercise: Exercise) -> str:
        return exercise.contract.relative_to(ROOT).as_posix()

    # Releases build packages and take longest, so they start first, each in a process of its own.
    exercises, large = (
        [item for item in exercises if item.is_release is wanted] for wanted in (False, True)
    )
    return (
        [Run(kind, (folder(exercise),)) for exercise in large for kind in ("solution", "starter")]
        + [
            Run("mutants", (folder(exercise),), tuple(path.stem for path in group))
            for exercise in [*reversed(large), *reversed(exercises)]
            for group in batched(exercise.mutants, MUTANTS_PER_RUN)
        ]
        + [
            Run(kind, tuple(map(folder, group)))
            for kind in ("solution", "starter")
            for group in batched(exercises, CONTRACTS_PER_RUN)
        ]
    )


def run(job: Run, report: Path, *, full: bool) -> str:
    """Write a JUnit report, and return what pytest printed in case there is no report."""
    command = [sys.executable, "-m", "pytest", "-q", "--tb=no", "-p", "no:cacheprovider"]
    # One contract that cannot be imported must not hide the results of all the others.
    command += ["--continue-on-collection-errors"]
    command += [f"--subject={job.kind}", *(f"--mutant={name}" for name in job.mutants)]
    command += [] if full else ["--named-tests-only"]
    command += [f"--junitxml={report}", *job.contracts]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
    return (result.stdout + result.stderr).strip()


def read_report(report: Path, found: dict[str, Outcome]) -> None:
    for case in ElementTree.parse(report).iter("testcase"):
        properties = {p.get("name"): p.get("value", "") for p in case.iter("property")}
        if "subject" not in properties and case.find("skipped") is not None:
            continue  # skipped by a mark, before the submission was loaded
        outcome = found.setdefault(properties.get("subject", "collection"), Outcome())
        name = case.get("name", "?")
        tags = {child.tag for child in case}
        if tags & {"failure", "error"}:
            outcome.failed.add(name)
        elif "skipped" in tags:
            outcome.skipped.add(name)
        else:
            outcome.passed.add(name)
        if "keeps" in properties:
            outcome.keeps.add(name)
        if float(case.get("time", 0)) > SLOWEST_TEST:
            outcome.slow.add(name)


def label(path: Path) -> str:
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)


def problems(
    kind: str, exercise: Exercise, path: Path, outcome: Outcome | None, *, full: bool
) -> list[str]:
    name = label(path)
    if outcome is None or not outcome.passed | outcome.failed:
        return [f"{name}: no test ran"]
    if full and outcome.slow and kind != "solution":
        return [f"{name}: give every wait a time limit in {', '.join(sorted(outcome.slow))}"]
    if kind == "solution":
        return [f"{name}: reference fails {', '.join(sorted(outcome.failed))}"] * bool(
            outcome.failed
        )
    if kind == "starter":
        errors = []
        if early := outcome.passed - outcome.keeps:
            errors.append(f"{name}: untouched starter already passes {', '.join(sorted(early))}")
        if broken := outcome.failed & outcome.keeps:
            errors.append(f"{name}: 'keeps' test fails on the starter: {', '.join(broken)}")
        if not outcome.failed - outcome.keeps:
            errors.append(f"{name}: untouched starter passes the whole contract")
        return errors
    if not outcome.failed:
        return [f"{name}: known-wrong code survives the contract"]
    named = rejecting_tests(path)
    missed = named - {test.partition("[")[0] for test in outcome.failed}
    if not named:
        return [f"{name}: say which test must fail, with '# rejected by: test_name'"]
    return [f"{name}: rejected, but not by {', '.join(sorted(missed))}"] * bool(missed)


def main() -> int:
    parser = argparse.ArgumentParser(description="Check contracts against known subjects.")
    parser.add_argument("folders", nargs="*", help="check only contracts below these folders")
    parser.add_argument("--full", action="store_true", help="run every test on known-wrong code")
    options = parser.parse_args()
    folders = [(ROOT / folder).resolve() for folder in options.folders]
    exercises = [
        item
        for item in all_exercises()
        if not folders or any(item.folder.is_relative_to(folder) for folder in folders)
    ]
    if not exercises:
        print("No contract found.", file=sys.stderr)
        return 1
    errors = [f"{item.name}: no mutants" for item in exercises if not item.mutants]
    jobs = plan(exercises)
    with tempfile.TemporaryDirectory() as directory:
        reports = [Path(directory) / f"{index}.xml" for index in range(len(jobs))]
        with ThreadPoolExecutor(os.cpu_count()) as pool:
            printed = list(pool.map(partial(run, full=options.full), jobs, reports))
        for kind in KINDS:
            found: dict[str, Outcome] = {}
            for job, report, output in zip(jobs, reports, printed, strict=True):
                if job.kind != kind:
                    continue
                if report.exists():
                    read_report(report, found)
                else:
                    errors.append(f"{kind} run: no report for {job.contracts}\n{output}")
            if strays := found.get("collection"):
                names = ", ".join(sorted(strays.failed | strays.passed | strays.skipped))
                errors.append(f"{kind} run: did not reach a subject: {names}")
            for item in exercises:
                for path in item.subjects(kind):
                    errors += problems(kind, item, path, found.get(str(path)), full=options.full)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Checked {len(exercises)} contracts against references, starters and mutants.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
