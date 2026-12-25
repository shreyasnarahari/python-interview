"""Turn the events of a day into a report."""

import copy
import json
import re
from collections.abc import Iterable
from typing import Any

DEFAULTS: dict[str, Any] = {
    "user": "anonymous",
    "action": "view",
    "milliseconds": 0,
    "tags": [],
    "client": {"name": "unknown", "version": [0, 0], "features": {"cookies": True, "touch": False}},
}
SLOW = 900
SPACES = re.compile(r"\s+")


def clean(text: str) -> str:
    """Names are typed by people: remove spaces at the ends and repeated ones."""
    return SPACES.sub(" ", text).strip().lower()


def complete(event: dict[str, Any]) -> dict[str, Any]:
    """Old clients leave out what they do not know."""
    result = copy.deepcopy(DEFAULTS)
    result.update(event)
    return result


def read(lines: Iterable[str]) -> list[dict[str, Any]]:
    events = []
    for line in lines:
        event = complete(json.loads(line))
        event["user"] = clean(event["user"])
        if event["milliseconds"] > SLOW:
            event["tags"].append("slow")
        events.append(event)
    return events


def summarize(lines: Iterable[str]) -> str:
    users: list[str] = []
    counts: dict[str, int] = {}
    tags: dict[str, int] = {}
    for event in read(lines):
        if event["user"] not in users:
            users.append(event["user"])
        counts[event["action"]] = counts.get(event["action"], 0) + 1
        for tag in event["tags"]:
            tags[tag] = tags.get(tag, 0) + 1
    report = f"{len(users)} users\n"
    for title, table in (("actions", counts), ("tags", tags)):
        report += f"{title}:\n"
        for name in sorted(table):
            report += f"  {name}: {table[name]}\n"
    return report
