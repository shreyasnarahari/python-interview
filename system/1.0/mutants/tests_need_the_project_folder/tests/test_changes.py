from pathlib import Path


def test_changes() -> None:
    folder = Path(__file__).parents[1]
    assert "## 1.0.0" in (folder / "CHANGELOG.md").read_text(encoding="utf-8")
