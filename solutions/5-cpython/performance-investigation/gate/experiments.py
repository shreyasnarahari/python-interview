"""How the numbers of this report were made.

    python experiments.py <folder with the original program.py> profile > profile.txt
    python experiments.py <folder with the original program.py> measure

Each hypothesis is tested alone, against the unchanged program, with the runner of the build task.
"""

import json
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
sys.path[:0] = [sys.argv[1], str(HERE.parent)]

import program  # noqa: E402
from build import compare  # noqa: E402

SPACES = re.compile(r"\s+")


def day(events: int) -> list[str]:
    """60 users, 3 actions, a quarter with tags, a fifth with a client, like the real data."""
    lines = []
    for number in range(events):
        event: dict[str, Any] = {
            "user": f"  User  {number * 7919 % 60} ",
            "action": ("view", "buy", "search")[number % 3],
            "milliseconds": number * 37 % 1000,
        }
        if number % 4 == 0:
            event["tags"] = ["mobile"]
        if number % 5 == 0:
            event["client"] = {"name": "app", "version": [2, number % 9]}
        lines.append(json.dumps(event))
    return lines


def complete_from_literal(event: dict[str, Any]) -> dict[str, Any]:
    client = {"name": "unknown", "version": [0, 0], "features": {"cookies": True, "touch": False}}
    defaults = {"user": "anonymous", "action": "view", "milliseconds": 0, "tags": []}
    return {**defaults, "client": client, **event}


def clean_with_compiled_pattern(text: str) -> str:
    return SPACES.sub(" ", text).strip().lower()


def render(users: int, counts: dict[str, int], tags: dict[str, int]) -> list[str]:
    parts = [f"{users} users\n"]
    for title, table in (("actions", counts), ("tags", tags)):
        parts.append(f"{title}:\n")
        parts += [f"  {name}: {table[name]}\n" for name in sorted(table)]
    return parts


def summarize_with(users: Any, add: Callable[[Any, str], None], text: str) -> Callable[..., str]:
    """The original loop, with another collection of users or another way to build the text."""

    def summarize(lines: list[str]) -> str:
        found, counts, tags = users(), {}, {}
        for event in program.read(lines):
            add(found, event["user"])
            counts[event["action"]] = counts.get(event["action"], 0) + 1
            for tag in event["tags"]:
                tags[tag] = tags.get(tag, 0) + 1
        if text == "join":
            return "".join(render(len(found), counts, tags))
        report = ""
        for part in render(len(found), counts, tags):
            report += part
        return report

    return summarize


def add_to_list(users: list[str], user: str) -> None:
    if user not in users:
        users.append(user)


def with_function(name: str, replacement: Callable[..., Any]) -> Callable[[list[str]], str]:
    def summarize(lines: list[str]) -> str:
        original = getattr(program, name)
        setattr(program, name, replacement)
        try:
            return program.summarize(lines)
        finally:
            setattr(program, name, original)

    return summarize


EXPERIMENTS: dict[str, dict[str, Callable[[list[str]], str]]] = {
    "copies": {
        "original": program.summarize,
        "literal": with_function("complete", complete_from_literal),
    },
    "pattern": {
        "original": program.summarize,
        "compiled": with_function("clean", clean_with_compiled_pattern),
    },
    "users": {
        "list": summarize_with(list, add_to_list, "add"),
        "set": summarize_with(set, set.add, "add"),
    },
    "text": {
        "add": summarize_with(list, add_to_list, "add"),
        "join": summarize_with(list, add_to_list, "join"),
    },
}

if __name__ == "__main__":
    if sys.argv[2] == "profile":
        import cProfile

        cProfile.run("program.summarize(day(20_000))", sort="tottime")
    else:
        lines = day(5_000)
        for name, variants in EXPERIMENTS.items():
            compare(variants, lambda: list(lines), rounds=20).save(HERE / f"{name}.json")
