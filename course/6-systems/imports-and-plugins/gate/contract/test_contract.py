import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

FORMATS = ["database", "excel", "mail", "text", "web"]
EXPENSIVE = {"sqlite3", "smtplib", "http.server", "email.message", "openpyxl"}
LINE = re.compile(r"^import time:\s+(\d+) \|\s+(\d+) \| +(\S+)$", re.MULTILINE)
NEEDS = {
    "database": {"sqlite3"},
    "mail": {"smtplib", "email.message"},
    "text": set(),
    "web": {"http.server"},
}


@pytest.fixture
def project(subject_path: Path, tmp_path: Path) -> Path:
    ignored = shutil.ignore_patterns("__pycache__")
    folder = shutil.copytree(subject_path, tmp_path / "project", ignore=ignored)
    (folder / "rows.csv").write_text("ada,3\n<bob>,5\n", encoding="utf-8")
    return folder


def run(project: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", *arguments],
        cwd=project,
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )


LIST_MODULES = """
import runpy, sys
sys.argv = ["report", *sys.argv[1:]]
try:
    runpy.run_module("report", run_name="__main__", alter_sys=True)
finally:
    print(*sys.modules, sep="\\n", file=sys.stderr)
"""


def imported(project: Path, *arguments: str) -> set[str]:
    """All modules that were imported when the command ended."""
    return set(run(project, "-c", LIST_MODULES, *arguments).stderr.splitlines())


def install_openpyxl(project: Path) -> None:
    (project / "openpyxl.py").write_text(
        "class Sheet(list):\n    max_row = property(len)\n\n\n"
        "class Workbook:\n    def __init__(self):\n        self.active = Sheet()\n",
        encoding="utf-8",
    )


@pytest.mark.keeps
def test_reports_stay_the_same(project: Path) -> None:
    expected = {
        "text": "ada: 3\n<bob>: 5\n",
        "database": """INSERT INTO "report" VALUES('ada',3);\n"""
        """INSERT INTO "report" VALUES('<bob>',5);\n""",
        "web": "HTTP/1.1 200 OK\n\n<ul><li>ada: 3</li><li>&lt;bob&gt;: 5</li></ul>\n",
    }
    for name, text in expected.items():
        result = run(project, "-m", "report", name, "rows.csv")
        assert (result.returncode, result.stdout) == (0, text)
    mail = run(project, "-m", "report", "mail", "rows.csv")
    assert mail.returncode == 0
    assert "Subject: Report with 2 rows" in mail.stdout and "<bob>: 5" in mail.stdout
    assert run(project, "-m", "report", "--version").stdout == "2.4.0\n"


@pytest.mark.keeps
def test_mistakes_of_the_user(project: Path) -> None:
    unknown = run(project, "-m", "report", "poem", "rows.csv")
    assert (unknown.returncode, unknown.stderr) == (2, "report: unknown format 'poem'\n")
    (project / "wrong.csv").write_text("ada,three\n", encoding="utf-8")
    wrong = run(project, "-m", "report", "text", "wrong.csv")
    assert wrong.returncode == 2 and wrong.stderr.startswith("report: ")
    assert "three" in wrong.stderr and "Traceback" not in wrong.stderr


def test_public_names(project: Path) -> None:
    code = f"""
import report
from report.formats import FORMATS, text, web
assert FORMATS is report.FORMATS and sorted(FORMATS) == {FORMATS}
rows = report.read(__import__("pathlib").Path("rows.csv"))
assert rows == [("ada", 3), ("<bob>", 5)]
assert FORMATS["text"](rows) == text.render(rows) == report.render("text", rows)
assert FORMATS["web"](rows) == web.render(rows)
"""
    result = run(project, "-c", code)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("option", ["--version", "--help"])
def test_nothing_is_loaded_in_advance(project: Path, option: str) -> None:
    found = imported(project, option)
    assert "report" in found
    assert not found & EXPENSIVE
    assert not found & {f"report.formats.{name}" for name in FORMATS}
    help_text = run(project, "-m", "report", "--help").stdout
    assert all(name in help_text for name in FORMATS)


@pytest.mark.parametrize("name", NEEDS)
def test_each_format_loads_only_itself(project: Path, name: str) -> None:
    found = imported(project, name, "rows.csv")
    assert {item for item in FORMATS if f"report.formats.{item}" in found} == {name}
    # The mail and web modules of the standard library share a part.
    allowed = NEEDS[name] | ({"email.message"} if name == "web" else set())
    assert NEEDS[name] <= found & EXPENSIVE <= allowed


def test_a_missing_library_has_a_name(project: Path) -> None:
    result = run(project, "-m", "report", "excel", "rows.csv")
    assert result.returncode == 1
    assert "openpyxl" in result.stderr and "unknown format" not in result.stderr
    install_openpyxl(project)
    result = run(project, "-m", "report", "excel", "rows.csv")
    assert (result.returncode, result.stdout) == (0, "spreadsheet with 2 rows\n")


@pytest.mark.parametrize(
    ("source", "error"),
    [
        ("LIMIT = int('ten')\n", "ValueError"),
        ("import json.nothing\n", "json.nothing"),
        ("def render(rows:\n", "SyntaxError"),
    ],
    ids=["looks like a mistake of the user", "import", "syntax"],
)
def test_a_broken_format_shows_its_error(project: Path, source: str, error: str) -> None:
    (project / "report" / "formats" / "mail.py").write_text(source, encoding="utf-8")
    result = run(project, "-m", "report", "mail", "rows.csv")
    assert result.returncode == 1
    assert error in result.stderr and "formats/mail.py" in result.stderr
    assert run(project, "-m", "report", "text", "rows.csv").returncode == 0


def test_check_finds_everything(project: Path) -> None:
    result = run(project, "-m", "report", "--check")
    assert result.returncode == 1
    [line] = result.stdout.splitlines()
    assert "excel" in line and "openpyxl" in line
    install_openpyxl(project)
    assert run(project, "-m", "report", "--check").returncode == 0
    for name in ("mail", "web"):
        file = project / "report" / "formats" / f"{name}.py"
        file.write_text(f"raise RuntimeError('{name} is broken')\n", encoding="utf-8")
    result = run(project, "-m", "report", "--check")
    assert result.returncode == 1
    assert [f"{name} is broken" in result.stdout for name in ("mail", "web")] == [True, True]
    assert len(result.stdout.splitlines()) == 2


def test_the_evidence(subject_path: Path) -> None:
    found = {}
    for name in ("before.txt", "after.txt"):
        text = (subject_path / name).read_text(encoding="utf-8")
        head = text.partition("\n")[0]
        assert re.fullmatch(r"#.*\b3\.\d+\.\d+.*\b20\d\d\b.*", head), "say where this was measured"
        found[name] = {module: int(own) for own, _, module in LINE.findall(text)}
        assert "report" in found[name] and len(found[name]) > 30, "keep the complete output"
    before, after = found["before.txt"], found["after.txt"]
    assert {"sqlite3", "smtplib", "http.server"} <= before.keys()
    assert not EXPENSIVE & after.keys()
    assert sum(after.values()) < sum(before.values())
