import re
import shutil
import sys
from collections.abc import Callable
from importlib.metadata import version
from pathlib import Path

import pytest

from tests.packages import Installed, build, find_python, install, installed, new_folder, run

PYTEST = (f"pytest=={version('pytest')}",)
TEXT = "The cat and the dog. A dog, a cat, a bird! (Dog)"


def own_tests(package: Installed, project: Path) -> tuple[bool, str]:
    """Run the tests of the project where they can see nothing but the installed package."""
    folder = new_folder()
    if not (project / "tests").is_dir():
        pytest.fail("there is no folder tests/")
    shutil.copytree(
        project / "tests", folder / "tests", ignore=shutil.ignore_patterns("__pycache__")
    )
    options = ("-q", "-p", "no:cacheprovider", "tests")
    result = run((package.python, "-m", "pytest", *options), folder)
    output = result.stdout + result.stderr
    if result.returncode not in (0, 1):  # for example: no tests, or an error while importing
        pytest.fail(f"pytest could not run the tests:\n{output}")
    return result.returncode == 0, output


def python(package: Installed, code: str) -> str:
    result = package.run("python", "-c", code)
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


def test_version_and_changelog(subject_path: Path) -> None:
    package = installed(subject_path, from_sdist=True)
    assert package.metadata["Version"] == "1.1.0"
    assert package.metadata["Requires-Python"] == ">=3.12"
    changes = (subject_path / "CHANGELOG.md").read_text(encoding="utf-8")
    assert re.findall(r"^## (\S+)", changes, re.MULTILINE)[:2] == ["1.1.0", "1.0.0"]


def test_what_is_new(subject_path: Path, tmp_path: Path) -> None:
    package = installed(subject_path, from_sdist=True)
    code = f"from textstats import longest_words as f; print(f({TEXT!r}), f({TEXT!r}, limit=2))"
    everything = ["bird", "and", "cat", "dog", "the", "a"]
    assert python(package, code) == f"{everything} {everything[:2]}"
    (tmp_path / "text.txt").write_text(TEXT, encoding="utf-8")
    result = package.run("textstats", "--longest", "--top", "3", str(tmp_path / "text.txt"))
    assert (result.returncode, result.stdout) == (0, "bird\nand\ncat\n")


def test_clients_of_1_0_still_work(subject_path: Path, tmp_path: Path) -> None:
    package = installed(subject_path, from_sdist=True)
    code = f"from textstats import top_words as f; print(f({TEXT!r}, limit=2), f({TEXT!r}, 1))"
    assert python(package, code) == "[('dog', 3), ('cat', 2)] [('dog', 3)]"
    assert python(package, "import textstats; print(textstats.__version__)") == "1.1.0"
    (tmp_path / "text.txt").write_text(TEXT, encoding="utf-8")
    for command in (["textstats"], ["python", "-m", "textstats"]):
        result = package.run(*command, str(tmp_path / "text.txt"))
        assert (result.returncode, result.stdout) == (0, "dog 3\ncat 2\nbird 1\n")
    assert package.run("textstats", "nowhere.txt").returncode == 1
    assert "textstats/py.typed" in package.files


@pytest.mark.timeout(60)
@pytest.mark.parametrize("wanted", ["this Python", "3.12", "3.15"])
def test_own_tests_pass_against_the_wheel(subject_path: Path, wanted: str) -> None:
    interpreter = sys.executable if wanted == "this Python" else find_python(wanted)
    build(subject_path, from_sdist=True)
    if interpreter is None:
        pytest.skip(f"Python {wanted} is not installed here")
    package = install(subject_path, python=interpreter, tools=PYTEST, from_sdist=True)
    passed, output = own_tests(package, subject_path)
    assert passed, output


def remove_data_files(package: Installed) -> None:
    for file in (package.site_packages / "textstats").rglob("*"):
        if file.is_file() and file.suffix not in (".py", ".pyc") and file.name != "py.typed":
            file.unlink()


def remove_command(package: Installed) -> None:
    (package.environment / "bin" / "textstats").unlink()


def replace(name: str, expression: str) -> Callable[[Installed], None]:
    """Replace a public function by one that uses the real one."""

    def damage(package: Installed) -> None:
        with (package.site_packages / "textstats" / "__init__.py").open("a") as file:
            file.write(f"\n_real = {name}\ndef {name}(text, limit=10):\n    return {expression}\n")

    return damage


DAMAGES = {
    "data file": remove_data_files,
    "command": remove_command,
    "order": replace("longest_words", "_real(text, limit)[::-1]"),
    "limit": replace("top_words", "_real(text, 10**6)"),
}


@pytest.mark.timeout(60)
@pytest.mark.parametrize("name", DAMAGES)
def test_own_tests_notice_a_broken_release(subject_path: Path, name: str) -> None:
    package = install(subject_path, tools=PYTEST, from_sdist=True)
    DAMAGES[name](package)
    passed, _ = own_tests(package, subject_path)
    assert not passed, f"your tests pass although this is broken: {name}"
