# streamforge 1.3: a decision with data, and a farewell

Two things happen in this release. Neither of them may be noticed by a client who does not look closely.

Everything that earlier versions promised stays. All their clients are tested against your new version.

## 1. Is it fast enough?

A customer says that `summary` is slow for files with millions of events. Find out what could be won by changing one thing, and decide.

- Profile version 1.2, form hypotheses, and measure each one alone, as in the unit `performance-investigation`.
- Put the report into a folder `performance/` of the project: `report.toml`, the profile and the raw data. `uv run python tools/check_report.py <folder>` checks it. [performance-reports.md](../../docs/performance-reports.md) describes the format.
- Decide. If a change is worth it, make it. If none is, leave the code alone and say so: `change = "none"` is as good a result as any other. Choose `smallest_effect` before you measure.
- Whatever you do, the results stay the same for *every* input: the same events, the same line numbers in errors, the same kinds of causes. Lines come from outside, so think of strange ones: spaces that are not ASCII, a byte order mark, text after the object. Memory must still not depend on the number of events.

## 2. `parse_event` gets a better place

- New: the class method `Event.parse(line, line_number=1)`. It does what `parse_event` does.
- `parse_event` still works, and gives a `DeprecationWarning` at the line of the caller. The text names `Event.parse`, says that it is deprecated since 1.3, and that it goes away in 2.0.
- Nobody else sees a warning: not somebody who uses `read_events`, a `Pipeline` or the command.
- The change log has the new method, the deprecation, and what you have decided about the speed. The version is `1.3.0`.
