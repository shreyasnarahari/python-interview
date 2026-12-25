"""What all formats have in common."""

from pathlib import Path

from report.formats import FORMATS, load

Rows = list[tuple[str, int]]


def read(path: Path) -> Rows:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [(name, int(amount)) for name, _, amount in (line.partition(",") for line in lines)]


def render(name: str, rows: Rows) -> str:
    if name not in FORMATS:
        raise ValueError(f"unknown format {name!r}")
    return load(name)(rows)
