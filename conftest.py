"""Run each contract against the starter, the reference, known-wrong code or your own work."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from types import ModuleType

import pytest

from course_layout import KINDS, Exercise, rejecting_tests
from tests.helpers import load_module
from tests.packages import Installed
from tests.releases import imported, release


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--subject",
        choices=KINDS,
        default="solution",
        help="which code the contracts test (default: the reference solution)",
    )
    parser.addoption(
        "--mutant",
        action="append",
        default=[],
        help="with --subject=mutants: the name of a mutant to run (default: all of them)",
    )
    parser.addoption(
        "--named-tests-only",
        action="store_true",
        help="with --subject=mutants: run only the tests that each mutant says it must fail",
    )


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers", "keeps: the starter already does this, and a repair must not break it"
    )


def pytest_generate_tests(metafunc: pytest.Metafunc) -> None:
    if "subject_path" in metafunc.fixturenames:
        exercise = Exercise(Path(str(metafunc.module.__file__)).parents[1])
        paths = exercise.subjects(metafunc.config.getoption("--subject"))
        if chosen := metafunc.config.getoption("--mutant"):
            paths = [path for path in paths if path.stem in chosen]
        metafunc.parametrize("subject_path", paths, indirect=True, ids=lambda path: path.stem)


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if config.getoption("--subject") != "mutants" or not config.getoption("--named-tests-only"):
        return

    def is_needed(item: pytest.Item) -> bool:
        callspec = getattr(item, "callspec", None)
        mutant = callspec.params.get("subject_path") if callspec else None
        named = rejecting_tests(mutant) if mutant else set()
        return not named or getattr(item, "originalname", item.name) in named

    items[:] = filter(is_needed, items)


@pytest.fixture
def subject_path(request: pytest.FixtureRequest) -> Path:
    """The submission itself: a Python file, or a folder when the task is a whole package."""
    path: Path = request.param
    request.node.user_properties.append(("subject", str(path)))
    if request.node.get_closest_marker("keeps"):
        request.node.user_properties.append(("keeps", "yes"))
    return path


@pytest.fixture
def subject(subject_path: Path) -> ModuleType:
    """The submission, imported as a module."""
    return load_module(subject_path)


@pytest.fixture
def package(subject_path: Path) -> Installed:
    """A release of system/, built and installed into an environment of its own."""
    return release(subject_path)


@pytest.fixture
def library(package: Installed) -> Iterator[ModuleType]:
    """The package streamforge, imported from where it was installed."""
    with imported(package) as module:
        yield module
