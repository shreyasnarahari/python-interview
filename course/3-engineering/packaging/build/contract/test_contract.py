import subprocess
import sys
from pathlib import Path

import pytest

from tests.packages import Installed, installed, run

TEXT = "The cat and the dog. A dog, a cat, a bird! (Dog)"


@pytest.fixture
def package(subject_path: Path) -> Installed:
    return installed(subject_path)


def python(package: Installed, code: str) -> str:
    result = package.run("python", "-c", code)
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


def test_metadata(package: Installed) -> None:
    metadata = package.metadata
    assert (metadata["Name"], metadata["Version"]) == ("textstats", "1.0.0")
    assert metadata["Requires-Python"] == ">=3.12"
    assert metadata.get_all("Requires-Dist") is None
    assert metadata["Summary"] and "\n" not in metadata["Summary"]


def test_library(package: Installed) -> None:
    code = f"from textstats import top_words; print(top_words({TEXT!r}), top_words({TEXT!r}, 1))"
    assert python(package, code) == "[('dog', 3), ('cat', 2), ('bird', 1)] [('dog', 3)]"


def test_import_has_no_effects(package: Installed) -> None:
    result = package.run("python", "-c", "import textstats", "missing.txt")
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


def test_version_has_one_source(package: Installed, subject_path: Path) -> None:
    assert python(package, "import textstats; print(textstats.__version__)") == "1.0.0"
    for file in subject_path.rglob("*.py"):
        assert "1.0.0" not in file.read_text(encoding="utf-8"), f"{file.name} repeats the version"


@pytest.mark.parametrize("command", [["textstats"], ["python", "-m", "textstats"]], ids=" ".join)
def test_command(package: Installed, tmp_path: Path, command: list[str]) -> None:
    one, two = tmp_path / "one.txt", tmp_path / "two.txt"
    one.write_text(TEXT, encoding="utf-8")
    two.write_text("owl owl", encoding="utf-8")
    result = package.run(*command, str(one), str(two))
    assert (result.stdout, result.returncode) == ("dog 3\ncat 2\nbird 1\nowl 2\n", 0)
    assert package.run(*command, "--top", "1", str(one)).stdout == "dog 3\n"
    many = tmp_path / "many.txt"
    many.write_text(" ".join(f"word{number}" for number in range(20)), encoding="utf-8")
    assert len(package.run(*command, str(many)).stdout.splitlines()) == 10


def test_command_reads_standard_input(package: Installed) -> None:
    result = subprocess.run(
        [package.environment / "bin" / "textstats"],
        cwd=package.folder,
        input=TEXT,
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    assert result.stdout == "dog 3\ncat 2\nbird 1\n"


def test_command_reports_a_missing_file(package: Installed) -> None:
    result = package.run("textstats", "nowhere.txt")
    assert result.returncode == 1
    assert "nowhere.txt" in result.stderr
    assert "Traceback" not in result.stderr


@pytest.mark.timeout(60)
def test_type_checkers_see_the_annotations(package: Installed, tmp_path: Path) -> None:
    pytest.importorskip("mypy")
    (tmp_path / "usage.py").write_text(
        "from typing import assert_type\n"
        "from textstats import top_words\n"
        'assert_type(top_words("a", limit=3), list[tuple[str, int]])\n'
        "top_words(5)  # type: ignore[arg-type]\n",
        encoding="utf-8",
    )
    command = [sys.executable, "-m", "mypy", "--strict", "--config-file="]
    command += [f"--python-executable={package.python}", "usage.py"]
    result = run(command, tmp_path)
    assert result.returncode == 0, result.stdout


def test_wheel_contains_only_the_package(package: Installed) -> None:
    top_level = {name.partition("/")[0] for name in package.files}
    assert top_level == {"textstats", "textstats-1.0.0.dist-info"}
    assert not [name for name in package.files if "test" in name.split("/", 1)[1]]
