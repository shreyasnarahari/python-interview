"""Say hello in several languages: "greetings de" prints "Hallo"."""

import sys
import tomllib
from pathlib import Path


def main() -> None:
    text = Path("src/greetings/words.toml").read_text(encoding="utf-8")
    print(tomllib.loads(text)[sys.argv[1]])
