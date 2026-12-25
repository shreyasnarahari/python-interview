"""Validate the structure of the course: units, exercises, lessons and links."""

from __future__ import annotations

import ast
import re
import sys
from collections import Counter
from pathlib import Path

from course_layout import (
    COURSE,
    DEFENCE,
    RELEASES,
    ROOT,
    Diagnostic,
    Exercise,
    Unit,
    practice_tasks,
)
from predictions import QuestionError, load_questions

DIAGNOSED_STAGES = ("1-semantics", "2-object-model", "3-engineering", "4-concurrency")
LESSON_HEADINGS = (
    "## The model",
    "## Where the model stops",
    "## Worked examples",
    "### Fails: ",
    "## When not to",
    "## Sources",
)
SENTENCE_END = re.compile(r"(?<=[.!?:])\s+(?=[A-Z`*\[])")
DEPENDS_ON_VERSION = re.compile(r"\bCPython\b|\b3\.1\d\b")
MIN_EXAMPLES = 3
MIN_QUESTIONS = 4
FENCE = re.compile(r"^```.*?^```\s*$", re.MULTILINE | re.DOTALL)
INLINE_CODE = re.compile(r"`[^`\n]*`")
LINK = re.compile(r"\]\(([^)\s#]+)(?:#[^)]*)?\)")
SKIPPED_FOLDERS = {".git", ".venv", ".mypy_cache", ".pytest_cache", ".ruff_cache", "work"}


def count_tests(contract: Path) -> int:
    tree = ast.parse(contract.read_text(encoding="utf-8"))
    return sum(
        isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and node.name.startswith("test_")
        for node in tree.body
    )


def exercise_errors(exercise: Exercise) -> list[str]:
    """Report a contract that cannot fail, or that nothing proves can fail."""
    errors: list[str] = []
    contract = exercise.contract / "test_contract.py"
    if not contract.is_file():
        errors.append(f"{exercise.name}: missing contract/test_contract.py")
    elif not count_tests(contract):
        errors.append(f"{exercise.name}/contract/test_contract.py: contains no tests")
    for kind, path in (("starter", exercise.starter), ("reference", exercise.solution)):
        if not path.exists():
            errors.append(f"{exercise.name}: missing its {kind}")
    if not exercise.mutants:
        errors.append(f"{exercise.name}: missing a known-wrong submission in mutants/")
    return errors


def lesson_errors(name: str, text: str) -> list[str]:
    errors = [f"{name}: missing '{item}'" for item in LESSON_HEADINGS if f"\n{item}" not in text]
    if text.count("\n```python verified\n") < MIN_EXAMPLES:
        errors.append(f"{name}: needs at least {MIN_EXAMPLES} verified examples")
    errors += [f"{name}: cite a claim for {sentence!r}" for sentence in uncited_sentences(text)]
    return errors


def uncited_sentences(text: str) -> list[str]:
    """Sentences about CPython or a Python version that cite no claim.

    Not checked: the introduction, code, tables, the sources, and sentences with a measurement.
    """
    body = FENCE.sub("", text).partition("\n## The model\n")[2].partition("\n## Sources\n")[0]
    return [
        sentence
        for line in body.splitlines()
        if not line.startswith(("|", "#"))
        for sentence in SENTENCE_END.split(line)
        if DEPENDS_ON_VERSION.search(sentence)
        and "[claim:" not in sentence
        and "Measured on" not in sentence
    ]


def unit_errors(unit: Unit) -> list[str]:
    name = f"course/{unit.name}"
    errors: list[str] = []
    for filename in ("lesson.md", "claims.toml", "predict.toml", "gate/brief.md"):
        if not (unit.folder / filename).is_file():
            errors.append(f"{name}: missing {filename}")
    if errors:
        return errors
    errors += lesson_errors(
        f"{name}/lesson.md", (unit.folder / "lesson.md").read_text(encoding="utf-8")
    )
    try:
        if len(load_questions(unit.folder / "predict.toml")) < MIN_QUESTIONS:
            errors.append(f"{name}/predict.toml: needs at least {MIN_QUESTIONS} questions")
    except QuestionError as error:
        errors.append(f"{name}: {error}")
    for required in ("build", "gate"):
        if required not in unit.exercises:
            errors.append(f"{name}: missing {required}/contract")
    for exercise in unit.exercises.values():
        errors += exercise_errors(exercise)
    for path in unit.folder.rglob("*"):
        if path.suffix in {".md", ".py", ".toml"} and "solutions/" in path.read_text("utf-8"):
            errors.append(f"{path.relative_to(ROOT).as_posix()}: points learners to solutions/")
    return errors


def diagnostic_errors(stage: str) -> list[str]:
    """Each unit of the stage needs questions, or the result could never point to it."""
    diagnostic = Diagnostic(ROOT / "assessment" / "diagnostics" / stage)
    name = f"assessment/diagnostics/{stage}"
    if not diagnostic.questions.is_file():
        return [f"{name}: missing questions.toml"]
    try:
        questions = load_questions(diagnostic.questions)
    except QuestionError as error:
        return [f"{name}: {error}"]
    errors = [] if 8 <= len(questions) <= 12 else [f"{name}: needs 8 to 12 questions"]
    asked = [question.unit for question in questions]
    errors += [
        f"{name}: needs at least 2 questions about {unit}"
        for unit in COURSE[stage]
        if asked.count(unit) < 2
    ]
    errors += [f"{name}: {unit} is not in this stage" for unit in set(asked) - set(COURSE[stage])]
    return errors + exercise_errors(diagnostic.repair)


def practice_errors() -> list[str]:
    """Each stage needs two tasks against the clock, and all of them need a contract that works."""
    tasks = practice_tasks()
    errors = [error for task in tasks for error in exercise_errors(task)]
    timed = [task for task in tasks if task.folder.is_relative_to(ROOT / "assessment")]
    errors += [f"{task.name}: say 'Time: 20 minutes' first" for task in timed if not limit(task)]
    counts = Counter(task.folder.parent.name for task in timed)
    errors += [f"assessment/timed/{stage}: needs 2 tasks" for stage in COURSE if counts[stage] < 2]
    return errors


def limit(task: Exercise) -> bool:
    text = task.starter.read_text(encoding="utf-8") if task.starter.is_file() else ""
    return re.match(r'"""Time: \d+ minutes\.', text) is not None


def release_errors(release: Exercise) -> list[str]:
    errors = exercise_errors(release)
    if not (release.folder / "brief.md").is_file():
        errors.append(f"{release.name}: missing brief.md")
    clients = sorted((release.folder / "client_tests").glob("test_*.py"))
    if not sum(count_tests(path) for path in clients):
        errors.append(f"{release.name}: missing the tests of a client in client_tests/")
    return errors


def link_errors() -> list[str]:
    errors: list[str] = []
    for path in sorted(ROOT.rglob("*.md")):
        relative = path.relative_to(ROOT)
        if SKIPPED_FOLDERS.intersection(relative.parts):
            continue
        text = INLINE_CODE.sub("", FENCE.sub("", path.read_text(encoding="utf-8")))
        for target in LINK.findall(text):
            if "://" not in target and not target.startswith("mailto:"):
                if not (path.parent / target).exists():
                    errors.append(f"{relative.as_posix()}: broken link to {target}")
    return errors


def main() -> int:
    errors = link_errors()
    path_text = (ROOT / "docs" / "learning-path.md").read_text(encoding="utf-8")
    names = [f"{stage}/{name}" for stage, found in COURSE.items() for name in found]
    present = {path.parent.name + "/" + path.name for path in (ROOT / "course").glob("*/*")}
    errors += [f"course/{name}: not listed in COURSE" for name in sorted(present - set(names))]
    for name in names:
        unit = Unit(ROOT / "course" / name)
        if f"course/{name}" not in path_text:
            errors.append(f"docs/learning-path.md: course/{name} is not linked")
        errors += unit_errors(unit)
    for stage in DIAGNOSED_STAGES:
        errors += diagnostic_errors(stage)
    for name in RELEASES:
        errors += release_errors(Exercise(ROOT / "system" / name))
    errors += exercise_errors(Exercise(DEFENCE))
    errors += practice_errors()
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Checked {len(names)} units and {len(RELEASES)} releases.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
