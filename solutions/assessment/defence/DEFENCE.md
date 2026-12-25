# Defence of streamforge 2.1

## Interface and invariants

What a time is, is decided in one function, `parse_time` in `events.py`: a string in ISO 8601 with a zone. The option of the command uses it as well, so a naive time can never meet an aware one. `Event.time` is `None` unless somebody has asked for times. The interval includes its beginning and excludes its end, so two neighboring intervals never count an event twice.

## Correctness under failure

With `--since`, a line without a correct time is an error with its line number. It is never skipped, because then the report would show a number that is too small and looks right. A wrong option ends with exit code 2 before the file is opened. The report is still written to a temporary file and renamed, so an interrupted run leaves the old one alone.

## Resources

`between` is a generator like `read_events` and `transform`. One event is in memory at a time, and five counters. The contract measures this with 20,000 events. The input file is closed by its `with` block, also if the filter or a plugin raises an error. Nothing new is opened, and no task or thread was added in this release.

## Types and maintainability

`times` is a keyword-only argument with a default, so its name can be read at every call. The new field is `datetime | None`, which forces callers to think about events without a time. The one `assert` in `between` tells the type checker what `times=True` guarantees; it sits next to the call that makes it true. Strict mypy passes without `Any`.

## Verification

`test_times_are_read_only_on_request` and `test_other_times_are_ignored_or_refused` pin down both sides of the option. `test_filter_comes_before_old_plugins` fails if filter and plugins change places. The suites of all clients from 1.0 on run against the wheel, and only the two tests that 2.0 has announced fail. What is not tested: files with more than some thousand lines, and time zones other than fixed offsets.

## Observability

An error names the file, the line and what is wrong with the time, and does not repeat the value, as for all other fields. The message for a wrong option does repeat it, because the user has just typed it. The report does not say which interval it covers. That would change its format, which clients read, so it is written in the readme instead.

## Packaging

The version is 2.1.0, because everything new is optional. The change log says that a field `time` is ignored without the option. The wheel is built from the source distribution, installed into an empty environment on Python 3.12 and 3.15, and tested there. There are still no dependencies: `datetime.fromisoformat` reads all formats that we promise since Python 3.11.

## Evolution

`Event` has a new field with a default, at the end. Creating, comparing and printing old events works as before. Unpacking was never possible, because it is not a tuple. Whoever compares events that were read with `times=True` with ones created by hand will notice, but they have asked for the times. Plugins for 2.0 may drop the field, so the filter runs before them.

## Judgment

Rejected: reading the time whenever it is there and correct. The old services would get `None` for some lines and a time for others, and nobody would know why events are missing. Rejected: always requiring it, which breaks every file without times and would need 3.0. Rejected: a plugin `since`, because plugins change events and cannot remove them, and because they have no options. Left out: reports per hour, which nobody has asked for yet.
