import colorsys
import importlib
import importlib.util
import json
import sys
import traceback
from collections.abc import Callable, Iterator
from pathlib import Path
from types import ModuleType

import pytest

ADDONS = {
    "addons": "NAME = 'addons'\n",
    "addons.rates": "RATE = 19\n",
    "addons.tax": "from . import rates\nfrom .rates import RATE\n\n"
    "def plugin(price):\n    return price * RATE / 100\n",
    "addons.deep": "",
    "addons.deep.inner": "from ..rates import RATE as VALUE\nplugin = len\n",
}


@pytest.fixture
def write(tmp_path: Path) -> Callable[[dict[str, str]], Path]:
    def write_bundle(sources: dict[str, str]) -> Path:
        path = tmp_path / "plugins.json"
        path.write_text(json.dumps(sources), encoding="utf-8")
        return path

    return write_bundle


@pytest.fixture(autouse=True)
def import_state() -> Iterator[None]:
    """Repair what a wrong submission has left behind."""
    modules, path, meta_path = dict(sys.modules), list(sys.path), list(sys.meta_path)
    yield
    sys.path[:], sys.meta_path[:] = path, meta_path
    for name in set(sys.modules) - set(modules):
        if name.partition(".")[0] in {"addons", "other"}:
            del sys.modules[name]


Write = Callable[[dict[str, str]], Path]


def load(name: str) -> ModuleType:
    """Import a module that must be there.

    On 3.15, printing a ModuleNotFoundError for "addons.tax" imports "addons" again. After the block
    that fails, too, and pytest would stop with an internal error. So report only the message.
    """
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as error:
        message = f"cannot import {name}: {error}"
    pytest.fail(message, pytrace=False)


def test_packages_and_relative_imports(subject: ModuleType, write: Write) -> None:
    with subject.bundle(write(ADDONS)):
        tax = load("addons.tax")
        assert tax.plugin(200) == 38
        assert load("addons.deep.inner").VALUE == 19
        assert load("addons").tax is tax
        with pytest.raises(ModuleNotFoundError, match="addons.missing"):
            importlib.import_module("addons.missing")


def test_the_spec_is_complete(subject: ModuleType, write: Write) -> None:
    path = write({**ADDONS, "addons.loud": "raise RuntimeError('this must not run')\n"})
    with subject.bundle(path):
        addons, tax = map(load, ("addons", "addons.tax"))
        for module, name, parent, file in (
            (addons, "addons", "addons", "addons/__init__.py"),
            (tax, "addons.tax", "addons", "addons/tax.py"),
        ):
            spec = module.__spec__
            assert spec is not None and spec.loader is not None
            assert (spec.name, spec.parent, spec.origin) == (name, parent, f"{path}/{file}")
            assert module.__file__ == spec.origin
            assert module.__package__ == parent
        assert importlib.util.find_spec("addons.loud") is not None
        assert "addons.loud" not in sys.modules
        assert importlib.util.find_spec("addons.missing") is None


def test_a_traceback_shows_the_source(subject: ModuleType, write: Write) -> None:
    source = "def plugin():\n    values = []\n    return values[3]  # too far\n"
    path = write({"addons": source})
    with subject.bundle(path):
        plugin = load("addons").plugin
        try:
            plugin()
        except IndexError:
            text = traceback.format_exc()
    assert f'File "{path}/addons.py", line 3, in plugin' in text
    assert "return values[3]  # too far" in text


def test_a_module_runs_once(subject: ModuleType, write: Write) -> None:
    sources = {"addons": "import addons.log", "addons.log": "RUNS = []"}
    sources["addons.a"] = "from .log import RUNS\nRUNS.append(1)\n"
    sources["addons.b"] = "from . import a\nimport addons.a\n"
    with subject.bundle(write(sources)):
        for name in ("addons.b", "addons.a", "addons.b"):
            load(name)
        assert load("addons.log").RUNS == [1]


def test_a_module_that_fails(subject: ModuleType, write: Write) -> None:
    sources = {**ADDONS, "addons.broken": "from .rates import RATE\nx = RATE / 0\n"}
    with subject.bundle(write(sources)):
        for _ in range(2):
            with pytest.raises(ZeroDivisionError):
                load("addons.broken")
            assert "addons.broken" not in sys.modules
        assert "addons.rates" in sys.modules


def test_other_modules_win(
    subject: ModuleType, write: Write, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delitem(sys.modules, "colorsys")
    with subject.bundle(write({"colorsys": "FAKE = True", "addons": "import colorsys"})):
        addons = load("addons")
        assert addons.colorsys.__file__ == colorsys.__file__


class Stop(BaseException):
    pass


@pytest.mark.parametrize("fails", [False, True])
def test_nothing_stays_behind(subject: ModuleType, write: Write, fails: bool) -> None:
    before = (list(sys.path), list(sys.meta_path), list(sys.path_hooks))
    stopped = False
    try:
        with subject.bundle(write(ADDONS)):
            load("addons.deep.inner")
            assert sys.path == before[0]
            if fails:
                raise Stop
    except Stop:
        stopped = True
    assert stopped is fails
    assert (sys.path, sys.meta_path, sys.path_hooks) == before
    assert [name for name in sys.modules if name.partition(".")[0] == "addons"] == []
    with subject.bundle(write({"addons": "NAME = 'the next bundle'"})):
        assert load("addons").NAME == "the next bundle"


def test_plugins_and_failures(subject: ModuleType, write: Write) -> None:
    sources = {
        **ADDONS,
        "addons.zip": "plugin = zip\n",
        "addons.needs": "import something_that_is_missing\nplugin = len\n",
        "addons.broken": "plugin = len\nplugin.name = 1\n",
        "addons.wrong": "def plugin(:\n",
        "addons.constant": "plugin = 5\n",
        "other": "raise RuntimeError('not asked for')\n",
    }
    report = subject.load_plugins(write(sources), "addons")
    assert list(report.plugins) == ["addons.tax", "addons.zip"]
    assert report.plugins["addons.tax"](100) == 19
    assert list(report.failures) == [
        "addons.broken",
        "addons.constant",
        "addons.deep",
        "addons.needs",
        "addons.rates",
        "addons.wrong",
    ]
    assert "No module named 'something_that_is_missing'" in report.failures["addons.needs"]
    assert "addons/needs.py" in report.failures["addons.needs"]
    assert "plugin.name = 1" in report.failures["addons.broken"]
    assert "SyntaxError" in report.failures["addons.wrong"]
    assert "plugin" in report.failures["addons.constant"]


@pytest.mark.parametrize("error", ["KeyboardInterrupt", "SystemExit"])
def test_an_interrupt_is_no_failure(subject: ModuleType, write: Write, error: str) -> None:
    before = list(sys.meta_path)
    path = write({"addons": "", "addons.a": f"raise {error}\n", "addons.b": "plugin = len\n"})
    with pytest.raises((KeyboardInterrupt, SystemExit)):
        subject.load_plugins(path, "addons")
    assert sys.meta_path == before and "addons" not in sys.modules
