"""The checks behind the course must themselves fail when they should."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

import check_claims
import check_predictions
import check_report
import check_sources
import check_system
import learn
from course_layout import ROOT, all_exercises, diagnostics, units, version_key
from predictions import load_questions
from tests import packages

UNIT = "asyncio-lifetimes"
ALL_VERSIONS = "3.12, 3.13, 3.14, 3.15, 3.14t, 3.15t"
CLAIM = """
[[claim]]
id = "demo.one"
statement = "One plus one is two."
category = "language"
source = "https://docs.python.org/3/"
probe = "1 + 1"
[claim.expect]
"{versions}" = {value}
"""


def course(root: Path, *, claims: str = "", lesson: str = "", predict: str = "") -> Path:
    unit = root / "course" / "1-demo" / "unit"
    unit.mkdir(parents=True)
    (unit / "claims.toml").write_text(claims, encoding="utf-8")
    (unit / "lesson.md").write_text(lesson, encoding="utf-8")
    (unit / "predict.toml").write_text(predict, encoding="utf-8")
    return root


def test_true_and_cited_claim_is_accepted(tmp_path: Path) -> None:
    claims = CLAIM.format(versions=ALL_VERSIONS, value=2)
    assert check_claims.check(course(tmp_path, claims=claims, lesson="[claim:demo.one]")) == (1, [])


@pytest.mark.parametrize(
    ("versions", "value", "lesson", "message"),
    [
        (ALL_VERSIONS, "3", "[claim:demo.one]", "expected 3"),
        (ALL_VERSIONS, "true", "[claim:demo.one]", "expected True"),
        ("3.11", "2", "[claim:demo.one]", f"no expected value for Python {version_key()}"),
        (ALL_VERSIONS, "2", "[claim:demo.one] [claim:demo.two]", "unknown claim demo.two"),
        (ALL_VERSIONS, "2", "no citation", "demo.one is never cited"),
    ],
)
def test_bad_claims_are_reported(
    tmp_path: Path, versions: str, value: str, lesson: str, message: str
) -> None:
    claims = CLAIM.format(versions=versions, value=value)
    _, errors = check_claims.check(course(tmp_path, claims=claims, lesson=lesson))
    assert len(errors) == 1 and message in errors[0]


@pytest.mark.parametrize(
    ("answer", "message"),
    [
        ('"3"', None),
        (f'{{"{ALL_VERSIONS}" = "3"}}', None),
        ('"4"', "states '4'"),
        ('{"3.11" = "3"}', "no answer for Python"),
    ],
)
def test_prediction_answers_are_verified(tmp_path: Path, answer: str, message: str | None) -> None:
    text = f'[[question]]\nid = "sum"\ncode = "print(1 + 2)"\nanswer = {answer}\nexplain = "Sum."\n'
    _, errors = check_predictions.check(course(tmp_path, predict=text))
    assert (errors == []) if message is None else (message in errors[0])


def test_claims_about_cpython_need_a_place(tmp_path: Path) -> None:
    claims = CLAIM.format(versions=ALL_VERSIONS, value=2).replace('"language"', '"cpython"')
    _, errors = check_claims.check(course(tmp_path, claims=claims, lesson="[claim:demo.one]"))
    assert len(errors) == 1 and "say where CPython does this" in errors[0]


@pytest.mark.parametrize(
    ("reference", "message"),
    [
        ('tag = "v3.15.3"\npath = "Objects/object.c"\nsymbol = "find"', None),
        ('tag = "v3.15.3"\npath = "Objects/object.c"', "belong together"),
        ('tag = "main"\npath = "Objects/object.c"\nsymbol = "find"', "must name a release"),
    ],
)
def test_source_references_of_claims(tmp_path: Path, reference: str, message: str | None) -> None:
    claims = CLAIM.format(versions=ALL_VERSIONS, value=2)
    claims = claims.replace("[claim.expect]", f"{reference}\n[claim.expect]")
    _, errors = check_claims.check(course(tmp_path, claims=claims, lesson="[claim:demo.one]"))
    assert (errors == []) if message is None else (message in errors[0])


@pytest.mark.parametrize(
    ("lesson", "symbol", "message"),
    [
        ("blob/v3.15.3/Objects/object.c#L2", "find", None),
        ("blob/v3.15.3/Objects/object.c#L4", "find", "has only 3 lines"),
        ("blob/v3.15.3/Objects/other.c", "find", "there is no Objects/other.c"),
        ("blob/main/Objects/object.c", "find", "link to a release tag"),
        ("blob/v3.15.3/Objects/object.c", "fin", "no fin in Objects/object.c"),
    ],
)
def test_places_in_the_source(
    tmp_path: Path, lesson: str, symbol: str, message: str | None
) -> None:
    claims = CLAIM.format(versions=ALL_VERSIONS, value=2).replace(
        "[claim.expect]",
        f'tag = "v3.15.3"\npath = "Objects/object.c"\nsymbol = "{symbol}"\n[claim.expect]',
    )
    root = course(tmp_path, claims=claims, lesson=f"https://github.com/python/cpython/{lesson}")
    files = {("v3.15.3", "Objects/object.c"): "static int\nfind(void)\n{}\n"}
    count, errors = check_sources.check(root, lambda tag, path: files.get((tag, path)))
    assert count == 2
    assert (errors == []) if message is None else (len(errors) == 1 and message in errors[0])


@pytest.mark.parametrize(
    ("first", "quote", "message"),
    [(1, "return 1", None), (2, "return 1", "is not in line 2"), (1, "return 2", "not contain")],
)
def test_places_in_a_gate(tmp_path: Path, first: int, quote: str, message: str | None) -> None:
    contract = course(tmp_path) / "course" / "1-demo" / "unit" / "gate" / "contract"
    contract.mkdir(parents=True)
    (contract / "sources.toml").write_text(
        f'[[source]]\ntag = "v3.15.3"\npath = "a.c"\nsymbol = "f"\nfirst = {first}\nlast = 3\n'
        f'quotes = ["{quote}"]\n',
        encoding="utf-8",
    )
    _, errors = check_sources.check(tmp_path, lambda *_: "f(void) {\n  return 1;\n}\nreturn 2")
    assert (errors == []) if message is None else (message in errors[0])


ENVIRONMENT = {
    "python": "3.15.3",
    "compiler": "Clang",
    "gil": "on",
    "platform": "Linux",
    "cpus": "8",
    "date": "2026-12-25T12:00:00+01:00",
}
OLD = [100.0 + number / 10 for number in range(10)]
HYPOTHESIS = """
[[hypothesis]]
id = "{name}"
statement = "If this one thing is changed, the program becomes faster, because it does less."
baseline = "old"
candidate = "new"
measurement = "{name}.json"
verdict = "{verdict}"
"""


def write_report(
    folder: Path, *, gains: dict[str, float], verdicts: dict[str, str], change: str
) -> Path:
    """A correct report, if the verdicts and the change fit to the gains."""
    text = 'question = "Which single change makes this program clearly faster for real input?"\n'
    text += '[profile]\nfile = "profile.txt"\ncommand = "python -m cProfile app.py"\n'
    text += "date = 2026-12-25T11:00:00+01:00\n"
    text += 'finding = "Most of the time is spent in one function that is called for every line."\n'
    for name, verdict in verdicts.items():
        text += HYPOTHESIS.format(name=name, verdict=verdict)
        new = [value * (1 - gains[name]) for value in OLD]
        content = {"environment": ENVIRONMENT, "samples": {"old": OLD, "new": new}}
        (folder / f"{name}.json").write_text(json.dumps(content), encoding="utf-8")
    text += f'[decision]\nsmallest_effect = 0.05\nchange = "{change}"\n'
    text += 'because = "It is what the numbers say, and nothing else would be worth the effort."\n'
    (folder / "report.toml").write_text(text, encoding="utf-8")
    (folder / "profile.txt").write_text("calls  time  name\n" * 6, encoding="utf-8")
    return folder


GAINS = {"a": 0.5, "b": 0.01, "c": -0.2, "d": 0.3}


@pytest.mark.parametrize(
    ("verdicts", "change", "message"),
    [
        ({"a": "confirmed", "b": "rejected", "c": "rejected"}, "a", None),
        ({"b": "rejected", "c": "rejected"}, "none", None),
        ({"a": "confirmed", "b": "rejected", "c": "rejected"}, "none", "supports 'a'"),
        ({"a": "confirmed", "d": "confirmed", "b": "rejected", "c": "rejected"}, "d", "'a'"),
        ({"b": "rejected", "c": "rejected"}, "b", "the change is 'none'"),
        ({"a": "confirmed", "b": "rejected"}, "a", "needs 2 measured and rejected"),
        ({"a": "rejected", "b": "rejected", "c": "rejected"}, "none", "the data says confirmed"),
        ({"a": "confirmed", "b": "confirmed", "c": "rejected"}, "a", "the data says rejected"),
    ],
)
def test_a_decision_must_follow_from_the_data(
    tmp_path: Path, verdicts: dict[str, str], change: str, message: str | None
) -> None:
    folder = write_report(tmp_path, gains=GAINS, verdicts=verdicts, change=change)
    errors = check_report.report_errors(folder)
    assert (errors == []) if message is None else any(message in error for error in errors)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda data: data["samples"].pop("new"), "'new' is missing"),
        (lambda data: data["samples"].update(new=[1.0]), "1 samples, not 10"),
        (lambda data: data["samples"].update(new=[1.0] * 10), "give the raw numbers"),
        (lambda data: data["samples"].update(new=[*OLD, 1.0]), "same number of rounds"),
        (lambda data: data["samples"].update(new=[*OLD[:-1], -1]), "positive numbers"),
        (lambda data: data["samples"].update(new=[*OLD[:-1], True]), "positive numbers"),
        (lambda data: data["environment"].pop("gil"), "does not say gil"),
        (lambda data: data["environment"].update(date="2026-12-25"), "a time zone"),
        (
            lambda data: data["environment"].update(date="2026-12-25T10:00:00+01:00"),
            "measured before the profile",
        ),
    ],
)
def test_incomplete_raw_data(tmp_path: Path, change: Any, message: str) -> None:
    verdicts = {"a": "confirmed", "b": "rejected", "c": "rejected"}
    folder = write_report(tmp_path, gains=GAINS, verdicts=verdicts, change="a")
    data = json.loads((folder / "a.json").read_text(encoding="utf-8"))
    change(data)
    (folder / "a.json").write_text(json.dumps(data), encoding="utf-8")
    errors = check_report.report_errors(folder)
    assert any("hypothesis a" in error and message in error for error in errors), errors


def test_an_improvement_must_be_consistent() -> None:
    old = [10.0] * 10
    assert not check_report.effect(old, [8.0] * 8 + [11.0] * 2).counts(0.05)
    assert check_report.effect(old, [8.0] * 9 + [11.0]).counts(0.05)


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    monkeypatch.setenv("LEARN_HOME", str(tmp_path))
    yield tmp_path


def answer_everything(monkeypatch: pytest.MonkeyPatch, answer: str) -> int:
    monkeypatch.setattr("builtins.input", lambda _: answer)
    return learn.main(["predict", UNIT])


def submit(home: Path, *names: str) -> None:
    """Use the references as the learner's work."""
    unit = next(unit for unit in units() if unit.folder.name == UNIT)
    for name in names:
        exercise = unit.exercises[name]
        assert exercise.work.is_relative_to(home)
        exercise.work.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(exercise.solution, exercise.work)


def test_wrong_prediction_is_recorded_as_wrong(
    home: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert answer_everything(monkeypatch, "False   True") == 0
    saved = json.loads((home / ".learn" / "progress.json").read_text(encoding="utf-8"))
    answers = saved[f"4-concurrency/{UNIT}"]["predict"]
    assert answers["cancel-is-a-request"]["correct"] is True
    assert answers["when-a-task-starts"] == {"answer": "False   True", "correct": False}
    assert "Not quite. It prints: ['main', 'work', 'after sleep']" in capsys.readouterr().out


def test_gate_stays_closed_until_everything_else_is_done(
    home: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    submit(home, "build", "diagnose", "gate")
    assert learn.main(["gate", UNIT]) == 1
    answer_everything(monkeypatch, "x")
    capsys.readouterr()
    assert learn.main(["gate", UNIT]) == 1
    text = capsys.readouterr().out
    assert "check of build" in text and "prediction" not in text


@pytest.mark.timeout(60)
def test_the_whole_path_through_a_unit(
    home: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    answer_everything(monkeypatch, "x")
    assert learn.main(["check", UNIT]) == 1  # untouched starters are not even tested
    submit(home, "build", "diagnose")
    assert learn.main(["check", UNIT]) == 0
    assert learn.main(["gate", UNIT]) == 1
    assert "a *hedged* request" in capsys.readouterr().out.replace("A *", "a *")
    submit(home, "gate")
    assert learn.main(["gate", UNIT]) == 0
    capsys.readouterr()
    learn.main(["status"])
    assert "build done  diagnose done  gate done" in capsys.readouterr().out

    build = home / "work" / "4-concurrency" / UNIT / "build.py"
    build.write_text(build.read_text(encoding="utf-8") + "\n# changed\n", encoding="utf-8")
    assert learn.main(["gate", UNIT]) == 1
    assert "has changed" in capsys.readouterr().out


def test_work_is_never_overwritten(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    submit(home, "build")
    build = home / "work" / "4-concurrency" / UNIT / "build.py"
    before = build.read_bytes()
    answer_everything(monkeypatch, "x")
    assert build.read_bytes() == before


def test_diagnose_names_the_first_gap(
    home: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    diagnostic = next(item for item in diagnostics() if item.stage == "1-semantics")
    questions = load_questions(diagnostic.questions)

    def answer(*wrong_units: str) -> tuple[int, str]:
        replies = iter("?" if q.unit in wrong_units else q.answer for q in questions)
        monkeypatch.setattr("builtins.input", lambda _: next(replies))
        code = learn.main(["diagnose", "1", "--again"])
        return code, capsys.readouterr().out

    code, text = answer("errors-and-resources", "iteration")
    assert code == 0 and "Begin with the unit iteration." in text

    code, text = answer()
    assert code == 1 and "Do the repair before you skip this stage" in text

    work = diagnostic.repair.work
    assert work.is_relative_to(home)
    shutil.copyfile(diagnostic.repair.solution, work)
    code, text = answer()
    assert code == 0 and "You know this stage." in text


def test_installed_files_are_not_links_into_the_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    """A contract that damages an installed file must not damage the cache of uv."""
    monkeypatch.setenv("UV_LINK_MODE", "symlink")
    project = ROOT / "solutions" / "3-engineering" / "packaging" / "build"
    package = packages.install(project)
    files = [path for path in package.site_packages.rglob("*") if path.is_file()]
    assert files
    assert not [path for path in files if path.is_symlink() or path.stat().st_nlink > 1]


@pytest.mark.timeout(60)
def test_releases_follow_each_other(home: Path, capsys: pytest.CaptureFixture[str]) -> None:
    first, second = (home / "work" / "system" / name for name in ("1.0", "1.1"))
    references = ROOT / "solutions" / "system"
    assert learn.main(["ship", "1.0"]) == 1
    text = capsys.readouterr().out
    assert "# streamforge 1.0" in text and "from the starter" in text
    assert learn.main(["ship", "1.0"]) == 1  # nobody has changed anything
    shutil.copytree(references / "1.0", first, dirs_exist_ok=True)
    (first / "README.md").write_text("streamforge, my own version", encoding="utf-8")
    assert learn.main(["ship", "1.0"]) == 0
    capsys.readouterr()

    assert learn.main(["ship", "1.1"]) == 1
    assert "from your own 1.0" in capsys.readouterr().out
    assert (second / "README.md").read_text(encoding="utf-8") == "streamforge, my own version"
    assert learn.main(["ship", "2.0"]) == 1
    assert "from the reference of 1.3" in capsys.readouterr().out
    learn.main(["status"])
    assert "1.0 done  1.1 -" in capsys.readouterr().out


def test_practice_runs_against_the_clock(
    home: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    now = 1_000.0
    monkeypatch.setattr("time.time", lambda: now)
    assert learn.main(["practice"]) == 0
    assert "file-names" in capsys.readouterr().out
    assert learn.main(["practice", "file-names"]) == 1
    assert "The clock is running" in capsys.readouterr().out
    now += 300
    assert learn.main(["practice", "file-names"]) == 1  # nothing was changed
    now += 1_200
    reference = ROOT / "solutions" / "assessment" / "timed" / "2-object-model" / "file-names.py"
    work = home / "work" / "assessment" / "timed" / "2-object-model" / "file-names.py"
    shutil.copyfile(reference, work)
    assert learn.main(["practice", "file-names"]) == 0
    assert "Done in 25 minutes, above the 20." in capsys.readouterr().out
    learn.main(["practice"])
    assert "20 minutes, done in 25" in capsys.readouterr().out


def test_the_defence_begins_with_the_last_release(
    home: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert learn.main(["ship", "defence"]) == 1
    assert "from the reference of 2.0" in capsys.readouterr().out
    changes = home / "work" / "assessment" / "defence" / "CHANGELOG.md"
    assert "## 2.0.0" in changes.read_text(encoding="utf-8")


def test_announced_breaks_add_up() -> None:
    assert check_system.expected_failures("1.0", "1.3") == set()
    assert check_system.expected_failures("1.0", "2.0") == {"test_parses_one_line"}
    assert check_system.expected_failures("2.0", "2.0") == set()


def test_no_tool_skips_the_build_folders() -> None:
    """Pytest, Ruff and .gitignore all treat a folder called "build" as output by default."""
    contracts = {item.contract / "test_contract.py" for item in all_exercises()}
    command = [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider"]
    listed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=True).stdout
    assert contracts <= {ROOT / line.partition("::")[0] for line in listed.splitlines()}

    command = [sys.executable, "-m", "ruff", "check", "--show-files", "."]
    linted = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=True).stdout
    assert contracts <= {Path(line) for line in linted.splitlines()}

    if (ROOT / ".git").exists():
        command = ["git", "check-ignore", *map(str, contracts)]
        ignored = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
        assert ignored.stdout == ""
