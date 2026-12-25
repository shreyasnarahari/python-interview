"""Work through a unit: predict, check, gate, status. Find out where to begin: diagnose. Build the
package in system/, release by release: ship. Repair unfamiliar code against the clock: practice.

    uv run python tools/learn.py diagnose 4-concurrency
    uv run python tools/learn.py predict asyncio-lifetimes
    uv run python tools/learn.py ship 1.0
    uv run python tools/learn.py practice average-order

You edit copies of the starters in work/. Progress is kept in .learn/progress.json. Nothing
stops you from reading the references, so what a passed gate proves is up to you.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import NotRequired, TypedDict

from course_layout import (
    COURSE,
    DEFENCE,
    RELEASES,
    ROOT,
    Diagnostic,
    Exercise,
    Unit,
    diagnostics,
    learner_home,
    practice_tasks,
    releases,
    units,
)
from predictions import Question, load_questions, run, same


class Answer(TypedDict):
    answer: str
    correct: bool


class UnitProgress(TypedDict):
    predict: dict[str, Answer]
    passed: dict[str, str]  # exercise name -> digest of the work that passed
    started: NotRequired[dict[str, float]]  # practice task -> when it was begun
    minutes: NotRequired[dict[str, float]]  # practice task -> how long it took


class Progress:
    def __init__(self, path: Path) -> None:
        self._path = path
        self._units: dict[str, UnitProgress] = (
            json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        )

    def unit(self, unit: Unit) -> UnitProgress:
        return self._units.setdefault(unit.name, {"predict": {}, "passed": {}})

    def diagnostic(self, diagnostic: Diagnostic) -> UnitProgress:
        name = f"diagnostics/{diagnostic.stage}"
        return self._units.setdefault(name, {"predict": {}, "passed": {}})

    def practice(self) -> UnitProgress:
        return self._units.setdefault("practice", {"predict": {}, "passed": {}})

    def releases(self) -> UnitProgress:
        return self._units.setdefault("system", {"predict": {}, "passed": {}})

    def save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self._path.with_suffix(".tmp")
        temporary.write_text(json.dumps(self._units, indent=2, sort_keys=True), encoding="utf-8")
        temporary.replace(self._path)


def digest(path: Path) -> str:
    """Identify the content of a submission, so that a later edit asks for a new check."""
    result = hashlib.sha256()
    for file in [path] if path.is_file() else sorted(path.rglob("*")):
        if file.is_file() and "__pycache__" not in file.parts:
            result.update(file.relative_to(path.parent).as_posix().encode())
            result.update(file.read_bytes())
    return result.hexdigest()


def shown(path: Path) -> str:
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)


def prepare(exercise: Exercise) -> bool:
    """Copy the starter to work/ if it is not there yet. Never overwrite the learner's work."""
    if exercise.work.exists():
        return False
    exercise.work.parent.mkdir(parents=True, exist_ok=True)
    if exercise.starter.is_dir():
        shutil.copytree(exercise.starter, exercise.work)
    else:
        shutil.copyfile(exercise.starter, exercise.work)
    return True


def untouched(exercise: Exercise) -> bool:
    prepare(exercise)
    # digest() includes the name, which differs between a starter and its copy.
    names = [exercise.starter, exercise.work]
    if exercise.starter.is_file():
        return names[0].read_bytes() == names[1].read_bytes()
    contents = [
        {
            file.relative_to(folder).as_posix(): file.read_bytes()
            for file in folder.rglob("*")
            if file.is_file() and "__pycache__" not in file.parts
        }
        for folder in names
    ]
    return contents[0] == contents[1]


def passes(exercise: Exercise) -> bool:
    """Run the contract up to the first failure: one problem at a time is easier to read."""
    contract = exercise.contract.relative_to(ROOT).as_posix()
    command = [sys.executable, "-m", "pytest", "-q", "--subject=work", contract]
    options = ["--maxfail=1", "--tb=short", "--disable-warnings"]
    result = subprocess.run([*command, *options], cwd=ROOT, check=False)
    if result.returncode:
        print(f"See every failure with: uv run pytest --subject=work {contract}")
    return result.returncode == 0


def attempt(exercise: Exercise, name: str, state: UnitProgress) -> bool:
    """Run one contract on the learner's file and record the result."""
    passed = state["passed"]
    if untouched(exercise):
        print(f"{name}: edit {shown(exercise.work)}, then run this command again.")
        passed.pop(name, None)
        return False
    before = digest(exercise.work)
    print(f"\n{name}: testing {shown(exercise.work)}", flush=True)
    ok = passes(exercise)
    if ok:
        passed[name] = before
    else:
        passed.pop(name, None)
    print(f"{name}: {'passed' if ok else 'not passed yet'}")
    return ok


def ask_questions(
    questions: list[Question],
    answers: dict[str, Answer],
    progress: Progress,
    ask: Callable[[str], str],
    *,
    again: bool,
) -> bool:
    """Ask what is still open. Return False if the learner stopped before the end."""
    for question in questions:
        if question.id in answers and not again:
            continue
        print(f"\n--- {question.id}\n{question.code}")
        try:
            answer = ask("What does it print? ").strip()
        except EOFError:
            print("\nStopped. Your answers so far are saved.")
            return False
        output = run(question.code)
        correct = same(answer, output)
        answers[question.id] = {"answer": answer, "correct": correct}
        progress.save()
        print(f"{'Correct' if correct else 'Not quite'}. It prints: {output}\n{question.explain}")
    right = sum(answers[question.id]["correct"] for question in questions)
    print(f"\nPredictions: {right} of {len(questions)} correct. Use --again to repeat them.")
    return True


def predict(unit: Unit, progress: Progress, ask: Callable[[str], str], again: bool) -> int:
    questions = load_questions(unit.folder / "predict.toml")
    if not ask_questions(questions, progress.unit(unit)["predict"], progress, ask, again=again):
        return 1
    for name, exercise in unit.exercises.items():
        if name != "gate":
            prepare(exercise)
            print(f"Next: {shown(exercise.work)}")
    return 0


def diagnose(
    diagnostic: Diagnostic, progress: Progress, ask: Callable[[str], str], again: bool
) -> int:
    """Name the first unit of a stage in which something is missing."""
    state = progress.diagnostic(diagnostic)
    questions = load_questions(diagnostic.questions)
    if not ask_questions(questions, state["predict"], progress, ask, again=again):
        return 1
    wrong = {
        question.unit for question in questions if not state["predict"][question.id]["correct"]
    }
    print("\nThe repair:")
    repaired = attempt(diagnostic.repair, "repair", state)
    for name in COURSE[diagnostic.stage]:
        if name in wrong:
            print(f"\nBegin with the unit {name}.")
            return 0
    if not repaired:
        print("\nAll predictions were right. Do the repair before you skip this stage.")
        return 1
    print("\nYou know this stage. Go on with the next one, or try the gates of this one.")
    return 0


def is_done(exercise: Exercise, name: str, state: UnitProgress) -> bool:
    return exercise.work.exists() and digest(exercise.work) == state["passed"].get(name)


def ship(release: Exercise, progress: Progress) -> int:
    """Test a release. The first call creates its folder from the learner's own last release."""
    name, state = release.folder.name, progress.releases()
    if release.work.exists():
        return 0 if attempt(release, name, state) else 1
    print((release.folder / "brief.md").read_text(encoding="utf-8"))
    start, reason = release.starter, "from the starter"
    if before := release.release_before:
        own = Exercise(ROOT / "system" / before)
        reason = f"from the reference of {before}, because yours is not finished"
        if is_done(own, before, state):
            start, reason = own.work, f"from your own {before}"
    generated = shutil.ignore_patterns("__pycache__", "build", "dist", "*.egg-info", ".*")
    shutil.copytree(start, release.work, ignore=generated)
    print(f"Created {shown(release.work)} {reason}. Change it, then run this command again.")
    return 1


def time_limit(task: Exercise) -> int | None:
    """The minutes that the first line of the starter allows."""
    found = re.search(r"Time: (\d+) minutes", task.starter.read_text(encoding="utf-8"))
    return int(found[1]) if found else None


def list_practice(progress: Progress) -> int:
    state = progress.practice()
    for task in practice_tasks():
        name, limit = task.folder.name, time_limit(task)
        result = f"{limit} minutes" if limit else "no time limit"
        if is_done(task, name, state):
            result += f", done in {state.get('minutes', {}).get(name, 0):.0f}"
        print(f"  {task.name:<62}{result}")
    return 0


def practice(name: str | None, progress: Progress) -> int:
    """Begin a task, or test it. The clock runs from the first call to the first success."""
    if name is None:
        return list_practice(progress)
    found = [task for task in practice_tasks() if name in (task.folder.name, task.name)]
    if not found:
        raise SystemExit(f"No task is called {name!r}. Run 'practice' without a name to see all.")
    task, state = found[0], progress.practice()
    name, limit = task.folder.name, time_limit(task)
    started = state.setdefault("started", {})
    if prepare(task) or name not in started:
        started[name] = time.time()
        print(f"The clock is running. Repair {shown(task.work)}, then run this command again.")
        return 1
    if not attempt(task, name, state):
        return 1
    minutes = (time.time() - started.pop(name)) / 60
    state.setdefault("minutes", {})[name] = minutes
    within = "" if limit is None else f", {'within' if minutes <= limit else 'above'} the {limit}"
    print(f"Done in {minutes:.0f} minutes{within}.")
    return 0


def missing_for_gate(unit: Unit, progress: Progress) -> list[str]:
    state = progress.unit(unit)
    missing = [
        f"prediction {question.id}"
        for question in load_questions(unit.folder / "predict.toml")
        if question.id not in state["predict"]
    ]
    for name, exercise in unit.exercises.items():
        if name == "gate":
            continue
        if name not in state["passed"]:
            missing.append(f"check of {name}")
        elif not exercise.work.exists() or digest(exercise.work) != state["passed"][name]:
            missing.append(f"check of {name}, because {shown(exercise.work)} has changed")
    return missing


def gate(unit: Unit, progress: Progress) -> int:
    if missing := missing_for_gate(unit, progress):
        print(f"The gate of {unit.name} is still closed. Missing:")
        print("\n".join(f"  - {item}" for item in missing))
        return 1
    if untouched(unit.exercises["gate"]):
        print((unit.folder / "gate" / "brief.md").read_text(encoding="utf-8"))
    return 0 if attempt(unit.exercises["gate"], "gate", progress.unit(unit)) else 1


def status(progress: Progress) -> int:
    stage = ""
    for unit in units():
        if unit.folder.parent.name != stage:
            stage = unit.folder.parent.name
            print(f"\n{stage}")
        state = progress.unit(unit)
        questions = load_questions(unit.folder / "predict.toml")
        answered = [state["predict"][q.id] for q in questions if q.id in state["predict"]]
        right = sum(answer["correct"] for answer in answered)
        parts = [f"predict {len(answered)}/{len(questions)} ({right} right)"]
        for name, exercise in unit.exercises.items():
            parts.append(f"{name} {'done' if is_done(exercise, name, state) else '-'}")
        print(f"  {unit.folder.name:<26}{'  '.join(parts)}")
    shipped = [
        f"{item.folder.name} {'done' if is_done(item, item.folder.name, state) else '-'}"
        for state in [progress.releases()]
        for item in [*releases(), Exercise(DEFENCE)]
    ]
    print(f"\nsystem\n  {'streamforge':<26}{'  '.join(shipped)}")
    tasks, state = practice_tasks(), progress.practice()
    done = sum(is_done(task, task.folder.name, state) for task in tasks)
    print(f"\npractice\n  {done} of {len(tasks)} tasks done; 'practice' shows them all")
    return 0


def find_unit(name: str) -> Unit:
    found = [unit for unit in units() if name in (unit.name, unit.folder.name)]
    if not found:
        known = ", ".join(unit.folder.name for unit in units())
        raise SystemExit(f"No unit is called {name!r}. Choose one of: {known}")
    return found[0]


def find_diagnostic(name: str) -> Diagnostic:
    found = [item for item in diagnostics() if name in (item.stage, item.stage.partition("-")[0])]
    if not found:
        known = ", ".join(item.stage for item in diagnostics())
        raise SystemExit(f"There is no diagnostic for {name!r}. Choose one of: {known}")
    return found[0]


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Work through a unit of the course.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in {
        "predict": "answer the questions before you see any output",
        "check": "test your build and diagnose work",
        "gate": "test your gate work, once everything else is done",
    }.items():
        command = commands.add_parser(name, help=text)
        command.add_argument("unit")
        if name == "predict":
            command.add_argument("--again", action="store_true", help="repeat answered questions")
    command = commands.add_parser("diagnose", help="find the unit of a stage to begin with")
    command.add_argument("stage", help="for example 1-semantics, or just 1")
    command.add_argument("--again", action="store_true", help="repeat answered questions")
    command = commands.add_parser("ship", help="begin or test a release of the package in system/")
    command.add_argument("release", choices=[*RELEASES, DEFENCE.name])
    command = commands.add_parser("practice", help="repair unfamiliar code against the clock")
    command.add_argument("task", nargs="?", help="leave it out to see all tasks")
    commands.add_parser("status", help="show your progress in every unit")
    options = parser.parse_args(arguments)

    progress = Progress(learner_home() / ".learn" / "progress.json")
    if options.command == "status":
        return status(progress)
    if options.command == "diagnose":
        try:
            return diagnose(find_diagnostic(options.stage), progress, input, options.again)
        finally:
            progress.save()
    if options.command == "practice":
        try:
            return practice(options.task, progress)
        finally:
            progress.save()
    if options.command == "ship":
        try:
            release = {item.folder.name: item for item in [*releases(), Exercise(DEFENCE)]}
            return ship(release[options.release], progress)
        finally:
            progress.save()
    unit = find_unit(options.unit)
    try:
        if options.command == "predict":
            return predict(unit, progress, input, options.again)
        if options.command == "check":
            names = [name for name in unit.exercises if name != "gate"]
            state = progress.unit(unit)
            results = [attempt(unit.exercises[name], name, state) for name in names]
            return 0 if all(results) else 1
        return gate(unit, progress)
    finally:
        progress.save()


if __name__ == "__main__":
    raise SystemExit(main())
