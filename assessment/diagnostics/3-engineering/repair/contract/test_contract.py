import logging
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest


class InjectedError(Exception):
    """Raised by a test; no submission can raise it by accident."""


def login(user: str, password: str = "none") -> str:
    """Log somebody in."""
    if user == "nobody":
        raise InjectedError
    return f"session of {user}"


@pytest.fixture(autouse=True)
def calls(caplog: pytest.LogCaptureFixture) -> pytest.LogCaptureFixture:
    caplog.set_level(logging.DEBUG)
    return caplog


def test_a_successful_call(subject: ModuleType, calls: pytest.LogCaptureFixture) -> None:
    assert subject.logged(login)("ada", password="hunter2") == "session of ada"
    lines = [(record.name, record.levelname, record.getMessage()) for record in calls.records]
    assert lines == [("calls", "INFO", "login finished")]


def test_a_failing_call(subject: ModuleType, calls: pytest.LogCaptureFixture) -> None:
    with pytest.raises(InjectedError):
        subject.logged(login)("nobody", "hunter2")
    [record] = calls.records
    assert (record.name, record.levelname) == ("calls", "ERROR")
    assert record.getMessage() == "login failed"
    assert record.exc_info is not None and record.exc_info[0] is InjectedError


def test_name_and_docstring(subject: ModuleType) -> None:
    decorated = subject.logged(login)
    assert (decorated.__name__, decorated.__doc__) == ("login", "Log somebody in.")


def test_the_import_configures_nothing(subject_path: Path) -> None:
    code = (
        "import logging, runpy, sys; runpy.run_path(sys.argv[1]);"
        "sys.exit(len(logging.getLogger().handlers))"
    )
    result = subprocess.run([sys.executable, "-c", code, str(subject_path)], check=False)
    assert result.returncode == 0, "importing the module added a handler to the root logger"
