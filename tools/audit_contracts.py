"""Look for holes in contracts with wrong answers that nobody has thought of.

    uv run python tools/audit_contracts.py [folder ...] [--count 6] [--seed 1]

Authors write mutants for the mistakes that they know. This tool changes one small thing in a
reference, at a random place: it turns a condition around, removes a statement, or shifts a number
by one. Then it runs the whole contract. If the contract accepts the change, there are two
possibilities, and somebody has to look: the change makes no difference, or the contract has a hole.
A hole becomes a mutant and a better test.

This takes several minutes, and its findings need a person, so it is not a part of validate.py.
"""

from __future__ import annotations

import argparse
import ast
import copy
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from course_layout import ROOT, Exercise, all_exercises

SWAPS: dict[type[ast.cmpop], type[ast.cmpop]] = {
    ast.Lt: ast.LtE,
    ast.LtE: ast.Lt,
    ast.Gt: ast.GtE,
    ast.GtE: ast.Gt,
    ast.Eq: ast.NotEq,
    ast.NotEq: ast.Eq,
    ast.Is: ast.IsNot,
    ast.IsNot: ast.Is,
    ast.In: ast.NotIn,
    ast.NotIn: ast.In,
}
C_SWAPS = {
    " < ": " <= ",
    " == ": " != ",
    " != ": " == ",
    "return NULL": "Py_RETURN_NONE",
    " + 1": "",
}
SKIPPED = {"experiments.py", "measure.py", "setup.py"}


@dataclass(frozen=True, slots=True)
class Change:
    file: Path  # inside of the submission; "." if that is a single file
    line: int
    what: str
    source: str


def edits(node: ast.AST) -> Iterator[tuple[str, Callable[[ast.AST], None]]]:
    """Ways to change one node in place."""
    if isinstance(node, ast.If | ast.While | ast.IfExp) and not isinstance(node.test, ast.Constant):
        yield (
            "turns a condition around",
            lambda n: setattr(n, "test", ast.UnaryOp(ast.Not(), n.test)),  # type: ignore[attr-defined]
        )
    if isinstance(node, ast.Compare) and type(node.ops[0]) in SWAPS:
        swapped = SWAPS[type(node.ops[0])]()
        yield "another comparison", lambda n: n.ops.__setitem__(0, swapped)  # type: ignore[attr-defined]
    if isinstance(node, ast.BoolOp):
        other = ast.Or() if isinstance(node.op, ast.And) else ast.And()
        yield "and/or", lambda n: setattr(n, "op", other)
    if isinstance(node, ast.Constant) and type(node.value) is int:
        yield "a number plus one", lambda n: setattr(n, "value", n.value + 1)  # type: ignore[attr-defined]
    if isinstance(node, ast.Constant) and type(node.value) is bool:
        yield "true/false", lambda n: setattr(n, "value", not n.value)  # type: ignore[attr-defined]
    if isinstance(node, ast.Return) and node.value is not None:
        yield "returns None", lambda n: setattr(n, "value", ast.Constant(None))


def is_docstring(node: ast.stmt) -> bool:
    return isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)


def python_changes(file: Path, text: str) -> Iterator[Change]:
    tree = ast.parse(text)
    bodies = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef)]
    inside = {id(child) for body in bodies for child in ast.walk(body)}
    for number, node in enumerate(ast.walk(tree)):
        if id(node) not in inside:
            continue
        line = getattr(node, "lineno", 0)
        for what, _ in edits(node):
            changed = copy.deepcopy(tree)
            twin = next(item for index, item in enumerate(ast.walk(changed)) if index == number)
            next(edit for name, edit in edits(twin) if name == what)(twin)
            yield Change(file, line, what, ast.unparse(ast.fix_missing_locations(changed)))
        for name in ("body", "orelse", "finalbody"):
            statements = getattr(node, name, None)
            if not isinstance(statements, list):
                continue
            for index, statement in enumerate(statements):
                removable = ast.Expr | ast.AugAssign | ast.Delete | ast.Raise | ast.Assign
                if not isinstance(statement, removable) or is_docstring(statement):
                    continue
                changed = copy.deepcopy(tree)
                twin = next(item for i, item in enumerate(ast.walk(changed)) if i == number)
                getattr(twin, name)[index] = ast.Pass()
                source = ast.unparse(ast.fix_missing_locations(changed))
                yield Change(file, statement.lineno, "removes a statement", source)


def c_changes(file: Path, text: str) -> Iterator[Change]:
    for old, new in C_SWAPS.items():
        for match in re.finditer(re.escape(old), text):
            source = text[: match.start()] + new + text[match.end() :]
            line = text.count("\n", 0, match.start()) + 1
            yield Change(file, line, f"{old.strip()} becomes {new.strip() or 'nothing'}", source)


def changes(solution: Path) -> list[Change]:
    if solution.is_file():
        return list(python_changes(Path("."), solution.read_text(encoding="utf-8")))
    found: list[Change] = []
    for path in sorted(solution.rglob("*")):
        inner = path.relative_to(solution)
        if path.name in SKIPPED or "tests" in inner.parts or "__pycache__" in inner.parts:
            continue
        if path.suffix == ".py":
            found += python_changes(inner, path.read_text(encoding="utf-8"))
        elif path.suffix == ".c":
            found += c_changes(inner, path.read_text(encoding="utf-8"))
    return found


def survives(exercise: Exercise, change: Change) -> bool:
    """Hand in the changed reference as the work of a learner."""
    with tempfile.TemporaryDirectory(prefix="audit-") as home:
        inner = exercise.work.relative_to(ROOT)  # LEARN_HOME is not set in this process
        work = Path(home) / inner
        work.parent.mkdir(parents=True)
        if exercise.solution.is_file():
            work.write_text(change.source, encoding="utf-8")
        else:
            generated = shutil.ignore_patterns("__pycache__", "build", "dist", "*.egg-info")
            shutil.copytree(exercise.solution, work, ignore=generated, dirs_exist_ok=True)
            (work / change.file).write_text(change.source, encoding="utf-8")
        contract = exercise.contract.relative_to(ROOT).as_posix()
        command = [sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider"]
        try:
            result = subprocess.run(
                [*command, "--subject=work", contract],
                cwd=ROOT,
                env={**os.environ, "LEARN_HOME": home},
                capture_output=True,
                timeout=120,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return False
        return result.returncode == 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Try random wrong answers.")
    parser.add_argument("folders", nargs="*", help="audit only contracts below these folders")
    parser.add_argument("--count", type=int, default=6, help="changes for each contract")
    parser.add_argument("--seed", type=int, default=1)
    options = parser.parse_args()
    folders = [(ROOT / folder).resolve() for folder in options.folders]
    exercises = [
        item
        for item in all_exercises()
        if not folders or any(item.folder.is_relative_to(folder) for folder in folders)
    ]
    jobs: list[tuple[Exercise, Change]] = []
    for exercise in exercises:
        chance = random.Random(f"{options.seed} {exercise.name}")
        possible = changes(exercise.solution)
        jobs += [
            (exercise, item) for item in chance.sample(possible, min(options.count, len(possible)))
        ]
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        results = list(pool.map(lambda job: survives(*job), jobs))
    for (exercise, change), alive in zip(jobs, results, strict=True):
        if alive:
            file = "" if change.file == Path(".") else f"/{change.file}"
            print(f"{exercise.name}{file}, line {change.line} of the reference: {change.what}")
    print(f"{len(jobs)} changes in {len(exercises)} contracts, {sum(results)} accepted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
