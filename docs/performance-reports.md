# Performance reports

A report is data with a conclusion. `tools/check_report.py <folder>` checks that nothing is missing and that the conclusion follows. It never looks at the clock itself, and no check in this repository demands a speed.

A folder with a report contains `report.toml`, a profile, and one JSON file for each measurement.

## `report.toml`

```toml
question = "Why does the import of a day of events take three minutes, and what would halve it?"

[profile]
file = "profile.txt"                    # the output of a profiler, as text
command = "python -m cProfile -s cumulative import_events.py"
date = 2026-12-25T10:00:00+01:00        # before all measurements
finding = "What the profile says about where the time goes, in at least ten words of your own."

[[hypothesis]]
id = "compile-once"
statement = "If the pattern is compiled once, the import gets faster, because compiling is repeated."
baseline = "original"                   # two names in the samples of the measurement
candidate = "compiled"
measurement = "compile-once.json"
verdict = "rejected"                    # or "confirmed"

[decision]
smallest_effect = 0.05                  # improvements below 5 % are not worth a change
change = "none"                         # or the id of the confirmed hypothesis that gains most
because = "Why you do this, and what you do not do, in at least ten words of your own."
```

## A measurement

```json
{
  "environment": {
    "python": "3.15.3", "compiler": "Clang 23.1.3", "gil": "on",
    "platform": "Linux-6.18-x86_64", "cpus": "8", "date": "2026-12-25T10:20:00+01:00"
  },
  "samples": {
    "original": [0.0213, 0.0208, 0.0215],
    "compiled": [0.0211, 0.0209, 0.0214]
  }
}
```

`samples` contains the raw numbers, one for each round, at least ten for each variant. Smaller is better. Position *n* of both lists comes from the same round, so that both variants had the same conditions.

## Rules

1. **Profile first.** The date of the profile is before that of every measurement.
2. **At least two hypotheses are rejected**, each with its own measurement. An investigation that only confirms has not looked for anything else.
3. **The verdict follows from the data.** A hypothesis is confirmed if the median improves by at least `smallest_effect`, and the candidate is better in at least 90 % of the rounds. Otherwise it is rejected.
4. **The decision follows from the verdicts.** It is the confirmed hypothesis with the largest improvement. If there is none, it is `"none"`. That is a good result, too: it saves a change that nobody needs.

The tool cannot see whether the numbers are true, whether the workload is like the real one, or whether a hypothesis was worth testing. That is what a reviewer is for.
