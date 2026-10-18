from pathlib import Path

from streamlog.cli import main


def test_cli_report(tmp_path: Path, capsys: object) -> None:
    source = tmp_path / "events.jsonl"
    source.write_text(
        '{"level":"INFO","message":"one"}\n{"level":"ERROR","message":"two"}\n',
        encoding="utf-8",
    )
    assert main([str(source)]) == 0
    output = capsys.readouterr().out  # type: ignore[attr-defined]
    assert "total=2" in output
    assert "INFO=1" in output
    assert "ERROR=1" in output


def test_cli_output_file(tmp_path: Path) -> None:
    source = tmp_path / "events.jsonl"
    output = tmp_path / "report.txt"
    source.write_text('{"level":"DEBUG","message":"one"}\n', encoding="utf-8")
    assert main([str(source), "--output", str(output)]) == 0
    assert output.read_text(encoding="utf-8").startswith("total=1\n")


def test_cli_failure(tmp_path: Path) -> None:
    source = tmp_path / "events.jsonl"
    source.write_text("not-json\n", encoding="utf-8")
    assert main([str(source)]) == 2
