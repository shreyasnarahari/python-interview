import re
import tomllib
from concurrent.futures import ThreadPoolExecutor
from importlib.util import find_spec
from pathlib import Path
from types import ModuleType

import pytest

from course_layout import RELEASES
from tests.packages import Installed, find_python
from tests.releases import (
    earlier,
    failures,
    project,
    release,
    source_errors,
    suite,
    type_report,
)

needs_mypy = pytest.mark.skipif(find_spec("mypy") is None, reason="mypy is not installed")
BREAKS = tomllib.loads(Path(__file__).with_name("breaks.toml").read_text("utf-8"))["break"]
EXPECTED: dict[str, set[str]] = {name: set() for name in RELEASES}
for item in BREAKS:
    for name, tests in item["tests"].items():
        EXPECTED[name] |= set(tests)
VERSIONS = ("3.12", "3.13", "3.14", "3.15")
NO_COMPLAINTS = ("-W", "error::DeprecationWarning")


def installed_with(subject_path: Path, version: str) -> Installed:
    interpreter = find_python(version)
    if interpreter is None:
        pytest.skip(f"Python {version} is not installed here")
    return release(subject_path, python=interpreter)


def test_the_package(package: Installed, library: ModuleType, subject_path: Path) -> None:
    assert package.metadata["Version"] == library.__version__ == "2.0.0"
    assert package.metadata["Requires-Python"] == ">=3.12"
    classifiers = package.metadata.get_all("Classifier") or []
    supported = {f"Programming Language :: Python :: {version}" for version in VERSIONS}
    assert supported <= set(classifiers)
    changes = (project(subject_path) / "CHANGELOG.md").read_text(encoding="utf-8")
    versions = re.findall(r"^## (\S+)", changes, re.MULTILINE)
    assert versions == ["2.0.0", "1.3.0", "1.2.0", "1.1.0", "1.0.0"]


def test_what_was_announced_is_gone(library: ModuleType, subject_path: Path) -> None:
    changes = (project(subject_path) / "CHANGELOG.md").read_text(encoding="utf-8")
    news = changes.partition("## 1.3.0")[0]
    readme = (project(subject_path) / "README.md").read_text(encoding="utf-8")
    for item in BREAKS:
        assert item["name"] not in library.__all__ and not hasattr(library, item["name"])
        assert all(item[key] in news for key in ("name", "deprecated", "instead")), item["name"]
        assert item["name"] not in readme


@pytest.mark.parametrize("name", [name for name in earlier("2.0") if EXPECTED[name]])
def test_the_documented_breaks_are_the_only_ones(package: Installed, name: str) -> None:
    assert failures(package, suite(name)) == EXPECTED[name]


@pytest.mark.keeps
@pytest.mark.parametrize("name", [name for name in earlier("2.0") if not EXPECTED[name]])
def test_other_clients_notice_nothing(package: Installed, name: str) -> None:
    assert failures(package, suite(name)) == set()


@pytest.mark.timeout(60)
def test_the_newest_python_does_not_complain(subject_path: Path) -> None:
    package = installed_with(subject_path, VERSIONS[-1])
    folders = {"its own tests": project(subject_path) / "tests"}
    folders |= {f"clients of {name}": suite(name) for name in RELEASES}
    expected: dict[str, set[str]] = {"its own tests": set()}
    expected |= {f"clients of {n}": EXPECTED[n] for n in RELEASES}
    with ThreadPoolExecutor(3) as pool:
        found = pool.map(lambda tests: failures(package, tests, *NO_COMPLAINTS), folders.values())
    assert dict(zip(folders, found, strict=True)) == expected


def test_the_oldest_python_still_works(subject_path: Path) -> None:
    package = installed_with(subject_path, VERSIONS[0])
    assert failures(package, project(subject_path) / "tests") == set()
    assert failures(package, suite("2.0")) == set()


@needs_mypy
def test_types(package: Installed, subject_path: Path) -> None:
    usage = """
from streamforge import Event, Pipeline, load_plugin, transform

event: Event = Event.parse("", line_number=3)
changed = list(transform([event], [load_plugin("strip")]))
from streamforge import parse_event  # rejected
"""
    assert type_report(package, usage) == []
    assert source_errors(subject_path) == ""


def test_its_own_tests(package: Installed, subject_path: Path) -> None:
    folder = project(subject_path) / "tests"
    text = "".join(path.read_text("utf-8") for path in folder.glob("test_*.py"))
    assert "Event.parse" in text and "parse_event(" not in text
    assert failures(package, folder) == set()


def test_clients(package: Installed) -> None:
    assert failures(package, suite("2.0")) == set()
