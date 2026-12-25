"""Say hello in several languages: "greetings de" prints "Hallo"."""

import sys
import tomllib
from importlib.resources import files


def main() -> None:
    text = files("greetings").joinpath("words.toml").read_text(encoding="utf-8")
    print(tomllib.loads(text)[sys.argv[1]])
