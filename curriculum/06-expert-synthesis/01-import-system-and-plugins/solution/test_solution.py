import importlib.util
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from tests.helpers import load_module

solution = load_module(Path(__file__).with_name("solution.py"))


@contextmanager
def _plugin_package(
    root: Path, name: str, sources: dict[str, str]
) -> Iterator[str]:
    package_dir = root / name
    package_dir.mkdir()
    (package_dir / "__init__.py").write_text("", encoding="utf-8")
    for child, source in sources.items():
        (package_dir / f"{child}.py").write_text(source, encoding="utf-8")
    spec = importlib.util.spec_from_file_location(
        name,
        package_dir / "__init__.py",
        submodule_search_locations=[str(package_dir)],
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot create test package")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
        yield name
    finally:
        for loaded_name in tuple(sys.modules):
            if loaded_name == name or loaded_name.startswith(f"{name}."):
                del sys.modules[loaded_name]


def test_valid_discovery_is_sorted_and_deduplicated(tmp_path: Path) -> None:
    sources = {
        "zeta": (
            'class Zeta:\n    name = "zeta"\n'
            '    def transform(self, text):\n        return text + "!"\n'
            "plugin = Zeta()\n"
        ),
        "alpha": (
            'class Alpha:\n    name = "alpha"\n'
            "    def transform(self, text):\n        return text.upper()\n"
            "plugin = Alpha()\n"
        ),
    }
    with _plugin_package(tmp_path, "_solution_valid_plugins", sources) as package:
        report = solution.discover_package(package)
        explicit = solution.discover_plugins(
            [".zeta", ".alpha", ".zeta"], package=package
        )
    assert report.failures == ()
    assert [item.module for item in report.plugins] == [
        f"{package}.alpha",
        f"{package}.zeta",
    ]
    assert [item.plugin.transform("Ada") for item in report.plugins] == ["ADA", "Ada!"]
    assert explicit == report


def test_invalid_contract_and_import_failure_are_aggregated(tmp_path: Path) -> None:
    sources = {
        "valid": (
            'class Valid:\n    name = "valid"\n'
            "    def transform(self, text):\n        return text\n"
            "plugin = Valid()\n"
        ),
        "invalid": "plugin = object()\n",
        "exploding": 'raise RuntimeError("plugin exploded")\n',
    }
    with _plugin_package(tmp_path, "_solution_broken_plugins", sources) as package:
        report = solution.discover_package(package)
    assert [item.module for item in report.plugins] == [f"{package}.valid"]
    assert [failure.module for failure in report.failures] == [
        f"{package}.exploding",
        f"{package}.invalid",
    ]
    assert "RuntimeError: plugin exploded" in report.failures[0].error
    assert "plugin.name" in report.failures[1].error
    assert all(str(failure).startswith(failure.module) for failure in report.failures)


def test_explicit_import_failure_keeps_valid_plugins(tmp_path: Path) -> None:
    source = (
        'class Valid:\n    name = "valid"\n'
        "    def transform(self, text):\n        return text\n"
        "plugin = Valid()\n"
    )
    with _plugin_package(
        tmp_path, "_solution_explicit_plugins", {"valid": source}
    ) as package:
        report = solution.discover_plugins([f"{package}.missing", f"{package}.valid"])
    assert [item.module for item in report.plugins] == [f"{package}.valid"]
    assert [failure.module for failure in report.failures] == [f"{package}.missing"]
    assert "ModuleNotFoundError" in report.failures[0].error
