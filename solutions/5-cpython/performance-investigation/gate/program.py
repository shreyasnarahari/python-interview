"""Turn the events of a day into a report.

Reference for performance-investigation/gate. Only complete() has changed. deepcopy() is general: it
walks through the defaults, asks for the type of every part, and remembers what it has copied, in
case something appears twice. Writing the defaults down as an expression creates the same fresh
objects without asking anything.

{**DEFAULTS, **event} is faster still, and wrong: all events without tags would share one list, and
read() appends to it.
"""

import json
import re
from collections.abc import Iterable
from typing import Any

SLOW = 900


def clean(text: str) -> str:
    """Names are typed by people: remove spaces at the ends and repeated ones."""
    return re.sub(r"\s+", " ", text).strip().lower()


def complete(event: dict[str, Any]) -> dict[str, Any]:
    """Old clients leave out what they do not know."""
    return {
        "user": "anonymous",
        "action": "view",
        "milliseconds": 0,
        "tags": [],
        "client": {
            "name": "unknown",
            "version": [0, 0],
            "features": {"cookies": True, "touch": False},
        },
        **event,
    }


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
