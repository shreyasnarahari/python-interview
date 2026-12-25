import shutil
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from tests.inner_pytest import run_tests

pytestmark = pytest.mark.timeout(60)  # pytest runs inside of these tests

IMPLEMENTATIONS = Path(__file__).parents[1] / "implementations"
FAULTY = sorted(path.stem for path in IMPLEMENTATIONS.glob("faulty_*.py"))

# Gives every test of the learner all implementations, one after the other.
CONFTEST = """
import importlib.util
from pathlib import Path

import pytest

FILES = sorted(Path(__file__).with_name("implementations").glob("*.py"))


@pytest.fixture(params=FILES, ids=lambda path: f"<{path.stem}>")
def parse_duration(request):
    spec = importlib.util.spec_from_file_location(request.param.stem, request.param)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.parse_duration
"""


@cache
def results(submission: Path) -> dict[str, dict[str, str]]:
    """Map each implementation to the outcome of every test."""
    with TemporaryDirectory() as name:
        folder = Path(name)
        shutil.copyfile(submission, folder / "test_submission.py")
        shutil.copytree(IMPLEMENTATIONS, folder / "implementations")
        (folder / "conftest.py").write_text(CONFTEST, encoding="utf-8")
        outcomes = run_tests(folder)
    return {
        stem: {test: outcome for test, outcome in outcomes.items() if f"<{stem}>" in test}
        for stem in ("right", *FAULTY)
    }


def test_the_right_version_passes(subject_path: Path) -> None:
    outcomes = results(subject_path)["right"]
    assert outcomes, "none of your tests uses the fixture parse_duration"
    failed = [test for test, outcome in outcomes.items() if outcome != "passed"]
    assert not failed, f"these tests ask for more than the specification: {failed}"


@pytest.mark.parametrize("name", FAULTY)
def test_the_faulty_version_is_noticed(subject_path: Path, name: str) -> None:
    found = results(subject_path)
    assert "passed" in found["right"].values(), "first write a test that the right version passes"
    failed = {test.replace(f"<{name}>", "") for test, o in found[name].items() if o == "failed"}
    # A test that fails for the right version as well says nothing about this one.
    unfair = {test.replace("<right>", "") for test, o in found["right"].items() if o == "failed"}
    noticed = sum("failed" in found[other].values() for other in FAULTY)
    assert failed - unfair, f"{name} passes all your tests; you notice {noticed} of {len(FAULTY)}"
