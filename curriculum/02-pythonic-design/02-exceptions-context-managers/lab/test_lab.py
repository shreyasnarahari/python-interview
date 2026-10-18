from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("starter.py"))


def test_atomic_write(tmp_path: Path) -> None:
    destination = tmp_path / "result.txt"
    destination.write_text("old", encoding="utf-8")
    with starter.atomic_writer(destination) as stream:
        stream.write("new")
    assert destination.read_text(encoding="utf-8") == "new"


def test_failed_write_cleans_up(tmp_path: Path) -> None:
    destination = tmp_path / "result.txt"
    destination.write_text("old", encoding="utf-8")
    with pytest.raises(RuntimeError), starter.atomic_writer(destination) as stream:
        stream.write("partial")
        raise RuntimeError("injected")
    assert destination.read_text(encoding="utf-8") == "old"
    assert list(tmp_path.iterdir()) == [destination]
