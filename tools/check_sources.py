"""Check that the CPython source which claims and lessons point to is really there.

This needs the network, so a scheduled CI job runs it, and not validate.py. It checks three things:
the "tag", "path" and "symbol" of claims; the places in gate/contract/sources.toml, with their
line numbers; and every link to a file of CPython in the course and its references.
"""

from __future__ import annotations

import re
import sys
import tomllib
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from course_layout import ROOT

RAW = "https://raw.githubusercontent.com/python/cpython"
LINK = re.compile(
    r"https://github\.com/python/cpython/(?:blob|tree|raw)/(?P<tag>[^/\s)#\"]+)/"
    r"(?P<path>[^\s)#\"<]+)(?:#L(?P<line>\d+))?"
)
RELEASE = re.compile(r"v3\.\d+\.\d+")
SEARCHED = ("course", "solutions", "docs", "interview", "assessment")


@dataclass(frozen=True, slots=True)
class Place:
    """Something that a file of this repository says about a file of CPython."""

    file: str
    tag: str
    path: str
    symbol: str | None = None
    line: int | None = None  # where the symbol is, or where a link points to
    last: int | None = None  # the last line of the function that begins there
    quotes: tuple[str, ...] = ()  # code that must be inside the function


def places_in(root: Path) -> list[Place]:
    found: list[Place] = []
    for path in sorted((root / "course").glob("*/*/claims.toml")):
        for claim in tomllib.loads(path.read_text(encoding="utf-8")).get("claim", []):
            if "tag" in claim:
                name = f"{path.relative_to(root).as_posix()}: {claim['id']}"
                found.append(Place(name, claim["tag"], claim["path"], claim["symbol"]))
    for path in sorted((root / "course").glob("*/*/gate/contract/sources.toml")):
        for source in tomllib.loads(path.read_text(encoding="utf-8"))["source"]:
            name = path.relative_to(root).as_posix()
            place = (source["tag"], source["path"], source["symbol"], source["first"])
            found.append(Place(name, *place, source["last"], tuple(source["quotes"])))
    for area in SEARCHED:
        for path in sorted((root / area).rglob("*")):
            if path.suffix in {".md", ".py", ".toml"} and "mutants" not in path.parts:
                name = path.relative_to(root).as_posix()
                for match in LINK.finditer(path.read_text(encoding="utf-8")):
                    line = int(match["line"]) if match["line"] else None
                    found.append(Place(name, match["tag"], match["path"], None, line))
    return found


def moving_target_errors(places: Iterable[Place]) -> list[str]:
    """A branch such as main changes under the reader, so only release tags are allowed."""
    return [
        f"{place.file}: link to a release tag such as v3.15.3, not to {place.tag!r}"
        for place in places
        if not RELEASE.fullmatch(place.tag)
    ]


def download(tag: str, path: str) -> str | None:
    """The text of a file, or None if the release has no such file."""
    request = urllib.request.Request(f"{RAW}/{tag}/{path}", headers={"User-Agent": "Python"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            text: str = response.read().decode("utf-8", errors="replace")
            return text
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise


def place_error(place: Place, text: str | None) -> str | None:
    where = f"{place.path} at {place.tag}"
    if text is None:
        return f"{place.file}: there is no {where}"
    lines = text.splitlines()
    if place.line is not None and not 1 <= place.line <= len(lines):
        return f"{place.file}: {where} has only {len(lines)} lines, not {place.line}"
    if place.symbol is None:
        return None
    word = re.compile(rf"(?<!\w){re.escape(place.symbol)}(?!\w)")
    if place.line is None:
        return None if word.search(text) else f"{place.file}: no {place.symbol} in {where}"
    if not word.search(lines[place.line - 1]):
        return f"{place.file}: {place.symbol} is not in line {place.line} of {where}"
    function = "\n".join(lines[place.line - 1 : place.last])
    if missing := [quote for quote in place.quotes if quote not in function]:
        return f"{place.file}: {place.symbol} does not contain {', '.join(missing)}"
    return None


def check(root: Path, fetch: Callable[[str, str], str | None] = download) -> tuple[int, list[str]]:
    places = places_in(root)
    if errors := moving_target_errors(places):
        return len(places), errors
    files = sorted({(place.tag, place.path) for place in places})
    with ThreadPoolExecutor(8) as pool:
        texts = dict(zip(files, pool.map(lambda file: fetch(*file), files), strict=True))
    errors = [place_error(place, texts[place.tag, place.path]) or "" for place in places]
    return len(places), [error for error in errors if error]


def main() -> int:
    count, errors = check(ROOT)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Checked {count} references to the source of CPython.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
