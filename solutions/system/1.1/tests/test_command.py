from pathlib import Path

import pytest

from streamforge.cli import main

GOOD = '{"level": "INFO", "message": "one"}\n'


def test_a_failed_run_keeps_the_old_report(tmp_path: Path) -> None:
    source, report = tmp_path / "events.jsonl", tmp_path / "report.txt"
    source.write_text(GOOD, encoding="utf-8")
    assert main(["summary", str(source), "--output", str(report)]) == 0
    before = report.read_text(encoding="utf-8")
    source.write_text(GOOD + "broken\n", encoding="utf-8")
    assert main(["summary", str(source), "--output", str(report)]) == 1
    assert report.read_text(encoding="utf-8") == before
    assert sorted(tmp_path.iterdir()) == [source, report]


def test_a_missing_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["summary", str(tmp_path / "nothing")]) == 1
    assert "nothing" in capsys.readouterr().err
