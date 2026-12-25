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

A line is an object with a `level` and a `message`. Anything else raises `EventError`, which names the line and never repeats its content.
