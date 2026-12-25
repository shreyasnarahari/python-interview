"""How the numbers of this report were made. The package must be installed in version 1.2.

    python experiments.py profile > profile.txt
    python experiments.py measure <file with the runner compare()>

Each hypothesis is tested alone. A variant is a copy of the modules with one replacement.
"""

import importlib.util
import json
import sys
import types
from collections.abc import Callable
from pathlib import Path

import streamforge
import streamforge.events
import streamforge.summary

HERE = Path(__file__).parent
Changes = list[tuple[str, str]]


def day(events: int) -> list[bytes]:
    """Half of the lines are INFO. Lines have one field that nobody needs, as real ones do."""
    levels = ("INFO", "INFO", "debug", "INFO", "WARNING", "ERROR")
    fields = (
        {
            "level": levels[number % 6],
            "message": f"request {number} from host {number % 97} took {number * 37 % 1000} ms",
            "host": f"web-{number % 7}",
        }
        for number in range(events)
    )
    return [f"{json.dumps(item)}\n".encode() for item in fields]


def load(module: types.ModuleType, name: str, changes: Changes) -> types.ModuleType:
    source = Path(str(module.__file__)).read_text(encoding="utf-8")
    for old, new in changes:
        if source.count(old) != 1:
            raise ValueError(f"{old!r} does not fit; is version 1.2 installed?")
        source = source.replace(old, new)
    copy = sys.modules[name] = types.ModuleType(name)
    exec(compile(source, name, "exec"), vars(copy))
    return copy


def variant(name: str, events: Changes = [], summary: Changes = []) -> Callable[..., str]:  # noqa: B006
    read = load(streamforge.events, f"events_{name}", events)
    used = ("from streamforge.events import", f"from events_{name} import")
    count = load(streamforge.summary, f"summary_{name}", [used, *summary])
    return lambda lines: str(count.summarize(read.read_events(lines)))


DECODER: Changes = [
    (
        "        fields = json.loads(line)\n",
        '        text = line.strip(" \\t\\n\\r")\n'
        "        fields, end = _decode(text)\n"
        "        if end != len(text):\n"
        '            raise json.JSONDecodeError("Extra data", text, end)\n',
    ),
    ("def parse_event", "_decode = json.JSONDecoder().raw_decode\n\n\ndef parse_event"),
]
LEVELS: Changes = [
    (
        "Event(Level(level.upper()), message)",
        "Event(_LEVELS.get(level) or Level(level.upper()), message)",
    ),
    ("def parse_event", "_LEVELS = {level.value: level for level in Level}\n\n\ndef parse_event"),
]
MUTABLE: Changes = [("@dataclass(frozen=True, slots=True)", "@dataclass(slots=True)")]
COUNTER: Changes = [
    (
        "    for event in events:\n        counts[event.level] += 1\n",
        "    found = Counter(event.level.value for event in events)\n"
        "    counts = {level: found[level.value] for level in Level}\n",
    ),
    ("from dataclasses import", "from collections import Counter\nfrom dataclasses import"),
]

if __name__ == "__main__":
    if sys.argv[1] == "profile":
        import cProfile

        cProfile.run("streamforge.summarize(streamforge.read_events(day(30_000)))", sort="tottime")
    else:
        spec = importlib.util.spec_from_file_location("runner", sys.argv[2])
        assert spec is not None and spec.loader is not None
        runner = importlib.util.module_from_spec(spec)
        sys.modules["runner"] = runner
        spec.loader.exec_module(runner)
        lines, original = day(10_000), variant("original")
        for name, changed in {
            "decoder": variant("decoder", events=DECODER),
            "levels": variant("levels", events=LEVELS),
            "mutable": variant("mutable", events=MUTABLE),
            "counter": variant("counter", summary=COUNTER),
        }.items():
            pair = {"original": original, name: changed}
            found = runner.compare(pair, lambda: list(lines), rounds=30)
            found.save(HERE / f"{name}.json")
