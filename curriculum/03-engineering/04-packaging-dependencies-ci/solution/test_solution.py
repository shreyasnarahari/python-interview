from pathlib import Path

import pytest

from tests.helpers import load_module

solution = load_module(Path(__file__).with_name("solution.py"))


def test_read_project_name(tmp_path: Path) -> None:
    path = tmp_path / "pyproject.toml"
    path.write_text('[project]\nname = "demo"\n', encoding="utf-8")
    assert solution.read_project_name(path) == "demo"
    path.write_text('[project]\nversion = "1"\n', encoding="utf-8")
    with pytest.raises(ValueError):
        solution.read_project_name(path)
