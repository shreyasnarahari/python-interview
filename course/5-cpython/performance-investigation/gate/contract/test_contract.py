import ast
import cProfile
import json
import pstats
import tomllib
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

import check_report
from tests.helpers import load_module

ORIGINAL_PATH = Path(__file__).parents[1] / "starter" / "program.py"
ORIGINAL = load_module(ORIGINAL_PATH)
SUSPECTS = {"copies", "pattern", "users", "text", "list"}


def day(events: int) -> list[str]:
    lines = []
    for number in range(events):
        event: dict[str, Any] = {
            "user": f" User \t {number * 31 % 40}",
            "milliseconds": number * 37 % 1500,
        }
        if number % 3:
            event["action"] = "Buy" if number % 2 else "search"
        if number % 4 == 0:
            event["tags"] = ["mobile", f"campaign {number % 5}"]
        if number % 7 == 0:
            event["client"] = {"name": "app"}
        if number % 11 == 0:
            del event["user"]
        if number % 13 == 0:
            del event["milliseconds"]
        lines.append(json.dumps(event))
    return lines


@pytest.fixture
def program(subject_path: Path) -> ModuleType:
    return load_module(subject_path / "program.py")


@pytest.mark.keeps
def test_the_same_report(program: ModuleType) -> None:
    for lines in ([], ["{}"], day(1), day(500)):
        expected = ORIGINAL.summarize(lines)
        assert program.summarize(iter(lines)) == expected
        assert program.summarize(iter(lines)) == expected, "the second call differs from the first"


@pytest.mark.keeps
def test_events_share_nothing(program: ModuleType) -> None:
    first, second, third = program.read(['{"milliseconds": 5000}', "{}", "{}"])
    assert (first["tags"], second["tags"]) == (["slow"], [])
    second["client"]["features"]["touch"] = "changed"
    second["client"]["version"].append("changed")
    assert third == ORIGINAL.read(["{}"])[0]
    assert third == program.read(["{}"])[0]


def functions(path: Path) -> dict[str, str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            if ast.get_docstring(node) is not None:
                node.body = node.body[1:]
            found[node.name] = ast.dump(node)
    return found


@pytest.mark.keeps
def test_only_one_function_differs(subject_path: Path) -> None:
    before, after = functions(ORIGINAL_PATH), functions(subject_path / "program.py")
    assert before.keys() <= after.keys()
    changed = {name for name in before if before[name] != after[name]}
    assert len(changed) <= 1, "test each change alone, and keep only the one that you need"


def calls(function: Callable[[list[str]], str], lines: list[str]) -> int:
    profiler = cProfile.Profile()
    profiler.runcall(function, lines)
    total: int = pstats.Stats(profiler).total_calls  # type: ignore[attr-defined]
    return total


def test_the_cause_is_gone(program: ModuleType) -> None:
    lines = day(500)
    before, after = calls(ORIGINAL.summarize, lines), calls(program.summarize, lines)
    assert after < before / 2, f"{after} function calls, and {before} before the change"


def test_the_report_is_accepted(subject_path: Path) -> None:
    assert check_report.report_errors(subject_path) == []


def test_the_report_is_about_this_program(subject_path: Path) -> None:
    report = tomllib.loads((subject_path / "report.toml").read_text(encoding="utf-8"))
    tested = [item["id"] for item in report["hypothesis"]]
    assert len(tested) == len(set(tested)) and set(tested) <= SUSPECTS
    profile = (subject_path / report["profile"]["file"]).read_text(encoding="utf-8")
    assert "program.py" in profile and "deepcopy" in profile, "profile the original program"
    assert report["decision"]["change"] == "copies", "another suspect is the main cause"
