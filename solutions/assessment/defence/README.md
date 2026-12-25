# streamforge

Reads events from lines of JSON, one at a time, and counts them by level.

```bash
streamforge summary events.jsonl --output report.txt
```

```python illustrative
from streamforge import read_events, summarize

with open("events.jsonl", "rb") as lines:
    print(summarize(read_events(lines)))
```

With `--since` and `--until`, only a part of the file counts. Then each line needs a `time` with a time zone:

```bash
streamforge summary events.jsonl --since 2026-12-24T18:00+01:00
```

Events that have to be fetched one by one come through a pipeline:

```python illustrative
from streamforge import Pipeline

events = await Pipeline(transport, workers=8).run(["a", "b", "c"])
```

Plugins change events on their way. `streamforge plugins` lists what is installed:

```bash
streamforge summary events.jsonl --plugin strip --plugin uppercase
```

To write one, declare an object with a `name` and a method `transform(event)` in your package:

```toml
[project.entry-points."streamforge.plugins"]
redact = "streamforge_redact:plugin"
```

A line is an object with a `level` and a `message`. Anything else raises `EventError`, which names the line and never repeats its content.
