from pathlib import Path

from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet

from tests.packages import Installed, build, install, installed

LIBRARY = Path(__file__).parent / "tinycolor"


def output(package: Installed, *command: str) -> str:
    result = package.run(*command)
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


def test_data_file(subject_path: Path) -> None:
    package = installed(subject_path / "data-file")
    assert output(package, "greetings", "de") == "Hallo"
    assert output(package, "greetings", "es") == "Hola"


def test_entry_point(subject_path: Path) -> None:
    package = installed(subject_path / "entry-point")
    assert output(package, "rounding", "1.23") == "1.25"


def test_source_only(subject_path: Path) -> None:
    package = installed(subject_path / "source-only")
    assert output(package, "slugs", "Hello, World") == "hello-world"
    top_level = {name.partition("/")[0] for name in package.files}
    assert top_level == {"slugs", "slugs-1.0.0.dist-info"}, "do not install a general module name"


def test_dependency(subject_path: Path) -> None:
    package = install(subject_path / "dependency", links=build(LIBRARY).parent)
    assert output(package, "palette", "ff8000") == "255 128 0"
    assert not [name for name in package.files if "tinycolor" in name]
    [text] = package.metadata.get_all("Requires-Dist") or [""]
    allowed = Requirement(text).specifier
    versions = ("1.0", "1.1", "1.4.0", "1.99", "2.0", "2.1")
    assert [v for v in versions if v in allowed] == ["1.1", "1.4.0", "1.99"]


def test_old_python(subject_path: Path) -> None:
    package = installed(subject_path / "old-python")
    assert output(package, "firsts", "a", "b") == "a"
    source = (subject_path / "old-python/src/firsts/__init__.py").read_text(encoding="utf-8")
    assert "def first[T]" in source, "the code should stay as it is"
    allowed = SpecifierSet(package.metadata["Requires-Python"])
    versions = ("3.9.1", "3.11.9", "3.12.0", "3.13.2", "3.15.3", "3.20.0")
    assert [v for v in versions if v in allowed] == ["3.12.0", "3.13.2", "3.15.3", "3.20.0"]
