import tomllib
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parents[4]
    with (root / "pyproject.toml").open("rb") as stream:
        metadata = tomllib.load(stream)
    assert metadata["project"]["requires-python"] == ">=3.12"
